# Six forward walks still drift by more than 5 mm with the same early actions

30 December 2026 · Cycle 23 engineering record · [Protocol](DESIGN.md) · [Engineering note](../docs/engineering-log.md#early-policy-replay) · [Manifest](results/manifest.json)

**Walking stays on hold.** In nine of 36 matched comparisons, changing the integration step only during the first 5 ms shifted the endpoint by more than 5 mm. Replaying the same first five policy actions on both walks brought three of those nine below the limit. **Six still exceeded it.** All six used the forward command. These violations can therefore occur without an early change of policy output.

## What changed at the endpoint?

Each row groups [paired measurements](results/paired.csv) at 2,400 ms. “Live only” means that replay removed a violation. “Replay only” means that replay introduced one. The command and start breakdowns describe the same 36 comparisons. The native integration steps were 0.625 and 0.3125 ms, with a single switch to the other step at launch. The two plates and two clocks reuse each of three exposed starts. These counts describe the grid and cannot predict deployment frequencies.

| Group | Comparisons | Both above 5 mm | Live only | Replay only | Both within 5 mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 36 | 6 | 3 | 0 | 27 |
| 2 · Arc | 12 | 0 | 1 | 0 | 11 |
| 5 · Turn | 12 | 0 | 0 | 0 | 12 |
| 6 · Forward | 12 | 6 | 2 | 0 | 4 |
| Start 20261222 | 12 | 3 | 1 | 0 | 8 |
| Start 62027101 | 12 | 0 | 0 | 0 | 12 |
| Start 62027102 | 12 | 3 | 2 | 0 | 7 |

[Replay reduced the XY gap](results/summary.csv) in 15 of 36 cases. The median rose from 1.427 to 1.724 mm across all commands. For forward walks alone it fell from 8.247 to 4.859 mm. The small number of threshold recoveries does not establish a general improvement.

## Where did the difference first appear?

Motor torque diverged at 5 ms in all 36 comparisons under both schedules. The live policy outputs first differed at 20 ms, followed by differences in delayed targets at 35–50 ms. With playback, the actions at 0, 20, 40, 60 and 80 ms matched. All first 20 delayed targets matched. Policy outputs first diverged at 100 ms when inference resumed, and targets at 115 or 120 ms.

| Time after launch | Maximum live XY gap (mm) | Maximum replay XY gap (mm) |
| --- | ---: | ---: |
| 20 ms | 0.00170 | 0.00170 |
| 100 ms | 0.05135 | 0.04613 |
| 400 ms | 0.61525 | 0.56767 |
| 2,400 ms | 17.99834 | 13.72716 |

Each maximum is taken independently. The earliest target touch was at 430.625 ms. All turns stayed off the target. The order of the first two sustained supports was unchanged on all arcs and forward walks. In the largest replay case (62027102, forward, fast plate, 0.3125 ms native), the signed shifts were +1.912 mm forward and −13.593 mm lateral. Motor response, approach contacts, plate contact and subsequent policy adaptation remain possible contributors. The timing of the first torque difference alone cannot establish its causal role.

## Does the material contrast survive?

A **post hoc** [check of 18 fast–slow pairs](results/plate_shifts.csv) used the archived [native forward positions](../results/local14/paths.csv) plus the signed shifts for each plate. Under playback the largest change of the fast-minus-slow effect was +10.061 mm, from +6.883 to +16.944 mm (62027102, forward, 0.625 ms). One arc reversed sign under both schedules, starting from only +0.056 mm (62027102, 0.3125 ms). Its replay contrast was −2.528 mm. Both individual replay gaps were below 5 mm. Small endpoint differences alone cannot validate signed effects for Physical-JEPA. The three constant commands provide no correction outcomes for Probe-or-Step.

## Checks and reproduction

All 144 walks completed. All 36 native and 36 launch-switched live hashes matched the [previous screen](../propagation/README.md). All 36 unperturbed copies matched the native traces, actions, targets and torques exactly. Lag draws matched within each quartet, observations agreed across plates before contact, minimum upright alignment exceeded 0.995 and elapsed-time error stayed below 1 ns. A fresh replay reproduced the two source tables byte for byte.

[Paths](results/paths.csv) contain trace hashes, lag and five-action hashes, first differences and support times. [Samples](results/samples.csv) contain switched minus corresponding native differences in the launch frame. Policy gaps refer to the action issued 20 ms before the sample. Torque and target gaps are maxima over motor channels at the update 5 ms before the sample. All tables are evaluator only.

From the repository root, the first two checks need no assets. Use the [pinned robot environment](../CROSSING.md#reproduce) for the full check, setting `ASSETS` to the external directory.

```bash
sha256sum --quiet -c SHA256SUMS.txt
(cd prefix23 && python -m unittest -v test_prefix)
bash prefix23/verify.sh "$ASSETS" 3
python propagation/recheck.py "$ASSETS" "$(mktemp -d)" --workers 2
```

The last command reruns the [independent qualification screen](../results/refresh_screen.csv) at the original steps, including rigid ground and reversed forks. All three archived tables reproduced exactly. The original motor timing still passes 2/9 comparisons and refreshed forces pass 5/9. The requirement remains 9/9. See the [next engineering test](../nextstep.md) for a way to isolate the role of early motor torque.
