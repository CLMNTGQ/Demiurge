# Does matching the first new footfall make the effect of the floor clearer?

26 December 2026 · [Development design from 23 December](EVENT-DESIGN.md) · [Timing](results/event_timing.csv) · [Pairs](results/event_pairs.csv) · [Scores](results/event_scores.csv)

**No on this launch.** Across both prefix resolutions, the forward effect of the floor on a pair of corrections survived the step change in 8 of 56 comparisons at the next footfall. A fixed 120 ms delay gave 10 and a common time matched to each contrast gave 11. The event rescued three pairs and lost five against 120 ms. Against the matched clock it rescued four and lost seven. This fails the planned improvement rule, including the requirement of no decrease within either prefix resolution.

| Measurement after the 1 s fork | Stable at 2.5 ms origin / 28 | Stable at 1.25 ms origin / 28 | XY signal RMS (mm) | XY drift RMS (mm) |
| --- | ---: | ---: | ---: | ---: |
| First new support | 4 | 4 | 0.373 | 0.540 |
| Matched common time | 3 | 8 | 0.078 | 0.098 |
| Fixed 120 ms | 2 | 8 | 0.122 | 0.127 |
| Event with prefix velocity removed | 8 | 7 | 0.267 | 0.381 |
| Fixed 400 ms | 19 | 8 | 1.443 | 1.217 |
| Fixed 1,400 ms | 6 | 6 | 7.336 | 6.903 |

Each count compares the same 28 command pairs across 2.5 and 1.25 ms suffix steps. We require matching forward signs and both magnitudes to exceed the absolute change with step. XY drift is the RMS length of that change in two dimensions. The secondary velocity adjustment gave 15/56, still losing one pair in net count against either clock at the finer origin. Different flight times can change travel. The adjusted statistic cannot replace the original event rule.

**Controls.** All 96 branches had a new left support at +97.5 to +116.25 ms, with a maximum paired timing shift of 1.25 ms. All six original digests, native continuations, reverse-order replays and earlier endpoints checked out. On one surface, 154/168 forward contrasts passed at the event and 161/168 at either common clock. All three archived tables reproduced byte for byte with pinned assets.

**Decision.** Retire first-support alignment as a sufficient explanation. All comparisons reuse one start and the two plates differ before branching. The event detector needs future forces and remains evaluator-only. Neither study may consume these labels. Keep the [original screen](CROSSING-DESIGN.md) and [motor timing check](MOTOR-SYNC.md) separate.

## Reproduce

Use the [crossing installation](CROSSING.md#reproduce) and run from this directory.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python event_alignment.py --assets ../microduck-assets --out replay/event
for name in timing pairs scores; do cmp results/event_$name.csv replay/event/event_$name.csv || exit 1; done
python -m unittest -v test_event_alignment
```
