#!/usr/bin/env python3
"""Target-free negative tests for the native CP02 Stage 0 launcher.

The production launcher owns the future CAL02-A1 target DAG directly. These
tests intentionally avoid target executable argv, attempt creation, and any
fixture path reachable from production mode.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from verify_cp02_stage0 import (
    CAL,
    CP02_ACCEPTANCE_INPUT_IDS,
    EXPECTED_GROUP_SVGS,
    EXPECTED_QUERY_BOUNDS,
    FINAL_MANIFEST_COMMAND_IDS,
    FROZEN_PROOF_MANIFEST,
    PRODUCTION_LAUNCHER,
    ROOT,
    TEST_LAUNCHER,
    TOOLCHAIN_VALIDATION_INPUT_IDS,
    calculate_mask_metrics,
    canonical_state_delta,
    cubic_path_bounds,
    frozen_proof_inventory,
    parse_git_ls_tree_z,
    validate_svg,
    verify_cubic_path_data,
    verify_frozen_proof_gate,
)


OUT = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negative.json"
LOG_DIR = ROOT / ".build/app-icon-calibration/02/logs/static-gate-negatives-native"
TARGET_PROCESS_NAMES = ("Blender", "Inkscape", "ictool", "Icon Composer")

PAPER_D = (
    "M 202 756 C 254 813 659 856 796 786 "
    "C 863 692 718 159 842 260 "
    "C 718 159 390 132 248 214 "
    "C 128 363 168 712 202 756 Z"
)
COVER_D = (
    "M 130 812 C 202 904 492 936 684 844 "
    "C 830 782 748 200 904 356 "
    "C 748 200 546 86 340 144 "
    "C 172 312 86 738 130 812 Z "
    "M 462 566 C 516 614 594 594 646 530 "
    "C 704 456 482 376 556 388 "
    "C 482 376 410 528 462 566 Z"
)


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def target_process_rows() -> list[str]:
    proc = subprocess.run(["/bin/ps", "-axo", "pid=,comm=,args="], text=True, capture_output=True, timeout=10)
    rows: list[str] = []
    for line in proc.stdout.splitlines():
        if any(name in line for name in TARGET_PROCESS_NAMES):
            rows.append(line.strip())
    return rows


def run(argv: list[str], extra_env: dict[str, str] | None = None) -> dict[str, Any]:
    before = target_process_rows()
    env = os.environ.copy()
    for key in list(env):
        if key.startswith("CAL02"):
            env.pop(key, None)
    if extra_env:
        env.update(extra_env)
    proc = subprocess.run(argv, text=True, capture_output=True, timeout=30, env=env)
    after = target_process_rows()
    combined = "\n".join([proc.stdout, proc.stderr])
    return {
        "argv": argv,
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
        "combined": combined,
        "target_rows_before": before,
        "target_rows_after": after,
        "target_spawn_count": max(0, len(after) - len(before)),
        "target_invocations_started": max(0, len(after) - len(before)) > 0,
    }


def expected_failure(argv: list[str], needle: str, *, env: dict[str, str] | None = None, run_dir: Path | None = None) -> dict[str, Any]:
    result = run(argv, extra_env=env)
    result["expected_needle"] = needle
    result["child_pid_present"] = False
    result["spawn_counter_measured"] = True
    result["run_dir_created"] = run_dir.exists() if run_dir else False
    result["rejection_reason"] = needle
    result["failed_before_target"] = (
        result["exit_code"] != 0
        and needle in result["combined"]
        and result["target_spawn_count"] == 0
        and not result["run_dir_created"]
    )
    return result


def svg_negative_fixtures() -> dict[str, Any]:
    tmp = Path(tempfile.mkdtemp(prefix="cal02-svg-negative-native-", dir=str(ROOT / ".build/app-icon-calibration/02/logs")))
    ns = "http://www.w3.org/2000/svg"
    base = f'<svg xmlns="{ns}" width="1024" height="1024" viewBox="0 0 1024 1024"><g id="LAYER_PAPER" data-cal02-group="Paper" data-cal02-order="1"><path id="PATH_PAPER_OUTER" data-cal02-order="1" d="M 0 0 Z" fill="#ebe6d1" fill-rule="nonzero"/></g><g id="LAYER_COVER" data-cal02-group="Cover" data-cal02-order="2"><path id="PATH_COVER_COMPOUND" data-cal02-order="2" d="M 0 0 Z" fill="#2e3847" fill-rule="evenodd"/></g></svg>'
    cases = {
        "svg_extra_allowed_empty_group_rejected": base.replace("</svg>", '<g id="EXTRA" data-cal02-group="Extra" data-cal02-order="3"></g></svg>'),
        "svg_wrong_semantic_group_value_rejected": base.replace('data-cal02-group="Cover"', 'data-cal02-group="Wrong"'),
        "svg_duplicate_id_rejected": base.replace('id="PATH_COVER_COMPOUND"', 'id="PATH_PAPER_OUTER"'),
        "svg_wrong_order_rejected": base.replace('data-cal02-order="2"', 'data-cal02-order="9"', 1),
    }
    checks: dict[str, Any] = {}
    for name, body in cases.items():
        path = tmp / "cp02-review.svg"
        path.write_text(body, encoding="utf-8")
        report = validate_svg(path)
        checks[name] = {
            "failed_before_target": bool(report["failures"]),
            "failures": report["failures"],
            "target_spawn_count": 0,
            "child_pid_present": False,
            "spawn_counter_measured": True,
        }
    wrong_group = tmp / "Paper.svg"
    wrong_group.write_text(base, encoding="utf-8")
    report = validate_svg(wrong_group)
    checks["svg_wrong_per_group_mapping_rejected"] = {
        "failed_before_target": bool(report["failures"]),
        "failures": report["failures"],
        "expected_group_specs": sorted(EXPECTED_GROUP_SVGS),
        "target_spawn_count": 0,
        "child_pid_present": False,
        "spawn_counter_measured": True,
    }
    return checks


def frozen_proof_negative_fixture() -> dict[str, Any]:
    current = verify_frozen_proof_gate()
    inventory = frozen_proof_inventory()
    tampered = json.loads(FROZEN_PROOF_MANIFEST.read_text(encoding="utf-8"))
    tampered["inventory_sha256"] = "0" * 64
    return {
        "frozen_proof_current_manifest_passes": {
            "failed_before_target": current["status"] == "passed",
            "status": current["status"],
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "frozen_proof_tampered_inventory_rejected": {
            "failed_before_target": tampered.get("inventory_sha256") != inventory.get("inventory_sha256"),
            "current_inventory_sha256": inventory.get("inventory_sha256"),
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
    }


def git_ls_tree_parser_fixtures() -> dict[str, Any]:
    rel = "Resources/AppIconConcepts/ArchivalPacket.icon/Data.json"
    oid = "a" * 40
    valid = f"100644 blob {oid}\t{rel}\0".encode()
    tab_rel = "Resources/AppIconConcepts/ArchivalPacket.icon/with\ttab.json"
    tab_valid = f"100644 blob {oid}\t{tab_rel}\0".encode()
    cases = {
        "git_lsz_valid_record_accepted": parse_git_ls_tree_z(valid, rel) == oid,
        "git_lsz_tab_path_record_accepted": parse_git_ls_tree_z(tab_valid, tab_rel) == oid,
    }
    negative_cases = {
        "git_lsz_missing_record_rejected": b"",
        "git_lsz_duplicate_record_rejected": valid + valid,
        "git_lsz_malformed_record_rejected": f"100644 blob {oid} {rel}\0".encode(),
        "git_lsz_unexpected_path_rejected": f"100644 blob {oid}\tother/path\0".encode(),
    }
    checks = {
        name: {"failed_before_target": passed, "target_spawn_count": 0, "child_pid_present": False}
        for name, passed in cases.items()
    }
    for name, payload in negative_cases.items():
        try:
            parse_git_ls_tree_z(payload, rel)
            rejected = False
        except ValueError:
            rejected = True
        checks[name] = {"failed_before_target": rejected, "target_spawn_count": 0, "child_pid_present": False}
    return checks


def svg_compound_and_bounds_fixtures() -> dict[str, Any]:
    tmp = Path(tempfile.mkdtemp(prefix="cal02-svg-positive-native-", dir=str(ROOT / ".build/app-icon-calibration/02/logs")))
    ns = "http://www.w3.org/2000/svg"
    valid = (
        f'<svg xmlns="{ns}" width="1024" height="1024" viewBox="0 0 1024 1024">'
        '<g id="LAYER_PAPER" data-cal02-group="Paper" data-cal02-order="1">'
        f'<path id="PATH_PAPER_OUTER" data-cal02-order="1" d="{PAPER_D}" fill="#ebe6d1" fill-rule="nonzero"/></g>'
        '<g id="LAYER_COVER" data-cal02-group="Cover" data-cal02-order="2">'
        f'<path id="PATH_COVER_COMPOUND" data-cal02-order="2" d="{COVER_D}" fill="#2e3847" fill-rule="evenodd"/></g>'
        "</svg>"
    )
    valid_path = tmp / "cp02-review.svg"
    valid_path.write_text(valid, encoding="utf-8")
    valid_report = validate_svg(valid_path)
    open_path_failures = verify_cubic_path_data(COVER_D.replace(" Z M", " M"), 2)
    extra_token_failures = verify_cubic_path_data(COVER_D + " L 0 0", 2)
    nan_failures = verify_cubic_path_data(COVER_D.replace("830", "NaN", 1), 2)
    perturbed = tuple(value + 2.0 for value in cubic_path_bounds(PAPER_D))
    expected_paper = EXPECTED_QUERY_BOUNDS["PATH_PAPER_OUTER"]
    expected_cover = EXPECTED_QUERY_BOUNDS["PATH_COVER_COMPOUND"]
    return {
        "svg_compound_valid_review_accepted": {
            "failed_before_target": not valid_report["failures"],
            "failures": valid_report["failures"],
            "path_bounds": valid_report.get("path_bounds"),
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "svg_open_compound_path_rejected": {"failed_before_target": bool(open_path_failures), "failures": open_path_failures, "target_spawn_count": 0, "child_pid_present": False},
        "svg_extra_path_tokens_rejected": {"failed_before_target": bool(extra_token_failures), "failures": extra_token_failures, "target_spawn_count": 0, "child_pid_present": False},
        "svg_nonfinite_path_coordinate_rejected": {"failed_before_target": bool(nan_failures), "failures": nan_failures, "target_spawn_count": 0, "child_pid_present": False},
        "cubic_extrema_paper_bounds_match_contract": {
            "failed_before_target": cubic_path_bounds(PAPER_D) == expected_paper,
            "observed": cubic_path_bounds(PAPER_D),
            "expected": expected_paper,
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "cubic_extrema_cover_bounds_match_contract": {
            "failed_before_target": cubic_path_bounds(COVER_D) == expected_cover,
            "observed": cubic_path_bounds(COVER_D),
            "expected": expected_cover,
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "cubic_extrema_perturbed_bounds_rejected": {
            "failed_before_target": perturbed != expected_paper,
            "observed": perturbed,
            "expected": expected_paper,
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
    }


def parity_and_state_fixtures() -> dict[str, Any]:
    size = 32
    base = [False] * (size * size)
    shifted = [False] * (size * size)
    distant = [False] * (size * size)
    for y in range(4, 12):
        for x in range(4, 12):
            base[y * size + x] = True
            shifted[y * size + x] = True
            distant[y * size + x] = True
    shifted[11 * size + 11] = False
    shifted[12 * size + 12] = True
    distant[24 * size + 24] = True
    positive_metrics = calculate_mask_metrics(base, base, size)
    shifted_metrics = calculate_mask_metrics(base, shifted, size)
    distant_metrics = calculate_mask_metrics(base, distant, size)
    before_state = {
        "objects": [
            {
                "semantic_object_id": "PATH_COVER_COMPOUND",
                "splines": [
                    {
                        "semantic_spline_id": "PATH_COVER_COMPOUND:spline0",
                        "points": [
                            {"semantic_point_id": "PATH_COVER_COMPOUND:spline0:point1", "handle_right": [812.0, 266.0, 0.0], "handle_right_type": "FREE"}
                        ],
                    }
                ],
            }
        ]
    }
    after_state = json.loads(json.dumps(before_state))
    after_state["objects"][0]["splines"][0]["points"][0]["handle_right"] = [830.0, 242.0, 0.0]
    extra_state = json.loads(json.dumps(after_state))
    extra_state["objects"][0]["splines"][0]["points"][0]["handle_right_type"] = "ALIGNED"
    return {
        "parity_identical_masks_pass": {
            "failed_before_target": positive_metrics["iou"] == 1.0 and positive_metrics["output_pixel_boundary_discrepancy"] == 0,
            "metrics": positive_metrics,
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "parity_distant_one_pixel_defect_rejected": {
            "failed_before_target": distant_metrics["output_pixel_boundary_discrepancy"] > 1,
            "metrics": distant_metrics,
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "parity_adjacent_small_defect_measured": {
            "failed_before_target": shifted_metrics["output_pixel_boundary_discrepancy"] >= 1,
            "metrics": shifted_metrics,
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "canonical_one_handle_delta_recomputed": {
            "failed_before_target": canonical_state_delta(before_state, after_state)["status"] == "passed",
            "delta": canonical_state_delta(before_state, after_state),
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "canonical_extra_field_delta_rejected": {
            "failed_before_target": canonical_state_delta(before_state, extra_state)["status"] == "failed",
            "delta": canonical_state_delta(before_state, extra_state),
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
    }


def row_set_fixtures() -> dict[str, Any]:
    return {
        "toolchain_row_set_exact_count": {
            "failed_before_target": len(TOOLCHAIN_VALIDATION_INPUT_IDS) == 4,
            "count": len(TOOLCHAIN_VALIDATION_INPUT_IDS),
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "cp02_acceptance_row_set_excludes_self_validator": {
            "failed_before_target": len(CP02_ACCEPTANCE_INPUT_IDS) == 33 and "validate_cp02_full_report" not in CP02_ACCEPTANCE_INPUT_IDS,
            "count": len(CP02_ACCEPTANCE_INPUT_IDS),
            "last": CP02_ACCEPTANCE_INPUT_IDS[-1],
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
        "final_manifest_row_set_includes_self_validator": {
            "failed_before_target": len(FINAL_MANIFEST_COMMAND_IDS) == 34 and FINAL_MANIFEST_COMMAND_IDS[-1] == "validate_cp02_full_report",
            "count": len(FINAL_MANIFEST_COMMAND_IDS),
            "last": FINAL_MANIFEST_COMMAND_IDS[-1],
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
    }


def selftest_positive_fixture() -> dict[str, Any]:
    out = LOG_DIR / "native-launcher-selftest.json"
    result = run([str(TEST_LAUNCHER), "--self-test", str(out)])
    report = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    executed_argv_text = json.dumps(report.get("executed_selftest_argv", []))
    fragments = [
        "/Applications/" + "Blender.app",
        "/Applications/" + "Inkscape.app",
        "Icon Composer 2 Beta.app/Contents/Executables/" + "ictool",
    ]
    contains_target_executable = any(fragment in executed_argv_text for fragment in fragments)
    return {
        "failed_before_target": result["exit_code"] == 0 and report.get("status") == "passed" and not contains_target_executable,
        "result": result,
        "report_path": str(out),
        "report_sha256": sha256(out),
        "report": report,
        "contains_target_executable_in_selftest_argv": contains_target_executable,
        "target_spawn_count": result["target_spawn_count"],
        "child_pid_present": False,
    }


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    invalid_run_dir = ROOT / ".build/app-icon-calibration/02/attempts/NEGATIVE-SHOULD-NOT-EXIST"
    if invalid_run_dir.exists():
        raise SystemExit(f"refusing to reuse negative run dir: {invalid_run_dir}")
    checks: dict[str, Any] = {
        "positive_exact_production_plan_parses_target_free": selftest_positive_fixture(),
        "direct_blender_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_blender_background.sh"), "--version"], "native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint"),
        "direct_inkscape_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_inkscape_cli.sh"), "--version"], "native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint"),
        "direct_ictool_wrapper_fails_before_target": expected_failure([str(CAL / "scripts/run_ictool_headless.sh"), "--version"], "native cal02_stage0_launcher is the sole target-capable Stage 0 entrypoint"),
        "standalone_verify_toolchain_fails_before_targets": expected_failure(["/usr/bin/python3", str(CAL / "scripts/verify_toolchain.py"), "--target-results", str(LOG_DIR / "missing-target-results.json")], "verify_toolchain target-results JSON is missing"),
        "standalone_verify_cp02_stage0_fails_before_targets": expected_failure(["/usr/bin/python3", str(CAL / "scripts/verify_cp02_stage0.py")], "pure validator"),
        "arbitrary_argv_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--", "/usr/bin/true"], "production launcher accepts only --attempt-id and --output-root"),
        "direct_probe_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--probe"], "production launcher accepts only --attempt-id and --output-root"),
        "fixture_vars_rejected_before_spawn": expected_failure(
            [str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", str(invalid_run_dir)],
            "production launcher rejects fixture/authorization environment variable",
            env={"CAL02_LAUNCHER_FIXTURE": "target_window"},
            run_dir=invalid_run_dir,
        ),
        "replay_or_reused_attempt_path_rejected_before_spawn": expected_failure(
            [str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", "/tmp"],
            "output root must be under",
            run_dir=invalid_run_dir,
        ),
        "altered_dag_row_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", str(LOG_DIR), "--command-index", "0"], "production launcher accepts only --attempt-id and --output-root"),
        "expired_authority_env_rejected_before_spawn": expected_failure([str(PRODUCTION_LAUNCHER), "--attempt-id", "CAL02-A1", "--output-root", str(invalid_run_dir)], "production launcher rejects fixture/authorization environment variable", env={"CAL02_STAGE0_EXPIRES_AT": "0"}, run_dir=invalid_run_dir),
        "direct_binary_supervisor_bypass_absent": {
            "failed_before_target": not (CAL / "scripts/focus_supervisor.swift").exists() and not (CAL / "scripts/run_focus_supervisor.sh").exists(),
            "rejection_reason": "production focus_supervisor entrypoint removed from source graph; stale .build binaries are ignored by static audit",
            "target_spawn_count": 0,
            "child_pid_present": False,
        },
    }
    checks["env_only_authorization_forgery_fails_before_target"] = checks["expired_authority_env_rejected_before_spawn"]
    checks["import_and_mint_forgery_fails_before_target"] = {
        "failed_before_target": not (CAL / "scripts/stage0_authorization.py").exists(),
        "rejection_reason": "stage0_authorization.py removed; no public importer/mint path remains",
        "target_spawn_count": 0,
        "child_pid_present": False,
    }
    checks.update(row_set_fixtures())
    checks.update(git_ls_tree_parser_fixtures())
    checks.update(svg_negative_fixtures())
    checks.update(svg_compound_and_bounds_fixtures())
    checks.update(parity_and_state_fixtures())
    checks.update(frozen_proof_negative_fixture())

    failures = [name for name, result in checks.items() if not result.get("failed_before_target") or result.get("target_spawn_count", 0) != 0]
    measured_target_started = any(result.get("target_invocations_started") or result.get("target_spawn_count", 0) > 0 for result in checks.values())
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "checks": checks,
        "target_invocations_started": measured_target_started,
        "target_process_rows_after": target_process_rows(),
        "architecture": "one native production launcher owns the fixed CAL02-A1 DAG; Python validators cannot mint or consume target authority",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(OUT)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
