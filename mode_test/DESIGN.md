# Does a moving secondary mass change the response of the guide?

29 December 2026 · Engineering protocol before computing the new panel · [Base fc9a632](https://github.com/CLMNTGQ/Demiurge/commit/fc9a632b064ffb360f022762283cee5aa5d16063) · [Original guide](../fixtures/DESIGN.md)

## Mechanical control

Simply adding a spring, a damper and a second moving mass at once confounds a change in the local restoring force with feedback from another moving coordinate. Ground the far end of the same link at zero for the locked control. Its primary force contribution is −95x − v. Releasing it adds +95y + w to that expression. At identical initial conditions the feedback term is initially zero. Both conditions keep the primary motion equation and physical memory in SI units.

- Primary motion obeys x' = v and m v' = −k x − 3 v − 80(x − r) − b 260 max(x − 0.010, 0) − F with r' = (x − r)/τ.
- Locked uses F = 95x + v and y = w = 0. Compile the exact constraint by eliminating the secondary coordinate and adding 95 N/m and 1 N·s/m to the primary spring and damper. Store zero for the unused secondary grounding stiffness.
- Mobile uses F = 95(x − y) + (v − w), y' = w and 0.45 w' = F − Kᵧ y − 1.2 w. Keep the link stiffness and damping fixed while varying Kᵧ over 35, 140 and 560 N/m. This changes the dynamic response as well as its timing.
- The 10 mm threshold spring is either disabled (b = 0) or enabled (b = 1). The relaxing branch and all other terms remain identical. Only launch velocity is nonzero at reset.

## Fixed panel and acceptance

Cross the four modes with both threshold settings, all seven original mass, stiffness and relaxation triples and all five original speeds, for 280 engineering paths. Use MuJoCo RK4 at 0.25 and 0.125 ms and a separate first-order scalar RK4 reference at 0.0625 ms. MuJoCo uses the original numerical memory coordinate with invariant r + τ r' = x. Record the primary displacement in mm after every 20 ms through 500 ms. Check the reverse order of cases and steps in each mode using the full integration state. Require all 280 rows to pass.

- At every sample, the finer native step must agree with the reference and the two native steps must agree with one another within 0.001 mm. No warnings, clock error below 1 ns and absolute memory invariant error below 10⁻¹⁰ m. Require byte-identical replay and retain failed cases.
- The mobile, threshold-enabled cases at 140 N/m must reproduce the archived 35 finest-step and scalar paths at file precision. At fixed 1 kg, 200 N/m, τ = 0.16 s and 0.15 m/s, require identical displacements with and without the threshold if the spring remains inactive. At that reference and 0.60 m/s require threshold engagement and some displacement change in every mode. Under the disabled threshold the system is linear. Check scaling of the 0.15 m/s traces by four against the 0.60 m/s traces within 10⁻⁹ mm across all settings and configurations.
- Compare mobile minus locked displacement at 200 ms, the peak absolute difference over 25 samples and the change in first positive-to-nonpositive zero crossing for each matched configuration and speed. Locate the first crossing by linear interpolation at the 20 ms recording resolution and leave it blank if absent. Mark any excursion above the activation limit at the native RK4 stages separately from the threshold switch. Retain all settings and both signs. Report separately how often mobile displacement differs by more than twice the per-path engineering tolerance at 200 ms. This descriptive comparison is not a scientific effect threshold.

Publish neutral case IDs, parameters, evaluator-only diagnostic columns, time series and a manifest. There are no training draws, family assignments, sensor noise, controller changes, robot traces or study release rights here. An offline consumer must generate its own permitted inputs. Checkpoint on 2 January 2027 for engineering review, 5 January for independent study checks, 8 and 12 January for interpretation and a decision. A further mechanism on 19 January is conditional.
