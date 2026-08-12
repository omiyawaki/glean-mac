#!/usr/bin/env python3
"""Verify CP02 Stage 0 outputs after background generation."""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stage0_authorization import (
    TOOLCHAIN_RESULTS_ENV,
    create_command_capability_fd,
    git_head,
    process_start_identity,
)


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
BUILD = ROOT / ".build/app-icon-calibration/02/control-path"
SVG_DIR = CAL / "control-path/svg"
AUDIT_DIR = CAL / "control-path/audits"
EXPORT_DIR = BUILD / "inkscape-exports"
ICON_RENDER_DIR = BUILD / "ictool-renders"
DETERMINISM_DIR = BUILD / "determinism"
UNRELATED_EDIT_DIR = BUILD / "unrelated-3d-edit/svg"
SENTINEL_LOG = Path(os.environ.get("CAL02_SENTINEL_LOG", ROOT / ".build/app-icon-calibration/02/logs/focus-sentinel.jsonl"))
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
SUPERVISOR_BIN = ROOT / ".build/app-icon-calibration/02/bin/focus_supervisor"
ATTEMPT_ID = "CAL02-A1"
ATTEMPT_ROOT = ROOT / ".build/app-icon-calibration/02/attempts"
BLENDER_EXE = Path("/Applications/Blender.app/Contents/MacOS/Blender")
INKSCAPE_EXE = Path("/Applications/Inkscape.app/Contents/MacOS/inkscape")
ICTOOL_EXE = Path("/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool")
FROZEN_PROOF = ROOT / "Resources/AppIconConcepts/ArchivalPacket.icon"
FROZEN_PROOF_MANIFEST = CAL / "review/frozen-proof-manifest.json"
EXCLUDED_PREFLIGHT_ARTIFACTS = [
    CAL / "control-path/cp02-control.blend",
    CAL / "control-path/svg",
    ROOT / ".build/app-icon-calibration/02/control-path",
]
SUPERSAMPLE_SCALE = 4
ALPHA_THRESHOLD = 128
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
EXPECTED_SVGS = ["cp02-review.svg", "Paper.svg", "Cover.svg"]
EXPECTED_GROUP_SVGS = {
    "Paper.svg": {
        "ids": ["LAYER_PAPER", "PATH_PAPER_OUTER"],
        "path_ids": ["PATH_PAPER_OUTER"],
        "group_id": "LAYER_PAPER",
        "group_value": "Paper",
        "path_id": "PATH_PAPER_OUTER",
        "fill": "#ebe6d1",
        "fill-rule": "nonzero",
        "group_order": "1",
        "path_order": "1",
        "path_count": 1,
    },
    "Cover.svg": {
        "ids": ["LAYER_COVER", "PATH_COVER_COMPOUND"],
        "path_ids": ["PATH_COVER_COMPOUND"],
        "group_id": "LAYER_COVER",
        "group_value": "Cover",
        "path_id": "PATH_COVER_COMPOUND",
        "fill": "#2e3847",
        "fill-rule": "evenodd",
        "group_order": "2",
        "path_order": "2",
        "path_count": 1,
    },
}
EXPECTED_QUERY_BOUNDS = {
    "LAYER_PAPER": (167.227929, 165.678737, 692.900338, 656.626854),
    "PATH_PAPER_OUTER": (167.227929, 165.678737, 692.900338, 656.626854),
    "LAYER_COVER": (118.586494, 128.63981, 794.114725, 770.406867),
    "PATH_COVER_COMPOUND": (118.586494, 128.63981, 794.114725, 770.406867),
}
BOUND_TOLERANCE = 0.02
EXPECTED_SENTINEL_TARGETS = {
    "Blender": {
        "bundle_id": "org.blenderfoundation.blender",
        "process_name": "Blender",
        "command_fragment": "/Applications/Blender.app/Contents/MacOS/Blender",
    },
    "Inkscape": {
        "bundle_id": "org.inkscape.Inkscape",
        "process_name": "Inkscape",
        "command_fragment": "/Applications/Inkscape.app/Contents/MacOS/inkscape",
    },
    "Icon Composer": {
        "bundle_id": "com.apple.IconComposer",
        "process_name": "Icon Composer",
        "command_fragment": "/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool",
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


def run(argv: list[str], timeout: int = 180) -> dict:
    env = os.environ.copy()
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=timeout, env=env)
    return {"argv": argv, "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}


def create_o_excl_file(path: Path, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, mode)
    os.close(fd)


def create_fresh_attempt_paths() -> dict[str, Path]:
    stamp = utc_now().replace(":", "").replace("-", "")
    attempt_dir = ATTEMPT_ROOT / f"{ATTEMPT_ID}-{stamp}-{os.getpid()}"
    attempt_dir.mkdir(parents=True, exist_ok=False)
    sentinel_log = attempt_dir / "logs/focus-sentinel.jsonl"
    create_o_excl_file(sentinel_log)
    paths = {
        "attempt_dir": attempt_dir,
        "sentinel_log": sentinel_log,
        "blend_first": attempt_dir / "blender/cp02-control.blend",
        "blend_second": attempt_dir / "blender/cp02-control-edited.blend",
        "blend_unrelated": attempt_dir / "unrelated-3d-edit/cp02-control-unrelated.blend",
        "audit_dir": attempt_dir / "audits",
        "svg_dir": attempt_dir / "svg",
        "determinism_dir": attempt_dir / "determinism",
        "unrelated_svg_dir": attempt_dir / "unrelated-3d-edit/svg",
        "export_dir": attempt_dir / "inkscape-exports",
        "icon_render_dir": attempt_dir / "ictool-renders",
        "mask_dir": attempt_dir / "mask",
        "toolchain_results": attempt_dir / "toolchain/target-results.json",
        "report": CAL / "control-path/STAGE0_BACKGROUND_REPORT.json",
    }
    for key, value in paths.items():
        if key not in {"sentinel_log", "report"}:
            value.mkdir(parents=True, exist_ok=True) if value.suffix == "" else value.parent.mkdir(parents=True, exist_ok=True)
    return paths


def set_attempt_globals(paths: dict[str, Path]) -> None:
    global BUILD, SVG_DIR, AUDIT_DIR, EXPORT_DIR, ICON_RENDER_DIR, DETERMINISM_DIR, UNRELATED_EDIT_DIR, SENTINEL_LOG
    BUILD = paths["attempt_dir"]
    SVG_DIR = paths["svg_dir"]
    AUDIT_DIR = paths["audit_dir"]
    EXPORT_DIR = paths["export_dir"]
    ICON_RENDER_DIR = paths["icon_render_dir"]
    DETERMINISM_DIR = paths["determinism_dir"]
    UNRELATED_EDIT_DIR = paths["unrelated_svg_dir"]
    SENTINEL_LOG = paths["sentinel_log"]


def blender_cmd(script: str, args: list[str]) -> list[str]:
    return [
        "/usr/bin/nice",
        "-n",
        "10",
        str(BLENDER_EXE),
        "--background",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "--threads",
        "2",
        "--python",
        str(CAL / f"scripts/{script}"),
        "--",
        *args,
    ]


def stage0_command_dag(paths: dict[str, Path]) -> list[dict[str, Any]]:
    icon = ROOT / "Resources/AppIconConcepts/ArchivalPacket.icon"
    review_svg = paths["svg_dir"] / "cp02-review.svg"
    supersample = 1024 * SUPERSAMPLE_SCALE
    rows: list[dict[str, Any]] = [
        {"id": "toolchain_blender_version", "target": "Blender", "argv": [str(BLENDER_EXE), "--version"], "timeout": 180},
        {"id": "toolchain_inkscape_version", "target": "Inkscape", "argv": [str(INKSCAPE_EXE), "--version"], "timeout": 120},
        {"id": "toolchain_ictool_version", "target": "Icon Composer", "argv": [str(ICTOOL_EXE), "--version"], "timeout": 120},
        {"id": "toolchain_ictool_help", "target": "Icon Composer", "argv": [str(ICTOOL_EXE), "--help"], "timeout": 120},
        {"id": "toolchain_verify_driver", "target": "verify_toolchain", "argv": ["/usr/bin/python3", str(CAL / "scripts/verify_toolchain.py"), "--target-results", str(paths["toolchain_results"])], "timeout": 1800},
        {"id": "create_cp02_blend", "target": "Blender", "argv": blender_cmd("create_cp02_blend.py", ["--output", str(paths["blend_first"])]), "timeout": 600},
        {"id": "audit_cp02_first", "target": "Blender", "argv": blender_cmd("audit_cp02_blend.py", ["--input", str(paths["blend_first"]), "--output", str(paths["audit_dir"] / "cp02-audit-first.json")]), "timeout": 300},
        {"id": "audit_cp02_reopen_before_edit", "target": "Blender", "argv": blender_cmd("audit_cp02_blend.py", ["--input", str(paths["blend_first"]), "--output", str(paths["audit_dir"] / "cp02-audit-reopen-before-edit.json")]), "timeout": 300},
        {"id": "edit_cp02_one_handle", "target": "Blender", "argv": blender_cmd("edit_cp02_blend.py", ["--input", str(paths["blend_first"]), "--output", str(paths["blend_second"])]), "timeout": 300},
        {"id": "audit_cp02_second", "target": "Blender", "argv": blender_cmd("audit_cp02_blend.py", ["--input", str(paths["blend_second"]), "--output", str(paths["audit_dir"] / "cp02-audit-second.json")]), "timeout": 300},
        {"id": "audit_cp02_reopen_after_edit", "target": "Blender", "argv": blender_cmd("audit_cp02_blend.py", ["--input", str(paths["blend_second"]), "--output", str(paths["audit_dir"] / "cp02-audit-reopen-after-edit.json")]), "timeout": 300},
        {"id": "edit_cp02_unrelated_3d", "target": "Blender", "argv": blender_cmd("edit_unrelated_probe.py", ["--input", str(paths["blend_second"]), "--output", str(paths["blend_unrelated"])]), "timeout": 300},
        {"id": "audit_cp02_after_unrelated_3d", "target": "Blender", "argv": blender_cmd("audit_cp02_blend.py", ["--input", str(paths["blend_unrelated"]), "--output", str(paths["attempt_dir"] / "unrelated-3d-edit/audit-after-unrelated-3d.json")]), "timeout": 300},
        {"id": "serialize_cp02_primary", "target": "Blender", "argv": blender_cmd("serialize_cp02_svg.py", ["--input", str(paths["blend_second"]), "--output-dir", str(paths["svg_dir"])]), "timeout": 300},
        {"id": "serialize_cp02_det_pass_1", "target": "Blender", "argv": blender_cmd("serialize_cp02_svg.py", ["--input", str(paths["blend_second"]), "--output-dir", str(paths["determinism_dir"] / "svg-pass-1")]), "timeout": 300},
        {"id": "serialize_cp02_det_pass_2", "target": "Blender", "argv": blender_cmd("serialize_cp02_svg.py", ["--input", str(paths["blend_second"]), "--output-dir", str(paths["determinism_dir"] / "svg-pass-2")]), "timeout": 300},
        {"id": "serialize_cp02_reopen_det_pass_1", "target": "Blender", "argv": blender_cmd("serialize_cp02_svg.py", ["--input", str(paths["blend_second"]), "--output-dir", str(paths["determinism_dir"] / "reopened-svg-pass-1")]), "timeout": 300},
        {"id": "serialize_cp02_reopen_det_pass_2", "target": "Blender", "argv": blender_cmd("serialize_cp02_svg.py", ["--input", str(paths["blend_second"]), "--output-dir", str(paths["determinism_dir"] / "reopened-svg-pass-2")]), "timeout": 300},
        {"id": "serialize_cp02_unrelated_3d", "target": "Blender", "argv": blender_cmd("serialize_cp02_svg.py", ["--input", str(paths["blend_unrelated"]), "--output-dir", str(paths["unrelated_svg_dir"])]), "timeout": 300},
        {"id": "render_cp02_blender_mask", "target": "Blender", "argv": blender_cmd("render_cp02_blend_mask.py", ["--input", str(paths["blend_second"]), "--output", str(paths["mask_dir"] / f"blender-mask-{supersample}.png"), "--resolution", str(supersample)]), "timeout": 900},
    ]
    for size in [1024, 128, 32, 16, supersample]:
        rows.append({
            "id": f"inkscape_export_{size}",
            "target": "Inkscape",
            "argv": [str(INKSCAPE_EXE), str(review_svg), f"--export-width={size}", f"--export-height={size}", "--export-type=png", f"--export-filename={paths['export_dir'] / f'cp02-review-{size}.png'}"],
            "timeout": 360 if size == supersample else 240,
        })
    rows.append({"id": "inkscape_query_all", "target": "Inkscape", "argv": [str(INKSCAPE_EXE), "--query-all", str(review_svg)], "timeout": 120})
    for rendition in ["Default", "Dark", "ClearLight", "ClearDark", "TintedLight", "TintedDark"]:
        rows.append({
            "id": f"ictool_render_{rendition}",
            "target": "Icon Composer",
            "argv": [
                str(ICTOOL_EXE),
                str(icon),
                "--export-image",
                "--output-file",
                str(paths["icon_render_dir"] / f"ArchivalPacket-{rendition}.png"),
                "--platform",
                "macOS",
                "--rendition",
                rendition,
                "--width",
                "1024",
                "--height",
                "1024",
                "--scale",
                "1",
                "--design-generation",
                "27",
            ],
            "timeout": 240,
        })
    for index, row in enumerate(rows):
        row["index"] = index
        if row["target"] in EXPECTED_SENTINEL_TARGETS:
            row["supervised_argv"] = list(row["argv"])
            row["supervised_argv_sha256"] = hashlib.sha256(
                json.dumps(row["supervised_argv"], sort_keys=True, separators=(",", ":")).encode("utf-8")
            ).hexdigest()
    return rows


def run_stage0_command(row: dict[str, Any], paths: dict[str, Path], static_gate: dict[str, Any], command_dag: list[dict[str, Any]]) -> dict:
    argv = [str(item) for item in row["argv"]]
    started = utc_now()
    if row["target"] in EXPECTED_SENTINEL_TARGETS:
        auth_fd, auth_evidence = create_command_capability_fd(
            static_audit_sha256=static_gate["static_audit_sha256"],
            attempt_id=ATTEMPT_ID,
            attempt_dir=paths["attempt_dir"],
            sentinel_log=paths["sentinel_log"],
            command_dag=command_dag,
            row=row,
        )
        target = EXPECTED_SENTINEL_TARGETS[row["target"]]
        supervisor_argv = [
            str(SUPERVISOR_BIN),
            "--auth-fd",
            str(auth_fd),
            "--log",
            str(paths["sentinel_log"]),
            "--target",
            f"{row['target']}:{target['bundle_id']}:{target['process_name']}",
            "--timeout-seconds",
            str(int(row.get("timeout", 180))),
            "--",
            *[str(item) for item in row["supervised_argv"]],
        ]
        try:
            proc = subprocess.run(
                supervisor_argv,
                text=True,
                capture_output=True,
                timeout=int(row.get("timeout", 180)) + 30,
                pass_fds=(auth_fd,),
                env=scrubbed_stage0_environment(),
            )
        finally:
            try:
                os.close(auth_fd)
            except OSError:
                pass
        return {
            "id": row["id"],
            "target": row["target"],
            "argv": argv,
            "supervisor_argv": supervisor_argv[:2] + ["<fd>", *supervisor_argv[3:]],
            "supervised_argv": row["supervised_argv"],
            "authorization_evidence": auth_evidence,
            "started_at": started,
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
        }
    env = scrubbed_stage0_environment()
    if row["id"] == "toolchain_verify_driver":
        env[TOOLCHAIN_RESULTS_ENV] = str(paths["toolchain_results"])
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=int(row.get("timeout", 180)), env=env)
    return {"id": row["id"], "target": row["target"], "argv": argv, "started_at": started, "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}


def scrubbed_stage0_environment() -> dict[str, str]:
    allowed = {"HOME", "LANG", "LC_ALL", "LOGNAME", "PATH", "SHELL", "SSH_AUTH_SOCK", "TMPDIR", "USER", "__CF_USER_TEXT_ENCODING"}
    env = {key: value for key, value in os.environ.items() if key in allowed or (key.startswith("LC_") and key != "LC_ALL")}
    env["PATH"] = env.get("PATH", "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin")
    return env


def write_toolchain_target_results(paths: dict[str, Path], static_gate: dict[str, Any], command_dag: list[dict[str, Any]], command_results: list[dict[str, Any]]) -> None:
    target_ids = {"toolchain_blender_version", "toolchain_inkscape_version", "toolchain_ictool_version", "toolchain_ictool_help"}
    rows = [row for row in command_results if row.get("id") in target_ids]
    payload = {
        "schema_version": 1,
        "producer": "verify_cp02_stage0.py",
        "generated_at": utc_now(),
        "git_head": git_head(),
        "stage0_driver_pid": os.getpid(),
        "stage0_driver_start_identity": process_start_identity(os.getpid()),
        "stage0_driver_path": str(Path(__file__).resolve()),
        "stage0_driver_sha256": sha256(Path(__file__).resolve()),
        "static_audit_sha256": static_gate["static_audit_sha256"],
        "command_dag_sha256": hashlib.sha256(json.dumps(command_dag, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest(),
        "target_invocations_started": bool(rows),
        "results": rows,
    }
    path = paths["toolchain_results"]
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")


def reject_excluded_preflight_outputs(paths: dict[str, Path]) -> list[str]:
    failures: list[str] = []
    attempt_root = paths["attempt_dir"].resolve()
    for excluded in EXCLUDED_PREFLIGHT_ARTIFACTS:
        try:
            if attempt_root == excluded.resolve() or excluded.resolve() in attempt_root.parents:
                failures.append(f"attempt directory reuses excluded preflight artifact root: {excluded}")
        except FileNotFoundError:
            continue
    return failures


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def frozen_proof_inventory(root: Path = ROOT) -> dict[str, Any]:
    if not FROZEN_PROOF.exists() or not FROZEN_PROOF.is_dir():
        return {"status": "failed", "failures": [f"frozen proof package missing or not a directory: {FROZEN_PROOF}"], "files": []}
    files = []
    failures = []
    for path in sorted(FROZEN_PROOF.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(root))
        blob_proc = subprocess.run(["/usr/bin/git", "-C", str(root), "ls-tree", "HEAD", rel], text=True, capture_output=True)
        blob = ""
        if blob_proc.returncode == 0 and blob_proc.stdout.strip():
            parts = blob_proc.stdout.split()
            blob = parts[2] if len(parts) >= 3 else ""
        if not blob:
            failures.append(f"frozen proof file is not bound to HEAD git blob: {rel}")
        files.append({"path": rel, "sha256": sha256(path), "git_blob": blob})
    inventory_sha = hashlib.sha256(json.dumps([(item["path"], item["sha256"], item["git_blob"]) for item in files], sort_keys=True).encode()).hexdigest()
    return {"status": "passed" if not failures else "failed", "failures": failures, "files": files, "inventory_sha256": inventory_sha}


def verify_frozen_proof_gate() -> dict[str, Any]:
    failures = []
    if not FROZEN_PROOF_MANIFEST.exists():
        return {"status": "failed", "failures": [f"frozen proof manifest missing: {FROZEN_PROOF_MANIFEST}"]}
    manifest = read_json(FROZEN_PROOF_MANIFEST)
    inventory = frozen_proof_inventory()
    failures.extend(inventory.get("failures", []))
    if manifest.get("artifact") != "Resources/AppIconConcepts/ArchivalPacket.icon":
        failures.append("frozen proof manifest artifact mismatch")
    if manifest.get("inventory_sha256") != inventory.get("inventory_sha256"):
        failures.append("frozen proof inventory SHA-256 mismatch")
    expected_files = manifest.get("files", [])
    if expected_files != inventory.get("files"):
        failures.append("frozen proof file inventory differs from committed manifest")
    return {
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "manifest": str(FROZEN_PROOF_MANIFEST),
        "manifest_sha256": sha256(FROZEN_PROOF_MANIFEST),
        "inventory": inventory,
    }


def operative_script_hashes() -> dict[str, str]:
    scripts = CAL / "scripts"
    return {
        str(path.relative_to(ROOT)): sha256(path)
        for path in sorted(scripts.iterdir())
        if path.is_file()
    }


def validate_static_audit_gate() -> dict:
    failures = []
    if not STATIC_AUDIT.exists():
        return {"status": "failed", "failures": [f"missing static audit gate {STATIC_AUDIT}"]}
    audit = read_json(STATIC_AUDIT)
    if audit.get("status") != "passed":
        failures.append(f"static audit status is not passed: {audit.get('status')!r}")
    observed_hashes = operative_script_hashes()
    expected_hashes = audit.get("operative_script_sha256", {})
    if observed_hashes != expected_hashes:
        failures.append("operative script SHA-256s do not match static PASS artifact")
    compiled = audit.get("compiled_supervisor", {})
    if compiled.get("path") != str(SUPERVISOR_BIN):
        failures.append(f"compiled supervisor path mismatch in static audit: {compiled.get('path')!r}")
    current_supervisor_hash = sha256(SUPERVISOR_BIN) if SUPERVISOR_BIN.exists() else None
    if current_supervisor_hash is None:
        failures.append(f"compiled supervisor missing at {SUPERVISOR_BIN}")
    elif compiled.get("sha256") != current_supervisor_hash:
        failures.append("compiled supervisor SHA-256 does not match static PASS artifact")
    self_test = compiled.get("self_test", {})
    if self_test.get("status") != "passed":
        failures.append(f"compiled supervisor self-test status is not passed: {self_test.get('status')!r}")
    if self_test.get("binary_sha256") != current_supervisor_hash:
        failures.append("compiled supervisor self-test binary hash does not match current binary")
    return {
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "static_audit": str(STATIC_AUDIT),
        "static_audit_sha256": sha256(STATIC_AUDIT),
        "operative_script_sha256": observed_hashes,
        "compiled_supervisor_sha256": current_supervisor_hash,
    }


def validate_svg(path: Path) -> dict:
    failures = []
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
            if attr.startswith("on"):
                failures.append(f"event handler attribute forbidden: {attr}")
        if "id" in elem.attrib:
            ids.append(elem.attrib["id"])
        if "data-cal02-order" in elem.attrib:
            orders.append(elem.attrib["data-cal02-order"])
    if len(ids) != len(set(ids)):
        failures.append(f"duplicate SVG IDs: {ids}")
    if path.name == "cp02-review.svg":
        groups = list(root.iter("{http://www.w3.org/2000/svg}g"))
        observed_groups = [
            (
                group.attrib.get("id"),
                group.attrib.get("data-cal02-group"),
                group.attrib.get("data-cal02-order"),
            )
            for group in groups
        ]
        if observed_groups != [("LAYER_PAPER", "Paper", "1"), ("LAYER_COVER", "Cover", "2")]:
            failures.append(f"review SVG group inventory/order mismatch: {observed_groups}")
        missing_ids = sorted(EXPECTED_IDS - set(ids))
        if missing_ids:
            failures.append(f"review SVG missing expected IDs: {missing_ids}")
        observed_path_ids = []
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
            if not elem.attrib.get("d", "").startswith("M "):
                failures.append(f"{path_id} has noncanonical path data start")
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
        if len(groups) != 1 or len(paths) != spec["path_count"]:
            failures.append(f"{path.name} expected one group and {spec['path_count']} path; observed {len(groups)} groups {len(paths)} paths")
        if groups:
            group = groups[0]
            if group.attrib.get("id") != spec["group_id"]:
                failures.append(f"{path.name} group id mismatch: {group.attrib.get('id')!r}")
            if group.attrib.get("data-cal02-group") != spec["group_value"]:
                failures.append(f"{path.name} group semantic value mismatch: {group.attrib.get('data-cal02-group')!r}")
            if group.attrib.get("data-cal02-order") != spec["group_order"]:
                failures.append(f"{path.name} group order mismatch: {group.attrib.get('data-cal02-order')!r}")
        if paths:
            elem = paths[0]
            if elem.attrib.get("id") != spec["path_id"]:
                failures.append(f"{path.name} path id mismatch: {elem.attrib.get('id')!r}")
            if elem.attrib.get("fill") != spec["fill"]:
                failures.append(f"{path.name} fill mismatch: {elem.attrib.get('fill')!r}")
            if elem.attrib.get("fill-rule") != spec["fill-rule"]:
                failures.append(f"{path.name} fill-rule mismatch: {elem.attrib.get('fill-rule')!r}")
            if elem.attrib.get("data-cal02-order") != spec["path_order"]:
                failures.append(f"{path.name} path order mismatch: {elem.attrib.get('data-cal02-order')!r}")
    path_count = sum(1 for elem in root.iter("{http://www.w3.org/2000/svg}path"))
    return {"path": str(path), "sha256": sha256(path), "failures": failures, "path_count": path_count, "ids": ids}


def validate_svg_inventory() -> dict:
    failures = []
    observed = sorted(path.name for path in SVG_DIR.glob("*.svg"))
    if observed != sorted(EXPECTED_SVGS):
        failures.append(f"stale or missing SVG inventory: observed={observed} expected={sorted(EXPECTED_SVGS)}")
    return {"status": "passed" if not failures else "failed", "failures": failures, "observed": observed}


def png_size(path: Path) -> tuple[int, int]:
    proc = subprocess.run(["/usr/bin/sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)], text=True, capture_output=True, check=True)
    width = height = None
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("pixelWidth:"):
            width = int(line.split(":", 1)[1])
        if line.startswith("pixelHeight:"):
            height = int(line.split(":", 1)[1])
    if width is None or height is None:
        raise RuntimeError(f"could not read PNG size for {path}")
    return width, height


def alpha_bytes(path: Path) -> tuple[int, int, bytes]:
    width, height = png_size(path)
    proc = subprocess.run(["magick", str(path), "-alpha", "extract", "-depth", "8", "gray:-"], capture_output=True, check=True)
    return width, height, proc.stdout


def downsampled_alpha_mask(path: Path, scale: int, threshold: int) -> tuple[int, int, set[tuple[int, int]]]:
    width, height, data = alpha_bytes(path)
    if width % scale or height % scale:
        raise RuntimeError(f"{path} dimensions {width}x{height} not divisible by supersample scale {scale}")
    out_w = width // scale
    out_h = height // scale
    mask: set[tuple[int, int]] = set()
    block_area = scale * scale
    for y in range(out_h):
        base_y = y * scale
        for x in range(out_w):
            base_x = x * scale
            total = 0
            for dy in range(scale):
                row = (base_y + dy) * width
                for dx in range(scale):
                    total += data[row + base_x + dx]
            if (total / block_area) >= threshold:
                mask.add((x, y))
    return out_w, out_h, mask


def boundary(mask: set[tuple[int, int]]) -> set[tuple[int, int]]:
    result = set()
    for x, y in mask:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in mask:
                result.add((x, y))
                break
    return result


def dilate(mask: set[tuple[int, int]], radius: int) -> set[tuple[int, int]]:
    result = set()
    for x, y in mask:
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                result.add((x + dx, y + dy))
    return result


def compare_alpha(a: Path, b: Path) -> dict:
    aw, ah, aset = downsampled_alpha_mask(a, SUPERSAMPLE_SCALE, ALPHA_THRESHOLD)
    bw, bh, bset = downsampled_alpha_mask(b, SUPERSAMPLE_SCALE, ALPHA_THRESHOLD)
    if (aw, ah) != (bw, bh):
        return {"status": "failed", "failure": f"size mismatch {(aw, ah)} {(bw, bh)}"}
    inter = len(aset & bset)
    union = len(aset | bset)
    iou = 1.0 if union == 0 else inter / union
    ab = boundary(aset)
    bb = boundary(bset)
    bd = dilate(bb, 1)
    ad = dilate(ab, 1)
    boundary_ok = ab.issubset(bd) and bb.issubset(ad)
    return {
        "status": "passed" if iou >= 0.999 and boundary_ok else "failed",
        "procedure": {
            "supersample_scale": SUPERSAMPLE_SCALE,
            "alpha_threshold": ALPHA_THRESHOLD,
            "downsample": "mean-alpha-per-output-pixel",
            "boundary_tolerance_output_pixels": 1,
        },
        "iou": iou,
        "boundary_within_one_output_px": boundary_ok,
        "a_foreground_pixels": len(aset),
        "b_foreground_pixels": len(bset),
    }


def validate_query(query: dict) -> dict:
    failures = []
    observed: dict[str, tuple[float, float, float, float]] = {}
    if query["exit_code"] != 0:
        failures.append("inkscape query failed")
        return {"status": "failed", "failures": failures, "observed": observed}
    for line in query["stdout"].splitlines():
        parts = line.split(",")
        if len(parts) != 5:
            continue
        item_id = parts[0]
        try:
            observed[item_id] = tuple(float(value) for value in parts[1:5])  # type: ignore[assignment]
        except ValueError:
            failures.append(f"query row has nonnumeric bounds: {line!r}")
            continue
        if any(not math.isfinite(value) for value in observed[item_id]):
            failures.append(f"query row has nonfinite bounds: {line!r}")
    missing = sorted(EXPECTED_IDS - set(observed))
    if missing:
        failures.append(f"inkscape query missing expected IDs: {missing}")
    unexpected = sorted(set(observed) - EXPECTED_IDS)
    if unexpected:
        failures.append(f"inkscape query returned unexpected IDs: {unexpected}")
    for item_id, expected in EXPECTED_QUERY_BOUNDS.items():
        if item_id not in observed:
            continue
        actual = observed[item_id]
        deltas = [abs(actual[index] - expected[index]) for index in range(4)]
        if any(delta > BOUND_TOLERANCE for delta in deltas):
            failures.append(f"{item_id} bounds mismatch: actual={actual} expected={expected} deltas={deltas}")
    return {"status": "passed" if not failures else "failed", "failures": failures, "observed": observed}


def point_map(audit: dict) -> dict[tuple[str, int, int, str], list[float]]:
    result: dict[tuple[str, int, int, str], list[float]] = {}
    for obj in audit.get("objects", []):
        path_id = obj.get("path_semantic_id")
        for spline in obj.get("splines", []):
            for point in spline.get("points", []):
                for attr in ("co", "handle_left", "handle_right"):
                    result[(path_id, int(spline["index"]), int(point["index"]), attr)] = [float(v) for v in point[attr]]
    return result


def canonical_audit_state(audit: dict) -> dict:
    return {
        "canvas": audit.get("canvas"),
        "contract": audit.get("contract"),
        "hierarchy": audit.get("hierarchy"),
        "objects": audit.get("objects"),
        "status": audit.get("status"),
    }


def diff_states(before: Any, after: Any, path: str = "$") -> list[dict]:
    if type(before) is not type(after):
        return [{"path": path, "before": before, "after": after}]
    if isinstance(before, dict):
        diffs: list[dict] = []
        for key in sorted(set(before) | set(after)):
            if key not in before or key not in after:
                diffs.append({"path": f"{path}.{key}", "before": before.get(key), "after": after.get(key)})
            else:
                diffs.extend(diff_states(before[key], after[key], f"{path}.{key}"))
        return diffs
    if isinstance(before, list):
        diffs = []
        if len(before) != len(after):
            diffs.append({"path": f"{path}.length", "before": len(before), "after": len(after)})
        for index, (left, right) in enumerate(zip(before, after)):
            diffs.extend(diff_states(left, right, f"{path}[{index}]"))
        return diffs
    return [] if before == after else [{"path": path, "before": before, "after": after}]


def validate_handle_delta(first_path: Path, reopen_first_path: Path, second_path: Path, reopen_second_path: Path) -> dict:
    failures = []
    required_paths = [first_path, reopen_first_path, second_path, reopen_second_path]
    missing = [str(path) for path in required_paths if not path.exists()]
    if missing:
        return {"status": "failed", "failures": [f"missing handle/reopen audit files: {missing}"]}
    first = read_json(first_path)
    reopen_first = read_json(reopen_first_path)
    second = read_json(second_path)
    reopen_second = read_json(reopen_second_path)
    for label, audit in (("first", first), ("reopen_first", reopen_first), ("second", second), ("reopen_second", reopen_second)):
        if audit.get("status") != "passed":
            failures.append(f"{label} audit did not pass")
    first_state = canonical_audit_state(first)
    reopen_first_state = canonical_audit_state(reopen_first)
    second_state = canonical_audit_state(second)
    reopen_second_state = canonical_audit_state(reopen_second)
    first_reopen_diffs = diff_states(first_state, reopen_first_state)
    second_reopen_diffs = diff_states(second_state, reopen_second_state)
    if first_reopen_diffs:
        failures.append("pre-edit reopen-survival canonical state changed")
    if second_reopen_diffs:
        failures.append("post-edit reopen-survival canonical state changed")
    before = point_map(reopen_first)
    after = point_map(second)
    if before.keys() != after.keys():
        failures.append("audit point maps changed shape")
    target = ("PATH_COVER_COMPOUND", 0, 1, "handle_right")
    changed = []
    for key in sorted(before.keys()):
        delta = [round(after[key][index] - before[key][index], 6) for index in range(3)]
        if any(abs(value) > 1e-6 for value in delta):
            changed.append({"key": key, "delta": delta})
    if len(changed) != 1 or changed[0]["key"] != target or changed[0]["delta"] != [18.0, -24.0, 0.0]:
        failures.append(f"expected exactly one named handle delta {target} +18,-24,0; observed {changed}")
    full_state_diff = diff_states(reopen_first_state, second_state)
    allowed_diff_paths = {
        "$.objects[1].splines[0].points[1].handle_right[0]",
        "$.objects[1].splines[0].points[1].handle_right[1]",
    }
    unexpected_full_state_diff = [item for item in full_state_diff if item.get("path") not in allowed_diff_paths]
    if unexpected_full_state_diff:
        failures.append(f"one-handle full canonical state diff had extra field or handle-type changes: {unexpected_full_state_diff}")
    return {
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "changed": changed,
        "full_canonical_state_diff": full_state_diff,
        "allowed_full_canonical_state_diff_paths": sorted(allowed_diff_paths),
        "unexpected_full_canonical_state_diff": unexpected_full_state_diff,
        "pre_edit_reopen_survival_diff": first_reopen_diffs,
        "post_edit_reopen_survival_diff": second_reopen_diffs,
    }


def validate_hash_isolation() -> dict:
    failures = []
    hashes: dict[str, dict[str, str | None]] = {}
    for name in EXPECTED_SVGS:
        canonical = SVG_DIR / name
        edited = UNRELATED_EDIT_DIR / name
        hashes[name] = {
            "canonical": sha256(canonical) if canonical.exists() else None,
            "unrelated_3d_edit": sha256(edited) if edited.exists() else None,
        }
        if hashes[name]["canonical"] != hashes[name]["unrelated_3d_edit"]:
            failures.append(f"{name} hash changed after unrelated 3D edit")
    canonical_audit = AUDIT_DIR / "cp02-audit-second.json"
    unrelated_audit = BUILD / "unrelated-3d-edit/audit-after-unrelated-3d.json"
    vector_audit_hashes: dict[str, str | None] = {"canonical": None, "unrelated_3d_edit": None}
    if canonical_audit.exists() and unrelated_audit.exists():
        vector_audit_hashes = {
            "canonical": hashlib.sha256(json.dumps(canonical_audit_state(read_json(canonical_audit)), sort_keys=True).encode()).hexdigest(),
            "unrelated_3d_edit": hashlib.sha256(json.dumps(canonical_audit_state(read_json(unrelated_audit)), sort_keys=True).encode()).hexdigest(),
        }
    if any(value is None for value in vector_audit_hashes.values()):
        failures.append("missing unrelated-3D vector audit isolation evidence")
    elif vector_audit_hashes["canonical"] != vector_audit_hashes["unrelated_3d_edit"]:
        failures.append("vector audit changed after unrelated 3D edit")
    return {
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "hashes": hashes,
        "vector_audit_hashes": vector_audit_hashes,
    }


def validate_determinism() -> dict:
    failures = []
    hashes: dict[str, dict[str, str | None]] = {}
    for name in EXPECTED_SVGS:
        canonical = SVG_DIR / name
        first = DETERMINISM_DIR / "svg-pass-1" / name
        second = DETERMINISM_DIR / "svg-pass-2" / name
        reopened_first = DETERMINISM_DIR / "reopened-svg-pass-1" / name
        reopened_second = DETERMINISM_DIR / "reopened-svg-pass-2" / name
        hashes[name] = {
            "canonical": sha256(canonical) if canonical.exists() else None,
            "first": sha256(first) if first.exists() else None,
            "second": sha256(second) if second.exists() else None,
            "reopened_first": sha256(reopened_first) if reopened_first.exists() else None,
            "reopened_second": sha256(reopened_second) if reopened_second.exists() else None,
        }
        if any(value is None for value in hashes[name].values()):
            failures.append(f"missing determinism SVG output for {name}")
        elif len(set(hashes[name].values())) != 1:
            failures.append(f"{name} canonical/reopened fresh-process SVG hash mismatch: {hashes[name]}")
    return {"status": "passed" if not failures else "failed", "failures": failures, "hashes": hashes}


def validate_sentinel_log(path: Path, command_dag: list[dict[str, Any]] | None = None, attempt_id: str = ATTEMPT_ID) -> dict:
    failures = []
    records = []
    seen_targets: dict[str, int] = {name: 0 for name in EXPECTED_SENTINEL_TARGETS}
    attempt_dir = path.parent.parent if path.parent.name == "logs" else path.parent
    expected_dag_hash = hashlib.sha256(json.dumps(command_dag or [], sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    if not path.exists():
        return {"status": "failed", "failures": [f"missing sentinel log {path}"], "records_checked": 0}
    expected_target_rows = [row for row in (command_dag or []) if row.get("target") in EXPECTED_SENTINEL_TARGETS]
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        record = json.loads(line)
        records.append(record)
        if record.get("schema_version") != 1:
            failures.append(f"sentinel record {line_no} schema_version mismatch: {record.get('schema_version')!r}")
        if record.get("stage0_attempt_id") != attempt_id:
            failures.append(f"sentinel record {line_no} attempt id mismatch: {record.get('stage0_attempt_id')!r}")
        if record.get("supervisor") != "swift-nsworkspace-cgwindow-supervisor":
            failures.append(f"sentinel record {line_no} supervisor mismatch: {record.get('supervisor')!r}")
        report_path = Path(str(record.get("report_path", "")))
        try:
            report_path.relative_to(attempt_dir)
        except ValueError:
            failures.append(f"sentinel record {line_no} report path is outside attempt dir: {report_path}")
        if not report_path.exists():
            failures.append(f"sentinel record {line_no} report path missing: {report_path}")
        if record.get("exit_code") != 0:
            failures.append(f"sentinel record {line_no} exit_code={record.get('exit_code')}")
        if record.get("command_exit_code") != 0:
            failures.append(f"sentinel record {line_no} command_exit_code={record.get('command_exit_code')}")
        if record.get("outcome") != "passed":
            failures.append(f"sentinel record {line_no} outcome mismatch: {record.get('outcome')!r}")
        if record.get("timeout_triggered"):
            failures.append(f"sentinel record {line_no} timeout_triggered")
        if record.get("violations"):
            failures.append(f"sentinel record {line_no} violations={record.get('violations')}")
        if abs(float(record.get("grace_seconds", 0.0)) - 1.0) > 1e-6:
            failures.append(f"sentinel record {line_no} grace_seconds mismatch: {record.get('grace_seconds')!r}")
        if not record.get("probe_final_received"):
            failures.append(f"sentinel record {line_no} missing drained probe FINAL")
        if record.get("probe_final", {}).get("status") != "passed":
            failures.append(f"sentinel record {line_no} probe_final status mismatch: {record.get('probe_final')}")
        if float(record.get("max_sample_gap_seconds", 999.0)) > 0.250:
            failures.append(f"sentinel record {line_no} max sample gap exceeded 250 ms")
        baseline = record.get("baseline_frontmost_identity")
        if not baseline:
            failures.append(f"sentinel record {line_no} missing baseline")
            continue
        if record.get("baseline_is_target") is not False:
            failures.append(f"sentinel record {line_no} baseline is target-owned")
        if record.get("final_is_target") is not False:
            failures.append(f"sentinel record {line_no} final frontmost identity is target-owned")
        if not isinstance(record.get("focus_transition_timeline"), list):
            failures.append(f"sentinel record {line_no} missing focus transition timeline")
        if record.get("target_frontmost_sample_count") != 0:
            failures.append(f"sentinel record {line_no} target frontmost sample count={record.get('target_frontmost_sample_count')}")
        if record.get("target_window_sample_count") != 0:
            failures.append(f"sentinel record {line_no} target window sample count={record.get('target_window_sample_count')}")
        if record.get("target_activation_events"):
            failures.append(f"sentinel record {line_no} target activation events present")
        targets = record.get("targets")
        command = record.get("command")
        authorization = record.get("authorization")
        if not isinstance(authorization, dict):
            failures.append(f"sentinel record {line_no} missing authorization block")
            authorization = {}
        if authorization.get("authority_channel") != "inherited-fd-json-pipe":
            failures.append(f"sentinel record {line_no} authorization channel mismatch")
        if authorization.get("mutable_file_is_authority") is not False:
            failures.append(f"sentinel record {line_no} authorization mutable-file flag mismatch")
        if authorization.get("secret_material_recorded") is not False:
            failures.append(f"sentinel record {line_no} recorded secret material")
        if authorization.get("static_audit_sha256") != sha256(STATIC_AUDIT):
            failures.append(f"sentinel record {line_no} static audit hash mismatch")
        if authorization.get("command_dag_sha256") != expected_dag_hash:
            failures.append(f"sentinel record {line_no} DAG hash mismatch")
        if not isinstance(targets, list) or len(targets) != 1:
            failures.append(f"sentinel record {line_no} expected exactly one target mapping")
        if not isinstance(command, list) or not command:
            failures.append(f"sentinel record {line_no} missing command list")
        else:
            command_text = "\0".join(str(part) for part in command)
            if isinstance(targets, list) and len(targets) == 1:
                target_name = targets[0].get("name")
                expected = EXPECTED_SENTINEL_TARGETS.get(target_name)
                if expected is None:
                    failures.append(f"sentinel record {line_no} unexpected target name: {target_name!r}")
                else:
                    seen_targets[target_name] += 1
                    if targets[0].get("bundle_id") != expected["bundle_id"]:
                        failures.append(f"sentinel record {line_no} target bundle mismatch: {targets[0].get('bundle_id')!r}")
                    if expected["command_fragment"] not in command_text:
                        failures.append(f"sentinel record {line_no} command-to-target mapping mismatch for {target_name}: {command!r}")
        samples = record.get("samples")
        if not isinstance(samples, list) or not samples:
            failures.append(f"sentinel record {line_no} has empty or partial sample list")
            samples = []
        sample_seconds: list[float] = []
        for sample in samples:
            if sample.get("baseline_is_target") is not False:
                failures.append(f"sentinel record {line_no} sample baseline is target-owned")
            if sample.get("frontmost_is_target") is not False:
                failures.append(f"sentinel record {line_no} sample frontmost is target-owned: {sample.get('frontmost_identity')!r}")
            if sample.get("target_activation_event_count") != 0 or sample.get("target_activation_events"):
                failures.append(f"sentinel record {line_no} target activation rows present")
            if sample.get("session_event_count") != 0:
                failures.append(f"sentinel record {line_no} session rows present")
            if sample.get("target_window_rows"):
                failures.append(f"sentinel record {line_no} target window rows present: {sample.get('target_window_rows')}")
            latency = sample.get("api_latency_seconds", {})
            total_latency = latency.get("total") if isinstance(latency, dict) else None
            if total_latency is None or not isinstance(total_latency, (int, float)) or not math.isfinite(float(total_latency)):
                failures.append(f"sentinel record {line_no} missing finite API latency")
            elif float(total_latency) > 0.250:
                failures.append(f"sentinel record {line_no} API latency exceeded 250 ms: {total_latency}")
            second = sample.get("monotonic_seconds")
            if not isinstance(second, (int, float)) or not math.isfinite(float(second)):
                failures.append(f"sentinel record {line_no} missing finite sample monotonic_seconds")
            else:
                sample_seconds.append(float(second))
        computed_max_gap = max((right - left for left, right in zip(sample_seconds, sample_seconds[1:])), default=0.0)
        if abs(computed_max_gap - float(record.get("max_sample_gap_seconds", -1.0))) > 0.001:
            failures.append(f"sentinel record {line_no} max sample gap summary mismatch: computed={computed_max_gap} summary={record.get('max_sample_gap_seconds')}")
        timing = record.get("sample_timing_coverage")
        if not isinstance(timing, dict):
            failures.append(f"sentinel record {line_no} missing sample_timing_coverage")
        else:
            if timing.get("sample_count") != len(samples):
                failures.append(f"sentinel record {line_no} sample_timing_coverage count mismatch")
            if float(timing.get("max_allowed_sample_gap_seconds", 999.0)) != 0.250:
                failures.append(f"sentinel record {line_no} timing coverage max gap policy mismatch")
        measured_grace = record.get("post_exit_grace_seconds_measured")
        if not isinstance(measured_grace, (int, float)) or float(measured_grace) < 0.95:
            failures.append(f"sentinel record {line_no} did not measure full post-exit grace: {measured_grace!r}")
    run_ids = [record.get("run_id") for record in records]
    report_paths = [record.get("report_path") for record in records]
    if not records:
        failures.append("sentinel log is empty")
    if len(run_ids) != len(set(run_ids)):
        failures.append(f"sentinel log has duplicate run_ids: {run_ids}")
    if len(report_paths) != len(set(report_paths)):
        failures.append(f"sentinel log has duplicate report paths: {report_paths}")
    missing_coverage = {name: count for name, count in seen_targets.items() if count <= 0}
    if missing_coverage:
        failures.append(f"sentinel log missing expected command coverage: {missing_coverage}")
    if expected_target_rows:
        expected_ids = [row["id"] for row in expected_target_rows]
        observed_ids = [record.get("stage0_command_id") for record in records]
        if observed_ids != expected_ids:
            failures.append(f"sentinel command id/order mismatch: observed={observed_ids} expected={expected_ids}")
        expected_indices = [row["index"] for row in expected_target_rows]
        observed_indices = [record.get("stage0_command_index") for record in records]
        if observed_indices != expected_indices:
            failures.append(f"sentinel command index/order mismatch: observed={observed_indices} expected={expected_indices}")
        for record, row in zip(records, expected_target_rows):
            if record.get("stage0_attempt_id") != attempt_id:
                failures.append(f"sentinel row {record.get('run_id')} has mixed attempt id")
            command = record.get("command")
            expected_command = row.get("supervised_argv", row.get("argv"))
            if command != expected_command:
                failures.append(f"sentinel row {record.get('stage0_command_id')} argv mismatch")
            authorization = record.get("authorization", {})
            if isinstance(authorization, dict):
                expected_supervised = hashlib.sha256(json.dumps(expected_command, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
                expected_argv = hashlib.sha256(json.dumps(row.get("argv", []), sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
                if authorization.get("stage0_supervised_argv_sha256") != expected_supervised:
                    failures.append(f"sentinel row {record.get('stage0_command_id')} supervised argv hash mismatch")
                if authorization.get("stage0_command_argv_sha256") != expected_argv:
                    failures.append(f"sentinel row {record.get('stage0_command_id')} wrapper/source argv hash mismatch")
                if record.get("supervisor_source_sha256") != sha256(CAL / "scripts/focus_supervisor.swift"):
                    failures.append(f"sentinel row {record.get('stage0_command_id')} supervisor source hash mismatch")
                if record.get("supervisor_binary_sha256") != sha256(SUPERVISOR_BIN):
                    failures.append(f"sentinel row {record.get('stage0_command_id')} supervisor binary hash mismatch")
            if record.get("child_live", {}).get("pid") != record.get("target_pid"):
                failures.append(f"sentinel row {record.get('stage0_command_id')} child-live PID mismatch")
            if record.get("child_live", {}).get("pgid") != record.get("target_pgid"):
                failures.append(f"sentinel row {record.get('stage0_command_id')} child-live PGID mismatch")
            if not isinstance(record.get("child_process_inventory"), dict) or record.get("child_process_inventory", {}).get("status") != "passed":
                failures.append(f"sentinel row {record.get('stage0_command_id')} child process inventory missing/failed")
    return {
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "records_checked": len(records),
        "path": str(path),
        "expected_command_coverage": seen_targets,
    }


def main() -> int:
    failures = []

    static_gate = validate_static_audit_gate()
    failures.extend(static_gate["failures"])
    frozen_proof_gate = verify_frozen_proof_gate()
    failures.extend(frozen_proof_gate["failures"])
    if failures:
        report = {
            "schema_version": 1,
            "generated_at": utc_now(),
            "status": "failed",
            "failures": failures,
            "static_audit_gate": static_gate,
            "frozen_proof_gate": frozen_proof_gate,
            "target_invocations_started": False,
        }
        out_report = CAL / "control-path/STAGE0_BACKGROUND_REPORT.json"
        out_report.parent.mkdir(parents=True, exist_ok=True)
        out_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return 1

    paths = create_fresh_attempt_paths()
    set_attempt_globals(paths)
    failures.extend(reject_excluded_preflight_outputs(paths))
    command_dag = stage0_command_dag(paths)
    if failures:
        report = {
            "schema_version": 1,
            "generated_at": utc_now(),
            "status": "failed",
            "failures": failures,
            "static_audit_gate": static_gate,
            "frozen_proof_gate": frozen_proof_gate,
            "attempt_id": ATTEMPT_ID,
            "attempt_dir": str(paths["attempt_dir"]),
            "target_invocations_started": False,
        }
        out_report = CAL / "control-path/STAGE0_BACKGROUND_REPORT.json"
        out_report.parent.mkdir(parents=True, exist_ok=True)
        out_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return 1

    command_results: list[dict[str, Any]] = []
    for row in command_dag:
        if row["id"] == "toolchain_verify_driver":
            write_toolchain_target_results(paths, static_gate, command_dag, command_results)
        result = run_stage0_command(row, paths, static_gate, command_dag)
        command_results.append(result)
        if result["exit_code"] != 0:
            failures.append(f"Stage 0 command failed: {row['id']}")
            break
    target_invocations_started = any(item.get("target") in EXPECTED_SENTINEL_TARGETS for item in command_results)
    command_by_id = {str(item["id"]): item for item in command_results}

    svgs = [SVG_DIR / name for name in EXPECTED_SVGS]
    svg_inventory = validate_svg_inventory()
    failures.extend(svg_inventory["failures"])
    svg_reports = [validate_svg(path) for path in svgs]
    for report in svg_reports:
        failures.extend(f"{report['path']}: {failure}" for failure in report["failures"])

    handle_delta = validate_handle_delta(
        AUDIT_DIR / "cp02-audit-first.json",
        AUDIT_DIR / "cp02-audit-reopen-before-edit.json",
        AUDIT_DIR / "cp02-audit-second.json",
        AUDIT_DIR / "cp02-audit-reopen-after-edit.json",
    )
    failures.extend(handle_delta["failures"])
    hash_isolation = validate_hash_isolation()
    failures.extend(hash_isolation["failures"])
    determinism = validate_determinism()
    failures.extend(determinism["failures"])

    exports = []
    for size in [1024, 128, 32, 16]:
        out = EXPORT_DIR / f"cp02-review-{size}.png"
        result = command_by_id.get(f"inkscape_export_{size}", {"exit_code": 99, "stdout": "", "stderr": "missing DAG command result"})
        if result["exit_code"] != 0:
            failures.append(f"inkscape export {size} failed")
            size_report = None
        else:
            width, height = png_size(out)
            size_report = {"width": width, "height": height}
            if (width, height) != (size, size):
                failures.append(f"inkscape export {size} produced {width}x{height}")
        exports.append({"size": size, "path": str(out), "sha256": sha256(out) if out.exists() else None, "size_report": size_report, "command": result})

    supersample_out = EXPORT_DIR / f"cp02-review-{1024 * SUPERSAMPLE_SCALE}.png"
    supersample_result = command_by_id.get(f"inkscape_export_{1024 * SUPERSAMPLE_SCALE}", {"exit_code": 99, "stdout": "", "stderr": "missing DAG command result"})
    if supersample_result["exit_code"] != 0:
        failures.append("inkscape supersample export failed")

    query = command_by_id.get("inkscape_query_all", {"exit_code": 99, "stdout": "", "stderr": "missing DAG command result"})
    query_report = validate_query(query)
    failures.extend(query_report["failures"])

    blender_mask = paths["mask_dir"] / f"blender-mask-{1024 * SUPERSAMPLE_SCALE}.png"
    if not blender_mask.exists() or not supersample_out.exists():
        parity = {"status": "failed", "failure": "missing supersampled Blender or Inkscape parity input"}
    else:
        parity = compare_alpha(blender_mask, supersample_out)
    if parity["status"] != "passed":
        failures.append(f"alpha parity failed: {parity}")

    icon_renders = []
    icon = ROOT / "Resources/AppIconConcepts/ArchivalPacket.icon"
    if not icon.exists():
        failures.append(f"frozen ArchivalPacket.icon missing at {icon}")
    for rendition in ["Default", "Dark", "ClearLight", "ClearDark", "TintedLight", "TintedDark"]:
        out = ICON_RENDER_DIR / f"ArchivalPacket-{rendition}.png"
        result = command_by_id.get(f"ictool_render_{rendition}", {"exit_code": 99, "stdout": "", "stderr": "missing DAG command result"})
        if result["exit_code"] != 0:
            failures.append(f"ictool render {rendition} failed")
        elif out.exists():
            width, height = png_size(out)
            if (width, height) != (1024, 1024):
                failures.append(f"ictool render {rendition} produced {width}x{height}")
        icon_renders.append({"rendition": rendition, "path": str(out), "sha256": sha256(out) if out.exists() else None, "command": result})

    sentinel_report = validate_sentinel_log(SENTINEL_LOG, command_dag, ATTEMPT_ID)
    failures.extend(sentinel_report["failures"])

    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "static_audit_gate": static_gate,
        "frozen_proof_gate": frozen_proof_gate,
        "stage0_authorization": {
            "authority_channel": "per-command inherited FD consumed by compiled supervisor",
            "mutable_file_is_authority": False,
            "secret_material_recorded": False,
            "command_capability_evidence": [
                result.get("authorization_evidence")
                for result in command_results
                if result.get("authorization_evidence")
            ],
        },
        "attempt_id": ATTEMPT_ID,
        "attempt_dir": str(paths["attempt_dir"]),
        "target_invocations_started": target_invocations_started,
        "command_dag": command_dag,
        "command_results": command_results,
        "svg_inventory": svg_inventory,
        "svg_reports": svg_reports,
        "handle_delta": handle_delta,
        "hash_isolation": hash_isolation,
        "fresh_process_determinism": determinism,
        "inkscape_query": query,
        "inkscape_query_report": query_report,
        "inkscape_exports": exports,
        "inkscape_supersample_export": {"path": str(supersample_out), "sha256": sha256(supersample_out) if supersample_out.exists() else None, "command": supersample_result},
        "alpha_parity": parity,
        "ictool_source": str(icon),
        "ictool_renders": icon_renders,
        "sentinel_report": sentinel_report,
    }
    out_report = CAL / "control-path/STAGE0_BACKGROUND_REPORT.json"
    out_report.parent.mkdir(parents=True, exist_ok=True)
    out_report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
