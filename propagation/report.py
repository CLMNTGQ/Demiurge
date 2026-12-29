"""Summarize every scheduled branch, including missing events and failed comparisons."""
import csv
import hashlib
import json
from itertools import product
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, rows):
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: format(v,'.12g') if isinstance(v,float) else v for k,v in row.items()})


def key(row):
    return tuple(row[k] for k in ('seed','plate','dt_ms','command','start_ms'))


def summarize(paths, signals):
    meta = {key(r):r for r in paths}
    end = {key(r):r for r in signals if r['end_ms']==2400}
    assert len(meta)==len(end)==len(paths)==828 and meta.keys()==end.keys()
    assert len({(*key(r),r['end_ms']) for r in signals})==len(signals)==3312
    selected = [k for k in end if k[-1]>=0]
    assert len(selected)==756
    with (ROOT/'results/local14/paths.csv').open() as f:
        base={(int(r['seed']),r['plate'],float(r['dt_ms']),int(r['command'])):float(r['x_mm'])
              for r in csv.DictReader(f)}
    pairs, groups = [], []
    for k in sorted(selected):
        seed,plate,h,cmd,t = k
        if plate=='fast':
            a,b = (end[seed,p,h,cmd,t]['dy_mm'] for p in ('fast','slow'))
            # Exploratory check. x uses the archived native endpoints at their published precision.
            x0=base[seed,'fast',h,cmd]-base[seed,'slow',h,cmd]
            dx=end[seed,'fast',h,cmd,t]['dx_mm']-end[seed,'slow',h,cmd,t]['dx_mm']
            pairs.append(dict(seed=seed,dt_ms=h,command=cmd,start_ms=t,
                              mean_dy_mm=(a+b)/2, fast_minus_slow_dy_mm=a-b,
                              native_plate_x_mm=x0, altered_plate_x_mm=x0+dx,
                              shift_plate_x_mm=dx, strict_flip_x=int(x0*(x0+dx)<0)))
    for seed,cmd,h in product(sorted({k[0] for k in meta}),(2,5,6),(.625,.3125)):
        cases = [k for k in selected if k[0]==seed and k[3]==cmd and k[2]==h]
        assert len(cases)==42
        xy = [end[k]['xy_mm'] for k in cases]
        groups.append(dict(seed=seed,command=cmd,dt_ms=h,branches=len(xy),
                xy_above_5=sum(v>5 for v in xy), median_xy_mm=median(xy),max_xy_mm=max(xy),
                at_launch_above_5=sum(end[k]['xy_mm']>5 for k in cases if k[-1]==0),
                order_changed=sum(end[k]['order']!=end[k]['ref_order'] for k in cases),
                missing_second=sum(meta[k]['second_ms'] is None for k in cases),
                touch=sum(meta[k]['touch_ms'] is not None for k in cases),
                below_alignment=sum(meta[k]['alignment']<.5 for k in cases)))
    return pairs, groups


def save(out, paths, signals):
    from crossing_assets import SOURCES
    pairs, groups = summarize(paths,signals)
    out.mkdir(exist_ok=True,parents=True)
    tables = dict(pairs=pairs,groups=groups)
    for cmd in (2,5,6):
        for name,rows in [('paths',paths),('samples',signals)]:
            tables[f'{name}_{cmd}'] = [r for r in rows if r['command']==cmd]
    for name,rows in tables.items():
        write(out/(name+'.csv'),rows)
    files = ('propagation/DESIGN.md','propagation/walk.py','propagation/report.py',
             'crossing.py','crossing_check.py','crossing_assets.py','friction_index.py',
             'bench.py','local14.py','environment.yaml','requirements-crossing.txt','requirements.txt',
             'results/local14/paths.csv','results/launch_grid/runs.csv','results/refresh_screen.csv')
    manifest = dict(schema='demiurge/interval-propagation-1', access='engineering only',
                    starts=sorted({r['seed'] for r in paths}), reset='native settlement, complete clone per branch',
                    arms_ms={'-2':'native','-1':'full alternate','0..400':'single switch every 20 ms, one per branch'},
                    payload_g=67.5, plates_tau_s={'fast':.08,'slow':.8}, commands=[2,5,6],
                    clocks=dict(policy_hz=50,motor_hz=200,steps_ms=[.625,.3125],end_ms=2400),
                    public='120 post-update readings of 20 components, replay checks only',
                    delay='seeded at reset, retained through settlement, lag in 3..6 motor updates',
                    displacement='altered minus native, launch frame, mm', paths=len(paths),
                    native_hash_matches=36, switched=sum(r['branches'] for r in groups),
                    switched_above_5=int(sum(r['xy_above_5'] for r in groups)),
                    assets={name:v[1] for name,v in SOURCES.items()},
                    inputs={f:digest(ROOT/f) for f in files},
                    outputs={name+'.csv':digest(out/(name+'.csv')) for name in tables})
    (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
