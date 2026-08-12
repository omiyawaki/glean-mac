#!/usr/bin/env python3
"""Read-only CP02 static PASS checker.

This script never grants target authority. It only verifies that the committed
static audit, script hashes, and reviewed supervisor binary still line up.
Production target authority is consumed by the compiled Swift supervisor from
an inherited FD capability issued by `verify_cp02_stage0.py`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
SCRIPTS = CAL / "scripts"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
SUPERVISOR_BIN = ROOT / ".build/app-icon-calibration/02/bin/focus_supervisor"
REVIEWED_SUPERVISOR_HASH = CAL / "review/focus-supervisor.sha256"
REPAIR_MANIFEST = CAL / "review/static-repair-manifest.json"
STATUS_MD = CAL / "STATUS.md"
WORKFLOW_LOG = ROOT / "Resources/AppIconConcepts/ICON_DESIGN_WORKFLOW.md"
FROZEN_PROOF_MANIFEST = CAL / "review/frozen-proof-manifest.json"
PROCESS_INVENTORY = ROOT / ".build/app-icon-calibration/02/logs/target-free-process-inventory.json"
NEGATIVE_REPORT = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"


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


def require_manifest_hash(manifest: dict, evidence_key: str, path: Path, failures: list[str]) -> None:
    if not path.exists():
        failures.append(f"missing evidence file for manifest key {evidence_key}: {path}")
        return
    expected = manifest.get("evidence_sha256", {}).get(evidence_key)
    current = sha256(path)
    if expected != current:
        failures.append(f"repair manifest hash drift for {evidence_key}: {expected!r} != {current!r}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="static")
    args = parser.parse_args()

    failures: list[str] = []
    if not STATIC_AUDIT.exists():
        failures.append(f"missing static PASS artifact: {STATIC_AUDIT}")
        audit: dict = {}
    else:
        audit = json.loads(STATIC_AUDIT.read_text(encoding="utf-8"))
        if audit.get("status") != "passed":
            failures.append(f"static audit is not passed: {audit.get('status')!r}")
    supervisor_hash = sha256(SUPERVISOR_BIN) if SUPERVISOR_BIN.exists() else None
    if supervisor_hash is None:
        failures.append(f"missing reviewed supervisor binary: {SUPERVISOR_BIN}")
    expected_review_hash = REVIEWED_SUPERVISOR_HASH.read_text(encoding="utf-8").strip().split()[0] if REVIEWED_SUPERVISOR_HASH.exists() else None
    if expected_review_hash is None:
        failures.append(f"missing committed reviewed supervisor hash: {REVIEWED_SUPERVISOR_HASH}")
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
        evidence_manifest = audit.get("evidence_manifest", {})
        if evidence_manifest.get("status") != "AUDIT_READY":
            failures.append("static PASS does not bind an AUDIT_READY evidence manifest")
        if evidence_manifest.get("path") != str(REPAIR_MANIFEST):
            failures.append(f"static PASS evidence manifest path mismatch: {evidence_manifest.get('path')!r}")
    if not REPAIR_MANIFEST.exists():
        failures.append(f"missing repair/evidence manifest: {REPAIR_MANIFEST}")
    else:
        manifest = json.loads(REPAIR_MANIFEST.read_text(encoding="utf-8"))
        if manifest.get("status") != "AUDIT_READY":
            failures.append(f"repair manifest status is not AUDIT_READY: {manifest.get('status')!r}")
        if manifest.get("stage0_target_entrypoint") != "Resources/AppIconConcepts/Calibration/02/scripts/verify_cp02_stage0.py":
            failures.append("repair manifest does not bind the sole Stage 0 target entrypoint")
        require_manifest_hash(manifest, "supervisor_binary", SUPERVISOR_BIN, failures)
        require_manifest_hash(manifest, "reviewed_supervisor_hash_file", REVIEWED_SUPERVISOR_HASH, failures)
        require_manifest_hash(manifest, "static_audit", STATIC_AUDIT, failures)
        require_manifest_hash(manifest, "frozen_proof_manifest", FROZEN_PROOF_MANIFEST, failures)
        require_manifest_hash(manifest, "process_inventory", PROCESS_INVENTORY, failures)
        require_manifest_hash(manifest, "static_gate_negative_json", NEGATIVE_REPORT, failures)
        require_manifest_hash(manifest, "status_md", STATUS_MD, failures)
        require_manifest_hash(manifest, "icon_design_workflow", WORKFLOW_LOG, failures)
    if failures:
        print(json.dumps({"status": "failed", "target": args.target, "authority_granted": False, "failures": failures}, indent=2, sort_keys=True))
        return 98
    print(json.dumps({"status": "passed", "target": args.target, "authority_granted": False}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
