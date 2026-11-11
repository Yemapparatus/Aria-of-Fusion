# MARS base scout

Evidence for the roadmap's "Fusion side builds on MARS" step. Spikes are not the build. Outputs go to
`build/mars-base/` (git-ignored).

| Script | What it does | Time |
|---|---|---|
| `scout.py` | Applies MARS's release base patch (`m4rs.bps` 0.14.1, a local git-ignored download under `ref/`) to the user's Fusion ROM with `tools/bps.py`, writes `build/mars-base/fusion-mars.gba`, and reports which of this project's Fusion patch sites and engine symbols the patch changes. Prints no game bytes. | ~3 s |

## What was found (2026-11-11)

- VERIFIED (`tools/bps.py apply`, all three CRC32s checked): the patch applies to the project's Fusion ROM (source
  CRC32 6C75479C) and gives an 8 MiB image with CRC32 D28E3C0F. Fusion with MARS still fits Fusion's 8 MiB, so the
  image layout does not change.
- VERIFIED (`scout.py`): the patch changes 356,855 bytes in 1,035 ranges. Its last used byte is at 0x087FF04F.
- VERIFIED (`scout.py`): of the six Fusion sites the crossing prototype patches, five are byte-identical under MARS
  (0x080007A0, 0x0800088A, 0x0806937C, the word at 0x0800DD4C, and the kernel's 0x08000824). One is changed:
  `fusion-roomreset-keep-door` at 0x08064B80 (2 of its 8 guarded bytes). The Fusion track document already expected
  this site to need re-pointing for MARS.
- VERIFIED (`scout.py`): of the 19 Fusion ROM symbols the kernel and Fusion units use, 17 have unchanged first
  32 bytes. Two differ: `Sram_InitSaveFile` (0x080803E4) and `PlayRoomMusicTrack` (0x080715AC). Whether they still do
  what the arrival code needs was not checked.
- VERIFIED (one emulator run, mGBA 0.10.5, 28 s of game time): the bare base-patched Fusion, with no per-seed data
  from mars-patcher, boots to the title, and START then A reaches the game: main game mode 3 with MARS's opening
  navigation text on screen. Nothing further was played.

## Re-run after the shared-save work (2026-11-11, later the same day)

- VERIFIED (`scout.py`): the project now patches 12 Fusion sites in a release image (kernel 4, Fusion unit 8). MARS
  changes one of them, the same `fusion-roomreset-keep-door` at 0x08064B80. The three save-chip sites (0x08004C54,
  0x0807FC0C, 0x0807FCEE) and the three new Fusion sites (0x08064D50, 0x0800F6B4, 0x08080664) are byte-identical
  under MARS.
- VERIFIED (`scout.py`): of 33 Fusion ROM symbols now used, 4 differ in their first 32 bytes: the two above, plus
  `fusion_roomreset_door_tail` (0x08064E28; MARS's start-location code is at 0x08064E38) and
  `Sram_BackupCurrentFile_Unused` (0x0807FB48), the routine the Fusion exit uses to write the live copy. What MARS
  put there was not read.

## What MARS does at the changed places (read in `ref/mars-fusion-asm` @ 32a9896, GPL-3.0)

- VERIFIED (reading `src/randomizer/start-location.s`): MARS replaces one instruction at 0x08064B84 with a `nop`,
  "Prevent new game init from wiping door id". That is what our `fusion-roomreset-keep-door` hook does for an
  arrival, so on the MARS base the door part of that hook is not needed; only setting the pose and the security
  level has to move elsewhere. MARS also places Samus from its own `StartingLocation` record at 0x08064E38 when the
  first-room flag (0x03000BE3) is 0, and starts the room's music there.
- VERIFIED (reading `src/nonlinear/new-game-init.s` and `inc/functions.inc`): MARS rewrites the new-file routine at
  0x080803E4 (our `Sram_InitSaveFile`, MARS's `NewGameInit`) to give the seed's starting state. INFERRED: an arrival
  on the MARS base should call it as now and gets MARS's starting items; the arrival record's `event` and `security`
  fields then need rethinking, because MARS replaces Fusion's event counter with its own progression.
- VERIFIED (reading `src/nonlinear/music.s`): MARS keeps a routine at 0x080715AC with the same arguments (area,
  room), reordered and renamed `SetRoomMusic`. INFERRED: our music call keeps working.

## What this does not show

- The combined image has not been built on the MARS base. That needs a `base: mars` choice in the build with its own
  guards, the one site re-pointed, and the two changed functions read against `ref/mars-fusion-asm`.
- A real seed needs mars-patcher, whose Python dependencies are not approved for download yet (question Q2).

## Built on (2026-11-11, later the same night)

The base is now a build option (`--fusion-base mars`, `make demo-mars`); the decisions for every site and symbol and
the checks are in `docs/design/m1-mars-base.md`. `scout.py` now also writes `build/mars-base/functions.json`: for every
Fusion site and code symbol we use, the vanilla function that contains it (extents from `ref/mars-fusion-asm/mf_u.sym`)
and how many of its bytes MARS changes. It reads MARS-only patches through their `"guards"` entry.
