# Can the same mechanical state produce a different response after preparation?

28 December 2026 · Engineering test specified before generating new outputs. The [prescribed-force plate](BENCH.md) and [full walker](CONTACT.md) results are known. Test two isolated, deterministic models with no learned control. A contact, rather than a prescribed force on the plate, transmits every load. Both models belong to Démiurge. These fixtures have no MicroDuck sensors, calibration or study release.

## Fixed cases

Use a vertically guided instrumented mass (level 1) and a vertically guided trunk with two compliant revolute joints and a spherical foot (level 2). Total mass before payload is 0.820658 kg. For level 2, the thigh, shin and foot weigh 60, 50 and 20 g. The two 80 mm links rest at +0.32 and −0.32 rad from downward vertical. The hip and knee spring constants are 4 N m/rad and the damping coefficients are 0.16 N m s/rad. These are engineering fixtures, with no anatomical or motor calibration. Start from rest 5 mm above a gravity-compensated plate. Both share a 12 mm radius foot, the existing plate geometry, contact settings and stroke. Only the foot can touch the guide.

Cross 0, 35 and 95 g reference payloads, gravity alone or an additional 4 N downward trunk drive for the first 120 ms, threshold branch at 7.9 mm or disabled, and these two laws.

- Memory. Relaxed stiffness 1,100 N/m plus a 900 N/m Maxwell branch, time constant 800 ms. Prepare by ideal indentation of 5 mm for 400 ms and hold flush for 100 or 1,000 ms. Initialize the resulting internal extension analytically. Both runs begin with the same position and velocity. The internal state differs. The lock itself is outside the simulation.
- Elastic. Replace the two branches with their instantaneous 2,000 N/m stiffness and clear the internal state. Rest labels must then yield exactly identical dynamics. This is a control for history, without matching the relaxed stiffness.

Run for 600 ms at 2.5, 1.25 and 0.625 ms with the pinned integrator and an exponential memory update using the mean endpoint displacement. The fine step is an engineering check only. This gives 288 trajectories, replayed in reverse case order. Sample trunk travel and speed plus privileged compression at 50 Hz from time zero. Log physical contact impulse, peak compression, engagement duration and timing at integration resolution. Retain missing contacts and disagreements. No new random draws.

## Checks and interpretation

1. Require identical rest-twin launch positions and velocities, equal trunk observations before either contact, exact reverse replay, correct mass and no warnings. Require exact elastic twins. A sustained contact has at least 1 N for 10 ms. Record whether the stroke limit is encountered.
2. Primary history contrast is short minus long rest in compression at 600 ms. Reuse 0.5 mm from the [prior history screen](HISTORY-DESIGN.md) as a descriptive engineering margin. Require sustained load, no stroke excursion, a common nonzero sign, and all three magnitudes above both that margin and their full range across steps. Evaluate both gap settings separately. Report peak sensitivity and fine-step differences. Failure keeps that contrast unresolved.
3. Separately compare the largest compression with the extra spring disabled minus enabled at matched rest, law, pulse and mass. Flag inconsistent threshold crossing over steps. Apply the same descriptive sign, magnitude, numerical and contact criteria. If the threshold is never reached, the two runs should agree exactly. Do not select only engaged cases.
4. This checks preparation and threshold mechanics. It cannot certify walking stability or predictability, nor whether a sensor available before a new interaction can identify the preparation. Compare every fixture on the same grid. No scores from the studies influence the simulator.
