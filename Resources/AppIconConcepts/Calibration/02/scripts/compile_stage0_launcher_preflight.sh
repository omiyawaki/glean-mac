#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
SRC="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/stage0_launcher.swift"
NATIVE_DIR="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/native"
NATIVE_SOURCES=(
  "${NATIVE_DIR}/SecureEvidence.swift"
  "${NATIVE_DIR}/ProcessSafety.swift"
)
PRODUCTION_BIN="${ROOT}/.build/app-icon-calibration/02/bin/cal02_stage0_launcher"
TEST_BIN="${ROOT}/.build/app-icon-calibration/02/bin/cal02_stage0_launcher_selftest"
LOG_DIR="${ROOT}/.build/app-icon-calibration/02/logs"
REVIEW_DIR="${ROOT}/Resources/AppIconConcepts/Calibration/02/review"
TRANSCRIPT="${LOG_DIR}/stage0-launcher-compile.txt"
PRODUCTION_HASH_FILE="${REVIEW_DIR}/stage0-launcher.sha256"
TEST_HASH_FILE="${REVIEW_DIR}/stage0-launcher-selftest.sha256"

mkdir -p "$(dirname "${PRODUCTION_BIN}")" "${LOG_DIR}" "${REVIEW_DIR}"
{
  echo "compiled_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "source=${SRC}"
  echo "production_binary=${PRODUCTION_BIN}"
  echo "test_binary=${TEST_BIN}"
  /usr/bin/swiftc -version
  /usr/bin/xcrun swiftc -version 2>/dev/null || true
  printf 'native_source=%s\n' "${NATIVE_SOURCES[@]}"
  echo "compile_production_command=/usr/bin/swiftc ${NATIVE_SOURCES[*]} ${SRC} -lbsm -o ${PRODUCTION_BIN}"
  echo "compile_test_command=/usr/bin/swiftc -D CAL02_SELFTEST ${NATIVE_SOURCES[*]} ${SRC} -lbsm -o ${TEST_BIN}"
} > "${TRANSCRIPT}"

/usr/bin/swiftc "${NATIVE_SOURCES[@]}" "${SRC}" -lbsm -o "${PRODUCTION_BIN}" >> "${TRANSCRIPT}" 2>&1
/usr/bin/swiftc -D CAL02_SELFTEST "${NATIVE_SOURCES[@]}" "${SRC}" -lbsm -o "${TEST_BIN}" >> "${TRANSCRIPT}" 2>&1
/usr/bin/shasum -a 256 "${PRODUCTION_BIN}" | awk '{print $1}' > "${PRODUCTION_HASH_FILE}"
/usr/bin/shasum -a 256 "${TEST_BIN}" | awk '{print $1}' > "${TEST_HASH_FILE}"
echo "production_sha256=$(cat "${PRODUCTION_HASH_FILE}")" >> "${TRANSCRIPT}"
echo "test_sha256=$(cat "${TEST_HASH_FILE}")" >> "${TRANSCRIPT}"
printf '%s\n%s\n' "${PRODUCTION_BIN}" "${TEST_BIN}"
