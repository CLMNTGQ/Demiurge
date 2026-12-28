# Démiurge

Démiurge is the shared MuJoCo simulator for MicroDuck. It can [replay a walk](BENCH.md) from the same starting state while varying the payload, floor mechanics or walking command.

- **Study 01** · [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA) · [Manuscript (PDF)](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/paper/main.pdf)
- **Study 02** · [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step) · [Manuscript (PDF)](https://github.com/CLMNTGQ/probe-or-step/blob/main/paper/main.pdf)

## Engineering objective

Separate the physical effects of foot contact and floor recovery from numerical errors introduced by the simulation time step.

## Current status

**Walking trajectories remain under validation.** The [live controller](FEEDBACK12.md) keeps the robot upright, but changing the integration step still shifts some endpoints by more than 5 mm. Two [guided fixtures](LADDER.md) isolate load and contact effects.
