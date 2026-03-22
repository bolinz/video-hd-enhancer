from __future__ import annotations

from pathlib import Path

from .ai_enhancer import enhance_with_coreml, enhance_with_mlx, enhance_with_realesrgan
from .config import PRESETS
from .enhancer import EnhanceOptions, build_ffmpeg_command
from .ffmpeg_runner import ensure_ffmpeg, probe_video, run_ffmpeg


def enhance_video(
    input_file: Path,
    output_file: Path,
    engine: str = "classic",
    preset_name: str = "balanced",
    scale: float = 2.0,
    keep_resolution: bool = False,
    ai_model: str = "realesrgan-x4plus",
    ai_backend: str = "realesrgan",
    ai_scale: int = 2,
    ai_device: str = "auto",
    detail_strength: str = "medium",
    coreml_model: Path | None = None,
    coreml_compute_units: str = "all",
    denoise: float | None = None,
    sharpen: float | None = None,
    crf: int | None = None,
    progress_file: Path | None = None,
    dry_run: bool = False,
) -> dict[str, str]:
    ensure_ffmpeg()

    in_path = input_file.expanduser().resolve()
    if not in_path.exists():
        raise FileNotFoundError(f"输入文件不存在: {in_path}")

    out_path = output_file.expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    in_meta = probe_video(in_path)
    preset = PRESETS[preset_name]
    if engine == "classic":
        opts = EnhanceOptions(
            input_file=in_path,
            output_file=out_path,
            scale=scale,
            preset=preset,
            keep_resolution=keep_resolution,
            denoise=denoise,
            sharpen=sharpen,
            crf=crf,
        )
        cmd = build_ffmpeg_command(opts)
    elif engine == "ai":
        if ai_backend == "realesrgan":
            cmd = [
                "realesrgan-ncnn-vulkan",
                f"backend={ai_backend}",
                f"model={ai_model}",
                f"scale={ai_scale}",
                "+",
                "ffmpeg mux",
            ]
        elif ai_backend == "coreml":
            cmd = [
                "coremltools",
                f"backend={ai_backend}",
                f"compute_units={coreml_compute_units}",
                f"model={str(coreml_model) if coreml_model else 'auto-discovery'}",
                "+",
                "ffmpeg mux",
            ]
        elif ai_backend == "mlx":
            cmd = [
                "mlx",
                "backend=mlx",
                f"model={str(coreml_model) if coreml_model else 'tools/mlx/realesrgan_x4plus.npz'}",
                "+",
                "coreml execution",
                "+",
                "ffmpeg mux",
            ]
        else:
            raise ValueError(f"不支持的 AI 后端: {ai_backend}")
    else:
        raise ValueError(f"不支持的引擎: {engine}")

    summary = {
        "input": str(in_path),
        "input_meta": f"{in_meta.width}x{in_meta.height}, codec={in_meta.codec}",
        "output": str(out_path),
        "command": " ".join(cmd),
    }
    if dry_run:
        return summary

    if engine == "classic":
        run_ffmpeg(cmd, progress_file=progress_file)
    else:
        resolved_crf = crf if crf is not None else preset.crf
        if ai_backend == "realesrgan":
            enhance_with_realesrgan(
                input_file=in_path,
                output_file=out_path,
                model_name=ai_model,
                ai_scale=ai_scale,
                ai_device=ai_device,
                keep_resolution=keep_resolution,
                detail_strength=detail_strength,
                crf=resolved_crf,
                x264_preset=preset.x264_preset,
                progress_file=progress_file,
            )
        elif ai_backend == "coreml":
            enhance_with_coreml(
                input_file=in_path,
                output_file=out_path,
                model_path=coreml_model,
                keep_resolution=keep_resolution,
                detail_strength=detail_strength,
                crf=resolved_crf,
                x264_preset=preset.x264_preset,
                progress_file=progress_file,
                compute_units=coreml_compute_units,
            )
        elif ai_backend == "mlx":
            enhance_with_mlx(
                input_file=in_path,
                output_file=out_path,
                keep_resolution=keep_resolution,
                detail_strength=detail_strength,
                crf=resolved_crf,
                x264_preset=preset.x264_preset,
                progress_file=progress_file,
                coreml_model_path=coreml_model,
                coreml_compute_units=coreml_compute_units,
            )
        else:
            raise ValueError(f"不支持的 AI 后端: {ai_backend}")
    out_meta = probe_video(out_path)
    summary["output_meta"] = f"{out_meta.width}x{out_meta.height}"
    return summary
