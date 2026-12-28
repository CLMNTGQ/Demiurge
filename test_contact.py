"""Audit the recorded phase, impulse and reference results without simulator assets."""
import csv
from itertools import product
import math
from pathlib import Path
import unittest

import yaml
from scenario import validate

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'results/phases'
STARTS = (20261222,62027101,62027102)


def read(name):
    with (DATA/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def distance(a,b):
    return math.hypot(*(float(a[k])-float(b[k]) for k in ('x_mm','y_mm')))


class Contact(unittest.TestCase):
    def test_scenes(self):
        spec = yaml.safe_load((ROOT/'scenarios/linear.yaml').read_text())
        validate(spec)
        with self.assertRaises(ValueError):
            validate(dict(spec,schema='demiurge/scenario-1'))
        for fields in [dict(tau_s=.08),dict(linear_stiffness_N_m=1100),dict(rest_s=.1)]:
            with self.assertRaises(ValueError):
                validate(dict(spec,surfaces=[dict(spec['surfaces'][0],**fields)]))
        forces=read('linear_forces')
        self.assertEqual(len(forces),18)
        for t in forces:
            self.assertAlmostEqual(float(t['spring_N']),-int(t['compression_mm'])*int(t['k_N_m'])/1000)
        clocks=read('linear_clocks')
        self.assertEqual(len(clocks),6)
        for k in ('900','1100','1500'):
            a,b=[t for t in clocks if t['k_N_m']==k]
            self.assertGreater(distance(a,b),5)
            for t in (a,b):
                self.assertEqual((t['end_ms'],t['motor_updates']),('2400','480'))

    def test_impulses(self):
        gaps,rows=read('impulse_gaps'),read('impulses')
        self.assertEqual((len(gaps),len(rows)),(48,288))
        def cell(r):
            return tuple(r[k] for k in ('seed','sampling','target','native_ms','start_ms'))
        with (DATA.parent/'window.csv').open() as f:
            old={cell(r):r for r in csv.DictReader(f)}
        self.assertEqual(set(map(cell,gaps)),set(old))
        for g in gaps:
            for mode in ('native','normal','no_right'):
                a,b=[r for r in rows if cell(g)==cell(r) and r['mode']==mode]
                self.assertEqual({a['replay_ms'],b['replay_ms']},{'1.25','2.5'})
                for r in (a,b):
                    if mode!='native':
                        self.assertTrue(all(float(r['right_tangent_'+u+'_Ns'])==0 for u in 'xyz'))
                    if mode=='no_right':
                        self.assertEqual(float(r['right_Ns']),0.)
                v=math.sqrt(sum((float(a['v'+u+'_mm_s'])-float(b['v'+u+'_mm_s']))**2 for u in 'xyz'))
                self.assertAlmostEqual(v,float(g[mode+'_mm_s']),delta=1e-6)
                if mode!='normal':
                    self.assertEqual(old[cell(g)][mode+'_mm_s'],g[mode+'_mm_s'])

    def test_phases(self):
        for arm in ('original','refresh'):
            paths=read(arm+'_curves')
            summaries=read(arm+'_phases')
            self.assertEqual((len(paths),len(summaries)),(1080,9))
            for s in summaries:
                p=[r for r in paths if r['seed']==s['seed'] and r['condition']==s['condition']]
                self.assertEqual([int(r['ms']) for r in p],list(range(20,2401,20)))
                i=int(s['pre_ms'])//20
                self.assertEqual(p[i-1]['xy_mm'],s['pre_mm'])
                self.assertEqual(p[-1]['xy_mm'],s['endpoint_mm'])
                self.assertEqual(max(float(r['xy_mm']) for r in p[:i]),float(s['max_pre_mm']))
                for step in ('coarse','fine'):
                    for side in 'LR':
                        self.assertEqual(float(p[i-1][step+'_plate_'+side]),0.)
                first=next((r['ms'] for r in p if float(r['xy_mm'])>5),'')
                self.assertEqual(first,s['first_over_ms'])

    def test_windows(self):
        for arm,win in product(('original','refresh'),('native','contact','adjacent')):
            trials=read(arm+'_'+win+'_trials')
            gates=read(arm+'_'+win+'_screen')
            self.assertEqual((len(trials),len(gates)),(18,9))
            for g in gates:
                a,b=[r for r in trials if r['seed']==g['seed'] and r['condition']==g['condition']]
                self.assertEqual({a['dt_ms'],b['dt_ms']},{'1.25','2.5'})
                for t in (a,b):
                    self.assertEqual(int(t['motor_updates']),480)
                    self.assertEqual(int(t['physics_steps']),(2400 if win=='native' else 2410)/float(t['dt_ms']))
                drift=distance(a,b)
                self.assertAlmostEqual(drift,float(g['terminal_drift_mm']),delta=1e-6)
                def delta(k):
                    return abs(float(a[k])-float(b[k]))
                passed=(len(a['first_two'])==2 and a['first_two']==b['first_two']
                        and max(delta('first_ms'),delta('second_ms'))<=20
                        and delta('peak_z_mm')<=.5 and drift<=5
                        and min(float(t['alignment']) for t in (a,b))>=.5)
                self.assertEqual(passed,g['decision']=='pass')

    def test_reference(self):
        for seed in STARTS:
            prefix=f'excitation_{seed}_'
            walks,pairs,sensors=[read(prefix+n) for n in ('walks','pairs','sensors')]
            self.assertEqual((len(walks),len(pairs),len(sensors)),(54,27,18))
            for r in pairs:
                a,b=[t for t in walks if all(t[k]==r[k] for k in ('mass_g','floor','command'))]
                self.assertEqual({a['dt_ms'],b['dt_ms']},{'2.5','1.25'})
                for t in (a,b):
                    self.assertEqual(bool(t['touch_bin_end_ms']), t['command']!='5')
                    self.assertEqual(bool(t['sides']), t['command']!='5')
                drift=distance(a,b)
                self.assertAlmostEqual(drift,float(r['drift_mm']),delta=1e-6)
                self.assertEqual(int(r['above_5']),int(drift>5))
            for s in sensors:
                self.assertEqual(int(s['different_ticks'])==0,s['command']=='5')
                if s['command']=='2':
                    self.assertIn(s['first_difference_ms'],('440','460'))

    def test_paired_restart(self):
        def table(name):
            with (DATA.parent/name).open() as f:
                return list(csv.DictReader(f))
        rows,paths=table('restart.csv'),table('restart_paths.csv')
        self.assertEqual(len(paths),72)
        self.assertEqual(sum(r['event']=='end' for r in rows),18)
        def key(r):
            return r['seed'],r['sampling'],r['condition']
        for r in rows:
            group=[p for p in paths if key(p)==key(r)]
            self.assertEqual(len(group),4)
            self.assertEqual({(p['history_ms'],p['continuation_ms']) for p in group},
                             set(product(('2.5','1.25'),repeat=2)))
            t=r['event']
            xy={ (p['history_ms'],p['continuation_ms']):[float(p[t+'_'+a+'_mm']) for a in 'xy']
                 for p in group }
            cc,cf,fc,ff=[xy[a,b] for a,b in product(('2.5','1.25'),repeat=2)]
            for a,b,label in [(cc,ff,'native'),(cc,cf,'after_coarse_history'),(fc,ff,'after_fine_history'),
                              (cc,fc,'history_at_coarse'),(cf,ff,'history_at_fine')]:
                self.assertAlmostEqual(math.dist(a,b),float(r[label+'_mm']),delta=1e-6)
            d=math.hypot(*(a+b-c-d for a,b,c,d in zip(cc,ff,cf,fc,strict=True)))
            self.assertAlmostEqual(d,float(r['interaction_mm']),delta=1e-6)
            if t=='second':
                self.assertEqual(int(r['ms']),20*(1+int(max(float(p['second_ms']) for p in group)//20)))
            for p in group:
                if p['history_ms']==p['continuation_ms']:
                    native=read(p['sampling']+'_native_trials')
                    h=next(z['sha256'] for z in native if key(z)==key(p) and z['dt_ms']==p['history_ms'])
                    self.assertEqual(p['sha256'],h)
