# Démiurge

Démiurge is the shared MuJoCo simulator for MicroDuck. It can [replay a walk](BENCH.md) from the same starting state while varying the payload, floor mechanics or walking command.

- **Study 01** · [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA) · [Manuscript (PDF)](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/paper/main.pdf)
- **Study 02** · [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step) · [Manuscript (PDF)](https://github.com/CLMNTGQ/probe-or-step/blob/main/paper/main.pdf)

## Engineering objective

Separate the physical effects of foot contact and floor recovery from numerical errors introduced by the simulation time step.

## Current status

**[Validation is still open.](CONTACT.md)** Across three starts, 9 of 18 paired walks exceeded 5 mm of final drift when the integration step changed. The turn in place never reached the test plate. Trajectories remain restricted to engineering checks.
