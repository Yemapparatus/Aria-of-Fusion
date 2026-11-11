# M1 crossing prototype, stage 2: the Aria track (arrival and exit hooks)

Status: stage 2 of 4 of the M1 crossing prototype, Aria side (2026-11-11, overnight, no lead available). It builds on
the kernel contract of `m1-crossing-prototype.md` section 8. Hero policy "bound" (the castle is Soma). Vanilla Aria,
relocated by `ARIA_DELTA`. No persistence: every arrival starts from a fresh new-game state (see section 7).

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
| Current sector/room 0x0200009E/F | the record's `cur_sector`/`cur_room` | what a vanilla door entry leaves at that spot: the engine derives them from the map cell under Soma (`sub_0801083C`), so the right edge of transition room `03-23` gives **(4,3)**, not (3,23) (VERIFIED, vanilla door entry); 00-00 gives (0,0) (VERIFIED) |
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

1. **No persistence (by the brief).** Every arrival is a fresh new game after the opening. Level, souls, items,
   flags, map and play time do not cross. Aria's boot re-initialises its SRAM after Fusion has run (section 4.3), so
   saves do not survive a crossing.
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

## 8. What a save-based arrival would change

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
