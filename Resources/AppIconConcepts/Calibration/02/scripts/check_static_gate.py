#!/usr/bin/env python3
"""Fail-closed CP02 target-launch gate.

This checker is intentionally small and dependency-free. Target wrappers call it
immediately before any Blender, Inkscape, or ictool process can be spawned.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from stage0_authorization import validate_stage0_authorization


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
SCRIPTS = CAL / "scripts"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
SUPERVISOR_BIN = ROOT / ".build/app-icon-calibration/02/bin/focus_supervisor"
REVIEWED_SUPERVISOR_HASH = CAL / "review/focus-supervisor.sha256"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def script_hashes() -> dict[str, str]:
    return {
        str(path.relative_to(ROOT)): sha256(path)
        for path in sorted(SCRIPTS.iterdir())
        if path.is_file()
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", required=True)
    parser.add_argument("--consume-command", action="store_true")
    args = parser.parse_args()

    failures: list[str] = []
    failures.extend(validate_stage0_authorization(args.target, consume_command=args.consume_command))
    if not STATIC_AUDIT.exists():
        failures.append(f"missing static PASS artifact: {STATIC_AUDIT}")
        audit: dict = {}
    else:
        audit = json.loads(STATIC_AUDIT.read_text(encoding="utf-8"))
        if audit.get("status") != "passed":
            failures.append(f"static audit is not passed: {audit.get('status')!r}")
    if not SUPERVISOR_BIN.exists():
        failures.append(f"missing reviewed supervisor binary: {SUPERVISOR_BIN}")
        supervisor_hash = None
    else:
        supervisor_hash = sha256(SUPERVISOR_BIN)
    if not REVIEWED_SUPERVISOR_HASH.exists():
        failures.append(f"missing committed reviewed supervisor hash: {REVIEWED_SUPERVISOR_HASH}")
        expected_review_hash = None
    else:
        expected_review_hash = REVIEWED_SUPERVISOR_HASH.read_text(encoding="utf-8").strip().split()[0]
    if supervisor_hash and expected_review_hash and supervisor_hash != expected_review_hash:
        failures.append("reviewed supervisor binary hash does not match committed hash file")
    if audit:
        if audit.get("operative_script_sha256") != script_hashes():
            failures.append("operative script SHA-256s differ from static PASS artifact")
        compiled = audit.get("compiled_supervisor", {})
        if compiled.get("path") != str(SUPERVISOR_BIN):
            failures.append(f"static PASS supervisor path mismatch: {compiled.get('path')!r}")
        if supervisor_hash and compiled.get("sha256") != supervisor_hash:
            failures.append("static PASS supervisor SHA-256 differs from current binary")
        self_test = compiled.get("self_test", {})
        if self_test.get("status") != "passed":
            failures.append("static PASS does not bind a passing native supervisor self-test")
        if supervisor_hash and self_test.get("binary_sha256") != supervisor_hash:
            failures.append("self-test binary hash differs from current supervisor binary")
        coverage = audit.get("sentinel_self_test_coverage", {})
        if coverage.get("status") != "passed":
            failures.append("static PASS does not bind complete sentinel self-test coverage")
    if failures:
        print(json.dumps({"status": "failed", "target": args.target, "failures": failures}, indent=2, sort_keys=True))
        return 98
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
