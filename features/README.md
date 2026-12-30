Both players are built to the same feature list, set in [FAMILY.md](../FAMILY.md),
and this table is the same in both READMEs. "Planned" is work not done yet. A
feature a console cannot carry says "Not possible" with the hardware reason.

| Feature | Neo Geo | Master System | Game Gear |
|---|---|---|---|
| One command from a video file to a cartridge | Yes | Yes | Yes, `--target gg` |
| The picture fills the screen, scaled to cover and cropped | Yes | Yes | Yes, the 160 by 144 panel |
| Black bars baked into a source are found and cropped | Yes | Yes | Yes |
| Picture and sound step down from the best until the film fits | Yes. `--quality search` bakes down a 35-rung ladder, and sound takes the highest rate that still fits | Yes. A bake that overruns the cartridge halves the sound's sample rate, then steps the frame rate down through the same search, and leaves sound out last | Yes, the same search as the Master System |
| The largest standard cartridge, no added hardware | Yes, 128 MiB of character ROM | Yes, 1 MB, the most any Sega mapper revision decodes | Yes, 1 MB, the same mapper |
| Dithering | Yes, `--dither`, on by default | Yes, `--dither`, on by default | Yes, `--dither`, on by default |
| Palettes refit as the film changes | Yes, per scene | Yes, per frame, kept while they still fit | Yes, per frame, from 4096 colours |
| Sound with no added hardware | Yes, ADPCM-B on the YM2610 | Yes, 7.8 kHz samples through the PSG's three tone volumes | Yes, 7.8 kHz samples through the PSG's three tone volumes, in mono |
| A silent build that gives sound's room to the picture | Yes, `--silent`. Sound has its own ROM, so leaving it out frees no picture room | Yes, `--silent` | Yes, `--silent` |
| Subtitles from a SubRip file | Yes, white letters with a black edge. A subtitle too long for two lines is shown in parts, never cut | Yes, the same letters burned into the picture, so they cannot be switched off. A subtitle too long for two lines is shown in parts, never cut | Yes, the same letters burned into the picture, so they cannot be switched off. A subtitle too long for two lines is shown in parts, never cut |
| Play and pause | Yes, A. Every other button works while paused, and a jump plays on | Yes, Pause on the console. Every other button works while paused, and a jump plays on | Yes, Start. Every other button works while paused, and a jump plays on |
| Fast forward and rewind | Yes, forward at 2x, 5x and 10x | Hold Left or Right to travel from seek point to seek point. Showing every frame faster is not possible: moving one frame already takes up to 54,000 of a field's 59,736 T-states, so the replay cannot move two | Hold Left or Right to travel from seek point to seek point. Showing every frame faster is not possible, for the Master System's reason |
| Seek | Yes, C and D jump between points 10 seconds apart, `--seek-every` to change | Yes, Left and Right jump between points 10 seconds apart, `--seek-every` to change | Yes, Left and Right jump between points 10 seconds apart, `--seek-every` to change |
| A position bar with elapsed and total time | Yes, for three seconds after any press, paused or not | Yes, with `--menu`, for three seconds after any press, paused or not. Off by default: it keeps 4 of the film's 32 colours | Yes, with `--menu`, for three seconds after any press, paused or not. Off by default: it keeps 4 of the film's 32 colours |
| Restart and stop | Yes. B while the film plays starts it again, and Start stops it | Yes. 1 while the film plays starts it again, and 2 stops it | Yes. 1 while the film plays starts it again, and 2 stops it |
| Sound on and off | Yes | Yes, Up | Yes, Up |
| The film loops at the end | Yes | Yes | Yes |
| A diagnostics overlay | Yes, Select | Yes, Down, with `--menu` | Yes, Down, with `--menu` |
| A fault screen for a corrupt stream | Yes | Yes | Yes |
| A film inside your own game | Yes, `--bundle` emits a drop-in library with the film's subtitles and, as an option, the menu. `examples/cutscene` builds a game from it | Yes, `--bundle` emits a drop-in library with the film's subtitles and, as an option, the menu. `examples/cutscene` builds a game from it | Yes, `--bundle` with `--target gg` emits a Game Gear library with the same parts |
| A preview of what the console will draw | Yes, a video with the sound as the console plays it, or four frames beside their source | Yes, a video with the sound as the console plays it, or four frames beside their source | Yes, a video with the sound as the console plays it, or four frames beside their source |
| An estimate before baking, and a search for the window that fits best | Yes, `neogeomedia.plan` and `neogeomedia.scout` | Yes, `smsggmedia.plan` and `smsggmedia.scout` | Yes, `smsggmedia.plan` and `smsggmedia.scout` |
| A write-timing gate on every build | Yes | Yes | Yes |
| A regression set of films baked on every test run | Yes, six films | Yes, six films | Yes, the same six films baked into the Game Gear window |
| Run on the original hardware | Yes, AES and MVS | Yes, a Master System and a Game Gear | Planned: the Master System cartridge has run on a Game Gear, the native one has not yet |
