# Is a physical seam necessary for lateral drift?

28 December 2026 · Engineering follow-up to the [crossed launches](LAUNCH.md), specified before running the unbroken floor. Parent b7c9b8b71c0999f1f7b9b0a0659a7d9f3cc25db8.

## Conditions and falsifier

Repeat all three exposed starts at 0.625 and 0.3125 ms, independently settled, command 6, 67.5 g, 2,400 ms, original motor timing and corrected DOF mapping. Retain the rigid seam and both guides at 7.9 mm. Add a single rigid box with the same top at z = 0, extending the approach from x = −3 m through x = +1.2 m. Compile it before constructing the model so that collision bounds match. Disable both collision masks on the old rigid target. Verify the bounds, material and absence of target contact. The disabled target still defines the nominal x = 0 comparison plane. No change to a default scene or physical parameter.

An unbroken endpoint discrepancy above 5 mm rules out a seam as a necessary condition for that failure on that start. A different approach due to changing the box itself is a competing explanation for a difference between the two floors. Compare raw sensor equality and displacement before entry. Do not subtract these outcomes as a causal estimate of the seam. Require exact replay for the six new paths and the 18 existing [native hashes](results/grid/runs.csv). Stop on clock, hash, force-accounting or hidden fast/slow pre-contact disagreement. The continuous surface has no target footfall and cannot pass the target-support gate.

## Readings

Record reset, first sole extent at or beyond x = 0, first detected target touch, first sustained target support and endpoint. Use native substep times for physical events. Keep the existing 1 N for 10 ms onset and 0.5 N for 20 ms release. For each seed compare all paths at the last common 20 ms boundary strictly before any crossing or touch, at the first motor boundary after the latest target touch, after the latest sustained onset and at the endpoint. Keep missing events visible. Report lateral position and speed in each launch frame, per-foot normal and lateral tangential impulses on both supports together, and queue and torque differences at fixed clocks. Compare delayed targets separately from the contents and random state of the command queue. Preserve signed differences as fine minus coarser step.

Count XY endpoint failures and their lateral components on all surfaces. Check when the first 5 mm XY excursion occurs on the 5 ms motor grid. Report fast minus slow changes separately. These descriptive comparisons reuse starts and support controls. Keep the original coarse-grid acceptance rules and independent study holds.
