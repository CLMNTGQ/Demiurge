# How quickly do two continuations of one walk diverge?

22 December 2026 · Cycle 02 · Simulation only · [Design](FORK-DESIGN.md) · [Branch measurements](results/fork_observations.csv) · [Paired differences](results/fork_differences.csv)

## Verified progress

We reproduced six archived command-6 traces and saved two states per trace. The first state precedes target contact. The second follows tick 50, when a robot could choose a correction. For each of these 12 states we continued the same command with live gait feedback at 2.5 and 1.25 ms. All native-step continuations matched their uninterrupted traces exactly. Reversing execution order preserved every recorded branch. Rigid ground passed the replay checks before either plate ran.

Short continuations stayed close in torso position. The largest separation at 400 ms was on the fast plate, from the 1.25 ms pre-contact snapshot. Here the coarse continuation placed the left foot centre 1.740 mm farther to the left. The right foot delivered 0.137 N s less normal impulse to the plate and accumulated 0.717 mm less slip. The two torso paths later ended 4.371 mm apart.

| Time after restoring the state | Largest XY separation | Largest absolute yaw difference | Largest lateral foot difference | Largest per-foot target impulse difference | Largest per-foot target slip difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 ms | 0.043 mm | 0.011° | 0.034 mm | 0.0021 N s | 0.053 mm |
| 100 ms | 0.171 mm | 0.119° | 0.247 mm | 0.0169 N s | 0.245 mm |
| 400 ms | 2.106 mm | 0.845° | 1.740 mm | 0.1370 N s | 0.836 mm |

Each column takes its maximum absolute difference separately over all 12 comparisons. The maxima can come from different trajectories. The fixed start and command make these dependent engineering diagnostics.

## Failures and limitations

**Hold downstream use.** Three matched continuations exceeded 5 mm at some policy tick. Two still exceeded it at 2.4 s. On the slow plate, even a common state at the decision boundary preceded 13.991 mm peak separation. Exact replay of the first second does not guarantee a reliable label for a subsequent correction. This experiment evaluates a straight continuation only.

| Source state | First exceedance after restart | Peak separation | At 2.4 s | Final lateral difference | Final yaw difference |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rigid, 2.5 ms, tick 33 | 960 ms | 12.527 mm | 11.314 mm | −11.291 mm | −4.081° |
| Fast, 2.5 ms, tick 50 | 1,120 ms | 5.247 mm | 4.457 mm | −4.029 mm | −3.917° |
| Slow, 1.25 ms, tick 50 | 660 ms | 13.991 mm | 7.082 mm | −6.911 mm | −6.336° |

All twelve terminal separations are shown below. The heading and lateral differences above are coarse minus fine. The pre-contact state is at tick 33 for a 2.5 ms origin and tick 34 for a 1.25 ms origin. Both branches of each comparison use the same snapshot. The origin columns differ in preparation, and the two pre-contact columns differ in elapsed time.

| Floor | Before touch, 2.5 ms origin | Before touch, 1.25 ms origin | Tick 50, 2.5 ms origin | Tick 50, 1.25 ms origin | Original independently settled drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rigid | 11.314 mm | 2.111 mm | 1.566 mm | 0.244 mm | 12.991 mm |
| Fast | 0.408 mm | 4.371 mm | 4.457 mm | 4.380 mm | 24.287 mm |
| Slow | 1.854 mm | 2.348 mm | 2.697 mm | 7.082 mm | 22.073 mm |

The last column is the [original screening result](results/crossing/convergence.csv). In that screen the two walks diverge from settling onward. A conditional drift starts from an identical state and therefore answers a different question. The two results cannot be subtracted to attribute error to any particular stage. Smaller local differences on the plates leave the rigid failure unresolved. Heading, impulse and slip co-vary under feedback. These data cannot identify a causal friction mechanism or establish generality across resets.

## What could reverse the decision?

Keep the original 5 mm threshold. First inspect the first few contacts after the rigid tick-33 and slow tick-50 snapshots at matched motor times. Compare lateral impulse and heading before and after each load transfer. Use a prospectively specified correction to the simulator only if it resolves a measured timing or dynamics issue. Repeat the full independently settled [screen](CROSSING-DESIGN.md) on all three surfaces, with exact replay and the same contact, posture, travel and endpoint thresholds. Require replication on separately selected development starts before scaling. Preserve all earlier failures.

## Reproduction and data definitions

Use the [crossing installation](CROSSING.md#reproduce) and the existing archived trace digests. The [runner](fork_drift.py) uses the internal policy tick to keep the true mixed-resolution integration count. It restores positions, velocities, sensor state, controller, relaxation state, delay history and random state. The saved physics count remains unchanged. Each suffix adds 4 motor updates per tick and either 8 or 16 physics calls. The measured clock must agree to within 1 ns. The command at the boundary remains active. All branch data stay with the evaluator.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest -v test_fork_drift test_refinement test_crossing
python fork_drift.py --assets ../microduck-assets --out replay/fork
for name in fork_observations fork_differences; do
    cmp "results/$name.csv" "replay/fork/$name.csv" || exit 1
done
```

Positions use the initial heading frame. Each foot coordinate is its collision mesh centre at the checkpoint, including during swing. Normal impulse integrates over all top contacts for each foot separately on the approach and target. Slip integrates force-weighted horizontal contact speed on the target, with no footfall threshold. Both integrals start at the fork. The first threshold exceedance and peak are sampled at policy boundaries. A blank exceedance means none up to that checkpoint. The final row of each group is the end of the original walk. The 96 observation rows yield 48 paired rows.
