"""One pre-specified alternative contact model. The live defaults remain unchanged."""
import argparse
import csv
from pathlib import Path

import mujoco as mj
import numpy as np

from crossing_check import fork_test, record, write
from friction_index import DofIndexedDuck
from grid_check import WORLDS,compare
from motor_sync import first_touch
from refresh import STARTS
from scenario import ROOT

STEPS = (.0025,.00125)


def read(name):
    with (ROOT/'results'/name).open() as f:
        return list(csv.DictReader(f))


def baseline():
    out={}
    for r in read('refresh_trials.csv'):
        if r['sampling']=='original' and float(r['dt_ms']) in (1.25,2.5):
            out['pyramid',int(r['seed']),r['condition'],float(r['dt_ms'])] = {
                k:float(v) if k not in ('condition','sampling','sha256','first_two') and v else v
                for k,v in r.items()}
    assert len(out)==18
    return out


def evaluate(records):
    gates,effects=[],[]
    for cone in ('pyramid','ellipse'):
        for seed in STARTS:
            for name,_ in WORLDS:
                a,b=[records[cone,seed,name,h] for h in (2.5,1.25)]
                gates.append(dict(cone=cone,seed=seed,condition=name,**compare(a,b),
                                  dy_mm=b['y_mm']-a['y_mm']))
            d,e=[records[cone,seed,'fast',h]['x_mm']-records[cone,seed,'slow',h]['x_mm']
                 for h in (2.5,1.25)]
            effects.append(dict(cone=cone,seed=seed,coarse_mm=d,fine_mm=e,
                                resolved=int(d*e>0 and min(abs(d),abs(e))>abs(d-e))))
    original={(int(r['seed']),r['condition']):r for r in read('refresh_screen.csv')
              if r['sampling']=='original'}
    for g in gates[:9]:
        old=original[g['seed'],g['condition']]
        assert int(old['decision']=='pass')==g['passed']
        assert abs(float(old['terminal_drift_mm'])-g['xy_mm'])<1e-5
    return gates,effects


def run(assets,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    trials,events=[],[]
    records=baseline()
    for h in STEPS:
        for worlds in (WORLDS[:1],WORLDS[1:]):
            x=DofIndexedDuck(assets,h,rigid=len(worlds)==1)
            assert x.m.opt.cone==mj.mjtCone.mjCONE_PYRAMIDAL
            x.m.opt.cone=mj.mjtCone.mjCONE_ELLIPTIC
            for seed in STARTS:
                paths={}
                for name,tau in worlds:
                    x.reset(seed=seed,tau=tau)
                    tr=paths[name]=x.advance(6,120)
                    assert len(x.audit)==480 and x.m.opt.cone==mj.mjtCone.mjCONE_ELLIPTIC
                    rows,contacts=[],[]
                    record(name,x,tr,0.,rows,contacts)
                    row=rows[0]
                    original=records['pyramid',seed,name,1000*h]
                    shift=np.hypot(*[row[k]-original[k] for k in ('x_mm','y_mm')])
                    records['ellipse',seed,name,1000*h]=row
                    trials.append(dict(seed=seed,**row,model_shift_mm=shift))
                    events.extend(dict(seed=seed,**c) for c in contacts)
                for name,tau in reversed(worlds):
                    x.reset(seed=seed,tau=tau)
                    fork_test(x,paths[name])
                if len(worlds)==2:
                    n=min(map(first_touch,paths.values()))
                    assert n>0
                    for k in ('cmd','sensors'):
                        np.testing.assert_array_equal(paths['fast'][k][:n],paths['slow'][k][:n])
                print(h,len(worlds),seed,'verified',flush=True)
    gates,effects=evaluate(records)
    out.mkdir(exist_ok=True,parents=True)
    for name,rows in [('trials',trials),('events',events),('gates',gates),('effects',effects)]:
        write(out/(name+'.csv'),rows)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    run(args.assets,args.out)
