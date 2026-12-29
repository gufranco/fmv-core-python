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
    bowl = _bowl(shown, scene)
    side = now.shape[1]
    for top in range(min(STRIDE, side)):
        for left in range(min(STRIDE, side)):
            phase = np.s_[:, top::STRIDE, left::STRIDE]
            cost = own[phase] + _move_cost(shown, scene, bowl, phase)
            total = np.add.reduceat(cost, starts, axis=0)
            now[phase] = _best(total, now[phase])
            shown[phase] = _inked(now[phase][scene.owner], scene.inks)
    return now


def _best(total: Light, held: Indices) -> Indices:
    best = np.argmin(total, axis=-1)
    gain = _taken(total, held) - _taken(total, best)
    return np.where(gain > LEAST_GAIN, best, held)


def _taken(total: Light, picks: Indices) -> Light:
    return np.take_along_axis(total, picks[..., None], axis=-1)[..., 0]


def _move_cost(shown: Light, scene: Cells, bowl: _Bowl, phase: tuple[slice, slice, slice]) -> Light:
    drift = _spread_out(shown - scene.wanted)
    slope = _spread_in((bowl.pull @ drift[..., None])[..., 0], _TAPS)[phase]
    step = scene.inks[:, None, None] - shown[phase][..., None, :]
    linear = 2.0 * (step @ slope[..., None])[..., 0]
    cost: Light = linear + ((step @ bowl.bend[phase]) * step).sum(axis=-1)
    return cost


def _bowl(shown: Light, scene: Cells) -> _Bowl:
    seen = scene.around + _spread_out(shown - scene.wanted)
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
