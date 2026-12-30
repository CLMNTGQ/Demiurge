# ADR-05 · Separate sensor views from settled state and contact labels

Engineering · 28 December 2026

## Context

Truncating each record at its own contact time can reveal the hidden surface through sequence length. Mixing settled posture with moving measurements also changes the information available at launch.

## Decision

Export settled posture, post-command sensors and evaluator metadata separately. Use a common rigid reference and a fixed post-command cutoff checked on both surfaces. A consumer may receive only its authorized sensor slice and known command. Keep labels, contact times, position and join keys with the evaluator.

## Consequences and review

Timing and sensor order are part of the interface. Check the visibility of the first command and the cutoff before changing either. Reproducible engineering tables remain subject to the walking hold.

## Evidence

[Observation design](../BODY-DESIGN.md) · [Export checks](../BODY.md) · [Manifest](../results/body/manifest.json)
