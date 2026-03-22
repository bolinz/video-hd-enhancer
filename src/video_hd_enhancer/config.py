from dataclasses import dataclass


@dataclass(frozen=True)
class Preset:
    name: str
    denoise: float
    sharpen: float
    contrast: float
    saturation: float
    crf: int
    x264_preset: str


PRESETS: dict[str, Preset] = {
    # "sharpen" is mapped to CAS strength (0~1). Lower values are more natural.
    "fast": Preset("fast", denoise=1.0, sharpen=0.20, contrast=1.00, saturation=1.00, crf=21, x264_preset="veryfast"),
    "balanced": Preset("balanced", denoise=1.2, sharpen=0.28, contrast=1.00, saturation=1.00, crf=18, x264_preset="medium"),
    "quality": Preset("quality", denoise=1.4, sharpen=0.35, contrast=1.00, saturation=1.00, crf=16, x264_preset="slow"),
}
