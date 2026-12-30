# Démiurge · Engineering notes

These checks isolate simulation mechanisms. Only the full walking qualification can release robot trajectories.

## Locked and mobile links

Locking removes the secondary coordinate while retaining its local spring and damping. The fixed endpoint supplies a reaction. The locked and mobile conditions isolate a change in mobility, with no energy-equivalence claim. The overlap and drift tests apply to the guide only.

[DESIGN](../mode_test/DESIGN.md) · [mode_test](../mode_test/README.md)

## Early policy replay

Inject the five native outputs up to 100 ms while leaving motor feedback and delays live. Restore the last-action memory on each injection. Six of nine drift violations persisted. The donor trajectory is available only to the evaluator.

[DESIGN](../prefix23/DESIGN.md) · [prefix23](../prefix23/README.md)
