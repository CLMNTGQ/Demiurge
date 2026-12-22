# Where does the crossing drift begin?

22 December 2026 · Follow-up engineering diagnosis after seeing the initial endpoint drift. Keep the [original decision](CROSSING-DESIGN.md) unchanged. The rigid crossing already misses the 5 mm endpoint tolerance, so changing only the plate memory cannot fix the problem.

Keep command 6, launch seed, load and gap unchanged. Compare 2.5, 1.25, 0.625 and 0.3125 ms, with identical 50 Hz policy and 200 Hz motor schedules. For each of the rigid, fast and slow supports, run two conditions.

1. Settle and walk at the same resolution for each run, as in the original comparison.
2. Settle once at 2.5 ms, restore that same state (including the delay queue) and change only the physics step after launch. Hold the motor interval fixed and recompute the internal relaxation update.

Check agreement at the common 2.5 ms setting. Log position differences at 0.4, 0.8, 1.0, 1.6 and 2.4 s, the first policy tick exceeding 5 mm and the first tick of target contact. Compare adjacent steps and the full range. The conditional test can rule out settling as the only cause. Differences between these two tests are not additive because the policy is closed loop. A favourable adjacent pair cannot replace the original comparison.

## Does the divergence require different policy outputs?

After the shared-launch comparison, add a controller diagnostic at 2.5 and 1.25 ms only. Keep the 2.5 ms launch identical at both resolutions. Save the 120 outputs of the high-level gait policy at each resolution. Replay each sequence at both steps, preserving the 200 Hz motor feedback, queue and unconstrained foot contacts. Require an exact replay at the recording resolution. A diverging trajectory under a shared sequence shows that changes to the high-level policy output are unnecessary for that divergence. This artificial intervention cannot establish how the original policy would perform in other settings.

## Results on this launch

[All step pairs and checkpoints](results/refinement.csv) · [Action replay](results/feedback.csv) · [First-second contacts](results/prefix.csv)

| Surface | Terminal drift, separate settling | Terminal drift, identical launch | First tick above 5 mm, separate settling |
| --- | ---: | ---: | ---: |
| Rigid | 12.991 mm | 2.488 mm | 63 |
| Fast | 24.287 mm | 5.791 mm | 53 |
| Slow | 22.073 mm | 3.856 mm | 54 |

At 2.5 versus 1.25 ms, every independently settled crossing remains within 3 mm at 1 s. The largest drift is lateral at 2.4 s. Matching the entire launch reduces terminal drift substantially, yet even under this control the fast plate exceeds the 5 mm criterion. At 1.25 versus 0.625 ms with the same launch the fast and slow drifts reach **33.628 and 27.169 mm**. At 0.625 versus 0.3125 ms they are 2.839 and 1.166 mm. Refinement is nonmonotone. Selecting the best resolution pair after inspection would conceal this sensitivity.

At the recording resolution every replay of high-level outputs reproduces the full trace exactly. Across resolutions, the robot loses its upright posture in **all six** fixed-sequence comparisons. Final separation ranges from 248.9 to 255.4 mm, including falls. With live gait feedback and identical starting state, minimum alignment remains above 0.996 across surfaces. Feedback is stabilising on these trajectories. The fixed-sequence intervention removes adaptation and cannot partition endpoint drift into additive causal components.

## What reaches the decision boundary?

A separate [timing check](prefix_check.py) executes direct motion, the composite probe and waiting through tick 50. For each prefix, two surfaces and both steps, an uninterrupted run agrees with a fork at tick 30. All 12 traces have a loaded contact by 1 s. In all six paired comparisons the first differing sensor vector coincides with the first interval with target contact, at tick 34 or 35 (680 or 700 ms). The composite probe first differs at tick 34 at both steps. The recording ends at tick 50. This diagnostic never runs a suffix selector.

These are paired floating-point differences on one reset. Single-history identification, task success and calibration remain open. No downstream training or probe ranking uses these results.

**Next test.** On rigid ground first, compare paired divergence from snapshots just before target contact and at tick 50. Inspect lateral foot placement, normal impulses, friction transitions and heading over the next 20 ms, 100 ms and 400 ms. Repeat on the two plates only after checking the rigid replay. Keep the end-to-end thresholds and all failed runs. Before scaling, repeat the numerical screen on additional development starts selected independently of performance.

## Reproduce

Use the [crossing dependencies and assets](CROSSING.md#reproduce) and run from the project root.

```bash
python -m unittest -v test_refinement
python refinement.py --assets ../microduck-assets --out replay/refinement.csv
python feedback_check.py --assets ../microduck-assets --out replay/feedback.csv
python prefix_check.py --assets ../microduck-assets --out replay/prefix.csv
for file in refinement feedback prefix; do
    cmp "results/$file.csv" "replay/$file.csv" || exit 1
done
```

[Step comparison](refinement.py) · [Controller intervention](feedback_check.py)
