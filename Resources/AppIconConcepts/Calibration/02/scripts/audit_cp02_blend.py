#!/usr/bin/env python3
"""Audit the supported CP02 native Blender curve contract."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from cp02_contract import canonical_state_from_report, diff_canonical_states, report_json, validate_scene


EXPECTED_STATE_BY_LABEL = {
    "before": ("before", "before"),
    "reopened-before-edit": ("before", "before"),
    "after-one-handle-edit": ("after", "before"),
    "reopened-after-edit": ("after", "before"),
    "after-unrelated-3d-edit": ("after", "after"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--state-label", required=True)
    parser.add_argument("--previous-state-report")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)

    expected_states = EXPECTED_STATE_BY_LABEL.get(args.state_label)
    if expected_states is None:
        raise SystemExit(f"unsupported CP02 audit state label: {args.state_label!r}")
    bpy.ops.wm.open_mainfile(filepath=args.input)
    _objects, report = validate_scene(
        expected_fixture_state=expected_states[0],
        expected_probe_state=expected_states[1],
    )
    report["input"] = args.input
    report["state_label"] = args.state_label
    report["canonical_state"] = canonical_state_from_report(report)
    if args.previous_state_report:
        previous = Path(args.previous_state_report)
        previous_report = json.loads(previous.read_text(encoding="utf-8"))
        report["previous_state_report"] = str(previous)
        report["one_handle_delta_from_previous"] = diff_canonical_states(previous_report.get("canonical_state", {}), report["canonical_state"])
        if report["one_handle_delta_from_previous"]["status"] != "passed":
            report["failures"].append("exact one-handle-only canonical delta failed")
    report["status"] = "passed" if not report["failures"] else "failed"
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report_json(report), encoding="utf-8")
    if report["failures"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
