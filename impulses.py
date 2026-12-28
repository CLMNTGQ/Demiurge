"""Contact impulses in world coordinates with a normal-only counterfactual."""
import argparse
import copy
import csv
from pathlib import Path

import numpy as np

from crossing_check import same, trace_digest, write
from fork_drift import ROOT, STEPS
from friction_index import DofIndexedDuck
import mujoco as mj
from interval import sample,integrate
from fork_drift import change_resolution
from interval_refinement import contrast, private_model
from refresh import FreshDofDuck, STARTS

WINDOW = (460, 465)



MODES = ('native','normal','no_right')


def trial(robot, dt, mode):
    sim = private_model(robot, 'native' if mode=='normal' else mode)
    sim.d = copy.copy(robot.d)
    change_resolution(sim,dt)
    m,d=sim.m,sim.d
    right=sim.feet[1]
    if mode=='normal':
        for param in (m.geom_solimp,m.geom_solref,m.geom_solmix):
            np.testing.assert_array_equal(param[right],param[sim.approach])
        m.geom_priority[right] = m.geom_priority[sim.approach]+1
        m.geom_condim[right] = 1
    samples=[]
    impulse=np.zeros((2,2,3))
    for _ in range(sim.substeps):
        old=sim.z
        sim._apply()
        mj.mj_step(m,d)
        sim.r+=sim.rate*(0.5*(sim.z+old)-sim.r)
        samples.append(sample(sim))
        assert sim.pad not in d.contact.geom
        np.testing.assert_array_equal(samples[-1][1],d.ctrl[sim.motor.act_indexes])
        for i,c in enumerate(d.contact):
            if sim.approach not in c.geom or not any(f in c.geom for f in sim.feet):
                continue
            foot=next(f for f in sim.feet if f in c.geom)
            if foot==right:
                assert mode=='native' or (mode=='normal' and c.dim==1)
            force=np.empty(6)
            mj.mj_contactForce(m,d,i,force)
            sign=1 if c.geom[1]==foot else -1
            vec=c.frame.reshape(3,3)*force[:3,None]*sign
            impulse[sim.feet.index(foot)]+=dt*np.stack([vec[0],vec[1:].sum(0)])
    assert abs(d.time-robot.d.time-.005)<1e-9 and not d.warning.number.any()
    if mode!='native':
        assert not impulse[1,1].any()
    return dict(**integrate(sim,samples),qpos=d.qpos.copy(),qvel=d.qvel.copy(),vectors=impulse)


def sample_window(robot,now):
    saved={}
    for reverse in (False,True):
        for mode in MODES[::-1] if reverse else MODES:
            for dt in STEPS[::-1] if reverse else STEPS:
                result=trial(robot,dt,mode)
                if reverse:
                    same(saved[mode,dt],result)
                else:
                    saved[mode,dt]=result
    values={}
    for mode in MODES:
        values[mode+'_mm_s']=contrast(*(saved[mode,dt] for dt in STEPS))['dv_mm_s']
        for dt in STEPS:
            z=saved[mode,dt]
            row=dict(**robot.context,start_ms=now,mode=mode,replay_ms=dt*1000)
            for i,f in enumerate(('left','right')):
                row[f+'_Ns']=z['impulse'][i]
                row[f+'_slip_mm']=z['slip'][i]*1000
                for j,name in enumerate(('normal','tangent')):
                    for k,axis in enumerate('xyz'):
                        row[f+'_'+name+'_'+axis+'_Ns']=z['vectors'][i,j,k]
            for k,axis in enumerate('xyz'):
                row['v'+axis+'_mm_s']=1000*z['velocity'][k]
            robot.log.append(row)
    return dict(start_ms=now,**values),saved['native',robot.dt]


class Observer:
    recording = False

    def _dof_update(self):
        super()._dof_update()
        now = self.motor_count * 5
        if self.recording and now in WINDOW:
            row, self.expected = sample_window(self, now)
            self.rows.append(dict(**self.context, **row))

    def _contacts(self):
        data = super()._contacts()
        if self.recording and (self.motor_count-1)*5 in WINDOW:
            if abs(self.d.time-self.t0-self.motor_count*.005) < 1e-9:
                for key in ("qpos", "qvel"):
                    np.testing.assert_array_equal(getattr(self.d, key), self.expected[key])
                self.matches += 1
        return data


class Original(Observer, DofIndexedDuck):
    pass


class Refreshed(Observer, FreshDofDuck):
    pass


def run(assets, out):
    with (ROOT / 'results/refresh_trials.csv').open() as f:
        hashes = {(int(r["seed"]), r["sampling"], r["condition"], float(r["dt_ms"])): r["sha256"]
                  for r in csv.DictReader(f)}
    rows,log = [],[]
    for arm, cls in [("original", Original), ("refresh", Refreshed)]:
        for target in ("rigid", "slow"):
            for dt in STEPS:
                robot = cls(assets, dt=dt, rigid=target == "rigid")
                robot.log = log
                robot.approach = robot.m.geom("start").id
                robot.vel = int(robot.m.joint("trunk_base_freejoint").dofadr[0])
                for seed in STARTS:
                    robot.reset(seed=seed, tau=.8)
                    robot.context = dict(seed=seed, sampling=arm, target=target, native_ms=dt*1000)
                    robot.rows, robot.matches, robot.recording = rows, 0, True
                    trace = robot.advance(6, 120)
                    robot.recording = False
                    assert trace_digest(trace) == hashes[seed, arm, target, dt*1000]
                    assert robot.matches == 2
                    assert not trace["raw"].reshape(-1, 9)[:round(.47/dt), 0].any()
                print(arm, target, dt*1000, "ms verified", flush=True)
    assert len(rows) == 48
    out.mkdir(exist_ok=True, parents=True)
    write(out / "impulse_gaps.csv", rows)
    assert len(log)==288
    write(out / "impulses.csv",log)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--assets", required=True, type=Path)
    cli.add_argument("--out", required=True, type=Path)
    args = cli.parse_args()
    run(args.assets, args.out)
