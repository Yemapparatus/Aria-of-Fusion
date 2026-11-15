# M6: the title screen and the files' new look (2026-11-15)

The lead, with a picture attached: *"Sounds good. Can we make an official looking title screen and menu UI now? I
made this for you"*. The picture is 1536 x 1024, the "METROIDVania / Aria of FUSION / Randomizer" logo over a
nebula and a castle, with PRESS START under it.

What was built: the kernel's screen (`src/kernel/front.c`, `docs/design/m1-front-end.md` "The screen") now opens on
a **title** -- the lead's picture at the GBA's 240 x 160, PRESS START blinking -- and START goes on to the **files**,
which are drawn over the same picture, dimmed, in framed see-through panels with a bold shadowed font. B at the files
goes back to the title. Nothing else about the screen changed: the same choices, rows, words and rules, so every check
written before it reads the files as it did.

## 1. The picture at the GBA's size

The picture is 3:2, as the screen is, so it is scaled straight down (GdkPixbuf's area-averaging filter, already on
the lead's machine with its WebP loader; nothing was downloaded) and committed as `art/title-240x160.png`; the
original is `art/title-source.webp`. The build reads only the PNG, with Python's standard library.

**VERIFIED** (measured, `tools/title_art.py build`): the scaled picture holds 3859 distinct 15-bit colours; median
cut then k-means bring it to **189** colours; all **600** of its 8 x 8 tiles are different (the starfield and the
nebula see to that), so the art is 600 tiles at 8 bits a pixel, 38 400 bytes, and the blob with its palette and the
44 tiles of the PRESS START box is **41 628 bytes**. No dither: at this size the picture's own gradients survive
15-bit colour, and the pictures sent to the lead on 2026-11-15 were judged by eye before anything was built.

The logo's small lettering survives the scale: "Randomizer" is about 55 pixels wide and readable at 1:1.
**ASSUMED** that it reads as well on hardware as in mGBA: nothing here has run on hardware.

## 2. Where it lives

- `art/title.json`: the picture's paths, the palette entries the art may use (`first_entry` 64, `colours` 192: the
  entries 0-63 are the screen's text and panels) and the PRESS START box in pixels (80,134)-(162,153).
- `tools/title_art.py`: `prepare` (the scale, GdkPixbuf), `build` (the blob; cached under `build/title-art/` by the
  hash of the PNG, the settings and the tool's version), `preview` (what the screen shows, from a blob). The blob's
  format is in the tool's docstring.
- **Region `front_art`** (`layout.json`), 64 KiB at `0x097F0000`, taken from the end of `samus_in_aria`, which nothing
  uses yet. The kernel's own region has 36 KiB free (the kernel is 12.3 KiB of 48), not enough for 41.6 KiB.
  `tools/build_combined.py` places the blob at the region's start in every front-end image and gives every unit
  `AOF_FRONT_ART`; `combined.json` "front_art" records its facts. Other images leave the region as fill.

## 3. The screen

Mode 0, three layers (`front.c`'s header has the full list):

| Layer | What | Where |
|---|---|---|
| BG1 | the art, 8bpp; priority 2 | tiles in character block 1 (the art's 600, then the 44 box tiles), map in screen block 30, palette 64 and up |
| BG2 | the panels; priority 1; alpha-blended over BG1, 12/16 over 5/16 | nine 4bpp frame tiles made at run time after the font in character block 0, map in screen block 29, palette bank 3, scrolled 4 px right and down so a frame runs between text rows |
| BG0 | the text; priority 0 | the kernel's own 5x7 font made bold at run time (each row OR-ed with itself one pixel right), colour 1 on the top four rows and 2 below, a shadow in colour 3 one pixel down and right; map in screen block 31 as before |

- **The title**: BG0 and BG1, the art at full brightness, no text. PRESS START is blinked by swapping the box's map
  entries between the art's own tiles and the box tiles, which hold the art without it (filled in by the tool with
  the mean of a vertical and a horizontal blend of the pixels around the box): on for 40 frames, off for 24.
- **The files**: BG2 on, the art's palette rewritten at 5/16 (a palette write, so the blend stays free for the
  panels), PRESS START off. Two panels frame the files (rows 4-6 and 8-10), a third frames the choices from row 13
  to their last row. The heading is in the selected bank (the gold over orange of the art's PRESS START). The
  confirmation's second line moved from column 4 to 2 so that it fits inside its panel; the help row at the files
  reads `A: CHOOSE    B: TITLE`.
- **Keys**: as before (a key counts when it goes down; keys held when the screen comes up do not count until
  released), so the soft-reset chord, START included, cannot pass the title. START or A on the title goes to the
  files; B at the files goes back.
- **Colours**: `kfront_palette` (`src/kernel/font.c`) holds the backdrop, three per text bank and the panels' four.
- The hand-over already resets every display register (blend, scroll, BG control), palette and VRAM, so nothing of
  the screen reaches a game (`handover.s` step 5).

The screen comes up 8 frames after power-on (**VERIFIED**, frontend-screen: `shown_at_frame` 8 on all five chips),
black until then; the art's 38 KiB is copied word by word from ROM while the display is off.

## 4. What is judged

- `frontend-screen` (rewritten): on all five chips the screen opens on the title and the frame is, **pixel for pixel**,
  the art the image carries, drawn by `title_art.render` from the blob in region `front_art`; and that blob is
  byte for byte the one `title_art.py` makes from `art/title.json`. Past the title: the same rows as before, the
  cursor in the selected colour, DISPCNT BG0+BG1+BG2, BLDCNT 0x0244 and BLDALPHA 0x050C, the art's palette at
  exactly 5/16 of the blob's, a black backdrop, and both files framed. On the zero chip: 80 frames of the title,
  each exactly the art with PRESS START on or off, measured runs on 38 / **off 24** / on 18; B goes back to the
  title at full brightness and START returns. Keys held through power-on leave it on the title. New from the files
  is black from the press to the room, and a frame of the kernel's own after the choice must be black too.
  Mutations: `FRONTEND_SCREEN_MUTATE=no-title` (`AOF_KFRONT_TEST_NO_TITLE`, the screen as it was) fails every
  power-on and the blink; `AOF_TEST_MUTATE=k-front-white` fails the frames before the screen, the files' backdrop
  and the frames after New. Both run and seen failing on 2026-11-15.
- `frontend-menu`: B at the files goes to the title and START comes back; after a soft reset with A held the screen
  stays on the title until A is released.
- `aria-checkpoint` (F and the linked session), `fusion-checkpoint*` (E) and `adventure*`: after Aria's or Fusion's
  soft reset, with the chord still held, the screen is on the title (was: the files). `mars-open` now waits for the
  screen and passes the title instead of pressing A at a fixed frame.
- Every other check reaches the files through `frontend_common.wait_screen` or `adventure_play.wait_screen`, which
  now pass the title with START after releasing every key.
- Unit tests `tools/tests/test_title_art.py` (7): the PNG reader, the blob's header and limits, every pixel an art
  entry, the box changing PRESS START and nothing else, the blob made the same way twice, the dim.

## 5. Not done

- ~~**Sound**~~: built the same day, section 6.
- **No transition**: title to files is a cut, not a fade.
- **The lead's picture only**: other screens (the hero question, the confirmation) use the same panels and font; the
  files carry no hero portraits or play time.
- **Hardware**: everything here is measured in mGBA only.

## 6. The title's music (2026-11-15)

The lead: *"Let's add sound, are you able to roll a 50% chance for each game's main menu theme to play?"*

**Reading** (in `00-lead-directives.md`): "each game's main menu theme" is the music each game's **title screen**
plays -- Fusion's `MUSIC_TITLE` (0x4A, mf `title_screen.c` `PlayMusic(MUSIC_TITLE, 16)`) and Aria's song 27 (cvaos
`GameModeTitleScreenUpdate`, `PlaySong(MUS_27)`). Aria's own file select plays another song, 14 ("Name Entry" in
cvaos's list); if the lead meant that one, it is one number in `front.c`. The theme starts with the title and goes on
through the files; it stops when a choice launches the adventure.

### 6.1 Each game's own driver, run by the kernel

Nothing of either driver is copied or re-implemented: the screen calls each game's own routines where they sit in the
image (`src/kernel/symbols.txt`), while no engine is alive. Its RAM -- IWRAM below `0x03007E00` -- is free then, and
is cleared first, as each game's own start-up clears it.

| | Fusion (its own driver, MP2K data) | Aria (stock m4a) |
|---|---|---|
| Start | `InitializeAudio` 0x08002298, `PlayMusic(0x4A, 16)` 0x08003538 | `InitializeAudio` 0x080D7880, `PlaySong(27)` 0x080D7910 |
| Every frame | `UpdateAudio` 0x080047A8 (tracks, then the mixer) | at the VBlank `m4aSoundVSync` 0x080D8CA8; then `AudioVSync` 0x080D7900 |
| Interrupt | DMA 2: its mixer finds where to write from a count only its DMA 2 interrupt advances, so the screen installs a handler (`front_core.s` `kfront_irq`, ARM) that calls Fusion's own `Dma2IntrCode` 0x080030B8, and waits for the VBlank with the BIOS's VBlankIntrWait | none: m4a restarts its DMA from the VBlank call |
| RAM | `gMusicInfo` 0x030019D0 to the track variables' end 0x03004810; its groups' TrackData at 0x03005430-0x03005630 | 0x030020D8-0x03002C60 and 0x030052E0-0x03006000 |

All of it below the IWRAM top the kernel keeps (0x03007E00 up: stacks, BIOS words, the token) and away from its EWRAM
area (0x0203F000 up). **VERIFIED** (read: mf and cvaos linker scripts). On the MARS base Fusion's routines, its two
sound tables and the title song's entry are byte for byte vanilla's (**VERIFIED**, compared in the MARS ROM and in
the MARS demo image), so the same addresses serve both bases.

At the choice (`go_black`) the display goes off at once and the sound stops **at the next VBlank** -- interrupts
off, both sound DMAs, the FIFOs reset and the routing cleared while the master is still on, then the master and
timer 0 (the hand-over's own order) -- before the save work, which can take more than a frame (Continue copies the
checkpoint's slots) and during which nothing would restart the PCM DMA. The IWRAM the driver used is then cleared
again. The hand-over stops it all again (`handover.s` steps 1-4).

Why at a VBlank, measured: `soma-native` (two images that differ only in the hero units, compared after the same
play) failed with the music in: Fusion's own mixer, in the game that follows, ended with its write position at 54
in one image and 55 in the other. With Aria's theme on the title, or none, the two matched. Stopping Fusion's driver
at whatever cycle each kernel's code reached `go_black` (the two kernels are built differently) left the sound
hardware in a state that moved the next game's mixer by a step; three other repairs were tried and measured to make
no difference (the FIFO reset's order, letting the emptied FIFOs run, putting SOUNDBIAS back) and were not kept.
Stopped at the start of a VBlank, both images end at 55, and so they do after a title 0, 1, 2, 3, 5 or 8 frames
longer (**VERIFIED**, `tools/spikes/title-screen/` and the scratch runs recorded here). What is left: after Fusion's
theme the next game's mixer runs one 16-sample transfer from where it runs after a silent screen (55 against 56) --
the same every time, and not something anyone can hear (**INFERRED**). The stop costs at most one black frame.

### 6.2 The roll

The GBA has no source of chance at power-on: mGBA starts every power-on alike, and nothing may be stored to the chip
at power-on (`m1-front-end.md`). So the roll starts from what changes as the adventure is played: the save
directory's **write counter**, which moves on every New, save, crossing, death and Continue; mixed with the frame
counters a game leaves in RAM before a soft reset (Aria's at 0x02000000, Fusion's at 0x03000002; zero at mGBA's
power-on, whatever the RAM holds on hardware). The mix is a multiply-xorshift hash; its top bit picks the theme
(`front.c` `theme_roll`). Over the counters 0-65535 it gives Aria **50.09 %** of the time, and a run of one theme
is 2.00 long on average -- a fair coin (**VERIFIED**, the check's model of it). A blank chip (counter 0) always
starts with Fusion's.

### 6.3 What is judged (`frontend-music`, `frontend-music-mars-demo`)

Nobody listened: the tracer has no audio output. Measured in the drivers' RAM and the sound registers:

- **R**: over chips whose counter is 0, 3, 5, 6 and 7 the screen reads that counter and rolls exactly the value and
  theme of the check's own model (Fusion for 0, Aria for the others); both themes come up.
- **F, A**: on the chip that rolls each theme, from the frame its title song's header is in its player, **all 240
  frames** of the sequencer -- Fusion's track group (its TrackData head and five tracks' variables), Aria's player 0
  (its info and seven tracks) -- are byte for byte what the game's **own title screen** has on the same frame after
  its own call, measured on a selector image of the same base (Fusion's intro skipped with START; Aria booted with
  SELECT). **VERIFIED** on both bases: 0 of 240 frames differ, at offset 0. And the driver plays: master enable and
  FIFO DMA on, the PCM buffer loud and different from look to look; for Fusion, its DMA 2 count running round its
  buffer (20, 31, ... 86), which only the kernel's interrupt handler can make it do.
- **K**: still playing 30 frames into the files; then Continue on a file with a castle checkpoint: the first dark
  frame may still play (the stop waits for the VBlank), and on every dark frame after it before the hand-over -- the
  save work's -- the master enable, both sound DMAs and IME are off.
- Mutations (each run and seen failing, 2026-11-15): `no-music` fails F, A and K; `fusion-always` fails R and A;
  `no-stop` fails K.

**Not covered**: whether it sounds right (no one heard it); a soft reset's roll (its frame counters are not zero);
hardware.
