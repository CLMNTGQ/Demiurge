# 0003. Isolate the friction correction in a guarded motor adapter

Recorded 27 December 2026 · [Implementation reviewed](https://github.com/CLMNTGQ/Demiurge/commit/942d4ecf9f9c2b094932aaeabd59d75d23fe5cdc)

## Status

Accepted for engineering comparisons. The reference controller remains reproducible. Downstream use is on hold.

## Context

On the floating-base robot, the base occupies six velocity coordinates. The pinned BAM update looks up friction rows by joint ID. The row labels refer to velocity coordinates, so a valid integer can silently identify the wrong hinge. Changing the installed package in place would also alter historical replay. A constant offset would depend on this specific joint layout.

## Decision

Keep the original controller and the [DOF adapter](../friction_index.py) side by side. Require an explicit `friction_index` of `legacy` or `dof` in the [scenario](../scenario.py). Preserve the choice in the manifest. Compare runs with the same mapping and force schedule unless that factor is the intervention.

The adapter checks the pinned update's selector pattern and verifies the actuator mapping against `jnt_dofadr`. It substitutes the DOF indices only for that update and restores the joint indices even on failure. The cached position, velocity and control mappings stay intact. Independently project the DOF friction rows through the transposed constraint Jacobian and check the resulting motor budget and damping. Run with Python assertions enabled. Retain the sampling decision in [ADR-0002](0002-force-sampling.md).

## Consequences

The [archived torque checks](../results/friction_loads.csv) show zero maximum discrepancy for both projection and budget. This establishes the indexing check for these trials. The [crossing checks](../REFRESH.md) still fail on some starts. Preserve historical banks under their original mapping. A BAM update, different joint layout or changed selector requires another review and a fresh projection check before reuse. Never substitute legacy output silently.

[Original decision](0001-simulator-boundary.md) · [Audit and reproduction](../FRICTION-INDEX.md) · [Independent Jacobian and mapping tests](../test_motor_sync.py) · [Scenario tests](../test_scenario.py)
