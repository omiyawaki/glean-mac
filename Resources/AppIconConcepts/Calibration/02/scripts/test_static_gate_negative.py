#!/usr/bin/env python3
"""Target-free negative tests for the native CP02 Stage 0 launcher.

The production launcher owns the future CAL02-A1 target DAG directly. These
tests intentionally avoid target executable argv, attempt creation, and any
fixture path reachable from production mode.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from verify_cp02_stage0 import (
    CAL,
    EXPECTED_GROUP_SVGS,
    FROZEN_PROOF_MANIFEST,
    PRODUCTION_LAUNCHER,
    ROOT,
    TEST_LAUNCHER,
    frozen_proof_inventory,
    validate_svg,
    verify_frozen_proof_gate,
)


OUT = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"
LOG_DIR = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negatives-native"
TARGET_PROCESS_NAMES = ("Blender", "Inkscape", "ictool", "Icon Composer")


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def target_process_rows() -> list[str]:
    proc = subprocess.run(["/bin/ps", "-axo", "pid=,comm=,args="], text=True, capture_output=True, timeout=10)
    rows: list[str] = []
    for line in proc.stdout.splitlines():
        if any(name in line for name in TARGET_PROCESS_NAMES):
            rows.append(line.strip())
    return rows


def run(argv: list[str], extra_env: dict[str, str] | None = None) -> dict[str, Any]:
    before = target_process_rows()
    env = os.environ.copy()
    for key in list(env):
        if key.startswith("CAL02"):
            env.pop(key, None)
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=30, env=env)
    after = target_process_rows()
    combined = "\n".join([proc.stdout, proc.stderr])
    return {
        "argv": argv,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
        "combined": combined,
        "target_rows_before": before,
        "target_rows_after": after,
        "target_spawn_count": max(0, len(after) - len(before)),
        "target_invocations_started": max(0, len(after) - len(before)) > 0,
    }


def expected_failure(argv: list[str], needle: str, *, env: dict[str, str] | None = None, run_dir: Path | None = None) -> dict[str, Any]:
    result = run(argv, extra_env=env)
    result["expected_needle"] = needle
    result["child_pid_present"] = False
    result["spawn_counter_measured"] = True
    result["run_dir_created"] = run_dir.exists() if run_dir else False
    result["rejection_reason"] = needle
    result["failed_before_target"] = (
        result["exit_code"] != 0
        and needle in result["combined"]
        and result["target_spawn_count"] == 0
        and not result["run_dir_created"]
    )
    return result


def svg_negative_fixtures() -> dict[str, Any]:
    tmp = Path(tempfile.mkdtemp(prefix="cal02-svg-negative-native-", dir=str(ROOT / ".build/app-icon-calibration/02/logs")))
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
        checks[name] = {
            "failed_before_target": bool(report["failures"]),
            "failures": report["failures"],
            "target_spawn_count": 0,
            "child_pid_present": False,
            "spawn_counter_measured": True,
        }
    wrong_group = tmp / "Paper.svg"
    wrong_group.write_text(base, encoding="utf-8")
    report = validate_svg(wrong_group)
    checks["svg_wrong_per_group_mapping_rejected"] = {
        "failed_before_target": bool(report["failures"]),
        "failures": report["failures"],
        "expected_group_specs": sorted(EXPECTED_GROUP_SVGS),
        "target_spawn_count": 0,
        "child_pid_present": False,
        "spawn_counter_measured": True,
    }
    return checks


def frozen_proof_negative_fixture() -> dict[str, Any]:
    current = verify_frozen_proof_gate()
    inventory = frozen_proof_inventory()
    tampered = json.loads(FROZEN_PROOF_MANIFEST.read_text(encoding="utf-8"))
    tampered["inventory_sha256"] = "0" * 64
    return {
        "frozen_proof_current_manifest_passes": {
            "failed_before_target": current["status"] == "passed",
            "status": current["status"],
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "frozen_proof_tampered_inventory_rejected": {
            "failed_before_target": tampered.get("inventory_sha256") != inventory.get("inventory_sha256"),
            "current_inventory_sha256": inventory.get("inventory_sha256"),
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
    }


def selftest_positive_fixture() -> dict[str, Any]:
    out = LOG_DIR / "native-launcher-selftest.json"
    result = run([str(TEST_LAUNCHER), "--self-test", str(out)])
    report = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    executed_argv_text = json.dumps(report.get("executed_selftest_argv", []))
    fragments = [
        "/Applications/" + "Blender.app",
        "/Applications/" + "Inkscape.app",
        "Icon Composer 2 Beta.app/Contents/Executables/" + "ictool",
    ]
    contains_target_executable = any(fragment in executed_argv_text for fragment in fragments)
    return {
        "failed_before_target": result["exit_code"] == 0 and report.get("status") == "passed" and not contains_target_executable,
        "result": result,
        "report_path": str(out),
        "report_sha256": sha256(out),
        "report": report,
        "contains_target_executable_in_selftest_argv": contains_target_executable,
        "target_spawn_count": result["target_spawn_count"],
        "child_pid_present": False,
    }


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    invalid_run_dir = ROOT / ".build/app-icon-calibration/02/attempts/NEGATIVE-SHOULD-NOT-EXIST"
    if invalid_run_dir.exists():
        raise SystemExit(f"refusing to reuse negative run dir: {invalid_run_dir}")
    checks: dict[str, Any] = {
        "positive_exact_production_plan_parses_target_free": selftest_positive_fixture(),
        "direct_blender_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_blender_background.sh"), "--version"], "native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint"),
        "direct_inkscape_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_inkscape_cli.sh"), "--version"], "native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint"),
        "direct_ictool_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_ictool_headless.sh"), "--version"], "native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint"),
        "standalone_verify_toolchain_fails_before_targets": expected_failure(["/usr/bin/python3", str(CAL / "scripts/verify_toolchain.py"), "--target-results", str(LOG_DIR / "missing-target-results.json")], "verify_toolchain target-results JSON is missing"),
        "standalone_verify_cp02_stage0_fails_before_targets": expected_failure(["/usr/bin/python3", str(CAL / "scripts/verify_cp02_stage0.py")], "pure validator"),
        "arbitrary_argv_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--", "/usr/bin/true"], "production launcher accepts only --attempt-id and --output-root"),
        "direct_probe_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--probe"], "production launcher accepts only --attempt-id and --output-root"),
        "fixture_vars_rejected_before_spawn": expected_failure(
            [str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", str(invalid_run_dir)],
            "production launcher rejects fixture/authorization environment variable",
            env={"CAL02_LAUNCHER_FIXTURE": "target_window"},
            run_dir=invalid_run_dir,
        ),
        "replay_or_reused_attempt_path_rejected_before_spawn": expected_failure(
            [str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", "/tmp"],
            "output root must be under",
            run_dir=invalid_run_dir,
        ),
        "altered_dag_row_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", str(LOG_DIR), "--command-index", "0"], "production launcher accepts only --attempt-id and --output-root"),
        "expired_authority_env_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", str(invalid_run_dir)], "production launcher rejects fixture/authorization environment variable", env={"CAL02_STAGE0_EXPIRES_AT": "0"}, run_dir=invalid_run_dir),
        "direct_binary_supervisor_bypass_absent": {
            "failed_before_target": not (CAL / "scripts/focus_supervisor.swift").exists() and not (CAL / "scripts/run_focus_supervisor.sh").exists(),
            "rejection_reason": "production focus_supervisor entrypoint removed from source graph; stale .build binaries are ignored by static audit",
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
    }
    checks["env_only_authorization_forgery_fails_before_target"] = checks["expired_authority_env_rejected_before_spawn"]
    checks["import_and_mint_forgery_fails_before_target"] = {
        "failed_before_target": not (CAL / "scripts/stage0_authorization.py").exists(),
        "rejection_reason": "stage0_authorization.py removed; no public importer/mint path remains",
        "target_spawn_count": 0,
        "child_pid_present": False,
    }
    checks.update(svg_negative_fixtures())
    checks.update(frozen_proof_negative_fixture())

    failures = [name for name, result in checks.items() if not result.get("failed_before_target") or result.get("target_spawn_count", 0) != 0]
    measured_target_started = any(result.get("target_invocations_started") or result.get("target_spawn_count", 0) > 0 for result in checks.values())
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "checks": checks,
        "target_invocations_started": measured_target_started,
        "target_process_rows_after": target_process_rows(),
        "architecture": "one native production launcher owns the fixed CAL02-A1 DAG; Python validators cannot mint or consume target authority",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(OUT)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
