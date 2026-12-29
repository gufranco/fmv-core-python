from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import pytest

import fmvcore
from fmvcore import ffmpeg, stages, traits

SYNTHETIC = Path(fmvcore.__file__).parents[1] / "fixtures" / "synthetic.mp4"
BAR = 40
CEILING = 200
WOVEN = (
    "color=black:size=320x240:rate=50:duration=2,format=yuv420p,"
    "geq=lum='if(lt(mod(X+12*N,80),40),235,16)':cb=128:cr=128,"
    "tinterlace=interleave_top,setfield=tff"
)


def encoded(path: Path, chain: str, *options: str) -> Path:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", chain, *options, str(path)],
        check=True,
    )
    return path


def pictures(path: Path, chain: list[str], shape: tuple[int, int, int]) -> list[np.ndarray]:
    command = ffmpeg.frame_command(
        path, start=0.0, duration=None, stages=[*chain, *stages.to_rgb()]
    )
    return list(ffmpeg.stream_frames(command, path=path, shape=shape, max_frames=CEILING))


def combing(frame: np.ndarray) -> float:
    light = frame.astype(float).mean(axis=2)
    return float(abs(light[1:-1] - (light[:-2] + light[2:]) / 2).mean())


class TestTheOpeningStages:
    def test_a_plain_source_needs_none(self):
        # Arrange
        plain = traits.PLAIN

        # Act
        chain = plain.opening()

        # Assert
        assert chain == []

    def test_the_colours_are_named_first_and_the_bars_cut_last(self):
        # Arrange
        found = traits.Traits(
            bars=(320, 160, 0, BAR), interlaced=True, matrix=("setparams=colorspace=bt709",)
        )

        # Act
        chain = found.opening()

        # Assert
        assert chain == ["setparams=colorspace=bt709", stages.DEINTERLACE, "crop=320:160:0:40"]


@pytest.mark.ffmpeg
class TestTheTraitsOfASource:
    def test_a_plain_source_has_nothing_to_correct(self):
        # Arrange
        path = SYNTHETIC

        # Act
        found = traits.traits_of(path, start=0.0, duration=2.0)

        # Assert
        assert (found.bars, found.interlaced, found.pixel_aspect) == (None, False, 1.0)

    def test_bars_and_pixel_shape_are_read_from_the_file(self, tmp_path):
        # Arrange
        chain = f"testsrc2=size=320x160:rate=30:duration=2,pad=320:240:0:{BAR}:black,setsar=8/7"
        path = encoded(tmp_path / "wide.mp4", chain, "-pix_fmt", "yuv420p")

        # Act
        found = traits.traits_of(path, start=0.0, duration=2.0)

        # Assert
        assert found.bars == (320, 160, 0, BAR)
        assert found.pixel_aspect == pytest.approx(8 / 7)

    def test_an_interlaced_source_loses_its_combing(self, tmp_path):
        # Arrange
        woven = ("-flags", "+ildct+ilme", "-c:v", "mpeg4", "-q:v", "2")
        path = encoded(tmp_path / "fields.mp4", WOVEN, *woven)
        combed = pictures(path, [], (240, 320, 3))

        # Act
        found = traits.traits_of(path, start=0.0, duration=2.0)
        joined = pictures(path, found.opening(), (240, 320, 3))

        # Assert
        assert found.interlaced is True
        assert combing(joined[10]) < combing(combed[10]) / 4


@pytest.mark.ffmpeg
class TestFillingARaster:
    @pytest.mark.parametrize(
        ("shape", "kept"),
        [(1.0, (240, 320)), (8 / 7, (210, 320)), (0.5, (240, 160))],
        ids=["the same shape", "a wider picture", "a narrower picture"],
    )
    def test_the_source_loses_only_what_the_shape_leaves_over(self, tmp_path, shape, kept):
        # Arrange
        ramp = "nullsrc=size=320x240:rate=1:duration=1,format=gray,geq=lum='{}'"
        down = encoded(tmp_path / "down.mkv", ramp.format("Y"), "-c:v", "ffv1")
        across = encoded(tmp_path / "across.mkv", ramp.format("X*255/319"), "-c:v", "ffv1")
        chain = stages.filled(64, 48, scaler="area", shape=shape)

        # Act
        tall = pictures(down, chain, (48, 64, 3))[0][:, 32, 0].astype(float)
        wide = pictures(across, chain, (48, 64, 3))[0][24, :, 0].astype(float)

        # Assert
        assert (tall[-1] - tall[0]) * 48 / 47 == pytest.approx(kept[0], abs=6)
        assert (wide[-1] - wide[0]) * 64 / 63 * 319 / 255 == pytest.approx(kept[1], abs=6)
