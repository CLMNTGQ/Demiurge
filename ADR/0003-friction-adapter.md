# ADR-0003 · Isolate the friction correction behind an explicit adapter

Engineering · First recorded 27 December 2026 · Reviewed 30 December 2026

## Context

BAM indexes friction by joint ID, but the constrained coordinates use velocity indices. A hard-coded offset depends on the robot layout. Patching the installed controller in place would change historical replay.

## Decision

Retain the legacy controller alongside a guarded adapter that resolves each actuator through MuJoCo DOF addresses. Require an explicit legacy or DOF selection in the scenario and record it in the manifest. Restore the original mapping after each call, including failure paths. Keep force sampling independent.

## Consequences and review

The original runs remain reproducible. Compare like mappings unless the mapping itself is under test. Recheck the selector and the independent torque projection after any controller or joint-layout change. Fail on mismatch.

## Evidence

[Friction audit](../FRICTION-INDEX.md) · [Adapter](../friction_index.py) · [Projection tests](../test_motor_sync.py)

Original records · [ADR-0003](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0003-friction-adapter.md)
