# Does an action difference survive a change of time step?

23 December 2026 · [Design before the comparison](ACTION-DESIGN.md) · [Endpoints](results/action_endpoints.csv) · [All scores](results/action_drift.csv) · [Prior single-command study](FORK-DRIFT.md)

## Verified progress

We can now test a proposed world-model target on all eight corrections from exactly the same state. At 2.4 s, the XY separation between two commands on the same surface is **94.052 mm RMS**. Changing the suffix integration step shifts that separation vector by **5.282 mm RMS**. In 159 of 168 comparisons, the forward difference keeps its sign and exceeds its own step sensitivity at both resolutions.

What does the floor change about that choice? For each command pair, we subtracted the slow-plate response from the fast-plate response. The resulting XY signal shrinks to **7.336 mm RMS**, with **6.903 mm RMS** sensitivity to integration step. Only **12 of 56** forward differences pass the same sign and magnitude check. A model could reproduce the large separation between actions while missing the smaller effect of the surface on that separation.

## Failures and limitations

**Subtraction increased RMS drift in each of the six snapshots.** At the endpoint the pooled drift grew from **3.650 mm** for positions to **5.282 mm** for their pairwise differences. Only 8.37% of the squared drift was a shared translation within snapshots. The [centering identity](ACTION-DESIGN.md) requires more than 56.25% for the subtraction to lower RMS drift. This tests the size of the shared component. It does not identify which contacts or controller updates generated the residual.

| Snapshot | Origin step | Position RMS drift | Pair RMS drift | Maximum pair drift | Pairs over 5 mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rigid | 2.50 ms | 3.586 mm | 5.059 mm | 10.309 mm | 7/28 |
| Rigid | 1.25 ms | 2.244 mm | 3.253 mm | 5.325 mm | 3/28 |
| Fast | 2.50 ms | 3.581 mm | 5.389 mm | 9.635 mm | 13/28 |
| Fast | 1.25 ms | 3.855 mm | 5.519 mm | 10.447 mm | 13/28 |
| Slow | 2.50 ms | 3.083 mm | 4.074 mm | 6.479 mm | 9/28 |
| Slow | 1.25 ms | 4.985 mm | 7.425 mm | 13.961 mm | 19/28 |

**Keep the hold on downstream use.** Six of 48 individual endpoint drifts and 64 of 168 pair drifts exceed 5 mm. These conditional comparisons leave the [original independently settled test](CROSSING.md) and its three failures intact. Neither step establishes the true physical response. This single exposed launch gives no population estimate. The two origin steps, command pairs and horizons are dependent. Fast and slow have different histories at the decision boundary. Their difference combines that history and the subsequent response. These diagnostics cannot establish a memory effect, a useful probe or a forecast advantage.

## What changes between 400 ms and the endpoint?

The prefix is always 1 s of command 6. The first two rows pool six snapshots. The next two compare the plates at the same origin step, with 28 pairs for each of the two origins. The signal is the RMS length of a contrast over both suffix resolutions. Drift is the RMS length of the difference between those two vectors. A weak pair has drift at least as large as its smaller signal length. The forward check uses only the signed forward component and requires both absolute values to exceed their absolute difference.

| Contrast | After fork | XY signal | XY drift | Weak pairs | Forward check passed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two actions on one surface | 400 ms | 13.835 mm | 1.151 mm | 2/168 | 159/168 |
| Two actions on one surface | 1,400 ms | 94.052 mm | 5.282 mm | 0/168 | 159/168 |
| Fast minus slow action differences | 400 ms | 1.443 mm | 1.217 mm | 23/56 | 27/56 |
| Fast minus slow action differences | 1,400 ms | 7.336 mm | 6.903 mm | 37/56 | 12/56 |

**Illustration selected after scoring.** Compare switching to arc 2 with continuing forward 6. From a 2.5 ms prefix, the terminal forward effect of that switch is −24.431 mm on the fast plate and −23.671 mm on the slow plate at the coarser suffix step. At the finer step it is −23.985 and −25.896 mm. The floor effect on the action difference flips from −0.760 to +1.911 mm. From a 1.25 ms prefix the corresponding effects are +9.614 and +5.396 mm. Changing the prefix changes the initial state for this diagnostic. This example concerns a correction after a shared forward command, distinct from choosing the arc at launch.

## Next discriminating test

Before fitting a model to these targets, test whether the same small forward effects survive event alignment. Record the first loaded support after the fork on each branch, using the [existing force rule](CROSSING-DESIGN.md). Compare forward differences at that event and at the same elapsed policy time across resolutions. Count any missing event or side change as a failure. If event alignment does not improve the sign and magnitude check, drop timing as the simple explanation. Keep fixed-time endpoints throughout. Only a documented simulator repair followed by the full original screen and independent development launches can reopen downstream use.

## Reproduction and safeguards

Use the [crossing dependencies and external assets](CROSSING.md#reproduce). The [runner](action_drift.py) reproduced all six command-6 digests, restored the 50-tick snapshots and ran 96 distinct closed-loop suffixes in both orders. All reversed traces and all native-step command-6 continuations matched exactly. No branch was excluded. Minimum suffix alignment was 0.9949. The 192 rows describe two checkpoints per branch. The [checks](test_action_drift.py) reconstruct the summary from the rounded XY table by direct enumeration and compare command 6 with the earlier archive. No learner or controller receives the evaluator tables.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python -m unittest -v test_action_drift test_fork_drift test_refinement test_crossing
python action_drift.py --assets ../microduck-assets --out replay/action
for name in action_endpoints action_drift; do
    cmp "results/$name.csv" "replay/action/$name.csv" || exit 1
done
```
