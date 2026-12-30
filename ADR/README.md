# Démiurge · Architecture decisions

These choices define component boundaries, data contracts, reproducibility and qualification. The register keeps decisions that still govern work, including binding stops.

[Engineering notes](../docs/engineering-log.md) · [Recording rules](../CONTRIBUTING.md) · [Plan](../nextstep.md)

| ID | Decision | Scope |
| --- | --- | --- |
| [ADR-01](01-simulator-boundary.md) | Keep one simulator and two independent studies | Engineering |
| [ADR-02](02-friction-adapter.md) | Isolate the friction correction behind an explicit adapter | Engineering |
| [ADR-03](03-linear-reference-scenes.md) | Version the linear surface contract | Engineering |
| [ADR-04](04-guided-contact-fixtures.md) | Qualify guided mechanisms separately from walking | Engineering |
| [ADR-05](05-body-observations.md) | Separate sensor views from settled state and contact labels | Engineering |
| [ADR-06](06-isolate-contact-formulation.md) | Keep a numerical reference and qualify variants in isolation | Engineering |
| [ADR-07](07-switch-one-motor-interval.md) | Keep controller clocks independent of physics refinement | Engineering |

Use the [template](templates/template.md) for a new decision. Start at `ADR-01` and number entries consecutively within this register.
