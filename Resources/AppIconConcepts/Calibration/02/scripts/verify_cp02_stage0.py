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
import hashlib
import json
import math
import re
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from calculate_cp02_parity import (
    ALPHA_THRESHOLD,
    OUTPUT_SIZE,
    SUPERSAMPLE_SCALE,
    calculate_mask_metrics,
    downsample_threshold,
    read_png_alpha,
)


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
EXPECTED_SEMANTIC_BOUNDS = {
    "PATH_PAPER_OUTER": (167.228, 165.679, 674.772, 656.627),
    "PATH_COVER_COMPOUND": (118.586, 128.640, 785.414, 770.407),
}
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
    "PATH_PAPER_OUTER": {"fill": "#ebe6d1", "fill-rule": "nonzero", "order": "1", "subpaths": 1},
    "PATH_COVER_COMPOUND": {"fill": "#2e3847", "fill-rule": "evenodd", "order": "2", "subpaths": 2},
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
    "semantic_handle_id": "PATH_COVER_COMPOUND:spline0:point1:handle_right",
    "before": [812.0, 266.0, 0.0],
    "after": [830.0, 242.0, 0.0],
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def canonical_sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def flatten_canonical_state(state: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for obj in state.get("objects", []):
        object_id = obj.get("semantic_object_id")
        for key, value in obj.items():
            if key != "splines":
                flat[f"{object_id}:{key}"] = value
        for spline in obj.get("splines", []):
            spline_id = spline.get("semantic_spline_id")
            for key, value in spline.items():
                if key != "points":
                    flat[f"{spline_id}:{key}"] = value
            for point in spline.get("points", []):
                point_id = point.get("semantic_point_id")
                for key, value in point.items():
                    if key != "semantic_point_id":
                        flat[f"{point_id}:{key}"] = value
    return flat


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
    exact = (
        len(changes) == 1
        and changes[0]["field"] == expected["semantic_handle_id"]
        and changes[0]["before"] == expected["before"]
        and changes[0]["after"] == expected["after"]
    )
    return {"status": "passed" if exact else "failed", "changes": changes, "changed_field_count": len(changes)}


def probe_mesh_state(report: dict[str, Any]) -> dict[str, Any] | None:
    return (
        report.get("hierarchy", {})
        .get("sanctioned_nonvector_probe", {})
        .get("mesh_state")
    )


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
            subpaths.append(cubics)
    except ValueError as exc:
        failures.append(str(exc))
    if index != len(tokens):
        failures.append("path data was not completely consumed")
    if not subpaths:
        failures.append("path data has no closed cubic subpaths")
    return subpaths, failures


def verify_cubic_path_data(d: str, expected_subpaths: int | None = None) -> list[str]:
    subpaths, failures = parse_cubic_path_data(d)
    if expected_subpaths is not None and len(subpaths) != expected_subpaths:
        failures.append(f"subpath count mismatch: expected {expected_subpaths} observed {len(subpaths)}")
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
    if not path.exists():
        return {"path": str(path), "sha256": None, "failures": [f"missing SVG {path}"], "path_count": 0}
    tree = ET.parse(path)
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
            spec = EXPECTED_PATHS.get(path_id, {})
            failures.extend(f"{path_id}: {failure}" for failure in verify_cubic_path_data(d, spec.get("subpaths")))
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
        if paths:
            elem = paths[0]
            for field, expected in (("id", spec["path_id"]), ("fill", spec["fill"]), ("fill-rule", spec["fill-rule"]), ("data-cal02-order", spec["path_order"])):
                if elem.attrib.get(field) != expected:
                    failures.append(f"{path.name} path {field} mismatch: {elem.attrib.get(field)!r}")
    return {"path": str(path), "sha256": sha256(path), "failures": failures, "path_count": sum(1 for elem in root.iter("{http://www.w3.org/2000/svg}path")), "ids": ids, "path_bounds": path_bounds}


def require_file_hash(path: Path, failures: list[str], label: str) -> str:
    if not path.exists() or not path.is_file():
        failures.append(f"missing {label}: {path}")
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
    first_state = read_json(first).get("canonical_state")
    reopen_before_state = read_json(reopen_before).get("canonical_state")
    second_state = read_json(second).get("canonical_state")
    reopen_after_state = read_json(reopen_after).get("canonical_state")
    unrelated_state = read_json(unrelated).get("canonical_state")
    for label, state in (
        ("first", first_state),
        ("reopen-before", reopen_before_state),
        ("second", second_state),
        ("reopen-after", reopen_after_state),
        ("unrelated", unrelated_state),
    ):
        if not isinstance(state, dict) or state.get("schema") != "cal02-canonical-icon-vector-state-v1":
            failures.append(f"{label} audit canonical state schema mismatch")
            return
    if first_state != reopen_before_state:
        failures.append("reopened native-state equality failed before edit")
    if second_state != reopen_after_state:
        failures.append("reopened native-state equality failed after edit")
    recomputed_delta = canonical_state_delta(reopen_before_state, second_state)
    embedded_delta = read_json(second).get("one_handle_delta_from_previous")
    if recomputed_delta["status"] != "passed":
        failures.append(f"exact one-handle-only canonical delta failed: {recomputed_delta}")
    if not isinstance(embedded_delta, dict) or embedded_delta.get("changes") != recomputed_delta["changes"]:
        failures.append("embedded one-handle delta does not match validator recomputation")
    if second_state != unrelated_state:
        failures.append("unrelated-3D edit changed ICON_VECTOR canonical audit state")
    before_probe = probe_mesh_state(read_json(second))
    after_probe = probe_mesh_state(read_json(unrelated))
    if not before_probe or not after_probe:
        failures.append("unrelated-3D probe mesh state missing from audit reports")
    elif before_probe == after_probe:
        failures.append("unrelated-3D edit did not change the sanctioned probe mesh state")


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
    if not query_stdout.exists():
        failures.append(f"missing Inkscape query stdout: {query_stdout}")
        return
    rows = {}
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
            rows[parts[0]] = tuple(round(value, 3) for value in values)
        except ValueError:
            failures.append(f"non-finite Inkscape query value: {line!r}")
    if set(rows) != set(EXPECTED_QUERY_BOUNDS):
        failures.append(f"Inkscape query ID set mismatch: {sorted(rows)!r}")
    for key, expected in EXPECTED_QUERY_BOUNDS.items():
        if key in rows:
            # Fixed bounds are allowed a tiny renderer query epsilon only.
            if any(abs(rows[key][i] - expected[i]) > 0.75 for i in range(4)):
                failures.append(f"Inkscape query bounds mismatch for {key}: {rows[key]!r} != {expected!r}")


def validate_parity_and_exports(attempt_dir: Path, failures: list[str]) -> None:
    for size in (1024, 128, 32, 16, 4096):
        require_file_hash(attempt_dir / f"inkscape-exports/cp02-review-{size}.png", failures, f"Inkscape export {size}")
    blender_mask = attempt_dir / "mask/blender-mask-4096.png"
    inkscape_mask = attempt_dir / "inkscape-exports/cp02-review-4096.png"
    require_file_hash(blender_mask, failures, "Blender supersampled mask")
    parity = attempt_dir / "parity/cp02-alpha-mask-parity.json"
    if not parity.exists():
        failures.append(f"missing supersampled alpha-mask parity report: {parity}")
        return
    report = read_json(parity)
    if report.get("status") != "passed":
        failures.append(f"parity producer status was not passed: {report.get('status')!r}")
    if report.get("supersample_scale") != SUPERSAMPLE_SCALE or report.get("alpha_threshold") != ALPHA_THRESHOLD:
        failures.append("parity report does not use declared 4x/alpha-128 method")
    if report.get("output_size") != OUTPUT_SIZE:
        failures.append(f"parity output size mismatch: {report.get('output_size')!r}")
    if report.get("blender_mask") != str(blender_mask) or report.get("inkscape_mask") != str(inkscape_mask):
        failures.append("parity report source mask paths mismatch")
    if blender_mask.exists() and inkscape_mask.exists():
        if report.get("blender_mask_sha256") != sha256(blender_mask):
            failures.append("parity report Blender mask hash mismatch")
        if report.get("inkscape_mask_sha256") != sha256(inkscape_mask):
            failures.append("parity report Inkscape mask hash mismatch")
        try:
            bw, bh, ba = read_png_alpha(blender_mask)
            iw, ih, ia = read_png_alpha(inkscape_mask)
            blender = downsample_threshold(bw, bh, ba)
            inkscape = downsample_threshold(iw, ih, ia)
            metrics = calculate_mask_metrics(blender, inkscape)
            for key in ("intersection_pixels", "union_pixels", "boundary_symmetric_difference_pixels", "output_pixel_boundary_discrepancy"):
                if report.get(key) != metrics[key]:
                    failures.append(f"parity report {key} mismatch: {report.get(key)!r} != {metrics[key]!r}")
            if abs(float(report.get("iou", -1.0)) - float(metrics["iou"])) > 1e-12:
                failures.append(f"parity report IoU mismatch: {report.get('iou')!r} != {metrics['iou']!r}")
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
        require_file_hash(attempt_dir / f"ictool-renders/ArchivalPacket-{rendition}.png", failures, f"ictool {rendition} rendition")


def validate_native_report(report_path: Path) -> dict[str, Any]:
    failures: list[str] = []
    report = read_json(report_path)
    manifest = read_json(NATIVE_CONTENT_MANIFEST)
    attempt_dir = Path(report.get("attempt_dir") or report_path.parent)
    if not attempt_dir.is_absolute():
        failures.append("Stage 0 report attempt_dir must be absolute")
    if not str(report_path.resolve()).startswith(str(attempt_dir.resolve()) + "/"):
        failures.append("Stage 0 report path is not under attempt_dir")
    if report.get("schema_version") != 1:
        failures.append("Stage 0 report schema mismatch")
    if report.get("attempt_id") != "CAL02-A1":
        failures.append("Stage 0 report attempt id mismatch")
    row_set = report.get("row_set")
    if row_set == "toolchain-validation-input-v1":
        expected_ids = TOOLCHAIN_VALIDATION_INPUT_IDS
    elif row_set == "cp02-acceptance-input-v1":
        expected_ids = CP02_ACCEPTANCE_INPUT_IDS
        if report.get("status") != "pending_full_acceptance":
            failures.append("CP02 acceptance input must be pending_full_acceptance")
    elif row_set == "final-manifest-validation-v1" or report.get("status") == "passed":
        expected_ids = FINAL_MANIFEST_COMMAND_IDS
    else:
        failures.append(f"unknown Stage 0 row set: {row_set!r}")
        expected_ids = FINAL_MANIFEST_COMMAND_IDS
    if report.get("expected_command_ids") and report.get("expected_command_ids") != expected_ids:
        failures.append("Stage 0 explicit expected_command_ids mismatch")
    commands = report.get("reports", [])
    observed_ids = [row.get("command_id") for row in commands]
    if observed_ids != expected_ids:
        failures.append(f"Stage 0 command order mismatch: {observed_ids}")
    if report.get("dag_hash") != manifest.get("frozen_dag_sha256"):
        failures.append("Stage 0 report DAG hash differs from reviewed native manifest")
    seen_reports: set[str] = set()
    for index, row in enumerate(commands):
        command_id = row.get("command_id")
        if row.get("command_index") != index:
            failures.append(f"{command_id} command index mismatch")
        if row.get("target") != EXPECTED_TARGET_BY_ID.get(command_id):
            failures.append(f"{command_id} target mapping mismatch")
        if row.get("dag_hash") != report.get("dag_hash"):
            failures.append(f"{command_id} DAG hash mismatch")
        if row.get("production_launcher_source_sha256") != manifest.get("production_launcher_source_sha256"):
            failures.append(f"{command_id} source hash mismatch")
        if row.get("production_launcher_binary_sha256") != manifest.get("production_launcher_binary_sha256"):
            failures.append(f"{command_id} production binary hash mismatch")
        if row.get("static_audit_sha256") != manifest.get("static_audit_sha256"):
            failures.append(f"{command_id} static audit hash mismatch")
        if row.get("frozen_proof_manifest_sha256") != manifest.get("frozen_proof_manifest_sha256"):
            failures.append(f"{command_id} frozen proof hash mismatch")
        if row.get("argv_sha256") != canonical_sha(row.get("argv", [])):
            failures.append(f"{command_id} argv hash mismatch")
        report_file = Path(row.get("report_path", ""))
        if not report_file.is_absolute() or not str(report_file.resolve()).startswith(str(attempt_dir.resolve()) + "/"):
            failures.append(f"{command_id} report path outside attempt dir")
        if str(report_file) in seen_reports:
            failures.append(f"{command_id} duplicate report path")
        seen_reports.add(str(report_file))
        if report_file.is_absolute() and str(report_file.resolve()).startswith(str(attempt_dir.resolve()) + "/"):
            if not report_file.exists():
                failures.append(f"{command_id} report file is missing: {report_file}")
            elif row.get("report_sha256") != sha256(report_file):
                failures.append(f"{command_id} report_sha256 mismatch")
        for stream in ("stdout", "stderr"):
            stream_path = Path(row.get(f"{stream}_path", ""))
            if not stream_path.is_absolute() or not str(stream_path.resolve()).startswith(str(attempt_dir.resolve()) + "/"):
                failures.append(f"{command_id} {stream} path outside attempt dir")
            elif not stream_path.exists():
                failures.append(f"{command_id} {stream} file is missing")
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
        if not isinstance(row.get("child_live"), dict) or not row["child_live"].get("pid") or not row["child_live"].get("pgid"):
            failures.append(f"command {command_id} lacks concrete CHILD_LIVE pid/pgid")
        if row.get("sample_count", 0) <= 0:
            failures.append(f"command {command_id} has empty sampling evidence")
        if row.get("post_exit_grace_seconds_measured", 0) < 0.95:
            failures.append(f"command {command_id} measured grace is shorter than one second")
        if row.get("max_termination_latency_seconds", 99) > 3.5:
            failures.append(f"command {command_id} termination latency exceeds bound")
        if not isinstance(row.get("output_artifact_hashes"), list):
            failures.append(f"command {command_id} missing output artifact hash inventory")
        for output in row.get("output_artifact_hashes") or []:
            output_path = Path(output.get("path", ""))
            if not output_path.is_absolute() or not str(output_path.resolve()).startswith(str(attempt_dir.resolve()) + "/"):
                failures.append(f"command {command_id} output artifact path outside attempt dir")
            elif not output_path.exists():
                failures.append(f"command {command_id} declared output artifact is missing: {output_path}")
            elif output.get("sha256") != sha256(output_path):
                failures.append(f"command {command_id} output artifact hash mismatch for {output_path}")
    validate_audit_pair(attempt_dir, failures)
    validate_svg_outputs(attempt_dir, failures)
    validate_inkscape_query(attempt_dir, failures)
    validate_parity_and_exports(attempt_dir, failures)
    frozen = verify_frozen_proof_gate()
    if frozen["status"] != "passed":
        failures.extend(f"frozen proof gate: {failure}" for failure in frozen["failures"])
    validate_ictool_outputs(attempt_dir, failures)
    return {"status": "passed" if not failures else "failed", "failures": failures, "report_path": str(report_path)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, help="Future native launcher STAGE0_BACKGROUND_REPORT.json to validate")
    args = parser.parse_args()
    if not args.report:
        payload = {
            "schema_version": 1,
            "generated_at": utc_now(),
            "status": "failed",
            "target_invocations_started": False,
            "reason": "verify_cp02_stage0.py is a pure validator; production execution belongs only to cal02_stage0_launcher",
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
        return 98
    result = validate_native_report(args.report)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
