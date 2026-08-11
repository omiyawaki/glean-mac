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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)

    bpy.ops.wm.open_mainfile(filepath=args.input)
    _objects, before_report = validate_scene()
    if before_report["failures"]:
        raise SystemExit("CP02 validation failed before handle edit: " + "; ".join(before_report["failures"]))
    obj = bpy.data.objects["CP02_Cover_evenodd_compound"]
    spline = obj.data.splines[0]
    point = spline.bezier_points[1]
    point.handle_right = point.handle_right + Vector((18.0, -24.0, 0.0))
    obj["cal02_named_handle_edit"] = "outer_point_02_handle_right_plus_18_minus_24"
    obj["cal02_second_save"] = True
    _objects, after_report = validate_scene()
    if after_report["failures"]:
        raise SystemExit("CP02 validation failed after handle edit: " + "; ".join(after_report["failures"]))
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.output)))


if __name__ == "__main__":
    main()
