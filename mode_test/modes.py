"""Engineering replay. Isolate mechanical feedback from the grounded link."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json
from pathlib import Path
import platform
import sys

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / 'fixtures'
sys.path.insert(0, str(BASE))
from oscillator import CONFIGS, SPEEDS, TIMES, TOL_MM, digest, guide, maxgap, write

MODES = (('locked', 0), ('mobile', 35), ('mobile', 140), ('mobile', 560))
CASES = [(mode, b, ky, *config, v)
         for (mode, ky), b, config, v in product(MODES, (0, 1), CONFIGS, SPEEDS)]
STEPS = (250, 125)
LEGACY = 'd95d00a61db4c621ce5511cefad54e1a69530a4544070400d6bf16915f5d92c0'
SOURCE = '7575b08e84097f85a8a901c21258bb7da66f5d37c2e3eac1d69042ad496621be'


def build(mode, ky, mass, k, step_us):
    if (mode, ky) not in MODES or step_us not in STEPS:
        raise ValueError('Undefined guide or clock')
    if mode == 'locked':
        # The link is held at the origin. No soft constraint or residual motion.
        model = guide(1, mass, k + 95., step_us)
        model.dof_damping[0] += 1.
    else:
        model = guide(3, mass, k, step_us)
        model.jnt_stiffness[model.joint('y').id] = ky
    return model


def native(case, step_us):
    mode, threshold, ky, mass, k, tau, speed = case
    if mj.get_mjcb_passive() is not None:
        raise RuntimeError('Run the guide in a process with no passive callback')
    model = build(mode, ky, mass, k, step_us)
    data = mj.MjData(model)
    mj.mj_resetData(model, data)
    data.qvel[0] = speed
    signature = mj.mjtState.mjSTATE_INTEGRATION
    trace = np.empty((len(TIMES), mj.mj_stateSize(model, signature)))
    x_mm = np.empty(len(TIMES))
    clock = defect = peak = 0.
    calls = 0

    def passive(m, d):
        nonlocal calls, defect, peak
        x, r = d.qpos[0], d.qpos[1]
        d.qfrc_passive[1] += (d.qvel[0] - d.qvel[1]) / tau
        d.qfrc_passive[0] -= 80 * (x - r)
        if threshold and x > .010:
            d.qfrc_passive[0] -= 260 * (x - .010)
        defect = max(defect, abs(x - r - tau*d.qvel[1]))
        peak = max(peak, x)
        calls += 1

    n = 20_000 // step_us
    mj.set_mjcb_passive(passive)
    try:
        for i, t in enumerate(TIMES):
            mj.mj_step(model, data, nstep=n)
            clock = max(clock, abs(data.time - t/1000))
            defect = max(defect, abs(data.qpos[0] - data.qpos[1] - tau*data.qvel[1]))
            mj.mj_getState(model, data, trace[i], signature)
            x_mm[i] = 1000*data.qpos[0]
    finally:
        mj.set_mjcb_passive(None)
    if calls != 4*n*len(TIMES) or not np.isfinite(trace).all():
        raise RuntimeError('Unexpected integration stages or invalid state')
    return trace, x_mm, float(clock), float(defect), float(peak*1000), int(sum(data.warning.number))


def reference(case):
    """First-order scalar memory and explicit link forces at 0.0625 ms."""
    mode, threshold, ky, mass, k, tau, speed = case
    h = 1/16000
    state = (0., speed, 0., 0., 0.)

    def rate(x, v, r, y, w):
        drag = 3*v + k*x
        drag += 80*(x-r)
        if threshold:
            drag += 260*max(x-.01, 0.)
        link = 95*(x-y) + v-w
        return (v, -(drag+link)/mass, (x-r)/tau, w,
                (link-ky*y-1.2*w)/.45 if mode == 'mobile' else 0.)

    def add(d, step):
        return tuple(a+step*b for a, b in zip(state, d))

    samples = []
    for _ in TIMES:
        for _ in range(320):
            a = rate(*state)
            b = rate(*add(a, .5*h))
            c = rate(*add(b, .5*h))
            d = rate(*add(c, h))
            state = add((p+2*q+2*r+s for p,q,r,s in zip(a,b,c,d)), h/6)
        samples.append(1000*state[0])
    return np.array(samples)


def crossing(x):
    for i, (left, right) in enumerate(zip(x, x[1:])):
        if left > 0 >= right:
            return float(TIMES[i] + 20*left/(left-right))
    return None


def evaluate(setting):
    panel = [(i, c) for i, c in enumerate(CASES) if (c[0], c[2]) == setting]
    runs = {(i, dt): native(c, dt) for i, c in panel for dt in STEPS}
    exact = {}
    for (i, dt), first in reversed(runs.items()):
        other = native(CASES[i], dt)
        exact[i, dt] = (other[0].tobytes() == first[0].tobytes()
                        and other[1].tobytes() == first[1].tobytes() and other[2:] == first[2:])
    cases, samples = [], []
    for i, case in panel:
        mode, threshold, ky, mass, k, tau, speed = case
        coarse, fine = pair = [runs[i, h] for h in STEPS]
        ref = reference(case)
        gap = maxgap(fine[1], ref)
        adjacent = maxgap(coarse[1], fine[1])
        clock = max(p[2] for p in pair)
        defect = max(p[3] for p in pair)
        warnings = sum(p[5] for p in pair)
        repeat = all(exact[i, h] for h in STEPS)
        passed = (repeat and not warnings and clock < 1e-9 and defect < 1e-10
                  and max(gap, adjacent) <= TOL_MM)
        cases.append(dict(id=i, mode=mode, threshold=threshold, ky_N_m=ky,
                          mass_kg=mass, k_N_m=k, tau_s=tau, speed_m_s=speed,
                          h250_error_mm=maxgap(coarse[1],ref), h125_error_mm=gap,
                          fine_pair_mm=adjacent, clock_s=clock, invariant_m=defect,
                          warnings=warnings, repeat=int(repeat), stage_peak_mm=fine[4],
                          engaged=int(threshold and fine[4] > 10),
                          first_zero_ms=crossing(fine[1]), passed=int(passed)))
        samples.extend(dict(id=i, ms=t, reference_mm=ref[j], h125_mm=fine[1][j])
                       for j,t in enumerate(TIMES))
    return cases, samples


def controls(cases, traces):
    rows = []
    index = {case:i for i,case in enumerate(CASES)}
    for setting, config in product(MODES, CONFIGS):
        mode, ky = setting
        ids = [index[mode, b, ky, *config, v] for b, v in product((0,1), (.15,.60))]
        a, b, c, d = ids
        scale_error = maxgap(4*traces[a], traces[b])
        weak = maxgap(traces[a], traces[c])
        strong = maxgap(traces[b], traces[d])
        gate = scale_error <= 1e-9
        if config == (1.,200,.16):
            gate &= cases[c]['stage_peak_mm'] <= 10 and weak == 0.
            gate &= cases[d]['engaged'] and strong > 0.
        rows.append(dict(mode=mode, ky_N_m=ky, weak_off=a, strong_off=b, weak_on=c, strong_on=d,
                         linear_error_mm=scale_error, weak_toggle_mm=weak, strong_toggle_mm=strong,
                         passed=int(gate)))
    return rows


def contrasts(cases, traces):
    rows = []
    for r in cases:
        if r['mode'] == 'locked':
            continue
        i = r['id']
        a = i % (2*len(CONFIGS)*len(SPEEDS))
        if CASES[i][1] != CASES[a][1] or CASES[i][3:] != CASES[a][3:]:
            raise ValueError('Unmatched configurations')
        delta = traces[i]-traces[a]
        t, t0 = r['first_zero_ms'], cases[a]['first_zero_ms']
        rows.append(dict(mobile_id=i, locked_id=a, threshold=r['threshold'], ky_N_m=r['ky_N_m'],
                         delta_200_mm=delta[9], max_abs_mm=float(abs(delta).max()),
                         zero_shift_ms=t-t0 if t is not None and t0 is not None else None))
    return rows


def run(out):
    old = BASE/'results/samples.csv'
    if digest(old) != LEGACY or digest(BASE/'oscillator.py') != SOURCE:
        raise ValueError('Changed engineering reference')
    with ProcessPoolExecutor(max_workers=2) as pool:
        blocks = list(pool.map(evaluate, MODES))
    cases = [r for c,_ in blocks for r in c]
    samples = [r for _,s in blocks for r in s]
    x = np.array([s['h125_mm'] for s in samples]).reshape(len(cases), -1)
    nulls = controls(cases, x)
    legacy = [s for s in samples if 175 <= s['id'] < 210]
    archived = [line.split(',') for line in old.read_text().splitlines()[-len(legacy):]]
    agree = all((str(s['id']-70), str(s['ms']), format(s['reference_mm'], '.14g'),
                 format(s['h125_mm'], '.14g')) == (r[0],r[1],r[2],r[5])
                for s,r in zip(legacy,archived,strict=True))
    out.mkdir(exist_ok=True, parents=True)
    tables = {'cases':cases, 'samples':samples, 'controls':nulls, 'contrasts':contrasts(cases,x)}
    for name,rows in tables.items():
        write(out/(name+'.csv'), rows)
    passed = sum(r['passed'] for r in cases)
    meta = dict(schema='demiurge/grounded-link-1', mujoco=mj.__version__, numpy=np.__version__,
                python=platform.python_version(), cases=len(cases), passed=passed, steps_us=STEPS,
                reversed=len(cases)*len(STEPS), reference_us=62.5, sample_ms=20,
                x='primary displacement in mm after each tick', launch='zero state except v in m/s',
                controls=sum(r['passed'] for r in nulls), old_rows=len(legacy), original_match=agree,
                scope='exposed engineering grid, evaluator only', random_streams=[], assets=[],
                inputs={s:digest(ROOT/s) for s in ('modes.py','DESIGN.md','../fixtures/oscillator.py',
                                                   '../fixtures/results/samples.csv')},
                outputs={name+'.csv':digest(out/(name+'.csv')) for name in tables})
    (out/'manifest.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
    print(f"{passed}/{len(cases)} passed, {meta['controls']}/{len(nulls)} controls, archived match {agree}")
    if passed != len(cases) or meta['controls'] != len(nulls) or not agree:
        raise RuntimeError('Guide check failed. Retain all rows.')


if __name__ == '__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('out', type=Path)
    run(cli.parse_args().out)
