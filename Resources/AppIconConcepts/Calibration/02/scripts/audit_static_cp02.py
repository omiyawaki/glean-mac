#!/usr/bin/env python3
"""Independent static read-only audit before the first CP02 mechanical run."""

from __future__ import annotations

import json
import hashlib
import re
import ast
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
SCRIPTS = CAL / "scripts"
SUPERVISOR_BIN = ROOT / ".build/app-icon-calibration/02/bin/focus_supervisor"
SUPERVISOR_SELF_TEST = ROOT / ".build/app-icon-calibration/02/logs/focus-supervisor-selftest.json"
SUPERVISOR_COMPILE_TRANSCRIPT = ROOT / ".build/app-icon-calibration/02/logs/focus-supervisor-compile.txt"
SUPERVISOR_REVIEW_HASH = CAL / "review/focus-supervisor.sha256"
STATIC_GATE_NEGATIVE = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"
REPAIR_MANIFEST = CAL / "review/static-repair-manifest.json"
STATUS_MD = CAL / "STATUS.md"
WORKFLOW_LOG = ROOT / "Resources/AppIconConcepts/ICON_DESIGN_WORKFLOW.md"
FROZEN_PROOF_MANIFEST = CAL / "review/frozen-proof-manifest.json"
PROCESS_INVENTORY = ROOT / ".build/app-icon-calibration/02/logs/target-free-process-inventory.json"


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


def literal_assignment_tuple(source: str, name: str) -> tuple[str, ...]:
    module = ast.parse(source)
    for node in module.body:
        if isinstance(node, ast.Assign):
            if any(isinstance(target, ast.Name) and target.id == name for target in node.targets):
                value = ast.literal_eval(node.value)
                return tuple(value)
    return ()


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
    require("compile_focus_supervisor_preflight.sh" in files, "target-free supervisor compile preflight missing", failures)
    require("check_static_gate.py" in files, "runtime static gate checker missing", failures)
    require("stage0_authorization.py" in files, "per-run Stage 0 authorization module missing", failures)
    require("test_static_gate_negative.py" in files, "target-free static gate negative-test script missing", failures)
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
    require("POSIX_SPAWN_SETPGROUP" in supervisor and "processGroupHasMembers" in supervisor and "kill(-spawned.pgid" in supervisor, "Swift supervisor does not isolate and terminate the full target process group", failures)
    require("fail-fast supervisor violation during target lifetime" in supervisor, "Swift supervisor does not fail-fast terminate on sampled violations", failures)
    require("termination_chronology" in supervisor and "target_pgid" in supervisor and "post_exit_grace_seconds_measured" in supervisor, "Swift supervisor production report lacks termination/PID/grace schema", failures)
    require("Pipe()" in supervisor and "standardInput = stdinPipe" in supervisor and "emitPipeMessage" in supervisor, "Swift supervisor/probe contract is not pipe-based", failures)
    require('"CHILD_LIVE"' in supervisor, "Swift supervisor lacks child-live pipe handshake before post-spawn fixtures", failures)
    require("production supervise rejects fixture variables" in supervisor, "Swift supervisor production main does not reject fixture variables", failures)
    require("fixtureAllowed()" in supervisor and "CAL02_SUPERVISOR_INTERNAL_SELFTEST_TOKEN" in supervisor, "Swift supervisor fixture channel is not restricted to internal self-test mode", failures)
    require("validateProductionAuthorization" in supervisor and "readJSONObjectFromFD" in supervisor and "--auth-fd" in supervisor, "compiled Swift supervisor does not independently consume inherited-FD Stage 0 authorization before spawn", failures)
    require("check_static_gate.py" not in supervisor and "--consume-command" not in supervisor and "CAL02_STAGE0_AUTH_FILE" not in supervisor, "compiled Swift supervisor still trusts old file/env static-gate authorization", failures)
    require("probe mode requires inherited private stdin pipe capability" in supervisor and "PROBE_AUTH" in supervisor, "Swift probe mode is not protected by the private pipe capability", failures)
    require("scrubbedTargetEnvironment" in supervisor and "excluded_prefixes" in supervisor, "Swift supervisor does not scrub authorization/fixture variables from target environment", failures)
    require("pythonJSONArray(command)" in supervisor and "compiled supervisor supervised argv hash mismatch" in supervisor, "Swift supervisor does not hash-check exact supervised argv before spawn", failures)
    require("compiled supervisor binary hash does not match reviewed static artifact" in supervisor, "Swift supervisor does not compare its own binary to the reviewed static artifact", failures)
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
    require("probe_stall_fails_closed" in supervisor, "Swift supervisor self-test lacks probe-stall case", failures)
    require("timeout_reaping_fails_closed" in supervisor, "Swift supervisor self-test lacks timeout/reaping case", failures)
    require("binary_sha256" in supervisor, "Swift supervisor self-test lacks binary hash evidence", failures)
    require("end_to_end_target_at_baseline_fails_closed" in supervisor, "Swift supervisor self-test lacks target-at-baseline fixture", failures)
    require("end_to_end_target_activation_fails_closed" in supervisor, "Swift supervisor self-test lacks target-activation fixture", failures)
    require("end_to_end_target_window_fails_closed" in supervisor, "Swift supervisor self-test lacks target-window fixture", failures)
    require("end_to_end_nil_nsworkspace_fails_closed" in supervisor, "Swift supervisor self-test lacks nil NSWorkspace fixture", failures)
    require("end_to_end_malformed_cgwindow_fails_closed" in supervisor, "Swift supervisor self-test lacks malformed CGWindow fixture", failures)
    require("end_to_end_proc_identity_failure_fails_closed" in supervisor, "Swift supervisor self-test lacks owner-resolution failure fixture", failures)
    require("end_to_end_report_write_failure_fails_closed" in supervisor, "Swift supervisor self-test lacks report-write failure fixture", failures)
    require("child_plus_grandchild_process_group_terminated" in supervisor, "Swift supervisor self-test lacks child-plus-grandchild reaping fixture", failures)
    require("unrelated_pid_negative_test_survives_target_reaping" in supervisor, "Swift supervisor self-test lacks unrelated-PID negative fixture", failures)
    require("grandchildPIDNotAlive" in supervisor, "Swift supervisor self-test does not prove concrete grandchild PID death", failures)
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
    require("direct Blender wrapper disabled" in files["run_blender_background.sh"], "Blender wrapper is still target-capable", failures)
    require("direct Inkscape wrapper disabled" in files["run_inkscape_cli.sh"], "Inkscape wrapper is still target-capable", failures)
    require("direct ictool wrapper disabled" in files["run_ictool_headless.sh"], "ictool wrapper is still target-capable", failures)
    require("swiftc" not in files["run_focus_supervisor.sh"], "runtime supervisor wrapper still compiles the reviewed binary", failures)
    require("review/focus-supervisor.sha256" in files["run_focus_supervisor.sh"], "runtime supervisor wrapper does not require committed reviewed binary hash", failures)
    require("--auth-fd" in files["run_focus_supervisor.sh"] and "requires inherited --auth-fd capability" in files["run_focus_supervisor.sh"], "runtime supervisor shell wrapper does not require inherited capability before exec", failures)
    require("/usr/bin/swiftc" in files["compile_focus_supervisor_preflight.sh"], "compile preflight does not compile the Swift supervisor", failures)
    require("CAL02_TARGET_ENTRYPOINT" not in joined, "forgeable CAL02_TARGET_ENTRYPOINT authorization remains in operative scripts", failures)
    require("create_command_capability_fd" in files["verify_cp02_stage0.py"], "Stage 0 driver does not issue per-command inherited-FD capabilities", failures)
    require("stage0_command_dag" in files["verify_cp02_stage0.py"], "Stage 0 driver lacks executable fresh-artifact command DAG", failures)
    require("create_fresh_attempt_paths" in files["verify_cp02_stage0.py"] and "os.O_CREAT | os.O_EXCL | os.O_WRONLY" in files["verify_cp02_stage0.py"], "Stage 0 driver does not allocate fresh O_EXCL attempt/log paths", failures)
    require("EXCLUDED_PREFLIGHT_ARTIFACTS" in files["verify_cp02_stage0.py"], "Stage 0 driver does not reject excluded preflight artifacts", failures)
    for required_id in (
        "create_cp02_blend",
        "audit_cp02_reopen_before_edit",
        "edit_cp02_one_handle",
        "edit_cp02_unrelated_3d",
        "serialize_cp02_det_pass_1",
        "render_cp02_blender_mask",
        "inkscape_query_all",
    ):
        require(required_id in files["verify_cp02_stage0.py"], f"Stage 0 DAG missing required command id {required_id}", failures)
    require("ictool_render_{rendition}" in files["verify_cp02_stage0.py"] and "TintedDark" in files["verify_cp02_stage0.py"], "Stage 0 DAG missing required ictool rendition command family", failures)
    require("CAL02_STAGE0_AUTH_FILE" not in files["verify_cp02_stage0.py"] and "CAL02_STAGE0_AUTH_TOKEN" not in files["verify_cp02_stage0.py"], "Stage 0 driver still passes forgeable file/env authorization", failures)
    require("attempt_dir" in files["stage0_authorization.py"] and "sentinel_log" in files["stage0_authorization.py"], "Stage 0 capability does not bind attempt directory and sentinel log", failures)
    require("_process_is_live_stage0_driver" in files["stage0_authorization.py"], "Stage 0 authorization minting is not restricted to the live driver", failures)
    require("stage0_driver_start_identity" in files["stage0_authorization.py"], "Stage 0 authorization does not bind driver process start identity", failures)
    require("command_dag_sha256" in files["stage0_authorization.py"], "Stage 0 authorization does not bind command DAG hash", failures)
    require("create_stage0_authorization" in files["stage0_authorization.py"] and "legacy file/env Stage 0 authorization minting is disabled" in files["stage0_authorization.py"], "legacy authorization mint path is still reachable", failures)
    require("supervised_argv_sha256" in files["stage0_authorization.py"], "Stage 0 capability does not bind exact supervised argv", failures)
    require("write_toolchain_target_results" in files["verify_cp02_stage0.py"] and "verify_toolchain.py" in files["verify_cp02_stage0.py"], "Stage 0 driver does not invoke pure toolchain validation from collected results", failures)
    require("validate_pure_toolchain_context" in files["verify_toolchain.py"], "toolchain verifier does not require driver-issued target-results context", failures)
    require("run_blender_background.sh" not in files["verify_toolchain.py"], "toolchain verifier still launches Blender wrapper", failures)
    require("run_inkscape_cli.sh" not in files["verify_toolchain.py"], "toolchain verifier still launches Inkscape wrapper", failures)
    require("run_ictool_headless.sh" not in files["verify_toolchain.py"], "toolchain verifier still launches ictool wrapper", failures)
    require("authority_granted\": False" in files["check_static_gate.py"], "static gate checker still grants target authority", failures)
    require("--consume-command" not in files["run_focus_supervisor.sh"], "runtime supervisor shell wrapper still consumes authorization instead of the compiled binary", failures)
    require("ancestry_contains" in files["stage0_authorization.py"], "Stage 0 authorization does not validate live process ancestry", failures)
    require("capability_nonce_sha256" in files["stage0_authorization.py"], "Stage 0 capability does not bind a random per-command nonce hash", failures)
    require("static_audit_sha256" in files["stage0_authorization.py"], "Stage 0 authorization does not bind the reviewed static PASS hash", failures)
    require("direct_blender_wrapper_fails_before_target" in files["test_static_gate_negative.py"], "negative tests do not cover direct Blender wrapper", failures)
    require("standalone_verify_toolchain_fails_before_targets" in files["test_static_gate_negative.py"], "negative tests do not cover standalone verify_toolchain", failures)
    require("direct_supervisor_wrapper_fails_before_target" in files["test_static_gate_negative.py"], "negative tests do not cover direct supervisor wrapper", failures)
    require("import_and_mint_forgery_fails_before_target" in files["test_static_gate_negative.py"], "negative tests do not cover import-and-mint authorization forgery", failures)
    require("env_only_authorization_forgery_fails_before_target" in files["test_static_gate_negative.py"], "negative tests do not cover env-only authorization forgery", failures)
    require("production_rejects_fixture_variables" in files["test_static_gate_negative.py"], "negative tests do not cover production fixture-variable rejection", failures)
    require("direct_compiled_supervisor_binary_fails_before_target" in files["test_static_gate_negative.py"], "negative tests do not cover direct compiled supervisor binary", failures)
    require("direct_binary_production_fixture_forgery_rejected" in files["test_static_gate_negative.py"], "negative tests do not cover direct-binary fixture forgery", failures)
    require("direct_probe_fails_without_private_capability" in files["test_static_gate_negative.py"], "negative tests do not cover direct probe bypass", failures)
    require("tampered_dag_authority_rejected" in files["test_static_gate_negative.py"], "negative tests do not cover tampered DAG authority", failures)
    require("wrong_log_path_authority_rejected" in files["test_static_gate_negative.py"], "negative tests do not cover wrong log path authority", failures)
    require("replayed_command_authority_rejected" in files["test_static_gate_negative.py"], "negative tests do not cover replayed command authority", failures)
    require("expired_authority_rejected" in files["test_static_gate_negative.py"], "negative tests do not cover expired authority", failures)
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
    require("verify_frozen_proof_gate" in files["verify_cp02_stage0.py"], "Stage 0 driver lacks frozen ArchivalPacket proof gate before target launch", failures)
    require("frozen-proof-manifest.json" in files["verify_cp02_stage0.py"], "Stage 0 driver does not bind frozen-proof manifest", failures)
    require("SUPERSAMPLE_SCALE = 4" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks supersampled parity procedure", failures)
    require("ALPHA_THRESHOLD = 128" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks declared alpha threshold", failures)
    require("validate_sentinel_log" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks sentinel policy assertion", failures)
    require("stage0_command_id" in files["verify_cp02_stage0.py"] and "sentinel command id/order mismatch" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not reject stale/replayed/mixed sentinel command records", failures)
    require("command_by_id.get(f\"inkscape_export_{size}\"" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not validate existing Inkscape DAG outputs without duplicate wrapper calls", failures)
    require("command_by_id.get(f\"ictool_render_{rendition}\"" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not validate existing ictool DAG outputs without duplicate wrapper calls", failures)
    require("sentinel row" in files["verify_cp02_stage0.py"] and "argv mismatch" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not replay-check supervised argv", failures)
    require("target frontmost sample count" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not reject target frontmost samples", failures)
    require("target activation rows present" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not reject target activation rows", failures)
    require("focus transition timeline" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not require focus-transition timeline", failures)
    require("validate_hash_isolation" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks unrelated-3D hash isolation check", failures)
    require("validate_handle_delta" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks one-handle delta check", failures)
    require("EXPECTED_QUERY_BOUNDS" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks fixed Inkscape query bounds", failures)
    require("inkscape query returned unexpected IDs" in files["verify_cp02_stage0.py"], "Stage 0 verifier does not reject unexpected query IDs", failures)
    require("EXPECTED_GROUP_SVGS" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks per-group SVG filename assertions", failures)
    require("validate_svg_inventory" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks stale SVG inventory rejection", failures)
    require("data-cal02-group" in files["verify_cp02_stage0.py"] and "group semantic value mismatch" in files["verify_cp02_stage0.py"], "Stage 0 verifier lacks exact SVG group semantic checks", failures)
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
    require("_check_collection_visibility" in files["cp02_contract.py"], "contract lacks root/material collection visibility checks", failures)
    require("_check_view_layer_collection" in files["cp02_contract.py"], "contract lacks view-layer exclusion checks", failures)
    require("_validate_scene_render_state" in files["cp02_contract.py"], "contract lacks scene render/animation state checks", failures)
    require("curve.resolution_u" in files["cp02_contract.py"] and "curve.render_resolution_u" in files["cp02_contract.py"], "contract lacks curve resolution_u/render_resolution_u checks", failures)
    require("mat.animation_data" in files["cp02_contract.py"], "contract lacks Material animation/drivers checks", failures)
    require("Material.diffuse_color" in files["cp02_contract.py"], "contract lacks actual material diffuse-color check against sRGB metadata", failures)
    require("cache_files" in files["cp02_contract.py"] and "grease_pencils" in files["cp02_contract.py"] and "volumes" in files["cp02_contract.py"], "contract lacks broad unsupported datablock store checks", failures)
    expected_forbidden_stores = (
        "actions", "armatures", "brushes", "cache_files", "cameras", "fonts",
        "grease_pencils", "grease_pencils_v3", "hair_curves", "images",
        "lattices", "libraries", "lights", "lightprobes", "linestyles",
        "masks", "metaballs", "movieclips", "node_groups", "paint_curves",
        "palettes", "particles", "pointclouds", "shape_keys", "sounds",
        "speakers", "texts", "textures", "volumes", "worlds",
    )
    contract_stores = literal_assignment_tuple(files["cp02_contract.py"], "FORBIDDEN_BPY_DATA_STORES")
    creator_stores = literal_assignment_tuple(files["create_cp02_blend.py"], "FORBIDDEN_BPY_DATA_STORES")
    require(contract_stores == expected_forbidden_stores, f"contract forbidden bpy.data store tuple mismatch: {contract_stores}", failures)
    require(creator_stores == expected_forbidden_stores, f"creator reset forbidden bpy.data store tuple mismatch: {creator_stores}", failures)
    require("validate_scene()" in files["serialize_cp02_svg.py"], "SVG serializer does not share CP02 validation", failures)
    require("validate_scene()" in files["render_cp02_blend_mask.py"], "mask renderer does not share CP02 validation", failures)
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
            "end_to_end_target_at_baseline_fails_closed",
            "end_to_end_target_activation_fails_closed",
            "end_to_end_target_window_fails_closed",
            "end_to_end_nil_nsworkspace_fails_closed",
            "end_to_end_malformed_nsworkspace_fails_closed",
            "end_to_end_nil_cgwindow_fails_closed",
            "end_to_end_malformed_cgwindow_fails_closed",
            "end_to_end_proc_identity_failure_fails_closed",
            "end_to_end_session_resign_sleep_fails_closed",
            "end_to_end_sample_gap_fails_closed",
            "end_to_end_command_error_fails_closed",
            "end_to_end_report_write_failure_fails_closed",
            "child_plus_grandchild_process_group_terminated",
            "unrelated_pid_negative_test_survives_target_reaping",
            "unique_per_command_logs",
        ):
            require(checks.get(check_name) is True, f"native supervisor self-test missing/passing false: {check_name}", failures)
    supervisor_hash = sha256(SUPERVISOR_BIN)
    require(supervisor_hash is not None, f"compiled native supervisor missing: {SUPERVISOR_BIN}", failures)
    if supervisor_hash is not None and supervisor_self_test:
        require(supervisor_self_test.get("binary_sha256") == supervisor_hash, "compiled supervisor hash does not match self-test binary hash", failures)
    review_hash = SUPERVISOR_REVIEW_HASH.read_text(encoding="utf-8").strip() if SUPERVISOR_REVIEW_HASH.exists() else ""
    require(bool(review_hash), f"reviewed supervisor hash file missing: {SUPERVISOR_REVIEW_HASH}", failures)
    if supervisor_hash is not None and review_hash:
        require(review_hash.split()[0] == supervisor_hash, "compiled supervisor hash does not match committed reviewed hash", failures)
    require(SUPERVISOR_COMPILE_TRANSCRIPT.exists(), f"compiler/version transcript missing: {SUPERVISOR_COMPILE_TRANSCRIPT}", failures)
    static_gate_negative: dict = {}
    if not STATIC_GATE_NEGATIVE.exists():
        failures.append(f"static gate negative-test report missing: {STATIC_GATE_NEGATIVE}")
    else:
        static_gate_negative = read_json(STATIC_GATE_NEGATIVE)
        require(static_gate_negative.get("status") == "passed", "static gate negative tests did not pass", failures)
        require(static_gate_negative.get("target_invocations_started") is False, "static gate negative tests claim target invocations started", failures)
        for name in (
            "direct_blender_wrapper_fails_before_target",
            "direct_inkscape_wrapper_fails_before_target",
            "direct_ictool_wrapper_fails_before_target",
            "direct_supervisor_wrapper_fails_before_target",
            "direct_compiled_supervisor_binary_fails_before_target",
            "env_only_authorization_forgery_fails_before_target",
            "import_and_mint_forgery_fails_before_target",
            "production_rejects_fixture_variables",
            "direct_binary_production_fixture_forgery_rejected",
            "standalone_verify_toolchain_fails_before_targets",
        ):
            require(static_gate_negative.get("checks", {}).get(name, {}).get("failed_before_target") is True, f"static gate negative test missing/passing false: {name}", failures)

    repair_manifest: dict = {}
    if not REPAIR_MANIFEST.exists():
        failures.append(f"repair/evidence manifest missing: {REPAIR_MANIFEST}")
    else:
        repair_manifest = read_json(REPAIR_MANIFEST)
        evidence = repair_manifest.get("evidence_sha256", {})
        require(repair_manifest.get("status") == "AUDIT_READY", "repair manifest is not AUDIT_READY", failures)
        require(repair_manifest.get("reviewed_checkpoint_repaired") == "495c8af4534ce28199366ca50068a697db821105", "repair manifest does not bind the rejected 495c8af checkpoint", failures)
        require(repair_manifest.get("stage0_target_entrypoint") == "Resources/AppIconConcepts/Calibration/02/scripts/verify_cp02_stage0.py", "repair manifest does not bind the sole Stage 0 target entrypoint", failures)
        require(evidence.get("supervisor_source") == script_hashes.get("Resources/AppIconConcepts/Calibration/02/scripts/focus_supervisor.swift"), "repair manifest supervisor source hash drift", failures)
        require(evidence.get("supervisor_binary") == supervisor_hash, "repair manifest supervisor binary hash drift", failures)
        require(evidence.get("reviewed_supervisor_hash_file") == sha256(SUPERVISOR_REVIEW_HASH), "repair manifest reviewed supervisor hash-file drift", failures)
        require(evidence.get("supervisor_selftest_json") == sha256(SUPERVISOR_SELF_TEST), "repair manifest self-test JSON hash drift", failures)
        require(evidence.get("static_gate_negative_json") == sha256(STATIC_GATE_NEGATIVE), "repair manifest negative-test JSON hash drift", failures)
        require(evidence.get("process_inventory") == sha256(PROCESS_INVENTORY), "repair manifest process inventory hash drift", failures)
        require(evidence.get("frozen_proof_manifest") == sha256(FROZEN_PROOF_MANIFEST), "repair manifest frozen-proof manifest hash drift", failures)
        require(evidence.get("status_md") == sha256(STATUS_MD), "repair manifest STATUS.md hash drift", failures)
        require(evidence.get("icon_design_workflow") == sha256(WORKFLOW_LOG), "repair manifest workflow log hash drift", failures)
        require("self-referential Git commit hash cannot be embedded" in repair_manifest.get("checkpoint_commit_binding", ""), "repair manifest lacks explicit self-referential commit limitation", failures)
        negative = repair_manifest.get("negative_gate_tests", {})
        require(negative.get("status") == "passed", "repair manifest does not bind passing negative tests", failures)
        require(negative.get("target_invocations_started") is False, "repair manifest negative tests are not target-free", failures)
        inventory = repair_manifest.get("process_inventory", {})
        require(inventory.get("status") == "passed", "repair manifest process inventory did not pass", failures)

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
            "review_hash_file": str(SUPERVISOR_REVIEW_HASH),
            "compile_transcript": str(SUPERVISOR_COMPILE_TRANSCRIPT),
        },
        "sentinel_self_test_coverage": {
            "status": "passed" if supervisor_self_test.get("status") == "passed" and not [failure for failure in failures if "native supervisor self-test" in failure] else "failed",
            "raw_report_sha256": sha256(SUPERVISOR_SELF_TEST),
            "jsonl_path": supervisor_self_test.get("log"),
            "jsonl_sha256": sha256(Path(supervisor_self_test["log"])) if supervisor_self_test.get("log") and Path(supervisor_self_test["log"]).exists() else None,
            "static_gate_negative_report": str(STATIC_GATE_NEGATIVE),
            "static_gate_negative_sha256": sha256(STATIC_GATE_NEGATIVE) if STATIC_GATE_NEGATIVE.exists() else None,
        },
        "evidence_manifest": {
            "path": str(REPAIR_MANIFEST),
            "sha256_before_static_audit_write": sha256(REPAIR_MANIFEST) if REPAIR_MANIFEST.exists() else None,
            "status": repair_manifest.get("status") if repair_manifest else None,
            "reviewed_checkpoint_repaired": repair_manifest.get("reviewed_checkpoint_repaired") if repair_manifest else None,
            "self_referential_hash_note": "The tracked repair manifest records this static audit's SHA-256 after regeneration; this static audit records the manifest SHA-256 observed before writing itself. A mutual exact tracked SHA-256 fixed point is impossible because either file write changes the other binding.",
            "status_md_sha256": sha256(STATUS_MD) if STATUS_MD.exists() else None,
            "workflow_sha256": sha256(WORKFLOW_LOG) if WORKFLOW_LOG.exists() else None,
            "process_inventory_sha256": sha256(PROCESS_INVENTORY) if PROCESS_INVENTORY.exists() else None,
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
