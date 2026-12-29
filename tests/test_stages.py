from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import pytest

from fmvcore import colour, ffmpeg, fixture, stages

BANDS = ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255), (128, 128, 128), (0, 0, 0))
RAMP = tuple((level, level, level) for level in range(12))
BAND_PX = 16
SCALER = "lanczos"
WOVEN = "tinterlace=mode=interleave_top:flags=vlpf,setfield=tff"
CEILING = 100
TAGGED = "colorspace=bt709"
UNNAMED = "colorspace=unknown:color_primaries=unknown:color_trc=unknown"


def info(width: int, height: int, matrix: str | None = None) -> ffmpeg.SourceInfo:
    return ffmpeg.SourceInfo(width=width, height=height, fps=24.0, duration=1.0, matrix=matrix)


def banded(colours: tuple[tuple[int, int, int], ...], width: int, height: int) -> bytes:
    columns = np.arange(width) * len(colours) // width
    picture = np.broadcast_to(np.array(colours, np.uint8)[columns], (height, width, 3))
    return picture.tobytes()


def filmed(path: Path, size: tuple[int, int], *, matrix: str, named: str) -> Path:
    width, height = size
    reader = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-i", "-"]
    chain = (
        f"scale=out_color_matrix={matrix}:out_range=tv:flags=accurate_rnd+full_chroma_int,"
        f"format=yuv420p,setparams={named}"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *reader, "-vf", chain, "-c:v", "libx264", "-qp", "1", path],
        input=banded(BANDS, width, height),
        check=True,
    )
    return path


def first_picture(path: Path, chain: list[str], shape: tuple[int, int, int]) -> np.ndarray:
    command = ffmpeg.frame_command(path, start=0.0, duration=None, stages=chain)
    decoded = ffmpeg.stream_frames(command, path=path, shape=shape, max_frames=CEILING)
    return next(iter(list(decoded)))


def seen_bands(path: Path) -> np.ndarray:
    size = BAND_PX * len(BANDS)
    chain = [
        *stages.named_matrix(ffmpeg.probe(path)),
        stages.scaled(size, BAND_PX, scaler=SCALER),
        *stages.to_rgb(),
    ]
    shown = first_picture(path, chain, (BAND_PX, size, 3))
    return shown[BAND_PX // 2, BAND_PX // 2 :: BAND_PX].astype(int)


class TestNamingTheMatrix:
    @pytest.mark.parametrize("size", [(1280, 534), (1920, 1080), (720, 1280), (960, 720)])
    def test_an_untagged_hd_film_is_read_as_bt709(self, size):
        # Arrange
        source = info(*size)

        # Act
        named = stages.named_matrix(source)

        # Assert
        assert named == ["setparams=colorspace=bt709"]

    @pytest.mark.parametrize("size", [(320, 240), (720, 480), (720, 576), (854, 480)])
    def test_an_untagged_sd_film_is_left_alone(self, size):
        # Arrange
        source = info(*size)

        # Act
        named = stages.named_matrix(source)

        # Assert
        assert named == []

    def test_a_tagged_film_keeps_its_own_matrix(self):
        # Arrange
        source = info(1920, 1080, matrix="bt470bg")

        # Act
        named = stages.named_matrix(source)

        # Assert
        assert named == []


class TestScaling:
    def test_an_unknown_scaler_is_refused(self):
        # Arrange
        scaler = "nearest"

        # Act
        with pytest.raises(ValueError) as refused:
            stages.scaled(8, 8, scaler=scaler)

        # Assert
        assert str(refused.value).startswith("scaler 'nearest' is not one of ")


@pytest.mark.ffmpeg
class TestColoursOnTheWayIn:
    @pytest.mark.parametrize(
        ("size", "matrix", "named"),
        [
            ((1280, 720), "bt709", UNNAMED),
            ((1280, 720), "bt709", TAGGED),
            ((640, 480), "bt601", UNNAMED),
        ],
    )
    def test_known_colours_come_back_as_they_went_in(self, tmp_path, size, matrix, named):
        # Arrange
        film = filmed(tmp_path / "bands.mp4", size, matrix=matrix, named=named)

        # Act
        seen = seen_bands(film)

        # Assert
        assert np.abs(seen - np.array(BANDS)).max() <= 1

    def test_only_near_black_is_settled_to_black(self, tmp_path):
        # Arrange
        film = tmp_path / "ramp.mkv"
        width = len(RAMP) * BAND_PX
        reader = ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{BAND_PX}", "-i", "-"]
        writer = ["-c:v", "ffv1", "-pix_fmt", "gbrp", film]
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", *reader, *writer],
            input=banded(RAMP, width, BAND_PX),
            check=True,
        )

        # Act
        shown = first_picture(film, ["format=gbrp", stages.settled_black()], (BAND_PX, width, 3))

        # Assert
        assert shown[0, ::BAND_PX, 0].tolist() == [0, 0, 0, 0, 0, 0, 6, 7, 8, 9, 10, 11]


@pytest.mark.ffmpeg
class TestDeinterlacing:
    def test_a_woven_film_comes_back_closer_to_the_original(self):
        # Arrange
        shape = (fixture.HEIGHT, fixture.WIDTH, 3)

        # Act
        errors = [woven_error(shape, repair) for repair in ([], [stages.DEINTERLACE])]

        # Assert
        assert errors[1] < 0.8 * errors[0]


def woven_error(shape: tuple[int, int, int], repair: list[str]) -> float:
    whole = decoded(["null"], shape)[::2]
    seen = decoded([WOVEN, *repair], shape)
    count = min(len(whole), len(seen))
    return colour.oklab_error(seen[1 : count - 1], whole[1 : count - 1])


def decoded(chain: list[str], shape: tuple[int, int, int]) -> np.ndarray:
    command = ffmpeg.frame_command(fixture.FIXTURE, start=0.0, duration=None, stages=chain)
    return np.stack(
        list(ffmpeg.stream_frames(command, path=fixture.FIXTURE, shape=shape, max_frames=CEILING))
    )
