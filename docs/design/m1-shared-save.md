# M1 shared save: the kernel's save layer

Date: 2026-11-11 (overnight, no lead available). Stage 1 of 4 of "progress survives a crossing". This stage builds the
kernel side: one save chip shared by both engines, the kernel directory, the save API, the cold-boot rule, the
promoted save-chip tracer and the checks. The engine tracks (stages 2 and 3) write and resume from the live copies on
top of it; their contract is section 12.

**On MARS's base patch (2026-11-11, `m1-mars-base.md` section 5):** F1 to F3 apply unchanged (MARS changes none of
their bytes and adds no other path to the chip: `mars-ownership`, `mars-progress`); the Fusion exit writes the live
copy with its own copy step because MARS reuses 0x0807FB48; F2 changes meaning for MARS's game-over reload, which
restores the EWRAM backup copy (the live copy) over the main copy.

**Front end (2026-11-11, `m1-front-end.md`; section 18 here):** the directory record is format 2 (layout version 2:
checkpoints per file; section 3 below describes format 1), the API has commit, abort, file state, the reset entry
and the restore entry (section 4), and the cold-boot rule D3 now applies only to test images with a cold-boot
arrival or the v0 selector (section 5): an image without one powers on to the kernel's new/continue screen and
forgets nothing.

**Status after integration (stage 4, section 16): progress survives a crossing.** On the demo image, Samus and Soma
each come back exactly as they left, over five round trips with both heroes' state changed every cycle; every store
to the chip stays in its writer's rows; both games' committed saves stay byte-identical; a power-on starts a new
adventure (D3) and leaves the games' own saves loadable. Sections 0-15 are the stage-1 record; where they say that
nothing carries progress yet, section 16 supersedes them. Section 17 is the independent verification of the
integration (own black-frame measurements, play, soft resets, Aria's SLEEP, chips from the original games).

Addresses are **vanilla** GBA bus addresses (Fusion `AMTE`, Aria `A2CE`) unless marked "image". Chip offsets are
offsets from 0x0E000000. Claims are tagged **VERIFIED** (measured or read here; the method is named), **INFERRED** or
**ASSUMED**. Everything was run in mGBA 0.10.5 with its HLE BIOS only (the runner, or the tracer, which is the same
emulator core). **Nothing has run on hardware.** The research this builds on is `m1-sram-findings.md`; where this
document reports a measurement on the built image, it supersedes the emulated ones there.

## 0. Results in one page

1. **The save chip is shared.** Seven guarded kernel patches (findings F1-F3, A1-A4; not F4 or A5) confine each
   engine to its rows of the layout of findings section 5.3 (decision D1). On the real patched image, every store to
   the chip in 10 traced sessions (three chip contents, cold boots, 6 crossings each, hand-overs into normal boots,
   a new game, a statue save, two file-select loads) came from one of the save layer's four store instructions, was a
   byte, and landed in its writer's rows, and every load of the chip ran from RAM (`save-ownership`, `save-survival`,
   `save-directory`). VERIFIED.
2. **Both games' saves survive.** A Fusion file made by a new game and an Aria file made by a statue save survive
   the other engine's start-up and six crossings byte for byte, and each still loads from its own file select
   (`save-survival`). VERIFIED. (At stage 1 nothing carried progress across a crossing; since stages 2-4 it does:
   section 16.)
3. **The directory** (32 bytes, two copies at 0x0100 and 0x6D00, magic, layout version, sequence number, checksum,
   active file, per file a flag per engine) comes up valid and empty on a blank or foreign chip without touching any
   other byte, carries flags across hand-overs both ways, survives a corrupted primary copy and repairs it, is
   reset by a cold boot, and no single store of the session leaves both copies invalid (`save-directory`). VERIFIED.
4. **The API** for the engine units: `kernel_save_live_valid`, `kernel_save_mark_live`, `kernel_save_clear_live`,
   `kernel_save_active_file`, `kernel_save_set_active_file`, `kernel_save_invalidate_file`, `kernel_save_dir_state`
   (`src/kernel/include/kernel.h`, `kernel.inc`). Thumb C on the caller's stack; chip reads from a loop copied to
   the stack, writes from ROM.
5. **Crossings got shorter**, because neither engine re-initialises the chip after the other any more: black frames
   Fusion → Aria 35 → 28, Aria → Fusion 25 → 18; trigger to the hero responding 56 → 49 and 37 → 30 (section 7).
   VERIFIED (both round-trip checks, with and without the save layer, same session conditions).
6. **Existing proofs kept.** The baseline and hand-over checks now build their images with `--no-save-layer`, so they
   still prove the relocation, the boot selector and the hand-over frame for frame against vanilla; new checks prove
   the save-layer images against vanilla with every difference named. Three checks of other tracks needed a one-line
   change each (section 8).
7. **Every new check was broken on purpose and failed**, except where noted: removing F3 or A4 is invisible to the
   chip-level checks by design and is caught by `save-ownership` (F3) and `save-baseline` (A4) (section 6.6).

## 1. The layout as built

`layout.json` "save" holds it (`python3 tools/savelayout.py show`); the build generates
`<out>/gen/aof_save_layout.h` and `.inc` from it for the kernel. It is findings section 5.3 unchanged.

| Chip range | Owner | Content |
|---|---|---|
| 0x0000-0x00FF | Fusion | header copies 0 and 1 |
| 0x0100-0x01FF | kernel | **directory, primary copy** (32 bytes used at 0x0100; the rest reserved) |
| 0x0200-0x13FF / 0x1400-0x25FF | Fusion | file A main = file 1 Fusion committed / file A backup = **file 1 Fusion live copy** |
| 0x2600-0x37FF / 0x3800-0x49FF | Fusion | file B main = file 2 committed / file B backup = **file 2 Fusion live copy** |
| 0x4A00-0x4A0F | Aria | magic (Aria offset 0x0000) |
| 0x4A10-0x4E8B / 0x4E8C-0x5307 | Aria | slot 0 = file 1 Aria committed (first byte: lock bits) / slot 1 = **file 1 Aria live copy** |
| 0x5308-0x5783 / 0x5784-0x5BFF | Aria | slot 2 = file 2 committed / slot 3 = **file 2 Aria live copy** |
| 0x5C00-0x63FF, 0x6500-0x6CFF | kernel | reserved: shared blocks (D4: not in this stage; untouched). Since 2026-11-11 (m3): the shared blocks, built: `m3-hero-kernel.md` |
| 0x6400-0x64F7 | kernel | reserved |
| 0x64F8-0x64FF | Aria | global word and language (Aria offsets 0x1AF8-0x1AFF) |
| 0x6D00-0x6DFF | kernel | **directory, backup copy** (32 bytes used at 0x6D00) |
| 0x6E00-0x6FFF, 0x70C0-0x70FF, 0x7180-0x77FF, 0x7C00-0x7FDF | kernel | reserved |
| 0x7000-0x70BF | Fusion | most-recent-file block, language copies |
| 0x7100-0x717F | Fusion | header copy 2 |
| 0x7800-0x7BFF, 0x7FF0-0x7FFF | unused | Fusion's debug demo record and `unk_e14` target: dropped |
| 0x7FE0-0x7FEF | Fusion | flash test |

Totals: Fusion 19,024 bytes, Aria 4,616, kernel 8,088 (64 used), unused 1,040. Aria's view of the chip: Aria offset
o in [0x0000, 0x1200) or [0x1AF8, 0x1B00) is chip offset 0x4A00 + o; every other Aria offset reads as zero and
stores to it are dropped (this is Aria's third file, slots 4 and 5, and its unused tail).

## 2. The patches

All in `src/kernel/patches.json` with `"group": "save"`; `--no-save-layer` leaves exactly these out. Guards are SHA-1
hashes of the vanilla bytes (`python3 tools/patchspec.py guard ...`, re-computed here; F1-F3 and A1-A4 match the
findings' hashes, F2 now as one 8-byte guard). Sites were re-read by disassembly before use (VERIFIED: objdump of both
ROMs; the vanilla code is quoted only as mnemonics in comments).

| # | Engine, site, length | Kind | Guard (SHA-1) | Replacement | Why |
|---|---|---|---|---|---|
| F1 | Fusion 0x08004C54, 8 | longjump r3 | `a6afa6e3...8282` | `ksram_fusion_write(src, dst, n)` replaces `SramWrite` whole | Fusion's only store loop. Copies only the parts of the destination inside Fusion's rows, drops the rest; a non-chip destination is copied plainly. Covers `EraseSram`, file C, every other path |
| F2 | Fusion 0x0807FC0C, 8 | asm: 4 x `mov r8, r8` | `62e2ef8e...ac89` | the two calls `bl 0x08002F1C` (EWRAM main → backup) and `bl 0x08000D34` (backup slot written) of boot validation status 0 | the backup slot holds the file's live copy; after boot Fusion's EWRAM backup buffer holds it |
| F3 | Fusion 0x0807FCEE, 2 | asm: `cmp r5, #1` | `6865eee4...e3b9` | was `cmp r5, #2` | the validation loop runs for files A and B only |
| A1 | Aria 0x080D81A4, 8 | longjump r3 | `a6afa6e3...8282` | `ksram_aria_write(src, dst, n)` replaces `WriteSramFast` whole | Aria's only store loop: mapped offsets shifted into the window, the rest dropped |
| A2 | Aria 0x080D8280, 4 | word | `78d4e5d2...036b` | `ksram_aria_read` (Thumb) instead of 0x030021E1 | the value `SetSramFastFunc` stores in `gReadSramFast` (0x030052D4). The wrapper reads mapped pieces through Aria's own RAM core 0x030021E1 with the source shifted, and zero-fills unmapped ones |
| A3 | Aria 0x080D82BC, 4 | word | `f3d65e15...f99` | `ksram_aria_verify` (Thumb) instead of 0x03002141 | the same for `gVerifySramFast` (0x030052D8): mapped pieces through the RAM core 0x03002141, unmapped ones compared with zero; returns the Aria-view address of the first difference |
| A4 | Aria 0x08001004, 8 | longjump r3 | `3504f7e2...cb67` | `ksram_aria_format()` replaces `SramInitialize` whole | zero Aria's rows only, write the magic read from Aria's ROM (vanilla 0x084F0B18) at run time, leave the EWRAM buffer `gEwramData->unk_133F4` as vanilla does (zeros, magic in the first 16 bytes), return 0 |

Register safety: the three long jumps sit at function entries whose arguments are r0-r2 (none for A4), so r3 is free
(VERIFIED by disassembly), and they are jumps: the wrappers return to the engine's caller with its lr. A2/A3 change
data the library loads into its cells; the wrappers are entered through the library's own `bx r3` call stubs.

Not patched, with the reason: Fusion's read routines (`SramWriteUnchecked`, which reads, and `SramCheck`) still read the
whole chip, including other owners' rows, into Fusion's EWRAM mirror at 0x02038000. Reading is harmless; the only
visible effect is the mirror's content (section 6.1). Fusion's `SramWriteChecked` verify of a dropped write would
fail, but no Fusion checked write targets a non-Fusion row (VERIFIED: every checked write in the traces lands in
0x0000-0x00FF, 0x7000-0x70BF or 0x7100-0x717F).

Why A4 is still needed although A1-A3 make the vanilla wipe self-consistent (with the zero view, the vanilla
`SramInitialize` wipe writes 4,616 bytes and verifies 32 KiB against zeros, and passes): speed and exactness. Without
A4 the first Aria start-up on a chip is 2 frames slower and Aria's IWRAM differs from vanilla in 398 words afterwards;
with it, Aria's RAM after a format equals vanilla's (VERIFIED, `save-baseline` and its A4 mutation).

Kernel size: 2,760 bytes (2,680 with `--no-save-layer`; the save code is linked either way and inert without its
patches and boot call). VERIFIED (`combined.json`).

## 3. The directory

**Superseded by record format 2** (`m1-front-end.md` section 2): the same two copies, header, sequence, active file,
live flags (same offsets) and checksum; bytes 0x0E and 0x12-0x1B now hold the pending-commit byte, per-file flags,
committed copies and save counts, and the version is 2, so a version-1 record below reads as two empty files.

Two 32-byte copies, primary at chip 0x0100, backup at 0x6D00. Little-endian. `src/kernel/save.c` (`struct dir`) and
`tools/savelayout.py` (`REC_FMT`) define the same format; `test_save.py` and `save-directory` check both sides.

| Offset | Size | Field |
|---|---|---|
| 0x00 | 4 | magic 0x44466F41 ("AoFD") |
| 0x04 | 2 | layout version (1, `layout.json` save.layout_version) |
| 0x06 | 2 | record size (32) |
| 0x08 | 4 | sequence number, +1 on every write |
| 0x0C | 1 | active adventure file (0 or 1) |
| 0x0D | 1 | number of files (2) |
| 0x0E | 2 | reserved, 0 |
| 0x10 | 1 | file 0 live flags: bit 0 Fusion's live copy valid, bit 1 Aria's (bit = 1 << engine) |
| 0x11 | 1 | file 1 live flags |
| 0x12 | 10 | reserved, 0 (room for committed-copy sequence numbers and the shared block later) |
| 0x1C | 4 | checksum: sum of the first seven words XOR 0x5AA5C33C |

A copy is valid when magic, version, size, file count, active file < 2 and checksum all hold. Reading: both copies;
the valid one with the newer sequence number (32-bit wrap-around compare) wins, the primary on a tie; neither valid
means an empty record (sequence 0, file 0, nothing live). Writing: sequence + 1, then the copy not in use first and
the other second, so a write torn at any point leaves a valid copy (old or new). A write happens only when something
changes or the two copies are not both valid and identical (then the write also repairs). Every single-byte
corruption of a record is detected (VERIFIED, unit test over all 32 bytes).

## 4. The API (`kernel.h`, `kernel.inc`)

| Routine | Does |
|---|---|
| `unsigned kernel_save_live_valid(unsigned engine)` | 1 if that engine's live copy of the active file is valid; 0 otherwise or for an unknown engine |
| `void kernel_save_mark_live(unsigned engine)` | sets that flag (active file) |
| `void kernel_save_clear_live(unsigned engine)` | clears it |
| `unsigned kernel_save_active_file(void)` | 0 or 1 |
| `unsigned kernel_save_set_active_file(unsigned file)` | 1, or 0 and no change for file ≥ 2; no flag changes |
| `unsigned kernel_save_invalidate_file(unsigned file)` | clears both flags of a file; 1, or 0 for an unknown file |
| `unsigned kernel_save_dir_state(void)` | bit 0 primary valid, bit 1 backup valid, bit 2 both valid and identical |

Calling: Thumb C in the kernel region, called through a register like the existing kernel calls (C: automatic,
`long_call`; assembly: `ldr r3, =name; bl 1f ... 1: bx r3`). AAPCS: r0-r3, r12, lr clobbered, r4-r11 kept. Stack:
under about 200 bytes of the caller's (INFERRED from the code: two 32-byte records, a 32-byte copy of the read loop,
frames). Engine code only (System mode), not interrupt handlers. They leave WAITCNT's save-chip field at 8 cycles,
as both games' libraries do. Each read costs two 32-byte chip reads; a changing call two 32-byte writes.

The kernel has no RAM: the API keeps nothing between calls; every call reads the chip.

Added by the front end (`m1-front-end.md` sections 3-6 and 13): `kernel_save_commit_begin`, `kernel_save_commit`,
`kernel_save_commit_abort`, `kernel_save_file_state` (Thumb C, the same calling rules; up to about 290 bytes of the
caller's stack), and `kernel_reset_entry`, `kernel_restore_entry` (ARM, never return). The routines above are
unchanged in name and meaning.

## 5. The cold-boot rule (D3) and the hand-over

**Since the front end** (`m1-front-end.md` section 8): D3 applies only to images built with a cold-boot arrival or
the v0 selector (test images; `combined.json` "boot" = "arrival" or "selector"). It now also settles a commit a power
cut interrupted and makes file 0 a new adventure as New would (no checkpoint, nothing committed). A front-end image
(the default and both demos) does not run it: power-on shows the screen and changes nothing on the chip unless a
commit is pending.

`kernel_boot` (`src/kernel/boot.s`) runs at power-on and after a BIOS soft reset. Unless a valid arrival token is
pending, it calls `ksave_boot` (ARM), which runs `ksave_cold_boot` (Thumb C) on the System stack at its power-on value
0x03007F00, then zeroes the stack area it may use (0x03007D00-0x03007EFF since the shared block, m3-hero-kernel.md 12) and sets WAITCNT back to 0, so the engine
starts as from power-on. `ksave_cold_boot` makes the directory say "file 0 active, nothing live", creating or
repairing it; it writes nothing when the directory already says that in two identical valid copies. With a built-in
cold-boot arrival (demo and test images) the same rule runs before the token is written; for a Fusion arrival the
kernel first sets DISPCNT to 0 (section 7.3).

**A hand-over never passes through `kernel_boot`.** VERIFIED twice: by reading `kernel_handover` (its step 10 is
`b kernel_enter_engine`, which jumps to the target's crt0), and in the emulator (`save-directory`: Fusion's flag set
before a hand-over is read back by Aria after it, and Aria's by Fusion). The "pending token" branch of `kernel_boot`
therefore only matters if a token survives a BIOS soft reset (the real BIOS is documented to clear it; ASSUMED).

## 6. Proofs

Emulator checks (`tools/emu_checks/save_*.py`; `python3 tools/test_emu.py --out build/<x>/test save-ownership` etc.).
The tracer is `tools/sram_trace.py` with `tools/sram_trace.c`, promoted from `tools/spikes/sram/`: it takes the
machine-wide emulator lock, kills a session after 60 s, builds into `build/bin/sram_trace`, and attributes stores by
the PC of the store instruction. In a save-layer image every legitimate store comes from one of four labelled `strb`
instructions in `src/kernel/save_core.s` (`ksram_store_kernel`, `ksram_store_fusion`, `ksram_store_aria`,
`ksram_store_aria_fill`), which the build lists in `combined.json`; the writer is "kernel", "fusion" (the firewall,
on Fusion's behalf) or "aria". A store from any other PC (a vanilla store loop, a RAM copy, DMA), or wider than a
byte, is a violation.

### 6.1 `save-baseline` (runner, blank chip)

The no-hook image with the save layer, against vanilla. Fusion: start-up 4 frames shorter (first main-loop pass at
frame 14 instead of 18: the firewall formats Fusion's 19,024 bytes instead of erasing 32 KiB); at the same value of
Fusion's frame counter (578, vanilla's frame 600) RAM and video memory equal vanilla's except 8 EWRAM words, all in
Fusion's mirror of non-Fusion chip rows (they are the kernel directory's backup copy at mirror 0x0203ED00) and stack
residue; START reaches the file select. Aria: title and unlock 6 frames earlier (425 instead of 431), RAM equal to
vanilla's at unlock + 120 frames except the two library cells, which hold exactly `ksram_aria_read` and
`ksram_aria_verify`; video memory identical. VERIFIED.

### 6.2 `save-handover` (runner)

Five hand-overs through the test hooks (A, F, A, F, A). Fusion #4 equals #2 and Aria #5 equals #3 byte for byte in
RAM, video memory and registers (Fusion's sound-mixing phase tolerated as before). Aria #1, the first Aria start-up on
the chip, formats Aria's rows and differs from #3 in two IWRAM words (0x030054F4, 0x030054F8) and one stack word;
recorded. Start-up from hand-over to first main-loop pass: Aria 7 frames, Fusion 11 (without the save layer 14 and 18).
VERIFIED.

### 6.3 `save-directory` (tracer, test unit `save-probe`)

The probe (`src/kernel/testhooks/save-probe/`, test images only) replaces both soft-reset checks, calls the API at each
engine's frame counter 60 and hands over at 120; results go to IWRAM 0x03007FE0-0x03007FEF. Over a chip filled with a
pattern: after the cold boot both copies hold {seq 1, file 0, nothing live} and no other byte changed; Fusion finds
nothing live, sets file 1 active, marks itself, and file 2 is refused; Aria, after a hand-over, reads file 1 with
Fusion's flag set and its own clear, and marks itself; the check then flips one byte of the primary copy; Fusion,
after the next hand-over, reads the same state from the backup (state bits 2: primary invalid) and its next write
repairs the primary (state 7, copies identical); a power cycle resets the directory to file 0 with nothing live and
sequence + 1. Every store owned, every chip load from RAM. Power-cut safety: the session's stores are replayed one at
a time over the starting chip (the step-4 corruption put back at its place in the trace), and from the moment a valid
copy first exists, no store leaves both copies invalid; step 4 is where the write order matters (the corrupted copy
must be written before the only valid one). Added by the independent verification (section 15). VERIFIED.

### 6.4 `save-ownership` (tracer)

The demo image over chips of all 0x00, all 0xFF and a pattern: cold boot and three round trips over the linked pair
(six crossings each); the test-hook image over a pattern: four hand-overs into normal boots. 0 violations in all four
sessions (kernel 64 stores, Fusion 75,312-94,288, Aria 4,638 per session); the kernel rows equal what the kernel's own
stores left there; no byte changed without a traced store; Fusion's EWRAM mirror of file C equals the chip (F3);
every word of Fusion's own rows on the chip equals Fusion's EWRAM mirror (so F1 drops nothing Fusion meant to store;
added by the verification, section 15); every chip load ran from RAM (11 load PCs in the linked sessions, 10 in the
hand-over session); directory valid and empty at the end. VERIFIED.

### 6.5 `save-survival` (tracer, five sessions, chip carried)

A: Fusion new game on file A to play (16,964 frames), file A checksum valid. B: Aria (SELECT) formats its rows, new
game, statue save in room 0:14 (image 0x08D0F7EC); Fusion's rows unchanged. C: demo image, six crossings; Fusion's
file rows 0x0200-0x49FF and all Aria rows byte-identical to the end of B. D: Fusion's own title and file select show
file A valid and load it (in play after 4,016 frames, area 0 room 0, energy 99, as saved). E: Aria's own file select
loads file 1; Soma controllable in the save room. Every store owned, every chip load from RAM. VERIFIED. About 16 s.

### 6.6 Mutations (each check must be able to fail)

A scratch harness (`build/save-layer/scratch/mutate.py`, not committed) rebuilt every save-layer image a check builds
with one defect, under `build/save-layer/mut/`, and ran the check:

| Mutation | Check | Result |
|---|---|---|
| F1 removed (vanilla bytes back at 0x08004C54) | save-ownership | FAIL: 108,032 stores from PC 0x08004C78 (vanilla `SramWrite`) |
| F1 removed | save-survival | FAIL: same, session A |
| A1 removed | save-ownership | FAIL: 48 stores from image 0x088D81C8 (vanilla `WriteSramFast`) at chip 0x0010 |
| Fusion's first owned range widened to 0x0000-0x0200 (kernel rodata) | save-ownership | FAIL: firewall stores into the directory row, 256 kernel bytes changed |
| F2 removed | save-survival | FAIL: Fusion's start-up rewrote file A's backup slot during the crossings |
| F2 removed | save-ownership | PASS, as expected: the backup slot is Fusion's own row |
| F3 removed | save-ownership | FAIL: Fusion's EWRAM mirror of file C blanked |
| F3 removed | save-survival | PASS, as expected: with F1, file C's writes never reach the chip |
| A2 removed | save-survival | FAIL: Aria found no magic, re-formatted its rows, lost the statue save |
| A2 removed | save-baseline | FAIL |
| A3 removed | save-survival | FAIL: the statue save's verify failed; file 1 loads as empty |
| A4 removed | save-baseline | FAIL: Aria's IWRAM differs from vanilla in 398 words |
| A4 removed | save-survival, save-ownership, save-handover | PASS, as expected (A4 is speed and exactness, section 2) |
| `bl ksave_boot` replaced by a no-op (no cold-boot rule) | save-directory | FAIL: no directory on the foreign chip; the cold boot does not reset it |
| `ksram_fusion_write` hangs (`b .`) | save-handover | FAIL |

All VERIFIED in the emulator. The independent verification added four more (section 15.3).

## 7. Measurements

### 7.1 Crossings (`crossing-roundtrip-fusion` / `-aria`, run with and without the save layer; `AOF_TEST_SAVE_LAYER=0`)

| Frames | F → A without | F → A with | A → F without | A → F with |
|---|---|---|---|---|
| black | 35 | **28** (29 on the first Aria start-up on a blank chip) | 25 | **18** (21 on the first Fusion start-up on a blank chip) |
| hand-over to entry hook | 13 | 6 | 17 | 10 |
| hand-over to first lit frame | 32 | 25 | 24 | 17 |
| trigger to hero responding | 56 | **49** | 37 | **30** |

So the save layer saves 7 frames each way. The earlier tracks' estimate (7 frames Aria, 4 Fusion) was right for Aria;
for Fusion it is 7 (INFERRED: the 4-frame figure was Fusion's whole-chip erase on its own data; after Aria, Fusion also
had to re-validate and blank all three files). VERIFIED.

### 7.2 Start-ups

Hand-over to first main-loop pass: Aria 14 → 7, Fusion 18 → 11 (`save-handover`). Cold boot: Fusion's first
main-loop pass at frame 14 instead of 18; Aria's title 6 frames earlier (`save-baseline`). VERIFIED.

### 7.3 The kernel's own cost at a cold boot

`ksave_boot` runs before the engine: on a blank chip (directory written) it delays the cartridge's first engine
instruction by about 8 scanlines (VERIFIED indirectly: with a built-in Fusion arrival and no DISPCNT write, rows
127-134 of frame 1 stay white in mGBA, against row 126 only without the save layer). A built-in Fusion arrival
therefore gets DISPCNT = 0 first (frames 1-3 then show nothing lit below row 125, better than before). A built-in
Aria arrival keeps the power-on DISPCNT (Aria's checks expect whole white power-on frames, a hardware reset state no
crossing has). Crossings do not run this code.

## 8. Changes to existing checks and outside this stage's files

All reported here so nothing is weakened silently.

- `baseline.py` (`fusion-boot`, `aria-boot`) and `handover.py` (all four): images built with `save_layer=False`. Their
  proofs are unchanged and still frame-exact. With the save layer they cannot hold as written: Fusion's start-up is 4
  frames shorter, its EWRAM mirror holds the directory backup, Aria's library cells point at the kernel. Those
  differences are proved and named by `save-baseline` and `save-handover`.
- `_common.build_variant`: `save_layer` option (default on) and the `AOF_TEST_SAVE_LAYER=0` switch for measurements.
- **Outside the files this stage owns (smallest changes, all in checks of other tracks):**
  - `fusion_crossing.py`, `fusion-cold-boot`: its variant is built with `save_layer=False`. The check proves the
    Fusion unit leaves a cold boot vanilla; with the save layer the chip mirror and start-up length differ by design.
  - `aria_crossing.py`, `aria-vanilla-path`: likewise `save_layer=False` (it failed on the two library cells and a
    stack word).
  - `crossing_roundtrip.py`: the cycle comparison tolerates Fusion's EWRAM mirror of chip 0x7000-0x703F
    (`FUSION_RECENT_FILE_MIRROR`). The chip is no longer wiped at each crossing, so the write counter Fusion keeps in
    its most-recent-file block (written by `SramWrite_MostRecentSaveFile` 0x08080068 on a file's first room, which every
    arrival is) now rises by one per arrival (VERIFIED: byte 1 of 0x7000 went 0x00, 0x01, 0x02, ... across arrivals;
    words 0x0203F000 and 0x0203F004 of the mirror).
- `tools/spikes/sram/common.py`: the spike's tracer now takes the emulator lock (rule of this stage); its scripts
  still run (`cross_sram.py` re-run).
- `src/kernel/boot.s`: DISPCNT = 0 before the save work for a built-in Fusion arrival (section 7.3).

## 9. What the games' own features do now (as things stand, D4)

**Superseded on 2026-11-11 by the engine stages and their integration** (section 19 below; `m1-front-end.md` section
17): a statue or station save is the adventure's checkpoint, a death returns to it, a soft reset in either game and
every route to either game's title reach the kernel's screen, Aria's SLEEP is refused. The text below is the state
before that.

**Since the front end** (`m1-front-end.md`): the kernel can commit, restore, reset and continue, but no engine calls
it yet, so every item below still holds for play inside an engine. What changed is around it: a power-on of the
demo shows the kernel's screen (New gives the tube room, Continue restores a checkpoint if one was ever committed),
and an Aria soft reset (BIOS into `kernel_boot`) shows the screen instead of starting a new adventure (VERIFIED from
Aria's title in `save-checkpoint` step H, `m1-front-end.md` section 16; not run from play). The engine stages hook the native saves (F4, A5), game over and the soft resets to the kernel.

INFERRED from the code and the traces unless marked; none of these was run end to end except where VERIFIED.

- **Fusion native save (save station)**: `Sram_QuickSave` stage 0 writes the backup slot from Fusion's EWRAM backup
  buffer, stage 2 writes the main slot, stage 3 copies main to backup in EWRAM only. With F2 the EWRAM backup buffer
  holds what the backup slot (the live copy) held at boot, so stage 0 writes the live copy row back unchanged (unless
  an engine track changes that buffer). The committed copy becomes newer than the live copy; the directory flag is
  not touched (no F4). The next crossing out of Fusion rewrites the live copy anyway (stage 2's exit hook).
- **Aria native save (statue)**: writes slot s = 2f, the committed copy; VERIFIED in `save-survival` B that it touches
  only slot 0 and the lock byte. The 8-byte partner write in 0x08004A48 writes into slot s+1 + 0x190, **the live
  copy**, when that slot is in use; the end-of-game clear-data save (0x0804BE0C) writes slot s+1 whole, **overwriting
  the live copy**, and the flag stays set (A5 is not built). Both are reached only from those menus.
- **Death, game over, continue**: each engine reloads its own committed copy through its own path; the directory is
  untouched, so the other engine's live flag stays valid and its live copy may be newer than what was reloaded here
  (a world that does not roll back together). Architecture 4.2's commit/restore is the fix (D4, not built).
- **Fusion soft reset** (A+B+START+SELECT): handled inside Fusion, never reaches `kernel_boot`, so the live flags
  survive it. With F2 its boot no longer rewrites backup slots. Loading a file afterwards leaves the other engine's
  live copy flagged valid. Recommendation for the Fusion track: `kernel_save_invalidate_file(file)` when a file is
  started or loaded from Fusion's own file select.
- **Aria soft reset**: a BIOS SoftReset into `kernel_boot`, so D3 applies: a new adventure, flags cleared.
  INFERRED (the runner stops at a SoftReset; not run here).
- **Fusion file select**: file C shows as empty (its info entry stays zeroed by F3, INFERRED); a new game or a copy
  into file C writes nothing to the chip (dropped by F1) and is lost at the next start-up. Copy A ↔ B and erase write
  both slots of the target file, including its live copy, without touching the flags. `Sram_SetCurrentFile` repairs a
  main copy from its backup (status 1): with F2 that copies the **live copy over the committed copy** if the
  committed copy is damaged.
- **Fusion erase-all** (L+R at a cold boot, "Yes"): `EraseSram` through the firewall erases Fusion's rows only;
  Aria's rows and the directory survive (VERIFIED for the erase call path in the F1 traces: the first boot on a
  foreign chip runs the same `EraseSram`; the menu "Yes" itself was not run). The flags were already cleared by D3.
- **Aria file select**: files 1 and 2 are slots 0 and 2; the odd slots are live copies, and copy or delete of a file
  also writes its odd slot (INFERRED: they operate on slot pairs). File 3 (slots 4-5) reads as empty; saving to it
  writes nothing and its verify fails (VERIFIED in the A3 mutation that a failed verify leaves the save unmade and
  play continuing), so a game on file 3 cannot be saved.
- **The kernel's own rows** are written only by the kernel (VERIFIED in all traced sessions).

## 10. Hardware

What the code does to stay hardware-safe, and what is only checked in mGBA 0.10.5 with its HLE BIOS:
- Reads of the chip run from RAM: the kernel copies a 9-instruction Thumb loop to the stack and calls it there; Aria's
  wrappers call Aria's own RAM cores; Fusion's reads are unpatched (stack copies). Writes run from ROM, as both
  games' write loops do. VERIFIED in the emulator: the tracer's load profile over a cold boot and six crossings on the
  demo image lists only RAM PCs reading the chip (0x03002162 and 0x03002202, Aria's RAM cores; 0x03007D20-0x03007D8A,
  Fusion's stack copies; 0x03007E4C, the kernel's stack copy at the cold boot), and every store PC is one of the four
  ROM store instructions. Since the verification (section 15) this is asserted by `save-ownership`, `save-survival`
  and `save-directory`: a chip load from any PC outside EWRAM/IWRAM fails them. Why Nintendo's libraries read from
  RAM is ASSUMED (findings 5.6).
- Every kernel routine that touches the chip first sets WAITCNT bits 0-1 to 3 (8 cycles), keeping the other bits, as
  both libraries do; `ksave_boot` puts WAITCNT back to 0 before entering the engine. Byte accesses only (VERIFIED: no
  16- or 32-bit chip store in any trace).
- ASSUMED: that a real 32 KiB SRAM or FRAM cartridge (and flashcarts' SRAM emulation) behave as mGBA's for byte
  accesses at 8 wait states; that the real BIOS's SoftReset leaves the chip alone; that the power-on DISPCNT/backdrop
  state matches mGBA's (section 7.3 is an mGBA observation).
- A power cut during a directory write leaves at least one valid copy: VERIFIED in the emulator by replaying every
  traced store of `save-directory` one byte at a time (section 6.3), including the case with only one valid copy.
  That a real chip loses at most the byte being written at a power cut is ASSUMED.

## 11. Decisions made here, and what argues against D1-D5

- **D1** built as given. Nothing argued against it. Aria's third file and Fusion's file C are unusable in this layout
  (section 9); a front end or file-select patch should hide them later.
- **D2** is the engine tracks' to build; the kernel side (flags) is here. Recommended order in an exit hook: clear,
  write the copy, mark (section 12), so a torn live copy is never flagged valid.
- **D3** built. Note: a Fusion soft reset does not count as a cold boot (it never reaches the kernel), so it does not
  start a new adventure.
- **D4** nothing of F4, A5, death, the shared block or the front end built; the reserved rows are untouched.
- **D5** the kernel side is cheap and done: `kernel_save_set_active_file`. Carrying the engine's own file index into
  a crossing needs one call in each exit hook (the engine knows its file: Fusion `gMostRecentSaveFile`, Aria
  `currentSaveSlot / 2`); that is the engine tracks'. A game on Fusion's file C or Aria's file 3 cannot be carried
  (the call refuses index 2); the recommendation is to keep the current active file in that case, which is index 0
  after a cold boot, and to say so in the engine track's document.
- The directory records the layout version but not a seed hash (architecture 3.2 lists one); there is no seed yet.
  The reserved bytes 0x12-0x1B have room.
- Reading of the record on every API call, rather than caching it, because the kernel has no RAM.
- The save-layer code is linked into every image; `--no-save-layer` removes its patches and the boot call only.

## 12. Contract for the engine tracks

Stable interface. Names and formats here will not change without a note in this document.

1. **Include** `kernel.h` (C) or `kernel.inc` (assembly). Call the save API like the other kernel routines (through a
   register). AAPCS registers; under about 200 bytes of your stack; engine code only, not in an interrupt handler.
2. **Your live copy** is in your own rows, written and read by your own engine's save code:
   - Fusion, file f (0 or 1): the backup slot, chip 0x1400 + 0x2400 f, 0x1200 bytes, the same format as the main slot.
     `SramWrite` through F1 can write it; Fusion's boot (with F2) loads it into the EWRAM backup buffer
     (sSaveDataEwramBackupPointers[f]) and validates both copies (gSaveFilesInfo[f]).
   - Aria, file f: slot 2f + 1 (Aria offset 0x10 + 0x47C (2f + 1)), written with Aria's own slot-save code (it goes
     through A1 into the window) and read with its slot-load code.
   - Never write anything outside your engine's rows: the firewall (Fusion) and the window (Aria) drop it, and
     `save-ownership` will fail.
3. **Exit hook (leaving through a crossing)**, before `kernel_handover`:
   `kernel_save_set_active_file(<your file index>)` if you carry the file index (D5; on a 0 result keep the current
   file); `kernel_save_clear_live(<engine>)`; write your complete live copy for `kernel_save_active_file()`;
   `kernel_save_mark_live(<engine>)`; then `kernel_handover(...)`.
4. **Entry hook (arriving)**: after `kernel_take_arrival` gave an arrival, `kernel_save_live_valid(<engine>)` says
   whether to resume from the live copy of `kernel_save_active_file()`; otherwise start the fresh new game as today.
   The hero's position always comes from the arrival record (D2).
5. **Own front end**: when a game is started or loaded from your engine's own file select, call
   `kernel_save_invalidate_file(file)` (recommended; otherwise the other engine's older live copy stays flagged).
6. **Do not** read or write the directory bytes directly, change `layout.json` "save" rows, or patch the seven
   save sites (they are taken: Fusion 0x08004C54-0x08004C5B, 0x0807FC0C-0x0807FC13, 0x0807FCEE-0x0807FCEF; Aria
   0x080D81A4-0x080D81AB, 0x080D8280-0x080D8283, 0x080D82BC-0x080D82BF, 0x08001004-0x0800100B). F4 and A5 (native-save
   commit hooks at 0x0807F3AC and 0x08013620) are free but not yours to build in stage 2-3 (D4).
7. **Checks**: build variants as before (`_common.build_variant`, save layer on by default). To trace the chip, use
   `tools/sram_trace.py` (`Tracer`, `classify`, `writers`; pass `Tracer.reads()` to `classify` so a chip load from
   ROM fails too); `save_survival.py` has reusable routes (Fusion new game
   and file load, Aria new game, statue save, file load) and `save_ownership.cross_linked` drives the linked pair.
   Keep `save-*` passing.
8. **Fusion's EWRAM mirror** (0x02038000 + chip offset) holds other owners' rows after Fusion's boot; do not take it
   for Fusion data. Fusion's most-recent-file block counter rises once per arrival (section 8).

## 13. What the files this stage may not edit should now say

(Stage-1 text. The figures are superseded by section 16.10.)

- **README.md**: saves of both games now survive crossings (save layer); progress does not cross yet; the demo
  image's save file layout is the shared one (`docs/design/m1-shared-save.md`); `make test` is about 100 s with 29
  emulator checks.
- **CLAUDE.md**: `make test` counts (80 unit tests, 29 emulator checks, about 100 s); the save layer's rule that each
  engine writes only its rows; `--no-save-layer` / `SAVE_LAYER=0` for frame-exact comparisons with vanilla; the tracer
  is `tools/sram_trace.py` and takes the emulator lock.
- **THIRD-PARTY.md**: libmgba (mGBA 0.10.5, MPL-2.0) is linked by the save-chip tracer `tools/sram_trace.c`, a test
  tool built locally against the SDK beside the configured runner; nothing of libmgba is committed.
- **architecture.md section 3.2**: the layout of findings 5.3 (Aria global data 8 bytes; F2 C at 0x6500; Fusion owns
  0x7000-0x70BF and 0x7FE0-0x7FEF) as built; the patch set is F1-F3 and A1-A4 at the library choke points (a write
  firewall for Fusion, a constant window shift for Aria with a zero view outside it) instead of per-site remaps; the
  directory format of section 3 here; Fusion's own backup generation is given up (F2); Fusion file C and Aria file 3
  are unusable; the kernel reads the chip from a stack copy of a read loop.

## 14. Reproduce

```sh
make test OUT=build/<x> TEST_OUT=build/<x>/test             # everything, about 100 s
python3 tools/test_emu.py --out build/<x>/test save-ownership save-survival save-directory save-baseline save-handover
python3 tools/savelayout.py show                             # the rows
AOF_TEST_SAVE_LAYER=0 python3 tools/test_emu.py --out build/<y>/test crossing-roundtrip-fusion   # without the layer
make combined SAVE_LAYER=0 OUT=build/<z>                     # an image without the save layer
```

## 15. Independent verification (2026-11-11, same night)

A second agent rebuilt and re-ran everything in its own folder (`build/save-layer-verify`), read the new code and
the patched image, and tried to break it. Only the emulator (mGBA 0.10.5, HLE BIOS) was used.

### 15.1 What was re-run and matched the author's report

- `make test OUT=build/save-layer-verify TEST_OUT=build/save-layer-verify/test`: 79 unit tests OK, 29/29 emulator
  checks PASS, 98 s wall (before the changes below; after them 80 unit tests, see 15.4). VERIFIED.
- Crossing black frames with the save layer: Fusion → Aria 29 on the first cycle (blank chip), 28 after; Aria → Fusion
  21 on the first Fusion start-up, 18 after; held keys (L+R, LEFT/RIGHT) 28-29 and 18. All within the 60-frame
  budget, and the round-trip checks still inspect every frame of each crossing for anything but black. VERIFIED.
- `python3 tools/savelayout.py show`: Fusion 19,024, Aria 4,616, kernel 8,088, unused 1,040 bytes. VERIFIED.

### 15.2 Code and image read

Disassembly of the built image (objdump, kernel at image 0x09000000, Aria sites at their translated addresses):
- F1 and A1 are `ldr r3, [pc]; bx r3; .word <wrapper|1>` at word-aligned function entries; `lr` is untouched, so the
  Thumb wrappers return straight to the caller with `bx`. r3 is free at both entries (three arguments). F2 is four
  `mov r8, r8` over the two `bl`s, and the following `movs r0, #1` re-sets r0, so no return value is lost. F3 is
  `cmp r5, #1`. A2 and A3 replace the literals 0x030021E1 / 0x03002141 by the Thumb addresses of `ksram_aria_read` /
  `ksram_aria_verify`; the RAM cores are still copied by SetSramFastFunc, and each RAM core sets the WAITCNT save
  field itself (cvaos `src/agb_sram.c`), so the wrappers need not. A4 enters `ksram_aria_format`, whose literal is
  the ROM word that holds the EWRAM base (value 0x02000000, as cvaos's `gEwramData` macro). All VERIFIED by reading.
- `ksave_boot` (ARM): System mode with IRQ/FIQ masked, SP = 0x03007F00, `mov lr, pc; bx r0` into Thumb C, which
  returns with `bx`. The deepest stack use of `ksave_cold_boot` is about 190 bytes (40 + `dir_get` 96 + `chip_read`
  48, plus 4 in `ksram_wait_sram`), inside the 0x03007E00-0x03007EFF area it zeroed afterwards. (Superseded: with the
  commit recovery it reached 256 bytes, and with the shared block about 380 (`sb_fresh`, seal, CRC, `chip_read`), so
  `ksave_boot` now zeroes 0x03007D00-0x03007EFF; `docs/design/m3-hero-kernel.md` section 12.) r11 (the return
  address) is callee-saved and no routine below uses it. VERIFIED by reading the disassembly.
- Every chip store loop sets WAITCNT bits 0-1 to 3 (keeping bits 2-15) and stores bytes; the read loop the kernel
  copies to the stack is 9 Thumb halfwords (array of 16). `aria_piece`, the directory compare (wrap-around sequence)
  and the write order of `dir_put` (the copy not in use first; both in order when neither is valid) match the C.
  VERIFIED by reading.
- Every save patch is guarded (seven SHA-1 guards; `patchspec` refuses a mismatch and overlaps). No ROM bytes, no
  absolute local path and no Xanthus-only label in the stage's files (grep for the Aria magic string, home paths,
  byte runs and Ghidra-style names: none). The names used (`SramWrite`, `WriteSramFast`, `SetSramFastFunc`,
  `ReadSramFast_Core`, `VerifySramFast_Core`, `SramInitialize`, `SoftResetCheck`) all exist in mf or cvaos.
- Fusion's soft reset (mf `src/softreset.c`) re-initialises in place and calls `Sram_ReadAll`; it never reaches the
  BIOS or the kernel, as section 9 says. VERIFIED by reading.

### 15.3 Gaps found and closed (changes made by the verifier)

| Gap | Change | Proof it can fail |
|---|---|---|
| The hardware rule "read the chip only from RAM" was measured once but no check asserted it: a change that read the chip from ROM would have passed every check. | `sram_trace.classify(..., reads=)` fails any chip load from a PC outside 0x02000000-0x03FFFFFF; `Tracer.reads()` returns the tracer's per-PC load profile; `save-ownership`, `save-survival` and `save-directory` pass it. Unit test `test_loads_must_run_from_ram`. | gReadSramFast pointed at Aria's ROM copy of `ReadSramFast_Core`: `save-ownership` FAIL in all four sessions (loads from image 0x088D8208) with 0 store violations, so nothing else caught it. |
| A firewall table narrower than Fusion's rows was invisible: dropping Fusion's header copies 0 and 1 (0x0000-0x00FF) passed `save-survival` and `save-ownership` (Fusion falls back to header copy 2). | `save-ownership`: at the end of each linked session (Fusion in play) every word of Fusion's rows on the chip must equal Fusion's EWRAM mirror (0x02038000 + offset), from which Fusion writes them. | That mutation: `save-ownership` FAIL (linked-00, -ff, -pattern). Unmutated: 0 differing words. |
| The directory's write order (power-cut safety) was only inferred; reversing it passed every check. | `save-directory` step 6 replays every traced store over the starting chip and fails if any directory store leaves both copies invalid. | `dir_put` changed to always write the backup copy first: `save-directory` FAIL, 20 stores leave no valid copy (step 4, where the primary is the corrupted one). |
| A tracer whose 1,000,000-event buffer overflowed dropped stores silently, so a long session could pass on a partial trace. | `trace save` now reports `dropped`; `Tracer.save_trace` raises when it is not 0. | Not provoked (sessions store about 100,000 events); the code path is two lines. |

Re-checked author mutations: F1 removed → `save-ownership` FAIL (108,032 stores from the vanilla loop); A1 removed →
`save-survival` FAIL (session B, stores from image 0x088D81C8); the second directory copy never written →
`save-directory` FAIL from step 1. Scratch harness: `build/save-layer-verify/scratch/mutate.py` (not committed).

Extra scenario run once (scratch, not a check): the plain image cold-booted with SELECT into Aria first, over a chip
of 0x00, of 0xFF and of a pattern, 940 frames: Aria formats its rows (4,638 stores), the kernel writes the directory
(64 stores), Fusion's rows unchanged, every store owned, every load from RAM, directory {seq 1, file 0, nothing live}.
VERIFIED.

### 15.4 What still stands as reported, and open points

- `make test OUT=build/save-layer-verify TEST_OUT=build/save-layer-verify/test` after the changes: 80 unit tests OK,
  29/29 emulator checks PASS, 99 s wall. Without the save layer (`AOF_TEST_SAVE_LAYER=0`) the round trips still pass
  with 35 / 25 black frames; `make combined SAVE_LAYER=0` gives a 2,680-byte kernel and 10 patches (2,760 and 17
  with the layer). VERIFIED.
- `save-handover` proves the save-layer hand-over against itself (Fusion #4 = #2, Aria #5 = #3) and records start-up
  lengths; it does not compare a save-layer arrival with vanilla. Together with `save-baseline` (cold boot against
  vanilla, differences named) and the unchanged no-save hand-over checks, that is a moved proof, not a dropped one,
  but a save-layer arrival is not itself compared with vanilla frame for frame.
- `crossing_roundtrip.py` (another track's file) tolerates 64 bytes of Fusion's mirror (0x0203F000-0x0203F03F) where
  only the first two words were measured to change; it could be narrowed to 0x0203F000-0x0203F007.
- Not exercised by any check (INFERRED only, section 9): Fusion station save, erase-all, file-select copy and erase in
  both games, Aria clear-data and partner write, deaths, Aria soft reset. An Aria window narrower than Aria's rows
  would only show in slots Aria does not write in these routes (slots 1-3); the engine tracks' checks will write
  slot 1.
- Nothing ran on hardware.

## 16. Integration: progress survives a crossing (stage 4, 2026-11-11)

The kernel save layer (this document), the Fusion live copy (`m1-fusion-track.md` section 14) and the Aria live copy
(`m1-aria-track.md` section 11) together, on the real demo image. Everything ran in mGBA 0.10.5 with its HLE BIOS (the
headless runner, or the save-chip tracer, which is the same core). **Nothing has run on hardware.**

### 16.1 Results in one page

1. **Nothing was broken between the tracks.** `make clean && make test` with every unit applied, before any change of
   this stage: 80 unit tests OK, 33/33 emulator checks PASS, 120 s. VERIFIED.
2. **Progress survives a crossing, both ways, five round trips in a row** (`crossing-progress`, session M). After
   every return, Samus's whole save-relevant state (17 RAM regions: everything Fusion's save holds, world data
   included) equals her state when she left; Soma's whole slot state (both EWRAM areas a save slot holds) equals his,
   with the play time equal to his live copy's. Both heroes' state was changed every cycle by play and by RAM pokes,
   two cycles held L+R through both crossings, and the in-game time of both engines rises from cycle to cycle.
   VERIFIED.
3. **Every crossing stays black only and within budget**: 29 black frames to the castle, 16 back, the hero
   responding 50 and 28 frames after the exit trigger, identical in all eleven crossings, with or without L+R
   (section 16.3). VERIFIED.
4. **The chip stays shared safely over the whole session**: 92,086 stores, every one from its writer's store
   instruction, a byte, in its writer's rows; the kernel rows hold exactly what the kernel wrote; no byte changed
   untraced; every chip load ran from RAM; both games' committed copies byte-identical from start to end. VERIFIED.
5. **Power-off in the middle** (session P) gives a new adventure (D3): a new-game Samus, a new-game Soma at the first
   crossing, the directory "file 0, nothing live", the live copies forgotten but not erased, and the games' own
   committed saves still load from their own file selects (sessions Q, R). VERIFIED.
6. **The games' own saves as things stand** (`crossing-native-save`): an Aria statue save after a crossing writes Aria
   file 1's committed slot, does not touch the directory or the live copy, and is reachable only from Aria's own file
   select, never from the demo. A Fusion save station could not be reached. VERIFIED (Aria); not run (Fusion).
7. **`make demo` builds exactly the image these checks test** (SHA-1 `0a3bcf9f90bbd1a6b9a4b486013200bdd582354a`,
   `cmp` with the checks' image). VERIFIED.
8. **Both new checks fail when the image or the code is wrong** (11 mutations, section 16.7). VERIFIED.
9. After this stage: `make test` = 80 unit tests and 35 emulator checks, 148 s from `make clean`. VERIFIED.

### 16.2 The checks (`tools/emu_checks/crossing_progress.py`)

Both run in the save-chip tracer with the chip carried from session to session. The crossings are driven by the
round-trip check's own `cross()` (`crossing_roundtrip.py`) through a small adapter (`TRig`), so the per-crossing rules
are exactly those of `crossing-roundtrip-*`: every frame from the exit trigger to the arrival's first lit frame is
screenshotted (tracer BMPs, "black" when all 38,400 pixels are #000000); after the screen first goes black the next
lit frame must come after the hand-over and must already be the arrival room in game; the target engine's game mode
is sampled every frame (Fusion only mode 1; Aria only 4/0 and 4/1); the black lasts at most `BLACK_BUDGET` = 60
frames; the hero must move the right way under the held direction; a Fusion arrival must start music. The first lit,
last lit, first black and hand-over frames of every crossing are kept as PNG beside the summary.

**`crossing-progress`** (about 25 s, six sessions):

| Session | Image | What it does |
|---|---|---|
| S0 | plain (`--units all`, no built-in arrival), blank chip | Fusion's own new game on file A until Samus is in play: a committed Fusion save (16,964 frames) |
| S1 | plain, SELECT | Aria's new game and a statue save on file 1 (save room 0:14): a committed Aria save |
| M | demo | the five cycles (below), 3,849 frames |
| P | demo | power cycle on M's chip, then one crossing into the castle |
| Q | plain | Fusion's own title and file select load file A |
| R | plain, SELECT | Aria's own title and file select load file 1 |

Session M, from a power-on into the tube room (Samus fresh, directory "file 0, nothing live"):
- each cycle c = 1..5: cycle 1 only, real play in Fusion (shoot the hatch, walk into room 20 and back to room 49);
  Samus's state poked with values new each cycle (energy and tanks, missiles, power bombs, beams, a minimap word); LEFT
  into the tube (LEFT+L+R in cycles 2 and 4) → crossing → Soma (fresh in cycle 1, resumed after) → real play in the
  castle (LEFT through the ordinary door into `03-13`, RIGHT back, the red soul thrown: 12 MP spent each cycle) →
  Soma's state poked with values new each cycle (HP, experience, gold, a soul count, an item count, two map bits, an
  event flag) → RIGHT through `03-23` door 1 (RIGHT+L+R in cycles 2 and 4) → crossing → Samus;
- then a sixth crossing into the castle, so Soma's state of cycle 5 is compared too.

The comparisons, at every return:
- **Samus**: `fusion_save.snapshot` (SAVE_STATE plus the never-reform blocks and collected tanks the counts name) one
  frame after the exit trigger, against the same at the return's fade-in (the first frame in the tube room, in game,
  door transition, the unit's flag clear): no region may differ. She must stand at the arrival door, standing,
  facing right, and the poked energy must be there. Compared regions: 17 per cycle. 0 differences in all 5 cycles.
- **Soma**: `aria_save.save_state` (player block 0x0201325C-0x020133EB and 0x02000094-0x0200037F) at the first frame of
  the exit's door state, against the same at the arrival's first main-loop pass, outside the position fields the
  arrival sets and the play time; the live copy on the chip must equal the exit state the same way; the resumed play
  time must equal the live copy's, which may be at most 3 frames past the exit state's (measured 0); Aria's file
  flags must say "resumed" (0x10) and the poked gold must be there. 0 differences in all 5 resumes.
- **The first castle arrival** is a fresh Soma (level 1, full HP and MP, no gold, the red soul, flags 0x08).
- **The directory** after every crossing: file 0 active; in the castle after cycle 1 Fusion's flag only (1), from then
  on both (3).
- **Time** carries over and rises: Fusion's `gInGameTimer` at each exit (hours, minutes, seconds, ticks; Fusion counts
  64 ticks per second, mf `SIMULATED_FPS`) 0:00:02.54, 0:00:03.08, 3.26, 3.44, 3.62, 4.16 (Samus spends only about
  18 ticks per cycle in the station after cycle 1); Aria's play time at each exit 711, 1230, 1749, 2268, 2787 frames.

What changed on Soma across the cycles, as read at each resumed arrival (VERIFIED, summary): HP 307 → 294 → 281 →
268 → 255 (of 320), MP 71 → 68 → 65 → 62 → 59, experience 107 → 507, gold 1,023 → 5,023, soul 3 count 1 → 5, item
0 count 1 → 5. Samus at each return: energy 188/199, 277/299, 366/399, 455/499, 544/599, missiles 13/20 ... 53/60,
beams 0x01 ... 0x1F.

**`crossing-native-save`** (about 4 s, three sessions over a blank chip): section 16.6.

### 16.3 Crossing times (frames at 59.73 fps)

| Frames | stage 3 (no save) | save layer only (section 7.1) | **now**: `crossing-progress`, all crossings | `crossing-roundtrip-*` now |
|---|---|---|---|---|
| Fusion → Aria black | 35 | 28 (29 first, blank chip) | **29** (6 of 6) | 29-30 |
| Fusion → Aria trigger to hand-over | 13 | 13 | 14 | 14 |
| Fusion → Aria hand-over to entry hook | 13 | 6 | 6 | 6 |
| Fusion → Aria trigger to hero responding | 56 | 49 | **50** | 50-51 |
| Aria → Fusion black | 25 | 18 (21 first) | **16** (5 of 5) | 16 (21 on the first Fusion start-up after an Aria power-on) |
| Aria → Fusion hand-over to entry hook | 17 | 10 | 8 | 8 (13 first) |
| Aria → Fusion trigger to hero responding | 37 | 30 | **28** | 28 (33 first) |

With L+R held (cycles 2 and 4, and `crossing-held-keys`): the same counts (held-keys: 30/51 and 29/48 to the castle,
16/28 and 16/25 back). VERIFIED.

Where the frames went (INFERRED from the per-phase counts): to the castle, one frame more between the trigger and the
hand-over: Fusion's exit now builds and writes its 4,608-byte live copy and verifies it before handing over. Back to
the station, two frames fewer from the hand-over to Fusion's entry hook than with the save layer alone; the cause was
not investigated (Fusion's start-up now finds valid files on the chip; the comparison in section 7.1 was measured on a
chip without them).

### 16.4 Ownership over the whole session (session M, VERIFIED)

| | Stores | Bytes changed between start and end |
|---|---|---|
| Fusion (firewall) | 85,056 | 1,709 (the live copy of file A, the header copies, the most-recent-file block) |
| Aria | 5,750 (5 exits) | 65 (slot 1, the live copy) |
| Kernel | 1,280 (20 directory writes) | 6 (sequence number, live flags, checksum, in both copies) |

0 violations; the kernel rows equal a replay of the kernel's own stores over the starting chip; 0 bytes changed
without a traced store; 21 load instructions read the chip, all in EWRAM/IWRAM. The committed copies (Fusion file A
and B main slots; Aria magic, slot 0 with its lock byte, slot 2, global word and language) are byte-identical between
the start of M (the end of S1) and the end of M, and still at the end of P. Every other session of both checks also
passed `classify` (stores by writer in the check summaries).

### 16.5 Power-off in the middle (decision D3; sessions P, Q, R)

The emulator is stopped after M's last crossing (Soma in the castle, both live copies flagged), and started again on
the same chip contents with the demo image:
- **Samus is a new game**: energy 99/99, 10 missiles, event 0, in-game time 0, in the tube room. The directory says
  file 0 with nothing live (sequence 22).
- **The cold boot changed no row of either game** before the first crossing: Fusion's file rows and Aria's rows are
  as M left them (the live copies are forgotten, not erased). Fusion's boot rows (header copies, most-recent-file
  block) change as on every Fusion start-up.
- **The first crossing gives a new-game Soma** (level 1, 320/320 HP, no gold), although slot 1 still holds M's copy
  (only Soma's next exit rewrites it). Directory in the castle: file 0, Fusion's flag only.
- **The games' own saves are intact**: Fusion's own file select (plain image) shows file A valid and loads it where
  S0 left it (area 0 room 0, energy 99); Aria's own file select (plain image, SELECT) loads file 1 in S1's save room.
  On the plain image Aria's normal boot first clears the unflagged live copy in slot 1 (the Aria track's boot rule;
  INFERRED from the 1,150 Aria stores at frame 6 of session R), so its file select cannot offer it.

What a player would find surprising:
1. **Everything since power-on is gone, silently.** Switching off in the castle with a levelled-up Soma and a
   well-equipped Samus, then switching on, gives a new-game Samus in the tube room and a new-game Soma at the first
   crossing. Nothing says "new adventure" or offers to continue, although the data is still on the chip.
2. **The demo has no way to its saved games.** Power-on always starts the adventure in the tube room; the games'
   committed saves (including any statue save made in the demo) load only from their own file selects, which the
   demo image never shows (the exception is Fusion's soft reset, which shows Fusion's file select; 16.6).
3. **An Aria soft reset is a power-off** (it goes through the BIOS into the kernel; INFERRED, not run), while a Fusion
   soft reset is not (it stays in Fusion and goes to Fusion's file select).

### 16.6 The games' own saves as things stand (no commit hooks, D4)

(Superseded on 2026-11-11: section 19. `crossing-native-save` was changed by the Aria track to pin the statue save as
a checkpoint.)

**Aria statue save after an arrival** (`crossing-native-save`, demo image, blank chip; VERIFIED):
1. Power-on, LEFT into the tube: a fresh Soma in `03-23`. His gold is poked to 31,337 as a marker.
2. Aria's room-change request takes him to the save room 0:14 (the save-survival route); he saves at the statue.
   The save writes **slot 0 only** (Aria file 1's committed save; the file of a power-on adventure, D5) with gold
   31,337; the lock byte ends at 0x00; the 8-byte partner write into slot 1 did not happen (slot 1 was empty); the
   directory is unchanged (file 0, Fusion's flag only: nothing tells the kernel a save was made).
3. The room-change request takes him back to `03-23`; gold is poked to 4,242; RIGHT through door 1. The crossing
   writes **slot 1** (the live copy, gold 4,242) and leaves slot 0 unchanged. Directory: file 0, both flags.
4. LEFT into the tube again: **Soma resumes from the live copy** (gold 4,242, HP and MP full as the statue left
   them, play time carried), not from the statue save.
5. Power cycle: Samus and Soma are new games (D3).
6. Aria's own file select (plain image, SELECT): its boot clears the unflagged live copy, then file 1 **loads the
   statue save in the save room with gold 31,337**: the castle state of the moment of saving, without anything after.

So, said plainly: a statue save in the demo overwrites whatever Aria game was in file 1 and is then out of reach of
the demo. It does not hurt the adventure in progress (the crossing carries the newer live copy). Not run: a statue
save on a chip whose slot 1 is in use (the partner write then goes into the live copy, section 9; harmless while the
next exit rewrites the whole slot, INFERRED), Aria's clear-data save.

**Fusion save station: not reachable, not run.** From the tube room only rooms 49 and 20 are reachable on foot (room
20's way on is a ledge that walking and jumping did not clear, A.8.2 of `m1-crossing-prototype.md`), and Fusion has no
room-change request like Aria's: a teleport would have to fake Fusion's door-transition state (`gLastDoorUsed`, the
sub-mode and the colour fade, mf `src/connection.c`), which was not attempted tonight. As things stand, INFERRED from
the code (`m1-fusion-track.md` 14.5): a station save writes Fusion file A's main slot (the file in use after a
power-on adventure), overwriting any Fusion game saved there; stage 0 of the save rewrites the live copy's row with
the bytes it already holds; the directory is not touched; the next crossing out writes a newer live copy.

**Death, game over, soft reset, as things stand** (from the engine tracks; this stage ran none of them):
- Samus dies after a resumed arrival and no station save: she continues in play from the live copy's state (VERIFIED
  once by the Fusion track, poked RAM). After a fresh arrival with no committed save: Fusion's new game.
- Soma's game over ends in Aria's own title and file select (INFERRED; not run). There, a stale live copy in slot 1
  could be offered, because the demo never runs Aria's boot-time clear (Aria track, INFERRED).
- Fusion soft reset before any station save: Fusion's file select reports file A corrupt, copies the live copy over
  file A's main slot, shows the file empty and starts a new game (VERIFIED by the Fusion track; cause of the empty
  display unknown). Loading a file from Fusion's file select clears both live flags of that file (VERIFIED,
  `fusion-save-resume` g).
- Aria soft reset: through the BIOS into the kernel, so D3: a new adventure (INFERRED; the runner stops at the BIOS
  call).

### 16.7 Mutations (each check must be able to fail; VERIFIED)

Scratch harness `build/integration/scratch/mutate.py` (not committed): every save-layer image a check builds is
broken in one way, under `build/integration/mut/<mutation>/`, and the check is run.

| Mutation | Check | Result |
|---|---|---|
| `kernel_save_live_valid` returns 0 | crossing-progress | FAIL: cycle 1, Samus's equipment, timer and map not carried (a fresh game) |
| the Fusion unit's literal for `kernel_save_live_valid` points at a routine returning 0 (Fusion never resumes) | crossing-progress | FAIL: cycle 1, Samus not carried |
| the same for the Aria unit (Aria never resumes) | crossing-progress | FAIL: cycle 2, 11 runs of Soma's state differ, play time not carried |
| the same for the Aria unit | crossing-native-save | FAIL: the return did not resume from the live copy |
| `kernel_save_mark_live` does nothing | crossing-progress | FAIL: the directory flags nothing after the first exit |
| `kernel_save_active_file` returns 1 | crossing-progress | FAIL: directory on file 1; Fusion's file select then does not load file A (Q) |
| the cold-boot rule removed (`bl ksave_boot` → no-op) | crossing-progress | FAIL: P, Samus resumes at power-on (544/599), directory not reset, Soma not new |
| the cold-boot rule removed | crossing-native-save | FAIL: not fresh after the power cycle; the statue save not loaded |
| F2 removed (Fusion's boot rewrites the backup slot) | crossing-progress | FAIL: cycle 1, Samus resumes into the committed copy's state and the crossing never completes |
| A1 removed (Aria's vanilla store loop) | crossing-progress | FAIL: ownership, stores from the vanilla loop (session S1) |
| `BLACK_BUDGET` lowered to 20 | crossing-progress | FAIL: 29 black frames, over the budget |

### 16.8 Changes made in this stage

- **New:** `tools/emu_checks/crossing_progress.py` (`crossing-progress`, `crossing-native-save`), this section.
- `tools/emu_checks/crossing_roundtrip.py`: the tolerated part of Fusion's mirror of its most-recent-file block is
  narrowed from 0x0203F000-0x0203F03F to 0x0203F000-0x0203F007, the two words measured to change (the save-layer
  verifier's point, section 15.4). Both round trips still pass.
- `Makefile`: `make demo` prints the image's SHA-1 and names every check that tests the image; the `make test`
  comment gives the new duration.
- `docs/design/m1-crossing-prototype.md`: A.1 and A.2 rewritten (how to play, what is kept, the new-adventure warning),
  A.3 updated, A.4.0 added (current figures), A.6 item 1.
- `tools/README.md`, `crossings/README.md`: current checks, counts and status.
- No change in `src/`, `layout.json` or `crossings/*.json` was needed: integration found nothing the tracks broke in
  each other.

### 16.9 Decisions D1-D5 after integration, and what argues against them

- **D1 (layout)**: works as built; nothing argued against it tonight.
- **D2 (live copies)**: works; the comparisons in 16.2 hold exactly. Note for the lead: "as he left" includes the
  momentary values a save holds (Soma's current HP and MP), so crossing is not a heal; MP regenerates by up to 2
  during the arrival's fade-in (as on any room entry, `aria-save-resume`).
- **D3 (cold boot = new adventure)**: works, and it is the most surprising behaviour for a player (16.5). Because the
  live copies stay on the chip, a front end can offer "continue" without any change to the layout: the directory
  would only need to survive the cold boot. Recommendation: make the front end the next save step, or, until one
  exists, consider keeping the flags at power-on for the demo (a one-line change in `ksave_cold_boot`); the lead
  decides.
- **D4 (no commit hooks)**: as documented in 16.6, a statue or station save in the adventure overwrites the
  committed save of file 1 (A) of that game and is unreachable from the demo. Until F4/A5 and a front end exist, the
  demo's documentation warns the player (A.2).
- **D5 (file index)**: the tracks carry the engine's own file index (VERIFIED by the tracks with a poked index; in
  the demo a game always starts on file 0, because the demo never shows a file select). Fusion file C and Aria file 3
  continue on the active file.

### 16.10 What README.md and CLAUDE.md should now say (not this stage's files)

- **README.md**: progress survives a crossing in the demo: Samus and Soma each resume from a live copy their engine
  writes when the hero leaves; every power-on starts a new adventure (D3); both games' own saves share the chip
  safely; the games' own saves do not join the adventure yet (D4). `make test`: 80 unit tests and 35 emulator checks,
  about 150 s. The demo: `make demo`, how to play in `docs/design/m1-crossing-prototype.md` A.1-A.2. Crossing times:
  29 black frames to the castle (0.49 s), 16 back (0.27 s); 50 and 28 frames from the exit to a responding hero.
- **CLAUDE.md** ("Build and test"): `make test` runs 80 unit tests, rebuilds, then 35 emulator checks (about 150 s);
  `crossing-progress` is the end-to-end check of the lead's example with progress; checks that trace the save chip use
  `tools/sram_trace.py` (it takes the emulator lock); `SAVE_LAYER=0` / `--no-save-layer` for frame-exact comparisons
  with vanilla.
- **THIRD-PARTY.md**: as section 13 (libmgba, linked by the tracer).

### 16.11 Open problems and not done

- Nothing ran on hardware (section 10's assumptions stand).
- No Fusion save station was reached; no death, game over, continue, ending, Fusion erase-all or file-select copy and
  erase was run in this stage.
- The only crossing exercised is the lead's pair (tube room 49 and `03-23`); arrivals and exits elsewhere are untested.
- The demo starts a new adventure at every power-on and cannot reach the games' own saves (16.5); a front end is
  needed before players keep anything between sessions.
- `crossing-native-save` pins today's behaviour of a statue save. When A5 (and a front end) is built, its pinned facts
  must change on purpose; the check will fail until then, which is intended.
- The cause of the two-frame-shorter Fusion start-up (16.3) and of Fusion's "file shows empty" after a soft reset
  (Fusion track) are not known.

## 17. Independent verification of the integration (2026-11-11, same night)

The last check before the lead plays the demo. Everything below ran in mGBA 0.10.5 with its HLE BIOS (the runner or
the save-chip tracer); **nothing ran on hardware**. Scratch scripts and outputs are under `build/verify-integ/`
(git-ignored; not committed): the scenario drivers judge black frames with their own BMP reader (count of pixels that
are not #000000), not with the checks' helpers.

### 17.1 Re-run and matched (VERIFIED)

- `make clean && make test`: 80 unit tests OK, 35/35 emulator checks PASS, 2 min 27 s wall.
- `make demo`: SHA-1 `0a3bcf9f90bbd1a6b9a4b486013200bdd582354a`, equal to `image_sha1` in
  `build/test/crossing-progress/summary.json`. `make guards`: all ok.
- The `crossing-progress` summary holds every figure section 16 quotes (92,086 stores, 0 violations, 21 load PCs, none
  from ROM; black 29 x 6 and 16 x 5; trigger to response 50 and 28; P: Samus 99/99 and 10 missiles, directory seq 22
  "file 0, nothing live"; committed rows unchanged).
- Read in the built image: the kernel save routines (`ksave_boot`, `ksave_cold_boot`, `dir_get`, `dir_put`,
  `chip_read`, the four store loops and `ksram_wait_sram`), the eight Fusion patch sites and the seven save-layer
  sites. Long jumps load an aligned literal holding a Thumb address; the F2 NOPs and F3 `cmp r5, #1` are as specified;
  `0x0800DD4C` holds the even address `mov pc, r0` needs. Stack: `ksave_cold_boot` -> `dir_get` -> `chip_read` ->
  `ksram_wait_sram` uses 188 bytes, inside the 256 bytes `ksave_boot` zeroes again. Chip reads run from the stack copy;
  every write loop sets WAITCNT bits 0-1 first; byte accesses only.

### 17.2 Measured independently: black time of a crossing

Own BMP judge, every frame screenshotted from pressing towards the exit to three lit frames after the black:

| Run | Fusion -> Aria black | Aria -> Fusion black |
|---|---|---|
| Played like a person (17.3), blank chip | 30 (first crossing), 29 | 16 |
| Ten back-to-back crossings from power-on, keys held (below), blank chip | 30, then 29 x 4 | 16 x 5 |
| The same, chip of all 0xFF | 30, then 29 x 4 | 16 x 5 |
| The same, chip saved by the original Fusion / original Aria | 30, then 29 x 4 / the same | 16 x 5 / the same |

Every crossing was one unbroken black run (one run per crossing; no frame between the leaving room's fade and the
arrival flashed lit), and right after it the arriving engine was in game (Fusion mode 1, Aria mode 4); that no lit
frame shows a title, logo, prompt or menu is what the checks' per-frame game-mode test proves, and the screenshots
looked at here agree. All within the 60-frame budget. Back to back: LEFT
held from power-on (with START), so Samus enters the tube on her first frames of play, then RIGHT and LEFT alternately
as soon as each hero responds, holding START, SELECT, L+R, A+B and nothing in turn; both heroes' in-game times kept
rising across all ten crossings (Samus 12 ticks per cycle, Soma 5 frames).

### 17.3 Played like a person (demo image, tracer, screenshots looked at)

- Power-on: Samus in play at frame 29. Pause (START) shows Fusion's Sector 1 map; unpause; shoot the hatch, walk
  right into room 20 (an ordinary door), pause there, walk back to room 49, LEFT into the tube.
- Castle: Soma controllable 10 frames after the black ended; Aria's menu (START, the status page) and map
  (SELECT); walk LEFT through the ordinary door into `03-13` and back; RIGHT out through `03-23`.
- Samus came back with energy, missiles, event and position at the arrival door as expected, her in-game time
  carried; Soma came back on the next crossing with his play time carried. No damage was taken (no enemy reached
  either hero on these routes), so damage was not tested by play; `crossing-progress` covers HP, MP and energy by
  pokes and by a spent red soul.
- **Aria's "SLEEP"** (menu, "Pause the game?" Yes; offered only after a statue save): writes Aria's odd slot 1 (chip
  0x4E99-0x52C8 changed), which is file 1's live copy, does not touch the directory, and goes to Aria's title screen
  without a reboot. Loading file 1 there resumed the suspended Soma (gold poked after the statue save came back);
  crossing to Fusion resumed Samus from her live copy (directory "file 0, both flags" afterwards) and the next castle
  arrival resumed the suspended state. No data lost; but the demo shows Aria's title (player's own action, not a
  crossing). VERIFIED.
- **Aria soft reset** (A+B+SELECT, then START) in the castle after two round trips: the tracer's HLE BIOS follows
  the SoftReset into `kernel_boot`; the directory goes to "file 0, nothing live" (D3, VERIFIED here for the first time;
  section 9 and 16.6 said INFERRED). With START released after 1, 3 or 8 frames: a new-game Samus in the tube room.
  **With START held 12 or 20 frames, Fusion's own `SoftresetCheck` (mf `src/softreset.c`; it tests the held keys,
  not new presses) sees A+B+START+SELECT in Fusion's first frames of play and soft-resets Fusion: the player lands on
  Fusion's title screen**, outside the demo's adventure, until a power cycle. Nothing is lost that D3 had not already
  dropped, but from that title Fusion's file select shows file A as the Fusion track describes (live copy reported
  as corrupt main data). Not repaired: a fix needs a new patch site (for example, ignore the soft-reset keys while
  they have been held since an arrival) or a front end that owns the soft reset; the lead decides. Recorded in
  `m1-crossing-prototype.md` A.2.
- Fusion soft reset after a round trip: Fusion's title; the directory keeps both flags (as documented).

### 17.4 Hunting for data loss

- **Blank chip, all 0xFF**: ten crossings each, as in 17.2; both heroes carried; nothing lost.
- **A chip saved by the original Fusion** (new game until in play, file A, made by the unpatched ROM): ten crossings
  in the demo. File A's main slot (chip 0x0200-0x13FF) unchanged; file A's backup slot now holds the live copy;
  Fusion's header copies and most-recent-file block rewritten as on every start-up; the directory written at 0x0100
  and 0x6D00; file C (0x4A00-0x5BFF) and 0x64F8-0x64FF taken by Aria's format. **The original Fusion then loads file
  A where it was saved.** VERIFIED.
- **A chip saved by the original Aria of Sorrow** (new game and a statue save in room 0:14, unpatched ROM): ten
  crossings in the demo. Fusion's start-up treats the original Aria's rows 0x0000-0x1418 as damaged Fusion data and
  rewrites them (Aria's magic gone, 903 of slot 0's bytes changed). **The original Aria's save is destroyed**: the
  unpatched ROM no longer finds it. This is the layout of D1 (Aria's original offsets fall in Fusion's rows), not a
  bug of the code; nothing here can keep it without a migration step. The play guide (A.2) now says so with the
  measurement. VERIFIED.
- **First thing after power-on, back to back, keys held**: 17.2. Nothing lost.
- No state was found in which a crossing loses or corrupts progress, or damages a committed save of either game
  made by the combined image.

### 17.5 Do the checks fail? (own mutations, `build/verify-integ/scratch/mut2.py`, not committed)

| Mutation (built image) | Check | Result |
|---|---|---|
| `kernel_save_clear_live` does nothing | `aria-save-resume` | FAIL (session F: the torn-copy replay) |
| `kernel_save_clear_live` does nothing | `fusion-save-resume` | **PASS**: no Fusion check proves the clear-before-write order |
| Fusion's start-up DISPCNT hook always writes forced blank (white) | `crossing-progress` | FAIL (the first lit frame after the black is not the arrival room) |

The Fusion gap is harmless today (INFERRED): a torn Fusion exit write needs a power cut, after which the cold boot
clears every flag (D3), and Fusion's resume also re-checks the copy's checksum and magic before loading it. It
matters once a front end keeps the flags across power-on: then a Fusion check should replay a torn exit write as
`aria-save-resume` F does. Not added tonight.

### 17.6 Repair made

- `tools/build_combined.py`: the `limitations` text written into every image's `combined.json` still said that no
  engine writes or resumes a live copy; it now states the integrated behaviour. The image bytes do not change (the
  demo SHA-1 is the same).

### 17.7 Still open, for the lead

- D3: every power-on (and an Aria soft reset) silently starts a new adventure; options in 16.9.
- D4: a statue or station save overwrites that game's file 1 (A) committed save and is out of reach of the demo.
- An Aria soft reset with the chord held about 10 frames or more ends on Fusion's title (17.3).
- A save file of the original Aria of Sorrow is destroyed by the combined image; the original Fusion's survives
  except file C and file A's backup copy (17.4).
- Fusion save station, death, game over, continue, ending, erase-all, file-select copy and erase: not run in this
  stage. Taking damage by play: not reached on the tested routes.
- Emulator only: the HLE BIOS (its SoftReset, its power-on state), mGBA's SRAM timing and byte behaviour, the white
  rows at power-on. Nothing ran on hardware or a flashcart.

## 18. The front end (2026-11-11): what changed in this layer

Built in `m1-front-end.md` (stage 1 of the front end). In this document's terms:
- **Layout**: rows unchanged; `layout.json` "save.slots" names each game's committed and live slots (they are the
  rows of section 1); layout version 2 for the record format.
- **Record**: format 2 (section 3 note). Old records read as two empty files.
- **A new writer**, "kernel-copy" (`ksram_store_copy` in `save_core.s`): the kernel's copies between a game's
  committed and live slots (commit, restore, recovery). `sram_trace.classify` allows it only into the games' slots;
  `save-checkpoint` checks that each step's copies land exactly in the slot it copies into.
- **D3** (section 5 note) and the **API** (section 4 note).
- **Proofs kept**: `save-ownership`, `save-survival`, `save-baseline`, `save-handover` unchanged and passing;
  `save-directory` compares the extended record (file 0 "adventure" after a test image's cold boot).
- **Section 9's open items** (native saves, deaths, resets) are now the engine stages' work against the contract in
  `m1-front-end.md` section 13.

## 19. Save points joined to the adventure (front end integration, 2026-11-11)

Integration of the kernel's checkpoints with both engines' save points, deaths and soft resets; full record in
`m1-front-end.md` section 17. In this document's terms:
- **D4 is replaced.** The games' own saves are commit points: Fusion's `Sram_QuickSave` (F4, Fusion track) and Aria's
  `SaveData_SaveSlotToSram` (A5, Aria track) write their committed copy between `kernel_save_commit_begin` and
  `kernel_save_commit`, and the kernel rolls the other game's live copy into its committed copy. Neither game's save
  writes its live copy any more (Fusion's stage 0 backup write was dropped; Aria refuses a native write of an odd slot).
- **D3** now holds only for test images (a cold-boot arrival or the selector). A front-end image (the default and the
  demos) forgets nothing at power-on; Continue restores the checkpoint.
- **Ownership** held over every session of the integration checks (`adventure`, `adventure-mars`,
  `adventure-station`): every store from a save-layer store instruction, a byte, in its writer's rows; the
  kernel-copy writer only in the slots each window copies into (exactly: none at New, a crossing, a soft reset or a
  power-on; Fusion's committed slot at a statue save with Samus rolled forward; additionally Aria's live slot and the
  lock byte when a second statue save backs up the first; both live slots and the lock byte at a death or Continue).
  VERIFIED.
- **Rows** unchanged. Fusion's file C and Aria's file 3 still cannot be saved; the screen offers FILE 1 and FILE 2.
- **Section 10** (hardware) unchanged: the model still assumes a cut loses at most the byte being written.

