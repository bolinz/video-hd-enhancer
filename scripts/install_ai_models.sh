#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
COREML_DIR="$ROOT_DIR/tools/coreml"
MLX_DIR="$ROOT_DIR/tools/mlx"
TMP_DIR="${TMPDIR:-/tmp}/vhe_model_dl"

mkdir -p "$COREML_DIR" "$MLX_DIR" "$TMP_DIR"

echo "Third-party model notice:"
echo "- CoreML model source: https://github.com/joneavila/superres"
echo "- MLX model source: https://huggingface.co/themindstudio/RealESRGAN-x4plus-mlx"
echo "- These model files are governed by their upstream licenses."
echo "- Verify license terms before redistribution."
echo ""

echo "[1/3] Downloading CoreML RealESRGAN model package..."
rm -rf "$TMP_DIR/superres_repo"
git clone --depth 1 https://github.com/joneavila/superres.git "$TMP_DIR/superres_repo"
rm -rf "$COREML_DIR/RealESRGAN.mlpackage"
cp -R "$TMP_DIR/superres_repo/Superres/Models/RealESRGAN.mlpackage" "$COREML_DIR/RealESRGAN.mlpackage"

echo "[2/3] Downloading MLX RealESRGAN weights..."
/usr/bin/python3 - <<'PY'
from huggingface_hub import hf_hub_download
from pathlib import Path

dest = Path("tools/mlx")
dest.mkdir(parents=True, exist_ok=True)
path = hf_hub_download(
    repo_id="themindstudio/RealESRGAN-x4plus-mlx",
    filename="realesrgan_x4plus.npz",
    local_dir=str(dest),
    local_dir_use_symlinks=False,
)
print("Downloaded:", path)
PY

echo "[3/3] Model install complete."
echo "CoreML model: $COREML_DIR/RealESRGAN.mlpackage"
echo "MLX model:    $MLX_DIR/realesrgan_x4plus.npz"
