"""Numerical audit of existing engineering references. No new simulation or predictions."""
import argparse
import csv
import math
from itertools import combinations, product
from pathlib import Path

STARTS = (20261222,62027101,62027102)
LOADS = (0,35,95)


def status(a,b):
    if a==0 and b==0:
        return 'zero'
    if a*b>0 and min(abs(a),abs(b))>abs(a-b):
        return 'positive' if a>0 else 'negative'
    return 'unresolved'


def evaluate(folder):
    for seed in STARTS:
        with (folder/f'excitation_{seed}_walks.csv').open() as f:
            full = list(csv.DictReader(f))
        raw={(int(r['command']),int(r['mass_g']),r['floor'],float(r['dt_ms'])):
             (float(r['x_mm']),float(r['y_mm'])) for r in full if r['floor'] in ('fast','slow')}
        expected = set(product((5,2,6),LOADS,('fast','slow'),(2.5,1.25)))
        if raw.keys()!=expected or len(full)!=54:
            raise ValueError('Missing reference paths')
        for action in (5,2,6):
            def effect(m,h):
                return raw[action,m,'fast',h][0]-raw[action,m,'slow',h][0]
            for masses in [(m,) for m in LOADS]+list(combinations(LOADS,2)):
                a,b = [effect(masses[-1],h)-(effect(masses[0],h) if len(masses)>1 else 0)
                       for h in (2.5,1.25)]
                drift = [math.dist(raw[action,m,s,2.5],raw[action,m,s,1.25])
                         for m,s in product(masses,('fast','slow'))]
                yield dict(seed=seed,command=action,lighter_g=masses[0] if len(masses)>1 else '',
                           payload_g=masses[-1],coarse_mm=a,fine_mm=b,change_mm=abs(a-b),
                           max_xy_drift_mm=max(drift),paths_over_5=sum(v>5 for v in drift),
                           status=status(a,b))


def write(folder,output):
    rows = list(evaluate(folder))
    with output.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:f'{v:.10g}' if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    write(Path(__file__).resolve().parent/'results/phases',cli.parse_args().output)
