"""Exploratory time-step audit. See REFINEMENT.md for scope and interpretation."""

import argparse
import csv
import math
from pathlib import Path

import numpy as np

from crossing import Duck

STEPS = (0.0025, 0.00125, 0.000625, 0.0003125)
TIMES = (20, 40, 50, 80, 120)


def set_step(robot, dt):
    """Use only at reset or immediately after restoring the launch boundary."""
    assert dt in STEPS and robot.tick == 0
    robot.m.opt.timestep = robot.dt = dt
    robot.substeps = round(0.005 / dt)
    assert math.isclose(robot.substeps * dt, 0.005)
    robot.rate = -math.expm1(-dt / robot.tau) if robot.tau else 0.0


def first(mask):
    return int(np.argmax(mask)) + 1 if np.any(mask) else None


def measure(assets):
    for rigid in (True, False):
        for label, tau in ([("rigid", 0.8)] if rigid else [("fast", 0.08), ("slow", 0.8)]):
            robot = Duck(assets, STEPS[0], rigid)
            robot.reset(tau=tau)
            launch = robot.snapshot()
            common = robot.advance(6, 120)
            for prep in ("own", "same"):
                walks = []
                for dt in STEPS:
                    robot.restore(launch)
                    set_step(robot, dt)
                    if prep == "own":
                        robot.reset(tau=tau)
                    trial = robot.advance(6, 120)
                    if dt == STEPS[0]:
                        for key, value in trial.items():
                            np.testing.assert_array_equal(value, common[key])
                    walks.append(trial)
                for i, j in [(0, 1), (1, 2), (2, 3), (0, 3)]:
                    a, b = walks[i], walks[j]
                    delta = (a["xy"] - b["xy"]) * 1000
                    drift = np.linalg.norm(delta, axis=1)
                    yield dict(
                        floor=label, settlement=prep,
                        coarse_ms=STEPS[i]*1000, fine_ms=STEPS[j]*1000,
                        coarse_touch_tick=first(a["raw"][:, :, 0].any(1)),
                        fine_touch_tick=first(b["raw"][:, :, 0].any(1)),
                        first_over_5mm_tick=first(drift > 5),
                        **{f"drift_{t*20}ms_mm": round(drift[t-1], 6) for t in TIMES},
                        terminal_dx_mm=round(delta[-1, 0], 6),
                        terminal_dy_mm=round(delta[-1, 1], 6),
                    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rows = list(measure(args.assets))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
