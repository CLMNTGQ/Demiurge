# Démiurge engineering next steps · 29 December 2026

**Walking release on hold.** The [alternative contact model](LOCAL14.md) and [10 ms refinement](CONTACT.md) both fail the original walking criteria. All starts remain exposed. Dates are conditional review points.

## Controlled guides · independent engineering work

- [x] [Verified the horizontal guide](fixtures/README.md) against an independent implementation. All 140 configurations pass. These fixtures have no walking policy, foot contacts or robot release authority.
- [x] [Extended the coupling grid](fixtures/COUPLING.md) to secondary masses 0.30, 0.45 and 0.60 kg and link stiffness 70, 95 and 120 N/m. All 315 coupled cases pass the original criteria, including the previous 35. The center reproduces exactly.
- [x] [Locked and mobile link](mode_test/README.md) passed 280 cases, 28 controls and the overlap check. Keep all diagnostic data outside the sensor interface.
- [ ] **2 January 2027.** Preserve the fixture manifest for independent offline checks. Continue the walking perturbation work separately. The guide has no walking release authority.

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

## 29 December · measure propagation from one interval

- [ ] For each exposed start, plate and command 2, 5 or 6, clone the complete state at launch. Change only the first 5 ms integration grid, in both directions between 0.625 and 0.3125 ms. Rejoin the native grid with live feedback, original delay queues, motor timing, plate memory and random stream. Include a same-grid copy and a full alternate-grid walk from that same launch. Reproduce the native hash before interpreting a changed path.
- [ ] Repeat separately at the first motor interval of each 20 ms tick through 400 ms. Predefine the intervals independently of contact and endpoint outcomes. Compare the signed lateral deviation, velocity, contact order, delay, torque and XY after 20, 100 and 400 ms and at 2,400 ms. Keep every failure and all three starts. A single isolated interval exceeding 5 mm at the endpoint demonstrates sufficiency for that path. If none does, test accumulation over consecutive intervals before changing contact parameters. A short-window result cannot release a walking bank.

## 2 January 2027 · qualify a revised candidate

- [ ] Repeat all three starts and three surfaces with independent settling at 2.5 and 1.25 ms. Require 9/9 under the [original criteria](REFRESH-DESIGN.md), including identical first two support sides in order, onset differences ≤20 ms, peak compression difference ≤0.5 mm, endpoint XY drift ≤5 mm and vertical alignment ≥0.5.
- [ ] Verify exact fixed-step replay, reversed order, delay queues, 200 Hz motor and 50 Hz policy clocks and pre-contact equality. After a full pass, audit 216 branch pairs and independent starts. Record label disagreements even inside XY tolerance.

## 5 and 12 January · conditional handoff

- [ ] Check the requested payloads and commands at both resolutions. Isolate linear, threshold, relaxation and preparation-history controls. Keep the fixed-material history check separate.
- [ ] Deliver versioned manifests, reset ancestry, hashes, sensor packets and separate evaluator traces to [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md) and [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step/blob/main/nextstep.md). Record the scope qualified or the exact unresolved failures.
