# Does the early right foot load follow the launch or the integration step?

26 December 2026 · Follow-up after [the DOF repair](FRICTION-INDEX.md) · Engineering only

## Plan fixed before the matched launches

Use the same exposed start, actuator adapter, command 6 and 2,400 ms clock on rigid, fast and slow supports. On each surface independently settle at 2.5 and 1.25 ms. Restore each launch at both steps with all controller, delay and solver state retained. Change only the integration step, substep count and matching relaxation update after restoration. Require the two native runs to reproduce the corrected digests and each continuation to repeat in reverse order. Stop on any mismatch.

Measure right-foot contact through 700 ms, the first policy boundary after the observed early right loading window at 625–693.75 ms on the plates. Apply the original force hysteresis to the full records. At the start of each integration interval measure the right sole mesh bounds relative to the seam at x = 0, contact position, top forces on approach and target, and any target contact with absolute vertical normal component below 0.9. Count simultaneous positive top forces on both boxes. A sole spanning the seam is distinct from a non-top contact. Keep full endpoints and missing contacts.

If a fixed launch changes early right support status with step size, settling variation is unnecessary for that discrepancy. If both suffix resolutions agree within each launch but the two launch groups differ, the launch state is sufficient to explain the status change here. Neither pattern by itself proves which physical mechanism caused the drift. No changes to the thresholds or solver.

## Results on this launch

[Matched launches and endpoints](results/seam.csv) · [Runner](seam_audit.py) · [Original corrected footfalls](results/friction_footfalls.csv)

**Neither settling nor walking resolution alone predicts the discrepancy.** On each plate an early right support occurs only when both phases use 1.25 ms. Keeping that exact launch and changing just the walk removes it. Keeping the finer walk and changing just the launch also removes it. The launch state and the subsequent integration both matter on this reset.

| Surface | Settling step (ms) | Right onset with 2.5 ms walk | Right onset with 1.25 ms walk | Final XY separation (mm) |
| --- | ---: | ---: | ---: | ---: |
| Rigid | 2.5 | 662.5 ms | 651.25 ms | 6.434 |
| Rigid | 1.25 | None | 625 ms | 6.868 |
| Fast | 2.5 | None | None | 2.753 |
| Fast | 1.25 | None | 625 ms | 15.612 |
| Slow | 2.5 | None | None | 8.708 |
| Slow | 1.25 | None | 625 ms | 20.393 |

Each row compares two walks from the same launch. “None” means no qualifying right onset before 700 ms. It allows a weaker contact. All 12 traces replayed exactly in reverse execution order within launch. Native digests and early onsets agree with the corrected crossing.

**The right sole loads both top surfaces at once.** At 625 ms on each affected plate its x extent is approximately −46.83 to +8.92 mm. The approach carries about 6.28 N and the plate 1.38 N at onset. At the finer launch and coarser walking step the plate instead peaks below 0.49 N in the window. No non-top right contact appears during the window on the two affected plate traces. A non-top contact is present for 3.75 ms on each coarser launch with the finer walk, without a qualifying early right support. A side contact is neither necessary nor sufficient for the observed early support in these four plate cases.

The force peaks, impulses and durations cover [0, 700 ms). The top-load duration counts any positive right normal force on the target. A loaded support still requires at least 1 N for 10 ms. The two-foot timing checks and final 5 mm limits remain in force. Even the slower plate's coarser launch has 8.708 mm separation without an early support at either resolution. This event cannot fully explain endpoint drift.

**Next test.** Compare approach toe position and velocity before the earliest contact from matched launches. Separate differences already present at the seam from divergence after contact. Keep all labels evaluator-only.

## Reproduce

Use the [crossing installation](CROSSING.md#reproduce).

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python seam_audit.py --assets ../microduck-assets --out replay/seam
cmp results/seam.csv replay/seam/seam.csv
```
