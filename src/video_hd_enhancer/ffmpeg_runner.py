from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


class FFmpegNotFoundError(RuntimeError):
    pass


@dataclass
class VideoMeta:
    width: int
    height: int
    codec: str
    fps: float = 30.0


def ensure_ffmpeg() -> None:
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise FFmpegNotFoundError("ffmpeg/ffprobe 未安装或不可用，请先安装 FFmpeg")


def probe_video(path: Path) -> VideoMeta:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=codec_name,width,height,r_frame_rate",
        "-of",
        "json",
        str(path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    payload = json.loads(result.stdout)
    stream = payload["streams"][0]
    fps_raw = stream.get("r_frame_rate", "30/1")
    if "/" in fps_raw:
        n, d = fps_raw.split("/", 1)
        fps = float(n) / float(d) if float(d) != 0 else 30.0
    else:
        fps = float(fps_raw or 30.0)
    return VideoMeta(
        width=int(stream["width"]),
        height=int(stream["height"]),
        codec=stream["codec_name"],
        fps=fps,
    )


def run_ffmpeg(command: list[str], progress_file: Path | None = None) -> None:
    cmd = command.copy()
    if progress_file is not None:
        progress_file.parent.mkdir(parents=True, exist_ok=True)
        # Preserve the original ffmpeg arguments; only inject progress flags
        # after the executable and initial global flags.
        cmd = cmd[:2] + ["-progress", str(progress_file), "-nostats"] + cmd[2:]
    subprocess.run(cmd, check=True)
