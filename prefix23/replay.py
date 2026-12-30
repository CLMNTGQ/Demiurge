"""Inject the five matching native actions while leaving BAM, contacts and plate state live."""
import argparse
import csv
import hashlib
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / 'propagation'))
from walk import (ACTIONS, FINE, NATIVE, STARTS, SURFACES, DofIndexedDuck,
                  compare, configure, run_walk)

PREFIX = 5


def trajectory(robot, launch, h, cmd, when, donor=None):
    original = robot.p.infer
    actions = []

    def next_action():
        i = len(actions)
        if donor is not None and i < PREFIX:
            action = donor[i].copy()
            robot.p.last_action = action.copy()
        else:
            if donor is not None and i == PREFIX:
                np.testing.assert_array_equal(robot.p.last_action, donor[PREFIX-1])
            action = original()
        actions.append(action.copy())
        return action

    robot.p.infer = next_action
    try:
        path = run_walk(robot, launch, h, cmd, when)
    finally:
        robot.p.infer = original
    path['policy'] = np.stack(actions)
    assert path['policy'].shape == (120, 14) and np.isfinite(path['policy']).all()
    assert path['alignment'] >= .5 and path['touch']*.3125 > 100.
    return path


def verify(native, changed, copy, replayed, expected):
    assert native['sha'] == expected[NATIVE] and changed['sha'] == expected[0]
    assert copy['sha'] == native['sha']
    for k in ('policy', 'target', 'torque', 'obs', 'xy', 'vy'):
        np.testing.assert_array_equal(copy[k], native[k])
    assert len({r['delay'] for r in (native,changed,copy,replayed)}) == 1
    np.testing.assert_array_equal(replayed['policy'][:PREFIX], native['policy'][:PREFIX])
    np.testing.assert_array_equal(replayed['target'][:4*PREFIX], native['target'][:4*PREFIX])
    np.testing.assert_array_equal(replayed['policy'][0], changed['policy'][0])
    np.testing.assert_array_equal(replayed['obs'][0], changed['obs'][0])


def describe(key, arm, base, switched, when):
    record, samples = compare(base, switched, when)
    del record['start_ms']
    gaps = abs(switched['policy']-base['policy']).max(axis=1)
    different = np.flatnonzero(gaps)
    prefix = switched['policy'][:PREFIX].astype('<f4').tobytes()
    meta = dict(**key, arm=arm, policy_first_ms=int(different[0])*20 if len(different) else None,
                prefix_sha=hashlib.sha256(prefix).hexdigest(), **record)
    rows = []
    for sample in samples:
        del sample['start_ms']
        rows.append(dict(**key, arm=arm, policy_gap=gaps[sample['end_ms']//20-1], **sample))
    return meta, rows


def group(job):
    assets, seed, h = job
    robot = DofIndexedDuck(assets)
    robot.vel = int(robot.m.joint('trunk_base_freejoint').dofadr[0])
    paths, signals, fast = [], [], {}
    for plate, tau in SURFACES:
        configure(robot, seed, tau, h)
        launch = robot.snapshot()
        for cmd in ACTIONS:
            key = dict(seed=seed, plate=plate, dt_ms=1000*h, command=cmd)
            with (ROOT / f'propagation/results/paths_{cmd}.csv').open() as f:
                expected = {int(r['start_ms']):r['sha256'] for r in csv.DictReader(f)
                            if int(r['seed']) == seed and r['plate']==plate and float(r['dt_ms'])==1000*h}
            native = trajectory(robot,launch,h,cmd,NATIVE)
            changed = trajectory(robot,launch,h,cmd,0)
            copy = trajectory(robot,launch,h,cmd,NATIVE,native['policy'])
            fixed = trajectory(robot,launch,h,cmd,0,native['policy'])
            verify(native,changed,copy,fixed,expected)
            for arm, base, path, when in [('native',native,native,NATIVE), ('live',native,changed,0),
                                          ('copy',native,copy,NATIVE), ('prefix',copy,fixed,0)]:
                if plate == 'fast':
                    fast[cmd,arm] = path['obs'], path['touch']
                else:
                    obs,touch = fast[cmd,arm]
                    n = min(touch,path['touch'])//64
                    np.testing.assert_array_equal(obs[:n],path['obs'][:n])
                meta, rows = describe(key,arm,base,path,when)
                paths.append(meta)
                if when == 0:
                    signals.extend(rows)
            print(seed,plate,h,cmd,'checked',flush=True)
    return paths,signals


def write(path, rows):
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow({k:format(v,'.12g') if isinstance(v,(float,np.floating)) else v
                             for k,v in r.items()})


def run(assets,out,workers):
    jobs = list(product([assets],STARTS,FINE))
    paths, signals = [], []
    with ProcessPoolExecutor(max_workers=workers,max_tasks_per_child=1) as pool:
        for a,b in pool.map(group,jobs):
            paths.extend(a)
            signals.extend(b)
    assert len(paths)==144 and len(signals)==288
    out.mkdir(exist_ok=True,parents=True)
    write(out/'paths.csv',paths)
    write(out/'samples.csv',signals)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('assets',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--workers',type=int,default=5)
    args = p.parse_args()
    run(args.assets,args.out,args.workers)
