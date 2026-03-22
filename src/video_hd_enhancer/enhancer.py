from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .config import Preset


@dataclass(frozen=True)
class EnhanceOptions:
    input_file: Path
    output_file: Path
    scale: float
    preset: Preset
    keep_resolution: bool = False
    denoise: float | None = None
    sharpen: float | None = None
    contrast: float | None = None
    saturation: float | None = None
    crf: int | None = None


def _filter_graph(
    scale: float,
    denoise: float,
    sharpen: float,
    contrast: float,
    saturation: float,
    keep_resolution: bool,
) -> str:
    filters: list[str] = []
    if not keep_resolution:
        # Ensure dimensions are even for yuv420p.
        filters.append(f"scale='trunc(iw*{scale}/2)*2:trunc(ih*{scale}/2)*2':flags=lanczos")
    # Artifact-first pipeline:
    # 1) remove block edges/banding, 2) mild denoise, 3) adaptive detail restore.
    deblock_filter = "deblock=filter=weak:block=8:alpha=0.04:beta=0.03:gamma=0.03:delta=0.03"
    deband_filter = "deband=1thr=0.02:2thr=0.02:3thr=0.02:range=12:blur=1"
    denoise_filter = f"hqdn3d={denoise}:{denoise * 0.8:.2f}:{denoise * 0.5:.2f}:{denoise * 0.4:.2f}"
    detail_filter = f"cas=strength={sharpen:.2f}"
    filters.extend([deblock_filter, deband_filter, denoise_filter, detail_filter, "format=yuv420p"])
    return ",".join(filters)


def build_ffmpeg_command(opts: EnhanceOptions) -> list[str]:
    denoise = opts.denoise if opts.denoise is not None else opts.preset.denoise
    sharpen = opts.sharpen if opts.sharpen is not None else opts.preset.sharpen
    contrast = opts.contrast if opts.contrast is not None else opts.preset.contrast
    saturation = opts.saturation if opts.saturation is not None else opts.preset.saturation
    crf = opts.crf if opts.crf is not None else opts.preset.crf

    vf = _filter_graph(
        scale=opts.scale,
        denoise=denoise,
        sharpen=sharpen,
        contrast=contrast,
        saturation=saturation,
        keep_resolution=opts.keep_resolution,
    )

    return [
        "ffmpeg",
        "-y",
        "-i",
        str(opts.input_file),
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        opts.preset.x264_preset,
        "-crf",
        str(crf),
        "-c:a",
        "copy",
        str(opts.output_file),
    ]
