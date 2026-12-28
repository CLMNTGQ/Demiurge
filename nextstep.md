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

## 29 December · localize divergence before choosing a repair

- [x] Test [bounded policy playback](SHORT-REPLAY.md) at 20, 40 and 100 ms. Keep both donor directions and live control. Do not select a duration by its terminal distance.
- [ ] At identical motor boundaries, log the earliest disagreement in requested torque, friction state, contact set and applied force for rigid and deformable surfaces. Track divergence around the first change in support order, including paths that still satisfy XY tolerance. Preserve command 5 as the no-contact reference.
- [ ] Separate actuator integration from contact integration. Run an isolated joint replay under the recorded targets and a prescribed-motion contact check with the same foot trajectory. Compare both against a finer step before proposing a change. Leave the default unchanged unless the complete walking screen passes.

## 2 January 2027 · qualify a revised candidate

- [ ] Repeat all three starts and three surfaces with independent settling at 2.5 and 1.25 ms. Require 9/9 under the [original criteria](REFRESH-DESIGN.md), including identical first two support sides in order, onset differences ≤20 ms, peak compression difference ≤0.5 mm, endpoint XY drift ≤5 mm and vertical alignment ≥0.5.
- [ ] Verify exact fixed-step replay, reversed order, delay queues, 200 Hz motor and 50 Hz policy clocks and pre-contact equality. After a full pass, audit 216 branch pairs and independent starts. Record label disagreements even inside XY tolerance.

## 5 and 12 January · conditional handoff

- [ ] Check the requested payloads and commands at both resolutions. Isolate linear, threshold, relaxation and preparation-history controls. Keep the fixed-material history check separate.
- [ ] Deliver versioned manifests, reset ancestry, hashes, sensor packets and separate evaluator traces to [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md) and [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step/blob/main/nextstep.md). Record the scope qualified or the exact unresolved failures.
