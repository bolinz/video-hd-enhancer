#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

if [[ $# -lt 1 ]]; then
  echo "Usage:"
  echo "  ./scripts/skill_vhe.sh classic <input> <output>"
  echo "  ./scripts/skill_vhe.sh coreml <input> <output> [model_path]"
  echo "  ./scripts/skill_vhe.sh mlx <input> <output> [model_path]"
  echo "  ./scripts/skill_vhe.sh realesrgan <input> <output>"
  exit 1
fi

mode="$1"
shift

case "${mode}" in
  classic)
    in="${1:?input missing}"
    out="${2:?output missing}"
    shift 2
    ./scripts/run_cli.sh "${in}" --engine classic --keep-resolution -o "${out}" "$@"
    ;;
  coreml)
    in="${1:?input missing}"
    out="${2:?output missing}"
    model="tools/coreml/RealESRGAN.mlpackage"
    if [[ $# -ge 3 && "${3}" != -* ]]; then
      model="${3}"
      shift 3
    else
      shift 2
    fi
    ./scripts/run_cli.sh "${in}" --engine ai --ai-backend coreml --coreml-model "${model}" --keep-resolution -o "${out}" "$@"
    ;;
  mlx)
    in="${1:?input missing}"
    out="${2:?output missing}"
    model="tools/coreml/RealESRGAN.mlpackage"
    if [[ $# -ge 3 && "${3}" != -* ]]; then
      model="${3}"
      shift 3
    else
      shift 2
    fi
    ./scripts/run_cli.sh "${in}" --engine ai --ai-backend mlx --coreml-model "${model}" --keep-resolution -o "${out}" "$@"
    ;;
  realesrgan)
    in="${1:?input missing}"
    out="${2:?output missing}"
    shift 2
    ./scripts/run_cli.sh "${in}" --engine ai --ai-backend realesrgan --ai-model realesrgan-x4plus --ai-scale 2 --ai-device npu --keep-resolution -o "${out}" "$@"
    ;;
  *)
    echo "Unknown mode: ${mode}"
    exit 1
    ;;
esac
