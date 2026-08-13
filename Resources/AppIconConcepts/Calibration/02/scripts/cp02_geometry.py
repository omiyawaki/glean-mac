#!/usr/bin/env python3
"""Pure, target-free source of truth for the CP02 control geometry.

The Blender creator consumes these native anchors and handles. Static SVG
fixtures derive their path data from the same values, so a hand-copied SVG can
never silently redefine the acceptance bounds.
"""

from __future__ import annotations

from typing import Final


Point2D = tuple[float, float]
BezierPoint = tuple[Point2D, Point2D, Point2D]
Spline = tuple[BezierPoint, ...]

CANVAS: Final = 1024.0

PAPER_SPLINES: Final[tuple[Spline, ...]] = (
    (
        ((202.0, 268.0), (168.0, 312.0), (254.0, 211.0)),
        ((796.0, 238.0), (659.0, 168.0), (863.0, 332.0)),
        ((842.0, 764.0), (876.0, 608.0), (718.0, 865.0)),
        ((248.0, 810.0), (390.0, 892.0), (128.0, 661.0)),
    ),
)

COVER_SPLINES_BEFORE_EDIT: Final[tuple[Spline, ...]] = (
    (
        ((130.0, 212.0), (86.0, 286.0), (202.0, 120.0)),
        ((684.0, 180.0), (492.0, 88.0), (812.0, 266.0)),
        ((904.0, 668.0), (946.0, 488.0), (748.0, 824.0)),
        ((340.0, 880.0), (546.0, 938.0), (172.0, 712.0)),
    ),
    (
        ((462.0, 458.0), (410.0, 496.0), (516.0, 410.0)),
        ((646.0, 494.0), (594.0, 430.0), (704.0, 568.0)),
        ((556.0, 636.0), (632.0, 632.0), (482.0, 648.0)),
    ),
)

DECLARED_HANDLE_EDIT: Final = {
    "semantic_handle_id": "PATH_COVER_COMPOUND:spline0:point1:handle_right",
    "spline_index": 0,
    "point_index": 1,
    "handle": "handle_right",
    "delta": (18.0, -24.0, 0.0),
    "before": (812.0, 266.0, 0.0),
    "after": (830.0, 242.0, 0.0),
}

UNRELATED_PROBE_EDIT: Final = {
    "semantic_probe_id": "REFERENCE_3D_PROBE_01",
    "vertex_index": 0,
    "delta": (1.0, -1.0, 2.0),
}

PROBE_VERTICES_BEFORE: Final[tuple[tuple[float, float, float], ...]] = (
    (-16.0, -16.0, -16.0),
    (16.0, -16.0, -16.0),
    (0.0, 18.0, -16.0),
    (0.0, 0.0, 18.0),
)

EXPECTED_SEGMENTS: Final = {
    "PATH_PAPER_OUTER": (4,),
    "PATH_COVER_COMPOUND": (4, 3),
}


def cover_splines_after_declared_edit() -> tuple[Spline, ...]:
    """Return an immutable copy with exactly the declared handle edit."""

    mutable = [[list(point) for point in spline] for spline in COVER_SPLINES_BEFORE_EDIT]
    spline_index = int(DECLARED_HANDLE_EDIT["spline_index"])
    point_index = int(DECLARED_HANDLE_EDIT["point_index"])
    before = mutable[spline_index][point_index][2]
    delta = DECLARED_HANDLE_EDIT["delta"]
    mutable[spline_index][point_index][2] = (
        before[0] + delta[0],
        before[1] + delta[1],
    )
    return tuple(
        tuple((tuple(point[0]), tuple(point[1]), tuple(point[2])) for point in spline)
        for spline in mutable
    )


def probe_vertices_after_declared_edit() -> tuple[tuple[float, float, float], ...]:
    """Return the probe vertices after the one sanctioned unrelated edit."""

    index = int(UNRELATED_PROBE_EDIT["vertex_index"])
    delta = UNRELATED_PROBE_EDIT["delta"]
    return tuple(
        (
            vertex[0] + (delta[0] if vertex_index == index else 0.0),
            vertex[1] + (delta[1] if vertex_index == index else 0.0),
            vertex[2] + (delta[2] if vertex_index == index else 0.0),
        )
        for vertex_index, vertex in enumerate(PROBE_VERTICES_BEFORE)
    )


PROBE_VERTICES_AFTER: Final = probe_vertices_after_declared_edit()

FIXTURE_SPLINES: Final = {
    "before": {
        "PATH_PAPER_OUTER": PAPER_SPLINES,
        "PATH_COVER_COMPOUND": COVER_SPLINES_BEFORE_EDIT,
    },
    "after": {
        "PATH_PAPER_OUTER": PAPER_SPLINES,
        "PATH_COVER_COMPOUND": cover_splines_after_declared_edit(),
    },
}

FIXTURE_PROBE_VERTICES: Final = {
    "before": PROBE_VERTICES_BEFORE,
    "after": PROBE_VERTICES_AFTER,
}


def _fmt(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


def svg_path_data(splines: tuple[Spline, ...]) -> str:
    """Serialize the fixture constants with the production cubic mapping."""

    rendered: list[str] = []
    for spline in splines:
        first = spline[0]
        parts = [f"M {_fmt(first[0][0])} {_fmt(CANVAS - first[0][1])}"]
        for index, point in enumerate(spline):
            nxt = spline[(index + 1) % len(spline)]
            parts.append(
                "C "
                f"{_fmt(point[2][0])} {_fmt(CANVAS - point[2][1])} "
                f"{_fmt(nxt[1][0])} {_fmt(CANVAS - nxt[1][1])} "
                f"{_fmt(nxt[0][0])} {_fmt(CANVAS - nxt[0][1])}"
            )
        parts.append("Z")
        rendered.append(" ".join(parts))
    return " ".join(rendered)


PAPER_SVG_D: Final = svg_path_data(PAPER_SPLINES)
COVER_SVG_D_AFTER_EDIT: Final = svg_path_data(cover_splines_after_declared_edit())

EXPECTED_SVG_D_AFTER_EDIT: Final = {
    "PATH_PAPER_OUTER": PAPER_SVG_D,
    "PATH_COVER_COMPOUND": COVER_SVG_D_AFTER_EDIT,
}

# Independently reviewed exact cubic-extrema bounds in SVG coordinates after
# the declared handle edit. The target-free SVG validator recomputes these
# from emitted path data and fails on any disagreement.
EXPECTED_SVG_BOUNDS_AFTER_EDIT: Final = {
    "PATH_PAPER_OUTER": (167.228, 165.679, 692.900, 656.627),
    "PATH_COVER_COMPOUND": (118.586, 128.640, 794.115, 770.407),
}

# Reviewed acceptance contract for the 1024px thresholded union alpha mask.
# The bbox uses half-open output-pixel coordinates and retains the exact cubic
# extrema rather than the three-decimal SVG query presentation above. The
# foreground range deliberately leaves generous rasterization tolerance around
# the analytic filled areas (Paper 406591.25px²; Cover 440675.20px²) and the
# 611791.44px² union-bbox ceiling. It is not a renderer-derived golden count.
EXPECTED_FOREGROUND_BBOX: Final = (118.586494, 128.639810, 912.701219, 899.046677)
FOREGROUND_BBOX_TOLERANCE: Final = 1.0
EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE: Final = (400_000, 620_000)
EXPECTED_FOREGROUND_COMPONENT_COUNT: Final = 1
