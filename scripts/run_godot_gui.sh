#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

# Ensure bundled runtime exists before GUI starts worker tasks.
PY_BIN="$(./scripts/ensure_runtime.sh)"
ENV_BIN="$(cd "$(dirname "${PY_BIN}")" && pwd)"
export PATH="${ENV_BIN}:${PATH}"
export PYTHONNOUSERSITE=1
GODOT_BIN="$(./scripts/ensure_godot.sh)"

"${GODOT_BIN}" --path "${ROOT_DIR}/godot-ui"
