# Video HD Enhancer CLI Skill

Use this skill when you need to run local video enhancement jobs from an AI agent.

## Purpose
- Enhance video quality (classic filters or AI backends).
- Keep resolution unchanged while improving quality.
- Run with bundled runtime (no system Python dependency).

## Runtime
- Project root: `video-hd-enhancer`
- Unified entrypoint: `./scripts/run_cli.sh`
- This repository does not include sample videos or model files by default.

## Commands
1. Classic enhancement (keep resolution):
```bash
cd <repo_root>/video-hd-enhancer
./scripts/run_cli.sh samples/input.mp4 --engine classic --keep-resolution -o outputs/input_classic.mp4
```

2. CoreML backend:
```bash
cd <repo_root>/video-hd-enhancer
./scripts/run_cli.sh samples/input.mp4 --engine ai --ai-backend coreml \
  --coreml-model tools/coreml/RealESRGAN.mlpackage --keep-resolution -o outputs/input_coreml.mp4
```

3. MLX backend:
```bash
cd <repo_root>/video-hd-enhancer
./scripts/run_cli.sh samples/input.mp4 --engine ai --ai-backend mlx \
  --coreml-model tools/coreml/RealESRGAN.mlpackage --keep-resolution -o outputs/input_mlx.mp4
```

4. RealESRGAN backend:
```bash
cd <repo_root>/video-hd-enhancer
./scripts/run_cli.sh samples/input.mp4 --engine ai --ai-backend realesrgan \
  --ai-model realesrgan-x4plus --ai-scale 2 --ai-device npu --keep-resolution -o outputs/input_realesrgan.mp4
```

## Setup
- Prepare your own test video:
```bash
cd <repo_root>/video-hd-enhancer
cp /path/to/your/video.mp4 samples/input.mp4
```

- Ensure AI models:
```bash
cd <repo_root>/video-hd-enhancer
./scripts/install_ai_models.sh
```

## Notes
- `run_cli.sh` auto-bootstraps bundled runtime in `.runtime/`.
- `ffmpeg`/`ffprobe` are provided by bundled runtime PATH.
- For GUI use: `./scripts/run_godot_gui.sh`.
