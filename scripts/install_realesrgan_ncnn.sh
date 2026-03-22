#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INSTALL_DIR="${ROOT_DIR}/tools/realesrgan"
TMP_DIR="$(mktemp -d)"
ZIP_PATH="${TMP_DIR}/realesrgan-macos.zip"

# Real-ESRGAN ncnn macOS build (includes models)
URL="https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-macos.zip"

mkdir -p "${INSTALL_DIR}"

echo "Third-party notice:"
echo "- Real-ESRGAN source: https://github.com/xinntao/Real-ESRGAN"
echo "- Downloaded binaries/models are governed by upstream licenses."
echo "- Verify license terms before redistribution."
echo ""

echo "Downloading Real-ESRGAN NCNN..."
curl -L "${URL}" -o "${ZIP_PATH}"

echo "Extracting..."
unzip -o "${ZIP_PATH}" -d "${INSTALL_DIR}" >/dev/null

BIN_PATH="$(find "${INSTALL_DIR}" -type f -name 'realesrgan-ncnn-vulkan' | head -n 1)"
if [[ -z "${BIN_PATH}" ]]; then
  echo "Install failed: realesrgan-ncnn-vulkan not found after extraction"
  exit 1
fi
chmod +x "${BIN_PATH}"

echo "Installed: ${BIN_PATH}"
echo "You can run AI enhancement now with --engine ai"
