#!/usr/bin/env python3
"""Inherited-FD Stage 0 target authorization for CP02.

The only target-capable production path is:

    verify_cp02_stage0.py -> focus_supervisor --auth-fd <fd> -> target

Authority is never represented by a mutable file or environment token. The
driver writes one immutable JSON capability to a private inherited pipe for one
declared DAG row. The compiled supervisor consumes that FD before it can spawn a
target process and records only non-secret hashes in evidence.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
STAGE0_DRIVER = CAL / "scripts/verify_cp02_stage0.py"
SUPERVISOR_SOURCE = CAL / "scripts/focus_supervisor.swift"
SUPERVISOR_BIN = ROOT / ".build/app-icon-calibration/02/bin/focus_supervisor"
SUPERVISOR_REVIEW_HASH = CAL / "review/focus-supervisor.sha256"
TOOLCHAIN_RESULTS_ENV = "CAL02_STAGE0_TOOLCHAIN_RESULTS"
TARGET_CONTEXTS = {"Blender", "Inkscape", "Icon Composer"}
NON_TARGET_CONTEXTS = {"verify_toolchain"}
ALLOWED_CONTEXTS = TARGET_CONTEXTS | NON_TARGET_CONTEXTS
AUTH_ENV_PREFIXES = ("CAL02_STAGE0_AUTH", "CAL02_STAGE0_COMMAND", "CAL02_STAGE0_SUPERVISED", "CAL02_STAGE0_WRAPPER")
FIXTURE_ENV_PREFIXES = ("CAL02_SUPERVISOR_FIXTURE", "CAL02_SUPERVISOR_SELFTEST")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_json(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def git_head() -> str:
    return subprocess.check_output(["/usr/bin/git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()


def process_start_identity(pid: int) -> str:
    proc = subprocess.run(
        ["/bin/ps", "-o", "pid=,ppid=,lstart=,command=", "-p", str(pid)],
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"could not read process start identity for pid {pid}")
    return " ".join(proc.stdout.split())


def parent_pid(pid: int) -> int | None:
    proc = subprocess.run(["/bin/ps", "-o", "ppid=", "-p", str(pid)], text=True, capture_output=True)
    if proc.returncode != 0:
        return None
    value = proc.stdout.strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def ancestry_contains(expected_pid: int, start_pid: int | None = None) -> bool:
    pid = start_pid or os.getppid()
    seen: set[int] = set()
    for _ in range(64):
        if pid <= 1 or pid in seen:
            return False
        if pid == expected_pid:
            return True
        seen.add(pid)
        next_pid = parent_pid(pid)
        if next_pid is None:
            return False
        pid = next_pid
    return False


def _process_is_live_stage0_driver() -> tuple[bool, list[str]]:
    failures: list[str] = []
    argv0 = Path(sys.argv[0]).resolve() if sys.argv and sys.argv[0] else None
    if argv0 != STAGE0_DRIVER:
        failures.append(f"capability issuer caller argv0 is not Stage 0 driver: {argv0}")
    try:
        identity = process_start_identity(os.getpid())
    except RuntimeError as exc:
        failures.append(str(exc))
        identity = ""
    if str(STAGE0_DRIVER) not in identity and STAGE0_DRIVER.name not in identity:
        failures.append(f"capability issuer process command is not the Stage 0 driver: {identity!r}")
    if sha256(STAGE0_DRIVER) == "":
        failures.append("Stage 0 driver hash unavailable")
    return (not failures, failures)


def ensure_live_stage0_driver() -> None:
    ok, failures = _process_is_live_stage0_driver()
    if not ok:
        raise RuntimeError("Stage 0 inherited-FD capability can only be issued by the live reviewed driver: " + "; ".join(failures))


def read_static_audit_gate() -> tuple[dict[str, Any], list[str]]:
    failures: list[str] = []
    if not STATIC_AUDIT.exists():
        return {}, [f"missing static PASS artifact: {STATIC_AUDIT}"]
    try:
        audit = json.loads(STATIC_AUDIT.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return {}, [f"static PASS artifact JSON invalid: {exc}"]
    if audit.get("status") != "passed":
        failures.append(f"static audit is not passed: {audit.get('status')!r}")
    return audit, failures


def command_dag_sha256(command_dag: list[dict[str, Any]]) -> str:
    return sha256_json(command_dag)


def normalized_command_row(row: dict[str, Any]) -> dict[str, Any]:
    command_id = row.get("id")
    if not isinstance(command_id, str) or not command_id:
        raise ValueError("command row missing id")
    target = row.get("target")
    if target not in ALLOWED_CONTEXTS:
        raise ValueError(f"command row {command_id} has invalid target {target!r}")
    index = row.get("index")
    if not isinstance(index, int):
        raise ValueError(f"command row {command_id} missing integer index")
    supervised = row.get("supervised_argv")
    if target in TARGET_CONTEXTS and (not isinstance(supervised, list) or not supervised):
        raise ValueError(f"target command row {command_id} missing supervised_argv")
    return {
        "id": command_id,
        "index": index,
        "target": target,
        "argv": list(row.get("argv", [])),
        "supervised_argv": list(supervised or row.get("argv", [])),
        "timeout": int(row.get("timeout", 180)),
        "argv_sha256": sha256_json(list(row.get("argv", []))),
        "supervised_argv_sha256": sha256_json(list(supervised or row.get("argv", []))),
    }


def validate_command_dag(command_dag: list[dict[str, Any]]) -> list[str]:
    failures: list[str] = []
    seen_ids: set[str] = set()
    seen_indices: set[int] = set()
    for expected_index, row in enumerate(command_dag):
        try:
            normalized = normalized_command_row(row)
        except ValueError as exc:
            failures.append(str(exc))
            continue
        if normalized["index"] != expected_index:
            failures.append(f"command {normalized['id']} index {normalized['index']} != declaration order {expected_index}")
        if normalized["id"] in seen_ids:
            failures.append(f"duplicate command id {normalized['id']}")
        seen_ids.add(normalized["id"])
        if normalized["index"] in seen_indices:
            failures.append(f"duplicate command index {normalized['index']}")
        seen_indices.add(normalized["index"])
    return failures


def create_command_capability_fd(
    *,
    static_audit_sha256: str,
    attempt_id: str,
    attempt_dir: Path,
    sentinel_log: Path,
    command_dag: list[dict[str, Any]],
    row: dict[str, Any],
) -> tuple[int, dict[str, Any]]:
    """Return a read FD containing one command capability and public evidence."""

    ensure_live_stage0_driver()
    dag_failures = validate_command_dag(command_dag)
    if dag_failures:
        raise RuntimeError("Stage 0 command DAG invalid: " + "; ".join(dag_failures))
    normalized = normalized_command_row(row)
    if normalized["target"] not in TARGET_CONTEXTS:
        raise RuntimeError(f"command {normalized['id']} is not a target-capable command")
    if not attempt_dir.exists():
        raise RuntimeError(f"attempt directory missing for capability: {attempt_dir}")
    if not sentinel_log.exists():
        raise RuntimeError(f"O_EXCL sentinel log missing for capability: {sentinel_log}")
    st = sentinel_log.stat()
    if stat.S_IMODE(st.st_mode) & 0o077:
        raise RuntimeError(f"sentinel log is not private: {sentinel_log}")
    audit, audit_failures = read_static_audit_gate()
    if audit_failures:
        raise RuntimeError("static PASS gate failed before capability issue: " + "; ".join(audit_failures))
    if static_audit_sha256 != sha256(STATIC_AUDIT):
        raise RuntimeError("static audit hash mismatch before capability issue")
    current_supervisor_hash = sha256(SUPERVISOR_BIN)
    review_hash = SUPERVISOR_REVIEW_HASH.read_text(encoding="utf-8").strip().split()[0] if SUPERVISOR_REVIEW_HASH.exists() else ""
    if not current_supervisor_hash or current_supervisor_hash != review_hash:
        raise RuntimeError("reviewed supervisor binary hash mismatch before capability issue")
    payload: dict[str, Any] = {
        "schema_version": 3,
        "authorization_kind": "cp02-stage0-inherited-fd-command",
        "created_at_epoch": time.time(),
        "expires_at_epoch": time.time() + 30.0,
        "capability_nonce_sha256": hashlib.sha256(secrets.token_bytes(48)).hexdigest(),
        "attempt_id": attempt_id,
        "attempt_dir": str(attempt_dir),
        "sentinel_log": str(sentinel_log),
        "git_head": git_head(),
        "stage0_driver_pid": os.getpid(),
        "stage0_driver_start_identity": process_start_identity(os.getpid()),
        "stage0_driver_path": str(STAGE0_DRIVER),
        "stage0_driver_sha256": sha256(STAGE0_DRIVER),
        "static_audit_path": str(STATIC_AUDIT),
        "static_audit_sha256": static_audit_sha256,
        "supervisor_source_path": str(SUPERVISOR_SOURCE),
        "supervisor_source_sha256": sha256(SUPERVISOR_SOURCE),
        "supervisor_binary_path": str(SUPERVISOR_BIN),
        "supervisor_binary_sha256": current_supervisor_hash,
        "reviewed_supervisor_hash_file": str(SUPERVISOR_REVIEW_HASH),
        "reviewed_supervisor_hash_file_sha256": sha256(SUPERVISOR_REVIEW_HASH),
        "command_dag": command_dag,
        "command_dag_sha256": command_dag_sha256(command_dag),
        "command": normalized,
        "minimum_per_command_proof": {
            "attempt_id": attempt_id,
            "command_id": normalized["id"],
            "command_index": normalized["index"],
            "target": normalized["target"],
            "supervised_argv_sha256": normalized["supervised_argv_sha256"],
            "sentinel_log": str(sentinel_log),
        },
        "static_audit_status": audit.get("status"),
    }
    payload["payload_sha256"] = sha256_json({key: value for key, value in payload.items() if key != "payload_sha256"})
    read_fd, write_fd = os.pipe()
    os.set_inheritable(read_fd, True)
    os.set_inheritable(write_fd, False)
    data = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    with os.fdopen(write_fd, "wb", closefd=True) as handle:
        handle.write(data)
    evidence = {
        "schema_version": 1,
        "authority_channel": "inherited-fd-json-pipe",
        "mutable_file_is_authority": False,
        "capability_payload_sha256": payload["payload_sha256"],
        "attempt_id": attempt_id,
        "attempt_dir": str(attempt_dir),
        "sentinel_log": str(sentinel_log),
        "command_id": normalized["id"],
        "command_index": normalized["index"],
        "target": normalized["target"],
        "command_dag_sha256": payload["command_dag_sha256"],
        "supervised_argv_sha256": normalized["supervised_argv_sha256"],
        "expires_at_epoch": payload["expires_at_epoch"],
    }
    return read_fd, evidence


def create_stage0_driver_launch_binding(*_args: Any, **_kwargs: Any) -> dict[str, str]:
    raise RuntimeError("legacy file/env Stage 0 launch bindings are disabled; use inherited-FD command capabilities")


def create_stage0_authorization(*_args: Any, **_kwargs: Any) -> dict[str, str]:
    raise RuntimeError("legacy file/env Stage 0 authorization minting is disabled; use inherited-FD command capabilities")


def validate_stage0_authorization(*_args: Any, **_kwargs: Any) -> list[str]:
    return ["legacy file/env Stage 0 authorization validation is disabled; target authority must arrive through an inherited FD"]


def validate_pure_toolchain_context(results_path: Path) -> list[str]:
    """Fail closed for standalone verify_toolchain while remaining target-free."""

    failures: list[str] = []
    if os.environ.get(TOOLCHAIN_RESULTS_ENV) != str(results_path):
        failures.append("verify_toolchain missing driver-issued target-results path")
    if not results_path.exists():
        failures.append(f"verify_toolchain target-results JSON is missing: {results_path}")
        return failures
    try:
        payload = json.loads(results_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        failures.append(f"verify_toolchain target-results JSON invalid: {exc}")
        return failures
    if payload.get("schema_version") != 1:
        failures.append("verify_toolchain target-results schema mismatch")
    if payload.get("producer") != "verify_cp02_stage0.py":
        failures.append("verify_toolchain target-results producer mismatch")
    driver_pid = payload.get("stage0_driver_pid")
    if not isinstance(driver_pid, int) or driver_pid != os.getppid():
        failures.append("verify_toolchain is not a direct child of the Stage 0 driver")
    else:
        try:
            if payload.get("stage0_driver_start_identity") != process_start_identity(driver_pid):
                failures.append("verify_toolchain driver start identity mismatch")
        except RuntimeError as exc:
            failures.append(str(exc))
    if payload.get("stage0_driver_path") != str(STAGE0_DRIVER):
        failures.append("verify_toolchain driver path mismatch")
    if payload.get("stage0_driver_sha256") != sha256(STAGE0_DRIVER):
        failures.append("verify_toolchain driver hash mismatch")
    if payload.get("git_head") != git_head():
        failures.append("verify_toolchain git head mismatch")
    if payload.get("static_audit_sha256") != sha256(STATIC_AUDIT):
        failures.append("verify_toolchain static audit hash mismatch")
    if payload.get("target_invocations_started") is not True:
        failures.append("verify_toolchain results do not show supervised target collection")
    return failures
