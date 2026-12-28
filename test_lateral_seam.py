"""Recompute the fine-step lateral checks from stored event and clock tables."""
import csv
from itertools import product
import math
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent/'results'
STARTS = ('20261222','62027101','62027102')
WORLDS = ('continuous','rigid','fast','slow')
STEPS = ('0.625','0.3125')


def records(name):
    with (ROOT/name).open() as f:
        return list(csv.DictReader(f))


def rows(label):
    return records('lateral_seam/'+label+'.csv')


class LateralTests(unittest.TestCase):
    def test_hashes(self):
        expected = {(r['seed'],r['condition'],r['dt_ms']):r for r in records('grid/runs.csv')
                    if r['dt_ms'] in STEPS}
        seen = set()
        for r in rows('paths'):
            key = r['seed'],r['world'],r['dt_ms']
            self.assertNotIn(key,seen)
            seen.add(key)
            self.assertEqual(len(r['sha256']),64)
            if r['world']!='continuous':
                self.assertEqual(expected[key]['sha256'],r['sha256'])
                for field in ('x_mm','y_mm'):
                    self.assertAlmostEqual(float(r[field]),float(expected[key][field]),6)
        self.assertEqual(seen,set(product(STARTS,WORLDS,STEPS)))

    def test_entry_and_clocks(self):
        events = rows('events')
        self.assertEqual(len(events),72)
        for seed in STARTS:
            times = {key:[float(r['ms']) for r in events if r['seed']==seed and r['event']==key and r['ms']]
                     for key in ('entry','touch','onset')}
            self.assertEqual(tuple(map(len,times.values())),(8,6,6))
            for r in events:
                self.assertEqual(not r['ms'],r['world']=='continuous' and r['event']!='entry')
            pre = min(times['entry']+times['touch'])
            for r in rows('common'):
                if r['seed']!=seed:
                    continue
                tag,ms = r['event'],float(r['ms'])
                self.assertEqual(ms%5,0)
                if tag=='pre':
                    self.assertEqual(ms%20,0)
                    self.assertTrue(ms<pre<=ms+20)
                elif tag.startswith('after_'):
                    self.assertTrue(ms-5<=max(times[tag[6:]])<ms)
                else:
                    self.assertEqual(ms,{'reset':0,'end':2400}[tag])

    def test_step_differences(self):
        common = {(r['seed'],r['world'],r['event'],r['dt_ms']):r for r in rows('common')}
        self.assertEqual(len(common),120)
        pairs = rows('pairs')
        self.assertEqual(len(pairs),60)
        for r in pairs:
            a,b = [common[r['seed'],r['world'],r['event'],h] for h in STEPS]
            self.assertEqual(a['ms'],b['ms'])
            for k in ('x_mm','y_mm','vy_mm_s','L_Ns','R_Ns','Lt_Ns','Rt_Ns'):
                self.assertAlmostEqual(float(b[k])-float(a[k]),float(r['d'+k]),5)
            self.assertAlmostEqual(math.hypot(float(r['dx_mm']),float(r['dy_mm'])),float(r['xy_mm']),6)
            self.assertGreaterEqual(float(r['peak_xy_mm'])+1e-8,float(r['xy_mm']))
            self.assertEqual(bool(r['first_over5_ms']),float(r['peak_xy_mm'])>5)
        plain = [float(r['xy_mm']) for r in pairs if r['event']=='end' and r['world']=='continuous']
        self.assertEqual(sum(v>5 for v in plain),2)

    def test_hidden_plate(self):
        prefix = rows('prefix')
        self.assertEqual(len(prefix),18)
        for r in prefix:
            if r['first']=='fast':
                self.assertEqual(r['second'],'slow')
                self.assertEqual(r['reset_exact'],'1')
                self.assertEqual(r['different_ticks'],'0')
                self.assertGreater(int(r['ticks']),0)

    def test_pre_entry_excursion(self):
        seed = '62027102'
        events = [r for r in rows('events') if r['seed']==seed and r['ms']]
        earliest = min(float(r['ms']) for r in events)
        pre = [r for r in rows('pairs') if r['seed']==seed and r['event']=='pre']
        self.assertEqual({r['world'] for r in pre},set(WORLDS))
        for r in pre:
            self.assertEqual(int(r['first_over5_ms']),370)
            self.assertLess(float(r['first_over5_ms']),earliest)
            self.assertLess(float(r['xy_mm']),5)
            self.assertGreater(float(r['peak_xy_mm']),8)
