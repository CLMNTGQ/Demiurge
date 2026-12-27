# Démiurge

**A shared MuJoCo simulator for MicroDuck.** Replay sensor histories, branch from a saved walking state and compare alternative commands under controlled changes of payload and support mechanics.

[Engineering next steps](nextstep.md) · [Run a scenario and open the replay viewer](SCENARIOS.md) · [Install MicroDuck](CROSSING.md#reproduce) · [Run the isolated bench](#run-the-bench)

**Engineering decisions** · [0001 · Simulator boundary](ADR/0001-simulator-boundary.md) · [0002 · Motor sampling](ADR/0002-force-sampling.md) · [0003 · Friction adapter](ADR/0003-friction-adapter.md)

## Engineering status · 27 December 2026

**Diagnostic use only.** With corrected motor friction, [refreshing intermediate force samples](REFRESH.md) passes five of nine cold-start comparisons, up from two. Support timing passes in all nine with the refresh. Four endpoints still exceed 5 mm. The default sampling schedule remains unchanged.

The [5 ms diagnostic](INTERVAL.md) locates a contact-sensitive interval on the approach before the foot touches the target. An [independent label check](REFRESH.md#can-a-small-displacement-still-change-a-success-label) finds six binary success changes even among branches meeting the endpoint tolerance. [Engineering decision](ADR/0002-force-sampling.md)

At a fixed step, every branch in the example repeats exactly in reverse execution order. With the new friction mapping, changing the integration step from 2.5 to 1.25 ms still moves 57 of 72 endpoints by more than 5 mm. One development start underlies the entire comparison.

| Component | Available now | Limit |
| --- | --- | --- |
| [MuJoCo scene](crossing.py) | Rigid approach, rigid or compliant target, passive relaxation, extra spring and payload | Contact timing and feet can differ across resolutions. |
| [Friction adapter](FRICTION-INDEX.md) | Maps constraint forces to velocity coordinates, checked by the constraint Jacobian | The three reference crossings still fail the complete acceptance screen. |
| [Scenario runner](scenario.py) | YAML, one-second decision boundary, matched alternatives, sensor records and verified replay | The packs remain with the evaluator. |
| [Offline viewer](SCENARIOS.md) | Two trajectories, separation over time, foot impulses and plate compression | This is a trajectory viewer for simulated runs. |

The [seam diagnostic](SEAM.md) found the right foot sharing load across two supports around 625 ms. The [force refresh](MOTOR-SYNC.md) and [footfall alignment](EVENT-ALIGNMENT.md) checks each failed as standalone explanations. The [pre-contact restarts](APPROACH.md) now isolate a second problem. With identical states at 460 ms, the two integration steps agree on whether early right support occurs in all six comparisons. Three endpoints still differ by more than 5 mm, including both slow-plate cases. The [original acceptance rules](CROSSING-DESIGN.md) remain in force.

## Two studies use this simulator

Démiurge owns physics, sensors, clocks, reproducibility and technical validation. The studies retain their own models, evaluation protocols and papers. Neither repository is required at runtime.

| Consumer | Required evidence | Access boundary |
| --- | --- | --- |
| [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA) | Source walks, future observations and matched command sequences | No prior interaction with the held-out payload and surface. |
| [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step) | Identical initial motion and multiple corrections, with access to the first second controlled separately | No sensor packet before the initial choice or observation after the decision boundary. |

[Original simulator specification (PDF)](docs/MicroDuck-Specification.pdf) · [Initial design](PROTOCOL.md) · [Reference parameters](environment.yaml) · [Shared roadmap](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md)

## Historical controller diagnostics · 23 December 2026

**Verified progress.** From six one-second snapshots, all 96 branches reproduce exactly in reverse execution order. On a given surface, 159 of 168 forward differences between actions retain their sign and exceed their own sensitivity to the physics step.

**Failure and limitation.** Changing the floor changes those differences by **7.336 mm RMS** in XY, with **6.903 mm** sensitivity to integration step. Only **12 of 56** forward comparisons pass the same check. One launch cannot establish an effect of physical memory. Keep the 5 mm acceptance rule and withhold these labels from both studies.

[Eight corrections per state](ACTION-DRIFT.md) · [When drift starts](FORK-DRIFT.md) · [Original acceptance rules](CROSSING-DESIGN.md) · [Next coordinated experiments](https://github.com/CLMNTGQ/Physical-JEPA/blob/main/nextstep.md)

**22 December 2026 · [First articulated crossing](CROSSING.md).** MicroDuck reached a second loaded support in all nine main trials on one development start. Replay at a fixed time step is exact. The terminal position drifts by **13.0 to 24.3 mm** when halving the step, exceeding the planned 5 mm limit on all three surfaces. Hold downstream learning and decision experiments. Both papers retain their earlier two-tile simulations.

## One load, two responses

![Plate displacement under the same 9.23 N force. At 600 ms the fast plate reaches 8.04 mm and the slow plate 5.86 mm. Only the fast plate crosses the 7.9 mm threshold.](docs/response.svg)

A 9.23 N force acts for 600 ms and is then removed. At release, the 80 ms plate has moved **8.04 mm** and the 800 ms plate **5.86 mm**. Only the faster plate engages the extra spring at 7.9 mm. This is a prescribed-force check on the isolated plate. [Walking trials](results/crossing/trials.csv) instead use forces generated by foot contacts.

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

## Run the articulated robot

Follow [installation and replay](CROSSING.md#reproduce) for the external policy, actuator model and robot. The [design](CROSSING-DESIGN.md) fixes the acceptance rules. The [numerical diagnosis](REFINEMENT.md) compares matched launches, four resolutions and recorded gait actions. A separate [timing check](results/prefix.csv) verifies contact before the proposed one-second decision boundary. The original specification is preserved as the pre-integration design.

## License and credits

The simulator code is available under the [MIT License](LICENSE).

The specification includes a frame from the [original MuJoCo replay](https://github.com/CLMNTGQ/probe-or-step/blob/1ede4a77e0801ad70da5bab1c643a582630af1ee/paper/figures/arc.jpg). MicroDuck meshes © [Pollen Robotics](https://github.com/pollen-robotics/microduck_rl). Rendering under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
