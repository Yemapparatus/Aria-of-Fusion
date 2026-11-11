# M1 crossing prototype, stage 2: the Fusion track

Status: stage 2 of 4 of the M1 crossing prototype, Fusion side (2026-11-11, overnight), extended by stage 2 of
"progress survives a crossing" (section 14, same night). It builds on the kernel
contract in `m1-crossing-prototype.md` section 8. The Aria side is a separate track (`m1-aria-track.md`).

All addresses are **vanilla** Fusion (USA, `AMTE`) GBA bus addresses. Fusion is not moved in the combined image, so
they are also the image addresses. Claims are tagged **VERIFIED** (measured or read in this session; the method is
named), **INFERRED** (reasoned from verified facts) or **ASSUMED** (not checked). Everything measured here was
measured in the headless runner only (mGBA 0.10.5, HLE BIOS). Nothing has run on hardware.

## 1. What exists now

The player can walk from Fusion into Aria and back.

- **Arrival.** When the kernel reports a pending arrival into Fusion, Fusion goes from its start-up straight into play
  in the arrival room. The screen stays black throughout. Samus enters through the arrival door, placed by Fusion's
  own room load, standing and facing into the room, with a fresh new-game state.
- **Exit.** When Samus walks into a listed exit door, Fusion runs its own fade to black and then calls the kernel
  hand-over with the linked arrival id. It never loads a Fusion room for that door. Doors that are not listed behave
  as before.

The lead's example works both ways with both hook units in one image: Sector 1 west tube → Dance Hall `03-23` →
tube. VERIFIED (emulator, `fusion-lead-example`). That check also runs the Aria track's hooks.

**Update (shared-save stage, section 14): progress now survives a crossing.** Leaving writes Samus's complete save
state to the live copy; arriving resumes from it when the kernel says it is valid, and otherwise starts Fusion's new
game as described below. Sections 1-13 describe the first prototype and are kept as they were except where marked.

The unit is now 1,784 bytes at 0x09800000 (`fusion_hooks`), with eight guarded patches and 8 bytes of RAM (section
14.2). It was 1,084 bytes with five patches and 6 bytes of RAM before (1,060 at the end of the first track; stage 3
added the arrival's music start, `m1-crossing-prototype.md` A.5).

## 2. Patched sites

| Patch (`src/fusion/patches.json`) | Site | Kind | What the site holds in vanilla | Hook | Registers free at the site (from the disassembly) |
|---|---|---|---|---|---|
| `fusion-init-dispcnt` | 0x080007A0, 8 B | longjump r0 | `InitializeGame`'s first store: `DISPCNT = DCNT_BLANK` (forced blank, shows white) | `fusion_hook_init_dispcnt`: writes `DISPCNT = 0` (black backdrop) when an arrival into Fusion is pending (`kernel_peek_arrival` bit 15 clear), otherwise 0x80 as vanilla; resumes at 0x080007A8 | r0-r3, r12. r0 and r1 are rewritten before they are read again (0x080007A8, 0x080007BA). r2 is not read before 0x080007CC, r3 not before the epilogue. lr was pushed at 0x08000798 |
| `fusion-entry` | 0x0800088A, 10 B (a 2 mod 4 site) | longjump r3 | `InitializeGame`'s epilogue `add sp,#4; pop {r3}; mov r8,r3; pop {r4-r7}; pop {r0}` (`bx r0` at 0x08000894 becomes unreachable) | `fusion_hook_init_tail`: re-does the epilogue, calls `fusion_arrive()`, then `pop {r0}; bx r0` back to `AgbMain` 0x08000236 | r3, which the displaced `pop {r3}` reloads. The C call happens after r4-r8 are restored, and C preserves them |
| `fusion-roomreset-keep-door` | 0x08064B80, 8 B | longjump r0 | `RoomReset`'s new-game branch: `movs r0,#0; strb r0,[r4] (gPreviousCutscene); strb r0,[r5] (gLastDoorUsed); ldrb r1,[r1] (gCurrentDemo)` | `fusion_hook_roomreset_door`: with the one-shot arrival flag equal to 1 (any other value is treated as vanilla), skips `gLastDoorUsed = 0`, clears the flag and calls `fusion_arrival_pose()`; otherwise as vanilla; resumes at 0x08064B88 | r0, which the displaced code rewrites. r2 and r3 are not read before the call at 0x08064B9A (the path through 0x08064B92 is a call too). r1 is live and saved around the C call. lr was pushed at 0x08064AEC |
| `fusion-exit-area-connection` | 0x0806937C, 8 B | longjump r3 | Prologue of `ConnectionCheckAreaConnection(y, x)`: `push {r4-r7,lr}; mov r7,sl; mov r6,r9; mov r5,r8` | `fusion_hook_area_connection`: `fusion_try_exit(y, x)` runs first. Exit taken → return TRUE to the caller. Otherwise re-does the prologue and resumes at 0x08069384 with the original r0/r1 and lr | r2 and r3 (two arguments). The vanilla body writes r3 at 0x08069388 before reading it |
| `fusion-exit-handover` | 0x0800DD4C, 4 B | word | `InGameHandler`'s jump-table entry for `gSubGameMode1 == 0` (0x0800DD68, the room load) | `fusion_hook_ingame_case0` (even address, as vanilla's entries; the dispatch is Thumb `mov pc, r0` at 0x0800DD40): a pending crossing exit (`fusion_xing_exit` high half exactly 1, the form `fusion_try_exit` writes) → `kernel_handover(id)`; anything else, including a stray non-zero word → `bx` to 0x0800DD68 | r0 holds our address, r1 the table base. Vanilla case 0 reloads r0 first and never reads r1 |

Facts behind the table:

- **Disassembly.** Every site, every displaced instruction, the dispatch at 0x0800DD38-0x0800DD40 and the jump-table
  entries were read with `arm-none-eabi-objdump -M force-thumb` on the vanilla ROM. Every patched site was read again
  in the built image. VERIFIED.
- **Engine addresses.** Each function and global in `src/fusion/symbols.txt` was checked in at least one of these
  ways (VERIFIED):
  - the mf decomp's `@brief` addresses and `linker.ld`;
  - a disassembled prologue (`Sram_InitSaveFile` 0x080803E4, `SetLanguage` 0x080A13D0, `ColorFadingStart` 0x0806E108,
    `ColorEffectCopyPalramToEwramPal2And1` 0x0806CF0C, `FadeAllSounds` 0x080027E8);
  - a literal pool read from the ROM (`Sram_CheckLoadSaveFile` 0x08080664 for the default button assignments
    0x085822C8, the boot-debug defaults 0x085822E4 and its list of flags; `ConnectionCheckAreaConnection` for
    `sAreaDoorPointers` 0x0879B894).
- **Guards.** Every site carries a SHA-1 guard of its vanilla bytes (`make guards`: ok). Removing any one of the five
  patches makes a Fusion check fail: in a mutation run, the vanilla bytes were put back at each site of the built
  arrival image and the check helpers flagged all five. VERIFIED, emulator.
- **No overlaps.** No site overlaps the kernel's L+R gate (0x08000824-0x0800082B) or the test-hook site 0x080008B4.
  `make combined` checks this. VERIFIED.

### 2.1 RAM owned by the unit

| Address | Size | Use |
|---|---|---|
| 0x020334F0 | u32 | `fusion_xing_exit`: 0 = none, `0x10000 \| arrival id` = a crossing exit is fading out |
| 0x020334F4 | u8 | `fusion_xing_keep_door`: one-shot "the next new-game room load keeps `gLastDoorUsed`" |
| 0x020334F5 | u8 | `fusion_xing_arrival`: local index of the arrival being set up, read by `fusion_arrival_pose` |

These bytes are the last 16 of the provisional "kernel RAM in Fusion" block of architecture 3.4
(0x02033000-0x020334FF).

- `InitializeGame` zero-fills this RAM at every start-up, so zero means "nothing pending". INFERRED from mf
  `src/init_game.c`.
- After a cold boot that runs 600 frames to the title, all 16 bytes are still zero (`fusion-cold-boot`). After an
  arrival they are back to zero, through a walk into a second room (`fusion-arrive-md`). VERIFIED, emulator.
- All 16 bytes are also zero after the hatch walk into Sector 1 room 20 and after a vanilla area connection into
  Sector 3 (a whole-area load of tilesets and maps), both in `fusion-unlisted-doors`. VERIFIED, emulator.
- Not watched yet: a long play session, a save, an elevator, or the MARS image. Architecture 3.4 asks for that canary
  run (SP-08K).
- Because the slice is only provisional, both hooks that read it accept only the exact values the unit writes
  (`0x0001xxxx` for the exit, 1 for the keep-door flag), so a stray write there cannot by itself turn an ordinary door
  into a hand-over. A stray write can still make the exit hook's own stores be skipped or misread; that is what the
  SP-08K watch has to rule out.

## 3. Arrival

### 3.1 Sequence

| # | Where | What | Tag |
|---|---|---|---|
| 1 | Kernel | Hand-over (or a cold-boot arrival). The token names `0x0000 \| local` | contract |
| 2 | `InitializeGame` 0x080007A0 | Pending Fusion arrival → `DISPCNT = 0`. The kernel left palette RAM zeroed and `ClearGfxRam` zeroes it again, so the backdrop is black instead of the white of forced blank | VERIFIED: 0 forced-blank frames through a crossing (17-18 in vanilla) |
| 3 | `InitializeGame` | Vanilla: RAM clears, IRQ set-up, `Sram_ReadAll`, audio, the L+R test. The kernel's gate sees the still-pending token and keeps the erase-all-saves prompt away | VERIFIED: L+R held through a crossing never reaches mode 6 (`fusion-f2f-handover`) |
| 4 | Epilogue hook → `fusion_arrive()` | `kernel_take_arrival(FUSION)`, exactly once per start-up and after the L+R test (contract 8.1). Cold boot, local 0, or a bad record → return, and the vanilla title follows | VERIFIED: local 0 still reaches the title with no white frame (probe) |
| 5 | `fusion_arrive()` | The new-file state the title and file select would have built, then the arrival (3.2). `gMainGameMode = IN_GAME`, sub-modes 0 | VERIFIED by the checks |
| 6 | `AgbMain` → `InGameHandler` case 0 → `InitAndLoadGenerics` | First room load of a game (`gUnk_3000be3 == 0`): graphics cleared, HUD loaded, `SamusInit` gives the new-game equipment, `RoomLoad` | vanilla |
| 7 | `RoomReset` hook | Keeps `gLastDoorUsed`. `fusion_arrival_pose()` then sets Samus standing and facing the way the door's exit offset points, and applies the arrival's security level | VERIFIED |
| 8 | `RoomReset` (vanilla) | Room = the door's source room. Samus x = xStart·64 + (xExit+8)·4, y = (yEnd+1)·64 + yExit·4 − 1, as for any door | VERIFIED: positions equal the formula applied to the ROM's door table |
| 9 | `InGameHandler` | Door-transition fade-in (`ColorFadingReveal`), then `SUB_GAME_MODE_PLAYING` | vanilla |

### 3.2 State set up, and why

- **New file.** `fusion_arrive` takes `Sram_CheckLoadSaveFile`'s new-file branch (0x08080664-0x08080716) without the
  file select:
  - `SetLanguage(0)`, i.e. English;
  - the default button assignments and boot-debug options, copied from their ROM defaults;
  - `gIsLoadingFile = 0`;
  - `Sram_InitSaveFile()`: event 0, timer, map and never-reform buffers, minimap;
  - then the same flags cleared (`gUnk_3000be3`, `gDisableSoftReset`, `gPauseScreenFlag`, `gDebugFlag`, ...).

  Why: Fusion's own code builds a consistent fresh game, and the first room load then runs exactly as it does for a
  new game. VERIFIED: HUD (energy 99), minimap, pause map and area banner all work (screenshots); SRAM was not read
  for the game state.
- **Arrival fields** (`crossings/fusion.json`): `area`, `room`, `door`, `event`, `security`.
  - `gCurrentArea`, `gCurrentRoom` and `gLastDoorUsed` are set from the record.
  - `gDisableDrawingSamusAndScrollingFlag` is cleared. `Sram_InitSaveFile` sets it for the intro's ship sequence.
- **Story state: event 0 (`EVENT_NONE`, a new game) for both arrival points.**
  - Neither arrival room has an entry in `sHatchLockEvents`. VERIFIED (parsed mf `src/data/connection_data.c`: 75
    entries; Main Deck rooms 4, 6, 7, 12, ...; Sector 1 rooms 11, 27, 40 and 53).
  - Neither is a navigation room. VERIFIED: the checks show play, a pause, a door and the tube without leaving
    `IN_GAME` except for the pause the test asked for.
  - No cutscene, conversation or lockdown appeared in either arrival room in any run. VERIFIED, emulator.
- **Security level 0 instead of the new game's 255 ("no hatches").**
  - At 255 the tube room's only onward hatch (1/49/d105, `HATCH_CAN_LOCK`) does not open even when shot. The arrival
    room is then a dead end, with the tube as its only way out. VERIFIED, emulator.
  - At 0 the blue hatch opens and leads to room 20. VERIFIED (`fusion-unlisted-doors`).
  - Vanilla reaches level 0 at event 3, so "event 0 + level 0" is a state vanilla never has. Its effects further into
    Sector 1 are unexplored. INFERRED risk.
  - The level is applied after `SamusInit` resets the equipment and before `RoomReset` copies it to
    `gSecurityHatchLevel` (0x08064BA6).
- **Pose.** A fresh `gSamusData` has `SPOSE_FACING_FOREGROUND`, the pose she has when she leaves the ship. A walk-in
  arrival sets `SPOSE_STANDING`, facing right if the door's xExit is positive and left if it is negative.
  - Tube: facing right into the room. Main Deck room 3: facing left.
  - VERIFIED, emulator: both placements, and held input moves her.
- **Input latch.** `gButtonInputCopy` is set to the keys held, so held keys do not count as new presses.
  - VERIFIED: START, L and R held through a crossing open neither the pause screen nor the erase prompt.
  - The latch's own contribution is not proven. Fusion reads no input until `PLAYING`, about 15 frames after the
    entry hook, so a held START is no longer "new" by then anyway. INFERRED.
- **Banner.** The tube door has `DISPLAY_LOCATION_NAME`, so Fusion shows its native "Sector 1 (SRX)" box, as for any
  area connection. Samus is controllable while it shows. VERIFIED (screenshot at frame 60, control from frame 36).

## 4. Exit

1. Samus touches an `AREA_CONNECTION` door: Fusion calls `ConnectionCheckAreaConnection`.
2. `fusion_try_exit` repeats vanilla's door search (mf `src/connection.c`). It returns at once unless
   `gMainGameMode == IN_GAME` and `gSubGameMode1 == PLAYING`, so the title's attract demos can never cross.
3. If the door is listed in `fusion_exits` with a target other than `CROSSING_NO_ARRIVAL`:
   - store `0x10000 | target` in `fusion_xing_exit`;
   - set `gLastDoorUsed` to that door, which is valid in this area;
   - `gSubGameMode1 = LOADING_ROOM`, `ColorFadingStart(COLOR_FADING_BLACK)`, `ColorEffectCopyPalramToEwramPal2And1()`,
     `FadeAllSounds(16)`;
   - return TRUE.

   `gCurrentArea` is never changed. Vanilla never consults `sAreaConnections` for this door, and no table is ever
   indexed with a foreign value (review-world-interleave R-d).
4. Fusion runs its own black fade. `COLOR_FADING_BLACK` fades the HUD too (vanilla's area connection uses type 6,
   which keeps the HUD) and ends at full darkness.
5. The first frame after the fade (`InGameHandler` case 0): `fusion_hook_ingame_case0` sees the pending exit and calls
   `kernel_handover(id)` from System mode in the main loop. It never returns.

**Departure from AD-36 / architecture 7.3 (for the lead).**

The architecture plans the Fusion exit as an `sAreaConnections` entry with destination area ≥ 0x80, caught in the
middle of `ConnectionCheckAreaConnection`. This track instead checks the door against the crossing table before
vanilla runs.

Why:
- It needs no repointed `sAreaConnections`, and so no 0x09xxxxxx table handed to vanilla code (the SP-09 top-byte
  risk).
- It works for a tube that has no vanilla partner.
- It keeps the vanilla function byte-identical for every other door.
- The same pre-filter can be put in front of `ConnectionCheckEnterDoor` for hatch doors (not done, section 8).

Cost: a door-list walk on the frames Samus touches a transition block. INFERRED negligible.

This departure is recorded here only. `architecture.md` is unchanged.

## 5. Measurements (emulator; summaries in `<out>/<check>/summary.json`)

"Kernel entry" is power-on (frame 0) for a cold-boot arrival. For a crossing it is the frame boundary before the frame
whose end first shows the token, as in stage 1. "Responds" is the first frame on which Samus's x changes under the
held direction key, which is held from kernel entry.

| Arrival | Entered by | In-game state set | Fade-in starts | **First lit frame** | `PLAYING` | **Hero responds** | Check |
|---|---|---|---|---|---|---|---|
| s1-west-tube (0x0001) | power-on (blank SRAM) | 18 | 23 | **25** | 33 | **36** | `fusion-arrive-tube` |
| md-docking-hall (0x0002) | power-on (blank SRAM) | 18 | 23 | **25** | 33 | **35** | `fusion-arrive-md` |
| s1-west-tube | hand-over from Fusion (SRAM in Fusion format) | 13 | 18 | **20** | 28 | **31** | `fusion-f2f-handover` |
| md-docking-hall | hand-over from Fusion | 13 | 18 | **20** | 28 | **30** | `fusion-f2f-handover` |
| s1-west-tube | hand-over from Aria (the lead's example, both units) | 18 | 23 | **25** | 33 | **36** | `fusion-lead-example` |

All rows VERIFIED, emulator.

- **Start-up length depends on SRAM.** Fusion's start-up takes 18 frames after power-on or after Aria ran, and 13 when
  SRAM already holds Fusion's own data. Stage 1 measured 18 for its Aria → Fusion runs. INFERRED cause:
  `Sram_ReadAll`'s erase and initialise path on SRAM that is not Fusion's (stage 1 finding 5.4). The shared-save work
  changes this number.
- **Where the frames go.**
  - Fusion's start-up: 13-18 frames.
  - First main-loop pass to fade-in: 5 frames. `InitAndLoadGenerics` busy-waits for the blanking period three times and decompresses the room.
  - Fade-in: 10 frames.
  - From `PLAYING` to visible motion: 2-3 frames.
- **Exit.** 13 frames from the frame the exit hook fires to the hand-over: the black fade, then one case-0 frame.
  VERIFIED (`fusion-arrive-tube`, `fusion-f2f-handover`).
- **Whole crossing, Fusion to Fusion.** 13 + 30-31 = **43-44 frames (about 0.73 s)** from walking into the tube to a
  moving Samus. VERIFIED as the sum of two measured parts in one run (`fusion-f2f-handover`). This is under the lead's
  one second.
- **Fusion → Aria.** 13 frames of Fusion fade, plus the Aria side, which the Aria track measures.
- **Aria → Fusion.** Fusion's side is 36 frames from the hand-over to motion.
- **With no Aria unit**, Aria boots normally after the Fusion exit: title 431 frames and input unlock 791 frames after
  the hand-over, as after power-on. VERIFIED (`fusion-arrive-tube`).
- **Black screen.**
  - After a hand-over, every frame from the hand-over to the room's fade-in is entirely #000000 (all 38,400 pixels).
    So are the last Fusion frame before the hand-over and the hand-over frame itself. VERIFIED (`fusion-f2f-handover`,
    `fusion-lead-example`, `fusion-arrive-tube`).
  - A power-on arrival also shows mGBA's power-on state:
    - rows 0-126 of frame 1 are white: forced blank is DISPCNT's reset value, and the cartridge is entered at line 126;
    - row 126 alone is white on frames 2-3. DISPCNT reads 0 at the end of those frames, and the same arrival entered by
      a hand-over shows no such row.

    The checks report these rows for a cold boot and judge frames 1-3 below row 126. This is not a crossing, and real
    hardware shows the BIOS logo at power-on anyway. VERIFIED that the effect exists. INFERRED that it is an emulator
    power-on artefact.

## 6. Checks (`tools/emu_checks/fusion_crossing.py`, about 10 s in total)

| Check | What it shows |
|---|---|
| `fusion-crossing-data` | `crossings/fusion.json` matches the ROM: each door exists and lies in the named room, exits are `AREA_CONNECTION` doors, security levels are valid (`tools/fusion_doors.py check`) |
| `fusion-arrive-tube` | Power-on into the tube:<br>• black until the fade-in;<br>• room 1/49, door 107, (224, 575), standing, facing right, event 0, security 0, energy 99;<br>• RIGHT moves her.<br>Then LEFT into the tube: fade, last Fusion frame black, token 0x8001, and Aria boots normally to its title |
| `fusion-arrive-md` | Power-on into Main Deck room 3 through door 2:<br>• (1888, 703), facing left;<br>• LEFT moves her;<br>• walking on through the unlisted hatch 0/3/d7 loads room 6 through door 8 with no crossing;<br>• the unit's RAM is back to zero |
| `fusion-unlisted-doors` | (a) The tube room's lockable hatch d105, shot and walked through, loads room 20 through door 106.<br>(b) With the exit list ignored (`AOF_FUSION_TEST_IGNORE_EXITS`), the same tube runs the vanilla area connection to Sector 3 room 38 through door 86. This proves the hook's fall-through re-does the displaced prologue correctly.<br>After each, the unit's RAM slice is still all zero |
| `fusion-f2f-handover` | `AOF_FUSION_TEST_EXIT_TARGET` sends the tube to each Fusion arrival through a real `kernel_handover`. Measures, checks black, and holds START+L+R through the crossing into the Main Deck point |
| `fusion-cold-boot` | The fusion-track image with no arrival:<br>• at frame 600, RAM, VRAM, palette and OAM equal vanilla's (one stack-residue word tolerated);<br>• the same 18 forced-blank boot frames as vanilla;<br>• the unit's RAM is untouched |
| `fusion-lead-example` | `--units all`: tube → Dance Hall (Aria track) → walk right → tube, controllable. The Aria leg is judged with the Aria track's helpers (`aria_crossing.py`): every frame black until the Dance Hall fades in, no Aria front-end mode (logo, title, file select, intro), Soma controllable in room 03-23; the last Aria frame and the hand-over frame back are black. **Depends on the Aria track's unit too** |

`python3 tools/test_emu.py --out build/<x>/test` runs them with every other check. All 21 checks passed in this
session, in 39 s (`make test-unit`: 55 tests, ok; `make guards`: ok). VERIFIED.

## 7. Real hardware

**Covered by design** (INFERRED from the code and the disassembly):

- Every hook is entered with `ldr/bx`, Thumb bit set. The patched jump-table word is even, like vanilla's own entries
  for the Thumb `mov pc, r0` dispatch.
- Kernel routines are called through `bx r3` with a Thumb return address.
- Every displaced instruction is re-done, and every register a hook writes is free at its site (section 2).
- No uninitialised register, CPU mode or stack is assumed. All hooks run on Fusion's System-mode stack from code that
  already uses it.
- `kernel_handover` is called from System mode, from the main loop, never from an interrupt.
- The hand-over never starts from a half-loaded room: it replaces the room load.

**Only emulated:**

- All timings.
- The black screen.
- That writing VRAM, OAM and palette while the display is on but has no layers (`DISPCNT = 0`, step 2 of 3.1) is
  harmless on hardware. This is the question stage 1 left open about `ClearGfxRam`. ASSUMED: the GBA does not lock
  the CPU or DMA out of video memory while it draws (only wait states), and with no BG or OBJ enabled only palette
  entry 0 is displayed. GBATEK was not consulted in this session.
- **Hardware cold boot.** On a cold boot (not a crossing), palette entry 0 may not be black until `ClearGfxRam` has run,
  for under a frame. ASSUMED.

## 8. Limitations and not done

- **No persistence.** *Superseded by section 14:* an arrival resumes the live copy when one is valid; only a first
  arrival (or one after a cold boot) is Fusion's new game. The SRAM damage of stage 1 finding 5.4 was removed by the
  kernel save layer (`m1-shared-save.md`).
- **Only `AREA_CONNECTION` doors can be exits** (tubes, elevators, one-block passages). Hatch doors go through
  `ConnectionCheckEnterDoor` (0x08069184), which has no pre-filter yet.
  - `tools/fusion_doors.py check` refuses other exit types.
  - Elevators are not tested: their `SPOSE_USING_ELEVATOR` ride is not handled.
- **The soft-reset chord.** A+B+START+SELECT held through a crossing would still reset Fusion to its title
  (`SoftresetCheck` tests held keys). This needs a per-frame latch. Not done. INFERRED (stage 1 finding 5.5).
  Pressed in play after an arrival (final verification, demo image, after a crossing from Aria), the chord runs
  Fusion's own soft reset (game mode 2, then 0) and shows Fusion's title: VERIFIED (emulator, RAM and screenshot).
- **Event 0 with security level 0** is not a vanilla state (3.2). Walking deep into Sector 1 or the Main Deck from an
  arrival is unexplored.
- **Death, game over, soft reset and the pause menu's quit** all reach Fusion's own title or file select. Front-end
  routing is architecture 4.5, not this stage.
- **Music.** On exit the music fades for 16 frames and the kernel then cuts the sound. Correction (stage 3): as this
  track left it, an arrival was silent: a first room load of a new game starts no music (`CheckUpdateMusicDuringRoomLoad`),
  and gMusicInfo's track stayed 0. `fusion_arrive()` now calls `PlayRoomMusicTrack(area, room)` (0x080715AC) and
  `CheckPlayNewMusicTrack()` (0x080034F4), so the room's track (3 in the tube room) starts during the black
  (VERIFIED by RAM reads and by `crossing-roundtrip-*`, which fails without it; see `m1-crossing-prototype.md` A.5).
  Not listened to.
- **In-game saves after an arrival.** *Superseded by section 14.5:* the arrival now sets `gMostRecentSaveFile` to the
  kernel's active adventure file.
- **Hardware.** Nothing has run on hardware.

## 9. What a save-based arrival would change

*Superseded by section 14, which built it. Kept as the plan it was; 14.3 says where the build differs (point 1: the
file select's own `Sram_CheckLoadSaveFile` is used, with the live copy swapped into the main buffer; point 2: the
door placement happens at RoomReset's `gIsLoadingFile` test, not in the keep-door hook; point 4 was done by the kernel
save layer).*

Once the shared save exists, the arrival should load Fusion's struct through Fusion's own load path. INFERRED from mf
`room.c` and `samus.c`. The steps:

1. **Load path.** Call `Sram_CheckLoadSaveFile` with the live copy as the current slot, giving `gIsLoadingFile = 1`
   and `SramLoad_CurrentSave`, instead of `Sram_InitSaveFile`. Equipment, event, security level and map data then
   come from the save. `SamusInit` no longer resets them (it returns early when `gIsLoadingFile` is set). The
   `security` and `event` fields of an arrival record become unnecessary, or become overrides.
2. **Position and pose.** With `gIsLoadingFile` set, `RoomReset` returns before it places Samus at the door: the save's
   position is used. The keep-door hook must therefore also place Samus from the arrival door. MARS's start-location
   hook at 0x08064E38 is the precedent. It must set the pose too: a loaded save has `SPOSE_LOADING_SAVE` (standing on
   the save pad).
3. **Load-only side effects.** `gIsLoadingFile` also changes music start-up (`CheckUpdateMusicDuringRoomLoad`), sprite
   reset (`SpriteLoadAllData`) and the Main Deck room 0 special case in `RoomReset`. Each needs a look.
4. **SRAM boot code.** `Sram_ReadAll` must stop erasing foreign SRAM before any of this can work (architecture 3.2).
   That should also remove the 5-frame difference in start-up length (section 5).

The exit side changes little: before calling `kernel_handover`, write Fusion's struct to the live copy.

## 10. MARS later (re-pointing)

*Built on 2026-11-11: the image can now be built on MARS's base patch (`--fusion-base mars`, `make demo-mars`). What
was decided for every site and symbol, how a MARS arrival, exit, save and resume work, and the checks:
`m1-mars-base.md`. This section is kept as the plan it was; in the build the keep-door patch is vanilla-only, the
placement moved to a new MARS-only patch at 0x08064E38, and the arrival record's event and security fields do not
apply on MARS.*

What changes if MARS is applied in place. INFERRED from reading `ref/mars-fusion-asm`; not built.

- **Shared site: 0x08064B84.** MARS `start-location.s` replaces `strb r0,[r5]` (`gLastDoorUsed = 0`) with a `nop`. Our
  `fusion-roomreset-keep-door` guard then fails and the build stops (correct).
  - Under MARS the store is gone, so keeping the door needs no hook.
  - But MARS's `SetSamusExitPos` (0x08064E38) places a new game at `StartingLocation`'s x/y. An arrival would land
    there, not at its door. That hook needs a guard check against MARS bytes (`"base": "mars"`, stage 1 finding 5.6)
    and a branch on our arrival flag.
- **`Sram_InitSaveFile` (`NewGameInit`, 0x080803E4).** MARS rewrites it to use its starting items and location. Calling
  it is still right, because the arrival fields overwrite area, room and door afterwards.
- **MARS debug patches** at 0x08000874, 0x0800DDE0 and 0x0800E4FC lie next to, but not on, our sites
  0x0800088A-0x08000893, 0x0800DD4C and the case-0 code.
- **MARS's repointed `sAreaConnections`** (literal 0x0806945C) is inside the body of `ConnectionCheckAreaConnection`,
  not in our prologue site. The exit pre-filter never reads it.

## 11. Gaps found in the framework (not changed here; other owners)

- **The scratchpad is shared between agents.** A scratch script of this track (`mutate.py`) was overwritten by another
  agent's file of the same name during the run. Use unique names, or per-agent folders.
- **`emu.Runner.read` defaults to 32 bits.** Reading a byte variable without `bits=8` silently returns a word.
- **No per-scanline observation.** The power-on row 126 (section 5) could not be timed within the frame.
- **`make test` / `make test-emu` rebuild the shared default `build/combined.gba`.** An agent that must not touch the
  default image can only run `tools/test_emu.py --out ...`, which is what this track did.
- **Screenshot decoding** (`png_pixels`) lives in `handover.py`. This module imports it from there.

## 12. Reproduce

```sh
make combined UNITS=fusion OUT=build/fusion-track                 # the fusion-track image (no arrival built in)
make combined UNITS=fusion OUT=build/fusion-track/tube ARRIVAL=fusion:s1-west-tube   # power-on into the tube
python3 tools/test_emu.py --out build/fusion-track/test fusion-crossing-data fusion-arrive-tube fusion-arrive-md \
        fusion-unlisted-doors fusion-f2f-handover fusion-cold-boot fusion-lead-example
python3 tools/fusion_doors.py room 1 49                            # the doors of a room, with arrival positions
```

## 13. Independent verification (2026-11-11, verifier of this stage)

Re-run from `make clean` into a separate output folder. Everything below is emulator-only (mGBA 0.10.5, HLE BIOS).

- **Commands of section 12.** Both builds take about 1 s with no warnings; the seven checks pass; `fusion_doors.py room
  1 49` and `check` print what section 5 says. `make guards`: all ok, and `patchspec.py guard` recomputes the same five
  SHA-1 values. VERIFIED.
- **Built image read back.** Each site in the built image is the expected `ldr rX,[pc]; bx rX` (the 2 mod 4 site at
  0x0800088A loads its literal from 0x08000890), the jump-table word is the even address of
  `fusion_hook_ingame_case0`, and every hook and C routine was read in the unit's disassembly: kernel routines are
  entered in ARM state through `bx r3` (even address) with a Thumb return address, `kernel_handover` through `bx r1`
  (even), and every Fusion routine with bit 0 set. Stack use balances on both paths of every hook. VERIFIED
  (objdump).
- **Mutations** (scratch script that patches the image after `build_variant`): vanilla bytes back at 0x080007A0,
  vanilla bytes back at 0x08064B80, the direction store, the pose store and the security store removed, the hand-over
  branch removed, DISPCNT forced to 0 on a cold boot, and the exit record's target changed to 0x8002. Every one made
  the relevant check fail. (Removing the direction store is invisible on the Main Deck point, because a new game's
  default is already "left"; the tube arrival catches it.) VERIFIED.
- **Changes made by the verifier.** The exit-pending and keep-door tests now require the exact values the unit writes
  (2.1). `fusion-unlisted-doors` asserts the unit's RAM after two room loads, one of them a whole-area load.
  `fusion-lead-example` now asserts the Aria leg (section 6); before, it only waited 60 frames there and checked
  nothing about it.
- **`make test` from clean.** First run: every Fusion, Aria-track and hand-over check passed but `aria-route` failed
  once; the immediate re-run passed everything. The first failure's details were overwritten by the re-run. INFERRED,
  not proven: another agent rebuilding the shared `build/combined.gba` during the run.

## 14. Shared-save stage: Samus's progress survives a crossing

Stage 2 of 4 of "progress survives a crossing" (2026-11-11, overnight, Fusion side). It builds on the kernel save
layer and its contract (`m1-shared-save.md` section 12) and on `m1-sram-findings.md` 5.3 (decision D1). Every
measurement here is from the emulator only (mGBA 0.10.5 with its HLE BIOS: the runner or the save-chip tracer).
Nothing has run on hardware.

### 14.1 What now happens

- **Leaving.** After the exit's black fade, on the frame that used to call `kernel_handover` directly, Fusion builds
  its own save of the current state and writes it to the **live copy** of the file in use: the backup slot of that
  file (chip 0x1400 + 0x2400 f). It reads the slot back, compares it, and only then marks the live copy valid in the
  kernel directory. The committed copy (the file's main slot, the player's last save-station save) is not written.
- **Arriving.** If the kernel says Fusion's live copy of the active adventure file is valid, Fusion loads it the way
  its own file select continues a file, then enters the arrival room through the arrival door as before: position,
  pose and facing from the arrival, everything else from the copy. Otherwise it starts the fresh new game it started
  before (section 3). The arrival record's `event` and `security` fields apply only to a fresh game.
- **Fusion's own file select** starting or continuing a file now invalidates that adventure file's live copies of
  both engines (a new adventure, as the kernel contract recommends).

VERIFIED, emulator, by the checks of 14.7. The demo's round trip (tube -> Dance Hall -> tube) now returns Samus with
the energy, missiles, items, story state, map, timer and sprite globals she left with.

### 14.2 Patches and RAM

Three new guarded patches, and the existing case-0 hook now calls `fusion_leave` instead of `kernel_handover`:

| Patch (`src/fusion/patches.json`) | Site | Kind | What the site holds in vanilla | Hook | Registers free at the site |
|---|---|---|---|---|---|
| `fusion-resume-door` | 0x08064D50, 8 B | longjump r0 | RoomReset's test `if (gIsLoadingFile)`: `movs r0,#0; ldrsb r0,[r1,r0]; cmp r0,#0; beq 0x08064E28` (r1 = &gIsLoadingFile) | `fusion_hook_roomreset_loading`: with `fusion_xing_resume` exactly 1, calls `fusion_resume_place()` and takes the door tail at 0x08064E28 with r2 = 0; otherwise re-does the test (0x08064D58 or 0x08064E28) | r0 (rewritten by the displaced code); r3 (written at 0x08064E3C before any read, popped on the other path); r1 reloaded on both paths. The door tail reads r2 (the camera's 0, as vanilla leaves it) and r4 (the door record, callee-saved) |
| `fusion-resume-sprites` | 0x0800F6B4, 8 B | longjump r0 | `SpriteLoadAllData`'s entry: `push {lr}; ldr r0,=gPauseScreenFlag; ldrb r0,[r0]; lsls r0,r0,#24` | `fusion_hook_spriteload`: with `fusion_xing_loading_fix` exactly 1, clears it and sets `gIsLoadingFile = 1`; re-does the displaced code; resumes at 0x0800F6BC | r0-r3 (a void function's entry; the body writes r1 and r2 before reading them) |
| `fusion-file-select-load` | 0x08080664, 8 B | longjump r3 | `Sram_CheckLoadSaveFile`'s entry: `push {r4-r6,lr}; ldr r2,=gButtonAssignments; ldr r0,=sDefaultButtonAssignments; ldr r1,[r0,#4]` | `fusion_hook_checkload`: pushes, calls `fusion_file_select_load()`, re-does the loads, resumes at 0x0808066C | r0-r3 (void entry; the displaced code writes r0-r2, the body writes r3 in its first `ldm`) |
| `fusion-exit-handover` (changed) | 0x0800DD4C | word | as section 2 | the pending-exit branch now jumps to `fusion_leave(id)` (C, never returns), which ends in `kernel_handover(id)` | as section 2 |

Every displaced instruction was read with objdump on the vanilla ROM and is re-done as mnemonics; the two
PC-relative loads are re-done with the same values (`=gPauseScreenFlag`, `=gButtonAssignments`,
`=sDefaultButtonAssignments`), read from the vanilla literal pools (0x0800F72C, 0x080806BC, 0x080806C0). Guards are
SHA-1 of the vanilla bytes (`python3 tools/patchspec.py guard fusion ...`; `make guards`: ok). The built image was read
back: each site is `ldr rX,[pc,#0]; bx rX; .word hook|1`, and the hooks' literals and kernel calls are as intended.
VERIFIED (objdump). None of the seven save-layer sites is touched.

Unit RAM (the provisional slice of section 2.1), two more one-shot bytes, zero-filled by `InitializeGame`:

| Address | Size | Use |
|---|---|---|
| 0x020334F6 | u8 | `fusion_xing_resume`: 1 = this start-up's first room load is a resumed arrival (RoomReset places Samus at the door) |
| 0x020334F7 | u8 | `fusion_xing_loading_fix`: 1 = `SpriteLoadAllData` must set `gIsLoadingFile` back to 1 |

Both are back to zero 30 frames after every resumed arrival in `fusion-save-resume`. VERIFIED.

### 14.3 Leaving: what is written, by which routines

`fusion_leave(arrival)` (`src/fusion/crossing.c`), from InGameHandler case 0 on the frame after the black fade:

1. **The file in use** (14.5): `f = gMostRecentSaveFile`. For f = 0 or 1, `kernel_save_set_active_file(f)`. For f = 2
   (file C, which has no live copy in the D1 layout), `f = kernel_save_active_file()` and `gMostRecentSaveFile = f`.
2. `kernel_save_clear_live(FUSION)`.
3. **Fusion's own save build**, exactly Sram_QuickSave's stage 1: `SramWrite_WorldData` (0x0807FEA4: visited minimap
   tiles, never-reform blocks, collected tanks into the EWRAM main copy + 0x300) and `SramWrite_ToEwram` (0x0807F450:
   magic, game completion, area/room/door, ability count, event counter, navigation and cutscene history, minimap
   position, sound events, security backup, camera and BG positions, never-reform and tank counts, `gSamusData`,
   animation, echo and environmental effects, `gEquipment`, movement timer, drawing flag, the sprite globals, the
   in-game timer, the music words, end marker, checksum).
4. `Sram_BackupCurrentFile_Unused` (0x0807FB48, no caller in vanilla): DMA EWRAM main -> EWRAM backup, then
   `WriteMostRecentFileBackupToSram` (0x08000D34): `SramWrite` through the F1 firewall into the backup slot only.
5. `SramCheck` (0x08004CC4; its loop runs from the stack) compares the slot with the EWRAM backup. Only if they are
   equal: `kernel_save_mark_live(FUSION)`. A failed write leaves the flag clear, so the next arrival is fresh.
6. `kernel_handover(arrival)`.

The live copy is therefore everything Fusion's own save file holds, built by Fusion's own code. The EWRAM main copy
is overwritten by step 3, which does not matter: the hand-over discards Fusion's RAM. VERIFIED: the live copy written
by each crossing has a valid checksum and is flagged (`fusion-save-resume` c, d, f; `fusion-save-linked`).

### 14.4 Arriving: what is restored, and how

In `fusion_arrive()` (InitializeGame's epilogue, after `kernel_take_arrival`):

1. `SetLanguage(0)`; `file = kernel_save_active_file()`.
2. If `kernel_save_live_valid(FUSION)`: `fusion_load_live(file)`:
   - `gMostRecentSaveFile = file`; `SramWriteUnchecked` (0x08004BF0, Fusion's chip reader, loop on the stack) reads
     the backup slot into the EWRAM backup copy, so the result never depends on what the boot-time validation left
     there;
   - `unk_7fdb0(1)` (0x0807FDB0, Fusion's own checksum-and-magic test) must pass, else no resume;
   - the EWRAM main and backup copies are swapped (Fusion loads from the main copy), `exists` of the file is set (it
     already is for any file with a valid copy), **`Sram_CheckLoadSaveFile`** (0x08080664) runs as the file select's
     "continue" does (`gIsLoadingFile = 1`, `SramRead_FromEwram`, `SramRead_WorldData`, button and debug defaults,
     the same flags cleared as for a new file), and the copies are swapped back, so both EWRAM copies again equal
     what Fusion's boot left (main: the committed copy or Fusion's own status-1 repair of it; backup: the live copy);
   - if the copy is unreadable, `kernel_save_clear_live(FUSION)` and the fresh path.
3. `gMostRecentSaveFile = file` in both cases (14.5).
4. Fresh path: as section 3.2, with the arrival's `event` and `security`.
5. Both paths: area, room and door from the arrival record, `gDisableDrawingSamusAndScrollingFlag = 0`, cutscene 0,
   input latch, the room's music started, `IN_GAME` sub-mode 0. A resumed arrival sets `fusion_xing_resume = 1`.
6. First room load (`InitAndLoadGenerics`), resumed: `SamusInit` keeps the loaded equipment and Samus data
   (`gIsLoadingFile`); RoomReset runs its loaded-file branch (keeps the previous cutscene, the door and the animated
   tileset flags; no `SetAbilityCount`), takes the room from the arrival door, and at its `if (gIsLoadingFile)` test
   the hook calls `fusion_resume_place()`: `gIsLoadingFile = 0` for the rest of RoomReset and RoomLoad (door placement,
   camera reset, initial scroll, exactly as for a door), Samus `SPOSE_STANDING`, velocities and animation counters 0,
   facing into the room. `SpriteLoadAllData`'s hook sets `gIsLoadingFile = 1` again, so the sprite globals the save
   restored are kept and the rest of the load (sprites, music) runs as for a loaded file. InitAndLoadGenerics clears
   `gIsLoadingFile` at its end, as always.

**From the save:** everything listed in 14.3 step 3. **From the arrival:** area, room, door (so position and camera),
Samus's pose (standing), motion (at rest) and facing, the drawing flag, the room's music. The music state after a
resumed arrival equals a fresh arrival's in the same room (`gMusicInfo` track words and `gCurrentMusicTrack`, RAM
reads after a resumed and a fresh arrival into Main Deck room 3: track 30 both). VERIFIED (RAM); not listened to.

**Deliberately not carried, and why:**
- Position, camera, minimap position: the hero's position always comes from the arrival record (D2).
- Samus's pose and motion: she walked out through a door; she arrives standing, at rest, as a fresh arrival does. A
  Samus who left in morph ball arrives standing. INFERRED harmless; not tried.
- Anything Fusion's save does not hold (the state of the room she left: enemies, open hatches, projectiles): Fusion
  itself forgets it at every door.
- The `event` and `security` fields of the arrival record for a resumed arrival: the story state is the player's.

Without the door placement hook, Fusion's load path leaves Samus at the saved position in `SPOSE_LOADING_SAVE` (61),
not in play 30 frames after the fade-in (mutation `no-door-placement`, 14.7). VERIFIED.

### 14.5 The file in use (decision D5) and save-station saves

- **Rule.** The file in use is `gMostRecentSaveFile`. Every arrival sets it to the kernel's active adventure file
  (0 after a cold boot). Fusion's own file select sets it to the file the player chose. On leaving, file A or B makes
  that file the active adventure file (`kernel_save_set_active_file`), so a game begun at Fusion's file select on
  file B carries index 1 into the crossing; file C keeps the current active file and becomes it. VERIFIED by poking
  `gMostRecentSaveFile` as the file select does (`fusion-save-resume` f: 1 -> active file 1, live copy in file B's
  backup slot, file A's rows unchanged, state carried; 2 -> active stays 1; 0 -> file A again). Starting from the real
  file select on file B was not run.
- **A save-station save after an arrival** goes to the main slot of the file in use (Sram_QuickSave stage 2 writes
  `sSaveDataSramPointers[gMostRecentSaveFile]`). INFERRED from the code; no station was reached in a test.
  **Said plainly: after a cold-boot arrival the file in use is Fusion's file A, so a station save then overwrites
  Fusion file A's main slot, which may hold a save the player made in an ordinary Fusion game.** That is the D1
  layout (file A main is adventure file 1's Fusion committed copy), but no menu asks the player. A front end that
  chooses the adventure file is architecture 4.5.
- Stage 0 of the station save writes the EWRAM backup copy to the backup slot. After a resumed arrival that buffer
  equals the live copy on the chip (the swap is undone), and after a fresh arrival it is what the boot read or
  blanked, so a station save rewrites the live copy's row with the bytes it already holds. INFERRED. The live flag is
  left as it is (no F4, D4); the next crossing out of Fusion rewrites the live copy anyway.

### 14.6 What the games' own features do to the live copies now (D4: not built, written down)

All INFERRED from the code unless marked.
- **Native save (station):** 14.5. The committed copy becomes newer than the live copy; Fusion's flag stays set until
  the next exit rewrites it. Aria's live copy is untouched.
- **Death, game over, continue:** the continue (`Sram_ChecLoadSaveFileWithBlank`, game mode 8) reloads the EWRAM main
  copy of the file in use. The hook of 14.2 does nothing in that mode. Cases:
  - a committed copy exists (status 0): Samus continues from her last station save, as in vanilla; the directory is
    untouched, so Aria's live copy (a newer world) stays flagged: the two engines do not roll back together
    (architecture 4.2, D4);
  - no committed copy and no live copy at boot (a fresh arrival on a new adventure): `exists` is 0, so the continue
    starts Fusion's new game (Docking Bay, intro ship sequence);
  - no committed copy but a live copy at boot (a resumed arrival before any station save): Fusion's boot repaired the
    main copy from the backup in EWRAM (status 1), so the continue loads the live copy through the vanilla load path.
    **Not a dead end** (corrected by the verifier, 14.15): on a blank chip, after one Fusion -> Fusion crossing,
    energy 0 and `SPOSE_DYING` poked, the game-over screen (mode 8) and A led back into play in the tube room about
    190 frames after the game-over screen, passing through `SPOSE_LOADING_SAVE` (61) for 30 to 60 frames (sampled
    every 30), with the live copy's state (energy 345 of 399, event 5). VERIFIED, emulator, verifier scratch run. (The `no-door-placement`
    mutation fails because 30 frames is too short for that pose, not because the path never reaches play.)
  - no committed copy and a fresh arrival: VERIFIED likewise (blank chip, no crossing): the continue starts Fusion's
    new game (map screen briefing of the Main Deck, area 0, event 0).
- **Fusion soft reset** (A+B+START+SELECT): never reaches the kernel, flags unchanged; Fusion's title and file select
  follow. VERIFIED (`fusion-save-resume` g: soft reset, mode 0, directory unchanged).
- **Fusion's file select:** loading or starting a file clears both live flags of that adventure file (file C: of the
  active file). VERIFIED for loading file A (g). A file whose only valid copy is a live copy (no station save yet)
  is status 1 at Fusion's boot. In one development run, choosing such a file (file B) did not reach play within 9,000
  frames (game mode 7, sub-mode 8, energy 0). The verifier stepped through it (14.15, blank chip, two Fusion -> Fusion
  crossings, Fusion soft reset, file A): the file select shows Fusion's own message "Save Data A is corrupt. Using
  previous data.", then lists file A **without energy or time**, and START runs Fusion's new-game intro (game mode 7,
  event 0, energy 0, the intro text on screen; not followed to play). Afterwards file A's **main slot on the chip holds
  the live copy** (checksum valid, event 5, energy 345), written by Fusion's own code (the tracer saw only owned
  Fusion stores; INFERRED that it is the file select acting on its "previous data" message). So:
  not a hang, but a spurious corruption message, a file shown empty, and the live copy written over the committed slot
  by Fusion's own code. Why the file shows empty is not known (INFERRED guess: a field a fresh arrival never sets
  because it skips the intro). Open problem (14.10).
- **Erase-all, copy, erase** (file select, after a soft reset or a cold boot with L+R): they write both slots of a
  file, the live copy included, without touching the flags. After a cold boot the flags are already clear (D3).

### 14.7 Checks (`tools/emu_checks/fusion_save.py`) and mutations

| Check | What it proves |
|---|---|
| `fusion-save-resume` (tracer, two sessions, about 14 s) | S0: Fusion's own new game makes a committed file A. S1, Fusion only, the exit sent back into Fusion: a: a cold-boot arrival is fresh although file A has a committed save, directory "file 0, nothing live"; b: real play (hatch, room 20 and back: in-game time, minimap tiles) and poked state (energy, tanks, missiles, power bombs, a beam bit, a suit bit, event counter, a minimap word, never-reform blocks and a collected tank of another area, a sprite global); c: after the crossing every region of `SAVE_STATE` (19 regions, all Fusion's save holds except what an arrival sets) equals the state at the exit, Samus stands at the door facing right, the live copy is valid and flagged, the committed copy, file B and every row but Fusion's live and boot rows and the directory are byte-identical; d: a second crossing: the two live copies differ only in checksum, timer and Samus's motion; e: power cycle with the flag set: fresh arrival, directory reset, Fusion's file rows unchanged; f: D5 (B, C, A); g: soft reset, file select loads file A: exactly file 0's flags cleared, play from the committed copy. Every store owned, every chip load from RAM |
| `fusion-save-linked` (tracer, about 3 s) | Both units (the Aria unit as it is): four round trips through Aria. The state survives Fusion -> Aria -> Fusion (19 regions); Fusion's and Aria's committed rows byte-identical; round trip 3 damages one byte of Fusion's live copy on the chip while Soma plays: Fusion starts fresh and clears its flag; round trip 4 carries again. Every store owned, every chip load from RAM |

Mutations (scratch harness `build/fusion-save/scratch/mutate.py`, not committed: every image a check builds is patched
after the build, then the check runs; outputs under `build/fusion-save/mut/`). All VERIFIED, emulator:

| Mutation | Check | Result |
|---|---|---|
| `kernel_save_mark_live` returns at once (nothing flagged) | fusion-save-linked | FAIL: state not carried (equipment, events, world data, sprite globals); flag not set |
| same | fusion-save-resume | FAIL: c and d not carried, flag not set |
| same | crossing-roundtrip-fusion | FAIL: Fusion's timer (and Aria's play time) do not rise from cycle to cycle |
| `sSaveDataSramBackupPointers[0]` = the main slot (live copy written over the committed copy) | fusion-save-resume | FAIL: committed rows changed, live slot invalid |
| vanilla bytes back at 0x08064D50 (no door placement) | fusion-save-linked | FAIL: Samus at the saved x 206 in pose 61, not in play |
| vanilla bytes back at 0x0800F6B4 (no sprite fix) | fusion-save-linked | FAIL: sprite globals not carried |
| vanilla bytes back at 0x08080664 (file select does not invalidate) | fusion-save-resume | FAIL: g, file 0 still flagged |
| `kernel_save_set_active_file` returns 0 (D5 ignored) | fusion-save-resume | FAIL: f, file B not active, state not carried |
| `ksave_cold_boot` returns at once (no D3) | fusion-save-resume | FAIL: e, the power-cycle arrival resumes the old copy |
| `unk_7fdb0` returns 0 (no validation) | fusion-save-linked | FAIL: round trip 3 resumes the damaged copy (event 95) |

The seven checks of sections 6 and 13 still pass unchanged (the resumed arrivals carry event 0 and security 0 there,
which is what they assert).

### 14.8 Measurements (emulator)

| What | Before this stage (save layer, `m1-shared-save.md` 7.1) | Now | Source |
|---|---|---|---|
| Fusion exit: trigger to hand-over | 13 | **14** (the live copy write and verify) | `fusion-arrive-tube`, `crossing-roundtrip-*` |
| Fusion -> Aria black frames | 28 (29 first Aria start-up) | **29 (30)** | `crossing-roundtrip-fusion` |
| Fusion -> Aria hand-over to first lit | 25 | 25 | same |
| Aria -> Fusion black frames | 18 (21 first Fusion start-up on a blank chip) | **16 (21)** | `crossing-roundtrip-*` |
| Aria -> Fusion hand-over to entry hook / first lit / response | 10 / 17 / 30 (trigger) | **8 / 15 / 28** | same |
| Fusion -> Fusion (resumed), hand-over to in-game / first lit / moved | - | 9 / 16 / 26-27 | `fusion-f2f-handover` |
| Cold-boot arrival (fresh), in-game / first lit / moved | 18 / 25 / 36 (without the save layer) | 14 / 21 / 32 | `fusion-arrive-tube` |

All within the 60-frame budget; the round-trip checks still inspect every frame of every crossing. The Fusion -> Aria
figures include the Aria track's work of the same night as it stood at that moment. Why Aria -> Fusion got 2 frames
shorter: INFERRED, Fusion's boot validation finds a valid live copy in file A's backup slot (status 1, no chip writes)
where it used to find two invalid copies (status 3: 2 x 0x1200 bytes of 0xFF written through the firewall).

### 14.9 Hardware

- The chip is read only by Fusion's own readers (`SramWriteUnchecked`, `SramCheck`), whose loops are copied to the
  stack, and by the kernel's stack loop; it is written only through the F1 firewall from ROM and by the kernel.
  Fusion's routines set the WAITCNT save field themselves. Byte stores only. VERIFIED in the emulator by the tracer
  (every store owned, every load PC in RAM, in every session of both checks).
- The save is written in the main loop (System mode), with interrupts enabled, as Fusion's own station save is.
- ASSUMED: real SRAM behaves as mGBA's for these accesses; `SramCheck` would catch a failed write on hardware as it does
  in the emulator. Nothing ran on hardware.

### 14.10 Limits and open problems

- **Live-copy-only file in Fusion's file select** (14.6): after a Fusion soft reset, Fusion says "Save Data A is
  corrupt. Using previous data.", writes the live copy over the file's main slot, shows the file empty, and START
  starts a new game. Reached only by a Fusion soft reset before any station save. A fix belongs with the front end or
  with F2 (not treating a live copy as a backup for the boot-time repair); the lead decides.
- **Death before any station save after a resumed arrival** (14.6): continues from the live copy, in play. VERIFIED
  once in the emulator by the verifier (14.15); not a dead end.
- **A save-station save after a fresh arrival** may produce a file that Fusion's own file select does not show as
  a started game (same unknown field as the soft-reset case). INFERRED from 14.6 only; not run.
- **Save-station save after a cold-boot arrival overwrites Fusion file A's main slot** (14.5). By the D1 layout.
- **Not run:** a station save, the ending, Fusion's file select on file B, elevators as exits, an exit in morph ball.
  Death and the game-over continue were run once by the verifier with poked RAM (14.6, 14.15), not by a check.
- **Directory writes per exit:** clear and mark each write the directory (2 x 2 x 32 bytes), and `set_active` when
  the file changes. Harmless in time (inside the 14-frame exit); a later kernel call "replace my live copy" could
  halve it.
- The kernel's `combined.json` field "limitations" (written by `tools/build_combined.py`, not this track's file) still
  says no engine writes a live copy.

### 14.11 Changes outside this track's files (smallest possible; reported here)

- `tools/emu_checks/save_ownership.py`: `LIVE_BIT_OF_UNIT` gains `"fusion": 1` (the Aria track had added Aria's bit),
  so the expected directory after a linked session has Fusion's flag set. `fusion_rows_mirror_mismatches` skips the
  main slot of a file whose boot-time status was 1 (main repaired from backup in EWRAM only, Fusion's own design):
  after the first crossing that is the normal state of file A on a chip without a station save, and the check failed
  on it (VERIFIED: 0x0200-0x13FF differed in all three linked sessions before the change, none after).
- `tools/emu_checks/save_survival.py`, session C: Fusion's committed rows are the main slots only (0x0200-0x13FF,
  0x2600-0x37FF); the backup slots are live copies.
- `tools/emu_checks/crossing_roundtrip.py`: Fusion's in-game timer and the parts of Fusion's EWRAM mirror of the chip
  that hold live copies (0x02038200-0x0203A5FF, 0x0203CA00-0x0203EFFF) are tolerated in the cycle comparison, and the
  timer must rise from cycle to cycle (the Aria track did the same for Aria's play time). Before the change the check
  failed on exactly those words (0x03000138, 0x02038210/14/E4, 0x02039410/14/E4, 0x0203D034, 0x0203ED08); the
  `no-mark` mutation makes the new timer test fail.
- Not changed, should be: `tools/README.md` (the two new checks), `README.md` and `CLAUDE.md` (check counts: `make
  test` now runs 80 unit tests and 33 emulator checks in about 2 minutes in this session, with the Aria track's two new
  checks), the "limitations" text of `tools/build_combined.py`.

### 14.12 Decisions made here (for the lead)

1. **Resume through Fusion's own load path** (`Sram_CheckLoadSaveFile` with the live copy swapped into the main
   buffer), plus two hooks to place Samus at the door, instead of copying fields by hand. Alternative: restore the
   fields ourselves and run a new-game room load; cost: a second list of what a save holds, which can drift from
   Fusion's.
2. **Samus arrives standing and at rest.** Alternative: carry the pose (morph ball, running speed) like a door does;
   cost: per-pose placement rules at an arrival door.
3. **D5 as in 14.5** (file C uses the active file).
4. **Fusion's file select invalidates the adventure file it starts or loads** (the kernel contract's recommendation).
   Alternative: leave the flags; cost: after a Fusion soft reset, the other engine would resume a live copy from a
   different game.
5. **A damaged or unverifiable live copy means a fresh game**, and the flag is cleared. Alternative: fall back to the
   committed copy; cost: a load path from the main slot with door placement, and a choice of what "the committed
   copy" means for the other engine.
6. **The arrival re-reads the live copy from the chip** rather than trusting the boot-time buffer (INFERRED cost: about
   0.2 frame for 4,608 byte reads at 8 wait states; not measured separately).

### 14.13 Contract for integration

- Fusion writes its live copy on every exit through a crossing and marks it in the directory (bit 0 of the file's
  live byte); it clears that bit if its copy cannot be read back on arrival. It sets the active file on exit from its
  own file index (A, B) and calls `kernel_save_invalidate_file` from its file select. It never writes a main slot
  except through Fusion's own station save, intro save, ending save and file-select functions.
- An arrival into Fusion resumes iff `kernel_save_live_valid(FUSION)` for the active file and the copy passes
  Fusion's checksum; position from the arrival record.
- After a resumed arrival, the EWRAM main copy is what Fusion's boot left (committed, or Fusion's status-1 repair from
  the live copy) and the EWRAM backup copy equals the live copy on the chip.
- RAM: 0x020334F0-0x020334F7 of the provisional slice; all zero once play has started.
- A native-save commit (F4) can call the same build (`SramWrite_WorldData`, `SramWrite_ToEwram`) and must decide
  what happens to the live flag; nothing here prevents it.

### 14.14 Reproduce

```sh
make combined UNITS=all OUT=build/<x>                                          # the image (unit 1,784 bytes)
python3 tools/test_emu.py --out build/<x>/test fusion-save-resume fusion-save-linked
python3 tools/test_emu.py --out build/<x>/test fusion-crossing-data fusion-arrive-tube fusion-arrive-md \
        fusion-unlisted-doors fusion-f2f-handover fusion-cold-boot fusion-lead-example
make test OUT=build/<x> TEST_OUT=build/<x>/test                                # everything, about 2 minutes
```

`make test OUT=build/fusion-save TEST_OUT=build/fusion-save/test` passed in this session: 80 unit tests, 33 emulator
checks, 119 s wall. VERIFIED.

### 14.15 Independent verification of the shared-save stage (2026-11-11, verifier)

Everything here ran in the emulator only (mGBA 0.10.5, HLE BIOS), in the verifier's own output folder.

- **Rebuilt and re-ran.** `make combined UNITS=all`: builds, 8 Fusion patches, `patchspec.py check` ok for all 8,
  and the guards of the 3 new sites equal `patchspec.py guard fusion` of the vanilla bytes. `fusion-save-resume` and
  `fusion-save-linked` PASS (14 s); the 7 earlier Fusion checks PASS; `make test`: 80 unit tests OK, 33 emulator
  checks PASS, 135 s wall. Round trips: Fusion -> Aria black 29 (30), Aria -> Fusion black 16 (21), trigger to
  hand-over 14, all far inside the 60-frame budget; Fusion's timer rises cycle to cycle. VERIFIED.
- **Code read against the vanilla disassembly** (objdump of the ROM and of the built image): each new site is
  `ldr rX,[pc,#0]; bx rX; .word hook|1` at a word-aligned address, so the literal is aligned; the hooks re-do the
  displaced instructions with the vanilla literal values (0x0800F72C = 0x03000B84, 0x080806BC = 0x03001450,
  0x080806C0 = 0x085822C8); stack balance holds on every path (the sprite and check-load hooks push exactly what the
  displaced `push` pushed); RoomReset's door tail at 0x08064E28 needs only r2 = 0 and r4 = door (callee-saved), and
  ip is last read at 0x08064D4A, before the site, so the C call's clobbers are safe; all C entry literals carry the
  Thumb bit, the kernel save API is reached at odd (Thumb) addresses and `kernel_handover` at an even (ARM) one, as
  the contract says. The chip is read only by Fusion's `SramWriteUnchecked` and `SramCheck` (loops copied to the
  stack, WAITCNT save field set by them) and by the kernel; the tracer saw no load from ROM. VERIFIED.
- **Mutations re-run here:** `SramWrite_WorldData` made a bare return (the live copy lacks world data): FAIL
  (`gVisitedMinimapTiles`, never-reform blocks and tanks not carried). Vanilla bytes at 0x0800F6B4: FAIL. `unk_7fdb0`
  forced to 0: FAIL in `fusion-save-linked` (damaged copy resumed, event 95); in `fusion-save-resume` the tracer
  exits (S0 cannot run with every file "valid"), an error, not a pass. VERIFIED.
- **States the checks do not cover, tried by scratch scripts** (not committed):
  - blank chip (all 0xFF), cold-boot arrival, poked state, two Fusion -> Fusion crossings: state carried (19 regions),
    live copy valid, every store owned, no ROM loads. VERIFIED.
  - then a Fusion soft reset and the file select: see 14.6 (corrupt message, live copy committed to the main slot by
    Fusion, file shown empty, new game). VERIFIED.
  - death after a resumed arrival, and after a fresh one, on a blank chip: see 14.6. VERIFIED.
- **Corrected here:** the two open problems of 14.6 and 14.10 that were recorded as a probable dead end and an
  unexplained hang. Nothing in the code was changed by the verifier.
- **Not tried:** real hardware; a station save; Fusion's real file select on file B; an exit in morph ball; erase and
  copy in Fusion's file select after a crossing. INFERRED harmless for copy and erase: they leave the flags alone, but
  every way from the file select into play passes `Sram_CheckLoadSaveFile` in mode 7, which clears the flags of the
  file that will be active at the next crossing (file A or B itself; for file C the active file), so a copied or
  erased backup slot is never resumed under an old flag.
