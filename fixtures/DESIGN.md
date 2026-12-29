# Controlled oscillator cross-check

28 December 2026 · Development protocol recorded before generating these trajectories · Source revision [03deb48](https://github.com/CLMNTGQ/Demiurge/commit/03deb48002e180ba68e72df7f43987ff160490c8)

## Scope

Does an independent MuJoCo implementation reproduce the specified displacement of a horizontal guide, including a relaxing branch, threshold and attached mass? The simplest competing explanation for a difference is numerical integration or a sign, unit or timing error. This engineering comparison uses no robot contacts, learned model, observational noise or external assets. It cannot certify walking.

Let x denote displacement to the right in metres, v its velocity, and r the internal position of the relaxing branch. Let y and w denote the second displacement and velocity. All states start at zero except the initial v. Use SI units throughout.

- Level 0 has m v' = −k x − 3 v, with x' = v.
- Level 1 adds −80(x − r) with r' = (x − r)/τ.
- Level 2 also adds −260 max(0, x − 0.010). The extra spring acts only when x exceeds 10 mm.
- Level 3 additionally subtracts F = 95(x − y) + (v − w) from the primary net force. The second body obeys 0.45 w' = F − 140 y − 1.2 w and y' = w.

MuJoCo integrates the primary and optional second slide using native damping, stiffness and a signed fixed tendon. Represent r as a separate unit-mass numerical coordinate with r'' = (v − r')/τ. Its initial condition gives the invariant r + τ r' = x. The auxiliary coordinate is internal to the solver, never part of the mechanical payload. Apply the relaxing force and extra spring in a passive-force callback at every RK4 stage. Compare against an independently coded scalar RK4 reference integrating the first-order memory equation directly. Compare both against the exact damped oscillator at level 0.

## Fixed panel

Cross all four levels with each row below and each launch speed in {0.15, 0.50, 0.24, 0.42, 0.60} m/s. The first two speeds are the source schedule. All 140 combinations are exposed engineering cases. There is no stochastic sampling, family split or score-based selection.

| Mass (kg) | k (N/m) | τ (s) |
| ---: | ---: | ---: |
| 0.55 | 100 | 0.04 |
| 0.55 | 340 | 0.28 |
| 1.45 | 100 | 0.28 |
| 1.45 | 340 | 0.04 |
| 1.00 | 200 | 0.16 |
| 1.00 | 200 | 0.04 |
| 1.00 | 200 | 0.28 |

Record x in mm after every 20 ms through 500 ms. Preserve the 200 ms reading at sample 10. Run 0.5, 0.25 and 0.125 ms MuJoCo steps with a fresh reset, repeat the complete panel in reverse order and compare all stored states exactly. Independently integrate the reference at 0.0625 ms. Retain all discrepancies including those at the coarsest step. Inspect the 0.04 versus 0.28 s change at fixed 1 kg and 200 N/m, and verify exact invariance at level 0. This contrast checks correct wiring of the relaxation branch. A change at fixed mass and stiffness cannot establish identifiability when both are unknown.

## Engineering criteria

Require exact replay, no numerical warnings, clock error below 1 ns and invariant error below 10⁻¹⁰ m. Require absolute x discrepancy ≤0.001 mm over **all** stored times for each of the finest step against the reference and the two finest native steps against each other. Use the same displacement tolerance against the exact level-0 solution at every step. One micrometre is an engineering error budget for this panel. It is not a bound for untested inputs or a threshold for a learning result. A signed difference of two trajectories can accumulate both errors. Record failures before revising any implementation. All outputs are evaluator-only.
