"""Asset-free checks for the action-contrast diagnostic."""

import csv
import math
import unittest
from itertools import combinations, product

import numpy as np

from action_drift import ROOT, score


def load(file):
    with (ROOT / "results" / file).open() as f:
        return list(csv.DictReader(f))


def index(rows):
    points = {}
    for r in rows:
        key = (r["floor"], float(r["origin_ms"]), int(r["elapsed_ms"]),
               float(r["step_ms"]), int(r["action"]))
        assert key not in points
        points[key] = (float(r["x_mm"]), float(r["y_mm"]))
    return points


def minus(a, b):
    return tuple(x-y for x, y in zip(a, b, strict=True))


class ActionTests(unittest.TestCase):
    def test_translation_and_no_drift(self):
        x = np.zeros((2, 2, 8, 2))
        x[..., 0] = np.arange(8)
        self.assertIsNone(score(x)["common_share"])
        x[0, 0] += [3, 4]
        x[1, 0] -= [3, 4]
        r = score(x)
        self.assertEqual(r["contrast_rms_mm"], 0)
        self.assertEqual(r["action_rms_mm"], 5)
        self.assertEqual(r["actions_over_5mm"], 0)
        self.assertEqual(r["stable_forward"], 56)
        self.assertEqual(r["common_share"], 1)

    def test_equal_and_opposite(self):
        x = np.zeros((1, 2, 8, 2))
        x[0, 0, :4, 0] = 4
        x[0, 0, 4:, 0] = -4
        r = score(x)
        self.assertEqual(r["common_share"], 0)
        self.assertEqual(r["contrast_max_mm"], 8)
        self.assertEqual(r["contrasts_over_5mm"], 16)
        self.assertEqual(r["stable_forward"], 0)
        self.assertAlmostEqual(r["contrast_rms_mm"], 8*math.sqrt(16/28))

    def test_reject_incomplete_or_nonfinite(self):
        with self.assertRaises(ValueError):
            score(np.zeros((1, 2, 7, 2)))
        with self.assertRaises(ValueError):
            score(np.full((1, 2, 8, 2), np.nan))

    def test_archived_continuation_and_coverage(self):
        rows = load("action_endpoints.csv")
        p = index(rows)
        expected = set(product(("rigid", "fast", "slow"), (2.5, 1.25), (400, 1400),
                               (2.5, 1.25), range(8)))
        self.assertEqual(set(p), expected)
        self.assertTrue(all(-1 <= float(r["minimum_alignment"]) <= 1 for r in rows))
        old = index([dict(r, action=6) for r in load("fork_observations.csv")
                     if r["event"] == "decision" and int(r["elapsed_ms"]) >= 400])
        self.assertEqual({k: v for k, v in p.items() if k[-1] == 6}, old)

    def test_recompute_from_csv(self):
        p = index(load("action_endpoints.csv"))
        rows = load("action_drift.csv")
        self.assertEqual(len(rows), 20)
        for row in rows:
            floor, time = row["floor"], int(row["elapsed_ms"])
            surfaces = ("rigid", "fast", "slow") if floor == "pooled" else [floor]
            origins = (2.5, 1.25) if row["origin_ms"] == "all" else [float(row["origin_ms"])]
            absolute, drift, signal, common = [], [], [], []
            weak = stable = 0
            for f, origin in product(surfaces, origins):
                def xy(h, a):
                    if f == "fast_minus_slow":
                        return minus(p["fast", origin, time, h, a], p["slow", origin, time, h, a])
                    return p[f, origin, time, h, a]

                err = [minus(xy(2.5, a), xy(1.25, a)) for a in range(8)]
                absolute.extend(math.hypot(*v) for v in err)
                common.append(sum((sum(c)/8)**2 for c in zip(*err)))
                for a, b in combinations(range(8), 2):
                    u, v = [minus(xy(h, a), xy(h, b)) for h in (2.5, 1.25)]
                    drift.append(math.dist(u, v))
                    signal.extend([math.hypot(*u), math.hypot(*v)])
                    weak += drift[-1] >= min(signal[-2:])
                    stable += (u[0]*v[0] > 0 and min(abs(u[0]), abs(v[0])) > abs(u[0]-v[0]))
            for field, values in (("action", absolute), ("contrast", drift), ("signal", signal)):
                value = math.sqrt(sum(x*x for x in values)/len(values))
                self.assertAlmostEqual(float(row[field + "_rms_mm"]), value, delta=1e-6)
                if field != "signal":
                    self.assertAlmostEqual(float(row[field + "_max_mm"]), max(values), delta=1e-6)
                    self.assertEqual(int(row["pairs" if field == "contrast" else "actions"]), len(values))
                    self.assertEqual(int(row[field + "s_over_5mm"]), sum(x > 5 for x in values))
            self.assertAlmostEqual(float(row["common_share"]),
                                   8*sum(common)/sum(x*x for x in absolute), delta=1e-6)
            self.assertEqual(int(row["drift_ge_smaller_signal"]), weak)
            self.assertEqual(int(row["stable_forward"]), stable)


if __name__ == "__main__":
    unittest.main()
