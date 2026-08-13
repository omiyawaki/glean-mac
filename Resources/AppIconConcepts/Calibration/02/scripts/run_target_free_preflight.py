#!/usr/bin/env python3
"""Run the reviewed target-free preflight with continuous process evidence."""

from __future__ import annotations

import argparse
import ctypes
import errno
import hashlib
import json
import os
import plistlib
import re
import subprocess
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stage0_plan import (
    DEFAULT_PLAN,
    expanded_preflight_commands,
    file_sha256,
    fixed_dag_sha256,
    load_plan,
    plan_sha256,
    preflight_commands_sha256,
)


ROOT = Path(__file__).resolve().parents[5]
BUILD_ROOT = ROOT / ".build/app-icon-calibration/02"
DEFAULT_BUNDLE_ROOT = BUILD_ROOT / "preflight-bundles"
ATTEMPT_ROOT = BUILD_ROOT / "attempts"
LOCK_ROOT = BUILD_ROOT / "locks"
APPLE_APP_TOOLS_ROOT = Path("/Users/miyawaki/tools/apple-app-tools")
PROTECTED_HEAD_PATHS = (
    "APPLE_APP_MAP.md",
    "AppleAppBlueprint.yaml",
    "Package.swift",
    "Resources/AppIcon.icon",
    "Resources/AppIconConcepts/ArchivalPacket.icon",
    "Resources/AppIconConcepts/Palettes",
    "Sources",
    "build-app.sh",
)
EXECUTABLE_CACHE: dict[str, tuple[str | None, str | None]] = {}
PROC_PIDTBSDINFO = 3


class ProcBSDInfo(ctypes.Structure):
    _fields_ = [
        ("pbi_flags", ctypes.c_uint32),
        ("pbi_status", ctypes.c_uint32),
        ("pbi_xstatus", ctypes.c_uint32),
        ("pbi_pid", ctypes.c_uint32),
        ("pbi_ppid", ctypes.c_uint32),
        ("pbi_uid", ctypes.c_uint32),
        ("pbi_gid", ctypes.c_uint32),
        ("pbi_ruid", ctypes.c_uint32),
        ("pbi_rgid", ctypes.c_uint32),
        ("pbi_svuid", ctypes.c_uint32),
        ("pbi_svgid", ctypes.c_uint32),
        ("rfu_1", ctypes.c_uint32),
        ("pbi_comm", ctypes.c_char * 16),
        ("pbi_name", ctypes.c_char * 32),
        ("pbi_nfiles", ctypes.c_uint32),
        ("pbi_pgid", ctypes.c_uint32),
        ("pbi_pjobc", ctypes.c_uint32),
        ("e_tdev", ctypes.c_uint32),
        ("e_tpgid", ctypes.c_uint32),
        ("pbi_nice", ctypes.c_int32),
        ("pbi_start_tvsec", ctypes.c_uint64),
        ("pbi_start_tvusec", ctypes.c_uint64),
    ]


LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
LIBPROC.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
LIBPROC.proc_pidinfo.restype = ctypes.c_int


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_stream(handle: Any) -> str:
    digest = hashlib.sha256()
    while True:
        chunk = handle.read(1024 * 1024)
        if not chunk:
            break
        digest.update(chunk)
    return digest.hexdigest()


def fsync_dir(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def mkdir_exclusive(parent: Path, name: str) -> Path:
    parent.mkdir(parents=True, exist_ok=True)
    if parent.is_symlink():
        raise RuntimeError(f"bundle root is a symlink: {parent}")
    parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.mkdir(name, mode=0o700, dir_fd=parent_fd)
    finally:
        os.close(parent_fd)
    fsync_dir(parent)
    return parent / name


def write_exclusive(path: Path, payload: bytes, *, mode: int = 0o600) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    fd = os.open(path, flags, mode)
    try:
        offset = 0
        while offset < len(payload):
            offset += os.write(fd, payload[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    fsync_dir(path.parent)
    return sha256_bytes(payload)


def git_bytes(*args: str) -> bytes:
    proc = subprocess.run(["/usr/bin/git", "-C", str(ROOT), *args], capture_output=True, check=True)
    return proc.stdout


def git_text(*args: str) -> str:
    return git_bytes(*args).decode("utf-8", errors="strict").strip()


def repo_git_bytes(root: Path, *args: str) -> bytes:
    proc = subprocess.run(["/usr/bin/git", "-C", str(root), *args], capture_output=True, check=True)
    return proc.stdout


def repo_git_text(root: Path, *args: str) -> str:
    return repo_git_bytes(root, *args).decode("utf-8", errors="strict").strip()


def parse_porcelain_z(raw: bytes) -> list[str]:
    if not raw:
        return []
    records = raw.split(b"\0")
    if records[-1] != b"":
        raise RuntimeError("git porcelain output is not NUL terminated")
    paths: list[str] = []
    index = 0
    while index < len(records) - 1:
        record = records[index]
        if len(record) < 4 or record[2:3] != b" ":
            raise RuntimeError("malformed git porcelain record")
        status = record[:2]
        path = record[3:].decode("utf-8", errors="strict")
        paths.append(path)
        if status[:1] in {b"R", b"C"} or status[1:] in {b"R", b"C"}:
            index += 1
            if index >= len(records) - 1:
                raise RuntimeError("rename record lacks destination")
            other_path = records[index].decode("utf-8", errors="strict")
            paths.append(other_path)
        index += 1
    return sorted(set(paths))


def hash_input(path: Path) -> dict[str, Any]:
    resolved = path.resolve(strict=True)
    if path.is_symlink() or resolved != path.absolute():
        raise RuntimeError(f"reviewed input is a symlink or alias: {path}")
    if not path.is_file():
        raise RuntimeError(f"reviewed input is not a regular file: {path}")
    relative = str(path.relative_to(ROOT))
    blob = git_text("rev-parse", f"HEAD:{relative}")
    observed_blob = git_text("hash-object", "--", relative)
    if blob != observed_blob:
        raise RuntimeError(f"reviewed input differs from HEAD: {relative}")
    return {"path": relative, "size": path.stat().st_size, "sha256": file_sha256(path), "git_blob": blob}


def external_dependency_snapshot(root: Path) -> dict[str, Any]:
    resolved = root.resolve(strict=True)
    if root.is_symlink() or resolved != root:
        raise RuntimeError(f"external dependency root is a symlink or alias: {root}")
    status_raw = repo_git_bytes(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")
    dirty_paths = parse_porcelain_z(status_raw)
    entries: list[dict[str, Any]] = []
    for relative in dirty_paths:
        path = root / relative
        if not path.exists() and not path.is_symlink():
            entries.append({"path": relative, "kind": "missing", "size": None, "sha256": None, "symlink_target": None})
            continue
        stat = path.lstat()
        if path.is_symlink():
            entries.append(
                {
                    "path": relative,
                    "kind": "symlink",
                    "size": stat.st_size,
                    "sha256": None,
                    "symlink_target": os.readlink(path),
                }
            )
        elif path.is_file():
            entries.append(
                {
                    "path": relative,
                    "kind": "file",
                    "size": stat.st_size,
                    "sha256": file_sha256(path),
                    "symlink_target": None,
                }
            )
        else:
            raise RuntimeError(f"external dependency dirty path is not a regular file, symlink, or deletion: {path}")
    payload = {
        "root": str(root),
        "head": repo_git_text(root, "rev-parse", "HEAD"),
        "tree": repo_git_text(root, "rev-parse", "HEAD^{tree}"),
        "status_porcelain_z_sha256": sha256_bytes(status_raw),
        "dirty_paths": dirty_paths,
        "dirty_entries": entries,
        "policy": "user-owned dirty checkout; read-only provenance for swift test",
    }
    payload["snapshot_sha256"] = sha256_bytes(canonical_json_bytes(payload))
    return payload


def parse_ls_tree_z(raw: bytes) -> list[dict[str, str]]:
    if raw == b"":
        return []
    records = raw.split(b"\0")
    if records[-1] != b"":
        raise RuntimeError("git ls-tree output is not NUL terminated")
    parsed: list[dict[str, str]] = []
    for record in records[:-1]:
        try:
            metadata, raw_path = record.split(b"\t", 1)
            mode, kind, object_id = metadata.decode("ascii").split(" ")
            path = raw_path.decode("utf-8", errors="strict")
        except (ValueError, UnicodeDecodeError) as error:
            raise RuntimeError("malformed git ls-tree record") from error
        if kind != "blob" or not re.fullmatch(r"[0-9a-f]{40,64}", object_id):
            raise RuntimeError(f"unsupported protected tree entry: {path!r}")
        if not re.fullmatch(r"100[67][0-9]{2}|120000", mode):
            raise RuntimeError(f"unsupported protected tree mode: {mode!r}")
        parsed.append({"mode": mode, "type": kind, "object": object_id, "path": path})
    if [row["path"] for row in parsed] != sorted(row["path"] for row in parsed):
        raise RuntimeError("protected git tree inventory is not path-sorted")
    if len({row["path"] for row in parsed}) != len(parsed):
        raise RuntimeError("protected git tree inventory contains duplicate paths")
    return parsed


def protected_input_snapshot() -> dict[str, Any]:
    tree_raw = git_bytes("ls-tree", "-r", "-z", "--full-tree", "HEAD", "--", *PROTECTED_HEAD_PATHS)
    records = parse_ls_tree_z(tree_raw)
    files: list[dict[str, Any]] = []
    for row in records:
        path = ROOT / row["path"]
        if row["mode"] == "120000" or path.is_symlink():
            raise RuntimeError(f"protected input is a symlink: {row['path']}")
        resolved = path.resolve(strict=True)
        if resolved != path.absolute() or not path.is_file():
            raise RuntimeError(f"protected input is missing, aliased, or non-regular: {row['path']}")
        observed_blob = git_text("hash-object", "--", row["path"])
        if observed_blob != row["object"]:
            raise RuntimeError(f"protected input differs from HEAD: {row['path']}")
        files.append(
            {
                "path": row["path"],
                "mode": row["mode"],
                "git_blob": row["object"],
                "size": path.stat().st_size,
                "sha256": file_sha256(path),
            }
        )
    diff_raw = git_bytes("diff", "--name-only", "-z", "HEAD", "--", *PROTECTED_HEAD_PATHS)
    if diff_raw and not diff_raw.endswith(b"\0"):
        raise RuntimeError("protected git diff output is not NUL terminated")
    diff_paths = [item.decode("utf-8", errors="strict") for item in diff_raw.split(b"\0") if item]
    payload = {
        "pathspecs": list(PROTECTED_HEAD_PATHS),
        "ls_tree_z_sha256": sha256_bytes(tree_raw),
        "tree_records": records,
        "files": files,
        "diff_name_only_z_sha256": sha256_bytes(diff_raw),
        "diff_paths": diff_paths,
    }
    payload["snapshot_sha256"] = sha256_bytes(canonical_json_bytes(payload))
    return payload


def immutable_state_snapshot(plan: dict[str, Any], plan_path: Path) -> dict[str, Any]:
    head = git_text("rev-parse", "HEAD")
    upstream = git_text("rev-parse", "@{upstream}")
    status_raw = git_bytes("status", "--porcelain=v1", "-z", "--untracked-files=all")
    dirty_paths = parse_porcelain_z(status_raw)
    if head != upstream:
        raise RuntimeError("immutable checkpoint requires HEAD to equal the pushed upstream tip")
    if dirty_paths:
        raise RuntimeError(f"immutable checkpoint requires a clean checkout: {dirty_paths}")
    reviewed_inputs = [hash_input(ROOT / relative) for relative in plan["reviewed_inputs"]]
    expected_script_paths = sorted(relative for relative in plan["reviewed_inputs"] if "/scripts/" in relative)
    observed_script_paths = sorted(
        str(path.relative_to(ROOT))
        for path in (ROOT / "Resources/AppIconConcepts/Calibration/02/scripts").rglob("*")
        if path.is_file()
    )
    if observed_script_paths != expected_script_paths:
        raise RuntimeError(
            "operative script tree differs from the exact reviewed inventory: "
            f"observed={observed_script_paths} expected={expected_script_paths}"
        )
    plan_relative = str(plan_path.relative_to(ROOT))
    reviewed_by_path = {row["path"]: row for row in reviewed_inputs}
    if reviewed_by_path.get(plan_relative, {}).get("sha256") != file_sha256(plan_path):
        raise RuntimeError("immutable checkpoint did not bind the exact fixed-DAG bytes")
    a1_namespace = snapshot_a1_namespace()
    if a1_namespace["entries"]:
        raise RuntimeError("immutable checkpoint requires an unconsumed empty CAL02-A1 attempt/lock namespace")
    state = {
        "repo": {
            "root": str(ROOT),
            "branch": git_text("branch", "--show-current"),
            "head": head,
            "tree": git_text("rev-parse", "HEAD^{tree}"),
            "upstream": upstream,
            "status_porcelain_z_sha256": sha256_bytes(status_raw),
            "dirty_paths": dirty_paths,
        },
        "plan": {
            "path": plan_relative,
            "file_sha256": file_sha256(plan_path),
            "canonical_sha256": plan_sha256(plan),
            "fixed_dag_sha256": fixed_dag_sha256(plan),
            "preflight_commands_sha256": preflight_commands_sha256(plan),
        },
        "reviewed_inputs": reviewed_inputs,
        "operative_script_paths": observed_script_paths,
        "protected_inputs": protected_input_snapshot(),
        "a1_namespace": a1_namespace,
        "apple_app_tools": external_dependency_snapshot(APPLE_APP_TOOLS_ROOT),
    }
    return state


def checkpoint_record(label: str, plan: dict[str, Any], plan_path: Path) -> dict[str, Any]:
    state = immutable_state_snapshot(plan, plan_path)
    return {
        "label": label,
        "state": state,
        "state_sha256": sha256_bytes(canonical_json_bytes(state)),
    }


def snapshot_a1_namespace() -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    namespace_paths = (
        (ATTEMPT_ROOT, sorted(ATTEMPT_ROOT.glob("CAL02-A1*")) if ATTEMPT_ROOT.exists() else []),
        (LOCK_ROOT, [LOCK_ROOT / "CAL02-A1.consumed.lock.json"]),
    )
    for root, paths in namespace_paths:
        if root.exists() and root.is_symlink():
            raise RuntimeError(f"A1 namespace root is a symlink: {root}")
        for path in paths:
            if path.exists() or path.is_symlink():
                stat = path.lstat()
                entries.append(
                    {
                        "path": str(path.relative_to(ROOT)),
                        "mode": stat.st_mode,
                        "size": stat.st_size,
                        "mtime_ns": stat.st_mtime_ns,
                        "sha256": file_sha256(path) if path.is_file() and not path.is_symlink() else None,
                    }
                )
    return {"entries": entries, "sha256": sha256_bytes(canonical_json_bytes(entries))}


def ps_rows() -> list[tuple[int, int, int, str]]:
    proc = subprocess.run(["/bin/ps", "-axo", "pid=,ppid=,pgid=,comm="], text=True, capture_output=True, check=True, timeout=2)
    rows: list[tuple[int, int, int, str]] = []
    for line in proc.stdout.splitlines():
        match = re.match(r"\s*(\d+)\s+(\d+)\s+(\d+)\s+(.*)$", line)
        if not match:
            raise RuntimeError(f"malformed ps row: {line!r}")
        rows.append((int(match[1]), int(match[2]), int(match[3]), match[4]))
    return rows


def pid_path(pid: int) -> str:
    proc = subprocess.run(["/usr/sbin/lsof", "-a", "-p", str(pid), "-d", "txt", "-Fn"], text=True, capture_output=True, timeout=2)
    candidates = [line[1:] for line in proc.stdout.splitlines() if line.startswith("n/")]
    executable_candidates = [candidate for candidate in candidates if ".app/Contents/MacOS/" in candidate or candidate.endswith(("/Blender", "/ictool", "/inkscape"))]
    if proc.returncode != 0 or not executable_candidates:
        raise RuntimeError(f"could not resolve exact executable for candidate target PID {pid}")
    return executable_candidates[0]


def bundle_identity(executable: str) -> str | None:
    if executable in EXECUTABLE_CACHE:
        return EXECUTABLE_CACHE[executable][0]
    parts = Path(executable).parts
    apps = [Path(*parts[: index + 1]) for index, part in enumerate(parts) if part.endswith(".app")]
    bundle_id: str | None = None
    if apps:
        info = apps[-1] / "Contents/Info.plist"
        try:
            with info.open("rb") as handle:
                value = plistlib.load(handle).get("CFBundleIdentifier")
            bundle_id = value if isinstance(value, str) else None
        except (OSError, plistlib.InvalidFileException):
            raise RuntimeError(f"could not resolve target bundle identity for {executable}")
    EXECUTABLE_CACHE[executable] = (bundle_id, None)
    return bundle_id


def process_kernel_identity(pid: int) -> tuple[int, int, int, int]:
    info = ProcBSDInfo()
    observed = LIBPROC.proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, ctypes.byref(info), ctypes.sizeof(info))
    if observed != ctypes.sizeof(info) or info.pbi_pid != pid:
        code = ctypes.get_errno()
        raise RuntimeError(f"could not resolve microsecond kernel identity for target PID {pid}: observed={observed} errno={code}")
    return int(info.pbi_ppid), int(info.pbi_pgid), int(info.pbi_start_tvsec), int(info.pbi_start_tvusec)


def target_snapshot(plan: dict[str, Any]) -> list[dict[str, Any]]:
    identity = plan["target_identity"]
    exact = set(identity["exact_executables"])
    bundle_ids = set(identity["bundle_ids"])
    process_names = set(identity["process_names"])
    rows: list[dict[str, Any]] = []
    for pid, ppid, pgid, comm in ps_rows():
        name = Path(comm).name
        candidate = name in process_names or any(part in comm for part in ("Blender.app/", "Inkscape.app/", "Icon Composer"))
        if not candidate:
            continue
        executable = pid_path(pid)
        observed_bundle = bundle_identity(executable)
        is_target = executable in exact or observed_bundle in bundle_ids or name in process_names
        if not is_target:
            continue
        kernel_ppid, kernel_pgid, start_seconds, start_microseconds = process_kernel_identity(pid)
        if (kernel_ppid, kernel_pgid) != (ppid, pgid):
            raise RuntimeError(f"target PID {pid} parent/group identity changed during snapshot")
        rows.append(
            {
                "pid": pid,
                "ppid": ppid,
                "pgid": pgid,
                "start_seconds": start_seconds,
                "start_microseconds": start_microseconds,
                "executable": executable,
                "bundle_id": observed_bundle,
                "process_name": name,
            }
        )
    return sorted(rows, key=lambda row: (row["pid"], row["start_seconds"], row["start_microseconds"], row["executable"]))


def snapshot_sha256(rows: list[dict[str, Any]]) -> str:
    return sha256_bytes(canonical_json_bytes(rows))


class ContinuousObserver:
    def __init__(self, plan: dict[str, Any], *, interval: float, max_gap: float) -> None:
        self.plan = plan
        self.interval = interval
        self.max_gap = max_gap
        self.stop_event = threading.Event()
        self.thread: threading.Thread | None = None
        self.baseline: list[dict[str, Any]] = []
        self.baseline_sha256 = ""
        self.samples: list[dict[str, Any]] = []
        self.failures: list[str] = []
        self._previous_start: float | None = None

    def _sample(self) -> None:
        started = time.monotonic()
        rows = target_snapshot(self.plan)
        ended = time.monotonic()
        gap = 0.0 if self._previous_start is None else started - self._previous_start
        self._previous_start = started
        row = {
            "index": len(self.samples),
            "started_monotonic": started,
            "ended_monotonic": ended,
            "sample_duration_seconds": ended - started,
            "gap_since_previous_seconds": gap,
            "observed_sha256": snapshot_sha256(rows),
            "matches_baseline": rows == self.baseline,
        }
        self.samples.append(row)
        if gap > self.max_gap:
            self.failures.append(f"sample gap exceeded {self.max_gap:.3f}s: {gap:.6f}s")
        if ended - started > self.max_gap:
            self.failures.append(f"target identity sample stalled over {self.max_gap:.3f}s: {ended - started:.6f}s")
        if rows != self.baseline:
            self.failures.append("target process baseline changed during target-free preflight")

    def _run(self) -> None:
        next_deadline = time.monotonic()
        while not self.stop_event.is_set():
            try:
                self._sample()
            except Exception as error:  # fail closed on process identity uncertainty
                self.failures.append(f"target identity sample failed closed: {error}")
                self.samples.append({"index": len(self.samples), "error": str(error)})
            next_deadline += self.interval
            self.stop_event.wait(max(0.0, next_deadline - time.monotonic()))

    def start(self) -> None:
        self.baseline = target_snapshot(self.plan)
        self.baseline_sha256 = snapshot_sha256(self.baseline)
        self.thread = threading.Thread(target=self._run, name="cal02-target-free-observer", daemon=False)
        self.thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        if self.thread is not None:
            self.thread.join(timeout=max(2.0, self.interval * 4))
            if self.thread.is_alive():
                self.failures.append("continuous observer did not stop cleanly")


def run_command(row: dict[str, Any], bundle: Path) -> dict[str, Any]:
    streams = bundle / "streams"
    stdout = streams / f"{row['id']}.stdout"
    stderr = streams / f"{row['id']}.stderr"
    started = time.monotonic()
    started_at = utc_now()
    command_environment = {key: value for key, value in os.environ.items() if not key.startswith("CAL02")}
    command_environment["PYTHONPYCACHEPREFIX"] = str(bundle / "python-cache")
    with stdout.open("xb") as out_handle, stderr.open("xb") as err_handle:
        try:
            proc = subprocess.run(
                row["argv"],
                cwd=ROOT,
                stdin=subprocess.DEVNULL,
                stdout=out_handle,
                stderr=err_handle,
                timeout=row["timeout_seconds"],
                env=command_environment,
            )
            exit_code: int | None = proc.returncode
            timed_out = False
        except subprocess.TimeoutExpired:
            exit_code = None
            timed_out = True
        out_handle.flush()
        os.fsync(out_handle.fileno())
        err_handle.flush()
        os.fsync(err_handle.fileno())
    ended = time.monotonic()
    with stdout.open("rb") as handle:
        stdout_sha = sha256_stream(handle)
    with stderr.open("rb") as handle:
        stderr_sha = sha256_stream(handle)
    outputs: list[dict[str, Any]] = []
    for raw_path in row["expected_outputs"]:
        path = Path(raw_path)
        safe = (
            path.is_absolute()
            and path.parent == bundle / "artifacts"
            and path.exists()
            and path.is_file()
            and not path.is_symlink()
        )
        outputs.append(
            {
                "path": str(path.relative_to(bundle)) if safe else raw_path,
                "safe_regular_file": safe,
                "sha256": file_sha256(path) if safe else None,
                "size": path.stat().st_size if safe else None,
            }
        )
    output_failure = any(item["safe_regular_file"] is not True or not item["sha256"] for item in outputs)
    return {
        "id": row["id"],
        "argv": row["argv"],
        "timeout_seconds": row["timeout_seconds"],
        "started_at": started_at,
        "ended_at": utc_now(),
        "duration_seconds": ended - started,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "status": "passed" if exit_code == 0 and not timed_out and not output_failure else "failed",
        "stdout": {"path": str(stdout.relative_to(bundle)), "sha256": stdout_sha, "size": stdout.stat().st_size},
        "stderr": {"path": str(stderr.relative_to(bundle)), "sha256": stderr_sha, "size": stderr.stat().st_size},
        "outputs": outputs,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--bundle-root", type=Path, default=DEFAULT_BUNDLE_ROOT)
    parser.add_argument("--nonce")
    args = parser.parse_args()

    plan_path = args.plan.resolve(strict=True)
    plan = load_plan(plan_path)
    nonce = args.nonce or uuid.uuid4().hex
    if not re.fullmatch(r"[0-9a-f]{32}", nonce):
        raise SystemExit("nonce must be exactly 32 lowercase hexadecimal characters")
    bundle = mkdir_exclusive(args.bundle_root.resolve(), f"preflight-{nonce}")
    for name in ("artifacts", "streams"):
        os.mkdir(bundle / name, mode=0o700)
    fsync_dir(bundle)
    marker_sha = write_exclusive(bundle / "RUN_NONCE", (nonce + "\n").encode("ascii"))

    plan_rel = str(plan_path.relative_to(ROOT))
    commands = expanded_preflight_commands(plan, repo_root=ROOT, bundle_dir=bundle)
    observer = ContinuousObserver(
        plan,
        interval=float(plan["preflight"]["sample_interval_seconds"]),
        max_gap=float(plan["preflight"]["max_sample_gap_seconds"]),
    )
    results: list[dict[str, Any]] = []
    checkpoints: list[dict[str, Any]] = []
    failures: list[str] = []
    started_at = utc_now()
    observer.start()
    try:
        for row in commands:
            try:
                before = checkpoint_record(f"before:{row['id']}", plan, plan_path)
                checkpoints.append(before)
            except Exception as error:
                failures.append(f"immutable checkpoint failed before {row['id']}: {error}")
                break
            try:
                result = run_command(row, bundle)
            except Exception as error:
                failures.append(f"preflight command raised before evidence completion: {row['id']}: {error}")
                try:
                    checkpoints.append(checkpoint_record(f"after:{row['id']}", plan, plan_path))
                except Exception as checkpoint_error:
                    failures.append(f"immutable checkpoint failed after {row['id']}: {checkpoint_error}")
                break
            try:
                after = checkpoint_record(f"after:{row['id']}", plan, plan_path)
                checkpoints.append(after)
                result["before_checkpoint_sha256"] = before["state_sha256"]
                result["after_checkpoint_sha256"] = after["state_sha256"]
            except Exception as error:
                failures.append(f"immutable checkpoint failed after {row['id']}: {error}")
            results.append(result)
            if result["status"] != "passed":
                break
            if observer.failures:
                break
    finally:
        observer.stop()
    ended_at = utc_now()

    final_target_snapshot: list[dict[str, Any]] | None = None
    final_target_snapshot_sha256: str | None = None
    try:
        final_target_snapshot = target_snapshot(plan)
        final_target_snapshot_sha256 = snapshot_sha256(final_target_snapshot)
        if final_target_snapshot != observer.baseline:
            failures.append("final exact target snapshot after observer stop differs from baseline")
    except Exception as error:
        failures.append(f"final exact target snapshot after observer stop failed closed: {error}")
    max_observed_gap = max((row.get("gap_since_previous_seconds", 0.0) for row in observer.samples), default=0.0)
    process_inventory_payload = {
        "schema_version": 1,
        "status": "passed" if not observer.failures and final_target_snapshot == observer.baseline else "failed",
        "sample_interval_seconds": observer.interval,
        "max_sample_gap_seconds": observer.max_gap,
        "baseline": observer.baseline,
        "baseline_sha256": observer.baseline_sha256,
        "samples": observer.samples,
        "sample_count": len(observer.samples),
        "max_observed_gap_seconds": max_observed_gap,
        "final_snapshot_after_observer_stop": final_target_snapshot,
        "final_snapshot_after_observer_stop_sha256": final_target_snapshot_sha256,
        "failures": observer.failures,
    }
    write_exclusive(
        bundle / "artifacts/target-process-inventory.json",
        canonical_json_bytes(process_inventory_payload) + b"\n",
    )
    failures.extend(observer.failures)
    try:
        checkpoints.append(checkpoint_record("before_seal", plan, plan_path))
    except Exception as error:
        failures.append(f"immutable checkpoint failed before sealing: {error}")
    if len(results) != len(commands):
        failures.append(f"preflight command coverage incomplete: {len(results)} != {len(commands)}")
    failures.extend(f"preflight command failed: {row['id']}" for row in results if row["status"] != "passed")
    expected_checkpoint_labels = [
        label
        for row in commands
        for label in (f"before:{row['id']}", f"after:{row['id']}")
    ] + ["before_seal"]
    observed_checkpoint_labels = [row["label"] for row in checkpoints]
    if observed_checkpoint_labels != expected_checkpoint_labels:
        failures.append("immutable checkpoint label/coverage mismatch")
    checkpoint_hashes = [
        {"label": row["label"], "state_sha256": row["state_sha256"]}
        for row in checkpoints
    ]
    if checkpoints and any(row["state_sha256"] != checkpoints[0]["state_sha256"] for row in checkpoints):
        failures.append("immutable repository/input/A1/dependency checkpoint changed during preflight")
    first_state = checkpoints[0]["state"] if checkpoints else None
    final_state = checkpoints[-1]["state"] if checkpoints and checkpoints[-1]["label"] == "before_seal" else None

    artifact_inventory = [
        {
            "path": str(path.relative_to(bundle)),
            "size": path.stat().st_size,
            "sha256": file_sha256(path),
        }
        for path in sorted((bundle / "artifacts").iterdir())
        if path.is_file() and not path.is_symlink()
    ]
    if len(artifact_inventory) != len(list((bundle / "artifacts").iterdir())):
        failures.append("preflight artifacts directory contains a non-regular or symlink entry")

    bundle_payload = {
        "schema_version": 1,
        "bundle_kind": "cal02-target-free-preflight-v1",
        "nonce": nonce,
        "nonce_marker_sha256": marker_sha,
        "started_at": started_at,
        "ended_at": ended_at,
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "repo": first_state["repo"] if first_state else None,
        "plan": {
            "path": plan_rel,
            "file_sha256": file_sha256(plan_path),
            "canonical_sha256": plan_sha256(plan),
            "fixed_dag_sha256": fixed_dag_sha256(plan),
            "preflight_commands_sha256": preflight_commands_sha256(plan),
        },
        "reviewed_inputs": first_state["reviewed_inputs"] if first_state else None,
        "artifact_inventory": artifact_inventory,
        "command_plan": commands,
        "commands": results,
        "immutable_checkpoints": checkpoints,
        "checkpoint_hashes": checkpoint_hashes,
        "target_observer": {
            "sample_interval_seconds": observer.interval,
            "max_sample_gap_seconds": observer.max_gap,
            "baseline": observer.baseline,
            "baseline_sha256": observer.baseline_sha256,
            "samples": observer.samples,
            "sample_count": len(observer.samples),
            "max_observed_gap_seconds": max_observed_gap,
            "final_snapshot_after_observer_stop": final_target_snapshot,
            "final_snapshot_after_observer_stop_sha256": final_target_snapshot_sha256,
            "failures": observer.failures,
        },
        "a1_namespace": {
            "before": first_state["a1_namespace"] if first_state else None,
            "after": final_state["a1_namespace"] if final_state else None,
            "unchanged": bool(first_state and final_state and first_state["a1_namespace"] == final_state["a1_namespace"]),
        },
        "external_dependencies": {
            "apple_app_tools": {
                "before": first_state["apple_app_tools"] if first_state else None,
                "after": final_state["apple_app_tools"] if final_state else None,
                "unchanged": bool(first_state and final_state and first_state["apple_app_tools"] == final_state["apple_app_tools"]),
            }
        },
        "repository_state": {
            "before": first_state["repo"] if first_state else None,
            "after": final_state["repo"] if final_state else None,
            "protected_inputs_before": first_state["protected_inputs"] if first_state else None,
            "protected_inputs_after": final_state["protected_inputs"] if final_state else None,
            "dirty_paths_before": first_state["repo"]["dirty_paths"] if first_state else None,
            "dirty_paths_after": final_state["repo"]["dirty_paths"] if final_state else None,
            "protected_diff_before": first_state["protected_inputs"]["diff_paths"] if first_state else None,
            "protected_diff_after": final_state["protected_inputs"]["diff_paths"] if final_state else None,
        },
        "production_launcher_executed": False,
    }
    bundle_json = canonical_json_bytes(bundle_payload) + b"\n"
    bundle_sha = write_exclusive(bundle / "bundle.json", bundle_json)
    seal_payload = {
        "schema_version": 1,
        "nonce": nonce,
        "bundle_json_sha256": bundle_sha,
        "status": bundle_payload["status"],
    }
    write_exclusive(bundle / "SEAL.json", canonical_json_bytes(seal_payload) + b"\n")
    print(bundle)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
