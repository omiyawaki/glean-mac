#!/usr/bin/env python3
"""Edit only the sanctioned CP02 unrelated 3D probe."""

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
from cp02_geometry import UNRELATED_PROBE_EDIT


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)

    bpy.ops.wm.open_mainfile(filepath=args.input)
    _objects, before_report = validate_scene(expected_fixture_state="after", expected_probe_state="before")
    if before_report["failures"]:
        raise SystemExit("CP02 validation failed before unrelated 3D edit: " + "; ".join(before_report["failures"]))
    obj = bpy.data.objects["CP02_Unrelated_3D_probe"]
    vertex_index = int(UNRELATED_PROBE_EDIT["vertex_index"])
    obj.data.vertices[vertex_index].co = obj.data.vertices[vertex_index].co + Vector(UNRELATED_PROBE_EDIT["delta"])
    _objects, after_report = validate_scene(expected_fixture_state="after", expected_probe_state="after")
    if after_report["failures"]:
        raise SystemExit("CP02 validation failed after unrelated 3D edit: " + "; ".join(after_report["failures"]))
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))


if __name__ == "__main__":
    main()
