# What happens when the live policy resumes after a short replay?

28 December 2026 · [Protocol](SHORT-REPLAY-DESIGN.md) · [Full playback](FEEDBACK12.md) · [Summary](results/short/summary.csv)

**All 540 cross-step recipients remain upright with brief playback.** All retain a second support. One changes support order. At 40 and 100 ms, both commands show histories with lower drift and others with higher drift. No tested duration consistently fixes the endpoint failures. This leaves the cause of the residual divergence open.

At 40 ms the two donor directions together rescue 2 of 13 failing histories on command 6 and 4 of 34 on command 2. At least one direction introduces new failures in 7 of the 23 and 10 of the 20 previously passing histories respectively. Full playback lost alignment in every cross-step case. Restoring feedback early avoids that failure in these runs, while endpoint sensitivity persists.

## Recovery from identical starts

Compare continuations at 2.5 and 1.25 ms after exactly the same pre-contact state. Each donor stays on its own trajectory. The other step receives that donor's first 1, 2 or 5 outputs and then resumes live feedback. The motor loop stays active at 200 Hz. Both directions use the same test. The zero row is live control, repeated once per recipient. All own-step controls reproduce exactly. The 20 ms intervention reproduces every live trajectory because the first output is already identical at the shared boundary.

| Command | Replay (ms) | XY at +100 ms (mm) | XY at end (mm) | Lower / higher / mixed | Recovered | Newly failing | End above 5 mm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 0 | 0.142 | 3.998 | 0 / 0 / 36 | 0/13 | 0/23 | 26/72 |
| 6 | 20 | 0.142 | 3.998 | 0 / 0 / 36 | 0/13 | 0/23 | 26/72 |
| 6 | 40 | 0.145 | 3.833 | 9 / 10 / 17 | 2/13 | 7/23 | 26/72 |
| 6 | 100 | 0.149 | 4.298 | 9 / 12 / 15 | 0/13 | 5/23 | 25/72 |
| 2 | 0 | 0.181 | 5.922 | 0 / 0 / 54 | 0/34 | 0/20 | 68/108 |
| 2 | 20 | 0.181 | 5.922 | 0 / 0 / 54 | 0/34 | 0/20 | 68/108 |
| 2 | 40 | 0.176 | 6.150 | 13 / 14 / 27 | 4/34 | 10/20 | 60/108 |
| 2 | 100 | 0.176 | 6.200 | 13 / 17 / 24 | 3/34 | 14/20 | 63/108 |

XY columns are medians across both donor directions. The endpoint is 2,400 ms from launch. Lower and higher require strict agreement of both directions relative to live drift for that history. Mixed includes ties. Recovery requires both directions to pass the XY and alignment criteria on a previously failing history. A new failure counts a previously passing history where either direction fails. The last column counts individual recipient comparisons. The [full table](results/short/summary.csv) also gives the early peak torque discrepancy, plate impulse discrepancy, alignment and support checks.

## Why an XY pass is insufficient

For command 6 on rigid ground, seed 20261222, original motor sampling and the 2.5 ms history and donor, the 1.25 ms recipient changes from right–left to left–right after a 100 ms replay. Its discrepancy increases from 1.954 to 4.512 mm. Both endpoints satisfy the XY tolerance. Support order is a separate qualification condition. The comparison cannot identify the part of the simulator responsible for that difference.

[Command 6 recipients](results/short/command6.csv) · [Command 2 recipients](results/short/command2.csv)

## Engineering decision

Keep the live policy, all exposed starts and both step sizes. The saved histories share three seeds. Neither the repeated donor directions nor these starts establish population rates. Compare actuator and contact responses separately around the first disagreement on the rigid reference before proposing an integration change. Retain the [original screen](REFRESH-DESIGN.md).

Follow the [asset instructions](SCENARIOS.md). Run `bash verify_short.sh ../microduck-assets` to reproduce both commands and compare the files. Each cross-step trajectory is repeated in reverse job order. Run `python -m unittest -v test_short_replay` for the offline checks. The [summary calculator](short_summary.py) uses the archived per-recipient tables at their recorded precision.
