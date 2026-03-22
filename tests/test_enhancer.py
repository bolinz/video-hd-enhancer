from pathlib import Path

from video_hd_enhancer.config import PRESETS
from video_hd_enhancer.enhancer import EnhanceOptions, build_ffmpeg_command


def test_build_ffmpeg_command_contains_filters() -> None:
    opts = EnhanceOptions(
        input_file=Path("in.mp4"),
        output_file=Path("out.mp4"),
        scale=2.0,
        preset=PRESETS["balanced"],
    )
    cmd = build_ffmpeg_command(opts)
    text = " ".join(cmd)

    assert "ffmpeg" == cmd[0]
    assert "scale='trunc(iw*2.0/2)*2:trunc(ih*2.0/2)*2':flags=lanczos" in text
    assert "deblock=filter=weak:block=8:alpha=0.04:beta=0.03:gamma=0.03:delta=0.03" in text
    assert "deband=1thr=0.02:2thr=0.02:3thr=0.02:range=12:blur=1" in text
    assert "hqdn3d=1.2:0.96:0.60:0.48" in text
    assert "cas=strength=0.28" in text


def test_keep_resolution_skips_scale_filter() -> None:
    opts = EnhanceOptions(
        input_file=Path("in.mp4"),
        output_file=Path("out.mp4"),
        scale=2.0,
        preset=PRESETS["balanced"],
        keep_resolution=True,
    )
    cmd = build_ffmpeg_command(opts)
    text = " ".join(cmd)
    assert "scale='trunc(iw*2.0/2)*2:trunc(ih*2.0/2)*2':flags=lanczos" not in text
    assert "hqdn3d=1.2:0.96:0.60:0.48" in text
