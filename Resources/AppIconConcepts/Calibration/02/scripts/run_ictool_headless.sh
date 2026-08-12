#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
LOG="${CAL02_SENTINEL_LOG:-${ROOT}/.build/app-icon-calibration/02/logs/focus-sentinel.jsonl}"
ICTOOL="/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool"

/usr/bin/python3 "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/check_static_gate.py" \
  --target "Icon Composer"

exec "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_focus_supervisor.sh" \
  --log "${LOG}" \
  --target "Icon Composer:com.apple.IconComposer:Icon Composer" \
  --timeout-seconds "${CAL02_COMMAND_TIMEOUT_SECONDS:-3600}" \
  -- \
  "${ICTOOL}" "$@"
