# ADR-0010 · Keep controller clocks independent of physics refinement

Engineering · First recorded 29 December 2026 · Reviewed 30 December 2026

## Context

Counting integration steps as motor events or elapsed contact time would change control frequency and contact classification when the integration grid changes.

## Decision

Hold the 50 Hz policy, 200 Hz motor loop, delay sequence and force sampling schedule fixed across physics grids. Use physical duration for hysteresis and onset. Record the integration schedule alongside the trace hash. Restrict mixed-grid paths and actuator diagnostics to the evaluator.

## Consequences and review

Refinement can then isolate numerical effects while preserving the control schedule. Revalidate clock alignment, delay and native trace replay whenever the integrator or event sampler changes.

## Evidence

[Single-interval protocol](../propagation/DESIGN.md) · [Propagation checks](../propagation/README.md) · [Early policy replay](../prefix23/README.md)

Original records · [ADR-0010](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0010-switch-one-motor-interval.md)
