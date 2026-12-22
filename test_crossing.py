"""Small deterministic tests without robot assets. Run the actual walker with crossing_check.py."""

import csv
import json
import unittest
from pathlib import Path

import numpy as np

from crossing_assets import digest
from crossing_check import footfalls, screen, supports


class CrossingTests(unittest.TestCase):
    def test_hysteresis(self):
        for dt in (0.005, 0.0025, 0.00125):
            n = round(0.005 / dt)
            f = np.zeros((30*n, 2))
            f[:n, 0] = 12  # 5 ms touch
            f[3*n:10*n, 0] = 1
            f[6*n:7*n, 0] = 0  # one short interruption
            f[4*n:10*n, 1] = 1
            f[16*n:, 0] = 12
            hits = footfalls(f, dt)
            self.assertEqual(hits, [(3*n, 10*n, 0), (4*n, 10*n, 1), (16*n, 30*n, 0)])
            self.assertEqual(supports(hits), hits[:2])
            self.assertEqual(supports([hits[0], hits[2]]), hits[:1])
            self.assertEqual(supports([]), [])

    def test_missing_and_simultaneous(self):
        f = np.ones((100, 2))
        self.assertEqual(len(supports(footfalls(f, 0.0025))), 1)
        self.assertEqual(footfalls(f * 0.99, 0.0025), [])

    def test_closed_thresholds(self):
        rows = [dict(condition=name, dt_ms=dt, second_support=1, first_two="LR",
                     first_ms=400, second_ms=900, x_mm=0, y_mm=0, peak_z_mm=0, alignment=0.5)
                for name in ("rigid", "fast", "slow") for dt in (2.5, 1.25)]
        rows[0].update(first_ms=420, x_mm=3, y_mm=4, peak_z_mm=0.5)
        self.assertEqual(screen(rows)[0]["decision"], "pass")
        for field in [dict(first_ms=420.01), dict(x_mm=3.01), dict(peak_z_mm=0.51),
                      dict(alignment=0.49), dict(second_support=0), dict(first_two="RL")]:
            modified = [dict(rows[0], **field), *rows[1:]]
            self.assertEqual(screen(modified)[0]["decision"], "hold")

    def test_archive(self):
        root = Path(__file__).parent
        out = root / "results/crossing"
        manifest = json.loads((out / "manifest.json").read_text())
        for base, label in [(root, "sources"), (out, "results")]:
            for path, sha in manifest[label].items():
                self.assertEqual(digest(base / path), sha)
        with (out / "trials.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 23)
        self.assertEqual(len({(v["dt_ms"], v["condition"]) for v in rows}), len(rows))
        numeric = ["dt_ms", "second_support", "first_ms", "second_ms",
                   "x_mm", "y_mm", "peak_z_mm", "alignment"]
        for row in rows:
            self.assertEqual(int(row["motor_updates"]), 480)
            self.assertEqual(int(row["physics_steps"]), round(2400 / float(row["dt_ms"])))
            for key in numeric:
                row[key] = float(row[key]) if row[key] else None
        self.assertEqual([x["decision"] for x in screen(rows)], ["hold"] * 3)
        self.assertEqual(manifest["downstream"], "hold")


if __name__ == "__main__":
    unittest.main()
