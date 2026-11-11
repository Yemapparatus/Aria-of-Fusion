# M1 crossing prototype, stage 2: the Fusion track

Status: stage 2 of 4 of the M1 crossing prototype, Fusion side (2026-11-11, overnight). It builds on the kernel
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

There is no persistence. Every arrival in Fusion starts from Fusion's own new-game state, and nothing is carried
across a crossing.

The unit is 1,084 bytes at 0x09800000 (`fusion_hooks`), with five guarded patches and 6 bytes of RAM (1,060 at the end of this track; stage 3 added the arrival's music start, `m1-crossing-prototype.md` A.5).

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

- **No persistence.** Every arrival is Fusion's new game (99 energy, 10 missiles, no items, event 0). Nothing crosses
  over, and Fusion's boot-time SRAM code still runs on every arrival. The SRAM damage of stage 1 finding 5.4 is
  unchanged.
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
- **In-game saves after an arrival.** The arrival never sets `gMostRecentSaveFile` (0x03000B8D); it keeps the
  value Fusion's boot-time SRAM read gave it. INFERRED (from `Sram_CheckLoadSaveFile`, which indexes the file info
  with it): saving at a Fusion save room after an arrival writes the arrival's fresh state over that slot, i.e. over
  the player's most recent Fusion save. Not tested. Part of the shared-save work.
- **Hardware.** Nothing has run on hardware.

## 9. What a save-based arrival would change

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
