"""Shared CP02 Blender-native vector contract validation."""

from __future__ import annotations

import json
import math
import re
from copy import deepcopy
from typing import Any

import bpy
from mathutils import Matrix

from cp02_geometry import (
    DECLARED_HANDLE_EDIT,
    FIXTURE_PROBE_VERTICES,
    FIXTURE_SPLINES,
)


CANVAS = 1024
CONTROL_LABEL = "CP02 - CONTROL PATH, NOT ARTWORK"
SAFE_ID = re.compile(r"^[A-Z0-9_]+$")
SAFE_NAME = re.compile(r"^[A-Za-z0-9_. -]+$")
SRGB_HEX = re.compile(r"^#[0-9a-f]{6}$")
EXPECTED_ROOTS = ["REFERENCE_3D", "CAMERAS_AND_LANDMARKS", "ICON_VECTOR"]
EXPECTED_GROUPS = [
    {
        "collection_name": "MATERIAL_01_PAPER",
        "semantic_id": "MAT_PAPER",
        "order": 1,
        "group": "Paper",
        "object_name": "CP02_Paper_overlapped_cubic",
        "path_id": "PATH_PAPER_OUTER",
        "layer_id": "LAYER_PAPER",
        "material_name": "CP02_MATERIAL_01_PAPER",
        "srgb_hex": "#ebe6d1",
        "svg_fill_rule": "nonzero",
        "blender_fill_rule": "NONZERO",
        "spline_point_counts": [4],
        "compound_hole_spline_indexes": [],
    },
    {
        "collection_name": "MATERIAL_02_COVER",
        "semantic_id": "MAT_COVER",
        "order": 2,
        "group": "Cover",
        "object_name": "CP02_Cover_evenodd_compound",
        "path_id": "PATH_COVER_COMPOUND",
        "layer_id": "LAYER_COVER",
        "material_name": "CP02_MATERIAL_02_COVER",
        "srgb_hex": "#2e3847",
        "svg_fill_rule": "evenodd",
        "blender_fill_rule": "EVEN_ODD",
        "spline_point_counts": [4, 3],
        "compound_hole_spline_indexes": [1],
    },
]
EXPECTED_PROBE = {
    "collection": "REFERENCE_3D",
    "object_name": "CP02_Unrelated_3D_probe",
    "mesh_name": "CP02_Unrelated_3D_probe_mesh",
    "semantic_id": "REFERENCE_3D_PROBE_01",
}
EXPECTED_ONE_HANDLE_DELTA = {
    "semantic_handle_id": DECLARED_HANDLE_EDIT["semantic_handle_id"],
    "path_semantic_id": "PATH_COVER_COMPOUND",
    "spline_index": DECLARED_HANDLE_EDIT["spline_index"],
    "point_index": DECLARED_HANDLE_EDIT["point_index"],
    "handle": DECLARED_HANDLE_EDIT["handle"],
    "before": list(DECLARED_HANDLE_EDIT["before"]),
    "after": list(DECLARED_HANDLE_EDIT["after"]),
}
SVG_FILL_FOR_BLENDER = {"NONZERO": "nonzero", "EVEN_ODD": "evenodd"}
ALLOWED_HANDLE_TYPES = {"FREE", "ALIGNED", "VECTOR"}
REQUIRED_FILL_SOLVER = "CDT"
SCENE_PROPS = {"cal02_contract", "cal02_vector_authority", "cal02_canvas"}
ROOT_COLLECTION_PROPS = {"cal02_contract", "cal02_collection_role", "cal02_semantic_id"}
MATERIAL_COLLECTION_PROPS = {"cal02_contract", "cal02_collection_role", "cal02_semantic_id", "cal02_order"}
CURVE_OBJECT_PROPS = {
    "cal02_contract",
    "cal02_group",
    "cal02_group_order",
    "cal02_layer_semantic_id",
    "cal02_path_semantic_id",
    "cal02_path_order",
    "cal02_svg_fill_rule",
    "cal02_blender_fill_rule",
    "cal02_blender_fill_solver",
    "cal02_srgb_fill_hex",
    "cal02_authority",
}
PROBE_OBJECT_PROPS = {
    "cal02_contract",
    "cal02_sanctioned_nonvector_probe",
    "cal02_semantic_id",
    "cal02_order",
    "cal02_export_impact",
}
MATERIAL_PROPS = {
    "cal02_material_role",
    "cal02_semantic_id",
    "cal02_order",
    "cal02_srgb_fill_hex",
    "cal02_authoritative_color_space",
}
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


def _round(value: float) -> float:
    return round(float(value), 6)


def _is_zero(value: float) -> bool:
    return abs(float(value)) <= 1e-6


def _is_one(value: float) -> bool:
    return abs(float(value) - 1.0) <= 1e-6


def _finite(value: float) -> bool:
    return math.isfinite(float(value))


def _finite_canvas(value: float) -> bool:
    return _finite(value) and 0.0 <= float(value) <= float(CANVAS)


def _srgb_hex_rgba(srgb_hex: str) -> tuple[float, float, float, float]:
    value = srgb_hex.lstrip("#")
    return (
        int(value[0:2], 16) / 255.0,
        int(value[2:4], 16) / 255.0,
        int(value[4:6], 16) / 255.0,
        1.0,
    )


ALLOWED_SOLID_SHADER_NODES = {"ShaderNodeBsdfPrincipled", "ShaderNodeOutputMaterial"}


def _validate_solid_srgb_shader_graph(
    mat: Any,
    name: str,
    expected_rgba: tuple[float, float, float, float],
    failures: list[str],
) -> None:
    """Blender 5.2 always owns a node tree; forbid anything but a solid Principled fill."""
    tree = getattr(mat, "node_tree", None)
    if tree is None:
        failures.append(f"{name} material is missing a shader node tree")
        return
    if getattr(tree, "animation_data", None) is not None:
        failures.append(f"{name} shader node tree animation/drivers are forbidden")
    observed = {node.bl_idname for node in tree.nodes}
    if observed != ALLOWED_SOLID_SHADER_NODES:
        failures.append(
            f"{name} material must be a solid Principled+Output graph; observed {sorted(observed)}"
        )
        return
    principled = next(node for node in tree.nodes if node.bl_idname == "ShaderNodeBsdfPrincipled")
    try:
        base = tuple(float(value) for value in principled.inputs["Base Color"].default_value)
    except (KeyError, TypeError, ValueError) as error:
        failures.append(f"{name} Principled Base Color is unreadable: {error}")
        return
    if any(abs(base[index] - expected_rgba[index]) > 0.005 for index in range(4)):
        failures.append(
            f"{name} Principled Base Color does not match declared sRGB metadata: "
            f"actual={base} expected={expected_rgba}"
        )


def _check_collection_visibility(collection: bpy.types.Collection, failures: list[str], owner: str) -> None:
    if collection.hide_viewport or collection.hide_render:
        failures.append(f"{owner} collection hide_viewport/hide_render is forbidden")


def _layer_collection_for(name: str, parent: bpy.types.LayerCollection | None = None) -> bpy.types.LayerCollection | None:
    parent = parent or bpy.context.view_layer.layer_collection
    if parent.collection.name == name:
        return parent
    for child in parent.children:
        found = _layer_collection_for(name, child)
        if found is not None:
            return found
    return None


def _check_view_layer_collection(collection: bpy.types.Collection, failures: list[str], owner: str) -> None:
    layer = _layer_collection_for(collection.name)
    if layer is None:
        failures.append(f"{owner} has no view-layer collection")
        return
    if layer.exclude or layer.hide_viewport or layer.holdout or layer.indirect_only:
        failures.append(f"{owner} view-layer exclusion/visibility flags are forbidden")


def _prop(obj: Any, key: str, failures: list[str], owner: str) -> Any:
    if key not in obj:
        failures.append(f"{owner} missing custom property {key}")
        return None
    return obj[key]


def _check_allowed_custom_props(obj: Any, allowed: set[str], failures: list[str], owner: str) -> None:
    observed = {str(key) for key in obj.keys()}
    unexpected = sorted(observed - allowed)
    if unexpected:
        failures.append(f"{owner} has unsupported custom properties: {unexpected}")


def _check_safe_id(value: Any, failures: list[str], owner: str, field: str) -> None:
    if not isinstance(value, str) or not SAFE_ID.fullmatch(value):
        failures.append(f"{owner} invalid {field}: {value!r}")


def _check_identity_matrix(matrix: Matrix, failures: list[str], owner: str, field: str) -> None:
    identity = Matrix.Identity(4)
    actual = matrix.to_4x4()
    for row in range(4):
        for col in range(4):
            if abs(float(actual[row][col]) - float(identity[row][col])) > 1e-6:
                failures.append(f"{owner} {field} must be identity")
                return


def _check_identity_transform(obj: bpy.types.Object, failures: list[str], owner: str) -> None:
    if obj.parent is not None:
        failures.append(f"{owner} parent is forbidden")
    if obj.constraints:
        failures.append(f"{owner} constraints are forbidden")
    if obj.animation_data is not None:
        failures.append(f"{owner} animation data/drivers are forbidden")
    if any(not _is_zero(v) for v in obj.location):
        failures.append(f"{owner} location must be zero: {tuple(obj.location)}")
    if any(not _is_zero(v) for v in obj.rotation_euler):
        failures.append(f"{owner} Euler rotation must be zero: {tuple(obj.rotation_euler)}")
    if any(not _is_one(v) for v in obj.scale):
        failures.append(f"{owner} scale must be one: {tuple(obj.scale)}")
    if any(not _is_zero(v) for v in obj.delta_location):
        failures.append(f"{owner} delta_location must be zero: {tuple(obj.delta_location)}")
    if any(not _is_zero(v) for v in obj.delta_rotation_euler):
        failures.append(f"{owner} delta_rotation_euler must be zero: {tuple(obj.delta_rotation_euler)}")
    if any(not _is_one(v) for v in obj.delta_scale):
        failures.append(f"{owner} delta_scale must be one: {tuple(obj.delta_scale)}")
    quat = obj.rotation_quaternion
    if not (_is_one(quat.w) and _is_zero(quat.x) and _is_zero(quat.y) and _is_zero(quat.z)):
        failures.append(f"{owner} quaternion rotation must be identity: {tuple(quat)}")
    delta_quat = obj.delta_rotation_quaternion
    if not (_is_one(delta_quat.w) and _is_zero(delta_quat.x) and _is_zero(delta_quat.y) and _is_zero(delta_quat.z)):
        failures.append(f"{owner} delta quaternion rotation must be identity: {tuple(delta_quat)}")
    if not _is_zero(obj.rotation_axis_angle[0]):
        failures.append(f"{owner} axis-angle rotation angle must be zero: {tuple(obj.rotation_axis_angle)}")
    _check_identity_matrix(obj.matrix_basis, failures, owner, "matrix_basis")
    _check_identity_matrix(obj.matrix_local, failures, owner, "matrix_local")
    _check_identity_matrix(obj.matrix_world, failures, owner, "matrix_world")
    _check_identity_matrix(obj.matrix_parent_inverse, failures, owner, "matrix_parent_inverse")


def _check_visibility(obj: bpy.types.Object, failures: list[str], owner: str) -> None:
    if obj.hide_viewport or obj.hide_render:
        failures.append(f"{owner} hidden viewport/render state is forbidden")
    for attr in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_shadow", "visible_transmission", "visible_volume_scatter"):
        if hasattr(obj, attr) and getattr(obj, attr) is not True:
            failures.append(f"{owner} {attr} must remain true")


def _collection_dict(parent: bpy.types.Collection) -> dict[str, bpy.types.Collection]:
    return {collection.name: collection for collection in parent.children}


def _validate_scene_roots(failures: list[str]) -> dict[str, bpy.types.Collection]:
    root_names = [collection.name for collection in bpy.context.scene.collection.children]
    if root_names != EXPECTED_ROOTS:
        failures.append(f"scene-root collections must be exactly {EXPECTED_ROOTS} in order; observed {root_names}")
    roots = _collection_dict(bpy.context.scene.collection)
    for name in EXPECTED_ROOTS:
        collection = roots.get(name)
        if collection is None:
            continue
        _check_allowed_custom_props(collection, ROOT_COLLECTION_PROPS, failures, name)
        if _prop(collection, "cal02_contract", failures, name) != CONTROL_LABEL:
            failures.append(f"{name} contract label mismatch")
        if _prop(collection, "cal02_collection_role", failures, name) != "scene_root":
            failures.append(f"{name} role must be scene_root")
        if _prop(collection, "cal02_semantic_id", failures, name) != name:
            failures.append(f"{name} semantic id must be {name}")
        _check_collection_visibility(collection, failures, name)
        _check_view_layer_collection(collection, failures, name)
    return roots


def _validate_materials(failures: list[str]) -> None:
    expected = {item["material_name"]: item for item in EXPECTED_GROUPS}
    material_names = sorted(bpy.data.materials.keys())
    if material_names != sorted(expected.keys()):
        failures.append(f"materials must be exactly {sorted(expected.keys())}; observed {material_names}")
    for name, spec in expected.items():
        mat = bpy.data.materials.get(name)
        if mat is None:
            continue
        _check_allowed_custom_props(mat, MATERIAL_PROPS, failures, name)
        if mat.animation_data is not None:
            failures.append(f"{name} material animation data/drivers are forbidden")
        if _prop(mat, "cal02_material_role", failures, name) != "solid_srgb_fill":
            failures.append(f"{name} material role mismatch")
        if _prop(mat, "cal02_semantic_id", failures, name) != spec["semantic_id"]:
            failures.append(f"{name} semantic id mismatch")
        if _prop(mat, "cal02_order", failures, name) != spec["order"]:
            failures.append(f"{name} order mismatch")
        if _prop(mat, "cal02_srgb_fill_hex", failures, name) != spec["srgb_hex"]:
            failures.append(f"{name} sRGB metadata mismatch")
        if _prop(mat, "cal02_authoritative_color_space", failures, name) != "sRGB":
            failures.append(f"{name} authoritative color space must be sRGB")
        expected_rgba = _srgb_hex_rgba(spec["srgb_hex"])
        actual_rgba = tuple(float(value) for value in mat.diffuse_color)
        if any(abs(actual_rgba[index] - expected_rgba[index]) > 0.005 for index in range(4)):
            failures.append(f"{name} Material.diffuse_color does not match declared sRGB metadata: actual={actual_rgba} expected={expected_rgba}")
        _validate_solid_srgb_shader_graph(mat, name, expected_rgba, failures)


def _validate_datablocks(failures: list[str]) -> None:
    expected_objects = {item["object_name"] for item in EXPECTED_GROUPS} | {EXPECTED_PROBE["object_name"]}
    observed_objects = set(bpy.data.objects.keys())
    if observed_objects != expected_objects:
        failures.append(f"objects must be exactly {sorted(expected_objects)}; observed {sorted(observed_objects)}")
    expected_curves = {item["object_name"] for item in EXPECTED_GROUPS}
    observed_curves = set(bpy.data.curves.keys())
    if observed_curves != expected_curves:
        failures.append(f"curves must be exactly {sorted(expected_curves)}; observed {sorted(observed_curves)}")
    observed_meshes = set(bpy.data.meshes.keys())
    if observed_meshes != {EXPECTED_PROBE["mesh_name"]}:
        failures.append(f"meshes must be exactly {[EXPECTED_PROBE['mesh_name']]}; observed {sorted(observed_meshes)}")
    for collection_name in sorted(bpy.data.collections.keys()):
        allowed = set(EXPECTED_ROOTS) | {item["collection_name"] for item in EXPECTED_GROUPS}
        if collection_name not in allowed:
            failures.append(f"unexpected collection datablock: {collection_name}")
    scene_names = list(bpy.data.scenes.keys())
    if scene_names != [bpy.context.scene.name]:
        failures.append(f"scene datablocks must be exactly the active scene; observed {scene_names}")
    for name in FORBIDDEN_BPY_DATA_STORES:
        store = getattr(bpy.data, name, None)
        if store is None:
            continue
        if len(store):
            failures.append(f"{name} datablocks are forbidden: {list(store.keys())}")


def _validate_scene_render_state(failures: list[str]) -> None:
    scene = bpy.context.scene
    _check_allowed_custom_props(scene, SCENE_PROPS, failures, "scene")
    if scene.animation_data is not None:
        failures.append("scene animation data/drivers are forbidden")
    if scene.frame_start != 1 or scene.frame_end != 1 or scene.frame_current != 1:
        failures.append(f"scene animation frame range must be pinned to frame 1: {scene.frame_start}-{scene.frame_end} current={scene.frame_current}")
    if scene.render.resolution_x != CANVAS or scene.render.resolution_y != CANVAS or scene.render.resolution_percentage != 100:
        failures.append("scene render resolution must be 1024x1024 at 100 percent")
    if not scene.render.film_transparent:
        failures.append("scene film_transparent must be true")
    if scene.render.engine != "BLENDER_EEVEE":
        failures.append(f"scene render engine must be BLENDER_EEVEE: {scene.render.engine}")
    if scene.view_settings.view_transform != "Standard" or scene.view_settings.look != "None":
        failures.append(f"scene view transform/look mismatch: {scene.view_settings.view_transform}/{scene.view_settings.look}")
    if not _is_zero(scene.view_settings.exposure) or not _is_one(scene.view_settings.gamma):
        failures.append(f"scene view exposure/gamma mismatch: {scene.view_settings.exposure}/{scene.view_settings.gamma}")


def _validate_probe(
    roots: dict[str, bpy.types.Collection],
    failures: list[str],
    allowed_vertices: tuple[tuple[tuple[float, float, float], ...], ...],
) -> dict:
    report: dict[str, Any] = {"expected": EXPECTED_PROBE, "status": "missing"}
    reference = roots.get("REFERENCE_3D")
    if reference is None:
        failures.append("REFERENCE_3D root missing")
        return report
    if list(reference.children):
        failures.append(f"REFERENCE_3D child collections are forbidden: {[c.name for c in reference.children]}")
    objects = list(reference.objects)
    if [obj.name for obj in objects] != [EXPECTED_PROBE["object_name"]]:
        failures.append(f"REFERENCE_3D must contain exactly {EXPECTED_PROBE['object_name']}; observed {[obj.name for obj in objects]}")
        return report
    obj = objects[0]
    report["status"] = "present"
    report["object_name"] = obj.name
    if obj.type != "MESH":
        failures.append(f"{obj.name} must be an unrelated MESH probe, observed {obj.type}")
        return report
    _check_allowed_custom_props(obj, PROBE_OBJECT_PROPS, failures, obj.name)
    _check_allowed_custom_props(obj.data, set(), failures, obj.data.name)
    _check_identity_transform(obj, failures, obj.name)
    _check_visibility(obj, failures, obj.name)
    if obj.modifiers:
        failures.append(f"{obj.name} modifiers are forbidden")
    if obj.data.materials:
        failures.append(f"{obj.name} materials are forbidden")
    if getattr(obj.data, "shape_keys", None) is not None:
        failures.append(f"{obj.name} shape keys are forbidden")
    if len(obj.users_collection) != 1 or obj.users_collection[0].name != "REFERENCE_3D":
        failures.append(f"{obj.name} must be linked only to REFERENCE_3D; links={[c.name for c in obj.users_collection]}")
    if _prop(obj, "cal02_sanctioned_nonvector_probe", failures, obj.name) is not True:
        failures.append(f"{obj.name} is not marked as the sanctioned nonvector probe")
    if _prop(obj, "cal02_semantic_id", failures, obj.name) != EXPECTED_PROBE["semantic_id"]:
        failures.append(f"{obj.name} semantic id mismatch")
    if _prop(obj, "cal02_order", failures, obj.name) != 1:
        failures.append(f"{obj.name} order mismatch")
    if _prop(obj, "cal02_export_impact", failures, obj.name) != "must_not_affect_icon_vector_audit_or_svg_hashes":
        failures.append(f"{obj.name} export-impact metadata mismatch")
    for vertex in obj.data.vertices:
        co = vertex.co
        if not (_finite(co.x) and _finite(co.y) and _finite(co.z)):
            failures.append(f"{obj.name} has nonfinite mesh vertex {vertex.index}: {tuple(co)}")
    observed_vertices = tuple(
        (_round(vertex.co.x), _round(vertex.co.y), _round(vertex.co.z))
        for vertex in obj.data.vertices
    )
    if observed_vertices not in allowed_vertices:
        failures.append(
            f"{obj.name} exact sanctioned probe geometry mismatch: "
            f"allowed={allowed_vertices!r} observed={observed_vertices!r}"
        )
    report["vertex_count"] = len(obj.data.vertices)
    report["vertices"] = [
        {"index": vertex.index, "co": [_round(vertex.co.x), _round(vertex.co.y), _round(vertex.co.z)]}
        for vertex in obj.data.vertices
    ]
    report["mesh_state"] = {
        "semantic_id": obj.get("cal02_semantic_id"),
        "mesh_name": obj.data.name,
        "vertex_count": len(obj.data.vertices),
        "vertices": report["vertices"],
    }
    return report


def _validate_empty_root(roots: dict[str, bpy.types.Collection], failures: list[str], name: str) -> None:
    collection = roots.get(name)
    if collection is None:
        failures.append(f"{name} root missing")
        return
    if list(collection.children):
        failures.append(f"{name} child collections are forbidden in Stage 0: {[c.name for c in collection.children]}")
    if list(collection.objects):
        failures.append(f"{name} objects are forbidden in Stage 0: {[o.name for o in collection.objects]}")
    _check_collection_visibility(collection, failures, name)
    _check_view_layer_collection(collection, failures, name)


def _validate_curve_object(
    obj: bpy.types.Object,
    collection: bpy.types.Collection,
    spec: dict,
    expected_splines: tuple,
    failures: list[str],
) -> dict:
    owner = obj.name
    if owner != spec["object_name"]:
        failures.append(f"{collection.name} object name mismatch: expected {spec['object_name']} observed {owner}")
    if not SAFE_NAME.fullmatch(owner):
        failures.append(f"{owner} has noncanonical Blender display name")
    _check_allowed_custom_props(collection, MATERIAL_COLLECTION_PROPS, failures, collection.name)
    _check_collection_visibility(collection, failures, collection.name)
    _check_view_layer_collection(collection, failures, collection.name)
    if len(obj.users_collection) != 1 or obj.users_collection[0].name != collection.name:
        failures.append(f"{owner} must be linked only to {collection.name}; links={[c.name for c in obj.users_collection]}")
    if obj.type != "CURVE":
        failures.append(f"{owner} unsupported object type {obj.type}")
        return {"name": owner, "status": "invalid_type"}
    _check_allowed_custom_props(obj, CURVE_OBJECT_PROPS, failures, owner)
    _check_allowed_custom_props(obj.data, set(), failures, obj.data.name)
    _check_identity_transform(obj, failures, owner)
    _check_visibility(obj, failures, owner)
    if obj.modifiers:
        failures.append(f"{owner} has modifiers")
    if getattr(obj.data, "shape_keys", None) is not None:
        failures.append(f"{owner} has shape keys")

    group = _prop(obj, "cal02_group", failures, owner)
    group_order = _prop(obj, "cal02_group_order", failures, owner)
    layer_id = _prop(obj, "cal02_layer_semantic_id", failures, owner)
    path_id = _prop(obj, "cal02_path_semantic_id", failures, owner)
    path_order = _prop(obj, "cal02_path_order", failures, owner)
    srgb_hex = _prop(obj, "cal02_srgb_fill_hex", failures, owner)
    svg_fill_rule = _prop(obj, "cal02_svg_fill_rule", failures, owner)
    blender_fill_rule = _prop(obj, "cal02_blender_fill_rule", failures, owner)
    blender_fill_solver = _prop(obj, "cal02_blender_fill_solver", failures, owner)
    if group != spec["group"]:
        failures.append(f"{owner} group mismatch: {group!r}")
    if group_order != spec["order"]:
        failures.append(f"{owner} group order mismatch: {group_order!r}")
    if path_order != spec["order"]:
        failures.append(f"{owner} path order mismatch: {path_order!r}")
    if layer_id != spec["layer_id"]:
        failures.append(f"{owner} layer semantic id mismatch: {layer_id!r}")
    if path_id != spec["path_id"]:
        failures.append(f"{owner} path semantic id mismatch: {path_id!r}")
    if isinstance(layer_id, str):
        _check_safe_id(layer_id, failures, owner, "cal02_layer_semantic_id")
    if isinstance(path_id, str):
        _check_safe_id(path_id, failures, owner, "cal02_path_semantic_id")
    if srgb_hex != spec["srgb_hex"] or not isinstance(srgb_hex, str) or not SRGB_HEX.fullmatch(srgb_hex):
        failures.append(f"{owner} invalid or mismatched cal02_srgb_fill_hex: {srgb_hex!r}")

    curve = obj.data
    if curve.users != 1:
        failures.append(f"{owner} curve datablock must have one user, observed {curve.users}")
    if curve.animation_data is not None:
        failures.append(f"{owner} curve animation data/drivers are forbidden")
    if curve.resolution_u != 32 or curve.render_resolution_u != 32:
        failures.append(f"{owner} curve resolution_u/render_resolution_u must be 32/32: {curve.resolution_u}/{curve.render_resolution_u}")
    if curve.dimensions != "2D":
        failures.append(f"{owner} curve dimensions must be 2D")
    if curve.fill_mode != "BOTH":
        failures.append(f"{owner} curve fill_mode must be BOTH: {curve.fill_mode}")
    if curve.fill_rule != blender_fill_rule:
        failures.append(f"{owner} curve fill_rule mismatch: actual={curve.fill_rule!r} metadata={blender_fill_rule!r}")
    if curve.fill_solver != blender_fill_solver:
        failures.append(f"{owner} curve fill_solver mismatch: actual={curve.fill_solver!r} metadata={blender_fill_solver!r}")
    if blender_fill_rule != spec["blender_fill_rule"]:
        failures.append(f"{owner} Blender fill rule mismatch: {blender_fill_rule!r}")
    elif svg_fill_rule != SVG_FILL_FOR_BLENDER[blender_fill_rule]:
        failures.append(f"{owner} SVG fill rule does not match Blender fill rule: {svg_fill_rule!r} vs {blender_fill_rule!r}")
    if svg_fill_rule != spec["svg_fill_rule"]:
        failures.append(f"{owner} SVG fill rule mismatch: {svg_fill_rule!r}")
    if blender_fill_solver != REQUIRED_FILL_SOLVER or curve.fill_solver != REQUIRED_FILL_SOLVER:
        failures.append(f"{owner} Blender fill solver must be {REQUIRED_FILL_SOLVER}: actual={curve.fill_solver!r} metadata={blender_fill_solver!r}")
    if not _is_zero(curve.bevel_depth) or curve.bevel_resolution != 0:
        failures.append(f"{owner} bevel/stroke state is not empty")
    if not _is_zero(curve.extrude):
        failures.append(f"{owner} extrusion is not zero")
    if not _is_zero(curve.offset):
        failures.append(f"{owner} offset is not zero")
    if not curve.use_fill_caps:
        failures.append(f"{owner} fill caps must be enabled for closed 2D fill")
    if len(curve.materials) != 1:
        failures.append(f"{owner} must have exactly one solid sRGB display material")
    else:
        mat = curve.materials[0]
        if mat is None or mat.name != spec["material_name"]:
            failures.append(f"{owner} material mismatch: expected {spec['material_name']} observed {getattr(mat, 'name', None)}")
        elif mat.get("cal02_srgb_fill_hex") != srgb_hex:
            failures.append(f"{owner} material sRGB metadata does not match object metadata")

    splines = list(curve.splines)
    if not splines:
        failures.append(f"{owner} has no splines")
    expected_counts = [len(spline) for spline in expected_splines]
    if expected_counts != spec["spline_point_counts"]:
        failures.append(
            f"{owner} internal fixture/spec topology mismatch: "
            f"fixture={expected_counts} spec={spec['spline_point_counts']}"
        )
    observed_counts = [len(spline.bezier_points) for spline in splines]
    if observed_counts != expected_counts:
        failures.append(f"{owner} spline topology mismatch: expected {expected_counts} observed {observed_counts}")
    hole_indexes = spec["compound_hole_spline_indexes"]
    if spec["svg_fill_rule"] == "evenodd" and not hole_indexes:
        failures.append(f"{owner} even-odd compound path must declare a hole spline")
    if spec["svg_fill_rule"] != "evenodd" and len(splines) != 1:
        failures.append(f"{owner} non-compound path must have exactly one spline")
    spline_reports = []
    for spline_index, spline in enumerate(splines):
        if spline.type != "BEZIER":
            failures.append(f"{owner}[{spline_index}] unsupported spline type {spline.type}")
            continue
        if not spline.use_cyclic_u:
            failures.append(f"{owner}[{spline_index}] must be cyclic")
        if len(spline.bezier_points) < 3:
            failures.append(f"{owner}[{spline_index}] must have at least three Bezier points")
        point_reports = []
        for point_index, point in enumerate(spline.bezier_points):
            expected_point = None
            if spline_index < len(expected_splines) and point_index < len(expected_splines[spline_index]):
                expected_point = expected_splines[spline_index][point_index]
            for attr_name in ("co", "handle_left", "handle_right"):
                value = getattr(point, attr_name)
                if not _finite_canvas(value.x) or not _finite_canvas(value.y) or not _is_zero(value.z):
                    failures.append(
                        f"{owner}[{spline_index}][{point_index}] {attr_name} out of contract: "
                        f"({_round(value.x)}, {_round(value.y)}, {_round(value.z)})"
                    )
                if expected_point is not None:
                    expected_index = {"co": 0, "handle_left": 1, "handle_right": 2}[attr_name]
                    expected_xy = expected_point[expected_index]
                    observed_xyz = (_round(value.x), _round(value.y), _round(value.z))
                    expected_xyz = (float(expected_xy[0]), float(expected_xy[1]), 0.0)
                    if observed_xyz != expected_xyz:
                        failures.append(
                            f"{owner}[{spline_index}][{point_index}] exact {attr_name} mismatch: "
                            f"expected={expected_xyz!r} observed={observed_xyz!r}"
                        )
            if point.handle_left_type not in ALLOWED_HANDLE_TYPES or point.handle_right_type not in ALLOWED_HANDLE_TYPES:
                failures.append(
                    f"{owner}[{spline_index}][{point_index}] unsupported handle types: "
                    f"{point.handle_left_type}/{point.handle_right_type}"
                )
            if "AUTO" in {point.handle_left_type, point.handle_right_type}:
                failures.append(f"{owner}[{spline_index}][{point_index}] AUTO handles are forbidden")
            if point.handle_left_type != "FREE" or point.handle_right_type != "FREE":
                failures.append(
                    f"{owner}[{spline_index}][{point_index}] fixture handle types must be FREE/FREE: "
                    f"{point.handle_left_type}/{point.handle_right_type}"
                )
            point_reports.append(
                {
                    "index": point_index,
                    "co": [_round(point.co.x), _round(point.co.y), _round(point.co.z)],
                    "handle_left": [_round(point.handle_left.x), _round(point.handle_left.y), _round(point.handle_left.z)],
                    "handle_right": [_round(point.handle_right.x), _round(point.handle_right.y), _round(point.handle_right.z)],
                    "handle_left_type": point.handle_left_type,
                    "handle_right_type": point.handle_right_type,
                }
            )
        spline_reports.append(
            {
                "index": spline_index,
                "point_count": len(spline.bezier_points),
                "role": "hole" if spline_index in hole_indexes else "outer",
                "points": point_reports,
            }
        )

    return {
        "name": obj.name,
        "collection": collection.name,
        "group": obj.get("cal02_group"),
        "group_order": obj.get("cal02_group_order"),
        "layer_semantic_id": obj.get("cal02_layer_semantic_id"),
        "path_semantic_id": obj.get("cal02_path_semantic_id"),
        "path_order": obj.get("cal02_path_order"),
        "srgb_fill_hex": obj.get("cal02_srgb_fill_hex"),
        "svg_fill_rule": obj.get("cal02_svg_fill_rule"),
        "blender_fill_rule": obj.data.fill_rule,
        "blender_fill_solver": obj.data.fill_solver,
        "spline_count": len(obj.data.splines),
        "splines": spline_reports,
    }


def validate_scene(
    *,
    expected_fixture_state: str,
    expected_probe_state: str = "before",
) -> tuple[list[bpy.types.Object], dict]:
    failures: list[str] = []
    if expected_fixture_state not in FIXTURE_SPLINES:
        raise ValueError(f"unsupported CP02 fixture state: {expected_fixture_state!r}")
    if expected_probe_state not in {*FIXTURE_PROBE_VERTICES, "either"}:
        raise ValueError(f"unsupported CP02 probe state: {expected_probe_state!r}")
    if bpy.context.scene.get("cal02_contract") != CONTROL_LABEL:
        failures.append("scene contract label mismatch")
    if bpy.context.scene.get("cal02_vector_authority") != "blender_native_2d_curves":
        failures.append("scene vector authority mismatch")
    if bpy.context.scene.get("cal02_canvas") != CANVAS:
        failures.append("scene canvas metadata must be 1024")

    _validate_scene_render_state(failures)
    roots = _validate_scene_roots(failures)
    _validate_empty_root(roots, failures, "CAMERAS_AND_LANDMARKS")
    allowed_probe_vertices = (
        tuple(FIXTURE_PROBE_VERTICES.values())
        if expected_probe_state == "either"
        else (FIXTURE_PROBE_VERTICES[expected_probe_state],)
    )
    probe_report = _validate_probe(roots, failures, allowed_probe_vertices)
    _validate_materials(failures)
    _validate_datablocks(failures)

    icon_vector = roots.get("ICON_VECTOR")
    material_collections: list[tuple[int, bpy.types.Collection, dict]] = []
    if icon_vector is None:
        failures.append("ICON_VECTOR root missing")
    else:
        child_by_name = _collection_dict(icon_vector)
        expected_children = {item["collection_name"] for item in EXPECTED_GROUPS}
        if set(child_by_name.keys()) != expected_children:
            failures.append(f"ICON_VECTOR children must be exactly {sorted(expected_children)}; observed {sorted(child_by_name.keys())}")
        if list(icon_vector.objects):
            failures.append(f"ICON_VECTOR root must not directly contain objects: {[o.name for o in icon_vector.objects]}")
        for expected in EXPECTED_GROUPS:
            collection = child_by_name.get(expected["collection_name"])
            if collection is None:
                failures.append(f"missing material collection {expected['collection_name']}")
                continue
            if list(collection.children):
                failures.append(f"{collection.name} nested child collections are forbidden")
            if _prop(collection, "cal02_contract", failures, collection.name) != CONTROL_LABEL:
                failures.append(f"{collection.name} contract label mismatch")
            role = _prop(collection, "cal02_collection_role", failures, collection.name)
            semantic_id = _prop(collection, "cal02_semantic_id", failures, collection.name)
            order = _prop(collection, "cal02_order", failures, collection.name)
            if role != "material_group":
                failures.append(f"{collection.name} role must be material_group")
            if semantic_id != expected["semantic_id"]:
                failures.append(f"{collection.name} semantic id mismatch: {semantic_id!r}")
            if order != expected["order"]:
                failures.append(f"{collection.name} order mismatch: {order!r}")
            material_collections.append((int(expected["order"]), collection, expected))

    collection_ids: list[str] = []
    collection_orders: list[int] = []
    for _, collection, _expected in material_collections:
        semantic_id = collection.get("cal02_semantic_id")
        order = collection.get("cal02_order")
        if isinstance(semantic_id, str):
            collection_ids.append(semantic_id)
            _check_safe_id(semantic_id, failures, collection.name, "cal02_semantic_id")
        if isinstance(order, int):
            collection_orders.append(order)
    if len(collection_ids) != len(set(collection_ids)):
        failures.append(f"duplicate material collection semantic ids: {collection_ids}")
    if len(collection_orders) != len(set(collection_orders)):
        failures.append(f"duplicate material collection orders: {collection_orders}")

    ordered_objects: list[bpy.types.Object] = []
    layer_ids: list[str] = []
    path_ids: list[str] = []
    group_orders: list[int] = []
    path_orders: list[int] = []
    object_reports = []

    for _order, collection, expected in sorted(material_collections, key=lambda item: item[0]):
        objects = list(collection.objects)
        if len(objects) != 1:
            failures.append(f"{collection.name} must contain exactly one object, found {len(objects)}")
            continue
        obj = objects[0]
        ordered_objects.append(obj)
        report = _validate_curve_object(
            obj,
            collection,
            expected,
            FIXTURE_SPLINES[expected_fixture_state][expected["path_id"]],
            failures,
        )
        object_reports.append(report)
        for value, target, field in (
            (obj.get("cal02_layer_semantic_id"), layer_ids, "layer"),
            (obj.get("cal02_path_semantic_id"), path_ids, "path"),
        ):
            if isinstance(value, str):
                target.append(value)
        for value, target in ((obj.get("cal02_group_order"), group_orders), (obj.get("cal02_path_order"), path_orders)):
            if isinstance(value, int):
                target.append(value)

    if len(layer_ids) != len(set(layer_ids)):
        failures.append(f"duplicate layer semantic IDs: {layer_ids}")
    if len(path_ids) != len(set(path_ids)):
        failures.append(f"duplicate path semantic IDs: {path_ids}")
    if len(group_orders) != len(set(group_orders)):
        failures.append(f"duplicate group orders: {group_orders}")
    if len(path_orders) != len(set(path_orders)):
        failures.append(f"duplicate path orders: {path_orders}")
    if group_orders and sorted(group_orders) != list(range(1, len(group_orders) + 1)):
        failures.append(f"group orders must be contiguous from 1: {group_orders}")
    if path_orders and sorted(path_orders) != list(range(1, len(path_orders) + 1)):
        failures.append(f"path orders must be contiguous from 1: {path_orders}")

    report = {
        "schema_version": 1,
        "contract": CONTROL_LABEL,
        "canvas": CANVAS,
        "fixture_state": expected_fixture_state,
        "probe_state": expected_probe_state,
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "hierarchy": {
            "scene_roots": [collection.name for collection in bpy.context.scene.collection.children],
            "material_groups": [
                {
                    "collection": collection.name,
                    "semantic_id": collection.get("cal02_semantic_id"),
                    "order": collection.get("cal02_order"),
                }
                for _order, collection, _expected in sorted(material_collections, key=lambda item: item[0])
            ],
            "sanctioned_nonvector_probe": probe_report,
        },
        "objects": object_reports,
    }
    return ordered_objects, report


def canonical_state_from_report(report: dict) -> dict:
    """Return the stable ICON_VECTOR state used by reopen/edit/determinism gates."""
    objects = []
    for obj in sorted(report.get("objects", []), key=lambda item: (item.get("group_order", 0), item.get("path_order", 0))):
        splines = []
        for spline in obj.get("splines", []):
            points = []
            for point in spline.get("points", []):
                point_id = f"{obj.get('path_semantic_id')}:spline{spline.get('index')}:point{point.get('index')}"
                points.append(
                    {
                        "semantic_point_id": point_id,
                        "co": point.get("co"),
                        "handle_left": point.get("handle_left"),
                        "handle_right": point.get("handle_right"),
                        "handle_left_type": point.get("handle_left_type"),
                        "handle_right_type": point.get("handle_right_type"),
                    }
                )
            splines.append(
                {
                    "semantic_spline_id": f"{obj.get('path_semantic_id')}:spline{spline.get('index')}",
                    "index": spline.get("index"),
                    "role": spline.get("role"),
                    "point_count": spline.get("point_count"),
                    "points": points,
                }
            )
        objects.append(
            {
                "semantic_object_id": obj.get("path_semantic_id"),
                "blender_object_name": obj.get("name"),
                "collection": obj.get("collection"),
                "group": obj.get("group"),
                "group_order": obj.get("group_order"),
                "layer_semantic_id": obj.get("layer_semantic_id"),
                "path_semantic_id": obj.get("path_semantic_id"),
                "path_order": obj.get("path_order"),
                "srgb_fill_hex": obj.get("srgb_fill_hex"),
                "svg_fill_rule": obj.get("svg_fill_rule"),
                "blender_fill_rule": obj.get("blender_fill_rule"),
                "blender_fill_solver": obj.get("blender_fill_solver"),
                "spline_count": obj.get("spline_count"),
                "splines": splines,
            }
        )
    return {
        "schema": "cal02-canonical-icon-vector-state-v1",
        "canvas": report.get("canvas"),
        "contract": report.get("contract"),
        "icon_vector_only": True,
        "objects": objects,
    }


_SEMANTIC_ID_KEYS = ("semantic_object_id", "semantic_spline_id", "semantic_point_id")


def _semantic_list_item_path(item: Any, index: int, parent_path: str) -> str:
    if isinstance(item, dict):
        for key in _SEMANTIC_ID_KEYS:
            value = item.get(key)
            if isinstance(value, str) and value:
                return value
    return f"{parent_path}:{index}"


def _flatten_state_value(value: Any, path: str, flat: dict[str, Any]) -> None:
    """Flatten every canonical-state field without losing collection shape.

    Semantic object/spline/point IDs remain the stable path anchors. Numeric
    coordinate triples are atomic values so the declared handle movement is
    represented as exactly one changed semantic field.
    """

    if isinstance(value, dict):
        flat[f"{path}:@keys"] = sorted(value.keys())
        for key in sorted(value.keys()):
            _flatten_state_value(value[key], f"{path}:{key}", flat)
        return
    if isinstance(value, list):
        if all(not isinstance(item, (dict, list)) for item in value):
            flat[path] = value
            return
        flat[f"{path}:@length"] = len(value)
        for index, item in enumerate(value):
            _flatten_state_value(item, _semantic_list_item_path(item, index, path), flat)
        return
    flat[path] = value


def _flatten_state(state: dict) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    _flatten_state_value(state, "$", flat)
    return flat


def _item_with_id(items: Any, key: str, identifier: str) -> dict[str, Any] | None:
    if not isinstance(items, list):
        return None
    matches = [item for item in items if isinstance(item, dict) and item.get(key) == identifier]
    return matches[0] if len(matches) == 1 else None


def diff_canonical_states(before: dict, after: dict) -> dict:
    before_flat = _flatten_state(before)
    after_flat = _flatten_state(after)
    keys = sorted(set(before_flat) | set(after_flat))
    changes = [
        {
            "field": key,
            "before": before_flat.get(key),
            "after": after_flat.get(key),
        }
        for key in keys
        if before_flat.get(key) != after_flat.get(key)
    ]
    expected = EXPECTED_ONE_HANDLE_DELTA
    expected_field = expected["semantic_handle_id"]
    expected_after = deepcopy(before)
    expected_object = _item_with_id(
        expected_after.get("objects"),
        "semantic_object_id",
        expected["path_semantic_id"],
    )
    expected_spline = _item_with_id(
        expected_object.get("splines") if expected_object else None,
        "semantic_spline_id",
        f"{expected['path_semantic_id']}:spline{expected['spline_index']}",
    )
    expected_point = _item_with_id(
        expected_spline.get("points") if expected_spline else None,
        "semantic_point_id",
        f"{expected['path_semantic_id']}:spline{expected['spline_index']}:point{expected['point_index']}",
    )
    exact_target = expected_point is not None and expected_point.get(expected["handle"]) == expected["before"]
    if exact_target:
        expected_point[expected["handle"]] = expected["after"]
    exact = (
        exact_target
        and expected_after == after
        and len(changes) == 1
        and changes[0]["field"] == expected_field
        and changes[0]["before"] == expected["before"]
        and changes[0]["after"] == expected["after"]
    )
    return {
        "schema": "cal02-canonical-state-diff-v1",
        "status": "passed" if exact else "failed",
        "expected": expected,
        "changed_field_count": len(changes),
        "changes": changes,
        "only_declared_handle_changed": exact,
        "handle_type_changed": any(change["field"].endswith("_type") for change in changes),
    }


def report_json(report: dict) -> str:
    return json.dumps(report, indent=2, sort_keys=True) + "\n"
