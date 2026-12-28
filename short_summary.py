"""Recompute the bounded-playback table from rounded per-recipient results."""
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median
import sys

KEYS = ('seed','sampling','mass_g','surface','pre_ms','history_ms')
DONORS = ('2.5','1.25')
TICKS = (0,1,2,5)


def groups(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    histories = defaultdict(dict)
    for r in rows:
        key = tuple(r[k] for k in KEYS)
        label = int(r['ticks']),r['donor_ms']
        if label in histories[key]:
            raise ValueError('Duplicate playback')
        histories[key][label] = r
    for g in histories.values():
        if set(g)!={(t,d) for d in DONORS for t in TICKS}:
            raise ValueError('Missing playback')
    return list(histories.values())


def summarize(cmd, histories, ticks):
    rows = [g[ticks,d] for g in histories for d in DONORS]
    effects = []
    for g in histories:
        live = float(g[0,DONORS[0]]['end_xy_mm'])
        terminal = [float(g[ticks,d]['end_xy_mm']) for d in DONORS]
        success = [v<=5 and float(g[ticks,d]['up'])>=.5 for v,d in zip(terminal,DONORS)]
        effects.append((max(terminal)<live,min(terminal)>live,live>5 and all(success),
                        live<=5 and not all(success),live>5))
    lower,higher,recovered,new,failed = map(sum,zip(*effects))
    def mid(k):
        return f'{median(float(r[k]) for r in rows):.10g}'
    return dict(command=cmd,ticks=ticks,histories=len(histories),paths=len(rows),
                early_xy_mm=mid('early_xy_mm'),early_torque_Nm=mid('early_torque_Nm'),
                early_impulse_Ns=mid('early_impulse_Ns'),end_xy_mm=mid('end_xy_mm'),
                lower=lower,higher=higher,mixed_or_tied=len(histories)-lower-higher,
                live_failed=failed,both_recovered=recovered,new_any=new,
                above_5=sum(float(r['end_xy_mm'])>5 for r in rows),
                early_unstable=sum(float(r['early_up'])<.5 for r in rows),
                unstable=sum(float(r['up'])<.5 for r in rows),
                missing_second=sum(len(r['sides'])<2 for r in rows),
                changed_order=sum(g[ticks,d]['sides']!=g[0,d]['sides'] for g in histories for d in DONORS))


def run(folder):
    rows = []
    for cmd in (6,2):
        data = groups(folder/f'command{cmd}.csv')
        rows.extend(summarize(cmd,data,n) for n in TICKS)
    with (folder/'summary.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f, fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__=='__main__':
    run(Path(sys.argv[1]))
