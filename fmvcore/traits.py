from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Final

from fmvcore import ffmpeg, source, stages

ANALYSIS_SECONDS: Final = 8.0


@dataclass(frozen=True, slots=True)
class Traits:
    bars: source.Bars | None = None
    interlaced: bool = False
    pixel_aspect: float = ffmpeg.SQUARE
    matrix: tuple[str, ...] = ()

    def opening(self) -> list[str]:
        woven = [stages.DEINTERLACE] if self.interlaced else []
        framed = ["crop={}:{}:{}:{}".format(*self.bars)] if self.bars is not None else []
        return [*self.matrix, *woven, *framed]


PLAIN: Final = Traits()


def traits_of(path: Path, *, start: float, duration: float) -> Traits:
    info = ffmpeg.probe(path)
    found = source.analyse(path, start=start, duration=min(duration, ANALYSIS_SECONDS))
    return Traits(
        bars=found.crop,
        interlaced=found.interlaced,
        pixel_aspect=info.pixel_aspect,
        matrix=tuple(stages.named_matrix(info)),
    )
