"""Asset-free checks on both development screens and an independent two-body scene."""
import csv
import math
import unittest
from itertools import product

import mujoco as mj
import numpy as np

from friction_index import TOLERANCE, friction_terms
from motor_sync import ROOT


def read(name):
    with (ROOT / "results" / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


def keyed(rows):
    table = {(r["condition"], float(r["dt_ms"])): r for r in rows}
    assert len(table) == len(rows)
    return table


class MotorChecks(unittest.TestCase):
    def test_jacobian_uses_dof_coordinates(self):
        for floating in (True, False):
            base = "<freejoint/>" if floating else ""
            m = mj.MjModel.from_xml_string(f"""
                <mujoco><worldbody><body>{base}<geom type="sphere" size=".1"/>
                    <body pos="0 0 .4"><joint frictionloss=".5"/>
                        <geom type="sphere" size=".1"/>
                    </body>
                </body></worldbody></mujoco>""")
            d = mj.MjData(m)
            d.qvel[-1] = 1.
            mj.mj_forward(m, d)
            joint = np.array([m.njnt-1])
            dof = m.jnt_dofadr[joint]
            projected, indexed, legacy = friction_terms(m, d, joint, dof)
            self.assertGreater(abs(projected[0]), TOLERANCE)
            np.testing.assert_array_equal(indexed, projected)
            self.assertEqual(np.array_equal(legacy, projected), not floating)

    def test_mapping(self):
        rows = read("motor_mapping")
        self.assertEqual([int(r["joint_id"]) for r in rows], list(range(1, 16)))
        self.assertEqual([int(r["dof_id"]) for r in rows], list(range(6, 21)))
        self.assertTrue(all(int(r["rows_by_dof"]) == 1 for r in rows))
        for i, row in enumerate(rows):
            self.assertEqual(int(row["rows_by_joint"]), int(i >= 5))
            expected = 0 if i < 5 else float(rows[i-5]["dof_lookup_Nm"])
            self.assertEqual(float(row["joint_lookup_Nm"]), expected)

    def test_screen_archive(self):
        sources = keyed(read("crossing/trials"))
        surfaces = ("rigid", "fast", "slow")
        for code in ("motor", "friction"):
            trials = keyed(read(code+"_trials"))
            loads = keyed(read(code+"_loads"))
            contacts = read(code+"_footfalls")
            self.assertEqual(set(trials), set(product(surfaces, (5, 2.5, 1.25))))
            self.assertEqual(set(trials), set(loads))
            for key, trial in trials.items():
                meta = loads[key]
                self.assertEqual(meta["baseline_sha256"], sources[key]["sha256"])
                self.assertEqual(int(trial["motor_updates"]), 480)
                self.assertEqual(int(trial["physics_steps"]), 2400 / key[1])
                self.assertGreater(int(meta["precontact_ticks"]), 0)
                hits = [r for r in contacts if (r["condition"], float(r["dt_ms"])) == key]
                self.assertEqual(len(hits), int(trial["events"]))
                second = next(h for h in hits if h["foot"] != hits[0]["foot"])
                self.assertEqual(hits[0]["foot"] + second["foot"], trial["first_two"])
                self.assertEqual(hits[0]["onset_ms"], trial["first_ms"])
                self.assertEqual(second["onset_ms"], trial["second_ms"])
                if code == "motor":
                    self.assertEqual(int(meta["refreshes"]), 360)
                    self.assertGreater(float(meta["constraint_rms_Nm"]), 0.)
                else:
                    self.assertEqual(int(meta["updates"]), 480)
                    self.assertEqual(int(meta["old_lookup_mismatch_updates"]), 480)
                    self.assertLessEqual(float(meta["projection_max_Nm"]), TOLERANCE)
                    self.assertLessEqual(float(meta["budget_max_Nm"]), TOLERANCE)
            decisions = read(code+"_convergence")
            self.assertEqual([r["condition"] for r in decisions], list(surfaces))
            for gate in decisions:
                a, b = [trials[gate["condition"], dt] for dt in (2.5, 1.25)]
                def delta(k):
                    return abs(float(a[k])-float(b[k]))
                xy = math.hypot(delta("x_mm"), delta("y_mm"))
                peak = delta("peak_z_mm")
                onset = max(delta("first_ms"), delta("second_ms"))
                sides = a["first_two"] == b["first_two"]
                posture = min(float(a["alignment"]), float(b["alignment"])) >= .5
                self.assertEqual(int(gate["same_two_sides"]), int(sides))
                self.assertEqual(int(gate["upright"]), int(posture))
                self.assertAlmostEqual(float(gate["terminal_drift_mm"]), xy, delta=1e-6)
                self.assertAlmostEqual(float(gate["peak_shift_mm"]), peak, delta=1e-6)
                self.assertEqual(float(gate["max_onset_shift_ms"]), onset)
                accept = posture and sides and peak <= .5 and xy <= 5 and onset <= 20
                self.assertEqual(gate["decision"], "pass" if accept else "hold")


if __name__ == "__main__":
    unittest.main()
