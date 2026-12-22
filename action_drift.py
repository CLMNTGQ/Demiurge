"""Measure whether differences between two corrections cancel integration drift."""

import argparse
import csv
from itertools import product
from pathlib import Path

import numpy as np

from crossing import COMMANDS
from crossing_check import same, trace_digest, write
from fork_drift import FLOORS, ROOT, STEPS, Observer, change_resolution, suffix

TICKS = (20, 70)
ACTIONS = range(8)
I, J = np.triu_indices(8, 1)


def correction(robot, state, native, step, action):
    """Apply a twist exactly as in Duck.advance, then use the mixed-step runner."""
    change_resolution(robot, native)
    robot.restore(state)
    assert robot.tick == 50
    robot.p.vel_cmd[:] = COMMANDS[action]
    robot.p._update_command()
    np.testing.assert_allclose(robot.p.command[:3], COMMANDS[action], atol=1e-7)
    run = suffix(robot, robot.snapshot(), native, step)
    np.testing.assert_array_equal(run["tick"], np.arange(51, 121))
    np.testing.assert_allclose(run["cmd"], np.tile(COMMANDS[action], (70, 1)), atol=1e-7)
    return run


def branches(assets, floor, tau, native, expected):
    robot = Observer(assets, native, rigid=floor == "rigid")
    robot.start_geom = robot.m.geom("start").id
    robot.reset(tau=tau)
    start = robot.snapshot()
    full = robot.advance(6, 120)
    assert trace_digest(full) == expected
    robot.restore(start)
    prefix = robot.advance(6, 50)
    same(prefix, {k: v[:50] for k, v in full.items()})
    robot.initial_reading = robot.observe()
    state = robot.snapshot()

    runs = {}
    order = list(product(STEPS, ACTIONS))
    for step, a in order + order[::-1]:
        run = correction(robot, state, native, step, a)
        if a == 6 and step == native:
            same({k: v[50:] for k, v in full.items()}, {k: run[k] for k in full})
        if (step, a) in runs:
            same(runs[step, a], run)
        else:
            runs[step, a] = run
    return runs


def norm(v):
    return np.linalg.norm(v, axis=-1)


def rms(v):
    return np.sqrt(np.mean(v**2))


def score(x):
    """Shape [snapshots, coarse/fine, action, XY] in mm, all rows equally weighted."""
    if x.ndim != 4 or x.shape[1:] != (2, 8, 2) or not np.isfinite(x).all():
        raise ValueError("Expected finite [N, 2, 8, 2] endpoints")
    e = x[:, 0] - x[:, 1]
    absolute = norm(e)
    common = np.mean(norm(e.mean(axis=1))**2)
    d = x[:, :, I] - x[:, :, J]
    signal = norm(d)
    drift = norm(d[:, 0] - d[:, 1])
    power = np.mean(absolute**2)
    np.testing.assert_allclose(np.mean(drift**2), (16/7)*(power-common), atol=1e-10)
    forward = d[..., 0]
    gap = abs(forward[:, 0] - forward[:, 1])
    stable = (forward[:, 0] * forward[:, 1] > 0) & (np.min(abs(forward), axis=1) > gap)
    return dict(
        actions=absolute.size, pairs=drift.size,
        action_rms_mm=rms(absolute), action_max_mm=absolute.max(),
        actions_over_5mm=int((absolute > 5).sum()),
        contrast_rms_mm=rms(drift), contrast_max_mm=drift.max(),
        contrasts_over_5mm=int((drift > 5).sum()),
        common_share=common/power if power else None,
        signal_rms_mm=rms(signal),
        drift_ge_smaller_signal=int((drift >= signal.min(axis=1)).sum()),
        stable_forward=int(stable.sum()),
    )


def summarize(positions):
    rows = []
    for n in TICKS:
        for floor in [f for f, _ in FLOORS] + ["pooled", "fast_minus_slow"]:
            group = []
            for native in STEPS:
                if floor == "pooled":
                    group.extend(positions[f, native, n] for f, _ in FLOORS)
                    continue
                if floor == "fast_minus_slow":
                    x = positions["fast", native, n] - positions["slow", native, n]
                else:
                    x = positions[floor, native, n]
                rows.append(dict(floor=floor, origin_ms=1000*native,
                                 elapsed_ms=n*20, **score(x[None])))
                group.append(x)
            if floor in ("pooled", "fast_minus_slow"):
                rows.append(dict(floor=floor, origin_ms="all", elapsed_ms=n*20,
                                 **score(np.stack(group))))
    return rows


def measure(assets):
    with (ROOT / "results/crossing/trials.csv").open() as f:
        archive = {(r["condition"], float(r["dt_ms"])): r["sha256"] for r in csv.DictReader(f)}
    observations, positions = [], {}
    for floor, tau in FLOORS:
        for native in STEPS:
            runs = branches(assets, floor, tau, native, archive[floor, 1000*native])
            for n in TICKS:
                x = np.empty((2, 8, 2))
                for i, dt in enumerate(STEPS):
                    for a in ACTIONS:
                        run = runs[dt, a]
                        x[i, a] = run["xy"][n-1] * 1000
                        observations.append(dict(
                            floor=floor, origin_ms=native*1000, elapsed_ms=n*20,
                            step_ms=dt*1000, action=a, x_mm=x[i, a, 0], y_mm=x[i, a, 1],
                            minimum_alignment=run["upright"][:n].min(),
                        ))
                positions[floor, native, n] = x
            print(f"{floor} {native*1000} ms prefix and both suffix orders verified.", flush=True)
    return observations, summarize(positions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    points, scores = measure(args.assets)
    args.out.mkdir(exist_ok=True, parents=True)
    write(args.out / "action_endpoints.csv", points)
    write(args.out / "action_drift.csv", scores)
