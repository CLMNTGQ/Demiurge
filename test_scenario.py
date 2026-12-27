"""Contract checks without external robot assets."""
import copy
import unittest

import numpy as np
import yaml

from scenario import ROOT, fork, observations, validate


class Toy:
    """Every suffix mutates the clock. An omitted restore changes the test trace."""

    def __init__(self):
        self.tick = 0

    def snapshot(self):
        return self.tick

    def restore(self, tick):
        self.tick = tick

    def advance(self, cmd, duration):
        ticks = np.arange(self.tick + 1, self.tick + duration + 1)
        self.tick += duration
        return dict(tick=ticks, cmd=np.full((duration, 3), cmd),
                    sensors=np.tile(ticks[:, None] + cmd, (1, 20)), hidden=ticks**2)


class TestScenario(unittest.TestCase):
    def setUp(self):
        self.spec = yaml.safe_load((ROOT / "scenarios/crossing.yaml").read_text())

    def test_examples(self):
        self.assertEqual(len(validate(self.spec)["surfaces"]), 3)
        spec = copy.deepcopy(self.spec)
        spec["surfaces"] = [dict(rigid=False, tau_s=None, gap_m=None),
                            dict(rigid=False, tau_s=.8, gap_m=None, rest_s=.1)]
        validate(spec)

    def test_invalid_scenarios(self):
        for bad in (dict(prefixes=[[[6, 60]]]), dict(prefixes=[[[6, -1], [1, 51]]]),
                    dict(suffixes=[8]), dict(suffixes=[]), dict(suffixes=[True]),
                    dict(suffixes=[1, 1]), dict(physics_dt_s=.001),
                    dict(surfaces=[dict(rigid=True, gap_m=.008)]),
                    dict(surfaces=[dict(rigid=False, tau_s=None, gap_m=None, rest_s=.1)]),
                    dict(payload_kg=float("nan")), dict(split="test"), dict(seed=-1)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate(dict(self.spec, **bad))

    def test_replay_and_visibility(self):
        x = Toy()
        branches = fork(x, [(6, 30), (5, 20)], [0, 7])
        self.assertEqual(x.tick, 50)
        self.assertFalse(np.array_equal(branches[0]["sensors"], branches[7]["sensors"]))
        packet = observations(branches[0], masked=False)
        self.assertEqual(set(packet), {"sensors", "cmd"})
        self.assertEqual(packet["sensors"].shape, (50, 20))
        self.assertEqual(packet["cmd"].shape, (50, 3))
        self.assertIsNone(observations(branches[0], masked=True))
        for trace in branches.values():
            for value in trace.values():
                value[50:] = -1
            for key, value in observations(trace, masked=False).items():
                np.testing.assert_array_equal(packet[key], value)
                self.assertFalse(np.shares_memory(value, trace[key]))
                self.assertFalse(value.flags.writeable)
        branches[0]["tick"][0] = 0
        with self.assertRaises(ValueError):
            observations(branches[0], masked=False)
        with self.assertRaises(ValueError):
            fork(x, [(6, 50)], [0])

    def test_restore_even_on_failure(self):
        class Broken(Toy):
            def advance(self, cmd, n):
                data = super().advance(cmd, n)
                if self.tick > 50:
                    raise RuntimeError("integration failed")
                return data
        x = Broken()
        with self.assertRaises(RuntimeError):
            fork(x, [(6, 50)], [0])
        self.assertEqual(x.tick, 50)

    def test_recorded_comparisons(self):
        import csv
        from itertools import product
        for controller, table in [("dof", "friction_convergence.csv"),
                                  ("legacy", "crossing/convergence.csv")]:
            with (ROOT / f"results/scenario_{controller}.csv").open() as f:
                rows = list(csv.DictReader(f))
            ids = [(int(r["surface"]), int(r["prefix"]), int(r["command"])) for r in rows]
            self.assertEqual(ids, list(product(range(3), range(3), range(8))))
            with (ROOT / "results" / table).open() as f:
                checks = list(csv.DictReader(f))
            for (i, j, action), r in zip(ids, rows, strict=True):
                terminal, peak = float(r["terminal_mm"]), float(r["peak_mm"])
                self.assertLessEqual(terminal, peak)
                self.assertEqual(int(r["terminal_over_5mm"]), int(terminal > 5))
                self.assertEqual(bool(r["first_over_ms"]), peak > 5)
                if j == 0 and action == 6:
                    self.assertAlmostEqual(terminal, float(checks[i]["terminal_drift_mm"]), places=6)


if __name__ == "__main__":
    unittest.main()
