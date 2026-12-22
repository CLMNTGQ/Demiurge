# Démiurge · Development protocol 0.1

[Home](README.md) · [Full specification (PDF)](docs/MicroDuck-Specification.pdf) · [Physical-JEPA](https://github.com/CLMNTGQ/Physical-JEPA) · [Probe-or-Step](https://github.com/CLMNTGQ/probe-or-step)

**21 December 2026 · Development proposal.** Démiurge defines common simulation conventions for two independently maintained studies. The bench tests a single plate on a vertical guide. It includes no robot, learned weights or training run. The response to MicroDuck footfalls remains unmeasured. All historical criteria and results stand.

## Replay the numerical checks

The reference environment was Linux x86-64 with Python 3.12.16. Run these commands from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python check.py
python bench.py --out replay
python bench.py --flush --out replay-flush
```

The check regenerates two sets of 54 cases in a temporary directory, compares them with the archived CSV files, verifies the analytical relaxation limits and checks the unloaded response. It also checks that the same cases cross the threshold at time steps of 2.5 and 1.25 ms.

The original guide (`--flush`) set the upward travel limit at the resting surface. The default allows 2 mm of rebound to distinguish the effect of this limit from that of the extra spring. We made this development choice after the initial check. Retain both sets of results.

| File | How to interpret it |
| --- | --- |
| [Parameters and study definitions](environment.yaml) | The bench uses the simulation and plate settings, the prescribed load derived from the robot mass and payload, and the isolated test settings. The two study sections describe proposed experiments. |
| [MuJoCo plate model](bench.py) | A base spring, damper, Maxwell branch and unilateral extra spring act on a gravity-compensated plate with soft travel limits. The Maxwell state `r`, in meters, lives outside `mjData`. |
| [Rebound guide](results/plate.csv) and [original guide](results/flush/plate.csv) | `above_gap_ms` counts substep endpoints strictly beyond the gap during loading, multiplied by the substep length. Negative `min_mm` indicates rebound. `peak_overshoot_mm` measures travel beyond the positive 20 mm limit only. Displacements from `z_200ms_mm` through `z_1600ms_mm` use the onset of the force as time zero. |
| [Checks](check.py) | The two locked preparations are analytical calculations. The checks do not validate a simulated latch or rule out spurious release impulses. |

The bench applies a prescribed force of (0.820658 kg + payload) × 9.81 m/s² for 600 ms, followed by one second at zero force. This load sets the scale of the design. **Remove the prescribed force when adding the robot.** MuJoCo contacts transmit the actual load. Do not prescribe a foot trajectory or change the ground response over time according to a scenario label.

## Define the worlds and their state

Downward travel $z$ is positive. The slow deformation $r$ tracks the loading history. It encodes neither a material label nor the location of the plate. The state obeys $\tau\,dr/dt=z-r$. For a substep of length $h$, apply forces at the start of the substep, then update

$$
r \leftarrow r + (1-e^{-h/\tau})\left(\frac{z_{\mathrm{before}}+z_{\mathrm{after}}}{2}-r\right).
$$

The extra spring opposes compression with magnitude $k_2\max(0,z-g)$, where $g$ is the gap.

- Start an ordinary episode with zero displacement, velocity and slow deformation. Preserve all three between contacts and at a branch. Repetitions must be independent of earlier episodes. The paired history intervention below takes place before the approach, with the same $\tau$ in both preparations.
- Within each fast–slow pair, keep mass, travel limits, friction, appearance, instantaneous stiffness and relaxed stiffness identical. Only $\tau$ changes. The guide moves the entire plate as one unit. The model describes neither a spatially deformable floor nor a calibrated physical material.

### Paired loading histories

Starting at $r=0$, hold the plate at 5 mm of compression for 0.4 s, then hold $z=0$ for a rest period $w$. Under an ideal lock, the state at release in meters is

$$
r(0)=0.005\,(1-e^{-0.4/\tau})\,e^{-w/\tau}.
$$

With $\tau=0.8$ s and $w$ equal to 0.1 or 1 s, the two runs start at the same displacement and velocity with the same parameters. Prepare the robot separately. Release the lock without adding an impulse. Check pose and velocity immediately after release and inspect the internal state when the foot reaches the plate.

A visible preparation log may contain only external commands and their timestamps. With the log masked, supply identical public histories in both worlds. Scenario codes, seeds and absolute time must reveal nothing about the preparation. When the hidden past cannot be inferred, allow an honest probability distribution over the possible futures. Compare it with a time-only rule and analytical integration of $r$. A simple model may suffice when the preparation is fully known.

## Integrate MicroDuck in a future experiment

1. **Build the scene.** Start from the existing contact model with its pinned velstand and BAM versions. Keep the rigid approach area and add the guided body after the robot definition. Resolve joints by name. Check the actuator count and measure robot mass on its own subtree, separately from total mass. Exclude the new degree of freedom from the robot command and public observation vectors.
2. **Prepare the crossing.** Let the robot settle on rigid ground. Position the plate edge 30 mm ahead of the foremost point of the foot collision volumes. Check that the surfaces are flush at rest, do not overlap and have no initial foot contact with the target. Inspect edge contacts during rebound. The 30 mm approach and 2.4 s horizon belong to this new diagnostic. Replay L0 separately and add a rigid control with matching geometry, rates and horizon.
3. **Keep the clocks independent.** Supply the desired velocity at 50 Hz. Update motors at 200 Hz, integrate the guide at 400 Hz by default and read sensors at 50 Hz. A smaller physics step must preserve the timing of inference, motor updates and the delay queue. Compare 5, 2.5 and 1.25 ms replays. Separate guide integration error from numerical effects at foot contact.
4. **Log physical contact.** The evaluator records torso pose, the first and subsequent contacts of each foot, normal forces, slip, displacement, velocity, $r$, extra spring engagement and time beyond the gap. Aggregate simultaneous contacts of a single foot. Report the fraction of all episodes with a genuine second footfall on the plate, including failures in the denominator. A torso turn alone does not establish that the robot obtained an informative reading.
5. **Restore every branch.** A common interface can expose `reset`, `snapshot`, `restore`, `advance` and `observe`. Save MuJoCo integration state, $r$, clock phases, command queue, BAM state, controller memory and mutable model parameters. Index random streams by family, repetition and time, independently of branch order. Reverse the order of worlds and branches to check for leakage. Policy code must have no access to evaluator-only inspection methods.

## Evaluate the studies independently

### Study 01 · Physical-JEPA

Provide one library of source walks per model call. The evaluator alone sees the mass and gap indices. Each library has three paths. Walk every edge from an independent initial state under commands 5 and 2. Split families before normalization. Freeze the encoders and predictor before fitting the readout.

Forecast all eight commands in independent calls for the fast and slow plates. The evaluator computes the signed differences afterward. Hold out each missing pair throughout training for both relaxation times. For the interaction $\Gamma$, exclude both pairs under comparison from a single shared fit. Cluster uncertainty by family and publish each initialization.

The mechanical baseline receives the same proprioceptive observations. One option is to fit the mass, damping and support law within the known model family by minimizing the distance between simulated and observed source traces. Then simulate all eight commands. Integrate over the same prior on unknown starting conditions. Report the identification budget and the structural advantage of knowing the family of physical laws. Treat the model with exact parameters as a separate oracle.

Compare trajectory errors, magnitude, signed effect and variation of that effect with payload. A material effect alone cannot establish a payload interaction.

### Study 02 · Probe-or-Step

The robot knows both candidate libraries. The installed plate is hidden. Decide before $t=0$ and use the same timing for both movements. The packet contains the commands and 50 samples of 20 sensor channels from the first second. It excludes later readings. Masked controllers keep their normal low-level feedback while the suffix selector receives no packet. Replay the same recorded motion offline under the different masks.

Evaluate this study independently of JEPA first. Sharing a later forecast would only be informative if the model also predicted the responses to the corresponding command sequences.

Fit the free prefix rule $B$ and the readouts on training families, calibrate separately and score on disjoint families. Use the proposed calibration cut points of −10, −5, 0, 5 and 10 points and retain empty bins. Report the direct comparator $D$, the best free prefix $B$, the best constant command and the rule that ignores the physical regime. Probe only when predicted net gain is strictly positive. One point is 0.01 success units. The fee is a convention. Both branches have the same horizon, so there is no additional time penalty.

For each start and prefix, let $Y(w,b)$ denote success of suffix $b$ in world $w$. Given both outcome tables, the conditional value of learning the world identity is

$$
\mathbb{E}_w\left[\max_b Y(w,b)\right]-\max_b\mathbb{E}_w\left[Y(w,b)\right].
$$

For two equally likely worlds and binary success this value is 0.5 exactly when the two sets of successful suffixes are nonempty and disjoint. It is zero otherwise. This quantity bounds neither the mechanical benefit of another movement nor what a reading might reveal about the starting state itself.

## Exploratory diagnostic on the historical results

```bash
python check_previous.py /path/to/Physical-JEPA/sweep
```

This optional calculation uses the [pinned Study 01 checkout](https://github.com/CLMNTGQ/Physical-JEPA/tree/f0beef4bfb9c77354e22e642ba87cbbb131c1405/sweep). It reads only previously released banks and forecasts. The historical difference is A minus B across 32 families, 12 settings, three payloads and eight actions. Let $d_1$ and $d_2$ be the two repetitions and $\bar d_i$ the mean over payloads within repetition $i$. The payload-specific share is

$$
\frac{\operatorname{mean}[(d_1-\bar d_1)(d_2-\bar d_2)]}{\operatorname{mean}[d_1d_2]}.
$$

On this grid the estimate is **7.55%**. The descriptive interval of 4.36% to 10.48% uses 5,000 family resamples. This diagnostic assumes conditionally independent repetitions given the family and a positive denominator. Its scope is the historical grid. Do not use it as a threshold for choosing a new support. Averaging forecasts over three payloads gives the evaluator extra information.

## Methods and source material

- [MuJoCo · slide joint, damping and gravity compensation](https://mujoco.readthedocs.io/en/3.10.0/XMLreference.html#body-joint)
- [MuJoCo · applied generalized forces](https://mujoco.readthedocs.io/en/stable/programming/simulation.html)
- [MuJoCo · contact parameters](https://mujoco.readthedocs.io/en/stable/modeling.html#solver-parameters)
- [Standard linear solid · Maxwell branch](https://doc.comsol.com/6.3/doc/com.comsol.help.sme/sme_ug_solid.07.016.html)
- [Study 01 · existing simulation](https://github.com/CLMNTGQ/Physical-JEPA/blob/f0beef4bfb9c77354e22e642ba87cbbb131c1405/experiments/microduck/simulator.py)
- [Study 02 · historical results and diagnostics](https://github.com/CLMNTGQ/probe-or-step/blob/1ede4a77e0801ad70da5bab1c643a582630af1ee/sweep/README.md)
