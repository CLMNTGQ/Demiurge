"""Run checks without robot assets. Only the analytical preparation and plate are tested."""

import math
import tempfile
from pathlib import Path

import numpy as np
from bench import CFG, HERE, B, P, S, hold_force, main


def read(f):
    return np.genfromtxt(f, delimiter=",", names=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    assert all(abs(round(0.005 / h) * h - 0.005) < 1e-12 for h in S["sensitivity_dt_s"])
    for tau in P["relaxation_s"]:
        assert math.isclose(hold_force(0, tau), 10.0)
        assert math.isclose(hold_force(500, tau), 5.5)
    robot = CFG["robot"]
    b = CFG["study_02"]
    assert len(CFG["commands_vx_vy_yaw"]) == 8
    for a in ("direct", "probe", "wait"):
        assert sum(t for _, t in b[a]) == b["fixed_prefix_ticks"]
    assert b["fixed_prefix_ticks"] + b["suffix_ticks"] == b["total_ticks"]
    assert b["direct"][0][0] in b["fixed_prefix_ids"]
    pilot = CFG["pilot_candidate"]
    assert len(robot["payload_kg"]) == len(P["gap_m"]) == 3
    assert len(P["relaxation_s"]) * len(P["gap_m"]) == pilot["main_conditions_per_mass"]
    assert (len(P["relaxation_s"]) + len(P["no_memory_stiffness_N_m"])) * (
        len(P["gap_m"]) + 1
    ) == pilot["all_dynamic_conditions_per_mass"]
    base = (
        pilot["independent_development_families"]
        * pilot["reset_draws"]
        * 3
        * (len(b["fixed_prefix_ids"]) + 2)
        * len(b["suffix_ids"])
    )
    assert base * pilot["main_conditions_per_mass"] == pilot["main_prefix_suffix_branches"]
    assert (
        base * pilot["all_dynamic_conditions_per_mass"]
        == pilot["all_dynamic_prefix_suffix_branches"]
    )
    twin = B["twin_preparation"]
    tau = twin["tau_s"]
    states = [
        1000
        * twin["indentation_m"]
        * (1 - math.exp(-twin["duration_s"] / tau))
        * math.exp(-w / tau)
        for w in twin["rest_s"]
    ]
    print("Prepared internal states in mm", states)
    with tempfile.TemporaryDirectory() as work:
        for flush in [False, True]:
            out = Path(work) / ("flush" if flush else "rebound")
            main(out, flush=flush)
            ref = read(HERE / "results" / ("flush" if flush else "") / "plate.csv")
            val = read(out / "plate.csv")
            assert val.dtype.names == ref.dtype.names
            for field in val.dtype.names:
                np.testing.assert_allclose(val[field], ref[field], rtol=1e-7, atol=1e-8)
            assert np.all(val["peak_overshoot_mm"] == 0)
            a = val[val["dt_ms"] == 2.5]
            fine = val[val["dt_ms"] == 1.25]
            np.testing.assert_array_equal(a["above_gap_ms"] > 0, fine["above_gap_ms"] > 0)
            print("Maximum peak change (mm)", max(abs(a["peak_mm"] - fine["peak_mm"])))
    print("Guide checks and table replay OK. Robot integration and study gates remain untested.")
