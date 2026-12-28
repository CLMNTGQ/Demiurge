# 7. Keep alternative contact formulations separate from the reference

28 December 2026 · Accepted for engineering · Elliptic replacement rejected

## Context

Lateral drift appears even on [continuous rigid ground](../LATERAL-SEAM.md). A change in friction cone could alter both integration sensitivity and the physical response of compliant contact. Substituting it silently would break the interpretation of earlier trajectories.

## Decision

Keep the original pyramidal cone and the [guarded friction adapter](0003-friction-adapter.md) as the engineering reference. A candidate must use its own model from before settling onward, preserve its own clocks and replay checks, and report same-step differences from the reference. Never mix donor or comparison trajectories across contact formulations in the qualification count. Keep the alternative in a standalone runner with an explicit initial-option assertion. No simulator interface change.

## Consequences

The [elliptic candidate](../LOCAL14.md) passed 0/9. Archive the failure. No wider branch bank or study release. The next intervention isolates propagation of a single interval's perturbation at fixed subsequent step and live feedback, before any other contact parameter is changed.
