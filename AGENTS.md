# Démiurge engineering scope

Démiurge is the shared MuJoCo simulator for Physical-JEPA and Probe-or-Step. Keep the deliverables focused on simulator code, reproducible scenarios, diagnostics, acceptance tests, versioned data interfaces and English technical documentation. Both papers, scientific hypotheses, learning objectives and decision policies belong to the consuming repositories.

Keep historical traces, assets, versions and failed checks reproducible. Make behavioral changes explicit in the scenario or version. Run fixed-step replay and the full independent convergence screen before qualifying trajectories. Keep clocks, sampling phases, motor memory and actuator mappings explicit. A simulator can replay exactly while still drifting across integration steps.

Keep evaluator data separate from sensor packets. Avoid a runtime dependency on either study. Never select simulator settings for a model advantage. Record interface decisions in ADR and explain how to reproduce new diagnostics.

## Standing engineering directive · 27 December 2026

Follow the [qualification plan](nextstep.md). Démiurge remains solely the advanced MuJoCo simulator shared by both studies. Resolve numerical uncertainty before releasing trajectories. Keep failures visible and qualify scenarios independently of downstream scores.

## Decision records

Follow the [recording rules](CONTRIBUTING.md). Reserve ADR for consequential choices with a durable effect on architecture, evidence or permission to proceed. Update an existing decision when its scope already covers the change. Put experiments and outcomes in [the notes](docs/engineering-log.md) or the relevant study journal. Keep proposals in [the plan](nextstep.md). A research cycle does not require a new decision record. Keep the evidence. Number each register consecutively from `01` and update filenames, headings, indexes and links together.
