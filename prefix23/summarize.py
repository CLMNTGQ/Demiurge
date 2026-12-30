"""Aggregate recorded deviations without the simulator or learned policy."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from math import hypot, isclose
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KEY = ('seed','plate','dt_ms','command')


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def write(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:format(v,'.12g') if isinstance(v,float) else v for k,v in row.items()})


def paired(samples):
    pairs=defaultdict(dict)
    for r in samples:
        key=tuple(r[k] for k in (*KEY,'end_ms'))
        d=hypot(float(r['dx_mm']),float(r['dy_mm']))
        if not isclose(d,float(r['xy_mm']),abs_tol=1e-10,rel_tol=1e-10):
            raise ValueError('Inconsistent XY norm')
        if r['arm'] in pairs[key]:
            raise ValueError('Nonunique observation')
        pairs[key][r['arm']]=d
    if len(pairs)!=144:
        raise ValueError('Incomplete time series')
    rows=[]
    for key,arms in pairs.items():
        a,b = arms['live'],arms['prefix']
        result = ('both' if b>5 else 'live_only') if a>5 else ('prefix_only' if b>5 else 'neither')
        rows.append(dict(**dict(zip((*KEY,'end_ms'),key)),live_mm=a,prefix_mm=b,
                         prefix_minus_live_mm=b-a,above_5_mm=result))
    return rows


def summary(rows):
    for ms in ('20','100','400','2400'):
        timed=[r for r in rows if r['end_ms']==ms]
        for field in ('all','seed','command','dt_ms','plate'):
            for value in (['all'] if field=='all' else sorted({r[field] for r in timed})):
                group=[r for r in timed if field=='all' or r[field]==value]
                counts={name:sum(r['above_5_mm']==name for r in group)
                        for name in ('both','live_only','prefix_only','neither')}
                metrics={}
                for arm in ('live','prefix'):
                    x=[r[arm+'_mm'] for r in group]
                    metrics[arm+'_median_mm']=median(x)
                    metrics[arm+'_max_mm']=max(x)
                yield dict(end_ms=ms,field=field,value=value,n=len(group),**counts,
                           prefix_smaller=sum(r['prefix_mm']<r['live_mm'] for r in group),**metrics)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plate_shifts(samples):
    """Post hoc check of the change in fast-minus-slow forward displacement."""
    def key(r):
        return r['seed'], r['dt_ms'], r['command']

    native = {(key(r), r['plate']): float(r['x_mm'])
              for r in read(ROOT/'results/local14/paths.csv')}
    dx = {(key(r), r['plate'], r['arm']): float(r['dx_mm'])
          for r in samples if r['end_ms'] == '2400'}
    rows = []
    for k in sorted({k for k, plate in native}):
        base = native[k, 'fast'] - native[k, 'slow']
        for arm in ('live', 'prefix'):
            shift = dx[k, 'fast', arm] - dx[k, 'slow', arm]
            rows.append(dict(seed=k[0], dt_ms=k[1], command=k[2], arm=arm,
                             native_mm=base, shift_mm=shift, switched_mm=base+shift,
                             strict_flip=int(base*(base+shift) < 0)))
    if len(rows) != 36:
        raise ValueError('Missing paired plate contrasts')
    return rows


def run(folder):
    samples=read(folder/'samples.csv')
    pairs=paired(samples)
    write(folder/'paired.csv',pairs)
    write(folder/'summary.csv',list(summary(pairs)))
    write(folder/'plate_shifts.csv',plate_shifts(samples))
    reference=ROOT/'propagation/results/manifest.json'
    baseline=json.loads(reference.read_text())
    for filename, sha in baseline['inputs'].items():
        if digest(ROOT/filename) != sha:
            raise ValueError(f'Baseline input changed: {filename}')
    files=['prefix23/DESIGN.md','prefix23/replay.py','prefix23/summarize.py',
           'propagation/results/manifest.json','propagation/walk.py','results/local14/paths.csv']
    files+=['propagation/results/paths_'+str(c)+'.csv' for c in (2,5,6)]
    meta=dict(schema='demiurge/early-feedback-1',baseline='9fa3f3936d46c455c6e6b1a3af5bc3e4a98a69e9',
              baseline_schema=baseline['schema'],assets=baseline['assets'],access='evaluator only',
              starts=baseline['starts'],commands=baseline['commands'],clocks=baseline['clocks'],
              delay=baseline['delay'],payload_g=baseline['payload_g'],plates_tau_s=baseline['plates_tau_s'],
              arms=['native','copy','live','prefix'],prefix_times_ms=[0,20,40,60,80],resume_ms=100,
              switch='live and prefix use the other grid on [0,5) ms only',
              counts=dict(paths=144,quartets=36,observations=288),
              lineage='same settled launch in each matched quartet, exposed starts only',
              signals='20 components at 50 Hz from each branch, no public observations exported',
              displacement='switched minus native with matching policy schedule in launch frame, mm',
              post_hoc='plate_shifts.csv uses fast minus slow forward displacement at 2400 ms',
              inputs={p:digest(ROOT/p) for p in files},
              outputs={name:digest(folder/name) for name in
                       ('paths.csv','samples.csv','paired.csv','summary.csv','plate_shifts.csv')})
    (folder/'manifest.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('folder',type=Path)
    run(cli.parse_args().folder)
