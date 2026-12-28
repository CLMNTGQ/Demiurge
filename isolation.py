"""Private mechanical controls on exposed rigid histories. No solver changes in live paths."""
import argparse
import copy
import csv
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing_check import trace_digest, write
from friction_index import DofIndexedDuck
from interval import contact_rates
from refresh import STARTS
from scenario import ROOT

GRID = (.0025,.00125,.000625,.0003125)
PERIOD = .005


def read(name):
    with (ROOT/'results'/name).open() as f:
        return list(csv.DictReader(f))


def peak(x):
    return float(np.max(np.abs(x)))


def isolated(x,origin,targets,dt,friction):
    """The diagonal inertia includes armature. No additional rotor or external load."""
    inertia, q, v, previous, first = origin
    hinges = ''.join(f'<body><joint type="hinge"/><inertial pos="0 0 0" mass="1" '
                     f'diaginertia="{i} {i} {i}"/></body>' for i in inertia)
    xml = f'<mujoco><option timestep="{dt}" gravity="0 0 0" integrator="implicitfast"/>' \
          f'<worldbody>{hinges}</worldbody></mujoco>'
    m = mj.MjModel.from_xml_string(xml)
    d = mj.MjData(m)
    d.qpos[:],d.qvel[:] = q,v
    mj.mj_forward(m,d)
    matrix = np.empty((15,15))
    mj.mj_fullM(m,d,matrix)
    np.testing.assert_allclose(matrix,np.diag(inertia),rtol=1e-13,atol=1e-15)
    motor = x.motor
    act = motor.model.actuator
    out = []
    for i,target in enumerate(targets):
        vin = act.vin
        try:
            act.vin = max(motor.vin_min,vin-motor.vin_drop_gain*np.sum(np.abs(previous)))
            u = act.compute_control(target,d.qpos,d.qvel,PERIOD)
            torque = np.array(act.compute_torque(u,True,d.qpos,d.qvel))
        finally:
            act.vin = vin
        if not i:
            np.testing.assert_allclose(torque,first,rtol=0,atol=1e-12)
        if friction:
            budget,damping = motor.model.compute_frictions(previous,np.zeros(15),d.qvel)
            m.dof_frictionloss[:] = budget
            m.dof_damping[:] = damping
        d.qfrc_applied[:] = torque
        previous = torque.copy()
        for _ in range(round(PERIOD/dt)):
            mj.mj_step(m,d)
        if i==0 and not friction:
            a = first/inertia
            np.testing.assert_allclose(d.qvel,v+PERIOD*a,rtol=0,atol=1e-12)
            np.testing.assert_allclose(d.qpos,q+v*PERIOD+.5*a*PERIOD*(PERIOD+dt),
                                       rtol=0,atol=1e-12)
        out.append(np.stack((d.qpos,d.qvel,torque)))
    assert not d.warning.number.any() and abs(d.time-.1)<1e-10
    return np.stack(out)


def drive_deltas(x,origin,targets,key):
    for friction in (False,True):
        trials = [isolated(x,origin,targets,h,friction) for h in GRID]
        for h,a in reversed(list(zip(GRID,trials))):
            np.testing.assert_array_equal(a,isolated(x,origin,targets,h,friction))
        for i,(a,b) in enumerate(zip(trials,trials[1:])):
            err = a-b
            yield dict(**key,friction=int(friction),step_ms=GRID[i]*1000,
                       next_ms=GRID[i+1]*1000,position_5_rad=peak(err[0,0]),
                       speed_5_rad_s=peak(err[0,1]),position_100_rad=peak(err[-1,0]),
                       speed_100_rad_s=peak(err[-1,1]),torque_Nm=peak(err[:,2]))


def flow(x,h,save=False):
    """Copy the exact post-actuator state. The live model is restored by the caller."""
    s = copy.copy(x)
    s.d = copy.copy(x.d)
    s.m.opt.timestep = h
    states, forces = [],[]
    for _ in range(round(PERIOD/h)):
        if save:
            states.append(copy.copy(s.d))
        mj.mj_step(s.m,s.d)
        forces.append(contact_rates(s)[0])
    assert not s.d.warning.number.any() and abs(s.d.time-x.d.time-PERIOD)<1e-10
    return np.stack(forces),s.d.qpos.copy(),s.d.qvel.copy(),states


def contact(x,key,ms):
    try:
        paths = {h:flow(x,h,h==GRID[-1]) for h in GRID}
        dense,_,_,states = paths[GRID[-1]]
        imposed,free,vel,gaps = [],[],[],[]
        for h in GRID:
            s = copy.copy(x)
            s.m.opt.timestep = h
            prescribed = []
            for state in states:
                s.d = copy.copy(state)
                mj.mj_forward(s.m,s.d)
                assert not s.d.warning.number.any()
                prescribed.append(contact_rates(s)[0])
            force = np.stack(prescribed)
            if h==GRID[-1]:
                np.testing.assert_allclose(force,dense,atol=1e-10,rtol=0)
            gaps.append(peak(force-dense))
            imposed.append(h*force[::round(h/GRID[-1])].sum(0))
            free.append(h*paths[h][0].sum(0))
            vel.append(paths[h][2][x.vel:x.vel+3])
        rows = []
        for i in range(len(GRID)-1):
            rows.append(dict(**key,start_ms=ms,step_ms=GRID[i]*1000,next_ms=GRID[i+1]*1000,
                             same_state_N=max(gaps[i],gaps[i+1]),
                             fixed_Ns=peak(imposed[i]-imposed[i+1]),
                             free_Ns=peak(free[i]-free[i+1]),
                             velocity_mm_s=1000*np.linalg.norm(vel[i]-vel[i+1]),
                             dense_peak_N=dense.max()))
        return rows,paths[x.dt][1:3]
    finally:
        x.m.opt.timestep = x.dt


def instrument(x,seed,pre_ms,expected):
    key = dict(seed=seed,native_ms=x.dt*1000,pre_ms=pre_ms)
    x.reset(seed=seed)
    x.approach = x.m.geom('start').id
    x.vel = int(x.m.joint('trunk_base_freejoint').dofadr[0])
    a,d = x.motor,x.d
    update, inspect = a.update,x._contacts
    rows,targets,origin = [],[],[]
    windows = set(range(pre_ms,pre_ms+100,5)) | {460,465}
    pending = None

    def boundary():
        nonlocal pending
        ms = x.motor_count*5
        if ms==pre_ms:
            # At a policy boundary Duck has refreshed kinematics and the inertia matrix.
            mat = np.empty((x.m.nv,x.m.nv))
            mj.mj_fullM(x.m,d,mat)
            origin.extend((mat.diagonal()[a.dof_indexes].copy(),d.qpos[a.qpos_indexes].copy(),
                           d.qvel[a.dof_indexes].copy(),a._prev_motor_torque.copy()))
        update()
        if ms==pre_ms:
            origin.append(d.ctrl[a.act_indexes].copy())
        if pre_ms<=ms<pre_ms+100:
            targets.append(a.q_target.copy())
        if ms in windows:
            assert pending is None
            sampled,pending = contact(x,key,ms)
            rows.extend(sampled)

    def verify():
        nonlocal pending
        if pending is not None and x.physics_count%x.substeps==0:
            np.testing.assert_array_equal(d.qpos,pending[0])
            np.testing.assert_array_equal(d.qvel,pending[1])
            pending = None
        return inspect()

    a.update,x._contacts=boundary,verify
    try:
        trace = x.advance(6,120)
    finally:
        a.update,x._contacts=update,inspect
    assert trace_digest(trace)==expected and pending is None
    assert len(rows)==len(windows)*3 and len(targets)==20
    return rows,list(drive_deltas(x,origin,targets,key))


def run(assets,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    pre = {int(r['seed']):int(r['pre_ms']) for r in read('restart_paths.csv')
           if r['condition']=='rigid' and r['sampling']=='original'}
    lookup = {(int(r['seed']),float(r['dt_ms'])):r['sha256'] for r in read('refresh_trials.csv')
              if r['condition']=='rigid' and r['sampling']=='original'}
    contacts,drives = [],[]
    for h in GRID[:2]:
        x = DofIndexedDuck(assets,h,rigid=True)
        for seed in STARTS:
            rows,drive = instrument(x,seed,pre[seed],lookup[seed,h*1000])
            contacts.extend(rows)
            drives.extend(drive)
            print(seed,h,'matched',flush=True)
    out.mkdir(exist_ok=True,parents=True)
    write(out/'contacts.csv',contacts)
    write(out/'drives.csv',drives)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args = cli.parse_args()
    run(args.assets,args.out)
