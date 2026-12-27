"""Audit whether a change of integration step changes evaluator labels or contrast signs."""
import argparse
from itertools import product
from pathlib import Path

import numpy as np
import yaml

from compare_runs import read_run
from crossing import CFG
from crossing_check import write
from scenario import ROOT, require

TASK = CFG["study_02"]
NAMES = ("rigid", "fast", "slow")
PLANS = ("direct", "pivot", "wait")


def labels(xy, alignment):
    """Last axis contains the eight possible corrections as Boolean entries."""
    goals = np.array(TASK["terminal_goals_mm"])
    radii = np.array(TASK["terminal_radii_mm"])
    distance = np.linalg.norm(xy[..., None, :] - goals, axis=-1)
    return ((distance[..., None] <= radii) &
            (alignment[..., None, None] >= TASK["minimum_alignment"])).swapaxes(-3, -2).swapaxes(-2, -1)


def pack(path, dt):
    manifest, data = read_run(path)
    config = yaml.safe_load((ROOT / "scenarios/crossing.yaml").read_text())
    require(manifest["scenario"] == dict(config, physics_dt_s=dt),
            "Use the reference corrected crossing scenario")
    xy = np.empty((3, 3, 8, 2))
    alignment = np.empty((3, 3, 8))
    for i, key in enumerate(product(range(3), range(3), range(8))):
        xy[key] = data[key][-1, :2]
        with np.load(path / f"trace-{i:04d}.npz", allow_pickle=False) as history:
            up = history["upright"]
            require(up.shape == (120,), "Invalid alignment")
            alignment[key] = up.min()
    return manifest["versions"], xy, labels(xy, alignment)


def mask(flags):
    return sum(1 << k for k, v in enumerate(flags) if v)


def disjoint(first, second):
    return int(bool(first and second and not first & second))


def run(coarse, fine, out):
    left, a, u = pack(coarse, .0025)
    right, b, v = pack(fine, .00125)
    require(left == right, "Mismatched versions")
    drift = np.linalg.norm(a-b, axis=-1)
    rows, values, effects = [], [], []
    for p, g, r in np.ndindex(3, 5, 4):
        ctx = dict(prefix=PLANS[p], goal=g, radius_mm=TASK["terminal_radii_mm"][r])
        x, y = [[mask(t[f, p, g, r]) for f in range(3)] for t in (u, v)]
        for f, name in enumerate(NAMES):
            changed = x[f] ^ y[f]
            small = mask(drift[f, p] <= 5)
            rows.append(dict(**ctx, surface=name, coarse_mask=x[f], fine_mask=y[f],
                             changed=changed.bit_count(), within_5_mask=small,
                             changed_within_5=(changed & small).bit_count()))
        values.append(dict(**ctx, coarse_disjoint=disjoint(*x[1:]), fine_disjoint=disjoint(*y[1:]),
                           both_sets_stable=int(x[1:] == y[1:])))
    for p, k in np.ndindex(3, 8):
        d, e = (t[1, p, k, 0] - t[2, p, k, 0] for t in (a, b))
        effects.append(dict(prefix=PLANS[p], suffix=k, coarse_mm=d, fine_mm=e,
                            sensitivity_mm=abs(d-e), same_sign=int(d*e>0),
                            above_sensitivity=int(d*e>0 and min(abs(d), abs(e)) > abs(d-e))))
    out.mkdir(exist_ok=True, parents=True)
    for name, table in [("labels", rows), ("pairs", values), ("effects", effects)]:
        write(out / ("stability_" + name + ".csv"), table)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("coarse", type=Path)
    cli.add_argument("fine", type=Path)
    cli.add_argument("--out", type=Path, required=True)
    opt = cli.parse_args()
    run(opt.coarse, opt.fine, opt.out)
