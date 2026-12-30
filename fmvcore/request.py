from __future__ import annotations

import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from fmvcore import ffmpeg
from fmvcore.traits import Traits

SECONDS_PER_MINUTE: Final = 60
SLACK_SECONDS: Final = 0.001
LABEL_WIDTH: Final = 11


class BadRequestError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Span:
    start: float
    seconds: float
    note: str | None = None


@dataclass(frozen=True, slots=True)
class Facts:
    film: str
    span: Span
    size: tuple[int, int]
    fps: float
    settings: str
    sound_hz: float | None
    blurred_error: float
    room: str
    wrote: tuple[Path, ...] = ()


def check_files(source: Path, subtitles: Path | None = None) -> None:
    if not source.exists():
        msg = f"source not found: {source}"
        raise BadRequestError(msg)
    if not source.is_file():
        msg = f"source is not a file: {source}"
        raise BadRequestError(msg)
    if subtitles is not None and not subtitles.is_file():
        msg = f"subtitle file not found: {subtitles}"
        raise BadRequestError(msg)


def probed(source: Path) -> ffmpeg.SourceInfo:
    try:
        return ffmpeg.probe(source)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        msg = f"cannot read {source} as a film: {_last_line(error)}"
        raise BadRequestError(msg) from error


def _last_line(error: Exception) -> str:
    said = str(getattr(error, "stderr", None) or error)
    return said.strip().splitlines()[-1]


def span_of(length: float, *, start: float, duration: float | None) -> Span:
    left = length - start
    if left <= 0.0:
        msg = f"--start {start:g} is past the end of the film, which lasts {length:.1f} seconds"
        raise BadRequestError(msg)
    if duration is None:
        return Span(start, left)
    if duration <= left + SLACK_SECONDS:
        return Span(start, min(duration, left))
    note = f"the film ends at {length:.1f} s, so this bakes {left:.1f} seconds, not {duration:g}"
    return Span(start, left, note)


def output_path(chosen: Path | None, *, build_dir: Path, source: Path, suffix: str) -> Path:
    return chosen if chosen is not None else build_dir / f"{source.stem}{suffix}"


def announcements(traits: Traits, *, sidecar: Path | None, split_cues: int) -> list[str]:
    said: list[str] = []
    if traits.bars is not None:
        width, height, left, top = traits.bars
        said.append(f"cropped black bars: keeping {width}x{height} at {left},{top}")
    if traits.interlaced:
        said.append("the film is interlaced, so it is deinterlaced first")
    if sidecar is not None:
        said.append(f"subtitles from {sidecar.name}")
    if split_cues:
        said.append(f"{split_cues} long subtitle(s) split so that no word is cut")
    return said


def clock(seconds: float) -> str:
    whole = round(seconds)
    return f"{whole // SECONDS_PER_MINUTE}:{whole % SECONDS_PER_MINUTE:02d}"


def summary(facts: Facts) -> list[str]:
    width, height = facts.size
    span = facts.span
    sound = "none" if facts.sound_hz is None else f"{facts.sound_hz:.0f} samples a second"
    lines = [
        ("film", f"{facts.film}, {clock(span.start)} to {clock(span.start + span.seconds)}"),
        ("picture", f"{width}x{height} at {facts.fps:.2f} frames a second"),
        ("settings", facts.settings),
        ("sound", sound),
        ("error", f"{facts.blurred_error:.5f} blurred"),
        ("cartridge", facts.room),
        *(("wrote", str(path)) for path in facts.wrote),
    ]
    return [f"{label:<{LABEL_WIDTH}}{text}" for label, text in lines]


def say(lines: Sequence[str]) -> None:
    for line in lines:
        print(line)
