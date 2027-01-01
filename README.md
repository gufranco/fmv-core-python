<div align="center">

# fmv-core-python

<strong>The baker and measurement code shared by<br>
the full-motion video players of one family.</strong>

English | [日本語](README.ja.md) | [简体中文](README.zh-Hans.md) | [繁體中文 (香港)](README.zh-HK.md)

[![ci](https://img.shields.io/github/actions/workflow/status/gufranco/fmv-core-python/ci.yml?branch=main&style=flat-square&label=ci)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/gufranco/fmv-core-python?style=flat-square&label=release)](https://github.com/gufranco/fmv-core-python/releases/latest)
[![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/gufranco/fmv-core-python?style=flat-square&label=license)](LICENSE)

</div>

<p align="center">
  <a href="#try-it"><strong>Try it</strong></a> |
  <a href="#what-it-holds"><strong>What it holds</strong></a> |
  <a href="#how-a-player-uses-it"><strong>How a player uses it</strong></a> |
  <a href="#working-on-it"><strong>Working on it</strong></a>
</p>

---

Two players put film on consoles that were never meant to show it:
[neogeo-media-player](https://github.com/gufranco/neogeo-media-player) on the
Neo Geo, and [smsgg-media-player](https://github.com/gufranco/smsgg-media-player)
on the Sega Master System and the Game Gear. Each bakes a film offline into data
its console can replay. Every part of that bake that the hardware does not force
lives here once. The family's rules, and what belongs in the core or in a player,
are in [FAMILY.md](FAMILY.md).

## Try it

It needs [uv](https://docs.astral.sh/uv/), and `ffmpeg` with `ffprobe` on the path.

```bash
git clone https://github.com/gufranco/fmv-core-python.git
cd fmv-core-python
uv run python - <<'PY'
from pathlib import Path

import numpy as np
from fmvcore import colour, ffmpeg, traits

film = Path("fixtures/synthetic.mp4")
info = ffmpeg.probe(film)
print(info.width, info.height, info.fps, info.duration)
print(traits.traits_of(film, start=0.0, duration=2.0))

grey = np.full((1, 64, 64, 3), 188, dtype=np.uint8)
dots = np.zeros_like(grey)
dots[:, ::2, ::2] = dots[:, 1::2, 1::2] = 255
print(f"{colour.oklab_error(dots, grey):.3f} {colour.blurred_error(dots, grey):.3f}")
PY
```

It prints:

```text
256 192 12.0 2.0
Traits(bars=None, interlaced=False, pixel_aspect=1.0, matrix=())
0.500 0.002
```

The last line compares a black and white checkerboard with a flat grey. Pixel by
pixel they are far apart, 0.500. Blurred on linear light, as an eye blurs small
dots, they are nearly the same, 0.002. A dithered picture is judged by the second
figure.

## What it holds

### Reading a film

| Module | What it does |
|:--|:--|
| [`fmvcore/ffmpeg.py`](fmvcore/ffmpeg.py) | Probes a source, builds the ffmpeg command for a filter chain, and streams whole RGB frames with a ceiling, refusing a failed decoder or a torn final frame |
| [`fmvcore/source.py`](fmvcore/source.py) | Finds black bars baked into a source and whether it is interlaced, before the picture is scaled |
| [`fmvcore/traits.py`](fmvcore/traits.py) | What a source brings with it, read once a bake: bars, woven fields, pixel shape and colour matrix |
| [`fmvcore/stages.py`](fmvcore/stages.py) | The filter stages every decode shares: exact colour conversion, an HD film with no matrix named, deinterlacing, filling a raster from any shape, and settled blacks |
| [`fmvcore/subtitles.py`](fmvcore/subtitles.py) | Parses SubRip files, trims overlapping cues, finds the cue at a moment, wraps text to a column count, and splits a cue too long for the screen into consecutive ones |

### Drawing and scoring the picture

| Module | What it does |
|:--|:--|
| [`fmvcore/colour.py`](fmvcore/colour.py) | sRGB to Oklab, the per-pixel and blurred Oklab errors a bake is scored by against one fixed reference, and the blur on linear light alone |
| [`fmvcore/dots.py`](fmvcore/dots.py) | Redraws the dots of tiles, shared ones included, so the picture is closest to its source after the blur |
| [`fmvcore/dither.py`](fmvcore/dither.py) | The ordered dither on a tile-aligned 8x8 Bayer field, between a palette's two nearest entries or across sixteen pattern picks |

### Sound

| Module | What it does |
|:--|:--|
| [`fmvcore/sound.py`](fmvcore/sound.py) | Reads a film's sound at a chip's exact, fractional rate, in step with the picture |
| [`fmvcore/condition.py`](fmvcore/condition.py) | Evens out a soundtrack before it is encoded: removes a DC offset, compresses, normalizes and soft-clips, each step on its own switch |

### Text

| Module | What it does |
|:--|:--|
| [`fmvcore/font.py`](fmvcore/font.py) | The 8x8 glyph art in [`fmvcore/glyphs.json`](fmvcore/glyphs.json) both players draw text with |
| [`fmvcore/lettering.py`](fmvcore/lettering.py) | A line of text as pixels, with a one-pixel edge round them, the look of both players' subtitles |

### Commands

| Module | What it does |
|:--|:--|
| [`fmvcore/arguments.py`](fmvcore/arguments.py) | Command-line value types that refuse a non-number, NaN, infinity or a value outside the player's range, naming the flag, plus `auto` for a value the player searches for |
| [`fmvcore/request.py`](fmvcore/request.py) | Checks what a command was asked for, refuses it in one line, and prints the announcements and the summary every player shares |
| [`fmvcore/exits.py`](fmvcore/exits.py) | The exit codes of every command |
| [`fmvcore/memory.py`](fmvcore/memory.py) | Remembers what a search measured, by the film's own bytes and the settings that shaped it |
| [`fmvcore/ladder.py`](fmvcore/ladder.py) | Finds the best rung of a quality ladder that still fits, with a galloping then binary search so each costly bake is asked for as few times as possible |
| [`fmvcore/scout.py`](fmvcore/scout.py) | Ranks the windows of a film by what they would cost, from short samples |
| [`fmvcore/video.py`](fmvcore/video.py) | Writes a preview video every phone and computer plays, near-lossless H.264 at an even whole-number enlargement, or lossless FFV1 in Matroska, adds the sound the console plays, checks a written file decodes back within 5 levels of the console picture, and tells a still image from a film |
| [`fmvcore/bundle.py`](fmvcore/bundle.py) | Copies a player's library into a drop-in bundle and renders the bundle's guide from a template |

### Checks

| Module | What it does |
|:--|:--|
| [`fmvcore/contract.py`](fmvcore/contract.py) | Compares a player's real command line, header, build file, menu and README with [`fmvcore/contract.json`](fmvcore/contract.json), the behaviour every player shares |
| [`fmvcore/capture.py`](fmvcore/capture.py) | Aligns an emulator recording with a replay, and measures the mixed-field share at a transfer and the lag of each frame against its source |
| [`fmvcore/libretro.py`](fmvcore/libretro.py) | Runs a libretro core headless, with no window or sound, and returns the frames it draws |
| [`fmvcore/writetiming.py`](fmvcore/writetiming.py) | The cheapest path in cycles between port writes across a whole program, for any processor a reader describes |
| [`fmvcore/sdccz80.py`](fmvcore/sdccz80.py) | Reads SDCC Z80 listings for that walk, with the caller's port map |
| [`fmvcore/m68kobjdump.py`](fmvcore/m68kobjdump.py) | Reads 68000 objdump disassembly for that walk, and measures the spacing between bus accesses |
| [`fmvcore/clips.py`](fmvcore/clips.py) | Verifies a copy of a film against the identity its manifest publishes, saying whether it is a different film or an altered one |
| [`fmvcore/fetch.py`](fmvcore/fetch.py) | Fetches a film to a partial file, retries transient failures, refuses an oversized or endless download, and keeps the file only once it verifies |
| [`fmvcore/fixture.py`](fmvcore/fixture.py) | Builds the synthetic clip every member's regression set runs, committed as [`fixtures/synthetic.mp4`](fixtures/synthetic.mp4) |
| [`fmvcore/testing.py`](fmvcore/testing.py) | The family's seeded Faker, and the marker gate that skips a test without its tool unless a variable requires it |
| [`fmvcore/hook.py`](fmvcore/hook.py) | The pre-commit body every member runs: its checks always, its player checks when a player path is staged |

[`features/`](features) holds the feature table both players' READMEs carry, in
English and each translation; a player's tests compare its README against it.

## How a player uses it

A player carries this repository as a git submodule at its root and puts it on
the import path through a uv path source. It is never published as a package.

```bash
git submodule add https://github.com/gufranco/fmv-core-python.git fmv-core-python
```

```toml
[project]
dependencies = ["fmvcore"]

[tool.uv.sources]
fmvcore = { path = "../fmv-core-python", editable = true }
```

A clone of a player then needs its submodules:

```bash
git clone --recurse-submodules https://github.com/gufranco/<player>.git
```

## Working on it

The decode tests need `ffmpeg` with `ffprobe`, and the libretro host tests need a C
compiler as `cc`.

```bash
make hooks
uv run ruff format --check .
uv run ruff check .
uv run mypy fmvcore
FMVCORE_FFMPEG_REQUIRED=1 FMVCORE_CC_REQUIRED=1 uv run python -m pytest --cov=fmvcore --cov-fail-under=100
```

The pre-commit hook runs the same four gates. Without `ffmpeg` or `cc` the tests
that need them skip, and `FMVCORE_FFMPEG_REQUIRED=1` and `FMVCORE_CC_REQUIRED=1`
turn that skip into a failure. CI and the hook set both.

## Why it can be trusted

A change here is a change to both players' output until shown otherwise, so each
player runs its golden test and its regression set against a new core before it
moves its pin.

[AGENTS.md](AGENTS.md) is the engineering contract, [DESIGN.md](DESIGN.md) records
why each module is shaped as it is, [CHANGELOG.md](CHANGELOG.md) records what was
tried and rejected, and [RELEASES.md](RELEASES.md) lists every version. Versions
follow [Semantic Versioning](https://semver.org/). [CONTRIBUTING.md](CONTRIBUTING.md)
says how to send a change, and [SECURITY.md](SECURITY.md) how to report a security
problem in private.

## License

[MIT](LICENSE).
