# Development log

What the core tried, what it measured, and what it rejected. The
[README](README.md) says what the core is, and [RELEASES.md](RELEASES.md) is the
version history.

## The length of a film that starts late

The Bhagoria dance clip is a 12.2-second WebM whose clock starts at 23:04, and
ffprobe gives its length as 1,396.8 seconds. A bake of the whole film then
looked for a denoise window at 697 seconds and failed on a span with no
frames. The same clip written with a 100-second offset reads 2.0 seconds as
MP4 or MPEG-TS and 102.0 as Matroska, so only that container is measured from
its last packets.

## Sound in step with the picture

Both players read a film's sound with a plain ffmpeg command, and both read
it wrong in the same two ways. The rate was rounded to a whole number, so the
YM2610's sound ran 3.08 seconds early by the end of 172 minutes. And a sound
track that starts after the picture lost its opening gap, which moved all of
it early: a film whose sound starts at 0.5 seconds played it from the first
frame. `fmvcore/sound.py` reads at the exact fraction and keeps the gap.

## Dots chosen by the look of the whole neighbourhood

`fmvcore/dots.py` redraws a tile's pixels to lower the blurred error over
every cell that shows it, with a small per-pixel term to keep flat areas
quiet. A first version carried a wrong third row in its Oklab matrix, which
hid most blue error from the search; the module uses `colour.TO_OKLAB`, and
the weights were measured again after that.

## Exact colours out of the decoder

`fmvcore/stages.py` holds the scaling, conversion and deinterlacing stages.
swscale's defaults lose precision between YUV and RGB, and it reads an HD film
that names no matrix as standard definition. Deinterlacing was measured on
four films woven by hand, per-pixel then blurred error:

| Film | yadif | bwdif |
|---|---|---|
| Colourful bird | 0.0097, 0.0047 | 0.0081, 0.0035 |
| Popeye | 0.0143, 0.0098 | 0.0135, 0.0094 |
| Sintel | 0.0066, 0.0030 | 0.0064, 0.0029 |
| Hong Kong | 0.0353, 0.0276 | 0.0346, 0.0272 |

The probe reads the pixel shape, the matrix and the rotation of a film, and
keeps the lower of the two frame rates ffprobe reports.

## The blurred error averages light

`blurred_error` ran its low-pass on Oklab values. Pixels mix as light, and the
mean of cube roots sits below the cube root of the mean, so the blur read a
dither of black and a dark level as darker than it looks. On the Master
System and Game Gear regression clips it scored a flat grey of the wrong
brightness above a correct dither in every dark scene: on the Game Gear's
Sintel fade the right picture scored 0.041 and grey blocks of a stale scene
0.016. The low-pass now runs on linear light and the Oklab error is taken
after it, which agrees with the rendered sheets on every clip checked.
`srgb_to_linear` and `linear_to_oklab` are public so a player's dither can
mix levels by their light.

## The decode path moves out of the Master System player

The first shared module is the decode path from sms-media-player, chosen over
the Neo Geo player's because it refuses more. Both of the Neo Geo player's
decodes cut a trailing partial frame off without a word. Its streaming decode
also sends ffmpeg's error stream to `/dev/null` and never reads the exit code,
so a decoder that dies early yields a short film as if nothing happened, and
its whole-clip decode pads a shortfall of up to two frames by repeating the
last one. The Master System version refuses a
partial frame, quotes what ffmpeg said, and keeps the error stream in a file so
a decoder that writes a lot of errors cannot fill a pipe and hang.

One thing changed on the way. The frame ceiling was a constant derived from
the Master System's field rate, which the core cannot know, so it became a
parameter each player passes, and its message lost the clause about four
hours at the field rate for the same reason. The private command builder and
the scaler check became public under the names `frame_command` and
`check_scaler`, so a player's own filter chain can use them.
