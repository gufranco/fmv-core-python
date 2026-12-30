from pathlib import Path

import pytest

from fmvcore import ffmpeg, request
from fmvcore.testing import seeded
from fmvcore.traits import PLAIN, Traits

FAKE = seeded()


class TestTheFiles:
    def test_files_that_exist_are_accepted(self, tmp_path):
        # Arrange
        film, words = tmp_path / "a.mp4", tmp_path / "a.srt"
        film.touch()
        words.touch()

        # Act
        accepted = request.check_files(film, words)

        # Assert
        assert accepted is None

    @pytest.mark.parametrize(
        ("source", "subtitles", "said"),
        [
            ("none.mp4", None, "source not found: {at}/none.mp4"),
            ("folder", None, "source is not a file: {at}/folder"),
            ("film.mp4", "none.srt", "subtitle file not found: {at}/none.srt"),
        ],
    )
    def test_a_file_that_cannot_be_used_is_named(self, tmp_path, source, subtitles, said):
        # Arrange
        (tmp_path / "folder").mkdir()
        (tmp_path / "film.mp4").touch()
        words = None if subtitles is None else tmp_path / subtitles

        # Act
        with pytest.raises(request.BadRequestError) as refused:
            request.check_files(tmp_path / source, words)

        # Assert
        assert str(refused.value) == said.format(at=tmp_path)


@pytest.mark.ffmpeg
class TestReadingTheFilm:
    def test_a_film_is_probed(self):
        # Arrange
        film = next((Path(__file__).parents[1] / "fixtures").glob("*.mp4"))

        # Act
        info = request.probed(film)

        # Assert
        assert info == ffmpeg.probe(film)

    def test_a_file_that_is_no_film_is_refused_in_one_line(self, tmp_path):
        # Arrange
        path = tmp_path / "notes.txt"
        path.write_text(FAKE.sentence())

        # Act
        with pytest.raises(request.BadRequestError) as refused:
            request.probed(path)

        # Assert
        assert str(refused.value).startswith(f"cannot read {path} as a film: ")
        assert "\n" not in str(refused.value)


class TestTheSpan:
    def test_the_whole_film_runs_from_the_start_to_its_end(self):
        # Arrange
        length = 90.0

        # Act
        span = request.span_of(length, start=30.0, duration=None)

        # Assert
        assert span == request.Span(30.0, 60.0)

    def test_a_length_inside_the_film_is_kept(self):
        # Arrange
        length = 90.0

        # Act
        span = request.span_of(length, start=30.0, duration=10.0)

        # Assert
        assert span == request.Span(30.0, 10.0)

    def test_a_length_past_the_end_stops_at_the_end_and_says_so(self):
        # Arrange
        length = 90.0

        # Act
        span = request.span_of(length, start=30.0, duration=100.0)

        # Assert
        assert span == request.Span(
            30.0, 60.0, "the film ends at 90.0 s, so this bakes 60.0 seconds, not 100"
        )

    @pytest.mark.parametrize("start", [90.0, 120.0])
    def test_a_start_past_the_end_is_refused(self, start):
        # Arrange
        length = 90.0

        # Act
        with pytest.raises(request.BadRequestError) as refused:
            request.span_of(length, start=start, duration=None)

        # Assert
        assert str(refused.value) == (
            f"--start {start:g} is past the end of the film, which lasts 90.0 seconds"
        )


class TestTheOutput:
    def test_it_takes_the_films_name_inside_the_build_folder(self):
        # Arrange
        source = Path("films") / "my film.mkv"

        # Act
        chosen = request.output_path(None, build_dir=Path("build"), source=source, suffix=".neo")

        # Assert
        assert chosen == Path("build") / "my film.neo"

    def test_a_path_that_was_asked_for_is_kept(self):
        # Arrange
        asked = Path("elsewhere.neo")

        # Act
        chosen = request.output_path(
            asked, build_dir=Path("build"), source=Path("a.mkv"), suffix=".neo"
        )

        # Assert
        assert chosen == asked


class TestWhatIsAnnounced:
    def test_a_plain_film_has_nothing_to_announce(self):
        # Arrange
        traits = PLAIN

        # Act
        said = request.announcements(traits, sidecar=None, split_cues=0)

        # Assert
        assert said == []

    def test_each_thing_done_to_the_film_takes_one_line(self):
        # Arrange
        traits = Traits(bars=(640, 360, 0, 60), interlaced=True)

        # Act
        said = request.announcements(traits, sidecar=Path("films/a.srt"), split_cues=3)

        # Assert
        assert said == [
            "cropped black bars: keeping 640x360 at 0,60",
            "the film is interlaced, so it is deinterlaced first",
            "subtitles from a.srt",
            "3 long subtitle(s) split so that no word is cut",
        ]


class TestTheSummary:
    def test_the_lines_come_in_one_order(self, capsys):
        # Arrange
        facts = request.Facts(
            film="a.mkv",
            span=request.Span(90.0, 65.0),
            size=(320, 224),
            fps=59.1856,
            settings="quality q17, denoise 0, dither 1",
            sound_hz=55555.5,
            blurred_error=0.01234,
            room="41.0 of 128 MiB",
            wrote=(Path("build/a.neo"),),
        )

        # Act
        request.say(request.summary(facts))

        # Assert
        assert capsys.readouterr().out.splitlines() == [
            "film       a.mkv, 1:30 to 2:35",
            "picture    320x224 at 59.19 frames a second",
            "settings   quality q17, denoise 0, dither 1",
            "sound      55556 samples a second",
            "error      0.01234 blurred",
            "cartridge  41.0 of 128 MiB",
            "wrote      build/a.neo",
        ]

    def test_a_silent_film_says_none(self):
        # Arrange
        facts = request.Facts("a", request.Span(0.0, 1.0), (8, 8), 1.0, "", None, 0.0, "")

        # Act
        lines = request.summary(facts)

        # Assert
        assert lines[3] == "sound      none"
