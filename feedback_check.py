"""Shared high-level action sequences. Evaluator intervention only."""

import argparse
import csv
from pathlib import Path

import numpy as np

from crossing import Duck
from crossing_check import same
from refinement import STEPS, set_step


def record(robot, launch, dt):
    robot.restore(launch)
    set_step(robot, dt)
    actions = []
    infer = robot.p.infer

    def log_action():
        a = infer()
        actions.append(a.copy())
        return a

    robot.p.infer = log_action
    try:
        run = robot.advance(6, 120)
    finally:
        robot.p.infer = infer
    assert len(actions) == 120
    return run, actions


def play(robot, launch, dt, actions):
    robot.restore(launch)
    set_step(robot, dt)
    infer = robot.p.infer

    def recorded_action():
        a = actions[robot.tick]
        robot.p.last_action = a.copy()
        return a.copy()

    robot.p.infer = recorded_action
    try:
        return robot.advance(6, 120)
    finally:
        robot.p.infer = infer


def rows(assets):
    steps = STEPS[:2]
    for name, tau in [("rigid", 0.8), ("fast", 0.08), ("slow", 0.8)]:
        robot = Duck(assets, steps[0], rigid=name == "rigid")
        robot.reset(tau=tau)
        launch = robot.snapshot()
        originals = [record(robot, launch, dt) for dt in steps]
        pairs = {"live": [r for r, _ in originals]}
        for i, (reference, actions) in enumerate(originals):
            pair = [play(robot, launch, dt, actions) for dt in steps]
            same(reference, pair[i])
            pairs[f"recorded_{steps[i]*1000:g}ms"] = pair
        for label, (a, b) in pairs.items():
            drift = np.linalg.norm((a["xy"] - b["xy"])*1000, axis=1)
            yield dict(floor=name, policy=label, min_alignment=round(float(min(
                a["upright"].min(), b["upright"].min())), 7),
                **{f"drift_{t*20}ms_mm": round(drift[t-1], 6) for t in (20, 40, 50, 80, 120)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    data = list(rows(args.assets))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=data[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
