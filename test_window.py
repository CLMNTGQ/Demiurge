"""Cross-check the repeated 5 ms interventions with the reference and cold-start archives."""
import csv
from itertools import product
from pathlib import Path
import unittest

from refresh import STARTS
from window_check import WINDOW


def read(name):
    with (Path(__file__).parent / "results" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


class WindowTests(unittest.TestCase):
    def setUp(self):
        rows = read("window")
        self.grid = {(int(r["seed"]), r["sampling"], r["target"], float(r["native_ms"]),
                      int(r["start_ms"])): r for r in rows}
        self.assertEqual(len(self.grid), len(rows))
        self.assertEqual(set(self.grid), set(product(STARTS, ("original", "refresh"),
                                                   ("rigid", "slow"), (2.5, 1.25), WINDOW)))

    def test_native_results_recover_original_intervention(self):
        rows = read("interval_refinement")
        for r in rows:
            if r["origin_ms"] != r["walk_ms"] or r["coarse_ms"] != "2.5":
                continue
            entry = self.grid[STARTS[0], "original", r["surface"], float(r["origin_ms"]), int(r["start_ms"])]
            self.assertEqual(entry[r["mode"]+"_mm_s"], r["dv_mm_s"])

    def test_two_targets_and_window_maximum(self):
        reduced = ties = loaded = 0
        for seed, arm, dt in product(STARTS, ("original", "refresh"), (2.5, 1.25)):
            rows = []
            for t in WINDOW:
                rigid = self.grid[seed, arm, "rigid", dt, t]
                slow = self.grid[seed, arm, "slow", dt, t]
                self.assertEqual(dict(rigid, target="slow"), slow)
                rows.append(rigid)
            loaded += any(float(r[k]) > 0 for r in rows for k in ("coarse_right_Ns", "fine_right_Ns"))
            delta = max(float(r["native_mm_s"]) for r in rows) - max(float(r["no_right_mm_s"]) for r in rows)
            reduced += delta > 1e-9
            ties += abs(delta) <= 1e-9
        self.assertEqual((reduced, ties, loaded), (11, 1, 12))
