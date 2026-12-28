# Separating actuator integration from contact sampling

28 December 2026 · [Isolation design](ISOLATION-DESIGN.md) · [Refinement design](GRID-DESIGN.md) · [Earlier timing check](FIRST-DIVERGENCE.md)

**A smaller integration step reduces local errors without making whole walks uniformly reproducible.** On the finest comparison four of nine walks pass. The largest endpoint shift is 41.07 mm. Keep the original defaults and the engineering hold.

## What changes during the first 5 ms?

On the three rigid starts at both native resolutions, we reproduced all six archived trajectories. Each provides the boundary state, motor targets and 22 local windows. The following comparisons isolate different mechanisms. Their errors cannot be added to reconstruct a walking error.

**Actuators.** Replay 100 ms of delayed commands on 15 uncoupled hinges. Keep the robot's instantaneous diagonal inertia and shared supply drop. Omit external load and limits. Both arms reproduce the robot's first requested torques. Without friction, the end velocity in the first interval agrees across steps to within 4 × 10⁻¹⁵ rad/s. Position still differs because semi-implicit Euler advances position using the new velocity. With constant acceleration a, interval length T and step h, the excess over the exact position is aTh/2. The runner verifies this identity. Once the actuator reads the changed position, subsequent torques can differ even without contact.

| Steps (ms) | First position gap without friction (mrad) | First speed gap with friction (rad/s) | Peak torque gap with friction (N m) |
| --- | ---: | ---: | ---: |
| 2.5 / 1.25 | 0.4320 | 0.001940 | 0.001972 |
| 1.25 / 0.625 | 0.2160 | 0.000734 | 0.000781 |
| 0.625 / 0.3125 | 0.1080 | 0.000380 | 0.000403 |

Maxima over six initial states and all drives. [All hinge results](results/isolation/drives.csv)

**Contacts.** At each of the 132 motor windows, replay exactly the same prescribed states at all four solver steps. At coincident states, every recorded top-contact normal force component agrees exactly. Integrating a different subset of instants still changes impulse. Independent integration from the same boundary also changes the poses, velocities and contacts. The private native integrations reproduce all live joint positions and velocities exactly.

| Steps (ms) | Imposed motion, max impulse gap (N s) | Free motion, max impulse gap (N s) | Free motion, max pelvis velocity gap (mm/s) |
| --- | ---: | ---: | ---: |
| 2.5 / 1.25 | 0.025305 | 0.025171 | 21.642 |
| 1.25 / 0.625 | 0.012365 | 0.011308 | 9.408 |
| 0.625 / 0.3125 | 0.001355 | 0.001328 | 0.930 |

The maxima can come from different windows. On the 1.25 ms history for start 62027101 at 680–685 ms, the first pair has 0.024108 N s discrepancy under imposed motion and 0.025171 N s under free motion. Sampling alone is sufficient to create a substantial local impulse difference here. The dense trajectory remains an approximation. [All contact windows](results/isolation/contacts.csv) · [Runner](isolation.py)

## Does local refinement transfer to the whole walk?

Command 6, 67.5 g, corrected DOF mapping, original force timing and independently settled walks. All 36 trials reproduce under reset and reverse branch replay. The 18 original digests match. Every comparison uses the [same five criteria](REFRESH-DESIGN.md). Counts of failures can overlap. No peak compression or alignment failure occurred.

| Steps (ms) | Pass / 9 | Order failures | Timing failures | XY failures | Median / worst XY (mm) | Resolved floor effects / 3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2.5 / 1.25 | 2 | 2 | 4 | 5 | 6.75 / 20.32 | 0 |
| 1.25 / 0.625 | 0 | 2 | 7 | 8 | 12.16 / 16.96 | 1 |
| 0.625 / 0.3125 | 4 | 0 | 4 | 4 | 4.56 / 41.07 | 3 |
| 2.5 / 0.3125 | 3 | 0 | 2 | 6 | 8.71 / 26.99 | 1 |

The finest pair preserves positive fast-minus-slow forward displacement on all three starts. Yet on start 62027102 the fast and slow XY errors reach 41.07 and 37.00 mm. A relative effect can survive cancellation of a common drift. It cannot certify either absolute trajectory. Neither finer pair qualifies. Keep the 2.5 / 1.25 ms result visible. The [refreshed motor schedule](REFRESH.md) is a different experiment.

[Trials](results/grid/runs.csv) · [All criteria](results/grid/gates.csv) · [Signed effects](results/grid/effects.csv) · [Runner](grid_check.py)

## Follow-up on the two finest steps

The [crossed launch experiment](LAUNCH.md) restores both settled launches at the two finest steps and compares the resulting changes on all surfaces. Large errors persist with shared launches and with a fixed walking step.

After [asset setup](SCENARIOS.md), run `bash verify_mechanics.sh ../microduck-assets` for these tables and the [reference diagnostics](BODY.md). Run `python -m unittest -v test_isolation` for offline checks.
