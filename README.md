# fmv-core-python

The Python code shared by two full-motion video players for consoles that were
never meant to show film:
[neogeo-media-player](https://github.com/gufranco/neogeo-media-player) for the Neo
Geo and [smsgg-media-player](https://github.com/gufranco/smsgg-media-player) for
the Sega Master System and the Game Gear, each with its own cartridge. Each player bakes a film offline into data its console
can replay, and everything in that bake that the hardware does not force lives
here once.

[![ci](https://img.shields.io/github/actions/workflow/status/gufranco/fmv-core-python/ci.yml?branch=main&style=flat-square&label=ci)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/gufranco/fmv-core-python?style=flat-square&label=release)](https://github.com/gufranco/fmv-core-python/releases/latest)
[![coverage](https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square)](https://github.com/gufranco/fmv-core-python/actions/workflows/ci.yml)
[![license](https://img.shields.io/github/license/gufranco/fmv-core-python?style=flat-square&label=license)](LICENSE)

The family's rules, and what belongs in the core versus a player, are in
[FAMILY.md](FAMILY.md).

## What it holds

| Module | What it does |
|:--|:--|
| [`fmvcore/arguments.py`](fmvcore/arguments.py) | Command-line value types that refuse a non-number, NaN, infinity or a value outside the player's range, naming the flag, plus `auto` for a value the player searches for |
| [`fmvcore/capture.py`](fmvcore/capture.py) | Aligns an emulator recording with a replay, and measures the mixed-field share at a transfer and the lag of each frame against its source |
| [`fmvcore/clips.py`](fmvcore/clips.py) | Verifies a copy of a film against the identity its manifest publishes, saying whether it is a different film or an altered one |
| [`fmvcore/fetch.py`](fmvcore/fetch.py) | Fetches a film to a partial file, retries transient failures, refuses an oversized or endless download, and keeps the file only once it verifies |
| [`fmvcore/colour.py`](fmvcore/colour.py) | sRGB to Oklab, the per-pixel and blurred Oklab errors a bake is scored by against one fixed reference, and the blur on linear light alone |
| [`fmvcore/dots.py`](fmvcore/dots.py) | Redraws the dots of tiles, shared ones included, so the picture is closest to its source after the blur |
| [`fmvcore/stages.py`](fmvcore/stages.py) | The filter stages every decode shares: exact colour conversion, an HD film with no matrix named, deinterlacing, filling a raster from any shape, and settled blacks |
| [`fmvcore/traits.py`](fmvcore/traits.py) | What a source brings with it, read once a bake: bars, woven fields, pixel shape and colour matrix |
| [`fmvcore/sound.py`](fmvcore/sound.py) | Reads a film's sound at a chip's exact, fractional rate, in step with the picture |
| [`fmvcore/dither.py`](fmvcore/dither.py) | The ordered dither on a tile-aligned 8x8 Bayer field, between a palette's two nearest entries or across sixteen pattern picks |
| [`fmvcore/writetiming.py`](fmvcore/writetiming.py) | The cheapest path in cycles between port writes across a whole program, for any processor a reader describes |
| [`fmvcore/sdccz80.py`](fmvcore/sdccz80.py) | Reads SDCC Z80 listings for that walk, with the caller's port map |
| [`fmvcore/m68kobjdump.py`](fmvcore/m68kobjdump.py) | Reads 68000 objdump disassembly for that walk, and measures the spacing between bus accesses |
| [`fmvcore/libretro.py`](fmvcore/libretro.py) | Runs a libretro core headless, with no window or sound, and returns the frames it draws |
| [`fmvcore/testing.py`](fmvcore/testing.py) | The family's seeded Faker, and the marker gate that skips a test without its tool unless a variable requires it |
| [`fmvcore/hook.py`](fmvcore/hook.py) | The pre-commit body every member runs: its checks always, its player checks when a player path is staged |
| [`fmvcore/fixture.py`](fmvcore/fixture.py) | Builds the synthetic clip every member's regression set runs, committed as [`fixtures/synthetic.mp4`](fixtures/synthetic.mp4) |
| [`fmvcore/ffmpeg.py`](fmvcore/ffmpeg.py) | Probes a source, builds the ffmpeg command for a filter chain, and streams whole RGB frames with a ceiling, refusing a failed decoder or a torn final frame |
| [`fmvcore/video.py`](fmvcore/video.py) | Writes a preview video every phone and computer plays, near-lossless H.264 at an even whole-number enlargement, or lossless FFV1 in Matroska, adds the sound the console plays, checks a written file decodes back within 5 levels of the console picture, and tells a still image from a film |
| [`fmvcore/source.py`](fmvcore/source.py) | Finds black bars baked into a source and whether it is interlaced, before the picture is scaled |
| [`fmvcore/subtitles.py`](fmvcore/subtitles.py) | Parses SubRip files, trims overlapping cues, finds the cue at a moment, wraps text to a column count, and splits a cue too long for the screen into consecutive ones |
| [`fmvcore/lettering.py`](fmvcore/lettering.py) | A line of text as pixels, with a one-pixel edge round them, the look of both players' subtitles |
| [`fmvcore/font.py`](fmvcore/font.py) | The 8x8 glyph art in [`fmvcore/glyphs.json`](fmvcore/glyphs.json) both players draw text with |
| [`fmvcore/contract.py`](fmvcore/contract.py) | Compares a player's real command line, header, build file, menu and README with [`fmvcore/contract.json`](fmvcore/contract.json), the behaviour every player shares |
| [`fmvcore/exits.py`](fmvcore/exits.py) | The exit codes of every command |
| [`fmvcore/request.py`](fmvcore/request.py) | Checks what a command was asked for, refuses it in one line, and prints the announcements and the summary every player shares |
| [`fmvcore/memory.py`](fmvcore/memory.py) | Remembers what a search measured, by the film's own bytes and the settings that shaped it |
| [`fmvcore/scout.py`](fmvcore/scout.py) | Ranks the windows of a film by what they would cost, from short samples |
| [`fmvcore/bundle.py`](fmvcore/bundle.py) | Copies a player's library into a drop-in bundle and renders the bundle's guide from a template |
| [`fmvcore/ladder.py`](fmvcore/ladder.py) | Finds the best rung of a quality ladder that still fits, with a galloping then binary search so each costly bake is asked for as few times as possible |

More modules arrive as each shared concern moves out of the players.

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

It needs [uv](https://docs.astral.sh/uv/), `ffmpeg` with `ffprobe` on the path
for the decode tests, and a C compiler as `cc` for the libretro host tests.

```bash
make hooks
uv run ruff format --check .
uv run ruff check .
uv run mypy fmvcore
FMVCORE_FFMPEG_REQUIRED=1 FMVCORE_CC_REQUIRED=1 uv run python -m pytest --cov=fmvcore --cov-fail-under=100
```

The pre-commit hook runs the same four gates. Tests that need ffmpeg skip
without it, and fail instead when `FMVCORE_FFMPEG_REQUIRED=1` is set, which CI
and the hook set.

## Why it can be trusted

Every module here came out of a player where it already ran against real
footage, and it arrives with the tests that held it there. A change to the core
is a change to both players' output until shown otherwise, so each player runs
its golden test and regression set against a new core before moving its pin.

[AGENTS.md](AGENTS.md) is the engineering contract,
[DESIGN.md](DESIGN.md) records why each module is shaped as it is, and
[CHANGELOG.md](CHANGELOG.md) records what was tried and rejected.

## License

MIT, see [LICENSE](LICENSE).
