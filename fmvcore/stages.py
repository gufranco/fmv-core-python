from __future__ import annotations

from typing import Final

from fmvcore.ffmpeg import SourceInfo, check_scaler

ACCURATE: Final = "accurate_rnd+full_chroma_int+full_chroma_inp"
MOST_SD_HEIGHT: Final = 576
LEAST_HD_WIDTH: Final = 1280
HD_MATRIX: Final = "bt709"
DENOISER_FLOOR: Final = 5
DEINTERLACE: Final = "bwdif=mode=0:parity=-1:deint=0"


def named_matrix(info: SourceInfo) -> list[str]:
    hd = info.width >= LEAST_HD_WIDTH or info.height > MOST_SD_HEIGHT
    if info.matrix is not None or not hd:
        return []
    return [f"setparams=colorspace={HD_MATRIX}"]


def scaled(width: int, height: int, *, scaler: str) -> str:
    check_scaler(scaler)
    return f"scale={width}:{height}:flags={scaler}+{ACCURATE}"


def filled(width: int, height: int, *, scaler: str, shape: float) -> list[str]:
    shown = width * shape / height
    return [
        f"crop='min(iw,ih*{shown:.6f})':'min(ih,iw/{shown:.6f})'",
        scaled(width, height, scaler=scaler),
    ]


def to_rgb() -> list[str]:
    return [f"scale=flags={ACCURATE}", "format=rgb24"]


def settled_black(level: int = DENOISER_FLOOR) -> str:
    floor = f"'if(lte(val,{level}),0,val)'"
    return "lutrgb=" + ":".join(f"{channel}={floor}" for channel in "rgb")
