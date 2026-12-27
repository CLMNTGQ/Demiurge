# Démiurge engineering scope

Démiurge is the shared MuJoCo simulator for Physical-JEPA and Probe-or-Step. Keep the deliverables focused on simulator code, reproducible scenarios, diagnostics, acceptance tests, versioned data interfaces and English technical documentation. Both papers, scientific hypotheses, learning objectives and decision policies belong to the consuming repositories.

Keep historical traces, assets, versions and failed checks reproducible. Make behavioral changes explicit in the scenario or version. Run fixed-step replay and the full independent convergence screen before qualifying trajectories. Keep clocks, sampling phases, motor memory and actuator mappings explicit. A simulator can replay exactly while still drifting across integration steps.

Keep evaluator data separate from sensor packets. Avoid a runtime dependency on either study. Never select simulator settings for a model advantage. Record interface decisions in ADR and explain how to reproduce new diagnostics.
