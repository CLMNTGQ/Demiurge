"""Inspect a matched pair of local diagnostic packs. No study data are exported."""
import argparse
import json
from itertools import product
from pathlib import Path

import numpy as np

from crossing import COMMANDS
from crossing_assets import SOURCES, digest
from crossing_check import trace_digest, write
from scenario import ROOT, SOURCES_USED, TOTAL, require, validate


def read_run(folder):
    meta = json.loads((folder / "manifest.json").read_text())
    require(meta["schema"] == "demiurge/branches-1" and meta["downstream"] == "hold"
            and meta["split"] == "diagnostic-only", "Unknown pack status")
    require(meta["sources"] == {s: digest(ROOT / s) for s in SOURCES_USED}
            and meta["assets"] == {s: v[1] for s, v in SOURCES.items()}, "Different simulator build")
    require(meta["trials_sha256"] == digest(folder / "trials.csv"), "Summary mismatch")
    cfg = validate(meta["scenario"])
    dt = cfg["physics_dt_s"]
    ids = list(product(*(range(len(cfg[k])) for k in ("surfaces", "prefixes", "suffixes"))))
    require(len(meta["traces"]) == len(ids), "Incomplete branches")
    data = {}
    for idx, key in enumerate(ids):
        name = f"trace-{idx:04d}.npz"
        it = meta["traces"][name]
        require(key == (it["surface"], it["prefix"], it["suffix"]), "Branch mismatch")
        path = folder / name
        require(it["file_sha256"] == digest(path), "Damaged file " + name)
        with np.load(path, allow_pickle=False) as archive:
            tr = dict(archive)
        require(it["trace_sha256"] == trace_digest(tr) and
                np.array_equal(tr["tick"], np.arange(1, TOTAL + 1)) and
                tr["xy"].shape == (TOTAL, 2) and tr["raw"].shape == (TOTAL, round(.02/dt), 9)
                and all(np.isfinite(a).all() for a in tr.values()), "Invalid trace " + name)
        # XY (mm), impulse per foot (N s) during each tick, plate compression (mm).
        data[key] = np.column_stack((tr["xy"] * 1000, tr["raw"][:, :, 2:4].sum(1) * dt,
                                     tr["raw"][:, -1, 6] * 1000))
    return meta, data


def compare(coarse, fine):
    a, left = read_run(coarse)
    b, right = read_run(fine)
    cfg = a["scenario"]
    require(cfg["physics_dt_s"] == .0025 and
            dict(cfg, physics_dt_s=.00125) == b["scenario"] and a["versions"] == b["versions"],
            "Expected the same scenario and versions at 2.5 ms then 1.25 ms")
    rows, curves = [], []
    for (i, j, k), xy in left.items():
        other = right[i, j, k]
        diff = np.linalg.norm(xy[:, :2] - other[:, :2], axis=1)
        over = np.flatnonzero(diff > 5)
        rows.append(dict(surface=i, prefix=j, command=cfg["suffixes"][k],
                         terminal_mm=diff[-1], peak_mm=diff.max(),
                         first_over_ms=20 * (1 + int(over[0])) if len(over) else "",
                         terminal_over_5mm=int(diff[-1] > 5)))
        curves.append(np.column_stack((xy, other, diff)).round(6).tolist())
    return rows, dict(mapping=cfg["friction_index"], twists=COMMANDS.tolist(),
                      surfaces=cfg["surfaces"], prefixes=cfg["prefixes"],
                      suffixes=cfg["suffixes"], payload=cfg["payload_kg"], curves=curves)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("coarse", type=Path)
    parser.add_argument("fine", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    opt = parser.parse_args()
    rows, data = compare(opt.coarse, opt.fine)
    opt.out.mkdir(exist_ok=False, parents=True)
    write(opt.out / "drift.csv", rows)
    html = (ROOT / "replay_template.html").read_text()
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False)
    (opt.out / "Demiurge-replay.html").write_text(html.replace("__TRACE_DATA__", payload))
    print(len(rows), "paired traces,", sum(r["terminal_over_5mm"] for r in rows),
          "over the terminal limit. Engineering diagnostics only.")


if __name__ == "__main__":
    main()
