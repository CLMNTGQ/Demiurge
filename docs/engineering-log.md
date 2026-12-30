# Démiurge · Engineering notes

These checks isolate simulation mechanisms. Only the full walking qualification can release robot trajectories.

The dates below identify the source records. Moving these notes on 30 December 2026 did not create new experiments.

## Locked and mobile links

Locking removes the secondary coordinate while retaining its local spring and damping. The fixed endpoint supplies a reaction. The locked and mobile conditions isolate a change in mobility, with no energy-equivalence claim. The overlap and drift tests apply to the guide only.

[DESIGN](../mode_test/DESIGN.md) · [mode_test](../mode_test/README.md) · [Source note, 29 December](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0009-grounded-link.md)

## Early policy replay

Inject the five native outputs up to 100 ms while leaving motor feedback and delays live. Restore the last-action memory on each injection. Six of nine drift violations persisted. The donor trajectory is available only to the evaluator.

[DESIGN](../prefix23/DESIGN.md) · [prefix23](../prefix23/README.md) · [Source note, 30 December](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0011-replay-early-policy-outputs.md)
