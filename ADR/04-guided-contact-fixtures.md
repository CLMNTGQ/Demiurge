# ADR-04 · Qualify guided mechanisms separately from walking

Engineering · 28 December 2026

## Context

A prescribed force bypasses foot contact. A full walker couples contact, feedback and numerical sensitivity. Treating every bench result as robot evidence would obscure which mechanism passed.

## Decision

Use guided contact fixtures to isolate loading and leg compliance. Use contact-free oscillators for comparison against known equations. Run the latter in a separate process to isolate the process-wide MuJoCo callback. Export versioned traces and evaluator-only parameters with checksums. Keep controller training outside these runners.

## Consequences and review

A pass applies only to the tested mechanism, grid and sample times. Neither bench releases robot trajectories. Revisit the boundary if a fixture acquires a walking controller or a consumer requests a new observation type.

## Evidence

[Contact fixtures](../LADDER.md) · [Oscillator contract](../fixtures/DESIGN.md) · [Guide checks](../fixtures/README.md)
