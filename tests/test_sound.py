from __future__ import annotations

import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from fmvcore import sound
from fmvcore.testing import seeded

FAKE = seeded()
TONE_HZ = 1000
FILM_SECONDS = 4.0
LATE_SECONDS = 0.5
CHIP_RATE = Fraction(8_000_000, 144) * 6606 / 65536
ODD_RATE = Fraction(8_000_000, 144) * 21823 / 65536


def tone_film(path: Path, *, late: float = 0.0, sound_filter: str = "anull") -> Path:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            f"color=size=64x64:rate=24:duration={FILM_SECONDS}",
            "-itsoffset",
            f"{late}",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency={TONE_HZ}:sample_rate=44100:duration={FILM_SECONDS - late}",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-af",
            sound_filter,
            "-c:v",
            "ffv1",
            "-c:a",
            "pcm_s16le",
            str(path),
        ],
        check=True,
    )
    return path


@pytest.fixture(scope="module")
def film(tmp_path_factory) -> Path:
    return tone_film(tmp_path_factory.mktemp("sound") / "film.mkv")


def noise_against_the_tone(samples: np.ndarray, rate: float) -> float:
    inside = slice(1000, samples.size - 1000)
    phase = 2.0 * np.pi * TONE_HZ * np.arange(samples.size) / rate
    basis = np.stack([np.sin(phase), np.cos(phase)], axis=1)[inside]
    heard = samples[inside].astype(np.float64)
    fitted, *_ = np.linalg.lstsq(basis, heard, rcond=None)
    left = heard - basis @ fitted
    return float(10.0 * np.log10((heard**2).mean() / (left**2).mean()))


@pytest.mark.ffmpeg
class TestReadingSound:
    @pytest.mark.parametrize("rate", [CHIP_RATE, ODD_RATE, Fraction(22050)])
    def test_the_length_follows_the_exact_rate(self, film, rate):
        # Arrange
        wanted = float(rate) * FILM_SECONDS

        # Act
        samples = sound.decode(film, start=0.0, duration=None, rate=rate)

        # Assert
        assert samples.size == pytest.approx(wanted, abs=2)

    @pytest.mark.parametrize("rate", [CHIP_RATE, ODD_RATE])
    def test_a_tone_keeps_its_pitch_at_a_fractional_rate(self, film, rate):
        # Arrange
        clean = 60.0

        # Act
        samples = sound.decode(film, start=0.0, duration=None, rate=rate)

        # Assert
        assert noise_against_the_tone(samples, float(rate)) > clean

    def test_a_track_that_starts_late_stays_late(self, tmp_path):
        # Arrange
        film = tone_film(tmp_path / "late.mkv", late=LATE_SECONDS)

        # Act
        samples = sound.decode(film, start=0.0, duration=None, rate=8000)

        # Assert
        assert np.flatnonzero(np.abs(samples) > 0.01)[0] == pytest.approx(4000, abs=16)

    def test_a_window_reads_only_its_seconds(self, film):
        # Arrange
        window = {"start": 1.0, "duration": 0.5}

        # Act
        samples = sound.decode(film, rate=8000, **window)

        # Assert
        assert samples.size == pytest.approx(4000, abs=2)

    def test_channels_come_back_side_by_side(self, tmp_path):
        # Arrange
        film = tone_film(tmp_path / "left.mkv", sound_filter="pan=stereo|c0=c0|c1=0*c0")

        # Act
        samples = sound.decode(film, start=0.0, duration=1.0, rate=8000, channels=2)

        # Assert
        assert samples.shape[1] == 2
        assert np.abs(samples[:, 0]).max() > 0.1
        assert np.abs(samples[:, 1]).max() < 0.001

    def test_a_file_with_no_sound_is_named(self, tmp_path):
        # Arrange
        path = tmp_path / FAKE.file_name(extension="mkv")
        path.write_bytes(b"")

        # Act
        with pytest.raises(RuntimeError, match="failed reading the sound") as raised:
            sound.decode(path, start=0.0, duration=None, rate=8000)

        # Assert
        assert path.name in str(raised.value)


class TestRefusals:
    @pytest.mark.parametrize("rate", [0, 999, 96_001, float("nan")])
    def test_a_rate_outside_the_range_is_refused(self, rate):
        # Arrange
        path = Path(FAKE.file_name(extension="mp4"))

        # Act
        with pytest.raises(ValueError, match="sample rate") as raised:
            sound.decode(path, start=0.0, duration=None, rate=rate)

        # Assert
        assert "1000 to 96000 Hz" in str(raised.value)

    def test_no_channels_is_refused(self):
        # Arrange
        path = Path(FAKE.file_name(extension="mp4"))

        # Act
        with pytest.raises(ValueError, match="at least one channel") as raised:
            sound.decode(path, start=0.0, duration=None, rate=8000, channels=0)

        # Assert
        assert "got 0" in str(raised.value)


class TestTheExactRate:
    @pytest.mark.parametrize("rate", [Fraction(22050), Fraction(48000), CHIP_RATE, ODD_RATE])
    def test_the_claimed_rates_stand_in_the_exact_ratio(self, rate):
        # Arrange
        longest_film = 180 * 60

        # Act
        claimed, wanted = (int(stage.partition("=")[2]) for stage in sound.exact_stages(rate)[1:])

        # Assert
        drift = abs(wanted / claimed * 96_000 / float(rate) - 1.0) * longest_film
        assert drift < 0.001
        assert 96_000 <= claimed <= 192_000
