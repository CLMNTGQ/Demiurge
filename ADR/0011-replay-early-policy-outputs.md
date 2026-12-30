# 11. Separate early policy outputs from motor feedback

30 December 2026 · Accepted for engineering diagnostics · [Protocol](../prefix23/DESIGN.md) · [Results](../prefix23/README.md)

## Context

Changing the integration grid only at launch left [nine endpoint failures](../propagation/README.md). Live 50 Hz policy updates could amplify the change. The actuator loop also responds to the state at 200 Hz, before the next policy decision. [Full playback](../FEEDBACK12.md) caused falls on cross-grid walks.

## Decision

Use an evaluator-only runner, `demiurge/early-feedback-1`. Reuse the [one-interval clock](0010-switch-one-motor-interval.md). Record the five original policy actions on the native walk and inject them in both the native copy and the launch-switched replay. Write each injected action to the policy's last-action memory. Keep the delay queue, actuator feedback, contacts and environment live. At 100 ms resume inference using the resulting state. The original controller and simulator are unchanged.

Require bitwise equality of the native traces with and without injection. Check the first 20 delayed motor targets relative to the native donor and compare delay hashes throughout the walk. Fail on any unmatched baseline hash, invalid clock, warning, invalid trace, premature plate difference or loss of upright alignment.

## Consequences

The intervention tests the necessity of changes in the first five policy actions for each threshold crossing. It leaves changes in actuator torque and later control possible. Its donor path is unavailable to a deployed robot. Neither study may use this runner for training or to select actions. Qualification still requires independent settlement and the complete original screen.
