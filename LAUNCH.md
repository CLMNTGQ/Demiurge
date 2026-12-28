# Does sharing the settled launch stabilize the finest steps?

28 December 2026 · [Design](LAUNCH-DESIGN.md) · [Source](launch_grid.py) · [Original comparison](ISOLATION.md)

**No.** Even after restoring the same settled state, the two finest walking steps can differ by 35.66 mm at the endpoint. Keeping the walking step fixed and changing only the settling step can move the endpoint by 46.68 mm. Both stages merit investigation.

We crossed 0.625 and 0.3125 ms independently for settling and walking. Each row covers three starts and three surfaces for command 6 and 67.5 g. The 36 trajectories replayed exactly in reverse execution order. All 18 same-step hashes agree with the prior sweep. The four contrasts below reuse those paths.

| Fixed stage | Fixed step (ms) | All criteria passed | XY above 5 mm | Order changes | Timing above 20 ms | Median / max XY (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Settling | 0.625 | 1/9 | 6/9 | 2 | 2 | 7.92 / 35.66 |
| Settling | 0.3125 | 1/9 | 8/9 | 1 | 3 | 6.99 / 15.09 |
| Walking | 0.625 | 2/9 | 6/9 | 1 | 5 | 9.20 / 46.68 |
| Walking | 0.3125 | 1/9 | 8/9 | 2 | 6 | 6.34 / 11.06 |

All paths preserve alignment and meet the peak compression tolerance. Failure counts overlap. A drift in both stages cannot be attributed to either in isolation by adding the two maxima.

## Shared drift can conceal an unstable endpoint

On start 62027102 with the walking step fixed at 0.625 ms, the two plate endpoints shift by 46.68 and 43.33 mm when settling changes. Their mean shift has magnitude 45.01 mm, almost entirely lateral. The change in their vector difference is only 3.37 mm. The rigid endpoint also shifts by 26.20 mm. Differences are expressed in the respective local launch frames. No choice of material is needed for substantial endpoint sensitivity here.

When the settling step is fixed at 0.625 ms instead, the mean plate shift is 32.90 mm and the change in their difference is 7.89 mm. The two effects interact. A small change in the signed forward difference alone cannot release these trajectories for either study.

[Full paths](results/launch_grid/runs.csv) · [Screen](results/launch_grid/gates.csv) · [Vector components](results/launch_grid/drifts.csv)

## Engineering decision

Do not change the default step. For both launch directions on all three starts, track lateral velocity, joint posture, delay state and left/right normal and tangential impulses at settling, before plate contact and at subsequent support changes. Compare a rigid continuous floor with the rigid seam and the two plates. A discrepancy before the seam cannot require the plate law. Preserve the 10 ms definition of sustained contact and the separate geometry-touch log. Reproduce with `bash verify_mechanics.sh ../microduck-assets` after [setup](SCENARIOS.md).
