#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
LOG="${CAL02_SENTINEL_LOG:-${ROOT}/.build/app-icon-calibration/02/logs/focus-sentinel.jsonl}"
INKSCAPE="/Applications/Inkscape.app/Contents/MacOS/inkscape"

/usr/bin/python3 "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/check_static_gate.py" \
  --target "Inkscape"

exec "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_focus_supervisor.sh" \
  --log "${LOG}" \
  --target "Inkscape:org.inkscape.Inkscape:Inkscape" \
  --timeout-seconds "${CAL02_COMMAND_TIMEOUT_SECONDS:-3600}" \
  -- \
  "${INKSCAPE}" "$@"
