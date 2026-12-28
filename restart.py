"""Cross pre-contact histories and subsequent step sizes at locked boundaries."""
import argparse
import csv
from pathlib import Path

import numpy as np

from approach import digest
from crossing_check import events, same, supports, write
from fork_drift import ROOT, STEPS, FLOORS, change_resolution, check_clocks
from friction_index import DofIndexedDuck
from refresh import FreshDofDuck


def read(name):
    with (ROOT/'results/phases'/name).open() as f:
        return list(csv.DictReader(f))


def resume(x, state, native, step):
    change_resolution(x,native)
    x.restore(state)
    np.testing.assert_array_equal(x.d.qvel,state['data'].qvel)
    np.testing.assert_array_equal(x.d.qpos,state['data'].qpos)
    counters=x.tick,x.motor_count,x.physics_count,x.d.time
    assert x.motor_count==x.tick*4 and x.physics_count==x.motor_count*x.substeps
    change_resolution(x,step)
    signals=[]
    while x.tick<120:
        raw=x._tick()
        check_clocks(x,counters)
        d=x.d
        xy=(d.xpos[x.root,:2]-x.start) @ x.basis
        up=min(d.xmat[x.root,8],raw[:,8].min())
        signals.append((raw,xy,x.observe(),up,x.p.command[:3].copy()))
    data={k:np.stack(v) for k,v in zip(('raw','xy','sensors','upright','cmd'),zip(*signals),strict=True)}
    data['tick']=np.arange(counters[0]+1,121)
    assert all(np.isfinite(v).all() for v in data.values())
    return data


def differences(p):
    cc,cf,fc,ff=p
    return {name:np.linalg.norm(value) for name,value in [
        ('native_mm',cc-ff),('after_coarse_history_mm',cc-cf),('after_fine_history_mm',fc-ff),
        ('history_at_coarse_mm',cc-fc),('history_at_fine_mm',cf-ff),
        ('interaction_mm',(cc-cf)-(fc-ff))]}


def run(assets,out):
    out.mkdir(exist_ok=True,parents=True)
    summary,all_paths=[],[]
    for arm,cls in [('original',DofIndexedDuck),('refresh',FreshDofDuck)]:
        hashes={(t['seed'],t['condition'],float(t['dt_ms'])):t['sha256']
                for t in read(arm+'_native_trials.csv')}
        for row in read(arm+'_phases.csv'):
            seed,name=row['seed'],row['condition']
            ms=int(row['pre_ms'])
            key=dict(seed=seed,sampling=arm,condition=name,pre_ms=ms)
            paths=[]
            for native in STEPS:
                x=cls(assets,dt=native,rigid=name=='rigid')
                x.reset(seed=int(seed),tau=dict(FLOORS)[name])
                prefix=x.advance(6,ms//20)
                assert not prefix['raw'][:,:,0].any() and x.pad not in x.d.contact.geom
                state=x.snapshot()
                stored={}
                for step in STEPS+STEPS[::-1]:
                    part=resume(x,state,native,step)
                    if step in stored:
                        same(stored[step],part)
                        continue
                    stored[step]=part
                    sha=digest(prefix,part)
                    if step==native:
                        assert sha==hashes[seed,name,native*1000]
                    hits=supports(events(part,step))
                    second=ms+hits[1][0]*step*1000 if len(hits)==2 else None
                    paths.append((part['xy']*1000,second))
                    all_paths.append(dict(**key,history_ms=native*1000,continuation_ms=step*1000,
                                          sides=''.join('LR'[h[2]] for h in hits),second_ms=second,
                                          upright=part['upright'].min(),sha256=sha))
            times=[t for _,t in paths]
            tick=int(max(times)//20)+1 if None not in times else None
            for event,idx in [('end',120),('second',tick)]:
                if idx is None:
                    continue
                points=[xy[idx-ms//20-1] for xy,_ in paths]
                for r,z in zip(all_paths[-4:],points,strict=True):
                    r[event+'_x_mm'],r[event+'_y_mm']=z
                d=differences(points)
                if event=='end':
                    np.testing.assert_allclose(d['native_mm'],float(row['endpoint_mm']),atol=1e-7)
                summary.append(dict(**key,event=event,ms=idx*20,**d))
            print(arm,seed,name,'exact',flush=True)
    assert len(all_paths)==72
    for p in all_paths:
        p.setdefault('second_x_mm',None)
        p.setdefault('second_y_mm',None)
    write(out/'restart_paths.csv',all_paths)
    write(out/'restart.csv',summary)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    opt=cli.parse_args()
    run(opt.assets,opt.out)
