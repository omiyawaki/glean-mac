#!/usr/bin/env python3
"""Read-only CP02 static PASS checker.

This script never grants target authority. It verifies that the reviewed native
launcher, static audit, frozen proof, and raw target-free evidence still match
the committed content manifest. Production target execution is possible only
through the native `cal02_stage0_launcher` fixed DAG after parent approval.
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
CONTENT_MANIFEST = CAL / "review/native-stage0-content-manifest.json"
REPAIR_MANIFEST = CAL / "review/static-repair-manifest.json"
FROZEN_PROOF_MANIFEST = CAL / "review/frozen-proof-manifest.json"
PRODUCTION_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher"
TEST_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest"
PRODUCTION_HASH_FILE = CAL / "review/stage0-launcher.sha256"
TEST_HASH_FILE = CAL / "review/stage0-launcher-selftest.sha256"
SELFTEST_JSON = ROOT / ".build/app-icon-calibration/02/logs/native-launcher-selftest.json"
NEGATIVE_REPORT = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"
PROCESS_INVENTORY = ROOT / ".build/app-icon-calibration/02/logs/target-free-process-inventory.json"
STATUS_MD = CAL / "STATUS.md"
WORKFLOW_LOG = ROOT / "Resources/AppIconConcepts/ICON_DESIGN_WORKFLOW.md"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def script_hashes() -> dict[str, str]:
    return {
        str(path.relative_to(ROOT)): sha256(path)
        for path in sorted(SCRIPTS.iterdir())
        if path.is_file()
    }


def require_path_hash(manifest: dict, key: str, path: Path, failures: list[str]) -> None:
    expected = manifest.get("evidence_sha256", {}).get(key) or manifest.get(key)
    if not path.exists():
        failures.append(f"missing evidence path for {key}: {path}")
        return
    current = sha256(path)
    if expected != current:
        failures.append(f"hash drift for {key}: {expected!r} != {current!r}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="static")
    args = parser.parse_args()
    failures: list[str] = []

    for path in (STATIC_AUDIT, CONTENT_MANIFEST, REPAIR_MANIFEST, PRODUCTION_LAUNCHER, TEST_LAUNCHER, PRODUCTION_HASH_FILE, TEST_HASH_FILE):
        if not path.exists():
            failures.append(f"missing required gate artifact: {path}")

    audit = read_json(STATIC_AUDIT) if STATIC_AUDIT.exists() else {}
    content = read_json(CONTENT_MANIFEST) if CONTENT_MANIFEST.exists() else {}
    repair = read_json(REPAIR_MANIFEST) if REPAIR_MANIFEST.exists() else {}
    selftest = read_json(SELFTEST_JSON) if SELFTEST_JSON.exists() else {}
    negative = read_json(NEGATIVE_REPORT) if NEGATIVE_REPORT.exists() else {}
    inventory = read_json(PROCESS_INVENTORY) if PROCESS_INVENTORY.exists() else {}

    if audit and audit.get("status") != "passed":
        failures.append(f"static audit is not passed: {audit.get('status')!r}")
    if content and content.get("status") != "AUDIT_READY":
        failures.append(f"native content manifest is not AUDIT_READY: {content.get('status')!r}")
    if repair and repair.get("status") != "AUDIT_READY":
        failures.append(f"repair manifest is not AUDIT_READY: {repair.get('status')!r}")
    if selftest and selftest.get("status") != "passed":
        failures.append("native launcher self-test did not pass")
    if negative and negative.get("status") != "passed":
        failures.append("negative gate report did not pass")
    if inventory and inventory.get("status") != "passed":
        failures.append("target-free process inventory did not pass")

    if audit and audit.get("operative_script_sha256") != script_hashes():
        failures.append("operative script hashes differ from static audit")

    if content:
        require_path_hash(content, "production_launcher_source_sha256", CAL / "scripts/stage0_launcher.swift", failures)
        require_path_hash(content, "production_launcher_binary_sha256", PRODUCTION_LAUNCHER, failures)
        require_path_hash(content, "test_launcher_binary_sha256", TEST_LAUNCHER, failures)
        require_path_hash(content, "static_audit_sha256", STATIC_AUDIT, failures)
        require_path_hash(content, "frozen_proof_manifest_sha256", FROZEN_PROOF_MANIFEST, failures)
        require_path_hash(content, "static_negative_report_sha256", NEGATIVE_REPORT, failures)
        require_path_hash(content, "native_selftest_json_sha256", SELFTEST_JSON, failures)
        if selftest and content.get("frozen_dag_sha256") != selftest.get("checks", {}).get("frozen_dag_hash"):
            failures.append("frozen native DAG hash differs from self-test plan parse")

    if repair:
        ev = repair.get("evidence_sha256", {})
        expected_files = {
            "native_launcher_source": CAL / "scripts/stage0_launcher.swift",
            "native_launcher_binary": PRODUCTION_LAUNCHER,
            "native_launcher_selftest_binary": TEST_LAUNCHER,
            "native_launcher_selftest_json": SELFTEST_JSON,
            "static_gate_negative_json": NEGATIVE_REPORT,
            "process_inventory": PROCESS_INVENTORY,
            "frozen_proof_manifest": FROZEN_PROOF_MANIFEST,
            "static_audit": STATIC_AUDIT,
            "status_md": STATUS_MD,
            "icon_design_workflow": WORKFLOW_LOG,
        }
        for key, path in expected_files.items():
            if not path.exists():
                failures.append(f"repair manifest evidence path missing for {key}: {path}")
            elif ev.get(key) != sha256(path):
                failures.append(f"repair manifest hash drift for {key}")

    if failures:
        print(json.dumps({"status": "failed", "target": args.target, "authority_granted": False, "failures": failures}, indent=2, sort_keys=True))
        return 98
    print(json.dumps({"status": "passed", "target": args.target, "authority_granted": False}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
