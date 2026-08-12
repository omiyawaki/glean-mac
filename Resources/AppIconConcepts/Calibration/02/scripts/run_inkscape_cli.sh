#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
LOG="${CAL02_SENTINEL_LOG:-${ROOT}/.build/app-icon-calibration/02/logs/focus-sentinel.jsonl}"
INKSCAPE="/Applications/Inkscape.app/Contents/MacOS/inkscape"
WRAPPER="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_inkscape_cli.sh"
export CAL02_STAGE0_WRAPPER_PATH="${WRAPPER}"
export CAL02_STAGE0_WRAPPER_SHA256="$(/usr/bin/shasum -a 256 "${WRAPPER}" | awk '{print $1}')"

exec "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_focus_supervisor.sh" \
  --log "${LOG}" \
  --target "Inkscape:org.inkscape.Inkscape:Inkscape" \
  --timeout-seconds "${CAL02_COMMAND_TIMEOUT_SECONDS:-3600}" \
  -- \
  "${INKSCAPE}" "$@"
