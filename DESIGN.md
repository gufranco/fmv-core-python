# Design notes

Why each module of the core is shaped as it is. Source files carry no comments
or docstrings, so the reasoning lives here, one section per module.
[AGENTS.md](AGENTS.md) is the engineering contract and the
[README](README.md) says what the core is and how a player uses it.

## [`fmvcore/writetiming.py`](fmvcore/writetiming.py)

The cheapest path, in cycles, from every write to a console port to every write
it can reach next, across a whole program.

Both players write their video hardware under documented minimum spacings that
no emulator enforces, so each build is checked against the instructions it
actually emitted. This module does the walking and knows nothing about any
processor: a reader turns a listing into instructions that already carry their
cost taken and not taken, whether they branch, call, return or never fall
through, and which port, if any, they write. The player then holds each gap
against its own floors.

Branches are followed both ways, so a loop is measured along the path it takes
rather than as the sum of every instruction in its range. A call reaches the
callee's first instruction, a return reaches the instruction after every call
site of its function or of any function that tail-jumps into it, and a tail
jump out of the listings returns to the caller. A call to code outside the
listings is charged its own cycles only, which can only make a path look
faster. Each walk is a Dijkstra search bounded by the program's edge count; a
walk that does not settle inside that bound raises rather than passing.

A repeating block output, such as the Z80's `otir`, writes at its own interval
with no instruction between, so the reader marks it and the walker reports it
as a gap with itself.

## [`fmvcore/sdccz80.py`](fmvcore/sdccz80.py)

Read an SDCC Z80 assembler listing into the walker's instructions.

The cycle counts are the assembler's, printed in brackets against every
instruction, so no cycle table is kept here to disagree with the toolchain. The
only figures of its own are what a conditional branch costs when not taken,
which the listing does not print.

The caller passes its port map, so the reader names no console. A block output
writes through register C, so the reader follows the last constant loaded into
it, forgets it when anything else touches C or a new function starts, and
charges the caller's chosen port when it cannot know.

SDCC reuses local labels such as `00104$` in every function, so a local label
is scoped to the function that owns it. A function starts at a global label or
at any label something calls or jumps to with the function prefix; a data
label inside a function, such as a string, owns no code.

## [`fmvcore/m68kobjdump.py`](fmvcore/m68kobjdump.py)

Read GNU objdump disassembly of 68000 objects into the walker's program, and
turn the walker's gaps into the spacing between bus accesses.

objdump prints no cycle counts, so the reader keeps a table of the instructions
the players emit and charges four cycles, the shortest 68000 instruction, for
anything else. Undercounting reports a pair as closer than it is, so an
instruction missing from the table can only make the gate stricter.

A 68000 write reaches the bus partway through its instruction, and a long write
reaches it twice, one word at the address and the next word two bytes on. Each
modelled write form carries the offsets of those accesses, so the spacing
between two writes is measured from the end of the first one's last bus cycle
to the start of the next one's first. A write form outside the model is
refused rather than given a guess.

The objects are read with relocations, `objdump -dr`, because an unlinked call
prints as `jsr 0` with the callee only in the relocation that follows. A call
to a static function in another section is relocated against the section,
such as `.text+0x1a4`, so the reader names it by the symbol defined at that
offset, and refuses the call when no function starts there, since the walker
resolves calls by name. A call through a register cannot be followed and costs
its own cycles before falling through.

## [`fmvcore/libretro.py`](fmvcore/libretro.py)

Run any libretro core from Python with no window, no sound and no front end,
and keep the frames it draws.

The family's evidence comes from emulators, and an emulator that opens a window
takes the owner's screen while they work. Driving the core's C entry points
directly removes the window by construction rather than by a flag that one
platform ignores: geolith captures the Neo Geo player this way, and any other
libretro core can stand in for another console.

The host answers the handful of environment calls a core needs to start: the
system and save directories, the pixel format, the duplicate-frame capability,
and core options. A core declares its options with their defaults, and the host
answers each query with the caller's value or that default, because a core that
gets no answer may leave a setting unset. geolith drew a black screen until
this was answered. Every other call is refused, which a well-behaved core
treats as an older front end.

A duplicated frame, a null pointer from the core, repeats the last picture, so
the frame index always matches the core's own frame count. Only the indices the
caller keeps are copied out, because a run of thousands of frames would
otherwise hold every one of them in memory.

The C callbacks can only report back by writing to a session object, so that
object is mutable by design, and the callback objects are held for the whole
run, since ctypes frees a callback the moment nothing references it.

The tests build a small C core from [`tests/fixtures/testcore.c`](tests/fixtures/testcore.c)
with the system compiler, so the host is tested against real C calls without
downloading an emulator.

A run can hold buttons on chosen frames: the caller maps a frame index to the
joypad ids held during that frame's `retro_run`, so a capture can open a menu,
pause or seek without anyone at the keyboard. Only port 0's joypad answers;
every other device reads as released.

## [`fmvcore/testing.py`](fmvcore/testing.py)

What every member's tests share.

`seeded` returns a Faker seeded with the family's one seed, so a value that
does not matter to a test is still the same value on every run and every
machine. `require_tools` is the body of a `pytest_runtest_setup` hook: a test
carrying the given marker skips when one of its tools is missing, and fails
instead when the named environment variable is `1`, which CI and the
pre-commit hooks set. A test that silently skipped in CI would report a gate
as passed that never ran.

It imports pytest and Faker, which every member already has as test
dependencies, so only test code imports it.

## [`fmvcore/arguments.py`](fmvcore/arguments.py)

Command-line values checked where they enter, so a bad one never bakes.

In the Master System player a rate of zero divided by zero deep inside
pacing, a negative one paced every frame to a single field, and a reuse
threshold of NaN baked a ROM. Each of those is refused here with the range it
had to lie in. The ranges belong to the player; this module only holds the
shape of the check and its messages, so both players refuse a bad value in
the same words.

`number_or_auto` keeps the text it was given rather than the parsed number,
because a player that searches for a value when told `auto` decides what
`auto` means later, and a number must reach it unchanged.

## [`fmvcore/capture.py`](fmvcore/capture.py)

Compare what a screen showed, field by field, with the film it came from.

Each player replays its own stream into `Played`: the picture after every
field, and the fields on which a frame completed. That replay is the player's,
because only the player knows its stream. What is measured on it is shared.

`align` finds the offset at which an emulator recording repeats the replay
exactly, sampling up to 48 fields across up to 64 offsets. The final field is
left out, because what follows the last frame is the player's end-of-film
handling, which the stream does not describe: a player that reset the screen
on that field measured as a mismatch on a capture that was otherwise exact.

`mixed_share` is the share of pixels, during a transfer, that match neither
the frame before nor the frame after. It is the glitch at a cut, and a clean
transfer scores zero.

`measured_lags` matches each completed frame against the source within a
window, on 8 by 8 thumbnails, and reports how many fields late it appeared.
The lag is measured rather than taken from the encoder, so it checks the
schedule instead of trusting it.

## [`fmvcore/clips.py`](fmvcore/clips.py)

How to know a copy of a film is the one a manifest names.

A regression set has to name films the repository cannot carry, so a player
carries their identity instead: a SHA-256 that decides accept or reject, a
byte count that rejects the wrong file for one stat call, and a CRC-32 and
SHA-1 that let a copy be cross-checked against a public index.

`verify` takes any record with the identity fields, the `Film` protocol, so
each player keeps its own manifest schema and the per-film expectations it
measures, and both check identity the same way. SHA-256 decides. The size is
checked first because it rejects the wrong file without reading it, and
because the two failures mean different things: a size that does not match is
a different film, while a size that matches with a digest that does not is
the right film re-encoded, cut or corrupted. Saying which is what turns a
refusal into something the reader can act on, and every refusal ends with the
player's own fetch command.

A film with no published digest is refused outright, because nothing can
recognise a copy of it.

## [`fmvcore/fetch.py`](fmvcore/fetch.py)

Fetch a film the manifest names and keep it only if it verifies.

Nothing downloads on its own: a player's fetch script calls `acquire` for the
films it wants. The download goes to a `.part` file beside the target and is
renamed over it only after it verifies, so a half-right file never sits where
the next run would report it present. A committed film is checked and never
downloaded, and a stale copy is replaced rather than kept.

A connection reset, a timeout or a torn read is retried up to three times,
waiting five and then ten seconds. A download larger than the manifest's byte
count, or one that never ends, is refused at once and never retried, because a
retry would only fetch the same wrong thing again. The block ceiling and block
size are parameters so a test can reach the never-ending case without a
four-gigabyte stream.

## [`fmvcore/colour.py`](fmvcore/colour.py)

How far a picture is from its source, measured the same way in both players.

Distances are taken in Oklab, with Bjorn Ottosson's published matrices, so a
step in any direction is roughly a step a viewer sees. `srgb_to_oklab` takes
sRGB scaled to 0 to 1 and refuses an array whose last axis is not three
channels, because a frame passed without its channel axis converts without
complaint into nonsense.

The conversion runs in float64 and returns float32, as two matrix products,
the form the Neo Geo player used. The two players had computed it differently,
one in float32 with the sums written out, and the two disagreed by one rounding
step on 31 of the 98,304 values over the Neo Geo's colour grid, enough to flip
near-tied colour choices. Taking the more precise form leaves the Neo Geo's
bakes byte-identical and moves the Master System's by those near-ties, which
its picture tests and the regression set accept.

`oklab_error` is the mean per-pixel distance, and it is the right number for
a picture with no dither. A dither moves pixels away from the source on
purpose, so the per-pixel number always scores it as loss. `blurred_error`
first runs the same separable 1, 4, 6, 4, 1 low-pass over both sides, edges
extended, on linear light, then converts to Oklab and measures. Neighbouring
pixels mix as light, so a checkerboard of black and white scores as the grey
giving off half its light, sRGB 188, which is what the eye makes of it.

Until 2026-10-18 the low-pass ran on Oklab values. Averaging cube roots reads a
mix darker than its light, so a dither of black and a dark level scored as
too dark, and in dark scenes a flat grey of the wrong brightness beat a
correct dither: on the Game Gear's Sintel fade the right picture scored 0.041
and grey blocks of a stale scene 0.016. The family judges a dither by both
numbers and by a rendered sheet, never by the blurred number alone, because
two changes have won on it and looked worse on screen.

It refuses frames of different shapes and a single frame without its batch
axis, because either would broadcast into a plausible number that compares
the wrong pixels.

`blurred_oklab` is that low-pass and conversion on its own, for a caller that
already holds linear light and compares many small pictures at once. The
Master System player uses it to choose each cell's palette by how the drawn
cell looks once blurred, scoring every cell of a frame as a batch of 8 by 8
frames. It refuses anything but frames of three channels, for the same reason
`blurred_error` does. `blurred` is the low-pass alone, on linear light, and
`linear_to_srgb` takes light back to the byte scale, so a player can average
cells as light and still quantise them the way it quantises a frame.

## [`fmvcore/dots.py`](fmvcore/dots.py)

Choose the dots of a set of tiles by how the picture looks once blurred,
instead of from a threshold field. An ordered dither decides each pixel from
its own colour and its place in the tile. It cannot know that the pixel beside
it already erred the other way, and it cannot serve several cells that share
one tile.

`cells` describes where tiles are drawn: the source light under each cell, the
blurred source around it, the colours the cell's palette offers, and which
tile owns it. `refine` starts from the tiles a player already drew and visits
every pixel in turn, taking the entry that lowers the cost summed over every
cell the tile serves. The cost is the squared Oklab distance between the two
pictures after the family's blur, plus `weight` times the squared distance per
pixel. A change is kept only when it lowers the cost, so the result is never
worse than what came in by that measure. `look_error` is the same cost for a
player that has to compare tiles.

Pixels two blur reaches apart do not touch each other's blur, so a sweep
visits every fifth pixel at once, in 25 phases, and the arithmetic stays in
whole arrays. The cube root in Oklab is replaced by its secant between the
wanted and the shown light, which makes the cost a quadratic in each move.

The weight belongs to the player. At zero the blur is all that counts and
flat areas fill with loud patterns; a high weight returns the flat picture.
Two console palettes measured a factor of ten apart.

A tile no cell owns is refused, because nothing says what it should look like.

## [`fmvcore/dither.py`](fmvcore/dither.py)

The ordered dither every player draws its pixels through: an 8x8 Bayer
threshold field the size of a tile, the nearest palette entry with its
runner-up and the share between them, and the mix that swaps in the
runner-up for that share of a tile's pixels.

The field depends only on a pixel's place inside its own tile, so two
identical tiles still quantise alike and still intern as one, which error
diffusion cannot offer. The share is how far along the segment from the
nearest entry to the runner-up the colour projects, from the three squared
distances: 0 on an entry, a half midway, and 0 when the colour lies beyond
the nearest entry, so a pair that does not bracket the colour never mixes
and a colour a palette holds is never moved. The older share, the nearer
radius over the sum of both, mixed in a runner-up of another hue whenever
the two entries sat on the same side, which scattered wrong-hue pixels over
saturated content; the projection measured better or level on every film
of the Master System, Game Gear and Neo Geo sets. The Master System and the Game Gear start
their tiles from it; on the Game Gear it is what carries the dither past 32
palette entries.

`pattern_candidates` and `pattern_pick` are the second palette dither, after
Thomas Knoll's pattern dither. For each colour it picks a nearest entry, adds
up what that pick missed by, picks again for the colour plus that error, and
keeps sixteen picks, darkest first; the threshold field then chooses a pick
by its rank. The picks can mix three or more entries, so a colour that no
pair of entries brackets is still drawn close on average. The picks depend only on
the colour and the palette, so a player can build them once per palette and
look them up, and identical tiles still quantise alike.

The error is added up in Oklab: adding it up in linear light measured 0.2%
worse on the Neo Geo set. On its six films, against no dither, the
two-entry mix tied, four picks measured 0.2% to 6.0% lower blurred error for
about 1.2% more C-ROM tiles, and sixteen picks 2.1% to 9.1% lower for 1.4% to
7.8% more tiles, 1.6% to 3.8% below four picks on every film. Per tile spent,
sixteen picks beat a finer quality rung on four films of six and sat near it
on the other two. Sixteen take three times the bake time of four, and the
family's defaults are the best picture whatever the bake time, so sixteen is
the default count. On the Master
System and the Game Gear every form lost or split against the two-entry mix,
so those players keep `two_nearest` and `mix`. No player draws through the
pattern dither: on the Neo Geo the dot search in
[`fmvcore/dots.py`](fmvcore/dots.py) measured closer to the film, because it
looks at the neighbouring pixels and this dither does not.

## [`fmvcore/condition.py`](fmvcore/condition.py)

Shape a mono audio signal before a player quantises it, so a quiet source uses
the output's full range and quiet passages survive a console speaker.

Four stages, each switchable and every one off by default, so a default
`Conditioning` is a pass-through and a player turns on only what its own
measurement keeps. `condition` takes a float signal in [-1, 1] and returns one
in [-1, 1]: a one-pole ~20 Hz high-pass that removes a DC offset wasting the
range; a feed-forward compressor, 3:1 above -18 dBFS by default with a 5 ms
attack and 150 ms release, that lifts quiet passages toward the loud ones; a
make-up gain that puts a high percentile peak at a target below full scale, and
leaves a signal under a floor untouched so it never amplifies silence into
noise; and a soft clip that is identity below a knee and saturates into [-1, 1]
above it. A final clamp holds the contract whatever the stages did.

The order is fixed: remove the offset, even the dynamics, set the level, then
tame what is left above the knee. The input contract is [-1, 1], so with every
stage off the result equals the input, which is what keeps a bake byte-identical
until a stage is turned on.

`condition_int16` is the glue a player with int16 samples uses: it returns the
samples unchanged when nothing is enabled, so the voice ROM is byte-identical
to an unconditioned bake, and otherwise scales to [-1, 1], conditions, and
rounds back with a clamp that cannot wrap.

The stages come from the signal-processing intent, not from any one player.
Each player measures which stages and strengths help its own output and against
its own hardware before it turns any on; the core only holds the arithmetic and
guarantees length, determinism and the range.

## [`fmvcore/sound.py`](fmvcore/sound.py)

Read a film's sound at the rate the console really plays.

A sound chip divides a clock, so its rate is a fraction, and ffmpeg's filters
take whole rates. Asking for the nearest whole rate plays the film's sound a
little fast: one bake of 172 minutes ended 3 seconds early. So the sound is
brought to 96 kHz, told it is another whole rate, and resampled to a third,
and the last two stand in the ratio the chip needs. The ratio is the closest
fraction with a denominator up to 192,000, which drifts less than a
millisecond over three hours. A tone read this way measured 79 to 85 dB above
the noise.

`async=1:first_pts=0` keeps the sound on the film's clock. Many files start
their sound a moment after the picture, and raw output drops that gap, so
every later sound came early by the same amount. The gap is now silence.


## [`fmvcore/ffmpeg.py`](fmvcore/ffmpeg.py)

Drive ffmpeg to produce frames, and refuse every way a decode can go quietly
wrong.

Decoding streams rather than materialising the whole film, because a bake
holds one frame plus its working set rather than the movie. The caller owns
the filter chain: each player scales, crops and denoises for its own raster,
and the core only joins the stages, runs them and cuts the output into frames
of the shape the caller names.

The error stream goes to a temporary file. A pipe holds about 64 KB, and a
decoder that fills it blocks writing errors while the reader blocks waiting for
frames, so neither side moves. A file has no such limit, and what ffmpeg said
is still there to quote when it fails.

The frame ceiling is a parameter, not a constant. A player knows the longest
film it accepts and the rate it decodes at, so it sets the ceiling; the core
only guarantees the loop stops there and says so by name.

`source_info` reads ffprobe's JSON and refuses anything that is not a film: no
video stream, a zero or infinite duration, a non-positive frame rate or a
rate of `0/0`. Each refusal names the file, because a bake usually walks
several.

ffprobe reports two rates. A phone film with uneven timing can report 1000
frames a second as the average and the true rate as the other, and an
interlaced one the reverse, so the probe keeps the lower of the two. A film
recorded on its side carries its rotation as side data while the stored width
and height stay unrotated; ffmpeg turns the frame before any filter sees it,
so the probe swaps the two sizes and inverts the pixel shape to match what the
filters will get. `pixel_aspect` is 1 when the film states none.

`matrix` names how the film's colours were encoded. Some files name it only in
the first frame's header, so the probe reads one frame when the stream says
nothing, and leaves it empty when neither does.

A Matroska or WebM file whose clock does not start at zero can store the time
of its last frame as its length, so a 12-second film reads as 23 minutes. The
field means the real length in files from other writers, so for a late start
the probe reads the last packets and subtracts the start. Other containers
report the real length already.

## [`fmvcore/stages.py`](fmvcore/stages.py)

Filter stages every decode needs in the same form.

swscale's default path from YUV to RGB rounds at low precision and repeats
chroma samples, which moved greys off grey and pulled colours sideways by a
measurable step. `ACCURATE` names the three flags that turn on exact rounding
and chroma interpolation, and `scaled` and `to_rgb` always carry them.

`named_matrix` handles a film that names no matrix. swscale then assumes the
standard-definition one whatever the size, so an unlabelled HD film shows
wrong greens and reds. HD material without a label is treated as BT.709, which
is what players assume. A film that names its matrix is never overruled.

`filled` crops a source to the shape a raster shows and scales it to fill it, so
no bar is ever encoded. `shape` is the width of a console pixel over the width
of a source pixel, both against their height. The crop is an expression ffmpeg
evaluates, so it needs no size worked out beforehand and lands on whole chroma
samples by itself.

`DEINTERLACE` is bwdif on every frame, marked as interlaced or not. On four
films woven by hand it came closer to the original than yadif on every one,
0.0081 against 0.0097 on the sharpest.

`settled_black` returns a floor for the darkest levels. The denoiser leaves
black at 1 to 3 rather than 0, and a dither then draws those levels as a
sparse pattern of lit dots over what should be a black screen.

## [`fmvcore/traits.py`](fmvcore/traits.py)

What a film brings with it that has nothing to do with the console: bars in the
picture, woven fields, the shape of its own pixels and the matrix its colours
were written with. `traits_of` reads all four once, from the first eight
seconds of the window, and every decode of one bake uses the same value. Reading
them again for a shorter decode could answer differently, and a denoise trial
would then be judged on another crop than the film gets.

`Traits.opening` gives the filter stages that undo them, in the one order that
works: the matrix is named before anything converts a colour, fields are joined
before a crop or a scale can mix two lines, and the bars go last.

## [`fmvcore/video.py`](fmvcore/video.py)

Write the preview video a person judges a bake by, in a form every player
opens without blurring what is being judged.

A console picture at its own size through H.264's 4:2:0 colour halves the
colour resolution, so every dither dot and every tile edge smears into its
neighbour: the very detail a preview exists to show. No lossless codec plays
on Windows, Android, an iPhone and macOS alike. Lossless H.264 needs the High
4:4:4 Predictive profile, which only Apple's players decode. So an `.mp4` is
the closest to lossless that the High profile allows: each console pixel
enlarged a whole number of times with nearest neighbour, so it fills whole
4:2:0 colour blocks, then x264 at quantizer 1 with deblocking, psychovisual
tuning and adaptive quantisation off, tagged BT.709 limited range, at a
level no higher than 5.1. The enlargement is even, so a console pixel covers
whole 2 by 2 colour blocks and never shares one with its neighbour, and it
is the largest up to 8 that level 5.1 holds at the picture's rate: 8 for the
Master System's 256 by 192 at 59.92 frames a second, 6 for the Neo Geo's 320
by 224 at 59.19.

`check` holds a written file to that: ffprobe must read `h264`, `High`,
`yuv420p`, BT.709, limited range and level 5.1 or lower, and the frames
decoded back at the console's size must sit within 5 of 255 levels of the
frames that went in, or the bound a player measured for its colours,
`Picture.most_drift`. Every colour the Master System and the Game Gear can
show, packed with shuffled neighbours, comes back within 4 levels; the Neo
Geo's 65,536 come back within 6, so its player allows 7. A `.mkv` is FFV1 on RGB at the console's size, lossless
and checked by construction, for when every level matters more than which
player opens it.

`add_sound` puts a sound track into a finished preview, copying the picture
stream untouched. It runs after the picture is written because a player learns
the rate its sound chip will run at only once the film's cost is known. The
samples are the player's own, already through the chip's coding, so the preview
sounds like the console and not like the film. It writes beside the preview and
replaces it at the end, so a failed mux leaves the silent preview whole.

`is_still` decides by suffix, from a list of image formats, whether a preview is
four frames or a film. Everything else is a film, `.gif` included, because it
moves.

## [`fmvcore/contract.py`](fmvcore/contract.py)

What every player does the same way, as data: `contract.json` holds the
controls, the command line with its defaults, the exit codes, the menu's parts,
the README's headings, and the library's functions, results, options and build
switches. Each player's suite hands its real parser, header and README to the
helpers here, and each returns the differences as sentences, so an empty list
is the pass.

A difference is allowed only as a `forced` entry, which names the player, the
item and the reason. `adds` is an item one player has alone, `lacks` one it
cannot have, and `value` another default. An extra item fails as a missing one
does: a feature added to one player alone is how the players drift apart, and
nothing else would notice it. A control's button may differ between consoles
without a `forced` entry, and says why in its own `why`.

The file sits inside the package so that an installed core carries it.

## [`fmvcore/request.py`](fmvcore/request.py)

What a command says before and after a bake, so both say it alike. A request
that cannot be met raises `BadRequestError` with one line, which a command
prints and turns into exit code 2. A `--duration` past the end is met as far as
the film goes, with a note, because the viewer asked for the rest of the film.
A `--start` past the end leaves nothing to bake, so it is refused.

## [`fmvcore/memory.py`](fmvcore/memory.py)

A search bakes a film several times, so what it measured is kept under a key
made of the film's size, its first and last megabyte and the settings. The
name is left out: a renamed film is the same film. A store of another version,
or one that does not parse, reads as empty, because the search can always
measure again.

## [`fmvcore/scout.py`](fmvcore/scout.py)

Finding the window of a long film that suits a cartridge. A player bakes short
samples along the film and hands back each one's error and cost per second;
this ranks whole windows by the mean of the samples inside them. The cartridge
is a `Room`, a unit with a size and a count, so the core names no console.

## [`fmvcore/lettering.py`](fmvcore/lettering.py)

The look of both players' subtitles: the core's glyphs in white with a black
pixel on every side that touches ink, corners included. It returns the two
masks apart, so one player can burn them into a picture and the other can cut
them into tiles.

## [`fmvcore/hook.py`](fmvcore/hook.py)

Run a member's pre-commit checks and refuse the commit when one fails.

Every member had its own copy of the same loop, and the copies had started to
drift. The loop lives here and each repository's hook keeps only its list:
the checks that always run, the player checks that run only when a staged path
can change what reaches the console, and the environment that makes a skipped
test fail instead. The module uses only the standard library, because a hook
runs under the system Python before any project environment exists.

`git commit -a` points `GIT_INDEX_FILE` at the index of the commit in progress.
A check that makes a repository of its own would then read and write that index,
so the checks run without the variables git sets for one commit.

## [`fmvcore/fixture.py`](fmvcore/fixture.py)

Build the one film every member's regression set can always run.

A film cannot be committed, and a gate that needs a download does not run on
a clean clone. This builds a small clip from arithmetic, so the committed
[`fixtures/synthetic.mp4`](fixtures/synthetic.mp4) is the family's own work.
The block field gives large areas of one colour so an encoder can reuse
tiles, the ramp varies inside every eight by eight cell so no cell is flat,
and the sweep and the moving bar change every frame so the reuse and
allocation logic both work.

Two builds on one machine write the same bytes, but libx264 versions differ
in what they write: a rebuild here on 2026-10-16 came out the same size with
a different SHA-256. The committed file is the identity the manifests check,
and a rebuild means updating its digest in every member's manifest.

    uv run python -m fmvcore.fixture

## [`fmvcore/source.py`](fmvcore/source.py)

Find what a source carries before any frame is scaled: bars and interlacing.

Every player fills its screen with the picture, so bars baked into a source
have to be found and cropped first, or they are encoded, cost tiles and are
sent every field. ffmpeg's `cropdetect` reports the picture's extent, and the
last report over the window wins. A crop is returned only when it is smaller
than the frame.

`idet` decides interlacing by comparing the frames woven in the commoner field
order against the progressive ones. A real interlaced film keeps one order
throughout, while a progressive one with fast motion scatters false reports
over both: eight seconds of the Sintel trailer give 13 one way, 29 the other
and 150 progressive. ffmpeg can print its summary more than once, the first time with all
counts at zero, so the last summary decides. A fine high-contrast test pattern
such as `testsrc2` reads as woven even when it is progressive, so the tests
use the family's synthetic clip and a woven copy of it instead.

