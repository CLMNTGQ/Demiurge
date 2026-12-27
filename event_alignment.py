"""First new loaded support after tick 50, with matched clock controls."""
import argparse
import csv
from itertools import combinations, product
from pathlib import Path

import numpy as np

from action_drift import ACTIONS, FLOORS, ROOT, STEPS, Observer, correction
from crossing_check import footfalls, same, trace_digest, write

UNIT = 0.00125  # seconds
BASE = 96  # +120 ms, in units of 1.25 ms
METHODS = ("event", "matched", "fixed_120", "detrended", "fixed_400", "fixed_1400")


class OnsetRecorder(Observer):
    sampled = None

    def _contacts(self):
        # The contact solver and xpos use the beginning of the integration step.
        if self.sampled is not None:
            self.sampled.append(self.d.xpos[self.root, :2].copy())
        return super()._contacts()


def support(prefix, before_step, suffix, after_step):
    """Expand coarse force intervals on a common time axis, preserving hysteresis."""
    previous = np.repeat(prefix, before_step, axis=0)
    past = footfalls(previous, UNIT)
    now = footfalls(np.vstack([previous, np.repeat(suffix, after_step, axis=0)]), UNIT)
    new = [(t-len(previous), s) for t, _, s in now if t >= len(previous)]
    if not new:
        return None, None, "missing"
    time, side = new[0]
    if (not past or (len(past) > 1 and past[-1][0] == past[-2][0])
            or (len(new) > 1 and new[1][0] == time)):
        return time, side, "ambiguous"
    return time, side, "valid" if past[-1][2] != side else "repeated"


def archive(name):
    with (ROOT / "results" / name).open() as f:
        return list(csv.DictReader(f))


def replay(assets):
    digests = {(r["condition"], float(r["dt_ms"])): r["sha256"]
               for r in archive("crossing/trials.csv")}
    endpoints = {(r["floor"], float(r["origin_ms"]), float(r["step_ms"]), int(r["action"]),
                  int(r["elapsed_ms"])): np.array([float(r["x_mm"]), float(r["y_mm"])])
                 for r in archive("action_endpoints.csv")}
    data = {}
    for (floor, tau), native in product(FLOORS, STEPS):
        robot = OnsetRecorder(assets, native, rigid=floor == "rigid")
        robot.start_geom = robot.m.geom("start").id
        robot.reset(tau=tau)
        launch = robot.snapshot()
        full = robot.advance(6, 120)
        assert trace_digest(full) == digests[floor, native*1000]
        robot.restore(launch)
        prefix = robot.advance(6, 50)
        same(prefix, {k: v[:50] for k, v in full.items()})
        robot.initial_reading = robot.observe()
        state = robot.snapshot()
        forces = prefix["raw"][..., 2:4].reshape(-1, 2)
        velocity = (prefix["xy"][-1] - prefix["xy"][-2]) / .02  # mm/ms
        order = list(product(STEPS, ACTIONS))
        ref = {}
        for step, action in order + order[::-1]:
            robot.sampled = []
            run = correction(robot, state, native, step, action)
            if step == native and action == 6:
                same({k: v[50:] for k, v in full.items()}, {k: run[k] for k in full})
            xy = (np.array(robot.sampled) - robot.start) @ robot.basis
            robot.sampled = None
            # Verify boundary provenance before using any within-tick positions.
            np.testing.assert_array_equal(xy[::round(.02 / step)],
                                          np.vstack([prefix["xy"][-1], run["xy"][:-1]]))
            path = np.vstack([xy, run["xy"][-1]]) * 1000
            key = floor, native * 1000, step * 1000, action
            stride = round(step / UNIT)
            for ms in (400, 1400):
                np.testing.assert_allclose(path[round(ms / (1000*step))],
                                           endpoints[key + (ms,)], atol=1e-6, rtol=0)
            if key in data:
                same(ref[key], run)
                np.testing.assert_array_equal(data[key]["path"], path)
                continue
            ref[key] = run
            onset, side, status = support(forces, round(native/UNIT),
                                           run["raw"][..., 2:4].reshape(-1, 2), stride)
            assert onset is None or onset % stride == 0
            data[key] = dict(path=path, stride=stride, velocity=velocity, onset=onset,
                             side=side, status=status)
        print(f"{floor}, {native*1000} ms prefix and both suffix orders verified.", flush=True)
    assert len(data) == 96
    return data


def matching_time(items):
    times = [r["onset"] for r in items]
    if None in times:
        return BASE
    return 2*((sum(times) + len(times)) // (2*len(times)))


def valid(items):
    return all(r["status"] == "valid" for r in items) and len({r["side"] for r in items}) == 1


def sample(record, index):
    stride = record["stride"]
    assert index % stride == 0
    return record["path"][index // stride]


def position(record, method, matched):
    if method == "matched":
        return sample(record, matched)
    if method.startswith("fixed_"):
        return sample(record, round(int(method[6:]) / 1.25))
    event = sample(record, record["onset"])
    if method == "event":
        return event
    if method != "detrended":
        raise ValueError(method)
    return event - record["velocity"] * (record["onset"] - BASE) * 1.25


def stable(gap):
    if gap is None:
        return False
    a, b = gap[:, 0]
    return bool(a*b > 0 and min(abs(a), abs(b)) > abs(a-b))


def contrast(items):
    """Ordered as surface × step × action. All terms share one clock in matched."""
    time = matching_time(items)
    vectors = {}
    for method in METHODS:
        if method in ("event", "detrended") and not valid(items):
            vectors[method] = None
            continue
        x = np.array([position(r, method, time) for r in items]).reshape(-1, 2, 2, 2)
        gaps = x[:, :, 0] - x[:, :, 1]
        vectors[method] = gaps[0] if len(gaps) == 1 else gaps[0] - gaps[1]
    return time, vectors


def timing_rows(data):
    for (floor, origin, step, action), r in data.items():
        t = r["onset"]
        other = data[floor, origin, 3.75-step, action]
        shift = abs(t-other["onset"])*1.25 if t is not None and other["onset"] is not None else None
        row = dict(floor=floor, origin_ms=origin, step_ms=step, action=action,
                   onset_ms=None if t is None else t*1.25,
                   foot=None if r["side"] is None else "LR"[r["side"]],
                   status=r["status"], shift_ms=shift,
                   paired_pass=int(valid([r, other]) and shift <= 20),
                   vx_mm_ms=r["velocity"][0], vy_mm_ms=r["velocity"][1])
        for method in ("event", "fixed_120", "detrended"):
            # Missing contact never removes the fixed-time control.
            xy = ([None, None] if t is None and method != "fixed_120"
                  else position(r, method, None))
            row[method+"_x_mm"], row[method+"_y_mm"] = xy
        yield row


def summary(scope, origin, records):
    n = len(records)
    for method in METHODS:
        values = [r[method] for r in records if r[method] is not None]
        signal = drift = None
        if values:
            xy = np.stack(values)
            signal = np.sqrt(np.mean(np.sum(xy**2, axis=-1)))
            drift = np.sqrt(np.mean(np.sum((xy[:, 0] - xy[:, 1])**2, axis=-1)))
        passed = np.array([stable(r[method]) for r in records])
        row = dict(scope=scope, origin_ms=origin, method=method, pairs=n,
                   missing_or_invalid=n-len(values), stable_forward=int(passed.sum()),
                   signal_rms_mm=signal, drift_rms_mm=drift)
        for ref in ("fixed_120", "matched"):
            other = np.array([stable(r[ref]) for r in records])
            row["gained_vs_"+ref] = int((passed & ~other).sum())
            row["lost_vs_"+ref] = int((other & ~passed).sum())
        yield row


def tables(data):
    scores, paired = [], []
    for scope in ("pooled", "fast_minus_slow"):
        groups = [("rigid",), ("fast",), ("slow",)] if scope == "pooled" else [("fast", "slow")]
        combined = []
        for native in (2.5, 1.25):
            chunk = []
            for group, (a, b) in product(groups, combinations(ACTIONS, 2)):
                items = [data[f, native, step, act] for f, step, act in
                         product(group, (2.5, 1.25), (a, b))]
                time, records = contrast(items)
                chunk.append(records)
                xy = records["matched"]
                paired.append(dict(
                    scope=group[0] if len(group) == 1 else scope, origin_ms=native,
                    a=a, b=b, matched_ms=time*1.25,
                    coarse_matched_x_mm=xy[0, 0], coarse_matched_y_mm=xy[0, 1],
                    fine_matched_x_mm=xy[1, 0], fine_matched_y_mm=xy[1, 1],
                    event_valid=int(valid(items)),
                    **{k+"_pass": int(stable(v)) for k, v in records.items()}))
            scores.extend(summary(scope, native, chunk))
            combined.extend(chunk)
        scores.extend(summary(scope, "all", combined))
    return list(timing_rows(data)), paired, scores


def save(data, out):
    out.mkdir(exist_ok=True, parents=True)
    for name, rows in zip(("timing", "pairs", "scores"), tables(data), strict=True):
        write(out / f"event_{name}.csv", rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--assets", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    save(replay(args.assets), args.out)
