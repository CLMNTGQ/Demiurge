"""Recompute the body, isolated mechanical and full-grid engineering checks."""
import csv
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import tempfile
import unittest

import reference_screen as ref

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'results'
STEPS = (2.5,1.25,.625,.3125)


def read(path):
    with (DATA/path).open() as f:
        return list(csv.DictReader(f))


class BodyTests(unittest.TestCase):
    def test_hashes_and_views(self):
        manifest=json.loads((DATA/'body/manifest.json').read_text())
        self.assertIs(manifest['release'],False)
        for group,folder in [('inputs',ROOT),('outputs',DATA/'body')]:
            for p,digest in manifest[group].items():
                self.assertEqual(hashlib.sha256((folder/p).read_bytes()).hexdigest(),digest)
        expected = set(product(ref.STARTS,ref.LOADS,(5,2),STEPS[:2]))
        def key(r):
            return int(r['seed']),int(r['payload_g']),int(r['command']),float(r['dt_ms'])
        rows=read('body/body_meta.csv')
        self.assertEqual(len(rows),36)
        self.assertEqual({key(r) for r in rows},expected)
        archived = {(s,int(r['mass_g']),int(r['command']),float(r['dt_ms']),r['floor']):r['trace_sha256']
                    for s in ref.STARTS for r in read(f'phases/excitation_{s}_walks.csv')}
        for r in rows:
            self.assertEqual(r['fast_sha256'],archived[key(r)+('fast',)])
            if int(r['payload_g'])==0:
                self.assertEqual(r['rigid_sha256'],archived[key(r)+('rigid',)])
            self.assertTrue(all(float(r[k])==0 for k in ('mismatch_ticks','start_delta_max','prefix_delta_max')))
            for k in ('first_touch_ms','fast_touch_ms'):
                if r['command']=='5':
                    self.assertEqual(r[k],'')
                else:
                    self.assertGreater(float(r[k]),400)
        for file,ticks in [('body_start.csv',[0]),('body.csv',range(1,121))]:
            samples=read('body/'+file)
            self.assertEqual(len(samples),36*len(ticks))
            self.assertEqual({(key(r),int(r['tick'])) for r in samples},set(product(expected,ticks)))
            self.assertTrue(all(math.isfinite(float(r[f's{i}'])) for r in samples for i in range(20)))

    def test_reference_displacements(self):
        cases=[(0,0,'zero'),(4,2,'unresolved'),(1,-2,'unresolved'),(-5,-4,'negative'),(3,4,'positive')]
        for a,b,expected in cases:
            self.assertEqual(ref.status(a,b),expected)
        with tempfile.TemporaryDirectory() as work:
            out=Path(work)/'screen.csv'
            ref.write(DATA/'phases',out)
            self.assertEqual(out.read_bytes(),(DATA/'reference_screen.csv').read_bytes())
        records=read('reference_screen.csv')
        self.assertEqual(len(records),54)
        for action,n in [('2',2),('6',2),('5',0)]:
            group=[r for r in records if r['command']==action and r['lighter_g']]
            self.assertEqual(len(group),9)
            self.assertEqual(sum(r['status'] in ('positive','negative') for r in group),n)
            if action=='5':
                self.assertEqual({r['status'] for r in group},{'zero'})


class LocalTests(unittest.TestCase):
    def test_all_windows(self):
        records=read('isolation/contacts.csv')
        self.assertEqual(len(records),396)
        for s,h,step in product(ref.STARTS,STEPS[:2],STEPS[:3]):
            group=[r for r in records if (int(r['seed']),float(r['native_ms']),float(r['step_ms']))==(s,h,step)]
            self.assertEqual(len(group),22)
            begin=int(group[0]['pre_ms'])
            self.assertEqual({int(r['start_ms']) for r in group},set(range(begin,begin+100,5))|{460,465})
            self.assertEqual(max(float(r['same_state_N']) for r in group),0)
            for r in group:
                self.assertEqual(float(r['next_ms']),step/2)
                self.assertTrue(all(float(r[k])>=0 for k in ('fixed_Ns','free_Ns','velocity_mm_s')))
        selected=[r for r in records if r['step_ms']=='2.5' and r['native_ms']=='2.5'
                  and r['start_ms']=='460' and r['seed']=='20261222']
        self.assertAlmostEqual(float(selected[0]['free_Ns']),.022921,6)

    def test_hinges(self):
        rows = read('isolation/drives.csv')
        self.assertEqual(len(rows),36)
        for s,h,f in product(ref.STARTS,STEPS[:2],('0','1')):
            g=[r for r in rows if (int(r['seed']),float(r['native_ms']),r['friction'])==(s,h,f)]
            self.assertEqual([float(r['step_ms']) for r in g],list(STEPS[:3]))
            if f=='0':
                self.assertLess(max(float(r['speed_5_rad_s']) for r in g),1e-12)
                for a,b in zip(g,g[1:]):
                    self.assertAlmostEqual(float(a['position_5_rad']),2*float(b['position_5_rad']),10)
            self.assertTrue(all(float(r['torque_Nm'])>0 for r in g))


class GridTests(unittest.TestCase):
    def test_original_and_fine_grid(self):
        trials = read('grid/runs.csv')
        runs = {(r['seed'],r['condition'],r['dt_ms']):r for r in trials}
        self.assertEqual((len(runs),len(trials)),(36,36))
        for r in read('refresh_trials.csv'):
            if r['sampling']=='original' and float(r['dt_ms']) in STEPS:
                self.assertEqual(r['sha256'],runs[r['seed'],r['condition'],r['dt_ms']]['sha256'])
        gates = read('grid/gates.csv')
        self.assertEqual(len(gates),36)
        for r in gates:
            a,b = [runs[r['seed'],r['condition'],r[k]] for k in ('step_ms','next_ms')]
            xy = math.dist([float(a[k]) for k in ('x_mm','y_mm')],[float(b[k]) for k in ('x_mm','y_mm')])
            self.assertAlmostEqual(float(r['xy_mm']),xy,places=5)
            ok = (len(a['first_two'])==2 and a['first_two']==b['first_two']
                  and all(abs(float(a[k])-float(b[k]))<=20 for k in ('first_ms','second_ms'))
                  and abs(float(a['peak_z_mm'])-float(b['peak_z_mm']))<=.5
                  and min(float(a['alignment']),float(b['alignment']))>=.5 and xy<=5)
            self.assertEqual(int(r['passed']),int(ok))
        effects=read('grid/effects.csv')
        self.assertEqual(len(effects),12)
        for r in effects:
            vals = [float(runs[r['seed'],'fast',r[k]]['x_mm'])-float(runs[r['seed'],'slow',r[k]]['x_mm'])
                    for k in ('step_ms','next_ms')]
            self.assertEqual(int(r['resolved']),int(ref.status(*vals) in ('positive','negative')))

class LaunchTests(unittest.TestCase):
    def test_crossed_paths(self):
        rows = read('launch_grid/runs.csv')
        crossed = {(x['seed'],x['condition'],x['settle_ms'],x['dt_ms']):x for x in rows}
        self.assertEqual((len(rows),len(crossed)),(36,36))
        native = [x for x in read('grid/runs.csv') if float(x['dt_ms'])<1]
        self.assertEqual(len(native),18)
        for r in native:
            key = r['seed'],r['condition'],r['dt_ms'],r['dt_ms']
            self.assertEqual(crossed[key]['sha256'],r['sha256'])
        gates = read('launch_grid/gates.csv')
        self.assertEqual(len(gates),36)
        for g in gates:
            fixed=g['fixed_ms']
            paths=[crossed[(g['seed'],g['condition'])+
                           ((fixed,h) if g['fixed']=='settle' else (h,fixed))]
                   for h in ('0.625','0.3125')]
            xy = math.dist(*[[float(r[k]) for k in ('x_mm','y_mm')] for r in paths])
            self.assertAlmostEqual(xy,float(g['xy_mm']),places=5)
            self.assertTrue(all(int(r['motor_updates'])==480 for r in paths))
            a,b = paths
            passes=(len(a['first_two'])==2 and a['first_two']==b['first_two']
                    and min(float(a['alignment']),float(b['alignment']))>=.5
                    and abs(float(a['peak_z_mm'])-float(b['peak_z_mm']))<=.5
                    and all(abs(float(a[k])-float(b[k]))<=20 for k in ('first_ms','second_ms'))
                    and xy<=5)
            self.assertEqual(int(g['passed']),int(passes))
        for r in read('launch_grid/drifts.csv'):
            norms={g['condition']:float(g['xy_mm']) for g in gates if
                   all(g[k]==r[k] for k in ('seed','fixed','fixed_ms'))}
            self.assertEqual(len(norms),3)
            for tag in ('rigid','mean','delta'):
                self.assertAlmostEqual(math.hypot(float(r[tag+'_x_mm']),float(r[tag+'_y_mm'])),
                                       float(r[tag+'_mm']),places=6)
            for name,sign in [('fast',1),('slow',-1)]:
                xy=math.hypot(*(float(r['mean_'+k+'_mm'])+sign*float(r['delta_'+k+'_mm'])/2
                                for k in ('x','y')))
                self.assertAlmostEqual(norms[name],xy,places=6)
