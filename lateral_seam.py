"""Private unbroken-floor control and fine-grid lateral mechanics, command 6."""
import argparse
import csv
import json
from pathlib import Path
from unittest.mock import patch
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np

import crossing
from crossing_check import events, supports, trace_digest, write
from friction_index import DofIndexedDuck
from grid_check import WORLDS
from refresh import STARTS
from scenario import ROOT

BASE_SCENE = crossing.scene
STEPS = (.000625,.0003125)
SCENES = (('continuous',.8),*WORLDS)


def continuous_scene(folder,source,rigid):
    if not rigid:
        raise ValueError('Continuous reference requires a rigid model')
    xml = BASE_SCENE(folder,source,True)
    tree = ET.parse(xml)
    base = tree.find("worldbody/geom[@name='start']")
    surface = tree.find("worldbody/body[@name='pad']/geom[@name='surface']")
    base.set('size','2.1 2 .04')
    base.set('pos','-.9 0 -.04')
    surface.set('contype','0')
    surface.set('conaffinity','0')
    tree.write(xml)
    return xml


class ContinuousDuck(DofIndexedDuck):
    """Compile the diagnostic in a single-threaded worker. Keep the native scene intact."""
    def __init__(self,assets,dt=.0025,rigid=True):
        with patch.object(crossing,'scene',continuous_scene):
            super().__init__(assets,dt=dt,rigid=rigid)
        m = self.m
        start = m.geom('start').id
        assert m.geom_type[start]==mj.mjtGeom.mjGEOM_BOX
        np.testing.assert_allclose(m.geom_pos[start],[-.9,0,-.04],rtol=0,atol=1e-14)
        np.testing.assert_allclose(m.geom_size[start],[2.1,2,.04],rtol=0,atol=1e-14)
        np.testing.assert_allclose(m.geom_aabb[start],[0,0,0,2.1,2,.04],rtol=0,atol=1e-14)
        assert abs(m.geom_rbound[start]-np.linalg.norm(m.geom_size[start]))<1e-12
        for a in (m.geom_solimp,m.geom_solref,m.geom_priority,m.geom_friction,m.geom_condim):
            np.testing.assert_array_equal(a[start],a[self.pad])
        assert m.geom_contype[self.pad]==m.geom_conaffinity[self.pad]==0


def record(x,seed,tau):
    x.reset(seed=seed,tau=tau)
    m,d,a = x.m,x.d,x.motor
    base = m.geom('start').id
    vel = m.joint('trunk_base_freejoint').dofadr[0]
    n = 480*x.substeps
    xy,vy = np.empty((n+1,2)),np.empty(n+1)
    forces = np.zeros((n,4))
    entry = []
    queue,target,torque,rng = [],[],[],[]
    inspect,update = x._contacts,a.update
    wrench = np.empty(6)
    lateral = x.basis[:,1]

    def observe(i):
        xy[i] = (d.qpos[x.free:x.free+2]-x.start) @ x.basis
        vy[i] = d.qvel[vel:vel+2] @ lateral

    def commands():
        delay = x.p.bam_delay
        queue.append(np.stack(delay.history))
        target.append(a.q_target.copy())
        torque.append(d.ctrl[a.act_indexes].copy())
        rng.append(json.dumps(delay.rng.bit_generator.state,sort_keys=True))

    def motor():
        update()
        commands()

    def contacts():
        i = x.physics_count-1
        raw = inspect()
        observe(i+1)
        if not entry and x._leading_edge()>=0:
            entry.append(i)
        for k,c in enumerate(d.contact):
            g,h = c.geom
            foot,floor = (g,h) if g in x.feet else (h,g)
            if foot not in x.feet or floor not in (base,x.pad) or abs(c.frame[2])<.9:
                continue
            mj.mj_contactForce(m,d,k,wrench)
            side = x.feet.index(foot)
            forces[i,side] += wrench[0]
            t = wrench[1:3] @ c.frame.reshape(3,3)[1:,:2]
            forces[i,2+side] += (1 if h==foot else -1)*(t@lateral)
        return raw

    observe(0)
    commands()
    initial = x.observe().copy()
    a.update,x._contacts = motor,contacts
    try:
        trace = x.advance(6,120)
    finally:
        a.update,x._contacts = update,inspect
    assert len(queue)==481 and len(x.audit)==480
    np.testing.assert_allclose(xy[4*x.substeps::4*x.substeps],trace['xy'],atol=1e-12,rtol=0)
    raw = trace['raw'].reshape(n,9)
    assert np.all(forces[:,:2]>=raw[:,2:4]-1e-12)
    if isinstance(x,ContinuousDuck):
        assert not raw[:,0].any()
    touch = np.flatnonzero(raw[:,0])
    hits = supports(events(trace,x.dt))
    data = dict(xy=xy*1000,vy=vy*1000,impulse=np.vstack((np.zeros(4),forces.cumsum(0)*x.dt)),
                entry=entry[0] if entry else -1,touch=touch[0] if touch.size else -1,
                onset=hits[0][0] if hits else -1,launch=initial,sha=trace_digest(trace),
                queue=np.array(queue),target=np.array(target),torque=np.array(torque),
                rng=np.array(rng),sensors=trace['sensors'])
    return data


def path(folder,seed,world,i):
    return folder/f'{seed}-{world}-{i}.npz'


def simulate(assets,folder):
    if not __debug__:
        raise RuntimeError('Assertions required')
    folder.mkdir(exist_ok=True,parents=True)
    with (ROOT/'results/grid/runs.csv').open() as f:
        baseline = {(int(r['seed']),r['condition'],float(r['dt_ms'])):r['sha256']
                    for r in csv.DictReader(f)}
    for group in (SCENES[:1],SCENES[1:2],SCENES[2:]):
        cls = ContinuousDuck if group[0][0]=='continuous' else DofIndexedDuck
        x = cls(assets,rigid=len(group)==1)
        for i,h in enumerate(STEPS):
            x.m.opt.timestep = x.dt = h
            x.substeps = round(.005/h)
            for seed in STARTS:
                for name,tau in group:
                    data = record(x,seed,tau)
                    if name=='continuous':
                        repeat = record(x,seed,tau)
                        for field,value in data.items():
                            np.testing.assert_array_equal(value,repeat[field])
                    else:
                        assert data['sha']==baseline[seed,name,1000*h]
                    np.savez(path(folder,seed,name,i),**data)
                    print(seed,name,h,'verified',flush=True)


def maximum(values):
    return float(np.max(np.abs(values)))


def clocks(records):
    first = [int(r[k])*STEPS[i]*1000 for (name,i),r in records.items()
             for k in ('entry','touch') if r[k]>=0]
    moments = dict(reset=0,pre=20*int(np.ceil(min(first)/20)-1))
    for k in ('touch','onset'):
        times = [int(r[k])*STEPS[i]*1000 for (name,i),r in records.items()
                 if name!='continuous' and r[k]>=0]
        # Boundaries strictly after the latest event. A missing event removes this common comparison.
        if len(times)==6:
            moments['after_'+k]=5*(1+int(max(times)//5))
    return dict(**moments,end=2400)


def state(r,index):
    if index<0:
        return dict(x_mm=None,y_mm=None,vy_mm_s=None,L_Ns=None,R_Ns=None,Lt_Ns=None,Rt_Ns=None)
    f = r['impulse'][index]
    return dict(x_mm=r['xy'][index,0],y_mm=r['xy'][index,1],vy_mm_s=r['vy'][index],
                L_Ns=f[0],R_Ns=f[1],Lt_Ns=f[2],Rt_Ns=f[3])


def summarize(folder,out):
    paths,events_out,common,prefix,pairs = [],[],[],[],[]
    for seed in STARTS:
        rec = {}
        for world,_ in SCENES:
            for i,h in enumerate(STEPS):
                with np.load(path(folder,seed,world,i)) as f:
                    rec[world,i]=dict(f)
        times = clocks(rec)
        assert 0<times['pre']<2400
        for (world,i),r in rec.items():
            dt = STEPS[i]*1000
            key = dict(seed=seed,world=world,dt_ms=dt)
            paths.append(dict(**key,sha256=str(r['sha']),**state(r,len(r['xy'])-1)))
            for event in ('entry','touch','onset'):
                ix = int(r[event])
                events_out.append(dict(**key,event=event,ms=ix*dt if ix>=0 else None,
                                       **state(r,ix)))
            for event,ms in times.items():
                common.append(dict(**key,event=event,ms=ms,**state(r,int(ms/dt))))
        for i,h in enumerate(STEPS):
            for first,second in [('fast','slow'),('rigid','fast'),('continuous','rigid')]:
                a,b = rec[first,i],rec[second,i]
                n = times['pre']//20
                if first=='fast':
                    n = int(min(a['touch'],b['touch'])*h*1000//20)
                    assert n>0
                    np.testing.assert_array_equal(a['launch'],b['launch'])
                    np.testing.assert_array_equal(a['sensors'][:n],b['sensors'][:n])
                sensor = np.abs(a['sensors'][:n]-b['sensors'][:n])
                dy = np.abs(a['xy'][:int(20*n/(h*1000))+1,1]-b['xy'][:int(20*n/(h*1000))+1,1])
                prefix.append(dict(seed=seed,dt_ms=h*1000,first=first,second=second,
                                   ticks=n,reset_exact=int(np.array_equal(a['launch'],b['launch'])),
                                   different_ticks=int(np.any(sensor!=0,axis=1).sum()),
                                   max_y_mm=dy.max(),max_gyro_rad_s=sensor[:,:3].max(),
                                   max_accel_m_s2=sensor[:,3:6].max(),max_joints_rad=sensor[:,6:].max()))
        for world,_ in SCENES:
            a,b = rec[world,0],rec[world,1]
            assert a['rng'].shape==b['rng'].shape==(481,)
            np.testing.assert_array_equal(a['rng'],b['rng'])
            xy = b['xy'][::16]-a['xy'][::8]
            drift = np.linalg.norm(xy,axis=1)
            for event,ms in times.items():
                k = ms//5
                impulse = b['impulse'][16*k]-a['impulse'][8*k]
                pairs.append(dict(seed=seed,world=world,event=event,ms=ms,dx_mm=xy[k,0],
                                  dy_mm=xy[k,1],dvy_mm_s=b['vy'][16*k]-a['vy'][8*k],
                                  xy_mm=drift[k],dL_Ns=impulse[0],dR_Ns=impulse[1],
                                  dLt_Ns=impulse[2],dRt_Ns=impulse[3],
                                  queue_rad=maximum(b['queue'][k]-a['queue'][k]),
                                  delayed_rad=maximum(b['target'][k]-a['target'][k]),
                                  torque_Nm=maximum(b['torque'][k]-a['torque'][k]),
                                  peak_xy_mm=drift[:k+1].max(),
                                  first_over5_ms=int(np.argmax(drift[:k+1]>5))*5
                                  if np.any(drift[:k+1]>5) else None))
    out.mkdir(exist_ok=True,parents=True)
    for name,rows in [('paths',paths),('events',events_out),('common',common),('prefix',prefix),('pairs',pairs)]:
        write(out/(name+'.csv'),rows)


if __name__=='__main__':
    import tempfile
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args = cli.parse_args()
    with tempfile.TemporaryDirectory() as work:
        simulate(args.assets,Path(work))
        summarize(Path(work),args.out)
