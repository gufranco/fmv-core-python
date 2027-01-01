from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
from collections.abc import Generator, Iterator
from dataclasses import dataclass, replace
from pathlib import Path
from typing import IO, Final, cast

import numpy as np
import numpy.typing as npt

SCALERS: Final = (
    "area",
    "bicubic",
    "bilinear",
    "fast_bilinear",
    "gauss",
    "lanczos",
    "neighbor",
    "sinc",
    "spline",
)
SQUARE: Final = 1.0
QUARTER_TURN: Final = 90
HALF_TURN: Final = 180
UNTAGGED: Final = frozenset({"unknown", "unspecified", "reserved"})
PROBED: Final = (
    "stream=width,height,r_frame_rate,avg_frame_rate,sample_aspect_ratio,color_space"
    ":stream_side_data=rotation:frame=color_space:format=duration,start_time,format_name"
)
FIRST_FRAME: Final = "%+#1"
TAIL: Final = "packet=pts_time,duration_time"
MATROSKA: Final = "matroska"


@dataclass(frozen=True, slots=True)
class SourceInfo:
    width: int
    height: int
    fps: float
    duration: float
    pixel_aspect: float = SQUARE
    matrix: str | None = None


def require_tool(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        msg = f"{name} is not on the path, and the decode path needs it"
        raise RuntimeError(msg)
    return found


def has_audio(path: Path) -> bool:
    command = [
        require_tool("ffprobe"),
        "-v",
        "error",
        "-select_streams",
        "a",
        "-show_entries",
        "stream=index",
        "-of",
        "csv=p=0",
        str(path),
    ]
    done = subprocess.run(command, capture_output=True, text=True, check=True)
    return bool(done.stdout.strip())


def check_scaler(scaler: str) -> None:
    if scaler not in SCALERS:
        msg = f"scaler {scaler!r} is not one of {', '.join(SCALERS)}"
        raise ValueError(msg)


def probe(source: Path) -> SourceInfo:
    path = Path(source)
    if not path.is_file():
        msg = f"no such source file: {path}"
        raise FileNotFoundError(msg)
    parsed = json.loads(_ffprobe(path, interval=FIRST_FRAME, entries=PROBED))
    info = source_info(parsed, path=path)
    began = float(parsed["format"].get("start_time", 0.0))
    if began <= 0.0 or MATROSKA not in parsed["format"]["format_name"]:
        return info
    return replace(info, duration=_last_moment(path, near=info.duration) - began)


def source_info(parsed: object, *, path: Path) -> SourceInfo:
    if not isinstance(parsed, dict) or not parsed.get("streams"):
        msg = f"{path} has no video stream ffprobe can read"
        raise ValueError(msg)
    try:
        info = _described(
            parsed["streams"][0],
            matrix=_matrix(parsed),
            duration=float(parsed["format"]["duration"]),
        )
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as error:
        msg = f"{path} does not report a usable size, frame rate and duration: {error!r}"
        raise ValueError(msg) from error
    if info.width <= 0 or info.height <= 0 or not 0.0 < info.duration < math.inf:
        msg = f"{path} reports {info.width}x{info.height} for {info.duration} s, which is no film"
        raise ValueError(msg)
    return info


def _last_moment(path: Path, *, near: float) -> float:
    tail = json.loads(_ffprobe(path, interval=f"{near}%", entries=TAIL))["packets"]
    return max(
        float(packet["pts_time"]) + float(packet.get("duration_time", 0.0)) for packet in tail
    )


def _described(video: dict[str, object], *, matrix: str | None, duration: float) -> SourceInfo:
    width, height = int(str(video["width"])), int(str(video["height"]))
    aspect = _pixel_aspect(str(video.get("sample_aspect_ratio", "")))
    if _on_its_side(video):
        width, height, aspect = height, width, SQUARE / aspect
    return SourceInfo(
        width=width,
        height=height,
        fps=_true_rate(str(video["r_frame_rate"]), str(video.get("avg_frame_rate", ""))),
        duration=duration,
        pixel_aspect=aspect,
        matrix=matrix,
    )


def _pixel_aspect(text: str) -> float:
    across, _, down = text.partition(":")
    if not across.isdigit() or not down.isdigit() or not int(across) or not int(down):
        return SQUARE
    return int(across) / int(down)


def _on_its_side(video: dict[str, object]) -> bool:
    sides = video.get("side_data_list")
    turns = [side.get("rotation", 0) for side in sides] if isinstance(sides, list) else []
    return any(round(float(turn)) % HALF_TURN == QUARTER_TURN for turn in turns)


def _matrix(parsed: dict[str, object]) -> str | None:
    named = [
        entry["color_space"]
        for kind in ("frames", "streams")
        for entry in cast("list[dict[str, str]]", parsed.get(kind) or [])[:1]
        if entry.get("color_space", "unknown") not in UNTAGGED
    ]
    return named[0] if named else None


def frame_command(
    path: Path, *, start: float, duration: float | None, stages: list[str]
) -> list[str]:
    window = ["-ss", f"{start}"] if start else []
    limit = ["-t", f"{duration}"] if duration is not None else []
    return [
        require_tool("ffmpeg"),
        "-v",
        "error",
        *window,
        "-i",
        str(path),
        *limit,
        "-vf",
        ",".join(stages),
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]


def stream_frames(
    command: list[str], *, path: Path, shape: tuple[int, int, int], max_frames: int
) -> Iterator[npt.NDArray[np.uint8]]:
    stride = shape[0] * shape[1] * shape[2]
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors)
        output = cast("IO[bytes]", process.stdout)
        try:
            leftover = yield from _whole_frames(
                output, path=path, shape=shape, max_frames=max_frames
            )
        finally:
            output.close()
            code = process.wait()
            errors.seek(0)
            complaint = errors.read().decode(errors="replace").strip()
    if code != 0:
        msg = f"ffmpeg failed decoding {path} with exit code {code}: {complaint}"
        raise RuntimeError(msg)
    if leftover:
        msg = f"ffmpeg ended {path} on a partial frame of {leftover} bytes; a frame is {stride}"
        raise RuntimeError(msg)


def _ffprobe(path: Path, *, interval: str, entries: str) -> str:
    return subprocess.run(
        [
            require_tool("ffprobe"),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-read_intervals",
            interval,
            "-show_entries",
            entries,
            "-of",
            "json",
            str(path),
        ],
        capture_output=True,
        check=True,
        text=True,
    ).stdout


def _true_rate(lowest_common: str, average: str) -> float:
    rate = _frame_rate(lowest_common)
    try:
        return min(rate, _frame_rate(average))
    except ValueError, ZeroDivisionError:
        return rate


def _frame_rate(text: str) -> float:
    numerator, _, denominator = text.partition("/")
    rate = float(numerator) / float(denominator or 1)
    if not 0.0 < rate < math.inf:
        msg = f"frame rate {text} is not positive"
        raise ValueError(msg)
    return rate


def _whole_frames(
    pipe: IO[bytes], *, path: Path, shape: tuple[int, int, int], max_frames: int
) -> Generator[npt.NDArray[np.uint8], None, int]:
    stride = shape[0] * shape[1] * shape[2]
    for _ in range(max_frames):
        raw = pipe.read(stride)
        if len(raw) < stride:
            return len(raw)
        yield np.frombuffer(raw, dtype=np.uint8).reshape(shape)
    msg = f"{path} decoded past {max_frames} frames"
    raise RuntimeError(msg)
