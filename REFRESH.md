# More consistent footfalls still leave endpoint errors

27 December 2026 · [Three-start protocol](REFRESH-DESIGN.md) · [Engineering decision](ADR/0007-isolate-contact-formulation.md) · [Motor interval measurements](INTERVAL.md)

**Do not release the corrected trajectories for learning or model comparison.** Refreshing the motor loads passes the full screen in five of nine start and surface combinations. The original timing passes two. Refreshing achieves matching support order and onset differences of at most 20 ms throughout. Four endpoints still exceed 5 mm. The three starts are engineering perturbations, with each start repeated on all three surfaces.

## Change only the time at which BAM reads the forces

Both arms use the verified velocity-coordinate friction mapping. At the three intermediate updates of each 20 ms policy tick, the experimental arm evaluates dynamics on a private copy and uses those forces for the motor update. The original arm keeps its sampling schedule. The 200 Hz motor clock, delay, policy and contact parameters stay fixed. The same rule applies during settling and walking. Every step size settles independently.

| Engineering start | Surface | Original XY drift (mm) | Refreshed XY drift (mm) | Refreshed onset shift (ms) | Refreshed decision |
| --- | --- | ---: | ---: | ---: | --- |
| 20261222 | Rigid | 4.947 | 16.108 | 7.50 | Hold |
| 20261222 | Fast | 11.904 | 10.612 | 11.25 | Hold |
| 20261222 | Slow | 20.321 | 12.947 | 6.25 | Hold |
| 62027101 | Rigid | 0.534 | 0.095 | 2.50 | Pass |
| 62027101 | Fast | 6.753 | 3.327 | 7.50 | Pass |
| 62027101 | Slow | 2.452 | 2.705 | 3.75 | Pass |
| 62027102 | Rigid | 6.894 | 2.927 | 11.25 | Pass |
| 62027102 | Fast | 1.173 | 7.931 | 16.25 | Hold |
| 62027102 | Slow | 8.435 | 4.168 | 10.00 | Pass |

A row compares 2.5 ms against 1.25 ms for command 6, 67.5 g payload and 2,400 ms of walking. The original rigid reference passes the distance limit alone and fails timing. The original fast run on 62027102 misses timing by exceeding the 20 ms limit with a 93.75 ms shift. Refresh improves the timing there and worsens the endpoint. The 5 ms runs on the reference are sensitivity checks only. All 42 complete trials replicated after an independent reset with the branch order reversed. All nine corrected reference digests matched. Every plate pair had identical public commands and observations before contact.

[Screen with all criteria](results/refresh_screen.csv) · [Trials](results/refresh_trials.csv) · [Footfalls](results/refresh_contacts.csv) · [Versions, inputs and hashes](results/refresh_manifest.json) · [Adapter](refresh.py)

## Does support history survive a change of integration step?

The [fixed-material check](HISTORY-DESIGN.md) keeps the 800 ms plate and original sampling schedule. Give the same plate a 5 mm indentation for 400 ms and release the analytical lock after 100 or 1,000 ms of rest at zero travel. Compare shorter minus longer rest on second-support peak travel. Retain the no-memory, 8 s rest, unprepared and identical replay controls. The 36 full trials repeated in reverse order.

| Start | Contrast at 2.5 ms (mm) | Contrast at 1.25 ms (mm) | Same support order in all four walks | Both histories converge |
| --- | ---: | ---: | --- | --- |
| 20261222 | +0.397 | +5.512 | No | No |
| 62027101 | +0.216 | +0.308 | Yes | No |
| 62027102 | +0.305 | +0.309 | Yes | No |

The large 5.512 mm contrast compares different second feet. The other starts remain below the 0.5 mm exploration threshold. None passes. Before first touch, the prepared states retain different internal deformations despite identical public readings in all six paired checks. Removing the memory branch makes both rest conditions reproduce the same entire trace. The extra spring remains present. The analytical preparation does not establish a realizable latch.

[Preparation pairs](results/history_pairs.csv) · [Observations](results/history_checks.csv) · [All histories](results/history_trials.csv) · [Runner](history_check.py)

## Can a small displacement still change a success label?

The existing [72-pair scenario](SCENARIOS.md) uses the corrected mapping and original sampling on **one** exposed start. Recompute final success for five goals and four radii per pair, requiring alignment of at least 0.5. Of 1,440 dependent binary comparisons, 46 change. Six changes occur among the 300 comparisons whose underlying endpoint drift is at most 5 mm. These comparisons cover only 15 trajectories per resolution.

For each initial motion and each goal and radius, compare the successful subset of eight continuations. At least one of the two plate sets changes in 22 of 60 contexts. In none of the 60 are both sets nonempty and disjoint at either resolution. This checks labels on one launch. It does not evaluate a decision policy. Across the 24 fast-minus-slow forward displacement contrasts, 18 keep their sign and only eight also exceed their step sensitivity in magnitude at each step. No other payload appears in this scenario.

[Label masks](results/stability_labels.csv) · [Plate pairs](results/stability_pairs.csv) · [Signed effects](results/stability_effects.csv) · [Recomputation](stability.py)

## Reproduction and follow-up

After [installing the assets](CROSSING.md#reproduce), run `bash verify_refresh.sh ../microduck-assets` from the repository root. To reuse verified local scenario packs, append the coarse and fine directories in that order. The runner validates their contents, recompiles every table and compares it byte for byte. `python -m unittest discover` checks the committed summaries without external robot assets.

For the next engineering comparison, keep all three starts and compare the normal and tangential contributions of approach contact separately, on isolated motor intervals first. Evaluate a physically justified repair on the complete unmodified crossing screen before changing any default. Record unstable task labels even if the global drift criterion passes.
