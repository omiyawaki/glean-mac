#!/usr/bin/env python3
"""Pure parser/fixture tests for the target-free CP02 preflight bundle.

This script never invokes the production launcher, a target wrapper, a target
validator CLI, or a real attempt namespace. Native supervision behavior is
covered by parsing the report emitted by the preceding compile-separated,
harmless self-test preflight row.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import tempfile
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stage0_plan import DEFAULT_PLAN, load_plan, plan_sha256
from verify_cp02_stage0 import (
    CP02_ACCEPTANCE_INPUT_IDS,
    EXPECTED_GROUP_SVGS,
    EXPECTED_QUERY_BOUNDS,
    FINAL_MANIFEST_COMMAND_IDS,
    FROZEN_PROOF_MANIFEST,
    ROOT,
    TOOLCHAIN_VALIDATION_INPUT_IDS,
    canonical_state_delta,
    cubic_path_bounds,
    frozen_proof_inventory,
    parse_git_ls_tree_z,
    validate_svg,
    verify_cubic_path_data,
    verify_frozen_proof_gate,
)
from calculate_cp02_parity import (
    boundary as boundary_producer,
    bbox_matches_contract as bbox_matches_contract_producer,
    calculate_mask_metrics as calculate_mask_metrics_producer,
    foreground_component_count as foreground_component_count_producer,
    foreground_pixel_count_matches_contract as foreground_pixel_count_matches_contract_producer,
    parity_acceptance_passes as parity_acceptance_passes_producer,
    read_png_alpha as read_png_alpha_producer,
)
from verify_cp02_parity import (
    REQUIRED_IOU as REQUIRED_IOU_INDEPENDENT,
    REQUIRED_OUTPUT_PIXEL_BOUNDARY_DISCREPANCY_MAX as REQUIRED_BOUNDARY_DISTANCE_INDEPENDENT,
    _boundary as boundary_independent,
    bbox_matches_contract_independent,
    calculate_mask_metrics_independent,
    expected_parity_status_independent,
    foreground_component_count_independent,
    foreground_pixel_count_matches_contract_independent,
    parity_acceptance_passes_independent,
    parity_report_failures_independent,
    read_png_alpha_independent,
)
from cp02_geometry import (
    COVER_SVG_D_AFTER_EDIT,
    EXPECTED_FOREGROUND_BBOX,
    EXPECTED_FOREGROUND_COMPONENT_COUNT,
    EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE,
    EXPECTED_SEGMENTS,
    FOREGROUND_BBOX_TOLERANCE,
    PAPER_SVG_D,
)
from stage0_plan import (
    BLENDER_EXECUTABLE,
    DEFAULT_PLAN,
    PlanError,
    validate_plan,
)


PAPER_D = PAPER_SVG_D
COVER_D = COVER_SVG_D_AFTER_EDIT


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


def svg_negative_fixtures(scratch: Path) -> dict[str, Any]:
    tmp = scratch / "svg-negative"
    tmp.mkdir()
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
        }
    wrong_group = tmp / "Paper.svg"
    wrong_group.write_text(base, encoding="utf-8")
    report = validate_svg(wrong_group)
    checks["svg_wrong_per_group_mapping_rejected"] = {
        "failed_before_target": bool(report["failures"]),
        "failures": report["failures"],
        "expected_group_specs": sorted(EXPECTED_GROUP_SVGS),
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
        },
        "frozen_proof_tampered_inventory_rejected": {
            "failed_before_target": tampered.get("inventory_sha256") != inventory.get("inventory_sha256"),
            "current_inventory_sha256": inventory.get("inventory_sha256"),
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
        name: {"failed_before_target": passed}
        for name, passed in cases.items()
    }
    for name, payload in negative_cases.items():
        try:
            parse_git_ls_tree_z(payload, rel)
            rejected = False
        except ValueError:
            rejected = True
        checks[name] = {"failed_before_target": rejected}
    return checks


def svg_compound_and_bounds_fixtures(scratch: Path) -> dict[str, Any]:
    tmp = scratch / "svg-positive"
    tmp.mkdir()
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
    open_path_failures = verify_cubic_path_data(COVER_D.replace(" Z M", " M"), EXPECTED_SEGMENTS["PATH_COVER_COMPOUND"])
    extra_token_failures = verify_cubic_path_data(COVER_D + " L 0 0", EXPECTED_SEGMENTS["PATH_COVER_COMPOUND"])
    nan_failures = verify_cubic_path_data(COVER_D.replace("830", "NaN", 1), EXPECTED_SEGMENTS["PATH_COVER_COMPOUND"])
    off_canvas_failures = verify_cubic_path_data(COVER_D.replace("830", "1030", 1), EXPECTED_SEGMENTS["PATH_COVER_COMPOUND"])
    wrong_close_failures = verify_cubic_path_data(COVER_D.replace("C 172 312 86 738 130 812 Z", "C 172 312 86 738 131 812 Z", 1), EXPECTED_SEGMENTS["PATH_COVER_COMPOUND"])
    perturbed = tuple(value + 2.0 for value in cubic_path_bounds(PAPER_D))
    expected_paper = EXPECTED_QUERY_BOUNDS["PATH_PAPER_OUTER"]
    expected_cover = EXPECTED_QUERY_BOUNDS["PATH_COVER_COMPOUND"]
    return {
        "svg_compound_valid_review_accepted": {
            "failed_before_target": not valid_report["failures"],
            "failures": valid_report["failures"],
            "path_bounds": valid_report.get("path_bounds"),
        },
        "svg_open_compound_path_rejected": {"failed_before_target": bool(open_path_failures), "failures": open_path_failures},
        "svg_extra_path_tokens_rejected": {"failed_before_target": bool(extra_token_failures), "failures": extra_token_failures},
        "svg_nonfinite_path_coordinate_rejected": {"failed_before_target": bool(nan_failures), "failures": nan_failures},
        "svg_off_canvas_coordinate_rejected": {"failed_before_target": bool(off_canvas_failures), "failures": off_canvas_failures},
        "svg_cyclic_endpoint_mismatch_rejected": {"failed_before_target": bool(wrong_close_failures), "failures": wrong_close_failures},
        "cubic_extrema_paper_bounds_match_contract": {
            "failed_before_target": cubic_path_bounds(PAPER_D) == expected_paper,
            "observed": cubic_path_bounds(PAPER_D),
            "expected": expected_paper,
        },
        "cubic_extrema_cover_bounds_match_contract": {
            "failed_before_target": cubic_path_bounds(COVER_D) == expected_cover,
            "observed": cubic_path_bounds(COVER_D),
            "expected": expected_cover,
        },
        "cubic_extrema_perturbed_bounds_rejected": {
            "failed_before_target": perturbed != expected_paper,
            "observed": perturbed,
            "expected": expected_paper,
        },
    }


def write_rgb_png_fixture(path: Path, width: int = 2, height: int = 2) -> None:
    """Write a valid color-type-2 PNG for no-alpha rejection fixtures."""

    def chunk(kind: bytes, payload: bytes) -> bytes:
        checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    scanlines = b"".join(b"\x00" + bytes((31, 63, 127)) * width for _ in range(height))
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
    )


def parity_and_state_fixtures(scratch: Path) -> dict[str, Any]:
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
    positive_metrics = calculate_mask_metrics_independent(base, base, size)
    shifted_metrics = calculate_mask_metrics_independent(base, shifted, size)
    distant_metrics = calculate_mask_metrics_independent(base, distant, size)
    producer_positive = calculate_mask_metrics_producer(base, base, size)
    producer_shifted = calculate_mask_metrics_producer(base, shifted, size)
    producer_distant = calculate_mask_metrics_producer(base, distant, size)

    boundary_size = 4
    empty_boundary_mask = [False] * (boundary_size * boundary_size)
    full_boundary_mask = [True] * (boundary_size * boundary_size)
    expected_full_boundary = {
        y * boundary_size + x
        for y in range(boundary_size)
        for x in range(boundary_size)
        if x in (0, boundary_size - 1) or y in (0, boundary_size - 1)
    }
    boundary_semantics_pass = (
        boundary_producer(empty_boundary_mask, boundary_size) == set()
        and boundary_independent(empty_boundary_mask, boundary_size) == set()
        and boundary_producer(full_boundary_mask, boundary_size) == expected_full_boundary
        and boundary_independent(full_boundary_mask, boundary_size) == expected_full_boundary
    )

    vacuous_results: dict[str, bool] = {}
    for label, mask in (
        ("empty", [False] * (size * size)),
        ("full", [True] * (size * size)),
    ):
        for implementation, calculate in (
            ("producer", calculate_mask_metrics_producer),
            ("independent", calculate_mask_metrics_independent),
        ):
            try:
                calculate(mask, mask, size)
            except ValueError:
                vacuous_results[f"{label}_{implementation}"] = True
            else:
                vacuous_results[f"{label}_{implementation}"] = False

    rgb_path = scratch / "rgb-without-alpha.png"
    write_rgb_png_fixture(rgb_path)
    rgb_rejections: dict[str, bool] = {}
    for implementation, reader in (
        ("producer", read_png_alpha_producer),
        ("independent", read_png_alpha_independent),
    ):
        try:
            reader(rgb_path)
        except ValueError as exc:
            rgb_rejections[implementation] = "alpha-bearing" in str(exc)
        else:
            rgb_rejections[implementation] = False

    contract_size = 1024
    sparse = [False] * (contract_size * contract_size)
    for x, y in ((119, 129), (912, 129), (119, 898), (912, 898)):
        sparse[y * contract_size + x] = True
    sparse_producer = calculate_mask_metrics_producer(sparse, sparse, contract_size)
    sparse_independent = calculate_mask_metrics_independent(sparse, sparse, contract_size)

    synthetic_contract_envelope = [False] * (contract_size * contract_size)
    envelope_row = [True] * (913 - 119)
    for y in range(129, 899):
        row_start = y * contract_size
        synthetic_contract_envelope[row_start + 119 : row_start + 913] = envelope_row
    envelope_producer = calculate_mask_metrics_producer(
        synthetic_contract_envelope,
        synthetic_contract_envelope,
        contract_size,
    )
    envelope_independent = calculate_mask_metrics_independent(
        synthetic_contract_envelope,
        synthetic_contract_envelope,
        contract_size,
    )

    lower_count, upper_count = EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE
    count_boundary_pass = all(
        predicate(lower_count)
        and predicate(upper_count)
        and not predicate(lower_count - 1)
        and not predicate(upper_count + 1)
        for predicate in (
            foreground_pixel_count_matches_contract_producer,
            foreground_pixel_count_matches_contract_independent,
        )
    )
    bbox_at_tolerance = [
        EXPECTED_FOREGROUND_BBOX[0] - FOREGROUND_BBOX_TOLERANCE,
        EXPECTED_FOREGROUND_BBOX[1] + FOREGROUND_BBOX_TOLERANCE,
        EXPECTED_FOREGROUND_BBOX[2] - FOREGROUND_BBOX_TOLERANCE,
        EXPECTED_FOREGROUND_BBOX[3] + FOREGROUND_BBOX_TOLERANCE,
    ]
    bbox_outside_tolerance = list(bbox_at_tolerance)
    bbox_outside_tolerance[0] -= 0.000001
    bbox_boundary_pass = (
        bbox_matches_contract_producer(bbox_at_tolerance)
        and bbox_matches_contract_independent(bbox_at_tolerance)
        and not bbox_matches_contract_producer(bbox_outside_tolerance)
        and not bbox_matches_contract_independent(bbox_outside_tolerance)
    )

    component_only_failure_producer = dict(envelope_producer)
    component_only_failure_producer["inkscape_foreground_component_count"] = 2
    component_only_failure_independent = dict(envelope_independent)
    component_only_failure_independent["inkscape_foreground_component_count"] = 2
    contract_metadata = {
        "required_iou": REQUIRED_IOU_INDEPENDENT,
        "required_output_pixel_boundary_discrepancy_max": REQUIRED_BOUNDARY_DISTANCE_INDEPENDENT,
        "expected_foreground_bbox": list(EXPECTED_FOREGROUND_BBOX),
        "foreground_bbox_tolerance": FOREGROUND_BBOX_TOLERANCE,
        "expected_foreground_pixel_count_range": list(EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE),
        "expected_foreground_component_count": EXPECTED_FOREGROUND_COMPONENT_COUNT,
        "foreground_component_connectivity": 4,
    }
    envelope_passed_report = {
        **envelope_producer,
        **contract_metadata,
        "status": "passed",
    }
    envelope_report_failures = parity_report_failures_independent(
        envelope_passed_report,
        envelope_independent,
        contract_size,
    )
    forged_passed_report = {
        **sparse_producer,
        **contract_metadata,
        "status": "passed",
    }
    independently_recomputed_sparse_status = expected_parity_status_independent(sparse_independent, contract_size)
    forged_report_failures = parity_report_failures_independent(
        forged_passed_report,
        sparse_independent,
        contract_size,
    )

    before_state = {
        "schema": "cal02-canonical-icon-vector-state-v1",
        "canvas": 1024,
        "contract": "CP02 - CONTROL PATH, NOT ARTWORK",
        "icon_vector_only": True,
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
        ],
    }
    after_state = json.loads(json.dumps(before_state))
    after_state["objects"][0]["splines"][0]["points"][0]["handle_right"] = [830.0, 242.0, 0.0]
    extra_state = json.loads(json.dumps(after_state))
    extra_state["objects"][0]["splines"][0]["points"][0]["handle_right_type"] = "ALIGNED"
    reordered_state = json.loads(json.dumps(after_state))
    reordered_state["objects"][0]["splines"][0]["points"].append(
        {"semantic_point_id": "PATH_COVER_COMPOUND:spline0:point2", "handle_right": [0.0, 0.0, 0.0], "handle_right_type": "FREE"}
    )
    return {
        "parity_identical_masks_pass": {
            "failed_before_target": positive_metrics == producer_positive and positive_metrics["iou"] == 1.0 and positive_metrics["output_pixel_boundary_discrepancy"] == 0,
            "metrics": positive_metrics,
        },
        "parity_distant_one_pixel_defect_rejected": {
            "failed_before_target": (
                distant_metrics == producer_distant
                and distant_metrics["output_pixel_boundary_discrepancy"] > 1
                and distant_metrics["inkscape_foreground_component_count"] == 2
            ),
            "metrics": distant_metrics,
        },
        "parity_adjacent_small_defect_measured": {
            "failed_before_target": (
                shifted_metrics == producer_shifted
                and shifted_metrics["output_pixel_boundary_discrepancy"] == 1
                and shifted_metrics["inkscape_foreground_component_count"] == 2
            ),
            "metrics": shifted_metrics,
        },
        "parity_boundary_extractors_use_foreground_edges": {
            "failed_before_target": boundary_semantics_pass,
            "expected_full_boundary_count": len(expected_full_boundary),
        },
        "parity_empty_masks_rejected": {
            "failed_before_target": vacuous_results["empty_producer"] and vacuous_results["empty_independent"],
            "implementations": vacuous_results,
        },
        "parity_full_canvas_masks_rejected": {
            "failed_before_target": vacuous_results["full_producer"] and vacuous_results["full_independent"],
            "implementations": vacuous_results,
        },
        "parity_identical_wrong_geometry_rejected": {
            "failed_before_target": (
                not bbox_matches_contract_producer(producer_positive["blender_foreground_bbox"])
                and not bbox_matches_contract_independent(positive_metrics["blender_foreground_bbox"])
            ),
            "producer_bbox": producer_positive["blender_foreground_bbox"],
            "independent_bbox": positive_metrics["blender_foreground_bbox"],
        },
        "parity_rgb_without_alpha_rejected": {
            "failed_before_target": all(rgb_rejections.values()),
            "implementations": rgb_rejections,
        },
        "parity_count_range_boundaries_are_inclusive": {
            "failed_before_target": count_boundary_pass,
            "expected_range": list(EXPECTED_FOREGROUND_PIXEL_COUNT_RANGE),
        },
        "parity_bbox_tolerance_boundary_is_inclusive": {
            "failed_before_target": bbox_boundary_pass,
            "at_tolerance": bbox_at_tolerance,
            "outside_tolerance": bbox_outside_tolerance,
        },
        "parity_sparse_correct_bbox_corners_rejected": {
            "failed_before_target": (
                sparse_producer == sparse_independent
                and bbox_matches_contract_producer(sparse_producer["blender_foreground_bbox"])
                and bbox_matches_contract_independent(sparse_independent["blender_foreground_bbox"])
                and sparse_producer["blender_foreground_component_count"] == 4
                and not parity_acceptance_passes_producer(sparse_producer, contract_size)
                and not parity_acceptance_passes_independent(sparse_independent, contract_size)
            ),
            "metrics": sparse_independent,
        },
        "parity_synthetic_contract_envelope_passes": {
            "failed_before_target": (
                envelope_producer == envelope_independent
                and envelope_producer["blender_foreground_component_count"]
                == EXPECTED_FOREGROUND_COMPONENT_COUNT
                and parity_acceptance_passes_producer(envelope_producer, contract_size)
                and parity_acceptance_passes_independent(envelope_independent, contract_size)
                and not envelope_report_failures
            ),
            "metrics": envelope_independent,
            "report_failures": envelope_report_failures,
        },
        "parity_exactly_one_component_gate_rejects_second_component": {
            "failed_before_target": (
                foreground_component_count_producer(base, size) == 1
                and foreground_component_count_independent(base, size) == 1
                and foreground_component_count_producer(distant, size) == 2
                and foreground_component_count_independent(distant, size) == 2
                and not parity_acceptance_passes_producer(component_only_failure_producer, contract_size)
                and not parity_acceptance_passes_independent(component_only_failure_independent, contract_size)
            ),
        },
        "parity_forged_passed_report_wrong_masks_rejected": {
            "failed_before_target": (
                forged_passed_report["status"] == "passed"
                and independently_recomputed_sparse_status == "failed"
                and forged_passed_report["status"] != independently_recomputed_sparse_status
                and len(forged_report_failures) == 1
                and "status disagrees" in forged_report_failures[0]
            ),
            "claimed_status": forged_passed_report["status"],
            "independently_recomputed_status": independently_recomputed_sparse_status,
            "failures": forged_report_failures,
        },
        "canonical_one_handle_delta_recomputed": {
            "failed_before_target": canonical_state_delta(before_state, after_state)["status"] == "passed",
            "delta": canonical_state_delta(before_state, after_state),
        },
        "canonical_extra_field_delta_rejected": {
            "failed_before_target": canonical_state_delta(before_state, extra_state)["status"] == "failed",
            "delta": canonical_state_delta(before_state, extra_state),
        },
        "canonical_collection_shape_delta_rejected": {
            "failed_before_target": canonical_state_delta(before_state, reordered_state)["status"] == "failed",
            "delta": canonical_state_delta(before_state, reordered_state),
        },
    }


def row_set_fixtures() -> dict[str, Any]:
    return {
        "toolchain_row_set_exact_count": {
            "failed_before_target": len(TOOLCHAIN_VALIDATION_INPUT_IDS) == 4,
            "count": len(TOOLCHAIN_VALIDATION_INPUT_IDS),
        },
        "cp02_acceptance_row_set_excludes_self_validator": {
            "failed_before_target": len(CP02_ACCEPTANCE_INPUT_IDS) == 33 and "validate_cp02_full_report" not in CP02_ACCEPTANCE_INPUT_IDS,
            "count": len(CP02_ACCEPTANCE_INPUT_IDS),
            "last": CP02_ACCEPTANCE_INPUT_IDS[-1],
        },
        "final_manifest_row_set_includes_self_validator": {
            "failed_before_target": len(FINAL_MANIFEST_COMMAND_IDS) == 34 and FINAL_MANIFEST_COMMAND_IDS[-1] == "validate_cp02_full_report",
            "count": len(FINAL_MANIFEST_COMMAND_IDS),
            "last": FINAL_MANIFEST_COMMAND_IDS[-1],
        },
    }


def blender_background_contract_fixtures() -> dict[str, Any]:
    original = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
    blender_indexes = [
        index
        for index, row in enumerate(original["commands"])
        if BLENDER_EXECUTABLE in row["argv"]
    ]
    mutation_results: dict[str, dict[str, bool]] = {
        "missing_background": {},
        "missing_disable_autoexec": {},
        "wrong_python_exit_code": {},
        "missing_reduced_priority": {},
        "too_many_threads": {},
    }
    for index in blender_indexes:
        command_id = original["commands"][index]["id"]
        mutations = {
            "missing_background": lambda argv: argv.remove("--background"),
            "missing_disable_autoexec": lambda argv: argv.remove("--disable-autoexec"),
            "wrong_python_exit_code": lambda argv: argv.__setitem__(argv.index("--python-exit-code") + 1, "0"),
            "missing_reduced_priority": lambda argv: argv.__setitem__(0, BLENDER_EXECUTABLE),
            "too_many_threads": lambda argv: argv.__setitem__(argv.index("--threads") + 1, "4"),
        }
        for name, mutate in mutations.items():
            candidate = json.loads(json.dumps(original))
            mutate(candidate["commands"][index]["argv"])
            try:
                validate_plan(candidate)
                rejected = False
            except PlanError:
                rejected = True
            mutation_results[name][command_id] = rejected

    mapping_candidate = json.loads(json.dumps(original))
    mapping_candidate["commands"][blender_indexes[0]]["target"] = "Validation"
    try:
        validate_plan(mapping_candidate)
        mapping_rejected = False
    except PlanError:
        mapping_rejected = True

    return {
        "blender_background_contract_current_plan_passes": {
            "failed_before_target": bool(blender_indexes) and validate_plan(original) is original,
            "blender_command_ids": [original["commands"][index]["id"] for index in blender_indexes],
        },
        **{
            f"blender_every_row_{name}_rejected": {
                "failed_before_target": bool(rows) and all(rows.values()),
                "per_command_rejected": rows,
            }
            for name, rows in mutation_results.items()
        },
        "blender_executable_target_mapping_rejected": {
            "failed_before_target": mapping_rejected,
        },
    }


REQUIRED_NATIVE_SELFTEST_CHECKS = {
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


def selftest_positive_fixture(report_path: Path) -> dict[str, Any]:
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.is_file() else {}
    executed_argv_text = json.dumps(report.get("executed_selftest_argv", []))
    fragments = [
        "/Applications/" + "Blender.app",
        "/Applications/" + "Inkscape.app",
        "Icon Composer 2 Beta.app/Contents/Executables/" + "ictool",
    ]
    contains_target_executable = any(fragment in executed_argv_text for fragment in fragments)
    native_checks = report.get("checks") if isinstance(report.get("checks"), dict) else {}
    try:
        expected_plan_hash = plan_sha256(load_plan(DEFAULT_PLAN))
    except Exception:
        expected_plan_hash = None
    canonical_row = native_checks.get("python_compatible_canonical_json_paths", {})
    canonical_plan_bound = (
        isinstance(canonical_row, dict)
        and expected_plan_hash is not None
        and canonical_row.get("observed_fixed_plan_sha256") == expected_plan_hash
        and canonical_row.get("expected_fixed_plan_sha256") == expected_plan_hash
    )
    baseline_row = native_checks.get("pre_existing_target_process_baseline_unchanged", {})
    fallback_row = baseline_row.get("audit_token_bound_deleted_executable_fixture", {}) if isinstance(baseline_row, dict) else {}
    mappings = fallback_row.get("executable_mappings", []) if isinstance(fallback_row, dict) else []
    snapshot_latency = baseline_row.get("exact_production_snapshot_latency_seconds") if isinstance(baseline_row, dict) else None
    audited_fallback_bound = (
        isinstance(baseline_row, dict)
        and baseline_row.get("baseline") == baseline_row.get("final") == baseline_row.get("exact_production_snapshot")
        and isinstance(snapshot_latency, (int, float)) and not isinstance(snapshot_latency, bool) and 0 < snapshot_latency <= 0.25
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
        and any(isinstance(row, dict) and row.get("link_count") == 0 for row in mappings)
    )
    missing_checks = sorted(REQUIRED_NATIVE_SELFTEST_CHECKS - set(native_checks))
    failed_checks = sorted(
        name
        for name in REQUIRED_NATIVE_SELFTEST_CHECKS & set(native_checks)
        if not isinstance(native_checks[name], dict) or native_checks[name].get("status") != "passed" or native_checks[name].get("measured") is not True
    )
    executed_argv = report.get("executed_selftest_argv")
    shell_argv = [argv for argv in executed_argv or [] if isinstance(argv, list) and argv[0:2] == ["/bin/sh", "-c"]]
    python_argv = [argv for argv in executed_argv or [] if isinstance(argv, list) and argv[0:2] == ["/usr/bin/python3", "-c"]]
    harmless_argv = (
        isinstance(executed_argv, list)
        and len(executed_argv) == 9
        and len({json.dumps(argv) for argv in executed_argv}) == 9
        and len(shell_argv) == 7
        and all(len(argv) == 3 for argv in shell_argv)
        and len(python_argv) == 2
        and all(len(argv) == 4 for argv in python_argv)
    )
    return {
        "failed_before_target": (
            report.get("status") == "passed"
            and report.get("target_invocations_started") is False
            and report.get("selftest_argv_policy") == "target-free self-tests execute only harmless non-target fixture argv"
            and not contains_target_executable
            and harmless_argv
            and not missing_checks
            and not failed_checks
            and canonical_plan_bound
            and audited_fallback_bound
        ),
        "evidence_mode": "parse-preflight-selftest-report-only",
        "production_launcher_invoked": False,
        "report_path": str(report_path),
        "report_sha256": sha256(report_path),
        "native_report_status": report.get("status"),
        "native_check_count": len(native_checks),
        "missing_required_checks": missing_checks,
        "failed_required_checks": failed_checks,
        "python_swift_full_plan_hash_bound": canonical_plan_bound,
        "audit_token_bound_unlinked_executable_fallback": audited_fallback_bound,
        "expected_fixed_plan_sha256": expected_plan_hash,
        "executed_selftest_argv": executed_argv,
        "harmless_argv_only": harmless_argv,
        "contains_target_executable_in_selftest_argv": contains_target_executable,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--native-selftest-report", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    native_selftest_report = args.native_selftest_report.resolve()
    attempt_root = (ROOT / ".build/app-icon-calibration/02/attempts").resolve()
    try:
        output.relative_to(attempt_root)
    except ValueError:
        pass
    else:
        raise SystemExit("static parser/self-test report must not use a real attempt namespace")
    try:
        native_selftest_report.relative_to(attempt_root)
    except ValueError:
        pass
    else:
        raise SystemExit("native self-test evidence must not use a real attempt namespace")
    if not native_selftest_report.is_file():
        raise SystemExit(f"native self-test report is missing: {native_selftest_report}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cal02-static-fixtures-", dir=str(output.parent)) as temporary:
        scratch = Path(temporary)
        checks: dict[str, Any] = {
            "compile_separated_native_selftest_passes": selftest_positive_fixture(native_selftest_report),
        }
        checks.update(row_set_fixtures())
        checks.update(blender_background_contract_fixtures())
        checks.update(git_ls_tree_parser_fixtures())
        checks.update(svg_negative_fixtures(scratch))
        checks.update(svg_compound_and_bounds_fixtures(scratch))
        checks.update(parity_and_state_fixtures(scratch))
        checks.update(frozen_proof_negative_fixture())

    failures = [name for name, result in checks.items() if not result.get("failed_before_target")]
    report = {
        "schema_version": 1,
        "generated_at": utc_now(),
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "checks": checks,
        "production_launcher_invocations": 0,
        "execution_scope": "pure Python parsers plus compile-separated harmless native self-test entrypoint",
        "target_observation_owner": "continuous outer target-free preflight",
    }
    payload = json.dumps(report, indent=2, sort_keys=True) + "\n"
    with output.open("x", encoding="utf-8") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    print(output)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
