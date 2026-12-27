# Démiurge engineering next steps · 27 December 2026

**Release on hold.** The [latest screen](REFRESH.md) passes five of nine comparisons. Dates are proposed reviews. A failed prerequisite postpones dependent work. Preserve versioned replay for every failed candidate.

## 29 December · trace the contact discrepancy

- [ ] Fork the 460–465 and 465–470 ms windows after the motor update. Hold motor inputs fixed. Log right-foot normal and tangential impulses in a common frame, opposite-foot load, slip and pelvis velocity. Compare intact, normal-only and disabled right contact on private copies. Report coupled changes.
- [ ] Refine the intact 460–470 ms window alone, resume native feedback to 2,400 ms and compare against a neighbouring window. Reject a local repair that leaves endpoint failures.
- [ ] Version the [scenario schema](scenario.py) and [scene builder](crossing.py) to support the [planned](environment.yaml) 900 and 1,500 N/m linear references alongside legacy 1,100 N/m behaviour. Verify force versus displacement with memory and extra spring disabled before source collection.

## 2 January 2027 · qualify the candidate

- [ ] Repeat all three starts and three surfaces with independent settling at 2.5 and 1.25 ms. Require 9/9 under the [original criteria](REFRESH-DESIGN.md), including identical first two support sides in order, onset differences ≤20 ms, peak compression difference ≤0.5 mm, endpoint XY drift ≤5 mm and vertical alignment ≥0.5.
- [ ] Verify exact fixed-step replay, reversed order, delay queues, 200 Hz motor and 50 Hz policy clocks and pre-contact equality. After a full pass, audit 216 branch pairs and independent starts. Record label disagreements even inside XY tolerance.

## 5 and 12 January · conditional handoff

- [ ] Check the requested payloads and commands at both resolutions. Isolate linear, threshold, relaxation and preparation-history controls. Keep the fixed-material history check separate.
- [ ] Deliver versioned manifests, reset ancestry, hashes, sensor packets and separate evaluator traces to [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md) and [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step/blob/main/nextstep.md). Record the scope qualified or the exact unresolved failures.
