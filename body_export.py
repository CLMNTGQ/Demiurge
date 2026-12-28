"""Reproducible, evaluator-only MicroDuck reference observations."""
import argparse
import csv
import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
import yaml

from crossing_assets import SOURCES
from crossing_check import same, trace_digest, write
from excitation import PLATES, REFERENCES
from refresh import STARTS
from scenario import ROOT, build_scene

COMMANDS = (5,2)
STEPS = (.0025,.00125)


def touch(trace,dt):
    indices = np.flatnonzero(trace['raw'][:,:,0])
    return int(indices[0])*dt*1000 if indices.size else None


def measure(keys, tick, values):
    return dict(**keys, tick=tick, **{f's{i}':v for i,v in enumerate(values)})


def run(assets,out):
    if not __debug__:
        raise RuntimeError('Assertions required')
    base = yaml.safe_load((ROOT/'scenarios/linear.yaml').read_text())
    out.mkdir(exist_ok=True,parents=True)
    metadata, baseline, readings = [], [], []
    engines = {}
    for seed in STARTS:
        with (ROOT/f'results/phases/excitation_{seed}_walks.csv').open() as f:
            archived = {(int(r['mass_g']), r['floor'], int(r['command']), float(r['dt_ms'])):
                        r['trace_sha256'] for r in csv.DictReader(f)}
        for mass,dt in product((0,35,95),STEPS):
            worlds = REFERENCES[0],PLATES[0]
            cfg = dict(base,seed=seed,payload_kg=mass/1000,physics_dt_s=dt,
                       surfaces=[s for _,s in worlds],prefixes=[[[a,50]] for a in COMMANDS],
                       suffixes=list(COMMANDS))
            data = {}
            for i,(name,_) in enumerate(worlds):
                # Geometry is fixed within a step and world. Reset all dynamics for each command.
                if (dt,i) not in engines:
                    engines[dt,i] = build_scene(cfg,i,assets)
                robot, defaults = engines[dt,i]
                options = dict(defaults,seed=seed,payload=mass/1000)
                for command in COMMANDS+COMMANDS[::-1]:
                    robot.reset(**options)
                    obs = robot.observe().copy()
                    tr = robot.advance(command,120)
                    h = trace_digest(tr)
                    if name=='fast' or mass==0:
                        assert h==archived[mass,name,command,1000*dt]
                    if (name,command) in data:
                        prev,start,_ = data[name,command]
                        np.testing.assert_array_equal(start,obs)
                        same(prev,tr)
                    else:
                        data[name,command] = tr,obs,h
                np.testing.assert_array_equal(data[name,2][1],data[name,5][1])
            for cmd in COMMANDS:
                keys = dict(seed=seed,payload_g=mass,command=cmd,dt_ms=dt*1000)
                rigid,launch,h = data['rigid',cmd]
                fast,other,g = data['fast',cmd]
                tf,tr = touch(fast,dt),touch(rigid,dt)
                stop = min(t for t in (tf,tr,2401) if t is not None)
                valid = rigid['tick']*20<stop
                gap = np.abs(rigid['sensors'][valid]-fast['sensors'][valid])
                metadata.append(dict(**keys,first_touch_ms=tr,fast_touch_ms=tf,
                                     checked_ticks=int(valid.sum()),start_delta_max=np.abs(launch-other).max(),
                                     mismatch_ticks=int(np.any(gap!=0,axis=1).sum()),
                                     prefix_delta_max=gap.max(),min_alignment=rigid['upright'].min(),
                                     x_mm=1000*rigid['xy'][-1,0],y_mm=1000*rigid['xy'][-1,1],
                                     rigid_sha256=h,fast_sha256=g))
                baseline.append(measure(keys,0,launch))
                readings.extend(measure(keys,t,v) for t,v in enumerate(rigid['sensors'],1))
            print(seed,mass,dt,'verified',flush=True)
    outputs = {}
    for file,rows in [('body.csv',readings),('body_start.csv',baseline),('body_meta.csv',metadata)]:
        write(out/file,rows)
        outputs[file] = hashlib.sha256((out/file).read_bytes()).hexdigest()
    files = ('body_export.py','BODY-DESIGN.md','scenarios/linear.yaml','environment.yaml',
             'crossing.py','friction_index.py','crossing_assets.py','scenario.py','requirements-crossing.txt')
    manifest = dict(schema='demiurge/body-observations-1',release=False,inputs={
        p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files},outputs=outputs,
        parent='aeb97b310b34248d8f0a59eabb95c1fab38d2e9b',seeds=list(STARTS),
        sampling='reset before command, then post-tick 50 Hz, 10 significant digits',
        groups=['gyro rad/s x3','accelerometer m/s^2 x3','relative joints rad x14'],
        frame='onboard IMU and policy joint order',motor_hz=200,split='exposed engineering only',
        policy='velstand_v10',friction='dof',commands=list(COMMANDS),ticks=120,
        lineage='independent settling with the indicated seed and load, shared across surfaces',
        assets={name:spec[1] for name,spec in SOURCES.items()},
        aperture='20 relative joint and inertial measurements, known command, post-tick only',
        evaluator_only=['seed','payload_g','dt_ms','body_meta.csv','body_start.csv'])
    (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets',type=Path)
    cli.add_argument('out',type=Path)
    args = cli.parse_args()
    run(args.assets,args.out)
