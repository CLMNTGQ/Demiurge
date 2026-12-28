# Can lateral drift occur without a seam?

28 December 2026 · [Design](LATERAL-SEAM-DESIGN.md) · [Source](lateral_seam.py) · [Previous launch test](LAUNCH.md)

**Yes.** On an unbroken rigid box the endpoint changes by more than 5 mm on two of three exposed starts. At start 62027102 the two integration steps first differ by over 5 mm in XY at 370 ms on **all four surfaces**, before the leading sole reaches the nominal seam at 512.5 ms or later. This rules out a seam or a plate law as a necessary cause for that early discrepancy. Differences already present after independent settling and amplified during ordinary walking remain a simpler explanation.

## Endpoint displacement

Each cell gives the XY distance in mm followed by the signed lateral change in parentheses. Changes are 0.3125 ms minus 0.625 ms in each trajectory's local launch frame, at 2,400 ms with command 6 and 67.5 g. The last column gives the change in the fast minus slow endpoint vector.

| Start | Continuous | Rigid seam | Fast | Slow | Fast minus slow change (x, y) mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20261222 | 8.05 (−7.31) | 2.38 (−2.08) | 1.29 (−1.25) | 3.29 (+3.23) | +0.96, −4.48 |
| 62027101 | 2.62 (−1.88) | 2.93 (−0.25) | 5.85 (−5.65) | 4.56 (−4.51) | +0.89, −1.14 |
| 62027102 | 35.21 (+34.26) | 25.50 (+21.99) | 41.07 (+40.78) | 37.00 (+36.28) | −2.30, +4.49 |

On 62027102 the two plates share a mean lateral shift of +38.53 mm. Subtracting the two lateral shifts leaves +4.49 mm. A small change in the contrast can conceal unstable individual paths. On 62027101 only the fast plate finishes outside 5 mm, leaving room for sensitivity specific to a surface.

## What diverged before entry?

On 62027102 the first target geometry touch occurs at 622.1875 or 663.75 ms. First sustained support on the fast plate begins at 751.875 or 807.5 ms. On the slow plate it begins at 705 or 714.375 ms. The two rigid seam contacts meet sustained support from first touch. We retained the original 1 N for 10 ms onset and 0.5 N for 20 ms release.

On the continuous floor at 500 ms the XY difference has receded to 4.12 mm from a prior peak of 8.16 mm on the 5 ms motor grid. The lateral velocity difference is +87.62 mm/s. Left and right normal impulses since launch differ by −0.201 and +0.162 N·s. The corresponding tangential components along launch y differ by +0.020 and +0.067 N·s. The largest differences in stored commands, applied delayed targets and torque are 0.180 rad, 0.180 rad and 0.182 N·m at that instant. The delay random states agree at all 481 boundaries in each of the 12 comparisons. This does not isolate a causal contribution from feedback or contact.

## Checks and interpretation

- All 18 historical [path hashes](results/lateral_seam/paths.csv) match the [grid](results/grid/runs.csv). All six continuous runs replay exactly and have no target contact. The disabled target cannot qualify sustained support.
- At a fixed step, fast and slow [sensor readings](results/lateral_seam/prefix.csv) match at all six resets and 184/184 subsequent readings before target touch. Rigid seam and fast agree on all six resets and 138/138 readings through the common pre-entry clock. Enlarging the approach box changes all six resets and all 138 readings relative to the rigid seam. Pre-entry lateral differences reach 0.563 mm. Subtracting the rigid and continuous endpoints cannot isolate the seam's effect.
- [Event times](results/lateral_seam/events.csv) mark the start of the first flagged integration interval. Geometry touch can include detection at its closing policy boundary, with up to one integration step of timing ambiguity. Position, velocity and cumulative impulses stop at the start of that interval. Blank fields denote absent events.
- [Common readings](results/lateral_seam/common.csv) use the same clocks within each start. The two post-event readings include continuous runs at the same time as the other surfaces. L and R accumulate normal impulse on either floor for each sole with absolute vertical normal component ≥0.9. Lt and Rt accumulate signed lateral tangential impulse on the foot. The [paired differences](results/lateral_seam/pairs.csv) take the maximum absolute difference across queue elements or motors at each clock. Reset uses the last settling commands. Later readings use the update for the interval just completed.

## Engineering decision and review

**Keep both studies on hold.** Physical-JEPA must show that predicting a plate contrast survives checks on both absolute paths. Probe-or-Step must check whether its preferred action survives the same changes in integration step. These three exposed starts provide engineering evidence only.

- **29 December** — Compare matched restarts around the first discrepancy and test the same mechanism on command 2 with command 5 as a no-contact control. Stop a proposed repair if it only masks drift by subtraction or changes support definitions.
- **2 January 2027** — Require 9/9 under the [original criteria](REFRESH-DESIGN.md) at 2.5 and 1.25 ms with independent settling before auditing branch pairs. No change to the default step follows from this control.
- **5 and 12 January** — Review the requested command and load coverage and hand off only qualified traces to both studies. Otherwise document the failed checks.

Reproduce after [setup](SCENARIOS.md) with `bash verify_lateral_seam.sh ../microduck-assets`. The [table checks](test_lateral_seam.py) run with `python -m unittest -v test_lateral_seam`.
