# ADR-0004 · Version the linear surface contract

Engineering · First recorded 28 December 2026 · Reviewed 30 December 2026

## Context

Disabling the optional terms leaves a 1,100 N/m spring. Reinterpreting it as a 900 or 1,500 N/m reference would conflate a static spring with the memory element.

## Decision

Keep the first scenario schema readable. Version 2 represents an explicit linear spring by its stiffness in N/m. Compile each material separately before settlement and disable memory, the threshold spring and preparation for this reference. Preserve mass, damping, contact settings, stroke and controller clocks.

## Consequences and review

The declared slope applies inside the stroke. Dynamic movement still depends on contact and damping. Review compatibility and static force checks before extending the set of laws or changing schema semantics.

## Evidence

[Schema](../SCENARIOS.md) · [Linear example](../scenarios/linear.yaml) · [Force checks](../CONTACT.md)

Original records · [ADR-0004](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0004-linear-reference-scenes.md)
