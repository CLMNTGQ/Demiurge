"""Earliest motor and contact divergence, original command 6 coarse restarts."""
import argparse
from pathlib import Path

import numpy as np

from crossing_check import events, supports, write
from feedback12 import STEPS, cases, continuation, digest, equal, launch, read
from friction_index import friction_terms
from interval import GUARD, contact_rates


def record(x, state, dt, commands=None):
    """Observe the motor inputs and the first solve per 5 ms, leaving the clock alone."""
    update, inspect_contacts = x.motor.update, x._contacts
    a, m = x.motor, x.m
    dofs = a.dof_indexes
    x.approach = m.geom('start').id
    frames, touch = [], []

    def boundary():
        d = x.d
        assert abs(1000*(d.time-x.t0) - 5*x.motor_count) < 1e-6
        friction = friction_terms(m, d, a.joint_indexes, dofs)[0]
        update()
        frames.append(dict(friction_Nm=friction, budget_Nm=m.dof_frictionloss[dofs].copy()))

    def physics():
        d = x.d
        raw = inspect_contacts()
        pairs = frozenset(tuple(sorted(c.geom)) for c in d.contact)
        touch.append([tuple(sorted((foot,x.pad))) in pairs for foot in x.feet])
        phase = (len(touch)-1) % x.substeps
        if phase == 0:
            normal = contact_rates(x)[0]
            assert np.max(np.abs(normal[2:] - raw[2:4])) <= GUARD
            frames[-1].update(contact_set=pairs, applied_Nm=d.qfrc_actuator[dofs].copy(),
                              approach_N=normal[:2], target_N=normal[2:])
        if phase == x.substeps-1:
            frames[-1]['end_rate_rad_s'] = d.qvel[dofs].copy()
        return raw

    x.motor.update, x._contacts = boundary, physics
    try:
        path = continuation(x,state,STEPS[0],dt,commands)
    finally:
        x.motor.update, x._contacts = update, inspect_contacts
    trace, logs = path
    assert len(frames)==len(logs['target']) and len(touch)==len(frames)*x.substeps
    signals = {k:np.stack([f[k] for f in frames]) for k in frames[0] if k!='contact_set'}
    signals.update(policy=np.repeat(logs['policy'],4,axis=0),
                   delayed_rad=logs['target'], commanded_Nm=logs['motor'])
    assert all(np.isfinite(v).all() for v in signals.values())
    signals['contact_set'] = [f['contact_set'] for f in frames]
    return path, signals, np.asarray(touch)


def first(key, comparison, a, b):
    for name in a:
        if name=='contact_set':
            diff = np.array([int(x!=y) for x,y in zip(a[name],b[name],strict=True)])[:,None]
        else:
            diff = abs(a[name]-b[name])
        idx = np.flatnonzero(diff.max(axis=1)>GUARD)
        start = key['pre_ms'] + (5 if name=='end_rate_rad_s' else 0)
        i = int(idx[0]) if len(idx) else None
        yield dict(**key,comparison=comparison,field=name,
                   first_ms=None if i is None else start+5*i,
                   first_max=None if i is None else diff[i].max(),
                   first_index=None if i is None or name=='contact_set' else int(diff[i].argmax()),
                   peak=diff.max())


def high_run(f, dt_ms, ms):
    hits = np.flatnonzero(f>=1.)
    if not len(hits):
        return None,0.,0.
    i = hits[0]
    below = np.flatnonzero(f[i:]<1.)
    j = i+below[0] if len(below) else len(f)
    return ms+i*dt_ms,(j-i)*dt_ms,f[i:j].sum()*(dt_ms/1000)


def details(key, name, dt, result, sha):
    (trace,_), _, touch = result
    ms, dt_ms = key['pre_ms'],dt*1000
    hits = supports(events(trace,dt))
    row = dict(**key,path=name,dt_ms=dt_ms,sha256=sha,
               sides=''.join('LR'[h[2]] for h in hits),
               first_ms=ms+hits[0][0]*dt_ms if hits else None,
               second_ms=ms+hits[1][0]*dt_ms if len(hits)==2 else None,
               min_alignment=trace['upright'].min())
    forces = trace['raw'].reshape(-1,9)[:,2:4]
    for i, side in enumerate('LR'):
        where = np.flatnonzero(touch[:,i])
        row[side+'_touch_ms'] = ms+where[0]*dt_ms if len(where) else None
        onset, duration, impulse = high_run(forces[:,i],dt_ms,ms)
        row[side+'_high_ms'] = onset
        row[side+'_duration_ms'] = duration
        row[side+'_impulse_Ns'] = impulse
    return row, forces


def run(assets,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    rows = read('short/command6.csv')
    data = [r for r in rows if r['sampling']=='original' and float(r['history_ms'])==2.5
            and r['ticks']=='5' and float(r['donor_ms'])==2.5]
    archive = {(int(r['seed']),r['surface']):r for r in data}
    assert len(data)==len(archive)==9
    paths, changes, samples = [], [], []
    for case in cases(6):
        seed, sampling, mass, surface, ms, hashes = case
        if sampling!='original':
            continue
        key = dict(seed=seed,surface=surface,pre_ms=ms)
        x, prefix, state = launch(assets,6,case,STEPS[0])
        coarse, fine = [record(x,state,dt) for dt in STEPS]
        donor = coarse[0][1]['policy'][:5]
        replay = record(x,state,STEPS[1],donor)
        own = record(x,state,STEPS[0],donor)
        equal(own[0],coarse[0])
        for k in coarse[1]:
            assert np.array_equal(own[1][k],coarse[1][k]), k
        assert np.array_equal(own[2],coarse[2])
        assert np.array_equal(coarse[1]['delayed_rad'][:20],replay[1]['delayed_rad'][:20])
        for comparison,a,b in [('step',coarse,fine),('playback',fine,replay)]:
            changes.extend(first(key,comparison,a[1],b[1]))
        local = []
        for name, dt, result, expected in [
            ('coarse',STEPS[0],coarse,hashes[2.5,2.5]),
            ('fine',STEPS[1],fine,hashes[2.5,1.25]),
            ('replay',STEPS[1],replay,archive[seed,surface]['sha256'])]:
            sha = digest(prefix,result[0][0])
            assert sha==expected
            row, forces = details(key,name,dt,result,sha)
            paths.append(row)
            local.append((row,forces,result[2]))
        if seed==20261222 and surface=='rigid':
            stop = min(2400,max(r['second_ms'] or 2400 for r,_,_ in local)+20)
            for r,forces,touch in local:
                for i,(force,hit) in enumerate(zip(forces,touch,strict=True)):
                    t = ms+i*r['dt_ms']
                    if t>=stop:
                        break
                    samples.append(dict(path=r['path'],start_ms=t,dt_ms=r['dt_ms'],
                                        touch_L=int(hit[0]),touch_R=int(hit[1]),
                                        left_N=force[0],right_N=force[1]))
        print(seed,surface,'verified',flush=True)
    assert len(paths)==27 and samples
    out.mkdir(exist_ok=True,parents=True)
    write(out/'paths.csv',paths)
    write(out/'first.csv',changes)
    write(out/'inversion.csv',samples)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args = cli.parse_args()
    run(args.assets,args.out)
