from __future__ import annotations

import argparse
import re
from datetime import datetime
from pathlib import Path

from .config import PRESETS
from .pipeline import enhance_video


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="视频高清化处理工具")
    parser.add_argument("input", help="输入视频路径")
    parser.add_argument("-o", "--output", help="输出路径，默认自动命名为 原名+方法+时间戳")
    parser.add_argument("--engine", choices=["classic", "ai"], default="classic", help="增强引擎")
    parser.add_argument("--preset", choices=PRESETS.keys(), default="balanced", help="处理预设")
    parser.add_argument("--scale", type=float, default=2.0, help="放大倍数，如 1.5/2/3")
    parser.add_argument("--keep-resolution", action="store_true", help="保持原分辨率，仅做提质处理")
    parser.add_argument("--ai-model", default="realesrgan-x4plus", help="AI 模型名")
    parser.add_argument("--ai-backend", choices=["realesrgan", "coreml", "mlx"], default="realesrgan", help="AI 后端")
    parser.add_argument("--ai-scale", type=int, default=2, help="AI 超分倍率（2/3/4）")
    parser.add_argument("--ai-device", choices=["auto", "gpu", "cpu", "npu"], default="auto", help="AI 设备选择")
    parser.add_argument(
        "--detail-strength",
        choices=["light", "medium", "strong"],
        default="medium",
        help="AI重绘细节强度（仅 keep-resolution 时生效）",
    )
    parser.add_argument("--coreml-model", help="CoreML 模型路径(.mlmodel/.mlpackage)")
    parser.add_argument(
        "--coreml-compute-units",
        choices=["all", "cpu_only", "cpu_and_gpu"],
        default="all",
        help="CoreML 计算设备",
    )
    parser.add_argument("--denoise", type=float, help="覆盖预设降噪强度")
    parser.add_argument("--sharpen", type=float, help="覆盖预设锐化强度")
    parser.add_argument("--crf", type=int, help="覆盖预设画质参数 (越小越清晰体积越大)")
    parser.add_argument("--progress-file", help=argparse.SUPPRESS)
    parser.add_argument("--dry-run", action="store_true", help="仅打印 ffmpeg 命令")
    return parser.parse_args()


def _slug(text: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9._-]+", "_", text.strip())
    return safe.strip("._-") or "unknown"


def _default_output_path(args: argparse.Namespace, input_file: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    base = _slug(input_file.stem)

    if args.engine == "classic":
        if args.keep_resolution:
            method = f"classic-{_slug(args.preset)}-keepres"
        else:
            method = f"classic-{_slug(args.preset)}-x{_slug(str(args.scale))}"
    else:
        backend = _slug(args.ai_backend)
        if args.ai_backend == "realesrgan":
            method = f"ai-{backend}-{_slug(args.ai_model)}-x{_slug(str(args.ai_scale))}-{_slug(args.detail_strength)}"
        elif args.ai_backend in ("coreml", "mlx"):
            if args.keep_resolution:
                method = f"ai-{backend}-keepres-{_slug(args.detail_strength)}"
            else:
                method = f"ai-{backend}"
        else:
            method = f"ai-{backend}"

    name = f"{base}__{method}__{stamp}.mp4"
    return Path.cwd() / "outputs" / name


def main() -> None:
    args = parse_args()
    input_file = Path(args.input)
    output_file = Path(args.output).expanduser().resolve() if args.output else _default_output_path(args, input_file)

    try:
        summary = enhance_video(
            input_file=input_file,
            output_file=output_file,
            engine=args.engine,
            preset_name=args.preset,
            scale=args.scale,
            keep_resolution=args.keep_resolution,
            ai_model=args.ai_model,
            ai_backend=args.ai_backend,
            ai_scale=args.ai_scale,
            ai_device=args.ai_device,
            detail_strength=args.detail_strength,
            coreml_model=Path(args.coreml_model).expanduser().resolve() if args.coreml_model else None,
            coreml_compute_units=args.coreml_compute_units,
            denoise=args.denoise,
            sharpen=args.sharpen,
            crf=args.crf,
            progress_file=Path(args.progress_file).expanduser().resolve() if args.progress_file else None,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"[错误] {exc}")
        raise SystemExit(1) from exc

    print(f"[输入] {summary['input']}")
    print(f"[信息] {summary['input_meta']}")
    print(f"[输出] {summary['output']}")
    print(f"[命令] {summary['command']}")
    if not args.dry_run:
        print(f"[完成] {summary['output_meta']} -> {summary['output']}")


if __name__ == "__main__":
    main()
