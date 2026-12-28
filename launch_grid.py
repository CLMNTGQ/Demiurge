"""Cross fine-grid settling and integration. Full original gate, both directions."""
import argparse
import csv
from pathlib import Path

import numpy as np

from crossing_check import record, same, write
from friction_index import DofIndexedDuck
from grid_check import WORLDS,compare
from refinement import STEPS,set_step
from refresh import STARTS
from scenario import ROOT

FINE = STEPS[2:]


def summarize(records):
    gates,drifts = [],[]
    for seed in STARTS:
        for fixed in ('settle','walk'):
            for h in FINE:
                key = dict(seed=seed,fixed=fixed,fixed_ms=1000*h)
                xy = {}
                for name,_ in WORLDS:
                    a,b = [records[seed,name,h,g] if fixed=='settle' else records[seed,name,g,h]
                           for g in FINE]
                    gates.append(dict(**key,condition=name,**compare(a,b)))
                    xy[name] = np.array([b[k]-a[k] for k in ('x_mm','y_mm')])
                row = key.copy()
                for tag,vec in (('mean',(xy['fast']+xy['slow'])/2),
                                ('delta',xy['fast']-xy['slow']),('rigid',xy['rigid'])):
                    row.update({tag+'_x_mm':vec[0],tag+'_y_mm':vec[1],tag+'_mm':np.linalg.norm(vec)})
                drifts.append(row)
    return gates,drifts


def run(assets,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    with (ROOT/'results/grid/runs.csv').open() as f:
        baseline = {(int(r['seed']),r['condition'],float(r['dt_ms'])):r['sha256']
                    for r in csv.DictReader(f)}
    records={}
    for rigid in (True,False):
        x=DofIndexedDuck(assets,dt=STEPS[0],rigid=rigid)
        for seed in STARTS:
            for h in FINE:
                for name,tau in (WORLDS[:1] if rigid else WORLDS[1:]):
                    x.m.opt.timestep=x.dt=h
                    x.substeps=round(.005/h)
                    x.reset(seed=seed,tau=tau)
                    launch=x.snapshot()
                    paths={}
                    for g in FINE+FINE[::-1]:
                        x.restore(launch)
                        set_step(x,g)
                        np.testing.assert_array_equal(x.d.qvel,launch['data'].qvel)
                        np.testing.assert_array_equal(x.d.qpos,launch['data'].qpos)
                        tr=x.advance(6,120)
                        if g in paths:
                            same(tr,paths[g])
                            continue
                        paths[g]=tr
                        rows=[]
                        record(name,x,tr,0.,rows,[])
                        if g==h:
                            assert rows[0]['sha256']==baseline[seed,name,1000*h]
                        records[seed,name,h,g]=dict(seed=seed,settle_ms=h*1000,**rows[0])
                    print(name,seed,h,'verified',flush=True)
    gates,drifts=summarize(records)
    out.mkdir(exist_ok=True,parents=True)
    write(out/'runs.csv',list(records.values()))
    write(out/'gates.csv',gates)
    write(out/'drifts.csv',drifts)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args=cli.parse_args()
    run(args.assets,args.out)
