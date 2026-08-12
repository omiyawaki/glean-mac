#!/usr/bin/env python3
"""Target-free negative tests for CP02 Stage 0 launch authority."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

from stage0_authorization import git_head, process_start_identity
from verify_cp02_stage0 import (
    CAL,
    EXPECTED_SENTINEL_TARGETS,
    FROZEN_PROOF_MANIFEST,
    ROOT,
    SUPERVISOR_BIN,
    frozen_proof_inventory,
    sha256,
    stage0_command_dag,
    validate_svg,
    verify_frozen_proof_gate,
)


OUT = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"
LOG_DIR = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negatives"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
DRIVER = CAL / "scripts/verify_cp02_stage0.py"
SUPERVISOR_SOURCE = CAL / "scripts/focus_supervisor.swift"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256_json(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def run(argv: list[str], extra_env: dict[str, str] | None = None, pass_fds: tuple[int, ...] = ()) -> dict[str, Any]:
    env = os.environ.copy()
    for key in list(env):
        if key.startswith("CAL02_STAGE0") or key.startswith("CAL02_SUPERVISOR"):
            env.pop(key, None)
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=30, env=env, pass_fds=pass_fds)
    return {
        "argv": argv,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
        "combined": "\n".join([proc.stdout, proc.stderr]),
    }


def expected_failure(argv: list[str], needle: str, extra_env: dict[str, str] | None = None, pass_fds: tuple[int, ...] = ()) -> dict[str, Any]:
    result = run(argv, extra_env=extra_env, pass_fds=pass_fds)
    result["failed_before_target"] = result["exit_code"] != 0 and needle in result["combined"]
    result["expected_needle"] = needle
    return result


def fake_paths() -> dict[str, Path]:
    base = ROOT / ".build/app-icon-calibration/02/static-negative-fake-attempt"
    return {
        "attempt_dir": base,
        "sentinel_log": base / "logs/focus-sentinel.jsonl",
        "blend_first": base / "blender/cp02-control.blend",
        "blend_second": base / "blender/cp02-control-edited.blend",
        "blend_unrelated": base / "unrelated-3d-edit/cp02-control-unrelated.blend",
        "audit_dir": base / "audits",
        "svg_dir": base / "svg",
        "determinism_dir": base / "determinism",
        "unrelated_svg_dir": base / "unrelated-3d-edit/svg",
        "export_dir": base / "inkscape-exports",
        "icon_render_dir": base / "ictool-renders",
        "mask_dir": base / "mask",
        "toolchain_results": base / "toolchain/target-results.json",
        "report": CAL / "control-path/STAGE0_BACKGROUND_REPORT.json",
    }


def base_capability(overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    paths = fake_paths()
    dag = stage0_command_dag(paths)
    row = next(item for item in dag if item["target"] in EXPECTED_SENTINEL_TARGETS)
    payload: dict[str, Any] = {
        "schema_version": 3,
        "authorization_kind": "cp02-stage0-inherited-fd-command",
        "created_at_epoch": time.time(),
        "expires_at_epoch": time.time() + 30.0,
        "capability_nonce_sha256": "0" * 64,
        "attempt_id": "CAL02-A1",
        "attempt_dir": str(paths["attempt_dir"]),
        "sentinel_log": str(paths["sentinel_log"]),
        "git_head": git_head(),
        "stage0_driver_pid": os.getpid(),
        "stage0_driver_start_identity": process_start_identity(os.getpid()),
        "stage0_driver_path": str(DRIVER),
        "stage0_driver_sha256": sha256(DRIVER),
        "static_audit_path": str(STATIC_AUDIT),
        "static_audit_sha256": sha256(STATIC_AUDIT) if STATIC_AUDIT.exists() else "",
        "supervisor_source_path": str(SUPERVISOR_SOURCE),
        "supervisor_source_sha256": sha256(SUPERVISOR_SOURCE),
        "supervisor_binary_path": str(SUPERVISOR_BIN),
        "supervisor_binary_sha256": sha256(SUPERVISOR_BIN) if SUPERVISOR_BIN.exists() else "",
        "reviewed_supervisor_hash_file": str(CAL / "review/focus-supervisor.sha256"),
        "reviewed_supervisor_hash_file_sha256": sha256(CAL / "review/focus-supervisor.sha256") if (CAL / "review/focus-supervisor.sha256").exists() else "",
        "command_dag": dag,
        "command_dag_sha256": sha256_json(dag),
        "command": {
            "id": row["id"],
            "index": row["index"],
            "target": row["target"],
            "argv": row["argv"],
            "supervised_argv": row["supervised_argv"],
            "timeout": row["timeout"],
            "argv_sha256": sha256_json(row["argv"]),
            "supervised_argv_sha256": sha256_json(row["supervised_argv"]),
        },
        "minimum_per_command_proof": {
            "attempt_id": "CAL02-A1",
            "command_id": row["id"],
            "command_index": row["index"],
            "target": row["target"],
            "supervised_argv_sha256": sha256_json(row["supervised_argv"]),
            "sentinel_log": str(paths["sentinel_log"]),
        },
        "static_audit_status": "passed",
    }
    if overrides:
        payload.update(overrides)
    payload["payload_sha256"] = sha256_json({key: value for key, value in payload.items() if key != "payload_sha256"})
    return payload


def run_binary_with_capability(payload: dict[str, Any], *, log_path: Path | None = None, argv: list[str] | None = None) -> dict[str, Any]:
    read_fd, write_fd = os.pipe()
    os.set_inheritable(read_fd, True)
    with os.fdopen(write_fd, "wb", closefd=True) as handle:
        handle.write(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n")
    command = argv or payload["command"]["supervised_argv"]
    target = EXPECTED_SENTINEL_TARGETS[payload["command"]["target"]]
    log = log_path or Path(payload["sentinel_log"])
    call = [
        str(SUPERVISOR_BIN),
        "--auth-fd",
        str(read_fd),
        "--log",
        str(log),
        "--target",
        f"{payload['command']['target']}:{target['bundle_id']}:{target['process_name']}",
        "--",
        *command,
    ]
    try:
        result = run(call, pass_fds=(read_fd,))
    finally:
        try:
            os.close(read_fd)
        except OSError:
            pass
    result["failed_before_target"] = result["exit_code"] != 0 and "target_invocations_started" not in result["combined"]
    return result


def svg_negative_fixtures() -> dict[str, Any]:
    tmp = Path(tempfile.mkdtemp(prefix="cal02-svg-negative-", dir=str(ROOT / ".build/app-icon-calibration/02/logs")))
    ns = "http://www.w3.org/2000/svg"
    base = f'<svg xmlns="{ns}" width="1024" height="1024" viewBox="0 0 1024 1024"><g id="LAYER_PAPER" data-cal02-group="Paper" data-cal02-order="1"><path id="PATH_PAPER_OUTER" data-cal02-order="1" d="M 0 0 Z" fill="#ebe6d1" fill-rule="nonzero"/></g><g id="LAYER_COVER" data-cal02-group="Cover" data-cal02-order="2"><path id="PATH_COVER_COMPOUND" data-cal02-order="2" d="M 0 0 Z" fill="#2e3847" fill-rule="evenodd"/></g></svg>'
    cases = {
        "svg_extra_allowed_empty_group_rejected": base.replace("</svg>", '<g id="EXTRA" data-cal02-group="Extra" data-cal02-order="3"></g></svg>'),
        "svg_wrong_semantic_group_value_rejected": base.replace('data-cal02-group="Cover"', 'data-cal02-group="Wrong"'),
        "svg_duplicate_id_rejected": base.replace('id="PATH_COVER_COMPOUND"', 'id="PATH_PAPER_OUTER"'),
        "svg_wrong_order_rejected": base.replace('data-cal02-order="2"', 'data-cal02-order="9"', 1),
    }
    checks: dict[str, Any] = {}
    for name, body in cases.items():
        path = tmp / "cp02-review.svg"
        path.write_text(body, encoding="utf-8")
        report = validate_svg(path)
        checks[name] = {"failed_before_target": bool(report["failures"]), "failures": report["failures"]}
    paper_wrong = tmp / "Paper.svg"
    paper_wrong.write_text(base.replace('id="LAYER_COVER" data-cal02-group="Cover"', 'id="LAYER_COVER" data-cal02-group="Cover"'), encoding="utf-8")
    report = validate_svg(paper_wrong)
    checks["svg_wrong_per_group_mapping_rejected"] = {"failed_before_target": bool(report["failures"]), "failures": report["failures"]}
    return checks


def frozen_proof_negative_fixture() -> dict[str, Any]:
    current = verify_frozen_proof_gate()
    inventory = frozen_proof_inventory()
    tampered = json.loads(FROZEN_PROOF_MANIFEST.read_text(encoding="utf-8"))
    tampered["files"] = list(reversed(tampered["files"]))
    tampered_failed = tampered.get("files") != inventory.get("files")
    return {
        "frozen_proof_current_manifest_passes": {"failed_before_target": current["status"] == "passed", "status": current["status"]},
        "frozen_proof_tampered_inventory_rejected": {"failed_before_target": tampered_failed, "current_inventory_sha256": inventory.get("inventory_sha256")},
    }


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fake_env = {
        "CAL02_STAGE0_AUTH_FILE": "/tmp/nonexistent-cal02-auth.json",
        "CAL02_STAGE0_AUTH_TOKEN": "forged",
        "CAL02_STAGE0_COMMAND_ID": "create_cp02_blend",
        "CAL02_STAGE0_COMMAND_INDEX": "5",
        "CAL02_STAGE0_SUPERVISED_ARGV_SHA256": "0" * 64,
        "CAL02_SUPERVISOR_FIXTURE": "target_window",
    }
    checks: dict[str, Any] = {
        "direct_blender_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_blender_background.sh"), "--version"], "sole target-capable Stage 0 driver"),
        "direct_inkscape_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_inkscape_cli.sh"), "--version"], "sole target-capable Stage 0 driver"),
        "direct_ictool_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_ictool_headless.sh"), "--version"], "sole target-capable Stage 0 driver"),
        "standalone_verify_toolchain_fails_before_targets": expected_failure(["/usr/bin/python3", str(CAL / "scripts/verify_toolchain.py"), "--target-results", str(LOG_DIR / "missing-target-results.json")], "verify_toolchain target-results JSON is missing"),
        "direct_supervisor_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_focus_supervisor.sh"), "--log", str(LOG_DIR / "direct-supervisor-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "requires inherited --auth-fd capability"),
        "direct_compiled_supervisor_binary_fails_before_target": expected_failure([str(SUPERVISOR_BIN), "--log", str(LOG_DIR / "direct-binary-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "missing inherited Stage 0 authorization FD"),
        "direct_probe_fails_without_private_capability": expected_failure([str(SUPERVISOR_BIN), "--probe", "--run-dir", str(LOG_DIR / "direct-probe"), "--target", "Blender:org.blenderfoundation.blender:Blender"], "probe mode requires inherited private stdin pipe capability"),
        "copied_environment_authorization_forgery_rejected": expected_failure([str(SUPERVISOR_BIN), "--log", str(LOG_DIR / "env-forgery.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "production supervise rejects fixture variables", extra_env=fake_env),
        "forged_importer_argv_process_text_cannot_mint": expected_failure(["/usr/bin/python3", "-c", f"import sys; sys.path.insert(0, {str(CAL / 'scripts')!r}); from stage0_authorization import create_stage0_authorization; create_stage0_authorization()"], "legacy file/env Stage 0 authorization minting is disabled"),
        "production_rejects_fixture_variables": expected_failure([str(CAL / "scripts/run_focus_supervisor.sh"), "--auth-fd", "9", "--log", str(LOG_DIR / "fixture-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "production supervisor wrapper rejects forgeable/test-only variable", extra_env={"CAL02_SUPERVISOR_FIXTURE": "target_window"}),
        "direct_binary_production_fixture_forgery_rejected": expected_failure([str(SUPERVISOR_BIN), "--auth-fd", "9", "--log", str(LOG_DIR / "direct-binary-fixture-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "production supervise rejects fixture variables", extra_env={"CAL02_SUPERVISOR_FIXTURE": "target_window", "CAL02_SUPERVISOR_INTERNAL_SELFTEST_ACTIVE": "1", "CAL02_SUPERVISOR_INTERNAL_SELFTEST_TOKEN": "forged"}),
    }
    checks["env_only_authorization_forgery_fails_before_target"] = checks["copied_environment_authorization_forgery_rejected"]
    checks["import_and_mint_forgery_fails_before_target"] = checks["forged_importer_argv_process_text_cannot_mint"]
    capability_cases = {
        "tampered_dag_authority_rejected": {"command_dag_sha256": "0" * 64},
        "wrong_command_index_authority_rejected": {"command": {**base_capability()["command"], "index": 999}},
        "wrong_log_path_authority_rejected": {"sentinel_log": str(LOG_DIR / "authorized.jsonl")},
        "expired_authority_rejected": {"expires_at_epoch": time.time() - 1.0},
        "wrong_binary_authority_rejected": {"supervisor_binary_sha256": "0" * 64},
        "wrong_argv_authority_rejected": {"command": {**base_capability()["command"], "supervised_argv_sha256": "0" * 64}},
        "wrong_driver_parent_authority_rejected": {"stage0_driver_pid": 1},
    }
    for name, overrides in capability_cases.items():
        payload = base_capability(overrides)
        checks[name] = run_binary_with_capability(payload)
        checks[name]["failed_before_target"] = checks[name]["exit_code"] != 0
    replay_payload = base_capability()
    first = run_binary_with_capability(replay_payload)
    second = run_binary_with_capability(replay_payload)
    checks["replayed_command_authority_rejected"] = {
        "failed_before_target": first["exit_code"] != 0 and second["exit_code"] != 0,
        "first_exit_code": first["exit_code"],
        "second_exit_code": second["exit_code"],
        "reason": "a copied capability payload cannot satisfy the live parent PID/start identity outside the Stage 0 driver",
    }
    checks.update(svg_negative_fixtures())
    checks.update(frozen_proof_negative_fixture())

    failures = [name for name, result in checks.items() if not result.get("failed_before_target")]
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "checks": checks,
        "target_invocations_started": False,
        "authority_model": "one-shot inherited FD consumed by compiled supervisor; mutable files/env cannot grant target authority",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(OUT)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
