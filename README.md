# Démiurge

Démiurge is the shared MuJoCo simulator for MicroDuck. It can [replay a walk](BENCH.md) from the same starting state while varying the payload, floor mechanics or walking command.

- **Study 01** · [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA) · [Manuscript (PDF)](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/paper/main.pdf)
- **Study 02** · [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step) · [Manuscript (PDF)](https://github.com/CLMNTGQ/probe-or-step/blob/main/paper/main.pdf)

## Engineering objective

Separate the physical effects of foot contact and floor recovery from numerical errors introduced by the simulation time step.

## Current status

All 280 [guided cases](mode_test/README.md) pass numerical checks. **Walking remains unqualified.** Changing the integration step for [one 5 ms interval](propagation/README.md) shifted the endpoint by up to 22.17 mm. With the change confined to launch and [the first five actions held equal](prefix23/README.md), six forward walks still drifted by more than 5 mm.

[ADR](ADR/README.md) · [Decision history](docs/decision-history.md)
