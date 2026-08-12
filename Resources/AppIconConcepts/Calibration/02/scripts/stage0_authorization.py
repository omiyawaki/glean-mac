#!/usr/bin/env python3
"""Non-mintable per-attempt target authorization for CP02 Stage 0.

`verify_cp02_stage0.py` is the only target-capable driver. This module lets
that live driver create one private authorization for one fresh attempt, then
lets target wrappers validate a single command from the driver's declared DAG
before any Blender, Inkscape, or ictool process can be supervised.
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
AUTH_DIR = ROOT / ".build/app-icon-calibration/02/authorizations"
BINDING_DIR = ROOT / ".build/app-icon-calibration/02/driver-bindings"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
STAGE0_DRIVER = CAL / "scripts/verify_cp02_stage0.py"
ALLOWED_CONTEXTS = {"Blender", "Inkscape", "Icon Composer", "verify_toolchain"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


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
        failures.append(f"authorization mint caller argv0 is not Stage 0 driver: {argv0}")
    try:
        identity = process_start_identity(os.getpid())
    except RuntimeError as exc:
        failures.append(str(exc))
        identity = ""
    if STAGE0_DRIVER.name not in identity:
        failures.append(f"authorization mint process command is not the Stage 0 driver: {identity!r}")
    return (not failures, failures)


def create_stage0_driver_launch_binding(
    static_audit_sha256: str,
    attempt_id: str,
    attempt_dir: Path,
    sentinel_log: Path,
    command_dag: list[dict[str, Any]],
) -> dict[str, str]:
    ok, failures = _process_is_live_stage0_driver()
    if not ok:
        raise RuntimeError("Stage 0 driver launch binding can only be created by the live reviewed driver: " + "; ".join(failures))
    BINDING_DIR.mkdir(parents=True, exist_ok=True)
    path = BINDING_DIR / f"{attempt_id}-{os.getpid()}-{int(time.time())}.json"
    payload = {
        "schema_version": 1,
        "binding_kind": "cp02-stage0-driver-launch-binding",
        "created_at_epoch": time.time(),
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
        "command_dag_sha256": hashlib.sha256(json.dumps(command_dag, sort_keys=True).encode("utf-8")).hexdigest(),
    }
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return {"path": str(path), "sha256": sha256(path)}


def _dag_by_id(command_dag: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(command_dag):
        command_id = row.get("id")
        if not isinstance(command_id, str) or not command_id:
            raise ValueError(f"command DAG row {index} missing id")
        if command_id in result:
            raise ValueError(f"duplicate command DAG id {command_id}")
        target = row.get("target")
        if target not in ALLOWED_CONTEXTS:
            raise ValueError(f"command DAG row {command_id} has invalid target {target!r}")
        normalized = dict(row)
        normalized["index"] = index
        result[command_id] = normalized
    return result


def create_stage0_authorization(
    static_audit_sha256: str,
    attempt_id: str,
    attempt_dir: Path,
    sentinel_log: Path,
    command_dag: list[dict[str, Any]],
    driver_binding: dict[str, str],
) -> dict[str, str]:
    binding_path = Path(driver_binding["path"])
    binding = json.loads(binding_path.read_text(encoding="utf-8"))
    expected_dag_hash = hashlib.sha256(json.dumps(command_dag, sort_keys=True).encode("utf-8")).hexdigest()
    binding_failures = []
    for key, expected in {
        "binding_kind": "cp02-stage0-driver-launch-binding",
        "attempt_id": attempt_id,
        "attempt_dir": str(attempt_dir),
        "sentinel_log": str(sentinel_log),
        "git_head": git_head(),
        "stage0_driver_pid": os.getpid(),
        "stage0_driver_start_identity": process_start_identity(os.getpid()),
        "stage0_driver_path": str(STAGE0_DRIVER),
        "stage0_driver_sha256": sha256(STAGE0_DRIVER),
        "static_audit_sha256": static_audit_sha256,
        "command_dag_sha256": expected_dag_hash,
    }.items():
        if binding.get(key) != expected:
            binding_failures.append(f"driver launch binding {key} mismatch")
    if driver_binding.get("sha256") != sha256(binding_path):
        binding_failures.append("driver launch binding hash mismatch")
    if binding_failures:
        raise RuntimeError("Stage 0 authorization launch binding failed: " + "; ".join(binding_failures))
    dag_by_id = _dag_by_id(command_dag)
    token = secrets.token_urlsafe(48)
    AUTH_DIR.mkdir(parents=True, exist_ok=True)
    path = AUTH_DIR / f"{attempt_id}-{os.getpid()}-{int(time.time())}.json"
    now = time.time()
    payload: dict[str, Any] = {
        "schema_version": 2,
        "authorization_kind": "cp02-stage0-target-run",
        "created_at_epoch": now,
        "expires_at_epoch": now + 6 * 60 * 60,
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
        "token_sha256": hashlib.sha256(token.encode("utf-8")).hexdigest(),
        "allowed_contexts": sorted(ALLOWED_CONTEXTS),
        "command_dag": command_dag,
        "command_dag_sha256": expected_dag_hash,
        "command_ids": sorted(dag_by_id),
        "driver_launch_binding_path": str(binding_path),
        "driver_launch_binding_sha256": sha256(binding_path),
    }
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return {"path": str(path), "token": token, "sha256": sha256(path)}


def _load_authorization() -> tuple[dict[str, Any] | None, list[str]]:
    failures: list[str] = []
    auth_path = os.environ.get("CAL02_STAGE0_AUTH_FILE")
    token = os.environ.get("CAL02_STAGE0_AUTH_TOKEN")
    if not auth_path or not token:
        return None, ["missing Stage 0 target authorization environment"]
    path = Path(auth_path)
    if not path.exists():
        return None, [f"Stage 0 authorization file is missing: {path}"]
    st = path.stat()
    if st.st_uid != os.getuid():
        failures.append("Stage 0 authorization owner mismatch")
    if stat.S_IMODE(st.st_mode) & 0o077:
        failures.append("Stage 0 authorization file is not mode 0600")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, failures + [f"Stage 0 authorization JSON invalid: {exc}"]
    if hashlib.sha256(token.encode("utf-8")).hexdigest() != payload.get("token_sha256"):
        failures.append("Stage 0 authorization token mismatch")
    return payload, failures


def validate_stage0_authorization(context: str, *, consume_command: bool = False) -> list[str]:
    failures: list[str] = []
    if context not in ALLOWED_CONTEXTS:
        failures.append(f"target context is not authorized by Stage 0: {context!r}")
    payload, load_failures = _load_authorization()
    failures.extend(load_failures)
    if payload is None:
        return failures
    if payload.get("authorization_kind") != "cp02-stage0-target-run":
        failures.append("Stage 0 authorization kind mismatch")
    if int(payload.get("schema_version", 0)) != 2:
        failures.append("Stage 0 authorization schema_version mismatch")
    if time.time() > float(payload.get("expires_at_epoch", 0)):
        failures.append("Stage 0 authorization expired")
    if payload.get("stage0_driver_path") != str(STAGE0_DRIVER):
        failures.append("Stage 0 authorization driver path mismatch")
    if payload.get("stage0_driver_sha256") != sha256(STAGE0_DRIVER):
        failures.append("Stage 0 authorization driver hash mismatch")
    if payload.get("git_head") != git_head():
        failures.append("Stage 0 authorization git head mismatch")
    driver_pid = payload.get("stage0_driver_pid")
    if not isinstance(driver_pid, int) or not ancestry_contains(driver_pid):
        failures.append("current process is not descended from the authorized Stage 0 driver PID")
    else:
        try:
            if payload.get("stage0_driver_start_identity") != process_start_identity(driver_pid):
                failures.append("Stage 0 driver PID start identity mismatch")
        except RuntimeError as exc:
            failures.append(str(exc))
    if payload.get("static_audit_path") != str(STATIC_AUDIT):
        failures.append("Stage 0 authorization static audit path mismatch")
    if not STATIC_AUDIT.exists():
        failures.append("static PASS artifact missing during authorization validation")
    else:
        if payload.get("static_audit_sha256") != sha256(STATIC_AUDIT):
            failures.append("Stage 0 authorization static audit hash mismatch")
        try:
            audit = json.loads(STATIC_AUDIT.read_text(encoding="utf-8"))
            if audit.get("status") != "passed":
                failures.append(f"static audit is not passed during authorization validation: {audit.get('status')!r}")
        except json.JSONDecodeError as exc:
            failures.append(f"static audit JSON invalid during authorization validation: {exc}")
    if context not in set(payload.get("allowed_contexts", [])):
        failures.append(f"context {context!r} not present in authorization allowed_contexts")
    binding_path = Path(str(payload.get("driver_launch_binding_path", "")))
    if not binding_path.exists():
        failures.append(f"Stage 0 driver launch binding missing: {binding_path}")
    else:
        if payload.get("driver_launch_binding_sha256") != sha256(binding_path):
            failures.append("Stage 0 driver launch binding hash mismatch during authorization validation")
        try:
            binding = json.loads(binding_path.read_text(encoding="utf-8"))
            for key in (
                "attempt_id",
                "attempt_dir",
                "sentinel_log",
                "git_head",
                "stage0_driver_pid",
                "stage0_driver_start_identity",
                "stage0_driver_path",
                "stage0_driver_sha256",
                "static_audit_sha256",
                "command_dag_sha256",
            ):
                if binding.get(key) != payload.get(key):
                    failures.append(f"Stage 0 driver launch binding {key} mismatch during validation")
        except json.JSONDecodeError as exc:
            failures.append(f"Stage 0 driver launch binding JSON invalid: {exc}")
    attempt_id = os.environ.get("CAL02_STAGE0_ATTEMPT_ID")
    if attempt_id != payload.get("attempt_id"):
        failures.append("Stage 0 attempt id mismatch")
    attempt_dir = Path(str(payload.get("attempt_dir", "")))
    sentinel_log = Path(str(payload.get("sentinel_log", "")))
    if os.environ.get("CAL02_SENTINEL_LOG") != str(sentinel_log):
        failures.append("Stage 0 sentinel log path mismatch")
    if not attempt_dir.exists():
        failures.append(f"Stage 0 attempt directory missing: {attempt_dir}")
    if consume_command:
        command_id = os.environ.get("CAL02_STAGE0_COMMAND_ID")
        if not command_id:
            failures.append("missing Stage 0 command id for target invocation")
        dag_by_id = {row.get("id"): row for row in payload.get("command_dag", []) if isinstance(row, dict)}
        row = dag_by_id.get(command_id)
        if row is None:
            failures.append(f"Stage 0 command id not present in DAG: {command_id!r}")
        else:
            if row.get("target") != context:
                failures.append(f"Stage 0 command target mismatch: {row.get('target')!r} != {context!r}")
            command_index = os.environ.get("CAL02_STAGE0_COMMAND_INDEX")
            if command_index is None:
                failures.append("missing Stage 0 command index for target invocation")
            else:
                try:
                    if int(command_index) != int(row.get("index", -1)):
                        failures.append(f"Stage 0 command index mismatch for {command_id}")
                except ValueError:
                    failures.append(f"Stage 0 command index is not an integer for {command_id}: {command_index!r}")
            argv_json = os.environ.get("CAL02_STAGE0_COMMAND_ARGV_SHA256", "")
            expected_argv = row.get("argv", [])
            expected_sha = hashlib.sha256(json.dumps(expected_argv, sort_keys=True).encode("utf-8")).hexdigest()
            if not argv_json:
                failures.append(f"missing Stage 0 command argv hash for {command_id}")
            elif argv_json != expected_sha:
                failures.append(f"Stage 0 command argv hash mismatch for {command_id}")
            if "supervised_argv" in row:
                supervised_sha = os.environ.get("CAL02_STAGE0_SUPERVISED_ARGV_SHA256", "")
                expected_supervised_sha = hashlib.sha256(
                    json.dumps(row["supervised_argv"], sort_keys=True).encode("utf-8")
                ).hexdigest()
                if not supervised_sha:
                    failures.append(f"missing Stage 0 supervised argv hash for {command_id}")
                elif supervised_sha != expected_supervised_sha:
                    failures.append(f"Stage 0 supervised argv hash mismatch for {command_id}")
                wrapper_path = os.environ.get("CAL02_STAGE0_WRAPPER_PATH", "")
                wrapper_sha = os.environ.get("CAL02_STAGE0_WRAPPER_SHA256", "")
                if wrapper_path != str(row.get("wrapper_path", "")):
                    failures.append(f"Stage 0 wrapper path mismatch for {command_id}")
                if wrapper_sha != str(row.get("wrapper_sha256", "")):
                    failures.append(f"Stage 0 wrapper hash mismatch for {command_id}")
                if wrapper_path and Path(wrapper_path).exists() and wrapper_sha != sha256(Path(wrapper_path)):
                    failures.append(f"Stage 0 wrapper current hash mismatch for {command_id}")
            used_dir = attempt_dir / ".command-use"
            used_dir.mkdir(parents=True, exist_ok=True)
            used_marker = used_dir / f"{command_id}.used"
            if not failures:
                try:
                    fd = os.open(used_marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    with os.fdopen(fd, "w", encoding="utf-8") as handle:
                        handle.write(json.dumps({
                            "used_at_epoch": time.time(),
                            "pid": os.getpid(),
                            "context": context,
                            "command_id": command_id,
                            "command_index": row.get("index"),
                            "wrapper_path": row.get("wrapper_path"),
                            "supervised_argv_sha256": row.get("supervised_argv_sha256"),
                        }, sort_keys=True) + "\n")
                except FileExistsError:
                    failures.append(f"Stage 0 command id already consumed: {command_id}")
    return failures
