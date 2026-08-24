#!/usr/bin/env python3
"""Original Glean ginkgo vectors. Inspired by a user-chosen warm leaf, not a trace."""

from __future__ import annotations

import math
from pathlib import Path

CANVAS = 1024
CX, CY = 528, 448
STEM_ANGLE = math.radians(122)
BLADE_MID = STEM_ANGLE + math.pi
R_OUTER = 372
R_INNER = 18
HALF_SPAN = math.radians(88)
N_LOBES = 7
SAFE = 88

PALETTES = {
    "default": {
        "blade": ("#F2B24A", "#E09020"),
        "stem": ("#D0722C", "#7A3A16"),
        "vein": "#8A4A18",
    },
    "dark": {
        "blade": ("#F4B84E", "#E29422"),
        "stem": ("#D57832", "#8A4218"),
        "vein": "#6E3812",
    },
    "tinted": {
        "blade": ("#E8E8E8", "#D0D0D0"),
        "stem": ("#C8C8C8", "#9A9A9A"),
        "vein": "#B0B0B0",
    },
}


def xy(radius: float, theta_from_mid: float) -> tuple[float, float]:
    angle = BLADE_MID + theta_from_mid
    return CX + radius * math.cos(angle), CY + radius * math.sin(angle)


def r_edge(theta: float) -> float:
    u = theta / HALF_SPAN
    scallop = 0.072 * math.cos(N_LOBES * math.pi * (u + 1) / 2.0)
    notch = -0.055 * math.exp(-(u / 0.18) ** 2)
    asym = 0.018 * u
    return R_OUTER * (1.0 + scallop + notch + asym)


def fmt(points: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in points)


def _margin(theta: float) -> list[tuple[float, float]]:
    """Convex side from outer edge in to the petiole."""
    pts: list[tuple[float, float]] = []
    r_out = r_edge(theta)
    for i in range(1, 16):
        s = i / 15
        r = r_out * (1 - s) ** 1.04 + 4 * s
        bulge = math.sin(math.pi * s) * math.radians(6) * (1 if theta > 0 else -1)
        pts.append(xy(r, theta - bulge))
    return pts


def blade_path() -> str:
    steps = 200
    outer = [
        xy(
            r_edge(-HALF_SPAN + (2 * HALF_SPAN) * i / steps),
            -HALF_SPAN + (2 * HALF_SPAN) * i / steps,
        )
        for i in range(steps + 1)
    ]
    right = _margin(HALF_SPAN)
    left = list(reversed(_margin(-HALF_SPAN)))
    pts = outer + right + left
    d = [f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"]
    for x, y in pts[1:]:
        d.append(f"L {x:.2f} {y:.2f}")
    d.append("Z")
    return " ".join(d)


def stem_path() -> str:
    length = 338
    head_w = 30
    tip_w = 12
    curve = 36
    sa = STEM_ANGLE
    perp = sa + math.pi / 2
    jx, jy = xy(26, 0)

    def point(s: float, side: float, width: float) -> tuple[float, float]:
        # s in [0,1] from junction to tip. Slight clockwise bow.
        bow = curve * 4 * s * (1 - s)
        along_x = jx + (s * length) * math.cos(sa)
        along_y = jy + (s * length) * math.sin(sa)
        along_x += bow * math.cos(perp)
        along_y += bow * math.sin(perp)
        return (
            along_x + side * width * math.cos(perp),
            along_y + side * width * math.sin(perp),
        )

    left = [point(s / 12, -0.5, head_w + (tip_w - head_w) * (s / 12)) for s in range(13)]
    right = [point(s / 12, 0.5, head_w + (tip_w - head_w) * (s / 12)) for s in range(13)]
    tip_cap = point(1.0, 0.0, 0.0)
    d = [f"M {left[0][0]:.2f} {left[0][1]:.2f}"]
    for x, y in left[1:]:
        d.append(f"L {x:.2f} {y:.2f}")
    d.append(f"Q {tip_cap[0]:.2f} {tip_cap[1]:.2f} {right[-1][0]:.2f} {right[-1][1]:.2f}")
    for x, y in reversed(right[:-1]):
        d.append(f"L {x:.2f} {y:.2f}")
    d.append("Z")
    return " ".join(d)


def vein_segments() -> list[tuple[tuple[float, float], tuple[float, float], float]]:
    segs: list[tuple[tuple[float, float], tuple[float, float], float]] = []

    def add(theta0: float, r0: float, theta1: float, r1: float, width: float, depth: int) -> None:
        r1 = min(r1, r_edge(theta1) - 52)
        segs.append((xy(r0, theta0), xy(r1, theta1), width))
        if depth <= 0:
            return
        mid_r = r0 + 0.48 * (r1 - r0)
        mid_th = theta0 + 0.48 * (theta1 - theta0)
        spread = math.radians(9.5) * (0.78 ** (3 - depth))
        add(mid_th, mid_r, theta1 - spread, r1 + 24, width * 0.64, depth - 1)
        add(mid_th, mid_r, theta1 + spread, r1 + 24, width * 0.64, depth - 1)

    add(-math.radians(28), 20, -math.radians(52), R_OUTER, 9.5, 2)
    add(-math.radians(10), 18, -math.radians(18), R_OUTER, 10.0, 3)
    add(math.radians(10), 18, math.radians(18), R_OUTER, 10.0, 3)
    add(math.radians(28), 20, math.radians(52), R_OUTER, 9.5, 2)
    return segs


def svg_doc(body: str) -> str:
    return (
        f'<svg width="{CANVAS}" height="{CANVAS}" viewBox="0 0 {CANVAS} {CANVAS}" '
        'fill="none" xmlns="http://www.w3.org/2000/svg">\n'
        f"{body}"
        "</svg>\n"
    )


def write_layers(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    blade_d = blade_path()
    stem_d = stem_path()
    veins = vein_segments()
    names = {
        "default": ("01-stem.svg", "02-blade.svg", "03-veins.svg"),
        "dark": ("01-stem-dark.svg", "02-blade-dark.svg", "03-veins-dark.svg"),
        "tinted": ("01-stem-tinted.svg", "02-blade-tinted.svg", "03-veins-tinted.svg"),
    }
    for appearance, (stem_name, blade_name, vein_name) in names.items():
        pal = PALETTES[appearance]
        bx0, bx1 = 220, 900
        by0, by1 = 80, 720
        blade = (
            "  <defs>\n"
            f'    <linearGradient id="blade" x1="{bx0}" y1="{by0}" x2="{bx1}" y2="{by1}" '
            'gradientUnits="userSpaceOnUse">\n'
            f'      <stop stop-color="{pal["blade"][0]}"/>\n'
            f'      <stop offset="1" stop-color="{pal["blade"][1]}"/>\n'
            "    </linearGradient>\n"
            "  </defs>\n"
            f'  <path d="{blade_d}" fill="url(#blade)"/>\n'
        )
        sx0, sy0 = xy(0, 0)
        sx1, sy1 = xy(360, math.pi)  # unused; stem gradient along stem
        tipx = CX + 355 * math.cos(STEM_ANGLE)
        tipy = CY + 355 * math.sin(STEM_ANGLE)
        stem = (
            "  <defs>\n"
            f'    <linearGradient id="stem" x1="{sx0:.2f}" y1="{sy0:.2f}" '
            f'x2="{tipx:.2f}" y2="{tipy:.2f}" gradientUnits="userSpaceOnUse">\n'
            f'      <stop stop-color="{pal["stem"][0]}"/>\n'
            f'      <stop offset="1" stop-color="{pal["stem"][1]}"/>\n'
            "    </linearGradient>\n"
            "  </defs>\n"
            f'  <path d="{stem_d}" fill="url(#stem)"/>\n'
        )
        vein_lines = []
        for (x0, y0), (x1, y1), width in veins:
            vein_lines.append(
                f'  <path d="M {x0:.2f} {y0:.2f} L {x1:.2f} {y1:.2f}" '
                f'stroke="{pal["vein"]}" stroke-width="{width:.2f}" '
                'stroke-linecap="round"/>'
            )
        (out_dir / stem_name).write_text(svg_doc(stem), encoding="utf-8")
        (out_dir / blade_name).write_text(svg_doc(blade), encoding="utf-8")
        (out_dir / vein_name).write_text(svg_doc("\n".join(vein_lines) + "\n"), encoding="utf-8")


def bounds_ok() -> None:
    pts = [xy(r_edge(t), t) for t in (-HALF_SPAN, 0.0, HALF_SPAN)]
    jx, jy = xy(0, 0)
    tip = (CX + 338 * math.cos(STEM_ANGLE), CY + 338 * math.sin(STEM_ANGLE))
    pts.extend([jx, jy] if False else [(jx, jy), tip])
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if min(xs) < SAFE or max(xs) > CANVAS - SAFE or min(ys) < SAFE or max(ys) > CANVAS - SAFE:
        raise SystemExit(
            f"leaf exceeds safe area: x={min(xs):.1f}..{max(xs):.1f} "
            f"y={min(ys):.1f}..{max(ys):.1f}"
        )


if __name__ == "__main__":
    bounds_ok()
    dest = Path(__file__).resolve().parents[2] / "AppIcon.icon" / "Assets"
    write_layers(dest)
    print(f"wrote ginkgo layers to {dest}")
