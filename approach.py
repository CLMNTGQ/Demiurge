"""Measure foot kinematics before any plate contact and replay matched late restarts."""
import argparse
import csv
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing_check import events, same, trace_digest, write
from fork_drift import FLOORS, ROOT, STEPS, change_resolution, check_clocks
from friction_index import DofIndexedDuck
from crossing import COMMANDS

TIMES = (0, 10, 20, 23)
FORKS = (0, 20, 23)


def marker(robot, vertex):
    """Fixed right-sole point and instantaneous leading edge in world coordinates."""
    m, d = robot.m, robot.d
    foot = robot.feet[1]
    mesh = m.geom_dataid[foot]
    start, n = m.mesh_vertadr[mesh], m.mesh_vertnum[mesh]
    verts = m.mesh_vert[start:start+n].astype(float)
    xyz = verts @ d.geom_xmat[foot].reshape(3, 3).T + d.geom_xpos[foot]
    if vertex is None:
        vertex = int(np.argmax(xyz[:, 0]))
    point = xyz[vertex].copy()
    speed = np.empty(6)
    mj.mj_objectVelocity(m, d, mj.mjtObj.mjOBJ_GEOM, foot, speed, 0)
    velocity = speed[3:] + np.cross(speed[:3], point - d.geom_xpos[foot])
    jac = np.empty((3, m.nv))
    mj.mj_jac(m, d, jac, None, point, m.geom_bodyid[foot])
    np.testing.assert_allclose(velocity, jac @ d.qvel, atol=1e-10, rtol=0.)
    return vertex, 1000 * np.r_[point, velocity, xyz[:, 0].max()]


def support(trace, dt):
    # The prefix had no target contact, hence no unfinished target-support event.
    offset = int(trace["tick"][0]-1)*20
    return next((offset + i * dt * 1000 for i, _, side in events(trace, dt)
                 if side == 1 and offset + i * dt * 1000 < 700), None)


def digest(prefix, part):
    if prefix is None:
        return trace_digest(part)
    # Concatenate in chronological order without reshaping samples to a new clock.
    return trace_digest({k: np.concatenate([prefix[k].ravel(), part[k].ravel()]) for k in part})


def walk(robot, snap, native, step, vertex):
    change_resolution(robot, native)
    robot.restore(snap)
    change_resolution(robot, step)
    start = robot.tick
    assert start in FORKS and robot.pad not in robot.d.contact.geom
    counters = start, robot.motor_count, robot.physics_count, robot.d.time
    assert counters[1] == 4 * start and counters[2] == counters[1] * round(.005 / native)
    robot.p.vel_cmd[:] = COMMANDS[6]
    robot.p._update_command()
    rows, signals = [], []
    while True:
        if robot.tick in TIMES:
            assert robot.pad not in robot.d.contact.geom
            rows.append(marker(robot, vertex)[1])
        if robot.tick == 120:
            break
        raw = robot._tick()
        if robot.tick <= TIMES[-1]:
            assert not raw[:, 0].any()
        check_clocks(robot, counters)
        d = robot.d
        xy = (d.xpos[robot.root, :2] - robot.start) @ robot.basis
        up = min(d.xmat[robot.root, 8], raw[:, 8].min())
        signals.append((raw, xy, robot.observe(), up, robot.p.command[:3].copy()))
    trace = {key: np.stack(v) for key, v in zip(("raw", "xy", "sensors", "upright", "cmd"),
                                                zip(*signals), strict=True)}
    trace["tick"] = np.arange(start+1, 121)
    assert all(np.isfinite(v).all() for v in trace.values())
    return trace, np.array(rows)


def run(assets, out):
    with (ROOT / "results/seam.csv").open() as f:
        previous = {(r["floor"], float(r["origin_ms"]), float(r["walk_ms"])): r["sha256"]
                    for r in csv.DictReader(f)}
    vertex = None
    samples, pairs = [], []
    for floor, tau in FLOORS:
        for native in STEPS:
            robot = DofIndexedDuck(assets, dt=native, rigid=floor == "rigid")
            robot.reset(tau=tau)
            if vertex is None:
                vertex = marker(robot, None)[0]
            launch = robot.snapshot()
            for at in FORKS:
                change_resolution(robot, native)
                robot.restore(launch)
                prefix = robot.advance(6, at) if at else None
                if at:
                    assert not prefix["raw"][:, :, 0].any()
                snap = robot.snapshot()
                branches = {}
                for dt in STEPS + STEPS[::-1]:
                    tr, data = walk(robot, snap, native, dt, vertex)
                    if dt in branches:
                        same(tr, branches[dt][0])
                        np.testing.assert_array_equal(data, branches[dt][1])
                    else:
                        branches[dt] = tr, data
                        if at == 0 or dt == native:
                            assert digest(prefix, tr) == previous[floor, native*1000, dt*1000]
                        if not at:
                            for tick, (x, y, z, vx, vy, vz, edge) in zip(TIMES, data, strict=True):
                                samples.append(dict(surface=floor, origin_ms=native*1000,
                                    walk_ms=dt*1000, t_ms=20*tick, vertex=vertex, x_mm=x, y_mm=y,
                                    z_mm=z, vx_mm_s=vx, vy_mm_s=vy, vz_mm_s=vz, leading_x_mm=edge))
                (a, va), (b, vb) = (branches[dt] for dt in STEPS)
                np.testing.assert_array_equal(va[0], vb[0])
                t1, t2 = (support(t, h) for t, h in zip((a, b), STEPS, strict=True))
                diff = va[-1] - vb[-1]
                pairs.append(dict(surface=floor, origin_ms=native*1000, restart_ms=at*20,
                    marker_at_460_mm=np.linalg.norm(diff[:3]),
                    speed_vector_at_460_mm_s=np.linalg.norm(diff[3:6]),
                    coarse_right_ms=t1, fine_right_ms=t2,
                    changed=int((t1 is None) != (t2 is None)),
                    terminal_mm=np.linalg.norm(a["xy"][-1] - b["xy"][-1])*1000,
                    coarse_sha256=digest(prefix, a), fine_sha256=digest(prefix, b)))
            print(floor, native*1000, "ms verified", flush=True)
    assert len(samples) == 48 and len(pairs) == 18
    out.mkdir(parents=True, exist_ok=True)
    write(out / "approach.csv", samples)
    write(out / "restarts.csv", pairs)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    opt = cli.parse_args()
    run(opt.assets, opt.out)
