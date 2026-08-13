#!/usr/bin/env python3
"""Serialize supported CP02 Blender 2D curves to deterministic SVG outputs."""

from __future__ import annotations

import argparse
import html
import sys
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cp02_contract import CANVAS, validate_scene
from cp02_geometry import EXPECTED_SVG_D_AFTER_EDIT


def fmt(value: float) -> str:
    return f"{value:.6f}".rstrip("0").rstrip(".")


def svg_y(y: float) -> float:
    return CANVAS - y


def path_for_spline(spline) -> str:
    points = list(spline.bezier_points)
    first = points[0]
    parts = [f"M {fmt(first.co.x)} {fmt(svg_y(first.co.y))}"]
    for idx, point in enumerate(points):
        nxt = points[(idx + 1) % len(points)]
        parts.append(
            "C "
            f"{fmt(point.handle_right.x)} {fmt(svg_y(point.handle_right.y))} "
            f"{fmt(nxt.handle_left.x)} {fmt(svg_y(nxt.handle_left.y))} "
            f"{fmt(nxt.co.x)} {fmt(svg_y(nxt.co.y))}"
        )
    parts.append("Z")
    return " ".join(parts)


def object_path(obj) -> str:
    return " ".join(path_for_spline(spline) for spline in obj.data.splines)


def svg_document(paths: list[str]) -> str:
    body = "\n".join(paths)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CANVAS}" height="{CANVAS}" viewBox="0 0 {CANVAS} {CANVAS}">\n'
        f"{body}\n"
        "</svg>\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)

    bpy.ops.wm.open_mainfile(filepath=args.input)
    objects, report = validate_scene(expected_fixture_state="after", expected_probe_state="either")
    if report["failures"]:
        raise SystemExit("CP02 validation failed before serialization: " + "; ".join(report["failures"]))
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    review_paths = []
    for obj in objects:
        group = html.escape(str(obj.get("cal02_group")), quote=True)
        layer_id = html.escape(str(obj.get("cal02_layer_semantic_id")), quote=True)
        path_id = html.escape(str(obj.get("cal02_path_semantic_id")), quote=True)
        group_order = int(obj.get("cal02_group_order"))
        path_order = int(obj.get("cal02_path_order"))
        fill_rule = html.escape(str(obj.get("cal02_svg_fill_rule")), quote=True)
        raw_path = object_path(obj)
        expected_path = EXPECTED_SVG_D_AFTER_EDIT.get(str(obj.get("cal02_path_semantic_id")))
        if raw_path != expected_path:
            raise SystemExit(
                f"CP02 serialized cubic path differs from pure fixture authority for {obj.name}: "
                f"expected={expected_path!r} observed={raw_path!r}"
            )
        path = html.escape(raw_path, quote=True)
        fill = html.escape(str(obj.get("cal02_srgb_fill_hex")), quote=True)
        element = (
            f'  <g id="{layer_id}" data-cal02-group="{group}" data-cal02-order="{group_order}">\n'
            f'    <path id="{path_id}" data-cal02-order="{path_order}" d="{path}" fill="{fill}" fill-rule="{fill_rule}"/>\n'
            "  </g>"
        )
        review_paths.append(element)
        group_svg = svg_document([element])
        (out_dir / f"{group}.svg").write_text(group_svg, encoding="utf-8")
    (out_dir / "cp02-review.svg").write_text(svg_document(review_paths), encoding="utf-8")


if __name__ == "__main__":
    main()
