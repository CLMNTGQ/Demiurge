# The first local error appears on the approach

27 December 2026 · [Protocol](INTERVAL-DESIGN.md) · [Restart data](APPROACH.md) · [Cold-start tests](REFRESH.md)

**A short contact of the right sole with the approach explains much of the velocity disagreement in the first 10 ms after the restart.** The effect occurs before target contact and under identical motor input. Removing contact for an isolated interval is an artificial diagnostic. It cannot identify the cause of the final 2,400 ms displacement.

## What changes first?

For the original command 6, take the same 460 ms robot state at both integration steps. On the history produced with 2.5 ms steps, the coarser continuation samples no right sole force during the first 5 ms. The finer one accumulates 0.022921 N s of right normal impulse. The two end velocities of the pelvis differ by **20.392 mm/s**. The XY positions differ by only 0.004 mm. Both targets, rigid and slow, give the same result.

| Time after launch | First observed change |
| --- | --- |
| 460 ms | Same state, delayed target, motor load and commanded torque at the fork. |
| 465 ms | The preceding interval ends with different contact impulses and pelvis velocities. The motor now reads different loads and commands different torques. |
| 470 ms | The first interval with different mean applied torques ends. |
| 480 ms | The high-level gait action differs. |
| 510 ms | The delayed motor target differs. |

We sampled 188 motor intervals per live path from 460 to 1,400 ms. Each local comparison starts after the same motor update and holds the input fixed for 5 ms. Across the eight paths, all 1,504 comparisons reproduced their own native intervals. The complete native and cross-step continuations matched the eight previously archived trace hashes. Times above use input instants or interval ends as indicated. The first difference is relative to this restart window.

The finer launch illustrates a second risk. On the slow plate both live continuations record right then left support. The second begins at 702.5 versus 847.5 ms, a 145 ms shift. Support order agreement alone cannot qualify a crossing. [Timings and full hashes](results/interval_paths.csv) · [Changes](results/interval_changes.csv) · [Examples](results/interval_examples.csv)

## Which contact contributes?

The [post hoc intervention](INTERVAL-REFINEMENT-DESIGN.md) removes one sole from collisions for 5 ms on a private copy. The control disables all collision contacts. The table shows the norm of the pelvis velocity difference at the end of each local branch in mm/s for 2.5 versus 1.25 ms integration. The rigid and slow observations coincide here.

| Prefix step | Live step after 460 ms | Window | Normal contacts | Right sole off | All contacts off |
| ---: | ---: | --- | ---: | ---: | ---: |
| 2.5 | Both | 460 to 465 ms | 20.392 | 0.324 | 0.100 |
| 1.25 | Both | 460 to 465 ms | 0.257 | 0.257 | 0.057 |
| 1.25 | 2.5 | 465 to 470 ms | 16.409 | 0.118 | 0.034 |
| 1.25 | 1.25 | 465 to 470 ms | 16.389 | 0.155 | 0.034 |

For the coarser launch, the first interval's right impulse is 0, 0.022921, 0.033105 and 0.033096 N s at 2.5, 1.25, 0.625 and 0.3125 ms. Finer steps do not consistently improve the comparison. For the finer launch on the 2.5 ms path in the second interval, adjacent velocity gaps are 16.409, 0.409 and 3.578 mm/s. In the first interval from the coarser launch the finest pair gets slightly worse with the right sole disabled (0.057 to 0.075 mm/s). The suppression removes friction and normal forces together and can redistribute load to the other foot.

[Individual measurements](results/interval_interventions.csv) · [All adjacent differences](results/interval_refinement.csv)

## Does it repeat on other starts?

A [separate follow-up](WINDOW-DESIGN.md) keeps exactly the same two intervals on all three starts and both force sampling schedules. Each row gives the larger local velocity gap of those intervals, with the right sole active and disabled. All values are in mm/s. Each fork uses both integration steps. The column heading refers to the native history before the fork.

| Start | Load sampling | Native 2.5 ms, on / off | Native 1.25 ms, on / off |
| --- | --- | ---: | ---: |
| 20261222 | Original | 20.392 / 0.324 | 16.389 / 0.257 |
| 62027101 | Original | 16.080 / 1.066 | 16.267 / 0.163 |
| 62027102 | Original | 0.232 / 0.063 | 0.241 / 0.077 |
| 20261222 | Refreshed | 2.364 / 0.272 | 0.313 / 0.313 |
| 62027101 | Refreshed | 2.396 / 0.887 | 16.734 / 0.064 |
| 62027102 | Refreshed | 0.296 / 0.015 | 0.060 / 0.045 |

The larger local gap decreased in 11 of 12 histories and tied once. The two targets duplicate these measurements because neither has been touched. Count them once. Every native full walk reproduced the corresponding cold-start digest. The absolute effect varies sharply with the starting state. The tiny differences on the third start coexist with failures in the independent endpoint screen. Keep the original convergence requirements. [All 48 interval records](results/window.csv)

## Reproduction

Follow the [installation](CROSSING.md#reproduce). Run `bash verify_interval.sh ../microduck-assets` from the repository root. This verifies the full detail digest and regenerates the archived tables. To retain all 1,504 records run `python interval.py --assets ../microduck-assets --out replay/interval` and compare against [the digest](results/interval_detail.sha256). The local gap columns ending in SI use metres, seconds, newtons and their derived units.
