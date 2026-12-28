# Démiurge engineering next steps · 28 December 2026

**Release on hold.** The [contact experiments](CONTACT.md) rule out the proposed 10 ms refinement as a sufficient repair. All starts remain exposed. Dates are conditional review points.

## Completed

- [x] Replayed fixed-motor intervals and logged coupled loads, slip and velocity. Verified exact replay, including the original native hashes.
- [x] Compared both motor schedules and the adjacent window in 108 full walks. All six conditions failed the nine-case screen.
- [x] Added the [linear references](ADR/0004-linear-reference-scenes.md) and tested force and clocks. All three slopes still fail endpoint drift on the first start.
- [x] Checked [source excitation](EXCITATION-DESIGN.md) across the three starts. Command 5 is a no-contact control. Command 2 carries a material difference with unstable endpoints.
- [x] Logged [full gait curves](PHASE-DESIGN.md) at 50 Hz. The largest drift before the first possible plate contact is 3.411 mm. Eleven pairs exceed 5 mm at least once and nine finish above it.
- [x] [Crossed approaches and subsequent step sizes](RESTART.md). All 36 native hashes match. At fixed approach, 0/36 pairs exceed 5 mm at the second support comparison and 13/36 do at the endpoint. At fixed continuation step the corresponding counts are 8/36 and 19/36.

## 29 December · measure amplification through feedback

- [ ] Freeze a comparison between live feedback and replay of the policy outputs recorded after the pre-contact snapshot. Use both donor steps, retain the motor loop, delay queues, clocks and the rigid control. Require exact native trajectories for each donor before interpreting any change.
- [ ] Compare the paired XY paths through the second loaded support and the endpoint. Report command, motor and contact divergence, missing supports and changes of side order. Persistence under policy replay leaves the actuator and contact models to test separately.
- [ ] Check whether the same mechanism explains command 2. Preserve 5 for body information and as a negative material control. Do not select simulator settings based on a learning score.

## 2 January 2027 · qualify a revised candidate

- [ ] Repeat all three starts and three surfaces with independent settling at 2.5 and 1.25 ms. Require 9/9 under the [original criteria](REFRESH-DESIGN.md), including identical first two support sides in order, onset differences ≤20 ms, peak compression difference ≤0.5 mm, endpoint XY drift ≤5 mm and vertical alignment ≥0.5.
- [ ] Verify exact fixed-step replay, reversed order, delay queues, 200 Hz motor and 50 Hz policy clocks and pre-contact equality. After a full pass, audit 216 branch pairs and independent starts. Record label disagreements even inside XY tolerance.

## 5 and 12 January · conditional handoff

- [ ] Check the requested payloads and commands at both resolutions. Isolate linear, threshold, relaxation and preparation-history controls. Keep the fixed-material history check separate.
- [ ] Deliver versioned manifests, reset ancestry, hashes, sensor packets and separate evaluator traces to [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md) and [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step/blob/main/nextstep.md). Record the scope qualified or the exact unresolved failures.
