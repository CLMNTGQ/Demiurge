# Incremental drift from matched states

22 December 2026 · Development diagnostic after [the refinement study](REFINEMENT.md). This design precedes the new fork outcomes. It keeps the original 5 mm end-to-end rule, the three failures, the single exposed start, the 67.5 g payload, gap and command 6. No policy fitting or ranking.

## Comparison

1. Evaluate rigid ground first. Independently settle at 2.5 ms and 1.25 ms using seed 20261222. Verify each complete 120-tick reference against the published trace digest. Repeat on fast and slow plates only after the rigid integrity checks pass.
2. Within each reference take two policy-boundary snapshots. Use the last boundary before the first interval with target contact, then the end of tick 50. For each boundary, continue from that exact snapshot at both step sizes, with live feedback, identical pending motor commands and identical random state. Report both reference directions because a restart from a coarse trajectory may favour a different answer. Their pre-contact boundaries may differ by one tick.
3. Preserve the true cumulative physics count. Check the additional physics calls, motor calls, policy ticks and elapsed time relative to the stored counters. Adjust only the integrator step, substep count and relaxation update after restore. Keep the saved sensor packet and warm start. Require exact native-step replay, a 1 ns clock tolerance, no warnings and order-invariant suffixes. A failed integrity check stops the experiment.

## Observations

Record cumulative drift at +20, +100 and +400 ms and at the original 2.4 s endpoint. Compare coarse minus fine trunk XY and yaw, left and right foot collision-centre lateral position, target top impulse and integrated slip per foot. Include approach normal impulse so a load transfer across the seam remains visible. Archive both branches and the signed differences. Distances use the launch heading frame. A foot centre need not be in stance. Count the first sampled tick exceeding 5 mm, including trials that recover.

Repeated drift beyond 5 mm from identical snapshots would show that earlier differences are unnecessary for that local divergence. Small initial drift cannot establish endpoint convergence. A short-window change in impulse or heading coinciding with divergence cannot identify its cause. Successful conditional checks cannot replace the original independently settled screen.
