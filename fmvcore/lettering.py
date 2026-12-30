from __future__ import annotations

from typing import Final

import numpy as np
import numpy.typing as npt

from fmvcore import font

NEIGHBOURS: Final = tuple((dy, dx) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0))

Mask = npt.NDArray[np.bool_]


def line(text: str) -> Mask:
    glyphs = [np.array(font.ink(character), dtype=np.bool_) for character in text]
    return np.hstack(glyphs) if glyphs else np.zeros((font.SIZE, 0), dtype=np.bool_)


def edge(ink: Mask) -> Mask:
    height, width = ink.shape
    padded = np.pad(ink, 1)
    shifted = [padded[1 + dy : 1 + dy + height, 1 + dx : 1 + dx + width] for dy, dx in NEIGHBOURS]
    around: Mask = np.logical_or.reduce(shifted) & ~ink
    return around
