#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TOOLS_DIR="${ROOT_DIR}/.runtime/tools"
GODOT_DIR="${TOOLS_DIR}/godot"
STAMP_FILE="${GODOT_DIR}/godot.stamp"

mkdir -p "${GODOT_DIR}"

platform() {
  local os arch
  os="$(uname -s)"
  arch="$(uname -m)"
  if [[ "${os}" == "Darwin" && "${arch}" == "arm64" ]]; then
    echo "darwin-arm64"
    return
  fi
  if [[ "${os}" == "Darwin" && "${arch}" == "x86_64" ]]; then
    echo "darwin-x86_64"
    return
  fi
  echo "unsupported"
}

ensure_godot_macos() {
  local version zip_url tmp
  version="4.6-stable"
  zip_url="https://github.com/godotengine/godot/releases/download/${version}/Godot_v${version}_macos.universal.zip"

  if [[ -x "${GODOT_DIR}/Godot.app/Contents/MacOS/Godot" && -f "${STAMP_FILE}" ]]; then
    if [[ "$(cat "${STAMP_FILE}")" == "${version}" ]]; then
      return
    fi
  fi

  tmp="$(mktemp -d)"
  trap 'rm -rf "'"${tmp}"'"' RETURN
  curl -fL "${zip_url}" -o "${tmp}/godot.zip"
  rm -rf "${GODOT_DIR}/Godot.app"
  unzip -q "${tmp}/godot.zip" -d "${GODOT_DIR}"
  chmod +x "${GODOT_DIR}/Godot.app/Contents/MacOS/Godot"
  echo "${version}" > "${STAMP_FILE}"
}

plt="$(platform)"
case "${plt}" in
  darwin-arm64|darwin-x86_64)
    ensure_godot_macos
    echo "${GODOT_DIR}/Godot.app/Contents/MacOS/Godot"
    ;;
  *)
    echo "不支持的平台: $(uname -s)-$(uname -m)" >&2
    exit 1
    ;;
esac
