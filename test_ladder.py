"""Recompute the fixture contrasts using only the archived evaluator tables."""
import csv
import hashlib
import json
from itertools import product
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
STEPS = ('2.5', '1.25', '0.625')
COLUMNS = ('coarse_mm', 'fine_mm', 'finer_mm')


def table(folder, name):
    with (HERE / 'results' / folder / (name + '.csv')).open() as f:
        return list(csv.DictReader(f))


class FixtureTests(unittest.TestCase):
    def test_manifest(self):
        folder = HERE / 'results' / 'ladder'
        meta = json.loads((folder / 'manifest.json').read_text())
        self.assertIs(meta['release'], False)
        for group, root in [('inputs', HERE), ('outputs', folder)]:
            for name, digest in meta[group].items():
                self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), digest)

    def test_impact_grid(self):
        runs = table('ladder', 'runs')
        fields = ('level', 'payload_g', 'pulse_N', 'material', 'gap', 'rest_ms', 'dt_ms')
        index = {tuple(row[k] for k in fields): row for row in runs}
        self.assertEqual(len(runs), 288)
        self.assertEqual(set(index), set(product('12', ('0','35','95'), '04',
                         ('memory','elastic'), ('on','off'), ('100','1000'), STEPS)))
        for key, row in index.items():
            self.assertTrue(25 <= float(row['first_contact_ms']) <= 35)
            self.assertTrue(row['load_ms'] and row['within_stroke'] == '1')
            self.assertEqual(float(row['engagement_ms']) > 0, row['gap'] == 'on')
            if row['material'] == 'elastic':
                self.assertEqual(row['sha256'], index[key[:5]+('100',key[-1])]['sha256'])
        effects = table('ladder', 'effects')
        self.assertEqual(len(effects), 96)
        successes = []
        for e in effects:
            key = tuple(e[k] for k in fields[:4])
            history = e['test'] == 'history'
            a, b = ([(e['gap'], r) for r in ('100','1000')] if history else
                    [(g, e['rest_ms']) for g in ('off','on')])
            metric = 'end_mm' if history else 'peak_mm'
            delta = [float(index[key+a+(s,)][metric])-float(index[key+b+(s,)][metric])
                     for s in STEPS]
            for col, value in zip(COLUMNS, delta):
                self.assertAlmostEqual(float(e[col]), value, places=8)
            resolved = ((min(delta)>0 or max(delta)<0)
                        and min(map(abs, delta)) > max(.5, max(delta)-min(delta)))
            self.assertEqual(int(e['resolved']), int(resolved))
            if history:
                self.assertFalse(resolved)
                if e['material'] == 'memory':
                    self.assertTrue(.315 < min(delta) <= max(delta) < .368)
                else:
                    self.assertEqual(delta, [0.]*3)
            elif resolved:
                successes.append(e)
        self.assertEqual([sum(e['level']==level for e in successes) for level in '12'], [14,15])
        self.assertEqual(sum(e['pulse_N']=='4' for e in successes), 24)

    def test_ramp_event_and_displacement(self):
        rows = table('ramp', 'runs')
        fields = ('level','payload_g','material','gap','dt_ms')
        index = {tuple(r[k] for k in fields):r for r in rows}
        self.assertEqual(len(rows),108)
        self.assertEqual(set(index), set(product('12', ('0','35','95'),
                         ('memory','elastic','relaxed'), ('on','off'), STEPS)))
        for r in rows:
            self.assertEqual(r['within_stroke'],'1')
            threshold = .0079*(2000 if r['material']=='elastic' else 1100)
            expected = r['gap']=='on' and float(r['load_N']) > threshold
            self.assertEqual(int(r['ever_engaged']),int(expected))
            self.assertEqual(int(r['engaged8000']),int(expected))
            t = float(r['first_above_ms']) if expected else float('inf')
            if expected:
                if r['material']=='memory':
                    self.assertTrue(4156.25 <= t <= 4157.5)
                else:
                    self.assertTrue(527.5 <= t <= 532.5)
            for ms in (600,2400,8000):
                self.assertEqual(int(r[f'engaged{ms}']), int(t<=ms))
        effects = table('ramp', 'effects')
        self.assertEqual(len(effects),54)
        for e in effects:
            key = tuple(e[k] for k in fields[:3])
            for s, col in zip(STEPS, COLUMNS):
                z = 'z'+e['ms']+'_mm'
                delta = float(index[key+('off',s)][z])-float(index[key+('on',s)][z])
                self.assertAlmostEqual(float(e[col]),delta,places=8)
                self.assertLess(abs(delta),.5)
            self.assertEqual(e['resolved'],'0')
