# 4. Explicit linear reference scenes

28 December 2026 · Engineering contract · [Runner](../scenario.py) · [Example](../scenarios/linear.yaml)

## Context

The [environment](../environment.yaml) requires linear guides at 900 and 1,500 N/m. Disabling both optional terms in the original articulated scene leaves 1,100 N/m. The Maxwell coefficient of 900 N/m has its own internal state. Relabelling either response would misidentify the material.

## Decision

Keep version 1 valid. Version 2 adds an alternative surface containing only `rigid: false` and an integer `linear_stiffness_N_m` of 900 or 1500. Compile a separate MuJoCo model per material. Set the compression joint stiffness before reset, which updates the model constants before settling. Disable material memory, the extra spring and preparation. Keep mass, damping, contact parameters and stroke limits. The linear law describes the spring within its stroke. Damping, contacts and the travel limits still affect motion.

Preserve controller inputs and the 50 and 200 Hz clocks. Keep configuration and raw state in the evaluator. Neither the new schema nor any local contact intervention changes the default walking model.

## Consequences

The [checks](../CONTACT.md) distinguish the slopes at fixed compression. Static force agreement cannot qualify a dynamic walk. Retain the original screen and verify that each motion actually loads its material. No input release.
