# When does the second spring engage?

28 December 2026 · [Engineering decision](ADR/0005-guided-contact-fixtures.md) · [Impact protocol](LADDER-DESIGN.md) · [Ramp protocol](RAMP-DESIGN.md)

**An impact engages the spring at every tested mass. A slow ramp separates the loads.** Both guided fixtures cross the 7.9 mm gap under the 95 g ramp on the relaxing plate, but only after 4.15 s. The effect of switching the extra spring on or off remains below 0.5 mm at all three ramp readings. These are engineering checks on reduced MuJoCo models. The [walking release](nextstep.md) stays on hold.

## Falling onto the plate

The mass and the articulated leg start at rest 5 mm above the plate. A foot transmits either gravity alone or gravity plus a 4 N pulse lasting 120 ms. Both levels vary payload, material, prior indentation, extra spring and integration step. All 288 paths carried sustained load, stayed inside the stroke and repeated exactly in reverse execution order. First contact occurred between 25 and 35 ms.

| Check | Guided mass | Articulated leg |
| --- | ---: | ---: |
| Spring engaged at all three steps, among enabled settings | 24/24 | 24/24 |
| Memory contrasts clearing the 0.5 mm screen at 600 ms | 0/12 | 0/12 |
| Elastic rest pairs identical at every step | 12/12 | 12/12 |
| Peak change with spring removed clearing the screen | 14/24 | 15/24 |
| Largest peak difference between 2.5 and 1.25 ms steps | 0.338 mm | 0.663 mm |
| Largest peak difference between 1.25 and 0.625 ms steps | 0.159 mm | 0.316 mm |

The 100 ms rest produced 0.316–0.367 mm more final plate compression than the 1,000 ms rest on the memory plate. The direction persisted across all step sizes. Each contrast must exceed both 0.5 mm and its range across steps to pass. For the peak effect of removing the spring, 24/24 driven and 5/24 gravity-only comparisons passed. A change in the peak after engagement says little about which load first activates the spring.

[Impact paths](results/ladder/runs.csv) · [Paired contrasts](results/ladder/effects.csv) · [50 Hz readouts](results/ladder/samples.csv) · [Manifest](results/ladder/manifest.json)

## Increasing the force gradually

After seeing universal engagement on impact we specified a separate loading test. Gravity is disabled. A half-cosine trunk force reaches the system weight over 600 ms and holds to 8 s. The foot starts in contact. The relaxed guide reaches the gap at 8.69 N, between the 35 g and 95 g weights. All 108 paths reproduced in reverse order and stayed within stroke. All final engagement labels agreed with the static prediction.

| Plate, with extra spring enabled | 0 g and 35 g | 95 g, first crossing across both fixtures and all steps |
| --- | --- | ---: |
| Elastic, 2,000 N/m | None | None |
| Elastic, 1,100 N/m | None | 527.50–532.50 ms |
| Relaxing, 800 ms | None | 4,156.25–4,157.50 ms |

At 95 g on the relaxing plate with the spring enabled, compression is about 7.28 mm at 2,400 ms and 7.98 mm at 8,000 ms. The timing matters. At the walking endpoint this branch would still be inactive under this loading schedule. The largest sampled change with the spring removed is 0.318 mm across 600, 2,400 and 8,000 ms. Zero of 54 contrasts pass the original screen. The geometry, load path and initial state exclude direct extrapolation to walking. The step sizes and deterministic repeats are sensitivity checks, with no independent sampling interpretation.

[Ramp paths](results/ramp/runs.csv) · [Paired contrasts](results/ramp/effects.csv)

## Reproduction

Install [the pinned dependencies](requirements.txt) and run `bash verify_ladder.sh` from the repository root. This verifies checksums, runs offline tests, repeats all 396 paths in both execution orders and compares the output files byte for byte. No MicroDuck assets are needed. Run `python -m unittest -v test_ladder` for the table checks alone.
