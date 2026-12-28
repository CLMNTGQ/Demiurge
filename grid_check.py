"""Refinement sensitivity of complete, independently settled rigid and plate walks."""
import argparse
import csv
import math
from pathlib import Path

import numpy as np

from crossing_check import fork_test, record, write
from friction_index import DofIndexedDuck
from motor_sync import first_touch
from refinement import STEPS
from refresh import STARTS
from scenario import ROOT

WORLDS = (('rigid',.8),('fast',.08),('slow',.8))
PAIRS = ((0,1),(1,2),(2,3),(0,3))


def compare(a,b):
    if not (a['second_support'] and b['second_support']):
        sides,shift = False,None
    else:
        sides = a['first_two']==b['first_two']
        shift = max(abs(a[k]-b[k]) for k in ('first_ms','second_ms'))
    peak = abs(a['peak_z_mm']-b['peak_z_mm'])
    xy = math.hypot(a['x_mm']-b['x_mm'],a['y_mm']-b['y_mm'])
    up = min(a['alignment'],b['alignment'])>=.5
    ok = sides and shift<=20 and peak<=.5 and xy<=5 and up
    return dict(order_ok=int(sides),shift_ms=shift,peak_delta_mm=peak,xy_mm=xy,
                upright=int(up),passed=int(ok))


def run(assets,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    with (ROOT/'results/refresh_trials.csv').open() as f:
        baseline = {(int(r['seed']),r['condition'],float(r['dt_ms'])):r['sha256']
                    for r in csv.DictReader(f) if r['sampling']=='original'}
    rows = {}
    for rigid in (True,False):
        x = DofIndexedDuck(assets,dt=STEPS[0],rigid=rigid)
        worlds = WORLDS[:1] if rigid else WORLDS[1:]
        for i,h in enumerate(STEPS):
            x.m.opt.timestep = x.dt = h
            x.substeps = round(.005/h)
            for seed in STARTS:
                paths = {}
                for name,tau in worlds:
                    x.reset(seed=seed,tau=tau)
                    tr = paths[name] = x.advance(6,120)
                    result = []
                    record(name,x,tr,0.,result,[])
                    row = result[0]
                    assert row['physics_steps']==480*x.substeps and len(x.audit)==480
                    if i<2:
                        assert row['sha256']==baseline[seed,name,1000*h]
                    rows[seed,name,i] = dict(seed=seed,**row)
                if not rigid:
                    n = min(map(first_touch,paths.values()))
                    assert n>0
                    for k in ('cmd','sensors'):
                        np.testing.assert_array_equal(paths['fast'][k][:n],paths['slow'][k][:n])
                for name,tau in reversed(worlds):
                    x.reset(seed=seed,tau=tau)
                    fork_test(x,paths[name])
                print(rigid,h,seed,'verified',flush=True)
    gates,effects = [],[]
    for i,j in PAIRS:
        for seed in STARTS:
            key = dict(seed=seed,step_ms=1000*STEPS[i],next_ms=1000*STEPS[j])
            for name,_ in WORLDS:
                gates.append(dict(**key,condition=name,**compare(rows[seed,name,i],rows[seed,name,j])))
            d,e = [rows[seed,'fast',idx]['x_mm']-rows[seed,'slow',idx]['x_mm'] for idx in (i,j)]
            effects.append(dict(**key,effect_mm=d,next_effect_mm=e,
                                resolved=int(d*e>0 and min(abs(d),abs(e))>abs(d-e))))
    out.mkdir(exist_ok=True,parents=True)
    write(out/'runs.csv',list(rows.values()))
    write(out/'gates.csv',gates)
    write(out/'effects.csv',effects)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args = cli.parse_args()
    run(args.assets,args.out)
