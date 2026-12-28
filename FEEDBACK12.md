# Does sharing policy outputs prevent divergence?

28 December 2026 · [Protocol](FEEDBACK12-DESIGN.md) · [Runner](feedback12.py) · [Summary](results/feedback12/summary.csv)

**Keep live policy feedback.** On command 6, replaying the same recorded policy outputs at both integration steps increases the final discrepancy in both donor directions for 35 of 36 saved approaches. One history is donor-dependent. Every cross-step playback loses upright alignment. The policy appears to correct disturbances in this test. Removing its response for the full suffix changes the motion so much that final distances cannot estimate a small feedback gain.

## Command 6 at 67.5 g

Each of the 18 [original cases](RESTART.md) contributes two independently settled histories. Save each at the archived pre-contact boundary. From that exact state, record the two native policy sequences at 50 Hz and replay each at both step sizes, preserving the 200 Hz motor feedback and delay queue. The live paths reproduce all 72 archived hashes. All 72 own-step replays match the live trajectories, policy outputs, delayed targets and motor torques exactly. Reversing the cross-step playback order is exact.

| Policy after restart | Median gap at second support (mm) | Median final gap (mm) | Final gap above 5 mm | Paths below alignment 0.5 |
| --- | ---: | ---: | ---: | ---: |
| Live | 0.271 | 3.998 | 13/36 | 0/72 |
| Shared 2.5 ms donor | 0.298 | 234.724 | 36/36 | 36/72 |
| Shared 1.25 ms donor | 0.279 | 24.949 | 36/36 | 36/72 |

Both directions exceed the terminal limit for all 13 live failures and all 23 previously passing endpoints. This includes all 12 rigid histories. Only the cross-step recipient loses alignment. No second support is missing. In the 2.5 ms donor comparison one history changes support order and the largest second-onset shift reaches 218.75 ms. Each early time here includes the latest second onset among six paths from **one** saved history. This differs from the earlier four-path timing across two histories. No early XY gap exceeds 5 mm.

Identical delayed targets leave different torques. Median maximum absolute torque differences are 0.088 N m live, 0.235 with the coarse donor and 0.300 with the fine donor. Median cumulative plate impulse gaps across both soles are 0.035, 2.968 and 2.529 N s respectively. These include the loss of balance. Across three seeds the mean increase of endpoint drift spans 213.159–237.863 mm (coarse donor) and 15.812–45.116 mm (fine donor). These ranges describe sensitivity across the exposed seeds. Reused histories do not support independent confidence intervals.

[Command 6 paths](results/feedback12/command6_paths.csv) · [Command 6 comparisons](results/feedback12/command6_pairs.csv)

## Command 2 on reference walks only

The [earlier excitation check](EXCITATION-DESIGN.md) found 16/27 endpoint failures across independently settled walks. Here each of the same 27 cases gives **two** separate pre-contact states and each state is continued at both resolutions. The denominator is 54. Keep the 0, 35 and 95 g reference masses and original force sampling separate from command 6. Every one of the 54 live native diagonals reproduces its earlier hash. All 108 own-step replays are exact, and both cross-step playback directions reproduce in reverse order.

| Policy after restart | Median gap at second support (mm) | Median final gap (mm) | Final gap above 5 mm | Paths below alignment 0.5 |
| --- | ---: | ---: | ---: | ---: |
| Live | 0.271 | 5.922 | 34/54 | 0/108 |
| Shared 2.5 ms donor | 0.256 | 233.952 | 53/54 | 54/108 |
| Shared 1.25 ms donor | 0.261 | 25.790 | 53/54 | 54/108 |

All paths recorded both supports. There were no changes in side order and every early gap was below 5 mm. Both donors widen the endpoint discrepancy in 47 histories. Seven are donor-dependent. Of 34 live failures, 33 still fail in both directions and one fails in just one direction. Of 20 live passes, 19 now fail in both directions and one fails in one direction. The two small endpoint gaps (3.933 and 3.241 mm) conceal peak gaps of 91.493 and 88.729 mm respectively. Both recipients lose alignment.

The per-seed mean increase of endpoint drift spans 188.545–229.516 mm and 20.193–39.898 mm for the coarse and fine donors respectively. All shared-output pairs have exactly matching policy outputs and delayed targets, yet median maximum absolute torque discrepancies reach 0.222 and 0.283 N m versus 0.078 live. The summary records the Euclidean gap of integrated left and right plate normal impulses in N s, peak XY, peak component disagreements since restart, and mean **live minus playback** by seed as a range. Its alignment count always concerns the full suffix, including rows reporting the early tick.

[Command 2 paths](results/feedback12/command2_paths.csv) · [Command 2 comparisons](results/feedback12/command2_pairs.csv)

## Engineering decision and reproduction

These two screens do not qualify trajectories. Playback drives every cross-step recipient outside the alignment tolerance, including on rigid ground. A mechanism involving a deformable surface is unnecessary for that failure. Long playback also leaves the high-level controller unable to react to the recipient's changing state. Keep the live controller. We cannot assign the remaining drift to the policy, BAM friction or contact solver individually.

The [short playback experiment](SHORT-REPLAY.md) follows this full-suffix comparison. It restores feedback after fixed durations and compares all arms at the same elapsed time. The full-suffix failure remains part of the evidence.

Follow [asset setup](SCENARIOS.md). Run `bash verify_feedback12.sh ../microduck-assets` from the repository root, optionally passing a second argument for the worker count. This replays both commands and compares all five tables. For the offline checks run `python -m unittest -v test_feedback12`. The [summary calculator](feedback12_summary.py) consumes only archived tables. No default, training data access or study interface changed.
