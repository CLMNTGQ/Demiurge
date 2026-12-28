"""Bound the duration of recorded policy outputs, then resume sensor feedback."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from feedback12 import (STEPS, cases, compare, continuation, digest, equal, events,
                        launch, read, supports, write)

DURATIONS = (1, 2, 5)


def worker(job):
    assets, cmd, case, native = job
    seed, arm, mass, name, ms, _ = case
    x, prefix, state = launch(assets, cmd, case, native)
    live = [continuation(x, state, native, step) for step in STEPS]
    key = dict(seed=seed, sampling=arm, mass_g=mass, surface=name, pre_ms=ms, history_ms=native*1000)
    archived = [r for r in read(f'feedback12/command{cmd}_paths.csv') if r['policy']=='live'
                and all(str(v)==r[k] for k,v in key.items())]
    assert len(archived)==2
    for i, dt in enumerate(STEPS):
        assert digest(prefix, live[i][0]) == next(r['sha256'] for r in archived if float(r['step_ms'])==dt*1000)
    np.testing.assert_array_equal(live[0][1]['policy'][0], live[1][1]['policy'][0])

    def record(pair, ticks, d):
        early, late = compare(pair,5), compare(pair,120-ms//20)
        tr = pair[1-d][0]
        hits = supports(events(tr,STEPS[1-d]))
        return dict(**key, ticks=ticks, donor_ms=1000*STEPS[d], early_xy_mm=early['xy_mm'],
                    early_torque_Nm=early['torque_max_Nm'], early_impulse_Ns=early['impulse_gap_Ns'],
                    early_up=tr['upright'][:5].min(), end_xy_mm=late['xy_mm'],
                    up=tr['upright'].min(), sides=''.join('LR'[h[2]] for h in hits),
                    sha256=digest(prefix,tr))

    out = {(0,d):record(live,0,d) for d in (0,1)}
    jobs = list(product(DURATIONS,(0,1)))
    for ticks,d in jobs:
        commands = live[d][1]['policy'][:ticks]
        equal(continuation(x,state,native,STEPS[d],commands), live[d])
        pair = live.copy()
        pair[1-d] = continuation(x,state,native,STEPS[1-d],commands)
        for k,n in [('policy', ticks), ('target',4*ticks)]:
            np.testing.assert_array_equal(pair[0][1][k][:n],pair[1][1][k][:n])
        if ticks==1:
            equal(pair[1-d], live[1-d])
        out[ticks,d] = record(pair,ticks,d)
    for ticks,d in reversed(jobs):
        repeat = continuation(x,state,native,STEPS[1-d],live[d][1]['policy'][:ticks])
        assert digest(prefix,repeat[0])==out[ticks,d]['sha256']
    return list(out.values())


def run(assets, folder, workers):
    if not __debug__:
        raise RuntimeError('Assertions required')
    folder.mkdir(exist_ok=True,parents=True)
    for cmd in (6,2):
        jobs = [(assets,cmd,c,h) for c in cases(cmd) for h in STEPS]
        assert len(jobs)==(36 if cmd==6 else 54)
        rows = []
        with ProcessPoolExecutor(max_workers=workers) as pool:
            for i,group in enumerate(pool.map(worker,jobs),1):
                rows.extend(group)
                print(cmd,i,'verified',flush=True)
        write(folder/f'command{cmd}.csv',rows)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    cli.add_argument('--workers',type=int,default=3)
    args = cli.parse_args()
    run(args.assets,args.out,args.workers)
