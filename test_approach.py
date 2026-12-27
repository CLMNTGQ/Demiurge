"""Integrity checks for the matched approach and restart diagnostics."""
import csv
from itertools import product
import math
from pathlib import Path
import unittest

import numpy as np

from approach import support


def records(name):
    with (Path(__file__).parent / "results" / name).open() as stream:
        return list(csv.DictReader(stream))


SURFACES = ("rigid", "fast", "slow")
STEPS = (2.5, 1.25)


class ApproachChecks(unittest.TestCase):
    def test_support_uses_absolute_time_and_exclusive_cutoff(self):
        for steps in (8, 16):
            raw = np.zeros((14, steps, 9))
            raw[:, :, 2] = 2.0  # load only the left foot
            trace = {"raw": raw, "tick": np.arange(24, 38)}
            dt = .020 / steps
            self.assertIsNone(support(trace, dt))
            raw[12:, :, 3] = 1.0  # right foot onset at exactly 700 ms
            self.assertIsNone(support(trace, dt))
            raw[11, -1, 3] = 1.0
            self.assertAlmostEqual(support(trace, dt), 700 - dt*1000)

    def test_point_separation(self):
        rows = records("approach.csv")
        points = {(r["surface"], float(r["origin_ms"]), float(r["walk_ms"]), int(r["t_ms"])): r
                  for r in rows}
        self.assertEqual(len(rows), len(points))
        self.assertEqual(set(points), set(product(SURFACES, STEPS, STEPS, (0, 200, 400, 460))))
        self.assertEqual(len({r["vertex"] for r in rows}), 1)
        for r in rows:
            self.assertGreaterEqual(float(r["leading_x_mm"]), float(r["x_mm"]))
        for row in records("restarts.csv"):
            if int(row["restart_ms"]):
                continue
            a, b = [points[row["surface"], float(row["origin_ms"]), h, 460] for h in STEPS]
            for cols, field in ((("x_mm", "y_mm", "z_mm"), "marker_at_460_mm"),
                                (("vx_mm_s", "vy_mm_s", "vz_mm_s"), "speed_vector_at_460_mm_s")):
                measured = math.dist([float(a[c]) for c in cols], [float(b[c]) for c in cols])
                self.assertAlmostEqual(measured, float(row[field]), delta=2e-6)

    def test_continuations(self):
        prior = {(r["floor"], float(r["origin_ms"]), float(r["walk_ms"])): r
                 for r in records("seam.csv")}
        rows = records("restarts.csv")
        keys = set()
        for row in rows:
            floor, origin, at = row["surface"], float(row["origin_ms"]), int(row["restart_ms"])
            keys.add((floor, origin, at))
            onsets = []
            for name, dt in zip(("coarse", "fine"), STEPS, strict=True):
                value = row[name + "_right_ms"]
                onsets.append(bool(value))
                if value:
                    self.assertTrue(at <= float(value) < 700)
                if dt == origin or at == 0:
                    old = prior[floor, origin, dt]
                    self.assertEqual(old["sha256"], row[name + "_sha256"])
                    self.assertEqual(old["onset_ms"], value)
            self.assertEqual(int(row["changed"]), int(onsets[0] != onsets[1]))
            if at == 460:
                self.assertEqual(float(row["marker_at_460_mm"]), 0)
                self.assertEqual(float(row["speed_vector_at_460_mm_s"]), 0)
        self.assertEqual(len(keys), len(rows))
        self.assertEqual(keys, set(product(SURFACES, STEPS, (0, 400, 460))))

    def test_endpoint_and_support_differ(self):
        for at, switches, drifts in [(0, 3, 5), (400, 0, 4), (460, 0, 3)]:
            group = [r for r in records("restarts.csv") if int(r["restart_ms"]) == at]
            self.assertEqual(sum(int(r["changed"]) for r in group), switches)
            self.assertEqual(sum(float(r["terminal_mm"]) > 5 for r in group), drifts)
            self.assertTrue(all(float(r["terminal_mm"]) > 5 for r in group if r["surface"] == "slow"))
