# tools/

This directory is intentionally kept empty in source control.

Use setup scripts to download third-party binaries and models on your machine:

- Real-ESRGAN NCNN executable + models:
  - `./scripts/install_realesrgan_ncnn.sh`
- CoreML/MLX model assets:
  - `./scripts/install_ai_models.sh`
- Bundled Godot runtime (downloaded into `.runtime/tools/godot`):
  - `./scripts/ensure_godot.sh`

Do not commit downloaded third-party assets to this repository.
