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
import platform
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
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


def fail_before_target(reason: str, path: Path | None = None) -> int:
    payload = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "validation_status": "failed",
        "validation_failures": [reason],
        "target_invocations_started": False,
        "toolchain_verifier_mode": "pure-validator-of-native-launcher-results",
        "target_results_path": str(path) if path else None,
    }
    auth_failure_path = ROOT / ".build/app-icon-calibration/02/logs/verify-toolchain-unauthorized.json"
    auth_failure_path.parent.mkdir(parents=True, exist_ok=True)
    auth_failure_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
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


def validate_target_results_inventory(target_results: dict, path: Path) -> list[str]:
    failures: list[str] = []
    attempt_dir = path.parent.parent if path.parent.name == "validation" else path.parent
    expected = {
        "toolchain_blender_version": "Blender",
        "toolchain_inkscape_version": "Inkscape",
        "toolchain_ictool_version": "Icon Composer",
        "toolchain_ictool_help": "Icon Composer",
    }
    if target_results.get("producer") not in (None, "cal02-native-stage0-launcher"):
        failures.append(f"unexpected target-results producer: {target_results.get('producer')!r}")
    if not target_results.get("dag_hash"):
        failures.append("target-results missing native launcher DAG hash")
    if str(path).startswith(str(ROOT / ".build/app-icon-calibration/02/attempts")) is False:
        failures.append("target-results path is not under a fresh native attempt directory")
    rows = target_results.get("results") or target_results.get("reports") or []
    by_id = {row.get("id") or row.get("command_id"): row for row in rows}
    observed = [key for key in expected if key in by_id]
    if observed != list(expected):
        failures.append(f"target-results missing exact toolchain command inventory: {observed!r}")
    for command_id, target in expected.items():
        row = by_id.get(command_id, {})
        if row.get("outcome") not in (None, "passed"):
            failures.append(f"{command_id} report did not pass")
        if row.get("exit_code", row.get("child_exit_code", 0)) != 0:
            failures.append(f"{command_id} exit code was not zero")
        if row.get("target") not in (None, target):
            failures.append(f"{command_id} target mapping mismatch: {row.get('target')!r}")
        if not isinstance(row.get("argv"), list):
            failures.append(f"{command_id} argv is not a list")
        if row.get("dag_hash") not in (None, target_results.get("dag_hash")):
            failures.append(f"{command_id} row DAG hash mismatch")
        if row.get("report_path"):
            report_path = Path(row["report_path"])
            if not report_path.is_absolute() or not str(report_path).startswith(str(attempt_dir)):
                failures.append(f"{command_id} report path is outside attempt directory")
            elif report_path.exists():
                observed_hash = sha256(report_path)
                if row.get("report_sha256") not in (None, observed_hash):
                    failures.append(f"{command_id} report hash mismatch")
        if row.get("report_path") and not str(row["report_path"]).startswith(str(attempt_dir)):
            failures.append(f"{command_id} report path is outside attempt directory")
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
    args = parser.parse_args()
    target_results_path = Path(args.target_results)
    if not target_results_path.exists():
        return fail_before_target("verify_toolchain target-results JSON is missing; pure validator cannot launch targets", target_results_path)
    target_results = json.loads(target_results_path.read_text(encoding="utf-8"))
    inventory_failures = validate_target_results_inventory(target_results, target_results_path)
    if inventory_failures:
        return fail_before_target("; ".join(inventory_failures), target_results_path)
    rows = target_results.get("results") or target_results.get("reports") or []
    collected = {row.get("id") or row.get("command_id"): native_command_result(row) for row in rows}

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
    out = target_results_path.parent / "toolchain-lock.validated.json"
    if not str(out.resolve()).startswith(str(target_results_path.parent.parent.resolve()) + "/"):
        failures.append("toolchain validator output path escaped attempt root")
        lock["validation_status"] = "failed"
        lock["validation_failures"] = failures
    out.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(out)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
