"""Recompute the launch contrasts and candidate decision from exported native walks."""
import csv
import math
from pathlib import Path
import unittest

from local14 import windows

ROOT = Path(__file__).parent/'results'


def read(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


class LocalizationTests(unittest.TestCase):
    def test_native_walks(self):
        walks=read('local14/paths.csv')
        base={(r['seed'],r['condition'],float(r['dt_ms'])):r['sha256']
              for r in read('grid/runs.csv')}
        lookup={(r['seed'],r['plate'],r['command'],float(r['dt_ms'])):r for r in walks}
        self.assertEqual(len(lookup),36)
        for (s,p,c,h),r in lookup.items():
            if c=='6':
                self.assertEqual(r['sha256'],base[s,p,h])
            self.assertEqual(r['touch_ms']=='',c=='5')
        for r in read('local14/paired.csv'):
            lateral=[]
            for p in ('fast','slow'):
                a,b=[lookup[r['seed'],p,r['command'],h] for h in (.625,.3125)]
                dx,dy=[float(b[k])-float(a[k]) for k in ('x_mm','y_mm')]
                lateral.append(dy)
                self.assertAlmostEqual(dy,float(r[p+'_end_y_mm']),places=5)
                self.assertAlmostEqual(math.hypot(dx,dy),float(r[p+'_end_xy_mm']),places=5)
                touches=[float(t['touch_ms']) for t in (a,b) if t['touch_ms']]
                t=min(touches,default=2400.)
                self.assertEqual(int(r[p+'_pre_ms']),20*math.floor(t/20))
            self.assertAlmostEqual(sum(lateral)/2,float(r['mean_y_mm']),places=5)
            self.assertAlmostEqual(lateral[0]-lateral[1],float(r['residual_y_mm']),places=5)

    def test_first_interval(self):
        observations=read('local14/windows.csv')
        self.assertEqual(len(observations),232)
        keys=set()
        grouped={}
        for r in observations:
            key=tuple(r[k] for k in ('seed','dt_ms','command','plate','ms'))
            self.assertNotIn(key,keys)
            keys.add(key)
            self.assertEqual(float(r['fine_force_gap_N']),0.)
            self.assertEqual(float(r['coarse_force_gap_N']),0.)
            if r['ms']=='0':
                self.assertNotEqual(float(r['coarse_vy_mm_s']),float(r['fine_vy_mm_s']))
                grouped.setdefault(key[:2],[]).append(tuple(r[k] for k in list(r)[6:]))
        self.assertEqual(len(grouped),6)
        for values in grouped.values():
            self.assertEqual(len(values),6)
            self.assertEqual(len(set(values)),1)

    def test_no_contact(self):
        import numpy as np
        tr={'raw':np.zeros((120,32,9))}
        self.assertEqual(windows(tr,.000625,None),{k:['start'] for k in range(4)})

    def test_candidate(self):
        original=[r for r in read('refresh_trials.csv') if r['sampling']=='original']
        lookup={(r['seed'],r['condition'],float(r['dt_ms'])):r for r in original}
        trials=read('cone/trials.csv')
        self.assertEqual(len(trials),18)
        for r in trials:
            h=float(r['dt_ms'])
            a=lookup[r['seed'],r['condition'],h]
            self.assertAlmostEqual(math.hypot(*(float(a[k])-float(r[k]) for k in ('x_mm','y_mm'))),
                                   float(r['model_shift_mm']),places=5)
            self.assertEqual(int(r['motor_updates']),480)
            self.assertEqual(int(r['physics_steps'])*h,2400.)
        scores=read('cone/gates.csv')
        self.assertEqual(len(scores),18)
        for g in scores:
            block=trials if g['cone']=='ellipse' else original
            a,b=[next(r for r in block if g['seed']==r['seed'] and g['condition']==r['condition']
                      and float(r['dt_ms'])==h) for h in (2.5,1.25)]
            diff=lambda k:float(b[k])-float(a[k])
            ok=(a['first_two']==b['first_two'] and len(a['first_two'])==2
                and all(abs(diff(k))<=20 for k in ('first_ms','second_ms'))
                and min(float(r['alignment']) for r in (a,b))>=.5
                and abs(diff('peak_z_mm'))<=.5 and math.hypot(diff('x_mm'),diff('y_mm'))<=5)
            self.assertEqual(int(g['passed']),int(ok))
            self.assertAlmostEqual(diff('y_mm'),float(g['dy_mm']),places=5)
