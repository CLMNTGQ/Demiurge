"""One switched motor interval per complete walk, with the original live policy."""
import argparse
import copy
import csv
import hashlib
import itertools
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco as mj
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from crossing import COMMANDS
from crossing_check import footfalls, supports, trace_digest
from friction_index import DofIndexedDuck
from local14 import COMMANDS as ACTIONS, SURFACES, FINE, STARTS, configure

UNIT = FINE[1]
TIMES = tuple(range(0, 401, 20))
TICKS = 120
FULL = -1
NATIVE = -2


def grid(x, h):
    x.m.opt.timestep = x.dt = h
    x.substeps = round(.005/h)
    x.rate = -math.expm1(-h/x.tau)


def schedule(h, when):
    other = FINE[1-FINE.index(h)]
    assert when in (*TIMES, FULL, NATIVE)
    a = np.full(480, round(.005/h), dtype=int)
    if when == FULL:
        a[:] = round(.005/other)
    elif when != NATIVE:
        a[when//5] = round(.005/other)
    return a


def contact(raw, steps):
    # Repetition preserves elapsed duration and never interpolates across impacts.
    repeat = np.repeat(16//steps, steps)
    force = np.repeat(raw[:, 2:4], repeat, axis=0)
    assert len(force) == 7680
    hits = np.flatnonzero(raw[:, 0])
    touch = int(repeat[:hits[0]].sum()) if len(hits) else len(force)
    return touch, supports(footfalls(force, UNIT))


def run_walk(x, snap, h, cmd, when):
    grid(x, h)
    x.restore(snap)
    x.audit.clear()
    d, p, a = x.d, x.p, x.motor
    p.vel_cmd[:] = COMMANDS[cmd]
    p._update_command()
    steps = schedule(h, when)
    raw = np.empty((int(steps.sum()), 9))
    xy = np.empty((TICKS, 2))
    velocity = np.empty(TICKS)
    obs = np.empty((TICKS, 20))
    up = np.empty(TICKS)
    targets = np.empty((480, len(a.q_target)))
    torque = np.empty((480, len(a.act_indexes)))
    rng = copy.deepcopy(p.bam_delay.rng)
    lags = rng.integers(3, 7, size=480)
    for i in range(TICKS):
        k0 = x.physics_count
        p.apply_action(p.infer())
        for j in range(4):
            t = i*4+j
            p.bam_delay.apply(a)
            assert np.array_equal(a.q_target, p.bam_delay.history[-1-lags[t]])
            a.update()
            x.motor_count += 1
            targets[t] = a.q_target
            torque[t] = a._prev_motor_torque
            assert np.array_equal(torque[t], d.ctrl[a.act_indexes])
            # As in Duck._tick, no force refresh at a motor boundary.
            if steps[t] != x.substeps:
                grid(x, .005/int(steps[t]))
            for _ in range(x.substeps):
                old = x.z
                x._apply()
                mj.mj_step(x.m, d)
                row = raw[x.physics_count]
                x.physics_count += 1
                x.r += x.rate * (.5*(old+x.z)-x.r)
                row[:6] = x._contacts()
                row[6:] = x.z, x.r, d.xmat[x.root, 8]
            if when >= 0 and t == when//5:
                grid(x, h)
        x._apply()
        mj.mj_forward(x.m, d)
        raw[x.physics_count-1, 0] = max(raw[x.physics_count-1, 0], x.pad in d.contact.geom)
        x.tick += 1
        obs[i] = x.observe()
        xy[i] = (d.xpos[x.root, :2]-x.start) @ x.basis
        up[i] = min(d.xmat[x.root, 8], raw[k0:x.physics_count, 8].min())
        velocity[i] = d.qvel[x.vel:x.vel+2] @ x.basis[:, 1]
    err = abs(d.time-x.t0-2.4)
    assert x.motor_count == len(x.audit) == 480 and x.tick == 120
    assert x.physics_count == len(raw) and err < 1e-9 and not d.warning.number.any()
    assert p.bam_delay.rng.bit_generator.state == rng.bit_generator.state
    assert all(np.isfinite(v).all() for v in (xy, velocity, obs, raw, targets, torque, up))
    touch, events = contact(raw, steps)
    # This digest matches the archived native layout for a uniform step.
    trace = dict(xy=xy, upright=up, sensors=obs, raw=raw, tick=np.arange(1,121),
                 cmd=np.tile(p.command[:3], (TICKS, 1)))
    return dict(xy=xy*1000, vy=velocity*1000, obs=obs, touch=touch, events=events,
                target=targets, torque=torque, sha=trace_digest(trace), alignment=up.min(),
                steps=x.physics_count, err=err, delay=hashlib.sha256(lags.astype('<i8')).hexdigest())


def order(a, ms=2400):
    return ''.join('LR'[e[2]] for e in a['events'] if e[0]+32 <= ms*3.2) or '-'


def onset(a, k):
    return a['events'][k][0]*.3125 if len(a['events'])>k else None


def first(diff):
    hit = np.flatnonzero(diff)
    return int(hit[0])*5 if len(hit) else None


def compare(ref, alt, when):
    assert ref['delay'] == alt['delay']
    start = max(0, when)
    n = start//20
    for name in ('obs','xy','vy'):
        assert np.array_equal(ref[name][:n], alt[name][:n])
    delta = alt['xy']-ref['xy']
    dv = alt['vy']-ref['vy']
    dq, dt = (abs(alt[k]-ref[k]).max(axis=1) for k in ('target','torque'))
    if when >= 0:
        assert not dq[:4*n+1].any() and not dt[:4*n+1].any()
        assert abs(alt['steps']-ref['steps']) == 8
    meta = dict(start_ms=when, physics=alt['steps'], clock_s=alt['err'], alignment=alt['alignment'],
                touch_ms=alt['touch']*.3125 if alt['touch']<7680 else None, order=order(alt),
                first_ms=onset(alt,0), second_ms=onset(alt,1), target_first_ms=first(dq),
                torque_first_ms=first(dt), delay_sha=alt['delay'], sha256=alt['sha'])
    metrics = []
    for end in (start+20,start+100,start+400,2400):
        k = end//20-1
        m = end//5-1
        metrics.append(dict(start_ms=when, end_ms=end, dx_mm=delta[k,0], dy_mm=delta[k,1],
                            xy_mm=np.linalg.norm(delta[k]), dvy_mm_s=dv[k],
                            target_max_rad=dq[m], torque_max_Nm=dt[m],
                            ref_order=order(ref,end), order=order(alt,end)))
    return meta, metrics


def inputs():
    with (ROOT/'results/local14/paths.csv').open() as f:
        return {(int(r['seed']),r['plate'],float(r['dt_ms']),int(r['command'])):r['sha256']
                for r in csv.DictReader(f)}


def group(args):
    assets, seed, h, cmd = args
    start = time.monotonic()
    expected = inputs()
    x = DofIndexedDuck(assets)
    x.vel = int(x.m.joint('trunk_base_freejoint').dofadr[0])
    rows, signals = [], []
    both = {}
    for plate, tau in SURFACES:
        key = dict(seed=seed, plate=plate, dt_ms=h*1000, command=cmd)
        configure(x,seed,tau,h)
        snap = x.snapshot()
        ref = run_walk(x,snap,h,cmd,NATIVE)
        assert ref['sha'] == expected[seed,plate,1000*h,cmd], (key,ref['sha'])
        # Repeat using the unchanged public implementation from the identical launch.
        x.restore(snap)
        assert trace_digest(x.advance(cmd,120)) == ref['sha']
        for when in (NATIVE,FULL,*TIMES):
            alt = ref if when == NATIVE else run_walk(x,snap,h,cmd,when)
            meta, ticks = compare(ref,alt,when)
            if plate == 'fast':
                both[when] = (alt['obs'],alt['touch'])
            else:
                obs, touch = both[when]
                pre = min(touch,alt['touch'])//64
                assert np.array_equal(obs[:pre],alt['obs'][:pre])
            rows.append(dict(**key,**meta))
            signals.extend(dict(**key,**r) for r in ticks)
            if when in (FULL,100,200,300,400):
                print(seed,cmd,h,plate,when,round(time.monotonic()-start,1),flush=True)
    return rows, signals


def main():
    from report import save
    p = argparse.ArgumentParser()
    p.add_argument('assets',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--workers',type=int,default=6)
    args = p.parse_args()
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    jobs = [(args.assets,s,h,c) for h,s,c in itertools.product(FINE[::-1],STARTS,ACTIONS)]
    rows, signals = [], []
    with ProcessPoolExecutor(max_workers=args.workers,max_tasks_per_child=1) as pool:
        for a,b in pool.map(group,jobs):
            rows.extend(a)
            signals.extend(b)
    save(args.out,rows,signals)


if __name__ == '__main__':
    main()
