"""Audit the archived divergence measurements without loading robot assets."""
import csv
from itertools import product
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent/'results'


def read(path):
    with (ROOT/path).open() as f:
        return list(csv.DictReader(f))


class DivergenceTests(unittest.TestCase):
    def test_hashes_and_supports(self):
        rows = read('first_divergence/paths.csv')
        archive = read('short/command6.csv')
        self.assertEqual(len(rows),27)
        for r in rows:
            donor = '1.25' if r['path']=='coarse' else '2.5'
            ticks = '5' if r['path']=='replay' else '0'
            old = [p for p in archive if p['sampling']=='original' and p['surface']==r['surface']
                   and p['seed']==r['seed'] and p['history_ms']=='2.5' and p['donor_ms']==donor
                   and p['ticks']==ticks]
            self.assertEqual(len(old),1)
            for field in ('pre_ms','sha256','sides'):
                self.assertEqual(r[field],old[0][field])
            self.assertEqual(r['min_alignment'],old[0]['up'])
            self.assertLess(float(r['first_ms']),float(r['second_ms']))

    def test_complete_comparisons(self):
        rows = read('first_divergence/first.csv')
        fields = ('friction_Nm','budget_Nm','contact_set','applied_Nm','approach_N',
                  'target_N','end_rate_rad_s','policy','delayed_rad','commanded_Nm')
        combos = set(product(('20261222','62027101','62027102'),('rigid','fast','slow'),
                             ('step','playback'),fields))
        self.assertEqual(len(rows),len(combos))
        self.assertEqual({(r['seed'],r['surface'],r['comparison'],r['field']) for r in rows},combos)
        for r in rows:
            if not r['first_ms']:
                self.assertLessEqual(float(r['peak']),1e-12)
                continue
            t = int(r['first_ms'])-int(r['pre_ms'])
            self.assertEqual(t%5,0)
            self.assertGreaterEqual(t,0)
            self.assertGreater(float(r['first_max']),1e-12)
            self.assertLessEqual(float(r['first_max']),float(r['peak']))
            if r['comparison']=='playback':
                self.assertGreaterEqual(t,20)

    def test_temporal_order(self):
        rows = read('first_divergence/first.csv')
        for seed,surface in {(r['seed'],r['surface']) for r in rows}:
            t = {(r['comparison'],r['field']):int(r['first_ms'])-int(r['pre_ms'])
                 for r in rows if r['seed']==seed and r['surface']==surface}
            for k in ('end_rate_rad_s','approach_N','commanded_Nm','applied_Nm','friction_Nm','budget_Nm'):
                self.assertEqual(t['step',k],5)
            self.assertEqual(t['step','policy'],20)
            target=t['playback','delayed_rad']
            self.assertIn(target,(35,40,45))
            self.assertEqual(t['playback','commanded_Nm'],target)
            self.assertEqual(t['playback','friction_Nm'],target+5)
            self.assertGreater(t['step','target_N'],5)

    def test_reconstruct_support_onsets(self):
        samples = read('first_divergence/inversion.csv')
        paths = read('first_divergence/paths.csv')
        for p in [r for r in paths if r['surface']=='rigid' and r['seed']=='20261222']:
            clip = [r for r in samples if r['path']==p['path']]
            dt = float(p['dt_ms'])
            n = round(10/dt)
            times = [float(r['start_ms']) for r in clip]
            self.assertEqual(times,[int(p['pre_ms'])+i*dt for i in range(len(clip))])
            first = []
            for side,key in [('L','left_N'),('R','right_N')]:
                force = [float(r[key]) for r in clip]
                touch = next(i for i,r in enumerate(clip) if r['touch_'+side]=='1')
                self.assertEqual(times[touch],float(p[side+'_touch_ms']))
                i = next(i for i,x in enumerate(force) if x>=1)
                self.assertEqual(times[i],float(p[side+'_high_ms']))
                j = next((k for k in range(i,len(clip)) if force[k]<1),None)
                if j is not None:
                    self.assertEqual(dt*(j-i),float(p[side+'_duration_ms']))
                    self.assertAlmostEqual(sum(force[i:j])*dt/1000,float(p[side+'_impulse_Ns']),places=8)
                k = next(k for k in range(len(force)-n+1) if min(force[k:k+n])>=1)
                first.append((times[k],side))
            first.sort()
            self.assertEqual(''.join(f[1] for f in first),p['sides'])
            self.assertEqual([f[0] for f in first],[float(p['first_ms']),float(p['second_ms'])])
