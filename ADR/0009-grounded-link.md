# 9. Preserve the local force when locking the second mass

29 December 2026 · Accepted for engineering · [Checks](../mode_test/README.md)

## Context

Removing a link changes the primary spring and damper as well as removing the moving coordinate. The existing oscillator grid cannot isolate these two effects.

## Decision

Add an isolated runner with schema `demiurge/grounded-link-1`. Eliminate the second coordinate in the locked condition and retain the same local spring and damping. With a mobile mass, vary its grounding stiffness separately. Cross both configurations with the threshold switch. Keep all existing fixtures unchanged. Export the primary trace separately from case parameters and diagnostics. All exports are exposed engineering data for offline validation.

## Consequences

The fixed endpoint exerts a reaction. Locking does not conserve the energy of the released system. Grounding stiffness changes amplitude and timing together. Reject the extension on drift, replay mismatch, failed controls or loss of the original overlap. Walking qualification remains separate.
