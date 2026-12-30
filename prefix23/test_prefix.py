"""Asset-free checks of the complete intervention grid and hashes."""
from collections import Counter
import itertools
import json
import math
from pathlib import Path
from statistics import median
import tempfile
import unittest

from summarize import HERE, ROOT, KEY, digest, paired, read, run

RESULTS = HERE/'results'


def key(r):
    return tuple(r[k] for k in KEY)


class Prefix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        paths=read(RESULTS/'paths.csv')
        signals=read(RESULTS/'samples.csv')
        cls.path={(key(r),r['arm']):r for r in paths}
        cls.signal={(key(r),r['arm'],int(r['end_ms'])):r for r in signals}
        cls.keys=list(itertools.product(('20261222','62027101','62027102'),('fast','slow'),
                                        ('0.625','0.3125'),('2','5','6')))
        if len(paths)!=144 or len(signals)!=288:
            raise ValueError('Incomplete table')

    def test_grid_clocks_and_lag(self):
        self.assertEqual(set(self.path),set(itertools.product(self.keys,('native','live','copy','prefix'))))
        self.assertEqual(set(self.signal),set(itertools.product(self.keys,('live','prefix'),(20,100,400,2400))))
        for k in self.keys:
            arms=[self.path[k,a] for a in ('native','live','copy','prefix')]
            self.assertEqual(len({p['delay_sha'] for p in arms}),1)
            for p in arms:
                switched=p['arm'] in ('live','prefix')
                native=3840 if k[2]=='0.625' else 7680
                self.assertEqual(int(p['physics']),native+(8 if native==3840 else -8)*switched)
                self.assertGreaterEqual(float(p['alignment']),.5)
                self.assertLess(float(p['clock_s']),1e-9)
                if p['touch_ms']:
                    self.assertGreater(float(p['touch_ms']),100)

    def test_hash_controls(self):
        for c in ('2','5','6'):
            old=read(ROOT/f'propagation/results/paths_{c}.csv')
            for r in old:
                if r['start_ms'] in ('-2','0'):
                    arms=('native','copy') if r['start_ms']=='-2' else ('live',)
                    for arm in arms:
                        p=self.path[key(r),arm]
                        self.assertEqual(p['sha256'],r['sha256'])
                        self.assertEqual(p['delay_sha'],r['delay_sha'])
                        for field in ('order','first_ms','second_ms','touch_ms'):
                            self.assertEqual(p[field],r[field])

    def test_injected_commands_and_live_motor(self):
        for k in self.keys:
            self.assertEqual(len({self.path[k,a]['prefix_sha'] for a in ('native','copy','prefix')}),1)
            prefix=self.path[k,'prefix']
            self.assertEqual(int(prefix['policy_first_ms']),100)
            self.assertIn(int(prefix['target_first_ms']),(115,120))
            self.assertEqual(int(self.path[k,'live']['policy_first_ms']),20)
            for arm in ('live','prefix'):
                self.assertEqual(int(self.path[k,arm]['torque_first_ms']),5)
                self.assertEqual(self.path[k,arm]['order'],self.path[k,'native']['order'])
            for t in (20,100):
                row=self.signal[k,'prefix',t]
                self.assertEqual(float(row['policy_gap']),0)
                self.assertEqual(float(row['target_max_rad']),0)
            for name in ('dx_mm','dy_mm','dvy_mm_s','torque_max_Nm'):
                self.assertEqual(self.signal[k,'live',20][name],self.signal[k,'prefix',20][name])

    def test_recount(self):
        pairs=paired(read(RESULTS/'samples.csv'))
        self.assertEqual(len(pairs),144)
        groups=read(RESULTS/'summary.csv')
        self.assertEqual(len(groups),44)
        for group in groups:
            keys=[k for k in self.keys if group['field']=='all' or
                  k[KEY.index(group['field'])]==group['value']]
            t=int(group['end_ms'])
            counts=Counter(tuple(float(self.signal[k,arm,t]['xy_mm'])>5 for arm in ('live','prefix'))
                           for k in keys)
            self.assertEqual(int(group['n']),len(keys))
            for name,pair in [('both',(True,True)),('live_only',(True,False)),
                              ('prefix_only',(False,True)),('neither',(False,False))]:
                self.assertEqual(counts[pair],int(group[name]))
            x,y=([float(self.signal[k,a,t]['xy_mm']) for k in keys] for a in ('live','prefix'))
            self.assertEqual(sum(b<a for a,b in zip(x,y)),int(group['prefix_smaller']))
            for arm,values in [('live',x),('prefix',y)]:
                self.assertAlmostEqual(median(values),float(group[arm+'_median_mm']),places=8)
                self.assertAlmostEqual(max(values),float(group[arm+'_max_mm']),places=8)

    def test_plate_shifts(self):
        baseline={(r['seed'],r['dt_ms'],r['command']):r
                  for r in read(ROOT/'propagation/results/pairs.csv') if r['start_ms']=='0'}
        rows=read(RESULTS/'plate_shifts.csv')
        self.assertEqual(len(rows),36)
        for r in rows:
            seed,h,c,a=r['seed'],r['dt_ms'],r['command'],r['arm']
            ref=baseline[seed,h,c]
            x=float(ref['native_plate_x_mm'])
            if a=='live':
                self.assertAlmostEqual(float(r['switched_mm']),float(ref['altered_plate_x_mm']),places=8)
            delta=math.fsum(sign*float(self.signal[(seed,p,h,c),a,2400]['dx_mm'])
                            for p,sign in [('fast',1),('slow',-1)])
            self.assertAlmostEqual(float(r['shift_mm']),delta,places=8)
            self.assertAlmostEqual(float(r['switched_mm']),x+delta,places=8)
            self.assertEqual(int(r['strict_flip']),int(x*(x+delta)<0))

    def test_provenance(self):
        meta=json.loads((RESULTS/'manifest.json').read_text())
        for base,field in ((ROOT,'inputs'),(RESULTS,'outputs')):
            for filename,sha in meta[field].items():
                self.assertEqual(digest(base/filename),sha)
        with tempfile.TemporaryDirectory() as name:
            folder=Path(name)
            for source in ('samples.csv','paths.csv'):
                (folder/source).write_bytes((RESULTS/source).read_bytes())
            run(folder)
            for p in RESULTS.iterdir():
                self.assertEqual(p.read_bytes(),(folder/p.name).read_bytes())
