"""Recompute engineering summaries from path and pair tables, without a simulator."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median, mean

POLICIES = ('live', 'coarse', 'fine')


def grouped(folder, cmd, table):
    groups=defaultdict(list)
    with (folder/f'command{cmd}_{table}.csv').open() as f:
        for r in csv.DictReader(f):
            key=tuple(r[k] for k in ('seed','sampling','mass_g','surface','pre_ms','history_ms'))
            groups[key].append(r)
    return groups


def summarize(folder, cmd):
    paths=grouped(folder,cmd,'paths')
    pairs=grouped(folder,cmd,'pairs')
    assert set(paths)==set(pairs)
    for event in ('second','end'):
        matched={k:{r['policy']:r for r in rows if r['event']==event} for k,rows in pairs.items()}
        complete={k:m for k,m in matched.items() if m}
        assert all(set(m)==set(POLICIES) for m in complete.values())
        for label in POLICIES:
            arm=[r for rows in paths.values() for r in rows if r['policy']==label]
            assert len(arm)==2*len(paths)
            rows=[m[label] for m in complete.values()]
            gaps=[float(r['xy_mm']) for r in rows]
            by_seed=defaultdict(list)
            for k,m in complete.items():
                by_seed[k[0]].append(float(m['live']['xy_mm'])-float(m[label]['xy_mm']))
            changes=[mean(v) for v in by_seed.values()]
            metrics={k+'_median':median(float(r[k]) for r in rows)
                     for k in ('xy_mm','peak_xy_mm','policy_max','target_max_rad',
                               'torque_max_Nm','impulse_gap_Ns')}
            yield dict(command=cmd,event=event,policy=label,histories=len(paths),
                       measured=len(rows),above_5=sum(d>5 for d in gaps),
                       max_gap_mm=max(gaps),**metrics,
                       min_seed_live_minus_arm_mm=min(changes),
                       max_seed_live_minus_arm_mm=max(changes),
                       full_suffix_below_alignment=sum(float(r['min_alignment'])<.5 for r in arm),
                       missing_second=sum(not r['second_ms'] for r in arm),
                       order_changes=sum(len({r['sides'] for r in values if r['policy']==label})>1
                                         for values in paths.values()))


def run(folder):
    rows=[row for cmd in (6,2) for row in summarize(folder,cmd)]
    with (folder/'summary.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:f'{v:.10g}' if isinstance(v,float) else v for k,v in row.items()})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    run(parser.parse_args().folder)
