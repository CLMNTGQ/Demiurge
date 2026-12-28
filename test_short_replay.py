"""Integrity checks on the two bounded policy playback experiments."""
import csv
from pathlib import Path
import tempfile
import unittest

from short_summary import DONORS, KEYS, TICKS, groups, run

RESULTS = Path(__file__).resolve().parent/'results'


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


class ShortPlaybackTests(unittest.TestCase):
    def test_histories_and_negative_control(self):
        for cmd,count in [(6,36),(2,54)]:
            data = groups(RESULTS/'short'/f'command{cmd}.csv')
            self.assertEqual(len(data),count)
            archive=read(RESULTS/'feedback12'/f'command{cmd}_paths.csv')
            live = {tuple(r[k] for k in KEYS)+(r['step_ms'],):r for r in archive if r['policy']=='live'}
            self.assertEqual(len(live),2*count)
            for history in data:
                for donor,receiver in zip(DONORS,reversed(DONORS)):
                    r = history[0,donor]
                    archived = live[tuple(r[k] for k in KEYS)+(receiver,)]
                    self.assertEqual(archived['sha256'],r['sha256'])
                    self.assertEqual(archived['sides'],r['sides'])
                    self.assertEqual(archived['min_alignment'],r['up'])
                    self.assertEqual(dict(r,ticks='1'),history[1,donor])
                    for ticks in TICKS:
                        row = history[ticks,donor]
                        self.assertGreaterEqual(float(row['early_up']),float(row['up']))
                        self.assertEqual(len(row['sha256']),64)
                        for k in ('early_xy_mm','early_torque_Nm','early_impulse_Ns','end_xy_mm'):
                            self.assertGreaterEqual(float(row[k]),0.)

    def test_summary_accounting(self):
        folder = RESULTS/'short'
        with tempfile.TemporaryDirectory() as work:
            for cmd in (2,6):
                file=f'command{cmd}.csv'
                (Path(work)/file).write_bytes((folder/file).read_bytes())
            run(Path(work))
            self.assertEqual((Path(work)/'summary.csv').read_bytes(),(folder/'summary.csv').read_bytes())
        rows=read(folder/'summary.csv')
        self.assertEqual(len(rows),8)
        for row in rows:
            cmd=int(row['command'])
            self.assertEqual(int(row['live_failed']),{6:13,2:34}[cmd])
            self.assertEqual(int(row['histories']),sum(int(row[k]) for k in ('lower','higher','mixed_or_tied')))
            paths=read(folder/f'command{cmd}.csv')
            subset=[p for p in paths if p['ticks']==row['ticks']]
            self.assertEqual(len(subset),int(row['paths']))
            self.assertEqual(sum(float(p['end_xy_mm'])>5 for p in subset),int(row['above_5']))
            self.assertEqual(sum(float(p['up'])<.5 for p in subset),int(row['unstable']))
