"""Recompute the policy playback comparisons from archived engineering results."""
import csv
import math
from collections import defaultdict
from pathlib import Path
import unittest

DATA = Path(__file__).resolve().parent/'results'
MODES = ('live','coarse','fine')
STEPS = ('2.5','1.25')


def read(name):
    with (DATA/name).open() as f:
        return list(csv.DictReader(f))


def group(command, suffix):
    result = defaultdict(list)
    for row in read(f'feedback12/command{command}_{suffix}.csv'):
        key = tuple(row[k] for k in ('seed','sampling','mass_g','surface','pre_ms','history_ms'))
        result[key].append(row)
    return result


class Feedback(unittest.TestCase):
    def test_histories_and_own_step(self):
        for command, n in [(6,36),(2,54)]:
            paths=group(command,'paths')
            self.assertEqual(len(paths),n)
            for key,rows in paths.items():
                self.assertEqual(len(rows),6)
                mapping={(r['policy'],r['step_ms']):r for r in rows}
                self.assertEqual(set(mapping),{(p,s) for p in MODES for s in STEPS})
                for p,s in zip(MODES[1:],STEPS,strict=True):
                    self.assertEqual(dict(mapping[p,s],policy='live'),mapping['live',s])
                for r in rows:
                    self.assertEqual(len(r['sha256']),64)
                    self.assertEqual(bool(r['second_ms']),len(r['sides'])==2)
                    if r['second_ms']:
                        self.assertTrue(int(key[4])<=float(r['second_ms'])<2400)
                    self.assertTrue(-1<=float(r['min_alignment'])<=1)

    def test_native_archives(self):
        paths=group(6,'paths')
        for r in read('restart_paths.csv'):
            key=(r['seed'],r['sampling'],'67.5',r['condition'],r['pre_ms'],r['history_ms'])
            live=next(t for t in paths[key] if t['policy']=='live' and t['step_ms']==r['continuation_ms'])
            self.assertEqual(live['sha256'],r['sha256'])
            self.assertEqual(live['sides'],r['sides'])
            self.assertEqual(live['second_ms'],r['second_ms'])
        reference=group(2,'paths')
        matched=set()
        for seed in ('20261222','62027101','62027102'):
            rows=read(f'phases/excitation_{seed}_walks.csv')
            for r in rows:
                if r['command']!='2':
                    continue
                pre=min(int(t['touch_bin_end_ms']) for t in rows if t['command']=='2'
                        and t['mass_g']==r['mass_g'] and t['floor']==r['floor'])-20
                key=(seed,'original',r['mass_g'],r['floor'],str(pre),r['dt_ms'])
                live=next(t for t in reference[key] if t['policy']=='live' and t['step_ms']==r['dt_ms'])
                self.assertEqual(live['sha256'],r['trace_sha256'])
                matched.add(key)
        self.assertEqual(matched,set(reference))

    def test_gaps_and_clocks(self):
        for cmd in (6,2):
            paths=group(cmd,'paths')
            pairs=group(cmd,'pairs')
            self.assertEqual(set(paths),set(pairs))
            for key,rows in paths.items():
                events={'end':2400}
                if all(r['second_ms'] for r in rows):
                    events['second']=20*(1+int(max(float(r['second_ms']) for r in rows)//20))
                self.assertEqual(len(pairs[key]),3*len(events))
                self.assertEqual({(r['event'],r['policy']) for r in pairs[key]},
                                 {(e,p) for e in events for p in MODES})
                for pair in pairs[key]:
                    event,label=pair['event'],pair['policy']
                    self.assertEqual(int(pair['ms']),events[event])
                    if label!='live':
                        self.assertEqual(float(pair['policy_max']),0.)
                        self.assertEqual(float(pair['target_max_rad']),0.)
                    for col in ('torque_max_Nm','impulse_gap_Ns'):
                        self.assertGreaterEqual(float(pair[col]),0.)
                    a,b=[r for r in rows if r['policy']==label]
                    columns=[event+'_'+c+'_mm' for c in 'xy']
                    distance=math.hypot(*(float(a[c])-float(b[c]) for c in columns))
                    self.assertAlmostEqual(distance,float(pair['xy_mm']),delta=1e-6)
                    self.assertGreaterEqual(float(pair['peak_xy_mm']),float(pair['xy_mm']))

    def test_summary_from_coordinates(self):
        from statistics import mean,median
        summary=read('feedback12/summary.csv')
        self.assertEqual(len(summary),12)
        for row in summary:
            cmd,mode,event=int(row['command']),row['policy'],row['event']
            paths=group(cmd,'paths')
            def distance(records,policy):
                a,b=[r for r in records if r['policy']==policy]
                return math.hypot(*(float(a[event+'_'+k+'_mm'])-float(b[event+'_'+k+'_mm']) for k in 'xy'))
            measured={k:v for k,v in paths.items() if event=='end' or all(r['second_ms'] for r in v)}
            self.assertEqual(int(row['measured']),len(measured))
            gaps=[distance(v,mode) for v in measured.values()]
            self.assertEqual(sum(d>5 for d in gaps),int(row['above_5']))
            self.assertAlmostEqual(median(gaps),float(row['xy_mm_median']),delta=1e-6)
            self.assertAlmostEqual(max(gaps),float(row['max_gap_mm']),delta=1e-6)
            deltas=defaultdict(list)
            for k,v in measured.items():
                deltas[k[0]].append(distance(v,'live')-distance(v,mode))
            self.assertEqual(len(deltas),3)
            for label,func in (('min',min),('max',max)):
                self.assertAlmostEqual(func(map(mean,deltas.values())),float(row[label+'_seed_live_minus_arm_mm']),delta=1e-6)
            arm=[r for v in paths.values() for r in v if r['policy']==mode]
            self.assertEqual(int(row['missing_second']),sum(not r['second_ms'] for r in arm))
            self.assertEqual(int(row['full_suffix_below_alignment']),sum(float(r['min_alignment'])<.5 for r in arm))
