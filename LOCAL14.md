# Which walks amplify a local contact discrepancy?

28 December 2026 · [Window protocol](LOCAL14-DESIGN.md) · [Continuous floor](LATERAL-SEAM.md) · [Contact model protocol](CONE-DESIGN.md)

**A small discrepancy in the first motor interval also occurs in the turn that stays on the approach plate.** The turn remains within 0.20 mm of its other endpoint on all starts. The forward walk diverges by up to 41.07 mm. The tested elliptic friction cone fails every case of the original walking screen. The default stays unchanged.

## Three commands from the same launches

We compared independently settled 0.625 and 0.3125 ms trajectories over 2,400 ms for each of three starts, two plates and three commands, at 67.5 g. The six pairs per row share starts. Fast and slow runs are identical until the plate can influence motion. XY is the norm of the endpoint difference. Lateral differences use finer minus coarser displacement in the launch frame.

| Command | Paths touching plate / 12 | Pairs ending above 5 mm XY / 6 | Max XY (mm) | Max absolute change in fast minus slow lateral difference (mm) |
| --- | ---: | ---: | ---: | ---: |
| 2 · arc | 12 | 2 | 13.515 | 7.532 |
| 5 · turn | 0 | 0 | 0.194 | 0 |
| 6 · forward | 12 | 3 | 41.072 | 4.492 |

At 62027102 the forward runs differ laterally by 6.527 mm at 620 ms before either plate is touched. They finish with a mean shift of 38.530 mm and a fast minus slow residual of 4.492 mm. On the arc from the same start the lateral difference is −0.557 mm at 420 ms, before touch. It finishes at +11.276 mm on fast and +3.745 mm on slow. Thus the same start can have a large common drift or a sizable change in the plate contrast. Neither observation isolates a material effect. The first 20 ms *reading* above 5 mm on the forward paths is at 380 ms. The [5 ms audit](LATERAL-SEAM.md) locates the earlier XY crossing at 370 ms.

[36 native paths](results/local14/paths.csv) · [18 paired comparisons](results/local14/paired.csv) · [Source](local14.py)

## Local integration and sampling

For each of 232 snapshots, two 5 ms integrations start from exactly the same state after the motor update. Re-evaluating the recorded forces at identical states gives zero difference in every logged component. Taking every second sample of the fine trajectory still changes the accumulated impulse. The two free integrations additionally evolve different states.

| Snapshot | Windows | Max lateral impulse gap, imposed path (mN·s) | Max gap, free motion (mN·s) | Max lateral velocity gap (mm/s) |
| --- | ---: | ---: | ---: | ---: |
| First 5 ms, each command | 12 each | 0.178 | 0.307 | 0.295 |
| Whole first 20 ms | 144 | 0.178 | 0.447 | 0.431 |
| First target touch | 24 | 0.140 | 0.207 | 0.322 |
| First sustained support | 24 | 0.107 | 0.085 | 0.165 |
| First 20 ms bin exceeding 5 mm laterally | 40 | 0.066 | 0.059 | 0.078 |

The first row is a subset of the second. Its 36 windows repeat six distinct start and step conditions across commands and surfaces. At each of the six starts and steps the first-window results match exactly across all six command and plate combinations. Maxima across columns may refer to different windows. Each impulse is the sum of the signed forces along launch y on both feet, integrated over time. Imposed and free gaps cannot be subtracted to isolate a causal part. These local magnitudes cannot explain the cumulative trajectory differences on their own.

The 12 archived forward hashes match. Reversing run order reproduces all 36 walks. Each native branch reproduces joint positions, velocities and plate memory exactly. [Every local window](results/local14/windows.csv)

## Engineering candidate at the original steps

The independent 2.5 / 1.25 ms screen changes only the cone formulation during settling and walking. The original arm is recomputed from archived paths. The elliptic arm uses 18 newly integrated paths, same-step fork replay, the original motor schedule and the corrected friction adapter. No physical setting was tuned.

| Cone | Full pass | Side order fails | Onset shift >20 ms | XY >5 mm | Median XY (mm) | Peak or alignment fails |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pyramidal | 2/9 | 2 | 4 | 5 | 6.753 | 0 |
| Elliptic | 0/9 | 5 | 9 | 8 | 9.810 | 0 |

Counts overlap. Relative to the archived controller at the same step, the candidate changes endpoints by 2.396–37.312 mm. The fast minus slow forward contrast preserves sign and exceeds its own step change on two starts out of three, versus none for the original. This partial result cannot override failure of the walking screen. The two formulations can differ in compliant contact as well as sliding behavior.

[Decision](ADR/0007-isolate-contact-formulation.md) · [Source](cone_check.py) · [Walks](results/cone/trials.csv) · [Events](results/cone/events.csv) · [Gate rows](results/cone/gates.csv) · [Signed contrasts](results/cone/effects.csv)

Run `bash verify_local14.sh "$ASSETS"` from the repository root with the [pinned environment](BENCH.md). It checks the [tests](test_local14.py), regenerates the seven tables and compares them byte for byte. The continuous test has a [separate replay](verify_lateral_seam.sh).
