# Approach to the seam under the corrected friction mapping

27 December 2026 · Engineering diagnostic · [Previous seam check](SEAM.md) · [Starting revision](https://github.com/CLMNTGQ/Demiurge/commit/28be9cf90477cd059adaf93289b713d8ea6e6cd3)

## Design before execution

Use the original exposed launch and command 6. The [earlier log](results/friction_loads.csv) has at least 24 complete policy ticks before any target touch on the native runs. Inspect the right foot at launch, 200, 400 and 460 ms (23 ticks). Check that all of these measurements precede any target touch, including cross-step runs. Use the same vertex on the right collision mesh throughout, selected once as the furthest forward vertex at the rigid 2.5 ms launch. Verify its velocity by both the rigid-body velocity formula and the world-point Jacobian. Also record the dynamic leading edge, which may come from a different vertex. Retain world coordinates relative to the seam at x = 0.

For each of three surfaces and two settling resolutions, branch the walk at launch, at 400 ms and at 460 ms. Each restart retains controller, solver, actuator, delay and plate memory. Vary only the integration step after the restart. Check the original trajectory digest on every native continuation, and reproduce the launch comparisons of the prior seam audit. Require exact replay in reverse order. Stop if a snapshot, clock, pre-contact assumption or replay check fails. No change to contact parameters, gait, sensor timing, support thresholds or initial conditions.

Log the first loaded right support before 700 ms and terminal XY drift. Compare both post-restart steps at the same origin. If any late restart changes the early support status or exceeds 5 mm of endpoint drift, divergence before that restart is unnecessary for that failure on that trajectory. Agreement would only localize sensitivity on this launch. This conditional diagnostic cannot replace independently settled validation. The downstream hold remains in force.

## What the restarts isolate

[Foot measurements](results/approach.csv) · [Paired continuations](results/restarts.csv) · [Runner](approach.py)

**The early support disagreement disappears with a shared approach through 400 ms. Endpoint drift persists.** Across both later restarts, changing the integration step never changes whether the right foot first carries load on the target before 700 ms. It can still change the onset time. Both slow-plate launches exceed the 5 mm endpoint tolerance at every restart.

| Surface | Settling step (ms) | XY drift from launch (mm) | From 400 ms (mm) | From 460 ms (mm) | Right onset after a 460 ms restart, coarse / fine (ms) |
| --- | ---: | ---: | ---: | ---: | --- |
| Rigid | 2.50 | 6.434 | 4.049 | 6.178 | 662.5 / 646.25 |
| Rigid | 1.25 | 6.868 | 10.101 | 4.159 | 627.5 / 625 |
| Fast | 2.50 | 2.753 | 7.945 | 1.967 | absent / absent |
| Fast | 1.25 | 15.612 | 2.552 | 4.262 | 627.5 / 625 |
| Slow | 2.50 | 8.708 | 6.889 | 10.740 | absent / absent |
| Slow | 1.25 | 20.393 | 6.325 | 6.831 | 627.5 / 625 |

Each drift compares 2.5 and 1.25 ms continuations from one shared state, measured at 2,400 ms. The two rows for each surface use different starting states. Onset times are absolute. An absent onset permits weaker or later contact. All clocks keep the original policy and motor periods.

At 460 ms, no run has touched the target. For a common 2.5 ms launch, using different steps from launch separates the sole marker by 0.722 mm and its velocity vectors by 17.921 mm/s. With a 1.25 ms launch those differences reach 4.079 mm and 27.087 mm/s. The values repeat across all three targets. A common prefix through 400 ms reduces those position differences to 0.270 and 0.306 mm. A common prefix through 460 ms sets both position and velocity differences to zero by construction.

All 36 continuations repeated exactly in reverse order within each pair. The 12 launch traces and every native continuation matched the earlier trace digests. A second run reproduced both tables byte for byte.

## Engineering decision

Keep the independent cold-start checks unchanged. Matching the state at 460 ms rules out accumulated *differences* before that point as a necessary condition for the remaining failures on these trajectories. The shared prefix still determines the state. This test cannot distinguish the remaining approach, contact dynamics and closed-loop corrections. These comparisons reuse one development start.

Next instrument the interval after 460 ms on the slow plate. Track per-foot impulses and pelvis velocity at motor boundaries through the first and second supports. Compare the first divergence with the next controller update, then repeat on separate development starts. Do not feed contact diagnostics into either study.

## Reproduce

Follow the [MicroDuck installation](CROSSING.md#reproduce) and run from the repository root with assertions enabled.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python approach.py --assets ../microduck-assets --out replay/approach
cmp results/approach.csv replay/approach/approach.csv
cmp results/restarts.csv replay/approach/restarts.csv
python -m unittest test_approach
```
