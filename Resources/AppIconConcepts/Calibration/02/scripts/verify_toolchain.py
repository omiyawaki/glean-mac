#!/usr/bin/env python3
"""Pure validator for the pinned background authoring stack.

This script never launches Blender, Inkscape, or ictool. The native Stage-0
launcher owns every future target version/help row. This validator consumes
that exact launcher report plus non-target plist/file/codesign/brew/hash
metadata and fails before target authority if the report is missing or mixed.
"""

from __future__ import annotations

import hashlib
import argparse
import json
import os
import platform
import re
import stat
import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from stage0_plan import fixed_dag_sha256, load_plan


def canonical_sha(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
NATIVE_CONTENT_MANIFEST = CAL / "review/native-stage0-content-manifest.json"
BUILD = ROOT / ".build/app-icon-calibration/02/toolchain"
BUILD.mkdir(parents=True, exist_ok=True)
EXPECTED = {
    "blender": {
        "version": "5.2.0 LTS",
        "cask_version": "5.2.0",
        "bundle_id": "org.blenderfoundation.blender",
        "team_id": "68UA947AUU",
        "cask_url": "https://download.blender.org/release/Blender5.2/blender-5.2.0-macos-arm64.dmg",
        "cask_sha256": "ed4d8390166dec5ea0a2813a03db6221f206ce016442be7f59f41d760972568a",
    },
    "inkscape": {
        "version": "1.4.4",
        "cask_version": "1.4.4",
        "bundle_id": "org.inkscape.Inkscape",
        "team_id": "SW3D6BB6A6",
        "cask_url": "https://media.inkscape.org/dl/resources/file/Inkscape-1.4.4_arm64.dmg",
        "cask_sha256": "eacca94ab01e59467cdd5452a2867c3734450f9a4cfb3346956cc9b07f34f3f1",
    },
    "icon_composer": {
        "version": "2.0",
        "build": "121",
        "bundle_id": "com.apple.IconComposer",
        "team_id": "59GAB85EFG",
        "dmg_sha256": "46d1ad52054d75269d42615975e0ff1581a6c45c8fb1d38f9aec8f8160679e06",
    },
}

NATIVE_REPORT_FIELDS = {
    "schema_version", "launcher", "attempt_id", "attempt_dir", "dag_hash",
    "fixed_plan_sha256", "production_launcher_source_sha256",
    "production_launcher_binary_sha256", "static_audit_sha256",
    "frozen_proof_manifest_sha256", "command_id", "command_index", "target",
    "argv", "argv_sha256", "spawn_argv", "spawn_argv_sha256",
    "process_policy_sha256", "stdout_path", "stdout_sha256", "stderr_path",
    "stderr_sha256", "output_artifact_hashes", "report_path",
    "report_path_under_attempt_dir", "started_at", "completed_at",
    "first_baseline_identity", "baseline_identity", "non_target_baseline_transition",
    "final_identity", "focus_timeline", "activation_events", "session_events",
    "child_live", "child_exit_code", "direct_child_pid_dead",
    "ever_seen_descendant_paths", "descendant_pids_checked", "descendant_pid_death",
    "unrelated_pid_survival_checked", "violations", "samples", "sample_count",
    "api_latency_seconds", "max_api_latency_seconds", "target_windows",
    "termination_chronology", "cleanup_identity_failures", "watchdog",
    "final_group_absent", "max_termination_latency_seconds",
    "post_exit_grace_seconds_measured", "outcome", "report_sha256",
}

NO_FORK_SANDBOX_EXECUTABLE = "/usr/bin/sandbox-exec"
NO_FORK_SANDBOX_EXECUTABLE_SHA256 = "e3d7a792c58a5d3783d2f7274c82d70062393830d8cb1ded713ca554a470bd2f"
NO_FORK_SANDBOX_PROFILE = "(version 1)(allow default)(deny process-fork)"
NO_FORK_SANDBOX_PROFILE_SHA256 = "dbd367a1e00dd2df2b7cd1e7fb82e167c9f2a7f376cfed2ab08ea2fff57e68f7"
NO_FORK_TARGETS = {"Blender", "Inkscape", "Icon Composer"}
FORK_CAPABLE_VALIDATION_COMMAND_IDS = [
    "produce_cp02_alpha_parity",
    "validate_toolchain_report",
    "validate_cp02_full_report",
]


def fixed_process_policy(plan: dict) -> dict:
    return {
        "schema_version": 1,
        "policy_id": "cal02-target-no-fork-envelope-v1",
        "sandbox_executable": NO_FORK_SANDBOX_EXECUTABLE,
        "sandbox_executable_sha256": NO_FORK_SANDBOX_EXECUTABLE_SHA256,
        "sandbox_code_identifier": "com.apple.sandbox-exec",
        "sandbox_platform_identifier": "26",
        "sandbox_profile": NO_FORK_SANDBOX_PROFILE,
        "sandbox_profile_sha256": NO_FORK_SANDBOX_PROFILE_SHA256,
        "covered_targets": sorted(NO_FORK_TARGETS),
        "covered_command_ids": [row["id"] for row in plan["commands"] if row["id"] not in FORK_CAPABLE_VALIDATION_COMMAND_IDS],
        "fork_capable_validation_command_ids": FORK_CAPABLE_VALIDATION_COMMAND_IDS,
    }


def expected_spawn_argv(spec: dict, attempt_dir: Path) -> list[str]:
    logical = [_expanded(value, attempt_dir) for value in spec["argv"]]
    if spec["id"] in FORK_CAPABLE_VALIDATION_COMMAND_IDS:
        if spec["target"] != "Validation":
            raise ValueError("fork-capable command is not a Validation row")
        return logical
    if spec["target"] not in NO_FORK_TARGETS:
        raise ValueError("target row is outside the exact no-fork process policy")
    return [NO_FORK_SANDBOX_EXECUTABLE, "-p", NO_FORK_SANDBOX_PROFILE, "--", *logical]


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def run(argv: list[str], timeout: int = 120) -> dict:
    started = utc_now()
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=timeout)
    return {
        "argv": argv,
        "started_at": started,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json_exclusive(path: Path, payload: dict) -> None:
    """Durably create one validator result below an existing attempt directory."""

    parent = path.parent.resolve(strict=True)
    if path.parent.is_symlink() or parent != path.parent.absolute():
        raise RuntimeError(f"validator output parent is a symlink or alias: {path.parent}")
    data = (json.dumps(payload, indent=2, sort_keys=True) + "\n").encode("utf-8")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        offset = 0
        while offset < len(data):
            offset += os.write(fd, data[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)


def plist(path: Path, key: str) -> dict:
    return run(["/usr/libexec/PlistBuddy", "-c", f"Print :{key}", str(path)], timeout=30)


def team_id(codesign_display: dict) -> str | None:
    text = "\n".join([codesign_display.get("stdout", ""), codesign_display.get("stderr", "")])
    match = re.search(r"^TeamIdentifier=(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def command_text(result: dict) -> str:
    return "\n".join([result.get("stdout", ""), result.get("stderr", "")])


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def require_command_ok(result: dict, label: str, failures: list[str], accepted_exit_codes: set[int] | None = None) -> None:
    accepted = accepted_exit_codes or {0}
    require(result["exit_code"] in accepted, f"{label} exit code {result['exit_code']} not in {sorted(accepted)}", failures)


def require_contains(result: dict, needle: str, label: str, failures: list[str]) -> None:
    require(needle in command_text(result), f"{label} missing expected text {needle!r}", failures)


def require_arm64(result: dict, label: str, failures: list[str]) -> None:
    require_command_ok(result, label, failures)
    require("arm64" in command_text(result), f"{label} is not arm64-capable", failures)


def require_cask_provenance(result: dict, label: str, expected_url: str, expected_sha256: str, failures: list[str]) -> None:
    require_command_ok(result, f"{label} Homebrew cask JSON", failures)
    text = command_text(result)
    require(expected_url in text, f"{label} cask provenance missing expected URL", failures)
    require(expected_sha256 in text, f"{label} cask provenance missing expected sha256", failures)


def require_cask_exact(result: dict, label: str, expected_version: str, expected_url: str, expected_sha256: str, failures: list[str]) -> None:
    require_command_ok(result, f"{label} Homebrew cask JSON", failures)
    try:
        payload = json.loads(result["stdout"])
        casks = payload.get("casks", [])
        cask = casks[0] if casks else {}
    except json.JSONDecodeError:
        failures.append(f"{label} Homebrew cask JSON is invalid")
        return
    require(cask.get("version") == expected_version, f"{label} cask version mismatch: {cask.get('version')!r}", failures)
    artifacts_text = json.dumps(cask.get("artifacts", []), sort_keys=True)
    require(expected_url in artifacts_text or expected_url in json.dumps(cask, sort_keys=True), f"{label} cask exact metadata missing URL", failures)
    require(expected_sha256 in json.dumps(cask, sort_keys=True), f"{label} cask exact metadata missing sha256", failures)


def fail_before_target(reason: str, path: Path | None = None, output: Path | None = None) -> int:
    payload = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "validation_status": "failed",
        "validation_failures": [reason],
        "target_invocations_started": False,
        "toolchain_verifier_mode": "pure-validator-of-native-launcher-results",
        "target_results_path": str(path) if path else None,
    }
    if output is not None:
        write_json_exclusive(output, payload)
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 98


def native_command_result(row: dict) -> dict:
    result = dict(row)
    if "exit_code" not in result and "child_exit_code" in result:
        result["exit_code"] = result["child_exit_code"]
    for stream in ("stdout", "stderr"):
        if stream not in result:
            stream_path = result.get(f"{stream}_path")
            if stream_path and Path(stream_path).exists():
                result[stream] = Path(stream_path).read_text(encoding="utf-8", errors="replace").strip()
            else:
                result[stream] = ""
    return result


def regular_nofollow(path: Path, *, allow_empty: bool = False) -> bool:
    try:
        metadata = path.lstat()
    except OSError:
        return False
    return stat.S_ISREG(metadata.st_mode) and not path.is_symlink() and (allow_empty or metadata.st_size > 0)


def _under(path: Path, directory: Path) -> bool:
    try:
        path.resolve(strict=True).relative_to(directory.resolve(strict=True))
        return True
    except (FileNotFoundError, ValueError):
        return False


def _expanded(value: str, attempt_dir: Path) -> str:
    return value.replace("${ATTEMPT_DIR}", str(attempt_dir)).replace("${REPO_ROOT}", str(ROOT))


def _validate_native_log(
    evidence: object,
    rows: list[dict],
    attempt_dir: Path,
    failures: list[str],
) -> None:
    expected_path = attempt_dir / "logs/native-stage0-launcher.jsonl"
    if not isinstance(evidence, dict):
        failures.append("target-results native log evidence is missing")
        return
    if set(evidence) != {"path", "sha256", "byte_count", "row_count", "command_ids"}:
        failures.append("target-results native log evidence field set mismatch")
    if evidence.get("path") != str(expected_path):
        failures.append("target-results native log path mismatch")
    if evidence.get("row_count") != len(rows) or evidence.get("command_ids") != [row.get("command_id") for row in rows]:
        failures.append("target-results native log inventory mismatch")
    if not regular_nofollow(expected_path):
        failures.append("target-results native log is missing, empty, or unsafe")
        return
    raw = expected_path.read_bytes()
    if evidence.get("byte_count") != len(raw) or evidence.get("sha256") != hashlib.sha256(raw).hexdigest():
        failures.append("target-results native log byte/hash binding mismatch")
    if not raw.endswith(b"\n"):
        failures.append("target-results native log is not newline terminated")
        return
    lines = raw.splitlines()
    if len(lines) != len(rows):
        failures.append("target-results native log line count mismatch")
        return
    for index, (line, row) in enumerate(zip(lines, rows)):
        try:
            observed = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            failures.append(f"target-results native log row {index} is malformed: {exc}")
            continue
        expected = dict(row)
        expected.pop("report_sha256", None)
        if observed != expected:
            failures.append(f"target-results native log row {index} differs from its report row")


def validate_target_results_inventory(target_results: dict, path: Path) -> list[str]:
    failures: list[str] = []
    attempt_dir = path.parent.parent
    plan = load_plan()
    expected_ids = plan["row_sets"]["toolchain_validation"]
    expected_specs = plan["commands"][: len(expected_ids)]
    expected_root = ROOT / ".build/app-icon-calibration/02/attempts"
    if not _under(attempt_dir, expected_root):
        failures.append("target-results path is not under a fresh native attempt directory")
    if path != attempt_dir / "validation/native-target-results.json":
        failures.append("target-results path is not the exact fixed attempt validation path")
    expected_root_keys = {
        "schema_version", "producer", "row_set", "expected_command_ids",
        "attempt_id", "attempt_dir", "dag_hash", "fixed_plan_sha256",
        "native_log_evidence", "reports",
    }
    if set(target_results) != expected_root_keys:
        failures.append("target-results root field set mismatch")
    if target_results.get("schema_version") != 1 or target_results.get("producer") != "cal02-native-stage0-launcher":
        failures.append("target-results producer/schema mismatch")
    if target_results.get("row_set") != "toolchain-validation-input-v1" or target_results.get("expected_command_ids") != expected_ids:
        failures.append("target-results row-set metadata mismatch")
    if target_results.get("attempt_id") != "CAL02-A1" or target_results.get("attempt_dir") != str(attempt_dir):
        failures.append("target-results attempt metadata mismatch")
    if target_results.get("dag_hash") != fixed_dag_sha256(plan):
        failures.append("target-results DAG hash mismatch")
    if target_results.get("fixed_plan_sha256") != canonical_sha(plan):
        failures.append("target-results fixed plan hash mismatch")
    try:
        manifest = json.loads(NATIVE_CONTENT_MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        failures.append(f"reviewed native content manifest is unreadable: {exc}")
        manifest = {}
    rows = target_results.get("reports")
    if not isinstance(rows, list) or [row.get("command_id") for row in rows] != expected_ids:
        failures.append("target-results command inventory/order mismatch")
        rows = []
    for spec, row in zip(expected_specs, rows):
        command_id = spec["id"]
        if not isinstance(row, dict) or set(row) != NATIVE_REPORT_FIELDS:
            failures.append(f"{command_id} native report field set mismatch")
            if not isinstance(row, dict):
                continue
        expected_argv = [_expanded(value, attempt_dir) for value in spec["argv"]]
        expected_report = Path(_expanded(spec["report_path"], attempt_dir))
        expected_stdout = Path(str(expected_report) + ".stdout")
        expected_stderr = Path(str(expected_report) + ".stderr")
        if row.get("schema_version") != 1 or row.get("launcher") != "cal02-native-stage0-launcher":
            failures.append(f"{command_id} native report schema/producer mismatch")
        if row.get("command_id") != command_id or row.get("command_index") != spec["index"]:
            failures.append(f"{command_id} command identity/index mismatch")
        if row.get("outcome") != "passed" or row.get("child_exit_code") != 0:
            failures.append(f"{command_id} report did not pass cleanly")
        if row.get("target") != spec["target"] or row.get("argv") != expected_argv:
            failures.append(f"{command_id} target/argv differs from fixed DAG")
        try:
            expected_spawn = expected_spawn_argv(spec, attempt_dir)
        except (KeyError, TypeError, ValueError) as exc:
            failures.append(f"{command_id} process-policy mapping is invalid: {exc}")
            expected_spawn = []
        if row.get("spawn_argv") != expected_spawn:
            failures.append(f"{command_id} spawn argv differs from the exact process-policy envelope")
        if row.get("spawn_argv_sha256") != canonical_sha(expected_spawn):
            failures.append(f"{command_id} spawn argv hash mismatch")
        if row.get("process_policy_sha256") != canonical_sha(fixed_process_policy(plan)):
            failures.append(f"{command_id} fixed process-policy hash mismatch")
        if row.get("dag_hash") != target_results.get("dag_hash") or row.get("fixed_plan_sha256") != target_results.get("fixed_plan_sha256"):
            failures.append(f"{command_id} plan/DAG hash mismatch")
        if row.get("attempt_id") != "CAL02-A1" or row.get("attempt_dir") != str(attempt_dir):
            failures.append(f"{command_id} attempt binding mismatch")
        if row.get("argv_sha256") != canonical_sha(expected_argv):
            failures.append(f"{command_id} argv hash mismatch")
        for key, manifest_key in (
            ("production_launcher_source_sha256", "production_launcher_source_sha256"),
            ("production_launcher_binary_sha256", "production_launcher_binary_sha256"),
            ("static_audit_sha256", "static_audit_sha256"),
            ("frozen_proof_manifest_sha256", "frozen_proof_manifest_sha256"),
        ):
            if not manifest.get(manifest_key) or row.get(key) != manifest.get(manifest_key):
                failures.append(f"{command_id} reviewed {key} binding mismatch")
        if row.get("report_path_under_attempt_dir") is not True or Path(row.get("report_path", "")) != expected_report or not regular_nofollow(expected_report):
            failures.append(f"{command_id} report file/path is missing or unsafe")
        elif row.get("report_sha256") != sha256(expected_report):
            failures.append(f"{command_id} report hash mismatch")
        else:
            try:
                raw_report = json.loads(expected_report.read_text(encoding="utf-8"))
                expected_raw = dict(row)
                expected_raw.pop("report_sha256", None)
                if raw_report != expected_raw:
                    failures.append(f"{command_id} report file differs from its inventory row")
            except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                failures.append(f"{command_id} report file is malformed: {exc}")
        for stream in ("stdout", "stderr"):
            stream_path = Path(row.get(f"{stream}_path", ""))
            expected_stream = expected_stdout if stream == "stdout" else expected_stderr
            if stream_path != expected_stream or not regular_nofollow(stream_path, allow_empty=True):
                failures.append(f"{command_id} {stream} evidence is missing or unsafe")
            elif row.get(f"{stream}_sha256") != sha256(stream_path):
                failures.append(f"{command_id} {stream} hash mismatch")
        if row.get("output_artifact_hashes") != []:
            failures.append(f"{command_id} unexpected output artifact inventory")
        if row.get("violations") != [] or row.get("cleanup_identity_failures") != []:
            failures.append(f"{command_id} contains sentinel/cleanup violations")
        if row.get("direct_child_pid_dead") is not True or row.get("final_group_absent") is not True:
            failures.append(f"{command_id} lacks complete child/process-group absence proof")
        if not isinstance(row.get("child_live"), dict) or row.get("sample_count", 0) <= 0:
            failures.append(f"{command_id} lacks nonempty child/sentinel coverage")
        samples = row.get("samples")
        if not isinstance(samples, list) or len(samples) != row.get("sample_count"):
            failures.append(f"{command_id} sample inventory/count mismatch")
        else:
            starts: list[float] = []
            for sample in samples:
                try:
                    start = float(sample.get("monotonic_seconds"))
                    latency = float(sample.get("api_latency_seconds"))
                except (AttributeError, TypeError, ValueError):
                    failures.append(f"{command_id} sample timing is malformed")
                    continue
                if not math.isfinite(start) or not math.isfinite(latency) or latency < 0 or latency > 0.25:
                    failures.append(f"{command_id} sample timing exceeds the sentinel contract")
                starts.append(start)
            if any(later <= earlier or later - earlier > 0.25 for earlier, later in zip(starts, starts[1:])):
                failures.append(f"{command_id} sample cadence is non-monotonic or exceeds 250 ms")
        api_latencies = row.get("api_latency_seconds")
        if not isinstance(api_latencies, list) or not api_latencies:
            failures.append(f"{command_id} API latency evidence is empty")
        else:
            try:
                numeric_latencies = [float(value) for value in api_latencies]
            except (TypeError, ValueError):
                numeric_latencies = []
                failures.append(f"{command_id} API latency evidence is malformed")
            if numeric_latencies:
                if any(not math.isfinite(value) or value < 0 or value > 0.25 for value in numeric_latencies):
                    failures.append(f"{command_id} API latency exceeds 250 ms")
                try:
                    reported_max = float(row.get("max_api_latency_seconds"))
                except (TypeError, ValueError):
                    reported_max = -1.0
                if abs(reported_max - max(numeric_latencies)) > 1e-12:
                    failures.append(f"{command_id} max API latency evidence mismatch")
        if not isinstance(row.get("baseline_identity"), dict) or not isinstance(row.get("final_identity"), dict):
            failures.append(f"{command_id} baseline/final identity is unresolved")
        if not isinstance(row.get("focus_timeline"), list) or not row.get("focus_timeline"):
            failures.append(f"{command_id} focus timeline is empty")
        if not isinstance(row.get("activation_events"), list) or not isinstance(row.get("session_events"), list):
            failures.append(f"{command_id} event evidence is malformed")
        elif row.get("session_events"):
            failures.append(f"{command_id} contains session/sleep events")
        if not isinstance(row.get("target_windows"), list) or row.get("target_windows"):
            failures.append(f"{command_id} contains target windows or malformed target-window evidence")
        try:
            grace_seconds = float(row.get("post_exit_grace_seconds_measured"))
        except (TypeError, ValueError):
            grace_seconds = -1.0
        if not (grace_seconds >= 0.95):
            failures.append(f"{command_id} post-exit grace is too short")
        watchdog = row.get("watchdog")
        if not isinstance(watchdog, dict) or watchdog.get("fired") is not False:
            failures.append(f"{command_id} watchdog evidence is not clean")
    _validate_native_log(target_results.get("native_log_evidence"), rows, attempt_dir, failures)
    return failures


def app_signature(app_path: Path) -> dict:
    verify = run(["/usr/bin/codesign", "--verify", "--deep", "--strict", "--verbose=2", str(app_path)], timeout=120)
    display = run(["/usr/bin/codesign", "-dv", "--verbose=4", str(app_path)], timeout=120)
    assess = run(["/usr/sbin/spctl", "--assess", "--type", "execute", "--verbose=4", str(app_path)], timeout=120)
    return {
        "codesign_verify_deep_strict": verify,
        "codesign_display": display,
        "team_id": team_id(display),
        "spctl_execute": assess,
    }


def code_signature(path: Path) -> dict:
    verify = run(["/usr/bin/codesign", "--verify", "--strict", "--verbose=2", str(path)], timeout=120)
    display = run(["/usr/bin/codesign", "-dv", "--verbose=4", str(path)], timeout=120)
    return {
        "codesign_verify_strict": verify,
        "codesign_display": display,
        "team_id": team_id(display),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-results", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    target_results_path = Path(args.target_results)
    if not target_results_path.exists():
        return fail_before_target("verify_toolchain target-results JSON is missing; pure validator cannot launch targets", target_results_path, args.output)
    target_results = json.loads(target_results_path.read_text(encoding="utf-8"))
    inventory_failures = validate_target_results_inventory(target_results, target_results_path)
    if inventory_failures:
        return fail_before_target("; ".join(inventory_failures), target_results_path, args.output)
    rows = target_results["reports"]
    collected = {row["command_id"]: native_command_result(row) for row in rows}

    blender_app = Path("/Applications/Blender.app")
    blender = blender_app / "Contents/MacOS/Blender"
    inkscape_app = Path("/Applications/Inkscape.app")
    inkscape = inkscape_app / "Contents/MacOS/inkscape"
    icon_app = Path("/Users/miyawaki/Applications/Icon Composer 2 Beta.app")
    icon_info = icon_app / "Contents/Info.plist"
    ictool = icon_app / "Contents/Executables/ictool"
    icon_exec = icon_app / "Contents/MacOS/Icon Composer"
    codex_policy = Path("/Users/miyawaki/.codex/policies/apple-app-icon-design.md")
    blender_info = blender_app / "Contents/Info.plist"
    inkscape_info = inkscape_app / "Contents/Info.plist"

    blender_version = collected.get("toolchain_blender_version", {"exit_code": 99, "stdout": "", "stderr": "missing supervised target result"})
    inkscape_version = collected.get("toolchain_inkscape_version", {"exit_code": 99, "stdout": "", "stderr": "missing supervised target result"})
    icon_short_version = plist(icon_info, "CFBundleShortVersionString")
    icon_build = plist(icon_info, "CFBundleVersion")
    icon_bundle_id = plist(icon_info, "CFBundleIdentifier")
    blender_bundle_id = plist(blender_info, "CFBundleIdentifier")
    inkscape_bundle_id = plist(inkscape_info, "CFBundleIdentifier")
    blender_signature = app_signature(blender_app)
    inkscape_signature = app_signature(inkscape_app)
    icon_signature = app_signature(icon_app)
    ictool_signature = code_signature(ictool)
    ictool_version = collected.get("toolchain_ictool_version", {"exit_code": 99, "stdout": "", "stderr": "missing supervised target result"})
    ictool_help = collected.get("toolchain_ictool_help", {"exit_code": 99, "stdout": "", "stderr": "missing supervised target result"})
    blender_file = run(["/usr/bin/file", str(blender)], timeout=30)
    inkscape_file = run(["/usr/bin/file", str(inkscape)], timeout=30)
    icon_file = run(["/usr/bin/file", str(icon_exec)], timeout=30)
    ictool_file = run(["/usr/bin/file", str(ictool)], timeout=30)
    blender_cask_json = run(["/opt/homebrew/bin/brew", "info", "--cask", "--json=v2", "blender"], timeout=120)
    inkscape_cask_json = run(["/opt/homebrew/bin/brew", "info", "--cask", "--json=v2", "inkscape"], timeout=120)
    icon_dmg_sha = sha256(ROOT / ".build/app-icon-calibration/01/installers/Icon_Composer_2_beta_4.dmg")
    failures: list[str] = []

    lock = {
        "schema_version": 1,
        "calibration": "02",
        "generated_at": utc_now(),
        "toolchain_verifier_mode": "pure-validator-of-stage0-supervised-target-outputs",
        "attempt_id": target_results["attempt_id"],
        "attempt_dir": target_results["attempt_dir"],
        "dag_hash": target_results["dag_hash"],
        "fixed_plan_sha256": target_results["fixed_plan_sha256"],
        "native_log_evidence": target_results["native_log_evidence"],
        "target_results_path": str(target_results_path),
        "target_results_sha256": sha256(target_results_path),
        "host": run(["/bin/hostname"], timeout=10),
        "platform": {
            "system": platform.system(),
            "machine": platform.machine(),
            "mac_ver": platform.mac_ver()[0],
        },
        "git": {
            "root": str(ROOT),
            "branch": run(["/usr/bin/git", "-C", str(ROOT), "branch", "--show-current"], timeout=30),
            "head": run(["/usr/bin/git", "-C", str(ROOT), "rev-parse", "HEAD"], timeout=30),
            "origin": run(["/usr/bin/git", "-C", str(ROOT), "remote", "get-url", "origin"], timeout=30),
        },
        "policy_gap": {
            "codex_apple_app_icon_policy_path": str(codex_policy),
            "codex_apple_app_icon_policy_exists": codex_policy.exists(),
            "substitute_provider_policy_used": False,
            "operative_policy_source": "repository workflow plus current Apple primary guidance",
            "current_apple_primary_guidance_checked": [
                "https://developer.apple.com/design/human-interface-guidelines/app-icons",
                "https://developer.apple.com/videos/play/wwdc2025/361/",
                "https://developer.apple.com/videos/play/wwdc2026/8012/"
            ]
        },
        "pinned_provenance": {
            "blender_cask": {
                "expected_version": "5.2.0",
                "expected_url": EXPECTED["blender"]["cask_url"],
                "expected_sha256": EXPECTED["blender"]["cask_sha256"],
                "homebrew_cask_json": blender_cask_json,
            },
            "inkscape_cask": {
                "expected_version": "1.4.4",
                "expected_url": EXPECTED["inkscape"]["cask_url"],
                "expected_sha256": EXPECTED["inkscape"]["cask_sha256"],
                "homebrew_cask_json": inkscape_cask_json,
            },
            "icon_composer_installer": {
                "expected_dmg_sha256": EXPECTED["icon_composer"]["dmg_sha256"],
                "transferred_dmg_path": str(ROOT / ".build/app-icon-calibration/01/installers/Icon_Composer_2_beta_4.dmg"),
                "transferred_dmg_sha256": icon_dmg_sha,
            },
        },
        "blender": {
            "expected_version": "5.2.0 LTS",
            "expected_team_id": EXPECTED["blender"]["team_id"],
            "app_path": str(blender_app),
            "bundle_id": blender_bundle_id,
            "path": str(blender),
            "sha256": sha256(blender),
            "file": blender_file,
            "signature": blender_signature,
            "version_command": blender_version,
            "required_invocation_flags": ["--background", "--disable-autoexec", "--python-exit-code", "1", "--threads", "2"],
        },
        "inkscape": {
            "expected_version": "1.4.4",
            "expected_team_id": EXPECTED["inkscape"]["team_id"],
            "app_path": str(inkscape_app),
            "bundle_id": inkscape_bundle_id,
            "path": str(inkscape),
            "sha256": sha256(inkscape),
            "file": inkscape_file,
            "signature": inkscape_signature,
            "version_command": inkscape_version,
            "mode": "CLI-only"
        },
        "icon_composer": {
            "expected_version": "2.0",
            "expected_build": "121",
            "expected_release": "beta 4",
            "expected_team_id": "59GAB85EFG",
            "bundle_path": str(icon_app),
            "bundle_id": icon_bundle_id,
            "short_version": icon_short_version,
            "build": icon_build,
            "executable_path": str(icon_exec),
            "executable_sha256": sha256(icon_exec),
            "file": icon_file,
            "signature": icon_signature,
            "actual_team_id": icon_signature["team_id"],
            "team_id_matches_expected": icon_signature["team_id"] == EXPECTED["icon_composer"]["team_id"],
            "gui_allowed": False
        },
        "ictool": {
            "expected_version": "2.0",
            "expected_build": "121",
            "expected_design_generation": 27,
            "path": str(ictool),
            "sha256": sha256(ictool),
            "file": ictool_file,
            "signature": ictool_signature,
            "version_command": ictool_version,
            "help_command": ictool_help
        },
    }
    require(platform.system() == "Darwin", f"platform.system mismatch: {platform.system()!r}", failures)
    require(platform.machine() == "arm64", f"platform.machine mismatch: {platform.machine()!r}", failures)
    require_command_ok(blender_version, "Blender version", failures)
    require_contains(blender_version, EXPECTED["blender"]["version"], "Blender version", failures)
    require_command_ok(blender_bundle_id, "Blender bundle id plist", failures)
    require(blender_bundle_id["stdout"] == EXPECTED["blender"]["bundle_id"], "Blender bundle ID mismatch", failures)
    require_arm64(blender_file, "Blender executable file", failures)
    require_command_ok(blender_signature["codesign_verify_deep_strict"], "Blender codesign verify", failures)
    require_command_ok(blender_signature["codesign_display"], "Blender codesign display", failures)
    require_command_ok(blender_signature["spctl_execute"], "Blender spctl", failures)
    require(blender_signature["team_id"] == EXPECTED["blender"]["team_id"], "Blender Team ID mismatch", failures)
    require_cask_provenance(
        blender_cask_json,
        "Blender",
        EXPECTED["blender"]["cask_url"],
        EXPECTED["blender"]["cask_sha256"],
        failures,
    )
    require_cask_exact(
        blender_cask_json,
        "Blender",
        EXPECTED["blender"]["cask_version"],
        EXPECTED["blender"]["cask_url"],
        EXPECTED["blender"]["cask_sha256"],
        failures,
    )

    require_command_ok(inkscape_version, "Inkscape version", failures)
    require_contains(inkscape_version, EXPECTED["inkscape"]["version"], "Inkscape version", failures)
    require_command_ok(inkscape_bundle_id, "Inkscape bundle id plist", failures)
    require(inkscape_bundle_id["stdout"] == EXPECTED["inkscape"]["bundle_id"], "Inkscape bundle ID mismatch", failures)
    require_arm64(inkscape_file, "Inkscape executable file", failures)
    require_command_ok(inkscape_signature["codesign_verify_deep_strict"], "Inkscape codesign verify", failures)
    require_command_ok(inkscape_signature["codesign_display"], "Inkscape codesign display", failures)
    require_command_ok(inkscape_signature["spctl_execute"], "Inkscape spctl", failures)
    require(inkscape_signature["team_id"] == EXPECTED["inkscape"]["team_id"], "Inkscape Team ID mismatch", failures)
    require_cask_provenance(
        inkscape_cask_json,
        "Inkscape",
        EXPECTED["inkscape"]["cask_url"],
        EXPECTED["inkscape"]["cask_sha256"],
        failures,
    )
    require_cask_exact(
        inkscape_cask_json,
        "Inkscape",
        EXPECTED["inkscape"]["cask_version"],
        EXPECTED["inkscape"]["cask_url"],
        EXPECTED["inkscape"]["cask_sha256"],
        failures,
    )

    require_command_ok(icon_short_version, "Icon Composer short version plist", failures)
    require_command_ok(icon_build, "Icon Composer build plist", failures)
    require(icon_short_version["stdout"] == EXPECTED["icon_composer"]["version"], "Icon Composer short version mismatch", failures)
    require(icon_build["stdout"] == EXPECTED["icon_composer"]["build"], "Icon Composer build mismatch", failures)
    require(icon_bundle_id["stdout"] == EXPECTED["icon_composer"]["bundle_id"], "Icon Composer bundle ID mismatch", failures)
    require_arm64(icon_file, "Icon Composer executable file", failures)
    require_command_ok(icon_signature["codesign_verify_deep_strict"], "Icon Composer codesign verify", failures)
    require_command_ok(icon_signature["codesign_display"], "Icon Composer codesign display", failures)
    require_command_ok(icon_signature["spctl_execute"], "Icon Composer spctl valid-code assessment", failures, accepted_exit_codes={3})
    require_contains(icon_signature["spctl_execute"], "code is valid", "Icon Composer spctl", failures)
    require(icon_signature["team_id"] == EXPECTED["icon_composer"]["team_id"], "Icon Composer Team ID mismatch", failures)
    require(icon_dmg_sha == EXPECTED["icon_composer"]["dmg_sha256"], "Icon Composer transferred DMG sha256 mismatch", failures)

    require_command_ok(ictool_version, "ictool version", failures)
    require_arm64(ictool_file, "ictool executable file", failures)
    require_command_ok(ictool_signature["codesign_verify_strict"], "ictool codesign verify", failures)
    require_command_ok(ictool_signature["codesign_display"], "ictool codesign display", failures)
    require(ictool_signature["team_id"] == EXPECTED["icon_composer"]["team_id"], "ictool Team ID mismatch", failures)
    require_contains(ictool_version, EXPECTED["icon_composer"]["version"], "ictool version", failures)
    require_contains(ictool_version, EXPECTED["icon_composer"]["build"], "ictool build", failures)
    require_command_ok(ictool_help, "ictool help", failures)
    require_contains(ictool_help, "--design-generation <26 or 27>", "ictool generation support", failures)

    lock["validation_status"] = "passed" if not failures else "failed"
    lock["validation_failures"] = failures
    out = args.output
    expected_out = target_results_path.parent / "toolchain-lock.validated.json"
    if out.absolute() != expected_out.absolute():
        failures.append("toolchain validator output path does not match the fixed attempt artifact")
        lock["validation_status"] = "failed"
        lock["validation_failures"] = failures
    if out.parent != target_results_path.parent or not _under(out.parent, target_results_path.parent.parent):
        failures.append("toolchain validator output path escaped attempt root")
        lock["validation_status"] = "failed"
        lock["validation_failures"] = failures
    write_json_exclusive(out, lock)
    print(out)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
