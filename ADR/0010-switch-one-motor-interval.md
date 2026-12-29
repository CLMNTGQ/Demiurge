# 10. Separate the integration clock from the live control schedule

29 December 2026 · Accepted for engineering diagnostics · [Protocol](../propagation/DESIGN.md)

## Context

A fixed-step walk changes both settlement and every subsequent integration interval. Replaying a single interval from a fixed state measures its immediate error. The propagation of that error through the live controller remains unknown.

## Decision

Use an isolated evaluator runner for `demiurge/interval-propagation-1`. Reproduce the archived native launch and clone it separately for each run. Switch the integration grid after one motor update for exactly 5 ms, then restore the native grid before processing the next delay and motor command. The plant and plate continue from their resulting states. Keep the 50 Hz policy, 200 Hz motor, force timing and delay stream intact. The original integrator stays unchanged.

Index the entire force trace on integer 0.3125 ms units by repeating each 0.625 ms sample twice. Keep the original duration-based hysteresis and earliest onset. Report a sustained contact at intermediate times only after 10 ms of qualifying load. Never use a mixed-grid sample count as elapsed time.

## Consequences

The native and full alternate controls have fixed grids and can be compared against archived trace hashes. A switched path needs its step schedule as well as a hash. The exported shifts, times, actuator diagnostics and provenance are evaluator data only. This interface cannot release walks or supply observations to either research policy.
