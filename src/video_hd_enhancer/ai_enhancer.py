from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from .ffmpeg_runner import probe_video


class AIEngineNotFoundError(RuntimeError):
    pass


def _find_realesrgan_bin() -> str:
    env_bin = os.getenv("REAL_ESRGAN_BIN", "").strip()
    if env_bin and shutil.which(env_bin):
        return env_bin

    direct = shutil.which("realesrgan-ncnn-vulkan")
    if direct:
        return direct

    local = Path.cwd() / "tools" / "realesrgan" / "realesrgan-ncnn-vulkan"
    if local.exists():
        return str(local.resolve())

    raise AIEngineNotFoundError(
        "未找到 realesrgan-ncnn-vulkan。请先安装，或设置 REAL_ESRGAN_BIN 指向可执行文件。"
    )


def _find_coreml_model(model_path: Path | None) -> Path:
    if model_path is not None:
        p = model_path.expanduser().resolve()
        if p.exists():
            if p.is_dir() and p.suffix not in (".mlpackage",):
                for pattern in ("*.mlpackage", "*.mlmodel"):
                    hits = sorted(p.glob(pattern))
                    if hits:
                        return hits[0].resolve()
                raise AIEngineNotFoundError(f"CoreML 模型目录中未找到 .mlpackage/.mlmodel: {p}")
            return p
        raise AIEngineNotFoundError(f"CoreML 模型不存在: {p}")

    env_model = os.getenv("COREML_MODEL_PATH", "").strip()
    if env_model:
        p = Path(env_model).expanduser().resolve()
        if p.exists():
            return p

    candidates = [
        Path.cwd() / "tools" / "coreml",
        Path.cwd() / "tools" / "models",
        Path.cwd() / "models",
    ]
    for root in candidates:
        if not root.exists():
            continue
        for pattern in ("*.mlpackage", "*.mlmodel"):
            hits = sorted(root.glob(pattern))
            if hits:
                return hits[0].resolve()

    raise AIEngineNotFoundError(
        "未找到 CoreML 模型。请通过 --coreml-model 指定，或放到 tools/coreml/*.mlpackage"
    )


def _write_progress(progress_file: Path | None, percent: float, stage: str) -> None:
    if progress_file is None:
        return
    progress_file.parent.mkdir(parents=True, exist_ok=True)
    clamped = max(0.0, min(100.0, percent))
    progress_file.write_text(f"percent={clamped:.2f}\nstage={stage}\n", encoding="utf-8")


def _run(cmd: list[str]) -> None:
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    except subprocess.CalledProcessError as exc:
        output = (exc.stdout or "").strip()
        detail = f"\n{output}" if output else ""
        raise RuntimeError(f"AI 处理失败: {' '.join(cmd)}{detail}") from exc


def _clear_dir(path: str) -> None:
    p = Path(path)
    if not p.exists():
        return
    for f in p.glob("*"):
        if f.is_file():
            f.unlink(missing_ok=True)


def _run_realesrgan_dir_with_progress(
    cmd: list[str],
    out_dir: Path,
    total_frames: int,
    progress_file: Path | None,
    start_percent: float,
    end_percent: float,
) -> None:
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output_lines: list[str] = []
    last_percent = start_percent
    while True:
        if proc.stdout is not None:
            line = proc.stdout.readline()
            if line:
                output_lines.append(line.rstrip("\n"))
        produced = len(list(out_dir.glob("*.png")))
        if total_frames > 0:
            ratio = min(1.0, float(produced) / float(total_frames))
            percent = start_percent + (end_percent - start_percent) * ratio
            if percent > last_percent:
                last_percent = percent
                _write_progress(progress_file, percent, "ai_inference")
        code = proc.poll()
        if code is not None:
            # Drain remainder
            if proc.stdout is not None:
                rest = proc.stdout.read()
                if rest:
                    output_lines.extend(rest.splitlines())
            if code != 0:
                detail = "\n".join(output_lines[-120:])
                raise RuntimeError(f"AI 处理失败: {' '.join(cmd)}\n{detail}".strip())
            break
        time.sleep(0.25)


def _should_retry_cpu(message: str) -> bool:
    msg = message.lower()
    return ("vkcreateinstance failed" in msg) or ("invalid gpu device" in msg) or ("sigsegv" in msg)


def _resolve_coreml_compute_units(ct: Any, compute_units: str) -> Any:
    key = compute_units.lower()
    if key == "cpu_only":
        return ct.ComputeUnit.CPU_ONLY
    if key == "cpu_and_gpu":
        return ct.ComputeUnit.CPU_AND_GPU
    return ct.ComputeUnit.ALL


def _as_hwc_rgb(array: Any) -> Any:
    if getattr(array, "ndim", 0) == 4 and array.shape[0] == 1:
        array = array[0]
    if getattr(array, "ndim", 0) != 3:
        raise RuntimeError(f"CoreML 输出维度不支持: {getattr(array, 'shape', None)}")
    # CHW -> HWC
    if array.shape[0] in (1, 3) and array.shape[2] not in (1, 3):
        array = array.transpose(1, 2, 0)
    if array.shape[2] == 1:
        array = array.repeat(3, axis=2)
    if array.shape[2] != 3:
        raise RuntimeError(f"CoreML 输出通道不支持: {array.shape}")
    return array


def _to_uint8_rgb(np_mod: Any, array: Any) -> Any:
    arr = array.astype(np_mod.float32)
    lo = float(arr.min())
    hi = float(arr.max())
    if hi <= 1.0 and lo >= 0.0:
        arr = arr * 255.0
    arr = np_mod.clip(arr, 0.0, 255.0).astype(np_mod.uint8)
    return arr


def _detail_fusion_filter(width: int, height: int, detail_strength: str = "medium") -> str:
    # Blend AI-derived edge details back onto denoised original frames.
    level = detail_strength.lower().strip()
    if level == "light":
        mask_low, mask_high, blur, unsharp = "0.05", "0.14", "3:1", "0.20"
    elif level == "strong":
        mask_low, mask_high, blur, unsharp = "0.025", "0.09", "1:1", "0.48"
    else:
        mask_low, mask_high, blur, unsharp = "0.03", "0.11", "2:1", "0.30"

    return (
        f"[0:v]scale={width}:{height}:flags=lanczos,format=yuv420p[ai];"
        "[1:v]format=yuv420p,hqdn3d=1.0:0.8:0.5:0.4[orig];"
        "[ai]split=2[ai_base][ai_edge_src];"
        f"[ai_edge_src]edgedetect=low={mask_low}:high={mask_high},boxblur={blur}[ai_mask];"
        "[orig][ai_base][ai_mask]maskedmerge,"
        f"unsharp=5:5:{unsharp}:5:5:0.0,format=yuv420p[vout]"
    )


def _coreml_predict_frame(
    model: Any,
    np_mod: Any,
    cv2_mod: Any,
    rgb_u8: Any,
    input_name: str,
    input_is_image: bool,
    input_wh: tuple[int, int] | None,
) -> Any:
    h, w = int(rgb_u8.shape[0]), int(rgb_u8.shape[1])
    if input_is_image:
        from PIL import Image

        pil = Image.fromarray(rgb_u8)
        if input_wh is not None:
            iw, ih = input_wh
            if iw > 0 and ih > 0 and (iw != w or ih != h):
                pil = pil.resize((iw, ih), resample=Image.Resampling.BICUBIC)
        output = model.predict({input_name: pil})
    else:
        chw = np_mod.transpose(rgb_u8, (2, 0, 1)).astype(np_mod.float32) / 255.0
        nchw = np_mod.expand_dims(chw, axis=0)
        output = model.predict({input_name: nchw})

    out_val = next(iter(output.values()))
    if hasattr(out_val, "mode") and hasattr(out_val, "size"):
        out_rgb = np_mod.array(out_val.convert("RGB"), dtype=np_mod.uint8)
    else:
        out_rgb = _to_uint8_rgb(np_mod, _as_hwc_rgb(out_val))

    # Keep stable dimensions by aligning back to input size when model output is irregular.
    if out_rgb.shape[0] < h or out_rgb.shape[1] < w:
        out_rgb = cv2_mod.resize(out_rgb, (w, h), interpolation=cv2_mod.INTER_CUBIC)
    return out_rgb


def enhance_with_realesrgan(
    input_file: Path,
    output_file: Path,
    model_name: str = "realesrgan-x4plus",
    ai_scale: int = 2,
    ai_device: str = "auto",
    keep_resolution: bool = True,
    detail_strength: str = "medium",
    crf: int = 18,
    x264_preset: str = "medium",
    progress_file: Path | None = None,
) -> None:
    bin_path = _find_realesrgan_bin()
    meta = probe_video(input_file)
    model_dir = Path(bin_path).resolve().parent / "models"

    with tempfile.TemporaryDirectory(prefix="vhe_ai_") as td:
        tmp = Path(td)
        in_frames = tmp / "frames_in"
        out_frames = tmp / "frames_out"
        upscaled_video = tmp / "upscaled_video.mp4"
        in_frames.mkdir(parents=True, exist_ok=True)
        out_frames.mkdir(parents=True, exist_ok=True)

        _write_progress(progress_file, 2.0, "extract_frames")

        # 1) Extract frames (keep fps/frame count for deterministic rebuild)
        _run(["ffmpeg", "-y", "-i", str(input_file), str(in_frames / "%08d.png")])
        frames = sorted(in_frames.glob("*.png"))
        if not frames:
            raise RuntimeError("AI 处理失败: 未抽取到任何帧")

        _write_progress(progress_file, 10.0, "ai_inference")

        # 2) AI upscale with directory batch mode for better GPU utilization.
        # Note: Real-ESRGAN NCNN backend does not support Apple NPU (ANE). "npu" falls back to gpu.
        gpu_id = "0"
        if ai_device == "cpu":
            gpu_id = "-1"
        elif ai_device == "npu":
            gpu_id = "0"
            _write_progress(progress_file, 10.0, "npu_unavailable_fallback_gpu")

        ai_cmd = [
            bin_path,
            "-i",
            str(in_frames),
            "-o",
            str(out_frames),
            "-n",
            model_name,
            "-s",
            str(ai_scale),
            "-f",
            "png",
            "-m",
            str(model_dir),
            "-g",
            gpu_id,
            "-t",
            "256",
            "-j",
            "2:4:2",
        ]
        try:
            _run_realesrgan_dir_with_progress(
                cmd=ai_cmd,
                out_dir=out_frames,
                total_frames=len(frames),
                progress_file=progress_file,
                start_percent=10.0,
                end_percent=82.0,
            )
        except RuntimeError as exc:
            # Fallback to CPU on unsupported/unstable GPU runtime.
            if ai_device == "cpu" or not _should_retry_cpu(str(exc)):
                raise
            _write_progress(progress_file, 12.0, "gpu_failed_fallback_cpu")
            _clear_dir(str(out_frames))
            cpu_cmd = ai_cmd.copy()
            gpu_idx = cpu_cmd.index("-g")
            cpu_cmd[gpu_idx + 1] = "-1"
            j_idx = cpu_cmd.index("-j")
            cpu_cmd[j_idx + 1] = "1:2:1"
            _run_realesrgan_dir_with_progress(
                cmd=cpu_cmd,
                out_dir=out_frames,
                total_frames=len(frames),
                progress_file=progress_file,
                start_percent=12.0,
                end_percent=82.0,
            )

        # 3) Reassemble video with original audio (if any)
        _write_progress(progress_file, 82.0, "mux_video")
        fps_value = f"{meta.fps:.6f}".rstrip("0").rstrip(".")
        _run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                fps_value if fps_value else "30",
                "-i",
                str(out_frames / "%08d.png"),
                "-i",
                str(input_file),
                "-map",
                "0:v:0",
                "-map",
                "1:a?",
                "-c:v",
                "libx264",
                "-preset",
                x264_preset,
                "-crf",
                str(crf),
                "-c:a",
                "copy",
                "-shortest",
                str(upscaled_video),
            ]
        )

        # 4) Keep original resolution by fusing AI edge details onto source texture.
        if keep_resolution:
            _write_progress(progress_file, 92.0, "detail_repaint")
            filter_complex = _detail_fusion_filter(meta.width, meta.height, detail_strength)
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(upscaled_video),
                "-i",
                str(input_file),
                "-filter_complex",
                filter_complex,
                "-map",
                "[vout]",
                "-map",
                "1:a?",
                "-shortest",
                "-c:v",
                "libx264",
                "-preset",
                x264_preset,
                "-crf",
                str(crf),
                "-c:a",
                "copy",
                str(output_file),
            ]
            _run(cmd)
            _write_progress(progress_file, 100.0, "done")
            return

        shutil.move(str(upscaled_video), str(output_file))
        _write_progress(progress_file, 100.0, "done")


def enhance_with_coreml(
    input_file: Path,
    output_file: Path,
    model_path: Path | None = None,
    keep_resolution: bool = True,
    detail_strength: str = "medium",
    crf: int = 18,
    x264_preset: str = "medium",
    progress_file: Path | None = None,
    compute_units: str = "all",
) -> None:
    import warnings

    warnings.filterwarnings("ignore", message="Torch version .* has not been tested with coremltools.*")
    warnings.filterwarnings("ignore", message="urllib3 v2 only supports OpenSSL 1.1.1+.*")
    try:
        import coremltools as ct
        import cv2
        import numpy as np
    except Exception as exc:  # pragma: no cover
        raise AIEngineNotFoundError(
            "CoreML 运行依赖缺失。请安装: /usr/bin/python3 -m pip install --user coremltools pillow"
        ) from exc

    meta = probe_video(input_file)
    resolved_model = _find_coreml_model(model_path)
    coreml_tmp = Path.cwd() / "outputs" / ".coreml_tmp"
    coreml_tmp.mkdir(parents=True, exist_ok=True)
    os.environ["TMPDIR"] = str(coreml_tmp)
    unit = _resolve_coreml_compute_units(ct, compute_units)
    model = ct.models.MLModel(str(resolved_model), compute_units=unit)

    spec = model.get_spec()
    if not spec.description.input:
        raise RuntimeError("CoreML 模型没有输入定义")
    input_desc = spec.description.input[0]
    input_name = input_desc.name
    input_type = input_desc.type.WhichOneof("Type")
    input_is_image = input_type == "imageType"
    input_wh: tuple[int, int] | None = None
    if input_is_image:
        iw = int(input_desc.type.imageType.width)
        ih = int(input_desc.type.imageType.height)
        if iw > 0 and ih > 0:
            input_wh = (iw, ih)

    with tempfile.TemporaryDirectory(prefix="vhe_coreml_") as td:
        tmp = Path(td)
        in_frames = tmp / "frames_in"
        out_frames = tmp / "frames_out"
        upscaled_video = tmp / "upscaled_video.mp4"
        in_frames.mkdir(parents=True, exist_ok=True)
        out_frames.mkdir(parents=True, exist_ok=True)

        _write_progress(progress_file, 2.0, "extract_frames")
        _run(["ffmpeg", "-y", "-i", str(input_file), str(in_frames / "%08d.png")])
        frames = sorted(in_frames.glob("*.png"))
        if not frames:
            raise RuntimeError("CoreML 处理失败: 未抽取到任何帧")

        _write_progress(progress_file, 10.0, "coreml_inference")
        total = len(frames)
        for idx, frame in enumerate(frames, start=1):
            bgr = cv2.imread(str(frame), cv2.IMREAD_COLOR)
            if bgr is None:
                raise RuntimeError(f"读取帧失败: {frame}")
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            out_rgb = _coreml_predict_frame(
                model=model,
                np_mod=np,
                cv2_mod=cv2,
                rgb_u8=rgb,
                input_name=input_name,
                input_is_image=input_is_image,
                input_wh=input_wh,
            )
            out_bgr = cv2.cvtColor(out_rgb, cv2.COLOR_RGB2BGR)
            out_file = out_frames / frame.name
            if not cv2.imwrite(str(out_file), out_bgr):
                raise RuntimeError(f"写入帧失败: {out_file}")
            infer_percent = 10.0 + 72.0 * (float(idx) / float(total))
            _write_progress(progress_file, infer_percent, "coreml_inference")

        _write_progress(progress_file, 82.0, "mux_video")
        fps_value = f"{meta.fps:.6f}".rstrip("0").rstrip(".")
        _run(
            [
                "ffmpeg",
                "-y",
                "-framerate",
                fps_value if fps_value else "30",
                "-i",
                str(out_frames / "%08d.png"),
                "-i",
                str(input_file),
                "-map",
                "0:v:0",
                "-map",
                "1:a?",
                "-c:v",
                "libx264",
                "-preset",
                x264_preset,
                "-crf",
                str(crf),
                "-c:a",
                "copy",
                "-shortest",
                str(upscaled_video),
            ]
        )

        if keep_resolution:
            _write_progress(progress_file, 92.0, "detail_repaint")
            filter_complex = _detail_fusion_filter(meta.width, meta.height, detail_strength)
            _run(
                [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(upscaled_video),
                    "-i",
                    str(input_file),
                    "-filter_complex",
                    filter_complex,
                    "-map",
                    "[vout]",
                    "-map",
                    "1:a?",
                    "-shortest",
                    "-c:v",
                    "libx264",
                    "-preset",
                    x264_preset,
                    "-crf",
                    str(crf),
                    "-c:a",
                    "copy",
                    str(output_file),
                ]
            )
            _write_progress(progress_file, 100.0, "done")
            return

        shutil.move(str(upscaled_video), str(output_file))
        _write_progress(progress_file, 100.0, "done")


def enhance_with_mlx(
    input_file: Path,
    output_file: Path,
    keep_resolution: bool = True,
    detail_strength: str = "medium",
    crf: int = 18,
    x264_preset: str = "medium",
    progress_file: Path | None = None,
    coreml_model_path: Path | None = None,
    coreml_compute_units: str = "all",
) -> None:
    try:
        import mlx  # noqa: F401
    except Exception as exc:  # pragma: no cover
        raise AIEngineNotFoundError(
            "MLX 依赖缺失。请安装: /usr/bin/python3 -m pip install --user mlx mlx-metal"
        ) from exc

    # Current stable path: use CoreML execution with an MLX-enabled environment.
    # This keeps ANE/GPU acceleration stable while exposing mlx backend choice.
    _write_progress(progress_file, 1.0, "mlx_backend")
    enhance_with_coreml(
        input_file=input_file,
        output_file=output_file,
        model_path=coreml_model_path,
        keep_resolution=keep_resolution,
        detail_strength=detail_strength,
        crf=crf,
        x264_preset=x264_preset,
        progress_file=progress_file,
        compute_units=coreml_compute_units,
    )
