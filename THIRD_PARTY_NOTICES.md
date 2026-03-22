# Third-Party Notices

This repository publishes source code under Apache-2.0.
Third-party software, models, and binaries used by this project are governed by their own licenses.

## Distribution policy
- This repository does **not** ship third-party model weights, third-party executables, or sample MP4 assets.
- Third-party components are obtained at runtime or via setup scripts.
- If you redistribute bundled binaries/models, you must comply with each upstream license and notice requirement.

## Components

### FFmpeg / ffprobe
- Upstream: https://ffmpeg.org/
- How used: runtime dependency, installed by `scripts/ensure_runtime.sh` (conda-forge package)
- License: FFmpeg is LGPL/GPL depending on build configuration and enabled codecs
- Notes: If you redistribute a bundled FFmpeg build, you must provide required corresponding notices/source offer per the actual build license terms.

### Godot Engine
- Upstream: https://godotengine.org/
- How used: GUI runtime, downloaded by `scripts/ensure_godot.sh`
- License: MIT License

### Real-ESRGAN NCNN executable and model files
- Upstream: https://github.com/xinntao/Real-ESRGAN
- How used: optional AI backend, downloaded by `scripts/install_realesrgan_ncnn.sh`
- License: see upstream repository and release artifacts
- Notes: This project does not claim ownership of Real-ESRGAN binaries or model files.

### CoreML RealESRGAN model package
- Upstream source used by script: https://github.com/joneavila/superres
- How used: optional AI backend, downloaded by `scripts/install_ai_models.sh`
- License: see upstream repository/model metadata

### MLX RealESRGAN weights (`realesrgan_x4plus.npz`)
- Upstream source used by script: https://huggingface.co/themindstudio/RealESRGAN-x4plus-mlx
- How used: optional AI backend, downloaded by `scripts/install_ai_models.sh`
- License: see model card / repository license

## Python dependencies
Runtime Python dependencies are declared in `requirements-runtime.txt` and are installed into `.runtime/`.
Each dependency retains its own license.

## Media copyright notice
Any input videos are provided by the user. You are responsible for ensuring you have rights to process and redistribute media files.

## Disclaimer
This file is an operational summary, not legal advice. For production redistribution, verify each dependency's current license and obligations before release.
