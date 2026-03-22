#!/usr/bin/env bash
set -euo pipefail

echo "[1/2] Installing Python deps for CoreML backend..."
/usr/bin/python3 -m pip install --user --upgrade coremltools pillow

echo "[2/2] Done."
echo "CoreML backend requires a model file (.mlmodel or .mlpackage)."
echo "Place model at: tools/coreml/"
