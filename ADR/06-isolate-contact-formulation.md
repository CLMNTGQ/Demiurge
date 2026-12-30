# ADR-06 · Keep a numerical reference and qualify variants in isolation

Engineering · 28 December 2026

## Context

Changing force refresh or the friction cone alters the dynamics under test. Substituting a promising variant mid-run would invalidate comparisons with historical trajectories.

## Decision

Keep the pyramidal cone, guarded DOF mapping and original force sampling as the engineering reference. Keep intermediate motor force refresh experimental. Run each candidate from settlement with its own model, clocks and replay checks. Change one factor at a time and never mix trajectories across formulations in a qualification count.

## Consequences and review

A candidate replaces the reference only after fixed-step replay, the complete independent settling screen and the intended branch checks pass. Preserve failed trials and require a new review for each reference change.

## Evidence

[Force timing](../REFRESH.md) · [Contact comparison](../LOCAL14.md) · [Release criteria](../REFRESH-DESIGN.md) · [Friction adapter](02-friction-adapter.md)
