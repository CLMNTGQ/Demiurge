"""Post hoc check of the largest switched endpoint. Use native ticks outside 60–80 ms."""
import csv
import math
from pathlib import Path
import sys

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from crossing_check import trace_digest
from friction_index import DofIndexedDuck
from local14 import configure


def changed_tick(x):
    x.p.apply_action(x.p.infer())
    values = []
    for steps in (8,16,16,16):
        x.p.bam_delay.apply(x.motor)
        x.motor.update()
        x.motor_count += 1
        x.m.opt.timestep = .005/steps
        rate = -math.expm1(-x.m.opt.timestep/x.tau)
        for _ in range(steps):
            z = x.z
            x._apply()
            mj.mj_step(x.m,x.d)
            x.physics_count += 1
            x.r += rate*(.5*(z+x.z)-x.r)
            values.append([*x._contacts(),x.z,x.r,x.d.xmat[x.root,8]])
        x.m.opt.timestep = x.dt
    x._apply()
    mj.mj_forward(x.m,x.d)
    assert not np.any(np.asarray(values)[:,0]) and x.pad not in x.d.contact.geom
    x.tick += 1
    return np.asarray(values)


def verify(assets):
    with (HERE/'results/paths_6.csv').open() as f:
        hashes={int(r['start_ms']):r['sha256'] for r in csv.DictReader(f)
                if (r['seed'],r['plate'],r['dt_ms'])==('62027102','fast','0.3125')}
    x=DofIndexedDuck(assets)
    # Fresh resets, altered first. Branch from the end of the third complete tick.
    endpoints=[]
    for arm in (60,-2):
        configure(x,62027102,.08,.0003125)
        prefix=x.advance(6,3)
        rows=[prefix['raw'].reshape(-1,9)]
        obs,xy,up = [],[],[]
        for tick in range(3,120):
            raw = changed_tick(x) if (tick==3 and arm==60) else x._tick()
            rows.append(raw)
            obs.append(x.observe())
            xy.append((x.d.xpos[x.root,:2]-x.start)@x.basis)
            up.append(min(x.d.xmat[x.root,8],raw[:,8].min()))
        trace=dict(xy=np.vstack([prefix['xy'],xy]),sensors=np.vstack([prefix['sensors'],obs]),
                   upright=np.r_[prefix['upright'],up],raw=np.concatenate(rows),tick=np.arange(1,121),
                   cmd=np.tile(x.p.command[:3],(120,1)))
        assert trace_digest(trace)==hashes[arm]
        assert x.tick==120 and x.motor_count==480 and x.physics_count==(7672 if arm==60 else 7680)
        assert not x.d.warning.number.any() and abs(x.d.time-x.t0-2.4)<1e-9
        endpoints.append(1000*trace['xy'][-1])
    print('Reproduced both hashes. XY drift in mm',np.linalg.norm(endpoints[0]-endpoints[1]))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    verify(Path(sys.argv[1]))
