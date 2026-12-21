"""Generate the README figure from both MuJoCo trajectories. No plotting dependency."""

import argparse
from pathlib import Path

from bench import CFG, B, P, S, run


def render(path):
    dt = S["candidate_dt_s"]
    gap = P["gap_m"][1]
    mass = CFG["robot"]["mass_without_payload"] + CFG["robot"]["payload_kg"][-1]
    load = mass * S["gravity_m_s2"]
    release = B["step_duration_s"]
    stop = B["total_duration_s"]

    def x(t):
        return 76 + 850 * t / stop

    def y(z):
        return 326 - 26 * z

    at = round(release / dt)
    blue, red, ink, light = "#006c68", "#b44a18", "#153447", "#d7e3e7"
    body = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="414" viewBox="0 0 960 414" role="img" aria-labelledby="title description">',
        '<title id="title">Démiurge | Plate response under a prescribed force</title>',
        '<desc id="description">MuJoCo simulation of two relaxation times at the same plate load. Positive displacement is downward.</desc>',
        '<rect width="960" height="414" rx="8" fill="#ffffff"/>',
        f'<rect x="76" y="{y(9)}" width="{x(release) - 76}" height="260" fill="#edf4f5"/>',
        '<g font-family="DejaVu Sans, Arial, sans-serif">',
    ]

    def line(x1, y1, x2, y2, stroke=light, w=1, dash="none"):
        body.append(
            f'<path d="M{x1:.2f} {y1:.2f} L{x2:.2f} {y2:.2f}" fill="none" stroke="{stroke}" stroke-width="{w}" stroke-dasharray="{dash}"/>'
        )

    def text(a, b, s, size=15, weight=400, color=ink, anchor="start"):
        body.append(
            f'<text x="{a:.2f}" y="{b:.2f}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{color}">{s}</text>'
        )

    text(32, 35, "Plate displacement (mm)", 21, 700)
    text(926, 35, "MUJOCO   /   ISOLATED PLATE", 14, 700, blue, "end")
    text(x(0) + 8, 76, f"Load on   ·   {load:.2f} N", 16, 700)
    text(x(release) + 10, 76, "Release", 16, 700)
    line(x(release), y(9), x(release), y(-1), "#69818a", 1.3)
    for z in range(0, 9, 2):
        line(76, y(z), 926, y(z), light if z else "#69818a")
        text(56, y(z) + 5, str(z), anchor="end")
    for t in range(9):
        text(x(t / 5), 377, f"{t / 5:.1f}", anchor="middle")
    text(926, 402, "Time (s)", 14, 600, anchor="end")
    line(76, y(1000 * gap), 926, y(1000 * gap), "#546e79", 1.45, "6 5")
    text(925, y(1000 * gap) - 11, f"Extra spring at {gap * 1000:.1f} mm", 15, 600, anchor="end")
    for j, (tau, col) in enumerate(zip(P["relaxation_s"], (blue, red), strict=True)):
        z, _ = run(dt, load, gap, tau)
        points = " ".join(f"{x(t * dt):.2f},{y(1000 * v):.2f}" for t, v in enumerate(z))
        body.append(
            f'<polyline points="{points}" stroke="{col}" stroke-width="3.1" fill="none" stroke-linejoin="round"/>'
        )
        point = y(z[at] * 1000)
        body.append(
            f'<circle cx="{x(release)}" cy="{point}" r="5.2" fill="{col}" stroke="white" stroke-width="1.5"/>'
        )
        text(x(release) - 12, point - 10, f"{z[at] * 1000:.2f} mm", 15, 700, col, "end")
        line(590, 182 + 31 * j, 624, 182 + 31 * j, col, 3)
        text(638, 187 + 31 * j, f"{1000 * tau:.0f} ms relaxation", 16, 700, col)
    body.append("</g></svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(body) + "\n", encoding="utf-8")


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--out", type=Path, required=True)
    render(args.parse_args().out)
