#!/usr/bin/env python3
"""Create the CP02 native Blender 2D curve control fixture.

Run only inside Blender with --background. The emitted .blend is the
authoritative geometry; SVGs are derived later by the serializer.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy
from mathutils import Vector

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cp02_geometry import COVER_SPLINES_BEFORE_EDIT, PAPER_SPLINES
from cp02_contract import validate_scene


ROOT_COLLECTIONS = ("REFERENCE_3D", "CAMERAS_AND_LANDMARKS", "ICON_VECTOR")
CONTROL_LABEL = "CP02 - CONTROL PATH, NOT ARTWORK"
FORBIDDEN_BPY_DATA_STORES = (
    "actions",
    "armatures",
    "brushes",
    "cache_files",
    "cameras",
    "fonts",
    "grease_pencils",
    "grease_pencils_v3",
    "hair_curves",
    "images",
    "lattices",
    "libraries",
    "lights",
    "lightprobes",
    "linestyles",
    "masks",
    "metaballs",
    "movieclips",
    "node_groups",
    "paint_curves",
    "palettes",
    "particles",
    "pointclouds",
    "shape_keys",
    "sounds",
    "speakers",
    "texts",
    "textures",
    "volumes",
    "worlds",
)


def reset_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    scene = bpy.context.scene
    for child in list(bpy.context.scene.collection.children):
        bpy.context.scene.collection.children.unlink(child)
    for collection in list(bpy.data.collections):
        bpy.data.collections.remove(collection)
    for store_name in ("meshes", "curves", "materials", *FORBIDDEN_BPY_DATA_STORES):
        store = getattr(bpy.data, store_name, None)
        if store is None:
            continue
        for datablock in list(store):
            try:
                store.remove(datablock)
            except TypeError:
                store.remove(datablock, do_unlink=True)
    for scene_block in list(bpy.data.scenes):
        if scene_block != scene:
            bpy.data.scenes.remove(scene_block)


ALLOWED_MATERIAL_NODES = {"ShaderNodeBsdfPrincipled", "ShaderNodeOutputMaterial"}


def material(name: str, semantic_id: str, order: int, srgb_hex: str, rgba: tuple[float, float, float, float]) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    # Blender 5.2 ignores Material.use_nodes=False and always owns a node tree.
    # Keep the default Principled+Output graph and bind Base Color to the same
    # declared sRGB fill. Gradients, textures, and extra shader nodes stay out.
    tree = mat.node_tree
    if tree is None:
        raise RuntimeError(f"{name} was created without a shader node tree")
    observed = {node.bl_idname for node in tree.nodes}
    if observed != ALLOWED_MATERIAL_NODES:
        raise RuntimeError(f"{name} default shader graph is not a solid Principled fill: {sorted(observed)}")
    principled = next(node for node in tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled")
    principled.inputs["Base Color"].default_value = rgba
    mat["cal02_material_role"] = "solid_srgb_fill"
    mat["cal02_semantic_id"] = semantic_id
    mat["cal02_order"] = order
    mat["cal02_srgb_fill_hex"] = srgb_hex
    mat["cal02_authoritative_color_space"] = "sRGB"
    return mat


def scene_root(name: str) -> bpy.types.Collection:
    collection = bpy.data.collections.new(name)
    collection["cal02_contract"] = CONTROL_LABEL
    collection["cal02_collection_role"] = "scene_root"
    collection["cal02_semantic_id"] = name
    bpy.context.scene.collection.children.link(collection)
    return collection


def add_unrelated_probe(reference_3d: bpy.types.Collection) -> None:
    mesh = bpy.data.meshes.new("CP02_Unrelated_3D_probe_mesh")
    mesh.from_pydata(
        [(-16.0, -16.0, -16.0), (16.0, -16.0, -16.0), (0.0, 18.0, -16.0), (0.0, 0.0, 18.0)],
        [],
        [(0, 1, 2), (0, 1, 3), (1, 2, 3), (2, 0, 3)],
    )
    mesh.update()
    obj = bpy.data.objects.new("CP02_Unrelated_3D_probe", mesh)
    obj["cal02_contract"] = CONTROL_LABEL
    obj["cal02_sanctioned_nonvector_probe"] = True
    obj["cal02_semantic_id"] = "REFERENCE_3D_PROBE_01"
    obj["cal02_order"] = 1
    obj["cal02_export_impact"] = "must_not_affect_icon_vector_audit_or_svg_hashes"
    reference_3d.objects.link(obj)


def make_curve_object(
    name: str,
    layer_id: str,
    path_id: str,
    group: str,
    group_order: int,
    path_order: int,
    svg_fill_rule: str,
    blender_fill_rule: str,
    blender_fill_solver: str,
    srgb_hex: str,
    splines: list[list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]]],
    mat: bpy.types.Material,
) -> bpy.types.Object:
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "2D"
    curve.resolution_u = 32
    curve.render_resolution_u = 32
    curve.fill_mode = "BOTH"
    curve.fill_rule = blender_fill_rule
    curve.fill_solver = blender_fill_solver
    curve.bevel_depth = 0
    curve.bevel_resolution = 0
    curve.extrude = 0
    curve.offset = 0
    curve.use_fill_caps = True
    curve.materials.append(mat)
    for points in splines:
        spline = curve.splines.new("BEZIER")
        spline.bezier_points.add(len(points) - 1)
        spline.use_cyclic_u = True
        for point, (co, left, right) in zip(spline.bezier_points, points):
            point.co = Vector((co[0], co[1], 0.0))
            point.handle_left_type = "FREE"
            point.handle_right_type = "FREE"
            point.handle_left = Vector((left[0], left[1], 0.0))
            point.handle_right = Vector((right[0], right[1], 0.0))
    obj = bpy.data.objects.new(name, curve)
    obj["cal02_contract"] = CONTROL_LABEL
    obj["cal02_group"] = group
    obj["cal02_group_order"] = group_order
    obj["cal02_layer_semantic_id"] = layer_id
    obj["cal02_path_semantic_id"] = path_id
    obj["cal02_path_order"] = path_order
    obj["cal02_svg_fill_rule"] = svg_fill_rule
    obj["cal02_blender_fill_rule"] = blender_fill_rule
    obj["cal02_blender_fill_solver"] = blender_fill_solver
    obj["cal02_srgb_fill_hex"] = srgb_hex
    obj["cal02_authority"] = "blender_native_2d_curves"
    obj.rotation_mode = "XYZ"
    return obj


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)

    reset_scene()
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.frame_start = 1
    scene.frame_end = 1
    scene.frame_set(1)
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene["cal02_contract"] = CONTROL_LABEL
    scene["cal02_vector_authority"] = "blender_native_2d_curves"
    scene["cal02_canvas"] = 1024

    reference_3d = scene_root("REFERENCE_3D")
    scene_root("CAMERAS_AND_LANDMARKS")
    icon_vector = scene_root("ICON_VECTOR")
    add_unrelated_probe(reference_3d)

    paper_collection = bpy.data.collections.new("MATERIAL_01_PAPER")
    paper_collection["cal02_contract"] = CONTROL_LABEL
    paper_collection["cal02_collection_role"] = "material_group"
    paper_collection["cal02_semantic_id"] = "MAT_PAPER"
    paper_collection["cal02_order"] = 1
    cover_collection = bpy.data.collections.new("MATERIAL_02_COVER")
    cover_collection["cal02_contract"] = CONTROL_LABEL
    cover_collection["cal02_collection_role"] = "material_group"
    cover_collection["cal02_semantic_id"] = "MAT_COVER"
    cover_collection["cal02_order"] = 2
    icon_vector.children.link(paper_collection)
    icon_vector.children.link(cover_collection)

    paper_mat = material("CP02_MATERIAL_01_PAPER", "MAT_PAPER", 1, "#ebe6d1", (0.92, 0.90, 0.82, 1.0))
    cover_mat = material("CP02_MATERIAL_02_COVER", "MAT_COVER", 2, "#2e3847", (0.18, 0.22, 0.28, 1.0))

    paper = make_curve_object(
        "CP02_Paper_overlapped_cubic",
        "LAYER_PAPER",
        "PATH_PAPER_OUTER",
        "Paper",
        1,
        1,
        "nonzero",
        "NONZERO",
        "CDT",
        "#ebe6d1",
        [list(spline) for spline in PAPER_SPLINES],
        paper_mat,
    )
    cover = make_curve_object(
        "CP02_Cover_evenodd_compound",
        "LAYER_COVER",
        "PATH_COVER_COMPOUND",
        "Cover",
        2,
        2,
        "evenodd",
        "EVEN_ODD",
        "CDT",
        "#2e3847",
        [list(spline) for spline in COVER_SPLINES_BEFORE_EDIT],
        cover_mat,
    )
    paper_collection.objects.link(paper)
    cover_collection.objects.link(cover)

    _objects, report = validate_scene(expected_fixture_state="before", expected_probe_state="before")
    if report["failures"]:
        raise SystemExit("CP02 exact fixture validation failed before first save: " + "; ".join(report["failures"]))

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


if __name__ == "__main__":
    main()
