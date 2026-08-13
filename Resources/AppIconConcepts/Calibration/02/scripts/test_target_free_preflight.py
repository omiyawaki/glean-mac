#!/usr/bin/env python3
"""Target-free unit tests for the canonical plan and sealed-bundle checker."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check_static_gate
import run_target_free_preflight as preflight
from stage0_plan import (
    BLENDER_BACKGROUND_ARGV_PREFIX,
    BLENDER_EXECUTABLE,
    DEFAULT_PLAN,
    PREFLIGHT_COMMANDS_CANONICAL_SHA256,
    PlanError,
    expanded_preflight_commands,
    fixed_dag_sha256,
    load_plan,
    preflight_commands_sha256,
    validate_plan,
)


class FixedPlanTests(unittest.TestCase):
    def test_exact_edges_outputs_and_row_sets(self) -> None:
        plan = load_plan()
        self.assertEqual(len(plan["commands"]), 34)
        self.assertEqual(plan["row_sets"]["cp02_acceptance"], [row["id"] for row in plan["commands"][:-1]])
        self.assertEqual(plan["row_sets"]["final_manifest"], [row["id"] for row in plan["commands"]])
        self.assertEqual(plan["commands"][0]["depends_on"], [])
        for index, row in enumerate(plan["commands"][1:], start=1):
            self.assertEqual(row["depends_on"], [plan["commands"][index - 1]["id"]])
        self.assertTrue(any(row["expected_outputs"] for row in plan["commands"]))
        self.assertTrue(any(row["expected_outputs"] for row in plan["preflight"]["commands"]))
        self.assertEqual(len(fixed_dag_sha256(plan)), 64)

    def test_dependency_tamper_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["commands"][1]["depends_on"] = []
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_every_blender_row_uses_background_safe_contract(self) -> None:
        plan = load_plan()
        blender_rows = [row for row in plan["commands"] if BLENDER_EXECUTABLE in row["argv"]]
        self.assertGreater(len(blender_rows), 1)
        self.assertTrue(all(row["target"] == "Blender" for row in blender_rows))
        self.assertTrue(
            all(
                row["argv"][: len(BLENDER_BACKGROUND_ARGV_PREFIX)] == BLENDER_BACKGROUND_ARGV_PREFIX
                for row in blender_rows
            )
        )

    def test_every_blender_row_background_contract_mutation_is_rejected(self) -> None:
        original = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        blender_indexes = [
            index
            for index, row in enumerate(original["commands"])
            if BLENDER_EXECUTABLE in row["argv"]
        ]
        self.assertGreater(len(blender_indexes), 1)
        for index in blender_indexes:
            mutations = {
                "missing_background": lambda argv: argv.remove("--background"),
                "missing_disable_autoexec": lambda argv: argv.remove("--disable-autoexec"),
                "wrong_python_exit_code": lambda argv: argv.__setitem__(argv.index("--python-exit-code") + 1, "0"),
                "missing_reduced_priority": lambda argv: argv.__setitem__(0, BLENDER_EXECUTABLE),
                "too_many_threads": lambda argv: argv.__setitem__(argv.index("--threads") + 1, "4"),
            }
            for name, mutate in mutations.items():
                with self.subTest(command=original["commands"][index]["id"], mutation=name):
                    plan = json.loads(json.dumps(original))
                    mutate(plan["commands"][index]["argv"])
                    with self.assertRaises(PlanError):
                        validate_plan(plan)

    def test_blender_executable_target_mapping_tamper_is_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["commands"][0]["target"] = "Validation"
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_output_escape_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["commands"][4]["expected_outputs"] = ["/tmp/escape"]
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_production_launcher_is_not_a_preflight_command(self) -> None:
        plan = load_plan()
        executables = [row["argv"][0] for row in plan["preflight"]["commands"]]
        self.assertNotIn("${BUILD_ROOT}/bin/cal02_stage0_launcher", executables)

    def test_runtime_static_authorities_are_exact_reviewed_inputs(self) -> None:
        original = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        authorities = (
            "Resources/AppIconConcepts/Calibration/02/control-path/STATIC_PRE_ATTEMPT_AUDIT.json",
            "Resources/AppIconConcepts/Calibration/02/review/native-stage0-content-manifest.json",
        )
        self.assertTrue(all(path in original["reviewed_inputs"] for path in authorities))
        for path in authorities:
            with self.subTest(path=path):
                plan = json.loads(json.dumps(original))
                plan["reviewed_inputs"].remove(path)
                with self.assertRaises(PlanError):
                    validate_plan(plan)

    def test_preflight_rows_match_reviewed_canonical_hash(self) -> None:
        self.assertEqual(preflight_commands_sha256(load_plan()), PREFLIGHT_COMMANDS_CANONICAL_SHA256)

    def test_every_preflight_row_field_mutation_is_rejected(self) -> None:
        original = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        mutations = {
            "id": lambda row: row.__setitem__("id", row["id"] + "_forged"),
            "argv": lambda row: row["argv"].append("--forged"),
            "expected_outputs": lambda row: row["expected_outputs"].append("${BUNDLE_DIR}/artifacts/forged"),
            "timeout_seconds": lambda row: row.__setitem__("timeout_seconds", row["timeout_seconds"] + 1),
        }
        for field, mutate in mutations.items():
            with self.subTest(field=field):
                plan = json.loads(json.dumps(original))
                mutate(plan["preflight"]["commands"][4])
                with self.assertRaises(PlanError):
                    validate_plan(plan)

    def test_python_command_string_indirection_is_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["preflight"]["commands"][4]["argv"] = ["/usr/bin/python3", "-c", "print('forged')"]
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_shell_indirection_is_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["preflight"]["commands"][4]["argv"] = ["/bin/sh", "-c", "/usr/bin/true"]
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_preflight_output_escape_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["preflight"]["commands"][1]["expected_outputs"] = ["/tmp/escape"]
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_extra_root_field_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["unreviewed"] = True
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_swapped_placeholder_mapping_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["placeholders"]["attempt_dir"], plan["placeholders"]["bundle_dir"] = (
            plan["placeholders"]["bundle_dir"],
            plan["placeholders"]["attempt_dir"],
        )
        with self.assertRaises(PlanError):
            validate_plan(plan)

    def test_inserted_target_preflight_command_rejected(self) -> None:
        plan = json.loads(DEFAULT_PLAN.read_text(encoding="utf-8"))
        plan["preflight"]["commands"].insert(
            1,
            {
                "id": "forbidden_blender_probe",
                "argv": ["/Applications/Blender.app/Contents/MacOS/Blender", "--version"],
                "expected_outputs": [],
                "timeout_seconds": 30,
            },
        )
        with self.assertRaises(PlanError):
            validate_plan(plan)


class NamespaceAndObserverTests(unittest.TestCase):
    def valid_observer(self) -> dict[str, object]:
        baseline: list[dict[str, object]] = []
        baseline_hash = preflight.snapshot_sha256(baseline)
        return {
            "sample_interval_seconds": 0.05,
            "max_sample_gap_seconds": 0.25,
            "baseline": baseline,
            "baseline_sha256": baseline_hash,
            "samples": [
                {
                    "index": 0,
                    "started_monotonic": 1.0,
                    "ended_monotonic": 1.01,
                    "sample_duration_seconds": 0.01,
                    "gap_since_previous_seconds": 0.0,
                    "observed_sha256": baseline_hash,
                    "matches_baseline": True,
                },
                {
                    "index": 1,
                    "started_monotonic": 1.05,
                    "ended_monotonic": 1.06,
                    "sample_duration_seconds": 0.01,
                    "gap_since_previous_seconds": 0.05,
                    "observed_sha256": baseline_hash,
                    "matches_baseline": True,
                },
            ],
            "sample_count": 2,
            "max_observed_gap_seconds": 0.05,
            "final_snapshot_after_observer_stop": baseline,
            "final_snapshot_after_observer_stop_sha256": baseline_hash,
            "failures": [],
        }

    def test_a1_namespace_snapshot_changes_when_attempt_appears(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            attempts = root / "attempts"
            locks = root / "locks"
            attempts.mkdir()
            locks.mkdir()
            with mock.patch.object(preflight, "ROOT", root), mock.patch.object(preflight, "ATTEMPT_ROOT", attempts), mock.patch.object(preflight, "LOCK_ROOT", locks):
                before = preflight.snapshot_a1_namespace()
                (attempts / "CAL02-A1-test").mkdir()
                after = preflight.snapshot_a1_namespace()
            self.assertNotEqual(before, after)

    def test_a1_namespace_ignores_preserved_pre_attempt_failure_receipts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            attempts = root / "attempts"
            locks = root / "locks"
            attempts.mkdir()
            locks.mkdir()
            (locks / "CAL02-A1.pre-attempt-failure.123.json").write_text("{}\n", encoding="utf-8")
            with mock.patch.object(preflight, "ROOT", root), mock.patch.object(preflight, "ATTEMPT_ROOT", attempts), mock.patch.object(preflight, "LOCK_ROOT", locks):
                snapshot = preflight.snapshot_a1_namespace()
            self.assertEqual(snapshot["entries"], [])

    def test_a1_namespace_records_consumption_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            attempts = root / "attempts"
            locks = root / "locks"
            attempts.mkdir()
            locks.mkdir()
            with mock.patch.object(preflight, "ROOT", root), mock.patch.object(preflight, "ATTEMPT_ROOT", attempts), mock.patch.object(preflight, "LOCK_ROOT", locks):
                before = preflight.snapshot_a1_namespace()
                (locks / "CAL02-A1.consumed.lock.json").write_text("{}\n", encoding="utf-8")
                after = preflight.snapshot_a1_namespace()
            self.assertEqual(before["entries"], [])
            self.assertEqual(len(after["entries"]), 1)

    def test_observer_detects_changed_target_baseline(self) -> None:
        plan = load_plan()
        baseline = [{"pid": 1, "executable": "/baseline"}]
        changed = [{"pid": 2, "executable": "/changed"}]
        observer = preflight.ContinuousObserver(plan, interval=0.01, max_gap=0.25)
        observer.baseline = baseline
        observer.baseline_sha256 = preflight.snapshot_sha256(baseline)
        with mock.patch.object(preflight, "target_snapshot", return_value=changed):
            observer._sample()
        self.assertTrue(any("baseline changed" in failure for failure in observer.failures))

    def test_observer_measures_start_to_start_sample_gap(self) -> None:
        plan = load_plan()
        observer = preflight.ContinuousObserver(plan, interval=0.01, max_gap=0.25)
        observer.baseline = []
        observer.baseline_sha256 = preflight.snapshot_sha256([])
        with mock.patch.object(preflight, "target_snapshot", return_value=[]), mock.patch.object(
            preflight.time, "monotonic", side_effect=[1.0, 1.01, 1.30, 1.31]
        ):
            observer._sample()
            observer._sample()
        self.assertTrue(any("sample gap exceeded" in failure for failure in observer.failures))

    def test_checker_accepts_recomputable_finite_observer_timing(self) -> None:
        failures: list[str] = []
        check_static_gate.validate_observer_evidence(self.valid_observer(), load_plan(), failures)
        self.assertEqual(failures, [])

    def test_checker_rejects_nonfinite_observer_timing(self) -> None:
        observer = self.valid_observer()
        observer["samples"][1]["sample_duration_seconds"] = float("nan")
        failures: list[str] = []
        check_static_gate.validate_observer_evidence(observer, load_plan(), failures)
        self.assertTrue(any("non-finite duration" in failure for failure in failures))

    def test_checker_rejects_reordered_and_forged_observer_timing(self) -> None:
        observer = self.valid_observer()
        observer["samples"][1]["started_monotonic"] = 1.0
        observer["samples"][1]["gap_since_previous_seconds"] = 0.0
        observer["max_observed_gap_seconds"] = 0.2
        failures: list[str] = []
        check_static_gate.validate_observer_evidence(observer, load_plan(), failures)
        self.assertTrue(any("strictly increasing" in failure for failure in failures))
        self.assertTrue(any("maximum observed gap" in failure for failure in failures))

    def test_checkpoint_state_hash_forgery_is_rejected(self) -> None:
        plan = load_plan()
        with tempfile.TemporaryDirectory() as temporary:
            bundle = Path(temporary)
            commands = expanded_preflight_commands(plan, repo_root=preflight.ROOT, bundle_dir=bundle)
            labels = [label for row in commands for label in (f"before:{row['id']}", f"after:{row['id']}")] + ["before_seal"]
            state = {"immutable": "state"}
            checkpoints = [
                {"label": label, "state": state, "state_sha256": preflight.sha256_bytes(preflight.canonical_json_bytes(state))}
                for label in labels
            ]
            checkpoints[3]["state_sha256"] = "0" * 64
            payload = {
                "immutable_checkpoints": checkpoints,
                "checkpoint_hashes": [
                    {"label": row["label"], "state_sha256": row["state_sha256"]}
                    for row in checkpoints
                ],
                "commands": [],
            }
            failures: list[str] = []
            with mock.patch.object(check_static_gate, "immutable_state_snapshot", return_value=state):
                check_static_gate.validate_immutable_checkpoints(payload, plan, DEFAULT_PLAN, commands, failures)
        self.assertTrue(any("checkpoint 3 hash mismatch" in failure for failure in failures))

    def test_checker_rejects_bundle_hash_tamper(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bundle = root / ("preflight-" + "a" * 32)
            bundle.mkdir()
            (bundle / "artifacts").mkdir()
            (bundle / "streams").mkdir()
            (bundle / "RUN_NONCE").write_text("a" * 32 + "\n", encoding="ascii")
            (bundle / "bundle.json").write_text("{}\n", encoding="utf-8")
            (bundle / "SEAL.json").write_text(json.dumps({"nonce": "a" * 32, "bundle_json_sha256": "0" * 64, "status": "passed"}), encoding="utf-8")
            with mock.patch.object(check_static_gate, "hash_input", return_value={}):
                failures = check_static_gate.verify_bundle(bundle, DEFAULT_PLAN)
        self.assertTrue(any("seal hash mismatch" in failure for failure in failures))

    def test_porcelain_rename_binds_both_paths(self) -> None:
        raw = b"R  old-name\0new-name\0"
        self.assertEqual(preflight.parse_porcelain_z(raw), ["new-name", "old-name"])


if __name__ == "__main__":
    unittest.main()
