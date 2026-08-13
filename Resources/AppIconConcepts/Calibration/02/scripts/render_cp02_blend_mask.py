#!/usr/bin/env python3
"""Render the CP02 curves from Blender as an alpha-mask PNG."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Euler

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cp02_contract import validate_scene


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--resolution", type=int, default=1024)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)

    bpy.ops.wm.open_mainfile(filepath=args.input)
    objects, report = validate_scene(expected_fixture_state="after", expected_probe_state="before")
    if report["failures"]:
        raise SystemExit("CP02 validation failed before Blender mask render: " + "; ".join(report["failures"]))
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = args.resolution
    scene.render.resolution_y = args.resolution
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1

    vector_names = {obj.name for obj in objects}
    for obj in bpy.data.objects:
        obj.select_set(False)
        obj.hide_render = obj.name not in vector_names
        obj.hide_viewport = obj.name not in vector_names
        if obj.name in vector_names:
            obj.location.z = 0

    camera_data = bpy.data.cameras.new("CP02_Temporary_Ortho_Camera")
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = 1024
    camera = bpy.data.objects.new("CP02_Temporary_Ortho_Camera", camera_data)
    bpy.context.collection.objects.link(camera)
    camera.hide_render = False
    camera.hide_viewport = False
    camera.location = (512, 512, 1000)
    camera.rotation_euler = Euler((0, 0, 0), "XYZ")
    scene.camera = camera

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(output)
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
