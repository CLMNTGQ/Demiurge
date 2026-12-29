"""Reproduce the deterministic Demiurge oscillator-1 engineering panel."""
import argparse
import csv
import hashlib
from itertools import product
import json
from math import exp, sin, sqrt
from pathlib import Path
import platform

import mujoco as mj
import numpy as np


ROOT = Path(__file__).resolve().parent
CONFIGS = ((.55,100,.04),(.55,340,.28),(1.45,100,.28),(1.45,340,.04),
           (1.,200,.16),(1.,200,.04),(1.,200,.28))
SPEEDS = (.15,.50,.24,.42,.60)
CASES = [(level,*config,speed) for level,config,speed in product(range(4),CONFIGS,SPEEDS)]
TIMES = np.arange(20,501,20)
STEPS = (500,250,125)  # microseconds
TOL_MM = .001


def guide(level,mass,k,step_us,secondary=.45,link=95.):
    """Compile the horizontal primary slide, auxiliary state and optional secondary slide."""
    def slide(name,m,k,c):
        return f"""<body name="{name}">
          <inertial pos="0 0 0" mass="{m}" diaginertia=".01 .01 .01"/>
          <joint name="{name}" type="slide" axis="1 0 0" stiffness="{k}" damping="{c}"/>
        </body>"""
    bodies = slide("x",mass,k,3.)
    tendon = ""
    if level >= 1:
        bodies += slide("r",1.,0.,0.)
    if level == 3:
        bodies += slide("y",secondary,140.,1.2)
        tendon = f"""<tendon>
          <fixed name="link" stiffness="{link}" damping="1" springlength="0">
            <joint joint="x" coef="1"/>
            <joint joint="y" coef="-1"/>
          </fixed>
        </tendon>"""
    return mj.MjModel.from_xml_string(f"""<mujoco>
      <option integrator="RK4" timestep="{step_us/1e6}" gravity="0 0 0"/>
      <worldbody>{bodies}</worldbody>{tendon}
    </mujoco>""")


def native(case,step_us,secondary=.45,link=95.):
    """Install a callback only during this fresh run. Execute in a dedicated process."""
    if mj.get_mjcb_passive() is not None:
        raise RuntimeError("The guide needs a clean MuJoCo callback environment")
    level,mass,k,tau,speed = case
    model = guide(level,mass,k,step_us,secondary,link)
    data = mj.MjData(model)
    mj.mj_resetData(model,data)
    data.qvel[0] = speed
    signature = mj.mjtState.mjSTATE_INTEGRATION
    trace = np.empty((len(TIMES),mj.mj_stateSize(model,signature)))
    peak = 0.
    calls = 0

    def memory(m,d):
        nonlocal calls,peak
        x,r = d.qpos[0],d.qpos[1]
        d.qfrc_passive[1] += (d.qvel[0]-d.qvel[1])/tau
        d.qfrc_passive[0] -= 80*(x-r)
        if level>=2 and x>.010:
            d.qfrc_passive[0] -= 260*(x-.010)
        peak = max(peak,abs(x-r-tau*d.qvel[1]))
        calls += 1

    displacement = np.empty(len(TIMES))
    clock = 0.
    n = 20_000//step_us
    if n*step_us != 20_000:
        raise ValueError("Invalid sample grid")
    if level:
        mj.set_mjcb_passive(memory)
    try:
        for i,ms in enumerate(TIMES):
            mj.mj_step(model,data,nstep=n)
            clock = max(clock,abs(data.time-ms/1000))
            mj.mj_getState(model,data,trace[i],signature)
            displacement[i] = 1000*data.qpos[0]
            if level:
                peak = max(peak,abs(data.qpos[0]-data.qpos[1]-tau*data.qvel[1]))
    finally:
        if level:
            mj.set_mjcb_passive(None)
    if calls != (4*len(TIMES)*n if level else 0):
        raise RuntimeError(f"Unexpected passive callback count {calls}")
    if not np.isfinite(trace).all():
        raise FloatingPointError("Nonfinite integration state")
    return trace,displacement,clock,float(peak),int(sum(data.warning.number))


def reference(case,secondary=.45,link=95.):
    """First-order scalar reference with a distinct implementation of the memory."""
    level,mass,k,tau,speed = case
    dt = 1/16000
    state = (0.,speed,0.,0.,0.)

    def rate(x,v,r,y,w):
        drag = 3*v + k*x
        if level:
            drag += 80*(x-r)
        if level>=2:
            drag += 260*max(x-.01,0.)
        coupled = link*(x-y)+v-w if level==3 else 0.
        return (v,-(drag+coupled)/mass,(x-r)/tau if level else 0.,
                w,(coupled-140*y-1.2*w)/secondary)

    def advance(q,h):
        return tuple(a+h*b for a,b in zip(state,q))

    result = []
    for _ in TIMES:
        for _ in range(320):
            a = rate(*state)
            b = rate(*advance(a,.5*dt))
            c = rate(*advance(b,.5*dt))
            d = rate(*advance(c,dt))
            state = advance((p+2*q+2*r+s for p,q,r,s in zip(a,b,c,d)),dt/6)
        result.append(1000*state[0])
    return np.array(result)


def exact(case):
    level,mass,k,_,speed = case
    if level!=0:
        raise ValueError("Only the linear reference has an exact solution here")
    gamma = 3/(2*mass)
    omega = sqrt(k/mass-gamma**2)
    return np.array([1000*speed*exp(-gamma*t)*sin(omega*t)/omega for t in TIMES/1000])


def write(path,rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:format(v,'.14g') if isinstance(v,float) else v for k,v in row.items()})


def maxgap(a,b):
    return float(np.max(np.abs(a-b)))


def panel():
    forward = {}
    for i,case in enumerate(CASES):
        for h in STEPS:
            forward[i,h] = native(case,h)
    replay = {}
    for (i,h),run in reversed(forward.items()):
        reverse = native(CASES[i],h)
        replay[i,h] = (run[0].tobytes()==reverse[0].tobytes()
                       and run[1].tobytes()==reverse[1].tobytes() and run[2:]==reverse[2:])
    cases,samples = [],[]
    for i,case in enumerate(CASES):
        level,mass,k,tau,speed = case
        ref = reference(case)
        runs = [forward[i,h] for h in STEPS]
        xs = [run[1] for run in runs]
        gaps = [maxgap(x,ref) for x in xs]
        linear = max(maxgap(x,exact(case)) for x in [*xs,ref]) if level==0 else None
        clock = max(run[2] for run in runs)
        invariant = max(run[3] for run in runs)
        warnings = sum(run[4] for run in runs)
        repeat = all(replay[i,h] for h in STEPS)
        adjacent = maxgap(xs[1],xs[2])
        passed = (repeat and not warnings and clock<1e-9 and invariant<1e-10
                  and adjacent<=TOL_MM and gaps[2]<=TOL_MM and (linear is None or linear<=TOL_MM))
        cases.append(dict(id=i,level=level,mass_kg=mass,k_N_m=k,tau_s=tau,speed_m_s=speed,
                          h500_error_mm=gaps[0],h250_error_mm=gaps[1],h125_error_mm=gaps[2],
                          fine_pair_mm=adjacent,linear_error_mm=linear,clock_s=clock,
                          invariant_m=invariant,warnings=warnings,repeat=int(repeat),passed=int(passed)))
        for j,ms in enumerate(TIMES):
            samples.append(dict(id=i,ms=ms,reference_mm=ref[j],h500_mm=xs[0][j],
                                h250_mm=xs[1][j],h125_mm=xs[2][j]))
    contrasts = []
    for level,speed in product(range(4),SPEEDS):
        a,b = [CASES.index((level,1.,200,tau,speed)) for tau in (.04,.28)]
        for h in STEPS:
            delta = forward[a,h][1]-forward[b,h][1]
            contrasts.append(dict(level=level,speed_m_s=speed,dt_us=h,fast_id=a,slow_id=b,
                                  delta_200_mm=delta[9],max_abs_mm=float(abs(delta).max()),
                                  null_ok=int(not delta.any()) if level==0 else None))
    return {'cases':cases,'samples':samples,'contrasts':contrasts}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(out):
    tables = panel()
    out.mkdir(exist_ok=True,parents=True)
    for name,rows in tables.items():
        write(out/(name+'.csv'),rows)
    ok = all(r['passed'] for r in tables['cases']) and all(r['null_ok']!=0 for r in tables['contrasts'])
    record = dict(schema='demiurge/oscillator-1',python=platform.python_version(),numpy=np.__version__,
                  mujoco=mj.__version__,dt_us=list(STEPS),reference_us=62.5,sample_ms=20,
                  displacement='x along the slide axis in mm, zero at launch',initial='rest except x velocity',
                  streams=[],external_assets=[],scope='exposed deterministic engineering panel',
                  inputs={s:digest(ROOT/s) for s in ('DESIGN.md','oscillator.py')},
                  outputs={s+'.csv':digest(out/(s+'.csv')) for s in tables},passed=ok)
    (out/'manifest.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n')
    print(sum(r['passed'] for r in tables['cases']),"of",len(CASES),"cases passed")
    if not ok:
        raise RuntimeError("Fixture check failed. See all archived rows.")


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    run(parser.parse_args().out)
