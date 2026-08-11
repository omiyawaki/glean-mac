#!/usr/bin/env python3
"""Independent static read-only audit before the first CP02 mechanical run."""

from __future__ import annotations

import json
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
SCRIPTS = CAL / "scripts"
SUPERVISOR_BIN = ROOT / ".build/app-icon-calibration/02/bin/focus_supervisor"
SUPERVISOR_SELF_TEST = ROOT / ".build/app-icon-calibration/02/logs/focus-supervisor-selftest.json"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    failures: list[str] = []
    files = {path.name: text(path) for path in SCRIPTS.glob("*") if path.is_file()}
    script_hashes = {
        str(path.relative_to(ROOT)): sha256(path)
        for path in sorted(SCRIPTS.glob("*"))
        if path.is_file()
    }
    operative_files = {name: body for name, body in files.items() if name != "audit_static_cp02.py"}
    joined = "\n".join(operative_files.values())
    forbidden_icon_helper = "create_" + "cp02_icon.py"
    forbidden_roundtrip_icon = "RoundTrip" + ".icon"
    forbidden_old_solver = "SWEEP" + "_LINE"
    forbidden_old_engine = "BLENDER_EEVEE" + "_NEXT"
    forbidden_policy_provider = "Gr" + "ok"

    require(forbidden_icon_helper not in files, "synthetic Icon Composer document helper is still present", failures)
    require(forbidden_roundtrip_icon not in joined, "synthetic RoundTrip icon path still referenced", failures)
    require("ArchivalPacket.icon" in files["verify_cp02_stage0.py"], "frozen ArchivalPacket.icon render path missing", failures)
    require("REFERENCE_3D" in files["create_cp02_blend.py"], "REFERENCE_3D scene root missing from create script", failures)
    require("CAMERAS_AND_LANDMARKS" in files["create_cp02_blend.py"], "CAMERAS_AND_LANDMARKS scene root missing from create script", failures)
    require("ICON_VECTOR" in files["create_cp02_blend.py"], "ICON_VECTOR scene root missing from create script", failures)
    require("CP02_Unrelated_3D_probe" in files["create_cp02_blend.py"], "sanctioned unrelated 3D probe missing", failures)
    require('"CDT"' in files["create_cp02_blend.py"], "Blender CDT fill solver not created", failures)
    require("REQUIRED_FILL_SOLVER = \"CDT\"" in files["cp02_contract.py"], "contract does not require CDT", failures)
    require("EXPECTED_ROOTS = [\"REFERENCE_3D\", \"CAMERAS_AND_LANDMARKS\", \"ICON_VECTOR\"]" in files["cp02_contract.py"], "contract does not require exact scene roots", failures)
    require("focus_sentinel.py" not in files, "Python/AppleScript focus sentinel remains present", failures)
    require("window_probe.swift" not in files, "old standalone window probe remains present", failures)
    require("focus_supervisor.swift" in files, "native Swift focus supervisor missing", failures)
    require("run_focus_supervisor.sh" in files, "focus supervisor compile/run wrapper missing", failures)
    supervisor = files.get("focus_supervisor.swift", "")
    require("import AppKit" in supervisor and "import CoreGraphics" in supervisor and "import Darwin" in supervisor, "Swift supervisor does not import the required native frameworks", failures)
    require("NSWorkspace.shared.frontmostApplication" in supervisor, "Swift supervisor does not baseline with NSWorkspace frontmostApplication", failures)
    require("NSWorkspace.didActivateApplicationNotification" in supervisor, "Swift supervisor does not register activation notification", failures)
    require(supervisor.find("addObserver(forName: NSWorkspace.didActivateApplicationNotification") < supervisor.find("let first = frontmostIdentity()"), "Swift supervisor does not register activation observer before both baseline reads", failures)
    require(supervisor.find("sessionDidResignActiveNotification") < supervisor.find("let first = frontmostIdentity()"), "Swift supervisor does not register session observers before both baseline reads", failures)
    require("cleanBaselineSample" in supervisor and "clean target-window sample before READY failed" in supervisor, "Swift supervisor lacks clean target-window sample before READY", failures)
    require("CGWindowListCopyWindowInfo([.optionOnScreenOnly]" in supervisor, "Swift supervisor does not use optionOnScreenOnly CGWindowList", failures)
    require("proc_pidpath" in supervisor, "Swift supervisor lacks proc_pidpath fallback", failures)
    require("canonicalContentsRoots" in supervisor and ".app/Contents/" in supervisor, "Swift supervisor does not match canonical app Contents roots", failures)
    require("pathMatchesCanonicalRoot" in supervisor, "Swift supervisor lacks canonical target path matching", failures)
    require("POSIX_SPAWN_SETPGROUP" in supervisor and "kill(-pid" in supervisor, "Swift supervisor does not isolate and terminate only target process group", failures)
    require("Pipe()" in supervisor and "standardInput = stdinPipe" in supervisor and "emitPipeMessage" in supervisor, "Swift supervisor/probe contract is not pipe-based", failures)
    require("fcntl(STDIN_FILENO, F_SETFL" in supervisor, "Swift probe stdin pipe is not nonblocking", failures)
    require("signal(SIGPIPE, SIG_IGN)" in supervisor, "Swift supervisor does not make broken pipe nonfatal", failures)
    require("missing initial heartbeat" in supervisor, "Swift supervisor does not fail on missing initial heartbeat", failures)
    require("heartbeat stall exceeded 500 ms" in supervisor, "Swift supervisor lacks heartbeat-stall failure", failures)
    require("max sample gap exceeded 250 ms" in supervisor, "Swift supervisor lacks max-sample-gap failure", failures)
    require("terminateProbe" in supervisor and "failed to terminate/reap stalled probe" in supervisor, "Swift supervisor cannot terminate/reap stalled probe", failures)
    require("rename(tmp.path, url.path)" in supervisor, "writeAtomicJSON does not use overwrite-capable atomic rename", failures)
    require("try writeAtomicJSON([\"status\": \"READY\"" in supervisor, "READY write errors may be swallowed", failures)
    require("try emitPipeMessage(heartbeat)" in supervisor, "heartbeat pipe errors may be swallowed", failures)
    require("probe-samples.json" in supervisor, "Swift probe does not persist samples once at finalization", failures)
    require("nextSampleDeadline += pollIntervalSeconds" in supervisor, "Swift probe does not use absolute-deadline cadence", failures)
    require("api_latency_seconds" in supervisor, "Swift supervisor does not record API latency", failures)
    require("malformed required CoreGraphics window fields" in supervisor, "Swift supervisor does not fail on malformed required CGWindow fields", failures)
    require("window_number" in supervisor and "layer" in supervisor and "bounds" in supervisor and "alpha" in supervisor, "Swift supervisor does not record full target window row fields", failures)
    require("probe FINAL message missing after drain" in supervisor, "Swift supervisor does not fully drain probe FINAL after exit", failures)
    require("try writeAtomicJSON(report, to: reportPath)" in supervisor, "report write errors may be swallowed", failures)
    require("--self-test" in supervisor, "Swift supervisor lacks self-test mode", failures)
    require("sleep_sampling_collects_200_policy_samples" in supervisor, "Swift supervisor self-test does not require 200 policy samples", failures)
    require("non_target_focus_transition_allowed" in supervisor, "Swift supervisor self-test does not prove non-target foreground changes are allowed", failures)
    require("injected_target_frontmost_matching_fails_closed" in supervisor, "Swift supervisor self-test lacks injected target-frontmost matching", failures)
    require("injected_target_window_matching_fails_closed" in supervisor, "Swift supervisor self-test lacks injected target-window matching", failures)
    require("probe_stall_fails_closed" in supervisor, "Swift supervisor self-test lacks probe-stall case", failures)
    require("timeout_reaping_fails_closed" in supervisor, "Swift supervisor self-test lacks timeout/reaping case", failures)
    require("binary_sha256" in supervisor, "Swift supervisor self-test lacks binary hash evidence", failures)
    require("target application became frontmost" in supervisor, "Swift supervisor does not fail on target-owned frontmost application", failures)
    require("target activation notification observed" in supervisor, "Swift supervisor does not fail on target activation notifications", failures)
    require("focus_transition_timeline" in supervisor, "Swift supervisor does not preserve focus-transition timeline", failures)
    require("frontmost_is_target" in supervisor, "Swift supervisor does not record target-owned frontmost classification", failures)
    require("baseline_is_target" in supervisor and "final_is_target" in supervisor, "Swift supervisor does not record baseline/final target ownership", failures)
    forbidden_supervisor_terms = [
        "osascript",
        "System Events",
        "NSApplication",
        "LaunchServices",
        "/usr/bin/open",
        "AXUIElement",
    ]
    for term in forbidden_supervisor_terms:
        require(term not in joined, f"forbidden supervisor/API term remains: {term}", failures)
    require("fputs(stdout, stdout)" not in supervisor, "Swift supervisor still has stdout shadowing compile error", failures)
    require("PROC_PIDPATHINFO_MAXSIZE" not in supervisor, "Swift supervisor uses unavailable proc_pidpath macro", failures)
    require("WIFEXITED" not in supervisor and "WEXITSTATUS" not in supervisor and "WIFSIGNALED" not in supervisor and "WTERMSIG" not in supervisor, "Swift supervisor uses unavailable wait-status macros", failures)
    require("CAL02_SENTINEL_LOG" in files["run_blender_background.sh"], "Blender wrapper lacks run-specific sentinel log override", failures)
    require("CAL02_SENTINEL_LOG" in files["run_inkscape_cli.sh"], "Inkscape wrapper lacks run-specific sentinel log override", failures)
    require("CAL02_SENTINEL_LOG" in files["run_ictool_headless.sh"], "ictool wrapper lacks run-specific sentinel log override", failures)
    require("run_focus_supervisor.sh" in files["run_blender_background.sh"], "Blender wrapper does not route through native supervisor", failures)
    require("run_focus_supervisor.sh" in files["run_inkscape_cli.sh"], "Inkscape wrapper does not route through native supervisor", failures)
    require("run_focus_supervisor.sh" in files["run_ictool_headless.sh"], "ictool wrapper does not route through native supervisor", failures)
    require("run_inkscape_cli.sh" in files["verify_toolchain.py"], "toolchain verifier does not sentinel-route Inkscape version", failures)
    require("run_ictool_headless.sh" in files["verify_toolchain.py"], "toolchain verifier does not sentinel-route ictool version/help", failures)
    require("return 0 if not failures else 1" in files["verify_toolchain.py"], "toolchain verifier does not fail nonzero on validation drift", failures)
    require('platform.system() == "Darwin"' in files["verify_toolchain.py"], "toolchain verifier does not enforce Darwin", failures)
    require('platform.machine() == "arm64"' in files["verify_toolchain.py"], "toolchain verifier does not enforce arm64 host", failures)
    require("require_cask_exact" in files["verify_toolchain.py"], "toolchain verifier does not enforce exact cask metadata version", failures)
    require("Blender bundle ID mismatch" in files["verify_toolchain.py"], "toolchain verifier lacks Blender bundle ID check", failures)
    require("Inkscape bundle ID mismatch" in files["verify_toolchain.py"], "toolchain verifier lacks Inkscape bundle ID check", failures)
    require("Icon Composer bundle ID mismatch" in files["verify_toolchain.py"], "toolchain verifier lacks Icon Composer bundle ID check", failures)
    require("ictool_signature" in files["verify_toolchain.py"], "toolchain verifier lacks independent ictool signature check", failures)
    require("ictool executable file" in files["verify_toolchain.py"], "toolchain verifier lacks independent ictool architecture check", failures)
    require("validate_static_audit_gate" in files["verify_cp02_stage0.py"], "Stage 0 driver does not refuse stale/mismatched static PASS evidence", failures)
    require("operative_script_sha256" in files["verify_cp02_stage0.py"], "Stage 0 driver does not compare operative script hashes", failures)
    require("compiled_supervisor_sha256" in files["verify_cp02_stage0.py"], "Stage 0 driver does not compare compiled supervisor hash", failures)
    require("target_invocations_started" in files["verify_cp02_stage0.py"], "Stage 0 driver does not fail before target invocations on stale audit", failures)
    require("SUPERSAMPLE_SCALE = 4" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks supersampled parity procedure", failures)
    require("ALPHA_THRESHOLD = 128" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks declared alpha threshold", failures)
    require("validate_sentinel_log" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks sentinel policy assertion", failures)
    require("target frontmost sample count" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not reject target frontmost samples", failures)
    require("target activation rows present" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not reject target activation rows", failures)
    require("focus transition timeline" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not require focus-transition timeline", failures)
    require("validate_hash_isolation" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks unrelated-3D hash isolation check", failures)
    require("validate_handle_delta" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks one-handle delta check", failures)
    require("EXPECTED_QUERY_BOUNDS" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks fixed Inkscape query bounds", failures)
    require("inkscape query returned unexpected IDs" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not reject unexpected query IDs", failures)
    require("EXPECTED_GROUP_SVGS" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks per-group SVG filename assertions", failures)
    require("validate_svg_inventory" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks stale SVG inventory rejection", failures)
    require("canonical_audit_state" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks full canonical audit state diff", failures)
    require("pre-edit reopen-survival canonical state changed" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks pre-edit reopen survival equality", failures)
    require("post-edit reopen-survival canonical state changed" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks post-edit reopen survival equality", failures)
    require("reopened-svg-pass-1" in files["verify_cp02_stage0.py"], "Stage 0 determinism is not tied to reopened canonical output", failures)
    require("bpy.data.collections.remove(collection)" in files["create_cp02_blend.py"], "reset_scene does not remove every existing collection", failures)
    require("bpy.context.scene.collection.children.unlink(child)" in files["create_cp02_blend.py"], "reset_scene does not unlink default scene collections", failures)
    require("vector_names = {obj.name for obj in objects}" in files["render_cp02_blend_mask.py"], "Blender mask render does not isolate ICON_VECTOR objects", failures)
    require("obj.hide_render = obj.name not in vector_names" in files["render_cp02_blend_mask.py"], "Blender mask render does not exclude sanctioned unrelated mesh", failures)
    require("delta_rotation_axis_angle" not in files["cp02_contract.py"], "Blender 5.2 unsupported delta_rotation_axis_angle remains in contract", failures)
    require('"spline_point_counts": [4, 3]' in files["cp02_contract.py"], "contract does not lock Cover compound topology", failures)
    require("_check_allowed_custom_props" in files["cp02_contract.py"], "contract lacks fail-closed custom-property allowlisting", failures)
    require("_check_visibility" in files["cp02_contract.py"], "contract lacks render-relevant visibility checks", failures)
    require("_validate_scene_render_state" in files["cp02_contract.py"], "contract lacks scene render/animation state checks", failures)
    require("cal02_named_handle_edit" not in files["edit_cp02_blend.py"], "handle edit script still mutates metadata, not only one handle", failures)
    require("cal02_unrelated_3d_edit" not in files["edit_unrelated_probe.py"], "unrelated 3D edit script still mutates metadata", failures)
    require(forbidden_old_solver not in joined, "old Blender fill solver remains in operative scripts", failures)
    require(forbidden_old_engine not in joined, "unsupported Blender render engine remains in operative scripts", failures)
    require(not re.search(rf"\b{forbidden_policy_provider}\b|\b{forbidden_policy_provider.lower()}\b", joined), "non-Codex provider policy appears in operative scripts", failures)

    supervisor_self_test: dict = {}
    if not SUPERVISOR_SELF_TEST.exists():
        failures.append(f"native supervisor self-test report missing: {SUPERVISOR_SELF_TEST}")
    else:
        supervisor_self_test = read_json(SUPERVISOR_SELF_TEST)
        require(supervisor_self_test.get("status") == "passed", "native supervisor self-test did not pass", failures)
        checks = supervisor_self_test.get("checks", {})
        for check_name in (
            "policy_true_sentinel_evidence",
            "policy_sleep_sentinel_evidence",
            "non_target_focus_transition_allowed",
            "injected_target_frontmost_matching_fails_closed",
            "unique_per_command_logs",
        ):
            require(checks.get(check_name) is True, f"native supervisor self-test missing/passing false: {check_name}", failures)
    supervisor_hash = sha256(SUPERVISOR_BIN)
    require(supervisor_hash is not None, f"compiled native supervisor missing: {SUPERVISOR_BIN}", failures)
    if supervisor_hash is not None and supervisor_self_test:
        require(supervisor_self_test.get("binary_sha256") == supervisor_hash, "compiled supervisor hash does not match self-test binary hash", failures)

    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "audited_files": sorted(files),
        "scope": "static pre-attempt CP02 contract audit; no target executables launched",
        "operative_script_sha256": script_hashes,
        "compiled_supervisor": {
            "path": str(SUPERVISOR_BIN),
            "sha256": supervisor_hash,
            "self_test_path": str(SUPERVISOR_SELF_TEST),
            "self_test": supervisor_self_test,
        },
        "acceptance_exclusions": {
            "generated_cp02_outputs": [
                str(CAL / "control-path/cp02-control.blend"),
                str(CAL / "control-path/svg"),
                str(ROOT / ".build/app-icon-calibration/02/control-path"),
            ],
            "reason": "828cc81/499efaf and generated CP02 outputs are invalid harness provenance until parent acknowledges an independent static PASS; the first post-audit target execution remains CAL02-A1.",
        },
    }
    out = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(out)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
