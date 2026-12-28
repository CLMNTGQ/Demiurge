# Démiurge engineering next steps · 28 December 2026

**Release on hold.** The [contact experiments](CONTACT.md) rule out the proposed 10 ms refinement as a sufficient repair. All starts remain exposed. Dates are conditional review points.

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

## 29 December · localize lateral drift before the next repair

- [ ] Keep all three starts and both finest step directions. Add an unbroken rigid control alongside the rigid seam and the two plates. Log displacement and lateral speed at reset, before the seam, at first geometry touch and at sustained support. Check queue state, torque and impulses on each foot. Preserve the existing force and duration definitions. A discrepancy before touching the seam cannot require the plate law.
- [ ] From matched snapshots around the first lateral discrepancy, replay the natural contact and prescribed foot path at both resolutions. Quantify common lateral drift and fast-minus-slow residual separately. Test the same mechanism on command 2 with command 5 as the no-plate-contact control. Do not select any physical parameters by study performance.

## 2 January 2027 · qualify a revised candidate

- [ ] Repeat all three starts and three surfaces with independent settling at 2.5 and 1.25 ms. Require 9/9 under the [original criteria](REFRESH-DESIGN.md), including identical first two support sides in order, onset differences ≤20 ms, peak compression difference ≤0.5 mm, endpoint XY drift ≤5 mm and vertical alignment ≥0.5.
- [ ] Verify exact fixed-step replay, reversed order, delay queues, 200 Hz motor and 50 Hz policy clocks and pre-contact equality. After a full pass, audit 216 branch pairs and independent starts. Record label disagreements even inside XY tolerance.

## 5 and 12 January · conditional handoff

- [ ] Check the requested payloads and commands at both resolutions. Isolate linear, threshold, relaxation and preparation-history controls. Keep the fixed-material history check separate.
- [ ] Deliver versioned manifests, reset ancestry, hashes, sensor packets and separate evaluator traces to [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md) and [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step/blob/main/nextstep.md). Record the scope qualified or the exact unresolved failures.
