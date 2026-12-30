# Démiurge · Architecture decisions

These choices define component boundaries, data contracts, reproducibility and qualification. The register keeps decisions that still govern work, including binding stops.

[Decision history](../docs/decision-history.md) · [Engineering notes](../docs/engineering-log.md) · [Recording rules](../CONTRIBUTING.md) · [Plan](../nextstep.md)

| ID | Decision | Scope |
| --- | --- | --- |
| [ADR-0001](0001-simulator-boundary.md) | Keep one simulator and two independent studies | Engineering |
| [ADR-0003](0003-friction-adapter.md) | Isolate the friction correction behind an explicit adapter | Engineering |
| [ADR-0004](0004-linear-reference-scenes.md) | Version the linear surface contract | Engineering |
| [ADR-0005](0005-guided-contact-fixtures.md) | Qualify guided mechanisms separately from walking | Engineering |
| [ADR-0006](0006-body-observations.md) | Separate sensor views from settled state and contact labels | Engineering |
| [ADR-0007](0007-isolate-contact-formulation.md) | Keep a numerical reference and qualify variants in isolation | Engineering |
| [ADR-0010](0010-switch-one-motor-interval.md) | Keep controller clocks independent of physics refinement | Engineering |

Use the [template](templates/template.md) only for a new decision. Reserve all IDs through ADR-0011, including gaps. Check history before allocating the next ID.
