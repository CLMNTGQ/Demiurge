"""Isolated guide runs for the controlled link check."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
import json

from oscillator import CASES,ROOT,STEPS,TIMES,TOL_MM,digest,maxgap,native,reference,write

GRID=tuple(product((.30,.45,.60),(70.,95.,120.)))
CENTER=(.45,95.)
PANEL=[(i,c) for i,c in enumerate(CASES) if c[0]==3]


def evaluate(setting):
    runs={(i,h):native(case,h,*setting) for i,case in PANEL for h in STEPS}
    for (i,h),r in reversed(runs.items()):
        other=native(CASES[i],h,*setting)
        if not (r[0].tobytes()==other[0].tobytes() and r[1].tobytes()==other[1].tobytes()
                and r[2:]==other[2:]):
            raise RuntimeError(f'Replay mismatch {setting} {i} {h}')
    rows,samples,central=[],[],[]
    for i,case in PANEL:
        ref=reference(case,*setting)
        paths=[runs[i,h] for h in STEPS]
        x=[p[1] for p in paths]
        gap=maxgap(ref,x[2])
        adjacent=maxgap(x[1],x[2])
        clock=max(p[2] for p in paths)
        invariant=max(p[3] for p in paths)
        warnings=sum(p[4] for p in paths)
        passed=(gap<=TOL_MM and adjacent<=TOL_MM and clock<1e-9 and invariant<1e-10 and warnings==0)
        keys=dict(secondary_kg=setting[0],link_N_m=setting[1],id=i)
        rows.append(dict(**keys,h125_error_mm=gap,fine_pair_mm=adjacent,clock_s=clock,
                         invariant_m=invariant,warnings=warnings,passed=int(passed)))
        for j,t in enumerate(TIMES):
            samples.append(dict(**keys,ms=t,h125_mm=x[2][j]))
            if setting==CENTER:
                central.append(dict(id=i,ms=t,reference_mm=ref[j],h500_mm=x[0][j],
                                    h250_mm=x[1][j],h125_mm=x[2][j]))
    return rows,samples,central


def run(out):
    out.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=3) as pool:
        blocks=list(pool.map(evaluate,GRID))
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'center.csv'
        write(path,blocks[GRID.index(CENTER)][2])
        data=(ROOT/'results/samples.csv').read_bytes().splitlines(keepends=True)
        if path.read_bytes()!=data[0]+b''.join(data[-len(PANEL)*len(TIMES):]):
            raise RuntimeError('Central case changed')
    rows=[r for block in blocks for r in block[0]]
    write(out/'checks.csv',rows)
    write(out/'samples.csv',[r for block in blocks for r in block[1]])
    passed=sum(r['passed'] for r in rows)
    manifest=dict(schema='demiurge/oscillator-1/coupling',cases=len(rows),passed=passed,
                  reversed_runs=len(rows)*len(STEPS),center_reproduced=True,
                  inputs={s:digest(ROOT/s) for s in ('COUPLING.md','coupling.py','oscillator.py','results/cases.csv','results/samples.csv')},
                  outputs={s:digest(out/s) for s in ('checks.csv','samples.csv')})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    print(passed,'of',len(rows),'coupled cases passed')
    if passed!=len(rows):
        raise RuntimeError('Coupling screen failed')


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('out',type=Path)
    run(cli.parse_args().out)
