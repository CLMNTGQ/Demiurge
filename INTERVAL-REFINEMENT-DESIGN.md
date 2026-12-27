# Which approach contact contributes to the first velocity error?

27 December 2026 · Post hoc engineering follow-up to the [motor interval design](INTERVAL-DESIGN.md). The first run revealed a right sole impulse on the approach at 1.25 ms and none at 2.5 ms during 460–465 ms from the coarser launch. This observation motivated the intervention below.

## Test before the intervention

Reuse both native 460 ms launch states on the slow and rigid targets. On each live continuation (2.5 and 1.25 ms) copy the state immediately after BAM writes the new torque at 460 and 465 ms. For each copy run just 5 ms, with 2.5, 1.25, 0.625 and 0.3125 ms physics steps. Retain the same commanded torque, damping, friction, pose, velocity, solver memory and passive guide update. Inspect all adjacent pairs. Keep the 2.5 versus 1.25 ms comparison primary.

Use three conditions on private copies.

1. Unmodified contact dynamics.
2. Disable the right sole collision geometry only. Verify no remaining right sole contact, no target touch and that the unmodified right sole can only meet the approach in this window. This removes normal and tangential contact together.
3. Disable collision contacts for this interval only, retaining the rest of the physical constraints. Check that the interval contains no contacts.

Record per-foot normal impulse on the approach, first positive right force sample, pelvis velocity vector and XY at interval end. Check mean applied torques against the same-state nominal branch. Replay in reverse order. Verify that both original-step errors match the preceding diagnostic and that the live state never changes in these interventions. Abort on any warning or mismatch.

If suppressing the right contact reduces the velocity gap for the coarser origin in the first interval on both surfaces, the right contact contributes locally. The all-contact suppression measures residual sensitivity in the remaining equations. If differences persist, investigate the remaining support or free-body integration. The second interval and finer origin check scope. Report nonmonotone results and any case in which a suppression increases error.

All suppressions are artificial diagnostics. They can change the loading of the other foot, and the intervals share history. They cannot isolate the normal law from friction or establish a cause of the 2,400 ms drift. Do not select a resolution, change default physics or relax [the crossing screen](CROSSING-DESIGN.md).

**Implementation note before scoring.** A first attempt stopped on a 5.55e−17 N m rounding difference between means of repeated torque values at different sample counts. Check exact equality of every actuator sample with the command and use the 1e−12 guard for comparing averages. The intervention settings and crossing thresholds are unchanged.
