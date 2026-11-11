# Cross-engine sound prototype (xsound-proto)

Status: prototype, 2026-11-11, one-hour push. Test-only code; nothing in the normal build changes. Builds on
`port-cross-sound.md` (which did the same by RAM pokes). Addresses are vanilla GBA bus addresses unless marked
"combined".

Files:
- `src/kernel/testhooks/xsound/` (test unit, built only with `--test-hooks xsound`): `xsound.c`, `xsound_hook.s`,
  `symbols.txt`, `patches.json`, `unit.json`.
- `tools/spikes/xsound-proto/xsound_run.py` (drives one engine, logs the mixer every frame), `summary.py`.
- Outputs in `build/xsound-proto/` (`aria-route.json`, `fusion-room.json`, screenshots beside them).

## Result in short

Real code now plays one game's sounds through the other game's driver, in play, with the room music running:

- **Aria plays Fusion's beam, jump and hurt** through Aria's own `MPlayStart` (0x080D9A64), on the players Soma
  uses (2, 4, 6), from a RAM copy of the Fusion header with the priority rescaled to Aria's scale. Same samples and
  lengths as the research measured; Aria's music player 0 kept the same header and status and had its 3 channels
  busy in every logged frame. VERIFIED (emulator, below).
- **Fusion plays Soma's swing, jump and voice** through Fusion's own `InitTrack` (0x080045A8), on groups 3, 2 and 7,
  with the same kind of header copy. The track-count hazard is guarded: a foreign header with more tracks than the
  group holds is refused before `InitTrack` is called. VERIFIED (emulator, below).
- Priority rules work across games: a lower-priority foreign sound is refused while a higher one plays on the same
  slot, and the first sound carries on. VERIFIED (one case per engine).

Not done: nobody listened (no audio capture); Aria's per-player volume fade state (`gMPlayVolume`, which `StartSong`
resets) is not touched; the reversed-sample type 0x20 still plays forwards in Aria.

## How it works

### The per-frame hook (same sites and guards as front-probe, own copy)

- Aria: a long jump at `SoftResetCheck` 0x08000950 to `xs_aria_softreset_hook`, which redoes the 4 displaced
  instructions around a call of `xs_aria_step()` and resumes at 0x08000958 (the front-probe pattern, copied).
- Fusion: a long jump at `SoftresetCheck` 0x080008B4 to `xs_fusion_softreset_check()`, which runs the command and
  then redoes `SoftresetCheck` exactly (mf `src/softreset.c`).
- So the unit cannot be built together with front-probe, save-probe, fusion-to-aria, aria-to-fusion, samus-proto or
  samus-gfx (they patch the same sites). VERIFIED (`grep` of their `patches.json`).

### The mailbox and the header copies

EWRAM 0x0203FF00 (16 B mailbox), header copies at 0x0203FF10 + 16 x slot (one per player or group, up to 2 track
pointers). This is inside the kernel front end's 4 KiB (0x0203F000-0x0203FFFF), which the front end uses only while no
engine runs (`src/kernel/kernel_front.h`). Commands: `[0] = 1` plays built-in sound `[1]` (0-2); `[0] = 2` plays
foreign id `[1] | [2] << 8` from the foreign game's own sound table on host slot `[3]`. `[12]` must hold 0x58 or the
command is ignored, because **Fusion boots with this area 0xFF-filled**: the first build ran a stray command 0xFF at
boot (harmless, it only answered "bad argument"). VERIFIED (first `fusion-builtin.json`: `box_before` read
0xFF bytes plus the unit's reply bytes; Aria showed zeros). Results: `[4]` 1 started, 2 lost on priority,
3 refused (tracks), 4 bad argument; `[5]` priority written, `[6]` foreign tracks, `[7]` slot capacity, `[8..11]` copy
address, `[13]` engine; `[0]` cleared last. That this RAM is unused by either game in play is ASSUMED beyond these
runs (the logged copies and the games ran without fault; nothing else was checked).

### Aria host (`aria_start`)

1. Read the player's `info`, track array and `numTracks` from `gMPlayTable` 0x0827CCD8 (ROM, translated by the build).
2. Priority on Aria's scale: `40 + (p - 128) * 60 / 127` (Fusion 128-255 to Aria 40-100, linear, as the research
   proposed; the map is a design value). Beam 195 becomes 71, jump 164 becomes 57, hurt 128 becomes 40.
3. `StartSong`'s rule (cvaos `src/code_080D73B8.c`): start if the player is paused or idle, or the playing header's
   priority is <= the new one; else report "lost".
4. Copy the header (8 + 4n bytes, n clamped to the player's track count as `MPlayStart` would) with the new priority
   byte, then `MPlayStart(info, copy)`. The copy must live as long as the sound: `StartSong` reads the playing
   header's priority byte later.

### Fusion host (`fusion_start`)

1. Read `pTrack` and `maxAmountOfTracks` for the group from `sMusicTrackDataRom` 0x080A8CDC.
2. Priority on Fusion's scale: `128 + (a - 40) * 127 / 60`, clamped 128-255. Swing and jump 50 become 149, voice 45
   becomes 138, landing 40 becomes 128.
3. **Track-count guard:** refuse when the header has more tracks than the group holds (`InitTrack` zero-fills
   0x50 x tracks bytes and never reads the capacity). Refuse rather than clamp: Fusion copies the track count from
   the header. Also refused above 2 tracks, the size of this prototype's copy buffers.
4. `InitTrack` applies its own priority check on flagged groups (track `+0x1D`, current priority in track byte 3);
   the unit repeats it only to report "lost". Then copy the header and call `InitTrack(track, copy)`.

## Measurements (mGBA 0.10.5 through `tools/emu.py`, plain runner, about 10 s each)

Images: `build/xsound-proto/img-sel/combined.gba` (`--test-hooks xsound --boot-selector`; Aria reached by SELECT, then
the aria-route steps to "Soma in control", frame 3873, room 0x08D0EF9C combined) and
`build/xsound-proto/img-fusion/combined.gba` (`--test-hooks xsound --cold-boot-arrival fusion:s1-west-tube`, 420
frames). Both runs ended "ok" with no watchdog failure. Screenshots show Soma in the castle and Samus in the tube room.
A channel's owner is matched to a player's track (Aria, channel +0x2C) or a group's track variables (Fusion, channel
+0x28; stride 0x50 ASSUMED).

Aria (`aria-route.json`; music player 0 header 0x08C8392C combined, status 7, before and after):

| Command | Slot | Prio | Status | Frames on a channel | Samples (combined) | Music channels |
|---|---|---|---|---|---|---|
| Fusion beam 0xC8 | 2 | 71 | started | 32 | 0x0812B614, 0x0812CE14, 0x0812D244, 0x0812D674 | 3 in 70/70 frames |
| Fusion jump 0x7E | 4 | 57 | started | 2 | 0x0811AB98 (type 0x20), 0x0811A384 | 70/70 |
| Fusion hurt 0x88 | 6 | 40 | started | 9 | 0x0811B124 | 70/70 |
| beam, then 5 frames later hurt 0x88 on player 2 | 2 | 40 | **lost** | beam went on, 28 more frames | the beam's 4 | 40/40 |
| Fusion dying 0x8E (5 tracks) on player 7 (1 track) | 7 | 100 | started, clamped to 1 track | 9 | 0x0811B124 | 40/40 |

Mixer volumes of the foreign channels were non-zero (for example beam 20/19, hurt 79/77, envelope 255). VERIFIED.

Fusion (`fusion-room.json`; group 0 flags 0x82030102 and header 0x08258C50 before and after):

| Command | Group (cap) | Prio | Status | Frames on a channel | Samples (combined) |
|---|---|---|---|---|---|
| Aria swing 201 | 3 (2) | 149 | started | 12 | 0x08BAB158 (as vanilla Aria) |
| Aria jump 185 | 2 (2) | 149 | started | 11 | 0x08B8B868 |
| Aria voice 402 | 7 (1) | 138 | started | 11 | 0x08AE99E8 |
| jump, then 5 frames later landing 187 on group 2 | 2 (2) | 128 | **lost** (flagged group) | jump went on | 0x08B8B868 |
| Aria song 2 (7 tracks) on group 7, 3, 0 | 7 (1), 3 (2), 0 (10) | 149 | **refused** each time, music untouched | 0 | none |

The room music had a channel in every frame of the first three commands. During the later commands it had none for
about 55 frames, starting before the jump was sent and ending on its own: INFERRED a rest in the room music (group 0's
header and flags were unchanged and its channel came back without help). Song 2 on group 0 was refused by the
2-track buffer limit, not by the capacity guard.

Not measured: sound output; a hero's own sound calls (the commands came from the script, not from Samus or Soma code);
long play; Aria's `gMPlayVolume` (if a player's fade state were mid-fade, the foreign sound would inherit it; ASSUMED
harmless here because the players were idle).

## What a real sound table for each hero needs beyond this

1. **A build-time generator** (promote `tools/spikes/cross-sound/cross_sound.py`'s reader): rows of (host, foreign id,
   slot, priority) in a data file; emit a `ForeignSound` table of combined header addresses and the header copies
   **in ROM** (written into the image at build time, never committed) instead of RAM. RAM copies were a shortcut;
   ROM copies need no RAM and no lifetime care.
2. **The capacity assertion at build time** for Fusion hosts (tracks <= `maxAmountOfTracks`), keeping the run-time
   refusal as a second line.
3. **Callers.** Samus in Aria: hook Fusion's `SoundPlay` 0x0800270C once (about 90 call sites go through it) and map
   ids through the table; also `SoundStop`/fade calls (charge-beam loop, which must stop when the button is let go;
   not looked at). Soma in Fusion: a `cross_sound_play(aria_id)` for the Soma code, and the same for Aria's stop
   calls (`m4aSongNumStop`-style) for looping sounds.
4. **Aria's volume state:** reset `gMPlayVolume[slot]` (step 0, current 0xFF0) as `StartSong` does; its address is
   not yet known (static in cvaos `code_080D73B8.c`).
5. **Slot choice per sound** and a check that the music player is never chosen; Samus's sounds with no Soma
   counterpart (charge, missile, morph) need a slot plan (Aria player 7 has 6 ids and 1 track).
6. **Priority map** decided by listening with the lead, and the type 0x20 decision (accept forwards or build
   reversed sample copies plus voice-group copies; jump and morph).
7. **Multi-track sounds** (Samus dying, 5 tracks): Aria clamps to the player's track count, so a real table needs a
   player with enough tracks (player 1 has 5) or accepts the first track only.
8. **Where the mailbox idea goes:** nowhere. The real path is a direct call from the hero's code; the mailbox and the
   EWRAM area are test plumbing.

## How to rerun

```sh
python3 tools/build_combined.py --test-hooks xsound --boot-selector --out-dir build/xsound-proto/img-sel
XS_ROUTE=1 python3 tools/spikes/xsound-proto/xsound_run.py aria build/xsound-proto/img-sel/combined.gba aria-route 0 1 2 0/5 0x88:2/40 0x8E:7/40
python3 tools/build_combined.py --test-hooks xsound --cold-boot-arrival fusion:s1-west-tube --out-dir build/xsound-proto/img-fusion
python3 tools/spikes/xsound-proto/xsound_run.py fusion build/xsound-proto/img-fusion/combined.gba fusion-room 0 1 2 1/5 187:2/40 2:7/20 2:3/20 2:0/20
python3 tools/spikes/xsound-proto/summary.py build/xsound-proto/aria-route.json
```

A command is `n` (built-in sound), `id:slot` (foreign id on a host slot), with an optional `/frames` to log.

Side finding: the Aria cold-boot arrival `aria:dance-hall-03-23` reached play with **every** Aria music player paused
(status 0x80000000) for 1400 frames, so that room had no music. VERIFIED (`build/xsound-proto/probe_players.py` run on
`img-aria`). Whether that room has no music in vanilla, or the cold-boot arrival skips the music start, was not
checked.
