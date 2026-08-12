#!/usr/bin/env python3
"""Per-run target authorization for CP02 Stage 0.

Only verify_cp02_stage0.py may mint an authorization. Target wrappers validate
that token against the current Stage 0 process ancestry before any target
executable can start.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import stat
import subprocess
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
AUTH_DIR = ROOT / ".build/app-icon-calibration/02/authorizations"
STATIC_AUDIT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
STAGE0_DRIVER = CAL / "scripts/verify_cp02_stage0.py"
ALLOWED_CONTEXTS = {"Blender", "Inkscape", "Icon Composer", "verify_toolchain"}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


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


def create_stage0_authorization(static_audit_sha256: str, run_id: str) -> dict[str, str]:
    token = secrets.token_urlsafe(48)
    AUTH_DIR.mkdir(parents=True, exist_ok=True)
    path = AUTH_DIR / f"{run_id}-{os.getpid()}-{int(time.time())}.json"
    payload = {
        "schema_version": 1,
        "authorization_kind": "cp02-stage0-target-run",
        "created_at_epoch": time.time(),
        "expires_at_epoch": time.time() + 6 * 60 * 60,
        "run_id": run_id,
        "stage0_driver_pid": os.getpid(),
        "stage0_driver_path": str(STAGE0_DRIVER),
        "stage0_driver_sha256": sha256(STAGE0_DRIVER),
        "static_audit_path": str(STATIC_AUDIT),
        "static_audit_sha256": static_audit_sha256,
        "token_sha256": hashlib.sha256(token.encode("utf-8")).hexdigest(),
        "allowed_contexts": sorted(ALLOWED_CONTEXTS),
    }
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return {
        "path": str(path),
        "token": token,
        "sha256": sha256(path),
    }


def validate_stage0_authorization(context: str) -> list[str]:
    failures: list[str] = []
    if context not in ALLOWED_CONTEXTS:
        failures.append(f"target context is not authorized by Stage 0: {context!r}")
    auth_path = os.environ.get("CAL02_STAGE0_AUTH_FILE")
    token = os.environ.get("CAL02_STAGE0_AUTH_TOKEN")
    if not auth_path or not token:
        return failures + ["missing Stage 0 target authorization environment"]
    path = Path(auth_path)
    if not path.exists():
        return failures + [f"Stage 0 authorization file is missing: {path}"]
    st = path.stat()
    if st.st_uid != os.getuid():
        failures.append("Stage 0 authorization owner mismatch")
    if stat.S_IMODE(st.st_mode) & 0o077:
        failures.append("Stage 0 authorization file is not mode 0600")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return failures + [f"Stage 0 authorization JSON invalid: {exc}"]
    if payload.get("authorization_kind") != "cp02-stage0-target-run":
        failures.append("Stage 0 authorization kind mismatch")
    if hashlib.sha256(token.encode("utf-8")).hexdigest() != payload.get("token_sha256"):
        failures.append("Stage 0 authorization token mismatch")
    if time.time() > float(payload.get("expires_at_epoch", 0)):
        failures.append("Stage 0 authorization expired")
    if payload.get("stage0_driver_path") != str(STAGE0_DRIVER):
        failures.append("Stage 0 authorization driver path mismatch")
    if payload.get("stage0_driver_sha256") != sha256(STAGE0_DRIVER):
        failures.append("Stage 0 authorization driver hash mismatch")
    driver_pid = payload.get("stage0_driver_pid")
    if not isinstance(driver_pid, int) or not ancestry_contains(driver_pid):
        failures.append("current process is not descended from the authorized Stage 0 driver PID")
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
    return failures
