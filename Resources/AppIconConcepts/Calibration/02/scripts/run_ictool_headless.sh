#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
LOG="${CAL02_SENTINEL_LOG:-${ROOT}/.build/app-icon-calibration/02/logs/focus-sentinel.jsonl}"
ICTOOL="/Users/miyawaki/Applications/Icon Composer 2 Beta.app/Contents/Executables/ictool"
WRAPPER="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_ictool_headless.sh"
export CAL02_STAGE0_WRAPPER_PATH="${WRAPPER}"
export CAL02_STAGE0_WRAPPER_SHA256="$(/usr/bin/shasum -a 256 "${WRAPPER}" | awk '{print $1}')"

exec "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_focus_supervisor.sh" \
  --log "${LOG}" \
  --target "Icon Composer:com.apple.IconComposer:Icon Composer" \
  --timeout-seconds "${CAL02_COMMAND_TIMEOUT_SECONDS:-3600}" \
  -- \
  "${ICTOOL}" "$@"
