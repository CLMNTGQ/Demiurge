"""Recalculate the archived gates without requiring robot assets."""
import csv
import json
import math
from itertools import product
from pathlib import Path
import unittest

import numpy as np

from crossing_assets import digest
from history_check import CASES, summary
from refresh import STARTS
from stability import labels, mask, disjoint

ROOT = Path(__file__).resolve().parent


def read(name):
    with (ROOT / 'results' / (name + '.csv')).open() as f:
        return list(csv.DictReader(f))


class RefreshTests(unittest.TestCase):
    def test_digest_and_provenance(self):
        manifest = json.loads((ROOT / "results/refresh_manifest.json").read_text())
        self.assertFalse(manifest["release"])
        for section, folder in (("inputs", ROOT), ("outputs", ROOT / "results")):
            for file, value in manifest[section].items():
                self.assertEqual(value, digest(folder / file))
        old = {(r["condition"], r["dt_ms"]): r["sha256"] for r in read("friction_trials")}
        new = [r for r in read("refresh_trials") if int(r["seed"]) == STARTS[0]
               and r["sampling"] == "original"]
        self.assertEqual(len(new), 9)
        self.assertEqual(old, {(r["condition"], r["dt_ms"]): r["sha256"] for r in new})

    def test_full_screen(self):
        trials = read("refresh_trials")
        self.assertEqual(len(trials), 42)
        for t in trials:
            self.assertEqual(int(t["motor_updates"]), 480)
            self.assertEqual(int(t["refreshes"]), 360 if t["sampling"] == "refresh" else 0)
            self.assertEqual(int(t["physics_steps"]), round(2400/float(t["dt_ms"])))
        def key(r):
            return int(r["seed"]), r["sampling"], r["condition"]
        rows = read("refresh_screen")
        self.assertEqual(len(rows), 18)
        self.assertEqual(set(map(key, rows)), set(product(STARTS, ("original", "refresh"),
                                                        ("rigid", "fast", "slow"))))
        for r in rows:
            a, b = [v for v in trials if key(v) == key(r) and v["dt_ms"] != "5"]
            self.assertEqual({a["dt_ms"], b["dt_ms"]}, {"2.5", "1.25"})
            delta = lambda k: abs(float(a[k])-float(b[k]))
            ok = (a["first_two"] == b["first_two"] and len(a["first_two"]) == 2 and
                  min(float(t["alignment"]) for t in (a, b)) >= .5 and
                  max(delta("first_ms"), delta("second_ms")) <= 20 and
                  delta("peak_z_mm") <= .5 and math.hypot(delta("x_mm"), delta("y_mm")) <= 5)
            self.assertEqual(ok, r["decision"] == "pass")
            self.assertAlmostEqual(math.hypot(delta("x_mm"), delta("y_mm")),
                                   float(r["terminal_drift_mm"]), places=5)

    def test_history_controls(self):
        trials = read("history_trials")
        self.assertEqual(len(trials), 36)
        for r in read("history_pairs"):
            subset = {(float(t["dt_ms"]), t["condition"]): t for t in trials if t["seed"] == r["seed"]}
            self.assertEqual(set(subset), set(product((2.5, 1.25), CASES)))
            for h, name in [(2.5, "coarse_mm"), (1.25, "fine_mm")]:
                self.assertEqual(subset[h, "no_memory100"]["sha256"],
                                 subset[h, "no_memory1000"]["sha256"])
                d = float(subset[h,"rest100"]["second_peak_mm"]) - float(subset[h,"rest1000"]["second_peak_mm"])
                self.assertAlmostEqual(float(r[name]), d, places=6)
                match, = [v for v in read("refresh_trials") if v["seed"] == r["seed"]
                          and float(v["dt_ms"]) == h and v["sampling"] == "original"
                          and v["condition"] == "slow"]
                self.assertEqual(match["sha256"], subset[h,"unprepared"]["sha256"])

    def test_missing_and_different_feet(self):
        row = dict(first_two="LR", second_support=1, second_peak_mm=3., alignment=.99,
                   first_ms=400., second_ms=800., peak_z_mm=4., x_mm=12., y_mm=3.)
        rows = {(dt, n): dict(row, second_peak_mm=3. if n=="rest100" else 2.)
                for dt, n in product([2.5, 1.25], ["rest100", "rest1000"])}
        self.assertEqual(summary(1, rows)["candidate"], 1)
        rows[1.25, "rest100"]["first_two"] = "RL"
        self.assertEqual(summary(1, rows)["candidate"], 0)
        rows[1.25, "rest100"].update(second_support=0, second_peak_mm=None)
        result = summary(1, rows)
        self.assertEqual(result["candidate"], 0)
        self.assertIsNone(result["fine_mm"])

    def test_goal_boundaries(self):
        xy = np.zeros((8, 2))
        xy[:, 0] = [10., 10.01, 9.99, 0., 0., 0., 0., 0.]
        up = np.array([.50, 1., 1., .49, .49, .49, .49, .49])
        bits = labels(xy, up)
        self.assertEqual(bits.shape, (5, 4, 8))
        self.assertEqual(mask(bits[0, 0]), 5)
        self.assertEqual(mask(bits[0, 1]), 7)
        self.assertEqual([disjoint(5, b) for b in (0, 1, 2, 4, 6, 8)], [0, 0, 1, 0, 0, 1])

    def test_mask_reconstruction(self):
        rows = read("stability_labels")
        self.assertEqual(len(rows), 180)
        for r in rows:
            changed = int(r["coarse_mask"]) ^ int(r["fine_mask"])
            self.assertEqual(changed.bit_count(), int(r["changed"]))
            self.assertEqual((changed & int(r["within_5_mask"])).bit_count(), int(r["changed_within_5"]))
        for p in read("stability_pairs"):
            fast, slow = [r for r in rows if r["surface"] != "rigid" and all(
                r[k] == p[k] for k in ("prefix", "goal", "radius_mm"))]
            for k in ("coarse", "fine"):
                a, b = [int(r[k+"_mask"]) for r in (fast, slow)]
                self.assertEqual(int(p[k+"_disjoint"]), int(min(a, b) > 0 and a & b == 0))
            self.assertEqual(int(p["both_sets_stable"]),
                             int(all(r["changed"] == "0" for r in (fast, slow))))
