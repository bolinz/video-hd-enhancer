#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_DIR="${ROOT_DIR}/.runtime"
MAMBA_ROOT="${RUNTIME_DIR}/mamba"
MAMBA_BIN="${RUNTIME_DIR}/bin/micromamba"
ENV_DIR="${RUNTIME_DIR}/env"
REQ_FILE="${ROOT_DIR}/requirements-runtime.txt"
STAMP_FILE="${RUNTIME_DIR}/runtime.stamp"

mkdir -p "${RUNTIME_DIR}/bin"

platform() {
  local os arch
  os="$(uname -s)"
  arch="$(uname -m)"
  if [[ "${os}" == "Darwin" && "${arch}" == "arm64" ]]; then
    echo "osx-arm64"
    return
  fi
  if [[ "${os}" == "Darwin" && "${arch}" == "x86_64" ]]; then
    echo "osx-64"
    return
  fi
  if [[ "${os}" == "Linux" && "${arch}" == "x86_64" ]]; then
    echo "linux-64"
    return
  fi
  if [[ "${os}" == "Linux" && "${arch}" == "aarch64" ]]; then
    echo "linux-aarch64"
    return
  fi
  echo "unsupported"
}

hash_file() {
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
    return
  fi
  sha256sum "$1" | awk '{print $1}'
}

ensure_micromamba() {
  if [[ -x "${MAMBA_BIN}" ]]; then
    return
  fi
  local plt
  plt="$(platform)"
  if [[ "${plt}" == "unsupported" ]]; then
    echo "不支持的平台: $(uname -s)-$(uname -m)"
    exit 1
  fi
  local tmp
  tmp="$(mktemp -d)"
  trap 'rm -rf "'"${tmp}"'"' RETURN
  curl -fsSL "https://micro.mamba.pm/api/micromamba/${plt}/latest" | tar -xj -C "${tmp}" bin/micromamba
  mv "${tmp}/bin/micromamba" "${MAMBA_BIN}"
  chmod +x "${MAMBA_BIN}"
}

ensure_env() {
  local req_hash stamp
  req_hash="$(hash_file "${REQ_FILE}")"
  stamp=""
  if [[ -f "${STAMP_FILE}" ]]; then
    stamp="$(cat "${STAMP_FILE}" || true)"
  fi
  if [[ -x "${ENV_DIR}/bin/python" && -x "${ENV_DIR}/bin/ffmpeg" && -x "${ENV_DIR}/bin/ffprobe" && "${stamp}" == "${req_hash}" ]]; then
    return
  fi

  export MAMBA_ROOT_PREFIX="${MAMBA_ROOT}"
  if [[ ! -d "${ENV_DIR}" ]]; then
    "${MAMBA_BIN}" create -y -p "${ENV_DIR}" python=3.11 pip
  fi

  # Ensure ffmpeg/ffprobe are bundled in runtime env (no system dependency).
  "${MAMBA_BIN}" install -y -p "${ENV_DIR}" -c conda-forge ffmpeg
  "${ENV_DIR}/bin/python" -m pip install --upgrade pip
  "${ENV_DIR}/bin/python" -m pip install -r "${REQ_FILE}"
  echo "${req_hash}" > "${STAMP_FILE}"
}

ensure_micromamba
ensure_env

echo "${ENV_DIR}/bin/python"
