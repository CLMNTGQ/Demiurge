"""Engineering only. Determine whether each reference motion reaches its support."""
import argparse
from pathlib import Path

import mujoco as mj
import numpy as np
import yaml

from crossing_check import events, same, supports, trace_digest, write
from motor_sync import first_touch
from refresh import STARTS
from scenario import ROOT, build_scene, observations

ACTIONS = (5, 2, 6)
REFERENCES = (('rigid', dict(rigid=True)), ('linear900', dict(rigid=False, linear_stiffness_N_m=900)),
              ('linear1500', dict(rigid=False, linear_stiffness_N_m=1500)))
PLATES = (('fast', dict(rigid=False, tau_s=.08, gap_m=.0079)),
          ('slow', dict(rigid=False, tau_s=.80, gap_m=.0079)))


def linear(assets, out, base):
    clocks,forces = [],[]
    for dt in (.0025,.00125):
        for i,k in enumerate((900,1100,1500)):
            x,options=build_scene(dict(base,physics_dt_s=dt),i,assets)
            x.reset(**options)
            assert x.gap is x.tau is None
            for mm in (0,5,10):
                x.d.qpos[x.zidx] = mm/1000
                x.d.qvel[x.vidx] = 0.
                x._apply()
                mj.mj_forward(x.m,x.d)
                spring = x.d.qfrc_spring[x.vidx]
                assert abs(spring+k*mm/1000)<1e-12 and x.d.qfrc_applied[x.vidx]==0.
                forces.append(dict(dt_ms=dt*1000,k_N_m=k,compression_mm=mm,spring_N=spring))
            x.reset(**options)
            tr=x.advance(6,120)
            packet=observations(tr,masked=False)
            assert np.all(tr['raw'][:,:,7]==0) and x.motor_count==480
            x.reset(**options)
            same(tr,x.advance(6,120))
            tr['sensors'][50:]=np.nan
            same(packet,observations(tr,masked=False))
            clocks.append(dict(dt_ms=dt*1000,k_N_m=k,motor_updates=x.motor_count,
                               end_ms=(x.d.time-x.t0)*1000,x_mm=1000*tr['xy'][-1,0],
                               y_mm=1000*tr['xy'][-1,1]))
    write(out/'linear_clocks.csv',clocks)
    write(out/'linear_forces.csv',forces)


def run(assets,out,seed):
    out.mkdir(exist_ok=True,parents=True)
    base = yaml.safe_load((ROOT/'scenarios/linear.yaml').read_text())
    if seed==STARTS[0]:
        linear(assets,out,base)
    rows, sensors, pairs = [], [], []
    for mass, ref in zip((0,35,95), REFERENCES, strict=True):
        endpoints = {}
        for dt in (.0025,.00125):
            traces = {}
            worlds = (ref, *PLATES)
            cfg = dict(base, seed=seed,payload_kg=mass/1000, physics_dt_s=dt, surfaces=[s for _,s in worlds],
                       prefixes=[[[a,50]] for a in ACTIONS], suffixes=list(ACTIONS))
            for i, (name, _) in enumerate(worlds):
                robot, options = build_scene(cfg, i, assets)
                for command in ACTIONS + ACTIONS[::-1]:
                    robot.reset(**options)
                    trace = robot.advance(command, 120)
                    if (name,command) in traces:
                        same(trace, traces[name,command])
                        continue
                    traces[name,command] = trace
                    contact = first_touch(trace)
                    hits = supports(events(trace, dt))
                    xy = trace['xy'][-1]*1000
                    endpoints[name,command,dt] = xy
                    rows.append(dict(mass_g=mass, floor=name, command=command, dt_ms=1000*dt,
                                     touch_bin_end_ms=(contact+1)*20 if contact<120 else None,
                                     loaded_ms=hits[0][0]*dt*1000 if hits else None,
                                     sides=''.join('LR'[h[2]] for h in hits),
                                     peak_mm=trace['raw'][:,:,6].max()*1000,
                                     upright=trace['upright'].min(), x_mm=xy[0], y_mm=xy[1],
                                     trace_sha256=trace_digest(trace)))
            for command in ACTIONS:
                a,b = [traces[n,command] for n,_ in PLATES]
                n = min(first_touch(a),first_touch(b))
                np.testing.assert_array_equal(a['cmd'],b['cmd'])
                np.testing.assert_array_equal(a['sensors'][:n],b['sensors'][:n])
                ticks = np.where(np.any(a['sensors'] != b['sensors'],axis=1))[0]
                sensors.append(dict(mass_g=mass, command=command, dt_ms=dt*1000,
                                    first_difference_ms=(int(ticks[0])+1)*20 if ticks.size else None,
                                    different_ticks=len(ticks)))
            print(seed,mass,dt,'verified',flush=True)
        for name,_ in worlds:
            for cmd in ACTIONS:
                gap = np.linalg.norm(endpoints[name,cmd,.0025]-endpoints[name,cmd,.00125])
                pairs.append(dict(mass_g=mass,floor=name,command=cmd,drift_mm=gap,above_5=int(gap>5)))
    assert (len(rows),len(sensors),len(pairs)) == (54,18,27)
    for label,table in [('walks',rows),('sensors',sensors),('pairs',pairs)]:
        write(out / f'excitation_{seed}_{label}.csv',table)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('assets', type=Path)
    cli.add_argument('out', type=Path)
    args = cli.parse_args()
    for seed in STARTS:
        run(args.assets,args.out,seed)
