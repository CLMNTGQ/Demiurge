# ADR-0007 · Keep a numerical reference and qualify variants in isolation

Engineering · First recorded 28 December 2026 · Reviewed 30 December 2026

## Context

Changing force refresh or the friction cone alters the dynamics under test. Substituting a promising variant mid-run would invalidate comparisons with historical trajectories.

## Decision

Keep the pyramidal cone, guarded DOF mapping and original force sampling as the engineering reference. Keep intermediate motor force refresh experimental. Run each candidate from settlement with its own model, clocks and replay checks. Change one factor at a time and never mix trajectories across formulations in a qualification count.

## Consequences and review

A candidate replaces the reference only after fixed-step replay, the complete independent settling screen and the intended branch checks pass. Preserve failed trials and require a new review for each reference change.

## Evidence

[Force timing](../REFRESH.md) · [Contact comparison](../LOCAL14.md) · [Release criteria](../REFRESH-DESIGN.md) · [Friction adapter](0003-friction-adapter.md)

Original records · [ADR-0007](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0007-isolate-contact-formulation.md) · [ADR-0002](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0002-force-sampling.md)
