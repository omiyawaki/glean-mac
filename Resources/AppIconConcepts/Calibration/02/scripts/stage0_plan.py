#!/usr/bin/env python3
"""Load and validate the one tracked CAL02 Stage-0 DAG contract.

The JSON file is intentionally language-neutral. Python validators consume the
same normalized rows that the native Swift launcher must decode before any
future target execution.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[5]
DEFAULT_PLAN = ROOT / "Resources/AppIconConcepts/Calibration/02/stage0-fixed-dag.json"
PLACEHOLDER_RE = re.compile(r"\$\{([A-Z][A-Z0-9_]*)\}")
ALLOWED_PLACEHOLDERS = {"ATTEMPT_DIR", "BUNDLE_DIR", "BUILD_ROOT", "REPO_ROOT"}
TARGETS = {"Blender", "Icon Composer", "Inkscape", "Validation"}
BLENDER_EXECUTABLE = "/Applications/Blender.app/Contents/MacOS/Blender"
BLENDER_BACKGROUND_ARGV_PREFIX = [
    "/usr/bin/nice",
    "-n",
    "10",
    BLENDER_EXECUTABLE,
    "--background",
    "--disable-autoexec",
    "--python-exit-code",
    "1",
    "--threads",
    "2",
]
COMMAND_KEYS = {
    "argv",
    "depends_on",
    "expected_outputs",
    "id",
    "index",
    "report_path",
    "target",
    "timeout_seconds",
}
PREFLIGHT_COMMAND_KEYS = {"argv", "expected_outputs", "id", "timeout_seconds"}
PLAN_ROOT_KEYS = {
    "attempt_id", "commands", "placeholders", "plan_id", "preflight",
    "protected_paths", "reviewed_inputs", "row_sets", "schema_version",
    "swift_sources", "target_identity",
}
PLACEHOLDER_VALUES = {
    "attempt_dir": "${ATTEMPT_DIR}",
    "bundle_dir": "${BUNDLE_DIR}",
    "build_root": "${BUILD_ROOT}",
    "repo_root": "${REPO_ROOT}",
}
PREFLIGHT_IDS = [
    "python_compile",
    "compile_production_launcher",
    "compile_selftest_launcher",
    "native_launcher_selftest",
    "static_source_audit",
    "static_negative_fixtures",
    "preflight_unit_tests",
    "git_diff_check",
    "swift_test",
]
PREFLIGHT_EXECUTABLES = {
    "python_compile": "/usr/bin/python3",
    "compile_production_launcher": "/usr/bin/swiftc",
    "compile_selftest_launcher": "/usr/bin/swiftc",
    "native_launcher_selftest": "${BUNDLE_DIR}/artifacts/cal02_stage0_launcher_selftest",
    "static_source_audit": "/usr/bin/python3",
    "static_negative_fixtures": "/usr/bin/python3",
    "preflight_unit_tests": "/usr/bin/python3",
    "git_diff_check": "/usr/bin/git",
    "swift_test": "/usr/bin/swift",
}
PREFLIGHT_COMMANDS_CANONICAL_SHA256 = "3a4575e3491f69a5b9fecb5739551edc27c638bfb125fe9f9de188b9f3b05fe3"
PYTHON_PREFLIGHT_SCRIPTS = {
    "static_source_audit": "${REPO_ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/audit_static_cp02.py",
    "static_negative_fixtures": "${REPO_ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/test_static_gate_negative.py",
    "preflight_unit_tests": "${REPO_ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/test_target_free_preflight.py",
}


class PlanError(ValueError):
    """The tracked fixed-DAG contract is malformed or ambiguous."""


def canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PlanError(message)


def _safe_relative_path(raw: str, label: str) -> None:
    path = Path(raw)
    _require(raw != "" and not path.is_absolute(), f"{label} must be a nonempty relative path")
    _require(".." not in path.parts and "." not in path.parts, f"{label} contains a traversal component: {raw!r}")


def _validate_placeholders(value: str, *, allowed: set[str], label: str) -> None:
    found = set(PLACEHOLDER_RE.findall(value))
    _require(found <= allowed, f"{label} uses undeclared placeholders: {sorted(found - allowed)}")
    residue = PLACEHOLDER_RE.sub("", value)
    _require("${" not in residue, f"{label} contains malformed placeholder syntax")


def validate_plan(plan: dict[str, Any]) -> dict[str, Any]:
    _require(isinstance(plan, dict), "plan root must be an object")
    _require(set(plan) == PLAN_ROOT_KEYS, "plan root field set mismatch")
    _require(plan.get("schema_version") == 1, "plan schema_version must be 1")
    _require(plan.get("plan_id") == "cal02-stage0-fixed-dag-v1", "unexpected plan_id")
    _require(plan.get("attempt_id") == "CAL02-A1", "plan attempt_id must be CAL02-A1")

    placeholders = plan.get("placeholders")
    _require(isinstance(placeholders, dict), "placeholders must be an object")
    _require(placeholders == PLACEHOLDER_VALUES, "placeholder key/value mapping mismatch")

    identity = plan.get("target_identity")
    _require(isinstance(identity, dict), "target_identity must be an object")
    _require(
        set(identity) == {
            "bundle_ids",
            "classification",
            "exact_executables",
            "identity_scope",
            "non_target_host_target_mapping_policy",
            "process_names",
            "unresolved_main_executable_policy",
        },
        "target_identity keys are not exact",
    )
    _require(identity["identity_scope"] == "target-owned-process-v1", "target_identity scope changed")
    _require(
        identity["classification"] == "stable-pid-start-main-executable-bundle-or-process-name",
        "target_identity classification changed",
    )
    _require(
        identity["unresolved_main_executable_policy"]
        == "audit-token-bound-complete-executable-vm-map-fail-closed",
        "target_identity unresolved-main policy changed",
    )
    _require(
        identity["non_target_host_target_mapping_policy"]
        == "not-target-owned-and-not-a-sentinel-target",
        "target_identity non-target-host mapping policy changed",
    )
    for key in ("bundle_ids", "exact_executables", "process_names"):
        values = identity.get(key)
        _require(isinstance(values, list) and values and all(isinstance(item, str) and item for item in values), f"target_identity.{key} must be a nonempty string list")
        _require(len(values) == len(set(values)), f"target_identity.{key} contains duplicates")
    _require(all(Path(item).is_absolute() for item in identity["exact_executables"]), "target executable identities must be absolute")

    commands = plan.get("commands")
    _require(isinstance(commands, list) and len(commands) == 34, "fixed DAG must contain exactly 34 rows")
    command_ids: list[str] = []
    for index, row in enumerate(commands):
        _require(isinstance(row, dict) and set(row) == COMMAND_KEYS, f"command {index} field set mismatch")
        _require(row["index"] == index, f"command index mismatch at row {index}")
        _require(isinstance(row["id"], str) and row["id"], f"command {index} id is invalid")
        _require(row["target"] in TARGETS, f"command {row['id']} has unsupported target")
        _require(isinstance(row["argv"], list) and row["argv"] and all(isinstance(item, str) and item for item in row["argv"]), f"command {row['id']} argv is invalid")
        _require(isinstance(row["depends_on"], list) and all(isinstance(item, str) and item for item in row["depends_on"]), f"command {row['id']} depends_on is invalid")
        expected_dependencies = [] if index == 0 else [commands[index - 1]["id"]]
        _require(row["depends_on"] == expected_dependencies, f"command {row['id']} dependency edge mismatch")
        _require(isinstance(row["expected_outputs"], list) and all(isinstance(item, str) and item for item in row["expected_outputs"]), f"command {row['id']} expected_outputs is invalid")
        _require(len(row["expected_outputs"]) == len(set(row["expected_outputs"])), f"command {row['id']} expected_outputs contains duplicates")
        _require(isinstance(row["timeout_seconds"], int) and 1 <= row["timeout_seconds"] <= 900, f"command {row['id']} timeout is invalid")
        _require(isinstance(row["report_path"], str) and row["report_path"].startswith("${ATTEMPT_DIR}/reports/"), f"command {row['id']} report path is invalid")
        for arg_index, arg in enumerate(row["argv"]):
            _validate_placeholders(arg, allowed={"ATTEMPT_DIR", "REPO_ROOT"}, label=f"command {row['id']} argv[{arg_index}]")
        _validate_placeholders(row["report_path"], allowed={"ATTEMPT_DIR"}, label=f"command {row['id']} report_path")
        for output_index, output in enumerate(row["expected_outputs"]):
            _validate_placeholders(output, allowed={"ATTEMPT_DIR"}, label=f"command {row['id']} expected_outputs[{output_index}]")
            _require(output.startswith("${ATTEMPT_DIR}/"), f"command {row['id']} expected output escapes attempt root")
        contains_blender = BLENDER_EXECUTABLE in row["argv"]
        _require(
            contains_blender == (row["target"] == "Blender"),
            f"command {row['id']} Blender executable/target mapping mismatch",
        )
        if contains_blender:
            _require(
                row["argv"][: len(BLENDER_BACKGROUND_ARGV_PREFIX)] == BLENDER_BACKGROUND_ARGV_PREFIX,
                f"command {row['id']} violates the Blender background-safe execution contract",
            )
        command_ids.append(row["id"])
    _require(len(command_ids) == len(set(command_ids)), "fixed DAG command ids are not unique")

    row_sets = plan.get("row_sets")
    _require(isinstance(row_sets, dict) and set(row_sets) == {"toolchain_validation", "cp02_acceptance", "final_manifest"}, "row_sets key set mismatch")
    for name, rows in row_sets.items():
        _require(isinstance(rows, list) and all(isinstance(item, str) for item in rows), f"row_sets.{name} is invalid")
        _require(len(rows) == len(set(rows)), f"row_sets.{name} contains duplicates")
    _require(row_sets["toolchain_validation"] == command_ids[:4], "toolchain row set must be the first four command ids")
    _require(row_sets["cp02_acceptance"] == command_ids[:-1], "CP02 acceptance row set must be the first 33 command ids")
    _require(row_sets["final_manifest"] == command_ids, "final manifest row set must equal the fixed DAG")
    _require(command_ids[-2:] == ["validate_toolchain_report", "validate_cp02_full_report"], "fixed DAG validators must be the final two rows")

    for key in ("reviewed_inputs", "swift_sources", "protected_paths"):
        values = plan.get(key)
        _require(isinstance(values, list) and values and all(isinstance(item, str) for item in values), f"{key} must be a nonempty string list")
        _require(len(values) == len(set(values)), f"{key} contains duplicates")
        for index, value in enumerate(values):
            _safe_relative_path(value, f"{key}[{index}]")
    _require("Resources/AppIconConcepts/Calibration/02/stage0-fixed-dag.json" in plan["reviewed_inputs"], "plan must review itself")
    _require("Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json" in plan["reviewed_inputs"], "plan must review the tracked static audit authority")
    _require("Resources/AppIconConcepts/Calibration/02/review/native-stage0-content-manifest.json" in plan["reviewed_inputs"], "plan must review the native content-manifest authority")
    _require("Resources/AppIconConcepts/Calibration/02/review/stage0-review-allowed-signers" in plan["reviewed_inputs"], "plan must review the external authorization signer policy")
    _require(set(plan["swift_sources"]) <= set(plan["reviewed_inputs"]), "Swift sources must be reviewed inputs")

    preflight = plan.get("preflight")
    _require(isinstance(preflight, dict), "preflight must be an object")
    _require(set(preflight) == {"commands", "max_sample_gap_seconds", "sample_interval_seconds"}, "preflight field set mismatch")
    _require(preflight["max_sample_gap_seconds"] == 0.25, "max sample gap must be exactly 0.25 seconds")
    _require(isinstance(preflight["sample_interval_seconds"], (int, float)) and 0 < preflight["sample_interval_seconds"] <= 0.1, "sample interval must be <= 0.1 seconds")
    preflight_ids: list[str] = []
    for index, row in enumerate(preflight["commands"]):
        _require(isinstance(row, dict) and set(row) == PREFLIGHT_COMMAND_KEYS, f"preflight command {index} field set mismatch")
        _require(isinstance(row["id"], str) and row["id"], f"preflight command {index} id is invalid")
        _require(isinstance(row["argv"], list) and row["argv"] and all(isinstance(item, str) and item for item in row["argv"]), f"preflight command {row['id']} argv is invalid")
        _require(isinstance(row["expected_outputs"], list) and all(isinstance(item, str) and item for item in row["expected_outputs"]), f"preflight command {row['id']} expected_outputs is invalid")
        _require(len(row["expected_outputs"]) == len(set(row["expected_outputs"])), f"preflight command {row['id']} expected_outputs contains duplicates")
        _require(isinstance(row["timeout_seconds"], int) and row["timeout_seconds"] > 0, f"preflight command {row['id']} timeout is invalid")
        for arg_index, arg in enumerate(row["argv"]):
            _validate_placeholders(arg, allowed={"BUNDLE_DIR", "BUILD_ROOT", "REPO_ROOT"}, label=f"preflight command {row['id']} argv[{arg_index}]")
        for output_index, output in enumerate(row["expected_outputs"]):
            _validate_placeholders(output, allowed={"BUNDLE_DIR"}, label=f"preflight command {row['id']} expected_outputs[{output_index}]")
            _require(output.startswith("${BUNDLE_DIR}/artifacts/"), f"preflight command {row['id']} expected output escapes bundle artifacts")
        preflight_ids.append(row["id"])
    _require(len(preflight_ids) == len(set(preflight_ids)), "preflight command ids are not unique")
    _require(preflight_ids == PREFLIGHT_IDS, "preflight command id/order inventory mismatch")
    _require(
        all(row["argv"][0] == PREFLIGHT_EXECUTABLES[row["id"]] for row in preflight["commands"]),
        "preflight command executable mapping mismatch",
    )
    _require(
        sha256_bytes(canonical_json_bytes(preflight["commands"])) == PREFLIGHT_COMMANDS_CANONICAL_SHA256,
        "preflight command rows differ from the reviewed canonical byte contract",
    )
    for row in preflight["commands"]:
        joined_argv = "\0".join(row["argv"])
        _require(
            not any(target in joined_argv for target in (
                "/Applications/Blender.app/Contents/MacOS/Blender",
                "/Applications/Inkscape.app/Contents/MacOS/inkscape",
                "Icon Composer 2 Beta.app/Contents/Executables/ictool",
                "Icon Composer.app/Contents/MacOS/Icon Composer",
            )),
            f"preflight command {row['id']} contains a protected target executable",
        )
        _require(
            all("\x00" not in arg and "\n" not in arg for arg in row["argv"]),
            f"preflight command {row['id']} contains control-character indirection",
        )
        _require(row["argv"][0] not in {"/bin/bash", "/bin/sh", "/usr/bin/env"}, f"preflight command {row['id']} uses shell/env indirection")
        _require("-c" not in row["argv"], f"preflight command {row['id']} uses interpreter command-string indirection")
    python_compile = preflight["commands"][0]
    _require(python_compile["argv"][1:3] == ["-m", "py_compile"], "python_compile must use only the reviewed py_compile module entrypoint")
    _require(
        all(arg.startswith("${REPO_ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/") for arg in python_compile["argv"][3:]),
        "python_compile contains a non-reviewed source path",
    )
    for command_id, script_path in PYTHON_PREFLIGHT_SCRIPTS.items():
        row = next(item for item in preflight["commands"] if item["id"] == command_id)
        _require(row["argv"][1] == script_path, f"preflight command {command_id} does not directly invoke its reviewed script")
    _require("${BUILD_ROOT}/bin/cal02_stage0_launcher" not in [row["argv"][0] for row in preflight["commands"]], "preflight must never execute the production launcher")
    _require(preflight_ids[:3] == ["python_compile", "compile_production_launcher", "compile_selftest_launcher"], "preflight compile prefix mismatch")
    _require(preflight_ids[-2:] == ["git_diff_check", "swift_test"], "preflight final check suffix mismatch")
    return plan


def load_plan(path: Path = DEFAULT_PLAN) -> dict[str, Any]:
    raw = path.read_bytes()
    plan = json.loads(raw)
    return validate_plan(plan)


def normalized_commands(plan: dict[str, Any]) -> list[dict[str, Any]]:
    validate_plan(plan)
    return plan["commands"]


def plan_sha256(plan: dict[str, Any]) -> str:
    validate_plan(plan)
    return sha256_bytes(canonical_json_bytes(plan))


def fixed_dag_sha256(plan: dict[str, Any]) -> str:
    validate_plan(plan)
    return sha256_bytes(canonical_json_bytes(plan["commands"]))


def preflight_commands_sha256(plan: dict[str, Any]) -> str:
    validate_plan(plan)
    return sha256_bytes(canonical_json_bytes(plan["preflight"]["commands"]))


def expand(value: str, replacements: dict[str, str]) -> str:
    _validate_placeholders(value, allowed=set(replacements), label="expanded value")
    expanded = value
    for name, replacement in replacements.items():
        expanded = expanded.replace("${" + name + "}", replacement)
    _require("${" not in expanded, f"unexpanded placeholder in {value!r}")
    return expanded


def expanded_preflight_commands(plan: dict[str, Any], *, repo_root: Path, bundle_dir: Path) -> list[dict[str, Any]]:
    validate_plan(plan)
    replacements = {
        "BUNDLE_DIR": str(bundle_dir),
        "BUILD_ROOT": str(repo_root / ".build/app-icon-calibration/02"),
        "REPO_ROOT": str(repo_root),
    }
    return [
        {
            "id": row["id"],
            "argv": [expand(arg, replacements) for arg in row["argv"]],
            "expected_outputs": [expand(output, replacements) for output in row["expected_outputs"]],
            "timeout_seconds": row["timeout_seconds"],
        }
        for row in plan["preflight"]["commands"]
    ]


if __name__ == "__main__":
    plan = load_plan()
    print(json.dumps({"plan_sha256": plan_sha256(plan), "fixed_dag_sha256": fixed_dag_sha256(plan)}, indent=2, sort_keys=True))
