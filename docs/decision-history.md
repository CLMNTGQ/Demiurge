# Démiurge · Decision history

30 December 2026 · [Source revision 516cffe](https://github.com/CLMNTGQ/Demiurge/commit/516cffed11cced003351ce6dc65c85ff83c83a1d)

The first column opens the exact text before consolidation, including its original status, conditions and evidence. The last column points to the current rule, experiment, archive or proposal. Retired numbers remain reserved.

## ADR history

| Original | Subject | Treatment | Current location |
| --- | --- | --- | --- |
| [ADR-0001](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0001-simulator-boundary.md) | One simulator serving two independent studies | Kept | [ADR-0001](../ADR/0001-simulator-boundary.md) |
| [ADR-0002](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0002-force-sampling.md) | Keep intermediate motor force refresh experimental | Merged | [ADR-0007](../ADR/0007-isolate-contact-formulation.md) |
| [ADR-0003](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0003-friction-adapter.md) | Isolate the friction correction in a guarded motor adapter | Kept | [ADR-0003](../ADR/0003-friction-adapter.md) |
| [ADR-0004](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0004-linear-reference-scenes.md) | Explicit linear reference scenes | Kept | [ADR-0004](../ADR/0004-linear-reference-scenes.md) |
| [ADR-0005](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0005-guided-contact-fixtures.md) | Separate guided contact from walking qualification | Kept | [ADR-0005](../ADR/0005-guided-contact-fixtures.md) |
| [ADR-0006](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0006-body-observations.md) | Separate settled observations, moving observations and contact metadata | Kept | [ADR-0006](../ADR/0006-body-observations.md) |
| [ADR-0007](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0007-isolate-contact-formulation.md) | Keep alternative contact formulations separate from the reference | Kept | [ADR-0007](../ADR/0007-isolate-contact-formulation.md) |
| [ADR-0008](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0008-isolate-oscillator-fixtures.md) | Separate controlled guide fixtures from walking qualification | Merged | [ADR-0005](../ADR/0005-guided-contact-fixtures.md) |
| [ADR-0009](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0009-grounded-link.md) | Preserve the local force when locking the second mass | Moved | [Engineering note](engineering-log.md#locked-and-mobile-links) |
| [ADR-0010](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0010-switch-one-motor-interval.md) | Separate the integration clock from the live control schedule | Kept | [ADR-0010](../ADR/0010-switch-one-motor-interval.md) |
| [ADR-0011](https://github.com/CLMNTGQ/Demiurge/blob/516cffed11cced003351ce6dc65c85ff83c83a1d/ADR/0011-replay-early-policy-outputs.md) | Separate early policy outputs from motor feedback | Moved | [Engineering note](engineering-log.md#early-policy-replay) |
