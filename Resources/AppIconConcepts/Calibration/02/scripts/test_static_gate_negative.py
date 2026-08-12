#!/usr/bin/env python3
"""Target-free negative tests for the CP02 launch gate."""

from __future__ import annotations

import json
import os
import subprocess
import hashlib
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
OUT = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"
SUPERVISOR_BIN = ROOT / ".build/app-icon-calibration/02/bin/focus_supervisor"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def argv_sha(argv: list[str]) -> str:
    return hashlib.sha256(json.dumps(argv, sort_keys=True).encode("utf-8")).hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def run(argv: list[str], extra_env: dict[str, str] | None = None) -> dict:
    env = os.environ.copy()
    env.pop("CAL02_STAGE0_AUTH_FILE", None)
    env.pop("CAL02_STAGE0_AUTH_TOKEN", None)
    env.pop("CAL02_STAGE0_ATTEMPT_ID", None)
    env["CAL02_SENTINEL_LOG"] = str(ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative-sentinel.jsonl")
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=30, env=env)
    combined = "\n".join([proc.stdout, proc.stderr])
    return {
        "argv": argv,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
        "failed_before_target": proc.returncode == 98 and (
            "missing Stage 0 target authorization environment" in combined
            or "missing compiled supervisor authorization environment" in combined
            or "compiled supervisor authorization failed" in combined
        ),
    }


def run_expected_failure(argv: list[str], needle: str, extra_env: dict[str, str] | None = None) -> dict:
    result = run(argv, extra_env=extra_env)
    combined = "\n".join([result["stdout"], result["stderr"]])
    result["failed_before_target"] = result["exit_code"] != 0 and needle in combined
    result["expected_needle"] = needle
    return result


def main() -> int:
    true_argv = ["/usr/bin/true"]
    fake_wrapper = CAL / "scripts/run_blender_background.sh"
    env_forgery = {
        "CAL02_STAGE0_AUTH_FILE": "/tmp/nonexistent-cal02-auth.json",
        "CAL02_STAGE0_AUTH_TOKEN": "forged",
        "CAL02_STAGE0_ATTEMPT_ID": "CAL02-A1",
        "CAL02_STAGE0_COMMAND_ID": "create_cp02_blend",
        "CAL02_STAGE0_COMMAND_INDEX": "5",
        "CAL02_STAGE0_COMMAND_ARGV_SHA256": "0" * 64,
        "CAL02_STAGE0_SUPERVISED_ARGV_SHA256": argv_sha(true_argv),
        "CAL02_STAGE0_WRAPPER_PATH": str(fake_wrapper),
        "CAL02_STAGE0_WRAPPER_SHA256": sha256(fake_wrapper),
        "CAL02_SUPERVISOR_SOURCE": str(CAL / "scripts/focus_supervisor.swift"),
    }
    checks = {
        "direct_blender_wrapper_fails_before_target": run([str(CAL / "scripts/run_blender_background.sh"), "--version"]),
        "direct_inkscape_wrapper_fails_before_target": run([str(CAL / "scripts/run_inkscape_cli.sh"), "--version"]),
        "direct_ictool_wrapper_fails_before_target": run([str(CAL / "scripts/run_ictool_headless.sh"), "--version"]),
        "standalone_verify_toolchain_fails_before_targets": run(["/usr/bin/python3", str(CAL / "scripts/verify_toolchain.py")]),
        "direct_supervisor_wrapper_fails_before_target": run([str(CAL / "scripts/run_focus_supervisor.sh"), "--log", str(ROOT / ".build/app-icon-calibration/02/logs/direct-supervisor-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"]),
        "direct_compiled_supervisor_binary_fails_before_target": run([str(SUPERVISOR_BIN), "--log", str(ROOT / ".build/app-icon-calibration/02/logs/direct-binary-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"]),
        "env_only_authorization_forgery_fails_before_target": run_expected_failure([str(CAL / "scripts/run_focus_supervisor.sh"), "--log", str(ROOT / ".build/app-icon-calibration/02/logs/env-forgery-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "Stage 0 authorization file is missing", extra_env=env_forgery),
        "import_and_mint_forgery_fails_before_target": run_expected_failure(["/usr/bin/python3", "-c", f"import sys; sys.path.insert(0, {str(CAL / 'scripts')!r}); from pathlib import Path; from stage0_authorization import create_stage0_driver_launch_binding; create_stage0_driver_launch_binding('0'*64, 'CAL02-A1', Path('/tmp/cal02-forged'), Path('/tmp/cal02-forged/log.jsonl'), [])"], "Stage 0 driver launch binding can only be created by the live reviewed driver"),
        "production_rejects_fixture_variables": run_expected_failure([str(CAL / "scripts/run_focus_supervisor.sh"), "--log", str(ROOT / ".build/app-icon-calibration/02/logs/fixture-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "production supervisor invocation rejects test-only variable", extra_env={"CAL02_SUPERVISOR_FIXTURE": "target_window"}),
        "direct_binary_production_fixture_forgery_rejected": run_expected_failure([str(SUPERVISOR_BIN), "--log", str(ROOT / ".build/app-icon-calibration/02/logs/direct-binary-fixture-negative.jsonl"), "--target", "Blender:org.blenderfoundation.blender:Blender", "--", "/usr/bin/true"], "production supervise rejects fixture variables", extra_env={"CAL02_SUPERVISOR_FIXTURE": "target_window", "CAL02_SUPERVISOR_INTERNAL_SELFTEST_ACTIVE": "1", "CAL02_SUPERVISOR_INTERNAL_SELFTEST_TOKEN": "forged"}),
    }
    failures = [name for name, result in checks.items() if not result["failed_before_target"]]
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "checks": checks,
        "target_invocations_started": False,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(OUT)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
