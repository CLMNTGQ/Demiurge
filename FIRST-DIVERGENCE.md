# When does the motor response diverge?

28 December 2026 · [Protocol](FIRST-DIVERGENCE-DESIGN.md) · [First differences](results/first_divergence/first.csv) · [Path hashes and support events](results/first_divergence/paths.csv)

**The first motor interval already separates the two live paths.** In all nine comparisons, joint velocity, friction, motor torque and the normal load on the approach first differ at the 5 ms boundary. The first different policy output arrives at 20 ms. The two paths therefore diverge while following the same initial policy output and before a load difference appears on the target.

## Two comparisons from the same restart

For each of three exposed starts and three surfaces, restore the original 2.5 ms pre-contact snapshot for command 6. Compare live control at 2.5 and 1.25 ms. Then hold the step at 1.25 ms and compare live control with [100 ms of replay](SHORT-REPLAY.md) from the coarse donor followed by live control. The table shows the earliest disagreement at common motor boundaries, in ms after restart. Ranges span the nine histories.

| Measurement | Change step, both live | Keep fine step, replay versus live |
| --- | ---: | ---: |
| Policy output | 20 | 20 |
| Delayed target | 35–45 | 35–45 |
| Commanded and applied motor torques | 5 | 35–45 |
| End-of-interval joint velocities | 5 | 40–50 |
| Projected friction and new friction budget | 5 | 40–50 |
| Approach normal force | 5 | 35–45 |
| Target normal force | 20–170 | 35–170 |
| Set of contacting geometry pairs | 200–740 | 205–1,105 |

Forces refer to the first solve in each 5 ms interval. A force can change with the same geometry pairs. The friction values read by the motor can come from different preceding substep phases. The first-difference guard is numerical. It cannot establish a material effect or isolate the error of either component. The equal-step control first differs in torque at the same boundary as the delayed target. Joint velocity and friction then differ one motor interval later.

## Why did the detected support order change?

The rigid case at seed 20261222 starts replay at 480 ms. **Both fine trajectories touch the target with the right foot first at 648.75 ms and with the left foot at 703.75 ms.** The event detector requires at least 1 N continuously for 10 ms. Replaying the first five policy outputs shortens the right foot's first run above that force to seven 1.25 ms samples. The eighth sample is zero. That run misses the duration criterion by one sample.

| Path | First right touch (ms) | First right run ≥1 N (ms) | Duration (ms) | Impulse during run (N s) | First two qualifying onsets (ms) |
| --- | ---: | ---: | ---: | ---: | --- |
| Coarse live | 650 | 662.50 | 10.00 | 0.01479 | R 662.50, L 705.00 |
| Fine live | 648.75 | 652.50 | 12.50 | 0.01667 | R 652.50, L 703.75 |
| Fine replay | 648.75 | 653.75 | 8.75 | 0.01289 | L 703.75, R 923.75 |

[Native contact samples](results/first_divergence/inversion.csv) distinguish geometry touch from sustained load. The [4.512 mm endpoint discrepancy](results/short/command6.csv) is within the XY tolerance. The separate support-order condition still fails for this intervention. Retain the original thresholds. This known case diagnoses the event change and cannot estimate its prevalence on fresh starts.

## Decision and reproduction

The [isolated mechanical comparison](ISOLATION.md) checks the 5 ms motor response and foot contact separately. Keep command 5 as the [no-contact reference](CONTACT.md). This comparison shares pre-contact states and uses only command 6. Independent settling, numerical qualification and branch stability remain necessary for either study. All 27 hashes match the archived paths. Own-step playback preserves all logs, including delayed targets. The evaluator adds no policy inputs.

After [asset setup](SCENARIOS.md), run `bash verify_first_divergence.sh ../microduck-assets` from the repository root. The [runner](first_divergence.py) checks clocks, replays and hashes. The [offline tests](test_first_divergence.py) reconstruct the first qualifying onsets from the archived substeps with `python -m unittest -v test_first_divergence`.
