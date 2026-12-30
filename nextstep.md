# Démiurge engineering next steps · 30 December 2026

**Walking release on hold.** The [alternative contact model](LOCAL14.md) and [10 ms refinement](CONTACT.md) both fail the original walking criteria. All starts remain exposed. Dates are conditional review points.

## Controlled guides · independent engineering work

- [x] [Verified the horizontal guide](fixtures/README.md) against an independent implementation. All 140 configurations pass. These fixtures have no walking policy, foot contacts or robot release authority.
- [x] [Extended the coupling grid](fixtures/COUPLING.md) to secondary masses 0.30, 0.45 and 0.60 kg and link stiffness 70, 95 and 120 N/m. All 315 coupled cases pass the original criteria, including the previous 35. The center reproduces exactly.
- [x] [Locked and mobile link](mode_test/README.md) passed 280 cases, 28 controls and the overlap check. Keep all diagnostic data outside the sensor interface.
- [x] **Cycle 22 measurement review.** Preserve both native guide tables. [Prediction measurements](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/measurement22/README.md) and [decision bits](https://github.com/CLMNTGQ/probe-or-step/blob/main/measurement22/README.md) follow separate clocks and noise assumptions. The latter agree with nominal uncorrected native trajectories at 40, 100 and 200 ms to within 0.000029 mm. No robot sensor calibration follows.

## Completed

- [x] Replayed fixed-motor intervals and logged coupled loads, slip and velocity. Verified exact replay, including the original native hashes.
- [x] Compared both motor schedules and the adjacent window in 108 full walks. All six conditions failed the nine-case screen.
- [x] Added the [linear references](ADR/0004-linear-reference-scenes.md) and tested force and clocks. All three slopes still fail endpoint drift on the first start.
- [x] Checked [source excitation](EXCITATION-DESIGN.md) across the three starts. Command 5 is a no-contact control. Command 2 carries a material difference with unstable endpoints.
- [x] Logged [full gait curves](PHASE-DESIGN.md) at 50 Hz. The largest drift before the first possible plate contact is 3.411 mm. Eleven pairs exceed 5 mm at least once and nine finish above it.
- [x] [Crossed approaches and subsequent step sizes](RESTART.md). All 36 native hashes match. At fixed approach, 0/36 pairs exceed 5 mm at the second support comparison and 13/36 do at the endpoint. At fixed continuation step the corresponding counts are 8/36 and 19/36.
- [x] [Compared live control and full playback](FEEDBACK12.md) with both donor steps, preserving the motor loop and clocks. Every cross-step recipient lost upright alignment, including those on rigid ground.
- [x] Isolated the extra spring on [two guided contact fixtures](LADDER.md). Every enabled impact case engages it. Slow loading separates the highest payload but the relaxing plate crosses only after the walking horizon. These results have no release authority.

- [x] [Localized the first differences](FIRST-DIVERGENCE.md) at a 5 ms motor boundary in all nine live pairs. In the rigid replay, first touch is unchanged but the duration above 1 N crosses the 10 ms event threshold.
- [x] [Isolated hinges and imposed contact motion](ISOLATION.md). At coincident states normal forces agree, yet impulse estimates change with sampling. Only 4/9 complete walks pass the finest adjacent pair. The original 2.5 / 1.25 ms screen remains at 2/9 with the original motor timing.
- [x] [Crossed independent settling and walking grids](LAUNCH.md). With a common settled state, endpoint differences reach 35.66 mm. With a fixed walking step, changing the launch shifts endpoints by up to 46.68 mm.
- [x] [Exported the common rigid reference](BODY.md) with a separate reset reading. No reference load pair gives a consistently resolved floor-effect change across all starts.
- [x] [Compared the uninterrupted floor to the seam](LATERAL-SEAM.md) with both plates and three exposed starts. The 5 mm discrepancy can precede the leading foot reaching the boundary.
- [x] [Replayed 232 matched windows](LOCAL14.md) on commands 2, 5 and 6. The first interval has the same discrepancy across commands. The turn never touches the target and stays within 0.20 mm of the other endpoint.
- [x] [Rejected the elliptic cone](ADR/0007-isolate-contact-formulation.md) after 0/9 passes at the original steps. No default change.

## Cycle 22 · propagation from one motor interval

- [x] [Switch one integration interval](propagation/README.md) at each of 21 fixed times through 400 ms. Native hashes match 36/36. The change alone is sufficient for 58/756 endpoints to exceed 5 mm. All 12 forward native paths have at least one failure. The no-touch turn stays below 0.5 mm. Keep all three starts exposed. The multiple-interval fallback is unnecessary.
- [x] Recheck the [original qualification](REFRESH.md) separately, including rigid ground, fresh settlement and reversed forks. The three archived tables reproduce. The 2/9 original and 5/9 refreshed results remain on hold.

## Cycle 23 · early policy feedback

- [x] [Replayed five native policy actions](prefix23/README.md) on both grids in all 36 launch comparisons. Six of nine violations persisted, three resolved and none appeared. The motor torques first changed at 5 ms despite matching policy actions for 100 ms. The largest playback gap grew from 0.046 mm at 100 ms to 0.568 mm at 400 ms and 13.727 mm at 2,400 ms. These are separate maxima.
- [x] [Checked the plate contrast after the main analysis](prefix23/results/plate_shifts.csv). A signed forward contrast moved by as much as 10.061 mm under playback. Neither study receives walking data.

## 2 January 2027 · proposed motor diagnostic

- [ ] Before simulation, freeze a test of whether changes in commanded torque before 100 ms are necessary for the six remaining violations. Reuse all 36 quartets, the same native policy actions and the same 5 ms launch switch. Add paired native and switched branches receiving the same 20 native torque commands. Update the previous-torque state with the delivered command. Keep friction, damping, contact, delay and clock updates live. Resume autonomous control at 100 ms. This artificial intervention isolates the torque command channel only.
- [ ] Require exact unperturbed replay, matching prior traces, correct clocks and no falls. Stop interpretation on a failure. Report the same paired counts, new violations, intermediate shifts and both support times. A persistent violation rules out early torque changes as necessary on that path. A recovery alone cannot qualify a walk. Keep [full playback](FEEDBACK12.md) excluded.

## Conditional qualification of a revised candidate

- [ ] Repeat all three starts and three surfaces with independent settling at 2.5 and 1.25 ms. Require 9/9 under the [original criteria](REFRESH-DESIGN.md), including identical first two support sides in order, onset differences ≤20 ms, peak compression difference ≤0.5 mm, endpoint XY drift ≤5 mm and vertical alignment ≥0.5.
- [ ] Verify exact fixed-step replay, reversed order, delay queues, 200 Hz motor and 50 Hz policy clocks and pre-contact equality. After a full pass, audit 216 branch pairs and independent starts. Record label disagreements even inside XY tolerance.

## 5 and 12 January · conditional handoff

- [ ] Check the requested payloads and commands at both resolutions. Isolate linear, threshold, relaxation and preparation-history controls. Keep the fixed-material history check separate.
- [ ] Deliver versioned manifests, reset ancestry, hashes, sensor packets and separate evaluator traces to [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md) and [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step/blob/main/nextstep.md). Record the scope qualified or the exact unresolved failures.
