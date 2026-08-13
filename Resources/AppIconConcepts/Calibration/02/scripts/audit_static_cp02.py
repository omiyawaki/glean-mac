#!/usr/bin/env python3
"""Independent static read-only audit before the first CP02 mechanical run."""

from __future__ import annotations

import ast
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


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
    return {path.name: text(path) for path in SCRIPTS.glob("*") if path.is_file()}


def main() -> int:
    failures: list[str] = []
    files = load_files()
    script_hashes = {
        str(path.relative_to(ROOT)): sha256(path)
        for path in sorted(SCRIPTS.glob("*"))
        if path.is_file()
    }
    joined = "\n".join(body for name, body in files.items() if name != "audit_static_cp02.py")
    launcher = files.get("stage0_launcher.swift", "")
    verifier = files.get("verify_cp02_stage0.py", "")
    toolchain = files.get("verify_toolchain.py", "")
    negative_source = files.get("test_static_gate_negative.py", "")

    for removed in ("focus_supervisor.swift", "run_focus_supervisor.sh", "stage0_authorization.py", "focus_sentinel.py"):
        require(removed not in files, f"removed production bypass file is still present: {removed}", failures)
    require("stage0_launcher.swift" in files, "native production Stage 0 launcher missing", failures)
    require("parseProductionArguments" in launcher and "accepts only --attempt-id and --output-root" in launcher, "native launcher does not reject arbitrary production argv", failures)
    require("--probe" not in launcher, "production launcher still exposes a probe CLI", failures)
    require("--auth-fd" not in joined, "old inherited-FD Python/Swift authorization path remains", failures)
    require("create_stage0_authorization" not in joined, "importer-mintable authorization path remains", failures)
    require("CAL02_STAGE0_AUTH" not in joined, "old file/env authorization names remain", failures)
    require("#if CAL02_SELFTEST" in launcher and "production launcher rejects fixture/authorization environment variable" in launcher, "self-test fixture mode is not compile-separated from production rejection", failures)
    require("buildPlan(attemptID:" in launcher and "cal02-native-stage0-launcher" in launcher, "native launcher does not own the fixed Stage 0 plan", failures)
    require("toolchain_blender_version" in launcher and "toolchain_ictool_help" in launcher, "native launcher DAG lacks toolchain version/help rows", failures)
    require("create_cp02_blend" in launcher and "serialize_cp02_unrelated_3d" in launcher and "ictool_render_\\(rendition)" in launcher and "TintedDark" in launcher, "native launcher DAG lacks required CP02/frozen-proof rows", failures)
    require("produce_cp02_alpha_parity" in launcher and "calculate_cp02_parity.py" in launcher, "native launcher DAG lacks real parity producer row", failures)
    require("validate_toolchain_report" in launcher and "verify_toolchain.py" in launcher, "native launcher DAG lacks mandatory pure toolchain validator row", failures)
    require("validate_cp02_full_report" in launcher and "verify_cp02_stage0.py" in launcher, "native launcher DAG lacks mandatory full CP02 validator row", failures)
    require("writeTargetResultsInput" in launcher and "writeAcceptanceInput" in launcher, "native launcher does not create exact validator input manifests", failures)
    require("mandatory validation rows did not pass" in launcher and "validateFinalManifestRows" in launcher, "native launcher can pass without acceptance/final validator rows", failures)
    require("validateToolchainMetadataBeforeTargets" in launcher and "strict pre-target toolchain metadata failed" in launcher and "blender-sha256" in launcher and "declared-ictool-generation-27" in launcher, "native launcher lacks strict target-free metadata toolchain gate", failures)
    require("validateFrozenProofBeforeIctool" in launcher and "frozen proof file inventory/hash/git-blob mismatch" in launcher, "native launcher lacks frozen ArchivalPacket pre-ictool gate", failures)
    require("validateStaticEvidenceManifest(plan:" in launcher and "frozen_dag_sha256" in launcher, "native launcher does not bind reviewed static evidence/DAG hash", failures)
    require("validateCleanReviewedInputs" in launcher, "native launcher does not require clean reviewed/protected inputs before target launch", failures)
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
    require("executed_selftest_argv" in launcher and "selftestViolationFixture" in launcher and "distinct_fixture_behavior" in launcher, "native self-test does not declare measured distinct target-free argv policy", failures)

    require("pure validator" in verifier and "Production target execution belongs only" in verifier, "verify_cp02_stage0.py is not a pure validator", failures)
    require("subprocess.run" not in verifier or "ls-tree" in verifier, "verify_cp02_stage0.py contains unexpected process launch path", failures)
    require("validate_native_report" in verifier and "EXPECTED_COMMAND_IDS" in verifier and "validate_audit_pair" in verifier, "verify_cp02_stage0.py lacks exact native report validator", failures)
    require("produce_cp02_alpha_parity" in verifier and "validate_toolchain_report" in verifier and "validate_cp02_full_report" in verifier, "verify_cp02_stage0.py does not include acceptance producer/validator rows in expected DAG", failures)
    require("TOOLCHAIN_VALIDATION_INPUT_IDS" in verifier and "CP02_ACCEPTANCE_INPUT_IDS" in verifier and "FINAL_MANIFEST_COMMAND_IDS" in verifier, "verify_cp02_stage0.py lacks explicit row-set split", failures)
    require('"validate_cp02_full_report" not in CP02_ACCEPTANCE_INPUT_IDS' in negative_source and "cp02_acceptance_row_set_excludes_self_validator" in negative_source, "row-set self-reference fixture missing", failures)
    require("EXPECTED_GROUP_SVGS" in verifier and "data-cal02-group" in verifier and "duplicate SVG IDs" in verifier, "SVG semantic acceptance checks are incomplete", failures)
    require("verify_frozen_proof_gate" in verifier and "frozen proof inventory SHA-256 mismatch" in verifier, "frozen ArchivalPacket proof gate missing", failures)
    require("parse_git_ls_tree_z" in verifier and '"ls-tree", "-z"' in verifier and "expected exactly one git ls-tree record" in verifier, "frozen-proof git ls-tree parser is not exact/-z", failures)
    require("calculate_mask_metrics" in verifier and "parity recomputation failed" in verifier and "output_pixel_boundary_discrepancy" in verifier, "CP02 validator does not recompute parity from masks", failures)
    require("SUPERSAMPLE_SCALE" in verifier and "ALPHA_THRESHOLD" in verifier and "parity IoU below threshold" in verifier, "declared supersampled parity constants/gate missing", failures)
    require("parse_cubic_path_data" in verifier and "subpath count mismatch" in verifier and "path data was not completely consumed" in verifier, "SVG compound cubic path grammar/closure validator missing", failures)
    require("cubic_path_bounds" in verifier and "EXPECTED_SEMANTIC_BOUNDS" in verifier and "cubic-extrema semantic bounds mismatch" in verifier, "SVG bounds are not derived by cubic-extrema evaluation", failures)
    require("EXPECTED_QUERY_BOUNDS" in verifier and "674.772" in verifier and "785.414" in verifier and "1024.0, 1024.0" not in verifier.partition("EXPECTED_QUERY_BOUNDS = {")[2].partition("}")[0], "Inkscape bounds contract is still impossible/full-canvas", failures)
    require("SVG byte determinism/unrelated-3D isolation failed" in verifier, "Stage 0 validator does not enforce SVG determinism and unrelated-3D isolation", failures)
    require("canonical_state_delta" in verifier and "embedded one-handle delta does not match validator recomputation" in verifier, "Stage 0 validator does not recompute one-handle-only canonical delta", failures)
    require("unrelated-3D edit did not change the sanctioned probe mesh state" in verifier, "Stage 0 validator does not prove unrelated 3D probe changed", failures)
    require("calculate_cp02_parity.py" in files, "real parity producer script missing", failures)
    require("read_png_alpha" in files.get("calculate_cp02_parity.py", "") and "downsample_threshold" in files.get("calculate_cp02_parity.py", "") and "bidirectional_boundary_distance" in files.get("calculate_cp02_parity.py", ""), "parity producer does not implement PNG alpha downsample and spatial boundary calculation", failures)

    require("never launches Blender, Inkscape, or ictool" in toolchain, "verify_toolchain.py is not explicitly target-free", failures)
    require("native_command_result" in toolchain and "validate_target_results_inventory" in toolchain and "target-results path is not under a fresh native attempt directory" in toolchain, "toolchain validator does not bind exact native result inventory/path", failures)
    require('out = target_results_path.parent / "toolchain-lock.validated.json"' in toolchain and 'CAL / "toolchain-lock.json"' not in toolchain, "toolchain validator can still dirty tracked toolchain-lock.json", failures)
    require("subprocess.run(argv" in toolchain and "/Applications/Blender.app/Contents/MacOS/Blender" not in re.sub(r'".*?"', '""', toolchain), "toolchain validator has suspicious target launch code", failures)
    require("require_cask_exact" in toolchain and 'platform.system() == "Darwin"' in toolchain and 'platform.machine() == "arm64"' in toolchain, "toolchain validator lacks strict platform/cask checks", failures)

    for wrapper in ("run_blender_background.sh", "run_inkscape_cli.sh", "run_ictool_headless.sh"):
        require("native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint" in files.get(wrapper, ""), f"{wrapper} is not a denial guard", failures)

    require("arbitrary_argv_rejected_before_spawn" in negative_source, "negative tests do not reject arbitrary argv", failures)
    require("direct_probe_rejected_before_spawn" in negative_source, "negative tests do not reject direct probe", failures)
    require("fixture_vars_rejected_before_spawn" in negative_source, "negative tests do not reject fixture variables", failures)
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
    require("validate_scene()" in files.get("serialize_cp02_svg.py", ""), "SVG serializer does not share CP02 validation", failures)
    require("validate_scene()" in files.get("render_cp02_blend_mask.py", ""), "mask renderer does not share CP02 validation", failures)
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

    production_hash = sha256(PRODUCTION_LAUNCHER)
    test_hash = sha256(TEST_LAUNCHER)
    require(production_hash is not None, f"missing native production launcher binary: {PRODUCTION_LAUNCHER}", failures)
    require(test_hash is not None, f"missing native self-test launcher binary: {TEST_LAUNCHER}", failures)
    if production_hash and PRODUCTION_HASH_FILE.exists():
        require(PRODUCTION_HASH_FILE.read_text(encoding="utf-8").split()[0] == production_hash, "production launcher hash file drift", failures)
    else:
        require(False, f"production launcher hash file missing: {PRODUCTION_HASH_FILE}", failures)
    if test_hash and TEST_HASH_FILE.exists():
        require(TEST_HASH_FILE.read_text(encoding="utf-8").split()[0] == test_hash, "self-test launcher hash file drift", failures)
    else:
        require(False, f"self-test launcher hash file missing: {TEST_HASH_FILE}", failures)
    require(COMPILE_TRANSCRIPT.exists(), f"compile transcript missing: {COMPILE_TRANSCRIPT}", failures)

    selftest = read_json(SELFTEST_JSON) if SELFTEST_JSON.exists() else {}
    require(bool(selftest), f"native launcher self-test JSON missing: {SELFTEST_JSON}", failures)
    if selftest:
        checks = selftest.get("checks", {})
        require(selftest.get("status") == "passed", "native launcher self-test did not pass", failures)
        for name in (
            "positive_exact_production_plan_parses",
            "explicit_row_sets_prevent_self_reference",
            "target_activation_fixture_fails_closed",
            "target_window_fixture_fails_closed",
            "session_sleep_fixture_fails_closed",
            "api_failure_fixture_fails_closed",
            "sample_gap_fixture_fails_on_first_resumed_sample",
            "probe_stall_fixture_fails_closed",
            "timeout_fixture_reaps_group",
            "normal_exit_descendant_leak_fails_and_reaps_group",
            "unrelated_pid_negative_test_survives_target_reaping",
            "non_target_focus_transition_allowed",
            "direct_probe_unavailable_in_production_binary",
            "arbitrary_argv_unavailable_in_production_plan",
        ):
            row = checks.get(name)
            require(isinstance(row, dict) and row.get("status") == "passed" and row.get("measured") is True, f"native launcher self-test missing measured pass: {name}", failures)
        for name in (
            "target_activation_fixture_fails_closed",
            "target_window_fixture_fails_closed",
            "session_sleep_fixture_fails_closed",
            "api_failure_fixture_fails_closed",
            "sample_gap_fixture_fails_on_first_resumed_sample",
            "probe_stall_fixture_fails_closed",
            "timeout_fixture_reaps_group",
            "normal_exit_descendant_leak_fails_and_reaps_group",
        ):
            row = checks.get(name, {})
            require(row.get("child_pid", 0) > 0 and row.get("pgid", 0) > 0 and row.get("grandchild_pid", 0) > 0, f"native launcher self-test lacks concrete child/grandchild IDs: {name}", failures)
            require(row.get("final_group_absent") is True and row.get("direct_grandchild_pid_dead") is True, f"native launcher self-test lacks termination proof: {name}", failures)
            require(row.get("violation_to_group_absent_latency_seconds", 99) <= 3.5, f"native launcher self-test termination latency too high: {name}", failures)
        require(selftest.get("production_binary_sha256") == production_hash, "self-test production binary hash drift", failures)
        argv_text = json.dumps(selftest.get("executed_selftest_argv", []))
        require("/Applications/Blender.app" not in argv_text and "/Applications/Inkscape.app" not in argv_text and "Icon Composer 2 Beta.app" not in argv_text, "native self-test argv contains production target executable path", failures)

    negative = read_json(NEGATIVE_REPORT) if NEGATIVE_REPORT.exists() else {}
    require(bool(negative), f"static negative report missing: {NEGATIVE_REPORT}", failures)
    if negative:
        require(negative.get("status") == "passed", "static negative report did not pass", failures)
        require(negative.get("target_invocations_started") is False, "static negative report launched targets", failures)
        for name in (
            "positive_exact_production_plan_parses_target_free",
            "direct_blender_wrapper_fails_before_target",
            "direct_inkscape_wrapper_fails_before_target",
            "direct_ictool_wrapper_fails_before_target",
            "standalone_verify_toolchain_fails_before_targets",
            "standalone_verify_cp02_stage0_fails_before_targets",
            "arbitrary_argv_rejected_before_spawn",
            "direct_probe_rejected_before_spawn",
            "fixture_vars_rejected_before_spawn",
            "altered_dag_row_rejected_before_spawn",
            "expired_authority_env_rejected_before_spawn",
            "import_and_mint_forgery_fails_before_target",
            "toolchain_row_set_exact_count",
            "cp02_acceptance_row_set_excludes_self_validator",
            "final_manifest_row_set_includes_self_validator",
            "git_lsz_valid_record_accepted",
            "git_lsz_missing_record_rejected",
            "git_lsz_duplicate_record_rejected",
            "git_lsz_malformed_record_rejected",
            "git_lsz_tab_path_record_accepted",
            "git_lsz_unexpected_path_rejected",
            "svg_compound_valid_review_accepted",
            "svg_open_compound_path_rejected",
            "svg_extra_path_tokens_rejected",
            "svg_nonfinite_path_coordinate_rejected",
            "cubic_extrema_paper_bounds_match_contract",
            "cubic_extrema_cover_bounds_match_contract",
            "cubic_extrema_perturbed_bounds_rejected",
            "parity_identical_masks_pass",
            "parity_distant_one_pixel_defect_rejected",
            "parity_adjacent_small_defect_measured",
            "canonical_one_handle_delta_recomputed",
            "canonical_extra_field_delta_rejected",
            "svg_extra_allowed_empty_group_rejected",
            "svg_wrong_semantic_group_value_rejected",
            "svg_duplicate_id_rejected",
            "svg_wrong_order_rejected",
            "svg_wrong_per_group_mapping_rejected",
            "frozen_proof_current_manifest_passes",
            "frozen_proof_tampered_inventory_rejected",
        ):
            require(negative.get("checks", {}).get(name, {}).get("failed_before_target") is True, f"negative check missing/passing false: {name}", failures)

    inventory = read_json(PROCESS_INVENTORY) if PROCESS_INVENTORY.exists() else {}
    require(bool(inventory), f"target-free process inventory missing: {PROCESS_INVENTORY}", failures)
    if inventory:
        require(inventory.get("status") == "passed", "target-free process inventory did not pass", failures)
        require(inventory.get("matching_target_processes") == [], "target-free process inventory found target process rows", failures)

    repair_manifest = read_json(REPAIR_MANIFEST) if REPAIR_MANIFEST.exists() else {}
    if repair_manifest:
        require(repair_manifest.get("reviewed_checkpoint_repaired") == "ecd1e8a98ff55255988e6ec93d205ba56a998d79", "repair manifest does not bind rejected ecd1e8a checkpoint", failures)
        require(repair_manifest.get("stage0_target_entrypoint") == "Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift", "repair manifest does not bind native launcher as sole target entrypoint", failures)
    content_manifest = read_json(CONTENT_MANIFEST) if CONTENT_MANIFEST.exists() else {}
    if content_manifest:
        require(content_manifest.get("production_launcher_source_sha256") == script_hashes.get("Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift"), "content manifest launcher source hash drift", failures)
        require(content_manifest.get("production_launcher_binary_sha256") == production_hash, "content manifest launcher binary hash drift", failures)
        require(content_manifest.get("frozen_proof_manifest_sha256") == sha256(FROZEN_PROOF_MANIFEST), "content manifest frozen proof hash drift", failures)

    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "scope": "target-free static CP02 audit for native Stage 0 launcher architecture",
        "reviewed_checkpoint_repaired": "ecd1e8a98ff55255988e6ec93d205ba56a998d79",
        "operative_script_sha256": script_hashes,
        "native_launcher": {
            "source": str(CAL / "scripts/stage0_launcher.swift"),
            "source_sha256": script_hashes.get("Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift"),
            "production_binary": str(PRODUCTION_LAUNCHER),
            "production_binary_sha256": production_hash,
            "test_binary": str(TEST_LAUNCHER),
            "test_binary_sha256": test_hash,
            "compile_transcript": str(COMPILE_TRANSCRIPT),
            "compile_transcript_sha256": sha256(COMPILE_TRANSCRIPT),
        },
        "native_launcher_selftest": {
            "path": str(SELFTEST_JSON),
            "sha256": sha256(SELFTEST_JSON),
            "status": selftest.get("status") if selftest else None,
            "frozen_dag_sha256": selftest.get("checks", {}).get("frozen_dag_hash") if selftest else None,
        },
        "negative_gate_tests": {
            "path": str(NEGATIVE_REPORT),
            "sha256": sha256(NEGATIVE_REPORT),
            "status": negative.get("status") if negative else None,
            "target_invocations_started": negative.get("target_invocations_started") if negative else None,
        },
        "process_inventory": {
            "path": str(PROCESS_INVENTORY),
            "sha256": sha256(PROCESS_INVENTORY),
            "status": inventory.get("status") if inventory else None,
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
        "target_launches_in_repair_turn": 0,
        "cal02_a1_status": "unconsumed",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(OUT)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
