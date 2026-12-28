# Does load alone switch the engaged branch?

28 December 2026 · Follow-up specified after inspecting the [impact fixture](LADDER-DESIGN.md) and before running this ramp. All 48 threshold-enabled impact settings engaged at all three integration steps. That experiment could not separate changes of regime due to load alone. Preserve the impact result. This additional fixture tests a distinct loading path. Never pool its outcomes with either walking or impact.

## Mechanically fixed prediction

At the existing gap of 7.9 mm the relaxed spring carries 1,100 × 0.0079 = 8.69 N. The three existing dead weights are approximately 8.05, 8.39 and 8.98 N. The last exceeds this value. All three are below the 15.8 N threshold of the 2,000 N/m instantaneous elastic control. Predict that only the 95 g case engages at the end for the relaxed elastic guide and the Maxwell guide, and that no payload engages on the stiff elastic guide. This concerns the final state. A transient crossing followed by release counts separately.

## Intervention

Use both [fixtures](ladder.py), all three reference masses and both threshold settings. Use a relaxed initial state, a foot just touching the plate with zero velocity, zero gravity on every body and a smooth vertical force on the trunk from zero to the assembly's Earth weight over the existing 600 ms bench duration. Use a half-cosine ramp, sampled at the middle of each integration interval. No direct plate forcing. Hold the final force until the existing long-rest horizon of 8,000 ms. Keep both revolute springs and all original masses. This is a vertical loading rig. The prescribed force replaces distributed gravity, so joint torques and approach dynamics differ from a falling or walking robot.

Use memory at 800 ms, the matched instantaneous elastic guide and an additional purely elastic 1,100 N/m guide. Cross 2.5, 1.25 and 0.625 ms steps. Run all 108 trajectories and repeat in reverse order. Record first crossing, whether it ever engages, compression and engagement at 600, 2,400 and 8,000 ms, and expected static compression. Keep the 2,400 ms reading visible even if the late prediction is correct. The static prediction for the enabled case above the gap adds excess load divided by the combined stiffness to 7.9 mm. Below the gap, or with the branch disabled, use the primary stiffness alone. At equilibrium the Maxwell branch carries no load.

## Interpretation

Require identical replays, no stroke excursion, no warnings and agreement over all three steps. Count the threshold as engaged only when actual compression strictly exceeds the gap and the branch is enabled. Report raw penetration on the disabled control separately. Compare the disabled-minus-enabled compression at each horizon using the original 0.5 mm margin and same-sign contrasts larger than their full step range. Even a reproducible switch that falls below that margin fails the displacement screen. A static spring prediction is a competing explanation. No threshold, drive, load, horizon or tolerance will be selected by a learned score.
