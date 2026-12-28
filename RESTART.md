# Does sharing the approach prevent endpoint drift?

28 December 2026 · [Protocol](RESTART-DESIGN.md) · [Code](restart.py) · [72 paths](results/restart_paths.csv) · [Paired comparisons](results/restart.csv)

**Only briefly.** With the exact same pre-contact state, changing the integration step produces at most 2.039 mm of XY disagreement at the comparison just after the second loaded support. By 2,400 ms, 13 of the 36 pairs exceed 5 mm. Differences acquired before the plate also matter. Changing the approach while keeping the subsequent step fixed produces 19 endpoint disagreements above 5 mm.

## What was held constant?

Each of the 18 [native cases](CONTACT.md) combines one of three exposed starts, a rigid, fast or slow support and one of two motor force schedules. At the last full policy boundary before either native trajectory could touch the plate (480–620 ms), save both approach states including the delay queue, actuator history, solver and policy state. Resume each at 2.5 and 1.25 ms with unchanged command 6 and 67.5 g payload. The 36 unmodified trajectories reproduce the original hashes. All 72 continuations reproduce exactly in reverse execution order.

The four resulting paths give two comparisons at fixed history and two at fixed continuation step. Every path has a second sustained support. For each case the early comparison uses the first common tick containing or following the latest of its four second onsets. The 5 mm distance is descriptive at that early tick. Only the original full screen can qualify a trajectory.

| Factor varied | Above 5 mm at second support | Largest early gap | Above 5 mm at end | Largest final gap |
| --- | ---: | ---: | ---: | ---: |
| Continuation step, same approach | 0/36 | 2.039 mm | 13/36 | 14.013 mm |
| Approach history, same continuation step | 8/36 | 6.742 mm | 19/36 | 24.855 mm |

Counts share paths and starts. They are paired diagnostics, with no inference about failure probabilities. On rigid ground alone, 3/12 continuation comparisons and 5/12 approach comparisons exceed 5 mm at the endpoint. Deformation of the plate is therefore unnecessary for some failures. The two changes of foot order among 18 cases occur on the first start with original timing on fast and slow supports. Both follow the approach history at either continuation step.

## Why the native comparison can hide sensitivity

On rigid ground with original motor timing and start 20261222, the two complete native walks end 4.947 mm apart. Starting from the fine approach, changing only the continuation step gives a 12.269 mm difference. Both histories can change how a later perturbation propagates. The vector difference of differences compares the two continuation effects before taking the norm. Its median over 18 cases is 0.287 mm at the early tick and 3.977 mm at the end. Seven endpoint interactions exceed 5 mm. The two columns of failure counts cannot be added or used to assign a percentage of blame.

**Next engineering test.** Replay the post-boundary motion with a recorded policy output sequence versus ordinary feedback. Preserve the motor loop and physical timestep variation. Include both donor resolutions and rigid controls. Demand identical native replays before interpreting the cross-step runs. This will test how much policy feedback amplifies the remaining error. It cannot alone identify a solver fault.

Use the [pinned environment](SCENARIOS.md) and run `bash verify_restart.sh ../microduck-assets`. The offline test `python -m unittest test_contact.Contact.test_paired_restart` recomputes all distances from archived coordinates and verifies the native hashes. No defaults, study data permissions or acceptance criteria changed.
