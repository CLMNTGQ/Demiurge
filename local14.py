"""Fresh one-motor-interval branches on exposed live walks. No changes to the main integrator."""
import argparse
import copy
import math
import csv
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing_check import events, same, trace_digest, write
from friction_index import DofIndexedDuck
from launch_grid import FINE
from refresh import STARTS
from scenario import ROOT

COMMANDS = (2,5,6)
SURFACES = (('fast',.08),('slow',.8))


def loads(x,d):
    # Per foot: sum of contact normal magnitudes and signed total force along launch y.
    force = np.zeros((2,2))
    wrench = np.empty(6)
    for i,c in enumerate(d.contact):
        a,b = c.geom
        foot,base = (a,b) if a in x.feet else (b,a)
        if foot not in x.feet or base not in (x.pad,x.approach):
            continue
        mj.mj_contactForce(x.m,d,i,wrench)
        vector = (wrench[:3]@c.frame.reshape(3,3))*(1 if b==foot else -1)
        force[x.feet.index(foot)] += (wrench[0],vector[:2]@x.basis[:,1])
    return force


def private(x,h,save=False):
    s = copy.copy(x)
    s.d = copy.copy(x.d)
    s.dt=s.m.opt.timestep=h
    s.rate=-math.expm1(-h/s.tau)
    states,rates = [],[]
    for _ in range(round(.005/h)):
        old=s.z
        s._apply()
        if save:
            states.append(copy.copy(s.d))
        mj.mj_step(s.m,s.d)
        s.r+=s.rate*(.5*(s.z+old)-s.r)
        rates.append(loads(s,s.d))
    assert not s.d.warning.number.any() and abs(s.d.time-x.d.time-.005)<1e-9
    return s.d,np.stack(rates),states,s.r


def branch(x):
    try:
        by_step = {h:private(x,h,h==FINE[1]) for h in FINE}
        out = {}
        dense=by_step[FINE[1]][1]
        for tag,h in zip(('coarse','fine'),FINE):
            x.m.opt.timestep=h
            d,free,_,_=by_step[h]
            sampled=[]
            for frame in by_step[FINE[1]][2]:
                test=copy.copy(frame)
                mj.mj_forward(x.m,test)
                sampled.append(loads(x,test))
            sampled=np.stack(sampled)
            if tag=='fine':
                np.testing.assert_allclose(sampled,dense,atol=1e-10,rtol=0)
            out[tag+'_force_gap_N']=np.max(abs(sampled-dense))
            out[tag+'_vy_mm_s']=1000*d.qvel[x.vel:x.vel+2]@x.basis[:,1]
            for name,signal in [('free',free),('fixed',sampled[::round(h/FINE[1])])]:
                impulse=h*signal.sum(0)
                for i,side in enumerate(('left','right')):
                    out[f'{tag}_{name}_{side}_normal_Ns']=impulse[i,0]
                    out[f'{tag}_{name}_{side}_lateral_Ns']=impulse[i,1]
        d,_,_,r=by_step[x.dt]
        return out,(d.qpos.copy(),d.qvel.copy(),r)
    finally:
        x.m.opt.timestep=x.dt


def windows(trace,h,idx):
    wanted={i:['start'] for i in range(4)}
    n=round(.005/h)
    hits=np.flatnonzero(trace['raw'][:,:,0])
    if len(hits):
        wanted.setdefault(int(hits[0])//n,[]).append('touch')
    onset=events(trace,h)
    if onset:
        wanted.setdefault(onset[0][0]//n,[]).append('load')
    if idx is not None:
        for i in range(4*idx,4*idx+4):
            wanted.setdefault(i,[]).append('lateral')
    return wanted


def replay(x,cmd,reference,idx,key):
    needed=windows(reference,x.dt,idx)
    update,inspect=x.motor.update,x._contacts
    rows=[]
    pending=None
    def before():
        nonlocal pending
        update()
        k=x.motor_count
        if k in needed:
            assert pending is None
            result,pending=branch(x)
            rows.append(dict(**key,ms=5*k,events='+'.join(needed[k]),**result))
    def after():
        nonlocal pending
        if pending is not None and x.physics_count%x.substeps==0:
            np.testing.assert_array_equal(x.d.qpos,pending[0])
            np.testing.assert_array_equal(x.d.qvel,pending[1])
            assert x.r==pending[2]
            pending=None
        return inspect()
    x.motor.update,x._contacts=before,after
    try:
        same(x.advance(cmd,120),reference)
    finally:
        x.motor.update,x._contacts=update,inspect
    assert pending is None and len(rows)==len(needed)
    return rows


def configure(x,seed,tau,h):
    x.dt=x.m.opt.timestep=h
    x.substeps=round(.005/h)
    x.reset(seed=seed,tau=tau)


def run(assets,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    with (ROOT/'results/grid/runs.csv').open() as f:
        baseline={(int(r['seed']),r['condition'],float(r['dt_ms'])):r['sha256'] for r in csv.DictReader(f)}
    x=DofIndexedDuck(assets)
    x.vel=int(x.m.joint('trunk_base_freejoint').dofadr[0])
    x.approach=x.m.geom('start').id
    local,paths,paired=[],[],[]
    for seed in STARTS:
        traces={}
        for name,tau in SURFACES:
            for h in FINE:
                configure(x,seed,tau,h)
                start=x.snapshot()
                for cmd in COMMANDS:
                    x.restore(start)
                    tr=traces[name,h,cmd]=x.advance(cmd,120)
                    sha=trace_digest(tr)
                    if cmd==6:
                        assert sha==baseline[seed,name,1000*h]
                    raw=np.flatnonzero(tr['raw'][:,:,0])
                    paths.append(dict(seed=seed,plate=name,dt_ms=h*1000,command=cmd,
                                      touch_ms=raw[0]*h*1000 if len(raw) else None,
                                      x_mm=1000*tr['xy'][-1,0],y_mm=1000*tr['xy'][-1,1],
                                      alignment=tr['upright'].min(),sha256=sha))
        first={}
        for cmd in COMMANDS:
            row=dict(seed=seed,command=cmd)
            for h in FINE:
                a,b=(traces[n,h,cmd] for n,_ in SURFACES)
                hits=np.flatnonzero((a['raw'][:,:,0]+b['raw'][:,:,0]).any(1))
                n=hits[0] if len(hits) else 120
                np.testing.assert_array_equal(a['sensors'][:n],b['sensors'][:n])
            for name,_ in SURFACES:
                a,b=(traces[name,h,cmd] for h in FINE)
                delta=1000*(b['xy']-a['xy'])
                hits=np.flatnonzero(a['raw'][:,:,0].any(1)|b['raw'][:,:,0].any(1))
                n=int(hits[0]) if len(hits) else 120
                assert n>0
                above=np.flatnonzero(abs(delta[:,1])>5)
                idx=int(above[0]) if len(above) else None
                first[name,cmd]=idx
                for field,value in dict(first_above_ms=(idx+1)*20 if idx is not None else None,
                                        pre_ms=n*20,pre_y_mm=delta[n-1,1],end_y_mm=delta[-1,1],
                                        end_xy_mm=np.linalg.norm(delta[-1])).items():
                    row[name+'_'+field]=value
            row['mean_y_mm']=(row['fast_end_y_mm']+row['slow_end_y_mm'])/2
            row['residual_y_mm']=row['fast_end_y_mm']-row['slow_end_y_mm']
            paired.append(row)
        for name,tau in SURFACES[::-1]:
            for h in FINE[::-1]:
                configure(x,seed,tau,h)
                start=x.snapshot()
                for cmd in COMMANDS[::-1]:
                    x.restore(start)
                    key=dict(seed=seed,plate=name,command=cmd,dt_ms=h*1000)
                    local.extend(replay(x,cmd,traces[name,h,cmd],first[name,cmd],key))
                print(seed,name,h,'verified',flush=True)
    out.mkdir(exist_ok=True,parents=True)
    for name,rows in [('paths',paths),('windows',local),('paired',paired)]:
        write(out/(name+'.csv'),rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    run(args.assets,args.out)
