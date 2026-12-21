"""Check a single guided support, without the robot. SI units throughout."""

import argparse
import csv
import math
from pathlib import Path

import mujoco as mj
import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
CFG = yaml.safe_load((HERE / "environment.yaml").read_text(encoding="utf-8"))
P, S, B = CFG["plate"], CFG["simulation"], CFG["bench"]


def plate_model(dt, flush=False):
    vals = lambda x: " ".join(map(str, x))
    half = vals([v / 2 for v in P["size_m"]])
    xml = f"""<mujoco model="guided_pad">
      <option timestep="{dt}" gravity="0 0 -{S["gravity_m_s2"]}" integrator="implicitfast"/>
      <worldbody>
        <body name="pad" pos="0 0 -{P["size_m"][2] / 2}" gravcomp="1">
          <joint name="compression" type="slide" axis="{vals(P["axis"])}"
            range="{vals([0.0, P["stroke_m"][1]] if flush else P["stroke_m"])}" limited="true" solreflimit="{vals(P["limit_solref"])}"
            stiffness="{P["k_relaxed_N_m"]}" damping="{P["damping_Ns_m"]}"/>
          <geom name="surface" type="box" size="{half}" mass="{P["mass"]}"
            solref="{vals(S["contact_fixed"]["solref"])}" friction="{vals(S["contact_fixed"]["friction"])}"
            priority="2"/>
        </body>
      </worldbody>
    </mujoco>"""
    return mj.MjModel.from_xml_string(xml)


def run(dt, load, gap, tau, flush=False):
    model = plate_model(dt, flush)
    d = mj.MjData(model)
    r = 0.0
    z = [0.0]
    memory = [r]
    rate = -math.expm1(-dt / tau)
    n = round(B["total_duration_s"] / dt)
    release = round(B["step_duration_s"] / dt)
    for i in range(n):
        old = d.qpos[0]
        # The external rectangular force is a bench load, never a robot contact force.
        force = load if i < release else 0.0
        d.qfrc_applied[0] = (
            force - P["k_maxwell_N_m"] * (old - r) - P["k_extra_N_m"] * max(old - gap, 0.0)
        )
        mj.mj_step(model, d)
        r += rate * (0.5 * (old + d.qpos[0]) - r)
        z.append(float(d.qpos[0]))
        memory.append(r)
    assert not d.warning.number.any() and np.isfinite(z).all() and np.isfinite(memory).all()
    return np.array(z), np.array(memory)


def hold_force(t, tau):
    return B["control_displacement_m"] * (
        P["k_relaxed_N_m"] + P["k_maxwell_N_m"] * math.exp(-t / tau)
    )


def main(dest, flush=False):
    if not __debug__:
        raise RuntimeError("Assertions required")
    assert mj.__version__ == S["mujoco"]
    dest.mkdir(exist_ok=True, parents=True)
    records = []
    for dt in S["sensitivity_dt_s"]:
        for tau in P["relaxation_s"]:
            assert np.max(np.abs(run(dt, 0.0, P["gap_m"][1], tau, flush)[0])) < 1e-10
            for mass in CFG["robot"]["payload_kg"]:
                force = (mass + CFG["robot"]["mass_without_payload"]) * S["gravity_m_s2"]
                for gap in P["gap_m"]:
                    z, r = run(dt, force, gap, tau, flush)
                    end = round(B["step_duration_s"] / dt)
                    record = dict(
                        dt_ms=dt * 1000,
                        tau_s=tau,
                        payload_g=1000 * mass,
                        gap_mm=1000 * gap,
                        force_N=force,
                        min_mm=z.min() * 1000,
                        peak_mm=z.max() * 1000,
                        above_gap_ms=(z[: end + 1] > gap).sum() * dt * 1000,
                        peak_overshoot_mm=max(0, z.max() - P["stroke_m"][1]) * 1000,
                        memory_at_release_mm=r[end] * 1000,
                    )
                    for t in B["sample_times_s"]:
                        record[f"z_{round(t * 1000)}ms_mm"] = 1000 * z[round(t / dt)]
                    records.append(record)
    assert len(records) == 54
    with (dest / "plate.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys(), lineterminator="\n")
        writer.writeheader()
        for row in records:
            writer.writerow({k: f"{v:.10g}" for k, v in row.items()})
    for tau in P["relaxation_s"]:
        print("5 mm hold, tau", tau, "s, at 0.2 s", round(hold_force(0.2, tau), 4), "N")
    print("54 checks on a prescribed force, no MicroDuck episodes.")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--out", type=Path, required=True)
    args.add_argument(
        "--flush", action="store_true", help="Reproduce the initial zero-rebound guide"
    )
    a = args.parse_args()
    main(a.out, a.flush)
