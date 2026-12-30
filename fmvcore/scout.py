from __future__ import annotations

import argparse
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

from fmvcore import arguments
from fmvcore.request import clock

DEFAULT_SECONDS: Final = 40.0
DEFAULT_PROBE_SECONDS: Final = 1.5
DEFAULT_STRIDE_SECONDS: Final = 15.0
DEFAULT_TOP: Final = 10
MAX_TOP: Final = 1000
MAX_SECONDS: Final = 14_400.0
SHORTEST: Final = 0.1
ROUNDING: Final = 1e-9


@dataclass(frozen=True, slots=True)
class Probe:
    start: float
    error: float
    per_second: float


@dataclass(frozen=True, slots=True)
class Room:
    unit: str
    size: float
    most: float


@dataclass(frozen=True, slots=True)
class Window:
    start: float
    duration: float
    error: float
    used: float
    fits: bool


def starts(*, begin: float, end: float, span: float, stride: float) -> list[float]:
    if stride <= 0.0 or span <= 0.0:
        msg = f"a window and its stride must be positive, got {span:g} and {stride:g}"
        raise ValueError(msg)
    count = int((end - begin - span + ROUNDING) // stride) + 1
    return [begin + index * stride for index in range(max(0, count))]


def scan(
    probe: Callable[[float], Probe | None], *, begin: float, end: float, span: float, stride: float
) -> list[Probe]:
    taken = [probe(start) for start in starts(begin=begin, end=end, span=span, stride=stride)]
    return [found for found in taken if found is not None]


def rank(
    probes: Sequence[Probe],
    room: Room,
    *,
    begin: float,
    end: float,
    duration: float,
    stride: float,
) -> list[Window]:
    found = [
        _window(probes, room, start=start, duration=duration)
        for start in starts(begin=begin, end=end, span=duration, stride=stride)
    ]
    return sorted(
        (window for window in found if window is not None), key=lambda window: window.used
    )


def _window(probes: Sequence[Probe], room: Room, *, start: float, duration: float) -> Window | None:
    inside = [probe for probe in probes if start <= probe.start < start + duration]
    if not inside:
        return None
    error = sum(probe.error for probe in inside) / len(inside)
    used = sum(probe.per_second for probe in inside) / len(inside) * duration / room.size
    return Window(start, duration, error, used, fits=used <= room.most)


def report(ranked: Sequence[Window], room: Room, *, top: int) -> list[str]:
    if not ranked:
        return ["no window of that length fits inside the film"]
    best = min(ranked, key=lambda window: window.error)
    return [
        f"cheapest {min(top, len(ranked))} of {len(ranked)} windows:",
        *(_line(window, room) for window in ranked[:top]),
        f"best picture at {clock(best.start)}: {_figures(best, room)}",
        "These are estimates from samples. Bake the window to get the real figure.",
    ]


def _line(window: Window, room: Room) -> str:
    over = "" if window.fits else "  (over)"
    return f"    {clock(window.start):>7}  {_figures(window, room)}{over}"


def _figures(window: Window, room: Room) -> str:
    return f"error {window.error:.5f}, {window.used:.1f} of {room.most:g} {room.unit}"


def add_flags(parser: argparse.ArgumentParser) -> None:
    def seconds(name: str) -> Callable[[str], float]:
        return arguments.number(low=SHORTEST, high=MAX_SECONDS, name=name)

    parser.add_argument(
        "--duration",
        type=seconds("--duration"),
        default=DEFAULT_SECONDS,
        help=f"seconds the window lasts. Default: {DEFAULT_SECONDS:g}",
    )
    parser.add_argument(
        "--begin",
        type=arguments.number(low=0.0, high=MAX_SECONDS, name="--begin"),
        default=0.0,
        help="where in the film to start looking. Default: 0",
    )
    parser.add_argument("--end", type=seconds("--end"), default=None, help="where to stop looking")
    parser.add_argument(
        "--probe",
        type=seconds("--probe"),
        default=DEFAULT_PROBE_SECONDS,
        help=f"seconds each sample bakes. Default: {DEFAULT_PROBE_SECONDS:g}",
    )
    parser.add_argument(
        "--stride",
        type=seconds("--stride"),
        default=DEFAULT_STRIDE_SECONDS,
        help=f"seconds between samples. Default: {DEFAULT_STRIDE_SECONDS:g}",
    )
    parser.add_argument(
        "--top",
        type=arguments.count(low=1, high=MAX_TOP, name="--top"),
        default=DEFAULT_TOP,
        help=f"how many windows to list. Default: {DEFAULT_TOP}",
    )
