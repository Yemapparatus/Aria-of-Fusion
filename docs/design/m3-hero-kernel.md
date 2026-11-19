# M3 hero kernel: who the hero is, kept by the kernel (stage 1 of "either hero in either world")

The kernel's side of the build where New asks which hero and that hero then plays both worlds. This stage makes the
kernel hold the truth about each hero (decision H1 of the build plan): an active-hero byte and one record per hero, on
the save chip per adventure file, in a live and a committed copy that join the checkpoint beside the two engines. It
adds the API the engine units call, the hero question on the screen, the build options, and two empty shipping units
(src/samus, src/soma) for the engine agents to fill. The engines do not call the API yet: in today's images the hero
is still bound to the world (castle Soma, station Samus), and the block only records who was chosen.

Everything here ran in mGBA 0.10.5 with its HLE BIOS (through `tools/sram_trace.py`); nothing ran on hardware.

Read with: `port-hero-state.md` (the design this builds; its sections 3-8), `port-hero-records.md` (the record
format), `m1-front-end.md` (directory, commit, restore, the screen), `m1-shared-save.md` (the chip's rows).

## 1. Results in one page

- The shared block exists on the chip in the four rows that were reserved for it (file 1 committed 0x5C00, live
  0x6000; file 2 committed 0x6500, live 0x6900), as the layout in section 2. VERIFIED (`hero-kernel` reads every copy
  back through the Python model in `tools/savelayout.py`; `make test-unit` checks the model).
- It joins the checkpoint exactly as an engine does: a station save copies its live copy to the committed one under
  the existing journal; a death and Continue copy it back; New writes a fresh one with the chosen hero; Erase
  invalidates both copies; power-on recovery finishes a commit that a power cut interrupted. VERIFIED (`hero-kernel`
  steps D, F, H, I, J).
- A power cut at any of the 90,846 chip stores of the `hero-kernel` session leaves every file's checkpoint as one the
  session had at a step boundary, and the hero calls read either a step state or the checkpoint. VERIFIED (step L,
  replaying the trace store by store through the model).
- The API (`kernel_hero_active`, `_read`, `_write`, `_set_active`, `_state`) works from inside both engines: a record
  written in Aria and carried through an exit reads back identical in Fusion. VERIFIED (steps B, C).
- The screen asks WHICH HERO? after New (cursor on SAMUS by default), names each file's hero, and New with SOMA enters
  Soma's start arrival `aria:dance-hall-03-20` (0x8003), New with SAMUS `fusion:s1-west-tube` (0x0001). VERIFIED
  (step A, G, H, I; screenshots `build/hero-kernel/test/hero-kernel/question.png` and `files.png`, looked at).
- The two hero units build and link against both games and the kernel on all three Fusion bases (vanilla, mars,
  mars-demo). VERIFIED (three builds with `--hero-units`, section 6).
- All 63 earlier emulator checks pass with the block in place, and so do the two new ones (`hero-kernel`,
  `hero-kernel-mars`; step M added by the verifier, section 12); 164 unit tests pass (160 earlier, one of them corrected, and 4 new). VERIFIED (section 8.4).
- Costs: the cold boot of a test image now ends in its second frame instead of its first (it writes and seals file
  1's fresh block). VERIFIED (save-directory, frame by frame). The time of one `kernel_hero_write` was not measured;
  INFERRED well under a frame (about 0x260 chip stores, two directory writes and one CRC over 0x21C bytes, table
  driven).

## 2. The shared block as built

`layout.json` "save" → "shared_block" is the single source; the build generates `AOF_SAVE_SHARED_*` into
`aof_save_layout.h` from it (`tools/savelayout.py header()`).

Per file a committed and a live row of 0x400 bytes; only the first 0x220 ("used") are written. The rest of each row is
spare for the CGI (architecture 3.2). Little-endian.

| Offset | Size | Field |
|---|---|---|
| 0x000 | 4 | CRC-32 (zlib's: reflected polynomial 0xEDB88320) of bytes 0x004..0x21F; written last |
| 0x004 | 4 | magic 0x53466F41 ("AoFS") |
| 0x008 | 2 | version 1 |
| 0x00A | 2 | used size 0x220 |
| 0x00C | 4 | sequence: 0 for a fresh block, +1 on every write of that copy (diagnostic) |
| 0x010 | 0x10 | reserved, 0 (seed hash later) |
| 0x020 | 1 | active hero: 0 Samus, 1 Soma |
| 0x021 | 1 | engine that last wrote the block: 0 Fusion, 1 Aria, 0xFF the kernel |
| 0x022 | 1 | flags: bit 0 Samus's record valid, bit 1 Soma's record valid |
| 0x023 | 0x1D | reserved, 0 (swap state, stage capabilities later: `port-hero-state.md` 5) |
| 0x040 | 0x30 | Samus's record (`port-hero-records.md`: 0x10-byte header with its CRC-16, 0x20 payload) |
| 0x070 | 0x1B0 | Soma's record (same header, 0x1A0 payload) |

Where the two documents disagreed, and what I chose:

- `port-hero-state.md` 3.1 puts a 0x20-byte header with "magic, version, size, sequence, CRC-32 over 0x020-0x3FF,
  seed hash". Built: the CRC covers 0x004..0x21F (the header too, except the CRC itself, and only the used part).
  Why: the test of `tools/tests/test_save.py` showed that a CRC over 0x20.. leaves the sequence number unprotected (a
  flipped sequence byte still checked); covering only the used part keeps every write short.
- The hero-state row is that document's section 5, trimmed to what is used now (active hero, writer, valid flags);
  bit 2 "hand over to the other hero" is not built (the staging rule is the engines' business and is not data yet).
- The records are those of `port-hero-records.md` (the measured format, with its corrections: `weaponHighlighted`
  dropped from Samus's record is the serializer's matter; the kernel treats both records as opaque bytes).

**Which copy is read.** Directory bit 2 (0x04) of a file's live and committed bytes says that copy of the block is
valid (the engines keep bits 0 and 1). The hero calls read the live copy if its bit is set and it checks (magic,
version, size, CRC, active hero 0 or 1); else the committed copy the same way; else there is no block, and the hero is
the one recorded at New in the directory (below), else the image's default hero.

**The directory.** Record format 2 is unchanged except its byte 0x0F, which was reserved and 0: it now holds, per file
f, the hero chosen at New in bits 4f..4f+3, as hero + 1 (0 = not recorded). The layout version stays 2, so a chip
from an earlier image still reads (its files show no hero; Continue of a checkpoint made before the shared block
writes a fresh block with the default hero). The kernel no longer zeroes that byte on every write.

## 3. How the block joins the checkpoint (src/kernel/save.c)

| Moment | What the kernel does with the block |
|---|---|
| `kernel_hero_write` / `_set_active` (engine, any time) | settle a pending roll-forward if one is left (never in practice); clear live bit 2 if set; make the live row whole (copy the committed row if that was the one read, or write a fresh block if there was none); store the record and/or the hero-state row; seal (header, then CRC last); set live bit 2 |
| `kernel_save_commit` | the committed bits get bit 2 if the live block is valid (else the old committed block stays named); the roll-forward phase now covers the block too: live row copied to the committed row before the pending mark is cleared |
| power-on recovery (`ksave_recover`) | a pending roll-forward copies the block live → committed when both bits are set, as it does the other engine's slot |
| restore (`ksave_continue`: death, Continue) | live bits cleared first; the committed block copied to the live row (or, for a checkpoint without one, a fresh block with the file's hero); live bits = committed bits + bit 2 |
| New (`ksave_new(file, hero)`) | a fresh block for that hero in the live row, then the directory once: an adventure, nothing committed, live = bit 2 only, hero nibble set |
| Erase (`ksave_erase`) | the directory first (bits and nibble cleared), then the first 16 bytes of both rows zeroed (neither copy checks) |
| cold boot of a test image (`ksave_cold_boot`, rule D3) | as New on file 1 with `AOF_COLD_BOOT_HERO`; writes nothing when the chip already says exactly that |
| `kernel_save_invalidate_file` | clears the engines' live bits only; bit 2 stays |

All block stores are the writer "kernel" (`ksram_kernel_copy`, from ROM, bytes, WAITCNT set first); reads run from
the stack loop. The ownership rules needed no change: the rows are kernel rows. VERIFIED (`hero-kernel` K: 0
violations; `save-ownership`, `mars-ownership` pass).

**Power cuts.** A torn block write leaves its live bit clear or its CRC wrong, so the hero calls read the committed
block, which is also what a Continue would restore. This is the reading of `port-hero-state.md` 7 ("fresh means the
checkpoint's records"), now built. It is not "old or new" for the live block: between the bit being cleared and set
again, a power cut loses the live hero state since the last save, exactly as it loses the engines' live slots.

## 4. The API (`src/kernel/include/kernel.h`, `kernel.inc`)

All Thumb C in the kernel region, AAPCS, called through a register like the save API (gcc does it with
`long_call`; `kernel.inc` shows the assembly idiom). Engine code in System mode, not an interrupt handler. Stack:
`kernel_hero_write` and `_set_active` about 430 bytes of the caller's stack, `_read`, `_active` and `_state` about 320
(VERIFIED by the verifier: deepest call chain summed from the disassembled frames; the author's "under about 400" was
low). Time: not measured; INFERRED a few milliseconds per write (section 12).

| Call | Does |
|---|---|
| `unsigned kernel_hero_active(void)` | the hero who walks in: `KERNEL_HERO_SAMUS` (0) or `KERNEL_HERO_SOMA` (1) |
| `unsigned kernel_hero_read(unsigned hero, void *buf)` | copies that hero's record (`KERNEL_HERO_SAMUS_SIZE` 0x30 / `KERNEL_HERO_SOMA_SIZE` 0x1B0 bytes) into buf; 1 if valid, else 0 with buf zero-filled |
| `unsigned kernel_hero_write(unsigned engine, unsigned hero, const void *buf)` | stores that record in the live block and marks it valid; `engine` = `KERNEL_ENGINE_*` of the caller; 1, or 0 for a bad argument |
| `unsigned kernel_hero_set_active(unsigned engine, unsigned hero)` | changes the active hero (for the swap, later; nothing calls it in a shipping path yet) |
| `unsigned kernel_hero_state(void)` | diagnostics: bits 0-7 active hero, 8-9 valid records, 16-23 the copy read (1 live, 2 committed), 24-31 the last writer (0xFF kernel); with no block, the New hero and 0xFF in 24-31 |
| `KERNEL_HERO_NATIVE(engine)` | macro: Fusion's own hero is Samus (0), Aria's Soma (1) |
| `KERNEL_SAVE_SHARED_BIT` | 0x04, bit 2 of `kernel_save_file_state`'s committed (bits 8-15) and live (16-23) bytes |

## 5. The screen and the build options

**The screen** (`src/kernel/front.c`): New on an empty file, or YES to "NEW ADVENTURE IN FILE n?", now shows
"WHICH HERO?" with SAMUS and SOMA (level 3 of the state block; `frontend_common.LEVELS[3] = "hero"`). UP and DOWN
move; B goes back to the action list with the cursor on NEW; A blanks the screen, writes the new adventure and hands
over to the chosen hero's start arrival. The cursor starts on the default hero: the native hero of the start
arrival's engine (Samus for `fusion:s1-west-tube`). A file's first line names its hero: the checkpoint's active hero
if the file has a checkpoint with a block (what Continue resumes), else the hero chosen at New. The state block's byte
0x16 (was padding) holds the chosen hero, 0xFF until chosen.

**Build options** (`tools/build_combined.py`; defines every unit gets):

| Option | Define | Default |
|---|---|---|
| `--start-arrival-samus ID` | `AOF_START_ARRIVAL_SAMUS` | `layout.json` front_end.start_arrival_samus = `fusion:s1-west-tube` |
| `--start-arrival-soma ID` | `AOF_START_ARRIVAL_SOMA` | front_end.start_arrival_soma = `aria:dance-hall-03-20` |
| (the existing `--start-arrival`, or the cold-boot arrival) | `AOF_START_ARRIVAL`, `AOF_DEFAULT_HERO` | replaces the default of the hero whose world it is in; its engine's native hero is the default hero |
| `--cold-boot-hero samus\|soma` | `AOF_COLD_BOOT_HERO` | the native hero of the cold-boot arrival's engine (test option; the cold boot still bypasses the screen) |
| `--no-hero-screen` | `AOF_HERO_SCREEN` = 0 | the question is on (1). With 0, New begins with the default hero and the file lines name none |
| `--hero-units` | `AOF_HERO_UNITS` = 1 | off: src/samus and src/soma are not built in |

For example `--start-arrival aria:dance-hall-03-23` (an Aria arrival) gives Soma that start, keeps Samus's default,
and makes Soma the default hero.

`combined.json` gains "heroes": the start arrival per hero, the default and cold-boot hero, whether the question is
shown and whether the hero units are in.

**Why `--no-hero-screen` exists.** `tools/emu_checks/_common.py` `build_variant` passes it unless a check asks for the
question (`hero_screen=True`), the same way it already defaults `front_end=False`. The checks written before this
stage press A on New and read the file lines as "FILE 1" exactly; some of them belong to other stages
(`adventure_play.py`, `aria_checkpoint.py`, `fusion_frontend.py`), so I could not change them. The image the lead plays
(`make combined`, `make demo`) has the question.

## 6. The two hero units

| Unit | Folder | Region (`layout.json`) | Size |
|---|---|---|---|
| samus | `src/samus` (runs inside Aria) | `samus_unit` 0x09020000-0x0902FFFF (64 KiB); `samus_in_aria` now starts at 0x09030000 for data | the test unit samus-all is 0xDC8 bytes (measured from a build today) |
| soma | `src/soma` (runs inside Fusion) | `soma_unit` 0x09810000-0x0984FFFF (256 KiB since 2026-11-19, `m9-soma-menu.md`; 64 KiB before); `soma_in_fusion` now starts at 0x09850000 | soma-all is 0x16E4 bytes |

Each has `unit.json` (engine null: the unit names symbols of both games), `symbols.txt` (two routines and two RAM
words of the two games as placeholders), an empty `patches.json` and a skeleton C file whose only function is never
called. `layout.json` "units" lists them; `tools/units.py` discovers them (`HERO_UNITS`); `build_combined.py
--hero-units` builds them after the hook units. Linking against both games and the kernel was VERIFIED on vanilla,
mars and mars-demo (`build/hero-kernel/img-units*`: samus 24 bytes at 0x09020000, soma 24 bytes at 0x09810000,
`kernel_hero_active` resolved).

How to add code: put `.c`/`.s`/`.S` files in the folder (C as Thumb with long calls; no .data or .bss: RAM is named by
address in `symbols.txt`); name every engine address in `symbols.txt` with its engine and, when it differs per Fusion
base, a `base=` line per base ("MARS address"); add guarded patches to `patches.json` with `"bases"` and a guard hash
per base, as `src/fusion/patches.json` does. Aria addresses are vanilla and translated by the build. A unit may call
every kernel export (the kernel's globals are visible). Turn `--hero-units` on in the Makefile targets when the units
do something (the decision belongs to the lead's integration stage, not this one).

## 7. Contract for the engine agents

This is what the Samus unit (inside Aria), the Soma unit (inside Fusion) and the two hook units must do. "The engine"
is the one running; "the hero" is `kernel_hero_active()`; "native" is `KERNEL_HERO_NATIVE(engine)`.

1. **At every arrival** (a crossing's token 1..N, Continue `KERNEL_LOCAL_CONTINUE`, and New, whose token is the
   chosen hero's start arrival), after the engine has loaded its own live or committed slot (or started fresh):
   ask `kernel_hero_active()`.
   - If it is the native hero: `kernel_hero_read(native, buf)`. Valid: override the native hero's variables from the
     record (Fusion: `fusion_samus_from_record`; Aria: `aria_soma_from_record`, then Aria's stats update:
     `port-hero-records.md` correction 5). Not valid: the native hero is as the engine's slot or new game has him or
     her (the first time this hero is in play in this adventure).
   - If it is the visitor: the port builds the visitor from `kernel_hero_read(visitor, buf)` if valid, else from the
     visitor's own new-game state; the native hero is not in play.
   The hero does not change at a crossing: the kernel never changes the active hero except through
   `kernel_hero_set_active` and New.
2. **At every exit** through a crossing, in this order: `kernel_save_clear_live(engine)`; the engine writes its own
   live slot (as today); serialize the active hero into a buffer and `kernel_hero_write(engine, hero, buf)`;
   `kernel_save_mark_live(engine)`; `kernel_handover(id)`. The engine's live slot holds the world, whoever was the
   hero.
3. **At a save point** (a station or a statue, either hero): serialize the active hero and
   `kernel_hero_write(engine, hero, buf)` **before** `kernel_save_commit_begin(engine)`; then the engine's own save of
   its committed slot; then `kernel_save_commit(engine)` (or `_abort`). The kernel copies the block into the
   checkpoint. The inactive hero's record is left as it is.
4. **At a death** of either hero: the engine's (or port's) death sequence, then `kernel_restore_entry()`. No hero
   call: the restore brings back the checkpoint's block, and the arrival (rule 1) builds the checkpoint's hero.
5. **While a visitor is the hero** (H2): the host's own hero variables are host scratch. The port must leave them as
   they were at the arrival, or put them back before the engine's save builder runs at an exit or a save point, so the
   host's slot keeps its own hero as he or she was. Their truth is the native record in the block anyway, except before
   the native hero has ever been in play (record invalid), when the slot's values are what rule 1 uses.
6. **Nothing else changes for the live-copy flags.** An engine's live bit means "this engine's world state is
   saved", independent of the hero; set and clear it as today. `kernel_save_invalidate_file` leaves the block's bit
   alone.
7. **Records** are the format of `port-hero-records.md` (header with hero id, version, size, CRC-16, writer). The
   kernel does not look inside: a reader must check the header and CRC and treat a bad record as not valid.
8. **Stable from here:** the call names and arguments of section 4, the hero numbers (0 Samus, 1 Soma), the record
   sizes, the block layout of section 2 and the defines of section 5. A change to any of them is a new version of
   the block (`layout.json` shared_block.version) and of this section.

Open for the engine agents (not decided here): where each engine's buffer for a record lives (the test unit uses EWRAM
0x0203E800, which both games leave alone for 60 s of play: `port-hero-records.md`; `port-hero-state.md` 3.2 proposes
the mirrors 0x02033000 in Fusion and 0x0203E000 in Aria); H3 (the Aria selector instead of the Julius byte) is the
Samus unit's matter and needs nothing from the kernel.

## 8. Proofs

### 8.1 The new check `hero-kernel` (`tools/emu_checks/hero_kernel.py`)

One tracer session, about 6 s, on a front-end image with both hook units, the question on and the test unit
`hero-probe` (`src/kernel/testhooks/hero-probe`: front-probe's commands plus 7 HERO_STATE, 8 HERO_READ, 9 HERO_WRITE,
10 HERO_ACTIVE, 11 HERO_EXIT, run from either engine's per-frame soft-reset check). Steps A-L are listed in the
module's docstring: the question and every path through it; the block after New; read, write and read-back in Aria;
an exit that writes a record and its read-back at the Fusion arrival; a station save; changes after it; a death that
brings back the checkpoint's hero and records; the file lines after a soft reset and after a power cycle; New on file
2 with Samus leaving file 1's checkpoint unchanged; Continue after a power cycle; Erase; ownership; power cuts at
every store. PASS. VERIFIED.

The comparisons are against the Python model and the screen, not against vanilla: there is no vanilla behaviour for
a hero record. What makes them more than a self-comparison: the record bytes are written by the check into engine
RAM, carried by the kernel through chip copies the model does independently, and read back by the engine; the screen
text is read from VRAM.

### 8.2 It can fail (mutations; `AOF_TEST_MUTATE=<name> python3 tools/test_emu.py --out build/hero-kernel/mut-<name> hero-kernel`)

| Mutation (`_common.py`) | What breaks | `hero-kernel` |
|---|---|---|
| `k-shared-copy-off`: `ksave_copy_shared` returns at once | commit and restore copy no block | FAIL, 5 problems (D: committed block is not the live one; F: after the death Samus is active and Soma's record is the post-save one) |
| `k-shared-seal-off`: `ksave_sb_seal` returns at once | no block ever checks | FAIL, 11 problems (A: no block after New; B: Soma's record does not read back) |
| (during development) a step state left out of the check's list of step boundaries | | FAIL in L, 64 stores flagged, which is how step E1 was found and added |

### 8.3 Changes to existing checks (files this stage owns)

- `save-directory`: a cold boot now also writes file 1's fresh block, so step 1 allows changes in that row, checks
  the block is fresh, and looks at frame 2 instead of 1 (the cold boot ends in frame 2; measured frame by frame: no
  copy valid at frame 1, both at frame 2). Step 5 the same.
- `frontend_common.py`: level 3 is "hero".
- `_common.py`: `build_variant(hero_screen=False)` by default; mutations `k-shared-copy-off`, `k-shared-seal-off`.
- `tools/savelayout.py`: `unpack_directory` reports bit 2 separately as `shared_live` and `shared_committed`, so
  `live` and `committed` keep meaning the engines' copies (bits 0-1) as every earlier check reads them; `heroes` is
  byte 0x0F; the model's `recover` and `checkpoint` include the block; new `pack_shared`, `unpack_shared`,
  `hero_view`, `copy_shared`; `python3 tools/savelayout.py heroes FILE.sav` decodes both files' blocks.
- `tools/tests/test_save.py`: the record round trip expects the new keys; new `SharedBlockModelTest` (4 tests).

### 8.4 Everything else

`make test-unit`: 164 tests, OK. `python3 tools/test_emu.py --out build/hero-kernel/all --jobs 6`: every check
passes, 64 of 64 (the 63 earlier ones and `hero-kernel`). Then `hero-kernel-mars` (the same session on the MARS base)
was added and passes, so `make test` now runs 65 emulator checks. VERIFIED (2026-11-11; I did not run `make test`
itself, as it rebuilds into the default `build/` folders that other agents share).

The mutation `k-forward-mark-off` (`m1-front-end.md` 9.3) looked for `movs r3, #2; orrs r3, r5` in
`kernel_save_commit`; the commit's code changed and the register is now r4, so it refused to apply. It now accepts
`orrs r3, rN`; with it, `save-checkpoint` fails as before (67 stores leave a checkpoint that is neither old nor new).
VERIFIED. The other mutations of 9.3 and 17.6 were not re-run.

Not covered by `hero-kernel`: records on file 2 (it gets New and Erase only, not a record write or a commit); a
hand-over from Fusion to Aria carrying a record (only Aria to Fusion); `mars-demo` (`mars` only); a write torn on real
hardware (the proofs replay emulator traces).

## 9. Decisions made here, and what argues against them

1. **One live copy, protected by a directory bit, not two alternating live copies.** A power cut during a hero write
   falls back to the checkpoint's heroes. Against: alternating copies would give "old or new"; the spare kernel rows
   (0x6E00, 0x7180, 0x7C00) could hold them. For: after a power cut the front end restores the checkpoint anyway, so
   the live state is lost either way, as the engines' live slots are.
2. **The kernel has no RAM mirror.** `port-hero-state.md` 3.2 and 8 propose a 0x400 mirror per engine and calls that
   return pointers into it. Built instead: calls that copy one record to or from the caller's buffer, reading and
   writing the chip each time. Why: the kernel has no RAM of its own (every save routine runs on the caller's stack),
   and engines need only one record at a time. Against: each call re-reads the chip (a CRC pass) and a swap later
   will need two reads and two writes.
3. **The hero chosen at New is recorded in the directory** (byte 0x0F) as well as in the block, so a file whose block
   is lost (or a chip from before this stage) still knows its hero. The block stays the authority.
4. **Checks written before the question build without it** (section 5). Against: those checks no longer cover the
   question; `hero-kernel` and nothing else does.
5. **Layout version stays 2.** Old chips stay readable; the alternative (version 3) would show them as two empty
   files.
6. **`kernel_hero_write` takes the calling engine** (one more argument than `port-hero-state.md` 8 proposed), so the
   block records who wrote it.

## 10. What other documents should now say (not this stage's files)

- `README.md`: the kernel keeps who the hero is (the shared block, `docs/design/m3-hero-kernel.md`); New asks which
  hero; `--hero-units` and the two unit folders `src/samus`, `src/soma`.
- `CLAUDE.md` "Where things live": `src/samus/` (the Samus unit, runs inside Aria) and `src/soma/` (the Soma unit,
  runs inside Fusion), both off by default; and the test count (164 unit tests, 65 emulator checks).
- `architecture.md`: section 3.2 (shared block budget) as built is section 2 here (0x220 used of 0x400, the CRC over
  0x004..used); the region table now has `samus_unit` and `soma_unit` at the start of the two new-code regions; the
  kernel API list gains the hero calls of section 4.
- `port-hero-state.md` 3.1, 8: built with the differences of section 2 and decision 2 above.

## 11. Reproduce

```sh
python3 tools/build_combined.py --out-dir build/hero-kernel/img              # the question is on by default
python3 tools/build_combined.py --hero-units --fusion-base mars --out-dir build/hero-kernel/img-units-mars
python3 tools/test_emu.py --out build/hero-kernel/test hero-kernel
AOF_TEST_MUTATE=k-shared-copy-off python3 tools/test_emu.py --out build/hero-kernel/mut-copy hero-kernel
python3 tools/savelayout.py heroes build/hero-kernel/test/hero-kernel/<a saved chip>.sav
```

## 12. Independent verification (2026-11-11)

An adversarial verifier rebuilt everything into `build/hero-kernel-verify/`, re-ran every command of this document and
tried to break the stage. All in mGBA 0.10.5 with its HLE BIOS; nothing on hardware.

**Reproduced.** `make test-unit` 164 OK; `hero-kernel` and `hero-kernel-mars` PASS; the full emulator suite 65 of 65
PASS (before and after the repairs below); `k-shared-copy-off` FAIL (5 problems) and `k-shared-seal-off` FAIL (11) as
section 8.2 says; `--hero-units` builds on vanilla, mars and mars-demo, both skeletons link (the Aria address is
translated to 0x08800951, `kernel_hero_active` resolves). VERIFIED.

**Played with the tracer** (scratch script, images under `build/hero-kernel-verify/play/`): A held through the
screens acts once per press and never skips the question; New with SOMA enters 0x8003 and Soma stands in the castle
(screenshot looked at); after a power cycle FILE 1 reads "SOMA" and **Continue on a file never saved starts Soma
again** at 0x8003 (not Samus's start); on mars and mars-demo New with SAMUS enters 0x0001 and Samus stands in sector 1
on the MARS base (screenshot looked at); NEW ADVENTURE IN FILE 1? YES, then B on the question goes back to the
actions with the cursor on NEW and the chip unchanged. VERIFIED.

**Repairs.**
1. *Cold-boot stack residue.* `ksave_cold_boot` now uses about 380 bytes of stack from 0x03007F00 (`sb_fresh` →
   seal → CRC → `chip_read`; it was 256 before this stage), but `ksave_boot` zeroed only 0x03007E00-0x03007EFF, so a
   cold boot left about 30 non-zero bytes at 0x03007D84-0x03007DFF when the engine started (measured with the
   tracer at frame 2 of a cold-boot image; Fusion's start-up cleared them by frame 3). `src/kernel/boot.s` now zeroes
   0x03007D00-0x03007EFF; re-measured: 0 non-zero bytes at frame 2. Both engines' System stacks cover that range
   (Fusion's starts at 0x03007E60, Aria's at 0x03007F00), so no game data is touched. `m1-shared-save.md` corrected.
2. *A gap in `hero-kernel`.* A mutation that makes the file line ignore the checkpoint's hero (always the hero
   chosen at New) passed the check, because the checkpoint's hero was always the New hero. New step M: Continue FILE
   1, Samus made active in Fusion, an exit from Fusion that writes her record and hands over to Aria (the direction
   the author did not cover), her record read back in Aria, a statue save in Aria (a commit from Aria, also new),
   then the file line must say SAMUS while the New nibble still says SOMA. PASS on vanilla and MARS; with the
   mutation, FAIL ("the file line names FILE 1 SOMA"). The power-cut replay now covers the Aria commit too (112,460
   stores, 0 bad).
3. *Claims in `kernel.h`.* "under about 400 bytes" became the measured 430 / 320; "a write takes about 2 ms" was
   never measured and now says so (INFERRED a few milliseconds: two CRC passes over 0x21C chip bytes and about 0x260
   stores).

**Further mutations, run from a private copy of the tree** (`build/hero-kernel-verify/tree`, so no shared source was
broken): a commit whose roll-forward mark ignores the shared block (`pending = need ? FORWARD : 0`) → `hero-kernel`
FAIL in L, 577 stores leave a checkpoint that is none of the session's. VERIFIED.

**Still open (not repaired).**
- The kernel-side tests compare the chip with `tools/savelayout.py`, a Python model written by the same author; the
  engine read-backs (steps B, C, M) and the screen text are the independent parts. There is no vanilla behaviour to
  compare a hero record with.
- File 2 gets New and Erase only (no record write, no commit, no restore of file 2's block).
- `kernel_hero_write` time is not measured.
- The placeholder Fusion addresses in `src/samus/symbols.txt` and `src/soma/symbols.txt` carry no `base=` lines;
  harmless while nothing calls them, but "links on mars" proves only that the symbol resolves.
- Until the engines call the API, the file line names the hero chosen at New even while the other hero is in play
  (choose SOMA, cross to the station as Samus, save at a station: the line still says SOMA). Expected for this stage.
