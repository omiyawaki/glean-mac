#!/usr/bin/env python3
"""Independent static read-only audit before the first CP02 mechanical run."""

from __future__ import annotations

import ast
import argparse
import hashlib
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from stage0_plan import DEFAULT_PLAN, fixed_dag_sha256, load_plan, plan_sha256


ROOT = Path(__file__).resolve().parents[5]
CAL = ROOT / "Resources/AppIconConcepts/Calibration/02"
SCRIPTS = CAL / "scripts"
OUT = CAL / "control-path/STATIC_PRE_ATTEMPT_AUDIT.json"
PRODUCTION_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher"
TEST_LAUNCHER = ROOT / ".build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest"
PRODUCTION_HASH_FILE = CAL / "review/stage0-launcher.sha256"
TEST_HASH_FILE = CAL / "review/stage0-launcher-selftest.sha256"
COMPILE_TRANSCRIPT = ROOT / ".build/app-icon-calibration/02/logs/stage0-launcher-compile.txt"
SELFTEST_JSON = ROOT / ".build/app-icon-calibration/02/logs/native-launcher-selftest.json"
NEGATIVE_REPORT = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"
PROCESS_INVENTORY = ROOT / ".build/app-icon-calibration/02/logs/target-free-process-inventory.json"
REPAIR_MANIFEST = CAL / "review/static-repair-manifest.json"
CONTENT_MANIFEST = CAL / "review/native-stage0-content-manifest.json"
FROZEN_PROOF_MANIFEST = CAL / "review/frozen-proof-manifest.json"
STATUS_MD = CAL / "STATUS.md"
WORKFLOW_LOG = ROOT / "Resources/AppIconConcepts/ICON_DESIGN_WORKFLOW.md"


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
                return tuple(ast.literal_eval(node.value))
    return ()


def load_files() -> dict[str, str]:
    return {str(path.relative_to(SCRIPTS)): text(path) for path in SCRIPTS.rglob("*") if path.is_file()}


def swift_function_body(source: str, name: str) -> str:
    """Extract one top-level Swift function body with a tiny lexical scanner."""

    match = re.search(rf"\bfunc\s+{re.escape(name)}\s*\(", source)
    if match is None:
        return ""
    brace = source.find("{", match.end())
    if brace < 0:
        return ""
    depth = 0
    quote: str | None = None
    escaped = False
    line_comment = False
    block_comment = 0
    index = brace
    while index < len(source):
        char = source[index]
        nxt = source[index + 1] if index + 1 < len(source) else ""
        if line_comment:
            if char == "\n":
                line_comment = False
            index += 1
            continue
        if block_comment:
            if char == "/" and nxt == "*":
                block_comment += 1
                index += 2
                continue
            if char == "*" and nxt == "/":
                block_comment -= 1
                index += 2
                continue
            index += 1
            continue
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue
        if char == "/" and nxt == "/":
            line_comment = True
            index += 2
            continue
        if char == "/" and nxt == "*":
            block_comment = 1
            index += 2
            continue
        if char in {'"', "'"}:
            quote = char
            index += 1
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[brace + 1 : index]
        index += 1
    return ""


def subprocess_call_heads(source: str) -> list[str | None]:
    """Return literal argv[0] values for every Python subprocess.run call."""

    heads: list[str | None] = []
    module = ast.parse(source)
    for node in ast.walk(module):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        if not isinstance(node.func.value, ast.Name) or node.func.value.id != "subprocess" or node.func.attr != "run":
            continue
        head: str | None = None
        if node.args and isinstance(node.args[0], (ast.List, ast.Tuple)) and node.args[0].elts:
            first = node.args[0].elts[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                head = first.value
        heads.append(head)
    return heads


def write_json_exclusive(path: Path, value: dict) -> None:
    payload = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        offset = 0
        while offset < len(payload):
            offset += os.write(fd, payload[offset:])
        os.fsync(fd)
    finally:
        os.close(fd)
    parent_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(parent_fd)
    finally:
        os.close(parent_fd)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    parser.add_argument("--output", type=Path, default=OUT)
    parser.add_argument("--production-binary", type=Path, default=PRODUCTION_LAUNCHER)
    parser.add_argument("--test-binary", type=Path, default=TEST_LAUNCHER)
    parser.add_argument("--selftest-report", type=Path, default=SELFTEST_JSON)
    args = parser.parse_args()
    failures: list[str] = []
    try:
        fixed_plan = load_plan(args.plan.resolve(strict=True))
    except Exception as error:
        fixed_plan = {}
        failures.append(f"tracked fixed DAG failed parsed validation: {error}")
    files = load_files()
    script_hashes = {
        str(path.relative_to(ROOT)): sha256(path)
        for path in sorted(SCRIPTS.rglob("*"))
        if path.is_file()
    }
    joined = "\n".join(body for name, body in files.items() if name != "audit_static_cp02.py")
    launcher = files.get("stage0_launcher.swift", "")
    verifier = files.get("verify_cp02_stage0.py", "")
    toolchain = files.get("verify_toolchain.py", "")
    negative_source = files.get("test_static_gate_negative.py", "")
    plan_ids = [row.get("id") for row in fixed_plan.get("commands", [])] if fixed_plan else []
    production_main = swift_function_body(launcher, "productionMain")
    supervision_body = swift_function_body(launcher, "runSupervised")
    authorization_body = swift_function_body(launcher, "validateReviewAuthorization")
    signature_body = swift_function_body(launcher, "verifyReviewSignature")
    sealed_preflight_body = swift_function_body(launcher, "validateSealedPreflight")
    window_body = swift_function_body(launcher, "sampleWindowViolation")
    target_snapshot_body = swift_function_body(launcher, "currentExactTargetProcessSnapshot")
    mapping_scan_body = swift_function_body(files.get("native/ProcessSafety.swift", ""), "auditedExecutableMappingsChecked")
    main_identity_body = swift_function_body(files.get("native/ProcessSafety.swift", ""), "auditedMainExecutableIdentityChecked")
    process_safety = files.get("native/ProcessSafety.swift", "")
    preflight_observer = files.get("run_target_free_preflight.py", "")
    preflight_tests = files.get("test_target_free_preflight.py", "")

    for removed in ("focus_supervisor.swift", "run_focus_supervisor.sh", "stage0_authorization.py", "focus_sentinel.py"):
        require(removed not in files, f"removed production bypass file is still present: {removed}", failures)
    require("stage0_launcher.swift" in files, "native production Stage 0 launcher missing", failures)
    require("parseProductionArguments" in launcher and "production launcher accepts only --attempt-id, --output-root, --review-authorization, and --review-signature" in launcher, "native launcher does not reject arbitrary production argv", failures)
    require("--probe" not in launcher, "production launcher still exposes a probe CLI", failures)
    require("--auth-fd" not in joined, "old inherited-FD Python/Swift authorization path remains", failures)
    require("create_stage0_authorization" not in joined, "importer-mintable authorization path remains", failures)
    require("CAL02_STAGE0_AUTH" not in joined, "old file/env authorization names remain", failures)
    require("#if CAL02_SELFTEST" in launcher and "production launcher rejects fixture/authorization environment variable" in launcher, "self-test fixture mode is not compile-separated from production rejection", failures)
    require("buildPlan(attemptID:" in launcher and "cal02-native-stage0-launcher" in launcher, "native launcher does not own the fixed Stage 0 plan", failures)
    require("toolchain_blender_version" in launcher and "toolchain_ictool_help" in launcher, "native launcher DAG lacks toolchain version/help rows", failures)
    require(all(row in plan_ids for row in ("create_cp02_blend", "serialize_cp02_unrelated_3d", "ictool_render_TintedDark")), "tracked fixed DAG lacks required CP02/frozen-proof rows", failures)
    require("produce_cp02_alpha_parity" in plan_ids and any("calculate_cp02_parity.py" in arg for row in fixed_plan.get("commands", []) for arg in row.get("argv", [])), "tracked fixed DAG lacks real parity producer row", failures)
    require("validate_toolchain_report" in plan_ids and any("verify_toolchain.py" in arg for row in fixed_plan.get("commands", []) for arg in row.get("argv", [])), "tracked fixed DAG lacks mandatory pure toolchain validator row", failures)
    require("validate_cp02_full_report" in plan_ids and any("verify_cp02_stage0.py" in arg for row in fixed_plan.get("commands", []) for arg in row.get("argv", [])), "tracked fixed DAG lacks mandatory full CP02 validator row", failures)
    require("writeTargetResultsInput" in launcher and "writeAcceptanceInput" in launcher, "native launcher does not create exact validator input manifests", failures)
    require("mandatory validation rows did not pass" in launcher and "validateFinalManifestRows" in launcher, "native launcher can pass without acceptance/final validator rows", failures)
    require("validateToolchainMetadataBeforeTargets" in launcher and "strict pre-target toolchain metadata failed" in launcher and "blender-sha256" in launcher and "declared-ictool-generation-27" in launcher, "native launcher lacks strict target-free metadata toolchain gate", failures)
    require("validateFrozenProofBeforeIctool" in launcher and "frozen proof file inventory/hash/git-blob mismatch" in launcher, "native launcher lacks frozen ArchivalPacket pre-ictool gate", failures)
    require("validateStaticEvidenceManifest(plan:" in launcher and "frozen_dag_sha256" in launcher, "native launcher does not bind reviewed static evidence/DAG hash", failures)
    require("validateCleanReviewedInputs" in launcher, "native launcher does not require clean reviewed/protected inputs before target launch", failures)
    target_identity = fixed_plan.get("target_identity", {}) if fixed_plan else {}
    require(
        target_identity.get("identity_scope") == "target-owned-process-v1"
        and target_identity.get("classification") == "stable-pid-start-main-executable-bundle-or-process-name"
        and target_identity.get("unresolved_main_executable_policy") == "audit-token-bound-complete-executable-vm-map-fail-closed"
        and target_identity.get("non_target_host_target_mapping_policy") == "not-target-owned-and-not-a-sentinel-target",
        "tracked target-owned process identity boundary is missing or changed",
        failures,
    )
    require(all(token in process_safety for token in ("TASK_AUDIT_TOKEN", "audit_token_to_pidversion", "PROC_PIDREGIONPATHINFO", "65_536", "regular executable vnode has an empty path", "process execution changed during three audited mapping scans")), "native process safety lacks the complete audit-token-bound executable-region fallback", failures)
    require(all(token in main_identity_body for token in ("proc_pidpath_audittoken", "auditedExecutionTokenChecked", "pidVersion", "process execution changed during three audited main-executable reads")), "native target main-executable resolution is not audit-token pidversion bound", failures)
    require("stableProcessIdentityChecked" not in mapping_scan_body and "task_name_for_pid" in mapping_scan_body and "auditedProcessExecutionStayedStable" in mapping_scan_body, "audit-token mapping fallback is not isolated from strict stable process identity", failures)
    require(all(token in target_snapshot_body for token in ("allPIDsChecked()", "auditedMainExecutableIdentityChecked", "auditedExecutableMappingsChecked", "Int(EIO)", "liveTargetExecutablePrefixesChecked")) and "proc_listpidspath" not in target_snapshot_body, "target snapshot is not an exhaustive all-PID scan with audit-token-bound main identity and fail-closed mapping fallback", failures)
    require(all(token in preflight_observer for token in ("proc_listallpids", "proc_pidpath_audittoken", "audited_main_executable_identity_checked", "audited_executable_mappings_checked", "process_absence_or_reuse_confirmed", "target-owned-process-v1")) and "proc_listpidspath" not in preflight_observer, "Python target-free observer does not mirror the reviewed exhaustive target-owned identity policy", failures)
    require(
        all(
            token in preflight_observer
            for token in (
                "KERN_PROC_PID",
                "KINFO_PROCESS_PREFIX_LAYOUT",
                "SZOMB",
                "process_is_confirmed_zombie",
                "PROCESS_LIFECYCLE_CONFIRMATION_ATTEMPTS",
                "bound_kernel_start",
                "changed kernel start identity during bounded",
                "KERN_PROC_PID returned no row for still-live pid",
                "immutable checkpoint label already recorded",
            )
        ),
        "Python target-free observer lacks fail-closed zombie/reap and append-once checkpoint handling",
        failures,
    )
    for fixture in (
        "test_zero_bsd_read_with_live_pid_fails_closed",
        "test_zero_bsd_read_retries_then_resolves_same_live_pid",
        "test_zero_bsd_read_retries_live_to_confirmed_zombie",
        "test_zero_bsd_read_rejects_live_to_reused_zombie_identity",
        "test_zero_bsd_read_with_confirmed_zombie_is_gone",
        "test_zombie_confirmation_requires_two_identical_kernel_rows_or_proven_reap",
        "test_absence_or_reuse_confirmation_is_bound_to_initial_start",
        "test_observer_stops_after_one_well_formed_identity_error",
        "test_observer_stops_after_first_recorded_baseline_failure",
        "test_checker_reads_finite_error_row_without_baseline_cascade",
        "test_checkpoint_append_once_rejects_duplicate_label",
    ):
        require(fixture in preflight_tests, f"target-free observer regression fixture missing: {fixture}", failures)
    require(all(token in launcher for token in ("deletedExecutableAuditFallbackSelftest", "proc_pidpath_failed_closed", "fallback_mapping_classifier_detects_target_bundle_mapping", "audit_token_exec_transition_rejected", "exact_production_snapshot_latency_seconds")), "native self-test does not measure the audited unlinked-executable fallback and target-mapping classifier", failures)
    require("-lbsm" in files.get("compile_stage0_launcher_preflight.sh", ""), "native compile path does not link the reviewed audit-token conversion library", failures)
    require("Resources/AppIconConcepts/Palettes" in launcher and "validateProtectedPathContract" in launcher and "--untracked-files=all" in launcher, "native launcher does not derive an exact untracked-aware protected-path checkpoint including Palettes", failures)
    require(all(token in launcher for token in ("/usr/bin/sandbox-exec", "(deny process-fork)", "noForkSandboxExecutableSHA256", "fixedProcessPolicySHA256", '"spawn_argv"', '"spawn_argv_sha256"')), "native launcher does not bind the exact target no-fork execution envelope/report evidence", failures)
    require("validateNoForkSandboxExecutable" in launcher and "com.apple.sandbox-exec" in launcher and "Platform identifier" in launcher, "native launcher does not validate the security-critical sandbox-exec bytes/signature identity before target execution", failures)
    require("writeExclusiveJSON" in launcher and "createExclusiveEmptyFile" in launcher and "CAL02-A1.consumed.lock.json" in launcher and "roundLockRoot" in launcher, "native launcher lacks round-level O_EXCL attempt/report/consumption evidence", failures)
    require("posix_spawn(" in launcher and "POSIX_SPAWN_SETPGROUP" in launcher and "child process group was not atomically established" in launcher, "native launcher does not atomically establish child process groups", failures)
    require("sampleWindowViolation" in launcher and "target-owned onscreen finite positive-area alpha-greater-than-zero window appeared" in launcher, "native launcher lacks target-window fail-closed sampling", failures)
    require("target application became frontmost" in launcher, "native launcher must fail on target focus", failures)
    require("terminateGroup(pgid:" in launcher and "kill(-pgid, SIGKILL)" in launcher and "final_group_absent" in launcher, "native launcher lacks full process-group termination evidence", failures)
    require("stdout_path" in launcher and "stderr_path" in launcher, "native launcher does not redirect target output to files for deadlock avoidance", failures)
    require("post_exit_grace_seconds_measured" in launcher and "api_latency_seconds" in launcher, "native launcher report schema lacks grace/timing evidence", failures)
    require("descendantPIDsChecked" in launcher and "proc_pidpath failed for descendant" in launcher, "native launcher process discovery is not fail-closed for relevant target rows", failures)
    require("NSWorkspace.didActivateApplicationNotification" in launcher and "NSWorkspace.willSleepNotification" in launcher and "NSWorkspace.sessionDidResignActiveNotification" in launcher, "native launcher lacks activation/session observers before baseline", failures)
    require("output_artifact_hashes" in launcher and "commandOutputArtifactHashes" in launcher, "native launcher reports do not bind output artifact hashes", failures)
    require("executed_selftest_argv" in launcher and "SelftestScenario" in launcher and "runSharedSupervisionSelftest" in launcher, "native self-test does not declare measured distinct target-free scenarios", failures)
    for call in (
        "validateReviewAuthorization",
        "targetProcessSnapshotMatches",
        "validateStaticEvidenceManifest",
        "validateCleanReviewedInputs",
        "validateFrozenProofBeforeIctool",
        "validateToolchainMetadataBeforeTargets",
        "validateReviewedInputTree",
        "acquireRoundConsumptionLock",
        "runSupervised",
        "validateFinalManifestRows",
    ):
        require(f"{call}(" in production_main, f"productionMain does not call {call}", failures)
    require("for command in plan.commands" in production_main and "exact target-process baseline changed before" in production_main, "productionMain does not recheck signed target baseline before every row", failures)
    for call in ("verifyReviewSignature", "validateSealedPreflight", "validateIndependentVerdict", "writeExclusiveJSON"):
        require(f"{call}(" in authorization_body, f"review authorization does not enforce {call}", failures)
    for token in ("authorizationData", "signatureData", "createExclusiveFile", "authorizationSnapshotPath", "signatureSnapshotPath"):
        require(token in signature_body, f"signature verification does not snapshot exact {token} bytes", failures)
    for token in ("verified.authorization", "verified.signature", "oneUseNonce", "nonceLock", "writeExclusiveJSON"):
        require(token in authorization_body, f"review authorization does not bind {token}", failures)
    for token in ("validatePreflightCommandEvidence", "validateTargetObserver", "target-process-inventory.json", "native-launcher-selftest.json", "static-audit.json", "apple_app_tools"):
        require(token in sealed_preflight_body, f"sealed preflight validation missing {token}", failures)
    for token in ("IndependentProcessWatchdog", "validatedIdentityIsTarget", "sampleWindowViolation", "ProcessGroupCleanupLease", "frontmost identity did not remain stable", "one-second grace"):
        require(token in supervision_body, f"shared supervision state machine missing {token}", failures)
    require(all(token in joined for token in ("refreshTrackedIdentities", "liveTrackedDescendantsChecked", "observed_detached", "immediate_double_fork_denied_by_production_envelope", "detached_descendant_setsid_reparent_fails_and_reaps_identity")), "native supervision lacks distinct immediate-denial and observed-detach cleanup guarantees", failures)
    for token in ("exactTargetExecutables", "targetExecutableFragments", "targetBundleIDs", "targetProcessNames", "target identity is uncertain"):
        require(token in window_body, f"target-window classification missing {token}", failures)

    require("pure validator" in verifier and "Production target execution belongs only" in verifier, "verify_cp02_stage0.py is not a pure validator", failures)
    verifier_subprocess_heads = subprocess_call_heads(verifier)
    require(all(head == "/usr/bin/git" for head in verifier_subprocess_heads), "verify_cp02_stage0.py contains a non-Git process launch path", failures)
    require("validate_native_report" in verifier and "EXPECTED_COMMAND_IDS" in verifier and "validate_audit_pair" in verifier, "verify_cp02_stage0.py lacks exact native report validator", failures)
    require(all(token in verifier for token in ("expected_spawn_argv", "fixed_process_policy", "spawn_argv_sha256", "process_policy_sha256")), "full CP02 validator does not independently recompute the native process-policy envelope", failures)
    require('parser.add_argument("--output"' in verifier and "write_json_exclusive" in verifier, "full CP02 validator lacks explicit durable result artifact", failures)
    require("produce_cp02_alpha_parity" in verifier and "validate_toolchain_report" in verifier and "validate_cp02_full_report" in verifier, "verify_cp02_stage0.py does not include acceptance producer/validator rows in expected DAG", failures)
    require("TOOLCHAIN_VALIDATION_INPUT_IDS" in verifier and "CP02_ACCEPTANCE_INPUT_IDS" in verifier and "FINAL_MANIFEST_COMMAND_IDS" in verifier, "verify_cp02_stage0.py lacks explicit row-set split", failures)
    require('"validate_cp02_full_report" not in CP02_ACCEPTANCE_INPUT_IDS' in negative_source and "cp02_acceptance_row_set_excludes_self_validator" in negative_source, "row-set self-reference fixture missing", failures)
    require("EXPECTED_GROUP_SVGS" in verifier and "data-cal02-group" in verifier and "duplicate SVG IDs" in verifier, "SVG semantic acceptance checks are incomplete", failures)
    require("verify_frozen_proof_gate" in verifier and "frozen proof inventory SHA-256 mismatch" in verifier, "frozen ArchivalPacket proof gate missing", failures)
    require("parse_git_ls_tree_z" in verifier and '"ls-tree", "-z"' in verifier and "expected exactly one git ls-tree record" in verifier, "frozen-proof git ls-tree parser is not exact/-z", failures)
    require("calculate_mask_metrics" in verifier and "parity recomputation failed" in verifier and "output_pixel_boundary_discrepancy" in verifier, "CP02 validator does not recompute parity from masks", failures)
    require("SUPERSAMPLE_SCALE" in verifier and "ALPHA_THRESHOLD" in verifier and "parity IoU below threshold" in verifier, "declared supersampled parity constants/gate missing", failures)
    require("parse_cubic_path_data" in verifier and "closed cubic subpaths" in verifier and "path data was not completely consumed" in verifier, "SVG compound cubic path grammar/closure validator missing", failures)
    require("cubic_path_bounds" in verifier and "EXPECTED_SEMANTIC_BOUNDS" in verifier and "cubic-extrema semantic bounds mismatch" in verifier, "SVG bounds are not derived by cubic-extrema evaluation", failures)
    require("EXPECTED_QUERY_BOUNDS" in verifier and "EXPECTED_SVG_BOUNDS_AFTER_EDIT" in verifier and "EXPECTED_SVG_BOUNDS_AFTER_EDIT" in files.get("cp02_geometry.py", ""), "Inkscape bounds contract is not derived from the authoritative geometry fixture", failures)
    require("SVG byte determinism/unrelated-3D isolation failed" in verifier, "Stage 0 validator does not enforce SVG determinism and unrelated-3D isolation", failures)
    require("canonical_state_delta" in verifier and "embedded one-handle delta does not match validator recomputation" in verifier, "Stage 0 validator does not recompute one-handle-only canonical delta", failures)
    require("after unrelated probe vertices differ from exact sanctioned delta" in verifier, "Stage 0 validator does not prove exact unrelated 3D probe change", failures)
    require("calculate_cp02_parity.py" in files, "real parity producer script missing", failures)
    require("read_png_alpha" in files.get("calculate_cp02_parity.py", "") and "downsample_threshold" in files.get("calculate_cp02_parity.py", "") and "bidirectional_boundary_distance" in files.get("calculate_cp02_parity.py", ""), "parity producer does not implement PNG alpha downsample and spatial boundary calculation", failures)
    geometry_source = files.get("cp02_geometry.py", "")
    parity_source = files.get("calculate_cp02_parity.py", "")
    parity_verifier_source = files.get("verify_cp02_parity.py", "")
    for symbol in ("EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE", "EXPECTED_FOREGROUND_COMPONENT_COUNT"):
        require(symbol in geometry_source, f"authoritative geometry fixture lacks {symbol}", failures)
        require(symbol in parity_source, f"parity producer does not enforce {symbol}", failures)
        require(symbol in parity_verifier_source, f"independent parity verifier does not enforce {symbol}", failures)
    require("foreground_component_count" in parity_source, "parity producer lacks foreground component counting", failures)
    require("foreground_component_count_independent" in parity_verifier_source, "independent parity verifier lacks component counting", failures)
    require("parity_acceptance_passes_independent" in parity_verifier_source and "parity_report_failures_independent" in parity_verifier_source, "independent parity acceptance/report comparison helpers are missing", failures)
    require("parity_report_failures_independent(report, metrics)" in verifier, "full CP02 validator does not apply the independent parity report/status gate", failures)
    for fixture in (
        "parity_boundary_extractors_use_foreground_edges",
        "parity_rgb_without_alpha_rejected",
        "parity_count_range_boundaries_are_inclusive",
        "parity_bbox_tolerance_boundary_is_inclusive",
        "parity_sparse_correct_bbox_corners_rejected",
        "parity_synthetic_contract_envelope_passes",
        "parity_exactly_one_component_gate_rejects_second_component",
        "parity_forged_passed_report_wrong_masks_rejected",
    ):
        require(fixture in negative_source, f"non-vacuous parity fixture missing: {fixture}", failures)

    require("never launches Blender, Inkscape, or ictool" in toolchain, "verify_toolchain.py is not explicitly target-free", failures)
    require("native_command_result" in toolchain and "validate_target_results_inventory" in toolchain and "target-results path is not under a fresh native attempt directory" in toolchain, "toolchain validator does not bind exact native result inventory/path", failures)
    require('expected_out = target_results_path.parent / "toolchain-lock.validated.json"' in toolchain and 'CAL / "toolchain-lock.json"' not in toolchain, "toolchain validator can still dirty tracked toolchain-lock.json", failures)
    require('parser.add_argument("--output", required=True' in toolchain and "write_json_exclusive" in toolchain, "toolchain validator lacks explicit durable result artifact", failures)
    require("subprocess.run(argv" in toolchain and "/Applications/Blender.app/Contents/MacOS/Blender" not in re.sub(r'".*?"', '""', toolchain), "toolchain validator has suspicious target launch code", failures)
    require("require_cask_exact" in toolchain and 'platform.system() == "Darwin"' in toolchain and 'platform.machine() == "arm64"' in toolchain, "toolchain validator lacks strict platform/cask checks", failures)

    for wrapper in ("run_blender_background.sh", "run_inkscape_cli.sh", "run_ictool_headless.sh"):
        require("native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint" in files.get(wrapper, ""), f"{wrapper} is not a denial guard", failures)

    require("parse-preflight-selftest-report-only" in negative_source and "production_launcher_invocations" in negative_source and "subprocess.run" not in negative_source, "negative tests are not pure fixtures over the preceding compile-separated self-test report", failures)
    require(subprocess_call_heads(negative_source) == [], "negative tests contain a subprocess.run call", failures)
    require('parser.add_argument("--output", required=True' in negative_source, "negative tests lack explicit bundle-owned output", failures)
    require("/Applications/Blender.app/Contents/MacOS/Blender" not in negative_source, "negative tests contain production Blender executable argv", failures)
    require("Icon Composer 2 Beta.app/Contents/Executables/ictool" not in negative_source, "negative tests contain production ictool executable argv", failures)

    require("REFERENCE_3D" in files.get("create_cp02_blend.py", ""), "REFERENCE_3D scene root missing", failures)
    require("CAMERAS_AND_LANDMARKS" in files.get("create_cp02_blend.py", ""), "CAMERAS_AND_LANDMARKS scene root missing", failures)
    require("ICON_VECTOR" in files.get("create_cp02_blend.py", ""), "ICON_VECTOR scene root missing", failures)
    require("CP02_Unrelated_3D_probe" in files.get("create_cp02_blend.py", ""), "sanctioned unrelated 3D probe missing", failures)
    require('"CDT"' in files.get("create_cp02_blend.py", ""), "Blender CDT fill solver not created", failures)
    require("REQUIRED_FILL_SOLVER = \"CDT\"" in files.get("cp02_contract.py", ""), "contract does not require CDT", failures)
    require("EXPECTED_ROOTS = [\"REFERENCE_3D\", \"CAMERAS_AND_LANDMARKS\", \"ICON_VECTOR\"]" in files.get("cp02_contract.py", ""), "contract does not require exact scene roots", failures)
    require('"spline_point_counts": [4, 3]' in files.get("cp02_contract.py", ""), "contract does not lock Cover compound topology", failures)
    for symbol in ("_check_allowed_custom_props", "_check_visibility", "_check_collection_visibility", "_check_view_layer_collection", "_validate_scene_render_state"):
        require(symbol in files.get("cp02_contract.py", ""), f"contract missing {symbol}", failures)
    require("canonical_state_from_report" in files.get("cp02_contract.py", "") and "EXPECTED_ONE_HANDLE_DELTA" in files.get("cp02_contract.py", ""), "CP02 contract lacks shared canonical state/delta schema", failures)
    require("--state-label" in files.get("audit_cp02_blend.py", "") and "--previous-state-report" in files.get("audit_cp02_blend.py", ""), "Blender audit does not emit labeled canonical state/delta reports", failures)
    require("validate_scene(" in files.get("serialize_cp02_svg.py", "") and "expected_fixture_state=" in files.get("serialize_cp02_svg.py", ""), "SVG serializer does not share state-scoped CP02 validation", failures)
    require("validate_scene(" in files.get("render_cp02_blend_mask.py", "") and "expected_fixture_state=" in files.get("render_cp02_blend_mask.py", ""), "mask renderer does not share state-scoped CP02 validation", failures)
    require("vector_names = {obj.name for obj in objects}" in files.get("render_cp02_blend_mask.py", ""), "mask render does not isolate ICON_VECTOR", failures)
    require("delta_rotation_axis_angle" not in files.get("cp02_contract.py", ""), "Blender 5.2 unsupported delta_rotation_axis_angle remains", failures)

    expected_forbidden_stores = (
        "actions", "armatures", "brushes", "cache_files", "cameras", "fonts",
        "grease_pencils", "grease_pencils_v3", "hair_curves", "images",
        "lattices", "libraries", "lights", "lightprobes", "linestyles",
        "masks", "metaballs", "movieclips", "node_groups", "paint_curves",
        "palettes", "particles", "pointclouds", "shape_keys", "sounds",
        "speakers", "texts", "textures", "volumes", "worlds",
    )
    require(literal_assignment_tuple(files.get("cp02_contract.py", ""), "FORBIDDEN_BPY_DATA_STORES") == expected_forbidden_stores, "contract forbidden bpy.data store tuple mismatch", failures)
    require(literal_assignment_tuple(files.get("create_cp02_blend.py", ""), "FORBIDDEN_BPY_DATA_STORES") == expected_forbidden_stores, "creator reset forbidden bpy.data store tuple mismatch", failures)
    require("SWEEP_LINE" not in joined, "old Blender fill solver remains", failures)
    require("BLENDER_EEVEE_NEXT" not in joined, "unsupported Blender render engine remains", failures)
    require(not re.search(r"\bGrok\b|\bgrok\b", joined), "non-Codex provider policy appears in operative scripts", failures)

    production_hash = sha256(args.production_binary)
    test_hash = sha256(args.test_binary)
    try:
        selftest = read_json(args.selftest_report.resolve(strict=True))
    except Exception as error:
        selftest = {}
        failures.append(f"native self-test evidence is missing or malformed: {error}")
    checks = selftest.get("checks", {}) if isinstance(selftest.get("checks"), dict) else {}
    required_selftest_checks = (
        "positive_exact_production_plan_parses",
        "explicit_row_sets_prevent_self_reference",
        "exact_protected_path_inventory_includes_palettes",
        "protected_palette_omission_rejected",
        "fixed_process_policy_binds_exact_target_rows",
        "production_parser_rejects_arbitrary_argv",
        "production_parser_rejects_fixture_argv",
        "target_activation_fixture_fails_closed",
        "target_window_fixture_fails_closed",
        "session_sleep_fixture_fails_closed",
        "api_failure_fixture_fails_closed",
        "sample_gap_fixture_fails_on_first_resumed_sample",
        "probe_stall_fixture_fails_closed",
        "timeout_fixture_reaps_group",
        "immediate_double_fork_denied_by_production_envelope",
        "detached_descendant_setsid_reparent_fails_and_reaps_identity",
        "unrelated_pid_negative_test_survives_target_reaping",
        "non_target_focus_transition_allowed",
        "unique_per_command_logs",
        "direct_probe_unavailable_in_production_binary",
        "arbitrary_argv_unavailable_in_production_plan",
        "production_fixture_code_absent_from_release_binary",
        "python_compatible_canonical_json_paths",
        "pre_existing_target_process_baseline_unchanged",
    )
    for name in required_selftest_checks:
        row = checks.get(name)
        require(
            isinstance(row, dict) and row.get("status") == "passed" and row.get("measured") is True,
            f"native launcher self-test missing measured pass: {name}",
            failures,
        )
    canonical_row = checks.get("python_compatible_canonical_json_paths", {})
    expected_plan_hash = plan_sha256(fixed_plan) if fixed_plan else None
    require(
        isinstance(canonical_row, dict)
        and expected_plan_hash is not None
        and canonical_row.get("observed_fixed_plan_sha256") == expected_plan_hash
        and canonical_row.get("expected_fixed_plan_sha256") == expected_plan_hash,
        "native launcher self-test does not prove Python/Swift full-plan canonical hash equality",
        failures,
    )
    baseline_row = checks.get("pre_existing_target_process_baseline_unchanged", {})
    fallback_row = baseline_row.get("audit_token_bound_deleted_executable_fixture", {}) if isinstance(baseline_row, dict) else {}
    fallback_mappings = fallback_row.get("executable_mappings", []) if isinstance(fallback_row, dict) else []
    snapshot_latency = baseline_row.get("exact_production_snapshot_latency_seconds") if isinstance(baseline_row, dict) else None
    require(
        isinstance(baseline_row, dict)
        and baseline_row.get("baseline") == baseline_row.get("final") == baseline_row.get("exact_production_snapshot")
        and isinstance(snapshot_latency, (int, float)) and not isinstance(snapshot_latency, bool) and 0 < snapshot_latency <= 0.25
        and baseline_row.get("fallback_mapping_classifier_detects_target_bundle_mapping") is True
        and baseline_row.get("complete_unrelated_mapping_set_classified_non_target") is True
        and baseline_row.get("audit_token_exec_transition_rejected") is True
        and isinstance(fallback_row, dict) and fallback_row.get("passed") is True
        and fallback_row.get("proc_pidpath_failed_closed") is True
        and fallback_row.get("unlinked_regular_executable_mapping_observed") is True
        and fallback_row.get("classified_non_target_without_pid_name_signer_or_path_exception") is True
        and isinstance(fallback_mappings, list)
        and any(isinstance(row, dict) and row.get("link_count") == 0 for row in fallback_mappings),
        "native launcher self-test lacks measured audit-token-bound executable-region fallback evidence",
        failures,
    )
    failure_scenarios = (
        "target_activation_fixture_fails_closed",
        "target_window_fixture_fails_closed",
        "session_sleep_fixture_fails_closed",
        "api_failure_fixture_fails_closed",
        "sample_gap_fixture_fails_on_first_resumed_sample",
        "probe_stall_fixture_fails_closed",
        "timeout_fixture_reaps_group",
        "immediate_double_fork_denied_by_production_envelope",
        "detached_descendant_setsid_reparent_fails_and_reaps_identity",
    )
    for name in failure_scenarios:
        row = checks.get(name, {})
        child_live = row.get("child_live", {}) if isinstance(row, dict) else {}
        require(
            isinstance(child_live, dict)
            and isinstance(child_live.get("pid"), int)
            and child_live.get("pid", -1) > 0
            and isinstance(child_live.get("pgid"), int)
            and child_live.get("pgid", -1) > 0
            and child_live.get("cleanup_ownership_installed") is True,
            f"native launcher self-test lacks live child/process-group ownership: {name}",
            failures,
        )
        require(row.get("final_group_absent") is True and row.get("direct_child_pid_dead") is True, f"native launcher self-test lacks final group/child absence proof: {name}", failures)
        require(isinstance(row.get("observed_violations"), list) and row.get("observed_violations"), f"native launcher self-test lacks an observed sentinel violation: {name}", failures)
        require(isinstance(row.get("termination_chronology"), list) and row.get("termination_chronology"), f"native launcher self-test lacks termination chronology: {name}", failures)
        require(isinstance(row.get("elapsed_seconds"), (int, float)) and 0 < row.get("elapsed_seconds", 99) <= 6.0, f"native launcher self-test is not bounded: {name}", failures)
    for name in ("timeout_fixture_reaps_group", "detached_descendant_setsid_reparent_fails_and_reaps_identity"):
        deaths = checks.get(name, {}).get("descendant_pid_death", [])
        require(isinstance(deaths, list) and deaths and all(row.get("dead") is True and row.get("identity_changed") is False for row in deaths), f"native launcher self-test lacks direct descendant death proof: {name}", failures)
    require(checks.get("immediate_double_fork_denied_by_production_envelope", {}).get("no_fork_evidence_passed") is True, "native launcher self-test lacks immediate kernel fork-denial evidence", failures)
    require(checks.get("detached_descendant_setsid_reparent_fails_and_reaps_identity", {}).get("detached_evidence_passed") is True, "native launcher self-test lacks detached setsid/reparent/reap evidence", failures)
    executed_argv = selftest.get("executed_selftest_argv", [])
    argv_text = json.dumps(executed_argv)
    require(selftest.get("status") == "passed" and selftest.get("failures") == [], "native self-test did not pass cleanly", failures)
    require(selftest.get("target_invocations_started") is False, "native self-test reports a target invocation", failures)
    require(selftest.get("production_binary_sha256") == production_hash, "self-test production binary hash drift", failures)
    require(selftest.get("binary_sha256") == test_hash, "self-test binary hash drift", failures)
    require(production_hash is not None and test_hash is not None and production_hash != test_hash, "production and self-test binaries are missing or identical", failures)
    require(checks.get("frozen_dag_hash") == (fixed_dag_sha256(fixed_plan) if fixed_plan else None), "native self-test fixed DAG hash drift", failures)
    require(isinstance(executed_argv, list) and len(executed_argv) == 9 and len({json.dumps(row) for row in executed_argv}) == 9, "native self-test scenarios do not have nine distinct executed argv rows", failures)
    require("/Applications/Blender.app" not in argv_text and "/Applications/Inkscape.app" not in argv_text and "Icon Composer 2 Beta.app" not in argv_text, "native self-test argv contains production target executable path", failures)

    # Fresh process continuity, A1 namespace stability, command streams, and
    # exact current HEAD/input hashes are verified from the enclosing nonce
    # preflight bundle by check_static_gate.py. This source audit deliberately
    # does not trust shared/stale .build reports or tracked status manifests.

    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "scope": "target-free static CP02 audit for native Stage 0 launcher architecture",
        "fixed_plan": {
            "path": str(args.plan.resolve()),
            "file_sha256": sha256(args.plan.resolve()),
            "canonical_sha256": plan_sha256(fixed_plan) if fixed_plan else None,
            "fixed_dag_sha256": fixed_dag_sha256(fixed_plan) if fixed_plan else None,
            "command_count": len(fixed_plan.get("commands", [])) if fixed_plan else 0,
        },
        "operative_script_sha256": script_hashes,
        "native_launcher": {
            "source": str(CAL / "scripts/stage0_launcher.swift"),
            "source_sha256": script_hashes.get("Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift"),
            "production_binary": str(args.production_binary),
            "production_binary_sha256": production_hash,
            "test_binary": str(args.test_binary),
            "test_binary_sha256": test_hash,
            "compile_transcript": str(COMPILE_TRANSCRIPT),
            "compile_transcript_sha256": sha256(COMPILE_TRANSCRIPT),
        },
        "native_launcher_selftest": {
            "path": str(args.selftest_report),
            "sha256": sha256(args.selftest_report),
            "status": selftest.get("status") if selftest else None,
            "frozen_dag_sha256": selftest.get("checks", {}).get("frozen_dag_hash") if selftest else None,
        },
        "execution_evidence": {
            "owner": "nonce-bound target-free preflight bundle",
            "verification": "verified independently by check_static_gate.py",
            "note": "This source audit does not trust or summarize mutable shared-.build negative-test or process-inventory reports.",
        },
        "frozen_proof_manifest": {
            "path": str(FROZEN_PROOF_MANIFEST),
            "sha256": sha256(FROZEN_PROOF_MANIFEST),
        },
        "content_manifest_observed_before_audit_write": {
            "path": str(CONTENT_MANIFEST),
            "sha256": sha256(CONTENT_MANIFEST) if CONTENT_MANIFEST.exists() else None,
            "note": "The final native content manifest is regenerated after this audit so it can bind this audit's SHA-256 without a circular fixed point.",
        },
        "status_md_sha256": sha256(STATUS_MD),
        "workflow_sha256": sha256(WORKFLOW_LOG),
    }
    write_json_exclusive(args.output, report)
    print(args.output)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
