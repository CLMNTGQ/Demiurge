"""Reproduce the articulated development pilot. See CROSSING-DESIGN.md."""

import argparse
import csv
import hashlib
import json
import math
import platform
from pathlib import Path

import numpy as np
import mujoco as mj
import onnxruntime as ort

from crossing import Duck, SEED, P, S
from crossing_assets import SOURCES, digest


def footfalls(forces, dt):
    """Return half-open [first loaded step, first released step) indices per foot."""
    events = []
    for side, force in enumerate(forces.T):
        start = None
        high = low = 0
        for i, f in enumerate(force):
            if start is None:
                high = high + 1 if f >= 1.0 else 0
                if high == round(0.010 / dt):
                    start = i - high + 1
                    low = 0
            else:
                low = low + 1 if f <= 0.5 else 0
                if low == round(0.020 / dt):
                    events.append((start, i - low + 1, side))
                    start = None
                    high = 0
        if start is not None:
            events.append((start, len(force), side))
    return sorted(events)


def supports(events):
    if not events:
        return []
    i, _, side = events[0]
    return events[:1] + [e for e in events if e[2] != side and e[0] > i][:1]


def flatten(trace):
    return trace["raw"].reshape(-1, 9)


def events(trace, dt):
    return footfalls(flatten(trace)[:, 2:4], dt)


def same(a, b):
    assert a.keys() == b.keys()
    for k in a:
        assert np.array_equal(a[k], b[k]), (k, np.max(np.abs(a[k] - b[k])))


def join(a, b):
    return {k: np.concatenate([a[k], b[k]]) for k in a}


def trace_digest(trace):
    h = hashlib.sha256()
    for key in sorted(trace):
        h.update(trace[key].tobytes())
    return h.hexdigest()


def write(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f"{v:.10g}" if isinstance(v, float) else v for k, v in row.items()})


def record(label, x, trace, r0, rows, contacts, jump=0.0, gap=0.0079):
    raw, dt = flatten(trace), x.dt
    hits = events(trace, dt)
    pair = supports(hits)
    key = dict(condition=label, dt_ms=1000 * dt)
    for k, (a, b, side) in enumerate(hits):
        window = raw[a:b]
        contacts.append(dict(
            **key, event=k+1, foot="LR"[side], onset_ms=a*dt*1000, end_ms=b*dt*1000,
            impulse_Ns=window[:, 2+side].sum()*dt, slip_mm=window[:, 4+side].sum()*dt*1000,
            pre_z_mm=(raw[a-1, 6] if a else 0)*1000,
            pre_r_mm=(raw[a-1, 7] if a else r0)*1000,
            peak_z_mm=window[:, 6].max()*1000, minimum_alignment=window[:, 8].min(),
        ))
    touch = np.flatnonzero(raw[:, 0])
    rows.append(dict(
        **key, motor_updates=x.motor_count, physics_steps=x.physics_count,
        alignment=trace["upright"].min(), x_mm=trace["xy"][-1, 0]*1000,
        y_mm=trace["xy"][-1, 1]*1000, any_contact_by_1s=int(raw[:round(1/dt), 0].any()),
        edge_touch=int(raw[:, 1].any()), events=len(hits), second_support=int(len(pair)==2),
        first_two="".join("LR"[e[2]] for e in pair),
        first_ms=pair[0][0]*dt*1000 if pair else None,
        second_ms=pair[1][0]*dt*1000 if len(pair)==2 else None,
        peak_z_mm=raw[:, 6].max()*1000, minimum_z_mm=raw[:, 6].min()*1000,
        second_peak_mm=(raw[slice(*pair[1][:2]), 6].max()*1000 if len(pair)==2 else None),
        beyond_gap_ms=(raw[:, 6]>gap).sum()*dt*1000 if gap is not None else None,
        launch_r_mm=r0*1000,
        r_before_touch_mm=(raw[touch[0]-1, 7]*1000 if touch.size and touch[0] > 0 else None),
        intervention_jump_N=jump, sha256=trace_digest(trace),
    ))


def fork_test(duck, reference):
    """Use a fresh reset and replay both suffix orders on every fixed-step control."""
    a = duck.advance(6, 50)
    snap = duck.snapshot()
    branches = {}
    for command in [6, 2, 2, 6]:
        duck.restore(snap)
        b = duck.advance(command, 70)
        if command in branches:
            same(branches[command], b)
        branches[command] = b
    same(reference, join(a, branches[6]))


def intervention(x, start, reference, rows, contacts):
    """Erase r once after the first validated footfall if a valid fork exists."""
    pair = supports(events(reference, x.dt))
    if len(pair) < 2:
        return None
    a, _, side = pair[0]
    k = math.ceil((a + round(0.010/x.dt)) / (4*x.substeps))
    if k*4*x.substeps >= pair[1][0] or np.any(flatten(reference)[:k*4*x.substeps, 3-side] > 0):
        return None
    x.restore(start)
    prefix = x.advance(6, k)
    fork = x.snapshot()
    same(reference, join(prefix, x.advance(6, 120-k)))
    x.restore(fork)
    jump = -P["k_maxwell_N_m"] * x.r
    x.r = 0.0
    erased = join(prefix, x.advance(6, 120-k))
    record("erased", x, erased, 0.0, rows, contacts, jump)
    return k


def check_step(assets, dt, rows, contacts):
    main = {}
    x = Duck(assets, dt=dt, rigid=True)
    x.reset()
    main["rigid"] = x.advance(6, 120)
    record("rigid", x, main["rigid"], 0.0, rows, contacts)
    x.reset()
    fork_test(x, main["rigid"])

    x = Duck(assets, dt=dt)
    worlds = [("fast", 0.08), ("slow", 0.8)]
    for name, tau in worlds:
        x.reset(tau=tau)
        launch = x.snapshot()
        main[name] = x.advance(6, 120)
        record(name, x, main[name], 0.0, rows, contacts)
    for name, tau in reversed(worlds):
        x.reset(tau=tau)
        fork_test(x, main[name])

    # Require exact public equality until the interval containing the first touch.
    def earliest(trace):
        ix = np.flatnonzero(trace["raw"][:, :, 0].any(axis=1))
        return int(ix[0]) if ix.size else 120

    n = min(earliest(main[name]) for name, _ in worlds)
    assert n > 0
    for k in ["sensors", "cmd"]:
        assert np.array_equal(main["fast"][k][:n], main["slow"][k][:n])
    summary = dict(dt_ms=dt*1000, precontact_equal_ticks=n, replay="exact")
    if dt == 0.005:
        return summary
    summary["erase_tick"] = intervention(x, launch, main["slow"], rows, contacts)
    controls = [
        ("rest100", dict(rest=0.1)), ("rest1000", dict(rest=1.0)), ("rest8000", dict(rest=8.0)),
        ("linear", dict(tau=None, gap=None)), ("no_memory", dict(tau=None)),
        ("no_gap", dict(gap=None)),
    ]
    for name, options in controls:
        x.reset(**options)
        r0 = x.r
        trace = x.advance(6, 120)
        record(name, x, trace, r0, rows, contacts, gap=options.get("gap", 0.0079))
        if name == "rest100":
            x.reset(**options)
            same(trace, x.advance(6, 120))
        if name == "no_memory":
            for w in (0.1, 1.0):
                x.reset(rest=w, tau=None)
                same(trace, x.advance(6, 120))
    return summary


def screen(rows):
    results = []
    for name in ("rigid", "fast", "slow"):
        a, b = [v for v in rows if v["condition"] == name and v["dt_ms"] in (2.5, 1.25)]
        both = bool(a["second_support"] and b["second_support"])
        sides = both and a["first_two"] == b["first_two"]
        onset = max(abs(a[k] - b[k]) for k in ("first_ms", "second_ms")) if both else None
        drift = math.hypot(a["x_mm"] - b["x_mm"], a["y_mm"] - b["y_mm"])
        peak = abs(a["peak_z_mm"] - b["peak_z_mm"])
        upright = min(a["alignment"], b["alignment"]) >= 0.5
        ok = bool(sides and onset <= 20 and peak <= 0.5 and drift <= 5 and upright)
        results.append(dict(
            condition=name, same_two_sides=int(sides), max_onset_shift_ms=onset,
            peak_shift_mm=peak, terminal_drift_mm=drift, upright=int(upright),
            decision="pass" if ok else "hold",
        ))
    return results


def main(assets, out):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    out.mkdir(exist_ok=True, parents=True)
    rows, contacts, checks = [], [], []
    for dt in S["sensitivity_dt_s"]:
        checks.append(check_step(assets, dt, rows, contacts))
        print("Fixed-step checks", checks[-1], flush=True)
    gates = screen(rows)
    for table, content in [("trials", rows), ("footfalls", contacts), ("convergence", gates)]:
        write(out / (table + ".csv"), content)
    decision = "pass" if all(g["decision"] == "pass" for g in gates) else "hold"
    sources = ["environment.yaml", "CROSSING-DESIGN.md", "crossing.py", "crossing_assets.py",
               "crossing_check.py", "bench.py", "requirements-crossing.txt", "requirements.txt"]
    manifest = dict(
        schema="crossing/1", date="2026-12-22", split="single exposed development reset",
        seed=SEED, payload_g=67.5, voltage_V=7.4, gap_mm=7.9, command_id=6,
        command_ticks=120, fork_tick=50, suffix_order=[6, 2, 2, 6],
        public="cmd[120,3] SI and sensors[120,20] rad/s, m/s^2, rad at interval end",
        evaluator="tick, xy in launch frame (m), upright, raw, settings and all CSV outputs",
        versions=dict(python=platform.python_version(), mujoco=mj.__version__,
                      numpy=np.__version__, onnxruntime=ort.__version__),
        assets={k: v[1] for k, v in SOURCES.items()},
        sources={s: digest(Path(__file__).parent / s) for s in sources},
        results={k: digest(out / k) for k in ("trials.csv", "footfalls.csv", "convergence.csv")},
        checks=checks, downstream=decision,
    )
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n")
    print("Downstream use:", decision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    main(args.assets, args.out)
