"""Engineering diagnostics for matched loading histories on one material."""
import argparse
import math
from pathlib import Path

import numpy as np

from crossing import B, P
from crossing_check import record, same, write
from friction_index import DofIndexedDuck
from motor_sync import first_touch
from refresh import STARTS

CASES = {"rest100": (.8, .1), "rest1000": (.8, 1.), "rest8000": (.8, 8.),
         "unprepared": (.8, None), "no_memory100": (None, .1), "no_memory1000": (None, 1.)}


def summary(seed, table):
    x, y = [[table[dt, name] for name in ("rest100", "rest1000")] for dt in (2.5, 1.25)]
    pair = x + y
    valid = all(v["second_support"] and v["alignment"] >= .5 for v in pair)
    same_order = valid and len({v["first_two"] for v in pair}) == 1
    d = [a["second_peak_mm"] - b["second_peak_mm"] if a["second_support"] and
         b["second_support"] else None for a, b in (x, y)]
    sensitivity = abs(d[0]-d[1]) if None not in d else None
    candidate = same_order and d[0]*d[1] > 0 and min(map(abs, d)) > max(.5, sensitivity)
    timing = max(abs(a[t]-b[t]) for a, b in zip(x, y, strict=True)
                 for t in ("first_ms", "second_ms")) if valid else None
    xy = max(math.hypot(a["x_mm"]-b["x_mm"], a["y_mm"]-b["y_mm"])
             for a, b in zip(x, y, strict=True))
    peak = max(abs(a["peak_z_mm"] - b["peak_z_mm"]) for a, b in zip(x, y, strict=True))
    return dict(seed=seed, matched_order=int(same_order), coarse_mm=d[0], fine_mm=d[1],
                sensitivity_mm=sensitivity, candidate=int(candidate), worst_onset_ms=timing,
                worst_endpoint_mm=xy, worst_peak_shift_mm=peak,
                both_converged=int(same_order and timing <= 20 and xy <= 5 and peak <= .5))


def run(assets, out):
    rows, checks, pairs = [], [], []
    for seed in STARTS:
        table = {}
        for dt in (.0025, .00125):
            robot = DofIndexedDuck(assets, dt=dt)
            traces = {}
            launch = None
            for name, (tau, rest) in CASES.items():
                robot.reset(seed=seed, tau=tau, rest=rest)
                state = np.r_[robot.d.qpos, robot.d.qvel, robot.observe()]
                if launch is None:
                    launch = state
                np.testing.assert_array_equal(state, launch)
                r0 = robot.r
                prep = B["twin_preparation"]
                expected = 0 if rest is None or tau is None else (
                    prep["indentation_m"]*(1-math.exp(-prep["duration_s"]/tau))*math.exp(-rest/tau))
                assert abs(r0-expected) < 1e-14
                t = traces[name] = robot.advance(6, 120)
                outrow = []
                record(name, robot, t, r0, outrow, [])
                row = dict(seed=seed, initial_memory_force_N=P["k_maxwell_N_m"]*r0, **outrow[0])
                rows.append(row)
                table[dt*1000, name] = row
            same(traces["no_memory100"], traces["no_memory1000"])
            a, b = [traces[n] for n in ("rest100", "rest1000")]
            n = min(first_touch(a), first_touch(b))
            assert n > 0
            delta = np.abs(a["sensors"][:n] - b["sensors"][:n])
            checks.append(dict(seed=seed, dt_ms=1000*dt, equal_launch=1, memoryless_equal=1,
                               complete_precontact_ticks=n, changed_readings=np.count_nonzero(delta),
                               max_abs_sensor_delta=delta.max()))
            for name in reversed(CASES):
                tau, rest = CASES[name]
                robot.reset(seed=seed, tau=tau, rest=rest)
                same(traces[name], robot.advance(6, 120))
            print(seed, dt*1000, "ms exact", flush=True)
        pairs.append(summary(seed, table))
    out.mkdir(exist_ok=True, parents=True)
    for name, results in [("trials", rows), ("checks", checks), ("pairs", pairs)]:
        write(out / ("history_" + name + ".csv"), results)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    opt = cli.parse_args()
    run(opt.assets, opt.out)
