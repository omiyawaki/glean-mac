#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
SRC="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/focus_supervisor.swift"
BIN="${ROOT}/.build/app-icon-calibration/02/bin/focus_supervisor"
LOG_DIR="${ROOT}/.build/app-icon-calibration/02/logs"
REVIEW_DIR="${ROOT}/Resources/AppIconConcepts/Calibration/02/review"
TRANSCRIPT="${LOG_DIR}/focus-supervisor-compile.txt"
HASH_FILE="${REVIEW_DIR}/focus-supervisor.sha256"

mkdir -p "$(dirname "${BIN}")" "${LOG_DIR}" "${REVIEW_DIR}"
{
  echo "compiled_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "source=${SRC}"
  echo "binary=${BIN}"
  /usr/bin/swiftc -version
  /usr/bin/xcrun swiftc -version 2>/dev/null || true
  echo "compile_command=/usr/bin/swiftc ${SRC} -o ${BIN}"
} > "${TRANSCRIPT}"

/usr/bin/swiftc "${SRC}" -o "${BIN}" >> "${TRANSCRIPT}" 2>&1
/usr/bin/shasum -a 256 "${BIN}" | awk '{print $1}' > "${HASH_FILE}"
echo "sha256=$(cat "${HASH_FILE}")" >> "${TRANSCRIPT}"
printf '%s\n' "${BIN}"
