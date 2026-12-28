# When do control and contact first disagree?

28 December 2026 · Engineering follow-up to [bounded playback](SHORT-REPLAY.md). The inversion on the rigid reference is known. The following path-level diagnosis is specified before running the new instrumentation. Evaluator use only. No change of scene, step, action, event rule or study release.

## Fixed comparisons

Use all nine coarse pre-contact snapshots for command 6, 67.5 g, the original motor schedule, the three [exposed starts](REFRESH-DESIGN.md) and rigid, fast and slow supports. Reproduce the 2.5 ms live donor, 1.25 ms live recipient and 1.25 ms recipient with the donor's first five policy outputs followed by live feedback. Require all 27 archived hashes, clocks (50 Hz policy, 200 Hz motor), eligibility of the pre-contact states and preserved delay queues. Replay the five outputs at their own resolution and require exact equality including the new logs. Abort on any discrepancy.

Compare the two live paths, then compare the two fine paths. The first pair changes integration step. The second keeps the step fixed while withholding policy corrections for 100 ms. A change in the second pair can include a delayed response to a past difference. Never attribute all discrepancies in a trajectory to whichever column changes first.

## Time and measurements

Use absolute milliseconds from launch. At each common 5 ms boundary record the policy output, delayed target, projected friction force consumed by the motor, new friction budget and commanded torque. Log the first physics solve in each interval for applied actuator torque and the normal force on each foot on approach and target. Compare geometry pair sets in this same solve, independent of contact enumeration and multiplicity. Also compare the end-of-interval joint velocities. Mark end measurements at +5 ms. The commanded torque and applied actuator torque are different quantities. The first force sample is a solver result at the interval's start state. The original force sampling used by the motor can retain a previous substep's derived forces.

For each field log the first absolute component difference exceeding the [existing numerical guard](interval.py) of 1e-12 in SI units, the largest component at that first disagreement and the peak discrepancy. Contact set disagreement is binary. Keep fields with no difference. If the delayed target differs before any downstream motor difference on the equal-step paths, the playback can explain those motor differences. If live paths differ before targets diverge, policy output divergence is unnecessary for that initial discrepancy.

At every native substep retain the two target-foot top normal forces for the known rigid inversion at seed 20261222, from restart through the later second onset plus 20 ms. Reconstruct first and second supports with the existing 1 N for 10 ms and 0.5 N release for 20 ms rule. Compare first high runs and their duration, interruption and impulse. Check whether a changed order reflects suppression of an early loaded run rather than reversal of first physical touch. Do not select a new threshold. Preserve failures and label a missing event explicitly. No attribution of solver or actuator error without independent isolation.
