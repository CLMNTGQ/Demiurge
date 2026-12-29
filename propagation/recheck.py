"""Reproduce the original refresh screen in small independent processes."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from crossing import SEED
from crossing_check import fork_test, record, screen, write
from friction_index import DofIndexedDuck
from refresh import FreshDofDuck, STARTS, WORLDS, first_touch


def replay(job):
    assets,seed,arm,h = job
    cls = DofIndexedDuck if arm=='original' else FreshDofDuck
    trials,events = [],[]
    for worlds in (WORLDS[:1],WORLDS[1:]):
        x = cls(assets,dt=h,rigid=len(worlds)==1)
        traces = {}
        for name,tau in worlds:
            x.reset(seed=seed,tau=tau)
            tr = traces[name] = x.advance(6,120)
            rows = []
            record(name,x,tr,0.,rows,events)
            assert x.motor_count==len(x.audit)==480
            refreshes = getattr(x,'refreshes',0)
            assert refreshes==(360 if arm=='refresh' else 0)
            trials.append(dict(refreshes=refreshes,**rows[0]))
        for name,tau in reversed(worlds):
            x.reset(seed=seed,tau=tau)
            fork_test(x,traces[name])
        if len(worlds)==2:
            n = min(map(first_touch,traces.values()))
            assert n>0
            for key in ('cmd','sensors'):
                np.testing.assert_array_equal(traces['fast'][key][:n],traces['slow'][key][:n])
    print(seed,arm,h,flush=True)
    return trials,events


def run(assets,out,workers):
    jobs = [(assets,seed,arm,h) for seed in STARTS for arm in ('original','refresh')
            for h in ((.005,) if seed==SEED else ())+(.0025,.00125)]
    trials,events,gates = [],[],[]
    with ProcessPoolExecutor(max_workers=workers,max_tasks_per_child=1) as pool:
        for (_,seed,arm,_),(paths,contacts) in zip(jobs,pool.map(replay,jobs),strict=True):
            for target,rows in ((trials,paths),(events,contacts)):
                target.extend(dict(seed=seed,sampling=arm,**r) for r in rows)
    for seed in STARTS:
        for arm in ('original','refresh'):
            paths=[r for r in trials if r['seed']==seed and r['sampling']==arm]
            gates.extend(dict(seed=seed,sampling=arm,**r) for r in screen(paths))
    assert len(trials)==42 and len(gates)==18
    out.mkdir(exist_ok=True,parents=True)
    for name,rows in [('trials',trials),('contacts',events),('screen',gates)]:
        path=out/f'refresh_{name}.csv'
        write(path,rows)
        assert path.read_bytes()==(ROOT/'results'/path.name).read_bytes(),path.name


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    p=argparse.ArgumentParser()
    p.add_argument('assets',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--workers',type=int,default=3)
    args=p.parse_args()
    run(args.assets,args.out,args.workers)
