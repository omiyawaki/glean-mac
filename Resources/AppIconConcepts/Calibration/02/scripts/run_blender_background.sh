#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
LOG="${CAL02_SENTINEL_LOG:-${ROOT}/.build/app-icon-calibration/02/logs/focus-sentinel.jsonl}"
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
WRAPPER="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_blender_background.sh"
export CAL02_STAGE0_WRAPPER_PATH="${WRAPPER}"
export CAL02_STAGE0_WRAPPER_SHA256="$(/usr/bin/shasum -a 256 "${WRAPPER}" | awk '{print $1}')"

exec "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/run_focus_supervisor.sh" \
  --log "${LOG}" \
  --target "Blender:org.blenderfoundation.blender:Blender" \
  --timeout-seconds "${CAL02_COMMAND_TIMEOUT_SECONDS:-3600}" \
  -- \
  /usr/bin/nice -n 10 "${BLENDER}" \
  --background \
  --disable-autoexec \
  --python-exit-code 1 \
  --threads 2 \
  "$@"
