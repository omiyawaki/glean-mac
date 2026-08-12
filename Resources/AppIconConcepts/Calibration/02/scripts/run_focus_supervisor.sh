#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
SRC="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/focus_supervisor.swift"
BIN="${ROOT}/.build/app-icon-calibration/02/bin/focus_supervisor"
REVIEW_HASH="${ROOT}/Resources/AppIconConcepts/Calibration/02/review/focus-supervisor.sha256"

for name in $(env | awk -F= '/^CAL02_SUPERVISOR_FIXTURE|^CAL02_SUPERVISOR_SELFTEST|^CAL02_STAGE0_AUTH|^CAL02_STAGE0_COMMAND|^CAL02_STAGE0_SUPERVISED|^CAL02_STAGE0_WRAPPER/ {print $1}'); do
  echo "production supervisor wrapper rejects forgeable/test-only variable: ${name}" >&2
  exit 98
done

has_auth_fd=0
for arg in "$@"; do
  if [[ "${arg}" == "--auth-fd" ]]; then
    has_auth_fd=1
  fi
done
if [[ "${has_auth_fd}" != "1" ]]; then
  echo "production supervisor wrapper requires inherited --auth-fd capability" >&2
  exit 98
fi

if [[ ! -x "${BIN}" ]]; then
  echo "reviewed focus supervisor binary is missing: ${BIN}" >&2
  exit 98
fi
if [[ ! -f "${REVIEW_HASH}" ]]; then
  echo "reviewed focus supervisor hash is missing: ${REVIEW_HASH}" >&2
  exit 98
fi
expected="$(awk '{print $1}' "${REVIEW_HASH}")"
actual="$(/usr/bin/shasum -a 256 "${BIN}" | awk '{print $1}')"
if [[ -z "${expected}" || "${actual}" != "${expected}" ]]; then
  echo "reviewed focus supervisor binary hash mismatch: expected=${expected} actual=${actual}" >&2
  exit 98
fi

export CAL02_SUPERVISOR_SOURCE="${SRC}"
exec "${BIN}" "$@"
