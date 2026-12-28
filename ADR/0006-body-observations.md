# 6. Separate settled observations, moving observations and contact metadata

28 December 2026 · Accepted for engineering · [Tables](../BODY.md) · [Design](../BODY-DESIGN.md)

## Context

The earlier grid associated one reference surface with each payload. The time before first contact is also a potential source of information. Cutting each trajectory at its own contact instant would reveal evaluator state through its length.

## Decision

Use a common rigid reference across the three engineering loads. Publish the observation export as `demiurge/body-observations-1` with three distinct views. Keep the 20-channel post-tick trace separate from the settled posture and the metadata table. The sensor order is three angular rates, three accelerations and fourteen relative joint positions. Use the same post-command cutoff for every trajectory within a comparison. Check that cutoff against both surfaces independently.

The assembler joins the files using seed, reference load, requested command, physics step and sample index where applicable. These are engineering tables with explicit labels. Pass only the permitted sensor slice and known command to a downstream calculation. Keep timing, contact, position, hidden labels and reset keys inside the evaluator. The diagnostic at tick zero has no access to the first policy choice. Downstream studies must review their input contract before any use of this view.

## Consequences

The [manifest](../results/body/manifest.json) pins inputs, assets, outputs and clocks. The studies can reproduce a calculation from files without importing this simulator. Verified replay on exposed starts permits development diagnostics only. The existing walking scenarios, sensors and qualification criteria are unchanged.
