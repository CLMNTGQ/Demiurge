"""Cross corrected BAM friction indexing with intermediate force refreshes."""
import argparse
import copy
import csv
import json
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing import SEED
from crossing_assets import SOURCES, digest
from crossing_check import fork_test, record, screen, write
from friction_index import DofIndexedDuck
from motor_sync import ROOT, WORLDS, first_touch

STARTS = (SEED, 62027101, 62027102)


class FreshDofDuck(DofIndexedDuck):
    def reset(self, **config):
        self.refreshes = 0
        super().reset(**config)
        self.refreshes = 0

    def _dof_update(self):
        if self.motor_count % 4 == 0:
            # At the policy boundary the derived quantities are already current.
            return super()._dof_update()
        live = self.d
        assert self.motor.mujoco_data is live
        self._apply()
        current = copy.copy(live)
        mj.mj_forward(self.m, current)
        assert current.time == live.time and not current.warning.number.any()
        assert np.array_equal(current.qpos, live.qpos) and np.array_equal(current.qvel, live.qvel)
        self.d = self.motor.mujoco_data = current
        try:
            super()._dof_update()
            live.ctrl[:] = current.ctrl
            self.refreshes += 1
        finally:
            self.d = self.motor.mujoco_data = live


def run(assets, out):
    with (ROOT / "results/friction_trials.csv").open() as f:
        previous = {(r["condition"], float(r["dt_ms"])): r["sha256"] for r in csv.DictReader(f)}
    trials, gates, events = [], [], []
    for seed in STARTS:
        for cls, arm in [(DofIndexedDuck, "original"), (FreshDofDuck, "refresh")]:
            rows = []
            key = dict(seed=seed, sampling=arm)
            for dt in ((.005,) if seed == SEED else ()) + (.0025, .00125):
                for worlds in (WORLDS[:1], WORLDS[1:]):
                    robot = cls(assets, dt=dt, rigid=len(worlds) == 1)
                    traces = {}
                    for floor, tau in worlds:
                        robot.reset(seed=seed, tau=tau)
                        trace = traces[floor] = robot.advance(6, 120)
                        contacts = []
                        record(floor, robot, trace, 0., rows, contacts)
                        row = rows[-1]
                        if seed == SEED and arm == "original":
                            assert row["sha256"] == previous[floor, dt*1000]
                        assert robot.motor_count == len(robot.audit) == 480
                        count = getattr(robot, "refreshes", 0)
                        assert count == (360 if arm == "refresh" else 0)
                        trials.append(dict(**key, refreshes=count, **row))
                        events.extend(dict(**key, **hit) for hit in contacts)
                    for floor, tau in reversed(worlds):
                        robot.reset(seed=seed, tau=tau)
                        fork_test(robot, traces[floor])
                    if len(worlds) == 2:
                        n = min(map(first_touch, traces.values()))
                        assert n > 0
                        for field in ("cmd", "sensors"):
                            np.testing.assert_array_equal(traces["fast"][field][:n],
                                                          traces["slow"][field][:n])
                print(seed, arm, dt*1000, "ms exact", flush=True)
            gates.extend(dict(**key, **gate) for gate in screen(rows))
    assert len(trials) == 42 and len(gates) == 18
    out.mkdir(exist_ok=True, parents=True)
    for name, records in [("trials", trials), ("screen", gates), ("contacts", events)]:
        write(out / ("refresh_" + name + ".csv"), records)
    files = ("REFRESH-DESIGN.md", "refresh.py", "crossing.py", "bench.py", "friction_index.py",
             "motor_sync.py", "crossing_check.py", "environment.yaml", "crossing_assets.py",
             "results/friction_trials.csv", "requirements-crossing.txt", "requirements.txt")
    manifest = dict(schema="demiurge/refresh-1", access="evaluator only", starts=STARTS,
                    lineage="engineering only, exposed reference first", units="SI, summaries mm and ms",
                    clocks=dict(policy_hz=50, motor_hz=200, fork_tick=50, end_tick=120),
                    versions=dict(mujoco=mj.__version__, numpy=np.__version__),
                    assets={n: h for n, (_, h) in SOURCES.items()},
                    inputs={f: digest(ROOT / f) for f in files},
                    outputs={p.name: digest(p) for p in sorted(out.glob("refresh_*.csv"))},
                    replay="exact", public_precontact="equal", release=False)
    (out / "refresh_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    opt = cli.parse_args()
    run(opt.assets, opt.out)
