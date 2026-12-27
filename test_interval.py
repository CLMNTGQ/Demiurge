"""Small independent checks of the interval observations and refinement tables."""
import csv
from itertools import product
import math
import unittest

import numpy as np

from interval import END, GUARD, PERIOD, ROOT, START, first_change, window_peak
from interval_refinement import MODES


def rows(name):
    with (ROOT / "results" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def key(row):
    return row["surface"], float(row["origin_ms"]), float(row["walk_ms"])


COARSE, FINE = 2.5, 1.25
STEPS = (COARSE, FINE)
SURFACES = ("rigid", "slow")
PATHS = set(product(SURFACES, STEPS, STEPS))


class MotorIntervalTests(unittest.TestCase):
    def test_timing(self):
        values = np.array([0., GUARD, 2*GUARD, 4*GUARD])
        self.assertEqual(first_change(values, 0), (START+10, 2*GUARD))
        self.assertEqual(first_change(values, PERIOD), (START+15, 2*GUARD))
        self.assertEqual(first_change(values[:2], 0), (None, None))
        self.assertEqual(window_peak(values, values < 3*GUARD), (START+15, 2*GUARD*1000))
        self.assertEqual(window_peak(values, values < 0), (None, None))

    def test_prior_restart_identity_and_event_clock(self):
        ref = {(r["surface"], float(r["origin_ms"])): r for r in rows("restarts")
               if int(r["restart_ms"]) == START}
        data = rows("interval_paths")
        self.assertEqual(len(data), len(PATHS))
        self.assertEqual({key(r) for r in data}, PATHS)
        for r in data:
            surface, origin, step = key(r)
            known = ref[surface, origin]
            self.assertEqual(r["live_trace_sha256"], known["coarse_sha256" if step == COARSE else "fine_sha256"])
            self.assertTrue(START < float(r["pre_until_ms"]) <= float(r["first_touch_bin_ms"])
                            <= float(r["first_on_ms"]) < float(r["second_on_ms"])
                            < float(r["second_off_ms"]) <= END)
            self.assertTrue(float(r["pre_peak_end_ms"]) <= float(r["pre_until_ms"])
                            < float(r["later_peak_end_ms"]) <= END)
            self.assertIn(r["order"], ("LR", "RL"))

    def test_live_and_local_first_errors(self):
        examples = {(key(r), int(r["start_ms"])): r for r in rows("interval_examples")}
        self.assertEqual(set(examples), set(product(PATHS, (460, 465, 480, 510))))
        changes = {(r["surface"], float(r["origin_ms"]), r["field"]): r
                   for r in rows("interval_changes")}
        for surface, origin in product(SURFACES, STEPS):
            a, b = [examples[(surface, origin, step), START] for step in STEPS]
            for f in ("policy_norm", "delayed_norm", "load_norm", "ctrl_norm", "applied_norm"):
                self.assertEqual(a[f], b[f])
            for r in (a, b):
                self.assertEqual(r["hit"], "0")
                self.assertEqual(float(r["local_applied_SI"]), 0)
                self.assertEqual(float(r["target_L_Ns"]) + float(r["target_R_Ns"]), 0)
            for field, names, scale in (("velocity", ("vx_mm_s", "vy_mm_s", "vz_mm_s"), 1000),
                                        ("impulse", ("start_L_Ns", "start_R_Ns"), 1)):
                distance = math.dist([float(a[n]) for n in names], [float(b[n]) for n in names])/scale
                c = changes[surface, origin, field]
                self.assertEqual(int(c["time_ms"]), START+PERIOD)
                self.assertAlmostEqual(distance, float(c["norm"]), delta=1e-9)
                self.assertAlmostEqual(distance, float(a[f"local_{field}_SI"]), delta=1e-9)
            for field, t in (("load", 465), ("ctrl", 465), ("applied", 470),
                             ("policy", 480), ("delayed", 510)):
                self.assertEqual(int(changes[surface, origin, field]["time_ms"]), t)

    def test_refinement_direct_calculation(self):
        samples = rows("interval_interventions")
        grid = (2.5, 1.25, .625, .3125)
        series = {(key(r), int(r["start_ms"]), r["mode"], float(r["step_ms"])): r for r in samples}
        self.assertEqual(len(series), len(samples))
        self.assertEqual(set(series), set(product(PATHS, (460,465), MODES, grid)))
        for (path, start, mode, h), r in series.items():
            rigid = series[("rigid", *path[1:]), start, mode, h]
            for field in ("vx_mm_s", "vy_mm_s", "vz_mm_s", "left_Ns", "right_Ns"):
                self.assertEqual(r[field], rigid[field])
            if mode != "native":
                self.assertEqual(float(r["right_Ns"]), 0.)
                self.assertEqual(r["first_right_offset_ms"], "")
            if mode == "no_contacts":
                self.assertEqual(float(r["left_Ns"]), 0.)
        records = rows("interval_refinement")
        seen = set()
        for r in records:
            base = (key(r), int(r["start_ms"]), r["mode"])
            coarse, fine = float(r["coarse_ms"]), float(r["fine_ms"])
            self.assertEqual(coarse, 2*fine)
            seen.add((*base, coarse))
            a, b = [series[(*base, h)] for h in (coarse, fine)]
            for field, names, tol in (("dv_mm_s", ("vx_mm_s", "vy_mm_s", "vz_mm_s"), 3e-7),
                                      ("dxy_mm", ("x_mm", "y_mm"), 2e-8),
                                      ("impulse_gap_Ns", ("left_Ns", "right_Ns"), 2e-10)):
                expected = math.dist([float(a[k]) for k in names], [float(b[k]) for k in names])
                self.assertAlmostEqual(float(r[field]), expected, delta=tol)
        self.assertEqual(len(seen), len(records))
        self.assertEqual(seen, set(product(PATHS, (460,465), MODES, grid[:-1])))
