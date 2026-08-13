#!/usr/bin/env python3
"""Reopen the CP02 fixture and make one named-handle edit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cp02_contract import validate_scene
from cp02_geometry import DECLARED_HANDLE_EDIT


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)

    bpy.ops.wm.open_mainfile(filepath=args.input)
    _objects, before_report = validate_scene(expected_fixture_state="before", expected_probe_state="before")
    if before_report["failures"]:
        raise SystemExit("CP02 validation failed before handle edit: " + "; ".join(before_report["failures"]))
    obj = bpy.data.objects["CP02_Cover_evenodd_compound"]
    spline = obj.data.splines[int(DECLARED_HANDLE_EDIT["spline_index"])]
    point = spline.bezier_points[int(DECLARED_HANDLE_EDIT["point_index"])]
    point.handle_right = point.handle_right + Vector(DECLARED_HANDLE_EDIT["delta"])
    _objects, after_report = validate_scene(expected_fixture_state="after", expected_probe_state="before")
    if after_report["failures"]:
        raise SystemExit("CP02 validation failed after handle edit: " + "; ".join(after_report["failures"]))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


if __name__ == "__main__":
    main()
