import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'


def read(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


class Replay(unittest.TestCase):
    def test_provenance(self):
        meta=json.loads((OUT/'manifest.json').read_text())
        for base,key in [(ROOT,'inputs'),(OUT,'outputs')]:
            for path,h in meta[key].items():
                self.assertEqual(hashlib.sha256((base/path).read_bytes()).hexdigest(),h)
        self.assertTrue(meta['original_match'])
        self.assertEqual((meta['reversed'],meta['old_rows']),(560,875))

    def test_accuracy(self):
        cases=read('cases.csv')
        self.assertEqual(len(cases),280)
        for r in cases:
            self.assertEqual((r['passed'],r['warnings'],r['repeat']),('1','0','1'))
            for field in ('fine_pair_mm','h125_error_mm'):
                self.assertLess(float(r[field]),.001)
            self.assertLess(float(r['invariant_m']),1e-10)
            self.assertLess(float(r['clock_s']),1e-9)

    def test_matching(self):
        cases=read('cases.csv')
        x={(r['id'],int(r['ms'])):float(r['h125_mm']) for r in read('samples.csv')}
        self.assertEqual(len(x),7000)
        pairs=read('contrasts.csv')
        self.assertEqual(len({r['mobile_id'] for r in pairs}),210)
        for r in pairs:
            i,j=r['mobile_id'],r['locked_id']
            a,b=cases[int(i)],cases[int(j)]
            self.assertEqual((a['mode'],b['mode']),('mobile','locked'))
            for key in ('threshold','mass_kg','k_N_m','tau_s','speed_m_s'):
                self.assertEqual(a[key],b[key])
            self.assertAlmostEqual(x[i,200]-x[j,200],float(r['delta_200_mm']),places=9)
            peak=max(abs(x[i,t]-x[j,t]) for t in range(20,501,20))
            self.assertAlmostEqual(peak,float(r['max_abs_mm']),places=9)

    def test_controls(self):
        controls=read('controls.csv')
        self.assertEqual(len(controls),28)
        for r in controls:
            self.assertLess(float(r['linear_error_mm']),1e-9)
            self.assertEqual(r['passed'],'1')
