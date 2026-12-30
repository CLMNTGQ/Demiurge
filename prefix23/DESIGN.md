# Does early policy feedback drive the divergence?

29 December 2026 · Cycle 23 engineering protocol before replay · [Baseline 9fa3f39](https://github.com/CLMNTGQ/Demiurge/blob/9fa3f3936d46c455c6e6b1a3af5bc3e4a98a69e9/propagation/README.md) · 2 January engineering review

The previous screen identified 9 of 36 launch-only switches above 5 mm at the endpoint. Here the question is whether the changed policy outputs in the first 100 ms are necessary for the threshold violation on each of those same paths. An alternative is that motor feedback, contacts and later policy adaptation can propagate a small state change even when early commands are held fixed. No model selection, qualification, training or new initial conditions.

## Matched branches

Use all 36 exposed starts × command × grid × plate combinations in the earlier launch-only screen. Keep the 67.5 g payload, commands 2, 5 and 6, original motor timing and corrected friction indexing. Settle separately at each native grid. From the identical full launch snapshot run four branches.

1. Live policy and native integration.
2. Live policy with just the first 5 ms integrated on the other grid, from 0.625 to 0.3125 ms or the reverse. All branches use the native grid after 5 ms.
3. Native integration with the five native policy outputs replayed from the first branch, issued at 0, 20, 40, 60 and 80 ms.
4. The same 5 ms switch with the same five outputs replayed. Keep the physical plant, plate response, command delay queue and 200 Hz motor control live. Restore the policy's last-action memory at every injected command. At 100 ms infer afresh from this branch's own state. The first applied action is already common at launch.

Check the two live trace hashes against archived native and switched traces. Require exact native replay including actions, targets and torques. Check equal targets for the first 20 motor updates under playback, unchanged delay draws, equal observations across plates before the earliest contact, complete clocks, finite traces, no warning and minimum alignment of 0.5. Halt interpretation on failed checks or a fall. The robot's state and all deviations are evaluator-only data.

## Reporting rule

Keep every path. Record switched minus native shifts under each schedule, measured in the common launch frame at 20, 100, 400 and 2,400 ms. Include XY norm, signed forward and lateral components, lateral velocity, contact order, first touch and support times, delay identity, policy, torque command and target changes. Preserve the existing 10 ms loaded and 20 ms release rule. Report paired live versus playback counts above 5 mm, including new failures and recoveries, by command and launch. The bound is strict for this diagnostic. If a violation remains on a previously failing path, early policy response is unnecessary for that violation. If replay creates new failures, do not claim a general stabilizing effect. Differences below 5 mm still matter for material contrasts. Do not equate early replay with suppressing all feedback or infer sufficiency for independent walks.
