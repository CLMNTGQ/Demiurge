"""Engineering only. Replay both policy donors from the last shared pre-contact boundary."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import yaml

from approach import digest
from crossing_check import events, same, supports, write
from excitation import REFERENCES, PLATES
from fork_drift import ROOT, STEPS, FLOORS
from friction_index import DofIndexedDuck
from refresh import FreshDofDuck, STARTS
from restart import resume
from scenario import build_scene

MODES = ('live', 'coarse', 'fine')


def read(file):
    with (ROOT / 'results' / file).open() as f:
        return list(csv.DictReader(f))


def cases(command):
    if command == 6:
        rows = read('restart_paths.csv')
        for seed, arm, (name, _) in product(STARTS, ('original','refresh'), FLOORS):
            group = [r for r in rows if (int(r['seed']),r['sampling'],r['condition'])==(seed,arm,name)]
            stamps = {int(r['pre_ms']) for r in group}
            assert len(group)==4 and len(stamps)==1
            hashes = {(float(r['history_ms']),float(r['continuation_ms'])):r['sha256'] for r in group}
            yield (seed,arm,67.5,name,stamps.pop(),hashes)
    else:
        assert command == 2
        for seed in STARTS:
            rows = read(f'phases/excitation_{seed}_walks.csv')
            for mass, ref in zip((0,35,95), REFERENCES, strict=True):
                for name,_ in (ref,*PLATES):
                    group = [r for r in rows if r['floor']==name and int(r['mass_g'])==mass
                             and int(r['command'])==2]
                    assert len(group)==2
                    hashes = {(float(r['dt_ms']),)*2:r['trace_sha256'] for r in group}
                    ms = min(int(r['touch_bin_end_ms']) for r in group)-20
                    yield (seed,'original',mass,name,ms,hashes)


def launch(assets, command, case, dt):
    seed,arm,mass,name,ms,_=case
    if command==6:
        cls=DofIndexedDuck if arm=='original' else FreshDofDuck
        x=cls(assets, dt=dt, rigid=name=='rigid')
        options=dict(seed=seed,tau=dict(FLOORS)[name])
    else:
        cfg=yaml.safe_load((ROOT/'scenarios/linear.yaml').read_text())
        cfg.update(seed=seed,payload_kg=mass/1000,physics_dt_s=dt,
                   surfaces=[dict((*REFERENCES,*PLATES))[name]],prefixes=[[[2,50]]],suffixes=[2])
        x,options=build_scene(cfg,0,assets)
    x.reset(**options)
    prefix=x.advance(command,ms//20)
    assert ms>0 and ms%20==0 and not prefix['raw'][:,:,0].any() and x.pad not in x.d.contact.geom
    return x,prefix,x.snapshot()


def continuation(x,state,native,dt,donor=None):
    infer,update=x.p.infer,x.motor.update
    actions,targets,torques=[],[],[]

    def policy():
        if donor is None or len(actions)>=len(donor):
            action=infer()
        else:
            action=donor[len(actions)].copy()
            x.p.last_action=action.copy()
        actions.append(action.copy())
        return action

    def motor():
        update()
        targets.append(x.motor.q_target.copy())
        torques.append(x.d.ctrl[x.motor.act_indexes].copy())

    x.p.infer,x.motor.update=policy,motor
    try:
        trace=resume(x,state,native,dt)
    finally:
        x.p.infer,x.motor.update=infer,update
    logs=dict(policy=np.stack(actions),target=np.stack(targets),motor=np.stack(torques))
    assert logs['policy'].shape==(len(trace['tick']),14)
    assert len(targets)==len(torques)==4*len(actions)
    assert all(np.isfinite(v).all() for v in logs.values())
    return trace,logs


def equal(left,right):
    for a,b in zip(left,right,strict=True):
        same(a,b)


def replay(x,state,native,prefix,hashes):
    live=[continuation(x,state,native,dt) for dt in STEPS]
    for i,dt in enumerate(STEPS):
        sha=digest(prefix,live[i][0])
        key=native*1000,dt*1000
        if key in hashes:
            assert sha==hashes[key]
        else:
            assert dt!=native
    arms=[live]
    for i,(_,log) in enumerate(live):
        pair=[continuation(x,state,native,dt,log['policy']) for dt in STEPS]
        equal(pair[i],live[i])
        for key in ('policy','target'):
            np.testing.assert_array_equal(pair[0][1][key],pair[1][1][key])
        arms.append(pair)
    for i in (1,0):
        equal(arms[i+1][1-i],continuation(x,state,native,STEPS[1-i],live[i][1]['policy']))
    return arms


def compare(pair,n):
    (a,x),(b,y)=pair
    gaps=1000*np.linalg.norm(a['xy'][:n]-b['xy'][:n],axis=1)
    def maximum(k,length):
        return np.abs(x[k][:length]-y[k][:length]).max()
    impulses=[dt*t['raw'][:n,:,2:4].sum((0,1)) for t,dt in zip((a,b),STEPS,strict=True)]
    return dict(xy_mm=gaps[-1],peak_xy_mm=gaps.max(),policy_max=maximum('policy',n),
                target_max_rad=maximum('target',4*n),torque_max_Nm=maximum('motor',4*n),
                impulse_gap_Ns=np.linalg.norm(impulses[0]-impulses[1]))


def worker(args):
    assets,cmd,case,native=args
    seed,arm,mass,name,ms,hashes=case
    x,prefix,state=launch(assets,cmd,case,native)
    arms=replay(x,state,native,prefix,hashes)
    key=dict(seed=seed,sampling=arm,mass_g=mass,surface=name,pre_ms=ms,history_ms=native*1000)
    paths,comparisons=[],[]
    for label,pair in zip(MODES,arms,strict=True):
        for (trace,_),dt in zip(pair,STEPS,strict=True):
            hits=supports(events(trace,dt))
            second=ms+hits[1][0]*dt*1000 if len(hits)==2 else None
            paths.append(dict(**key,policy=label,step_ms=dt*1000,sha256=digest(prefix,trace),
                              sides=''.join('LR'[h[2]] for h in hits),second_ms=second,
                              min_alignment=trace['upright'].min(),end_x_mm=1000*trace['xy'][-1,0],
                              end_y_mm=1000*trace['xy'][-1,1]))
    stamps=[p['second_ms'] for p in paths]
    tick=1+int(max(stamps)//20) if None not in stamps else None
    for event,idx in [('end',120),('second',tick)]:
        if idx is None:
            continue
        n=idx-ms//20
        assert n>0
        for label,pair in zip(MODES,arms,strict=True):
            comparisons.append(dict(**key,policy=label,event=event,ms=idx*20,**compare(pair,n)))
        if event=='second':
            for p,(tr,_) in zip(paths,[z for pair in arms for z in pair],strict=True):
                p.update(second_x_mm=1000*tr['xy'][n-1,0],second_y_mm=1000*tr['xy'][n-1,1])
    for p in paths:
        p.setdefault('second_x_mm',None)
        p.setdefault('second_y_mm',None)
    return paths,comparisons


def run(assets,out,command,workers):
    jobs=[(assets,command,c,h) for c in cases(command) for h in STEPS]
    assert len(jobs)==(36 if command==6 else 54)
    paths,comparisons=[],[]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for i,(p,c) in enumerate(pool.map(worker,jobs),1):
            paths.extend(p)
            comparisons.extend(c)
            print(command,i,'verified',flush=True)
    out.mkdir(exist_ok=True,parents=True)
    write(out/f'command{command}_paths.csv',paths)
    write(out/f'command{command}_pairs.csv',comparisons)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('command',type=int,choices=(2,6))
    cli.add_argument('--workers',type=int,default=3)
    args=cli.parse_args()
    run(args.assets,args.out,args.command,args.workers)
