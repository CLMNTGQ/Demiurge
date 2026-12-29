# 8. Separate controlled guide fixtures from walking qualification

28 December 2026 · Accepted for engineering · [Protocol](../fixtures/DESIGN.md)

## Context

The [walking experiments](../LOCAL14.md) expose sensitivity to the integration step in closed-loop biped movement. A small guided mechanism permits an independent comparison of kinematics, units, sampling, material memory and coupling against equations with a known linear limit.

## Decision

Use an isolated MuJoCo runner for `demiurge/oscillator-1`. Its deterministic guide starts with a prescribed velocity and no gravity, contacts or walking policy. The guided mechanism runs in a separate process to isolate MuJoCo's process-wide callback. It exports displacement and numerical diagnostics, paired by deterministic engineering ID. The case table, ID, initial conditions, internal coordinates, and reference and diagnostic columns are evaluator metadata. Omit these from observation packets. Consumers may compare equations and trajectories offline, without importing this runner.

## Consequences

The [fixture checks](../fixtures/README.md) apply only to the declared grid of cases and sample times. These tables contain no family allocation or study bank. The guided model leaves all MicroDuck scenarios, friction adapters, raw traces, acceptance criteria and release decisions unchanged. A passing fixture cannot qualify a robot walk.
