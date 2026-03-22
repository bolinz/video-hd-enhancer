#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

PY_BIN="$(./scripts/ensure_runtime.sh)"
ENV_BIN="$(cd "$(dirname "${PY_BIN}")" && pwd)"
export PATH="${ENV_BIN}:${PATH}"
export PYTHONNOUSERSITE=1
PYTHONPATH=src "${PY_BIN}" -m video_hd_enhancer.cli "$@"
