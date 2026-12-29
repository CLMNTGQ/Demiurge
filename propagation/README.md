# A single 5 ms integration change can move the endpoint by 22 mm

29 December 2026 · Cycle 22 engineering evidence · [Protocol](DESIGN.md) · [Clock decision](../ADR/0010-switch-one-motor-interval.md) · [Manifest](results/manifest.json)

**Walking remains on hold.** In 58 of 756 branches the final XY displacement differed by more than 5 mm after changing the integration grid for only one motor interval. All perturbations ended by 405 ms. The earliest target touch was at 431.875 ms. The perturbation therefore starts on the approach. Subsequent contacts and live feedback can still affect its propagation.

## Sensitivity by command

Each cell compares one altered walk with its matching native path. The 21 switch times reuse the same 36 native trajectories across three starts, two materials, two native steps and three commands. These counts describe the engineering grid. They are dependent and cannot estimate a probability of failure in deployment.

| Command | Endpoints above 5 mm | Affected native paths | Median XY drift (mm) | Largest drift (mm) |
| --- | ---: | ---: | ---: | ---: |
| 2 · Arc | 13/252 | 5/12 | 1.560 | 10.395 |
| 5 · Turn | 0/252 | 0/12 | 0.041 | 0.475 |
| 6 · Forward | 45/252 | 12/12 | 2.098 | 22.169 |

![All 756 switched paths, grouped by command, launch seed, native step and plate](map.svg)

Changing only the **first** 5 ms led to 9/36 endpoints above tolerance, with a maximum of 17.998 mm. The separate full alternate-grid control also had 9/36 above tolerance and reached 35.665 mm. These comparisons have different interventions. Neither changes the settled launch. Of the 58 isolated endpoint failures, 56 retain their original two-foot support order. All turn controls remain off the target. No switched path failed the alignment criterion.

## Propagation through the live walk

| Time measured from the switch start | Largest XY drift across branches (mm) | Branches above 5 mm |
| --- | ---: | ---: |
| 20 ms | 0.011 | 0 |
| 100 ms | 0.065 | 0 |
| 400 ms | 1.784 | 0 |
| End of the 2,400 ms walk, measured from launch | 22.169 | 58 |

Each row takes its own maximum. In the largest endpoint case (62027102, forward, fast, 0.3125 ms), the clock changed to 0.625 ms between 60 and 65 ms. The first torque change appeared at 65 ms, the first delayed target change at 100 ms. The first target contact shifted from 622.188 to 624.688 ms. Final forward and lateral shifts were +4.815 and −21.640 mm. A [post hoc replay](spot_check.py) from fresh resets in the opposite order, using the original simulator for 119 of 120 policy ticks, reproduced both complete hashes.

A small instantaneous perturbation is sufficient on these paths. The data cannot attribute the later amplification to the controller, the motor, contact switching or their interaction. Repeating perturbations is unnecessary to establish sufficiency.

## Does changing the grid also change the plate contrast?

The largest absolute shift of the fast-minus-slow lateral contrast was 7.990 mm on arcs and 10.385 mm forward. No turn showed a shift. A **post hoc** check of the signed forward plate contrast found 20 strict sign reversals among 126 arc comparisons. All 20 arise from a single start and clock (62027102, 0.3125 ms), with an initial contrast of just +0.056 mm. There were no sign reversals on the 126 forward comparisons, although the contrast changed by up to 7.087 mm. The turn's contrast was exactly zero. Do not equate sign agreement with a stable effect size.

[By launch](results/groups.csv) · [Paired plate contrasts](results/pairs.csv) · [Arc paths](results/paths_2.csv) and [samples](results/samples_2.csv) · [Turn paths](results/paths_5.csv) and [samples](results/samples_5.csv) · [Forward paths](results/paths_6.csv) and [samples](results/samples_6.csv)

## Qualification and reproduction

All 36 same-grid copies match archived native hashes. All 12 full alternate-grid forward controls match the [earlier crossed launches](../results/launch_grid/runs.csv). Fast and slow observations agree before the earlier touch. Each run uses 120 policy ticks, 480 motor updates, a verified delay sequence and elapsed-time error below 1 ns. The [separate replay](recheck.py) reproduced all 42 archived trial rows, contact records and the [original screen](../results/refresh_screen.csv) byte for byte, including fork reversal. At 2.5/1.25 ms only 2/9 cases pass with the original sampling and 5/9 after force refresh. Both fall short of 9/9. No change to the default integrator, contacts or published study data follows.

Use the [pinned robot environment](../CROSSING.md#reproduce). From this directory run

```bash
sha256sum -c SHA256SUMS
python -m unittest -v test_walk
bash verify.sh "$ASSETS" 4
```

The last command needs the verified MicroDuck assets. It regenerates and checks the full grid, chart, spot check and original qualification screen. Workers run in separate processes to bound model memory. The first two commands use only local tables and installed dependencies.

The [runner](walk.py) stores start_ms of −2 for a native path and −1 for a full alternate walk. Nonnegative values give the one switched interval. end_ms is absolute time since launch. Differences are altered minus native in the launch frame. Delay hashes cover the 480 lag draws. Target and torque columns report maximum absolute changes over motor channels at the last motor update before each reading. Contact order uses the first sustained side followed by the opposite side. A dash means no confirmed load at that point. [Aggregation](report.py) retains every branch. All tables are evaluator only.
