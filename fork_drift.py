"""Measure incremental time-step drift from identical mid-walk snapshots."""

import argparse
import csv
import math
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing import Duck
from crossing_check import same, trace_digest, write

STEPS = (0.0025, 0.00125)
FLOORS = (("rigid", 0.8), ("fast", 0.08), ("slow", 0.8))
ROOT = Path(__file__).resolve().parent


class Observer(Duck):
    """Add read-only instrumentation of approach contacts during a suffix."""

    approach = None

    def _contacts(self):
        if self.approach is not None:
            forces = np.zeros(2)
            result = np.empty(6)
            for i, contact in enumerate(self.d.contact):
                a, b = contact.geom
                if self.start_geom not in (a, b) or abs(contact.frame[2]) < 0.9:
                    continue
                foot = a if b == self.start_geom else b
                if foot in self.feet:
                    mj.mj_contactForce(self.m, self.d, i, result)
                    forces[self.feet.index(foot)] += result[0]
            self.approach.append(forces)
        return super()._contacts()


def change_resolution(robot, dt):
    assert dt in STEPS
    robot.m.opt.timestep = robot.dt = dt
    robot.substeps = round(0.005 / dt)
    assert math.isclose(robot.substeps * dt, 0.005)
    robot.rate = -math.expm1(-dt / robot.tau) if robot.tau else 0.0


def check_clocks(robot, counters):
    tick, motors, steps, time = counters
    n = robot.tick - tick
    assert robot.motor_count - motors == 4 * n
    assert robot.physics_count - steps == 4 * n * robot.substeps
    assert abs(robot.d.time - time - n * 0.02) < 1e-9
    assert abs(robot.d.time - robot.t0 - 0.02 * robot.tick) < 1e-9
    assert not robot.d.warning.number.any()


def suffix(robot, snap, native, dt):
    """Reuse the exact saved state without rescaling its past integration count."""
    change_resolution(robot, native)
    robot.restore(snap)
    counters = robot.tick, robot.motor_count, robot.physics_count, robot.d.time
    assert robot.physics_count == robot.motor_count * robot.substeps
    assert robot.tick > 0 and robot.motor_count == 4 * robot.tick
    assert np.array_equal(robot.observe(), robot.initial_reading)
    assert np.array_equal(robot.d.qpos, snap["data"].qpos)
    assert np.array_equal(robot.d.qvel, snap["data"].qvel)
    change_resolution(robot, dt)

    # Duck.advance uses an absolute counter appropriate to constant-step runs.
    # Here only the new interval uses the selected resolution. Keep motor and
    # gait control exactly as in Duck._tick, retaining the command at the fork.
    robot.approach = []
    pos, sensors, raw, angle, feet, alignment = [], [], [], [], [], []
    while robot.tick < 120:
        block = robot._tick()
        check_clocks(robot, counters)
        raw.append(block)
        d = robot.d
        pos.append((d.xpos[robot.root, :2] - robot.start) @ robot.basis)
        feet.append(((d.geom_xpos[robot.feet, :2] - robot.start) @ robot.basis)[:, 1])
        heading = d.xmat[robot.root, [0, 3]] @ robot.basis
        angle.append(math.degrees(math.atan2(heading[1], heading[0])))
        sensors.append(robot.observe())
        alignment.append(min(d.xmat[robot.root, 8], block[:, 8].min()))
    approach = np.array(robot.approach).reshape(len(pos), 4 * robot.substeps, 2)
    robot.approach = None
    data = dict(
        xy=np.array(pos), feet=np.array(feet), yaw=np.array(angle),
        sensors=np.array(sensors), raw=np.array(raw), approach=approach,
        upright=np.array(alignment), cmd=np.tile(robot.p.command[:3], (len(pos), 1)),
        tick=np.arange(counters[0] + 1, 121),
    )
    assert all(np.isfinite(v).all() for v in data.values())
    return data


def values(run, n, dt):
    force = run["raw"][:n, :, 2:4].sum(axis=(0, 1)) * dt
    slip = run["raw"][:n, :, 4:6].sum(axis=(0, 1)) * dt * 1000
    start = run["approach"][:n].sum(axis=(0, 1)) * dt
    return dict(
        x_mm=run["xy"][n-1, 0]*1000, y_mm=run["xy"][n-1, 1]*1000,
        yaw_deg=run["yaw"][n-1], left_y_mm=run["feet"][n-1, 0]*1000,
        right_y_mm=run["feet"][n-1, 1]*1000,
        left_target_Ns=force[0], right_target_Ns=force[1],
        left_start_Ns=start[0], right_start_Ns=start[1],
        left_target_slip_mm=slip[0], right_target_slip_mm=slip[1],
        minimum_alignment=run["upright"][:n].min(),
    )


def compare(key, runs, raw_rows, pairs):
    separation = np.linalg.norm((runs[0]["xy"] - runs[1]["xy"])*1000, axis=1)
    for n in (1, 5, 20, len(separation)):
        row = dict(**key, elapsed_ms=n * 20)
        a, b = [values(r, n, dt) for r, dt in zip(runs, STEPS, strict=True)]
        for dt, branch in zip(STEPS, (a, b), strict=True):
            raw_rows.append(dict(**row, step_ms=dt*1000, motor_updates=4*n,
                                 physics_calls=round(n*0.02/dt), **branch))
        diff = {k: a[k] - b[k] for k in a if k != "minimum_alignment"}
        diff["yaw_deg"] = math.remainder(diff["yaw_deg"], 360.0)
        over = np.flatnonzero(separation[:n] > 5)
        pairs.append(dict(
            **row, drift_mm=separation[n-1], max_drift_mm=separation[:n].max(),
            first_over_5mm_elapsed_ms=int(over[0]+1)*20 if len(over) else None, **diff,
        ))


def measure(assets):
    with (ROOT / "results/crossing/trials.csv").open() as f:
        archive = {(r["condition"], float(r["dt_ms"])): r["sha256"] for r in csv.DictReader(f)}
    raw_rows, pairs = [], []
    for floor, tau in FLOORS:
        for native in STEPS:
            robot = Observer(assets, native, rigid=floor == "rigid")
            robot.start_geom = robot.m.geom("start").id
            robot.reset(tau=tau)
            launch = robot.snapshot()
            full = robot.advance(6, 120)
            assert trace_digest(full) == archive[floor, 1000 * native]
            pre = int(np.flatnonzero(full["raw"][:, :, 0].any(axis=1))[0])
            assert 0 < pre < 50
            for event, tick in [("before_touch", pre), ("decision", 50)]:
                change_resolution(robot, native)
                robot.restore(launch)
                prefix = robot.advance(6, tick)
                same(prefix, {k: v[:tick] for k, v in full.items()})
                if event == "before_touch":
                    assert robot.pad not in robot.d.contact.geom
                robot.initial_reading = robot.observe()
                snap = robot.snapshot()
                branches = {}
                for dt in (*STEPS, *reversed(STEPS)):
                    run = suffix(robot, snap, native, dt)
                    if dt == native:
                        same({k: v[tick:] for k, v in full.items()}, {k: run[k] for k in full})
                    if dt in branches:
                        same(branches[dt], run)
                    branches[dt] = run
                key = dict(floor=floor, origin_ms=native*1000, event=event, fork_tick=tick)
                compare(key, [branches[dt] for dt in STEPS], raw_rows, pairs)
        print(f"{floor} passed trace, timing and order checks.", flush=True)
    return raw_rows, pairs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    observations, differences = measure(args.assets)
    args.out.mkdir(exist_ok=True, parents=True)
    write(args.out / "fork_observations.csv", observations)
    write(args.out / "fork_differences.csv", differences)
