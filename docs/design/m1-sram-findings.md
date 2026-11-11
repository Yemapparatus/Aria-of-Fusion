# M1 SRAM findings: what each engine does to the save chip, and how both can share it

Date: 2026-11-11. Stage 2 of the M1 crossing prototype (save-sharing research). Owner of this file: the SRAM spike
(`tools/spikes/sram/`, outputs in `build/sram/`). Addresses are **vanilla** GBA addresses (Fusion USA `AMTE`, Aria USA
`A2CE`); SRAM offsets are offsets from 0x0E000000. Nothing here is built into the image yet.

Tags: **VERIFIED** (measured or read in this session; the source is named), **INFERRED** (reasoned from verified facts),
**ASSUMED** (not checked). "Emulator" means mGBA 0.10.5 through libmgba with its HLE BIOS; nothing here ran on hardware.

## 0. Results in one page

1. **Every SRAM store of each engine goes through one ROM routine**: Fusion's `SramWrite` (0x08004C54, store at
   0x08004C78) and Aria's `WriteSramFast` (0x080D81A4, store at 0x080D81C8). Every SRAM load runs in a RAM copy of
   the library's read or verify loop (Fusion: copies on the stack, 0x03007Dxx; Aria: 0x030021E0 and 0x03002140).
   VERIFIED in the emulator on every scenario run here (17 boot, play and save scenarios, 0 exceptions), and
   statically: the only BL to `WriteSramFast` is from `WriteAndVerifySramFast` (0x080D82C8), and `SramWrite` is
   called only from Fusion's `sram_misc` routines and `SramWriteChecked` (section 2.1).
2. So the cheapest complete fix is at those **choke points**, not at the 50-odd address-forming sites: a kernel write
   firewall in each engine, plus, in Aria, a constant base shift applied in the write routine and in the two RAM-core
   pointers. That makes the "are the 52 sites all of them?" question (review-combined-rom M3) moot: every computed
   address, literal or not, passes the choke point (INFERRED from 1).
3. **Fusion's boot** (`Sram_ReadAll` 0x0807EEA4, also run by its soft reset) checks three header copies (0x0000,
   0x0080, 0x7100) and **erases all 32 KiB when none is valid**; otherwise it validates each of its three files and,
   per file: rewrites the backup from the main copy (main valid), or fills main and backup with 0xFF (both invalid,
   which foreign data always is). It also writes 0x0080-0x00FF, 0x7040-0x70BF and 0x7FE0-0x7FEF on every boot.
   VERIFIED (mf asm read, traces F1-F7).
4. **Aria's boot** wipes all 32 KiB and writes its magic at 0x0000 when the 16-byte magic is missing; with the magic
   present it writes only its lock byte (0x0010) and, when the stored language is invalid, the language word
   (0x1AFC-0x1AFF). Aria never addressed an offset above 0x1AFF in any run or in the static scan. VERIFIED (A1-A6).
5. **With vanilla save code, nothing in SRAM survives a crossing.** A 256-byte record at 0x0100 is lost both ways:
   Fusion -> Aria (Aria finds no magic and wipes everything) and Aria -> Fusion (Fusion finds no header and erases
   everything). VERIFIED (X1, X2). Any save made in one engine during the M1 prototype is therefore gone after the
   next crossing (INFERRED from X1/X2; the prototype's own document says the same).
6. **Proposed: 10 guarded patch sites** (5 Fusion, 5 Aria, section 5.1) and a **two-file layout** with exact offsets
   (section 5.3). Emulated in the tracer, the layout carries a kernel area of 9,128 bytes, a Fusion save and an Aria
   save through five alternating engine boots with **0 kernel bytes changed**, and Aria's save loads after Fusion's
   boot (R1-R5, VERIFIED in the emulator with the patches *emulated*, not built). The two Fusion byte patches F2/F3 were
   applied to a scratch ROM and keep a live copy at Fusion's backup address through boot (VERIFIED in the emulator).
7. **Two adventure files fit**, with about 3.4 KiB of kernel space to spare, if Fusion's per-file backup slot becomes
   the live copy (patch F2). What would force one file is listed in section 5.5.
8. **The headless runner cannot trace SRAM writes today** (no memory-access hooks). The addition is small: wrap the
   CPU core's store and load function pointers. It is implemented and working in `tools/spikes/sram/sram_tracer.c`
   (section 6).

## 1. Method

- **Write trace.** `sram_tracer.c` is a small libmgba driver (our code; the static libmgba SDK the lead's diamondsoul
  checkout already holds; built with the host gcc; nothing downloaded). It wraps `cpu->memory.store8/16/32` and
  `storeMultiple` and records every store into 0x0E000000-0x0FFFFFFF: frame, store PC, LR, the first four odd ROM
  words on the stack (a heuristic call chain), offset, value and the byte it replaced. A write of an unchanged value
  is still recorded. SRAM loads are profiled per load instruction. VERIFIED working: the pattern it writes matches
  `common.pattern()`, and its traces agree with the static reading of both games (sections 2 and 3).
- **Foreign data.** Experiments seed SRAM with a position-dependent pattern that contains no 0x00 and no 0xFF byte, so
  an erase to 0xFF and a zero fill both show (review-combined-rom R-a's point about E9).
- **Patch emulation.** `policy fusion` and `policy aria 0x4A00` in the tracer apply the proposed firewall and base
  shift to byte accesses inside the emulator. They test the layout and the patch *semantics*, not patch code.
- **Static scan.** `sram_static.py` decodes every halfword of both ROMs as Thumb and lists SRAM literals, `movs/lsls`
  constructions, BLs into the save libraries and loads of Aria's library pointer cells. It over-approximates (two
  Fusion hits are pointer tables at 0x080A5258 and an Aria hit at 0x080FFB42 is text); the runtime traces are its
  complement.
- Every run stayed well under 60 s (largest: Fusion new game, 17,000 frames in about 7 s). One tracer at a time.

## 2. Fusion

### 2.1 Every routine that touches the save chip

Names are from the mf decomp (MIT; `src/sram_misc.c`, `src/sram/sram.c`, `asm/disasm_0x0807e678.s`). Addresses are
VERIFIED by disassembling the ROM (`objdump`), except the `sram_misc` ones, which are mf's `@brief` offsets and match
the disassembly.

| Vanilla | mf name | SRAM it touches | When it runs |
|---|---|---|---|
| 0x08004C54 | `SramWrite` | **the only store loop** (store at 0x08004C78), any range; sets WAITCNT SRAM to 8 cycles; runs from ROM | via everything below |
| 0x08004BF0 | `SramWriteUnchecked` | reads only (copies its loop to the stack, then SRAM -> RAM) | header and file reads, flash test |
| 0x08004CC4, 0x08004D28 | `SramCheck`, `SramWriteChecked` | verify loop on the stack; write + verify, up to 3 tries | header, misc blocks |
| 0x0807EEA4 | `Sram_ReadAll` | calls the four below | `InitializeGame` (0x08000798) and the soft reset (0x080008EC) |
| 0x0807FAE0 | `SramTestFlash` | **writes 0x7FE0-0x7FEF twice** (a test string, then each byte + 1) | every boot |
| 0x0807EF28 | `Sram_ReadHeader` | reads 0x0000-0x00FF and 0x7100-0x717F; repairs a bad copy from a good one; **if all three copies are bad: `EraseSram` (all 32 KiB) then `Sram_WriteHeader` (0x0000, 0x7100)**. With copy 0 good it rewrites copy 1 (0x0080) every boot | every boot |
| 0x0807FB84 | `unk_7fb84` (per-file validation) | reads 0x0200-0x7FFF into the EWRAM mirror (0x02038200); for each of files A, B, C: status 0 (main valid) -> EWRAM main->backup, **then the backup slot in SRAM := main**; 1 -> EWRAM backup->main, no SRAM write; 2 -> EWRAM fills, no SRAM write; 3 (main and backup both fail checksum *and* magic, i.e. blank or foreign) -> **main and backup := 0xFF in SRAM** | every boot |
| 0x080800F4, 0x08080264 | `SramRead_MostRecentSaveFile`, `SramRead_Language` | 0x7000-0x703F read only; language copies 0x7040 / 0x7080: the good copy is copied over the other, **both zero-filled when both are bad** | every boot |
| 0x08000C60 | `EraseSram` | **0x0000-0x7FFF := 0xFF** | header all bad; "Yes" in the erase-all menu (0x080809F0) |
| 0x08000C28 | `EraseSram_Unused` | 0x0100-0x7FFF | no caller (VERIFIED by the BL scan) |
| 0x08000D08 / 0x08000D34 | `WriteMostRecentFileToSram` / `...BackupToSram` | file main (0x0200 + 0x2400 n) / backup (0x1400 + 0x2400 n), 0x1200 bytes, unchecked | boot validation, saves, file select, intro, ending |
| 0x0807F3AC | `Sram_QuickSave` (4 stages on 4 calls) | stage 0: backup slot := EWRAM backup (the *previous* save); 1: build the save in EWRAM; 2: main slot := new save; 3: EWRAM main->backup | save station (message banner, call at 0x0802ACEC) and the debug pause menu (0x0807D3BC) |
| 0x0807F0F8 | `Sram_ProcessIntroSave` | stage 2: main slot | end of the new-file intro |
| 0x0807F2B4 | `Sram_ProcessEndingSave` | stage 2: main slot | ending |
| 0x08080068 | `SramWrite_MostRecentSaveFile` | 0x7000-0x703F (checked) | `RoomReset` (0x08064AEC) on the first room of a file |
| 0x080801D4 | `SramWrite_Language` | 0x7040 (checked) | language change |
| 0x08080744, 0x080807EC, 0x08080994 | `Sram_EraseFile`, `Sram_CopyFile`, `Sram_SetCurrentFile` | file slots; `Sram_SetCurrentFile` writes back a file repaired from its backup (status 1) or blanks one (status 2) | Fusion's file select only |
| 0x08000E2C | `unk_e2c` | 0x7800-0x7BFF | `DemoEnd` while recording a demo (debug only; INFERRED never in retail) |
| 0x08000E14 | `unk_e14` | 0x7FF0-0x7FFF | no caller (VERIFIED by the BL scan) |

The 3 `movs/lsls` constructions of 0x0E000000 (0x08000C7A, 0x08000C9C, 0x08000DAA) are inside these routines
(VERIFIED). Fusion stays at offset 0 in every proposal, so none of its address sites needs to change.

**Fusion-owned bytes** (what a vanilla Fusion with a valid header ever writes outside menus, debug and erase):
0x0000-0x00FF, the six file copies 0x0200-0x6DFF, 0x7000-0x70BF, 0x7100-0x717F, 0x7FE0-0x7FEF. VERIFIED (traces).

### 2.2 Experiments (`fusion_sram.py`, `build/sram/fusion/`)

| # | Input | What Fusion wrote (by caller) | Tag |
|---|---|---|---|
| F1 | all 32 KiB foreign | header check fails 3/3 -> `EraseSram` 0x0000-0x7FFF, header copies 0 and 2, files A-C main/backup (already 0xFF), language copies zeroed, flash test. Every byte changed | VERIFIED |
| F2 | F1's result, new game on file A, intro to control (17,000 frames) | intro stage 2: file A main 0x0200-0x13FF; first room: 0x7000-0x703F. File A backup **not** written | VERIFIED |
| F3 | soft reset (A+B+START+SELECT) in play | same writes as a boot: 0x7FE0, 0x0080, file A backup := main, files B/C := 0xFF, language copies; back to the title | VERIFIED |
| F4 | Fusion's own bytes from F3, every other byte foreign | 0x0080 copy 1 (same bytes), **file A backup := main** (4,607 bytes changed), **0x2600-0x6DFF := 0xFF** (files B, C), language copies, flash test | VERIFIED |
| F5 | F4, but file A backup = a *different valid* save | backup overwritten with main: the bytes that differed now equal main | VERIFIED |
| F6 | F4, but file A main foreign and backup valid | file A untouched in SRAM (status 1: repaired in EWRAM only); files B, C erased | VERIFIED |
| F7 | F4 with L+R held from power-on | same boot writes; game mode 6 (erase-all prompt). Nothing more without input | VERIFIED |

Not run: a save at a save station (no cheap route to one; the debug quick-save needs a menu I did not drive). What a
station save writes is read from the code above (INFERRED): backup slot := the save from before, then main := the new
save. The ending, the erase-all "Yes" and the file-select copy/erase were not run either.

## 3. Aria of Sorrow

### 3.1 Every site that forms a save-chip address

All SRAM traffic goes through Nintendo's AGB SRAM library, "fast" variant (`SRAM_F_V102`; cvaos `src/agb_sram.c`):

| Vanilla | Routine | Role |
|---|---|---|
| 0x080D81A4 | `WriteSramFast` | **the only store loop** (store at 0x080D81C8); runs from ROM; only caller `WriteAndVerifySramFast` (VERIFIED, BL scan) |
| 0x080D82C8 | `WriteAndVerifySramFast` | write, then verify through `gVerifySramFast`; up to 3 tries; returns the failing address or 0 |
| 0x080D8164 / 0x080D81E4 | `ReadSramFast_Core` / `VerifySramFast_Core` | copied to IWRAM 0x030021E0 / 0x03002140 by `SetSramFastFunc` (0x080D8230); every SRAM load runs there (VERIFIED, read profile: PCs 0x03002202 and 0x03002162 only) |
| 0x030052D4 / 0x030052D8 | `gReadSramFast` / `gVerifySramFast` | IWRAM cells holding 0x030021E1 / 0x03002141; set from the literal words at **0x080D8280 / 0x080D82BC**; loaded by 17 functions before each call (VERIFIED, scan) |

Callers that form addresses, by role (literal words from the scan: 61 `ldr` sites over 53 literal words, values
0x0E000010, 0x0E0001A0 (slot + 0x190), 0x0E0001C0 (slot + 0x1B0), 0x0E001AF8, 0x0E001AFC; plus 3 real `movs/lsls`
constructions of 0x0E000000 at 0x08001008, 0x08001068, 0x080010A2):

| Role | Functions (vanilla) | Offsets | Runs in play? |
|---|---|---|---|
| Magic check | `SramCheckInitialized` 0x08001094 (`movs/lsls`) | 0x0000-0x000F read | boot, and before every slot read |
| Wipe + magic | `SramInitialize` 0x08001004 (`movs/lsls` x2) | 0x0000-0x7FFF := 0, magic at 0x0000 | boot when the magic is missing |
| Lock bits | `SramLockSaveSlot` 0x080010E4, `SramUnlockSaveSlot` 0x08001124, `SramCheckSaveSlotUnlocked` 0x08001164 | **0x0010**, one bit per slot; it is also slot 0's first byte (VERIFIED: writes to 0x0010 by both) | around every slot write |
| Slot write | `SaveData_SaveSlotToSram` 0x08013620 (and an inlined copy in 0x0801352C, 0x080127F0, 0x08012A08, 0x08012E30, 0x08013038, 0x08013164) | slot n = 0x0010 + 0x47C n: 0x190 player block, 0x20, 0x2CC | yes (statue) |
| Slot clear | `SaveData_ClearSlotInSram` 0x08013698 | slot n := 0 | file select (new game, copy, delete) |
| Slot read | `SaveData_LoadSlotFromSram` 0x08012744; header reads 0x08013700, 0x08013854 | slot n | load; file select |
| 8-byte partner write | inside 0x08004A48 (cvaos `code_08002454.c` case 9) | slot (s+1) + 0x190, only if that slot is in use | after a save from that menu |
| Global data | 0x08013788 (word 0x1AF8), 0x080137B8 (read), 0x080137FC (flags \|= 3), `SaveData_SaveLanguage` 0x080138E8 / `..._LoadLanguage` 0x0801391C (0x1AFC) | **0x1AF8-0x1AFF** ("slot 6" is 8 bytes in use, not 0x47C) | boot (language), game completion |

Who writes which slot, with `s` = `currentSaveSlot` (0x02000428; 0, 2 or 4, two slots per file):

| Caller | Writes | What it is |
|---|---|---|
| 0x0805474C (special-object update 0x0805474D, table entry 0x084F0F48) | slot s | **the save statue** (VERIFIED, A4: chain 0x08054A2D) |
| 0x080511F0 (special-object update, table entry 0x084F0F18) | loads slot s, saves slot s | unknown object (INFERRED from disassembly only) |
| **0x0804BE0C** (entity update, table entry 0x085254EC) | **slot s+1** on an A or B press | INFERRED: the end-of-game "clear data" save. It is the only in-play path to the odd slot found |
| 0x08004A48 | slot s, then 8 bytes into s+1 | a save menu stage (cvaos `code_08002454.c`) |
| 0x0805C08C, 0x080623F0, 0x08062664 | slot s via 0x080127F0 / 0x080137FC; global word | ending / game completion paths (INFERRED from cvaos comments: Graham and Chaos death flags) |
| 0x0800A448 (soul trade), 0x080074C0 / 0x08007914 / 0x08007B8C (file select) | any slot, incl. other files' | title-menu features only (INFERRED) |

Report 03's "3 files + 3 quicksaves" and report 10's "sleep/suspend slot" describe the odd slot. Nothing found here
behaves like a suspend: the odd slot is written only at what looks like the clear-data prompt, the 8-byte partner
write, and the file-select menus (INFERRED; the clear-data reading is not run).

### 3.2 Experiments (`aria_sram.py`, `build/sram/aria/`)

| # | Input | What Aria wrote | Tag |
|---|---|---|---|
| A1 | all 32 KiB foreign | wipe 0x0000-0x7FFF := 0 (`SramInitialize`, 32,768 stores), magic 0x0000-0x000F, lock byte, language 0x1AFC | VERIFIED |
| A2 | magic kept, all else foreign (also inside Aria's slots) | lock byte and the language word only (the foreign language value was replaced by the default). Foreign bytes inside its slots were left alone at boot | VERIFIED |
| A3 | A1's chip with 0x1B00-0x7FFF foreign; new game on file 1 to control | **nothing** (a new game writes no SRAM until the first save) | VERIFIED |
| A4 | then the statue in 0:14 | slot 0 only: 0x0010-0x048B (0x190 + 0x20 + 0x2CC) and the lock byte; caller chain 0x08054A2D | VERIFIED |
| A5 | then soft reset (SELECT+START held, then A+B; `SoftResetCheck` 0x08000950 ignores the chord if all four keys are new in one frame) | nothing; reads of magic, global data and language | VERIFIED |
| A6 | A5's chip with 0x1B00-0x7FFF re-patterned; boot, load file 1, to control | nothing; Soma back in control | VERIFIED |

A superseded first run of A3 used a chip whose slot 1 held foreign bytes; there the file select cleared slot 1
(0x048C-0x0907) through `SaveData_ClearSlotInSram`. That run was replaced by the one above and its output not kept.

## 4. Crossing between vanilla engines (`cross_sram.py`, `build/sram/cross/`)

A 256-byte record at 0x0100-0x01FF (the kernel directory's place) on a chip formatted by one engine, then the other
engine boots:

| # | Chip formatted by | Then boots | Record kept | Why |
|---|---|---|---|---|
| X1 | Fusion | Aria | **0/256** | Aria's magic is missing: full wipe |
| X2 | Aria | Fusion | **0/256** | Aria's magic sits on header copy 0 and its wipe zeroed copies 1 and 2: `EraseSram` |
| X3 | Fusion | Fusion | 256/256 | control |
| X4 | Aria | Aria | 256/256 | control |

All VERIFIED in the emulator. Consequences for M1 (INFERRED): (a) the IWRAM token of `m1-crossing-prototype.md`
section 2.1 is the right channel until the patches below exist; (b) no SRAM-resident record, and no save of either
engine, survives a crossing in the prototype; (c) the minimum set that lets an SRAM record survive both ways is Fusion
F1 plus Aria A1-A4 (section 5.1), because each engine's boot alone destroys the other's data.

## 5. Proposal: one chip, two engines, a shared block

### 5.1 Patch sites

Guards are the SHA-1 of the vanilla bytes at the site (`sram_static.py`; `build/sram/proposed-patches.json` holds the
same list in the shape of `src/*/patches.json`). The build translates Aria sites with `tools/layout.py`. "longjump" is
`ldr r3,[pc,#0]; bx r3; .word target` (8 bytes; every site below is 4-aligned; r3 is an AAPCS scratch register at
each function entry, and no argument of these functions is in r3). Kernel routine names are proposals.

| # | Engine | Vanilla | Len | Kind | SHA-1 of vanilla bytes | Purpose |
|---|---|---|---|---|---|---|
| F1 | Fusion | 0x08004C54 | 8 | longjump | `a6afa6e32e2b9b8af11093f230577106cb8c8282` | `SramWrite` -> `ksram_fusion_write`: set WAITCNT SRAM 8 cycles, store only bytes inside Fusion's ranges (5.3), drop the rest. Covers `EraseSram`, file C erases and every future path |
| F2 | Fusion | 0x0807FC0C | 8 | 4 x `mov r8, r8` | `9647477a69820cd1dbd015fef6067645491716f7` (4 B at 0x0807FC0C) and `165a3db6a4cfdbd855824861acb56234bc1336a1` (4 B at 0x0807FC10) | status 0 of the boot validation: no EWRAM main->backup copy and no SRAM backup write, so the backup slot can hold the live copy |
| F3 | Fusion | 0x0807FCEE | 2 | `cmp r5, #2` -> `cmp r5, #1` | `6865eee407c63a1cb6fab9c69f452ca0f5ede3b9` | validate files A and B only (file C's slots belong to Aria and the kernel) |
| F4 | Fusion | 0x0807F3AC | 8 | longjump | `52ca7e4539f5edcb5447274b3186e633ea437a98` | `Sram_QuickSave` -> `ksram_fusion_quicksave`: native-save commit (5.4) |
| F5 | Fusion | 0x08000824 | 8 | longjump | (in `src/kernel/patches.json`) | L+R erase-all prompt: **already handled** by `fusion-lr-gate` (M1 stage 1). No new patch; listed so nobody patches 0x08000824-0x0800082B twice |
| A1 | Aria | 0x080D81A4 | 8 | longjump | `a6afa6e32e2b9b8af11093f230577106cb8c8282` | `WriteSramFast` -> `ksram_aria_write`: offset o -> 0x4A00 + o for o in [0x0000, 0x1200) or [0x1AF8, 0x1B00); drop every other offset |
| A2 | Aria | 0x080D8280 | 4 | literal word | `78d4e5d248ac3fabc35399694524e8178831f36b` | value stored in `gReadSramFast`: 0x030021E1 -> `ksram_aria_read` (adds 0x4A00 to r0, then `bx` to 0x030021E1) |
| A3 | Aria | 0x080D82BC | 4 | literal word | `f3d65e159971150407e74c9a12dbfa7adf454f99` | value stored in `gVerifySramFast`: 0x03002141 -> `ksram_aria_verify` (adds 0x4A00 to r1, then `bx` to 0x03002141) |
| A4 | Aria | 0x08001004 | 8 | longjump | `3504f7e2a7d824599b0ce0c503656b228e91cb67` | `SramInitialize` -> `ksram_aria_format`: zero Aria's own offsets only, write the magic (from Aria's table at vanilla 0x084F0B18), return 0. Needed because the vanilla wipe's verify would fail on the dropped bytes and skip the magic, so Aria would re-wipe at every boot (INFERRED from the code at 0x08001004) |
| A5 | Aria | 0x08013620 | 8 | longjump | `b631c3bacbd9d8bc1a255f2ab17337c5c8ac7633` | `SaveData_SaveSlotToSram` -> `ksram_aria_save_slot`: native-save commit (5.4); refuse or redirect a write to slot s+1 (the clear-data path) so it cannot overwrite the live copy |

F1 and A1 have identical vanilla bytes: both are the same Nintendo library loop (VERIFIED, same SHA-1).

Why this set and not a per-site remap (architecture 3.2 patch 3): A1-A3 move every Aria access by construction,
whatever formed the address; the 52 known sites need no change. The read and verify loops keep running in RAM as in
vanilla; the wrappers in ROM only do arithmetic before jumping there. Writes run from ROM, as both vanilla write loops
do (VERIFIED: store PCs 0x08004C78 and 0x080D81C8 are ROM). The base shift is a constant, so no kernel RAM is needed
before Aria's RAM clear, and the Aria wrappers stay contiguous (a chunk never straddles the window once A4 replaces
the wipe).

Not patched, with the reason: Fusion's header repair and `EraseSram` (the firewall confines them to Fusion's ranges;
a cartridge's first Fusion boot then formats only Fusion's ranges: VERIFIED emulated, R1); Fusion's flash test and
language copies (Fusion-owned); Aria's lock byte (inside Aria's window); Aria's 8-byte partner write (lands in the
live copy of the same file, which the commit rewrites anyway: INFERRED).

### 5.2 What was checked of the patches

- F2 + F3 applied to a scratch copy of the ROM (`fusion_patch_check.py`; guards checked first; copy deleted after):
  over F5's input, the live copy at file A's backup address **survives** boot in SRAM and is what Fusion's EWRAM
  backup buffer (0x02039400) holds afterwards; file C's range 0x4A00-0x6DFF is untouched; file B (foreign) is still
  blanked, which is Fusion's own range. Vanilla on the same input: backup overwritten, 0x2600-0x6DFF erased. VERIFIED
  in the emulator; title reached in both.
- F1, A1-A4 emulated (`layout_roundtrip.py`, section 5.4). F4 and A5 are design only.

### 5.3 Layout (two adventure files)

F1 and F2 are the adventure files; C is the committed copy, L the live copy. "Aria offset" is what Aria's code
addresses; the physical offset is 0x4A00 + Aria offset.

| SRAM range | Size | Owner | Content |
|---|---|---|---|
| 0x0000-0x00FF | 0x100 | Fusion | header copies 0 (0x0000) and 1 (0x0080) |
| 0x0100-0x01FF | 0x100 | kernel | directory: magic, layout version, seed hash, per-file valid flags and sequence numbers, last file |
| 0x0200-0x13FF | 0x1200 | Fusion | file A main = **F1 Fusion C** |
| 0x1400-0x25FF | 0x1200 | Fusion | file A backup = **F1 Fusion L** (needs F2) |
| 0x2600-0x37FF | 0x1200 | Fusion | file B main = **F2 Fusion C** |
| 0x3800-0x49FF | 0x1200 | Fusion | file B backup = **F2 Fusion L** |
| 0x4A00-0x4A0F | 0x10 | Aria | magic (Aria offset 0x0000) |
| 0x4A10-0x4E8B | 0x47C | Aria | slot 0 = **F1 Aria C** (its first byte is also the lock byte, as in vanilla) |
| 0x4E8C-0x5307 | 0x47C | Aria | slot 1 = **F1 Aria L** |
| 0x5308-0x5783 | 0x47C | Aria | slot 2 = **F2 Aria C** |
| 0x5784-0x5BFF | 0x47C | Aria | slot 3 = **F2 Aria L** |
| 0x5C00-0x5FFF | 0x400 | kernel | shared block **F1 C** (Aria offsets 0x1200-0x15FF: dropped by A1) |
| 0x6000-0x63FF | 0x400 | kernel | shared block **F1 L** |
| 0x6400-0x64F7 | 0xF8 | kernel | spare (Aria offsets 0x1A00-0x1AF7: dropped by A1) |
| 0x64F8-0x64FF | 0x8 | Aria | global word (offset 0x1AF8) and language (0x1AFC); cartridge-wide by nature |
| 0x6500-0x68FF | 0x400 | kernel | shared block **F2 C** |
| 0x6900-0x6CFF | 0x400 | kernel | shared block **F2 L** |
| 0x6D00-0x6DFF | 0x100 | kernel | directory backup |
| 0x6E00-0x6FFF | 0x200 | kernel | spare (commit journal, handoff record if the IWRAM token ever needs more room) |
| 0x7000-0x70BF | 0xC0 | Fusion | most-recent-file block 0x7000, language copies 0x7040 / 0x7080 |
| 0x70C0-0x70FF | 0x40 | kernel | spare |
| 0x7100-0x717F | 0x80 | Fusion | header copy 2 |
| 0x7180-0x77FF | 0x680 | kernel | spare |
| 0x7800-0x7BFF | 0x400 | unused | Fusion's demo record (debug only); the firewall drops it; keep empty |
| 0x7C00-0x7FDF | 0x3E0 | kernel | spare |
| 0x7FE0-0x7FEF | 0x10 | Fusion | flash test, written at every Fusion boot |
| 0x7FF0-0x7FFF | 0x10 | unused | Fusion's `unk_e14` target (no caller) |

Totals: Fusion 0x4A50, Aria 0x1208, kernel data 0x1200 (directory, its backup, four shared blocks), kernel spare
0xD98 (3,480 bytes), unused 0x410. Each engine may write only its own rows; the firewalls enforce it for Fusion and
Aria. The architecture's v2 table (section 3.2) differs in three places, all from evidence here: Aria's global data is
8 bytes, not 0x47C (so F2 C moves from 0x6980 to 0x6500); 0x7FE0-0x7FEF is written at every Fusion boot; 0x7000-0x70BF
is written too, so the 0x7000 block is Fusion's, as v2 already had it.

### 5.4 Semantics, and the emulated round trip

Kernel duties the layout assumes (design; nothing built):
- **Crossing out of an engine**: the kernel writes that engine's live copy (Fusion: build the save in EWRAM with
  `SramWrite_WorldData` 0x0807FEA4 and `SramWrite_ToEwram` 0x0807F450, copy it to the backup slot; Aria:
  `SaveData_SaveSlotToSram(2f+1)`), the shared L block, then the directory.
- **Entering an engine**: Fusion's boot (with F2) leaves the live copy in its EWRAM backup buffer (VERIFIED, 5.2); the
  entry hook copies backup -> main in EWRAM and loads. Aria loads slot 2f+1.
- **Native save** (F4, A5): the engine writes its C copy as usual; the kernel then sets that engine's L := C, the other
  engine's C := its L, shared C := shared L, and bumps the directory's committed sequence number last. Without this
  hook a later crossing would load a live copy older than the save just made (INFERRED).
- **Death and continue**: architecture 4.2 (copy C to L for both engines and the shared block).
- Fusion's own two-generation backup (backup = the save before the last one) is given up by F2; a power cut during a
  save then falls back to the live copy, which F6 shows Fusion's boot already does (status 1) (INFERRED from F6).

Round trip with F1 and A1-A4 emulated (`layout_roundtrip.py`, `build/sram/roundtrip/`): kernel rows filled with a
pattern (9,128 bytes), then

| Step | Engine, action | Kernel bytes changed | Writes dropped by the emulated firewall | Result |
|---|---|---|---|---|
| R1 | Fusion first boot (no header) | 0 | 22,960 | Fusion formatted only its own rows |
| R2 | Fusion new game to control | 0 | 9,216 (file C erase) | file A valid (checksum) |
| R3 | Aria first boot, new game, statue save | 0 | 28,152 (wipe outside its offsets) | magic at 0x4A00, slot 0 at 0x4A10, 5,788 stores moved |
| R4 | Fusion boot | 0 | 9,216 | Aria's window and kernel rows intact; Fusion rewrote file A's backup (no F2 in this emulation) |
| R5 | Aria boot, load file 1 | 0 | 0 | Soma in control in the save room (room 0x0850F7EC): Aria's save survived Fusion's boot |

All stores in these runs were byte stores (the emulation covers 8-bit accesses; no 16- or 32-bit SRAM access occurred).
VERIFIED in the emulator, with the patches emulated.

### 5.5 Two files or one

Two files fit (5.3), INFERRED from the verified ownership above, under these conditions:
1. F2 is accepted, so Fusion's backup slot is the live copy. If the lead wants to keep Fusion's own backup generation,
   each file needs another 0x1200 for Fusion's live copy: 0x2400 for two files, against 0xD98 spare. **That forces one
   file** (file B's slots, 0x2400, then hold F1's Fusion live copy and more).
2. A shared block stays at or under 0x400 per copy (budget 0x330, architecture 3.2, INFERRED). Four blocks plus all
   spare rows give 0x1D98 bytes, so about 0x600 per copy is the ceiling for two files once fragmentation is allowed
   for (INFERRED arithmetic, not laid out); beyond that, one file.
3. Aria's slot s+1 may be used as the live copy. The only in-play writer of s+1 found is the INFERRED clear-data
   save (0x0804BE0C) and the 8-byte partner write; A5 must intercept the first. If a vanilla feature that must keep
   working needs slot s+1 of its own (clear data that the player can later load, for example), each file needs a
   third Aria slot: 0x47C x 2 = 0x8F8, which fits in the spare rows (0xD98), but only if Aria's window is remapped
   piecewise instead of linearly (A1-A3 become a small table): INFERRED, not designed.

### 5.6 Hardware notes

- Both games write SRAM from ROM code and read it only from RAM copies of the read loop (VERIFIED by the PCs above).
  The kernel should do the same: its writes may run from ROM; its reads (directory, handoff, shared blocks) should run
  from RAM, for example by calling Fusion's `SramWriteUnchecked` (0x08004BF0, which copies its loop to the stack) or
  Aria's `gReadSramFast`. Why Nintendo's library keeps reads in RAM is ASSUMED (cartridge bus sharing), not checked.
- Both set the WAITCNT SRAM field to 8 cycles before access (VERIFIED, disassembly); the kernel routines must too.
- Byte accesses only (VERIFIED in all traces). Nothing relies on SRAM mirroring.
- Everything above ran in mGBA with its HLE BIOS; none of it ran on a cartridge.

## 6. The write trace that proves no stray write remains

**What it must show.** On the patched combined image, pre-fill the chip with a pattern that has no 0x00 and no 0xFF,
with the kernel rows holding a known image. Record every SRAM store with its PC. Attribute each store to its writer by
PC: Fusion code below 0x08800000, Aria 0x08800000-0x08FFFFFF, kernel 0x09000000 and up (combined addresses: the PC
alone identifies the engine), RAM PCs by the routine that copied them. Pass = every store's physical offset lies in its
writer's rows (5.3), and every kernel row equals the kernel's last own write. Scenarios: cold first boot of the
cartridge, crossings both ways (repeat several times), new game, native save in each engine (a Fusion save station
needs a route or a test hook), load, death and continue, game over, soft reset in each engine, L+R held through a
crossing and at a cold boot, the ending and Aria's clear-data prompt, and Aria's file-select features if any stay
reachable.

**The runner today cannot do it** (VERIFIED, `docs/research/12` section 2.3 and 4, `<diamondsoul>/tools/emu/aos-runner.c`):
it has no breakpoints or memory-access hooks; `trace add NAME 0x0E000000 0x8000` samples SRAM over the bus after each
frame, which shows value changes per frame but misses a store of an unchanged value, a write later restored in the same
frame, and the PC.

**The addition is small and done here.** `tools/spikes/sram/sram_tracer.c` wraps the core's `store8/16/32`,
`storeMultiple` and `load8/16/32` pointers (the mechanism mGBA's debugger uses for watchpoints) and logs SRAM accesses
with PC, LR and a stack call chain: about 100 lines of hook code in a standalone driver of about 600 lines, against the libmgba SDK
already on this machine. It runs at about 1,400-2,400 frames per second with the hooks on (measured: 1,500 Aria boot frames in 1.0 s,
17,000 Fusion frames in about 7 s). It runs any ROM, including
`build/combined.gba`. Two ways forward: promote it into `tools/` with an emulator check (our code, GPL), or add the same
hooks to the runner as a `trace sram` command (the lead's project). The first needs no change outside this repository.

## 7. Not done, and open points

- No patch code exists; F4 and A5 (native-save commit) are design. The kernel routines named in 5.1 do not exist.
- Not run: Fusion save station, ending, erase-all "Yes", file-select copy/erase; Aria clear-data prompt (0x0804BE0C),
  game completion paths, soul trade, file copy/delete; any death or game over. Their SRAM effects above are read from
  code (INFERRED).
- The role of Aria's 0x080511F0 (loads and re-saves slot s) is unknown.
- The trace in section 6 has not been run on a patched image (none exists).
- `THIRD-PARTY.md` does not mention libmgba: the tracer only links it locally and nothing is committed from it. If the
  tracer is promoted into `tools/`, record libmgba (MPL-2.0) there.
