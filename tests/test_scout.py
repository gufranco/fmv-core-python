import argparse

import pytest

from fmvcore import scout

ROOM = scout.Room(unit="banks", size=100.0, most=4.0)


def ranked(probes, duration=20.0):
    return scout.rank(probes, ROOM, begin=0.0, end=60.0, duration=duration, stride=10.0)


class TestWhereWindowsStart:
    def test_they_step_by_the_stride_while_a_whole_window_fits(self):
        # Arrange
        film = {"begin": 5.0, "end": 60.0, "span": 20.0, "stride": 15.0}

        # Act
        found = scout.starts(**film)

        # Assert
        assert found == [5.0, 20.0, 35.0]

    def test_a_window_longer_than_the_film_starts_nowhere(self):
        # Arrange
        film = {"begin": 0.0, "end": 10.0, "span": 40.0, "stride": 5.0}

        # Act
        found = scout.starts(**film)

        # Assert
        assert found == []

    def test_a_stride_that_never_moves_is_refused(self):
        # Arrange
        film = {"begin": 0.0, "end": 10.0, "span": 4.0, "stride": 0.0}

        # Act
        with pytest.raises(ValueError) as refused:
            scout.starts(**film)

        # Assert
        assert str(refused.value) == "a window and its stride must be positive, got 4 and 0"


class TestScanning:
    def test_each_start_is_probed_and_empty_probes_are_left_out(self):
        # Arrange
        def probe(start):
            return None if start == 10.0 else scout.Probe(start, 0.1, start)

        # Act
        found = scout.scan(probe, begin=0.0, end=21.0, span=1.0, stride=10.0)

        # Assert
        assert [taken.start for taken in found] == [0.0, 20.0]


class TestRanking:
    def test_the_cheapest_window_comes_first_with_its_share_of_the_cartridge(self):
        # Arrange
        probes = [scout.Probe(at, at / 100, 60.0 - at) for at in range(0, 60, 10)]

        # Act
        found = ranked(probes)

        # Assert
        assert found[0] == scout.Window(40.0, 20.0, pytest.approx(0.45), 3.0, fits=True)
        assert [window.fits for window in found] == [True, False, False, False, False]

    def test_a_window_with_no_sample_is_left_out(self):
        # Arrange
        probes = [scout.Probe(50.0, 0.1, 10.0)]

        # Act
        found = ranked(probes)

        # Assert
        assert [window.start for window in found] == [40.0]


class TestTheReport:
    def test_it_lists_the_cheapest_and_names_the_best_picture(self):
        # Arrange
        found = ranked([scout.Probe(at, at / 100, 60.0 - at) for at in range(0, 60, 10)])

        # Act
        lines = scout.report(found, ROOM, top=2)

        # Assert
        assert lines == [
            "cheapest 2 of 5 windows:",
            "       0:40  error 0.45000, 3.0 of 4 banks",
            "       0:30  error 0.35000, 5.0 of 4 banks  (over)",
            "best picture at 0:00: error 0.05000, 11.0 of 4 banks",
            "These are estimates from samples. Bake the window to get the real figure.",
        ]

    def test_no_window_is_said_in_words(self):
        # Arrange
        found = []

        # Act
        lines = scout.report(found, ROOM, top=2)

        # Assert
        assert lines == ["no window of that length fits inside the film"]


class TestTheFlags:
    def test_the_defaults_scan_the_whole_film_for_forty_seconds(self):
        # Arrange
        parser = argparse.ArgumentParser()
        scout.add_flags(parser)

        # Act
        args = parser.parse_args([])

        # Assert
        assert vars(args) == {
            "duration": 40.0,
            "begin": 0.0,
            "end": None,
            "probe": 1.5,
            "stride": 15.0,
            "top": 10,
        }
