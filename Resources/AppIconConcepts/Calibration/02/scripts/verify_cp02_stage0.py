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
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
FROZEN_PROOF = ROOT / "Resources/AppIconConcepts/ArchivalPacket.icon"
FROZEN_PROOF_MANIFEST = CAL / "review/frozen-proof-manifest.json"
NATIVE_CONTENT_MANIFEST = CAL / "review/native-stage0-content-manifest.json"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
PRODUCTION_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher"
TEST_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest"
SUPERSAMPLE_SCALE = 4
ALPHA_THRESHOLD = 128
EXPECTED_NATIVE_ENTRYPOINT = "Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift"
EXPECTED_COMMAND_IDS = [
    "toolchain_blender_version",
    "toolchain_inkscape_version",
    "toolchain_ictool_version",
    "toolchain_ictool_help",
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
    "inkscape_query_all",
    "ictool_render_Default",
    "ictool_render_Dark",
    "ictool_render_ClearLight",
    "ictool_render_ClearDark",
    "ictool_render_TintedLight",
    "ictool_render_TintedDark",
]
ALLOWED_TAGS = {"{http://www.w3.org/2000/svg}svg", "{http://www.w3.org/2000/svg}g", "{http://www.w3.org/2000/svg}path"}
ALLOWED_ATTRS = {
    "{http://www.w3.org/2000/svg}svg": {"width", "height", "viewBox"},
    "{http://www.w3.org/2000/svg}g": {"id", "data-cal02-group", "data-cal02-order"},
    "{http://www.w3.org/2000/svg}path": {"id", "data-cal02-order", "d", "fill", "fill-rule"},
}
FORBIDDEN_LOCAL_NAMES = {"image", "text", "mask", "filter", "clipPath", "foreignObject", "script", "style", "title"}
EXPECTED_IDS = {"LAYER_PAPER", "PATH_PAPER_OUTER", "LAYER_COVER", "PATH_COVER_COMPOUND"}
EXPECTED_PATHS = {
    "PATH_PAPER_OUTER": {"fill": "#ebe6d1", "fill-rule": "nonzero", "order": "1"},
    "PATH_COVER_COMPOUND": {"fill": "#2e3847", "fill-rule": "evenodd", "order": "2"},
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


def git_blob_for(path: Path) -> str:
    rel = str(path.relative_to(ROOT))
    proc = subprocess.run(["/usr/bin/git", "-C", str(ROOT), "ls-tree", "HEAD", rel], text=True, capture_output=True)
    if proc.returncode != 0 or not proc.stdout.strip():
        return ""
    parts = proc.stdout.split()
    return parts[2] if len(parts) >= 3 else ""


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
    return {"path": str(path), "sha256": sha256(path), "failures": failures, "path_count": sum(1 for elem in root.iter("{http://www.w3.org/2000/svg}path")), "ids": ids}


def validate_native_report(report_path: Path) -> dict[str, Any]:
    failures: list[str] = []
    report = read_json(report_path)
    manifest = read_json(NATIVE_CONTENT_MANIFEST)
    if report.get("schema_version") != 1:
        failures.append("Stage 0 report schema mismatch")
    if report.get("attempt_id") != "CAL02-A1":
        failures.append("Stage 0 report attempt id mismatch")
    commands = report.get("reports", [])
    observed_ids = [row.get("command_id") for row in commands]
    if observed_ids != EXPECTED_COMMAND_IDS:
        failures.append(f"Stage 0 command order mismatch: {observed_ids}")
    if report.get("dag_hash") != manifest.get("frozen_dag_sha256"):
        failures.append("Stage 0 report DAG hash differs from reviewed native manifest")
    for row in commands:
        if row.get("outcome") != "passed":
            failures.append(f"command {row.get('command_id')} did not pass")
        if row.get("final_group_absent") is not True:
            failures.append(f"command {row.get('command_id')} lacks final process-group absence proof")
        if row.get("sample_count", 0) <= 0:
            failures.append(f"command {row.get('command_id')} has empty sampling evidence")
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
