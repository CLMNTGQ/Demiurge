"""Recheck the first two 5 ms contact intervals on every native engineering start."""
import argparse
import copy
import csv
from pathlib import Path

import numpy as np

from crossing_check import same, trace_digest, write
from fork_drift import ROOT, STEPS
from friction_index import DofIndexedDuck
from interval_refinement import MODES, contrast, interval, private_model
from refresh import FreshDofDuck, STARTS

WINDOW = (460, 465)


def sample_window(robot, now):
    saved = {}
    for reverse in (False, True):
        for mode in (MODES[::-1] if reverse else MODES):
            sim = private_model(robot, mode)
            for dt in (STEPS[::-1] if reverse else STEPS):
                sim.d = copy.copy(robot.d)
                sim.r = robot.r
                data, _ = interval(sim, dt, mode)
                if reverse:
                    same(saved[mode, dt], data)
                else:
                    saved[mode, dt] = data
    values = {}
    for mode in MODES:
        a, b = [saved[mode, dt] for dt in STEPS]
        values[mode+"_mm_s"] = contrast(a, b)["dv_mm_s"]
        if mode == "native":
            values.update(coarse_right_Ns=a["impulse"][1], fine_right_Ns=b["impulse"][1])
    return dict(start_ms=now, **values), saved["native", robot.dt]


class Observer:
    recording = False

    def _dof_update(self):
        super()._dof_update()
        now = self.motor_count * 5
        if self.recording and now in WINDOW:
            row, self.expected = sample_window(self, now)
            self.rows.append(dict(**self.context, **row))

    def _contacts(self):
        data = super()._contacts()
        if self.recording and (self.motor_count-1)*5 in WINDOW:
            if abs(self.d.time-self.t0-self.motor_count*.005) < 1e-9:
                for key in ("qpos", "qvel"):
                    np.testing.assert_array_equal(getattr(self.d, key), self.expected[key])
                self.matches += 1
        return data


class Original(Observer, DofIndexedDuck):
    pass


class Refreshed(Observer, FreshDofDuck):
    pass


def run(assets, out):
    with (ROOT / 'results/refresh_trials.csv').open() as f:
        hashes = {(int(r["seed"]), r["sampling"], r["condition"], float(r["dt_ms"])): r["sha256"]
                  for r in csv.DictReader(f)}
    rows = []
    for arm, cls in [("original", Original), ("refresh", Refreshed)]:
        for target in ("rigid", "slow"):
            for dt in STEPS:
                robot = cls(assets, dt=dt, rigid=target == "rigid")
                robot.approach = robot.m.geom("start").id
                robot.vel = int(robot.m.joint("trunk_base_freejoint").dofadr[0])
                for seed in STARTS:
                    robot.reset(seed=seed, tau=.8)
                    robot.context = dict(seed=seed, sampling=arm, target=target, native_ms=dt*1000)
                    robot.rows, robot.matches, robot.recording = rows, 0, True
                    trace = robot.advance(6, 120)
                    robot.recording = False
                    assert trace_digest(trace) == hashes[seed, arm, target, dt*1000]
                    assert robot.matches == 2
                    assert not trace["raw"].reshape(-1, 9)[:round(.47/dt), 0].any()
                print(arm, target, dt*1000, "ms verified", flush=True)
    assert len(rows) == 48
    out.mkdir(exist_ok=True, parents=True)
    write(out / "window.csv", rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    run(args.assets, args.out)
