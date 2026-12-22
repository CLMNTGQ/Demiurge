# Démiurge

**A MuJoCo simulator for studying how the ground responds to successive MicroDuck footsteps.**

What changes when the next footfall lands before the surface has recovered? Démiurge models a moving plate with a hidden deformation state. Two plates can have the same initial and long-term stiffness yet respond differently to the same load.

[Simulator specification (PDF)](docs/MicroDuck-Specification.pdf) · [Development protocol](PROTOCOL.md) · [Parameters](environment.yaml) · [Run the bench](#run-the-bench)

## Three independent projects

| Project | Research question | Start here |
| --- | --- | --- |
| **Démiurge** | How do load, stiffness and relaxation change the response of the support? | [MuJoCo model](bench.py) · [Checks](check.py) |
| **01 · [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA)** | Can a world model predict the first crossing of a new load–floor pair from other pairs? | [Paper (PDF)](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/paper/main.pdf) · [Trained JEPA](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/research/jepa-architecture.md) |
| **02 · [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step)** | Before moving, can a robot predict whether a probe will repay its cost? | [Paper (PDF)](https://github.com/CLMNTGQ/probe-or-step/blob/main/paper/main.pdf) · [Calibration](https://github.com/CLMNTGQ/probe-or-step/tree/main/sweep) |

**Current scope.** The standalone plate runs in MuJoCo. Integration with the walking MicroDuck is the next experiment. Both papers report their earlier two-tile simulations. Their published scores and replay scripts remain independent of Démiurge.

## One load, two responses

![Plate displacement under the same 9.23 N force. At 600 ms the fast plate reaches 8.04 mm and the slow plate 5.86 mm. Only the fast plate crosses the 7.9 mm threshold.](docs/response.svg)

A 9.23 N force acts for 600 ms and is then removed. At release, the 80 ms plate has moved **8.04 mm** and the 800 ms plate **5.86 mm**. Only the faster plate engages the extra spring at 7.9 mm. This is a prescribed-force check on the isolated plate. The effect of actual MicroDuck footsteps remains untested.

[Results with rebound](results/plate.csv) · [Original guide](results/flush/plate.csv) · [Figure source](plot.py)

## Run the bench

Use Python 3.12. The replay needs no robot assets, GPU or companion checkout.

```bash
git clone https://github.com/CLMNTGQ/Demiurge.git
cd Demiurge
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python check.py
```

The check replays 54 parameter combinations per guide, compares the results with both archived CSVs and checks which cases engage the extra spring as the simulation step is halved.

```bash
python bench.py --out replay
python bench.py --flush --out replay-flush
python plot.py --out replay/response.svg
```

The optional [historical diagnostic](check_previous.py) reads a separate Physical-JEPA checkout. Its revision is pinned in [environment.yaml](environment.yaml). To verify the archived code, data and figures on Linux, run `sha256sum -c SHA256SUMS.txt`.

## Next integration check

Replace the prescribed force with foot contacts. Restore the plate's internal state together with the robot and actuator state at each branch. Check that the second footfall still contains a measurable response and that a better reading can change a reachable correction. Keep the two studies' inference rules separate.

## License and credits

The simulator code is available under the [MIT License](LICENSE).

The specification includes a frame from the [original MuJoCo replay](https://github.com/CLMNTGQ/probe-or-step/blob/1ede4a77e0801ad70da5bab1c643a582630af1ee/paper/figures/arc.jpg). MicroDuck meshes © [Pollen Robotics](https://github.com/pollen-robotics/microduck_rl). Rendering under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
