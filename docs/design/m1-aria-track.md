# M1 crossing prototype, stage 2: the Aria track (arrival and exit hooks)

Status: stage 2 of 4 of the M1 crossing prototype, Aria side (2026-11-11, overnight, no lead available). **Since
stage 2 of "save points, two files, and the front end" (section 12, 2026-11-11):** Aria's statue save is a save point
of the whole adventure, a death in the castle and Continue return to it, a soft reset and every route to Aria's own
title reach the kernel's screen, and SLEEP is refused. It builds on
the kernel contract of `m1-crossing-prototype.md` section 8. Hero policy "bound" (the castle is Soma). Vanilla Aria,
relocated by `ARIA_DELTA`. Sections 1-10 describe the crossing as first built, when every arrival started from a fresh
new-game state. **Since stage 2 of "progress survives a crossing" (section 11, same night) Soma's progress survives a
crossing:** leaving Aria writes his live copy to the save chip and the next arrival resumes from it.

All addresses are **vanilla** Aria addresses unless marked "image". Claims are tagged **VERIFIED** (measured or read
in this session; the method is named), **INFERRED** or **ASSUMED**. Everything measured here ran in the headless runner
only (mGBA 0.10.5 with its HLE BIOS). Nothing has run on hardware.

## 1. What works now, in one paragraph

With the Aria unit applied, a pending arrival for Aria takes Aria's start-up straight into game mode 4 in the named
room. Soma stands at the door edge, facing the way a real door entry leaves him, with a new-game state as after the
opening scenes. The screen stays black from the hand-over until the room fades in, and no logo, title, file select,
name entry or dialogue appears. Walking through door 1 of the Dance Hall transition room `03-23` (the paired door)
hands the machine to `fusion/s1-west-tube` (0x0001) instead of loading Inner Quarters. Every other door behaves as
before. VERIFIED in the emulator by the seven checks of section 5. With the Fusion track's unit also applied
(`UNITS=all`), the lead's example ran end to end in one session: Sector 1 west tube → `03-23` → back through the tube
(section 4.3, a one-off experiment here; since stage 3 it is covered by the committed checks `crossing-roundtrip-fusion`,
`crossing-roundtrip-aria` and `crossing-held-keys`, `m1-crossing-prototype.md` Part A).

## 2. What is hooked, and where (vanilla addresses; `src/aria/patches.json`)

| Patch | Site | Kind | What |
|---|---|---|---|
| `arrival-boot-blank` | 0x080006CC-0x080006D3, prologue of `sub_080006CC` (guard 0x080006CC-0x080006D7) | longjump r3 → `aria_boot_blank_hook` | When an Aria arrival 1..N is pending (peek only), set BLDCNT = 0x00FF and BLDY = 16 in hardware before this function loads its font palette. Re-does `push {r4,r5,lr}; sub sp,#4; movs r3,#0; str r3,[sp]`, resumes at 0x080006D4 |
| `arrival-reset-case` | 0x08000558, `GameModeUpdate`'s jump-table entry for game mode 0xD (reset) | word → `aria_mode_reset_case` (bit 0 clear) | Calls `aria_mode_reset` (C) instead of `GameModeResetUpdate` (0x08002C88) and continues at 0x080005EE with its result |
| `arrival-player-init` | 0x084F10AC, character-init table entry 0 (Soma) | word → `aria_player_init` | Calls Soma's init (0x08014628), then applies the arrival's facing |
| `exit-door-loader` | 0x080104C8-0x080104CF in the door loader `sub_08010350` (guard 0x080104C8-0x080104D3) | longjump r3 → `aria_door_exit_hook` | Looks up the chosen door record (r4) in the exit table; a linked exit calls `kernel_handover(target)`; otherwise re-does `movs r0,#1; bl sub_08000F60; bl VBlankIntrWait` through registers and resumes at 0x080104D2 |

Each site was read in the cvaos decomp and confirmed by disassembling the vanilla ROM (VERIFIED, objdump). Each guard
is a SHA-1 of the vanilla bytes (`make guards`: all ok). The image's bytes at the four sites were disassembled after the
build (VERIFIED): the jump-table entry holds the even address of `aria_mode_reset_case`, the init entry the odd
(Thumb) address of `aria_player_init`, and both longjumps are `ldr r3,[pc]; bx r3` with the odd address of their stub.

### 2.1 Why these sites

- **Arrival at the reset state, not at the licence logo (0x08002B54, architecture 4.1 step 9b).** `sub_080006CC` loads a
  font palette whose colour 0 is white, and the hand-over leaves DISPCNT = 0 with no forced blank. So Aria's backdrop
  is white until something darkens it. A hook at the licence-logo state runs on the 2nd main-loop pass and showed **2
  white frames** after a hand-over (VERIFIED, screenshots, first version of this track). The reset state (mode 0xD) is
  the first mode of every boot (`sub_080006CC` sets it, cvaos `src/main.c`). Its stage 0 runs exactly once, on the 1st
  pass, and only returns "go to 0xC" after the language fix-up, so the vanilla update still runs first. The blank hook
  covers the time before that pass. With both, the hand-over to fade-in is entirely black (VERIFIED, `aria-loop-*`,
  every frame screenshotted). A mutated image without the blank hook fails `aria-loop-0323` with a white frame
  (VERIFIED).
- **A jump-table entry and a table pointer instead of cutting code** where possible (the brief's preference). The
  dispatcher jumps with Thumb `mov pc, r0` (0x08000518), so the entry gets an even address and the stub stays in
  Thumb state (VERIFIED in the emulator). On hardware this is the behaviour vanilla already depends on: every one of
  the 21 vanilla entries of the table at 0x08000524 is even (0x08000578 ... 0x080005EA; VERIFIED by reading the table,
  independent verification 2026-11-11), so the patched entry uses the dispatcher exactly as vanilla does.
- **Exit in the door loader, after the door is chosen.** The architecture's "when 0x02000064 goes to 3" is the trigger
  frame. The door record itself is only known in `sub_08010350` (menu state 3, sub-state 1), which searches the room's
  door list by Soma's cell and leaves the record in r4 (0x08010434-0x0801045E). At 0x080104C8 r4 is final and nothing of
  the destination has been loaded yet. The screen is already black: `sub_08010244` sets brightness decrease with
  BLDY = 16 on the trigger frame (cvaos `src/code_0800F1FC.c`), so Aria's own "fade" is a cut to black. A side table
  keyed by door-record address (AD-36) is exactly what `aria_exit_target` does, by linear search (one entry now).

### 2.2 Register, stack and mode safety (INFERRED from the disassembly, VERIFIED working in the emulator)

- `aria_boot_blank_hook`: no arguments at entry; `kernel_peek_arrival` clobbers r0-r3 and r12 only and uses no stack;
  lr is pushed first, as vanilla does. The vanilla function relies on **r3 == 0 from 0x080006D0 to its end** (it stores
  r3 as the DMA fill value at 0x08000724, 0x08000734, 0x08000742 and 0x0800074E and never writes r3 again;
  disassembly), so r3 is set to 0 last and the jump back goes through r1, which 0x080006D6 overwrites before any read.
- `aria_mode_reset_case`: at the case label r0-r3 are dead (r3 = -1 is overwritten at 0x080005EE; r1 and r2 are
  written before being read on both paths after it); lr was pushed by `GameModeUpdate` and is overwritten by the
  vanilla case's `bl` too.
- `aria_door_exit_hook`: r0-r3, r12 and lr are dead at 0x080104C8 (the displaced calls clobber them anyway); r4-r9 are
  preserved by the AAPCS C call; `sub_08010350` pushed lr at entry. r3 is dead at the resume point 0x080104D2.
- Mode: Aria's main loop runs in System mode (cvaos `asm/crt0.s`), which `kernel_handover` accepts; the exit runs from
  the main loop, never from an interrupt.
- `aria_player_init` is called through the table by `sub_0801487C` with the entity in r0, like the vanilla init.
- RAM: the unit uses no RAM of its own. It writes engine variables named in `src/aria/symbols.txt` (game mode, stage,
  room-entry fields, current sector/room, two soul bytes, the player's draw flags, the shadow BLDCNT/BLDY) and the
  hardware BLDCNT/BLDY.

### 2.3 Side effect seen in IWRAM (VERIFIED, explained)

Aria's `InitializeGame` copies 0x880 bytes from 0x080000FC (`_intr_main`) to IWRAM 0x03003CD0 (`gIntrMainBuffer`,
cvaos). The copy runs past the handler into whatever ROM follows, so two patch sites appear there as data: 0x08000558 →
IWRAM 0x0300412C and 0x080006CC-0x080006D3 → 0x030042A0-0x030042A7. Only the handler at the buffer's start is executed
from IWRAM (INFERRED: the hooks demonstrably run from ROM). `aria-vanilla-path` excuses exactly these words, computed
from the build's patch list. Any future patch in 0x080000FC-0x0800097B (the kernel's test hook at 0x08000950 is one)
shows up the same way.

## 3. The state an arrival sets up, and why

The model is the vanilla new-game path. After name entry and the intro, `GameModeIntroCutsceneUpdate` hands over to
game mode 4 through `sub_08008ED0`: `sub_08014548` (new-game player: level 1, souls, kit, HP/MP, default buttons when the
level is 0), then the current sector/room bytes, the room-entry camera and player position (0x02000334-0x0200033A) and
the room pointer to enter (0x020003CC). Game mode 4, stage 0, then fades, loads that room through `sub_0800EBE0`
(position, camera, room music), creates the player and fades in (cvaos `src/code_0800B700.c`). The debug "exit" menu
(cvaos `GameModeDebugExitUpdate`) enters arbitrary rooms the same way. The arrival does the same with the arrival's
room. VERIFIED working; the decomp reading is INFERRED.

| Item | Value | Source |
|---|---|---|
| New-game player | `sub_08014548()` (0x08014548) | the vanilla call |
| File flags 0x020004CC bits 3-5 | 1 | what "NEW GAME" on an empty file sets (cvaos `sub_08007204`); VERIFIED equal to vanilla in game |
| Event flag 0x20 (0x02000340 bit 0) | set through `sub_08012048(0x20)` | the opening scenes in 00-00 set it (VERIFIED: flag words before and after the opening, vanilla run) |
| First red soul | soul 0 count 1, equipped red soul = 1 | the opening scenes grant it (VERIFIED, same run; the player block 0x0201325C-0x020133EB then equals vanilla's after the opening, word for word) |
| Current sector/room 0x0200009E/F | the record's `cur_sector`/`cur_room` | what a vanilla door entry leaves at that spot. **Corrected 2026-11-11:** a vanilla door entry into transition room `03-23` (from either side) leaves **(3,23)**, the room's own numbers; the earlier reading here, (4,3) for its right edge, was wrong (VERIFIED: per-frame emulator timeline of a vanilla door entry, `build/fix-aria-room-bytes/measure1.log`, six transition-room ends, all give the room's own sector/room). The record `dance-hall-03-23` still carries (4,3) and is wrong by the same measure; not yet changed. 00-00 gives (0,0) (VERIFIED) |
| Room-entry camera 0x02000334/6 | the door record's camera (+0x0A/+0x0C) | the engine adds 48 to y and clamps, as on a door entry: (0,0) → (0,48) and (272,512) → (272,560) (VERIFIED) |
| Player screen position 0x02000338/A | (236, 111) for both | a vanilla door entry walking left settles at x = 236; y = 111 is the standing height there (VERIFIED, vanilla door entries, world study E2 and this session) |
| Facing | player entity +0x58 bit 0x40 set (left) | set by `aria_player_init` (VERIFIED: vanilla shows 0x40 after walking left; a mutant without this patch fails `facing`) |
| Screen | shadow BLDCNT = 0x00FF, BLDY = 16 | as the intro leaves it before mode 4 |
| Game mode | 4, stage byte = 0x80 \| local, sub = 0 | the stage byte parks the arrival for `aria_player_init`, which clears it. Game mode 4 does not use it (INFERRED from cvaos: no reader in mode 4's C code; player code is asm) and holds it for about 10 frames |

**Compared with vanilla after the opening (VERIFIED, word compare of EWRAM 0x02000060-0x020004E3 and
0x02013110-0x020133EB at control in 00-00).** The player block is identical. The remaining differences are positions,
camera and room-entry fields, timers, the intro's saved BG control words (0x02000070-0x02000077), the file-select bytes
written to SRAM (0x02000094-0x0200009B, probably the file name: not set, so a later save has an empty name), entity
graphics lists of the opening's characters, event script leftovers (0x0200040C-0x02000427), a text-box bit
(0x020004CE bit 1, toggled by every dialogue line), the map cells visited (0x0200015C/0x02000160) and two last-used
weapon bytes (Soma attacked during the opening).

**Music.** 00-00 starts Castle Corridor's song (m4a player 0 playing, VERIFIED by reading it). 03-23 is a transition
room, and the engine starts no song there (`sub_08013960`: `CheckRoomTransition` → fade, song 0). After a vanilla
door entry the previous sector's song is still fading. After an arrival nothing was playing, so it is silent until
Soma walks into 03-13, which starts the Dance Hall song (VERIFIED). INFERRED acceptable; the lead may want the arrival
to start the destination sector's song instead.

## 4. Measurements (emulator; `make test`, summaries in `build/test/<check>/summary.json`)

### 4.1 Arrival through a real hand-over (`aria-loop-0323`, `aria-loop-0000`)

A test variant (`--define AOF_ARIA_TEST_EXIT_TARGET=<id>`) sends Aria's listed exit to an Aria arrival, so the hand-over
is the kernel's real `kernel_handover`, called by the exit hook. Frames are counted from the frame in which the token
appeared (the kernel entry ran during that frame; the token is sampled at each frame end).

| Arrival | Hand-over → first lit frame | Hand-over → controllable | Door trigger → lit | Door trigger → controllable |
|---|---|---|---|---|
| `dance-hall-03-23` (0x8001) | 25 | 34 | 27 | 36 |
| `castle-corridor-00-00` (0x8002) | 27 | 36 | 29 | 38 |

"Controllable" = game mode 4, menu state 1, input priority 0 (the upper 6 bits of 0x0200001B; the lower 2 bits are a
key-repeat timer, so the byte is not a lock flag by itself), live player entity, HP > 0; then holding LEFT for 30 frames
moved Soma 49 px. Every frame between the door trigger and the first lit frame is entirely black (38,400 pixels
#000000, VERIFIED per frame).

Where the frames go (VERIFIED, per-frame trace): Aria's own start-up to its first main-loop pass about 6 frames; mode 4
fades the already-black screen for about 9 frames (stage 0, sub-states 0-1); room load about 10 frames; fade-in 8-9
frames, of which the first is the first lit frame. **Possible saving (not done):** start mode 4 at sub-state 2 to skip
the 9-frame fade of a black screen. It skips `sub_0803D270`/`sub_0803CED4` and `SetPlayerInput(1, 0)` of sub-state 1, so
it needs its own check first.

### 4.2 Cold boot into an arrival (`aria-arrive-0323`, `aria-arrive-0000`)

Power-on with `--cold-boot-arrival` (the kernel enters Aria at frame 0): first lit frame 33 and 35, controllable at
42 and 44. The first 14 frames are white: the hardware's power-on DISPCNT has forced blank set until Aria's first
main-loop pass writes DISPCNT. A crossing never has this (the hand-over leaves DISPCNT = 0, section 4.1). Fixing it
would belong in the kernel's cold boot (write DISPCNT = 0 before entering an engine), not in Aria. The check therefore
allows a white block only at the very start, before Aria's 2nd pass, and requires black from then on. It cannot see
the blank hook missing (that white merges with the power-on white); `aria-loop-*` can.

### 4.3 The lead's example end to end (one-off experiment, `UNITS=all`, Fusion track's unit as of this session)

Cold boot into `fusion/s1-west-tube`, hold LEFT, then RIGHT once in Aria. Per-frame screenshots:

| Event | Frame |
|---|---|
| Fusion tube room lit | 25 |
| Fusion exit: screen black | 81 |
| Hand-over to 0x8001 | 84 |
| Aria main loop (token taken) | 97 |
| `03-23` lit / controllable | 116 / 125 |
| Aria exit triggered, black | 130 / 131 |
| Hand-over to 0x0001 | 132 |
| Fusion tube room lit again | 156 |

Fusion → Aria shows 35 black frames (0.58 s); Aria → Fusion 25 (0.42 s). No other colour, logo or menu was seen.
**Aria's start-up is 7 frames slower after Fusion** (13 instead of 6 frames to its first main-loop pass). INFERRED cause:
Fusion's boot has rewritten SRAM, so Aria's `InitializeGame` finds no save magic and runs `SramInitialize`
(`review-combined-rom.md` R-a). This is also the crossing that wipes Aria's saves. Screenshots were checked by eye: Soma
at the right edge of `03-23` facing left; Samus back in tube room 49.

## 5. Emulator checks (`tools/emu_checks/aria_crossing.py`; all PASS in `make test`, about 15 s of the 40 s total)

| Check | What it asserts |
|---|---|
| `aria-arrive-0323`, `aria-arrive-0000` | Cold boot into the arrival. Only black (after the power-on white block) until fade-in; no front-end game mode (Konami logo, title, file select, intro, licence logo) ever runs; at the first controllable frame the room, screen position, camera, facing, current sector/room bytes and new-game state (level 1, full HP, event flag 0x20, red soul 1) are as in section 3; LEFT moves Soma |
| `aria-loop-0323`, `aria-loop-0000` | A real crossing through the exit hook into each arrival (test define). Token id correct at the hand-over, every frame from the door trigger to the fade-in entirely black, the same arrival asserts, token cleared afterwards, timings of section 4.1 |
| `aria-exit-fusion` | Shipping link: walking right through `03-23` door 1 hands over with token 0x0001 two frames after the trigger; the frame between is black; Fusion then boots normally to its title (no Fusion hook in this image). The hand-over frame itself already shows Fusion's start-up (its forced-blank white, Fusion track finding 5.1) |
| `aria-unlisted-door` | Walking left through `03-23` door 0 (not an exit) enters `03-13` in 15 frames of menu state 3 (vanilla 11-15), with no hand-over |
| `aria-vanilla-path` | The image with the Aria unit and no arrival (SELECT at power-on) and vanilla Aria follow the aria-route script (title, file select, new game, opening, control, pause) and walk through 00-00's door into 00-03. Every step on the same frame; EWRAM, IWRAM, VRAM, palette and OAM identical at control and after the door, apart from the 3 IWRAM words of section 2.3 and the stack residue |

Mutation tests run once by hand (VERIFIED): without the blank hook `aria-loop-0323` fails (white frame 60); without the
facing patch `aria-arrive-0323` fails `facing`; without the exit patch `aria-exit-fusion` fails (no hand-over).

## 6. Crossing data (`crossings/aria.json`)

- Arrival fields: `room` (rom_ptr), `cur_sector`, `cur_room`, `facing` (u8), `cam_x`, `cam_y` (u16, as in the door
  record), `x`, `y` (s16, screen). Exit field: `door` (rom_ptr to the door record).
- Arrivals: 0x8001 `dance-hall-03-23` (unchanged id, now with values) and **new 0x8002 `castle-corridor-00-00`**
  (appended). Exit: `dance-hall-03-23` = door record 0x08514D60 (`03-23` door 1), linked to 0x0001 in `links.json`
  (unchanged).
- `tools/aria_doors.py room SS-RR | into SS-RR` prints room headers, door records (address, trigger cell, destination,
  destination camera) from the ROM, for writing new records. Position, facing and the current sector/room bytes are
  not in the ROM data and were measured on vanilla door entries.

## 7. Limitations and open points

1. ~~No persistence.~~ Superseded: the kernel's save layer keeps both games' saves (`m1-shared-save.md`), and Soma's
   state now crosses (section 11). A first arrival, or any arrival after a power cycle, is still the fresh new game.
2. **No area-name banner** on arrival. A vanilla entry into a new sector shows one. Not attempted (architecture SP-22).
3. **Arrival y is fixed** per record (111). Correct for these two doors; a door with a slope or a different floor
   needs its own measured value. The generator should compute or measure it per end.
4. **The file name is empty** (0x02000094 block not set). It matters only once saving works in a crossing world.
5. **Music in transition rooms** stays silent until the next room (section 3).
6. **Cold boot shows 14 power-on white frames** (section 4.2); a kernel matter, not a crossing.
7. **Stage-byte marker.** That game mode 4 never reads 0x02000011 is INFERRED from the decomp (its player and entity
   code is still asm). The marker lives about 10 frames.
8. **Hardware.** Nothing ran on hardware. ASSUMED there: BLDCNT/BLDY darkening with DISPCNT = 0 (no forced blank)
   shows black, and everything the kernel document lists. (The Thumb `mov pc` to an even target is what vanilla's own
   dispatcher does for every mode, section 2.1.) INFERRED for hardware, VERIFIED in the emulator: no white frame between
   the blank hook and the first main-loop pass, because Aria copies its shadow display registers to the hardware only
   in the main loop after `GameModeUpdate` (cvaos `src/main.c`), never from the VBlank interrupt, so the first copy
   already carries the arrival's BLDCNT/BLDY.
9. Only one exit exists. Exits are matched by linear search; the architecture's binary search over at most 64 entries is
   not needed yet.
10. `tools/README.md` is not mine to edit: it does not list `tools/aria_doors.py` or `emu_checks/aria_crossing.py` yet.

## 8. What a save-based arrival would change (written before it existed; section 11 is what was built)

- `aria_arrive` would load the live Aria slot through Aria's own load path (the file-select "continue" calls
  `SaveData_LoadSlotFromSram`, cvaos `src/code_08002454.c` / `src/code_08005894.c`) instead of `sub_08014548` and the
  opening grants. Mode 4 already treats a level ≠ 0 as a loaded game (`sub_0800C5D8` skips the new-game set-up), so the
  room-entry fields set afterwards still decide where Soma appears. INFERRED.
- The new-game items of section 3 (event flag 0x20, first soul, file flags) would come from the save instead.
- The SRAM re-initialisation of section 4.3 must not happen: the shared-save layout has to keep (or emulate) Aria's
  magic, or `InitializeGame`'s `SramCheckInitialized`/`SramInitialize` needs a guarded patch. That would also remove the
  7-frame cost.
- The arrival record keeps only placement (room, position, camera, facing, current sector/room). The hero record
  (Soma's HP/MP, equipment) would be projected from the shared block. With the policy "keep hero", Samus would be placed
  instead.
- The exit hook would call the kernel's save step before `kernel_handover` (architecture 4.1 step 2), from the same
  site; the screen is already black there.
- The check `aria-vanilla-path` would gain a save/continue round trip.

## 9. Reproduce

```sh
make test                                                    # includes the seven aria-* checks
python3 tools/test_emu.py --out build/aria-track/test aria-loop-0323   # one check
make combined UNITS=aria OUT=build/aria-track ARRIVAL=aria:dance-hall-03-23   # power-on straight into 03-23
python3 tools/build_combined.py --units aria --out-dir build/aria-track/loop --cold-boot-arrival 0x8001 \
    --define AOF_ARIA_TEST_EXIT_TARGET=0x8002                 # 03-23 door 1 leads to 00-00 (test only)
python3 tools/aria_doors.py into 03-23
```

## 10. Independent verification (2026-11-11, overnight)

A second agent re-ran this stage from a clean build (`make clean`, then `make test`) and tried to break it. Emulator
only; nothing on hardware.

- **Commands of section 9 and `make guards`, `make test-unit`:** results as stated (55 unit tests; all 21 emulator
  checks PASS in about 40 s; door tool output as in section 6). VERIFIED.
- **Patched sites, disassembled in the built image** (objdump, Thumb, base 0x08000000 with Aria at image +0x00800000):
  both longjumps are `ldr r3, [pc, #0]; bx r3` plus the odd address of their stub; the jump-table entry is the even
  address of `aria_mode_reset_case`; the init-table entry is the odd address of `aria_player_init`. The unit's code
  was read instruction by instruction: every call to a kernel routine (ARM) goes through `bx r3` with lr odd, and every
  kernel routine returns with `bx lr`; stack use is balanced on all paths; `sub_0801487C` ignores the init routine's
  return value (it calls it through a `bx r1` thunk). VERIFIED.
- **The checks assert.** Five images were broken on purpose under `build/aria-verify/` (one halfword changed in the
  built image, located by symbol): no blank-hook writes → `aria-loop-0323` FAIL (white frame); no facing write →
  `aria-arrive-0323` FAIL (`facing`); exit table never matches → `aria-exit-fusion` FAIL (no hand-over); exit table
  always matches → `aria-unlisted-door` FAIL (hand-over instead of 03-13); Soma always facing left on the vanilla path
  → `aria-vanilla-path` FAIL (RAM differs at control and after the door). VERIFIED.
- **Soft reset after an arrival.** A+B+SELECT held, then START: vanilla Aria calls the BIOS `SoftReset` (SWI 0), which
  restarts the cartridge at its entry, that is the kernel's boot, not Aria's. So the arrival hooks see a fresh boot and
  `kernel_take_arrival` stays once per boot. VERIFIED that the SWI is called (the runner stops there: it reports a
  SoftReset as a failure and cannot follow it). INFERRED: in the shipping image an Aria soft reset therefore lands
  wherever the kernel's cold boot goes (Fusion's start-up by default). That is a kernel matter, not this unit's.
  Final verification (demo image, Soma in `03-13` after a crossing, A+B+SELECT held, then START): the runner
  reports the SWI 0 and, in the next frame, the kernel's cold boot has written the demo's built-in arrival token
  0x0001 and Fusion's start-up is running (VERIFIED, emulator; the runner stops after that frame). So in the demo an
  Aria soft reset lands back in the tube room. In the default build (no built-in arrival) SELECT, part of the chord,
  is still held when the kernel's v0 selector reads the keys, so it starts Aria's normal boot (logos, title):
  INFERRED from `src/kernel/boot.s`, not run. The earlier sentence above ("Fusion's start-up by default") holds only if
  SELECT is released before the reset completes.
- **Repair:** the `arrival-boot-blank` guard now covers 12 bytes (0x080006CC-0x080006D7) instead of 8, so the two
  instructions after the resume point, whose register writes the hook relies on, are guarded too (the exit hook's
  guard already did this). The patch itself is unchanged (8 bytes).
- **Hygiene:** no absolute path, no byte dump and no Xanthus label in this track's files (grep). Engine identifiers are
  neutral `aria_*` names; decomp names appear only in comments with addresses.
- **Weak spots that remain:** `aria-exit-fusion` checks one Aria frame between trigger and hand-over (there is only
  one); the stage-byte marker (section 7, item 7) is still INFERRED; the guard on the jump-table word does not cover the
  case end 0x080005EE it resumes at (the build's whole-ROM hash check, `verify_roms.verified_rom`, covers it).

## 11. Progress survives a crossing: Soma's live copy (stage 2 of 4, 2026-11-11, overnight)

Built on the kernel's save layer (`m1-shared-save.md`, contract in its section 12) and decisions D1-D5 of the night's
brief. Everything here was measured in the emulator only (mGBA 0.10.5 with its HLE BIOS, through the runner or the
save-chip tracer `tools/sram_trace.py`). Nothing ran on hardware.

### 11.1 Results in one page

1. **Leaving Aria saves Soma as he is.** A linked exit now jumps to `aria_leave` (`src/aria/crossing.c`), which carries
   Aria's file index into the kernel (D5), clears Aria's live flag, writes the live copy with Aria's own slot save
   (`SaveData_SaveSlotToSram` 0x08013620) into slot 2f + 1 of the active file f, marks the flag, and hands over. The
   copy on the chip equals Soma's save state before the exit byte for byte (both EWRAM areas a slot holds), with HP and
   MP below maximum as he had them: no statue healing. VERIFIED (`aria-save-resume` B, `aria-save-linked`).
2. **Arriving resumes from it.** With the flag set, the arrival loads the copy with Aria's own slot load
   (`SaveData_LoadSlotFromSram` 0x08012744) and then places Soma exactly as a fresh arrival does (room, camera, screen
   position and facing from the arrival record). Aria's whole save state after the arrival equals the state before
   the exit, apart from the position fields; the play time equals the copy's; until Soma is controllable only MP
   changes (+1, regeneration during the fade-in, as on any room entry). This holds through a real Fusion start-up
   between the two (`aria-save-linked`) and through five round trips in a row, where Aria's whole EWRAM, IWRAM, VRAM,
   palette and OAM at cycles 3-5 equal cycle 2's except the play time word, which rises every cycle
   (`crossing-roundtrip-aria`). VERIFIED.
3. **A first arrival is still fresh, and a power cycle forgets** (D3): after a cold boot the directory flags nothing
   and the arrival starts the new game although slot 1 still holds the earlier copy. VERIFIED (`aria-save-resume` C).
4. **The player's own saves are untouched.** Across leave-and-resume the committed slot 0 (a real statue save), slot 2,
   the magic, the global word and all of Fusion's rows are byte-identical; every store is owned and every chip load
   runs from RAM. VERIFIED (tracer, all sessions).
5. **Finding: vanilla Aria treats the odd slot as a suspend save.** Aria's file select puts its cursor on a file's
   odd slot when that slot is in use, loads it instead of the file's own save, and then clears it (cvaos
   `src/code_08005894.c`; research report 10 calls the odd slot a sleep/suspend slot). In the shared layout the odd
   slot is the live copy (D1), so after a power cycle the file select loaded the last crossing state instead of the
   player's statue save, in the wrong room (VERIFIED, first version of session D: room 04-03 instead of the save room;
   `save-survival` E failed the same way). **Built:** at a normal Aria boot (no arrival) every live copy the
   directory does not flag valid is cleared before the title. Now the file select loads the statue save (VERIFIED,
   session D and `save-survival` E). The cost and the alternative are in 11.6.
6. **Crossings cost no extra frame on Aria's side**: trigger to hand-over 2 frames, hand-over to first lit frame 25,
   as before. The crossings stay within the 60-frame budget (black 29-30 Fusion → Aria, 16 Aria → Fusion). VERIFIED
   (11.7).
7. **Every new assertion was broken on purpose and failed** (11.8), except one mutation that turned out to be
   harmless (the current-sector byte, which Aria re-derives itself).

### 11.2 What the live copy holds, and which routines move it

An Aria slot is three pieces (cvaos `src/code_08012744.c`, confirmed by disassembling 0x08012744 and 0x08013620):

| Piece | EWRAM | Size | Contents (cvaos `include/structs/ewram.h`) |
|---|---|---|---|
| 1 | 0x0201325C-0x020133EB | 0x190 | player block: level, HP, MP, max HP/MP, base stats, experience, gold, item/weapon/armour/accessory inventories, red/blue/yellow/ability soul inventories and counts, equipment, equipped souls, button set-up |
| 2 | 0x02000094-0x020000B3 | 0x20 | file header: name, current sector and room (0x9E/0x9F), summary fields (0xA0-0xA8), play time (0xAC) |
| 3 | 0x020000B4-0x0200037F | 0x2CC | map bits (visited / explored), room-entry camera and position (0x334-0x33B), event flags (0x33C), warp rooms (0x378), boss flags (0x37E) |

| Step | Routine | Notes |
|---|---|---|
| Write the copy | `SaveData_SaveSlotToSram(2f + 1)` 0x08013620 (symbol `aria_save_slot`) | Sets slot 2f + 1's lock bit at Aria offset 0x0010, writes the three pieces with write-and-verify, clears the lock bit. Through the kernel's A1 the bytes land in Aria's window. Returns 0 or the failing address; only 0 leads to `kernel_save_mark_live` |
| Read it | `SaveData_LoadSlotFromSram(2f + 1)` 0x08012744 (`aria_load_slot`) | Checks the magic and the lock bit, reads the three pieces, then refuses a slot whose room-entry position is 0 |
| Hide stale copies | `sub_08013700(slot, 1)` 0x08013700 (`aria_slot_header`), `SaveData_ClearSlotInSram(slot)` 0x08013698 (`aria_clear_slot`) | The file select's own test (slot unlocked, play time not 0), then a clear |

The order of the exit follows the kernel contract (clear, write, mark, hand over), so a write torn by a power cut, or
one whose verify fails, leaves the flag clear and the next arrival fresh, never a damaged copy flagged valid.

**Resume, in `aria_mode_reset` (first main-loop pass, after Aria's own reset-state update):** if
`kernel_save_live_valid(ARIA)` and the load succeeds, the loaded state stands; the file flags byte 0x020004CC gets bits
3-5 = 2, as a file-select load leaves it; mode 4 sees level ≠ 0 and keeps the loaded player (`sub_0800C5D8` runs the
new-game set-up only for level 0). Otherwise the fresh new game of section 3. Then, in both cases, the arrival
record's room, camera, position and current sector/room bytes, `currentSaveSlot` (11.3), the black screen and game
mode 4, exactly as before. **A copy flagged valid that does not load** (a damaged chip) leaves both slot areas zeroed
again before the fresh game, because a partly loaded level would stop `sub_08014548` from setting up the new game
(VERIFIED by mutation, 11.8). Zero is what Aria's start-up leaves there (`sub_080006CC` clears `gEwramData`, cvaos
`src/main.c`); INFERRED, and consistent with session E, whose fallback arrival equals a fresh one.

### 11.3 "The file in use" (decision D5)

- **A game that began at an arrival** (a cold-boot arrival, or the first crossing into Aria) uses the kernel's active
  file: every arrival sets `currentSaveSlot` (0x02000428) to 2f, f = `kernel_save_active_file()`. After a cold boot
  that is file 1 (index 0); if Fusion has made file 2 active, Soma's statue saves go to Aria's file 2. Built and
  VERIFIED (session C: after the exit with file 2 the resumed game has `currentSaveSlot` 2).
- **A game started or loaded from Aria's own file select** carries its file: `aria_leave` calls
  `kernel_save_set_active_file(currentSaveSlot / 2)` first. VERIFIED by setting `currentSaveSlot` to 2 in play
  (session C): the directory's active file became 1, the copy went to slot 3, slot 1 stayed as it was.
- **Aria's file 3** (slot 4) has no place in the two-file layout: the kernel refuses index 2 and the current active
  file is kept. Plainly: a game on file 3 that crosses comes back on the active file (file 1 after a cold boot), and
  its next statue save overwrites that file's committed save. File 3 cannot be saved at all in this layout (its
  verify fails, `m1-shared-save.md` section 9), but the overwrite of file 1 is a real risk. INFERRED from the code,
  not run. Fix belongs to a front end or a file-select patch that hides file 3 (open point).
- Aria's own file select does **not** call `kernel_save_invalidate_file` (the contract's recommendation). Its file
  select is reached only after a boot, and every boot through the kernel clears all flags (D3); the exception is a
  return to the title without a reboot (game over), which D4 leaves out. Not built: it needs one more patch site in
  the file select.

### 11.4 What is deliberately not carried

- **Everything a vanilla save does not hold.** The player entity's transient state (velocity, invincibility frames,
  an ongoing soul effect, a transformation), projectiles, the room's enemies (they respawn on room entry anyway), the
  music, the m4a state. This is what a vanilla save and load lose too.
- **The summary fields** (0xA0-0xA8: level, map percentage, gold, character at the last save) are saved as they stand
  in RAM, not recomputed as a statue save does (`sub_080135C0`). They are what the file select shows; the copy never
  reaches the file select (11.6). So the copy is RAM byte for byte, which the checks prove.
- **0x020004CC** (file flags) and **`currentSaveSlot`** are outside the slot: the arrival sets them (11.2, 11.3).
  The cartridge-wide global word (Aria offset 0x1AF8) is Aria's own row and is read at Aria's start-up as in vanilla.
- **Play time** does not run in Fusion and does not run during the black and the fade-in: at the first controllable
  frame it equals the copy's (VERIFIED, session B: 1,193,075 both).
- **MP regeneration**: MP rose by 1 between the arrival's set-up and the first controllable frame in every resume
  (B, C, linked). Vanilla does the same on every room entry; the regeneration sub-counter is not in the slot.

### 11.5 What the games' own save features do to the live copy now (D4: nothing of this was built or run)

All INFERRED from cvaos and the traces of `m1-sram-findings.md`; none was run end to end here unless marked.

- **Statue save**: writes slot 2f (`currentSaveSlot`), the committed copy, from RAM; the live copy and its flag are
  untouched. The live copy is then older than the statue save, but a resume always follows an exit, which rewrites
  the copy first, so the older copy is never read. Vanilla quirk kept: Aria offset 0x0010 is both the lock-bit byte
  and slot 0's first byte, so every slot write sets and clears a bit in slot 0's first byte; it ends as it was
  (VERIFIED: slot 0 byte-identical across sessions B and C).
- **Sleep / suspend** (the in-play writer of slot s + 1 at 0x0804BE0C, report 10): writes the current state over the
  live copy without touching the flag. Harmless in play (the next exit rewrites it). Across a power cycle the
  boot-time clear (11.6) erases it, so **vanilla's suspend no longer survives a power cycle.**
- **The title-menu 8-byte write** into slot s + 1 + 0x190 (0x08004A48, stage 9) happens only when that slot is in
  use; after the boot-time clear only a flagged copy can be, which needs a crossing since the last boot. Not run.
- **File select copy and delete**: work on slot pairs, so they also copy or delete the odd slot. Not run.
- **Death, game over, continue**: Aria reloads its own committed slot (or, through the file select, a used odd slot);
  the live flags stay as they are; the other engine's live copy is not rolled back with it (architecture 4.2, D4).
  Not run. A return to Aria's title without a reboot does not run the boot-time clear.
- **Aria soft reset**: a BIOS SoftReset, so the kernel's cold boot (D3) and, on Aria's normal boot, the boot-time
  clear. INFERRED (the runner stops at a SoftReset).

### 11.6 Decision: clear stale live copies at a normal Aria boot

`aria_hide_stale_live_copies` runs on the first main-loop pass of every Aria boot without an Aria arrival, with the
save layer only. For each file f: unless f is the active file and Aria's flag is set, if slot 2f + 1 is in use by the
file select's own test (`sub_08013700(slot, 1)`: unlocked; play time not 0), clear it with `SaveData_ClearSlotInSram`.
The header buffer that test reads into (0x02000040-0x0200005F) is zeroed again afterwards, as the start-up left it.

- **Why:** D3 says a power cycle starts a new adventure, and the file select must show the games' own saves. Without
  the clear, Aria's file select offers the last crossing state of the old adventure, by default, in place of the
  statue save, and loads it into the room named by the map-derived current sector/room bytes (04-03 for a copy made
  in 03-23), not where Soma was.
- **Cost:** the clear writes 2 × 1,148 bytes on the first normal boot after a crossing (traced in frames 6-7 of the
  boot, session D); nothing on later boots. Its RAM side effect: `SaveData_ClearSlotInSram` zero-fills the start of
  its buffer `unk_133F4`, where the start-up left the magic's copy (scratch; read again before every use).
- **What it gives up:** vanilla's suspend slot no longer survives a power cycle (11.5).
- **Alternative for the lead:** leave the odd slots alone (one call removed). Then the suspend survives, but after a
  power cycle the file select offers the stale crossing state first, and `save-survival` E fails as it did before
  the clear. A third Aria slot per file for the live copy (findings 5.5 point 3) would keep both; it needs a piecewise
  window in the kernel's A1-A3.

### 11.7 Measurements (emulator)

| Crossing | Before (section 4.1; `m1-shared-save.md` 7.1) | Now |
|---|---|---|
| Aria exit: door trigger → hand-over | 2 frames | 2 frames (`aria-exit-fusion`, `crossing-roundtrip-*`): the copy (1,150 chip stores) and the directory (64-128 stores) are written inside the hand-over frame |
| Aria → Aria resume, 03-23 (`aria-loop-0323`, second arrival resumes) | hand-over → lit 25, → control 34 | 25, 34 |
| Aria → Aria resume, 00-00 (`aria-loop-0000`) | 27, 36 | 27, 36 |
| Fusion → Aria (`crossing-roundtrip-*`) | hand-over → Aria's entry hook 6, → first lit 25; black 28 (29 on the first start-up) | 6, 25; black 29 (30 on the first cycle) |
| Aria → Fusion | black 18 (21 on the first Fusion start-up) | black 16 (21 on the first) |
| Normal Aria boot after a crossing | - | slot clears in frames 6-7 (11.6) |

All within the 60-frame budget, every frame of each crossing checked for anything but black by the round-trip
checks. VERIFIED. The Fusion → Aria black count rose by one frame and the Aria → Fusion one fell by two; both changes
lie on Fusion's side of the crossing (Aria's parts, the 2-frame exit and hand-over → first lit 25, are unchanged), so
they belong to the Fusion track's stage, which ran at the same time (INFERRED).

### 11.8 Checks, and the mutations that prove they can fail

New checks in `tools/emu_checks/aria_save.py` (tracer sessions, chip carried from one to the next):

| Check | Sessions | Time |
|---|---|---|
| `aria-save-resume` | A statue save on file 1; B fresh cold-boot arrival, real MP use, pokes (HP, MP, experience, gold, a soul count, an item, two map bits, two event flags, a warp-room bit, play time), exit through 03-23 door 1 into the 00-00 arrival (test define), compare; C power cycle (D3), then file 2 carried (D5); D normal boot and Aria's own file select (stale copies cleared, statue save loads); E a damaged copy still flagged valid, twice (lock bit set; entry position zeroed) → fresh game; F (added by the verifier, 11.14) two exits in a row and a store-by-store replay: no torn copy is ever flagged valid | about 8 s |
| `aria-save-linked` | demo image: Samus → Soma (fresh) → pokes → Samus (real Fusion start-up, Fusion unit as in the tree) → Soma resumed, placed by the arrival record | about 3 s |

Mutations, one instruction of the Aria unit changed in every image a check builds (a scratch harness that checks the
old halfwords before patching; images under `build/aria-save/mut/`, not committed):

| Mutation | Check | Result |
|---|---|---|
| exit: slot save skipped, flag still marked | aria-save-resume | FAIL (B: no resume; C; D) |
| exit: flag not marked | aria-save-resume / aria-save-linked / save-ownership | FAIL / FAIL / FAIL (directory live [1,0], expected [3,0]) |
| exit: copy written to slot 2f (the committed slot) | aria-save-resume / save-survival | FAIL (B: committed rows changed) / FAIL (C: Aria rows 0x4A00-0x4E8C; E loads the wrong room) |
| exit: file index not carried | aria-save-resume | FAIL (C, D5) |
| arrival: flag ignored (always load) | aria-save-resume | FAIL (C: the cold-boot arrival resumed, D3 broken) |
| arrival: no zero-fill after a refused load | aria-save-resume | FAIL (E, entry position zeroed: level and gold of the copy survive) |
| arrival: entry camera y from the save | aria-save-resume | FAIL (B, C: camera at control) |
| arrival: room pointer not set | aria-save-resume | FAIL |
| arrival: current-sector byte from the save | aria-save-resume | PASS: harmless, Aria re-derives the byte from the map cell when the room loads (section 3). Kept as a finding; the camera and room mutations above cover "position from the save" |
| normal boot: no clear of stale copies | aria-save-resume | FAIL (D: the file select loads the crossing state in 04-03) |
| exit: slot save skipped | crossing-roundtrip-aria | FAIL (Aria's play time does not rise: [2, 2, 2, 2, 2]) |

### 11.9 Changes outside this track's files (smallest possible; please review)

All three are other stages' checks that asserted "nothing persists", which D2 now makes untrue by design:

- `tools/emu_checks/save_ownership.py`: the directory at the end of a linked session must hold exactly the live flags
  the image's hook units set (`LIVE_BIT_OF_UNIT`, `expected_directory`), instead of "nothing live, sequence 1". The
  hand-over session (no hook unit) is still exact. The Fusion track added its own bit to the same table the same
  night.
- `tools/emu_checks/save_survival.py`: session C compares Aria's rows without the live-copy slots 1 and 3; the magic,
  the committed slots 0 and 2, the global word and the language must still be byte-identical.
- `tools/emu_checks/crossing_roundtrip.py`: Aria's play time word (0x020000AC-0x020000AF) is tolerated in the
  cycle-to-cycle memory comparison, and must rise from cycle to cycle.

### 11.10 Hardware

The unit adds no save-chip access of its own: the exit, the arrival and the boot-time clear call Aria's own save
library routines, so the chip is written from ROM (`WriteSramFast` through the kernel's A1) and read from Aria's RAM
cores (through A2/A3), byte by byte, with the save-chip wait state set by the library; the kernel API does the same
for the directory. VERIFIED in the tracer: every store came from the save layer's store instructions, every load from
RAM, in every session. The exit runs in the door loader and the arrival on the first main-loop pass, both in Aria's
main loop (System mode, interrupts enabled, as Aria's own statue save), never in an interrupt handler (INFERRED from
the call sites). Stack: the door loader's stack plus the kernel API (about 200 bytes) and Aria's slot save (ASSUMED
well under 1 KiB). Nothing ran on hardware.

### 11.11 Limits and open points

1. Aria's file 3 (11.3): a game on it that crosses returns on the active file and its next statue save overwrites
   that file. Needs the front end or a file-select patch.
2. Vanilla's suspend does not survive a power cycle any more (11.6); the alternative is the lead's call.
3. D4 paths (death, game over, continue, native-save commit, the file select's own invalidation) are not built or
   run; 11.5 says what they do as things stand.
4. Only the transition room 03-23 and 00-00 were used as exit and arrival rooms. A live copy made in another room
   resumes the same way (the copy holds no room-specific data that the arrival does not overwrite: INFERRED).
5. **For the native-save commit hook A5 (later stage):** `aria_leave` itself calls `SaveData_SaveSlotToSram`
   (0x08013620), the routine A5 would long-jump. A5's wrapper must let a write to slot 2f + 1 from the exit through
   as a plain write (no commit), or `aria_leave` must call the original body.
6. `tools/README.md` (not this track's file) does not list `tools/emu_checks/aria_save.py` yet.

### 11.12 Contract for integration

- **Aria unit, with the save layer (`AOF_SAVE_LAYER` = 1):** a linked Aria exit writes Aria's live copy of the active
  file to slot 2f + 1 and sets Aria's flag (bit 1 << `KERNEL_ENGINE_ARIA` = 2) before `kernel_handover`; it first
  makes Aria's own file (`currentSaveSlot` / 2) active when that is 0 or 1. An Aria arrival resumes from that copy when
  the flag of the active file is set and the copy loads; otherwise it starts the fresh new game. Position always comes
  from the arrival record. Every arrival sets `currentSaveSlot` = 2 × active file. A normal Aria boot clears the odd
  slots the directory does not flag valid.
- **Without the save layer** (`--no-save-layer`) the unit never touches the chip: every arrival is fresh on file 1,
  as before this stage.
- Entry points: `aria_leave(unsigned target)` (Thumb, never returns; entered from `aria_door_exit_hook` with the
  target in r0), `aria_mode_reset` (unchanged entry). Engine routines named in `src/aria/symbols.txt`:
  `aria_save_slot` 0x08013620, `aria_load_slot` 0x08012744, `aria_clear_slot` 0x08013698, `aria_slot_header`
  0x08013700; RAM `aria_player_block` 0x0201325C, `aria_slot_part2` 0x02000094, `aria_current_save_slot` 0x02000428,
  `aria_file_header1` 0x02000040. No new patch site: the four patches of section 2 are unchanged.
- Checks to keep passing: `aria-save-resume`, `aria-save-linked`, and the seven `aria-*` checks of section 5 (the
  `aria-loop-*` checks now exercise a resume on their second arrival).

### 11.13 Reproduce

```sh
python3 tools/test_emu.py --out build/aria-save/test aria-save-resume aria-save-linked
python3 tools/test_emu.py --out build/aria-save/test aria-arrive-0323 aria-arrive-0000 aria-loop-0323 aria-loop-0000 \
    aria-exit-fusion aria-unlisted-door aria-vanilla-path
python3 tools/test_emu.py --out build/aria-save/test save-ownership save-survival crossing-roundtrip-aria
```

### 11.14 Independent verification of section 11 (2026-11-11, overnight)

A second engineer rebuilt and re-ran everything in `build/aria-save-verify/`, read the new code in the built image,
and tried to break it. Emulator only (mGBA 0.10.5, HLE BIOS); nothing ran on hardware.

**Re-run, all as claimed (VERIFIED).** `aria-save-resume` and `aria-save-linked` PASS. The full
`make test OUT=build/aria-save-verify TEST_OUT=build/aria-save-verify/test`: 80 unit tests OK, 33/33 emulator checks
PASS (3 min 18 s wall on a shared laptop, with the Fusion track's work as it was in the tree). Black frames: Fusion →
Aria 29 (30 on the first cycle), Aria → Fusion 16 (21 on the first Fusion start-up), held keys 29-30 / 16: all under
60. Aria's play time per cycle 663, 1132, 1601, 2070, 2539, as claimed. `python3 tools/patchspec.py check`: every
guard matches; the unit still has exactly the four patch sites of section 2. No ROM bytes, absolute paths or
Xanthus-only labels in the files of this stage (grep).

**The code in the image (read with objdump in the `aria-save-loop` variant).** `aria_leave` is Thumb, entered by
`bx r3` from the exit hook with the target in r0; it keeps the target in r4 (pushed), calls every kernel and Aria
routine through `bx r3` veneers, and enters `kernel_handover` with bit 0 clear (ARM). It reads `currentSaveSlot` and
calls `kernel_save_set_active_file` only for slots 0-3. The slot number passed to `SaveData_SaveSlotToSram` is
2 × active + 1, and `kernel_save_mark_live` runs only when it returned 0. `aria_mode_reset` calls the load only when
`kernel_save_live_valid` returned non-zero, zero-fills 0xBB words at 0x02000094 and 0x64 words at 0x0201325C after a
refused load, and the boot-time clear skips a file only when it is active and flagged. The unit adds no save-chip
access of its own; every chip access is Aria's library or the kernel API (tracer: every store owned, every load from
RAM, all sessions). INFERRED from the disassembly; consistent with every check.

**Mutations reproduced, one instruction of the built unit changed** (scratch harness, images under
`build/aria-save-verify/mut/`): flag ignored on arrival (always fresh) → `aria-save-resume` FAIL (B, C); live copy
written to slot 2f → FAIL (B, C, D); no boot-time clear → FAIL (D); file index not carried → FAIL (C, D); flag not
marked → `aria-save-linked` FAIL. **One gap found: removing `kernel_save_clear_live` from `aria_leave` passed every
check**, because no session left Aria with its flag already set, so nothing ever watched the order "clear, write,
mark" that protects against a power cut during the write.

**Repair (built, `tools/emu_checks/aria_save.py`): session F of `aria-save-resume`.** A self-loop image (03-23 door
1 → the 03-23 arrival) over session C's chip: power cycle, two exits in a row (the second with Aria's flag set), each
must resume exactly. Every traced store of the session is then replayed over the starting chip, and after each store
the directory a power-on would choose (`savelayout.parse_directory`) must not flag Aria's copy of its active file
unless that slot is unlocked and byte-identical to what it held when the flag was set. It PASSES on the tree as built
(two marks for file 0, no violation, 2,556 stores) and FAILS with the clear removed (violations from the lock-bit store
at chip 0x4A10 onwards in the second exit's frame). About 1 s more. The replay also shows that during the cold boot's
own directory rewrite (frame 0), the old adventure's file-1 flag can be the chosen one again for a few stores while
one copy is torn; slot 3 is untouched then and the next power-on runs the D3 rule again, so this is no torn copy
(INFERRED; the kernel's power-cut proof covers the directory itself).

**Scenario not in any check, run once (scratch experiment, not committed):** blank chip (0xFF), cold-boot arrival into
03-23, exit, resume in 00-00, a statue save in the resumed game, a warp back to 03-23, a second exit, a resume. The
statue save went to the committed slot 0 (equal to RAM apart from the play time, which ran on), the lock byte ended
0, the second exit left slot 0 byte-identical, and the second resume equalled the state before the exit. Every store
owned, every load from RAM. VERIFIED (emulator).

**Risks recorded, not repaired:**

1. *Torn write and the shared lock byte* (INFERRED from cvaos `src/code_08001004.c`). Aria's lock byte (Aria offset
   0x0010) is also the first byte of slot 0, the low byte of the player word 0x0201325C (bits that `sub_08021E10`
   and `sub_080221B0` clear; meaning not known). A power cut inside the crossing's slot write leaves bit 2f + 1 set
   there. The flag is clear then (session F proves the order), so the next arrival is fresh, as designed. But the
   boot-time clear skips a locked slot (the file-select test reports it as unused), so the bit stays, and loading
   file 1's statue save then sets that bit of the player word. Vanilla has the same exposure for a torn sleep save;
   crossings make slot writes more frequent. Not repaired: clearing a locked slot at boot would also clear a bit that
   a statue save may legitimately have written into slot 0's first byte, which would change the player's own save.
2. *The demo image never runs the boot-time clear.* It powers on into a Fusion arrival, so Aria only ever starts at
   arrivals. The flags are cleared at power-on (D3) and the first Aria arrival is fresh, but slots 1 and 3 keep the
   last copies until the next exit overwrites them. Only reachable through Aria's title without a reboot (game over,
   D4): Aria's file select would then offer such a copy as a suspend save, in the wrong room. INFERRED, not run.
3. *Aria file 3* (11.3) stays as recorded.

**Contract after verification:** unchanged from 11.12 and the stage report; the only change is the added session F,
which `aria-save-resume` now runs (keep it passing).

## 12. Save points, death, reset and Continue (stage 2 of 4 of the front end, 2026-11-11)

Built on the kernel contract of `m1-front-end.md` section 13 (as corrected by its verifier) and the lead's decisions
L1-L4 of 2026-11-11 (`00-lead-directives.md`, "Save points, two files, and how to build the front end"), inside the
orchestrator's design S1-S8. Hero policy still "bound" (the castle is Soma). Everything was run in mGBA 0.10.5 with
its HLE BIOS only (the save-chip tracer and the runner). **Nothing has run on hardware.**

### 12.1 Results in one page

1. **A statue save makes the adventure's checkpoint.** In a boot of the kernel's adventure (12.4), Aria's own save
   routine is wrapped (hook A5): `kernel_save_commit_begin`, Aria's own write and verify of slot 2f, then
   `kernel_save_commit` (or `..._abort` if Aria's write failed). Once per save. The committed copy is exactly what
   vanilla's statue save writes: Soma is healed first (slot 0 equals RAM after the save apart from the play time,
   which runs on; HP = max). The record then says: checkpoint, made in the castle, Aria's committed copy, 1 save; with
   a valid Fusion live copy, Fusion's committed copy becomes it (both heroes in one checkpoint). VERIFIED
   (`aria-checkpoint` C, `aria-checkpoint-linked`, both Fusion bases).
2. **Power cuts during a save.** Every store of the save was replayed over the chip: after each one the checkpoint a
   power-on finds is the old one or the new one, never a mixture (1,278 stores without Fusion's copy, 5,950 with it).
   VERIFIED (replay with `savelayout.checkpoint`). No window of Aria's own remains (12.5).
3. **Death returns to the checkpoint, black only.** After Aria's own death sequence (the fade of in-game sub-mode 2,
   258 frames, unchanged), on the first pass of game mode 5 and before it draws GAME OVER, the unit calls
   `kernel_restore_entry`. With a checkpoint the kernel continues it (here: Soma at the statue in the save room with the
   saved gold, HP and experience, his save state equal to the committed slot; with Fusion's live copy put back to the
   checkpoint's, so Samus is found as of the save, not later); without one the adventure begins again at the start
   arrival. Every frame from game over to the lit room is black; Aria's logo, title, file select, intro and licence
   modes never run; the kernel's screen never shows. VERIFIED (`aria-checkpoint` B and E, `aria-checkpoint-linked`).
4. **Continue (S3).** Entered with the kernel's "continue" entry (local 0x7FFE), Aria loads the committed slot of the
   active file the way its file select continues a file and goes straight into play in the save's room, at the save's
   position, black until the room fades in. VERIFIED (E, F).
5. **Soft reset** (A+B+SELECT, then START) reaches the kernel's screen from play, through the BIOS and the kernel's
   cold boot (no patch needed), with request "power-on"; the chord, START included, still held for 30 frames does
   nothing; no store. On the screen Continue returns to the save. VERIFIED (F; and on the player's image, both Fusion
   bases, in `aria-checkpoint-linked`).
6. **No route to Aria's own front end is left open in the adventure.** Game modes 0 (Konami logo; every vanilla route
   to the title passes it), 1 (title) and 2 (file select) send the player to the kernel's screen (backstop). VERIFIED
   by entering mode 0 the way those routes do (I).
7. **SLEEP is refused** with vanilla's own message ("It is not possible to pause at this time."), so Aria never
   writes a live slot of its own accord and never leaves play for its title. The native-save hook also refuses any
   native write of an odd slot (the live copies), as a second line. VERIFIED (G, H). Decision for the lead (12.9).
8. **A crossing does not save (L2).** The checkpoint is the same after every store of a crossing (1,214 stores
   replayed), the exit still writes the live copy (through the unwrapped routine), and the arrival resumes from it.
   VERIFIED (D, `aria-checkpoint-linked`).
9. **The ownership trace stays clean** in every session: each store is owned, Aria writes only Aria's rows, and the
   kernel's copies land exactly in the slots they copy (none at a save with nothing to back up or roll forward;
   Fusion's committed slot at a save after visiting Fusion; both live slots and Aria's lock byte at a death or
   Continue). VERIFIED.
10. **Every new check failed under each of nine deliberate breakages** (12.12). Every existing check passes:
    `make test` 93 unit tests OK, 51 of 52 emulator checks PASS in 4 min 48 s (the 52 include this stage's 3 and
    the Fusion track's work in progress); the one failure, `fusion-cold-boot`,
    builds an image with the Fusion unit only and no save layer, so it is the Fusion track's work in progress, not
    this unit's (12.13).

### 12.2 Every native save, death and reset path, and what it does now

Vanilla addresses. "Adventure" = a boot that took an arrival or the continue entry (12.4); "native" = Aria's own title
(local 0, or nothing pending in a test image with the v0 selector). Read in cvaos and confirmed by disassembly unless
marked.

| Path | Vanilla | In the adventure now | Native boots |
|---|---|---|---|
| Statue save (save room object 0x0805474C, calls `SaveData_SaveSlotToSram(currentSaveSlot)`) | heals, writes slot s | a save point: commit around Aria's write of slot 2f (12.5). VERIFIED | vanilla |
| `Object10Update` 0x080511F0 (flag 0x400 of 0x0200042C): reloads slot s, `sub_08043B18`, summary, saves slot s, then in-game sub-mode 2 with flag 0x200000's special branch | as read | its save goes through A5, so it is a commit. INFERRED from the disassembly; probably part of an ending; not run | vanilla |
| SLEEP (pause menu item, start `sub_0804BD38`, update `sub_0804BE0C`: `SaveData_SaveSlotToSram(s + 1)` at 0x0804BE6C, then a fade and game mode 0) | refused until the file has a save, else writes slot s + 1 and goes to the title | refused, vanilla's message 0x360 (12.9). VERIFIED. Earlier documents took 0x0804BE0C for the end-of-game "clear data" save (`m1-sram-findings.md` 3.1, INFERRED there); it is SLEEP (VERIFIED: the question it shows, H) | vanilla |
| Main menu stage 9 (`GameModeMainMenuUpdate` 0x08004A48): save slot s, then the 8-byte partner write into slot s + 1 + 0x190 | after a menu save | unreachable: game mode 2 is the backstop | vanilla |
| File select copy / delete (`sub_08012E30`, `sub_08012A08`, inline slot writes) | title menus | unreachable (modes 1, 2) | vanilla |
| Soul trade (`sub_0800A2AC`, `sub_08013164`), boss rush, sound test (modes 0xA, 8, 0xB) | title menus | unreachable: entered only from modes 1 and 2 | vanilla |
| New-game save `sub_0801352C` (inline) | after the intro | unreachable (the intro, mode 7, is entered only from mode 2) | vanilla |
| Ending saves `sub_080127F0` (inline; called from 0x0805C08C, 0x080623F0, 0x08062664 and `sub_08013960`'s area; Graham / Chaos flags) | load slot s, set the clear flags, write slot s | **left as they are** (endings are out of scope): they write the committed slot 2f directly, without a kernel commit. INFERRED from cvaos, not run (12.10) | vanilla |
| Death (player death animation -> in-game sub-mode 2 -> fade -> `sub_0800C7A4` -> game mode 5) | GAME OVER, then a key -> Konami logo -> title | `kernel_restore_entry` on mode 5's first pass. VERIFIED (forced sub-mode 2 in the checks; a real enemy hit once by hand, 12.3) | vanilla |
| Game over, credits end, any return to the title | mode 0 -> 1 -> 2 | the kernel's screen (`kernel_reset_entry`) at mode 0, 1 or 2. VERIFIED for mode 0 | vanilla |
| Soft reset (`SoftResetCheck` 0x08000950 -> `SoftReset(RESET_ALL)`) | Aria's boot | BIOS -> `kernel_boot` -> the screen; no patch. VERIFIED from play, chord held | the kernel's power-on (test images: D3 and their boot) |
| Started with nothing pending | - | front-end image: `kernel_reset_entry` (never Aria's title). INFERRED: no route found that does it | vanilla title |

### 12.3 What was run by hand, once (not in a check)

- **A real death.** Front-end image with start arrival `aria:castle-corridor-00-00`, HP poked to 1, LEFT and RIGHT
  held in turns: a zombie hit Soma at frame 1055 (HP 0), sub-mode 2 at 1056, game mode 5 at 1315, the kernel's start
  arrival token at 1316 (no checkpoint yet), Soma controllable at 1352. VERIFIED (scratch script, emulator). The
  checks enter sub-mode 2 directly (the moment the player's death animation hands over), because when an enemy reaches
  Soma is not under a check's control.
- **SLEEP's two messages** were looked at on screenshots: refused "It is not possible to pause at this time." (G);
  vanilla rule, "Pause the game?" with the hand on No (H). VERIFIED.
- **Lag at a save.** Stepping frame by frame through a statue save, Aria's main-loop counter advanced on every frame,
  in a native save, an Aria-only adventure save and a save with Fusion's copy rolled forward. VERIFIED (scratch
  script). So the commit costs no visible frame in the emulator; its stores run in the save's frame (and the next,
  with Fusion's 4,608-byte copy).

### 12.4 The adventure flag

The unit must tell a boot of the kernel's adventure from a boot of Aria's own front end: the contract keeps local 0
(test images) on Aria's title, and the older checks (`aria-vanilla-path`, `aria-route`, `save-survival`,
`aria-save-resume` A and D) play Aria's own title, file select and statue saves on selector images. Build defines
cannot tell (a front-end image may still be entered with local 0 by a test hook). So `aria_mode_reset` writes the word
`aria_adventure_word` (EWRAM 0x0203F7FC) = "AoFA" on the first main-loop pass of a boot that took an arrival or the
continue entry, with the save layer. `InitializeGame` zeroes all of EWRAM at every boot (cvaos `src/main.c`), so every
other boot reads 0 and keeps vanilla behaviour. 0x0203F000-0x0203F7FF is not used by vanilla Aria (INFERRED: the
lead's diamondsoul project keeps its own RAM there, with a canary test through the new-game flow; and in every session
of the checks here, where the flag kept working through saves, deaths, menus and crossings). The kernel's front end
uses 0x0203F000-0x0203FFFF only while it runs, between engine sessions; Aria writes the word again at every adventure
boot.

### 12.5 The save point (hook A5)

`patches.json` "save-slot-commit": a long jump over the entry of `SaveData_SaveSlotToSram` (0x08013620-0x08013627;
guard 12 bytes, up to the resume point) to `aria_native_save` (`crossing.c`), an AAPCS replacement (r0 = slot, returns
0 or the failing address; r3 is free at the entry). The vanilla body is `aria_save_slot_raw` (`hooks.s`: the four
displaced instructions, then 0x08013628). In the adventure:

- slot 2f, f the active file, and no commit open on that file: `kernel_save_commit_begin(ARIA)`, raw write,
  `kernel_save_commit(ARIA)` on success or `kernel_save_commit_abort(ARIA)`. Begin comes before every store of the
  save: the lock-bit store at Aria offset 0x0010 is inside the slot routine, and the statue makes no other store (the
  8-byte partner write is in game mode 2 only). So the kernel's roll-back covers Aria's whole write.
- a commit already open on the file (`kernel_save_file_state(f) >> 24` non-zero, for example the kernel's test probe,
  which calls begin itself): the raw write, part of that commit (the kernel's `save-checkpoint` relies on this and
  passes).
- an odd slot: refused, no store, a non-zero result (the caller sees a failed write; SLEEP shows its failure message
  and play goes on: H).
- any other slot (cannot happen: every adventure boot sets `currentSaveSlot` = 2f): the raw write.

The crossing exit (`aria_leave`) writes the live copy through `aria_save_slot_raw`, so a crossing never commits.

**Power cuts.** With begin before the first store, the replays found only the old and the new checkpoint at every
store (12.1 item 2). What remains is the kernel's (`m1-front-end.md` section 10): Aria's lock byte can keep a lock bit
after a cut inside any Aria slot write, as in vanilla; the model assumes a cut loses at most the byte being written
(ASSUMED). The ending saves (12.10) are not journaled.

### 12.6 Continue (local 0x7FFE)

`aria_continue` (`crossing.c`), on the first main-loop pass: `SaveData_LoadSlotFromSram(2f)` (as the file select,
cvaos `sub_080074C0`), file flags bits 3-5 = 2 (as a file-select load leaves them), `currentSaveSlot` = 2f, the room
to enter = `GetRoomPointer(current area, current room)` (0x08001980) of the save; the save's own room-entry camera and
position stand; black (BLDCNT 0x00FF, BLDY 16) and game mode 4, as an arrival. The blank hook darkens the hardware
for this entry too (without it one frame shows before the room: mutation `continue-not-black`). A committed copy that
does not load sends the player to the kernel's screen (`kernel_reset_entry`), never into a half-loaded game (INFERRED;
not run: the kernel only continues an engine whose committed copy it holds).

Position after Continue: Soma stands at the statue, (123, 143) in room 0:14, facing right, as vanilla's own load of a
statue save. VERIFIED (E, F, linked).

Like an arrival, this entry calls `aria_scene_skip_on()`: Aria's start-up zeroes `gEwramData`, so the bit its scene
update reads for START has to be set again in every boot that enters play, this one and the resume of 12.9 included.
Only the arrival set it until 2026-11-15, and after any death START ended no scene (`m5-samus-castle.md` section 40).

### 12.7 Death and the backstop

`patches.json` "death-game-over", "guard-mode-konami", "guard-mode-title", "guard-mode-file-select": the jump-table
entries of `GameModeUpdate` for game modes 5, 0, 1, 2 (0x08000538, 0x08000524, 0x08000528, 0x0800052C; 4-byte guards)
point at `aria_mode_guard_case` (even address: the dispatcher enters with a Thumb `mov pc`, as for the reset case,
section 2.1). `aria_mode_guard`: in the adventure, mode 5 -> `kernel_restore_entry`, modes 0-2 -> `kernel_reset_entry`;
otherwise the mode's vanilla update. Why mode 5's first pass: `sub_0800C8C8` has faded the screen to black and
`sub_0800C7A4` has cleared the game in the last in-game frame; mode 5's stage 0 would set up GAME OVER. While the kernel
restores (about two frames of copies) the recorded mode stays 5 but its stage stays 0 and the screen black (checked).
These four table words lie inside the 0x880 bytes Aria copies to IWRAM at boot (section 2.3); `aria-vanilla-path`
excuses them from the patch list as before and passes.

Why modes 0-2 and not 7-0xB: the intro, boss rush, soul trade and sound test are entered only from modes 1 and 2.

### 12.8 Soft reset

No patch. `SoftReset(RESET_ALL)` (0x080D8140: RegisterRamReset, then the BIOS SoftReset) clears IWRAM 0x03007E00 up,
the token with it, and enters the cartridge at `kernel_boot`, which on a front-end image goes to the screen with
request "power-on". The screen ignores keys held when it starts. VERIFIED from play with the whole chord held 30
frames (Aria-only and player images, both Fusion bases): screen up 8 frames after START, no engine started, no store.
What a soft reset shows before the screen is the BIOS reset (the screen is black in the emulator; on hardware the
reset passes through forced blank, ASSUMED white for a few hundred cycles as at power-on, `m1-front-end.md` 7).

### 12.9 Decision: SLEEP is refused -- **withdrawn 2026-11-15**

**Withdrawn.** The lead's answer to the question this section ends with is *"vanila's one shot restore from room
entry"*, and that is what is built: SLEEP is allowed in the adventure, writes the file's live copy where vanilla
keeps its own suspend, records a one-shot suspend with the kernel and leaves play for the kernel's screen, whose
Continue resumes it once. `docs/design/m5-samus-castle.md` 39 is the build; the paragraphs below are what stood
until then.


`patches.json` "sleep-refused": a long jump over 0x0804BD8C-0x0804BD93 of `sub_0804BD38` (guard 32 bytes, covering
both resume points and the literal) to `aria_sleep_gate` (`hooks.s`). In the adventure it takes vanilla's refusal path
with message 0x360 ("It is not possible to pause at this time.", the one vanilla shows in a boss fight); otherwise
vanilla's rule. Why: SLEEP writes the odd slot (the live copy) and leaves play for Aria's title. Inside the lead's
decisions a crossing does not save and only a save point makes a checkpoint, so SLEEP cannot keep its meaning
("suspend here, resume later"). Refusing it is what vanilla already does in some situations and loses nothing.
**Alternatives for the lead:** (a) SLEEP quits to the kernel's screen without saving (like a soft reset; progress
since the checkpoint is lost, which "Pause the game?" does not suggest); (b) SLEEP becomes a save point where Soma
stands (a suspend that survives power-off; contradicts "only a save point makes a checkpoint" unless the lead wants
it); (c) remove the item from the menu (more patching, same effect as now).

### 12.10 Left as it is: the endings

Not run, INFERRED from cvaos. The good and bad endings save through `sub_080127F0` (inline slot write, not through
A5): it reloads slot 2f, sets the clear flags, writes slot 2f directly, so Aria's committed copy changes without a
kernel commit (the record still names the old checkpoint; a power cut inside that write is not journaled). Then the
credits (mode 6) end at mode 0, which now sends the player to the kernel's screen; Continue would load the cleared
save. `Object10Update`'s save does go through A5 and becomes a commit. To route an ending into the kernel properly
later: wrap `sub_080127F0` with begin/commit (one more long jump) and decide what the screen shows after an ending.

### 12.11 Checks (`tools/emu_checks/aria_checkpoint.py`)

| Check | Image | Time |
|---|---|---|
| `aria-checkpoint` | Aria unit only, the screen, start arrival `aria:dance-hall-03-23`, 03-23 door 1 -> the 00-00 arrival (test define); one tracer session A-I over a blank chip, then H on a variant with the vanilla SLEEP rule (`AOF_ARIA_TEST_SLEEP_ALLOWED`) | about 5 s |
| `aria-checkpoint-linked` (`-mars`) | both units, the screen, start arrival `fusion:s1-west-tube` (the player's image), on each Fusion base: New, death before a save (Samus in the tube again), Samus (energy 190) -> Soma, statue save, Soma -> Samus (energy 290) -> Soma, death, Soma -> Samus (energy 190 again), soft reset with the chord held | about 11 s each |

Steps A-I are in the module's docstring. The frames from each trigger to the lit room are watched one by one (Aria's
game mode and stage, the token, the kernel's screen state, a screenshot classified black / white / lit); a mode counts
as run only when Aria's frame counter runs (its start-up zeroes EWRAM, so the mode byte reads 0 then). The statue is
reached with Aria's room-change request (the save-survival route: room 0:14, walk to the statue, UP), and 03-23 again
the same way.

**Measurements** (frames at 59.73 fps; VERIFIED in the checks):

| What | Frames |
|---|---|
| Statue save, Aria only: Aria's 1,150 stores and the kernel's 128 record stores | all in 1 frame; no lag frame |
| Statue save with Fusion's live copy rolled forward: + 4,608 kernel-copy stores, 192 record stores | 2 frames of stores; no lag frame |
| Death: sub-mode 2 (Aria's own fade) -> game mode 5 | 258 (vanilla) |
| Death: game mode 5 -> Soma controllable (start arrival / Continue at the statue / with Fusion's copy restored) | 35 / 37 / 38 |
| Death: sub-mode 2 -> controllable | 294-297 |
| Continue on the screen: A -> first lit / controllable | 23 / 32 |
| New on the screen: A -> first lit (03-23) | 27 |
| Soft reset: START of the chord -> the screen up | 8 |

### 12.12 Mutations (each check must be able to fail)

A scratch harness (not committed) built every image as the check does, then changed the Aria unit or the relocated
jump table in the images of these checks only (old bytes checked first; output under `build/aria-fe/mut/`):

| Mutation | Check | Result (VERIFIED) |
|---|---|---|
| `no-commit` (the adventure magic in `aria_native_save`'s literal pool := 0: statue saves stay plain) | aria-checkpoint / -linked | FAIL: C (no checkpoint), replay 1 distinct checkpoint, E/F restart at the start arrival, no kernel copies; linked: Fusion not in the checkpoint |
| `no-death-hook` (mode 5 entry back to vanilla) | aria-checkpoint / -linked | FAIL: GAME OVER drawn (stages 0-3), no Continue |
| `no-backstop` (modes 0-2 back to vanilla) | aria-checkpoint | FAIL: I, Konami logo runs (stages 1-3), lit and white frames, no screen |
| `sleep-open` (the gate's magic := 0) | aria-checkpoint | FAIL: G, the "Pause the game?" question opens |
| `odd-slot-open` (`aria_native_save`'s odd-slot test removed) | aria-checkpoint | FAIL: H, SLEEP writes and leaves play (mode 0, the screen) |
| `no-continue` (the continue literal 0x7FFE := 0x7FFD) | aria-checkpoint | FAIL: E, F: Aria's licence logo, Konami logo and title run, not black |
| `continue-not-black` (the blank hook's continue id := 0xFFFD) | aria-checkpoint | FAIL: E, F: one non-black frame before the room |
| `leave-through-hook` (`aria_leave` calls the wrapped routine) | aria-checkpoint | FAIL: D, the exit's odd-slot write is refused, no resume |

The SLEEP check (G) first failed to see the question in H because the hand starts on "No"; the check presses LEFT
before A now, and `odd-slot-open` fails it.

### 12.13 Changes outside this track's files (please review)

- `tools/emu_checks/crossing_progress.py`, check `crossing-native-save`: the pinned fact "the directory was not
  changed by it (no A5)" is replaced by "the statue save made the checkpoint (A5): in the castle, both committed
  copies, 1 save" (record live [1, 0], flags [7, 0], committed [3, 0], saves [1, 0]), and its docstring says so. The
  kernel's contract asked for this change once A5 existed. The old assertion (only the live flags) still held, so the
  check would have passed while describing the old behaviour. Nothing else in that file changed.
- **Not changed, but now true of other stages' checks:** `save-checkpoint` (both bases) runs Aria's Continue entry for
  real (Aria in play at the probe's save position instead of Aria's title) and passes unchanged; the probe's own save
  goes through A5 as "a commit already open" (12.5).
- `fusion-cold-boot` failed in the full run. It builds `units="fusion"` with no save layer, so no file of this track
  is in its image; the Fusion track was changing `src/fusion` at the same time. Theirs.

### 12.14 Decisions for the lead, and what argues against the design

1. **SLEEP refused** (12.9), alternatives listed there.
2. **Death goes straight to the restore**, no card (S5). The card's place is the kernel's (`front.c`).
3. **Every native write of the committed slot in the adventure is a commit** (A5 at the routine's entry, not at the
   statue's call site): `Object10Update`'s save becomes one too. Alternative: hook only the statue's call (then that
   object would change the committed copy outside a commit).
4. **Native writes of a live slot are refused**, not redirected. No vanilla feature that can still be reached needs
   them.
5. **The adventure flag in EWRAM** (12.4). Alternative: decide by build defines; that would send a local-0 test boot
   of a front-end image (the kernel's `save-checkpoint` uses one) to the screen.
6. **Backstop at modes 0-2 only** (12.7).
7. Nothing in the building argued against S1-S8. One thing the lead may notice: Aria's own death sequence (Soma's
   death animation, then a 258-frame fade) is long; S5 keeps it, and the kernel's part after it is about 0.6 s.

### 12.15 Limits and hardware

- Emulator only. ASSUMED on hardware: the BIOS SoftReset path as in the HLE BIOS; the reset's forced blank (12.8).
  INFERRED from the code: `aria_native_save` runs in the statue object's update (main loop, System mode, interrupts
  on), never in an interrupt; its stack need is the kernel's commit (about 290 bytes, `m1-front-end.md` 13) plus 32
  bytes and Aria's own slot routine, on Aria's IWRAM stack. `kernel_restore_entry` and `kernel_reset_entry` are
  called through a register (gcc long calls, `bx` into ARM) from System mode with interrupts on; they quiesce first.
- Music after Continue and after a death was not checked (the room's own song should start as on any load).
- Death in a boss fight, in the Chaotic Realm, as Julius, or with flag 0x200000 of 0x0200042C (sub_0800C8C8's other
  branch) was not run.
- Continue from a committed copy that does not load: built, not run (12.6).
- Aria's file 3 is unreachable in the adventure (no file select), so the risk of `m1-aria-track.md` 11.11 item 1 is
  gone there.
- The demo's start arrival is Fusion's; an adventure that begins in the castle (`--start-arrival aria:...`) works
  (`aria-checkpoint`) but is not what `make demo` builds.

### 12.16 Contract for integration

- **Aria unit, save layer on, a boot that took an arrival 1..N or the continue entry:** `SaveData_SaveSlotToSram`
  of slot 2f (f = `kernel_save_active_file()`) is a save point: begin, Aria's write, commit / abort. Other native
  writes of an odd slot are refused. Game mode 5 calls `kernel_restore_entry`; modes 0, 1, 2 call
  `kernel_reset_entry`; SLEEP is refused. The crossing exit and arrival are unchanged (live copies only).
- **Continue entry (local `KERNEL_LOCAL_CONTINUE`):** loads Aria's committed slot 2f, black only, in play at the
  save's position.
- **Nothing pending on a front-end image:** `kernel_reset_entry`. **Local 0, or nothing pending on a test image:**
  vanilla Aria, including its statue saves, game over, title and SLEEP.
- New patch sites (vanilla, `src/aria/patches.json`, group "save"): 0x08000524, 0x08000528, 0x0800052C, 0x08000538
  (words), 0x08013620 (long jump), 0x0804BD8C (long jump). New symbols in `symbols.txt`. RAM: the word 0x0203F7FC
  while Aria runs.
- Test defines: `AOF_ARIA_TEST_EXIT_TARGET` (as before), `AOF_ARIA_TEST_SLEEP_ALLOWED` (H).
- Checks to keep passing: `aria-checkpoint`, `aria-checkpoint-linked`, `aria-checkpoint-linked-mars`, and every check
  of sections 5 and 11.

### 12.17 What other documents should now say (not this track's files)

- **README.md:** a statue save in the castle saves the whole adventure; dying in the castle returns to the last save
  point (or to the start before the first save); soft reset in the castle shows the new/continue screen; SLEEP says it
  cannot pause.
- **tools/README.md:** `emu_checks/aria_checkpoint.py` (`aria-checkpoint`, `aria-checkpoint-linked`,
  `aria-checkpoint-linked-mars`); the `make test` counts.
- **architecture.md 4.2 / 4.5 (as built):** Aria's death hook is the game-over mode's first pass; the backstop is the
  dispatcher's entries for modes 0-2; Aria's soft reset needs no hook.
- **m1-sram-findings.md 3.1 and 5.1:** 0x0804BE0C is SLEEP (the pause menu's suspend), not a clear-data save; A5 is
  built at the routine's entry and refuses odd slots in the adventure; the ending saves are `sub_080127F0`, inline.
- **m1-shared-save.md 9 and 16.6:** Aria's statue save, death, game over and soft reset as in 12.2.
- **m1-crossing-prototype.md Part A:** in the castle, a statue save is a real save; death and soft reset as above.

### 12.18 Reproduce

```sh
python3 tools/test_emu.py --out build/aria-fe/test aria-checkpoint aria-checkpoint-linked aria-checkpoint-linked-mars
make test OUT=build/aria-fe TEST_OUT=build/aria-fe/test
python3 tools/build_combined.py --units aria --out-dir build/aria-fe/dev --start-arrival aria:dance-hall-03-23
```
