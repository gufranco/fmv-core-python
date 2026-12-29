from __future__ import annotations

import numpy as np
import pytest

from fmvcore import colour, dither, dots

SIDE = 8
ROWS = 3
COLUMNS = 4
CELLS = ROWS * COLUMNS
WEIGHT = 0.05
SEED = 20261229
GREYS = np.array([0, 85, 170, 255], dtype=np.float64)
INKS = colour.srgb_to_linear(np.repeat(GREYS[:, None], 3, axis=1) / 255.0)


def ramp() -> np.ndarray:
    level = np.linspace(20.0, 235.0, COLUMNS * SIDE) / 255.0
    picture = np.broadcast_to(level[None, :, None], (ROWS * SIDE, COLUMNS * SIDE, 3))
    return colour.srgb_to_linear(picture)


def noise() -> np.ndarray:
    return np.random.default_rng(SEED).random((ROWS * SIDE, COLUMNS * SIDE, 3)) * 0.5


def scene(light: np.ndarray, owner: np.ndarray | None = None) -> dots.Cells:
    rows, columns = np.divmod(np.arange(CELLS), COLUMNS)
    return dots.cells(
        light,
        side=SIDE,
        rows=rows,
        columns=columns,
        owner=np.arange(CELLS) if owner is None else owner,
        inks=np.broadcast_to(INKS, (CELLS, *INKS.shape)),
    )


def ordered(light: np.ndarray) -> np.ndarray:
    levels = np.cbrt(light.mean(axis=-1))
    distance = (levels[..., None] - np.cbrt(INKS[:, 0])) ** 2
    spacing = (np.cbrt(INKS[:, 0])[:, None] - np.cbrt(INKS[:, 0])) ** 2
    near, runner, share = dither.two_nearest(distance, spacing, 1.0)
    threshold = np.tile(dither.bayer_thresholds(SIDE), (ROWS, COLUMNS))
    drawn = dither.mix(near, runner, share, threshold)
    return drawn.reshape(ROWS, SIDE, COLUMNS, SIDE).transpose(0, 2, 1, 3).reshape(-1, SIDE, SIDE)


def picture_of(tiles: np.ndarray) -> np.ndarray:
    whole = tiles.reshape(ROWS, COLUMNS, SIDE, SIDE).transpose(0, 2, 1, 3)
    return GREYS[whole.reshape(ROWS * SIDE, COLUMNS * SIDE)].astype(np.uint8)


def seen_error(tiles: np.ndarray, light: np.ndarray) -> float:
    shown = colour.srgb_to_linear(np.repeat(picture_of(tiles)[..., None], 3, axis=-1) / 255.0)
    a, b = colour.blurred_oklab(shown[None]), colour.blurred_oklab(light[None])
    return float(np.sqrt(((a - b) ** 2).sum(axis=-1)).mean())


class TestRefiningDots:
    def test_a_ramp_drawn_in_four_greys_looks_closer_to_its_source(self):
        # Arrange
        light = ramp()
        drawn = ordered(light)

        # Act
        refined = dots.refine(drawn, scene(light), weight=0.0)

        # Assert
        assert seen_error(refined, light) < 0.7 * seen_error(drawn, light)

    @pytest.mark.parametrize("weight", [0.0, WEIGHT, 1.0])
    def test_no_cell_ends_worse_than_it_began(self, weight):
        # Arrange
        light = noise()
        view = scene(light)
        drawn = ordered(light)

        # Act
        refined = dots.refine(drawn, view, weight=weight)

        # Assert
        before = dots.look_error(drawn, view, weight=weight)
        after = dots.look_error(refined, view, weight=weight)
        assert (after <= before * 1.02 + 1e-6).all()
        assert after.sum() < before.sum()

    def test_the_weight_holds_dots_to_the_colour_under_them(self):
        # Arrange
        light = ramp()
        drawn = ordered(light)
        view = scene(light)

        # Act
        held = dots.refine(drawn, view, weight=100.0)

        # Assert
        nearest = np.abs(np.cbrt(light[..., :1]) - np.cbrt(INKS[:, 0])).argmin(axis=-1)
        assert np.array_equal(picture_of(held), GREYS[nearest].astype(np.uint8))

    def test_a_flat_ink_stays_as_it_is(self):
        # Arrange
        light = np.broadcast_to(INKS[2], (ROWS * SIDE, COLUMNS * SIDE, 3))
        drawn = np.full((CELLS, SIDE, SIDE), 2, dtype=np.uint8)

        # Act
        refined = dots.refine(drawn, scene(light), weight=WEIGHT)

        # Assert
        assert np.array_equal(refined, drawn)

    def test_the_tiles_given_are_left_alone(self):
        # Arrange
        light = ramp()
        drawn = ordered(light)
        kept = drawn.copy()

        # Act
        dots.refine(drawn, scene(light), weight=WEIGHT)

        # Assert
        assert np.array_equal(drawn, kept)


class TestSharedTiles:
    def test_a_shared_tile_serves_every_cell_that_draws_it(self):
        # Arrange
        light = ramp()
        owner = np.arange(CELLS) % COLUMNS
        view = scene(light, owner)
        drawn = ordered(light)[:COLUMNS]

        # Act
        refined = dots.refine(drawn, view, weight=0.0)

        # Assert
        assert refined.shape == (COLUMNS, SIDE, SIDE)
        assert seen_error(refined[owner], light) < seen_error(drawn[owner], light)

    def test_a_tile_no_cell_draws_is_refused(self):
        # Arrange
        view = scene(ramp(), np.zeros(CELLS, dtype=np.intp))
        drawn = np.zeros((2, SIDE, SIDE), dtype=np.uint8)

        # Act
        with pytest.raises(ValueError) as refused:
            dots.refine(drawn, view, weight=WEIGHT)

        # Assert
        assert str(refused.value) == "2 tiles are owned by the cells of 1"

    def test_cells_described_unevenly_are_refused(self):
        # Arrange
        rows = np.zeros(2, dtype=np.intp)

        # Act
        with pytest.raises(ValueError) as refused:
            dots.cells(ramp(), side=SIDE, rows=rows, columns=rows, owner=rows, inks=INKS[None])

        # Assert
        assert str(refused.value) == "2 rows, 2 columns, 2 owners, 1 inks"


class TestLookError:
    def test_a_perfect_drawing_scores_nothing(self):
        # Arrange
        light = np.broadcast_to(INKS[1], (ROWS * SIDE, COLUMNS * SIDE, 3))
        drawn = np.ones((CELLS, SIDE, SIDE), dtype=np.uint8)

        # Act
        score = dots.look_error(drawn, scene(light), weight=1.0)

        # Assert
        assert score == pytest.approx(np.zeros(CELLS), abs=1e-9)
