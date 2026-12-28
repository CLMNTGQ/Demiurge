"""Reproduce the two local refinements and resolve native drift throughout gait."""
import argparse
import csv
import math
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing_check import footfalls, supports, events, fork_test, record, screen, write
from friction_index import DofIndexedDuck
from interval import contact_rates
from motor_sync import WORLDS, first_touch, ROOT
from refresh import FreshDofDuck, STARTS

WINDOWS = {'native': -10, 'contact': 460, 'adjacent': 470}
SLOTS = ('start_L','start_R','plate_L','plate_R')


class Walk:
    def reset(self, **kw):
        self.logging = False
        super().reset(**kw)
        self.approach = self.m.geom('start').id
        self.vel = int(self.m.joint('trunk_base_freejoint').dofadr[0])
        self.rates, self.velocities = [], []
        self.logging = True

    def _contacts(self):
        row = super()._contacts()
        if self.logging and self.window == 'native':
            self.rates.append(contact_rates(self)[0])
        return row

    def _tick(self):
        if not self.logging:
            return super()._tick()
        t = 20*self.tick
        if not (t <= WINDOWS[self.window] < t+20):
            raw = super()._tick()
        else:
            raw = self.refine()
        v = self.d.qvel[self.vel:self.vel+3]
        self.velocities.append(np.r_[v[:2] @ self.basis, v[2]])
        return raw

    def refine(self):
        # The two substeps in a native slot precede any contact on the plate.
        d, m, p = self.d, self.m, self.p
        p.apply_action(p.infer())
        raw = np.empty((4*self.substeps,9))
        for j in range(4):
            p.bam_delay.apply(self.motor)
            self.motor.update()
            ms = 5*self.motor_count
            self.motor_count += 1
            n = 2 if 0 <= ms-WINDOWS[self.window] < 10 else 1
            m.opt.timestep = self.dt/n
            rate = -math.expm1(-self.dt/n/self.tau) if self.tau else 0.
            for k in range(self.substeps):
                align = 1.
                for _ in range(n):
                    old = self.z
                    self._apply()
                    mj.mj_step(m,d)
                    self.r += rate*(.5*(old+self.z)-self.r)
                    contact = self._contacts()
                    assert not contact[0] and self.pad not in d.contact.geom
                    align = min(align, d.xmat[self.root,8])
                raw[j*self.substeps+k] = [*contact, self.z,self.r,align]
                self.physics_count += 1  # native slots for the existing detector
            m.opt.timestep = self.dt
        self._apply()
        mj.mj_forward(m,d)
        assert self.pad not in d.contact.geom
        self.tick += 1
        return raw


class Original(Walk, DofIndexedDuck):
    pass


class Refreshed(Walk, FreshDofDuck):
    pass


def profile(x,trace):
    dt = x.dt
    rates = np.array(x.rates)
    assert rates.shape == (round(2.4/dt),4)
    loads = supports(footfalls(rates[:,:2],dt))
    target = supports(events(trace,dt))
    def mark(hits,i):
        return hits[i][0]*dt*1000 if len(hits)>i else None
    stamps = dict(start_sides=''.join('LR'[h[2]] for h in loads),
                  first_start=mark(loads,0),second_start=mark(loads,1),
                  plate_sides=''.join('LR'[h[2]] for h in target),
                  first_plate=mark(target,0),second_plate=mark(target,1),
                  before_ms=20*first_touch(trace))
    impulses = (rates.reshape(120,-1,4).sum(1)*dt).cumsum(0)
    return trace['xy']*1000, np.array(x.velocities)*1000, impulses, stamps


def compare(key,a,b,curves):
    stamp = {}
    for tag,obj in [('coarse',a),('fine',b)]:
        stamp.update({tag+'_'+k:v for k,v in obj[3].items()})
    xy,vel = [np.linalg.norm(a[k]-b[k],axis=1) for k in (0,1)]
    for i in range(120):
        forces = {tag+'_'+name:obj[2][i,k] for k,name in enumerate(SLOTS)
                  for tag,obj in [('coarse',a),('fine',b)]}
        curves.append(dict(**key,ms=20*(i+1),xy_mm=xy[i],dv_mm_s=vel[i],**forces))
    tick = min(a[3]['before_ms'],b[3]['before_ms'])//20
    assert tick>0 and all(np.all(d[2][tick-1,2:]==0) for d in (a,b))
    times = [d[3]['second_plate'] for d in (a,b)]
    j = math.floor(max(times)/20) if None not in times else None
    return dict(**key,**stamp,pre_ms=tick*20,pre_mm=xy[tick-1],max_pre_mm=xy[:tick].max(),
                second_mm=xy[j] if j is not None else None,endpoint_mm=xy[-1],
                first_over_ms=next((20*(i+1) for i,x in enumerate(xy) if x>5),None))


def run(assets,out,arm,window):
    out.mkdir(exist_ok=True,parents=True)
    cls = {'original':Original,'refresh':Refreshed}[arm]
    rows, gates, curves, times = [], [], [], []
    with (ROOT/'results/refresh_trials.csv').open() as f:
        archive = {(int(r['seed']),r['sampling'],r['condition'],float(r['dt_ms'])):r['sha256']
                   for r in csv.DictReader(f)}
    for seed in STARTS:
        batch, paths = [], {}
        key = dict(seed=seed,sampling=arm,window=window)
        for dt in (.0025,.00125):
            for worlds in (WORLDS[:1],WORLDS[1:]):
                x = cls(assets,dt=dt,rigid=len(worlds)==1)
                x.window = window
                saved = {}
                for name,tau in worlds:
                    x.reset(seed=seed,tau=tau)
                    tr = saved[name] = x.advance(6,120)
                    record(name,x,tr,0.,batch,[])
                    if window=='native':
                        assert batch[-1]['sha256']==archive[seed,arm,name,dt*1000]
                        paths[name,dt]=profile(x,tr)
                    else:
                        batch[-1]['physics_steps'] += 2*x.substeps
                    rows.append(dict(**key,**batch[-1]))
                if len(worlds)==2:
                    n = min(map(first_touch,saved.values()))
                    for field in ('sensors','cmd'):
                        np.testing.assert_array_equal(saved['fast'][field][:n],saved['slow'][field][:n])
                for name,tau in reversed(worlds):
                    x.reset(seed=seed,tau=tau)
                    fork_test(x,saved[name])
        for g in screen(batch):
            name=g['condition']
            coarse,fine = [r['x_mm'] for r in batch if r['condition']==name]
            gates.append(dict(**key,**g,coarse_x_mm=coarse,fine_x_mm=fine))
            if window=='native':
                times.append(compare(dict(seed=seed,sampling=arm,condition=name),
                                     paths[name,.0025],paths[name,.00125],curves))
        print(arm,window,seed,'verified',flush=True)
    write(out/f'{arm}_{window}_screen.csv',gates)
    write(out/f'{arm}_{window}_trials.csv',rows)
    if times:
        write(out/f'{arm}_phases.csv',times)
        write(out/f'{arm}_curves.csv',curves)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assets',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('arm',choices=('original','refresh'))
    parser.add_argument('window',choices=WINDOWS)
    args=parser.parse_args()
    run(args.assets,args.out,args.arm,args.window)
