# ADR-01 · Keep one simulator and two independent studies

Engineering · 26 December 2026

## Context

A shared simulator can accidentally expose hidden state or turn a solver choice into a way of improving a model score. Embedding the two studies in the simulator would also tie their releases together.

## Decision

Démiurge owns scenes, physical laws, controllers, clocks, branching and qualification. Physical-JEPA owns off-pair forecasts. Probe-or-Step owns observation permissions, prices and decisions. Exchange versioned files with explicit access rules, units, provenance and release status. Keep full state and outcomes with the evaluator.

## Consequences and review

Each study can replay its own evidence independently. A change to a public observation, timing guarantee or release condition requires a contract review before either consumer adopts it. The walking hold remains in force.

## Evidence

[Scenario contract](../SCENARIOS.md) · [Qualification plan](../nextstep.md) · [Access tests](../test_scenario.py)
