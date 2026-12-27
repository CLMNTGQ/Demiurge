"""One-motor-interval perturbations at fixed controls, on both live restart paths."""
import argparse
import copy
import csv
import hashlib
from pathlib import Path

import mujoco as mj
import numpy as np

from approach import digest, walk
from crossing_check import events, same, supports, write
from fork_drift import ROOT, STEPS, change_resolution
from friction_index import DofIndexedDuck, friction_terms

START, END, PERIOD = 460, 1400, 5  # milliseconds after settling
N = (END - START) // PERIOD
CONTACTS = ("start_L", "start_R", "target_L", "target_R")
GUARD = 1e-12
INPUTS = ("policy", "delayed", "load", "ctrl")


def contact_rates(robot):
    """Top normal forces and horizontal slip speeds on two stationary-XY supports."""
    m, d = robot.m, robot.d
    force, speed = np.empty(6), np.empty(6)
    rates = np.zeros((2, 4))
    for k, c in enumerate(d.contact):
        a, b = c.geom
        foot, base = (a, b) if a in robot.feet else (b, a)
        if base not in (robot.approach, robot.pad) or foot not in robot.feet or abs(c.frame[2]) < .9:
            continue
        slot = 2 * int(base == robot.pad) + robot.feet.index(foot)
        mj.mj_contactForce(m, d, k, force)
        mj.mj_objectVelocity(m, d, mj.mjtObj.mjOBJ_GEOM, foot, speed, 0)
        x, y, z = c.pos - d.geom_xpos[foot]
        vx = speed[3] + speed[1]*z - speed[2]*y
        vy = speed[4] + speed[2]*x - speed[0]*z
        rates[0, slot] += force[0]
        rates[1, slot] += force[0] * np.hypot(vx, vy)
    rates[1] /= np.where(rates[0] > 0, rates[0], 1)
    return rates


def sample(robot):
    d = robot.d
    return (contact_rates(robot), d.qfrc_actuator[robot.motor.dof_indexes].copy(),
            robot.pad in d.contact.geom)


def integrate(robot, samples):
    """Use integrated state here, avoiding stale post-step derived Cartesian fields."""
    assert len(samples) == robot.substeps
    d = robot.d
    q = d.qpos[robot.free:robot.free+3]
    v = d.qvel[robot.vel:robot.vel+3]
    rates, torques, hits = zip(*samples)
    impulse, slip = np.sum(rates, axis=0)*robot.dt
    return dict(xy=(q[:2]-robot.start) @ robot.basis,
                velocity=np.r_[v[:2] @ robot.basis, v[2]],
                impulse=impulse, slip=slip, applied=np.mean(torques, axis=0),
                z=np.array(robot.z), hit=np.array(float(any(hits))))


def single(robot, dt):
    """Read the same post-BAM state. Temporarily share the model, never the live data."""
    sim = copy.copy(robot)
    sim.d = copy.copy(robot.d)
    observations = []
    try:
        change_resolution(sim, dt)
        for _ in range(sim.substeps):
            old = sim.z
            sim._apply()
            mj.mj_step(sim.m, sim.d)
            sim.r += sim.rate * (0.5 * (old + sim.z) - sim.r)
            observations.append(sample(sim))
        assert not sim.d.warning.number.any()
        assert abs(sim.d.time-robot.d.time-.005) < 1e-9
        return integrate(sim, observations), sim.d.qpos.copy(), sim.d.qvel.copy(), sim.r
    finally:
        sim.m.opt.timestep = robot.dt


class Instrumented(DofIndexedDuck):
    record = False

    def begin(self, reverse):
        self.approach = self.m.geom("start").id
        self.vel = int(self.m.joint("trunk_base_freejoint").dofadr[0])
        self.frames, self.reverse, self.record = [], reverse, True

    def _dof_update(self):
        if not self.record or len(self.frames) == N:
            return super()._dof_update()
        d, a = self.d, self.motor
        dofs = a.dof_indexes
        projected = friction_terms(self.m, d, a.joint_indexes, dofs)[0]
        load = -d.qfrc_bias[dofs] + d.qfrc_constraint[dofs] - projected
        super()._dof_update()
        self.command = dict(policy=self.p.last_action.copy(), delayed=a.q_target.copy(),
                            load=load, ctrl=d.ctrl[a.act_indexes].copy())
        self.branches = {dt: single(self, dt) for dt in (STEPS[::-1] if self.reverse else STEPS)}
        self.samples = []

    def _contacts(self):
        raw = super()._contacts()
        if self.record and len(self.frames) < N:
            s = sample(self)
            np.testing.assert_allclose(s[0][:, 2:].ravel(), raw[2:], rtol=0, atol=1e-12)
            self.samples.append(s)
            if len(self.samples) == self.substeps:
                data = integrate(self, self.samples)
                expected, q, v, r = self.branches[self.dt]
                same(data, expected)
                np.testing.assert_array_equal(q, self.d.qpos)
                np.testing.assert_array_equal(v, self.d.qvel)
                elapsed = (self.d.time-self.t0)*1000
                assert self.r == r and abs(elapsed - START - PERIOD*(len(self.frames)+1)) < 1e-6
                self.frames.append((self.command | data, *(self.branches[dt][0] for dt in STEPS)))
        return raw

    def archive(self):
        self.record = False
        assert len(self.frames) == N
        paths = []
        for frames in zip(*self.frames):
            values = {key: np.stack([r[key] for r in frames]) for key in frames[0]}
            assert all(np.isfinite(v).all() for v in values.values())
            paths.append(values)
        return paths


def first_change(distance, offset):
    where = np.flatnonzero(distance > GUARD)
    if not len(where):
        return None, None
    i = int(where[0])
    return START + PERIOD*i + offset, distance[i]


def distances(a, b):
    return {k: np.linalg.norm((a[k]-b[k]).reshape(N, -1), axis=1) for k in a if k != "hit"}


def window_peak(values, mask):
    selected = np.flatnonzero(mask)
    if not len(selected):
        return None, None
    i = selected[np.argmax(values[selected])]
    return int(START + PERIOD*(i+1)), values[i] * 1000


def key_time(trace, dt):
    e = supports(events(trace, dt))
    assert len(e) == 2 and START + e[1][1]*dt*1000 <= END
    hits = np.where(trace["raw"].reshape(-1, 9)[:, 0] > 0)[0]
    # The legacy contact bit can include an observation at an interval boundary.
    # Return the containing 5 ms bin, then use a conservative pre-contact subset.
    first_bin = START + PERIOD*(int(hits[0]) // round(.005/dt))
    return dict(first_touch_bin_ms=first_bin, order="".join("LR"[x[2]] for x in e),
                first_on_ms=START + e[0][0]*dt*1000, second_on_ms=START + e[1][0]*dt*1000,
                second_off_ms=START + e[1][1]*dt*1000)


def detail(key, live, delta):
    for i in range(N):
        row = dict(**key, start_ms=START+i*PERIOD, hit=int(live["hit"][i]))
        for field in INPUTS + ("applied",):
            row[field+"_norm"] = np.linalg.norm(live[field][i])
        for name, pos in zip(("x", "y"), live["xy"][i]):
            row[name+"_mm"] = pos*1000
        for name, speed in zip(("vx", "vy", "vz"), live["velocity"][i]):
            row[name+"_mm_s"] = speed*1000
        row["compression_mm"] = live["z"][i]*1000
        for j, shape in enumerate(CONTACTS):
            row[shape+"_Ns"] = live["impulse"][i,j]
            row[shape+"_slip_mm"] = live["slip"][i,j]*1000
        for name in delta:
            row["local_"+name+"_SI"] = delta[name][i]
        yield row


def compare(key, results, table, local, changes):
    live = [results[dt][1][0] for dt in STEPS]
    diff = distances(*live)
    for field, values in diff.items():
        when, magnitude = first_change(values, 0 if field in INPUTS else PERIOD)
        changes.append(dict(**key, field=field, time_ms=when, norm=magnitude,
                            max_norm=values.max()))
    for dt in STEPS:
        trace, (path, a, b), sha = results[dt]
        which = dict(**key, walk_ms=dt*1000)
        delta = distances(a, b)
        assert not delta["applied"].any()
        timing = key_time(trace, dt)
        bins = np.arange(START, END, PERIOD)
        hits = np.flatnonzero((a["hit"] + b["hit"]) > 0)
        onset = min(timing["first_touch_bin_ms"], bins[hits[0]]) if len(hits) else timing["first_touch_bin_ms"]
        pre = bins < onset
        before, vmax = window_peak(delta["velocity"], pre)
        after, wmax = window_peak(delta["velocity"], ~pre)
        at = np.argmax(delta["velocity"])
        local.append(dict(**which, **timing, pre_until_ms=int(onset),
                          initial_dv_mm_s=delta["velocity"][0]*1000,
                          initial_impulse_Ns=delta["impulse"][0],
                          pre_peak_end_ms=before, pre_peak_mm_s=vmax,
                          later_peak_end_ms=after, later_peak_mm_s=wmax,
                          peak_impulse_delta_Ns=delta["impulse"][at],
                          peak_xy_delta_mm=delta["xy"][at]*1000,
                          live_trace_sha256=sha))
        table.extend(detail(which, path, delta))


def run(assets, out):
    with (ROOT / "results/restarts.csv").open() as f:
        baseline = {(r["surface"], float(r["origin_ms"])): r for r in csv.DictReader(f)
                    if r["restart_ms"] == "460"}
    table, local, changes = [], [], []
    with (ROOT / "results/approach.csv").open() as f:
        vertex, = {int(r["vertex"]) for r in csv.DictReader(f)}
    for surface in ("slow", "rigid"):
        for origin in STEPS:
            robot = Instrumented(assets, dt=origin, rigid=surface=="rigid")
            robot.reset(tau=.8)
            prefix = robot.advance(6, START//20)
            assert not prefix["raw"][:, :, 0].any()
            snap = robot.snapshot()
            results = {}
            prior = baseline[surface, origin*1000]
            for dt in STEPS + STEPS[::-1]:
                robot.begin(dt in results)
                trace, _ = walk(robot, snap, origin, dt, vertex)
                paths = robot.archive()
                sha = digest(prefix, trace)
                assert sha == prior["coarse_sha256" if dt == STEPS[0] else "fine_sha256"]
                if dt in results:
                    same(trace, results[dt][0])
                    for p, q in zip(paths, results[dt][1], strict=True):
                        same(p, q)
                else:
                    results[dt] = trace, paths, sha
            compare(dict(surface=surface, origin_ms=origin*1000), results, table, local, changes)
            print(surface, origin*1000, "ms verified", flush=True)
    assert len(table) == N*8
    out.mkdir(exist_ok=True, parents=True)
    write(out / "interval_paths.csv", local)
    write(out / "interval_changes.csv", changes)
    # Compact inspection rows for the start and the first changed control phases.
    selected = [r for r in table if r["start_ms"] in (460, 465, 480, 510)]
    write(out / "interval_examples.csv", selected)
    write(out / "interval_detail.csv", table)
    sha = hashlib.sha256((out/"interval_detail.csv").read_bytes()).hexdigest()
    (out/"interval_detail.sha256").write_text(f"{sha}  interval_detail.csv\n")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    run(args.assets, args.out)
