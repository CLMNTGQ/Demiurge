# The first MicroDuck crossing

**22 December 2026 · Development decision · Hold downstream use.** The articulated robot walked on the guided plate. The same simulation replays exactly at a fixed step. Halving the step from 2.5 to 1.25 ms changed the final position by more than the planned 5 mm limit on all three surfaces, including rigid ground. Resolve that sensitivity before collecting learning targets or scoring a probe.

[Design and thresholds](CROSSING-DESIGN.md) · [Trial summaries](results/crossing/trials.csv) · [Individual footfalls](results/crossing/footfalls.csv) · [Convergence](results/crossing/convergence.csv) · [Manifest](results/crossing/manifest.json)

## What ran

One exposed development start (seed 20261222) used a 67.5 g payload, nominal 7.4 V and command 6 for 2.4 s. The rigid and guided boxes share geometry and contact properties. The robot supplies the external force on the moving support through contact. The two main plates differ only in relaxation time. The 7.9 mm gap engages a second spring. The [bench](bench.py) remains independently runnable.

All nine main trials (three surfaces × three physics steps) kept vertical alignment above 0.995 and registered two loaded supports on opposite feet, left then right. No trial was dropped. These are repeated conditions on one start. The additional 14 records are controls and diagnostic branches. None enter a research split. The historical 80-tick experiment remains unchanged.

| Surface | Largest onset shift for first two supports | Shift in whole-run peak travel | Final XY drift | Decision |
| --- | ---: | ---: | ---: | --- |
| Rigid | 5.00 ms | 0 mm | 12.991 mm | Hold |
| Fast, 80 ms | 13.75 ms | 0.014 mm | 24.287 mm | Hold |
| Slow, 800 ms | 11.25 ms | 0.032 mm | 22.073 mm | Hold |

The table compares 2.5 and 1.25 ms including settling. The 5 ms runs are a sensitivity check. The fast-minus-slow difference in forward travel changed from 7.205 to 3.799 mm across the two finer steps. Endpoints are too sensitive to serve as millimetre-scale ground truth under the fixed rule. A difference in material response alone cannot establish that the first footfall affects the next.

## What survives to the next footfall?

| Diagnostic contrast | Second-support peak difference at 2.5 ms | At 1.25 ms |
| --- | ---: | ---: |
| Fast minus slow material | +0.573 mm | +1.724 mm |
| Same slow plate, 100 ms minus 1 s preparation rest | +0.192 mm | +0.326 mm |
| Same slow plate, retained minus erased deformation | +0.022 mm | −0.017 mm |

The preparation starts from the analytical state of an ideal lock. Initial displacement and velocity remain unchanged at release. The difference in hidden deformation just before first touch was about 0.70 mm at both resolutions. The difference in second-support peak travel remained below 0.5 mm. The analytical lock does not validate any physical latch. With the Maxwell branch removed, changing the preparation rest produced identical traces.

The artificial branch erased only the slow deformation at tick 41, after the first loaded contact and before the next foot touched. It caused an immediate change of −0.0507 and −0.0428 N in the downward generalized force, respectively. The sign of the later travel effect reversed. This test provides no robust evidence of a practically important memory effect at the second support. It is an evaluator intervention. The robot cannot perform it.

**Follow-up.** The [numerical diagnosis](REFINEMENT.md) separates settling from later sensitivity, tests recorded gait actions and checks contact before the first second ends. The original three-surface decision remains on hold.

## Reproduce

Use Python 3.12 on Linux, a new environment and a dedicated external asset directory. Run from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-crossing.txt
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python check.py
python -m unittest -v test_crossing
python crossing_assets.py ../microduck-assets
python crossing_check.py --assets ../microduck-assets --out replay/crossing
diff -ru results/crossing replay/crossing
```

The lightweight tests check the saved hashes, contact hysteresis, missing contacts and threshold boundaries. The full command runs the robot and reports the decision in the manifest. A successful reproduction returns zero even if the scientific decision is hold. Two consecutive runs on the recorded stack gave byte-identical CSVs. Different Python versions or CPU implementations can change the manifest or floating-point results. Inspect any mismatch.

## Timing, evidence and replay

- Policy ticks and sensor vectors are sampled at 50 Hz. The controller acts before each interval. BAM and its delay queue update four times per interval, once per 5 ms. Physics substeps per motor update are 1, 2 and 4. A final forward evaluation refreshes the IMU and pose at the interval boundary. The first 50 intervals end at exactly 1 s. The historical solver settings and sampling phase cannot be substituted for these.
- Every surface and step compares a continuous command 6 against the same command restored after 50 ticks. The branch order is 6, 2, 2, 6. The matched fast and slow runs are replayed in reverse order. The entire saved traces agree exactly. Public traces agree between materials for all complete intervals before first touch (33, 33 and 34 ticks for the three steps). Replaying the same start cannot test variation across independent families.
- The [API](crossing.py) provides reset, snapshot, restore, observe and advance. Only the 20 sensors and commanded twist may enter an observation packet. The balance controller has its own internal feedback. Target-pair records remain unavailable to Study 01. The tick-50 cutoff applies separately to Study 02. Every result CSV and all simulation states are evaluator-only.
- Force is summed per foot over top contacts. Slip integrates force-weighted horizontal speed at the contact points during each loaded event. Force and velocity refer to the beginning of each physics interval, guide travel to its end. Onset uses the start of the first qualifying interval and end is exclusive. Events ongoing at 2.4 s are truncated there. The heading frame is fixed at launch. A touch may precede the loaded event because the latter requires force and dwell.
- The trial SHA-256 concatenates the C-order bytes of the arrays in sorted field order. The raw substep columns are target contact, side contact, left and right forces, left and right slip speeds, plate displacement, hidden deformation and vertical alignment. The boundary contact flag also includes touches at the refreshed observation. SI units apply inside the simulator.

## Provenance

The [historical wrapper](https://github.com/CLMNTGQ/Physical-JEPA/blob/cfdd6133a045cd4141b0e3ca77e0fb614377aaa9/experiments/microduck/simulator.py) provided the controller and payload conventions. [External asset pins](crossing_assets.py) match the reference fetcher. Verify both the archives and extracted source files. Keep external assets outside the checkout.

- [MicroDuck](https://github.com/pollen-robotics/microduck_rl/tree/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf) and [Rhoban BAM](https://github.com/Rhoban/bam/tree/7aa9bb8c2d6d926fb60972e3de121893a3d7d6ec) provide the robot and actuator software under their respective Apache 2.0 licences.
- The unmodified STL meshes © Pollen Robotics are governed by [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) as detailed in the [model licence](https://github.com/pollen-robotics/microduck_rl/blob/5cb94acc14fdaeca0e0e2b20e076b18761db0aaf/LICENSE-MODELS.md).
- [Velstand v10](https://huggingface.co/pollen-robotics/microduck-policies/tree/v10) runs in ONNX Runtime on CPU. The model weights are downloaded separately and are excluded from the simulator's MIT licence.
