# Run and inspect paired MicroDuck trajectories

26 December 2026 · Engineering only · [Simulator contract](ADR/0001-simulator-boundary.md) · [Scenario](scenarios/crossing.yaml) · [Runner](scenario.py) · [Comparison](compare_runs.py)

## Reproduce the example

Use the [articulated robot installation](CROSSING.md#reproduce) for the virtual environment and verified assets. Run from the repository root. Each output directory must be new. No GPU or sibling checkout is required.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
assets=../microduck-assets
work=$(mktemp -d)
python -m unittest -v test_scenario
python scenario.py scenarios/crossing.yaml --dt 0.0025 --assets "$assets" --out "$work/coarse"
python scenario.py scenarios/crossing.yaml --dt 0.00125 --assets "$assets" --out "$work/fine"
python compare_runs.py "$work/coarse" "$work/fine" --out "$work/inspection"
cmp "$work/inspection/drift.csv" results/scenario_dof.csv
echo "$work/inspection/Demiurge-replay.html"
```

Open the HTML file locally. Choose a surface, an initial movement and a continuation. Scrub or play the same time interval at the two resolutions. Inspect the launch-frame path, current and peak separation, left or right normal impulse and plate displacement. Arrays in the viewer are rounded for display. The CSV retains the numerical comparisons.

## What the simulator checks

- The example uses one 67.5 g payload and one exposed development start. Each simulation settles independently. MuJoCo advances at the selected step. BAM advances every 5 ms, policy and sensor boundaries every 20 ms.
- The robot moves for 50 ticks. From the exact saved state it executes each alternative for 70 ticks. Every branch runs again in reverse order. A constant continuation is checked against uninterrupted execution. The original, pivot and wait prefixes start from separate resets of the same seed. The two moving surfaces must give identical public readings before the earliest contact.
- The same seed across time steps does not imply the same launch state. The [seam test](SEAM.md) addresses that distinction. None of the 72 pairs is an independent replication of the launch.
- Each directory contains a manifest with the effective scenario, clocks, software and asset identifiers, a summary and one compressed NumPy file per branch. The comparator checks code and data hashes, branch order, complete coverage, version agreement and matching settings apart from the step. A replay mismatch aborts generation. An endpoint miss remains in the output.
- Every run carries a downstream hold. Commands and sensors are the only fields the packet helper can return. It copies ticks 1–50, independent of every later sample. Masking returns no packet and does not change the gait. Raw contact, exact XY, alignment, evaluator state, trace names and actual future observations must stay outside the model. The correction packet is never a first-choice input, and no observation from a held-out pair belongs in an initial Physical-JEPA forecast.

## Diagnostic results

At the same physics step, every reverse replay matched. Across the two steps, **57 of 72** corrected branches and **54 of 72** historical branches exceeded 5 mm at 2.4 s. The actuator fix corrects a torque accounting error. It does not ensure numerical convergence. The table shows the number over 5 mm out of eight continuations and the largest final difference, with the corrected mapping.

| Initial second | Rigid | 80 ms plate | 800 ms plate |
| --- | ---: | ---: | ---: |
| Forward | 6/8 · 13.77 mm | 6/8 · 22.73 mm | 6/8 · 25.30 mm |
| Forward then pivot | 7/8 · 23.34 mm | 6/8 · 20.34 mm | 8/8 · 23.61 mm |
| Forward then hold | 3/8 · 13.75 mm | 7/8 · 48.61 mm | 8/8 · 44.56 mm |

[Corrected branches](results/scenario_dof.csv) · [Historical mapping](results/scenario_legacy.csv) · [Full acceptance criteria](CROSSING-DESIGN.md)

## Scenario fields

The YAML file is evaluator configuration. Use the same settings on both sides of a comparison.

| Field | Role |
| --- | --- |
| `schema` | `demiurge/scenario-1` |
| `friction_index` | `dof` uses the independently checked actuator mapping. `legacy` replays the original trajectory convention. |
| `seed`, `payload_kg` | Explicit reset and mass. There is no implicit family allocation. |
| `physics_dt_s` | 0.005, 0.0025 or 0.00125 s. A command-line override is recorded in the manifest. The comparison expects 0.0025 then 0.00125. |
| `surfaces` | Rigid or guided. On a guide, use `tau_s` for relaxation and `gap_m` for the extra spring. Null disables that term. Optional `rest_s` uses the existing idealized analytical preparation. |
| `prefixes` | Lists of command and tick-count pairs totaling exactly 50. |
| `suffixes` | Unique command IDs 0–7 or `hold`. Every continuation lasts 70 ticks. |

To replay the earlier controller, create a separate copy of the scenario with `friction_index: legacy`, repeat the commands in new output directories and compare against `results/scenario_legacy.csv`. No historical archive is overwritten.

## Linear reference scenes · 28 December 2026

[Version 2](ADR/0004-linear-reference-scenes.md) adds an explicit linear spring. The [example](scenarios/linear.yaml) compares 900 and 1,500 N/m against the original 1,100 N/m guide with both optional terms disabled. The original schema stays valid. For the engineering tests run the following after setup, with `assets` pointing to the verified asset directory.

```bash
work=$(mktemp -d)
python scenario.py scenarios/linear.yaml --assets "$assets" --dt .0025 --out "$work/coarse"
python scenario.py scenarios/linear.yaml --assets "$assets" --dt .00125 --out "$work/fine"
python compare_runs.py "$work/coarse" "$work/fine" --out "$work/inspection"
cat "$work/inspection/drift.csv"
bash verify_contact.sh "$assets"
```

[Contact and reference results](CONTACT.md) · [Phase protocol](PHASE-DESIGN.md) · [Excitation protocol](EXCITATION-DESIGN.md)
