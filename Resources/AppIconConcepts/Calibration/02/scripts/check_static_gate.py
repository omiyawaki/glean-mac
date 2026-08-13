#!/usr/bin/env python3
"""Independently verify one fresh target-free CAL02 preflight bundle.

This checker grants no execution authority. It recomputes the repository,
plan, reviewed-input, stream, process-baseline, and CAL02-A1 namespace claims
from raw bundle evidence rather than trusting producer pass booleans.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
from pathlib import Path
from typing import Any

from run_target_free_preflight import (
    APPLE_APP_TOOLS_ROOT,
    PROTECTED_HEAD_PATHS,
    canonical_json_bytes,
    external_dependency_snapshot,
    git_bytes,
    git_text,
    hash_input,
    immutable_state_snapshot,
    parse_porcelain_z,
    sha256_bytes,
    snapshot_a1_namespace,
    snapshot_sha256,
    target_snapshot,
)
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
DEFAULT_BUNDLE_ROOT = ROOT / ".build/app-icon-calibration/02/preflight-bundles"
SCRIPTS_ROOT = ROOT / "Resources/AppIconConcepts/Calibration/02/scripts"
SELFTEST_CHECK_NAMES = {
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
}
SELFTEST_FAILURE_SCENARIOS = {
    "target_activation_fixture_fails_closed",
    "target_window_fixture_fails_closed",
    "session_sleep_fixture_fails_closed",
    "api_failure_fixture_fails_closed",
    "sample_gap_fixture_fails_on_first_resumed_sample",
    "probe_stall_fixture_fails_closed",
    "timeout_fixture_reaps_group",
    "immediate_double_fork_denied_by_production_envelope",
    "detached_descendant_setsid_reparent_fails_and_reaps_identity",
}
NEGATIVE_CHECK_NAMES = {
    "compile_separated_native_selftest_passes",
    "toolchain_row_set_exact_count",
    "cp02_acceptance_row_set_excludes_self_validator",
    "final_manifest_row_set_includes_self_validator",
    "blender_background_contract_current_plan_passes",
    "blender_every_row_missing_background_rejected",
    "blender_every_row_missing_disable_autoexec_rejected",
    "blender_every_row_wrong_python_exit_code_rejected",
    "blender_every_row_missing_reduced_priority_rejected",
    "blender_every_row_too_many_threads_rejected",
    "blender_executable_target_mapping_rejected",
    "git_lsz_valid_record_accepted",
    "git_lsz_tab_path_record_accepted",
    "git_lsz_missing_record_rejected",
    "git_lsz_duplicate_record_rejected",
    "git_lsz_malformed_record_rejected",
    "git_lsz_unexpected_path_rejected",
    "svg_extra_allowed_empty_group_rejected",
    "svg_wrong_semantic_group_value_rejected",
    "svg_duplicate_id_rejected",
    "svg_wrong_order_rejected",
    "svg_wrong_per_group_mapping_rejected",
    "svg_compound_valid_review_accepted",
    "svg_open_compound_path_rejected",
    "svg_extra_path_tokens_rejected",
    "svg_nonfinite_path_coordinate_rejected",
    "svg_off_canvas_coordinate_rejected",
    "svg_cyclic_endpoint_mismatch_rejected",
    "cubic_extrema_paper_bounds_match_contract",
    "cubic_extrema_cover_bounds_match_contract",
    "cubic_extrema_perturbed_bounds_rejected",
    "parity_identical_masks_pass",
    "parity_distant_one_pixel_defect_rejected",
    "parity_adjacent_small_defect_measured",
    "parity_empty_masks_rejected",
    "parity_full_canvas_masks_rejected",
    "parity_identical_wrong_geometry_rejected",
    "parity_bbox_tolerance_boundary_is_inclusive",
    "parity_boundary_extractors_use_foreground_edges",
    "parity_count_range_boundaries_are_inclusive",
    "parity_exactly_one_component_gate_rejects_second_component",
    "parity_forged_passed_report_wrong_masks_rejected",
    "parity_rgb_without_alpha_rejected",
    "parity_sparse_correct_bbox_corners_rejected",
    "parity_synthetic_contract_envelope_passes",
    "canonical_one_handle_delta_recomputed",
    "canonical_extra_field_delta_rejected",
    "canonical_collection_shape_delta_rejected",
    "frozen_proof_current_manifest_passes",
    "frozen_proof_tampered_inventory_rejected",
}


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def finite_number(value: Any) -> bool:
    return type(value) in {int, float} and math.isfinite(float(value))


def validate_preflight_artifact_semantics(
    artifacts_dir: Path,
    plan: dict[str, Any],
    plan_path: Path,
    failures: list[str],
) -> None:
    expected = {
        "native-launcher-selftest.json": "native self-test",
        "static-audit.json": "static audit",
        "static-gate-negative.json": "static negative fixtures",
    }
    payloads: dict[str, dict[str, Any]] = {}
    for name, label in expected.items():
        path = artifacts_dir / name
        if not path.is_file() or path.is_symlink():
            failures.append(f"{label} artifact is missing or unsafe")
            continue
        try:
            payloads[name] = read_json_nofollow(path)
        except Exception as error:
            failures.append(f"{label} artifact is malformed: {error}")
    production_binary = artifacts_dir / "cal02_stage0_launcher"
    selftest_binary = artifacts_dir / "cal02_stage0_launcher_selftest"
    selftest_path = artifacts_dir / "native-launcher-selftest.json"
    selftest = payloads.get("native-launcher-selftest.json", {})
    require(selftest.get("schema_version") == 1, "native self-test schema mismatch", failures)
    require(selftest.get("status") == "passed" and selftest.get("failures") == [], "native self-test semantics are not passed", failures)
    require(selftest.get("target_invocations_started") is False, "native self-test reports a target invocation", failures)
    require(selftest.get("selftest_argv_policy") == "target-free self-tests execute only harmless non-target fixture argv", "native self-test argv policy mismatch", failures)
    require(production_binary.is_file() and not production_binary.is_symlink(), "production binary artifact is missing or unsafe", failures)
    require(selftest_binary.is_file() and not selftest_binary.is_symlink(), "self-test binary artifact is missing or unsafe", failures)
    if production_binary.is_file() and selftest_binary.is_file():
        production_hash = file_sha256(production_binary)
        selftest_hash = file_sha256(selftest_binary)
        require(selftest.get("production_binary_sha256") == production_hash, "native self-test production binary hash mismatch", failures)
        require(selftest.get("binary_sha256") == selftest_hash, "native self-test binary hash mismatch", failures)
        require(production_hash != selftest_hash, "production and self-test binaries are identical", failures)
    checks = selftest.get("checks")
    require(isinstance(checks, dict), "native self-test check matrix is missing", failures)
    if isinstance(checks, dict):
        require(set(checks) == SELFTEST_CHECK_NAMES | {"frozen_dag_hash"}, "native self-test exact check-name inventory mismatch", failures)
        require(checks.get("frozen_dag_hash") == fixed_dag_sha256(plan), "native self-test DAG hash mismatch", failures)
        for name in sorted(SELFTEST_CHECK_NAMES):
            row = checks.get(name)
            require(
                isinstance(row, dict) and row.get("status") == "passed" and row.get("measured") is True,
                f"native self-test lacks exact measured pass: {name}",
                failures,
            )
        canonical_row = checks.get("python_compatible_canonical_json_paths", {})
        expected_plan_hash = plan_sha256(plan)
        require(
            isinstance(canonical_row, dict)
            and canonical_row.get("observed_fixed_plan_sha256") == expected_plan_hash
            and canonical_row.get("expected_fixed_plan_sha256") == expected_plan_hash,
            "native self-test does not prove Python/Swift full-plan canonical hash equality",
            failures,
        )
        baseline_row = checks.get("pre_existing_target_process_baseline_unchanged", {})
        fallback_row = baseline_row.get("audit_token_bound_deleted_executable_fixture", {}) if isinstance(baseline_row, dict) else {}
        mappings = fallback_row.get("executable_mappings", []) if isinstance(fallback_row, dict) else []
        snapshot_latency = baseline_row.get("exact_production_snapshot_latency_seconds") if isinstance(baseline_row, dict) else None
        require(
            isinstance(baseline_row, dict)
            and baseline_row.get("baseline") == baseline_row.get("final") == baseline_row.get("exact_production_snapshot")
            and finite_number(snapshot_latency) and 0 < snapshot_latency <= 0.25
            and baseline_row.get("fallback_mapping_classifier_detects_target_bundle_mapping") is True
            and baseline_row.get("complete_unrelated_mapping_set_classified_non_target") is True
            and baseline_row.get("audit_token_stable_execution_accepted") is True
            and baseline_row.get("audit_token_exec_transition_rejected") is True
            and isinstance(fallback_row, dict)
            and fallback_row.get("passed") is True
            and fallback_row.get("proc_pidpath_failed_closed") is True
            and fallback_row.get("unlinked_regular_executable_mapping_observed") is True
            and fallback_row.get("classified_non_target_without_pid_name_signer_or_path_exception") is True
            and isinstance(mappings, list)
            and any(isinstance(row, dict) and row.get("link_count") == 0 for row in mappings),
            "native self-test lacks measured audit-token-bound unlinked-executable fallback evidence",
            failures,
        )
        for name in sorted(SELFTEST_FAILURE_SCENARIOS):
            row = checks.get(name) if isinstance(checks.get(name), dict) else {}
            child = row.get("child_live") if isinstance(row.get("child_live"), dict) else {}
            require(type(child.get("pid")) is int and child.get("pid", 0) > 0, f"native self-test lacks live PID: {name}", failures)
            require(type(child.get("pgid")) is int and child.get("pgid", 0) > 0, f"native self-test lacks live PGID: {name}", failures)
            require(child.get("cleanup_ownership_installed") is True, f"native self-test lacks cleanup ownership: {name}", failures)
            require(row.get("final_group_absent") is True and row.get("direct_child_pid_dead") is True, f"native self-test lacks final process absence: {name}", failures)
            require(isinstance(row.get("observed_violations"), list) and bool(row.get("observed_violations")), f"native self-test lacks measured violation: {name}", failures)
            require(isinstance(row.get("termination_chronology"), list) and bool(row.get("termination_chronology")), f"native self-test lacks termination chronology: {name}", failures)
            elapsed = row.get("elapsed_seconds")
            require(finite_number(elapsed) and 0 < elapsed <= 6.0, f"native self-test elapsed time is invalid/unbounded: {name}", failures)
    executed = selftest.get("executed_selftest_argv")
    require(isinstance(executed, list) and len(executed) == 9, "native self-test scenario coverage mismatch", failures)
    if isinstance(executed, list):
        encoded = [canonical_json_bytes(row) for row in executed]
        require(len(set(encoded)) == 9, "native self-test argv scenarios are not distinct", failures)
        shell_rows = [row for row in executed if isinstance(row, list) and row[:2] == ["/bin/sh", "-c"]]
        python_rows = [row for row in executed if isinstance(row, list) and row[:2] == ["/usr/bin/python3", "-c"]]
        require(len(shell_rows) == 7 and all(len(row) == 3 for row in shell_rows), "native shell self-test argv inventory mismatch", failures)
        require(len(python_rows) == 2 and all(len(row) == 4 for row in python_rows), "native process-safety self-test argv inventory mismatch", failures)
        argv_text = json.dumps(executed)
        require(not any(token in argv_text for token in ("Blender.app", "Inkscape.app", "Icon Composer", "/ictool")), "native self-test argv contains a target executable", failures)
        no_fork = checks.get("immediate_double_fork_denied_by_production_envelope", {}) if isinstance(checks, dict) else {}
        detached = checks.get("detached_descendant_setsid_reparent_fails_and_reaps_identity", {}) if isinstance(checks, dict) else {}
        require(no_fork.get("no_fork_evidence_passed") is True, "native no-fork fixture lacks measured kernel denial evidence", failures)
        require(detached.get("detached_evidence_passed") is True, "native detached-descendant fixture lacks setsid/reparent/reap evidence", failures)

    static_audit = payloads.get("static-audit.json", {})
    require(static_audit.get("schema_version") == 1, "static audit schema mismatch", failures)
    require(static_audit.get("status") == "passed" and static_audit.get("failures") == [], "static audit semantics are not passed", failures)
    fixed_plan = static_audit.get("fixed_plan") if isinstance(static_audit.get("fixed_plan"), dict) else {}
    require(
        fixed_plan == {
            "path": str(plan_path),
            "file_sha256": file_sha256(plan_path),
            "canonical_sha256": plan_sha256(plan),
            "fixed_dag_sha256": fixed_dag_sha256(plan),
            "command_count": 34,
        },
        "static audit exact plan binding mismatch",
        failures,
    )
    expected_script_hashes = {
        str(path.relative_to(ROOT)): file_sha256(path)
        for path in sorted(SCRIPTS_ROOT.rglob("*"))
        if path.is_file() and not path.is_symlink()
    }
    require(static_audit.get("operative_script_sha256") == expected_script_hashes, "static audit exact source hash inventory mismatch", failures)
    launcher = static_audit.get("native_launcher") if isinstance(static_audit.get("native_launcher"), dict) else {}
    require(launcher.get("source") == str(SCRIPTS_ROOT / "stage0_launcher.swift"), "static audit launcher source path mismatch", failures)
    require(launcher.get("source_sha256") == file_sha256(SCRIPTS_ROOT / "stage0_launcher.swift"), "static audit launcher source hash mismatch", failures)
    require(launcher.get("production_binary") == str(production_binary), "static audit production binary path mismatch", failures)
    require(launcher.get("test_binary") == str(selftest_binary), "static audit self-test binary path mismatch", failures)
    if production_binary.is_file() and selftest_binary.is_file():
        require(launcher.get("production_binary_sha256") == file_sha256(production_binary), "static audit production binary hash mismatch", failures)
        require(launcher.get("test_binary_sha256") == file_sha256(selftest_binary), "static audit self-test binary hash mismatch", failures)
    audit_selftest = static_audit.get("native_launcher_selftest") if isinstance(static_audit.get("native_launcher_selftest"), dict) else {}
    require(audit_selftest.get("path") == str(selftest_path), "static audit self-test report path mismatch", failures)
    if selftest_path.is_file():
        require(audit_selftest.get("sha256") == file_sha256(selftest_path), "static audit self-test report hash mismatch", failures)
    require(audit_selftest.get("status") == "passed" and audit_selftest.get("frozen_dag_sha256") == fixed_dag_sha256(plan), "static audit self-test semantic binding mismatch", failures)
    require(
        static_audit.get("execution_evidence")
        == {
            "owner": "nonce-bound target-free preflight bundle",
            "verification": "verified independently by check_static_gate.py",
            "note": "This source audit does not trust or summarize mutable shared-.build negative-test or process-inventory reports.",
        },
        "static audit execution-evidence ownership mismatch",
        failures,
    )
    negative = payloads.get("static-gate-negative.json", {})
    require(negative.get("schema_version") == 1, "static negative fixture schema mismatch", failures)
    require(negative.get("status") == "passed" and negative.get("failures") == [], "negative fixture semantics are not passed", failures)
    require(negative.get("production_launcher_invocations") == 0, "negative fixtures report production launcher invocation", failures)
    require(negative.get("execution_scope") == "pure Python parsers plus compile-separated harmless native self-test entrypoint", "negative fixture execution scope mismatch", failures)
    require(negative.get("target_observation_owner") == "continuous outer target-free preflight", "negative fixture target-observation owner mismatch", failures)
    negative_checks = negative.get("checks")
    require(isinstance(negative_checks, dict) and set(negative_checks) == NEGATIVE_CHECK_NAMES, "negative fixture exact check-name inventory mismatch", failures)
    if isinstance(negative_checks, dict):
        for name in sorted(NEGATIVE_CHECK_NAMES):
            row = negative_checks.get(name)
            require(isinstance(row, dict) and row.get("failed_before_target") is True, f"negative fixture row is false/vacuous: {name}", failures)
        native_row = negative_checks.get("compile_separated_native_selftest_passes") if isinstance(negative_checks.get("compile_separated_native_selftest_passes"), dict) else {}
        require(native_row.get("production_launcher_invoked") is False, "negative fixtures invoked the production launcher", failures)
        require(native_row.get("report_path") == str(selftest_path), "negative fixtures consumed the wrong self-test report", failures)
        if selftest_path.is_file():
            require(native_row.get("report_sha256") == file_sha256(selftest_path), "negative fixtures self-test report hash mismatch", failures)
        require(native_row.get("native_report_status") == "passed", "negative fixtures parsed a non-passing self-test", failures)
        require(native_row.get("native_check_count") == len(SELFTEST_CHECK_NAMES) + 1, "negative fixtures native check-count mismatch", failures)
        require(native_row.get("missing_required_checks") == [] and native_row.get("failed_required_checks") == [], "negative fixtures report missing/failed native checks", failures)
        require(native_row.get("executed_selftest_argv") == executed, "negative fixtures self-test argv evidence mismatch", failures)


def read_json_nofollow(path: Path) -> dict[str, Any]:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"evidence path is not a regular non-symlink file: {path}")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return value


def validate_observer_evidence(observer: dict[str, Any], plan: dict[str, Any], failures: list[str]) -> None:
    baseline = observer.get("baseline")
    samples = observer.get("samples")
    contract_interval = plan["preflight"]["sample_interval_seconds"]
    contract_max_gap = plan["preflight"]["max_sample_gap_seconds"]
    require(observer.get("sample_interval_seconds") == contract_interval, "target observer sample interval mismatch", failures)
    require(observer.get("max_sample_gap_seconds") == contract_max_gap, "target observer maximum gap contract mismatch", failures)
    require(isinstance(baseline, list), "target baseline missing", failures)
    require(isinstance(samples, list) and bool(samples), "target observer samples missing", failures)
    if isinstance(baseline, list):
        require(observer.get("baseline_sha256") == snapshot_sha256(baseline), "target baseline hash mismatch", failures)
        final_snapshot = observer.get("final_snapshot_after_observer_stop")
        require(isinstance(final_snapshot, list), "final target snapshot after observer stop is missing", failures)
        if isinstance(final_snapshot, list):
            require(final_snapshot == baseline, "final target snapshot after observer stop differs from baseline", failures)
            require(
                observer.get("final_snapshot_after_observer_stop_sha256") == snapshot_sha256(final_snapshot),
                "final target snapshot after observer stop hash mismatch",
                failures,
            )
    if isinstance(samples, list):
        require(observer.get("sample_count") == len(samples), "target sample count mismatch", failures)
        recomputed_gaps: list[float] = []
        previous_start: float | None = None
        for index, sample in enumerate(samples):
            require(isinstance(sample, dict), f"target sample {index} is not an object", failures)
            if not isinstance(sample, dict):
                continue
            require(sample.get("index") == index, f"target sample index mismatch at {index}", failures)
            has_error = "error" in sample
            require(not has_error, f"target sample {index} recorded an identity error", failures)
            started = sample.get("started_monotonic")
            ended = sample.get("ended_monotonic")
            duration = sample.get("sample_duration_seconds")
            gap = sample.get("gap_since_previous_seconds")
            require(finite_number(started) and finite_number(ended), f"target sample {index} has non-finite monotonic endpoints", failures)
            require(finite_number(duration), f"target sample {index} has a non-finite duration", failures)
            require(finite_number(gap), f"target sample {index} has a non-finite gap", failures)
            if not all(finite_number(value) for value in (started, ended, duration, gap)):
                continue
            started_value = float(started)
            ended_value = float(ended)
            duration_value = float(duration)
            gap_value = float(gap)
            require(ended_value >= started_value, f"target sample {index} monotonic interval is reversed", failures)
            require(0 <= duration_value <= contract_max_gap, f"target sample {index} identity probe stalled", failures)
            require(
                math.isclose(ended_value - started_value, duration_value, rel_tol=1e-12, abs_tol=1e-9),
                f"target sample {index} duration is not independently recomputable",
                failures,
            )
            recomputed_gap = 0.0 if previous_start is None else started_value - previous_start
            require(previous_start is None or started_value > previous_start, f"target sample {index} start order is not strictly increasing", failures)
            require(0 <= recomputed_gap <= contract_max_gap, f"target sample {index} recomputed gap exceeds contract", failures)
            require(
                math.isclose(recomputed_gap, gap_value, rel_tol=1e-12, abs_tol=1e-9),
                f"target sample {index} start gap is not independently recomputable",
                failures,
            )
            recomputed_gaps.append(recomputed_gap)
            previous_start = started_value
            if has_error:
                continue
            require(sample.get("observed_sha256") == observer.get("baseline_sha256"), f"target sample {index} differs from baseline", failures)
            require(sample.get("matches_baseline") is True, f"target sample {index} did not match baseline", failures)
        claimed_max = observer.get("max_observed_gap_seconds")
        expected_max = max(recomputed_gaps, default=0.0)
        require(finite_number(claimed_max), "target maximum observed gap is non-finite", failures)
        if finite_number(claimed_max):
            require(
                math.isclose(float(claimed_max), expected_max, rel_tol=1e-12, abs_tol=1e-9),
                "target maximum observed gap is not independently recomputable",
                failures,
            )
    require(observer.get("failures") == [], "target observer recorded failures", failures)


def validate_immutable_checkpoints(
    payload: dict[str, Any],
    plan: dict[str, Any],
    plan_path: Path,
    expected_commands: list[dict[str, Any]],
    failures: list[str],
) -> dict[str, Any] | None:
    try:
        current_state = immutable_state_snapshot(plan, plan_path)
    except Exception as error:
        failures.append(f"current immutable state verification failed closed: {error}")
        current_state = None
    expected_labels = [
        label
        for row in expected_commands
        for label in (f"before:{row['id']}", f"after:{row['id']}")
    ] + ["before_seal"]
    checkpoints = payload.get("immutable_checkpoints")
    require(isinstance(checkpoints, list), "immutable checkpoint evidence is not a list", failures)
    expected_hash_rows: list[dict[str, str]] = []
    checkpoint_by_label: dict[str, dict[str, Any]] = {}
    if isinstance(checkpoints, list):
        observed_labels = [row.get("label") for row in checkpoints if isinstance(row, dict)]
        require(observed_labels == expected_labels, "immutable checkpoint label/order/coverage mismatch", failures)
        require(len(checkpoints) == len(expected_labels), "immutable checkpoint count mismatch", failures)
        for index, row in enumerate(checkpoints):
            if not isinstance(row, dict):
                failures.append(f"immutable checkpoint {index} is not an object")
                continue
            require(set(row) == {"label", "state", "state_sha256"}, f"immutable checkpoint {index} field set mismatch", failures)
            state = row.get("state")
            require(isinstance(state, dict), f"immutable checkpoint {index} state is missing", failures)
            if isinstance(state, dict):
                recomputed = sha256_bytes(canonical_json_bytes(state))
                require(row.get("state_sha256") == recomputed, f"immutable checkpoint {index} hash mismatch", failures)
                if current_state is not None:
                    require(state == current_state, f"immutable checkpoint {index} differs from current reviewed state", failures)
            label = row.get("label")
            if isinstance(label, str):
                checkpoint_by_label[label] = row
                expected_hash_rows.append({"label": label, "state_sha256": row.get("state_sha256")})
        require(len(set(observed_labels)) == len(observed_labels), "immutable checkpoint labels are duplicated", failures)
    require(payload.get("checkpoint_hashes") == expected_hash_rows, "immutable checkpoint hash index mismatch", failures)
    observed_commands = payload.get("commands")
    if isinstance(observed_commands, list):
        for row in observed_commands:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                continue
            command_id = row["id"]
            before = checkpoint_by_label.get(f"before:{command_id}", {})
            after = checkpoint_by_label.get(f"after:{command_id}", {})
            require(row.get("before_checkpoint_sha256") == before.get("state_sha256"), f"command {command_id} before-checkpoint binding mismatch", failures)
            require(row.get("after_checkpoint_sha256") == after.get("state_sha256"), f"command {command_id} after-checkpoint binding mismatch", failures)
    return current_state


def resolve_bundle(requested: Path | None) -> Path:
    if requested is not None:
        bundle = requested.resolve(strict=True)
    else:
        if not DEFAULT_BUNDLE_ROOT.exists():
            raise ValueError("no target-free preflight bundle root exists")
        candidates = [path for path in DEFAULT_BUNDLE_ROOT.iterdir() if path.is_dir() and re.fullmatch(r"preflight-[0-9a-f]{32}", path.name)]
        if not candidates:
            raise ValueError("no nonce target-free preflight bundles exist")
        bundle = max(candidates, key=lambda path: path.stat().st_mtime_ns).resolve(strict=True)
    if bundle.is_symlink() or bundle.parent.resolve() != DEFAULT_BUNDLE_ROOT.resolve():
        raise ValueError("preflight bundle is not a direct non-symlink child of the reviewed bundle root")
    return bundle


def verify_bundle(bundle: Path, plan_path: Path) -> list[str]:
    failures: list[str] = []
    plan_path = plan_path.resolve(strict=True)
    plan = load_plan(plan_path)
    try:
        payload = read_json_nofollow(bundle / "bundle.json")
        seal = read_json_nofollow(bundle / "SEAL.json")
    except (OSError, ValueError, json.JSONDecodeError) as error:
        return [str(error)]
    nonce_path = bundle / "RUN_NONCE"
    nonce_safe = nonce_path.is_file() and not nonce_path.is_symlink()
    require(nonce_safe, "nonce marker missing or unsafe", failures)
    nonce = ""
    if nonce_safe:
        fd = os.open(nonce_path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            nonce = os.read(fd, 256).decode("ascii", errors="strict").rstrip("\n")
        finally:
            os.close(fd)
    require(re.fullmatch(r"[0-9a-f]{32}", nonce) is not None, "nonce format invalid", failures)
    require(bundle.name == f"preflight-{nonce}", "bundle directory does not bind nonce", failures)
    require(payload.get("nonce") == nonce and seal.get("nonce") == nonce, "nonce differs across bundle artifacts", failures)
    require(payload.get("nonce_marker_sha256") == file_sha256(nonce_path), "nonce marker hash mismatch", failures)
    require(seal.get("bundle_json_sha256") == file_sha256(bundle / "bundle.json"), "bundle seal hash mismatch", failures)
    require(seal.get("status") == payload.get("status"), "bundle seal status mismatch", failures)
    require(payload.get("schema_version") == 1 and payload.get("bundle_kind") == "cal02-target-free-preflight-v1", "bundle schema mismatch", failures)
    require(payload.get("production_launcher_executed") is False, "bundle claims production launcher execution", failures)

    plan_claim = payload.get("plan") or {}
    require(plan_claim.get("path") == str(plan_path.relative_to(ROOT)), "bundle plan path mismatch", failures)
    require(plan_claim.get("file_sha256") == file_sha256(plan_path), "bundle plan file hash mismatch", failures)
    require(plan_claim.get("canonical_sha256") == plan_sha256(plan), "bundle canonical plan hash mismatch", failures)
    require(plan_claim.get("fixed_dag_sha256") == fixed_dag_sha256(plan), "bundle fixed DAG hash mismatch", failures)
    require(plan_claim.get("preflight_commands_sha256") == preflight_commands_sha256(plan), "bundle preflight command-byte hash mismatch", failures)

    expected_commands = expanded_preflight_commands(plan, repo_root=ROOT, bundle_dir=bundle)
    current_state = validate_immutable_checkpoints(payload, plan, plan_path, expected_commands, failures)
    if current_state is not None:
        require(payload.get("repo") == current_state["repo"], "bundle repository state differs from current checkout", failures)
        require(payload.get("reviewed_inputs") == current_state["reviewed_inputs"], "reviewed input inventory/hash mismatch", failures)
    artifacts_dir = bundle / "artifacts"
    expected_artifact_inventory = [
        {"path": str(path.relative_to(bundle)), "size": path.stat().st_size, "sha256": file_sha256(path)}
        for path in sorted(artifacts_dir.iterdir())
        if path.is_file() and not path.is_symlink()
    ]
    require(
        len(expected_artifact_inventory) == len(list(artifacts_dir.iterdir())),
        "artifacts directory contains a non-regular or symlink entry",
        failures,
    )
    require(payload.get("artifact_inventory") == expected_artifact_inventory, "sealed artifact inventory/hash mismatch", failures)
    validate_preflight_artifact_semantics(artifacts_dir, plan, plan_path, failures)
    require(payload.get("command_plan") == expected_commands, "preflight command plan/argv mismatch", failures)
    observed_commands = payload.get("commands")
    require(isinstance(observed_commands, list), "command evidence must be a list", failures)
    if isinstance(observed_commands, list):
        require(len(observed_commands) == len(expected_commands), "preflight command coverage mismatch", failures)
        for index, expected in enumerate(expected_commands):
            if index >= len(observed_commands):
                break
            row = observed_commands[index]
            if not isinstance(row, dict):
                failures.append(f"command {expected['id']} result is not an object")
                continue
            require(
                set(row)
                == {
                    "id", "argv", "timeout_seconds", "started_at", "ended_at", "duration_seconds",
                    "exit_code", "timed_out", "status", "stdout", "stderr", "outputs",
                    "before_checkpoint_sha256", "after_checkpoint_sha256",
                },
                f"command {expected['id']} result field set mismatch",
                failures,
            )
            require(row.get("id") == expected["id"], f"command {index} id mismatch", failures)
            require(row.get("argv") == expected["argv"], f"command {expected['id']} argv mismatch", failures)
            require(row.get("timeout_seconds") == expected["timeout_seconds"], f"command {expected['id']} timeout mismatch", failures)
            require(row.get("outputs") is not None, f"command {expected['id']} output inventory missing", failures)
            expected_output_paths = [str(Path(path).relative_to(bundle)) for path in expected["expected_outputs"]]
            outputs = row.get("outputs") if isinstance(row.get("outputs"), list) else []
            require(
                all(isinstance(item, dict) for item in outputs)
                and [item.get("path") for item in outputs] == expected_output_paths,
                f"command {expected['id']} output path inventory mismatch",
                failures,
            )
            for item in outputs:
                if not isinstance(item, dict):
                    continue
                require(
                    isinstance(item, dict) and set(item) == {"path", "safe_regular_file", "sha256", "size"},
                    f"command {expected['id']} output field set mismatch",
                    failures,
                )
                relative_output = item.get("path")
                if not isinstance(relative_output, str):
                    failures.append(f"command {expected['id']} output path missing")
                    continue
                output_path = bundle / relative_output
                require(output_path.parent == bundle / "artifacts", f"command {expected['id']} output escaped artifacts directory", failures)
                require(item.get("safe_regular_file") is True and output_path.is_file() and not output_path.is_symlink(), f"command {expected['id']} output missing or unsafe", failures)
                if output_path.is_file():
                    require(item.get("sha256") == file_sha256(output_path), f"command {expected['id']} output hash mismatch", failures)
                    require(item.get("size") == output_path.stat().st_size, f"command {expected['id']} output size mismatch", failures)
            require(row.get("exit_code") == 0 and row.get("timed_out") is False and row.get("status") == "passed", f"command {expected['id']} did not pass", failures)
            require(finite_number(row.get("duration_seconds")) and row.get("duration_seconds", -1) >= 0, f"command {expected['id']} duration is invalid", failures)
            require(isinstance(row.get("started_at"), str) and isinstance(row.get("ended_at"), str), f"command {expected['id']} wall-clock evidence is missing", failures)
            for stream_name in ("stdout", "stderr"):
                stream = row.get(stream_name) or {}
                require(isinstance(stream, dict) and set(stream) == {"path", "sha256", "size"}, f"command {expected['id']} {stream_name} field set mismatch", failures)
                relative = stream.get("path")
                if not isinstance(relative, str):
                    failures.append(f"command {expected['id']} {stream_name} path missing")
                    continue
                stream_path = bundle / relative
                require(stream_path.parent == bundle / "streams", f"command {expected['id']} {stream_name} escaped streams directory", failures)
                require(stream_path.is_file() and not stream_path.is_symlink(), f"command {expected['id']} {stream_name} missing or unsafe", failures)
                if stream_path.is_file():
                    require(stream.get("sha256") == file_sha256(stream_path), f"command {expected['id']} {stream_name} hash mismatch", failures)
                    require(stream.get("size") == stream_path.stat().st_size, f"command {expected['id']} {stream_name} size mismatch", failures)

    observer = payload.get("target_observer") or {}
    require(isinstance(observer, dict), "target observer evidence is not an object", failures)
    if isinstance(observer, dict):
        validate_observer_evidence(observer, plan, failures)
    baseline = observer.get("baseline")
    process_inventory = artifacts_dir / "target-process-inventory.json"
    if process_inventory.is_file() and not process_inventory.is_symlink():
        process_payload = read_json_nofollow(process_inventory)
        require(process_payload.get("status") == "passed", "process inventory artifact is not passed", failures)
        require(
            process_payload
            == {
                "schema_version": 1,
                "status": "passed",
                "sample_interval_seconds": observer.get("sample_interval_seconds"),
                "max_sample_gap_seconds": observer.get("max_sample_gap_seconds"),
                "baseline": observer.get("baseline"),
                "baseline_sha256": observer.get("baseline_sha256"),
                "samples": observer.get("samples"),
                "sample_count": observer.get("sample_count"),
                "max_observed_gap_seconds": observer.get("max_observed_gap_seconds"),
                "final_snapshot_after_observer_stop": observer.get("final_snapshot_after_observer_stop"),
                "final_snapshot_after_observer_stop_sha256": observer.get("final_snapshot_after_observer_stop_sha256"),
                "failures": [],
            },
            "process inventory artifact differs from complete sealed observer evidence",
            failures,
        )
    else:
        failures.append("process inventory artifact missing or unsafe")
    try:
        current_targets = target_snapshot(plan)
        require(current_targets == baseline, "current exact target process identities differ from preflight baseline", failures)
    except Exception as error:
        failures.append(f"current target identity verification failed closed: {error}")

    namespace = payload.get("a1_namespace") or {}
    require(namespace.get("before") == namespace.get("after"), "bundle A1 namespace changed", failures)
    require(namespace.get("unchanged") is True, "bundle A1 namespace unchanged claim is false", failures)
    if current_state is not None:
        require(current_state["a1_namespace"] == namespace.get("after"), "current CAL02-A1 namespace differs from sealed post-run snapshot", failures)

    dependencies = payload.get("external_dependencies") or {}
    apple_dependency = dependencies.get("apple_app_tools") or {}
    require(apple_dependency.get("before") == apple_dependency.get("after"), "apple-app-tools changed during preflight", failures)
    require(apple_dependency.get("unchanged") is True, "apple-app-tools unchanged claim is false", failures)
    if current_state is not None:
        require(current_state["apple_app_tools"] == apple_dependency.get("after"), "current apple-app-tools state differs from sealed preflight", failures)

    repo_state = payload.get("repository_state") or {}
    require(repo_state.get("before") == repo_state.get("after"), "repository checkpoint state changed during preflight", failures)
    require(repo_state.get("protected_inputs_before") == repo_state.get("protected_inputs_after"), "protected input checkpoint changed during preflight", failures)
    require(repo_state.get("dirty_paths_before") == [] and repo_state.get("dirty_paths_after") == [], "repository dirty-path evidence is not clean", failures)
    require(repo_state.get("protected_diff_before") == [] and repo_state.get("protected_diff_after") == [], "protected diff evidence is not clean", failures)
    if current_state is not None:
        require(repo_state.get("after") == current_state["repo"], "current repository state differs from sealed preflight", failures)
        require(repo_state.get("protected_inputs_after") == current_state["protected_inputs"], "current protected inputs differ from sealed preflight", failures)
        require(repo_state.get("dirty_paths_after") == current_state["repo"]["dirty_paths"], "current dirty paths differ from sealed preflight", failures)
        require(repo_state.get("protected_diff_after") == current_state["protected_inputs"]["diff_paths"], "current protected diff differs from sealed preflight", failures)
    require(payload.get("failures") == [], "bundle producer recorded failures", failures)
    require(payload.get("status") == "passed" and seal.get("status") == "passed", "bundle is not passed", failures)
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", default="static", choices=("static",))
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    args = parser.parse_args()
    try:
        bundle = resolve_bundle(args.bundle)
        plan_path = args.plan.resolve(strict=True)
        failures = verify_bundle(bundle, plan_path)
    except Exception as error:
        bundle = args.bundle
        failures = [str(error)]
    report = {
        "schema_version": 1,
        "status": "passed" if not failures else "failed",
        "target": args.target,
        "authority_granted": False,
        "bundle": str(bundle) if bundle else None,
        "failures": failures,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not failures else 98


if __name__ == "__main__":
    raise SystemExit(main())
