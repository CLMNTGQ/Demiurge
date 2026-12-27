# Which friction torque belongs to each motor?

26 December 2026 · [Design](FRICTION-DESIGN.md) · [Isolated adapter](friction_index.py) · [Original reset](results/motor_mapping.csv) · [Force accounting](results/friction_loads.csv) · [Screen](results/friction_convergence.csv)

**The controller's lookup was wrong on this free-base model.** In the pinned BAM version, joint ID 6 denotes neck pitch. A MuJoCo DOF friction constraint labelled 6 acts on the left hip yaw. The free base occupies six velocity coordinates. This offsets the 15 controlled hinges by five indices. At the original rigid reset the joint-ID lookup misses five rows and assigns the other ten to different actuators. This issue was identified after the [separate timing experiment](MOTOR-SYNC.md).

We checked which generalized torques the DOF friction constraints actually apply. With all other rows zeroed, we multiplied constraint forces by the transposed constraint Jacobian. Grouping by DOF matched that projection exactly at every recorded motor update. The controller's new friction budgets also matched the budgets calculated with the projection. At least one component of the old lookup disagreed at all 4,320 walking updates (9 trials × 480 updates) on these corrected trajectories. That comparison uses the same states for both lookups. It cannot count mismatches on earlier archived trajectories.

## Correct force accounting leaves a convergence problem

The [trials](results/friction_trials.csv) keep the original sampling schedule. All nine baseline digests matched, the corrected forks replayed exactly, and pre-contact commands and sensors agreed across plate materials. Two complete runs reproduced all four corrected tables byte for byte. The original controller and pinned assets are unchanged.

| Surface | Endpoint drift (mm) | Largest onset shift (ms) | First two feet at 2.5 / 1.25 ms | Decision |
| --- | ---: | ---: | --- | --- |
| Rigid | 4.947 | 37.5 | RL / RL | Hold |
| Fast | 11.904 | 235 | LR / RL | Hold |
| Slow | 20.321 | 220 | LR / RL | Hold |

The rigid endpoint meets 5 mm but the 20 ms timing check fails. The moving plates also change first support side. The two onset shifts there compare ordinal events with different feet. They cannot be read as a delay of the same physical event. These are engineering results for one exposed launch. No training or transfer is justified by the improvement in endpoint drift.

**Next diagnostic.** The [contact log](results/friction_footfalls.csv) shows a right-foot load at 625 ms on both plates at the finer step. Under the coarser step the first qualifying plate load is left. Compare seam contact, normal impulse and approach foot pose before that right-foot load from the same corrected launch at both steps. Retain the cold-start test and the existing force thresholds. Keep the two controller versions distinct. The historical event analysis and policy archives have no validation under the revised adapter.

## Reproduce

Follow the [crossing installation](CROSSING.md#reproduce). The tests include a reduced hinge model with and without a floating base.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python motor_sync.py --mapping-only --assets ../microduck-assets --out replay/friction
python friction_index.py --assets ../microduck-assets --out replay/friction
cmp results/motor_mapping.csv replay/friction/motor_mapping.csv
for name in convergence trials footfalls loads; do cmp results/friction_$name.csv replay/friction/friction_$name.csv || exit 1; done
python -m unittest -v test_motor_sync
```
