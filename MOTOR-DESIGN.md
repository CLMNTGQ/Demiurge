# Does synchronizing the force sample used by BAM reduce step sensitivity?

26 December 2026 · Single development intervention specified before running the candidate · [Baseline d305041](https://github.com/CLMNTGQ/Demiurge/commit/d3050418af6e556a76545e79256254194e226079)

## Reason to test

The [rigid crossing](results/crossing/convergence.csv) misses the endpoint limit even without plate dynamics. [Duck._tick](crossing.py) calls MuJoCo forward dynamics at the 20 ms policy boundary. At the intermediate 5, 10 and 15 ms motor updates, positions and velocities have advanced through the last integration interval. The force cache still refers to its start. The pinned [BAM controller](https://github.com/Rhoban/bam/blob/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec/bam/mujoco.py) reads both to compute load-dependent friction. This mixes sample times by a resolution-dependent interval. No existing evidence identifies this offset as the dominant source of endpoint drift.

## Single change and control

At each of the three intermediate updates, evaluate forward dynamics with the preceding held command on a copy of the current simulation state, including the current plate force. Pass that copy to the unmodified BAM update. Copy its resulting control back, retaining BAM's usual friction, damping and actuator memory updates. Do not copy solver history or integrate during this refresh. Leave the existing fourth sample at the policy boundary untouched. Apply this rule throughout settling and walking. Measure differences between cached and refreshed bias and constraint loads on motor DOFs as diagnostics. They do not measure error against physical truth.

Reproduce each original trial digest with unchanged code. Then compare the candidate against the [unchanged crossing design](CROSSING-DESIGN.md) on seed 20261222, command 6, 67.5 g payload, 7.9 mm gap and 2,400 ms duration. Preserve contact settings, geometry, delay, policy and 200 Hz motor rates. Use independent settling for every step and surface. Run rigid first at all three steps. Require exact replay through the tick-50 fork and reverse order, correct clocks, no warnings and finite signals. If integrity holds, run both plates regardless of rigid endpoint success to report all failures. Require identical pre-contact public evidence. Keep 5 ms as sensitivity only.

The candidate resolves this screen only if all three comparisons of 2.5 with 1.25 ms satisfy the existing side, timing, posture, peak travel and 5 mm terminal criteria. Otherwise reject synchronization alone as sufficient. Retain all trials and the original failures. No selection among variants, independent launches, data release or ranking. Even a pass requires replication on separately chosen development starts.
