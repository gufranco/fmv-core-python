import numpy as np

from fmvcore import font, lettering


class TestALineOfText:
    def test_each_character_takes_one_cell(self):
        # Arrange
        text = "HI"

        # Act
        ink = lettering.line(text)

        # Assert
        assert ink.shape == (8, 16)
        assert np.array_equal(ink[:, 8:], np.array(font.ink("I"), dtype=bool))

    def test_no_text_has_no_width(self):
        # Arrange
        text = ""

        # Act
        ink = lettering.line(text)

        # Assert
        assert ink.shape == (8, 0)


class TestTheEdge:
    def test_one_pixel_goes_round_the_ink_and_never_on_it(self):
        # Arrange
        ink = np.zeros((5, 5), dtype=bool)
        ink[2, 2] = True

        # Act
        around = lettering.edge(ink)

        # Assert
        assert np.array_equal(around[1:4, 1:4], ~ink[1:4, 1:4])
        assert around.sum() == 8

    def test_ink_at_a_border_keeps_the_shape_of_the_canvas(self):
        # Arrange
        ink = np.zeros((3, 4), dtype=bool)
        ink[0, 0] = True

        # Act
        around = lettering.edge(ink)

        # Assert
        assert around.tolist() == [
            [False, True, False, False],
            [True, True, False, False],
            [False, False, False, False],
        ]
