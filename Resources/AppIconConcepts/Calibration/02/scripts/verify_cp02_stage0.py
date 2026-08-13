#!/usr/bin/env python3
"""Pure CP02 Stage 0 report validator.

Production target execution belongs only to the reviewed native
`cal02_stage0_launcher` binary. This Python module intentionally contains no
target process launcher, authorization minting path, or command-row executor.
It validates immutable outputs after a future parent-approved CAL02-A1 run and
provides target-free SVG/frozen-proof fixtures for static review.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import os
import re
import stat
import struct
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from verify_cp02_parity import (
    ALPHA_THRESHOLD,
    EXPECTED_FOREGROUND_BBOX,
    FOREGROUND_BBOX_TOLERANCE,
    OUTPUT_SIZE,
    SUPERSAMPLE_SCALE,
    calculate_mask_metrics_independent,
    bbox_matches_contract_independent,
    downsample_threshold_independent,
    parity_report_failures_independent,
    read_png_alpha_independent,
)
from cp02_geometry import (
    COVER_SVG_D_AFTER_EDIT,
    DECLARED_HANDLE_EDIT,
    EXPECTED_SEGMENTS,
    EXPECTED_SVG_BOUNDS_AFTER_EDIT,
    EXPECTED_SVG_D_AFTER_EDIT,
    FIXTURE_SPLINES,
    PAPER_SVG_D,
    PROBE_VERTICES_AFTER,
    PROBE_VERTICES_BEFORE,
    UNRELATED_PROBE_EDIT,
)
from stage0_plan import expand as expand_plan_value
from stage0_plan import fixed_dag_sha256, load_plan, plan_sha256


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
FROZEN_PROOF = ROOT / "Resources/AppIconConcepts/ArchivalPacket.icon"
FROZEN_PROOF_MANIFEST = CAL / "review/frozen-proof-manifest.json"
NATIVE_CONTENT_MANIFEST = CAL / "review/native-stage0-content-manifest.json"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
PRODUCTION_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher"
TEST_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest"
EXPECTED_NATIVE_ENTRYPOINT = "Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift"
TOOLCHAIN_VALIDATION_INPUT_IDS = [
    "toolchain_blender_version",
    "toolchain_inkscape_version",
    "toolchain_ictool_version",
    "toolchain_ictool_help",
]
CP02_ACCEPTANCE_INPUT_IDS = [
    *TOOLCHAIN_VALIDATION_INPUT_IDS,
    "create_cp02_blend",
    "audit_cp02_first",
    "audit_cp02_reopen_before_edit",
    "edit_cp02_one_handle",
    "audit_cp02_second",
    "audit_cp02_reopen_after_edit",
    "edit_cp02_unrelated_3d",
    "audit_cp02_after_unrelated_3d",
    "serialize_cp02_primary",
    "serialize_cp02_det_pass_1",
    "serialize_cp02_det_pass_2",
    "serialize_cp02_reopen_det_pass_1",
    "serialize_cp02_reopen_det_pass_2",
    "serialize_cp02_unrelated_3d",
    "render_cp02_blender_mask",
    "inkscape_export_1024",
    "inkscape_export_128",
    "inkscape_export_32",
    "inkscape_export_16",
    "inkscape_export_4096",
    "produce_cp02_alpha_parity",
    "inkscape_query_all",
    "ictool_render_Default",
    "ictool_render_Dark",
    "ictool_render_ClearLight",
    "ictool_render_ClearDark",
    "ictool_render_TintedLight",
    "ictool_render_TintedDark",
    "validate_toolchain_report",
]
FINAL_MANIFEST_COMMAND_IDS = [*CP02_ACCEPTANCE_INPUT_IDS, "validate_cp02_full_report"]
EXPECTED_COMMAND_IDS = FINAL_MANIFEST_COMMAND_IDS
EXPECTED_TARGET_BY_ID = {
    **{name: "Blender" for name in EXPECTED_COMMAND_IDS if name.startswith(("create_", "audit_", "edit_", "serialize_", "render_cp02_blender"))},
    **{name: "Inkscape" for name in EXPECTED_COMMAND_IDS if name.startswith("inkscape_")},
    **{name: "Icon Composer" for name in EXPECTED_COMMAND_IDS if name.startswith("ictool_")},
    **{name: "Validation" for name in EXPECTED_COMMAND_IDS if name.startswith(("produce_", "validate_"))},
    "toolchain_blender_version": "Blender",
    "toolchain_inkscape_version": "Inkscape",
    "toolchain_ictool_version": "Icon Composer",
    "toolchain_ictool_help": "Icon Composer",
}
EXPECTED_SEMANTIC_BOUNDS = EXPECTED_SVG_BOUNDS_AFTER_EDIT
EXPECTED_QUERY_BOUNDS = {
    "LAYER_PAPER": EXPECTED_SEMANTIC_BOUNDS["PATH_PAPER_OUTER"],
    "PATH_PAPER_OUTER": EXPECTED_SEMANTIC_BOUNDS["PATH_PAPER_OUTER"],
    "LAYER_COVER": EXPECTED_SEMANTIC_BOUNDS["PATH_COVER_COMPOUND"],
    "PATH_COVER_COMPOUND": EXPECTED_SEMANTIC_BOUNDS["PATH_COVER_COMPOUND"],
}
EXPECTED_BOUNDS_SOURCE = "derived from authoritative CP02 cubic curves by exact cubic-extrema evaluation after the declared one-handle edit"
EXPECTED_ICON_RENDITIONS = {"Default", "Dark", "ClearLight", "ClearDark", "TintedLight", "TintedDark"}
ALLOWED_TAGS = {"{http://www.w3.org/2000/svg}svg", "{http://www.w3.org/2000/svg}g", "{http://www.w3.org/2000/svg}path"}
ALLOWED_ATTRS = {
    "{http://www.w3.org/2000/svg}svg": {"width", "height", "viewBox"},
    "{http://www.w3.org/2000/svg}g": {"id", "data-cal02-group", "data-cal02-order"},
    "{http://www.w3.org/2000/svg}path": {"id", "data-cal02-order", "d", "fill", "fill-rule"},
}
FORBIDDEN_LOCAL_NAMES = {"image", "text", "mask", "filter", "clipPath", "foreignObject", "script", "style", "title"}
EXPECTED_IDS = {"LAYER_PAPER", "PATH_PAPER_OUTER", "LAYER_COVER", "PATH_COVER_COMPOUND"}
EXPECTED_PATHS = {
    "PATH_PAPER_OUTER": {"fill": "#ebe6d1", "fill-rule": "nonzero", "order": "1", "segments": EXPECTED_SEGMENTS["PATH_PAPER_OUTER"], "d": EXPECTED_SVG_D_AFTER_EDIT["PATH_PAPER_OUTER"]},
    "PATH_COVER_COMPOUND": {"fill": "#2e3847", "fill-rule": "evenodd", "order": "2", "segments": EXPECTED_SEGMENTS["PATH_COVER_COMPOUND"], "d": EXPECTED_SVG_D_AFTER_EDIT["PATH_COVER_COMPOUND"]},
}
EXPECTED_GROUP_SVGS = {
    "Paper.svg": {
        "ids": ["LAYER_PAPER", "PATH_PAPER_OUTER"],
        "group_id": "LAYER_PAPER",
        "group_value": "Paper",
        "path_id": "PATH_PAPER_OUTER",
        "fill": "#ebe6d1",
        "fill-rule": "nonzero",
        "group_order": "1",
        "path_order": "1",
    },
    "Cover.svg": {
        "ids": ["LAYER_COVER", "PATH_COVER_COMPOUND"],
        "group_id": "LAYER_COVER",
        "group_value": "Cover",
        "path_id": "PATH_COVER_COMPOUND",
        "fill": "#2e3847",
        "fill-rule": "evenodd",
        "group_order": "2",
        "path_order": "2",
    },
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

NATIVE_REPORT_FIELDS = {
    "schema_version", "launcher", "attempt_id", "attempt_dir", "dag_hash",
    "fixed_plan_sha256", "production_launcher_source_sha256",
    "production_launcher_binary_sha256", "static_audit_sha256",
    "frozen_proof_manifest_sha256", "command_id", "command_index", "target",
    "argv", "argv_sha256", "spawn_argv", "spawn_argv_sha256",
    "process_policy_sha256", "stdout_path", "stdout_sha256", "stderr_path",
    "stderr_sha256", "output_artifact_hashes", "report_path",
    "report_path_under_attempt_dir", "started_at", "completed_at",
    "first_baseline_identity", "baseline_identity", "non_target_baseline_transition",
    "final_identity", "focus_timeline", "activation_events", "session_events",
    "child_live", "child_exit_code", "direct_child_pid_dead",
    "ever_seen_descendant_paths", "descendant_pids_checked",
    "descendant_pid_death", "unrelated_pid_survival_checked", "violations",
    "samples", "sample_count", "api_latency_seconds", "max_api_latency_seconds",
    "target_windows", "termination_chronology", "cleanup_identity_failures",
    "watchdog", "final_group_absent", "max_termination_latency_seconds",
    "post_exit_grace_seconds_measured", "outcome", "report_sha256",
}

NO_FORK_SANDBOX_EXECUTABLE = "/usr/bin/sandbox-exec"
NO_FORK_SANDBOX_EXECUTABLE_SHA256 = "e3d7a792c58a5d3783d2f7274c82d70062393830d8cb1ded713ca554a470bd2f"
NO_FORK_SANDBOX_PROFILE = "(version 1)(allow default)(deny process-fork)"
NO_FORK_SANDBOX_PROFILE_SHA256 = "dbd367a1e00dd2df2b7cd1e7fb82e167c9f2a7f376cfed2ab08ea2fff57e68f7"
NO_FORK_TARGETS = {"Blender", "Inkscape", "Icon Composer"}
FORK_CAPABLE_VALIDATION_COMMAND_IDS = [
    "produce_cp02_alpha_parity",
    "validate_toolchain_report",
    "validate_cp02_full_report",
]


def fixed_process_policy(fixed_plan: dict) -> dict:
    covered = [row["id"] for row in fixed_plan["commands"] if row["id"] not in FORK_CAPABLE_VALIDATION_COMMAND_IDS]
    return {
        "schema_version": 1,
        "policy_id": "cal02-target-no-fork-envelope-v1",
        "sandbox_executable": NO_FORK_SANDBOX_EXECUTABLE,
        "sandbox_executable_sha256": NO_FORK_SANDBOX_EXECUTABLE_SHA256,
        "sandbox_code_identifier": "com.apple.sandbox-exec",
        "sandbox_platform_identifier": "26",
        "sandbox_profile": NO_FORK_SANDBOX_PROFILE,
        "sandbox_profile_sha256": NO_FORK_SANDBOX_PROFILE_SHA256,
        "covered_targets": sorted(NO_FORK_TARGETS),
        "covered_command_ids": covered,
        "fork_capable_validation_command_ids": FORK_CAPABLE_VALIDATION_COMMAND_IDS,
    }


def expected_spawn_argv(command_spec: dict) -> list[str]:
    if command_spec["id"] in FORK_CAPABLE_VALIDATION_COMMAND_IDS:
        if command_spec["target"] != "Validation":
            raise ValueError("fork-capable command is not a Validation row")
        return command_spec["argv"]
    if command_spec["target"] not in NO_FORK_TARGETS:
        raise ValueError("target row is outside the exact no-fork process policy")
    return [NO_FORK_SANDBOX_EXECUTABLE, "-p", NO_FORK_SANDBOX_PROFILE, "--", *command_spec["argv"]]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def regular_nofollow(path: Path, *, allow_empty: bool = False) -> bool:
    try:
        metadata = path.lstat()
    except OSError:
        return False
    return stat.S_ISREG(metadata.st_mode) and not path.is_symlink() and (allow_empty or metadata.st_size > 0)


def png_dimensions(path: Path) -> tuple[int, int]:
    if not regular_nofollow(path):
        raise ValueError(f"PNG is missing, empty, non-regular, or a symlink: {path}")
    header = path.read_bytes()[:24]
    if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"PNG lacks a valid IHDR header: {path}")
    width, height = struct.unpack(">II", header[16:24])
    if width <= 0 or height <= 0:
        raise ValueError(f"PNG dimensions are invalid: {path} -> {width}x{height}")
    return width, height


def write_json_exclusive(path: Path, payload: dict[str, Any]) -> None:
    """Durably create the full CP02 acceptance artifact exactly once."""

    parent = path.parent.resolve(strict=True)
    if path.parent.is_symlink() or parent != path.parent.absolute():
        raise ValueError(f"validator output parent is a symlink or alias: {path.parent}")
    data = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        offset = 0
        while offset < len(data):
            offset += os.write(fd, data[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


_SEMANTIC_ID_KEYS = ("semantic_object_id", "semantic_spline_id", "semantic_point_id")


def _semantic_item_path(item: Any, index: int, parent: str) -> str:
    if isinstance(item, dict):
        for key in _SEMANTIC_ID_KEYS:
            identifier = item.get(key)
            if isinstance(identifier, str) and identifier:
                return identifier
    return f"{parent}:{index}"


def _flatten_canonical_value(value: Any, path: str, flat: dict[str, Any]) -> None:
    if isinstance(value, dict):
        flat[f"{path}:@keys"] = sorted(value.keys())
        for key in sorted(value.keys()):
            _flatten_canonical_value(value[key], f"{path}:{key}", flat)
    elif isinstance(value, list):
        if all(not isinstance(item, (dict, list)) for item in value):
            flat[path] = value
        else:
            flat[f"{path}:@length"] = len(value)
            for index, item in enumerate(value):
                _flatten_canonical_value(item, _semantic_item_path(item, index, path), flat)
    else:
        flat[path] = value


def flatten_canonical_state(state: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    _flatten_canonical_value(state, "$", flat)
    return flat


def _item_with_id(items: Any, key: str, identifier: str) -> dict[str, Any] | None:
    if not isinstance(items, list):
        return None
    matches = [item for item in items if isinstance(item, dict) and item.get(key) == identifier]
    return matches[0] if len(matches) == 1 else None


def canonical_state_delta(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    before_flat = flatten_canonical_state(before)
    after_flat = flatten_canonical_state(after)
    keys = sorted(set(before_flat) | set(after_flat))
    changes = [
        {"field": key, "before": before_flat.get(key), "after": after_flat.get(key)}
        for key in keys
        if before_flat.get(key) != after_flat.get(key)
    ]
    expected = EXPECTED_ONE_HANDLE_DELTA
    expected_after = copy.deepcopy(before)
    expected_object = _item_with_id(
        expected_after.get("objects"),
        "semantic_object_id",
        "PATH_COVER_COMPOUND",
    )
    expected_spline = _item_with_id(
        expected_object.get("splines") if expected_object else None,
        "semantic_spline_id",
        "PATH_COVER_COMPOUND:spline0",
    )
    expected_point = _item_with_id(
        expected_spline.get("points") if expected_spline else None,
        "semantic_point_id",
        "PATH_COVER_COMPOUND:spline0:point1",
    )
    exact_target = (
        expected_point is not None
        and expected_point.get("handle_right") == expected["before"]
    )
    if exact_target:
        expected_point["handle_right"] = expected["after"]
    exact = (
        exact_target
        and expected_after == after
        and len(changes) == 1
        and changes[0]["field"] == expected["semantic_handle_id"]
        and changes[0]["before"] == expected["before"]
        and changes[0]["after"] == expected["after"]
    )
    return {
        "schema": "cal02-canonical-state-diff-v1",
        "status": "passed" if exact else "failed",
        "expected": expected,
        "changes": changes,
        "changed_field_count": len(changes),
        "only_declared_handle_changed": exact,
        "handle_type_changed": any(change["field"].endswith("_type") for change in changes),
    }


def probe_mesh_state(report: dict[str, Any]) -> dict[str, Any] | None:
    return (
        report.get("hierarchy", {})
        .get("sanctioned_nonvector_probe", {})
        .get("mesh_state")
    )


def canonical_fixture_geometry_failures(state: dict[str, Any], fixture_state: str) -> list[str]:
    """Independently match every canonical anchor/handle/type to pure fixture data."""

    failures: list[str] = []
    expected_top = {
        "schema": "cal02-canonical-icon-vector-state-v1",
        "canvas": 1024,
        "contract": "CP02 - CONTROL PATH, NOT ARTWORK",
        "icon_vector_only": True,
    }
    for key, expected_value in expected_top.items():
        if state.get(key) != expected_value:
            failures.append(f"canonical top-level {key} mismatch: {state.get(key)!r}")
    expected_objects = ["PATH_PAPER_OUTER", "PATH_COVER_COMPOUND"]
    expected_metadata = {
        "PATH_PAPER_OUTER": {
            "blender_object_name": "CP02_Paper_overlapped_cubic",
            "collection": "MATERIAL_01_PAPER",
            "group": "Paper",
            "group_order": 1,
            "layer_semantic_id": "LAYER_PAPER",
            "path_semantic_id": "PATH_PAPER_OUTER",
            "path_order": 1,
            "srgb_fill_hex": "#ebe6d1",
            "svg_fill_rule": "nonzero",
            "blender_fill_rule": "NONZERO",
            "blender_fill_solver": "CDT",
        },
        "PATH_COVER_COMPOUND": {
            "blender_object_name": "CP02_Cover_evenodd_compound",
            "collection": "MATERIAL_02_COVER",
            "group": "Cover",
            "group_order": 2,
            "layer_semantic_id": "LAYER_COVER",
            "path_semantic_id": "PATH_COVER_COMPOUND",
            "path_order": 2,
            "srgb_fill_hex": "#2e3847",
            "svg_fill_rule": "evenodd",
            "blender_fill_rule": "EVEN_ODD",
            "blender_fill_solver": "CDT",
        },
    }
    objects = state.get("objects")
    if not isinstance(objects, list):
        return ["canonical objects must be a list"]
    if [item.get("semantic_object_id") for item in objects if isinstance(item, dict)] != expected_objects:
        failures.append("canonical semantic object inventory/order mismatch")
        return failures
    expected_by_path = FIXTURE_SPLINES[fixture_state]
    for obj in objects:
        path_id = obj.get("semantic_object_id")
        for key, expected_value in expected_metadata[path_id].items():
            if obj.get(key) != expected_value:
                failures.append(f"{path_id} canonical {key} mismatch: {obj.get(key)!r}")
        expected_splines = expected_by_path[path_id]
        if obj.get("spline_count") != len(expected_splines):
            failures.append(f"{path_id} canonical spline_count mismatch")
        splines = obj.get("splines")
        if not isinstance(splines, list) or len(splines) != len(expected_splines):
            failures.append(f"{path_id} canonical spline inventory mismatch")
            continue
        for spline_index, (spline, expected_points) in enumerate(zip(splines, expected_splines)):
            expected_spline_id = f"{path_id}:spline{spline_index}"
            if spline.get("semantic_spline_id") != expected_spline_id:
                failures.append(f"{path_id} canonical spline id mismatch at {spline_index}")
            expected_role = "hole" if path_id == "PATH_COVER_COMPOUND" and spline_index == 1 else "outer"
            if spline.get("index") != spline_index or spline.get("role") != expected_role or spline.get("point_count") != len(expected_points):
                failures.append(f"{expected_spline_id} canonical index/role/point_count mismatch")
            points = spline.get("points")
            if not isinstance(points, list) or len(points) != len(expected_points):
                failures.append(f"{expected_spline_id} canonical point inventory mismatch")
                continue
            for point_index, (point, expected_point) in enumerate(zip(points, expected_points)):
                expected_point_id = f"{expected_spline_id}:point{point_index}"
                if point.get("semantic_point_id") != expected_point_id:
                    failures.append(f"{expected_spline_id} point id mismatch at {point_index}")
                for field, coordinate_index in (("co", 0), ("handle_left", 1), ("handle_right", 2)):
                    expected_xyz = [*map(float, expected_point[coordinate_index]), 0.0]
                    if point.get(field) != expected_xyz:
                        failures.append(
                            f"{expected_point_id} {field} mismatch: "
                            f"{point.get(field)!r} != {expected_xyz!r}"
                        )
                if point.get("handle_left_type") != "FREE" or point.get("handle_right_type") != "FREE":
                    failures.append(f"{expected_point_id} handle types must be FREE/FREE")
    return failures


def exact_probe_delta_failures(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    if before.get("semantic_id") != UNRELATED_PROBE_EDIT["semantic_probe_id"]:
        failures.append("before unrelated probe semantic id mismatch")
    if after.get("semantic_id") != UNRELATED_PROBE_EDIT["semantic_probe_id"]:
        failures.append("after unrelated probe semantic id mismatch")
    if before.get("mesh_name") != "CP02_Unrelated_3D_probe_mesh" or after.get("mesh_name") != "CP02_Unrelated_3D_probe_mesh":
        failures.append("unrelated probe mesh name mismatch")
    expected_before = [
        {"index": index, "co": list(vertex)}
        for index, vertex in enumerate(PROBE_VERTICES_BEFORE)
    ]
    expected_after = [
        {"index": index, "co": list(vertex)}
        for index, vertex in enumerate(PROBE_VERTICES_AFTER)
    ]
    if before.get("vertex_count") != len(expected_before) or before.get("vertices") != expected_before:
        failures.append("before unrelated probe vertices differ from pure fixture")
    if after.get("vertex_count") != len(expected_after) or after.get("vertices") != expected_after:
        failures.append("after unrelated probe vertices differ from exact sanctioned delta")
    return failures


COMMAND_RE = re.compile(r"[MCZ]|[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?")


def _finite_float(token: str) -> float:
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"non-finite coordinate {token!r}")
    return value


def parse_cubic_path_data(d: str) -> tuple[list[list[tuple[float, float, float, float, float, float, float, float]]], list[str]]:
    failures: list[str] = []
    normalized = d.replace(",", " ")
    tokens = COMMAND_RE.findall(normalized)
    if " ".join(tokens) != " ".join(normalized.split()):
        return [], ["path data contains unsupported tokens"]
    subpaths: list[list[tuple[float, float, float, float, float, float, float, float]]] = []
    index = 0
    try:
        while index < len(tokens):
            if tokens[index] != "M":
                failures.append(f"subpath must start with M, observed {tokens[index]!r}")
                break
            if index + 2 >= len(tokens):
                failures.append("M command missing coordinates")
                break
            current_x = _finite_float(tokens[index + 1])
            current_y = _finite_float(tokens[index + 2])
            index += 3
            cubics: list[tuple[float, float, float, float, float, float, float, float]] = []
            while index < len(tokens) and tokens[index] == "C":
                if index + 6 >= len(tokens):
                    failures.append("C command missing coordinates")
                    index = len(tokens)
                    break
                x1 = _finite_float(tokens[index + 1])
                y1 = _finite_float(tokens[index + 2])
                x2 = _finite_float(tokens[index + 3])
                y2 = _finite_float(tokens[index + 4])
                x3 = _finite_float(tokens[index + 5])
                y3 = _finite_float(tokens[index + 6])
                cubics.append((current_x, current_y, x1, y1, x2, y2, x3, y3))
                current_x, current_y = x3, y3
                index += 7
            if index >= len(tokens) or tokens[index] != "Z":
                failures.append("subpath is open or missing Z close command")
                break
            index += 1
            if len(cubics) < 3:
                failures.append("closed subpath must contain at least three cubic segments")
            elif (cubics[-1][6], cubics[-1][7]) != (cubics[0][0], cubics[0][1]):
                failures.append("cyclic cubic subpath must return to its M anchor before Z")
            subpaths.append(cubics)
    except ValueError as exc:
        failures.append(str(exc))
    if index != len(tokens):
        failures.append("path data was not completely consumed")
    if not subpaths:
        failures.append("path data has no closed cubic subpaths")
    return subpaths, failures


def verify_cubic_path_data(d: str, expected_segments: tuple[int, ...] | None = None) -> list[str]:
    subpaths, failures = parse_cubic_path_data(d)
    for subpath in subpaths:
        for cubic in subpath:
            if any(value < 0.0 or value > 1024.0 for value in cubic):
                failures.append(f"cubic coordinate outside 1024-unit canvas: {cubic!r}")
    if expected_segments is not None:
        observed = tuple(len(subpath) for subpath in subpaths)
        if observed != expected_segments:
            failures.append(f"subpath segment inventory mismatch: expected {expected_segments} observed {observed}")
    return failures


def _cubic_value(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    u = 1.0 - t
    return u**3 * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + t**3 * p3


def _cubic_extrema_roots(p0: float, p1: float, p2: float, p3: float) -> list[float]:
    a = -p0 + 3 * p1 - 3 * p2 + p3
    b = 2 * p0 - 4 * p1 + 2 * p2
    c = -p0 + p1
    roots: list[float] = []
    if abs(a) < 1e-12:
        if abs(b) > 1e-12:
            roots.append(-c / b)
    else:
        disc = b * b - 4 * a * c
        if disc >= -1e-12:
            disc = max(0.0, disc)
            root = math.sqrt(disc)
            roots.extend([(-b + root) / (2 * a), (-b - root) / (2 * a)])
    return [value for value in roots if 0.0 < value < 1.0]


def cubic_path_bounds(d: str) -> tuple[float, float, float, float]:
    subpaths, failures = parse_cubic_path_data(d)
    if failures:
        raise ValueError("; ".join(failures))
    xs: list[float] = []
    ys: list[float] = []
    for cubics in subpaths:
        for x0, y0, x1, y1, x2, y2, x3, y3 in cubics:
            xs.extend([x0, x3])
            ys.extend([y0, y3])
            for t in _cubic_extrema_roots(x0, x1, x2, x3):
                xs.append(_cubic_value(x0, x1, x2, x3, t))
            for t in _cubic_extrema_roots(y0, y1, y2, y3):
                ys.append(_cubic_value(y0, y1, y2, y3, t))
    return (round(min(xs), 3), round(min(ys), 3), round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3))


def parse_git_ls_tree_z(data: bytes, expected_rel: str) -> str:
    records = [record for record in data.split(b"\0") if record]
    if len(records) != 1:
        raise ValueError(f"expected exactly one git ls-tree record for {expected_rel!r}, observed {len(records)}")
    try:
        record = records[0].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"git ls-tree record is not UTF-8 for {expected_rel!r}") from exc
    if "\t" not in record:
        raise ValueError(f"malformed git ls-tree record without TAB for {expected_rel!r}")
    header, observed_path = record.split("\t", 1)
    if observed_path != expected_rel:
        raise ValueError(f"git ls-tree unexpected path: {observed_path!r} != {expected_rel!r}")
    fields = header.split(" ")
    if len(fields) != 3:
        raise ValueError(f"malformed git ls-tree header field count for {expected_rel!r}: {header!r}")
    mode, object_type, object_id = fields
    if not mode or object_type != "blob" or not re.fullmatch(r"[0-9a-f]{40,64}", object_id):
        raise ValueError(f"malformed git ls-tree blob header for {expected_rel!r}: {header!r}")
    return object_id


def git_blob_for(path: Path) -> str:
    rel = str(path.relative_to(ROOT))
    proc = subprocess.run(["/usr/bin/git", "-C", str(ROOT), "ls-tree", "-z", "HEAD", "--", rel], capture_output=True)
    if proc.returncode != 0:
        return ""
    try:
        return parse_git_ls_tree_z(proc.stdout, rel)
    except ValueError:
        return ""


def frozen_proof_inventory(root: Path = ROOT) -> dict[str, Any]:
    if not FROZEN_PROOF.exists() or not FROZEN_PROOF.is_dir():
        return {"status": "failed", "failures": [f"frozen proof package missing or not a directory: {FROZEN_PROOF}"], "files": []}
    files: list[dict[str, str]] = []
    failures: list[str] = []
    for path in sorted(FROZEN_PROOF.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(root))
        blob = git_blob_for(path)
        if not blob:
            failures.append(f"frozen proof file is not bound to HEAD git blob: {rel}")
        files.append({"path": rel, "sha256": sha256(path), "git_blob": blob})
    inventory_sha = hashlib.sha256(json.dumps([(item["path"], item["sha256"], item["git_blob"]) for item in files], sort_keys=True).encode()).hexdigest()
    return {"status": "passed" if not failures else "failed", "failures": failures, "files": files, "inventory_sha256": inventory_sha}


def verify_frozen_proof_gate() -> dict[str, Any]:
    failures: list[str] = []
    if not FROZEN_PROOF_MANIFEST.exists():
        return {"status": "failed", "failures": [f"frozen proof manifest missing: {FROZEN_PROOF_MANIFEST}"]}
    manifest = read_json(FROZEN_PROOF_MANIFEST)
    inventory = frozen_proof_inventory()
    failures.extend(inventory.get("failures", []))
    if manifest.get("artifact") != "Resources/AppIconConcepts/ArchivalPacket.icon":
        failures.append("frozen proof manifest artifact mismatch")
    if manifest.get("inventory_sha256") != inventory.get("inventory_sha256"):
        failures.append("frozen proof inventory SHA-256 mismatch")
    if manifest.get("files") != inventory.get("files"):
        failures.append("frozen proof file inventory differs from committed manifest")
    return {
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "manifest": str(FROZEN_PROOF_MANIFEST),
        "manifest_sha256": sha256(FROZEN_PROOF_MANIFEST),
        "inventory": inventory,
    }


def validate_svg(path: Path) -> dict[str, Any]:
    failures: list[str] = []
    if not regular_nofollow(path):
        return {"path": str(path), "sha256": None, "failures": [f"missing SVG {path}"], "path_count": 0}
    try:
        tree = ET.parse(path)
    except (ET.ParseError, OSError) as exc:
        return {"path": str(path), "sha256": sha256(path), "failures": [f"malformed SVG XML: {exc}"], "path_count": 0}
    root = tree.getroot()
    ids: list[str] = []
    orders: list[str] = []
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        failures.append("root is not svg")
    if root.attrib.get("width") != "1024" or root.attrib.get("height") != "1024":
        failures.append(f"width/height not 1024: {root.attrib.get('width')} {root.attrib.get('height')}")
    if root.attrib.get("viewBox") != "0 0 1024 1024":
        failures.append(f"viewBox not 1024 square: {root.attrib.get('viewBox')}")
    path_bounds: dict[str, tuple[float, float, float, float]] = {}
    for elem in root.iter():
        local = elem.tag.split("}")[-1]
        if elem.tag not in ALLOWED_TAGS or local in FORBIDDEN_LOCAL_NAMES:
            failures.append(f"unsupported SVG element {elem.tag}")
        allowed_attrs = ALLOWED_ATTRS.get(elem.tag, set())
        for attr in elem.attrib:
            if attr not in allowed_attrs:
                failures.append(f"unsupported SVG attribute on {local}: {attr}")
        if "id" in elem.attrib:
            ids.append(elem.attrib["id"])
        if "data-cal02-order" in elem.attrib:
            orders.append(elem.attrib["data-cal02-order"])
        if elem.tag == "{http://www.w3.org/2000/svg}path":
            path_id = elem.attrib.get("id", "")
            d = elem.attrib.get("d", "")
            spec = EXPECTED_PATHS.get(path_id)
            if spec is None:
                failures.append(f"unexpected path id {path_id!r}")
                spec = {}
            failures.extend(f"{path_id}: {failure}" for failure in verify_cubic_path_data(d, spec.get("segments")))
            expected_d = spec.get("d")
            if expected_d is not None and d != expected_d:
                failures.append(f"{path_id}: path data differs from canonical pure fixture")
            try:
                bounds = cubic_path_bounds(d)
                path_bounds[path_id] = bounds
                if bounds[2] <= 50 or bounds[3] <= 50:
                    failures.append(f"{path_id}: nontrivial bounds check failed: {bounds}")
                expected_bounds = EXPECTED_SEMANTIC_BOUNDS.get(path_id)
                if expected_bounds and any(abs(bounds[i] - expected_bounds[i]) > 0.01 for i in range(4)):
                    failures.append(f"{path_id}: cubic-extrema semantic bounds mismatch: {bounds} != {expected_bounds}")
            except ValueError as exc:
                failures.append(f"{path_id}: {exc}")
    if len(ids) != len(set(ids)):
        failures.append(f"duplicate SVG IDs: {ids}")
    if path.name == "cp02-review.svg":
        groups = list(root.iter("{http://www.w3.org/2000/svg}g"))
        if list(root) != groups:
            failures.append("review SVG root must directly contain only its two semantic groups")
        observed_groups = [(group.attrib.get("id"), group.attrib.get("data-cal02-group"), group.attrib.get("data-cal02-order")) for group in groups]
        if observed_groups != [("LAYER_PAPER", "Paper", "1"), ("LAYER_COVER", "Cover", "2")]:
            failures.append(f"review SVG group inventory/order mismatch: {observed_groups}")
        missing_ids = sorted(EXPECTED_IDS - set(ids))
        if missing_ids:
            failures.append(f"review SVG missing expected IDs: {missing_ids}")
        unexpected_ids = sorted(set(ids) - EXPECTED_IDS)
        if unexpected_ids:
            failures.append(f"review SVG unexpected IDs: {unexpected_ids}")
        observed_path_ids: list[str | None] = []
        for elem in root.iter("{http://www.w3.org/2000/svg}path"):
            path_id = elem.attrib.get("id")
            observed_path_ids.append(path_id)
            spec = EXPECTED_PATHS.get(path_id or "")
            if spec is None:
                failures.append(f"unexpected path id {path_id!r}")
                continue
            for field in ("fill", "fill-rule"):
                if elem.attrib.get(field) != spec[field]:
                    failures.append(f"{path_id} {field} mismatch: {elem.attrib.get(field)!r}")
            if elem.attrib.get("data-cal02-order") != spec["order"]:
                failures.append(f"{path_id} order mismatch: {elem.attrib.get('data-cal02-order')!r}")
            if path_id == "PATH_COVER_COMPOUND" and elem.attrib.get("fill-rule") != "evenodd":
                failures.append("Cover compound-hole semantics require evenodd fill-rule")
        if observed_path_ids != ["PATH_PAPER_OUTER", "PATH_COVER_COMPOUND"]:
            failures.append(f"review SVG path order mismatch: {observed_path_ids}")
        expected_children = {
            "LAYER_PAPER": ["PATH_PAPER_OUTER"],
            "LAYER_COVER": ["PATH_COVER_COMPOUND"],
        }
        for group in groups:
            children = list(group)
            child_ids = [child.attrib.get("id") for child in children]
            if child_ids != expected_children.get(group.attrib.get("id"), []):
                failures.append(f"review SVG path/group parentage mismatch for {group.attrib.get('id')}: {child_ids}")
            if any(child.tag != "{http://www.w3.org/2000/svg}path" for child in children):
                failures.append(f"review SVG semantic group contains a non-path child: {group.attrib.get('id')}")
        if orders != ["1", "1", "2", "2"]:
            failures.append(f"review SVG group/path orders mismatch: {orders}")
    elif path.name in EXPECTED_GROUP_SVGS:
        spec = EXPECTED_GROUP_SVGS[path.name]
        if ids != spec["ids"]:
            failures.append(f"{path.name} ids mismatch: {ids}")
        groups = list(root.iter("{http://www.w3.org/2000/svg}g"))
        paths = list(root.iter("{http://www.w3.org/2000/svg}path"))
        if len(groups) != 1 or len(paths) != 1:
            failures.append(f"{path.name} expected one group and one path; observed {len(groups)} groups {len(paths)} paths")
        if groups:
            group = groups[0]
            for field, expected in (("id", spec["group_id"]), ("data-cal02-group", spec["group_value"]), ("data-cal02-order", spec["group_order"])):
                if group.attrib.get(field) != expected:
                    failures.append(f"{path.name} group {field} mismatch: {group.attrib.get(field)!r}")
            if list(root) != [group]:
                failures.append(f"{path.name} semantic group is not the sole direct root child")
        if paths:
            elem = paths[0]
            for field, expected in (("id", spec["path_id"]), ("fill", spec["fill"]), ("fill-rule", spec["fill-rule"]), ("data-cal02-order", spec["path_order"])):
                if elem.attrib.get(field) != expected:
                    failures.append(f"{path.name} path {field} mismatch: {elem.attrib.get(field)!r}")
            if not groups or list(groups[0]) != [elem]:
                failures.append(f"{path.name} path is not the sole direct child of its semantic group")
    return {"path": str(path), "sha256": sha256(path), "failures": failures, "path_count": sum(1 for elem in root.iter("{http://www.w3.org/2000/svg}path")), "ids": ids, "path_bounds": path_bounds}


def require_file_hash(path: Path, failures: list[str], label: str) -> str:
    if not regular_nofollow(path):
        failures.append(f"missing, empty, non-regular, or symlinked {label}: {path}")
        return ""
    return sha256(path)


def validate_audit_pair(attempt_dir: Path, failures: list[str]) -> None:
    first = attempt_dir / "audits/cp02-audit-first.json"
    reopen_before = attempt_dir / "audits/cp02-audit-reopen-before-edit.json"
    second = attempt_dir / "audits/cp02-audit-second.json"
    reopen_after = attempt_dir / "audits/cp02-audit-reopen-after-edit.json"
    unrelated = attempt_dir / "unrelated-3d-edit/audit-after-unrelated-3d.json"
    for path in (first, reopen_before, second, reopen_after, unrelated):
        require_file_hash(path, failures, path.name)
    if not all(path.exists() for path in (first, reopen_before, second, reopen_after, unrelated)):
        return
    documents = {
        "first": read_json(first),
        "reopen-before": read_json(reopen_before),
        "second": read_json(second),
        "reopen-after": read_json(reopen_after),
        "unrelated": read_json(unrelated),
    }
    expected_metadata = {
        "first": ("before", "before", "before", attempt_dir / "blender/cp02-control.blend"),
        "reopen-before": ("reopened-before-edit", "before", "before", attempt_dir / "blender/cp02-control.blend"),
        "second": ("after-one-handle-edit", "after", "before", attempt_dir / "blender/cp02-control-edited.blend"),
        "reopen-after": ("reopened-after-edit", "after", "before", attempt_dir / "blender/cp02-control-edited.blend"),
        "unrelated": ("after-unrelated-3d-edit", "after", "after", attempt_dir / "unrelated-3d-edit/cp02-control-unrelated.blend"),
    }
    states: dict[str, dict[str, Any]] = {}
    for label, document in documents.items():
        state = document.get("canonical_state")
        if not isinstance(state, dict) or state.get("schema") != "cal02-canonical-icon-vector-state-v1":
            failures.append(f"{label} audit canonical state schema mismatch")
            return
        states[label] = state
        expected_label, expected_fixture, expected_probe, expected_input = expected_metadata[label]
        if document.get("status") != "passed" or document.get("failures") != []:
            failures.append(f"{label} audit does not record an exact clean pass")
        if document.get("state_label") != expected_label:
            failures.append(f"{label} audit state label mismatch")
        if document.get("input") != str(expected_input):
            failures.append(f"{label} audit input path mismatch")
        if document.get("fixture_state") != expected_fixture or document.get("probe_state") != expected_probe:
            failures.append(f"{label} audit fixture/probe state metadata mismatch")
        failures.extend(
            f"{label}: {failure}"
            for failure in canonical_fixture_geometry_failures(state, expected_fixture)
        )
    first_state = states["first"]
    reopen_before_state = states["reopen-before"]
    second_state = states["second"]
    reopen_after_state = states["reopen-after"]
    unrelated_state = states["unrelated"]
    if first_state != reopen_before_state:
        failures.append("reopened native-state equality failed before edit")
    if second_state != reopen_after_state:
        failures.append("reopened native-state equality failed after edit")
    recomputed_delta = canonical_state_delta(reopen_before_state, second_state)
    embedded_delta = documents["second"].get("one_handle_delta_from_previous")
    if documents["second"].get("previous_state_report") != str(reopen_before):
        failures.append("second audit previous-state-report path mismatch")
    if recomputed_delta["status"] != "passed":
        failures.append(f"exact one-handle-only canonical delta failed: {recomputed_delta}")
    if embedded_delta != recomputed_delta:
        failures.append("embedded one-handle delta does not match validator recomputation")
    if second_state != unrelated_state:
        failures.append("unrelated-3D edit changed ICON_VECTOR canonical audit state")
    before_probe = probe_mesh_state(documents["second"])
    after_probe = probe_mesh_state(documents["unrelated"])
    if not before_probe or not after_probe:
        failures.append("unrelated-3D probe mesh state missing from audit reports")
    else:
        failures.extend(exact_probe_delta_failures(before_probe, after_probe))


def validate_svg_outputs(attempt_dir: Path, failures: list[str]) -> dict[str, str]:
    hashes: dict[str, str] = {}
    review = attempt_dir / "svg/cp02-review.svg"
    for path in [review, attempt_dir / "svg/Paper.svg", attempt_dir / "svg/Cover.svg"]:
        report = validate_svg(path)
        if report["failures"]:
            failures.extend(report["failures"])
        if report["sha256"]:
            hashes[str(path.relative_to(attempt_dir))] = report["sha256"]
    expected_files = {"cp02-review.svg", "Paper.svg", "Cover.svg"}
    observed = {path.name for path in (attempt_dir / "svg").glob("*.svg")} if (attempt_dir / "svg").exists() else set()
    if observed != expected_files:
        failures.append(f"primary SVG inventory mismatch: {sorted(observed)!r}")
    for directory in ("determinism/svg-pass-1", "determinism/svg-pass-2", "determinism/reopened-svg-pass-1", "determinism/reopened-svg-pass-2", "unrelated-3d-edit/svg"):
        observed = {path.name for path in (attempt_dir / directory).glob("*.svg")} if (attempt_dir / directory).exists() else set()
        if observed != expected_files:
            failures.append(f"{directory} SVG inventory mismatch: {sorted(observed)!r}")
        for name in sorted(expected_files):
            rel = f"{directory}/{name}"
            path = attempt_dir / rel
            report = validate_svg(path)
            if report["failures"]:
                failures.extend(f"{rel}: {failure}" for failure in report["failures"])
            if report["sha256"]:
                hashes[rel] = report["sha256"]
    for name in sorted(expected_files):
        primary_hash = hashes.get(f"svg/{name}")
        for directory in ("determinism/svg-pass-1", "determinism/svg-pass-2", "determinism/reopened-svg-pass-1", "determinism/reopened-svg-pass-2", "unrelated-3d-edit/svg"):
            rel = f"{directory}/{name}"
            if primary_hash and hashes.get(rel) != primary_hash:
                failures.append(f"SVG byte determinism/unrelated-3D isolation failed for {rel}")
    return hashes


def validate_inkscape_query(attempt_dir: Path, failures: list[str]) -> None:
    query_stdout = attempt_dir / "reports/inkscape-query-all.json.stdout"
    if not regular_nofollow(query_stdout):
        failures.append(f"missing Inkscape query stdout: {query_stdout}")
        return
    rows: dict[str, tuple[float, float, float, float]] = {}
    for line in query_stdout.read_text(encoding="utf-8").splitlines():
        parts = line.split(",")
        if len(parts) != 5:
            failures.append(f"malformed Inkscape query row: {line!r}")
            continue
        try:
            values = tuple(float(value) for value in parts[1:])
            if not all(math.isfinite(value) for value in values):
                failures.append(f"non-finite Inkscape query value: {line!r}")
                continue
            if parts[0] in rows:
                failures.append(f"duplicate Inkscape query ID: {parts[0]!r}")
                continue
            rows[parts[0]] = values
        except ValueError:
            failures.append(f"non-finite Inkscape query value: {line!r}")
    if set(rows) != set(EXPECTED_QUERY_BOUNDS):
        failures.append(f"Inkscape query ID set mismatch: {sorted(rows)!r}")
    for key, expected in EXPECTED_QUERY_BOUNDS.items():
        if key in rows:
            # Inkscape reports SVG user-unit bounds directly; allow only
            # decimal serialization/query noise, not an optical correction.
            if any(abs(rows[key][i] - expected[i]) > 0.01 for i in range(4)):
                failures.append(f"Inkscape query bounds mismatch for {key}: {rows[key]!r} != {expected!r}")


def validate_parity_and_exports(attempt_dir: Path, failures: list[str]) -> None:
    for size in (1024, 128, 32, 16, 4096):
        path = attempt_dir / f"inkscape-exports/cp02-review-{size}.png"
        require_file_hash(path, failures, f"Inkscape export {size}")
        if regular_nofollow(path):
            try:
                if png_dimensions(path) != (size, size):
                    failures.append(f"Inkscape export {size} has wrong dimensions: {png_dimensions(path)!r}")
            except ValueError as exc:
                failures.append(str(exc))
    blender_mask = attempt_dir / "mask/blender-mask-4096.png"
    inkscape_mask = attempt_dir / "inkscape-exports/cp02-review-4096.png"
    require_file_hash(blender_mask, failures, "Blender supersampled mask")
    if regular_nofollow(blender_mask):
        try:
            if png_dimensions(blender_mask) != (4096, 4096):
                failures.append(f"Blender supersampled mask has wrong dimensions: {png_dimensions(blender_mask)!r}")
        except ValueError as exc:
            failures.append(str(exc))
    parity = attempt_dir / "parity/cp02-alpha-mask-parity.json"
    if not parity.exists():
        failures.append(f"missing supersampled alpha-mask parity report: {parity}")
        return
    report = read_json(parity)
    if report.get("schema_version") != 1:
        failures.append("parity report schema mismatch")
    if report.get("status") != "passed":
        failures.append(f"parity producer status was not passed: {report.get('status')!r}")
    if report.get("method") != "4x supersampled alpha, 1024px thresholded block-average downsample":
        failures.append("parity report method mismatch")
    if report.get("supersample_scale") != SUPERSAMPLE_SCALE or report.get("alpha_threshold") != ALPHA_THRESHOLD:
        failures.append("parity report does not use declared 4x/alpha-128 method")
    if report.get("output_size") != OUTPUT_SIZE:
        failures.append(f"parity output size mismatch: {report.get('output_size')!r}")
    if report.get("required_iou") != 0.999:
        failures.append("parity required IoU metadata mismatch")
    if report.get("boundary_metric") != "bidirectional chessboard distance between thresholded output-pixel boundaries":
        failures.append("parity boundary metric mismatch")
    if report.get("required_output_pixel_boundary_discrepancy_max") != 1:
        failures.append("parity boundary acceptance metadata mismatch")
    if report.get("expected_foreground_bbox") != list(EXPECTED_FOREGROUND_BBOX):
        failures.append("parity expected foreground bounding box metadata mismatch")
    if report.get("foreground_bbox_tolerance") != FOREGROUND_BBOX_TOLERANCE:
        failures.append("parity foreground bounding box tolerance mismatch")
    if report.get("blender_mask") != str(blender_mask) or report.get("inkscape_mask") != str(inkscape_mask):
        failures.append("parity report source mask paths mismatch")
    if blender_mask.exists() and inkscape_mask.exists():
        if report.get("blender_mask_sha256") != sha256(blender_mask):
            failures.append("parity report Blender mask hash mismatch")
        if report.get("inkscape_mask_sha256") != sha256(inkscape_mask):
            failures.append("parity report Inkscape mask hash mismatch")
        try:
            bw, bh, ba = read_png_alpha_independent(blender_mask)
            iw, ih, ia = read_png_alpha_independent(inkscape_mask)
            blender = downsample_threshold_independent(bw, bh, ba)
            inkscape = downsample_threshold_independent(iw, ih, ia)
            metrics = calculate_mask_metrics_independent(blender, inkscape)
            failures.extend(parity_report_failures_independent(report, metrics))
        except Exception as exc:
            failures.append(f"parity recomputation failed: {exc}")
    if report.get("iou", 0) < 0.999:
        failures.append(f"parity IoU below threshold: {report.get('iou')!r}")
    if report.get("output_pixel_boundary_discrepancy", 99) > 1:
        failures.append(f"parity boundary discrepancy exceeds one output pixel: {report.get('output_pixel_boundary_discrepancy')!r}")


def validate_ictool_outputs(attempt_dir: Path, failures: list[str]) -> None:
    observed = {path.stem.replace("ArchivalPacket-", "") for path in (attempt_dir / "ictool-renders").glob("ArchivalPacket-*.png")} if (attempt_dir / "ictool-renders").exists() else set()
    if observed != EXPECTED_ICON_RENDITIONS:
        failures.append(f"ictool rendition inventory mismatch: {sorted(observed)!r}")
    for rendition in EXPECTED_ICON_RENDITIONS:
        path = attempt_dir / f"ictool-renders/ArchivalPacket-{rendition}.png"
        require_file_hash(path, failures, f"ictool {rendition} rendition")
        if regular_nofollow(path):
            try:
                if png_dimensions(path) != (1024, 1024):
                    failures.append(f"ictool {rendition} rendition has wrong dimensions: {png_dimensions(path)!r}")
            except ValueError as exc:
                failures.append(str(exc))


def _under_directory(path: Path, directory: Path) -> bool:
    try:
        path.resolve(strict=False).relative_to(directory.resolve(strict=False))
        return True
    except ValueError:
        return False


def validate_native_report(report_path: Path) -> dict[str, Any]:
    failures: list[str] = []
    if not regular_nofollow(report_path):
        return {
            "status": "failed",
            "failures": ["Stage 0 input report is missing, empty, non-regular, or symlinked"],
            "report_path": str(report_path),
        }
    report = read_json(report_path)
    manifest = read_json(NATIVE_CONTENT_MANIFEST)
    try:
        fixed_plan = load_plan()
    except Exception as exc:
        return {"status": "failed", "failures": [f"tracked fixed DAG is invalid: {exc}"], "report_path": str(report_path)}
    attempt_dir = Path(report.get("attempt_dir") or report_path.parent)
    if not attempt_dir.is_absolute():
        failures.append("Stage 0 report attempt_dir must be absolute")
    if (
        re.fullmatch(r"CAL02-A1-\d{8}T\d{6}Z-\d+", attempt_dir.name) is None
        or attempt_dir.parent.resolve(strict=False)
        != (ROOT / ".build/app-icon-calibration/02/attempts").resolve(strict=False)
    ):
        failures.append("Stage 0 report attempt_dir is not the exact reserved round path")
    if not _under_directory(report_path, attempt_dir):
        failures.append("Stage 0 report path is not under attempt_dir")
    if report.get("schema_version") != 1:
        failures.append("Stage 0 report schema mismatch")
    if report.get("attempt_id") != "CAL02-A1":
        failures.append("Stage 0 report attempt id mismatch")
    replacements = {
        "ATTEMPT_DIR": str(attempt_dir),
        "REPO_ROOT": str(ROOT),
    }
    expanded_commands = [
        {
            **row,
            "argv": [expand_plan_value(argument, replacements) for argument in row["argv"]],
            "report_path": expand_plan_value(row["report_path"], replacements),
            "expected_outputs": [expand_plan_value(output, replacements) for output in row["expected_outputs"]],
        }
        for row in fixed_plan["commands"]
    ]
    row_set = report.get("row_set")
    if row_set == "cp02-acceptance-input-v1":
        expected_root_fields = {
            "schema_version", "producer", "row_set", "expected_command_ids",
            "validated_later_by", "attempt_id", "attempt_dir", "status",
            "dag_hash", "fixed_plan_sha256", "native_log_evidence", "reports",
        }
        if set(report) != expected_root_fields:
            failures.append("CP02 acceptance input root field set mismatch")
        expected_ids = CP02_ACCEPTANCE_INPUT_IDS
        if report.get("status") != "pending_full_acceptance":
            failures.append("CP02 acceptance input must be pending_full_acceptance")
        if report.get("producer") != "cal02-native-stage0-launcher":
            failures.append("CP02 acceptance input producer mismatch")
        if report_path != attempt_dir / "validation/native-stage0-acceptance-input.json":
            failures.append("CP02 acceptance input report path mismatch")
    elif row_set == "final-manifest-validation-v1":
        expected_root_fields = {
            "schema_version", "row_set", "expected_command_ids", "attempt_id",
            "attempt_dir", "round_consumption_lock", "git_head", "git_tree",
            "origin_branch_tip", "status", "dag_hash", "fixed_plan_sha256",
            "native_log_evidence", "reports",
        }
        if set(report) != expected_root_fields:
            failures.append("final Stage 0 manifest root field set mismatch")
        expected_ids = FINAL_MANIFEST_COMMAND_IDS
        if report.get("status") != "passed":
            failures.append("final Stage 0 manifest status must be passed")
        if report_path != attempt_dir / "STAGE0_BACKGROUND_REPORT.json":
            failures.append("final Stage 0 manifest report path mismatch")
        expected_lock = ROOT / ".build/app-icon-calibration/02/locks/CAL02-A1.consumed.lock.json"
        if report.get("round_consumption_lock") != str(expected_lock) or not regular_nofollow(expected_lock):
            failures.append("final Stage 0 manifest global one-shot lock binding is missing or unsafe")
    else:
        failures.append(f"unknown Stage 0 row set: {row_set!r}")
        expected_ids = FINAL_MANIFEST_COMMAND_IDS
    if report.get("expected_command_ids") != expected_ids:
        failures.append("Stage 0 explicit expected_command_ids mismatch")
    commands = report.get("reports", [])
    if not isinstance(commands, list):
        failures.append("Stage 0 reports must be a list")
        commands = []
    observed_ids = [row.get("command_id") for row in commands]
    if observed_ids != expected_ids:
        failures.append(f"Stage 0 command order mismatch: {observed_ids}")
    log_evidence = report.get("native_log_evidence")
    expected_log_path = attempt_dir / "logs/native-stage0-launcher.jsonl"
    if not isinstance(log_evidence, dict):
        failures.append("Stage 0 report lacks native JSONL log evidence")
    else:
        if log_evidence.get("path") != str(expected_log_path):
            failures.append("native JSONL log path mismatch")
        if log_evidence.get("row_count") != len(commands) or log_evidence.get("command_ids") != observed_ids:
            failures.append("native JSONL log row inventory mismatch")
        byte_count = log_evidence.get("byte_count")
        if not isinstance(byte_count, int) or byte_count <= 0:
            failures.append("native JSONL log byte count is invalid")
        elif not regular_nofollow(expected_log_path):
            failures.append("native JSONL log is missing or unsafe")
        else:
            raw_log = expected_log_path.read_bytes()
            if len(raw_log) != byte_count:
                failures.append("native JSONL log byte count differs from bound evidence")
            if hashlib.sha256(raw_log).hexdigest() != log_evidence.get("sha256"):
                failures.append("native JSONL log SHA-256 mismatch")
            if not raw_log.endswith(b"\n"):
                failures.append("native JSONL log is not newline terminated")
            else:
                log_lines = raw_log.splitlines()
                if len(log_lines) != len(commands):
                    failures.append("native JSONL log line count mismatch")
                else:
                    for log_index, (line, command_row) in enumerate(zip(log_lines, commands)):
                        try:
                            log_row = json.loads(line)
                        except Exception as exc:
                            failures.append(f"native JSONL row {log_index} is malformed: {exc}")
                            continue
                        expected_row = dict(command_row)
                        expected_row.pop("report_sha256", None)
                        if log_row != expected_row:
                            failures.append(f"native JSONL row {log_index} differs from its report row")
    expected_dag_hash = fixed_dag_sha256(fixed_plan)
    if report.get("dag_hash") != expected_dag_hash:
        failures.append("Stage 0 report DAG hash differs from tracked fixed DAG")
    if report.get("dag_hash") != manifest.get("frozen_dag_sha256"):
        failures.append("Stage 0 report DAG hash differs from reviewed native manifest")
    expected_plan_hash = plan_sha256(fixed_plan)
    if report.get("fixed_plan_sha256") != expected_plan_hash:
        failures.append("Stage 0 report fixed plan hash mismatch")
    seen_reports: set[str] = set()
    for index, row in enumerate(commands):
        if not isinstance(row, dict) or set(row) != NATIVE_REPORT_FIELDS:
            failures.append(f"native command report field set mismatch at index {index}")
            if not isinstance(row, dict):
                continue
        if index >= len(expanded_commands):
            failures.append(f"unexpected command row at index {index}")
            continue
        command_spec = expanded_commands[index]
        command_id = row.get("command_id")
        if command_id != command_spec["id"]:
            failures.append(f"command id mismatch at {index}: {command_id!r} != {command_spec['id']!r}")
        if row.get("command_index") != command_spec["index"]:
            failures.append(f"{command_id} command index mismatch")
        if row.get("target") != command_spec["target"] or row.get("target") != EXPECTED_TARGET_BY_ID.get(command_id):
            failures.append(f"{command_id} target mapping mismatch")
        if row.get("dag_hash") != report.get("dag_hash"):
            failures.append(f"{command_id} DAG hash mismatch")
        if row.get("fixed_plan_sha256") != expected_plan_hash:
            failures.append(f"{command_id} fixed plan hash mismatch")
        if row.get("attempt_id") != "CAL02-A1" or row.get("attempt_dir") != str(attempt_dir):
            failures.append(f"{command_id} attempt binding mismatch")
        if row.get("production_launcher_source_sha256") != manifest.get("production_launcher_source_sha256"):
            failures.append(f"{command_id} source hash mismatch")
        if row.get("production_launcher_binary_sha256") != manifest.get("production_launcher_binary_sha256"):
            failures.append(f"{command_id} production binary hash mismatch")
        if row.get("static_audit_sha256") != manifest.get("static_audit_sha256"):
            failures.append(f"{command_id} static audit hash mismatch")
        if row.get("frozen_proof_manifest_sha256") != manifest.get("frozen_proof_manifest_sha256"):
            failures.append(f"{command_id} frozen proof hash mismatch")
        if row.get("argv") != command_spec["argv"]:
            failures.append(f"{command_id} argv differs from tracked fixed DAG")
        if row.get("argv_sha256") != canonical_sha(command_spec["argv"]):
            failures.append(f"{command_id} argv hash mismatch")
        try:
            expected_spawn = expected_spawn_argv(command_spec)
        except (KeyError, TypeError, ValueError) as exc:
            failures.append(f"{command_id} process-policy mapping is invalid: {exc}")
            expected_spawn = []
        if row.get("spawn_argv") != expected_spawn:
            failures.append(f"{command_id} spawn argv differs from the exact process-policy envelope")
        if row.get("spawn_argv_sha256") != canonical_sha(expected_spawn):
            failures.append(f"{command_id} spawn argv hash mismatch")
        if row.get("process_policy_sha256") != canonical_sha(fixed_process_policy(fixed_plan)):
            failures.append(f"{command_id} fixed process-policy hash mismatch")
        report_file = Path(row.get("report_path", ""))
        if str(report_file) != command_spec["report_path"]:
            failures.append(f"{command_id} report path differs from tracked fixed DAG")
        if row.get("report_path_under_attempt_dir") is not True:
            failures.append(f"{command_id} report_path_under_attempt_dir is not true")
        if not report_file.is_absolute() or not _under_directory(report_file, attempt_dir):
            failures.append(f"{command_id} report path outside attempt dir")
        if str(report_file) in seen_reports:
            failures.append(f"{command_id} duplicate report path")
        seen_reports.add(str(report_file))
        if report_file.is_absolute() and _under_directory(report_file, attempt_dir):
            if not regular_nofollow(report_file):
                failures.append(f"{command_id} report file is missing, empty, non-regular, or symlinked: {report_file}")
            elif row.get("report_sha256") != sha256(report_file):
                failures.append(f"{command_id} report_sha256 mismatch")
        for stream in ("stdout", "stderr"):
            stream_path = Path(row.get(f"{stream}_path", ""))
            expected_stream_path = Path(command_spec["report_path"] + f".{stream}")
            if stream_path != expected_stream_path:
                failures.append(f"{command_id} {stream} path differs from tracked fixed DAG")
            if not stream_path.is_absolute() or not _under_directory(stream_path, attempt_dir):
                failures.append(f"{command_id} {stream} path outside attempt dir")
            elif not regular_nofollow(stream_path, allow_empty=True):
                failures.append(f"{command_id} {stream} file is missing, non-regular, or symlinked")
            elif row.get(f"{stream}_sha256") != sha256(stream_path):
                failures.append(f"{command_id} {stream} sha256 mismatch")
        if row.get("outcome") != "passed":
            failures.append(f"command {command_id} did not pass")
        if row.get("child_exit_code") != 0:
            failures.append(f"command {command_id} child exit code was not zero")
        if row.get("final_group_absent") is not True:
            failures.append(f"command {command_id} lacks final process-group absence proof")
        if row.get("direct_child_pid_dead") is not True:
            failures.append(f"command {command_id} lacks direct child death proof")
        if row.get("violations") != []:
            failures.append(f"command {command_id} has nonempty violation evidence")
        if row.get("cleanup_identity_failures") != []:
            failures.append(f"command {command_id} has cleanup identity failures")
        watchdog = row.get("watchdog")
        if not isinstance(watchdog, dict) or watchdog.get("fired") is not False:
            failures.append(f"command {command_id} watchdog did not record a clean non-fired outcome")
        descendant_death = row.get("descendant_pid_death")
        if not isinstance(descendant_death, list) or any(not isinstance(item, dict) or item.get("dead") is not True for item in descendant_death):
            failures.append(f"command {command_id} descendant death inventory is invalid")
        if not isinstance(row.get("child_live"), dict) or not row["child_live"].get("pid") or not row["child_live"].get("pgid"):
            failures.append(f"command {command_id} lacks concrete CHILD_LIVE pid/pgid")
        if row.get("sample_count", 0) <= 0:
            failures.append(f"command {command_id} has empty sampling evidence")
        samples = row.get("samples")
        if not isinstance(samples, list) or len(samples) != row.get("sample_count"):
            failures.append(f"command {command_id} sample inventory/count mismatch")
        else:
            monotonic_values: list[float] = []
            for sample_index, sample in enumerate(samples):
                if not isinstance(sample, dict):
                    failures.append(f"command {command_id} sample {sample_index} is not an object")
                    continue
                try:
                    monotonic_value = float(sample.get("monotonic_seconds"))
                    api_latency = float(sample.get("api_latency_seconds"))
                except (TypeError, ValueError):
                    failures.append(f"command {command_id} sample {sample_index} timing is invalid")
                    continue
                if not math.isfinite(monotonic_value) or not math.isfinite(api_latency) or api_latency < 0 or api_latency > 0.25:
                    failures.append(f"command {command_id} sample {sample_index} timing exceeds the sentinel contract")
                monotonic_values.append(monotonic_value)
                identity = sample.get("frontmost_identity")
                if not isinstance(identity, dict):
                    failures.append(f"command {command_id} sample {sample_index} lacks a resolved frontmost identity")
                if not isinstance(sample.get("descendants"), list) or not isinstance(sample.get("descendant_paths"), dict):
                    failures.append(f"command {command_id} sample {sample_index} descendant evidence is malformed")
            if any(later <= earlier or later - earlier > 0.25 for earlier, later in zip(monotonic_values, monotonic_values[1:])):
                failures.append(f"command {command_id} sample cadence is non-monotonic or exceeds 250 ms")
        api_latencies = row.get("api_latency_seconds")
        if not isinstance(api_latencies, list) or not api_latencies:
            failures.append(f"command {command_id} lacks nonempty API latency evidence")
        else:
            try:
                numeric_latencies = [float(value) for value in api_latencies]
            except (TypeError, ValueError):
                numeric_latencies = []
                failures.append(f"command {command_id} API latency evidence is nonnumeric")
            if numeric_latencies:
                if any(not math.isfinite(value) or value < 0 or value > 0.25 for value in numeric_latencies):
                    failures.append(f"command {command_id} API latency exceeds 250 ms")
                try:
                    reported_max = float(row.get("max_api_latency_seconds"))
                except (TypeError, ValueError):
                    reported_max = -1.0
                if abs(reported_max - max(numeric_latencies)) > 1e-12:
                    failures.append(f"command {command_id} max API latency does not match its evidence")
        if not isinstance(row.get("first_baseline_identity"), dict) or not isinstance(row.get("baseline_identity"), dict):
            failures.append(f"command {command_id} baseline identity evidence is incomplete")
        if not isinstance(row.get("final_identity"), dict):
            failures.append(f"command {command_id} final identity is unresolved")
        if not isinstance(row.get("focus_timeline"), list) or not row.get("focus_timeline"):
            failures.append(f"command {command_id} focus timeline is empty")
        if not isinstance(row.get("activation_events"), list) or not isinstance(row.get("session_events"), list):
            failures.append(f"command {command_id} activation/session event evidence is malformed")
        elif row.get("session_events"):
            failures.append(f"command {command_id} contains session/sleep events")
        if not isinstance(row.get("target_windows"), list) or row.get("target_windows"):
            failures.append(f"command {command_id} contains target-window rows or malformed target-window evidence")
        if row.get("post_exit_grace_seconds_measured", 0) < 0.95:
            failures.append(f"command {command_id} measured grace is shorter than one second")
        if row.get("max_termination_latency_seconds", 99) > 3.5:
            failures.append(f"command {command_id} termination latency exceeds bound")
        if not isinstance(row.get("output_artifact_hashes"), list):
            failures.append(f"command {command_id} missing output artifact hash inventory")
        declared_outputs = row.get("output_artifact_hashes") or []
        if [output.get("path") for output in declared_outputs if isinstance(output, dict)] != command_spec["expected_outputs"]:
            failures.append(f"command {command_id} output artifact inventory differs from tracked fixed DAG")
        for output in declared_outputs:
            if not isinstance(output, dict) or set(output) != {"path", "sha256"}:
                failures.append(f"command {command_id} output artifact entry field set mismatch")
                continue
            output_path = Path(output.get("path", ""))
            if not output_path.is_absolute() or not _under_directory(output_path, attempt_dir):
                failures.append(f"command {command_id} output artifact path outside attempt dir")
            elif not regular_nofollow(output_path):
                failures.append(f"command {command_id} declared output artifact is missing, empty, non-regular, or symlinked: {output_path}")
            elif output.get("sha256") != sha256(output_path):
                failures.append(f"command {command_id} output artifact hash mismatch for {output_path}")
    validate_audit_pair(attempt_dir, failures)
    validate_svg_outputs(attempt_dir, failures)
    validate_inkscape_query(attempt_dir, failures)
    validate_parity_and_exports(attempt_dir, failures)
    toolchain_result = attempt_dir / "validation/toolchain-lock.validated.json"
    if not regular_nofollow(toolchain_result):
        failures.append("validated toolchain result is missing or unsafe")
    else:
        toolchain_payload = read_json(toolchain_result)
        if toolchain_payload.get("schema_version") != 1 or toolchain_payload.get("validation_status") != "passed" or toolchain_payload.get("validation_failures") != []:
            failures.append("validated toolchain result does not record an exact clean pass")
        target_results_path = attempt_dir / "validation/native-target-results.json"
        if toolchain_payload.get("target_results_path") != str(target_results_path):
            failures.append("validated toolchain result target-results binding mismatch")
        if toolchain_payload.get("attempt_id") != "CAL02-A1" or toolchain_payload.get("attempt_dir") != str(attempt_dir):
            failures.append("validated toolchain result attempt binding mismatch")
        if toolchain_payload.get("dag_hash") != expected_dag_hash or toolchain_payload.get("fixed_plan_sha256") != expected_plan_hash:
            failures.append("validated toolchain result plan/DAG binding mismatch")
        if not regular_nofollow(target_results_path):
            failures.append("validated toolchain target-results input is missing or unsafe")
        else:
            if toolchain_payload.get("target_results_sha256") != sha256(target_results_path):
                failures.append("validated toolchain result target-results SHA-256 mismatch")
            target_results_payload = read_json(target_results_path)
            if toolchain_payload.get("native_log_evidence") != target_results_payload.get("native_log_evidence"):
                failures.append("validated toolchain result native-log binding mismatch")
    frozen = verify_frozen_proof_gate()
    if frozen["status"] != "passed":
        failures.extend(f"frozen proof gate: {failure}" for failure in frozen["failures"])
    validate_ictool_outputs(attempt_dir, failures)
    return {"status": "passed" if not failures else "failed", "failures": failures, "report_path": str(report_path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, help="Future native launcher STAGE0_BACKGROUND_REPORT.json to validate")
    parser.add_argument("--output", type=Path, help="Exclusive attempt-local CP02 acceptance result")
    args = parser.parse_args()
    if not args.report or not args.output:
        payload = {
            "schema_version": 1,
            "generated_at": utc_now(),
            "status": "failed",
            "target_invocations_started": False,
            "reason": "verify_cp02_stage0.py is a pure validator; production execution belongs only to cal02_stage0_launcher",
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 98
    expected_output = args.report.parent / "cp02-acceptance.validated.json"
    if args.output.absolute() != expected_output.absolute():
        raise ValueError("CP02 validator output path does not match the fixed attempt artifact")
    result = validate_native_report(args.report)
    result.update(
        {
            "schema_version": 1,
            "validator": "verify_cp02_stage0.py",
            "input_report_sha256": sha256(args.report),
        }
    )
    write_json_exclusive(args.output, result)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
