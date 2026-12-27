# 0001 · One simulator serving two independent studies

26 December 2026 · Accepted for engineering

Démiurge owns the MuJoCo scenes, contact mechanics, sensors, controller clocks, reproducible branching, technical validation and diagnostic tools. Physical-JEPA owns predictive representations and the experiment on unseen payload–floor pairs. Probe-or-Step owns observation access, costs and decisions. Each study owns its paper. A new material model or a more stable contact solver is an engineering change here. Model selection and research claims belong to the relevant study.

Keep the articulated reference and its initial failures reproducible. Engineering interventions run in isolation from the reference. Archive the full outcome on rigid, fast and slow supports. Replacing the default requires a documented repair, passing the original screen and checking independently chosen development starts. Do not select a solver after looking at learning or decision scores.

The first scenario format describes a single diagnostic start with explicit SI quantities, 50 policy ticks before branching, 70 ticks after, and one 200 Hz motor schedule. Record all terminal states, contacts, sensors, timing and provenance in an evaluator-only directory. A future exchange with either study will use versioned files and separate visibility rules. The two studies retain their own historical 60 + 20 banks.

## Acceptance checks for the example

- Compare a straight, a turning and a waiting prefix with eight suffixes each, on rigid and both moving supports. Repeat in reverse suffix order and require identical arrays at a fixed step. The straight continuation must equal the unbranched reference.
- Compare complete independent launches at 2.5 ms and 1.25 ms. Keep every pair. Use Euclidean terminal XY difference in the launch frame and the existing 5 mm engineering limit. Summarize by surface and prefix, retaining counts and maxima. This is diagnostic coverage on one previously exposed launch. The original three crossing tests still govern.
- Only a correction selector may receive the first 50 commanded twists and readings after its chosen prefix. Masking must leave gait feedback intact. Physical-JEPA must receive zero target observations before its initial forecast. Neither consumer can read the evaluator directory. While the hold is in force, generate diagnostics only.

## Amendment before generating the corrected branches

The [friction audit](../FRICTION-INDEX.md) identified a row-index error while the new interface was being built. Retain the full 72-case original-controller comparison. Run the exact same comparison using the DOF adapter, irrespective of how it affects drift. Require the caller to select the mapping explicitly. Record that choice in every pack. The synchronized timing intervention remains separate. Do not mix controllers in a comparison or treat an improved count as qualification.

## Interface review · 27 December 2026

The [scenario runner](../scenario.py) writes a `demiurge/branches-1` manifest with the scenario, clocks, versions, source and asset digests, trace and file hashes, and the trial table digest. It sets `split=diagnostic-only` and `downstream=hold`. These fields describe intended use. The files still contain privileged data and must stay with the evaluator.

The correction view returns detached, read-only copies of commands and sensors through tick 50, or no packet when masked. [Contract tests](../test_scenario.py) check replay order and visibility on a test double. They do not certify downstream isolation in a running consumer. [ADR-0003](0003-friction-adapter.md) documents the controller adapter. [ADR-0002](0002-force-sampling.md) governs force sampling independently.
