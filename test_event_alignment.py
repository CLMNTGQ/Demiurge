"""Asset-free checks of the mixed-clock event and its complete score table."""
import math
import unittest
from itertools import product

import numpy as np

from event_alignment import (archive, contrast, matching_time, stable,
                             support, timing_rows, valid)


def fake(t, side, status="valid"):
    path = np.c_[np.arange(1121)*1.25, np.zeros(1121)]
    return dict(onset=t, side=side, status=status, velocity=np.array([1., 0.]),
                stride=1, path=path)


class Events(unittest.TestCase):
    def test_existing_right_and_new_left(self):
        for a, b in product((1, 2), repeat=2):
            prefix = np.tile([0., 1.], (16//a, 1))
            end = np.tile([0., 1.], (32//b, 1))
            end[6//b:, 0] = 1.
            self.assertEqual(support(prefix, a, end, b), (6, 0, "valid"))
            end[6//b:, 0] = 0.
            self.assertEqual(support(prefix, a, end, b), (None, None, "missing"))

    def test_straddling_contact_is_not_new(self):
        # Left onset predates the fork but is confirmed afterwards.
        before = np.tile([0., 5.], (16, 1))
        before[-2:, 0] = 1.
        after = np.tile([1., 5.], (10, 1))
        self.assertEqual(support(before, 2, after, 1), (None, None, "missing"))

    def test_rearm_and_wrong_foot(self):
        before = np.tile([0., 1.], (20, 1))
        before[-10:, 1] = .5
        after = np.tile([0., 1.], (20, 1))
        after[:3, 1] = .5
        self.assertEqual(support(before, 1, after, 2), (6, 1, "repeated"))
        after[2, 1] = 1.
        self.assertEqual(support(before, 1, after, 2), (None, None, "missing"))

    def test_side_and_time_controls(self):
        rows = [fake(30, 0), fake(32, 0)] * 2
        self.assertEqual(matching_time(rows), 32)
        t, d = contrast(rows)
        self.assertTrue(valid(rows))
        self.assertTrue(stable(d["event"]))
        self.assertFalse(stable(d["detrended"]))
        self.assertFalse(stable(d["matched"]))
        for failure in (fake(30, 1), fake(None, None, "missing"), fake(30, 0, "repeated")):
            t, d = contrast(rows[:3]+[failure])
            self.assertIsNone(d["event"])
            self.assertFalse(stable(d["event"]))
            self.assertIsNotNone(d["fixed_120"])

    def test_sign_threshold(self):
        self.assertFalse(stable(np.array([[2., 0.], [1., 0.]])))
        self.assertFalse(stable(np.array([[1., 0.], [-1., 0.]])))
        self.assertTrue(stable(np.array([[-1.9, 0.], [-1., 0.]])))

    def test_missing_event_keeps_fixed_clock(self):
        data = {("rigid", 1.25, 2.5, 6): fake(None, None, "missing"),
                ("rigid", 1.25, 1.25, 6): fake(82, 0)}
        first, second = timing_rows(data)
        self.assertIsNone(first["event_x_mm"])
        self.assertEqual(first["fixed_120_x_mm"], 120.)
        self.assertEqual(first["paired_pass"], 0)
        self.assertEqual(second["paired_pass"], 0)

    def test_tied_new_contacts(self):
        before = np.zeros((24, 2))
        before[:8, 1] = 2.
        self.assertEqual(support(before, 1, np.ones((8, 2)), 1)[2], "ambiguous")

    def test_native_command_timing_and_paths(self):
        rows = archive("event_timing.csv")
        keys = {(r["floor"], float(r["origin_ms"]), float(r["step_ms"]), int(r["action"])) for r in rows}
        self.assertEqual(keys, set(product(("rigid", "fast", "slow"), (1.25, 2.5), (1.25, 2.5), range(8))))
        self.assertEqual(len(keys), len(rows))
        for r in rows:
            partner = next(s for s in rows if s["step_ms"] != r["step_ms"]
                           and all(s[k] == r[k] for k in ("floor", "origin_ms", "action")))
            if r["onset_ms"] and partner["onset_ms"]:
                shift = abs(float(r["onset_ms"])-float(partner["onset_ms"]))
                self.assertEqual(float(r["shift_ms"]), shift)
                ok = (r["foot"] == partner["foot"] and shift <= 20
                      and r["status"] == partner["status"] == "valid")
                self.assertEqual(int(r["paired_pass"]), int(ok))
            else:
                self.assertEqual(int(r["paired_pass"]), 0)
            if r["onset_ms"]:
                self.assertEqual(float(r["onset_ms"]) % float(r["step_ms"]), 0)
                for k in ("x", "y"):
                    adjusted = float(r[f"event_{k}_mm"]) - float(r[f"v{k}_mm_ms"])*(float(r["onset_ms"]) - 120.)
                    self.assertAlmostEqual(adjusted, float(r[f"detrended_{k}_mm"]), delta=1e-6)
            if r["action"] == "6" and r["origin_ms"] == r["step_ms"]:
                onset = next(s for s in archive("crossing/footfalls.csv")
                             if s["condition"] == r["floor"] and s["dt_ms"] == r["origin_ms"]
                             and float(s["onset_ms"]) >= 1000)
                self.assertEqual(onset["foot"], r["foot"])
                self.assertEqual(float(onset["onset_ms"])-1000, float(r["onset_ms"]))

    def test_independent_comparison(self):
        refs = archive("event_pairs.csv")
        self.assertEqual(len(refs), 224)
        self.assertEqual(len({(r["scope"], r["origin_ms"], r["a"], r["b"]) for r in refs}), 224)
        point = {(r["floor"], r["origin_ms"], r["step_ms"], r["action"]): r
                 for r in archive("event_timing.csv")}
        fixed = {(r["floor"], r["origin_ms"], r["step_ms"], r["action"], r["elapsed_ms"]): r
                 for r in archive("action_endpoints.csv")}
        old = {r["floor"]+r["elapsed_ms"]: r for r in archive("action_drift.csv")
               if r["origin_ms"] == "all"}
        for row in archive("event_scores.csv"):
            scope, method, orig = row["scope"], row["method"], row["origin_ms"]
            double = scope == "fast_minus_slow"
            group = [r for r in refs if (r["scope"] == "fast_minus_slow") == double
                     and orig in ("all", r["origin_ms"])]
            self.assertEqual(len(group), int(row["pairs"]))
            observed = 0
            signal, drift = [], []
            for r in group:
                surfaces = ["fast", "slow"] if double else [r["scope"]]
                keys = [(f, r["origin_ms"], h, a) for f, h, a in
                        product(surfaces, ("2.5", "1.25"), (r["a"], r["b"]))]
                ok = all(point[k]["status"] == "valid" for k in keys)
                ok &= len({point[k]["foot"] for k in keys}) == 1
                self.assertEqual(int(r["event_valid"]), int(ok))
                times = [point[k]["onset_ms"] for k in keys]
                t = 120 if "" in times else 2.5 * math.floor(sum(map(float, times))/len(times)/2.5 + .5)
                self.assertEqual(float(r["matched_ms"]), t)
                if method in ("event", "detrended") and not ok:
                    self.assertEqual(int(r[method+"_pass"]), 0)
                    continue

                def gap(h, axis):
                    if method == "matched":
                        stem = "coarse" if h == "2.5" else "fine"
                        return float(r[stem+"_matched_"+axis+"_mm"])
                    value = 0
                    for i, f in enumerate(surfaces):
                        for j, action in enumerate((r["a"], r["b"])):
                            k = f, r["origin_ms"], h, action
                            if method in ("fixed_400", "fixed_1400"):
                                v = fixed[k+(method[6:],)][axis+"_mm"]
                            else:
                                v = point[k][method+"_"+axis+"_mm"]
                            value += (-1)**(i+j)*float(v)
                    return value

                a, b = [tuple(gap(h, k) for k in ("x", "y")) for h in ("2.5", "1.25")]
                passes = a[0]*b[0] > 0 and min(abs(a[0]),abs(b[0])) > abs(a[0]-b[0])
                self.assertEqual(int(r[method+"_pass"]), int(passes))
                observed += passes
                signal.extend([math.hypot(*a), math.hypot(*b)])
                drift.append(math.dist(a, b))
            self.assertEqual(observed, int(row["stable_forward"]))
            self.assertEqual(len(group)-len(drift), int(row["missing_or_invalid"]))
            for other in ("matched", "fixed_120"):
                delta = [int(r[method+"_pass"])-int(r[other+"_pass"]) for r in group]
                self.assertEqual(int(row["gained_vs_"+other]), delta.count(1))
                self.assertEqual(int(row["lost_vs_"+other]), delta.count(-1))
            for name, seq in [("signal", signal), ("drift", drift)]:
                if seq:
                    self.assertAlmostEqual(math.sqrt(sum(x*x for x in seq)/len(seq)),
                                           float(row[name+"_rms_mm"]), delta=1e-6)
            if orig == "all" and method in ("fixed_400", "fixed_1400"):
                reference = old[scope+method[6:]]
                self.assertEqual(row["stable_forward"], reference["stable_forward"])
                self.assertEqual(row["drift_rms_mm"], reference["contrast_rms_mm"])


if __name__ == "__main__":
    unittest.main()
