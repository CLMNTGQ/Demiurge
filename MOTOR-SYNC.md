# Does refreshing intermediate motor loads stabilize a crossing?

26 December 2026 · [Design](MOTOR-DESIGN.md) · [Source](motor_sync.py) · [Loads](results/motor_loads.csv) · [Trials](results/motor_trials.csv) · [Footfalls](results/motor_footfalls.csv) · [Screen](results/motor_convergence.csv)

**Reject the refresh as a sufficient repair.** The extra current-state evaluation at 5, 10 and 15 ms of each policy interval changes the forces seen by BAM. With the original settings and independent settling, final XY drift still exceeds 5 mm on all three surfaces. On the fast plate, the first two footfalls also miss the 20 ms timing limit. The rigid crossing gets worse. This branch leaves the production path unchanged.

| Surface | Original XY drift (mm) | Refreshed XY drift (mm) | Largest onset shift (ms) | Peak travel shift (mm) |
| --- | ---: | ---: | ---: | ---: |
| Rigid | 12.991 | 19.492 | 10 | 0 |
| Fast | 24.287 | 23.821 | 26.25 | 0.024 |
| Slow | 22.073 | 15.435 | 8.75 | 0.089 |

The screen compares 2.5 and 1.25 ms on one exposed start. We retain the 5 ms sensitivity runs. All nine baseline digests matched, each candidate replayed exactly across the fork and branch order, and both plate histories matched through all complete pre-contact intervals. Each trial had 480 motor updates, with 360 intermediate force refreshes and unchanged physics counts. The load table reports RMS differences over the 15 motor coordinates and 360 refreshes on candidate trajectories. No physical force reference was measured.

A [separate source audit](FRICTION-INDEX.md) found an indexing mismatch in the pinned BAM controller after this comparison. The timing test preserves that mapping. No combined treatment was tried.

## Reproduce

Follow the [crossing installation](CROSSING.md#reproduce).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python motor_sync.py --assets ../microduck-assets --out replay/motor
python motor_sync.py --assets ../microduck-assets --out replay/motor --mapping-only
for name in convergence trials footfalls loads mapping; do cmp results/motor_$name.csv replay/motor/motor_$name.csv || exit 1; done
python -m unittest -v test_motor_sync
```
