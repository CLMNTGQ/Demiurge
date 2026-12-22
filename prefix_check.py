"""Check the first second of the proposed commands. No suffix or policy scoring."""

import argparse
import csv
from pathlib import Path

import numpy as np

from crossing import CFG, Duck
from crossing_check import events, join, same


def first(x):
    return int(np.argmax(x)) + 1 if np.any(x) else None


def audit(assets):
    spec = CFG["study_02"]
    for dt in (0.0025, 0.00125):
        duck = Duck(assets, dt)
        paired = {}
        for label, tau in [("fast", 0.08), ("slow", 0.8)]:
            duck.reset(tau=tau)
            start = duck.snapshot()
            shared = duck.advance(6, 30)
            fork = duck.snapshot()
            runs = {}
            for name in ("direct", "probe", "wait"):
                duck.restore(fork)
                command = spec[name][-1][0]
                data = join(shared, duck.advance(command, 20))
                duck.restore(start)
                plan = spec[name]
                ref = duck.advance(*plan[0])
                for cmd, n in plan[1:]:
                    ref = join(ref, duck.advance(cmd, n))
                same(data, ref)
                assert data["sensors"].shape == (50, 20)
                np.testing.assert_array_equal(data["tick"], np.arange(1, 51))
                runs[name] = data
            paired[label] = runs
        for name in ("direct", "probe", "wait"):
            a, b = [runs[name] for runs in paired.values()]
            np.testing.assert_array_equal(a["cmd"], b["cmd"])
            changed = first(np.any(a["sensors"] != b["sensors"], axis=1))
            hits = [first(v["raw"][:, :, 0].any(1)) for v in (a, b)]
            if changed is not None:
                assert changed >= min([t for t in hits if t is not None], default=51)
            counts = [len(events(v, dt)) for v in (a, b)]
            yield dict(dt_ms=dt*1000, prefix=name, fast_contact_tick=hits[0],
                       slow_contact_tick=hits[1], fast_loaded_events=counts[0],
                       slow_loaded_events=counts[1], first_sensor_difference_tick=changed,
                       changed_samples=int((a["sensors"] != b["sensors"]).any(1).sum()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rows = list(audit(args.assets))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
