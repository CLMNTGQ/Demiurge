"""Two launch resolutions crossed with two walking resolutions on the corrected controller."""
import argparse
import csv
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing_check import events, same, trace_digest, write
from friction_index import DofIndexedDuck
from fork_drift import FLOORS, STEPS, ROOT, change_resolution


class SeamDuck(DofIndexedDuck):
    samples = None

    def _contacts(self):
        row = super()._contacts()
        if self.samples is None or self.tick >= 35:
            return row
        m, d = self.m, self.d
        sole = self.feet[1]
        bounds = d.geom_xpos[sole, 0] + self.verts @ d.geom_xmat[sole, :3]
        approach = 0.
        non_top = False
        positions = []
        force = np.zeros(6)
        for i, c in enumerate(d.contact):
            if sole not in c.geom or not (self.pad in c.geom or self.approach in c.geom):
                continue
            if abs(c.frame[2]) < .9:
                non_top |= self.pad in c.geom
                continue
            mj.mj_contactForce(m, d, i, force)
            if self.approach in c.geom:
                approach += force[0]
            elif force[0] > 0:
                positions.append(c.pos[0] * 1000)
        self.samples.append((bounds.min()*1000, bounds.max()*1000, approach,
                             row[3], non_top, min(positions, default=np.nan)))
        return row

    def walk(self, launch, native, step):
        change_resolution(self, native)
        self.restore(launch)
        assert not self.tick and not self.motor_count and not self.physics_count
        change_resolution(self, step)
        self.approach = self.m.geom("start").id
        mesh = self.m.geom_dataid[self.feet[1]]
        first, count = self.m.mesh_vertadr[mesh], self.m.mesh_vertnum[mesh]
        self.verts = self.m.mesh_vert[first:first+count]
        self.samples = []
        trace = self.advance(6, 120)
        detail = np.array(self.samples)
        self.samples = None
        assert detail.shape == (round(.7/step), 6)
        np.testing.assert_array_equal(detail[:, 3], trace["raw"][:35, :, 3].ravel())
        return trace, detail


def report(floor, native, step, trace, detail):
    dt = step*1000
    xmin, xmax, approach, target, side, contact_x = detail.T
    shared = (approach > 0) & (target > 0)
    span = (xmin <= 0) & (xmax >= 0)
    loaded = [(i, j) for i, j, s in events(trace, step) if s == 1 and i < len(target)]
    i, j = loaded[0] if loaded else (0, 0)
    return dict(floor=floor, origin_ms=native*1000, walk_ms=dt,
                early_right=int(bool(loaded)), onset_ms=i*dt if loaded else None,
                end_ms=j*dt if loaded else None, right_peak_N=max(target),
                right_impulse_Ns=target.sum()*step, right_non_top_ms=side.sum()*dt,
                top_load_ms=(target > 0).sum()*dt, both_tops_ms=shared.sum()*dt,
                straddling_load_ms=(span & (target > 0)).sum()*dt,
                leading_x_600ms_mm=xmax[round(.6/step)],
                trailing_at_onset_mm=xmin[i] if loaded else None,
                leading_at_onset_mm=xmax[i] if loaded else None,
                closest_top_x_mm=np.nanmin(contact_x) if (target > 0).any() else None,
                approach_at_onset_N=approach[i] if loaded else None,
                target_at_onset_N=target[i] if loaded else None,
                x_mm=trace["xy"][-1, 0]*1000, y_mm=trace["xy"][-1, 1]*1000,
                sha256=trace_digest(trace))


def main(assets, out):
    with (ROOT / "results/friction_trials.csv").open() as f:
        archive = {(r["condition"], float(r["dt_ms"])): r["sha256"]
                   for r in csv.DictReader(f)}
    with (ROOT / "results/friction_footfalls.csv").open() as f:
        native_onsets = {(r["condition"], float(r["dt_ms"])): float(r["onset_ms"])
                         for r in csv.DictReader(f)
                         if r["foot"] == "R" and float(r["onset_ms"]) < 700}
    rows = []
    for floor, tau in FLOORS:
        for native in STEPS:
            robot = SeamDuck(assets, native, rigid=floor == "rigid")
            robot.reset(tau=tau)
            launch = robot.snapshot()
            saved = {}
            for step in STEPS + STEPS[::-1]:
                trace, detail = robot.walk(launch, native, step)
                if step == native:
                    assert trace_digest(trace) == archive[floor, native*1000]
                if step in saved:
                    same(trace, saved[step][0])
                    np.testing.assert_array_equal(detail, saved[step][1])
                else:
                    saved[step] = trace, detail
                    row = report(floor, native, step, trace, detail)
                    if step == native:
                        assert row["onset_ms"] == native_onsets.get((floor, native*1000))
                    rows.append(row)
            print(floor, native*1000, "ms origin verified", flush=True)
    assert len(rows) == 12
    out.mkdir(exist_ok=True, parents=True)
    write(out / "seam.csv", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    main(args.assets, args.out)
