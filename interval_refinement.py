"""One-interval approach contact interventions on private copies of the live model."""
import argparse
import copy
import csv
import math
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing_check import same, write
from fork_drift import ROOT, STEPS, change_resolution
from friction_index import DofIndexedDuck
from interval import START, integrate, sample
from refinement import STEPS as GRID

MODES = ("native", "no_right", "no_contacts")


def private_model(robot, mode):
    if mode not in MODES:
        raise ValueError(mode)
    sim = copy.copy(robot)
    sim.m = copy.copy(robot.m)
    if mode == "no_contacts":
        sim.m.opt.disableflags |= mj.mjtDisableBit.mjDSBL_CONTACT.value
    if mode == "no_right":
        right = sim.feet[1]
        sim.m.geom_contype[right] = sim.m.geom_conaffinity[right] = 0
    return sim


def interval(sim, dt, mode):
    sim.dt = sim.m.opt.timestep = dt
    sim.substeps = round(.005/dt)
    sim.rate = -math.expm1(-dt/sim.tau)
    d, foot = sim.d, sim.feet[1]
    t0 = d.time
    rows, first = [], None
    for i in range(sim.substeps):
        old = sim.z
        sim._apply()
        mj.mj_step(sim.m, d)
        sim.r += sim.rate * (0.5 * (old + sim.z) - sim.r)
        if mode == "no_contacts":
            assert d.ncon == 0
        assert sim.pad not in d.contact.geom
        for c in d.contact:
            if foot in c.geom:
                assert mode == "native" and sim.approach in c.geom
        rows.append(sample(sim))
        np.testing.assert_array_equal(rows[-1][1], d.ctrl[sim.motor.act_indexes])
        if first is None and rows[-1][0][0, 1] > 0:
            first = i*dt*1000
    assert abs(d.time - t0 - .005) < 1e-9 and not d.warning.number.any()
    state = integrate(sim, rows)
    assert all(np.isfinite(v).all() for v in state.values())
    state["qpos"] = d.qpos.copy()
    state["qvel"] = d.qvel.copy()
    return state, first


def contrast(a, b):
    return dict(dv_mm_s=1000*np.linalg.norm(a["velocity"] - b["velocity"]),
                dxy_mm=1000*np.linalg.norm(a["xy"] - b["xy"]),
                impulse_gap_Ns=np.linalg.norm(a["impulse"]-b["impulse"]))


def grid(robot, key, reference):
    live_q, live_v = robot.d.qpos.copy(), robot.d.qvel.copy()
    time, dt = robot.d.time, robot.m.opt.timestep
    details, contrasts = [], []
    expected = {}
    for reverse in (False, True):
        for mode in (MODES[::-1] if reverse else MODES):
            sim = private_model(robot, mode)
            for h in (GRID[::-1] if reverse else GRID):
                sim.d = copy.copy(robot.d)
                sim.r = robot.r
                data, first = interval(sim, h, mode)
                if reverse:
                    same(data, expected[mode, h][0])
                    assert first == expected[mode, h][1]
                    continue
                expected[mode, h] = data, first
                np.testing.assert_allclose(data["applied"], expected["native", GRID[0]][0]["applied"],
                                           rtol=0, atol=1e-12)
                v = data["velocity"]*1000
                x, y = data["xy"]*1000
                details.append(dict(**key, mode=mode, step_ms=h*1000, first_right_offset_ms=first,
                                    left_Ns=data["impulse"][0], right_Ns=data["impulse"][1],
                                    vx_mm_s=v[0], vy_mm_s=v[1], vz_mm_s=v[2], x_mm=x, y_mm=y))
    for mode in MODES:
        for i, (h, k) in enumerate(zip(GRID, GRID[1:])):
            stats = contrast(expected[mode,h][0], expected[mode,k][0])
            if not i and mode == "native":
                for name, old, ratio in (("dv_mm_s", "local_velocity_SI", 1000),
                                         ("dxy_mm", "local_xy_SI", 1000),
                                         ("impulse_gap_Ns", "local_impulse_SI", 1)):
                    np.testing.assert_allclose(stats[name], float(reference[old])*ratio,
                                               atol=1e-12, rtol=1e-8)
            contrasts.append(dict(**key, mode=mode, coarse_ms=h*1000, fine_ms=k*1000, **stats))
    np.testing.assert_array_equal(live_q, robot.d.qpos)
    np.testing.assert_array_equal(live_v, robot.d.qvel)
    assert robot.d.time == time and robot.m.opt.timestep == dt
    return details, contrasts, expected["native", dt][0]


class Refinement(DofIndexedDuck):
    record = False

    def _dof_update(self):
        super()._dof_update()
        if not self.record:
            return
        now = self.motor_count * 5
        if now not in (START, START+5):
            return
        key = dict(**self.key, start_ms=now)
        ref = self.history[tuple(key.values())]
        details, contrasts, self.expected = grid(self, key, ref)
        self.details.extend(details)
        self.contrasts.extend(contrasts)

    def _contacts(self):
        raw = super()._contacts()
        if self.record and self.motor_count in (START//5+1, START//5+2):
            if (self.d.time-self.t0)*1000 > self.motor_count*5 - 1e-6:
                np.testing.assert_array_equal(self.d.qpos, self.expected["qpos"])
                np.testing.assert_array_equal(self.d.qvel, self.expected["qvel"])
                self.checked += 1
        return raw


def run(assets, out):
    with (ROOT / "results/interval_examples.csv").open() as f:
        history = {(r["surface"], float(r["origin_ms"]), float(r["walk_ms"]), int(r["start_ms"])): r
                   for r in csv.DictReader(f)}
    details, contrasts = [], []
    for surface in ("slow", "rigid"):
        for origin in STEPS:
            robot = Refinement(assets, dt=origin, rigid=surface=="rigid")
            robot.reset(tau=.8)
            robot.advance(6, START//20)
            robot.approach = robot.m.geom("start").id
            robot.vel = int(robot.m.joint("trunk_base_freejoint").dofadr[0])
            robot.history, robot.details, robot.contrasts = history, details, contrasts
            snap = robot.snapshot()
            for step in STEPS:
                change_resolution(robot, origin)
                robot.restore(snap)
                change_resolution(robot, step)
                robot.key = dict(surface=surface, origin_ms=origin*1000, walk_ms=step*1000)
                robot.checked, robot.record = 0, True
                robot._tick()
                robot.record = False
                assert robot.checked == 2 and not robot.d.warning.number.any()
            print(surface, origin*1000, "ms verified", flush=True)
    assert len(details) == 192 and len(contrasts) == 144
    out.mkdir(exist_ok=True, parents=True)
    write(out / "interval_interventions.csv", details)
    write(out / "interval_refinement.csv", contrasts)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    run(args.assets, args.out)
