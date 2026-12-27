"""Single-start engineering screen for synchronized motor force samples."""
import argparse
import copy
import csv
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing import Duck, S
from crossing_check import fork_test, record, screen, trace_digest, write

ROOT = Path(__file__).resolve().parent
WORLDS = (("rigid", 0.8), ("fast", 0.08), ("slow", 0.8))


class SynchronizedDuck(Duck):
    """Keep the original controller and clocks, sampling dynamics on a scratch copy."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        assert self.motor.model.load_dependent
        self.original_update = self.motor.update
        self.motor.update = self._synchronized_update

    def reset(self, **kwargs):
        self.samples = []
        super().reset(**kwargs)
        self.samples.clear()  # Report the 120 walking ticks only.

    def _synchronized_update(self):
        live = self.d
        assert self.motor.mujoco_data is live
        if self.motor_count % 4 == 0:
            # At the policy boundary reset or _tick already ran mj_forward.
            self.original_update()
            return
        self._apply()  # Same force applied at the upcoming mj_step, with current r.
        fresh = copy.copy(live)
        mj.mj_forward(self.m, fresh)
        assert fresh.time == live.time and not fresh.warning.number.any()
        assert np.array_equal(fresh.qpos, live.qpos) and np.array_equal(fresh.qvel, live.qvel)
        ids = self.motor.dof_indexes
        self.samples.append(np.stack([(fresh.qfrc_bias - live.qfrc_bias)[ids],
                                      (fresh.qfrc_constraint - live.qfrc_constraint)[ids]]))
        self.motor.mujoco_data = fresh
        try:
            self.original_update()  # Writes BAM state and the shared model as usual.
            live.ctrl[:] = fresh.ctrl
        finally:
            self.motor.mujoco_data = live


def first_touch(trace):
    hits = np.flatnonzero(trace["raw"][:, :, 0].any(axis=1))
    return int(hits[0]) if hits.size else 120


def diagnostics(robot, trace, label, reference):
    delta = np.stack(robot.samples)
    assert delta.shape == (360, 2, 15) and np.isfinite(delta).all()
    return dict(condition=label, dt_ms=1000 * robot.dt, refreshes=len(delta),
                bias_rms_Nm=np.sqrt(np.mean(delta[:, 0]**2)),
                constraint_rms_Nm=np.sqrt(np.mean(delta[:, 1]**2)),
                precontact_ticks=first_touch(trace), baseline_sha256=reference)


def inspect_mapping(assets, out):
    """Post hoc inspection on the unchanged rigid reset. No controller edits."""
    robot = Duck(assets, dt=0.0025, rigid=True)
    robot.reset()
    d = robot.d
    mask = d.efc_type == mj.mjtConstraint.mjCNSTR_FRICTION_DOF.value
    labels = d.efc_id[mask]
    forces = d.efc_force[mask]
    rows = []
    for joint, dof in zip(robot.motor.joint_indexes, robot.motor.dof_indexes, strict=True):
        assert robot.m.jnt_dofadr[joint] == dof
        rows.append(dict(joint_name=robot.m.joint(joint).name, joint_id=joint, dof_id=dof,
                         rows_by_joint=int((labels == joint).sum()),
                         rows_by_dof=int((labels == dof).sum()),
                         joint_lookup_Nm=forces[labels == joint].sum(),
                         dof_lookup_Nm=forces[labels == dof].sum()))
    out.mkdir(exist_ok=True, parents=True)
    write(out / "motor_mapping.csv", rows)


def run_screen(assets, out, candidate_type, measure, prefix):
    """Run one isolated adapter against all pinned cold-start reference digests."""
    with (ROOT / "results/crossing/trials.csv").open() as stream:
        old = {(r["condition"], float(r["dt_ms"])): r["sha256"]
               for r in csv.DictReader(stream)}
    out.mkdir(exist_ok=True, parents=True)
    rows, contacts, checks = [], [], []
    for group in (WORLDS[:1], WORLDS[1:]):
        rigid = len(group) == 1
        for dt in S["sensitivity_dt_s"]:
            baseline = Duck(assets, dt=dt, rigid=rigid)
            candidate = candidate_type(assets, dt=dt, rigid=rigid)
            traces = {}
            for name, tau in group:
                baseline.reset(tau=tau)
                reference = trace_digest(baseline.advance(6, 120))
                assert reference == old[name, 1000 * dt]
                candidate.reset(tau=tau)
                trace = traces[name] = candidate.advance(6, 120)
                record(name, candidate, trace, 0.0, rows, contacts)
                checks.append(measure(candidate, trace, name, reference))

            for name, tau in reversed(group):
                candidate.reset(tau=tau)
                fork_test(candidate, traces[name])
            if not rigid:
                n = min(map(first_touch, traces.values()))
                assert n > 0
                for field in ("cmd", "sensors"):
                    np.testing.assert_array_equal(traces["fast"][field][:n],
                                                  traces["slow"][field][:n])
            print(list(traces), 1000 * dt, "ms baseline and candidate replay verified",
                  flush=True)
    gates = screen(rows)
    for name, data in [("trials", rows), ("footfalls", contacts),
                       ("loads", checks), ("convergence", gates)]:
        write(out / f"{prefix}_{name}.csv", data)
    for gate in gates:
        print(gate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--mapping-only", action="store_true",
                        help="Inspect friction labels on the unmodified reset only.")
    args = parser.parse_args()
    if args.mapping_only:
        inspect_mapping(args.assets, args.out)
    else:
        run_screen(args.assets, args.out, SynchronizedDuck, diagnostics, "motor")
