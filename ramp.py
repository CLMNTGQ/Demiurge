"""Smooth trunk loading on the two deterministic guided fixtures."""
import argparse
import hashlib
import math
from itertools import product
from pathlib import Path

import mujoco as mj
import numpy as np

from ladder import CFG, GAP, P, S, STEPS_MS, TAU, scene, write

TIMES = (600,2400,8000)
CASES = tuple(product((1,2),(0,35,95),('memory','elastic','relaxed'),('on','off'),STEPS_MS))


def static_mm(force, law, gap):
    k = P['k_relaxed_N_m'] + (P['k_maxwell_N_m'] if law=='elastic' else 0)
    if gap=='on' and force>k*GAP:
        return 1000*(GAP+(force-k*GAP)/(k+P['k_extra_N_m']))
    return 1000*force/k


def run_case(case):
    level, payload, law, gap, ms = case
    dt = ms/1000
    m = scene(level,payload,'elastic' if law=='elastic' else 'memory',ms)
    m.opt.gravity[:]=0
    d = mj.MjData(m)
    d.qpos[1]=.005
    if level==2:
        d.qpos[2:]=(.32,-.64)
    mj.mj_forward(m,d)
    assert abs(d.geom('foot').xpos[2]-.012)<1e-12
    force = (CFG['robot']['mass_without_payload']+payload/1000)*S['gravity_m_s2']
    rate = -math.expm1(-dt/TAU) if law=='memory' else 0.
    n = round(TIMES[-1]/ms)
    length = round(TIMES[0]/ms)
    drive = .5*force*(1-np.cos(math.pi*(np.arange(length)+.5)/length))
    r = 0.
    path = np.zeros((n+1,m.nq*2+1))
    path[0,:m.nq] = d.qpos
    for i in range(n):
        old = d.qpos[0]
        memory = P['k_maxwell_N_m']*(old-r) if law=='memory' else 0.
        extra = P['k_extra_N_m']*max(old-GAP,0.) if gap=='on' else 0.
        d.qfrc_applied[0] = -memory-extra
        d.qfrc_applied[1] = drive[i] if i<length else force
        mj.mj_step(m,d)
        r += rate*(.5*(old+d.qpos[0])-r)
        path[i+1,:m.nq]=d.qpos
        path[i+1,m.nq:-1]=d.qvel
        path[i+1,-1]=r
    assert np.isfinite(path).all() and not d.warning.number.any() and abs(d.time-8)<1e-8
    z = path[:,0]
    above = np.flatnonzero(z>GAP)
    row = dict(level=level,payload_g=payload,material=law,gap=gap,dt_ms=ms,load_N=force,
               static_mm=static_mm(force,law,gap),peak_mm=1000*z.max(),
               within_stroke=int(z.min()>=P['stroke_m'][0] and z.max()<=P['stroke_m'][1]),
               first_above_ms=ms*above[0] if len(above) else None,
               ever_engaged=int(gap=='on' and bool(len(above))))
    for t in TIMES:
        v=z[round(t/ms)]
        row[f'z{t}_mm']=1000*v
        row[f'engaged{t}']=int(gap=='on' and v>GAP)
    row['sha256']=hashlib.sha256(path.astype('<f8').tobytes()).hexdigest()
    return row


def run(out):
    if not __debug__ or mj.__version__!=S['mujoco']:
        raise RuntimeError('Use the pinned environment with assertions')
    rows={c:run_case(c) for c in CASES}
    for c in reversed(CASES):
        assert rows[c]==run_case(c)
    effects=[]
    for l,p,law in product((1,2),(0,35,95),('memory','elastic','relaxed')):
        on,off = [[rows[l,p,law,g,h] for h in STEPS_MS] for g in ('on','off')]
        for a,b in zip(on,off,strict=True):
            if a['first_above_ms'] is None:
                assert a['sha256']==b['sha256']
        for t in TIMES:
            v = np.array([b[f'z{t}_mm']-a[f'z{t}_mm'] for a,b in zip(on,off,strict=True)])
            active = [a[f'engaged{t}'] for a in on]
            ok = (all(a['within_stroke'] for a in on+off) and len(set(active))==1
                  and (np.all(v>0) or np.all(v<0)) and np.min(abs(v))>max(.5,np.ptp(v)))
            effects.append(dict(level=l,payload_g=p,material=law,ms=t,active_steps=sum(active),
                                coarse_mm=v[0],fine_mm=v[1],finer_mm=v[2],resolved=int(ok)))
    out.mkdir(exist_ok=True,parents=True)
    write(out/'runs.csv',list(rows.values()))
    write(out/'effects.csv',effects)
    print(len(rows),'ramp trials and reversed replay verified')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    run(cli.parse_args().out)
