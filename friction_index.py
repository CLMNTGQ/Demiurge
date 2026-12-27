"""Audit BAM joint versus DOF friction indexing, with original force timing."""
import argparse
import inspect
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing import Duck
from motor_sync import first_touch, run_screen

TOLERANCE = 1e-12


def friction_terms(m, d, joints, dofs):
    """Project only friction constraints using J.T, independent of row labels."""
    mask = d.efc_type == mj.mjtConstraint.mjCNSTR_FRICTION_DOF.value
    projected = np.zeros(m.nv)
    if mask.any():
        mj.mj_mulJacTVec(m, d, projected, np.where(mask, d.efc_force, 0.0))
    by_label = np.bincount(d.efc_id[mask], weights=d.efc_force[mask],
                           minlength=max(m.nv, m.njnt))
    return projected[dofs], by_label[dofs], by_label[joints]


class DofIndexedDuck(Duck):
    """Engineering adapter for the pinned BAM version, without upstream edits."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_update = self.motor.update
        source = inspect.getsource(self.original_update)
        if source.count("self.joint_indexes") != 1 or "[self.joint_indexes]," not in source:
            raise RuntimeError("Review upstream BAM selector before applying the adapter")
        self.motor.update = self._dof_update

    def reset(self, **kwargs):
        self.audit = []
        super().reset(**kwargs)
        self.audit.clear()  # All updates checked, walking statistics only.

    def _dof_update(self):
        ctrl, d, m = self.motor, self.d, self.m
        assert ctrl.mujoco_data is d
        joints, dofs = ctrl.joint_indexes, ctrl.dof_indexes
        assert np.array_equal(m.jnt_dofadr[joints], dofs)
        projected, mapped, legacy = friction_terms(m, d, joints, dofs)
        discrepancy = np.max(np.abs(mapped - projected))
        assert discrepancy <= TOLERANCE
        load = -d.qfrc_bias[dofs] + d.qfrc_constraint[dofs] - projected
        budget, damping = ctrl.model.compute_frictions(d.qfrc_actuator[dofs], load, d.qvel[dofs])
        # Only the row selector uses joint_indexes in this pinned update. The
        # cached qpos, velocity and control mappings are never reassigned.
        ctrl.joint_indexes = dofs
        try:
            self.original_update()
        finally:
            ctrl.joint_indexes = joints
        residual = np.max(np.abs(budget - m.dof_frictionloss[dofs]))
        assert residual <= TOLERANCE and np.all(m.dof_damping[dofs] == damping)
        self.audit.append((discrepancy, residual, np.max(np.abs(legacy - projected))))


def diagnostics(robot, trace, label, reference):
    results = np.array(robot.audit)
    assert results.shape == (480, 3) and np.isfinite(results).all()
    return dict(condition=label, dt_ms=1000 * robot.dt, updates=len(results),
                projection_max_Nm=results[:, 0].max(), budget_max_Nm=results[:, 1].max(),
                old_lookup_max_Nm=results[:, 2].max(),
                old_lookup_mismatch_updates=int(np.sum(results[:, 2] > TOLERANCE)),
                precontact_ticks=first_touch(trace), baseline_sha256=reference)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    run_screen(args.assets, args.out, DofIndexedDuck, diagnostics, "friction")
