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
import stat
import subprocess
import sys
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
PROC_PIDTBSDINFO = 3
PROC_PIDREGIONPATHINFO = 8
PROC_PIDPATHINFO_MAXSIZE = 4096
MAXPATHLEN = 1024
VM_PROT_EXECUTE = 0x04
TASK_AUDIT_TOKEN = 15
KERN_SUCCESS = 0
MACH_PORT_NULL = 0
MAX_EXECUTABLE_REGION_COUNT = 65_536
UINT64_MAX = (1 << 64) - 1
CTL_KERN = 1
KERN_PROC = 14
KERN_PROC_PID = 1
KINFO_PROC_SIZE = 648
KINFO_PROC_START_SECONDS_OFFSET = 0
KINFO_PROC_START_MICROSECONDS_OFFSET = 8
KINFO_PROC_STATUS_OFFSET = 36
KINFO_PROC_PID_OFFSET = 40
SZOMB = 5
PROCESS_LIFECYCLE_CONFIRMATION_ATTEMPTS = 4
PROCESS_LIFECYCLE_CONFIRMATION_INTERVAL_SECONDS = 0.001


class DarwinTimeval(ctypes.Structure):
    _fields_ = [
        ("seconds", ctypes.c_int64),
        ("microseconds", ctypes.c_int32),
        ("reserved_padding", ctypes.c_int32),
    ]


class KinfoProcessPrefix(ctypes.Structure):
    """Reviewed arm64 prefix of Darwin ``struct extern_proc``."""

    _fields_ = [
        ("start", DarwinTimeval),
        ("vmspace", ctypes.c_void_p),
        ("sigacts", ctypes.c_void_p),
        ("flags", ctypes.c_int32),
        ("status", ctypes.c_uint8),
        ("reserved_padding", ctypes.c_uint8 * 3),
        ("pid", ctypes.c_int32),
    ]


KINFO_PROCESS_PREFIX_LAYOUT = {
    "size": ctypes.sizeof(KinfoProcessPrefix),
    "start_seconds_offset": KinfoProcessPrefix.start.offset + DarwinTimeval.seconds.offset,
    "start_microseconds_offset": KinfoProcessPrefix.start.offset + DarwinTimeval.microseconds.offset,
    "status_offset": KinfoProcessPrefix.status.offset,
    "pid_offset": KinfoProcessPrefix.pid.offset,
}
EXPECTED_KINFO_PROCESS_PREFIX_LAYOUT = {
    "size": 48,
    "start_seconds_offset": KINFO_PROC_START_SECONDS_OFFSET,
    "start_microseconds_offset": KINFO_PROC_START_MICROSECONDS_OFFSET,
    "status_offset": KINFO_PROC_STATUS_OFFSET,
    "pid_offset": KINFO_PROC_PID_OFFSET,
}
if sys.byteorder != "little" or KINFO_PROCESS_PREFIX_LAYOUT != EXPECTED_KINFO_PROCESS_PREFIX_LAYOUT:
    raise RuntimeError(
        "reviewed Darwin kinfo_proc prefix ABI mismatch: "
        f"byteorder={sys.byteorder} observed={KINFO_PROCESS_PREFIX_LAYOUT} "
        f"expected={EXPECTED_KINFO_PROCESS_PREFIX_LAYOUT}"
    )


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


class Fsid(ctypes.Structure):
    _fields_ = [("val", ctypes.c_int32 * 2)]


class VinfoStat(ctypes.Structure):
    _fields_ = [
        ("vst_dev", ctypes.c_uint32),
        ("vst_mode", ctypes.c_uint16),
        ("vst_nlink", ctypes.c_uint16),
        ("vst_ino", ctypes.c_uint64),
        ("vst_uid", ctypes.c_uint32),
        ("vst_gid", ctypes.c_uint32),
        ("vst_atime", ctypes.c_int64),
        ("vst_atimensec", ctypes.c_int64),
        ("vst_mtime", ctypes.c_int64),
        ("vst_mtimensec", ctypes.c_int64),
        ("vst_ctime", ctypes.c_int64),
        ("vst_ctimensec", ctypes.c_int64),
        ("vst_birthtime", ctypes.c_int64),
        ("vst_birthtimensec", ctypes.c_int64),
        ("vst_size", ctypes.c_int64),
        ("vst_blocks", ctypes.c_int64),
        ("vst_blksize", ctypes.c_int32),
        ("vst_flags", ctypes.c_uint32),
        ("vst_gen", ctypes.c_uint32),
        ("vst_rdev", ctypes.c_uint32),
        ("vst_qspare", ctypes.c_int64 * 2),
    ]


class VnodeInfo(ctypes.Structure):
    _fields_ = [
        ("vi_stat", VinfoStat),
        ("vi_type", ctypes.c_int32),
        ("vi_pad", ctypes.c_int32),
        ("vi_fsid", Fsid),
    ]


class VnodeInfoPath(ctypes.Structure):
    _fields_ = [("vip_vi", VnodeInfo), ("vip_path", ctypes.c_char * MAXPATHLEN)]


class ProcRegionInfo(ctypes.Structure):
    _fields_ = [
        ("pri_protection", ctypes.c_uint32),
        ("pri_max_protection", ctypes.c_uint32),
        ("pri_inheritance", ctypes.c_uint32),
        ("pri_flags", ctypes.c_uint32),
        ("pri_offset", ctypes.c_uint64),
        ("pri_behavior", ctypes.c_uint32),
        ("pri_user_wired_count", ctypes.c_uint32),
        ("pri_user_tag", ctypes.c_uint32),
        ("pri_pages_resident", ctypes.c_uint32),
        ("pri_pages_shared_now_private", ctypes.c_uint32),
        ("pri_pages_swapped_out", ctypes.c_uint32),
        ("pri_pages_dirtied", ctypes.c_uint32),
        ("pri_ref_count", ctypes.c_uint32),
        ("pri_shadow_depth", ctypes.c_uint32),
        ("pri_share_mode", ctypes.c_uint32),
        ("pri_private_pages_resident", ctypes.c_uint32),
        ("pri_shared_pages_resident", ctypes.c_uint32),
        ("pri_obj_id", ctypes.c_uint32),
        ("pri_depth", ctypes.c_uint32),
        ("pri_address", ctypes.c_uint64),
        ("pri_size", ctypes.c_uint64),
    ]


class ProcRegionWithPathInfo(ctypes.Structure):
    _fields_ = [("prp_prinfo", ProcRegionInfo), ("prp_vip", VnodeInfoPath)]


class AuditToken(ctypes.Structure):
    _fields_ = [("val", ctypes.c_uint32 * 8)]


class ProcessGone(RuntimeError):
    """The enumerated PID vanished or was reused before it could be bound."""


class MainExecutableUnresolved(RuntimeError):
    """A stable live execution has no authoritative main-executable path."""


CTYPE_LAYOUT_SIZES = {
    "proc_bsdinfo": ctypes.sizeof(ProcBSDInfo),
    "proc_regioninfo": ctypes.sizeof(ProcRegionInfo),
    "vnode_info": ctypes.sizeof(VnodeInfo),
    "vnode_info_path": ctypes.sizeof(VnodeInfoPath),
    "proc_regionwithpathinfo": ctypes.sizeof(ProcRegionWithPathInfo),
    "audit_token_t": ctypes.sizeof(AuditToken),
}
EXPECTED_CTYPE_LAYOUT_SIZES = {
    "proc_bsdinfo": 136,
    "proc_regioninfo": 96,
    "vnode_info": 152,
    "vnode_info_path": 1176,
    "proc_regionwithpathinfo": 1272,
    "audit_token_t": 32,
}
if CTYPE_LAYOUT_SIZES != EXPECTED_CTYPE_LAYOUT_SIZES:
    raise RuntimeError(
        f"libproc/Mach ctypes ABI layout mismatch: observed={CTYPE_LAYOUT_SIZES} "
        f"expected={EXPECTED_CTYPE_LAYOUT_SIZES}"
    )


LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
LIBPROC.proc_pidinfo.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int]
LIBPROC.proc_pidinfo.restype = ctypes.c_int
LIBPROC.proc_listallpids.argtypes = [ctypes.c_void_p, ctypes.c_int]
LIBPROC.proc_listallpids.restype = ctypes.c_int
LIBPROC.proc_pidpath.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32]
LIBPROC.proc_pidpath.restype = ctypes.c_int
LIBPROC.proc_pidpath_audittoken.argtypes = [ctypes.POINTER(AuditToken), ctypes.c_void_p, ctypes.c_uint32]
LIBPROC.proc_pidpath_audittoken.restype = ctypes.c_int

LIBSYSTEM = ctypes.CDLL(None, use_errno=True)
LIBSYSTEM.task_name_for_pid.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.POINTER(ctypes.c_uint32)]
LIBSYSTEM.task_name_for_pid.restype = ctypes.c_int
LIBSYSTEM.task_info.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
LIBSYSTEM.task_info.restype = ctypes.c_int
LIBSYSTEM.mach_port_deallocate.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
LIBSYSTEM.mach_port_deallocate.restype = ctypes.c_int
LIBSYSTEM.sysctl.argtypes = [
    ctypes.POINTER(ctypes.c_int),
    ctypes.c_uint32,
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_size_t),
    ctypes.c_void_p,
    ctypes.c_size_t,
]
LIBSYSTEM.sysctl.restype = ctypes.c_int
MACH_TASK_SELF = ctypes.c_uint32.in_dll(LIBSYSTEM, "mach_task_self_").value

LIBBSM = ctypes.CDLL("/usr/lib/libbsm.dylib", use_errno=True)
LIBBSM.audit_token_to_pid.argtypes = [AuditToken]
LIBBSM.audit_token_to_pid.restype = ctypes.c_int
LIBBSM.audit_token_to_pidversion.argtypes = [AuditToken]
LIBBSM.audit_token_to_pidversion.restype = ctypes.c_int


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


def append_checkpoint_once(checkpoints: list[dict[str, Any]], row: dict[str, Any]) -> None:
    label = row.get("label")
    if not isinstance(label, str) or not label:
        raise RuntimeError("immutable checkpoint label is missing")
    if any(existing.get("label") == label for existing in checkpoints):
        raise RuntimeError(f"immutable checkpoint label already recorded: {label}")
    checkpoints.append(row)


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


def all_pids_checked() -> list[int]:
    """Enumerate the complete libproc PID table without accepting truncation."""
    ctypes.set_errno(0)
    required = LIBPROC.proc_listallpids(None, 0)
    if required <= 0:
        raise RuntimeError(f"proc_listallpids sizing failed: count={required} errno={ctypes.get_errno()}")
    capacity = required + 256
    for _ in range(6):
        buffer = (ctypes.c_int * capacity)()
        ctypes.set_errno(0)
        observed = LIBPROC.proc_listallpids(buffer, ctypes.sizeof(buffer))
        if observed < 0:
            raise RuntimeError(f"proc_listallpids failed: count={observed} errno={ctypes.get_errno()}")
        if observed < capacity:
            return sorted({int(pid) for pid in buffer[:observed] if pid > 0})
        capacity *= 2
    raise RuntimeError("proc_listallpids remained truncated after bounded retries")


def same_process_start(left: ProcBSDInfo, right: ProcBSDInfo) -> bool:
    return (
        left.pbi_pid == right.pbi_pid
        and left.pbi_start_tvsec == right.pbi_start_tvsec
        and left.pbi_start_tvusec == right.pbi_start_tvusec
    )


def _pid_exists(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except ProcessLookupError:
        return False
    except OSError as error:
        raise RuntimeError(f"kill(pid, 0) failed for pid {pid}: errno={error.errno}") from error


def kinfo_process_identity(pid: int) -> dict[str, int] | None:
    """Read one kernel process-table row, including zombie state.

    libproc intentionally removes the full BSD-info record for an exited child
    before its parent reaps it, while ``kill(pid, 0)`` still succeeds.  The
    KERN_PROC_PID record remains and exposes ``p_stat == SZOMB``.  This query is
    used only as positive zombie proof; any malformed, partial, or ambiguous
    result remains fail-closed.
    """
    mib = (ctypes.c_int * 4)(CTL_KERN, KERN_PROC, KERN_PROC_PID, pid)
    buffer = (ctypes.c_ubyte * KINFO_PROC_SIZE)()
    observed = ctypes.c_size_t(KINFO_PROC_SIZE)
    ctypes.set_errno(0)
    result = LIBSYSTEM.sysctl(mib, 4, buffer, ctypes.byref(observed), None, 0)
    code = ctypes.get_errno()
    if result != 0:
        if code == errno.ESRCH and not _pid_exists(pid):
            return None
        raise RuntimeError(f"KERN_PROC_PID failed for pid {pid}: result={result} errno={code}")
    if observed.value == 0:
        if not _pid_exists(pid):
            return None
        raise RuntimeError(f"KERN_PROC_PID returned no row for still-live pid {pid}")
    if observed.value != KINFO_PROC_SIZE:
        raise RuntimeError(
            f"KERN_PROC_PID returned a partial record for pid {pid}: "
            f"observed={observed.value} expected={KINFO_PROC_SIZE}"
        )
    raw = bytes(buffer)
    observed_pid = int.from_bytes(raw[KINFO_PROC_PID_OFFSET : KINFO_PROC_PID_OFFSET + 4], "little", signed=True)
    if observed_pid != pid:
        raise RuntimeError(f"KERN_PROC_PID returned pid {observed_pid} for requested pid {pid}")
    identity = {
        "pid": observed_pid,
        "status": raw[KINFO_PROC_STATUS_OFFSET],
        "start_seconds": int.from_bytes(
            raw[KINFO_PROC_START_SECONDS_OFFSET : KINFO_PROC_START_SECONDS_OFFSET + 8],
            "little",
            signed=True,
        ),
        "start_microseconds": int.from_bytes(
            raw[KINFO_PROC_START_MICROSECONDS_OFFSET : KINFO_PROC_START_MICROSECONDS_OFFSET + 4],
            "little",
            signed=True,
        ),
    }
    if identity["start_seconds"] <= 0:
        raise RuntimeError(f"KERN_PROC_PID returned an invalid start second for pid {pid}")
    if not 0 <= identity["start_microseconds"] < 1_000_000:
        raise RuntimeError(f"KERN_PROC_PID returned invalid start microseconds for pid {pid}")
    return identity


def process_is_confirmed_zombie(
    pid: int,
    *,
    expected_start: tuple[int, int] | None = None,
    first_identity: dict[str, int] | None = None,
) -> bool:
    """Require stable kernel rows before treating an unreaped child absent."""
    first = first_identity if first_identity is not None else kinfo_process_identity(pid)
    if first is None:
        # kinfo_process_identity returns None only after a fresh existence
        # probe proves ESRCH.  This covers the bounded zombie-to-reaped race.
        return True
    if first["status"] != SZOMB:
        return False
    if expected_start is not None and (
        first["start_seconds"], first["start_microseconds"]
    ) != expected_start:
        return False
    time.sleep(0.001)
    second = kinfo_process_identity(pid)
    if second is None:
        # Reaping between the two kernel reads is absence only when a fresh
        # existence probe agrees.  PID reuse or an ambiguous live slot remains
        # fail-closed.
        return not _pid_exists(pid)
    return second == first and second["status"] == SZOMB


def process_bsd_info(pid: int, *, context: str, allow_gone: bool = False) -> ProcBSDInfo | None:
    expected = ctypes.sizeof(ProcBSDInfo())
    last_observed = -1
    last_code = 0
    bound_kernel_start: tuple[int, int] | None = None
    for attempt in range(PROCESS_LIFECYCLE_CONFIRMATION_ATTEMPTS):
        info = ProcBSDInfo()
        ctypes.set_errno(0)
        observed = LIBPROC.proc_pidinfo(pid, PROC_PIDTBSDINFO, 0, ctypes.byref(info), expected)
        if observed == expected:
            if info.pbi_pid != pid:
                raise RuntimeError(f"proc_pidinfo {context} returned pid {info.pbi_pid} for requested pid {pid}")
            observed_start = (int(info.pbi_start_tvsec), int(info.pbi_start_tvusec))
            if bound_kernel_start is not None and observed_start != bound_kernel_start:
                raise RuntimeError(
                    f"pid {pid} changed start identity during bounded {context}: "
                    f"{bound_kernel_start} -> {observed_start}"
                )
            return info
        code = ctypes.get_errno()
        last_observed = observed
        last_code = code
        if observed != 0:
            raise RuntimeError(
                f"proc_pidinfo {context} returned a partial record for pid {pid}: "
                f"observed={observed} expected={expected} errno={code}"
            )
        # An all-PID snapshot can race a short-lived child through live,
        # zombie, and reaped states.  Retry a bounded number of times so a
        # still-live replacement can be inspected normally and an exited child
        # can become positively provable as a stable zombie or ESRCH.  A PID
        # that remains live but unresolved through the bound still fails
        # closed; no negative target classification is inferred from errno.
        if not _pid_exists(pid):
            if allow_gone:
                return None
            raise ProcessGone(f"pid {pid} vanished during {context}")
        first_kernel_identity = kinfo_process_identity(pid)
        if first_kernel_identity is None:
            if allow_gone:
                return None
            raise ProcessGone(f"pid {pid} vanished during {context}")
        observed_kernel_start = (
            first_kernel_identity["start_seconds"],
            first_kernel_identity["start_microseconds"],
        )
        if bound_kernel_start is None:
            bound_kernel_start = observed_kernel_start
        elif observed_kernel_start != bound_kernel_start:
            raise RuntimeError(
                f"pid {pid} changed kernel start identity during bounded {context}: "
                f"{bound_kernel_start} -> {observed_kernel_start}"
            )
        if process_is_confirmed_zombie(
            pid,
            expected_start=bound_kernel_start,
            first_identity=first_kernel_identity,
        ):
            if allow_gone:
                return None
            raise ProcessGone(f"pid {pid} became a kernel-confirmed zombie during {context}")
        if attempt + 1 < PROCESS_LIFECYCLE_CONFIRMATION_ATTEMPTS:
            time.sleep(PROCESS_LIFECYCLE_CONFIRMATION_INTERVAL_SECONDS)
    raise RuntimeError(
        f"proc_pidinfo {context} failed for still-live pid {pid} after "
        f"{PROCESS_LIFECYCLE_CONFIRMATION_ATTEMPTS} bounded attempts: "
        f"observed={last_observed} expected={expected} errno={last_code}"
    )


def process_absence_or_reuse_confirmed(pid: int, initial: ProcBSDInfo) -> bool:
    """Prove exit/PID reuse without converting same-live API failure to absence."""
    confirmation = ProcBSDInfo()
    expected = ctypes.sizeof(confirmation)
    ctypes.set_errno(0)
    observed = LIBPROC.proc_pidinfo(
        pid,
        PROC_PIDTBSDINFO,
        0,
        ctypes.byref(confirmation),
        expected,
    )
    if observed == expected:
        if confirmation.pbi_pid != pid:
            return False
        return not same_process_start(initial, confirmation)
    if not _pid_exists(pid):
        return True
    return process_is_confirmed_zombie(
        pid,
        expected_start=(int(initial.pbi_start_tvsec), int(initial.pbi_start_tvusec)),
    )


def raise_mapping_failure_or_confirmed_absence(
    error: Exception,
    *,
    pid: int,
    initial: ProcBSDInfo,
    context: str,
) -> None:
    if process_absence_or_reuse_confirmed(pid, initial):
        raise ProcessGone(f"pid {pid} exited or was reused {context}") from error
    raise error


def _proc_pidpath_once(pid: int) -> tuple[str | None, int]:
    buffer = ctypes.create_string_buffer(PROC_PIDPATHINFO_MAXSIZE)
    ctypes.set_errno(0)
    observed = LIBPROC.proc_pidpath(pid, buffer, len(buffer))
    code = ctypes.get_errno()
    if observed <= 0:
        return None, code
    raw = buffer.raw
    terminator = raw.find(b"\0")
    if terminator < 0:
        raise RuntimeError(f"proc_pidpath returned an unterminated path for pid {pid}")
    try:
        path = raw[:terminator].decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise RuntimeError(f"proc_pidpath returned non-UTF-8 bytes for pid {pid}") from error
    if not path or not path.startswith("/"):
        raise RuntimeError(f"proc_pidpath returned an empty or non-absolute path for pid {pid}: {path!r}")
    return path, code


def _decode_kernel_name(info: ProcBSDInfo) -> str:
    raw = bytes(info.pbi_name) or bytes(info.pbi_comm)
    try:
        return raw.split(b"\0", 1)[0].decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise RuntimeError(f"proc_bsdinfo returned a non-UTF-8 process name for pid {info.pbi_pid}") from error


def _query_region(pid: int, address: int) -> tuple[int, int, ProcRegionWithPathInfo]:
    row = ProcRegionWithPathInfo()
    ctypes.set_errno(0)
    observed = LIBPROC.proc_pidinfo(
        pid,
        PROC_PIDREGIONPATHINFO,
        address,
        ctypes.byref(row),
        ctypes.sizeof(row),
    )
    return observed, ctypes.get_errno(), row


def _vnode_path(row: ProcRegionWithPathInfo, pid: int) -> str:
    path_address = ctypes.addressof(row.prp_vip) + VnodeInfoPath.vip_path.offset
    raw = ctypes.string_at(path_address, MAXPATHLEN)
    terminator = raw.find(b"\0")
    if terminator < 0:
        raise RuntimeError(f"regular executable vnode path is unterminated for pid {pid}")
    try:
        path = raw[:terminator].decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise RuntimeError(f"regular executable vnode path is non-UTF-8 for pid {pid}") from error
    if not path:
        raise RuntimeError(f"regular executable vnode has an empty path for pid {pid}")
    if not path.startswith("/"):
        raise RuntimeError(f"regular executable vnode has a non-absolute path for pid {pid}: {path!r}")
    return path


def walk_executable_mappings_checked(
    pid: int,
    *,
    maximum_region_count: int = MAX_EXECUTABLE_REGION_COUNT,
    query_region: Any = _query_region,
) -> tuple[list[dict[str, Any]], int]:
    """Walk every VM region and return every regular executable mapping."""
    if maximum_region_count <= 0:
        raise RuntimeError(f"invalid executable-region limit for pid {pid}")
    expected = ctypes.sizeof(ProcRegionWithPathInfo)
    next_address = 0
    mappings: list[dict[str, Any]] = []
    region_count = 0
    completed = False
    zero_size_retries = 0
    for _ in range(maximum_region_count):
        observed, code, row = query_region(pid, next_address)
        if observed == 0:
            if code not in (0, errno.EINVAL):
                raise RuntimeError(
                    f"PROC_PIDREGIONPATHINFO terminated unexpectedly for pid {pid} at address {next_address}: errno={code}"
                )
            completed = True
            break
        if observed != expected:
            raise RuntimeError(
                f"PROC_PIDREGIONPATHINFO returned a partial record for pid {pid} at address {next_address}: "
                f"observed={observed} expected={expected} errno={code}"
            )
        info = row.prp_prinfo
        address = int(info.pri_address)
        size = int(info.pri_size)
        if size == 0:
            zero_size_retries += 1
            if zero_size_retries > 3:
                raise RuntimeError(
                    f"persistent zero-size executable-region record for pid {pid} at address {next_address}"
                )
            time.sleep(0.0005)
            continue
        zero_size_retries = 0
        region_count += 1
        if address < next_address or address > UINT64_MAX - size:
            raise RuntimeError(f"non-advancing or overflowing executable-region walk for pid {pid}")
        advanced = address + size
        if advanced <= next_address:
            raise RuntimeError(f"executable-region walk did not advance for pid {pid}")
        next_address = advanced
        if not (int(info.pri_protection) & VM_PROT_EXECUTE):
            continue
        vnode = row.prp_vip.vip_vi.vi_stat
        if not stat.S_ISREG(int(vnode.vst_mode)):
            continue
        path = _vnode_path(row, pid)
        mappings.append(
            {
                "address": address,
                "size": size,
                "offset": int(info.pri_offset),
                "protection": int(info.pri_protection),
                "device": int(vnode.vst_dev),
                "inode": int(vnode.vst_ino),
                "generation": int(vnode.vst_gen),
                "link_count": int(vnode.vst_nlink),
                "path": path,
            }
        )
    if not completed:
        raise RuntimeError(f"executable-region walk exceeded {maximum_region_count} records for pid {pid}")
    if region_count <= 0 or not mappings:
        raise RuntimeError(f"complete region walk found no regular executable mapping for pid {pid}")
    return sorted(mappings, key=lambda row: (row["address"], row["path"])), region_count


def _task_audit_token(task: int, pid: int) -> tuple[AuditToken, int]:
    token = AuditToken()
    count = ctypes.c_uint32(ctypes.sizeof(token) // ctypes.sizeof(ctypes.c_uint32))
    result = LIBSYSTEM.task_info(task, TASK_AUDIT_TOKEN, ctypes.byref(token), ctypes.byref(count))
    expected_count = ctypes.sizeof(token) // ctypes.sizeof(ctypes.c_uint32)
    if result != KERN_SUCCESS or count.value != expected_count:
        raise RuntimeError(
            f"TASK_AUDIT_TOKEN read failed for pid {pid}: kern_return={result} count={count.value} expected={expected_count}"
        )
    token_pid = LIBBSM.audit_token_to_pid(token)
    if token_pid != pid:
        raise RuntimeError(f"TASK_AUDIT_TOKEN named pid {token_pid} for requested pid {pid}")
    return token, int(LIBBSM.audit_token_to_pidversion(token))


def _audit_token_values(token: AuditToken) -> tuple[int, ...]:
    return tuple(int(value) for value in token.val)


def _proc_pidpath_audittoken_once(token: AuditToken, pid: int) -> tuple[str | None, int]:
    buffer = ctypes.create_string_buffer(PROC_PIDPATHINFO_MAXSIZE)
    token_copy = AuditToken()
    token_copy.val[:] = token.val[:]
    ctypes.set_errno(0)
    observed = LIBPROC.proc_pidpath_audittoken(ctypes.byref(token_copy), buffer, len(buffer))
    code = ctypes.get_errno()
    if observed <= 0:
        return None, code
    raw = buffer.raw
    terminator = raw.find(b"\0")
    if terminator < 0:
        raise RuntimeError(f"proc_pidpath_audittoken returned an unterminated path for pid {pid}")
    try:
        path = raw[:terminator].decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise RuntimeError(f"proc_pidpath_audittoken returned non-UTF-8 bytes for pid {pid}") from error
    if not path or not path.startswith("/"):
        raise RuntimeError(f"proc_pidpath_audittoken returned an invalid path for pid {pid}: {path!r}")
    return path, code


def audited_main_executable_identity_checked(pid: int) -> dict[str, Any]:
    """Bind a main-executable path read to one audit-token pidversion."""
    transition_evidence: list[str] = []
    for attempt in range(3):
        before = process_bsd_info(pid, context="before audited main-executable resolution")
        assert before is not None
        task = ctypes.c_uint32(MACH_PORT_NULL)
        result = LIBSYSTEM.task_name_for_pid(MACH_TASK_SELF, pid, ctypes.byref(task))
        if result != KERN_SUCCESS or task.value == MACH_PORT_NULL:
            if task.value != MACH_PORT_NULL:
                LIBSYSTEM.mach_port_deallocate(MACH_TASK_SELF, task.value)
            raise_mapping_failure_or_confirmed_absence(
                RuntimeError(f"task_name_for_pid failed closed for pid {pid}: kern_return={result}"),
                pid=pid,
                initial=before,
                context="during audited main-executable task-port acquisition",
            )
        try:
            try:
                before_token, before_pidversion = _task_audit_token(task.value, pid)
            except Exception as error:
                raise_mapping_failure_or_confirmed_absence(
                    error,
                    pid=pid,
                    initial=before,
                    context="during audited main-executable pre-read token",
                )
            path, path_errno = _proc_pidpath_audittoken_once(before_token, pid)
            try:
                after_token, after_pidversion = _task_audit_token(task.value, pid)
                after = process_bsd_info(pid, context="after audited main-executable resolution")
                assert after is not None
            except Exception as error:
                raise_mapping_failure_or_confirmed_absence(
                    error,
                    pid=pid,
                    initial=before,
                    context="during audited main-executable post-read identity",
                )
        finally:
            deallocate_result = LIBSYSTEM.mach_port_deallocate(MACH_TASK_SELF, task.value)
        if deallocate_result != KERN_SUCCESS:
            raise RuntimeError(f"mach_port_deallocate failed for audited pid {pid}: kern_return={deallocate_result}")
        if not same_process_start(before, after):
            raise ProcessGone(f"pid {pid} exited or was reused during audited main-executable resolution")
        execution_stable = (
            before_pidversion == after_pidversion
            and _audit_token_values(before_token) == _audit_token_values(after_token)
        )
        if not execution_stable:
            transition_evidence.append(
                f"attempt {attempt + 1}: pidversion_before={before_pidversion} pidversion_after={after_pidversion}"
            )
            continue
        if path is None:
            raise MainExecutableUnresolved(
                f"proc_pidpath_audittoken failed for stable live pid {pid}: errno={path_errno}"
            )
        return {
            "pid": pid,
            "start_seconds": int(before.pbi_start_tvsec),
            "start_microseconds": int(before.pbi_start_tvusec),
            "pidversion": before_pidversion,
            "path": path,
        }
    raise RuntimeError(
        f"process execution changed during three audited main-executable reads for pid {pid}: "
        + "; ".join(transition_evidence)
    )


def audited_executable_mappings_checked(pid: int) -> dict[str, Any]:
    """Bind a complete VM executable-map walk to one task audit-token execution."""
    if pid <= 0:
        raise RuntimeError(f"invalid process id {pid} for audited executable mapping scan")
    transition_evidence: list[str] = []
    for attempt in range(3):
        before = process_bsd_info(pid, context="before audited mapping scan")
        assert before is not None
        task = ctypes.c_uint32(MACH_PORT_NULL)
        result = LIBSYSTEM.task_name_for_pid(MACH_TASK_SELF, pid, ctypes.byref(task))
        if result != KERN_SUCCESS or task.value == MACH_PORT_NULL:
            if task.value != MACH_PORT_NULL:
                LIBSYSTEM.mach_port_deallocate(MACH_TASK_SELF, task.value)
            raise_mapping_failure_or_confirmed_absence(
                RuntimeError(f"task_name_for_pid failed closed for pid {pid}: kern_return={result}"),
                pid=pid,
                initial=before,
                context="during task-port acquisition",
            )
        scan_error: Exception | None = None
        mappings: list[dict[str, Any]] = []
        region_count = 0
        try:
            try:
                before_token, before_pidversion = _task_audit_token(task.value, pid)
            except Exception as error:
                raise_mapping_failure_or_confirmed_absence(
                    error,
                    pid=pid,
                    initial=before,
                    context="during the pre-scan audit-token read",
                )
            try:
                mappings, region_count = walk_executable_mappings_checked(pid)
            except Exception as error:
                scan_error = error
            try:
                after_token, after_pidversion = _task_audit_token(task.value, pid)
                after = process_bsd_info(pid, context="after audited mapping scan")
                assert after is not None
            except Exception as error:
                raise_mapping_failure_or_confirmed_absence(
                    error,
                    pid=pid,
                    initial=before,
                    context="during the post-scan identity read",
                )
        finally:
            deallocate_result = LIBSYSTEM.mach_port_deallocate(MACH_TASK_SELF, task.value)
        if deallocate_result != KERN_SUCCESS:
            raise RuntimeError(f"mach_port_deallocate failed for audited pid {pid}: kern_return={deallocate_result}")
        execution_stable = (
            same_process_start(before, after)
            and before_pidversion == after_pidversion
            and _audit_token_values(before_token) == _audit_token_values(after_token)
        )
        if scan_error is not None:
            if execution_stable:
                raise scan_error
            if not same_process_start(before, after):
                raise ProcessGone(f"pid {pid} exited or was reused during the failed executable-region walk")
            transition_evidence.append(
                f"attempt {attempt + 1}: mapping scan raced with process execution change; scan_error={scan_error}"
            )
            continue
        if execution_stable:
            return {
                "pid": pid,
                "start_seconds": int(before.pbi_start_tvsec),
                "start_microseconds": int(before.pbi_start_tvusec),
                "pidversion": before_pidversion,
                "regions_enumerated": region_count,
                "executable_mappings": mappings,
            }
        transition_evidence.append(
            f"attempt {attempt + 1}: start_stable={same_process_start(before, after)} "
            f"pidversion_before={before_pidversion} pidversion_after={after_pidversion}"
        )
    raise RuntimeError(
        f"process execution changed during three audited mapping scans for pid {pid}: {'; '.join(transition_evidence)}"
    )


def resolve_process_executable_evidence(pid: int, initial: ProcBSDInfo) -> dict[str, Any]:
    """Use proc_pidpath, falling back only for the same still-live process."""
    try:
        main = audited_main_executable_identity_checked(pid)
    except MainExecutableUnresolved:
        pass
    else:
        if (
            main["start_seconds"] != int(initial.pbi_start_tvsec)
            or main["start_microseconds"] != int(initial.pbi_start_tvusec)
        ):
            raise ProcessGone(f"pid {pid} changed process instance before audited main-executable resolution")
        return {
            "kind": "audit-token-bound-main-executable",
            "path": main["path"],
            "mappings": [],
            "start_seconds": main["start_seconds"],
            "start_microseconds": main["start_microseconds"],
            "pidversion": main["pidversion"],
        }
    audited = audited_executable_mappings_checked(pid)
    if (
        audited["start_seconds"] != int(initial.pbi_start_tvsec)
        or audited["start_microseconds"] != int(initial.pbi_start_tvusec)
    ):
        raise ProcessGone(f"pid {pid} changed process instance before audited executable fallback")
    return {
        "kind": "audited_executable_mappings",
        "path": None,
        "mappings": audited["executable_mappings"],
        "start_seconds": audited["start_seconds"],
        "start_microseconds": audited["start_microseconds"],
        "pidversion": audited["pidversion"],
        "regions_enumerated": audited["regions_enumerated"],
    }


def bundle_identity(executable: str) -> str | None:
    parts = Path(executable).parts
    apps = [Path(*parts[: index + 1]) for index, part in enumerate(parts) if part.endswith(".app")]
    bundle_id: str | None = None
    if apps:
        info = apps[-1] / "Contents/Info.plist"
        try:
            with info.open("rb") as handle:
                value = plistlib.load(handle).get("CFBundleIdentifier")
            if not isinstance(value, str) or not value:
                raise RuntimeError(f"target-like app bundle identifier is missing for {executable}")
            bundle_id = value
        except (OSError, plistlib.InvalidFileException):
            raise RuntimeError(f"could not resolve target bundle identity for {executable}")
    return bundle_id


def target_path_policy(identity: dict[str, Any]) -> tuple[set[str], set[str], set[str]]:
    exact = set(identity["exact_executables"])
    prefixes: set[str] = set()
    markers: set[str] = set()
    for executable in exact:
        # Greedy matching intentionally selects the innermost app bundle for
        # nested paths such as Xcode.app/.../Icon Composer.app/Contents/.
        match = re.search(r"^(.*\.app)/Contents/", executable)
        if match:
            root = match.group(1)
            prefixes.add(root + "/Contents/")
            markers.add("/" + Path(root).name + "/Contents/")
    return exact, prefixes, markers


def target_path_candidate(path: str, identity: dict[str, Any]) -> bool:
    exact, prefixes, markers = target_path_policy(identity)
    return (
        path in exact
        or any(path.startswith(prefix) for prefix in prefixes)
        or any(marker in path for marker in markers)
        or Path(path).name in set(identity["process_names"])
    )


def target_mapping_paths(mappings: list[dict[str, Any]], identity: dict[str, Any]) -> list[str]:
    """Classify every executable mapping; never select only the first mapping."""
    matches = {str(mapping["path"]) for mapping in mappings if target_path_candidate(str(mapping["path"]), identity)}
    return sorted(matches)


def target_snapshot(plan: dict[str, Any]) -> list[dict[str, Any]]:
    identity = plan["target_identity"]
    if identity.get("identity_scope") != "target-owned-process-v1":
        raise RuntimeError("target identity scope is not the reviewed target-owned-process policy")
    bundle_ids = set(identity["bundle_ids"])
    process_names = set(identity["process_names"])
    rows: list[dict[str, Any]] = []
    for pid in all_pids_checked():
        # proc_pidpath is intentionally the first all-PID discriminator. Some
        # root/system processes permit proc_pidpath but deny PROC_PIDTBSDINFO;
        # an exact non-target path is enough to skip them without weakening
        # target coverage. Every unresolved path still enters the fail-closed
        # BSD-start plus audit-token-bound VM-region fallback below.
        quick_path, _ = _proc_pidpath_once(pid)
        if quick_path is not None:
            quick_candidate = target_path_candidate(quick_path, identity)
            quick_bundle: str | None = None
            if ".app/Contents/" in quick_path:
                quick_bundle = bundle_identity(quick_path)
            if not (quick_candidate or quick_bundle in bundle_ids or Path(quick_path).name in process_names):
                continue
        initial = process_bsd_info(pid, context="initial all-PID snapshot", allow_gone=True)
        if initial is None:
            continue
        try:
            evidence = resolve_process_executable_evidence(pid, initial)
        except ProcessGone:
            continue
        name = _decode_kernel_name(initial)
        executable = evidence["path"]
        observed_bundle: str | None = None
        is_target = name in process_names
        if executable is not None:
            path_candidate = target_path_candidate(executable, identity)
            if ".app/Contents/" in executable or path_candidate:
                observed_bundle = bundle_identity(executable)
            is_target = is_target or path_candidate or observed_bundle in bundle_ids
        else:
            mapped_targets = target_mapping_paths(evidence["mappings"], identity)
            is_target = is_target or bool(mapped_targets)
            executable = mapped_targets[0] if mapped_targets else evidence["mappings"][0]["path"]
            if is_target and ".app/Contents/" in executable:
                observed_bundle = bundle_identity(executable)
        if not is_target:
            continue
        final = process_bsd_info(pid, context="final target identity confirmation")
        assert final is not None
        if (
            int(final.pbi_start_tvsec) != evidence["start_seconds"]
            or int(final.pbi_start_tvusec) != evidence["start_microseconds"]
        ):
            raise RuntimeError(f"target PID {pid} changed process instance during snapshot")
        try:
            kernel_pgid = os.getpgid(pid)
        except OSError as error:
            raise RuntimeError(f"getpgid failed for target PID {pid}: errno={error.errno}") from error
        if kernel_pgid != int(final.pbi_pgid):
            raise RuntimeError(f"target PID {pid} process-group identity changed during snapshot")
        rows.append(
            {
                "pid": pid,
                "ppid": int(final.pbi_ppid),
                "pgid": kernel_pgid,
                "start_seconds": evidence["start_seconds"],
                "start_microseconds": evidence["start_microseconds"],
                "pidversion": evidence["pidversion"],
                "identity_kind": evidence["kind"],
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
            started = time.monotonic()
            previous_start = self._previous_start
            try:
                self._sample()
                if self.failures:
                    self.stop_event.set()
                    return
            except Exception as error:  # fail closed on process identity uncertainty
                ended = time.monotonic()
                gap = 0.0 if previous_start is None else started - previous_start
                self._previous_start = started
                duration = ended - started
                if gap > self.max_gap:
                    self.failures.append(f"sample gap exceeded {self.max_gap:.3f}s: {gap:.6f}s")
                if duration > self.max_gap:
                    self.failures.append(f"target identity sample stalled over {self.max_gap:.3f}s: {duration:.6f}s")
                self.failures.append(f"target identity sample failed closed: {error}")
                self.samples.append(
                    {
                        "index": len(self.samples),
                        "started_monotonic": started,
                        "ended_monotonic": ended,
                        "sample_duration_seconds": duration,
                        "gap_since_previous_seconds": gap,
                        "error": str(error),
                    }
                )
                self.stop_event.set()
                return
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
                append_checkpoint_once(checkpoints, before)
            except Exception as error:
                failures.append(f"immutable checkpoint failed before {row['id']}: {error}")
                break
            try:
                result = run_command(row, bundle)
            except Exception as error:
                failures.append(f"preflight command raised before evidence completion: {row['id']}: {error}")
                try:
                    append_checkpoint_once(checkpoints, checkpoint_record(f"after:{row['id']}", plan, plan_path))
                except Exception as checkpoint_error:
                    failures.append(f"immutable checkpoint failed after {row['id']}: {checkpoint_error}")
                break
            try:
                after = checkpoint_record(f"after:{row['id']}", plan, plan_path)
                append_checkpoint_once(checkpoints, after)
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
        append_checkpoint_once(checkpoints, checkpoint_record("before_seal", plan, plan_path))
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
