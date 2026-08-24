#!/usr/bin/env python3
"""Original Glean ginkgo vectors. Inspired by a user-chosen warm leaf, not a trace."""

from __future__ import annotations

import math
from pathlib import Path

CANVAS = 1024
# Built in local coords (junction at origin, blade up, stem down), then
# rotated and translated so the whole leaf is optically centered.
TILT = math.radians(10)  # slight down-left stem, like the pencil drawing
R_OUTER = 355
HALF_SPAN = math.radians(92)
N_LOBES = 9
SAFE = 92
STEM_LEN = 250
VEIN_COUNT = 17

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


def rot(x: float, y: float) -> tuple[float, float]:
    """Local (x right, y down, origin at junction) -> tilted local."""
    c, s = math.cos(TILT), math.sin(TILT)
    return x * c - y * s, x * s + y * c


def polar(radius: float, theta_from_up: float) -> tuple[float, float]:
    """theta=0 is up (-Y). Positive theta is clockwise (toward +X, given y-down)."""
    angle = -math.pi / 2 + theta_from_up
    return radius * math.cos(angle), radius * math.sin(angle)


def r_edge(theta: float) -> float:
    u = theta / HALF_SPAN
    scallop = 0.070 * math.cos(N_LOBES * math.pi * (u + 1) / 2.0)
    notch = -0.022 * math.exp(-(u / 0.14) ** 2)
    return R_OUTER * (1.0 + scallop + notch)


def blade_local() -> list[tuple[float, float]]:
    steps = 220
    outer = [
        polar(
            r_edge(-HALF_SPAN + (2 * HALF_SPAN) * i / steps),
            -HALF_SPAN + (2 * HALF_SPAN) * i / steps,
        )
        for i in range(steps + 1)
    ]

    def shoulder(theta_sign: float) -> list[tuple[float, float]]:
        """Concave waist from outer fan corner in to the petiole."""
        start = polar(r_edge(theta_sign * HALF_SPAN), theta_sign * HALF_SPAN)
        # Pull the side down and in so the stem end is a C-curve, not a straight V.
        waist = polar(R_OUTER * 0.32, theta_sign * math.radians(112))
        petiole = (0.0, 4.0)
        pts: list[tuple[float, float]] = []
        for i in range(1, 18):
            t = i / 17
            omt = 1 - t
            x = omt * omt * start[0] + 2 * omt * t * waist[0] + t * t * petiole[0]
            y = omt * omt * start[1] + 2 * omt * t * waist[1] + t * t * petiole[1]
            pts.append((x, y))
        return pts

    right = shoulder(1.0)
    left = list(reversed(shoulder(-1.0)))
    return outer + right + left


def stem_local() -> list[tuple[float, float]]:
    head_w, tip_w, curve = 40.0, 12.0, 26.0
    pts_l: list[tuple[float, float]] = []
    pts_r: list[tuple[float, float]] = []
    n = 14
    for i in range(n):
        s = i / (n - 1)
        y = -48 + s * (STEM_LEN + 48)
        w = head_w + (tip_w - head_w) * s
        bow = curve * 4 * s * (1 - s)
        pts_l.append((-w / 2 + bow, y))
        pts_r.append((w / 2 + bow, y))
    return pts_l + list(reversed(pts_r))


def vein_local() -> list[tuple[tuple[float, float], tuple[float, float], float]]:
    segs: list[tuple[tuple[float, float], tuple[float, float], float]] = []
    for i in range(VEIN_COUNT):
        u = i / (VEIN_COUNT - 1)
        theta = -HALF_SPAN * 0.90 + u * (2 * HALF_SPAN * 0.90)
        r0 = 10.0
        r1 = r_edge(theta) - 16.0
        width = 5.8
        segs.append((polar(r0, theta), polar(r1, theta), width))
    return segs


def all_points() -> list[tuple[float, float]]:
    pts = list(blade_local()) + list(stem_local())
    return [rot(x, y) for x, y in pts]


def centering_offset() -> tuple[float, float]:
    pts = all_points()
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    # Optical center: the fan is the mass, so bias slightly toward the blade.
    mid_x = (min(xs) + max(xs)) / 2
    mid_y = (min(ys) + max(ys)) / 2 - 18
    return CANVAS / 2 - mid_x, CANVAS / 2 - mid_y


OX, OY = 0.0, 0.0


def xf(x: float, y: float) -> tuple[float, float]:
    rx, ry = rot(x, y)
    return rx + OX, ry + OY


def path_from_local(pts: list[tuple[float, float]]) -> str:
    q = [xf(x, y) for x, y in pts]
    d = [f"M {q[0][0]:.2f} {q[0][1]:.2f}"]
    for x, y in q[1:]:
        d.append(f"L {x:.2f} {y:.2f}")
    d.append("Z")
    return " ".join(d)


def svg_doc(body: str) -> str:
    return (
        f'<svg width="{CANVAS}" height="{CANVAS}" viewBox="0 0 {CANVAS} {CANVAS}" '
        'fill="none" xmlns="http://www.w3.org/2000/svg">\n'
        f"{body}"
        "</svg>\n"
    )


def write_layers(out_dir: Path) -> None:
    global OX, OY
    OX, OY = centering_offset()
    out_dir.mkdir(parents=True, exist_ok=True)
    blade_d = path_from_local(blade_local())
    stem_d = path_from_local(stem_local())
    veins = [(xf(*a), xf(*b), w) for a, b, w in vein_local()]
    names = {
        "default": ("01-stem.svg", "02-blade.svg", "03-veins.svg"),
        "dark": ("01-stem-dark.svg", "02-blade-dark.svg", "03-veins-dark.svg"),
        "tinted": ("01-stem-tinted.svg", "02-blade-tinted.svg", "03-veins-tinted.svg"),
    }
    stem_pts = [xf(*p) for p in stem_local()]
    blade_pts = [xf(*p) for p in blade_local()]
    for appearance, (stem_name, blade_name, vein_name) in names.items():
        pal = PALETTES[appearance]
        bx0, by0 = min(p[0] for p in blade_pts), min(p[1] for p in blade_pts)
        bx1, by1 = max(p[0] for p in blade_pts), max(p[1] for p in blade_pts)
        blade = (
            "  <defs>\n"
            f'    <linearGradient id="blade" x1="{bx0:.1f}" y1="{by0:.1f}" '
            f'x2="{bx1:.1f}" y2="{by1:.1f}" gradientUnits="userSpaceOnUse">\n'
            f'      <stop stop-color="{pal["blade"][0]}"/>\n'
            f'      <stop offset="1" stop-color="{pal["blade"][1]}"/>\n'
            "    </linearGradient>\n"
            "  </defs>\n"
            f'  <path d="{blade_d}" fill="url(#blade)"/>\n'
        )
        sx0, sy0 = stem_pts[0]
        sx1, sy1 = stem_pts[len(stem_pts) // 2]
        stem = (
            "  <defs>\n"
            f'    <linearGradient id="stem" x1="{sx0:.1f}" y1="{sy0:.1f}" '
            f'x2="{sx1:.1f}" y2="{sy1:.1f}" gradientUnits="userSpaceOnUse">\n'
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
    global OX, OY
    OX, OY = centering_offset()
    pts = [xf(x, y) for x, y in all_points()]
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
