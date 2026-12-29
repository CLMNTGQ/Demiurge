# Controlled oscillator verification

29 December 2026 · [Protocol](DESIGN.md) · [Engineering decision](../ADR/0008-isolate-oscillator-fixtures.md) · [Runner](oscillator.py) · [Manifest](results/manifest.json)

**All 140 mechanical cases pass the guide checks.** MuJoCo reproduces an independent integration of the horizontal oscillator across four levels of complexity. The largest displacement difference between the two finest native steps is 0.0000152 mm. The tolerance on this fixed panel is 0.001 mm. [Walking qualification](../nextstep.md) stays open.

## What was checked?

Seven mass, stiffness and relaxation configurations were crossed with five launch velocities at each level. A fresh simulation started at zero displacement and zero stored deformation. No contact solver, motor, feedback policy or robot asset enters the guide. Each trajectory yields 25 displacement readings at 20 ms intervals, ending at 500 ms. A second run in reverse execution order reproduced the serialized MuJoCo integration state at every reading for all 420 native runs.

Maximum absolute displacement discrepancy in mm over all cases and times at each level. The first three columns compare MuJoCo against a separately implemented scalar RK4 reference at 0.0625 ms. The last compares native steps of 0.25 and 0.125 ms.

| Guide | 0.50 ms | 0.25 ms | 0.125 ms | Finest pair |
| --- | ---: | ---: | ---: | ---: |
| 0 · Linear | 1.62e−8 | 1.01e−9 | 5.94e−11 | 9.50e−10 |
| 1 · Relaxation | 2.20e−8 | 1.37e−9 | 8.05e−11 | 1.29e−9 |
| 2 · Additional spring beyond 10 mm | 5.05e−5 | 1.55e−5 | 4.14e−6 | 1.52e−5 |
| 3 · Coupled second mass | 5.20e−5 | 9.39e−6 | 2.63e−6 | 9.63e−6 |

The maximum discrepancy from the exact linear solution across all four grids was 1.63e−8 mm or less. There were no MuJoCo warnings. Maximum sample clock error was below 4.12e−14 s. The largest residual of the auxiliary coordinate identity r + τ r′ = x was below 2.02e−16 m. The threshold introduces the largest differences between grids. A difference of displacements can accumulate errors from both paths.

## Relaxation control

At fixed mass 1 kg and stiffness 200 N/m, subtract the displacement with τ = 0.28 s from that with τ = 0.04 s. The values below are signed changes in mm at 200 ms using the 0.125 ms grid.

| Guide | 0.15 m/s | 0.50 m/s | 0.24 m/s | 0.42 m/s | 0.60 m/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 0 | 0 |
| 1 | 2.011 | 6.703 | 3.217 | 5.630 | 8.043 |
| 2 | 2.011 | 3.724 | 2.480 | 3.349 | 4.186 |
| 3 | 1.353 | 2.699 | 1.940 | 2.468 | 2.983 |

With relaxation disabled, all five speeds yield identical trajectories at all native steps between the two time constants. The fastest launch distinguishes the three mechanisms at this setting. With the slowest launch, the additional spring stays inactive in the reference case. A weak launch can therefore conceal the threshold. Measurements from separate combinations of mass and stiffness still need an identifiability check, especially under noisy observations and a change of mechanism. At fixed parameters, whether different loading histories affect a later motion remains untested by these fresh resets.

## Reproduction and data boundary

Use Python 3.12.16, NumPy 2.3.5 and MuJoCo 3.10.0. From the repository root run `bash fixtures/verify.sh` to check the [tests](test_oscillator.py), regenerate all tables and compare the directory byte for byte. Run `python fixtures/oscillator.py /tmp/oscillator-check` for a separate export. The process installs the passive callback during each non-linear or relaxing run and clears it before compiling another model. Keep it separate from other MuJoCo processes that own callbacks.

- [Cases](results/cases.csv) gives every input and maximum discrepancy. The replay flag checks all three steps. Linear discrepancy is empty outside level 0.
- [Samples](results/samples.csv) stores all 3,500 readings by case and time. The h500, h250 and h125 labels use microseconds. The tenth reading is the 200 ms endpoint.
- [Contrasts](results/contrasts.csv) retains fast and slow case IDs, every speed and native step, with the exact null check defined at level 0.

The guide provides deterministic engineering checks only. The case keys, hidden parameters, mechanism level, alternative trajectories and reference columns must stay inside the evaluator. Any downstream simulator should check its own integration grid against this record. The 2 January 2027 review can use a separate panel to check interpolation between these exposed settings.

## Coupling extension · 29 December 2026

The [secondary grid](COUPLING.md) adds eight mass and link settings to the original level-3 configuration. The [315 cases](coupling/checks.csv) include the 35 original coupled cases. All pass, with 945 native runs replayed exactly in reverse order within each setting. All central rows at the original clocks and the independent reference reproduce byte for byte. Across the 7,875 sampled positions, the finest native step differs from the scalar reference by at most 0.00000372 mm and the two finest native steps differ by at most 0.0000162 mm.

[Runner](coupling.py) · [Native 0.125 ms readings](coupling/samples.csv) · [Manifest](coupling/manifest.json). The same verification script now regenerates both panels. Each extension row uses the original case ID. These 420 distinct engineering configurations do not certify every possible parameter combination or any walking trajectory.
