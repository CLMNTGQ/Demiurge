# 5. Separate guided contact from walking qualification

28 December 2026 · Accepted for engineering · [Checks](../LADDER.md)

## Context

The [walker](../CONTACT.md) changes its path under integration refinement. Replaying a full policy sequence across steps also changes stability. The existing prescribed-force plate bypasses the compressive contact. It cannot isolate how mass, joint compliance and contact affect the plate together.

## Decision

Maintain two small, asset-free MuJoCo models in [ladder.py](../ladder.py). Both transmit force through a spherical foot. Level 1 has one guided mass. Level 2 distributes the same mass between a guided trunk and two sprung links with a foot. Run the initial impact and the [smooth ramp](../ramp.py) separately. Keep the existing walker, scenario schema, clocks, motor mapping and default configuration unchanged.

Expose SI inputs in code and explicitly labelled engineering units in CSV. Keep true deformation, preparation, force and event times in evaluator files. A consuming study may pin the tables by content hash. No study imports, controller training or privileged features enter the simulator. The impact manifest records its parent, all input hashes needed to reproduce the fixture and the three output tables. The repository checksums also cover the ramp, tests and protocols.

## Consequences

These fixtures let us reject explanations that require a moving policy or a particular joint configuration. They lack walking, horizontal slip and calibrated anatomy. Exact deterministic replay tests reproducibility. A walker release still requires all original qualification checks on the full robot. Neither bench changes those thresholds.
