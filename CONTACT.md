# When do two simulations of the same walk diverge?

28 December 2026 · [Protocol](PHASE-DESIGN.md) · [All tables](results/phases/) · [Earlier screen](REFRESH.md)

**Keep the current defaults and withhold the candidate trajectories.** All 18 native comparisons stay within 5 mm of one another before the first possible plate contact. Eleven cross that distance later. In two cases they recover before the endpoint. The 5 mm release criterion still applies at the endpoint. The intermediate comparison helps localize the error.

The [paired restart test](RESTART.md) then held the entire approach fixed. Even with identical pre-contact states, 13/36 pairs finish more than 5 mm apart when only the subsequent integration step changes.

## Gait timing

Command 6, 67.5 g, gap 7.9 mm. Compare steps of 2.5 and 1.25 ms after independent settling. Each motor schedule reuses three engineering starts across rigid, fast and slow supports. Repeated surfaces share an approach. These are engineering cases, with only three distinct starts.

| Force sampling | Largest pre-contact XY drift | First tick above 5 mm | Ever above 5 mm | Above 5 mm at 2,400 ms |
| --- | ---: | ---: | ---: | ---: |
| [Original](results/phases/original_phases.csv) | 2.602 mm | 1,300 ms | 5/9 | 5/9 |
| [Refreshed](results/phases/refresh_phases.csv) | 3.411 mm | 840 ms | 6/9 | 4/9 |

Use the last complete 20 ms tick before either simulation detects any target contact. At that boundary the cumulative target normal impulse is zero. At the tick containing the later second target onset, only two of the 18 cases have crossed 5 mm at that instant. Under refreshed sampling, fast support at 62027101 reaches the threshold at 2,200 ms and ends at 3.327 mm. Slow support at 62027102 crosses at 1,900 ms and ends at 4.168 mm.

A nonzero approach error can propagate through feedback. A late threshold crossing cannot establish that the material caused it. The earliest crossings with refreshed forces occur at 840 ms for all three surfaces on the same start, including rigid ground.

[Original 50 Hz curves](results/phases/original_curves.csv) · [Refreshed 50 Hz curves](results/phases/refresh_curves.csv) · [Implementation](phases.py). Impulses are cumulative N s per sole. Velocity differences are pelvis norms in the respective launch frames. Times are milliseconds after settling.

## What happens at the right-foot contact?

The [288 local forks](results/phases/impulses.csv) hold the motor input fixed on private copies for 460–465 and 465–470 ms. Reversing replay order preserves the outputs. The two target choices have identical [velocity gaps](results/phases/impulse_gaps.csv) before the plate. Counting each once leaves twelve histories across starts, force schedules and native steps. Keeping only right normal contact reduces the larger of the two discrepancies in ten histories, ties in one and increases it in one.

On the first start with original timing, the 2.5 ms history forked at 460 ms gives a gap of 20.392 mm/s with intact contact, 18.287 with normal contact alone and 0.324 with the right sole disabled. In the 1.25 ms replay, removing right friction changes the right normal impulse from 0.022921 to 0.021036 N s and the left from 0.019941 to 0.020774 N s. Both feet redistribute load. Subtraction cannot isolate a friction contribution. The [private interventions](impulses.py) never enter a full walk.

## Does refinement survive feedback?

The 108 full trajectories cover two schedules and three timing conditions. The intervention halves the native step for 10 ms while keeping all contacts, delay queues, 50 Hz policy and 200 Hz motor updates. The neighbouring interval is a control. Every native hash matches the earlier run. Independent resets and the two 50 + 70 suffixes reproduce exactly in reverse order. Acceptance still requires the [full nine-case screen](REFRESH-DESIGN.md).

| Motor sampling | Refined interval | All criteria passed | Worst endpoint XY drift (mm) | Resolved signed effects |
| --- | --- | ---: | ---: | ---: |
| Original | [None](results/phases/original_native_screen.csv) | 2/9 | 20.321 | 0/3 |
| Original | [460–470 ms](results/phases/original_contact_screen.csv) | 4/9 | 39.597 | 3/3 |
| Original | [470–480 ms](results/phases/original_adjacent_screen.csv) | 3/9 | 22.436 | 1/3 |
| Refreshed | [None](results/phases/refresh_native_screen.csv) | 5/9 | 16.108 | 1/3 |
| Refreshed | [460–470 ms](results/phases/refresh_contact_screen.csv) | 3/9 | 25.231 | 2/3 |
| Refreshed | [470–480 ms](results/phases/refresh_adjacent_screen.csv) | 5/9 | 11.973 | 3/3 |

The separate signed comparison subtracts slow from fast forward travel at each resolution. Require a common nonzero sign and each magnitude strictly above the absolute step discrepancy. Three agreements for a single command and load cannot override the failures. Reject local refinement as a sufficient repair.

## Can each reference motion observe the plate?

The [versioned scene](ADR/0004-linear-reference-scenes.md) passed 18 [static checks](results/phases/linear_forces.csv). At 5 mm compression, the 900, 1,100 and 1,500 N/m guides exert 4.5, 5.5 and 7.5 N in magnitude. At 67.5 g the six [clock and replay checks](results/phases/linear_clocks.csv) pass but the endpoint drifts are 8.265, 6.575 and 6.779 mm respectively.

The [separate excitation check](EXCITATION-DESIGN.md) uses original force sampling and three reference masses only. Each mass is paired with its own guide or rigid reference and with fast and slow supports at 7.9 mm. Repeating at two steps gives 54 walks per command over three starts. The 18 sensor comparisons per command pair the fast and slow traces within start, mass and resolution.

| Motion | Loaded the plate | Distinct sensor histories | XY drift over 5 mm |
| --- | ---: | ---: | ---: |
| 5 · turn in place | 0/54 | 0/18 | 0/27 |
| 2 · curved walk | 54/54 | 18/18 | 16/27 |
| 6 · forward control | 54/54 | 18/18 | 16/27 |

Command 5 never touches the plate. All 120 samples of all 20 sensor channels agree between fast and slow in each pair. The turn may still convey body information. Command 2 first distinguishes these materials at 440–460 ms. Its endpoint fails in 7/9, 4/9 and 5/9 comparisons on the respective starts. A sensor difference alone cannot establish identification across launches.

[First start](results/phases/excitation_20261222_pairs.csv) · [Second start](results/phases/excitation_62027101_pairs.csv) · [Third start](results/phases/excitation_62027102_pairs.csv) · [Reference runner](excitation.py)

## Reproduction

Follow [setup and scene reproduction](SCENARIOS.md). Run `bash verify_contact.sh ../microduck-assets` from the repository root with the pinned asset directory. It recomputes all fork, phase, refinement and reference tables in a temporary directory. Offline, run `python -m unittest discover` and `sha256sum --quiet -c SHA256SUMS.txt`. The engineering evaluator retains raw events and state. No model inputs, new policy or study release.
