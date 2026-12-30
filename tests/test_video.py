import json
import subprocess
from dataclasses import replace
from fractions import Fraction

import numpy as np
import pytest

from fmvcore import video

pytestmark = pytest.mark.ffmpeg

NTSC_FIELDS = Fraction(3_579_545, 262 * 228)
NEO_GEO_FIELDS = Fraction(6_000_000, 384 * 264)
MASTER_SYSTEM = video.Picture(width=256, height=192, rate=NTSC_FIELDS)
NEO_GEO = video.Picture(width=320, height=224, rate=NEO_GEO_FIELDS)
SMALL = video.Picture(width=32, height=24, rate=NTSC_FIELDS)
FRAMES = 6
SEED = 20261102


def console_frames(picture, count=FRAMES):
    generator = np.random.default_rng(SEED)
    levels = np.array([0, 85, 170, 255], dtype=np.uint8)
    cells = generator.integers(0, len(levels), size=(count, picture.height, picture.width, 3))
    return list(levels[cells])


def encode(path, picture, frames):
    command = video.writer_command(path, picture)
    subprocess.run(command, input=np.stack(frames).tobytes(), check=True)


class TestEnlargement:
    def test_a_master_system_picture_takes_eight_times(self):
        # Arrange
        picture = MASTER_SYSTEM

        # Act
        factor = video.enlargement(picture)

        # Assert
        assert factor == 8

    def test_a_neo_geo_picture_takes_the_largest_even_factor_level_five_one_holds(self):
        # Arrange
        picture = NEO_GEO

        # Act
        factor = video.enlargement(picture)

        # Assert
        assert factor == 6

    def test_a_picture_too_large_for_the_level_is_refused(self):
        # Arrange
        picture = video.Picture(width=8192, height=8192, rate=NTSC_FIELDS)

        # Act
        with pytest.raises(ValueError) as refused:
            video.enlargement(picture)

        # Assert
        assert "level 5.1" in str(refused.value)


class TestNearLosslessVideo:
    def test_the_decoded_frames_stay_within_five_levels(self, tmp_path):
        # Arrange
        path = tmp_path / "preview.mp4"
        frames = console_frames(SMALL)
        encode(path, SMALL, frames)

        # Act
        checked = video.check(path, SMALL, frames)

        # Assert
        assert checked is None

    def test_random_colours_at_the_neo_geo_enlargement_stay_within_seven_levels(self, tmp_path):
        # Arrange
        path = tmp_path / "neo.mp4"
        generator = np.random.default_rng(SEED)
        frames = list(generator.integers(0, 256, size=(2, 224, 320, 3), dtype=np.uint8))
        picture = replace(NEO_GEO, most_drift=7)
        encode(path, picture, frames)

        # Act
        checked = video.check(path, picture, frames)

        # Assert
        assert checked is None

    def test_a_crf_encode_is_refused(self, tmp_path):
        # Arrange
        path = tmp_path / "blurred.mp4"
        frames = console_frames(SMALL)
        command = video.writer_command(path, SMALL)
        blurred = [*command[: command.index("-vf")], "-c:v", "libx264", "-crf", "30", str(path)]
        subprocess.run(blurred, input=np.stack(frames).tobytes(), check=True)

        # Act
        with pytest.raises(ValueError) as refused:
            video.check(path, SMALL, frames)

        # Assert
        assert "every player opens" in str(refused.value)

    def test_frames_that_drift_are_refused(self, tmp_path):
        # Arrange
        path = tmp_path / "preview.mp4"
        frames = console_frames(SMALL)
        encode(path, SMALL, frames)
        moved = [255 - frame for frame in frames]

        # Act
        with pytest.raises(ValueError) as refused:
            video.check(path, SMALL, moved)

        # Assert
        assert "drifts" in str(refused.value)

    def test_a_file_with_no_picture_is_refused(self, tmp_path):
        # Arrange
        path = tmp_path / "silent.mp4"
        command = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc", "-t", "0.1", str(path)]
        subprocess.run(command, check=True)

        # Act
        with pytest.raises(ValueError) as refused:
            video.check(path, SMALL, [])

        # Assert
        assert "'level': None" in str(refused.value)


class TestLosslessVideo:
    def test_a_matroska_file_is_lossless_at_the_console_size(self, tmp_path):
        # Arrange
        path = tmp_path / "preview.mkv"

        # Act
        command = video.writer_command(path, SMALL)

        # Assert
        assert command[-len(video.LOSSLESS) - 1 : -1] == list(video.LOSSLESS)

    def test_a_lossless_file_needs_no_check(self, tmp_path):
        # Arrange
        path = tmp_path / "preview.mkv"

        # Act
        checked = video.check(path, SMALL, [])

        # Assert
        assert checked is None


def tone(seconds, rate, channels):
    at = np.arange(int(seconds * rate)) / rate
    wave = np.round(12_000 * np.sin(2 * np.pi * 440 * at)).astype(np.int16)
    return wave if channels == 1 else np.repeat(wave[:, None], channels, axis=1)


def sound_of(path):
    command = ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries"]
    shown = "stream=codec_name,sample_rate,channels"
    done = subprocess.run(
        [*command, shown, "-of", "json", str(path)], capture_output=True, check=True
    )
    return json.loads(done.stdout)["streams"]


def heard(path):
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-f", "s16le", "-"]
    raw = subprocess.run(command, capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2")


class TestAStillImageOrAFilm:
    @pytest.mark.parametrize("name", ["a.png", "a.JPG", "a.jpeg", "a.webp", "a.bmp", "a.tiff"])
    def test_a_known_image_is_a_still(self, tmp_path, name):
        # Arrange
        path = tmp_path / name

        # Act
        still = video.is_still(path)

        # Assert
        assert still is True

    @pytest.mark.parametrize("name", ["a.gif", "a.mp4", "a.mkv", "a.mov", "a"])
    def test_anything_else_is_a_film(self, tmp_path, name):
        # Arrange
        path = tmp_path / name

        # Act
        still = video.is_still(path)

        # Assert
        assert still is False


class TestAPreviewWithSound:
    @pytest.mark.parametrize(
        ("name", "codec", "channels"),
        [("a.mp4", "aac", 1), ("a.mp4", "aac", 2), ("a.mkv", "flac", 1)],
    )
    def test_the_track_is_added_beside_the_picture(self, tmp_path, name, codec, channels):
        # Arrange
        path = tmp_path / name
        frames = console_frames(SMALL, count=30)
        encode(path, SMALL, frames)
        samples = tone(0.5, 7_800, channels)

        # Act
        video.add_sound(path, samples, rate=7_800)

        # Assert
        assert sound_of(path) == [
            {"codec_name": codec, "sample_rate": "48000", "channels": channels}
        ]
        assert np.abs(heard(path)[4_800:19_200]).max() == pytest.approx(12_000, rel=0.1)
        video.check(path, SMALL, frames)
        assert list(tmp_path.iterdir()) == [path]

    @pytest.mark.parametrize("shape", [(0,), (100, 3)])
    def test_samples_no_film_can_carry_are_refused(self, tmp_path, shape):
        # Arrange
        path = tmp_path / "a.mp4"

        # Act
        with pytest.raises(ValueError) as refused:
            video.add_sound(path, np.zeros(shape, dtype=np.int16), rate=7_800)

        # Assert
        assert str(refused.value) == (
            f"a preview's sound is mono or stereo samples, got the shape {shape}"
        )

    def test_a_failed_mux_leaves_no_part_file(self, tmp_path):
        # Arrange
        path = tmp_path / "a.mp4"
        path.write_bytes(b"not a film")

        # Act
        with pytest.raises(subprocess.CalledProcessError):
            video.add_sound(path, tone(0.1, 7_800, 1), rate=7_800)

        # Assert
        assert list(tmp_path.iterdir()) == [path]
