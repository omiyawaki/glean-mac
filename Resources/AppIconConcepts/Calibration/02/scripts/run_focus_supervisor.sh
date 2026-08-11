#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../../.." && pwd)"
SRC="${ROOT}/Resources/AppIconConcepts/Calibration/02/scripts/focus_supervisor.swift"
BIN="${ROOT}/.build/app-icon-calibration/02/bin/focus_supervisor"

mkdir -p "$(dirname "${BIN}")"
if [[ ! -x "${BIN}" || "${SRC}" -nt "${BIN}" ]]; then
  /usr/bin/swiftc "${SRC}" -o "${BIN}"
fi

exec "${BIN}" "$@"
