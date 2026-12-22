"""Cross-check the supplementary tables against the original one-start screen."""
import csv
from pathlib import Path
import unittest



def read(name):
    with (Path(__file__).parent / "results" / name).open() as f:
        return list(csv.DictReader(f))


class Diagnostics(unittest.TestCase):
    def test_comparison(self):
        data = read("refinement.csv")
        self.assertEqual(len(data), 24)
        drift = {(r["floor"], r["settlement"], float(r["coarse_ms"]), float(r["fine_ms"])):
                 float(r["drift_2400ms_mm"]) for r in data}
        self.assertEqual(len(drift), 24)
        for r in read("crossing/convergence.csv"):
            self.assertAlmostEqual(drift[r["condition"], "own", 2.5, 1.25],
                                   float(r["terminal_drift_mm"]), places=5)
        feedback = read("feedback.csv")
        self.assertEqual(len(feedback), 9)
        for r in feedback:
            if r["policy"] == "live":
                self.assertEqual(drift[r["floor"], "same", 2.5, 1.25],
                                 float(r["drift_2400ms_mm"]))
                self.assertGreaterEqual(float(r["min_alignment"]), 0.5)
            else:
                self.assertLess(float(r["min_alignment"]), 0.5)

    def test_packets(self):
        rows = read("prefix.csv")
        self.assertEqual(len(rows), 6)
        self.assertEqual({(r["prefix"], float(r["dt_ms"])) for r in rows},
                         {(p, h) for p in ("direct", "probe", "wait") for h in (1.25, 2.5)})
        for r in rows:
            tick = int(r["first_sensor_difference_tick"])
            self.assertIn(tick, range(1, 51))
            self.assertEqual(tick, int(r["fast_contact_tick"]))
            self.assertEqual(tick, int(r["slow_contact_tick"]))
            self.assertLessEqual(int(r["changed_samples"]), 51 - tick)
            self.assertGreater(min(int(r[f"{floor}_loaded_events"])
                                   for floor in ("fast", "slow")), 0)


if __name__ == "__main__":
    unittest.main()
