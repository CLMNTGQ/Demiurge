"""Generate and verify evaluator-only MicroDuck branches at the 1 s decision boundary."""
from __future__ import annotations

import argparse
import json
import math
import platform
import tempfile
from pathlib import Path

import mujoco as mj
import numpy as np
import onnxruntime as ort
import yaml

from crossing import Duck, S
from crossing_assets import SOURCES, digest
from friction_index import DofIndexedDuck
from crossing_check import events, join, same, trace_digest, write

ROOT = Path(__file__).resolve().parent
FORK, TOTAL = 50, 120
SOURCES_USED = ("bench.py", "crossing.py", "crossing_assets.py", "crossing_check.py",
                "environment.yaml", "scenario.py", "motor_sync.py", "friction_index.py",
                "requirements.txt", "requirements-crossing.txt")


def require(ok, problem):
    if not ok:
        raise ValueError(problem)


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def valid_command(cmd):
    return cmd == "hold" or (type(cmd) is int and 0 <= cmd < 8)


def validate(cfg):
    """Reject ambiguous units, hidden changes to the decision clock and unhandled fields."""
    require(isinstance(cfg, dict) and set(cfg) == {
        "schema", "seed", "friction_index", "payload_kg", "physics_dt_s", "surfaces", "prefixes", "suffixes"
    } and cfg["schema"] in ("demiurge/scenario-1", "demiurge/scenario-2"), "Invalid scenario schema")
    require(cfg["friction_index"] in ("dof", "legacy"), "Choose the friction mapping explicitly")
    require(type(cfg["seed"]) is int and 0 <= cfg["seed"] < 2**32, "Invalid reset seed")
    require(number(cfg["payload_kg"]) and cfg["payload_kg"] >= 0, "Invalid payload")
    require(cfg["physics_dt_s"] in S["sensitivity_dt_s"], "Unsupported physics step")
    for group in ("surfaces", "prefixes", "suffixes"):
        xs = cfg[group]
        require(isinstance(xs, list) and xs and
                len({json.dumps(x, sort_keys=True) for x in xs}) == len(xs),
                "Need unique entries in " + group)
    for surface in cfg["surfaces"]:
        require(isinstance(surface, dict) and type(surface.get("rigid")) is bool,
                "Surface must declare rigid")
        if surface["rigid"]:
            require(len(surface) == 1, "Rigid surface cannot take plate parameters")
        elif "linear_stiffness_N_m" in surface:
            k = surface["linear_stiffness_N_m"]
            require(cfg["schema"] == "demiurge/scenario-2" and len(surface)==2
                    and type(k) is int and k in (900,1500), "Invalid linear reference")
        else:
            require(set(surface) in ({"rigid", "tau_s", "gap_m"},
                                     {"rigid", "tau_s", "gap_m", "rest_s"}), "Invalid surface fields")
            for key in ("tau_s", "gap_m"):
                v = surface[key]
                require(v is None or (number(v) and v > 0), "Invalid " + key)
            if "rest_s" in surface:
                require(surface["tau_s"] is not None and number(surface["rest_s"])
                        and surface["rest_s"] >= 0, "Invalid loading history")
    for plan in cfg["prefixes"]:
        require(isinstance(plan, list) and all(
            isinstance(part, list) and len(part) == 2 and valid_command(part[0])
            and type(part[1]) is int and part[1] > 0 for part in plan), "Invalid command plan")
        require(sum(n for _, n in plan) == FORK, "Prefix must end at 50 ticks")
    require(all(map(valid_command, cfg["suffixes"])), "Invalid suffix")
    return cfg


def observations(trace, *, masked):
    """Separate the packet for a correction from the full diagnostic record."""
    require(type(masked) is bool, "Explicit boolean mask required")
    if masked:
        return None
    require(np.array_equal(trace["tick"][:FORK], np.arange(1, FORK + 1)), "Invalid prefix clock")
    out = {}
    for key, width in (("cmd", 3), ("sensors", 20)):
        x = trace[key][:FORK].copy()
        require(x.shape == (FORK, width) and np.isfinite(x).all(), "Bad prefix " + key)
        x.setflags(write=False)
        out[key] = x
    return out


def fork(robot, plan, suffixes):
    """Evaluator only. Use one snapshot for all suffixes and restore it on exit."""
    require(robot.tick == 0, "Reset the robot before the prefix")
    prefix = robot.advance(*plan[0])
    for part in plan[1:]:
        prefix = join(prefix, robot.advance(*part))
    require(robot.tick == FORK, "Incorrect decision time")
    decision = robot.snapshot()
    packet = observations(prefix, masked=False)
    branches = {}
    try:
        for action in suffixes:
            robot.restore(decision)
            trace = join(prefix, robot.advance(action, TOTAL - FORK))
            same(packet, observations(trace, masked=False))
            require(np.array_equal(trace["tick"], np.arange(1, TOTAL + 1)), "Invalid trace clock")
            branches[action] = trace
        for action in reversed(suffixes):
            robot.restore(decision)
            same(branches[action], join(prefix, robot.advance(action, TOTAL - FORK)))
    finally:
        robot.restore(decision)
    return branches


def build_scene(cfg, i, assets):
    validate(cfg)
    world = cfg["surfaces"][i]
    engine = DofIndexedDuck if cfg["friction_index"] == "dof" else Duck
    robot = engine(assets, cfg["physics_dt_s"], rigid=world["rigid"])
    options = dict(seed=cfg["seed"], payload=cfg["payload_kg"])
    if "linear_stiffness_N_m" in world:
        robot.m.jnt_stiffness[robot.m.joint("compression").id] = world["linear_stiffness_N_m"]
        options.update(tau=None, gap=None)
    elif not world["rigid"]:
        options.update(tau=world["tau_s"],gap=world["gap_m"],rest=world.get("rest_s"))
    return robot, options


def generate(cfg, assets, folder):
    """Keep provenance, ground truth, future sensors and all summaries with the evaluator."""
    dt = cfg["physics_dt_s"]
    reports, branches, before_touch = [], {}, {}
    for i, world in enumerate(cfg["surfaces"]):
        robot, options = build_scene(cfg,i,assets)
        for j, plan in enumerate(cfg["prefixes"]):
            robot.reset(**options)
            launch = robot.snapshot()
            traces = fork(robot, plan, cfg["suffixes"])
            if len(plan) == 1 and plan[0][0] in traces:
                robot.restore(launch)
                same(traces[plan[0][0]], robot.advance(plan[0][0], TOTAL))
            for k, (action, trace) in enumerate(traces.items()):
                # Compare the public prefix before the earliest contact in either world.
                hits = np.where(trace["raw"][:FORK, :, 0].any(1))[0]
                n = int(hits[0]) if len(hits) else FORK
                if not world["rigid"] and "rest_s" not in world:
                    prior, stop = before_touch.setdefault(j, (observations(trace, masked=False), n))
                    for key in prior:
                        stop_at = min(n, stop)
                        np.testing.assert_array_equal(prior[key][:stop_at], trace[key][:stop_at])
                name = f"trace-{len(reports):04d}.npz"
                np.savez_compressed(folder / name, **trace)
                with np.load(folder / name, allow_pickle=False) as read:
                    same(trace, dict(read))
                branches[name] = dict(file_sha256=digest(folder / name), trace_sha256=trace_digest(trace),
                                      surface=i, prefix=j, suffix=k)
                reports.append(dict(file=name, surface=i, prefix=j, command=action,
                                    contact_by_tick_50=int(n < FORK), footfalls=len(events(trace, dt)),
                                    x_mm=1000 * trace["xy"][-1, 0], y_mm=1000 * trace["xy"][-1, 1],
                                    min_alignment=trace["upright"].min()))
    write(folder / "trials.csv", reports)
    return dict(schema="demiurge/branches-1", downstream="hold", split="diagnostic-only",
                clocks=dict(fork=FORK, total=TOTAL, policy_hz=50, motor_hz=200,
                            physics_steps_per_motor=round(.005/dt)),
                units="SI, launch-frame xy, end-of-tick sensors, summary coordinates in mm",
                versions=dict(python=platform.python_version(), numpy=np.__version__,
                              mujoco=mj.__version__, onnxruntime=ort.__version__),
                sources={f: digest(ROOT / f) for f in SOURCES_USED},
                assets={f: v[1] for f, v in SOURCES.items()}, scenario=cfg, traces=branches,
                trials_sha256=digest(folder / "trials.csv"))


def run(spec, assets, out, *, dt=None):
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    cfg = validate(yaml.safe_load(spec.read_text(encoding="utf-8")))
    if dt is not None:
        cfg = validate(dict(cfg, physics_dt_s=dt))
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp) / "pack"
        folder.mkdir()
        result = generate(cfg, assets, folder)
        (folder / "manifest.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
        folder.rename(out)
    print(f"{len(result['traces'])} verified branches. Diagnostic use only.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("spec", type=Path)
    p.add_argument("--assets", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--dt", type=float, choices=S["sensitivity_dt_s"], help="override physics step (s)")
    args = p.parse_args()
    run(args.spec, args.assets, args.out, dt=args.dt)
