# MicroDuck observations on a common rigid reference

28 December 2026 · [Export design](BODY-DESIGN.md) · [Displacement design](REFERENCE-DESIGN.md) · [Interface](ADR/0006-body-observations.md)

**A full 400 ms observation window precedes test-plate contact for both commands.** Command 5 turns on the approach throughout. Command 2 first reaches the plate between 425 and 445 ms. All measurements include ordinary support on the approach floor. These are engineering references on the three previously exposed starts.

## A common floor removes a confound

The [earlier reference grid](EXCITATION-DESIGN.md) associated each mass with a different reference surface. We crossed all 0, 35 and 95 g loads with the same rigid reference, commands 5 and 2, both step sizes and all starts. A fast guide at 80 ms and 7.9 mm provides the paired surface check. All 36 fast and 12 previously available rigid digests match. Every trajectory reproduces in reverse command order. All 36 initial readings and all 2,542 strictly pre-contact 20-channel samples match across surfaces at native precision. The fast and rigid surfaces cannot be distinguished from these paired prefixes.

| Rigid reference | Walks | Reaching test plate | Final XY shifts above 5 mm | Largest shift |
| --- | ---: | ---: | ---: | ---: |
| 5 · turn | 18 | 0 | 0/9 | 0.354 mm |
| 2 · arc | 18 | 18 | 8/9 | 24.457 mm |

The 36 post-command histories contain 4,320 rows at 50 Hz. The separate reset view precedes assigning the command. No exposed trajectory qualifies for training. [Readings](results/body/body.csv) · [Settled controls](results/body/body_start.csv) · [Boundary checks and hashes](results/body/body_meta.csv) · [Manifest](results/body/manifest.json) · [Exporter](body_export.py)

## Does the floor effect survive changes in integration step?

This second calculation uses the archived fast and slow trajectories. A local contrast is resolved when both steps agree in strict sign and each magnitude exceeds the magnitude of the change between steps. A zero is reported separately. Each column includes nine comparisons across three starts and three masses or mass pairs. They reuse trajectories.

| Command | Resolved floor effects | Resolved changes of floor effect across loads | Load pairs resolved with one sign at all starts |
| --- | ---: | ---: | ---: |
| 5 · turn | 9 exact zeros | 9 exact zeros | 0/3 |
| 2 · arc | 3/9 | 2/9 | 0/3 |
| 6 · forward control | 7/9 | 2/9 | 0/3 |

For the arc, changing from 0 to 95 g increases the floor contrast reproducibly on two starts. On the other start the change switches from −0.85 to +1.94 mm across integration steps. On the straight walk only the unloaded floor effect is resolved with the same sign at every start. No load pair has a consistently resolved interaction. The engineering references cannot establish an effect at the two study loads.

[All displacement comparisons](results/reference_screen.csv) · [Calculation](reference_screen.py) · [Full gait criteria](ISOLATION.md)

After [asset setup](SCENARIOS.md), run `bash verify_mechanics.sh ../microduck-assets` to recreate these tables and all accompanying mechanical checks. Use `python -m unittest -v test_isolation` for the offline checks.
