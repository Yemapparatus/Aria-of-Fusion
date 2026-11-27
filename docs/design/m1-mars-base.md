# M1 on MARS: the combined image built on MARS's base patch

Status (2026-11-11, overnight, no lead available): the combined image can now be built on **MARS's 0.14.1 base
patch** as a variant beside the vanilla-based image. On it the lead's crossing (Sector 1 west tube to the Dance Hall's
edge and back), saved progress on both sides and the save-chip proofs all hold, measured by the same checks the
vanilla-based image passes. The vanilla-based image is byte-identical to what it was (`make demo`: SHA-1
`0a3bcf9f90bbd1a6b9a4b486013200bdd582354a`, unchanged).

**Update, 2026-11-11 (later the same day; section 19 is the record):** the lead approved the per-seed patcher's
Python packages, the patcher now runs here, and `make demo-mars` builds on a **seeded** base (`mars-demo`: MARS's base
patch plus the demo seed `seeds/demo-open.json`). With that seed's starting kit Samus walks from the tube room through
room 20 into Sector 1's main hall (`mars-open`). Two things in this document were wrong and are corrected in section
19: the blocks in room 20 are **Screw Attack blocks**, not bomb blocks, and the way from the cave back up into the
tunnel was not found, so that route looks one-way.

**What does not hold on the bare base** (no per-seed data): the station is not open from the tube room. Samus reaches
one further room (room 20) and back; the way on is closed by Screw Attack blocks and a morph-ball passage, and MARS's
default start has neither. The goal "walk on into two further rooms" is **not met** on the bare base (section 9).
MARS's openness comes from its seed data (starting items and location, shuffled items), which needs the per-seed
patcher (sections 11 and 19).

All addresses are **vanilla** Fusion (USA, `AMTE`) addresses unless marked **MARS address** (valid in the MARS-patched
Fusion only). Claims are tagged **VERIFIED** (measured or read in this session; the method is named), **INFERRED** or
**ASSUMED**. Everything measured here ran in mGBA 0.10.5 with its HLE BIOS (the headless runner or the save-chip
tracer). **Nothing has run on hardware.**

Sources read: `ref/mars-fusion-asm` at commit 32a9896 (the source of exactly this release; GPL-3.0), its `mf_u.sym`,
`ref/mars-patcher-py` (GPL-3.0), the mf decomp (MIT). No line of MARS was copied into this project: our code calls
MARS's routines by address and re-states vanilla's own door formula from the vanilla disassembly.

## 1. What exists now

| Piece | Where |
|---|---|
| The base table: vanilla (default) and mars, with the patch's config key and hashes | `layout.json` "fusion_bases" |
| Base loader: applies the patch with `tools/bps.py`, checks both SHA-1s, explains what is missing | `tools/fusion_base.py` (`list`, `check`, `write`) |
| Build option | `tools/build_combined.py --fusion-base mars`, `make combined BASE=mars` |
| Per-base guards and patch selection | `tools/patchspec.py` ("bases", "guards"; `check` covers every available base) |
| Per-base engine symbols | `tools/units.py` (`base=NAME` on a `symbols.txt` line) |
| MARS code paths in the Fusion unit | `src/fusion/crossing.c`, `src/fusion/hooks.s` (`AOF_FUSION_MARS`), one new patch in `src/fusion/patches.json` |
| The MARS demo | `make demo-mars` writes `build/demo/aria-of-fusion-demo-mars.gba` |
| Checks | `tools/emu_checks/mars_base.py`: `mars-build`, `mars-arrival`, `mars-roundtrip`, `mars-held-keys`, `mars-progress`, `mars-ownership`, `mars-station` |
| Deliberate breakage for checks | `AOF_TEST_MUTATE` (`tools/emu_checks/_common.py`, section 8) |
| Evidence | `tools/spikes/mars-base/scout.py` (now also a whole-function view, `build/mars-base/functions.json`) |
| Configuration | `MARS_BASE_PATCH` (`config.example.env`), reported as optional by `make check-env` |

## 2. How the base is chosen and guarded

- **Choice.** `--fusion-base vanilla|mars` (default vanilla; `layout.json` "fusion_bases".default). Emulator checks
  pass `fusion_base=` to `_common.build_variant()`, which names their images with a `-mars` suffix, so vanilla images
  and results are never mixed with MARS ones.
- **The patch is never committed.** It is read at build time from the file named by `MARS_BASE_PATCH` (default
  `ref/mars-release-0.14.1/extracted/bin/m4rs.bps`, the git-ignored download). `tools/fusion_base.py` refuses it
  unless its SHA-1 is `ad9eb9b2...6601`, applies it to the verified Fusion ROM with `tools/bps.py` (which checks the
  three CRC32s), and refuses the result unless it is 8,388,608 bytes with SHA-1 `78707cc1...d072` (both recorded in
  `layout.json`). Applying takes about 0.1 s, so nothing is cached. VERIFIED (`python3 tools/fusion_base.py list`).
- **Missing patch.** The vanilla build and all its checks work as before; `make demo-mars` and `make combined
  BASE=mars` stop with one sentence that names the key and the path; the `mars-*` checks print `SKIP` with that
  reason and do not fail `make test`; `make check-env` lists the key as optional. VERIFIED (run with
  `MARS_BASE_PATCH=build/nope.bps`). A file that is there but is not the recorded patch (another release, a damaged
  download) is not "missing": the build stops naming both SHA-1s, and every `mars-*` check FAILs with that reason
  instead of skipping, so a wrong download cannot make the MARS checks vanish from `make test`. VERIFIED (verifier,
  with the first 1000 bytes of the patch as `MARS_BASE_PATCH`).
- **Guards.** Every Fusion patch is checked against the bytes of the base it is applied to. A patch may say
  `"bases": [...]` (default: every base) and `"guards": {"mars": {...}}` for a base whose bytes differ; `"guard"` is
  the vanilla-bytes guard used for every other base. A site whose bytes differ under MARS and that has only a vanilla
  guard stops the build (unit test `test_apply_uses_the_base_guard_and_skips_other_bases`). Guards are hashes; no
  byte of the ROM or of the patch is in any committed file.
- **Symbols.** A `symbols.txt` line may end in `base=mars` or `base=vanilla`: the symbol exists only on those bases,
  so code that needs a MARS address fails to link on vanilla and the reverse. A name may appear once per base.
- **Code paths.** A base has a family and build defines (`AOF_FUSION_MARS=1` for mars, nothing for vanilla); the
  Fusion unit's MARS paths are inside `#ifdef AOF_FUSION_MARS` / `.ifdef AOF_FUSION_MARS`. The vanilla build gets no
  new define, so its object code is unchanged: VERIFIED (`make demo` SHA-1 unchanged after every change).
- **A third base** (a later MARS release) is data: a `layout.json` entry (config key, two hashes, family mars), plus
  a guard in `"guards"` for each site whose bytes moved and `base=` lines for each MARS address that moved
  (`mars_SetSamusExitPos` will move: it lives in MARS's free space). Code changes only if the new release changes
  behaviour we rely on. `make guards` checks every patch against every base available here.

## 3. Patch sites (13 Fusion sites in an image with both units and the save layer, plus the test probe)

Bytes: whether the guarded bytes differ under MARS (`scout.py`, VERIFIED). Function: whether MARS changes any byte of
the vanilla function that contains the site (`mf_u.sym` extents, `functions.json`, VERIFIED); "nearby" means the
change is elsewhere in that function and was read.

| Site | Vanilla | Bytes under MARS | Decision on MARS |
|---|---|---|---|
| `fusion-init-dispcnt` | 0x080007A0 | same; InitializeGame untouched | unchanged and still right |
| `fusion-entry` | 0x0800088A | same; InitializeGame untouched | unchanged and still right |
| `fusion-lr-gate` (kernel) | 0x08000824 | same | unchanged and still right |
| `fusion-roomreset-keep-door` | 0x08064B80 | **2 bytes differ**: MARS put a `nop` at 0x08064B84 ("prevent new game init from wiping door id") | **not needed: MARS already does it**. `"bases": ["vanilla"]`. Its other job (standing pose, facing, the record's security level) moves to `fusion-mars-exit-pos`, minus the security level (section 6) |
| `fusion-mars-exit-pos` (new) | 0x08064E38, MARS bytes `ldr r5,=gSamusData; bl SetSamusExitPos; b 0x08064E5C` | MARS only (`"bases": ["mars"]`, MARS guard `25215656...c129`) | **new**. MARS places Samus at its `StartingLocation` on every first room load of a game, which every arrival is. The hook places an arrival at its door (section 6) and lets every other room load run MARS's routine |
| `fusion-exit-area-connection` | 0x0806937C | same; ConnectionCheckAreaConnection untouched | unchanged and still right (section 7) |
| `fusion-exit-handover` | 0x0800DD4C (jump-table word) | same; MARS's change in InGameHandler is at 0x0800DF38 (nearby, a weapon-graphics call) | unchanged and still right |
| `fusion-resume-door` | 0x08064D50 | same; RoomReset changed nearby (0x08064B84, 0x08064E38) | unchanged in bytes, different in what follows: its door-tail target 0x08064E28 now runs into MARS's start-location code, which `fusion-mars-exit-pos` handles |
| `fusion-resume-sprites` | 0x0800F6B4 | same | unchanged and still right |
| `fusion-file-select-load` | 0x08080664 | same; Sram_CheckLoadSaveFile untouched | unchanged and still right |
| `save-f1-fusion-firewall` (kernel) | 0x08004C54 | same; SramWrite untouched | unchanged and still right; MARS adds no other chip store (section 5.4) |
| `save-f2-fusion-keep-backup` (kernel) | 0x0807FC0C | same; the boot validation (0x0807FB84-) is untouched, MARS changed only 0x0807FB4C-0x0807FB83 in front of it | unchanged in bytes, **different in meaning** for game over (section 5.5) |
| `save-f3-fusion-two-files` (kernel) | 0x0807FCEE | same | unchanged and still right |
| `test-probe-fusion-softreset-check` (test unit) | 0x080008B4 | same | unchanged (not used by any MARS check) |

## 4. Engine symbols the kernel and the Fusion unit name

| Symbol | Vanilla | Decision on MARS |
|---|---|---|
| `fusion_crt0`, `fusion_init_lr_erase`, `fusion_init_lr_title` (kernel) | 0x080000C0, 0x0800082C, 0x08000870 | unchanged and still right |
| `fusion_init_after_dispcnt`, `fusion_area_conn_body`, `fusion_ingame_case0`, `fusion_spriteload_body`, `fusion_checkload_body`, `fusion_roomreset_loading` | resume points | unchanged and still right (bytes equal) |
| `fusion_roomreset_after_door` | 0x08064B88 | not used on MARS (its patch is vanilla-only) |
| `fusion_roomreset_door_tail` | 0x08064E28 | bytes equal up to 0x08064E37, then MARS code: **different in meaning**, handled by the new patch |
| `fusion_roomreset_exitpos_done` (new, `base=mars`) | 0x08064E5C | bytes equal in both bases; where MARS's code branches back |
| `mars_SetSamusExitPos` (new, `base=mars`) | **MARS address 0x0808E6D4** | MARS's routine (in freed intro code), read from the `bl` at 0x08064E3A |
| `Sram_InitSaveFile` | 0x080803E4 | **changed, same call**: MARS's `NewGameInit`, rewritten in place. Still the right call for a fresh arrival; it now gives MARS's starting state (section 6) |
| `PlayRoomMusicTrack` | 0x080715AC | **changed, same meaning**: MARS's `SetRoomMusic(area, room)`, reordered; still queues the room's track and runs its sound events |
| `Sram_BackupCurrentFile_Unused` (`base=vanilla`) | 0x0807FB48 | **gone on MARS**: MARS reuses the address for the opposite copy (`Sram_RestoreBackupSaveFileAfterReload`: EWRAM backup over EWRAM main, for its game-over reload). Re-pointed: the MARS exit does vanilla's two steps itself (section 5.2) |
| `WriteMostRecentFileBackupToSram` (new, `base=mars`) | 0x08000D34 | bytes equal in both bases; the second of those two steps |
| `SetLanguage`, `ColorFadingStart`, `ColorEffectCopyPalramToEwramPal2And1`, `FadeAllSounds`, `CheckPlayNewMusicTrack`, `SramWriteUnchecked`, `SramCheck`, `SramWrite_ToEwram`, `unk_7fdb0`, `Sram_CheckLoadSaveFile` | | unchanged and still right: their bodies are byte-identical (VERIFIED, comparing 0x2C-0x200 bytes from each entry). MARS's fast-doors change at 0x0806E848 is in the door-hatch fade, not in the black fade the exit uses (fade-out still 10 frames) |
| `SramWrite_WorldData` | 0x0807FEA4 | **changed, same call**: MARS saves its whole bit array of collected minor locations (0x02037200, 0x280 bytes) instead of vanilla's per-area tank lists. Still the right call: it is what MARS's own save does |
| `sSaveData*Pointers`, `sDefaultButtonAssignments`, `sDefaultBootDebugOptions`, `sAreaDoorPointers` | ROM data | unchanged (bytes equal; MARS's door table for area 1 equals vanilla's, and `crossings/fusion.json` holds against MARS's door tables: `mars-build`) |
| `gEventCounter` | 0x03000B87 | same RAM, **different meaning**: MARS's event 0 is "no particular event" (`null-event.s`); its progress lives in its own flags |
| `gEquipment_securityHatchLevel` | 0x0300131D | same RAM, **different meaning**: a bit mask of unlocked levels on MARS (`security-unlock.s`), not a level 0-4 |
| `gUnk_3000be3`, `gIsLoadingFile` | 0x03000BE3, 0x03000B8B | same RAM; MARS also reads them (start location, save pad, navigation pad). Our use is unchanged |
| `gSamusData`, `gSamusData_position` (new, `base=mars`) | 0x03001244, 0x0300125A | plain RAM, as vanilla |
| all other RAM symbols | | unchanged and still right |
| Unit RAM `fusion_xing_*` (EWRAM 0x020334F0-0x020334F8) | | unchanged; one more byte, `fusion_xing_place` (0x020334F8, MARS only). MARS's own new RAM is in IWRAM 0x03005630-0x030079FF (`main.s` FreeIWRam); nothing of MARS's source names 0x0203xxxx other than its new-game fills (VERIFIED, grep). The slice lies in the BG3 decompression buffer like before; INFERRED safe for the rooms an arrival and an exit load, ASSUMED for rooms MARS's seed data may edit |

## 5. Saving on leaving and resuming on arriving, on MARS

### 5.1 What a MARS save holds

The same 0x1200-byte file, written by the same `SramWrite_ToEwram` (byte-identical) and MARS's `SramWrite_WorldData`.
MARS keeps its progress where vanilla's save already looks: major locations, story flags, X barriers and eye doors in
the 12 bytes from 0x030006AE (`MiscProgress`, saved by vanilla as sprite globals), and the collected minor locations
as a bit array saved whole at file offset 0xF80. VERIFIED by reading `inc/structs.inc` and `src/optimization/
item-check.s`, and by `mars-progress`, which pokes major locations, story flags and a minor-location bit each cycle
and finds them after every return (and compares the bit array in full).

### 5.2 Leaving

`fusion_leave` (`src/fusion/crossing.c`) is unchanged except one step. Vanilla calls `Sram_BackupCurrentFile_Unused`
(0x0807FB48: DMA EWRAM main to EWRAM backup, then 0x08000D34). On MARS that address holds MARS's game-over helper,
which copies the other way and writes nothing to the chip. Calling it would write no live copy at all (mutation
`mars-backup-routine`: `mars-progress` fails at cycle 1, the directory shows nothing live). So on MARS the exit copies
the EWRAM main copy to the EWRAM backup copy word by word and calls `WriteMostRecentFileBackupToSram` (0x08000D34,
unchanged), which writes the backup slot through the F1 firewall; then `SramCheck` and the directory flag as before.
The committed copy (the main slot) is not written. VERIFIED (`mars-progress`, `mars-ownership`).

### 5.3 Resuming

Unchanged: the live copy is read with Fusion's own reader, checked with Fusion's own test, swapped into the main
buffer, loaded by `Sram_CheckLoadSaveFile` (byte-identical, its MARS-changed callee loads MARS's bit array), and
swapped back. Placement differs (section 6): MARS's door tail would put a loading game's first room at MARS's start
location, so the resumed arrival also goes through `fusion-mars-exit-pos`.

### 5.4 The save chip: F1 to F3 and no other path

MARS's source writes the chip nowhere: no store to 0x0E000000, no new call of `SramWrite` or its loop
(VERIFIED, grep of `ref/mars-fusion-asm`). The traced proof on the MARS image: `mars-ownership` (three chips, six
crossings each, four hand-overs through normal boots: 89,256 and 80,014 traced stores, every one from a save-layer
store instruction into its writer's rows; every chip load from RAM; F1 drops nothing Fusion meant to store; F3's file
C mirror equals the chip) and `mars-progress` (six sessions including MARS's own new game and a file-select load).
VERIFIED (emulator).

### 5.5 What MARS's own features now do to the live copy (not built; D4)

- **Game over, after a resumed arrival.** MARS's game-over reload copies the EWRAM backup copy over the main copy
  before loading (`start-location.s`, so that warp-to-start cannot lose a save). With F2 the EWRAM backup copy is the
  live copy. So a MARS continue loads the live copy, which was written at the tube's mouth: Samus reappears there,
  touching the tube, and **crosses straight into the castle**. VERIFIED once (scratch run, blank chip, one round trip,
  energy 0 and the dying pose poked, A at the game-over screen: Samus loaded in room 49 at x 200 in the load pose,
  then the hand-over, then Soma in 03-23). The vanilla-based image continues from the committed copy (or, without
  one, from the same live copy) and stays in the tube room (`m1-fusion-track.md` 14.6). Surprising but not a hang
  and no progress is lost. Fix belongs to the commit/restore work (D4); a cheap mitigation would be to write the live
  copy with the arrival's position instead of the exit's (not done: it changes what the vanilla image writes).
- **Game over, after a fresh arrival** (no live copy, no station save): MARS's own new game starts (its map-screen
  briefing, Main Deck). VERIFIED once (scratch run). As on the vanilla-based image.
- **Warp to start** (MARS's sleep-menu option): writes MARS's start location into the EWRAM main copy (the committed
  copy) and loads it, so it reloads the last station save at the start location, or MARS's new game without one.
  INFERRED from `start-warp.s`. Run by the verifier (tracer, chip all 0xFF, one round trip with energy poked to 55,
  then pause, L, "Yes"): Samus lands in **Main Deck room 0** (MARS's `StartingLocation`, the docking bay) with
  energy 55, i.e. her current state; the kernel directory is unchanged (Fusion live, file 0); three bytes of
  Fusion's own rows changed, every store owned (ownership classifier: 0 violations). From there blind walking
  reaches Main Deck rooms 3 and 6 at once: this is MARS's open station. A way back from the Main Deck to the tube
  room (and so to the castle) was not found or tried; with the defaults it would cross room 20 from the far side,
  which is closed by the same blocks (INFERRED). VERIFIED in the emulator only.
- **Station save after an arrival**: as on the vanilla-based image (`m1-fusion-track.md` 14.5). INFERRED.

## 6. A MARS arrival: what state, and why

**Fresh arrival** (no valid live copy; every first arrival after a power-on). `fusion_arrive` calls
`Sram_InitSaveFile`, which on MARS is MARS's `NewGameInit`: MARS's starting items (with the base defaults: energy
99/99, no missiles, no beams or suits, security bit mask 0b00001, all maps), cleared progress flags, MARS's
`StartingLocation` (Main Deck room 0) and its minimap. SamusInit copies the same starting items into gEquipment.
Then, as on vanilla, area, room and door come from the arrival record, Samus is drawn, the room's music is queued and
play starts on the first main-loop pass.

- **Event.** Set to 0. MARS has no story counter to restore: event 0 is its "no particular event"
  (`null-event.s`), its story flags are separate and a new game clears them. The record's `event` field (vanilla
  story state) is not used on MARS.
- **Security.** Left as MARS's starting items give it. On MARS gEquipment's security byte is a bit mask of unlocked
  levels; the record's `security` field is a vanilla level (0 = level 0) and would mean "nothing unlocked" on MARS
  (the mutation `check:mars-station-no-security` shows that this keeps the tube room's blue hatch shut). Not used.
  Decision, recorded here: **on MARS an arrival record's `event` and `security` fields do not apply**; a fresh
  arrival has MARS's own new-game state, which is what a seed's starting items will set.
- **Position and pose.** MARS keeps `gLastDoorUsed` through RoomReset's new-game branch by itself (the `nop` at
  0x08064B84), so the vanilla keep-door hook is left out. MARS's `SetSamusExitPos` would put a first room's Samus at
  `StartingLocation` (x 1600, y 479: mutation `mars-exitpos` shows exactly that, pose 57 "facing the screen"). The
  new hook places her at the arrival door's exit by vanilla's formula (x = xStart*64 + (xExit+8)*4,
  y = (yEnd+1)*64 + yExit*4 - 1) and, for a fresh arrival, standing and facing into the room.

VERIFIED (`mars-arrival`): power-on to the tube room, every frame black until the fade-in (frames 1-3 judged below row
126 as for every power-on, section A.5 of `m1-crossing-prototype.md`), Samus at (224, 575) through door 107,
standing, facing right, in game, event 0, security bits 1, energy 99/99, missiles 0, maps 0x7F; in game 14 frames
after power-on, fading in at 19, first lit frame 21, in play at 29, moving under RIGHT at 32: exactly the frames of the
vanilla-based image's `fusion-arrive-tube`. Game
modes seen: in game only; no movement lock (gPreventMovementTimer 0), so no message box holds her.

**One thing on screen that the vanilla image does not show:** MARS's room-name banner ("Sector 1 (SRX)") at the
bottom of the screen for a few seconds after the arrival. It is MARS's own area display, not a message box; Samus is
controllable while it shows. VERIFIED (screenshots `build/mars-explore/arr-60.png`, `arr-139.png`).

**Resumed arrival**: as on vanilla (section 5.3), then `fusion-mars-exit-pos` places her at the door. VERIFIED
(`mars-progress`, `mars-roundtrip`).

## 7. Leaving: the exit and MARS's connection handling

MARS's base patch does not touch `ConnectionCheckAreaConnection` or the area-connection table (literal 0x0806945C
holds the same pointer in both bases). The per-seed patcher's elevator and sector-shortcut shuffles
(`mars_patcher/mf/connections.py`) rewrite door records' destinations and the area-connection table (repointed, the
literal rewritten); door indices stay in list order. Our exit hook runs at the function's entry and matches the door
by (area, room, door index) before any table is read, so a listed exit always becomes a crossing whatever a seed
links behind it. INFERRED (reading). Consequence for a seed generator: a tube used as a crossing is no longer a
sector shortcut, and its partner tube still leads into the tube room by Fusion's own connection (Fusion-to-Fusion
travel into an arrival room is ordinary). VERIFIED for the base patch alone: `mars-roundtrip`, `mars-held-keys`.

## 8. Checks and mutations

`make test` runs them with the others (module `mars_base`, between the hand-over and save checks). Times measured on
the lead's laptop, each check alone, image builds included (about 45 s together). The whole `make test` from the
same tree: 86 unit tests and 42 emulator checks, all passing, in 193 s (it was 148 s before; budget about 240 s).
VERIFIED.

| Check | Sessions | Time | What it proves |
|---|---|---|---|
| `mars-build` | none | 2 s | the image is the MARS base plus our reported sites only; the right site set; crossing data valid on MARS's doors |
| `mars-arrival` | 1 | 2 s | section 6 |
| `mars-roundtrip` | 3 | 12 s | `crossing-roundtrip-fusion` on MARS: ten crossings, black only within 60 frames, no front-end mode, cycles 2-5 identical in frames and memory |
| `mars-held-keys` | 1 | 2 s | `crossing-held-keys` on MARS |
| `mars-progress` | 6 | 18 s | `crossing-progress` on MARS, plus MARS's own progress (section 5.1) |
| `mars-ownership` | 4 | 6 s | `save-ownership` on MARS |
| `mars-station` | 1 | 2 s | section 9 (pins what is open and closed with the defaults) |

Left out, to keep `make test` near its budget: `crossing-roundtrip-aria` and `crossing-native-save` on MARS (the
Aria side and Aria's own save are unchanged by the Fusion base), the `fusion-*` track checks (their content is
covered by `mars-arrival`, `mars-roundtrip` and `mars-progress`), `save-survival`, `save-directory`, `save-baseline`,
the hand-over checks and the boot baselines (they compare with vanilla Fusion frame for frame, which a MARS image
cannot equal; the kernel is the same code).

**Mutations** (each run with its own `--out`; `AOF_TEST_MUTATE` breaks the images a check builds, in the image file
under `build/`, or asks the check to break its own run):

| Mutation | What it breaks | Result |
|---|---|---|
| `mars-exitpos` | MARS's bytes put back at 0x08064E38 | `mars-build` FAIL (site not a long jump); `mars-arrival` FAIL (x 1600, y 479, pose 57: MARS's start location); `mars-roundtrip` and `mars-held-keys` FAIL (no crossing: Samus is not in front of the tube) |
| `mars-backup-routine` | the exit calls 0x0807FB48 (MARS's routine at the vanilla address) instead of 0x08000D34 | `mars-progress` FAIL (cycle 1: nothing live in the directory, the cycles stop) |
| `f1-firewall-off` | Fusion's SramWrite back to its own bytes | `mars-ownership` FAIL in all four sessions (first violation: a Fusion store at 0x08004C78 to chip 0x7FE0 from a PC that is no save-layer writer) |
| `check:mars-station-no-security` | security bits poked to 0 at the arrival | `mars-station` FAIL (the hatch into room 20 stays shut) |

Reproduce, e.g.: `AOF_TEST_MUTATE=mars-exitpos python3 tools/test_emu.py --out build/mut-exitpos mars-arrival`.

## 9. How far the station is open with the base patch's defaults (`mars-station`)

VERIFIED (emulator, `mars-station` and scratch runs; clip values read from RAM, `gBackgroundsData` 0x03000084):

- **Open:** the tube room's right-hand hatch (door 105; a blue hatch, level 0, which MARS's default security bit
  mask 0b00001 opens) into **room 20**, and back through door 106 into the tube room. The tube itself is the crossing.
- **Closed:** everything beyond room 20. Room 20 is a cave: two columns of blocks (clip value 0x59, x 7-8,
  rows 6-7) right behind the entrance, then a passage one block high (x 14-18) that needs the Morph Ball; both exits
  lie behind the same passage. The beam and missiles do not break the blocks (missiles poked: VERIFIED). Running
  jumps for 300 frames get no further than block x 6.
- **Corrected on 2026-11-11 (section 19):** this section first called them bomb blocks and said a bomb breaks them.
  They are **Screw Attack blocks**: a bomb and a power bomb only reveal them (the "0x800A afterwards" seen that night
  was the revealed block, still solid, which is why the ball could not pass), and a spin jump with Screw Attack
  breaks them (VERIFIED, screenshots and `mars-open`). On the bare base no walk into rooms 0 or 17 is possible.
  **The goal "two further rooms" is not met on the bare base.**
- **For comparison:** the vanilla-based image also reaches room 20 and no further from the tube room (`fusion-
  unlisted-doors`, `crossing-progress`). With the base patch alone, the tube room's surroundings are closed by items,
  not by story. What makes MARS open is its seed data: starting items, starting location and item placement (section
  11). INFERRED.

## 10. The MARS demo: how to play it, what you will find

```sh
make demo-mars   # build/demo/aria-of-fusion-demo-mars.gba; prints SHA-1 a35d5be01f5248e9eb1358d624770146423d97c2
```

It is the image `mars-roundtrip`, `mars-arrival`, `mars-held-keys` and `mars-station` test, byte for byte (compare
`image_sha1` in `build/test/mars-roundtrip/summary.json`). Play it as `m1-crossing-prototype.md` A.1 says, with these
differences:

- Samus starts with MARS's defaults: **99 energy and no missiles** (the vanilla demo gives 10). Her beam works; the
  status screen and HUD are MARS's (a different item layout).
- On arrival MARS shows the room-name banner "Sector 1 (SRX)" at the bottom for a few seconds; you can move at once.
- The minimap shows Sector 1 with every map downloaded (MARS's default "maps downloaded" is all areas).
- Shoot the hatch on the right and walk into room 20: a cave you cannot leave except back the way you came (section
  9). Everything else in the station is out of reach from here.
- The crossing to the Dance Hall and back looks and times exactly as on the vanilla demo (section 12).
- **The pause screen's L button** opens MARS's "Warp to start?" (cursor on No). Yes takes Samus, as she is, to the
  Main Deck's docking bay, MARS's open station; no way back from there to the tube room was found (INFERRED closed
  by room 20's blocks), and a power cycle starts a new adventure (section 5.5).
- **If Samus dies** after having been to the castle once, the "continue" puts her back at the tube's mouth and she
  crosses into the castle at once (section 5.5). Without a castle visit, the continue starts MARS's own new game.
- Every power-on starts a new adventure, as with the vanilla demo.

## 11. What needs the per-seed patcher (not run here; its Python dependencies are not approved, Q2)

Everything that makes MARS a randomizer rather than a nonlinear base: starting items (`StartingItems` at 0x0828D2AC,
same format as gEquipment), starting location (`StartingLocationPointer`), major and minor item placement, tank
amounts, security levels behind hints, elevator and sector-shortcut shuffles, room names, title text, credits. All
are data the patcher writes at fixed MARS addresses (`main.s` reserved pointers at 0x087FF000). INFERRED (reading).
For this project the starting items matter first. The lead chose the patcher over seed data written by our build
(2026-11-11, `00-lead-directives.md`); section 19 records the patcher running here and what the demo seed needs:
not Morph Ball and Bombs, as first written here, but Screw Attack, Morph Ball and Space Jump.

## 12. Measured crossing times: vanilla-based and MARS-based images

`crossing-roundtrip-fusion` and `mars-roundtrip`, five cycles each, emulator (frames at 59.73 Hz):

| Leg | Measure | Vanilla base | MARS base |
|---|---|---|---|
| Fusion → Aria | fade-out (trigger to first black) | 10 | 10 |
| | black frames | 29-30 | 29-30 |
| | trigger to response | 50-51 | 50-51 |
| Aria → Fusion | fade-out | 1 | 1 |
| | black frames | 16 | 16 |
| | trigger to response | 28 | 28 |

Identical. `mars-progress` (tracer, L+R in two cycles): black 29-30 into the castle, 16 back, every crossing within
the 60-frame budget. VERIFIED.

Independent re-measure by the verifier (runner, a screenshot every frame, a frame counted black only when every
pixel is 0; none of the checks' helpers): three round trips on the `make demo-mars` image, 30, 29, 29 black frames
into the castle and 16, 16, 16 back. VERIFIED (emulator). The verifier's other runs on the MARS demo, all in the
tracer: LEFT held from power-on (crossing at frame 62) and RIGHT held on every Aria arrival, four round trips on a
patterned chip with Samus's energy poked to 42 after the first: kept on every return, directory "file 0, Fusion
live", every store owned. A chip left by the vanilla-based demo after two crossings, loaded into the MARS demo, and
the reverse: both power on into a fresh adventure (D3: MARS's 99 energy and 0 missiles, or vanilla's 10 missiles; a
fresh Soma), cross and come back normally. The two demos write the same save layout and Fusion's file format, but a
MARS file means something else (its own progress flags, its bit array at file offset 0xF80); the demos never load a
committed Fusion file at power-on, so moving a chip between them loses nothing the demo uses. Loading one demo's
committed Fusion file in the other's file select (reached only through Fusion's title) is not checked and is not
expected to make sense. VERIFIED for the power-on paths; INFERRED for the file select.

## 13. Hardware

Not run on hardware. The MARS paths add nothing a real GBA treats differently from the emulator: one 8-byte Thumb
long jump at a 4-aligned site, word copies in EWRAM, and calls of MARS's and Fusion's own routines. The save chip is
reached only through the existing save layer. INFERRED. MARS itself is played on hardware by its users (ASSUMED).

## 14. Not done, open problems

1. **The station is not open from the tube room with the defaults** (section 9); two further rooms were not reached.
2. **Game over after a crossing re-crosses into the castle** on MARS (section 5.5). *Superseded (section 17): a
   death now goes to the kernel's restore.*
3. Station saves and MARS's other menus with live copies: not run. Warp to start was run once by the verifier
   (section 5.5); there is no check for it.
4. The `fusion-*` track checks, `crossing-native-save`, `save-survival`, `save-directory` and the Aria-start round
   trip were not run on MARS (section 8).
5. A seed (per-seed patcher) was not built or tested.
6. The unit's EWRAM slice was not checked against rooms that seed data edits (section 4).
7. No hardware.

## 15. What other documents should now say (not edited here; their owners decide)

- **README.md** (what exists): "The combined image can also be built on MARS's 0.14.1 base patch (`make demo-mars`,
  `make combined BASE=mars`; the patch is a local file named by `MARS_BASE_PATCH`). On it the crossing and saved
  progress hold (`mars-*` checks); with the base patch's defaults the station around the tube room is closed by items.
  See `docs/design/m1-mars-base.md`." And `make test` now runs 42 emulator checks (35 plus 7 `mars-*`, which are
  skipped without the patch) and 86 unit tests.
- **CLAUDE.md** (build and test): `make test` "86 unit tests, rebuild, then emulator checks (about 3.5 minutes; the
  `mars-*` checks are skipped without the local MARS patch)"; add `make demo-mars`; under Addresses: "an address valid
  only in the MARS-patched Fusion is written 'MARS address'; `symbols.txt` lines for one base carry `base=`".
  Under Legal: "MARS's base patch is read from a local file at build time (`MARS_BASE_PATCH`), checked by the SHA-1s in
  `layout.json`, never committed."
- **THIRD-PARTY.md**: MARS (Metroid Advance Randomizer System), mars-fusion-asm, GPL-3.0, commit 32a9896, release
  0.14.1 base patch `m4rs.bps`: **not included**; read at build time from a local download and applied; its SHA-1
  and the patched ROM's SHA-1 are recorded in `layout.json`. Our code calls MARS routines by address
  (`SetSamusExitPos`, MARS address 0x0808E6D4) and copies no MARS source lines. mars-patcher (GPL-3.0) was read for
  how seeds change connections; nothing from it is included.
- **architecture.md** AD-18/AD-22 and section 6: the "base" step of the pipeline exists as `--fusion-base`, with
  per-base guards and symbols as data (section 2 here); the arrival record's story fields are vanilla-only.
- **00-lead-directives.md**: nothing (no new decision by the lead). Open for the lead: whether the build may write a
  few seed data words itself (starting items) so the MARS demo's station opens before the per-seed patcher is
  approved.

## 16. Reproduce

```sh
make check-env                       # MARS_BASE_PATCH ok (or optional/missing)
python3 tools/fusion_base.py list    # both bases and whether each can be built
make guards                          # every patch against every available base
make demo-mars                       # the MARS demo
python3 tools/test_emu.py mars-build mars-arrival mars-roundtrip mars-held-keys mars-progress mars-ownership mars-station
python3 tools/spikes/mars-base/scout.py   # sites, symbols and whole functions under MARS (build/mars-base/)
```

## 17. The front end on MARS (2026-11-11, stage 2 of "save points, two files, and the front end")

The Fusion track's front-end work (`m1-fusion-track.md` section 15) is shared code: the same patches, hooks and C
apply on both bases, with the same guards. VERIFIED (byte comparison of the vanilla and MARS-patched ROMs): MARS
changes none of the bytes at the new sites (`Sram_QuickSave` 0x0807F3AC and its 164 bytes; AgbMain's jump-table words
0x08000278-0x080002B3; `WriteMostRecentFileToSram` 0x08000D08; `SoftReset` 0x080008EC). Inside AgbMain MARS changes
only the call at 0x08000634 in the game-over case (its `ReloadFromGameOver`, `start-location.s`), which the death
hook never reaches.

| Front-end piece | On MARS | How shown |
|---|---|---|
| Power-on to the kernel's screen, New, the crossing, the `mars-*` checks | unchanged, all passing | `make test` |
| Station save = checkpoint (F4) | works as on vanilla: committed slot written between begin and commit, Aria rolled forward | `fusion-checkpoint-mars` D |
| Death -> kernel restore | works; **section 5.5's "game over re-crosses into the castle" is gone**: MARS's game-over reload is never reached | `fusion-checkpoint-mars` B, F, G |
| Soft reset -> the kernel's screen; Continue (entry 0x7FFE) | works; a MARS file loads through `Sram_CheckLoadSaveFile` (unchanged by MARS) and RoomReset's loaded-file branch, which does not pass MARS's `SetSamusExitPos` (MARS address 0x0808E6D4), so Samus is on the save pad, not at MARS's start location | `fusion-checkpoint-mars` E |
| Frame counts | identical to vanilla (15.6) | both summaries |

What MARS still does differently (not changed; small and recorded):
- **Warp to start** (pause screen, L; MARS `start-warp.s`, `@ReloadAtStart`): writes MARS's start location into the
  EWRAM main copy of the file in use and reloads it through `Sram_ChecLoadSaveFileWithBlank` (0x08080968). It stores
  nothing to Fusion's slots (section 5.5: only Fusion's own 0x7000 block, as any first room) and does not touch the
  checkpoint or the directory: it is a Fusion-only teleport with the state of that EWRAM copy. After a station save
  that copy is the saved state, so the warp can carry Samus back to an earlier Fusion state than the one she had,
  while Soma's live copy stays as it is. INFERRED from the source; not run in this stage. Closing it would need a
  hook in MARS's code (a MARS address); left for the lead, since the warp is a MARS feature a seed may want.
  **Superseded 2026-11-26** (the lead: "Warp to start loses anything not done since the last save";
  `m15-swap-anywhere.md` 14): in images with the hero units the dialogue's Yes path no longer reaches
  `@ReloadAtStart`; the kernel's warp restores the checkpoint for both worlds and sets the hero down at MARS's
  StartingLocation.
- **MARS's game-over reload** (`Sram_RestoreBackupSaveFileAfterReload` at 0x0807FB48, MARS address of the routine
  replacing vanilla's) is dead code now.
- Nothing else of MARS writes the chip (section 5.4, unchanged).

Section 14 items 2 and 3 are superseded: game over goes to the checkpoint; station saves are checkpoints and were run.

## 19. The seeded base: MARS's patcher runs, and the demo's station opens (2026-11-11)

Done by the orchestrator in an ordinary session, after the lead approved the patcher's Python packages
(`00-lead-directives.md`, "The MARS patcher's Python packages approved"). Emulator only, as everything else here.

### 19.1 What exists

- **The packages.** Six wheels, pinned by file name, size and SHA-256 in
  `third_party/mars-patcher-pydeps/wheels.json` (jsonschema 4.26.0, frozendict 2.5.1, attrs 26.1.0, referencing
  0.37.0, rpds-py 2026.9.1, jsonschema-specifications 2025.9.1; 592,697 bytes together; for CPython 3.12 on x86-64
  Linux). `make mars-pydeps` (`tools/pydeps.py install`) downloads exactly those files from PyPI into
  `.tools/mars-pydeps/` (git-ignored), refusing any file whose size or SHA-256 differs; it resolves no dependencies,
  so nothing unpinned is ever fetched. VERIFIED (installed here; the machine had no pip, which is why the tool
  exists).
- **The patcher runs in place.** `tools/mars_seed.py` starts MARS's patcher (the clone at `ref/mars-patcher-py`,
  commit 3a250c8; config key `MARS_PATCHER`) in a child Python with `-I -B`, with only the package folder and the
  patcher's `src` on its path, and points its base-patch lookup at the same local `m4rs.bps` the `mars` base uses
  (the clone does not carry it). A seeded ROM takes about 0.7 s and is byte-identical on every run. Nothing is
  written inside the clone (`git status` there is clean). VERIFIED.
- **Seed files are ours.** `seeds/demo-open.json` is a short description (placement "vanilla", starting items, seed
  hash); the tool builds MARS's patch data from it and from the patcher's own location list, read at build time.
  None of the patcher's data is copied into this repository.
- **A third Fusion base, `mars-demo`** (`layout.json` "fusion_bases"): family `mars`, patch format `mars-patcher`,
  the seed file, and the SHA-1 of the seeded ROM. It says `"like": "mars"`: it uses the `mars` base's guards and
  `base=` symbol lines, because the patcher changes seed data and not the code our patches touch; every guard is
  still checked against the seeded ROM's own bytes (`make guards`: all ok on vanilla, mars and mars-demo). The
  seeded ROM differs from the bare MARS ROM in a few thousand bytes of data. VERIFIED.
- **`make demo-mars` builds on `mars-demo`** (`DEMO_MARS_BASE`), and `adventure-mars` and the new `mars-open` test
  exactly that image. The bare `mars` base and all its `mars-*` checks are unchanged.

### 19.2 The schema takes 23 of the patcher's 24 major locations

The patcher's own location list has 24 major sources; its schema requires exactly 23. A source left out keeps the
base patch's default (the patcher skips it: read in `mf/item_patcher.py`). The demo seed leaves out
`AUXILIARY_POWER`, the last one, which holds an infant Metroid; `required_metroid_count` is 0. Which one real seeds
leave out was not found. ASSUMED harmless for the demo.

### 19.3 What room 20 really needs (VERIFIED, scratch runs with the tracer, clip map read from RAM)

Room 20 is 34 by 34 blocks. From the tube room's hatch (left, rows 5-8):

1. **Four Screw Attack blocks** at blocks (7..8, 6..7). A bomb or a power bomb reveals them and leaves them solid;
   a spin jump with Screw Attack breaks them.
2. **A tunnel one block high** (row 8, x 14-18): Morph Ball.
3. The tunnel ends over a **pit**: there is no floor right of x 17 at that height. The ball drops about ten rows
   onto a platform over lava (row 18).
4. **The upper exit, door 42** (top right, rows 5-8) leads to room 0, Sector 1's main hall. From the platform it
   is a climb of ten rows up a shaft: Space Jump (`mars-open` does this).
5. **The lower exit, door 43** (bottom right, rows 27-30) leads to room 17 and lies below the lava's surface. Not
   tried.

So the tube room is reached, in the original game's design, only by a late-game Samus: Fusion puts its sector
shortcuts behind Screw Attack. Starting kits tried, in order: Morph Ball, Bombs, Missiles, Charge Beam, Hi-Jump
(stopped at the blocks); plus Power Bombs (blocks revealed, not broken); plus Screw Attack (through the blocks and the
tunnel, then stuck at the bottom of the cave); every ability (out through door 42).

### 19.4 The way back was not found

From the cave to the tube room Samus must enter the tunnel from its right-hand mouth, which is one block high with
a five-row drop under it. Tried and failed, all scripted: a jump straight up the shaft with a morph in mid-air
(morphing stops the rise; the ball's own jump tops out about 38 units below the mouth); flying in level with Space
Jump from the right (the spinning Samus is stopped two blocks short by the overhang at row 6, and a ball released
there falls below the mouth before it gets under cover). INFERRED from those runs and the clip map: this route is
one-way, tube room to station, unless a technique not tried here does it. **In the demo, a Samus who has dropped into
the cave cannot walk back to the castle.** She can still die or use Continue to return to the last save.

Sector 1's save room (room 19) is eleven doors from room 20 by the door table (20, 17, 8, 45, 13, 12, 16, 36, 18,
28, 21, 19); it was not walked. All 54 rooms of Sector 1 but one are connected to room 20 by doors. VERIFIED (door
table read with `tools/fusion_doors.py`); whether each door is passable was not checked.

### 19.5 The demo seed

`seeds/demo-open.json`: every item where the original game has it; Samus starts with **every ability**, every
security level and every map, 99 energy, 10 missiles, 10 power bombs. It is a walkabout kit, not a randomizer
seed: it exists so the station side of the demo is not one room deep. Change the list and `make demo-mars` tells
you the new ROM hash to record in `layout.json`.

### 19.6 Checks

- **`mars-open`** (new, about 12 s, the `make demo-mars` image): the screen, New, the kit read from RAM, then the
  walk of 19.3 into room 0 with the hero's position asserted at each stage. Deliberate breakage
  `AOF_TEST_MUTATE=check:mars-open-no-screw` (Screw Attack bit cleared after New): FAIL, "stopped at x 417".
  VERIFIED both ways.
- **`adventure-mars`** now runs on the seeded demo image. It needed one honest change: on the MARS family the
  comparison of Samus's save state no longer includes vanilla's per-area tank lists, which MARS replaces with its
  own saved array (already compared as its own region). With the seed's data the vanilla count bytes are non-zero
  and pointed the comparison at memory MARS does not save. The vanilla check is unchanged.
- **Skips:** both checks SKIP when the base patch, the patcher clone or the packages are absent, and FAIL when all
  are present but the seeded ROM is not the recorded one.
- Unit tests: `tools/tests/test_mars_seed.py` (seed files, the patch data built from a synthetic location list, the
  package pins, unsafe archive members, the "like" rule).

### 19.7 Open, for the lead

- **How a tube should work as a crossing.** As the original rooms stand, the lead's own example (walk from Sector 1
  through a side tube into the Dance Hall) needs Screw Attack and a way up into the tunnel that was not found.
  Options: (a) edit room 20 through the seed's level edits, which MARS's patcher supports (remove the four blocks,
  open the tunnel, bridge the pit), so the tube is an ordinary two-way door; (b) keep the rooms and let the
  randomizer's logic treat tube rooms as late-game, one-way places; (c) put the demo's crossing on a different
  Fusion exit. Room edits "as far as necessary" are approved; which rooms and how is not decided.
- **The demo kit.** Every ability is the bluntest way to open the station. A smaller kit works only together with
  option (a).
- Not run: the lower exit through the lava, the walk to a Fusion save station, MARS's warp to start on the seeded
  base, a real randomized seed.

