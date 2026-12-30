# Locked and mobile guide

29 December 2026 · [Protocol](DESIGN.md) · [Engineering note](../docs/engineering-log.md#locked-and-mobile-links) · [Manifest](results/manifest.json)

**280 of 280 paths passed.** The locked link retains the local force of a spring and damper. Releasing it restores feedback from the second coordinate. The grid crosses seven primary configurations, five speeds, two threshold states and four link configurations.

The largest absolute displacement gap between 0.25 and 0.125 ms MuJoCo steps was 0.00001584 mm, rounded up. At 0.125 ms the largest gap to a separate scalar solver at 0.0625 ms was below 0.000004 mm. Both are below 0.001 mm. All 560 reverse-order replays agreed, the 28 linearity and switching controls passed, and 875 overlapping samples matched the archive at file precision.

| Secondary grounding (N/m) | Pairs above 0.002 mm at 200 ms | Mobile ahead of locked at 200 ms | Largest absolute gap through 500 ms (mm) |
| ---: | ---: | ---: | ---: |
| 35 | 70/70 | 70 | 22.504 |
| 140 | 70/70 | 60 | 13.505 |
| 560 | 70/70 | 58 | 3.596 |

These are single-path differences. A difference between two surfaces can cancel a shared displacement. The table gives no evidence about learned predictions or biped convergence.

[Cases](results/cases.csv) index [samples](results/samples.csv) by id. Use h125_mm at 20 ms intervals, with the reset state excluded. [Matched differences](results/contrasts.csv) include interpolated crossing shifts. [Controls](results/controls.csv) record linearity and engagement. Keep identifiers, reference paths, latent state and settings outside observation packets.

## Reproduce

From this directory with Python 3.12.16, NumPy 2.3.5 and MuJoCo 3.10.0, use the following commands. Exact manifest comparison requires the recorded versions.

```bash
sha256sum -c SHA256SUMS
python -m unittest -v
work=$(mktemp -d)
python modes.py "$work"
diff -r results "$work"
```
