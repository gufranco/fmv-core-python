from __future__ import annotations

from dataclasses import dataclass
from typing import Final

import numpy as np
import numpy.typing as npt

from fmvcore import colour

REACH: Final = len(colour.BLUR_TAPS) // 2
STRIDE: Final = len(colour.BLUR_TAPS)
PASSES: Final = 3
LEAST_CONE: Final = 1e-3
LEAST_GAIN: Final = 1e-9
_TAPS: Final = np.array(colour.BLUR_TAPS, dtype=np.float64) / sum(colour.BLUR_TAPS)

Light = npt.NDArray[np.float64]
Picks = npt.NDArray[np.uint8]
Indices = npt.NDArray[np.intp]


@dataclass(frozen=True, slots=True)
class Cells:
    owner: Indices
    inks: Light
    wanted: Light
    around: Light


@dataclass(frozen=True, slots=True)
class _Bowl:
    pull: Light
    bend: Light


def cells(
    light: Light,
    *,
    side: int,
    rows: npt.NDArray[np.integer],
    columns: npt.NDArray[np.integer],
    owner: npt.NDArray[np.integer],
    inks: npt.NDArray[np.floating],
) -> Cells:
    if not rows.shape == columns.shape == owner.shape == inks.shape[:1]:
        msg = f"{rows.size} rows, {columns.size} columns, {owner.size} owners, {len(inks)} inks"
        raise ValueError(msg)
    source = np.asarray(light, dtype=np.float64)
    margin = ((REACH, REACH), (REACH, REACH), (0, 0))
    spread = np.pad(colour.blurred(source[None])[0], margin, mode="edge")
    return Cells(
        owner=owner.astype(np.intp),
        inks=np.asarray(inks, dtype=np.float64),
        wanted=_cut(source, rows, columns, side=side, size=side),
        around=_cut(spread, rows, columns, side=side, size=side + 2 * REACH),
    )


def look_error(tiles: Picks, scene: Cells, *, weight: float) -> Light:
    shown = _painted(tiles.astype(np.intp), scene)
    seen = np.maximum(scene.around + _spread_out(shown - scene.wanted), 0.0)
    far = _squared(colour.linear_to_oklab(seen) - colour.linear_to_oklab(scene.around))
    near = _squared(colour.linear_to_oklab(shown) - colour.linear_to_oklab(scene.wanted))
    total: Light = far.sum(axis=(1, 2)) + weight * near.sum(axis=(1, 2))
    return total


def refine(tiles: Picks, scene: Cells, *, weight: float, passes: int = PASSES) -> Picks:
    order = np.argsort(scene.owner, kind="stable")
    held, starts = np.unique(scene.owner[order], return_index=True)
    if held.size != tiles.shape[0]:
        msg = f"{tiles.shape[0]} tiles are owned by the cells of {held.size}"
        raise ValueError(msg)
    grouped = Cells(
        owner=scene.owner[order],
        inks=scene.inks[order],
        wanted=scene.wanted[order],
        around=scene.around[order],
    )
    own = weight * _own_error(grouped)
    state = tiles.astype(np.intp)
    for _ in range(passes):
        after = _swept(state, grouped, own, starts)
        if np.array_equal(after, state):
            break
        state = after
    return state.astype(np.uint8)


def _swept(state: Indices, scene: Cells, own: Light, starts: Indices) -> Indices:
    now = state.copy()
    shown = _painted(now, scene)
    drift = _spread_out(shown - scene.wanted)
    bowl = _bowl(scene.around + drift, scene)
    for phase in _phases(now.shape[1]):
        at = phase.pixels
        cost = own[at] + _move_cost(shown[at], scene.inks, phase.gather(bowl.pull, drift), bowl, at)
        now[at] = _best(np.add.reduceat(cost, starts, axis=0), now[at])
        painted = _inked(now[at][scene.owner], scene.inks)
        drift += phase.scatter(painted - shown[at])
        shown[at] = painted
    return now


@dataclass(frozen=True, slots=True)
class _Phase:
    pixels: tuple[slice, slice, slice]
    down: Light
    across: Light

    def gather(self, pull: Light, drift: Light) -> Light:
        return _through(self.down, np.einsum("...ij,...j->...i", pull, drift), self.across)

    def scatter(self, change: Light) -> Light:
        return _through(self.down.T, change, self.across.T)


def _phases(side: int) -> list[_Phase]:
    reach = np.arange(side + 2 * REACH) - REACH
    offsets = reach - np.arange(side)[:, None] + REACH
    taps = np.where((offsets >= 0) & (offsets < STRIDE), _TAPS[offsets % STRIDE], 0.0)
    first = range(min(STRIDE, side))
    return [
        _Phase(np.s_[:, top::STRIDE, left::STRIDE], taps[top::STRIDE], taps[left::STRIDE])
        for top in first
        for left in first
    ]


def _through(down: Light, field: Light, across: Light) -> Light:
    count, height, width, channels = field.shape
    rows = down @ field.reshape(count, height, width * channels)
    result: Light = across @ rows.reshape(count, down.shape[0], width, channels)
    return result


def _best(total: Light, held: Indices) -> Indices:
    best = np.argmin(total, axis=-1)
    gain = _taken(total, held) - _taken(total, best)
    return np.where(gain > LEAST_GAIN, best, held)


def _taken(total: Light, picks: Indices) -> Light:
    return np.take_along_axis(total, picks[..., None], axis=-1)[..., 0]


def _move_cost(
    held: Light, inks: Light, slope: Light, bowl: _Bowl, at: tuple[slice, slice, slice]
) -> Light:
    step = inks[:, None, None] - held[..., None, :]
    linear = 2.0 * np.einsum("...ij,...j->...i", step, slope)
    cost: Light = linear + np.einsum("...ij,...ij->...i", step @ bowl.bend[at], step)
    return cost


def _bowl(seen: Light, scene: Cells) -> _Bowl:
    lens = _secant(seen, scene.around)
    pull = np.swapaxes(lens, -1, -2) @ lens
    return _Bowl(pull=pull, bend=_spread_in(pull, _TAPS * _TAPS))


def _secant(seen: Light, wanted: Light) -> Light:
    a = np.cbrt(np.maximum(seen @ colour.TO_CONES.T, 0.0))
    b = np.cbrt(np.maximum(wanted @ colour.TO_CONES.T, 0.0))
    slope = 1.0 / np.maximum(a * a + a * b + b * b, 3.0 * LEAST_CONE ** (2.0 / 3.0))
    lens: Light = (colour.TO_OKLAB * slope[..., None, :]) @ colour.TO_CONES
    return lens


def _own_error(scene: Cells) -> Light:
    inks = colour.linear_to_oklab(scene.inks)[:, None, None]
    return _squared(inks - colour.linear_to_oklab(scene.wanted)[:, :, :, None])


def _squared(difference: npt.NDArray[np.floating]) -> Light:
    total: Light = (difference.astype(np.float64) ** 2).sum(axis=-1)
    return total


def _painted(state: Indices, scene: Cells) -> Light:
    return _inked(state[scene.owner], scene.inks)


def _inked(picks: Indices, inks: Light) -> Light:
    return inks[np.arange(inks.shape[0])[:, None, None], picks]


def _spread_out(difference: Light) -> Light:
    margin = ((0, 0), (REACH, REACH), (REACH, REACH), (0, 0))
    return _spread(np.pad(difference, margin), _TAPS)


def _spread_in(field: Light, taps: Light) -> Light:
    return _spread(field, taps)[:, REACH:-REACH, REACH:-REACH]


def _spread(field: Light, taps: Light) -> Light:
    rest = ((0, 0),) * (field.ndim - 3)
    padded: Light = np.pad(field, ((0, 0), (REACH, REACH), (REACH, REACH), *rest))
    height, width = field.shape[1], field.shape[2]
    rows: Light = np.zeros_like(padded[:, :height])
    for i, tap in enumerate(taps):
        rows += tap * padded[:, i : i + height]
    total: Light = np.zeros_like(field)
    for i, tap in enumerate(taps):
        total += tap * rows[:, :, i : i + width]
    return total


def _cut(
    picture: Light,
    rows: npt.NDArray[np.integer],
    columns: npt.NDArray[np.integer],
    *,
    side: int,
    size: int,
) -> Light:
    down = rows.astype(np.intp)[:, None] * side + np.arange(size)
    across = columns.astype(np.intp)[:, None] * side + np.arange(size)
    cut: Light = picture[down[:, :, None], across[:, None, :]]
    return cut
