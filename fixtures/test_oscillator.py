"""Independent checks for the exposed guide cases and result contract."""
import csv
import json
import unittest

import mujoco as mj
import numpy as np

from oscillator import CASES,ROOT,STEPS,TOL_MM,digest,exact,native,reference

OUT=ROOT/'results'


def rows(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


class OscillatorTests(unittest.TestCase):
    def test_hashes_and_panel(self):
        manifest=json.loads((OUT/'manifest.json').read_text())
        for key,base in [('inputs',ROOT),('outputs',OUT)]:
            for name,checksum in manifest[key].items():
                self.assertEqual(digest(base/name),checksum)
        cases=rows('cases.csv')
        self.assertEqual(len(cases),140)
        self.assertEqual(len(set(CASES)),140)
        for i,r in enumerate(cases):
            self.assertEqual(int(r['id']),i)
            self.assertEqual(tuple(float(r[name]) for name in ('level','mass_kg','k_N_m','tau_s','speed_m_s')),CASES[i])
            self.assertEqual((r['repeat'],r['warnings'],r['passed']),('1','0','1'))
            self.assertLess(float(r['invariant_m']),1e-10)
            self.assertLess(float(r['clock_s']),1e-9)

    def test_reconstruct_errors(self):
        samples=rows('samples.csv')
        self.assertEqual(len(samples),3500)
        for i,r in enumerate(rows('cases.csv')):
            group=samples[i*25:(i+1)*25]
            self.assertTrue(all(int(a['id'])==i for a in group))
            self.assertEqual([int(a['ms']) for a in group],list(range(20,501,20)))
            traces={k:np.array([float(a[k+'_mm']) for a in group])
                    for k in ('reference','h500','h250','h125')}
            for dt in STEPS:
                diff=abs(traces[f'h{dt}']-traces['reference']).max()
                self.assertAlmostEqual(diff,float(r[f'h{dt}_error_mm']),delta=2e-11)
            adjacent=abs(traces['h250']-traces['h125']).max()
            self.assertAlmostEqual(adjacent,float(r['fine_pair_mm']),delta=2e-11)
            self.assertLessEqual(max(adjacent,float(r['h125_error_mm'])),TOL_MM)
            if int(r['level'])==0:
                for trace in traces.values():
                    np.testing.assert_allclose(trace,exact(CASES[i]),atol=TOL_MM,rtol=0)

    def test_contrasts(self):
        data=rows('samples.csv')
        pairs=rows('contrasts.csv')
        self.assertEqual(len(pairs),60)
        for r in pairs:
            field='h'+r['dt_us']+'_mm'
            a,b=[25*int(r[k]) for k in ('fast_id','slow_id')]
            delta=[float(data[a+t][field])-float(data[b+t][field]) for t in range(25)]
            self.assertAlmostEqual(delta[9],float(r['delta_200_mm']),delta=2e-11)
            self.assertAlmostEqual(max(map(abs,delta)),float(r['max_abs_mm']),delta=2e-11)
            if r['level']=='0':
                self.assertEqual(set(delta),{0.})
            else:
                self.assertGreater(max(map(abs,delta)),0.)

    def test_threshold_activation(self):
        # The lightly launched reference never exceeds the gap. A hard launch does.
        for speed in (.15,.60):
            seq=[native((level,1.,200,.16,speed),250)[1] for level in (1,2)]
            if speed==.15:
                self.assertLess(max(seq[0]),10.)
                np.testing.assert_array_equal(*seq)
            else:
                self.assertGreater(max(seq[0]),10.)
                self.assertFalse(np.array_equal(*seq))
            self.assertIsNone(mj.get_mjcb_passive())

    def test_reference_and_clean_replay(self):
        case=(3,1.,200,.04,.5)
        first=native(case,125)
        native((0,.55,100,.04,.24),500)
        second=native(case,125)
        np.testing.assert_array_equal(first[0],second[0])
        np.testing.assert_allclose(first[1],reference(case),atol=TOL_MM,rtol=0)
        self.assertIsNone(mj.get_mjcb_passive())
        self.assertEqual(first[4],0)


class GridTests(unittest.TestCase):
    def test_grid_contract(self):
        grid=ROOT/'coupling'
        manifest=json.loads((grid/'manifest.json').read_text())
        self.assertEqual((manifest['passed'],manifest['reversed_runs']),(315,945))
        self.assertTrue(manifest['center_reproduced'])
        for key,base in [('inputs',ROOT),('outputs',grid)]:
            for name,expected in manifest[key].items():
                self.assertEqual(digest(base/name),expected)
        with (grid/'checks.csv').open() as f:
            audit=list(csv.DictReader(f))
        keys={(float(r['secondary_kg']),float(r['link_N_m']),int(r['id'])) for r in audit}
        self.assertEqual(keys,{(m,k,i) for m in (.30,.45,.60) for k in (70,95,120) for i in range(105,140)})
        self.assertTrue(all(int(r['passed']) and max(float(r['h125_error_mm']),float(r['fine_pair_mm']))<=TOL_MM for r in audit))

    def test_center_readings(self):
        with (ROOT/'coupling/samples.csv').open() as f:
            data=list(csv.DictReader(f))
        self.assertEqual(len(data),7875)
        center=[(r['id'],r['ms'],r['h125_mm']) for r in data if float(r['secondary_kg'])==.45 and float(r['link_N_m'])==95]
        self.assertEqual(center,[(r['id'],r['ms'],r['h125_mm']) for r in rows('samples.csv') if int(r['id'])>=105])


if __name__=='__main__':
    unittest.main()
