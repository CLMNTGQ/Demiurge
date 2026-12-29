"""Asset-free checks for schedule, contact timing, provenance and aggregate statistics."""
import csv
import json
import math
import unittest
from itertools import product
from pathlib import Path
from statistics import median

import numpy as np
from walk import (ACTIONS, FINE, FULL, NATIVE, ROOT, STARTS, TIMES, contact, inputs,
                  order, schedule)
from report import digest

OUT = Path(__file__).resolve().parent/'results'


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def keys(r):
    return int(r['seed']),r['plate'],float(r['dt_ms']),int(r['command']),int(r['start_ms'])


class ClockTests(unittest.TestCase):
    def test_schedule(self):
        for h in FINE:
            native = schedule(h,NATIVE)
            other = schedule(h,FULL)
            self.assertTrue(np.all(other+native==24))
            for t in TIMES:
                alt = schedule(h,t)
                np.testing.assert_array_equal(np.flatnonzero(alt!=native),[t//5])
                self.assertEqual(abs(alt.sum()-native.sum()),8)

    def test_variable_grid_hysteresis(self):
        for h in FINE:
            steps = schedule(h,20)
            raw = np.zeros((steps.sum(),9))
            edges = np.r_[0,steps.cumsum()]
            # 5 ms on each side of the change, then 20 ms off, then the opposite foot.
            raw[edges[3]:edges[5],2] = 1.
            raw[edges[9]:edges[11],3] = 1.
            raw[edges[3]:edges[5],0] = 1.
            touch,events = contact(raw, steps)
            self.assertEqual(touch,48)
            self.assertEqual(events,[(48,80,0),(144,176,1)])
            self.assertEqual(order({'events':events},20),'-')
            self.assertEqual(order({'events':events},40),'L')
            self.assertEqual(order({'events':events},60),'LR')
            raw[edges[4],2] = .999
            self.assertEqual(contact(raw,steps)[1],[(144,176,1)])


class RecordedPaths(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = [r for c in ACTIONS for r in read(OUT/f'paths_{c}.csv')]
        cls.samples = [r for c in ACTIONS for r in read(OUT/f'samples_{c}.csv')]
        cls.end = {keys(r):r for r in cls.samples if r['end_ms']=='2400'}

    def test_full_controls(self):
        reference=inputs()
        alt={(int(r['seed']),r['condition'],float(r['settle_ms'])):r
             for r in read(ROOT/'results/launch_grid/runs.csv')
             if r['condition']!='rigid' and r['settle_ms']!=r['dt_ms']}
        self.assertEqual(len(alt),12)
        for r in self.paths:
            seed,plate,h,cmd,t=keys(r)
            if t==NATIVE:
                self.assertEqual(r['sha256'],reference[seed,plate,h,cmd])
                self.assertEqual(float(self.end[keys(r)]['xy_mm']),0)
            elif t==FULL and cmd==6:
                q=alt[seed,plate,h]
                self.assertEqual(r['sha256'],q['sha256'])
                self.assertEqual(r['order'],q['first_two'])
                for k in ('first_ms','second_ms'):
                    self.assertAlmostEqual(float(r[k]),float(q[k]),places=6)

    def test_paths(self):
        expected=set(product(STARTS,('fast','slow'),(.625,.3125),ACTIONS,(NATIVE,FULL,*TIMES)))
        self.assertEqual(len(self.paths),828)
        self.assertEqual(set(map(keys,self.paths)),expected)
        delays={}
        for r in self.paths:
            seed,plate,h,cmd,t=keys(r)
            self.assertEqual(int(r['physics']),schedule(h/1000,t).sum())
            self.assertLess(float(r['clock_s']),1e-9)
            self.assertEqual(delays.setdefault(seed,r['delay_sha']),r['delay_sha'])
            if t>=0:
                if r['torque_first_ms']:
                    self.assertGreaterEqual(float(r['torque_first_ms']),t+5)
                if r['target_first_ms']:
                    self.assertGreaterEqual(float(r['target_first_ms']),t+35)
                if r['touch_ms']:
                    self.assertGreaterEqual(float(r['touch_ms']),t+5)

    def test_clocks_and_norms(self):
        self.assertEqual(len(self.samples),3312)
        expected={(keys(r),time) for r in self.paths for time in
                  [max(0,int(r['start_ms']))+d for d in (20,100,400)]+[2400]}
        self.assertEqual({(keys(r),int(r['end_ms'])) for r in self.samples},expected)
        for r in self.samples:
            self.assertAlmostEqual(math.hypot(float(r['dx_mm']),float(r['dy_mm'])),
                                   float(r['xy_mm']),places=8)
            if int(r['end_ms'])==max(0,int(r['start_ms']))+20:
                self.assertEqual(float(r['target_max_rad']),0.)

    def test_aggregate(self):
        meta=json.loads((OUT/'manifest.json').read_text())
        for base,field in [(ROOT,'inputs'),(OUT,'outputs')]:
            for path,h in meta[field].items():
                self.assertEqual(digest(base/path),h)
        groups=read(OUT/'groups.csv')
        self.assertEqual(len(groups),18)
        for q in groups:
            key=int(q['seed']),float(q['dt_ms']),int(q['command'])
            s=[float(row['xy_mm']) for (seed,_,h,c,t),row in self.end.items()
               if (seed,h,c)==key and t>=0]
            self.assertEqual(len(s),42)
            self.assertEqual(sum(v>5 for v in s),int(q['xy_above_5']))
            self.assertAlmostEqual(median(s),float(q['median_xy_mm']),places=8)
            self.assertAlmostEqual(max(s),float(q['max_xy_mm']),places=8)
        self.assertEqual(meta['switched_above_5'],sum(int(q['xy_above_5']) for q in groups))
        pairs=read(OUT/'pairs.csv')
        self.assertEqual(len(pairs),378)
        for r in pairs:
            a,b=[float(self.end[int(r['seed']),p,float(r['dt_ms']),int(r['command']),
                                int(r['start_ms'])]['dy_mm']) for p in ('fast','slow')]
            self.assertAlmostEqual(a-b,float(r['fast_minus_slow_dy_mm']),places=8)
            dx=[float(self.end[int(r['seed']),p,float(r['dt_ms']),int(r['command']),
                               int(r['start_ms'])]['dx_mm']) for p in ('fast','slow')]
            self.assertAlmostEqual(dx[0]-dx[1],float(r['shift_plate_x_mm']),places=8)
            x=float(r['native_plate_x_mm'])
            self.assertAlmostEqual(x+dx[0]-dx[1],float(r['altered_plate_x_mm']),places=8)
            self.assertEqual(int(r['strict_flip_x']),int(x*(x+dx[0]-dx[1])<0))
            self.assertAlmostEqual(.5*(a+b),float(r['mean_dy_mm']),places=8)
