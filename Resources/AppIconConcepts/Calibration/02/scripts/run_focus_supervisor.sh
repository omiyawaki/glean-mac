#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
SRC="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/focus_supervisor.swift"
BIN="${ROOT}/.build/app-icon-calibration/02/bin/focus_supervisor"
REVIEW_HASH="${ROOT}/Resources/AppIconConcepts/Calibration/02/review/focus-supervisor.sha256"

for name in $(env | awk -F= '/^CAL02_SUPERVISOR_FIXTURE|^CAL02_SUPERVISOR_SELFTEST/ {print $1}'); do
  echo "production supervisor invocation rejects test-only variable: ${name}" >&2
  exit 98
done

target_context=""
args=("$@")
for ((i = 0; i < ${#args[@]}; i++)); do
  if [[ "${args[$i]}" == "--target" ]]; then
    if (( i + 1 >= ${#args[@]} )); then
      echo "missing --target value" >&2
      exit 64
    fi
    target_context="${args[$((i + 1))]%%:*}"
    break
  fi
done
if [[ -z "${target_context}" ]]; then
  echo "missing supervisor target context" >&2
  exit 64
fi

/usr/bin/python3 "${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/check_static_gate.py" \
  --target "${target_context}" \
  --consume-command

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
