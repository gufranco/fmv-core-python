from __future__ import annotations

import subprocess
from fractions import Fraction
from pathlib import Path
from typing import Final

import numpy as np
import numpy.typing as npt

from fmvcore import ffmpeg

MONO: Final = 1
LOWEST_HZ: Final = 1_000
WORKING_HZ: Final = 96_000
MAX_CLAIMED_HZ: Final = 2 * WORKING_HZ
KEEP_TIME: Final = "async=1:first_pts=0"


def decode(
    path: Path,
    *,
    start: float,
    duration: float | None,
    rate: Fraction | float,
    channels: int = MONO,
) -> npt.NDArray[np.float32]:
    if not LOWEST_HZ <= rate <= WORKING_HZ:
        msg = f"a sample rate runs from {LOWEST_HZ} to {WORKING_HZ} Hz, got {float(rate):g}"
        raise ValueError(msg)
    if channels < MONO:
        msg = f"sound needs at least one channel, got {channels}"
        raise ValueError(msg)
    command = _command(path, start=start, duration=duration, rate=rate, channels=channels)
    done = subprocess.run(command, capture_output=True, check=False)
    if done.returncode != 0:
        complaint = done.stderr.decode(errors="replace").strip()
        msg = f"ffmpeg failed reading the sound of {path}: {complaint}"
        raise RuntimeError(msg)
    samples = np.frombuffer(done.stdout, dtype=np.float32)
    return samples if channels == MONO else samples.reshape(-1, channels)


def exact_stages(rate: Fraction | float) -> list[str]:
    ratio = (Fraction(rate) / WORKING_HZ).limit_denominator(MAX_CLAIMED_HZ)
    scale = MAX_CLAIMED_HZ // ratio.denominator
    return [
        f"aresample={WORKING_HZ}:{KEEP_TIME}",
        f"asetrate={ratio.denominator * scale}",
        f"aresample={ratio.numerator * scale}",
    ]


def _command(
    path: Path, *, start: float, duration: float | None, rate: Fraction | float, channels: int
) -> list[str]:
    window = ["-t", f"{duration:.6f}"] if duration is not None else []
    return [
        ffmpeg.require_tool("ffmpeg"),
        "-v",
        "error",
        "-ss",
        f"{start:.6f}",
        *window,
        "-i",
        str(path),
        "-vn",
        "-af",
        ",".join(exact_stages(rate)),
        "-ac",
        str(channels),
        "-f",
        "f32le",
        "-",
    ]
