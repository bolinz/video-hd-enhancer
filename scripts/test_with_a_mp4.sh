#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INPUT_FILE="${ROOT_DIR}/samples/input.mp4"
OUTPUT_FILE="${ROOT_DIR}/outputs/input_hd.mp4"

if [[ ! -f "${INPUT_FILE}" ]]; then
  echo "测试视频不存在: ${INPUT_FILE}"
  echo "请先放置你自己的视频文件到 samples/input.mp4"
  exit 1
fi

cd "${ROOT_DIR}"
./scripts/run_cli.sh "${INPUT_FILE}" -o "${OUTPUT_FILE}" --preset quality --scale 2
