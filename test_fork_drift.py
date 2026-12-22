"""Asset-free integrity checks for the conditional divergence archive."""

import csv
import math
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from fork_drift import FLOORS, STEPS, check_clocks, change_resolution


def load(name):
    with (Path(__file__).parent / "results" / name).open() as f:
        return list(csv.DictReader(f))


class ForkTests(unittest.TestCase):
    def test_mixed_clock_keeps_past_count(self):
        r = SimpleNamespace(
            m=SimpleNamespace(opt=SimpleNamespace()),
            d=SimpleNamespace(time=1.02, warning=SimpleNamespace(number=np.zeros(1))),
            tau=0.8, tick=51, t0=0, motor_count=204, physics_count=416,
        )
        change_resolution(r, 0.00125)
        self.assertEqual(r.m.opt.timestep, r.dt)
        self.assertAlmostEqual(r.rate, 1-math.exp(-0.00125/0.8))
        check_clocks(r, (50, 200, 400, 1.0))
        r.physics_count = 816  # retroactive conversion of pre-fork substeps
        with self.assertRaises(AssertionError):
            check_clocks(r, (50, 200, 400, 1.0))

    def test_paired_coverage_and_differences(self):
        observations = load("fork_observations.csv")
        pairs = load("fork_differences.csv")
        self.assertEqual(len(observations), 96)
        self.assertEqual(len(pairs), 48)
        keys = set()
        for row, a, b in zip(pairs, observations[::2], observations[1::2], strict=True):
            for key in ("floor", "event", "origin_ms", "fork_tick", "elapsed_ms"):
                self.assertEqual(row[key], a[key])
                self.assertEqual(row[key], b[key])
            t = int(row["elapsed_ms"])
            tick = int(row["fork_tick"])
            self.assertEqual(tick, 50 if row["event"] == "decision" else
                             (33 if row["origin_ms"] == "2.5" else 34))
            keys.add((row["floor"], row["event"], float(row["origin_ms"]), t))
            for r, dt in zip((a, b), STEPS, strict=True):
                self.assertEqual(float(r["step_ms"]), dt * 1000)
                self.assertEqual(int(r["motor_updates"])*5, t)
                self.assertEqual(int(r["physics_calls"])*round(dt*1e6), t*1000)
                self.assertGreaterEqual(float(r["minimum_alignment"]), 0.5)
            for name in list(row)[list(row).index("x_mm"):]:
                diff = float(a[name]) - float(b[name])
                if name == "yaw_deg":
                    diff = math.remainder(diff, 360)
                self.assertAlmostEqual(float(row[name]), diff, delta=1e-6)
            self.assertAlmostEqual(float(row["drift_mm"]),
                                   math.hypot(float(row["x_mm"]), float(row["y_mm"])), delta=1e-6)
            self.assertGreaterEqual(float(row["max_drift_mm"]), float(row["drift_mm"]))
            self.assertEqual(float(row["max_drift_mm"]) > 5, bool(row["first_over_5mm_elapsed_ms"]))
        expected = {(f, e, dt*1000, t) for f, _ in FLOORS for dt in STEPS
                    for e in ("before_touch", "decision")
                    for t in (20, 100, 400, 1400 if e == "decision" else
                              (1740 if dt == 0.0025 else 1720))}
        self.assertEqual(keys, expected)

    def test_historical_gate_stays_closed(self):
        self.assertEqual([r["decision"] for r in load("crossing/convergence.csv")],
                         ["hold", "hold", "hold"])


if __name__ == "__main__":
    unittest.main()
