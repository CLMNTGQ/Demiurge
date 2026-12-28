"""Asset-free contact fixtures. No policy, training inputs or controller calibration."""
import argparse
import csv
import hashlib
import json
import math
from itertools import product
from pathlib import Path

import mujoco as mj
import numpy as np

from bench import B, CFG, HERE, P, S

STEPS_MS = (2.5, 1.25, .625)
RESTS_MS = (100, 1000)
TAU = B["twin_preparation"]["tau_s"]
GAP = P["gap_m"][1]
CASES = tuple(product((1, 2), (0, 35, 95), (0, 4), ('memory', 'elastic'),
                      ('on', 'off'), RESTS_MS, STEPS_MS))
FIELDS = ('level', 'payload_g', 'pulse_N', 'material', 'gap', 'rest_ms', 'dt_ms')


def names(case):
    return dict(zip(FIELDS, case, strict=True))


def extension(rest_ms):
    prep = B['twin_preparation']
    return -prep['indentation_m'] * math.expm1(-prep['duration_s']/TAU) * math.exp(-rest_ms/1000/TAU)


def scene(level, payload_g, material, dt_ms):
    if level not in (1, 2) or material not in ('memory', 'elastic') or dt_ms not in STEPS_MS:
        raise ValueError('Unregistered fixture')
    mass = CFG['robot']['mass_without_payload'] + payload_g/1000
    k = P['k_relaxed_N_m'] + (P['k_maxwell_N_m'] if material == 'elastic' else 0)
    # Both feet start 5 mm above the plate. The trunk coordinate points down.
    height = .017 + (0 if level == 1 else .16*math.cos(.32))
    foot = '<geom name="foot" type="sphere" size=".012" mass=".020"/>'
    if level == 2:
        foot = f"""
        <body name="thigh">
          <joint name="hip" type="hinge" axis="0 1 0" springref=".32" stiffness="4" damping=".16"/>
          <geom type="capsule" fromto="0 0 0 0 0 -.08" size=".009" mass=".060" class="link"/>
          <body name="shin" pos="0 0 -.08">
            <joint name="knee" type="hinge" axis="0 1 0" springref="-.64" stiffness="4" damping=".16"/>
            <geom type="capsule" fromto="0 0 0 0 0 -.08" size=".008" mass=".050" class="link"/>
            <body name="sole" pos="0 0 -.08">{foot}</body>
          </body>
        </body>"""
    values = lambda seq: ' '.join(map(str,seq))
    half = [x/2 for x in P['size_m']]
    contact = S['contact_fixed']
    xml = f"""<mujoco model="guided_contact_{level}">
    <compiler angle="radian"/>
    <option timestep="{dt_ms/1000}" gravity="0 0 -{S['gravity_m_s2']}" integrator="implicitfast"/>
    <default><default class="link"><geom contype="0" conaffinity="0"/></default></default>
    <worldbody>
      <body name="plate" pos="0 0 -{half[2]}" gravcomp="1">
        <joint type="slide" name="compression" axis="0 0 -1" stiffness="{k}" damping="{P['damping_Ns_m']}"
               limited="true" range="{values(P['stroke_m'])}" solreflimit="{values(P['limit_solref'])}"/>
        <geom name="surface" type="box" size="{values(half)}" mass="{P['mass']}"
              solref="{values(contact['solref'])}" friction="{values(contact['friction'])}"
              priority="{contact['priority']}"/>
      </body>
      <body name="trunk" pos="0 0 {height}">
        <joint name="travel" type="slide" axis="0 0 -1"/>
        <geom type="sphere" size=".015" mass="{mass-(.020 if level==1 else .130)}" class="link"/>
        {foot}
      </body>
    </worldbody></mujoco>"""
    m = mj.MjModel.from_xml_string(xml)
    assert abs(m.body_subtreemass[m.body('trunk').id]-mass)<1e-12
    assert m.joint('compression').qposadr[0]==0 and m.joint('travel').qposadr[0]==1
    return m


def simulate(case):
    level, payload, pulse, law, gap, rest, step = case
    dt = step/1000
    m = scene(level, payload, law, step)
    d = mj.MjData(m)
    if level==2:
        d.qpos[2:] = (.32,-.64)
    mj.mj_forward(m,d)
    assert not d.ncon and abs(d.geom('foot').xpos[2]-.017)<1e-12
    start = np.r_[d.qpos,d.qvel]
    r = extension(rest) if law=='memory' else 0.
    rate = -math.expm1(-dt/TAU) if law=='memory' else 0.
    n = round(.6/dt)
    signal = np.zeros((n+1, 4))  # body travel, speed, compression, internal deformation
    signal[0,3] = r
    normal = np.zeros(n)
    wrench = np.empty(6)
    first = n
    for i in range(n):
        old = d.qpos[0]
        memory = P['k_maxwell_N_m']*(old-r) if law=='memory' else 0.
        extra = P['k_extra_N_m']*max(old-GAP,0.) if gap=='on' else 0.
        d.qfrc_applied[0] = -memory-extra
        d.qfrc_applied[1] = pulse if i<round(.12/dt) else 0.
        mj.mj_step(m,d)
        if d.ncon:
            assert d.ncon==1 and set(d.contact[0].geom)=={m.geom('foot').id,m.geom('surface').id}
            first = min(first,i)
            mj.mj_contactForce(m,d,0,wrench)
            normal[i] = wrench[0]
        r += rate*(.5*(old+d.qpos[0])-r)
        signal[i+1] = d.qpos[1],d.qvel[1],d.qpos[0],r
    assert not d.warning.number.any() and np.isfinite(signal).all() and abs(d.time-.6)<1e-9
    return start, signal, normal, first


def signature(result):
    h = hashlib.sha256()
    for a in result:
        h.update(np.asarray(a, dtype='<f8').tobytes())
    return h.hexdigest()


def summarize(case, result):
    _,sig,force,first = result
    dt_ms = case[-1]
    n = round(10/dt_ms)
    sustained = np.flatnonzero(np.convolve((force>=1).astype(int),np.ones(n),mode='valid')>=n)
    z = sig[:,2]
    active = np.flatnonzero(z[:-1]>GAP) if case[4]=='on' else []
    return dict(**names(case), initial_r_mm=1000*sig[0,3], first_contact_ms=first*dt_ms if first<len(force) else None,
                load_ms=sustained[0]*dt_ms if len(sustained) else None,
                impulse_Ns=force.sum()*dt_ms/1000, peak_mm=1000*z.max(), end_mm=1000*z[-1],
                engagement_ms=len(active)*dt_ms, first_engagement_ms=active[0]*dt_ms if len(active) else None,
                within_stroke=int(z.min()>=P['stroke_m'][0] and z.max()<=P['stroke_m'][1]),
                sha256=signature(result))


def pair(summary, kind, a, b):
    left,right = [[summary[(*key,h)] for h in STEPS_MS] for key in (a,b)]
    field = 'end_mm' if kind=='history' else 'peak_mm'
    delta = np.array([x[field]-y[field] for x,y in zip(left,right,strict=True)])
    ok = all(r['load_ms'] is not None and r['within_stroke'] for r in left+right)
    resolved = ok and (np.all(delta>0) or np.all(delta<0)) and np.min(abs(delta))>max(.5,np.ptp(delta))
    return dict(test=kind,level=a[0],payload_g=a[1],pulse_N=a[2],material=a[3],
                gap=a[4] if kind=='history' else 'off-minus-on',
                rest_ms=a[5] if kind=='threshold' else '100-minus-1000',
                coarse_mm=delta[0],fine_mm=delta[1],finer_mm=delta[2],
                range_mm=np.ptp(delta),resolved=int(resolved))


def write(path,rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:f'{v:.12g}' if isinstance(v,(float,np.floating)) else v for k,v in row.items()})


def run(out):
    if not __debug__ or mj.__version__!=S['mujoco']:
        raise RuntimeError('Use the pinned environment with assertions')
    out.mkdir(exist_ok=True,parents=True)
    records={case:simulate(case) for case in CASES}
    for case in reversed(CASES):
        assert signature(simulate(case))==signature(records[case])
    summary={k:summarize(k,v) for k,v in records.items()}
    samples,checks=[],[]
    for k,(start,sig,_,first) in records.items():
        for i in range(0,len(sig),round(20/k[-1])):
            y,v,z,_=sig[i]*1000
            samples.append(dict(**names(k),ms=int(i*k[-1]),travel_mm=y,speed_mm_s=v,compression_mm=z))
        if k[5]==100:
            other=(*k[:5],1000,k[6])
            q,t,_,j=records[other]
            np.testing.assert_array_equal(q,start)
            np.testing.assert_array_equal(t[:min(j,first)+1,:2],sig[:min(j,first)+1,:2])
            if k[3]=='elastic':
                assert summary[k]['sha256']==summary[other]['sha256']
            if k[6]==STEPS_MS[0]:
                checks.append(pair(summary,'history',k[:-1],other[:-1]))
        if k[4]=='on':
            other=(*k[:4],'off',*k[5:])
            if not summary[k]['engagement_ms']:
                assert summary[k]['sha256']==summary[other]['sha256']
            if k[6]==STEPS_MS[0]:
                checks.append(pair(summary,'threshold',other[:-1],k[:-1]))
    write(out/'samples.csv',samples)
    write(out/'runs.csv',list(summary.values()))
    write(out/'effects.csv',checks)
    digest=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    meta=dict(schema='demiurge/ladder-1', use='engineering evaluator only',release=False,
              parent='ac39decf6a92a6431662d0b94ea3397bbc2d3313', random_streams=None,
              lineage='deterministic ideal preparations, common launch within level',
              units='mm, ms, mm/s, g, N, N s',axis='positive down',samples='zero and post-step at 50 Hz',
              pulse='trunk from 0 to 120 ms exclusive',policy=None, steps_ms=STEPS_MS,
              versions=dict(mujoco=mj.__version__,numpy=np.__version__),
              inputs={p:digest(HERE/p) for p in ('ladder.py','bench.py','environment.yaml','LADDER-DESIGN.md','requirements.txt')},
              outputs={p:digest(out/p) for p in ('samples.csv','runs.csv','effects.csv')})
    (out/'manifest.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
    print(len(records),'runs with exact reversed replay,',len(checks),'paired checks')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    run(cli.parse_args().out)
