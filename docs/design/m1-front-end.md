# M1 front end: checkpoints and the new/continue screen (kernel side)

Date: 2026-11-11. Stage 1 of 4 of "save points, two files, and the front end" (lead's directive of 2026-11-11,
`00-lead-directives.md`, "Save points, two files, and how to build the front end"). This stage builds the kernel's
side: the directory extended for checkpoints, commit and restore, the entry kinds, the kernel's reset and restore
entries, the new/continue screen, the build options, test hooks and checks. The engine tracks (stages 2 and 3) call
it from each game's save points, deaths and soft resets; their contract is section 13.

Addresses are **vanilla** GBA bus addresses (Fusion `AMTE`, Aria `A2CE`) unless marked "image". Chip offsets are
offsets from 0x0E000000. Claims are tagged **VERIFIED** (measured or read here; the method is named), **INFERRED** or
**ASSUMED**. Everything was run in mGBA 0.10.5 with its HLE BIOS only (the save-chip tracer). **Nothing has run on
hardware.**

## 0. Results in one page

1. **Power-on shows the kernel's screen** on the default image and both demos (`make demo`, `make demo-mars`): the
   title "ARIA OF FUSION", two files, and for each what it holds. Black from the cartridge's first instruction until
   the screen (mGBA shows white rows above scanline 127 of the first frame, before any cartridge code runs); the
   screen is up on frame 4; no store to the save chip at power-on. VERIFIED (`frontend-screen`, both bases).
2. **New, Continue, Erase and B work on both files**, Erase and "New over an adventure" ask first with the cursor on
   NO, held keys do nothing until released, the d-pad repeats. New hands over to the start arrival (Samus in the tube
   room), black only from the press to the lit room. VERIFIED (`frontend-menu`, `frontend-screen`).
3. **One checkpoint for both worlds.** A save point in engine X (`kernel_save_commit_begin`, X's own save,
   `kernel_save_commit`) records X's committed copy and makes the other engine's committed copy equal to its live
   copy; a death (`kernel_restore_entry`) or Continue makes every live copy equal to its committed copy and continues
   the engine the checkpoint was made in. Commit then restore brings back exactly the committed bytes for both
   engines, and each game accepts the copied slots with its own code (Fusion's checksum test, Aria's slot load).
   VERIFIED (`save-checkpoint`, both bases), with the engine hooks played by a test unit.
4. **Power cuts.** Every store of nine commit and restore windows on both files was replayed over the chip: after
   every one, the checkpoint a power-on finds is the previous one or the new one, never a mixture, and the other
   file's checkpoint never changes. Four real cuts (in the middle of Fusion's own write, of Aria's own write of slot 0,
   and of the kernel's copies of each game's slot) were powered on in the emulator: the kernel's recovery left exactly
   the chip the model predicts (roll-back and roll-forward), and a cut at any store of that recovery would still be
   recovered to the same checkpoint. VERIFIED (`save-checkpoint`). What remains is section 10.
5. **The ownership trace stays clean.** The kernel's copies are a new writer ("kernel-copy", `ksram_store_copy`)
   that may store only into the games' slots; in every session each step's copies landed exactly in the slots it
   copies into. VERIFIED (all new checks; `save-ownership` unchanged and passing).
6. **Yesterday's checks still pass** with two kinds of change: check images without a cold-boot arrival default to
   the v0 selector (so they still reach the games' own titles), and `save-directory` compares the extended record
   (section 11). VERIFIED (`make test`, section 9.4).
7. **Every new check was broken on purpose and failed** (section 9.3).
7a. **Independent verification (section 16)** found no defect in what the author's checks covered, extended
   `save-checkpoint` to the states they did not reach (an Aria commit with a backup, the second file, a power cut
   during recovery, an Aria soft reset), and repaired one hole: a save point that begins a commit and never ends it
   would, at the next crossing exit, let the checkpoint be overwritten by the exit's state. Now the exit's
   `kernel_save_clear_live` rolls such a commit back first.
7b. **Independent verification of the integration (section 18)** confirmed the reported results, played both demos
   by hand (a real enemy death, soft resets held through crossings, every pause-menu item) and repaired one cut-off
   line of the screen's confirmation text.
8. **Since the integration (section 17)** both engines call all of this and the whole adventure runs as checks on the
   demo image. At this stage, **by design:** no engine called any of this yet. Saves at statues and stations, deaths and soft
   resets still do what `m1-shared-save.md` 16.6 says until stages 2 and 3 hook them.

## 1. The checkpoint model as built

The lead's decisions (L1-L4) and the orchestrator's design (S1-S8) are built as given, with the details below.

| Copy | Where (file f = 0, 1) | Written by | Read by |
|---|---|---|---|
| Fusion committed | main slot, chip 0x0200 + 0x2400 f, 0x1200 bytes | Fusion's own save at a station (stage 2: through F4); the kernel's commit copy when the checkpoint is made in Aria; the kernel's roll-back | the kernel's restore (copy to live); Fusion's Continue entry |
| Fusion live | backup slot, chip 0x1400 + 0x2400 f | Fusion's crossing exit; the kernel's restore copy; the kernel's begin (as a backup) | Fusion's arrival (resume) |
| Aria committed | slot 2f, chip 0x4A10 + 0x8F8 f, 0x47C bytes | Aria's own statue save (stage 3: through A5); the kernel's commit copy when the checkpoint is made in Fusion; roll-back | the kernel's restore; Aria's Continue entry |
| Aria live | slot 2f + 1, chip 0x4E8C + 0x8F8 f | Aria's crossing exit; the kernel's restore copy; the kernel's begin | Aria's arrival |

`layout.json` "save.slots" holds these offsets; `tools/savelayout.py` checks that each slot lies in its game's rows
and the build generates `AOF_SAVE_<GAME>_{COMMITTED,LIVE}_<f>` and `_SLOT_SIZE` for the kernel.

- **Commit (S2)**, a save point in engine X on the active file f: X's own save writes X's committed copy; then the
  kernel makes Y's committed copy equal to Y's live copy if Y's live copy is valid (else the checkpoint records that Y
  has none), and last writes the record: checkpoint made in X, which engines have a committed copy, the file's save
  count + 1. The kernel journals it (section 3) so a power cut never leaves a mixture.
- **Suspend (2026-11-15, `m5-samus-castle.md` 39)**: Aria's SLEEP writes the file's live copy and calls
  `kernel_save_suspend`, which records a one-shot suspend in the directory and flags that live copy valid;
  play ends at the screen. Continue then prefers the suspend, consumes the record before the hand-over and
  enters the engine with 0x7FFD. The checkpoint is untouched, so a death after a resume goes to it as before.
- **Restore (S3)**, at a death and at Continue: for each engine with a committed copy, live := committed, then the
  live flags say exactly which; then the engine the checkpoint names is entered with the entry kind "continue"
  (section 5). That engine loads its committed copy the way its own file select continues a file, at the position
  the save holds. Without a checkpoint (never saved), restore is New in the same file (S4).
- **New (S4)**: the file's record becomes "an adventure, no checkpoint, nothing committed, nothing live", it becomes
  the active file, and the start arrival is entered. Each engine starts fresh at its first entry because it has no
  valid live copy. The games' slots are not cleared: nothing names them any more.
- **Erase**: the file's record becomes empty (no adventure). Asks first.
- **Death (S5)**: `kernel_restore_entry`, black only, no screen. A short kernel "continue" card is not built; the
  place for it is marked in `front.c` (`kfront_main`, before the restore) and would reuse the screen's display code.
- **Soft reset (S5)**: `kernel_reset_entry`, the screen; Continue there is the same restore.
- **A crossing does not save (L2)**: unchanged; crossings write live copies only.
- Two files (L3): files 1 and 2 of the screen are the directory's files 0 and 1, the games' files A/B and 1/2.

## 2. The directory (record format 2)

Two 32-byte copies, primary at chip 0x0100, backup at 0x6D00 (unchanged). Little-endian. `src/kernel/save.c`
(`struct dir`) and `tools/savelayout.py` (`REC_FMT`) define the same format; `test_save.py`, `save-directory` and
`save-checkpoint` check both sides.

| Offset | Size | Field |
|---|---|---|
| 0x00 | 4 | magic 0x44466F41 ("AoFD") |
| 0x04 | 2 | version **2** (`layout.json` save.layout_version; was 1) |
| 0x06 | 2 | record size (32) |
| 0x08 | 4 | sequence number, +1 on every write (the newer valid copy wins) |
| 0x0C | 1 | active adventure file (0 or 1) |
| 0x0D | 1 | number of files (2) |
| 0x0E | 1 | **pending commit**: 0 none; else phase (bits 0-1: 1 roll-back, 2 roll-forward), file (bit 2), saving engine (bit 3) |
| 0x0F | 1 | reserved, 0. Since m3 (2026-11-11): per file f, the hero chosen at New in bits 4f..4f+3, as hero + 1 (0 = not recorded); bit 2 of the live (0x10) and committed (0x14) bytes is the shared block's copy. `m3-hero-kernel.md` 2 |
| 0x10 | 2 | per file: valid live copies, bit (1 << engine) (unchanged offset and meaning) |
| 0x12 | 2 | **per file flags**: bit 0 adventure, bit 1 checkpoint, bit 2 checkpoint made in Aria (castle; clear = station); since 2026-11-15 bit 3 a one-shot suspend and bit 4 the engine it was made in (set = Aria), `m5-samus-castle.md` 39 |
| 0x14 | 2 | **per file committed copies** in the checkpoint, bit (1 << engine) |
| 0x16 | 2 | reserved, 0 |
| 0x18 | 4 | **per file save count** (u16 each): checkpoints made in this adventure, the file's sequence number |
| 0x1C | 4 | checksum: sum of the first seven words XOR 0x5AA5C33C |

Validity, the choice between the copies, the write order (the copy not in use first) and the "write only on change
or repair" rule are those of `m1-shared-save.md` section 3, unchanged. Every single-byte corruption is still caught
(unit test over all 32 bytes). VERIFIED.

**Old directories.** A record written by yesterday's images has version 1 and is not valid any more, so a chip from
an earlier image shows **two empty files** (chosen: the old record never held a checkpoint, so there is nothing to
continue; reading it as empty is safe). The games' slots on such a chip are left alone until the player chooses New
on a file and an engine starts. VERIFIED (`frontend-screen`, chip "v1").

**Live flags at power-on.** On a front-end image a power-on does not touch the directory (rule D3 is gone there):
Continue restores the live copies from the committed ones anyway, and New resets them, so the live flags matter only
between an entry and the next power-off.

## 3. Commit, step by step, and why it survives a power cut

`kernel_save_commit_begin(X)` (optional but recommended), X's own save, `kernel_save_commit(X)`:

| Step | Who | Chip | Record afterwards |
|---|---|---|---|
| b1 | kernel | (if X's live flag is set) directory | live[X] clear |
| b2 | kernel-copy | X committed -> X live slot (only if X has a committed copy) | |
| b3 | kernel | directory | **pending = roll-back (f, X)** |
| s | X's own save | X committed slot (and whatever else X's save writes) | |
| c1 | kernel | directory | new checkpoint (made in X, committed bits, save count + 1), **pending = roll-forward (f, X)** if Y has a live copy, else none |
| c2 | kernel-copy | Y live -> Y committed (only if Y has a live copy) | |
| c3 | kernel | directory | pending none |

**Recovery** (`ksave_recover`; run by the kernel at power-on on the screen, before a restore, at a cold boot of a
test image, and by begin/commit when they find another commit pending): roll-back copies X's live slot (the old
committed copy, saved in b2) back over X's committed copy; roll-forward makes c2 again (Y's live copy is untouched by
then: Y is not running). Then the record is written without the pending mark. Both are idempotent, so a cut during
recovery is recovered again at the next power-on.

So, against a power cut at any store from b1 to c3, a power-on finds the previous checkpoint (cut before c1) or the
new one (cut from c1 on), with every committed copy it names intact. VERIFIED by the replay and the two real cuts of
`save-checkpoint` (section 9.2). X's live slot is free to hold the backup because X is the running engine: its live
copy is read only at an arrival into X, which comes after X's next exit (which rewrites it) or after a restore
(which overwrites it).

`kernel_save_commit_abort(X)`: X's save failed after begin; the kernel rolls back at once.

## 4. Restore, New, Erase

`ksave_continue(file)` (Continue on the screen, and death on the active file): if the file has no checkpoint, New.
Else: active := file and every live flag of the file cleared (one record write, skipped if already so), then for each
engine with a committed copy a kernel-copy committed -> live, then live flags := committed bits (second write); entry
= the checkpoint's engine, local KERNEL_LOCAL_CONTINUE. The committed copies are only read, so a cut during a restore
cannot touch the checkpoint, and a torn live copy is never flagged. VERIFIED (replay, windows C and E).

**The copies** (`ksave_copy_slot`, writer "kernel-copy"): byte for byte through a 64-byte stack buffer; reads run
from a stack copy of the read loop, stores from the labelled ROM loop `ksram_copy_store`; WAITCNT's save field set
first; bytes only. For Aria the copy does what Aria's own load of the source and save to the destination would do to
the chip (cvaos `SaveData_SaveSlotToSram`, `SramLockSaveSlot`): the destination's lock bit in Aria's lock byte (Aria
offset 0x0010, chip 0x4A10, which is also slot 0's first byte) is set first and cleared last, and the first byte
written is the source's first byte as it was before the lock. So a copy into slot 0 ends with slot 0's own lock bit
clear, and a copy into slot 1 clears slot 1's lock bit. The kernel does not verify its writes (neither does a
crossing exit); the record is written only after the copy.

**Validity for each game** (S2's "checksums and the like"): Fusion's slot carries its own checksum and magic, copied
unchanged; Aria's slot is valid when the magic is present, the slot's lock bit is clear and its entry position is
not zero (cvaos `SaveData_LoadSlotFromSram`). VERIFIED that both games accept the copies with their own code:
Fusion's `unk_7fdb0` passes both slots after the restore and a resume; Aria's `SaveData_LoadSlotFromSram` loads both
slots after the restore (`save-checkpoint` C and D, on both bases).

## 5. Entry kinds and the token

The token (3 bytes at IWRAM 0x03007FF4, `m1-crossing-prototype.md` 2.1) is unchanged. Entry ids:

| Local index | Kind | Who sends it | What the engine's entry hook must do |
|---|---|---|---|
| 1..N | crossing arrival (and **New**: the start arrival) | `kernel_handover` from an exit; the kernel after New or a death before the first save | exactly as today: resume the live copy if `kernel_save_live_valid`, else fresh; position from the arrival record |
| 0x7FFD (`KERNEL_LOCAL_RESUME`) | **resume the one-shot suspend** (2026-11-15) | the kernel after Continue when the file holds a suspend (`ksave_resume`, which consumes it first) | load your **live** copy of `kernel_save_active_file()` the way your own file select continues a file, at the position that save holds; it is what your own suspend wrote |
| 0x7FFE (`KERNEL_LOCAL_CONTINUE`) | **continue from the checkpoint** | the kernel after Continue or a death | load your **committed** copy of `kernel_save_active_file()` the way your own file select continues a file, at the position the save holds; the kernel has already made your live copy equal to it |
| 0 | normal boot (test images only) | test hooks | today's vanilla title path |
| none pending (`KERNEL_NO_ARRIVAL`) | started with nothing pending | a native reboot path (Fusion's `gRebootGame`, crt0's `b _start`); the v0 selector of a test image | `AOF_FRONT_END` = 1: `kernel_reset_entry()` (never your own title); = 0: today's behaviour |

The token's check and the hand-over now accept 0x7FFE beside 1..N (`token.s`, `handover.s`); the build refuses a
crossing table that would reach it. A new adventure needs no kind of its own: New resets the record (no live copy
valid), so the start arrival is a fresh arrival as it is today. VERIFIED (the start arrival: `frontend-menu` steps 2,
3, 5, 8; continue: `save-checkpoint` C and E, ids 0xFFFE and 0x7FFE caught on the token). Today's engine hooks treat
0x7FFE as "no arrival" and run their vanilla titles (INFERRED from `src/fusion/crossing.c` and `src/aria/crossing.c`;
seen in the runs: Aria's title after C).

## 6. The kernel's entries and the "no engine alive" context

| Routine | Kind | Does |
|---|---|---|
| `kernel_reset_entry` | ARM, never returns | front-end image: quiesce, then the screen; other images: quiesce, forget the token, then what a power-on does there (`kernel_boot`: D3 and the cold-boot arrival, or the selector) |
| `kernel_restore_entry` | ARM, never returns | save-layer image: quiesce, recovery, restore the active file's checkpoint (or New), hand over to its engine; without the save layer: `kernel_reset_entry` |
| `kernel_front_entry` | ARM, internal | r0 = request; quiesce (hand-over steps 1-6: IME, IE, IF, DISPSTAT, DMA, sound, timers, display black without forced blank, palette, VRAM, OAM, IWRAM top), forget the token, stacks (SVC 0x03007FE0, IRQ 0x03007FA0, System 0x02040000), `kfront_main` |
| `kernel_launch` | ARM, internal | zero the front end's EWRAM 0x0203F000-0x0203FFFF, then `kernel_handover(id)` |

Both public entries are callable from Thumb through a register, from any privileged mode and any state (they set the
CPU mode first and use no stack before setting their own). The quiesce is the hand-over's own code (a macro shared
by `kernel_handover` and `kernel_front_entry`), so the machine an engine is entered with after the screen or a
restore is the machine a crossing leaves: `kernel_launch` ends in `kernel_handover`, which quiesces again, zeroes
palette, VRAM, OAM and the IWRAM top, writes the token, sets WAITCNT to 0 and syncs to scanline 126. The front end's
EWRAM area is zeroed; the rest of EWRAM and IWRAM holds what it held (as after a crossing; both engines clear them
first thing, `m1-crossing-prototype.md` 3.1). INFERRED from the code; the engines' behaviour after it is VERIFIED by
the arrivals in the checks (Samus in play after New, Continue, death).

At power-on of a front-end image `kernel_boot` checks for a pending token (unchanged), then enters
`kernel_front_entry` with "power-on". An Aria soft reset (BIOS SoftReset to 0x08000000) arrives there too, so on a
front-end image it shows the screen (INFERRED from the code; the tracer's HLE BIOS follows SoftReset,
`m1-shared-save.md` 17.3, but it was not run here). Since the verification (section 16): VERIFIED from Aria's title
screen in `save-checkpoint` step H (A+B+SELECT, then START): the screen comes up with request "power-on", the held keys
do nothing, and no store is made.

## 7. The screen

**As built (2026-11-15, `m6-title-screen.md`):** the screen now opens on a title -- the lead's picture, PRESS START
blinking -- and START goes on to the files described here, which are drawn over the picture dimmed, in framed
panels, with the font made bold; B at the files goes back to the title; the files' bottom row reads "A: CHOOSE    B:
TITLE" and the question's second line starts in column 2. Keys held when the screen comes up keep it on the title.
Everything else below stands.

**What it shows.** Row 1 "ARIA OF FUSION". For each file: "FILE 1" / "FILE 2", and under it one of: EMPTY; NOT SAVED
YET with "CONTINUE STARTS AGAIN"; SAVED AT A STATION or SAVED IN THE CASTLE (where the checkpoint was made) with
"SAVES n". The cursor (a yellow ">") starts on the active file if it holds an adventure, else on file 1. After a
choice of file: CONTINUE, NEW, ERASE for a file with an adventure, NEW only for an empty one. A question for Erase
("ERASE FILE n?") and for New over an adventure ("NEW ADVENTURE IN FILE n?"), "ITS ADVENTURE WILL BE LOST" (no full stop since the integration verification, section 18: with it the line ran one
column past the screen and the stop was cut), NO and
YES, cursor on NO. After an erase, "FILE n ERASED". Bottom row: "A: CHOOSE" or "A: CHOOSE    B: BACK". Screenshots:
`build/test/frontend-screen/*.png`, `build/test/frontend-menu/*.png`.

**Controls.** UP/DOWN move between files and options (no wrap), LEFT/RIGHT/UP/DOWN between NO and YES; A chooses; B
goes back one level (and is NO in a question). A key acts when it goes down; keys already held when the screen starts
(the reset chord, A from play) are ignored until released; the d-pad repeats after 20 frames, then every 6. Keys are
sampled once a frame, which is the debounce. START, SELECT, L and R do nothing.

**Chips.** Blank (0x00), 0xFF and foreign data: two EMPTY files, nothing written until a choice (VERIFIED, three
chips plus a version-1 directory). A chip with **original saves of either game** was not run: the screen reads only
the 64 directory bytes, and the chance that foreign bytes pass the magic and the checksum is about 2^-64, so it shows
two EMPTY files (INFERRED). What happens to the original saves when the player then chooses New is unchanged from
`m1-shared-save.md` 17.4: an original Fusion save keeps files A and B; an original Aria save is destroyed by Fusion's
start-up. The screen does not warn about it (not built; a cheap heuristic is possible later).

**How it draws.** Mode 0, BG0 only (DISPCNT 0x0100), 4bpp tiles in character block 0, map in screen block 31,
palette bank 0 white text on a black backdrop, bank 1 yellow, bank 2 grey. The font is ours (`src/kernel/font.c`):
5x7 glyphs drawn as '#'/'.' strings in the source, converted to tiles at run time; upper case, digits and a little
punctuation. The map is built in an EWRAM buffer during the frame and copied to VRAM right after VBlank starts.
Frame pacing: BIOS Halt with IE = VBlank and IME = 0, no interrupt handler (`front_core.s`). State block at
0x0203F000 (tests read it), map buffer at 0x0203F080, stack down from 0x02040000.

**What a power-on looks like** (mGBA, VERIFIED on five chips and both bases): frame 1 rows 0-126 white (the
emulator's power-on forced blank before the cartridge's first instruction; nothing in the cartridge runs earlier),
the rest of frame 1 and frames 2-3 black, frame 4 the screen, unchanged afterwards. The screen is black with at most a
quarter of its pixels in the four text colours and no other colour. Kernel size 9,148 bytes since the integration verification (section 18; 9,152 after the first verification repair, 9,108 before it; 2,760 before this stage). Demo SHA-1 `50a24ceaac3941ae582ec713c6cc2e887512787a` after the verification repair (`a173dddd...` before it), equal to `frontend-screen`'s `image_sha1`; MARS demo `dd9d4b62e570944512628b82644c52b5d01ae9f3`, equal to `frontend-screen-mars`'s. **Since the integration (section 17)** the demos are built with the demo's links (`crossings/links-demo.json`) and equal the images `adventure` and `adventure-mars` test (SHA-1 after section 18: demo `c10834844cb7a9fd5bce4ed77a853194be180db5`, MARS demo `9c66691ca53ffd4a76e78f66639ab63dba9f8141`; the hashes above are history); `frontend-screen` tests the same build with the default links, which differs only in the Aria unit's crossing table.

**Hardware assumptions** (ASSUMED, not run): the real BIOS hands over with the display in forced blank (white), so a
few hundred cycles of white before the first cartridge instructions set the backdrop black and DISPCNT to 0 are the
same for every GBA game; BIOS Halt wakes on IE AND IF with IME = 0 (GBATEK; the hand-over's sync already relies on
it); VRAM written outside VBlank only while BG0 is off (the map copy runs right after VBlank starts and takes about
10,000 cycles, INFERRED).

Since m3 (2026-11-11): New (on an empty file, or YES over an adventure) asks WHICH HERO? (SAMUS, SOMA; level 3 of
the state block) before it writes anything, and each file's first line names its hero. `m3-hero-kernel.md` 5.

## 8. Build options

| What | Option | Defines every unit gets |
|---|---|---|
| power on to the screen (default when the save layer is on and no cold-boot arrival is given) | none | `AOF_FRONT_END` = 1 |
| the v0 selector and D3 (tests that need a game's own title) | `--boot-selector`, `make combined SELECTOR=1`; implied by `--no-save-layer`; **the default of `_common.build_variant`** | `AOF_FRONT_END` = 0 |
| a cold-boot arrival (tests, S7; bypasses the screen, keeps D3) | `--cold-boot-arrival`, `ARRIVAL=` | `AOF_FRONT_END` = 0 |
| the start arrival of a new adventure | `--start-arrival`, `START=`; default the cold-boot arrival if given, else `layout.json` front_end.start_arrival (`fusion:s1-west-tube`) | `AOF_START_ARRIVAL` |
| the continue local index | `layout.json` front_end.local_continue (0x7FFE) | `AOF_LOCAL_CONTINUE` |

`combined.json` records `boot` ("front-end", "arrival", "selector") and `start_arrival`. **D3 in a test image** now
makes file 0 a new adventure (as New would: no checkpoint, nothing committed) besides clearing every live flag, so a
death before the first save in such an image restarts at its cold-boot arrival. `make demo` and `make demo-mars` build
front-end images (no cold-boot arrival); at this stage the demo was byte for byte the image `frontend-screen` tests (since section 17: the image `adventure` tests, with the demo's links), the MARS demo
the one `frontend-screen-mars` tests (SHA-1 printed by make, `image_sha1` in the summaries; VERIFIED equal).

## 9. Proofs

### 9.1 Checks (`python3 tools/test_emu.py <name>`)

| Check | Session | What it proves |
|---|---|---|
| `frontend-screen` (`-mars`) | tracer, the demo image, ~2 s | power-on over five chips (section 7) and with keys held; the screen's text, colours, cursor; no store at power-on; New on file 1: black only until Samus's tube room, entry 0x0001, the record, ownership |
| `frontend-menu` | tracer, front-end image + `front-probe`, ~2 s | the eight steps in its docstring: moving, B, New on file 2, death before a save, soft reset with A held (black only, then the screen), Continue without a checkpoint, the New question (B, NO), d-pad repeat, Erase question (NO first, LEFT/RIGHT, YES), New on file 1; the record after each; ownership |
| `save-checkpoint` (`-mars`) | tracer, front-end image + `front-probe`, ~6 s | windows A-H of its docstring: commits in both engines (with and without a committed copy to back up, with and without a copy to roll forward), deaths, a resume, Continue from the screen, the second file (New, both engines, a death) with file 1's checkpoint unchanged, an open commit rolled back at a crossing exit, Aria's soft reset to the screen; exact bytes; both games accept the copies; every store of each window replayed (9 windows, 56,816 stores on vanilla); four real power cuts and every store of their recoveries; ownership with exact kernel-copy targets |
| `save-directory` | unchanged session | the extended record (section 11) |

The test unit `src/kernel/testhooks/front-probe` replaces both games' per-frame soft-reset checks (the same sites as
`save-probe`) and runs a command the check writes into IWRAM 0x03007FE0: a save point (Fusion: `SramWrite_WorldData`,
`SramWrite_ToEwram`, `SramWrite` of the main slot through F1, `SramCheck`; Aria: `SaveData_SaveSlotToSram(2f)`, each
between begin and commit), a death, a soft reset, an acceptance test, a hand-over, the record.

### 9.2 Torn writes (VERIFIED, vanilla image; the MARS image gave the same verdicts)

| Window | Stores | After the store, the checkpoint found is the old one / the new one | Kernel-copy stores (exactly) |
|---|---|---|---|
| A: commit in Fusion, nothing to back up or roll forward | 4,736 | 4,702 / 34 | none |
| B: commit in Aria, Fusion's live copy rolled forward | 5,950 | 1,244 / 4,706 | Fusion committed 0x0200-0x13FF |
| C: death in Aria | 5,886 | 5,886 / 0 (a restore never changes the checkpoint) | Fusion live, Aria slot 1, lock byte |
| D: commit in Fusion with a backup and Aria rolled forward | 10,622 | 9,374 / 1,248 | Fusion live (backup), Aria slot 0 |
| E: Continue from the screen | 5,886 | 5,886 / 0 | Fusion live, Aria slot 1, lock byte |
| F: commit in Aria with a backup (slot 0 -> slot 1) and Fusion rolled forward | 7,164 | 2,458 / 4,706 | Aria slot 1, lock byte, Fusion committed |
| G1: file 2, commit in Fusion, nothing to back up | 4,736 | 4,703 / 33 | none |
| G2: file 2, commit in Aria, Fusion rolled forward | 5,950 | 1,245 / 4,705 | Fusion committed 0x2600-0x37FF |
| G3: file 2, death (in Fusion) continuing Aria | 5,886 | 5,886 / 0 | Fusion live 0x3800, Aria slot 3, lock byte |

Windows F-G3 were added by the verification (section 16). In G1-G3 the replay also requires file 1's checkpoint to be
unchanged after every store, and file 1's checkpoint is the same at the end of G as after F (Fusion's start-ups in
between included). Two more real cuts in F: after store 1,853 of 7,164 (inside Aria's own write of slot 0; pending
roll-back) the recovery left exactly the predicted chip and the screen said SAVED AT A STATION, SAVES 3; after store
4,796 (inside the copy of Fusion's slot; pending roll-forward) exactly the predicted chip and SAVED IN THE CASTLE,
SAVES 4. The recoveries of all four cuts (4,672 or 1,214 stores each) were replayed store by store as well: after
every store a power-on still finds the checkpoint the recovery settles to (recovery is idempotent).

"The checkpoint found" is `savelayout.checkpoint`: the record after the kernel's recovery (modelled in
`savelayout.recover`) and the bytes of every committed copy it names, Aria's lock bits of other slots masked (Aria's
own slot writes set and clear them in slot 0's first byte, as in vanilla). Real cuts in D: after store 7,040 of
10,622 (inside Fusion's own write; pending roll-back) the power-on recovery left exactly the predicted chip and the
screen said SAVES 2; after store 9,983 (inside the copy of Aria's slot; pending roll-forward) exactly the predicted
chip and SAVES 3.

### 9.3 Mutations (each check must be able to fail)

Image mutations in `tools/emu_checks/_common.py` (`AOF_TEST_MUTATE=<name>`), each run with its own `--out` folder:

| Mutation | Check | Result (VERIFIED) |
|---|---|---|
| `k-recover-off` (`ksave_recover` returns at once) | save-checkpoint | FAIL: both real power cuts differ from the model (23 and 8 bytes) |
| `k-begin-off` (begin does nothing) | save-checkpoint | FAIL: window D, 4,621 stores leave a checkpoint that is neither old nor new; the cut in Fusion's own write does not come back as checkpoint 2 |
| `k-copy-off` (the slot copy does nothing) | save-checkpoint | FAIL: 17 problems (committed and live copies differ after B, C, D, E) |
| `k-copy-into-kernel-rows` (Aria file 1's committed slot sent to chip 0x5C00) | save-checkpoint | FAIL: 2,296 ownership violations, Aria refuses its slot, torn replay |
| `k-forward-mark-off` (commit writes no roll-forward mark) | save-checkpoint | FAIL: window B, 265 stores (and D, 1) leave a mixed checkpoint |
| `k-front-white` (backdrop colour white) | frontend-screen | FAIL: frames before the screen not black; screen not black with text |
| `k-confirm-yes` (questions start on YES) | frontend-menu | FAIL: New over an adventure does not ask on NO; "NO" starts a new adventure |
| `k-file2-into-file1` (Aria file 2's live slot sent to file 1's committed slot, 0x4A10) | save-checkpoint | FAIL (verification): file 1's checkpoint changes in G3, Aria refuses slot 3, kernel-copy outside its slots |
| source: the open-commit roll-back in `set_live` disabled (temporary edit, restored) | save-checkpoint | FAIL (verification): G2x pending 13 left open; the G3 restore then rolls the exit's state into Aria's committed copy of file 2 |
| `k-begin-off`, `k-recover-off` re-run on the extended check | save-checkpoint | FAIL (verification): also windows F (756 mixed stores) and all four cuts / recoveries |

Not mutated: the black frames at a soft reset, the "held keys" rule and "no store at power-on" (their assertions are
direct reads; no mutation was built for them).

### 9.4 `make test`

`make test` after this stage: 93 unit tests OK, 47 emulator checks PASS (42 before plus `frontend-screen`, `frontend-screen-mars`, `frontend-menu`, `save-checkpoint`, `save-checkpoint-mars`), 3 min 41 s on the lead's laptop (3 min 12 s before). VERIFIED. After the verification (longer `save-checkpoint`, section 16): the same counts, all PASS, 3 min 45 s. VERIFIED.

## 10. Power-cut windows that remain

- **Without `kernel_save_commit_begin`**, a cut during the engine's own write leaves that engine's committed copy torn
  while the record still names it. Begin closes this; an engine track that cannot place it must say so.
- **Writes the engine's save makes outside its committed copy after begin** are not protected: they would land in the
  live slot holding the backup (Fusion's `Sram_QuickSave` stage 0 writes the backup slot; Aria's 8-byte partner write
  at 0x08004A48 writes slot 2f + 1 + 0x190). The engine track must call begin after them, or show that they do not
  happen. A torn backup is copied back as is by the roll-back.
- **Aria's lock byte**: a cut inside any Aria slot write (Aria's own, or the kernel's copy) can leave a lock bit set
  in slot 0's first byte, as in vanilla (`m1-aria-track.md` 11.5 risk 1). The checkpoint's bytes otherwise stay the old
  or the new ones.
- **Fusion's other rows** (header copies, most-recent-file block) are written by Fusion's start-up and its own save as
  before; nothing of the checkpoint depends on them.
- The model assumes a real chip loses at most the byte being written at a power cut (ASSUMED, as in
  `m1-shared-save.md` 10).
- **A save hook that calls begin and then neither commit nor abort** (a broken hook, or a save path with an early
  exit): until the engine's next crossing exit the commit stays open; that exit's `kernel_save_clear_live` now rolls it
  back (section 16), and a power-on, death or Continue rolls it back too. Any other write of the engine's live slot
  while the commit is open would destroy the backup; the contract forbids it.

## 11. Changes to existing files and checks

- `src/kernel/handover.s`: the quiesce is a macro shared with the new entries; the id check accepts 0x7FFE (two
  instructions more before the sync, which absorbs them; the hand-over checks still pass frame for frame).
- `src/kernel/token.s`: the token check accepts 0x7FFE.
- `src/kernel/boot.s`: the front-end branch (power-on to the screen).
- `src/kernel/save.c`: record format 2, the API above, recovery, copies; `ksave_cold_boot` (D3 of test images)
  settles a pending commit and makes file 0 a new adventure.
- `tools/units.py`: the linker script discards `.debug*` sections, so a unit can link libgcc helpers (the binary of
  every existing unit is unchanged: VERIFIED by `cmp` of the default image before and after).
- `tools/emu_checks/_common.py`: `build_variant` defaults to `front_end=False` (the v0 selector), so every check that
  used a plain image still reaches the games' own titles; the kernel mutations of 9.3.
- `tools/emu_checks/save_directory.py`: the expected records carry the new fields (file 0 "adventure" after the cold
  boot of a test image). Its steps and proofs are otherwise unchanged.
- `tools/sram_trace.c`: a `mem` command (bus bytes to a file); `tools/sram_trace.py`: `Tracer.mem`, `Tracer.pixels`,
  the writer "kernel-copy" and its rule in `classify`.
- `Makefile`: `demo` and `demo-mars` build front-end images; `START` and `SELECTOR` variables.

## 12. Decisions made here, and what argues against the design

- **Check images default to the selector** (`_common.build_variant`), not to the screen. The alternative (every
  check without a cold-boot arrival on the screen) would have needed edits in the other tracks' checks to press
  through the screen. Cost: the plain images the older checks use are not what a player gets; the front-end checks
  cover that image.
- **D3 in test images resets file 0's checkpoint** (not only the live flags), so S4 holds there too. Today's checks
  read only `active` and `live`, which are as before.
- **New over an adventure asks first**, like Erase (the design only asked it for Erase): the adventure is lost either
  way.
- **The cursor starts on the active file** when it holds an adventure.
- **Begin/commit/abort** instead of one commit call: the second call is what makes the commit power-cut safe (S2 asked
  for the previous checkpoint to stay usable "as far as is practical"); it is optional for the engine tracks.
- **The backup lives in the saving engine's live slot**: no new rows; the reserved shared-block rows stay untouched.
- **Old directories read as empty**, not converted (they never held a checkpoint).
- **No warning on a chip with another game's saves** (section 7).
- S3 is built as written ("for each engine, the live copy is made equal to the committed copy or marked invalid").
  One consequence for the lead: Continue and death give back exactly the state each save holds, including the other
  hero's state as it was at the last crossing before the save (its live copy then), not at the save itself. INFERRED
  from the design; it is what "both heroes and both worlds together" means when only one hero is in play.
- Nothing argued against S1-S8 in the building. One point to watch for the engine tracks: S2 asks the saving engine's
  own save to write first; Fusion's `Sram_QuickSave` also writes its backup slot (the live slot) in stage 0, so its
  begin must come after stage 0 (section 10).

## 13. Contract for the engine tracks

Stable interface; names and formats here will not change without a note in this document.

1. **Include** `kernel.h` / `kernel.inc`. New: `kernel_save_commit_begin`, `kernel_save_commit`,
   `kernel_save_commit_abort`, `kernel_save_file_state` (Thumb C, AAPCS, like the save API: r0-r3, r12, lr
   clobbered; about 290 bytes of your stack at most, INFERRED from the disassembled frames; engine code, not an
   interrupt handler); `kernel_reset_entry`, `kernel_restore_entry` (ARM, never return; call through a register:
   `ldr r3, =kernel_reset_entry; bx r3`); `KERNEL_LOCAL_CONTINUE`, `KERNEL_FILE_*`; build defines `AOF_FRONT_END`,
   `AOF_START_ARRIVAL`, `AOF_LOCAL_CONTINUE`.
2. **Save point** (statue, station; F4 / A5 are yours): on the active file f (`kernel_save_active_file()`; your own
   file index must already be the active file, D5):
   `kernel_save_commit_begin(<engine>)` after the last store your save makes to anything but your committed copy and
   before the first store to it; your own save writes and verifies your committed copy (Fusion: main slot of file f;
   Aria: slot 2f); then `kernel_save_commit(<engine>)`, or `kernel_save_commit_abort(<engine>)` if your write failed. A commit you leave open is rolled back by your next
   crossing exit's `kernel_save_clear_live` (section 16), so a save point that does not end its commit is lost, not
   half-made.
   Do not write your live copy in between (it holds the backup). If your save cannot be split this way, call begin
   immediately before commit (no protection of your own write) and say so. The commit takes about a frame or two
   (Fusion's 4,608-byte slot, or Aria's 1,148; INFERRED from the store counts); keep the screen as your save leaves it.
3. **Entry hook**: take the token once, as today. Local 1..N: an arrival, as today. **Local `KERNEL_LOCAL_CONTINUE`**:
   load your committed copy of the active file the way your own file select continues a file (Fusion:
   `Sram_CheckLoadSaveFile` from the main slot; Aria: `SaveData_LoadSlotFromSram(2f)` and its file-select continue
   path), at the save's own position (the save room), set your file in use to the active file, and go straight into
   play with only black on screen before the room. Your live copy already equals it. **Nothing pending**:
   if `AOF_FRONT_END`, call `kernel_reset_entry()` and never show your own title; otherwise today's behaviour.
   Local 0 (test images): today's title.
4. **Death** (game over in either engine): after your own death sequence, with the screen black and no menu of your
   game shown, call `kernel_restore_entry()`. Do not reload anything yourself; do not show a "continue" prompt.
5. **Soft reset** (Fusion's chord, which stays inside Fusion today; Aria's reaches the kernel through the BIOS):
   `kernel_reset_entry()`. Also any route into your own title, file select, game-over menu or ending that nobody
   closed: send it to `kernel_reset_entry()` (backstop, architecture 4.5).
6. **Crossings**: unchanged (live copies only; a crossing does not save).
7. **Do not** write the directory, the other engine's rows or your slots outside your own save and your live-copy
   exit; do not call `kernel_save_invalidate_file` from a native file select any more once your file select is
   unreachable (it stays harmless).
8. **Checks**: build front-end variants with `frontend_common.image(name, probe=False)` or `C.build_variant(...,
   front_end=True)` (the default of `build_variant` is the selector); `frontend_common` has helpers for the screen
   (state, text, keys) and the token. `save-checkpoint` shows how to replay a window and judge it with
   `savelayout.checkpoint`. Your own save point and death should get the same proofs on the real hooks.
9. **The endings** are out of scope and unchanged: Fusion's ending and credits run to Fusion's own title, Aria's to
   its own title (INFERRED, not run); route them to `kernel_reset_entry()` when you touch them.

## 14. What other documents should now say (not this stage's files)

- **README.md**: the demo powers on to the kernel's new/continue screen (two files, New, Continue, Erase); New starts
  in Sector 1's tube room; the kernel can make and restore one checkpoint for both worlds, but no save point, death or
  soft reset calls it yet; `make test` counts and duration (section 9.4).
- **CLAUDE.md** ("Build and test"): the `make test` counts; check images default to the v0 selector
  (`front_end=True` for the screen); `frontend-*` and `save-checkpoint` are the front end's checks; `make combined
  SELECTOR=1` and `START=`.
- **architecture.md 4.2**: as built, the kernel restores live := committed for both engines and enters the engine the
  checkpoint names with the entry kind "continue" (0x7FFE); the death hook is `kernel_restore_entry`; the card is not
  built; there is no shared block yet (the checkpoint is the two games' slots and the record).
- **architecture.md 4.5**: item 1 as built: no seed hash or build version on the screen yet; Erase resets the record
  only; New writes no shared block; Continue enters through the hand-over with entry 0x7FFE. Item 2: the reset entry
  is `kernel_reset_entry` (quiesce as the hand-over; no RegisterRamReset). AD-11 and AD-45 hold as decided.
- **m1-crossing-prototype.md A.1-A.2**: power-on shows the screen; New gives the tube room; the "new adventure at
  every power-on" warning applies only to test images with a cold-boot arrival.

## 15. Reproduce

```sh
make test                                                          # everything
python3 tools/test_emu.py frontend-screen frontend-menu save-checkpoint save-directory
AOF_TEST_MUTATE=k-begin-off python3 tools/test_emu.py --out build/mut-begin save-checkpoint   # watch it fail
make demo                                                          # SHA-1 = image_sha1 of adventure (section 17)
make combined SELECTOR=1 OUT=build/<x>                             # an image with the v0 selector
```

## 16. Independent verification (2026-11-11)

A second agent rebuilt and re-ran everything the author reported, read the new kernel code and tried to break it.
Everything below was run in mGBA 0.10.5 (HLE BIOS) only.

**Confirmed as reported.** `make test` from the author's tree: 93 unit tests OK, 47/47 checks PASS, 3 min 39 s.
`make demo` SHA-1 `a173ddddc15aa0bb491650ce6fe9a9311dfb54cd`, equal to `frontend-screen`'s `image_sha1` (before the
repair below changed the kernel). The commit, recovery and restore code matches section 3 and 4; every caller of
`ksave_continue` and `ksave_new` runs `ksave_recover` first (`kfront_main`), so clearing `pending` there never drops an
unfinished commit of the other file. Stack: the deepest chain (commit -> recovery -> copy -> read) is 280 bytes plus
the 4 of `WAIT_SRAM`, read from the disassembled frames (INFERRED, as the author said). The BIOS Halt in
`kfront_wait_vblank` uses r2 after the call; the BIOS SWI dispatcher saves and restores r2 (ASSUMED from the known
BIOS code, not run on hardware). No absolute path, ROM byte or Xanthus label in the new files; the test unit's patch
sites carry one guard that applies to both Fusion bases, as `patchspec.py` allows.

**States the checks did not reach, now covered** (`save-checkpoint`, both bases): a commit in Aria with a backup
(window F; Aria's slot 0, whose first byte is Aria's lock byte, rolled back by a real cut inside Aria's own write);
the second file (G1-G3: New on FILE 2, commits in both engines, a death; Fusion 0x2600/0x3800 and Aria slots 2/3 with
lock bits 2/3) with the first file's checkpoint unchanged throughout; a power cut at every store of a recovery; an Aria
soft reset reaching the screen (H). A new mutation, `k-file2-into-file1`, shows the second-file assertions can fail.

**Repaired.** An open commit (begin without commit or abort) left the saving engine's backup in its live slot with
`pending` set. The engine's next crossing exit writes that live slot; a later recovery then copied the exit's state
into the committed copy, so the checkpoint became a mixture without any power cut. Measured before the repair (G2x):
the G3 restore changed Aria's committed copy of file 2. `set_live` (`kernel_save_clear_live`, which both crossing
exits call before they write their live copy) now runs the recovery first when a roll-back of that engine is pending.
VERIFIED: G2x passes, and fails with the repair disabled.

**What still does not hold for a player** (all for stages 2-3, unchanged by this stage): L4 is not met in the demo
yet. Fusion's soft reset reaches Fusion's own title and file select, where Fusion's own erase or new-file would write
Fusion's slots behind the kernel's record (a committed copy changed without the directory knowing); a death in either
game reaches its own game-over menu; a statue or station save writes only that game's own file. Continue on a file
with a checkpoint cannot happen in the demo (no engine commits), and if it did, today's entry hooks would show the
game's own title for 0x7FFE.

## 17. Integration: the whole adventure (stage 3 of 4, 2026-11-11)

Stage 3 joined the kernel's checkpoints (this document, sections 1-16) with the Fusion track's station save, death,
soft reset and Continue (`m1-fusion-track.md` section 15) and the Aria track's statue save, death, soft reset,
Continue and SLEEP refusal (`m1-aria-track.md` section 12), on the image the lead plays. Everything ran in mGBA 0.10.5
with its HLE BIOS (the save-chip tracer). **Nothing has run on hardware.**

### 17.1 Results in one page

1. **The two tracks did not break each other.** `make clean` then `make test` with every unit applied, before any
   change of this stage: 93 unit tests OK, 52 emulator checks PASS, 4 min 37 s. VERIFIED.
2. **The demo has a save point now.** No castle statue can be reached on foot from `03-23` by a new Soma, and no
   Fusion station from the tube room (17.2). (Since stage 4 these links are `crossings/links-statue-loop.json`, kept
   for the `adventure` checks; the demo's own links are at the worlds' boundaries, `m4-demo-world.md`.) The demo's data
   was changed, not the engines: `crossings/links-demo.json`
   links `03-23`'s left door to a new arrival `03-20` beside the Dance Hall save room `03-21`, and the save room's door
   back to Samus's tube room. Only the demo images use it (`make demo`, `make demo-mars`, `--links`); every other image
   and check keeps the lead's pair alone. VERIFIED (`adventure`).
3. **The whole adventure runs as one check on the demo image, byte for byte** (`adventure`; `adventure-mars` on the
   MARS demo): power-on to the screen; New on FILE 1; Samus in the tube room; her state changed; the crossing; Soma's
   state changed (pokes and the red soul's MP); the walk to the statue and Aria's own save; both changed again (both
   crossed and came back); death as Soma: both heroes exactly as of the save; Fusion's soft reset: the screen;
   Continue: as of the save again; a second save; power off and on on the same chip: Continue: as of the second save;
   a second adventure on FILE 2 (New, save, death) that never disturbs FILE 1; Erase FILE 2 with FILE 1 intact and
   continuable. Both pass. VERIFIED.
4. **Every frame is judged** (17.3): no title, logo, file select, intro, erase menu, game-over screen, ending, credits
   or demo of either game is ever shown; each game's game over is black and draws nothing; every crossing is black
   only and within 60 frames (the longest 30); every death, Continue and New shows only black between the trigger and
   the room. VERIFIED (4,000-odd frames per run, every one judged).
5. **The checkpoint is never touched by a crossing, a death, a soft reset or a Continue,** and a save changes it only
   from the old one to the new one, store by store; FILE 1's checkpoint never changes while FILE 2 is played or erased;
   every store is owned; the kernel's copies land exactly where each step copies to. VERIFIED (every window replayed).
6. **Power cuts** (17.5): a cut in the middle of Aria's own write of a save, or after its last store and before the
   kernel's record, leaves the save before it; a cut in the kernel's roll-forward of Samus's slot leaves the new save;
   a cut in the middle of a death's restore loses nothing. In each case the screen says which save it is and Continue
   brings back exactly that save. VERIFIED (four real power-ons over cut chips).
7. **The mirror on the station side** works with the Fusion track's test data (`adventure-station`): a station save
   records both heroes, a death as Samus continues on the pad as of the save with Soma as of the save, Aria's soft
   reset reaches the screen (SAVED AT A STATION), Continue and a power cycle bring Samus back on the pad. **The demo's
   station side has no save point a player can reach.** VERIFIED (with a test-only teleport to the save room).
8. **Every new check was broken on purpose and failed** (17.6).
9. `make test` from `make clean` after this stage: 93 unit tests OK, **55 emulator checks PASS**, 5 min 4 s. VERIFIED.

### 17.2 Reaching a save point in the demo

**Castle.** Aria's save rooms (DS `rom-facts.json` "saveRooms", read here) nearest to `03-23` by doors are the Dance
Hall's `03-21` (through `03-13`, `03-25`, `03-20`) and `03-22`, then Inner Quarters `04-20` (through `04-03`, which is
the crossing's door) and Castle Corridor `00-14` (door search over the ROM's door records, `tools/aria_doors.py`).
Walking: Soma walks LEFT from `03-23` into `03-13` and stops at room x 552 (camera 432, screen x 120); from the west
end of `03-13` he stops at room x 471. Holding LEFT for 1,000 frames, jumping (he reaches screen y 68 from 143),
attacking and sliding attempts do not pass. VERIFIED (emulator, scratch scripts on the demo image, screenshots looked
at: no wall is drawn there). `03-13`'s top door (screen 4, above the room) is out of a level-1 jump's reach, and its
room `03-16` is a dead end. So `03-23` and the east end of `03-13` are an island reached in vanilla only through
`04-03`. Also, `03-13`'s enemies took a level-1 Soma from 164 HP to 11 in about 13 s (once, scratch run). INFERRED:
this is vanilla Aria's map (the obstacle's cause was not identified); the demo's Soma cannot reach any statue.

**Station.** No Fusion save station is reachable on foot from the tube room on either base (`m1-fusion-track.md`
15.4 and section 8; `m1-mars-base.md` section 9). The door path from room 49 to the nearest save room 19 runs through
room 20, whose way on is a ledge, and eleven more rooms (`tools/fusion_doors.py` tables, door search here).

**The change (data only).** `crossings/aria.json` gains arrival `dance-hall-03-20` (0x8003; right edge of `03-20` as
through `03-21` door 0; screen (236,111), camera (0,48), current sector/room (3,20), facing left: measured on a
vanilla door entry in the emulator) and two exits, `dance-hall-03-23-west` (`03-23` door 0) and `save-room-03-21`
(`03-21` door 0). They are linked only in `crossings/links-demo.json`; unlinked exits keep their vanilla doors, so
images built with `crossings/links.json` behave as before (`aria-unlisted-door` still walks `03-23` door 0 into
`03-13`; the crossing round trips still use it as their ordinary door). New build option `--links FILE`
(`build_combined.py`, `crossings.py`; `make combined LINKS=`), used by `make demo` and `make demo-mars`. The demo
differs from the default front-end image (`frontend-screen`'s) in exactly 4 bytes: the two demo exits' targets in the
Aria unit's exit table (image 0x090105C8-0x090105D1; `cmp -l`, VERIFIED).

Alternatives considered: (a) put the links in `crossings/links.json` for every image: every check that walks `03-23`
door 0 as an ordinary door (`crossing-roundtrip-*`, `crossing-progress`, `mars-roundtrip`, `mars-progress`,
`aria-unlisted-door`) would have to change; (b) move the lead's pair to the save room: changes the lead's example and
nearly every crossing check; (c) a start arrival in the castle or the station save room: neither reaches both a save
point and the crossing on foot.

### 17.3 The checks (`tools/emu_checks/adventure_play.py`)

| Check | Image | Sessions | Time |
|---|---|---|---|
| `adventure` | the demo (`make demo`, byte for byte) | P1 play, P2 power-on, P3 four power-ons over cut chips | about 10 s |
| `adventure-mars` | the MARS demo (`make demo-mars`, byte for byte) | P1, P2 | about 8 s |
| `adventure-station` | the demo plus the `front-probe` test unit (its hand-over is a teleport to arrival 0x0003) | M1 play, M2 power-on | about 5 s |

The steps are in the module's docstring. How each frame is judged: the tracer gained a `frames` command (17.7) that
runs any number of frames in one round trip and returns, per frame, the number of non-black and white pixels and
twelve RAM words. Every frame the checks emulate goes through it (the summary's `frames_judged` equals `frames`).
Which program runs is read from the IRQ vector at 0x03007FFC (Fusion installs 0x03000BE8, Aria 0x03003CD0, and
0x088000FC during its start-up; VERIFIED by reading it through a power-on, New and a crossing) or the screen's state
magic. A lit frame while Fusion runs in its title, erase-menu, file-select/intro, ending, credits, demo or debug mode
fails, as does a lit game-over frame after its first (the first is the end of Fusion's own white death fade); a lit
frame while Aria runs in its logo, title, file select, intro or licence mode fails, and Aria's game over fails when
lit or past stage 0 (GAME OVER drawn). Windows (from the key press or the death to the room): from the first black
frame on, every frame is black until the first lit frame after the hand-over, which must be the target engine in play;
a crossing may show at most 60 black frames; the screen must not appear after the hand-over.

Heroes are compared as follows. Soma: his whole slot state in EWRAM (both pieces) against the committed slot on the
chip, play time and position fields aside, plus his room and screen position against the statue's (121,143) in
`03-21`. Samus: `fusion_save.snapshot` (everything Fusion's save holds, minus what an arrival sets) taken one frame
after her exit before the save, against the same taken at her next arrival after the death and after Continue: equal.

### 17.4 Measurements (frames at 59.73 fps; vanilla demo, `adventure` summary; `adventure-mars` gave the same numbers)

| What | Black frames | Trigger to first lit frame |
|---|---|---|
| New (A on NEW) to the tube room | 20 | 21 |
| Tube → `03-23` | 30 (29 on later crossings) | |
| `03-23` west door → `03-20` (Aria → Aria hand-over) | 28 | |
| Save room door → tube room | 16 | |
| Soma's death: game over (mode 5) to the statue room | 29 | 30 |
| Continue (A on CONTINUE) to the statue room | 28 | 29 |
| Fusion's soft-reset chord to the screen | 0 (the second frame after the chord is the screen) | 2 |

The same crossings on FILE 2 and after Continue gave the same counts. Station side (`adventure-station`): a death as
Samus, Fusion's game over to the save room, 17 black frames; Continue to the save room 17. The statue save itself is
Aria's own (its prompts take a few seconds); the commit and the kernel's copies add no lag
frame (`m1-aria-track.md` 12.9).

### 17.5 Power cuts (`adventure` P3)

Each cut is a power-on over the chip P1 left at a chosen store (the stores before it and the store itself done: a
byte is either old or new), found in P1's trace by writer and offset; the result is compared with
`savelayout.checkpoint` of the cut chip (the recovery's model).

| Cut | Store | Pending at the cut | The screen says | Continue gives | Recovery as modelled |
|---|---|---|---|---|---|
| In the middle of Aria's own write of the second save | 1,853 of 7,164 | roll-back (Aria) | SAVED IN THE CASTLE, SAVES 1 | the first save (Soma's gold mark 1, at the statue, whole slot equal) | yes, byte for byte |
| After Aria's last store, before the kernel's record write | 2,427 of 7,164 | roll-back (Aria) | SAVED IN THE CASTLE, SAVES 1 | the first save | yes |
| In the middle of the kernel's roll-forward of Samus's slot | 4,796 of 7,164 | roll-forward | SAVED IN THE CASTLE, SAVES 2 | the second save (gold mark 3) | yes |
| In the middle of a death's restore copies | 2,943 of 5,886 | none | SAVED IN THE CASTLE, SAVES 1 | the first save | yes (a restore never touches the checkpoint) |

What remains (section 10, unchanged): a cut inside an Aria slot write may leave a lock bit set in slot 0's first byte
(as vanilla); the model assumes a cut loses at most the byte being written (ASSUMED for real chips); the endings'
saves are not journaled.

### 17.6 Mutations (each run with its own `--out`; VERIFIED to fail)

| Mutation | Check | Result |
|---|---|---|
| `a-gameover-off` (new: Aria's mode-5 word back to vanilla) | adventure | FAIL, 17 problems: per-frame "Aria's GAME OVER drawn", the death never reaches the kernel |
| `f-softreset-off` | adventure | FAIL: the chord does not reach the screen within 200 frames (Fusion's title backstop still keeps its title black) |
| `f-softreset-off,f-title-off` (new: the title word too) | adventure | FAIL, 23 problems: per-frame "Fusion's title shown" |
| `k-copy-off` | adventure | FAIL, 17 problems: Fusion's committed copy is not Samus's live copy, Samus after the death not as of the save |
| `k-recover-off` | adventure | FAIL, 3 problems: the three cuts inside the save are not recovered as modelled |
| `check:adventure-default-links` | adventure | FAIL, 55 problems: the west door is an ordinary door into `03-13`, no statue |
| `check:adventure-budget-10` | adventure | FAIL, 10 problems: every crossing over a 10-frame budget |
| `f-death-off` | adventure-station | FAIL, 6 problems: per-frame "Fusion's game-over screen shown", no restore |

### 17.7 Changes made in this stage

- `crossings/aria.json`: arrival `dance-hall-03-20`, exits `dance-hall-03-23-west`, `save-room-03-21` (appended; ids
  0x8001-0x8002 unchanged). `crossings/links-demo.json` (new). `crossings/README.md`.
- `tools/crossings.py`: `load(links=)`, `generate(links=)`, `check [LINKS_FILE]`. `tools/build_combined.py`: `--links`,
  `links=` in `build()`, `combined.json` "links"; its "limitations" text no longer says the engines do not call the
  checkpoints. `Makefile`: `LINKS=`, the demos use `crossings/links-demo.json`.
- `tools/sram_trace.c` / `.py`: the `frames` command and `Tracer.frames()` (additive; no other command changed).
- `tools/emu_checks/adventure_play.py` (new): `adventure`, `adventure-mars`, `adventure-station` and the mutations
  `a-gameover-off`, `f-title-off`.
- Documents: `m1-crossing-prototype.md` part A (the play guide), this section, `m1-shared-save.md` section 19,
  `tools/README.md`.
- Nothing in `src/` changed. No patch site was added or moved.

### 17.8 What was not run, and limits

- **Hardware**: nothing. Real BIOS, real save chips, flashcarts: all ASSUMED as in sections 7 and 10.
- **Real deaths**: both deaths are each engine's own death sequence entered the way its player death enters it (Aria
  sub-mode 2, Fusion energy 0), not an enemy hit (the Aria track ran one real hit by hand, `m1-aria-track.md` 12.3).
- **Station side in the demo**: no reachable station; the mirror uses a test-only teleport. On MARS the mirror was not
  run (`fusion-checkpoint-mars` covers the station save, death, soft reset and Continue there).
- **Not run**: the endings and credits of either game; a death in a boss fight, as Julius, or in the Chaotic Realm;
  Fusion's ship save; a soft reset held through a crossing; the screen with an original game's save on the chip; a
  Continue whose committed copy fails to load; FILE 2 erased while it is the active file and then FILE 1 played on;
  long play (only the rooms named here). The west part of the Dance Hall beyond `03-20` was not explored.
- **Odd but as designed**: holding LEFT through the tube carries Soma across `03-23` into the west door; leaving the
  save room always crosses to Samus; after a statue save the other hero is restored as of his or her last crossing
  before it (S3; section 12).
- **A resumed Fusion arrival is a file load**: an arrival into a room with a save pad finds the pad lowered, as after
  loading a save there; it rises 120 frames after Samus is off it (mf `SavePlatformIdleAfterPrompt`; VERIFIED here:
  without the wait `adventure-station` failed to get onto the pad). Harmless now (arrival 0x0003 is test data); worth
  knowing for any future arrival point in a save room.
- **`make test` time**: 5 min 4 s, at the lead's five-minute limit (the new checks add about 25 s). Not left out: the
  power cuts run only on vanilla; the station mirror only on vanilla.

### 17.9 Decisions for the lead

1. **The demo's links** (17.2). Alternative: put them in `crossings/links.json` and rework the crossing checks' ordinary
   door (cost: five checks of three owners change; the Dance Hall's `03-13` disappears from every image). Or another
   route to a statue (a room edit opening `03-13`, approved budget; cost: an engine-side room edit).
2. **Where the demo's save room leads**: back to Samus (the only way out). Alternative: back to `03-23` (cost: one more
   arrival record; the castle side then has no exit to the station except `03-23` door 1, as before).
3. **No reachable station in the demo**: left as it is (the mirror uses test data). Alternative: a start arrival in
   the station save room (cost: the new adventure would begin far from the tube, with no way back to it on foot).
4. **The power-cut check runs on vanilla only** (time budget).

Nothing in the integration argued against S1-S8 or L1-L4.

### 17.10 What other documents should now say (not this stage's files)

- **README.md** (status): the demo powers on to the kernel's new/continue screen (two files); New starts with Samus in
  the tube room; the tube leads to the Dance Hall; in the demo `03-23`'s left door leads beside the Dance Hall save
  room; a statue save records both heroes; a death, a soft reset and Continue return to it, also after a power cycle;
  a crossing never saves; no station is reachable in the demo; `make test`: 93 unit tests, 55 emulator checks, about
  five minutes; how to play: `docs/design/m1-crossing-prototype.md` part A.
- **CLAUDE.md** ("Build and test"): `make test  # 93 unit tests, rebuild, then 55 emulator checks (~5 min)`; the
  adventure checks (`adventure`, `adventure-mars`, `adventure-station`) test the demo; `make demo` uses
  `crossings/links-demo.json`; `make combined LINKS=`; `Tracer.frames()` for per-frame checks.
- **architecture.md 4.5**: as built: Fusion's soft reset, death, title, erase menu and file select and Aria's death,
  game over, title and file select are routed to the kernel on front-end images; Aria's SLEEP is refused; the
  endings are not routed. **4.2**: the commit points are F4 and A5 as built; deaths go to `kernel_restore_entry` with
  no card. **AD-11, AD-45** hold.
- **m1-mars-base.md section 10**: `make demo-mars` now uses the demo's links (the statue walk); `adventure-mars`
  passes.

## 18. Independent verification of the integration (stage 4 of 4, 2026-11-11)

A second agent rebuilt everything from `make clean`, re-ran every command the integration reported, read the new
code and the disassembly of the built demo, broke it on purpose and played both demos in short scratch sessions of the
save-chip tracer (mGBA 0.10.5, HLE BIOS; scripts and screenshots kept outside the repository). **Nothing ran on
hardware.**

**Confirmed as reported.** `make clean && make test`: 93 unit tests OK, 55/55 emulator checks PASS, 5 min 3 s.
`make demo` / `make demo-mars` gave the SHA-1s of section 17 and were byte-identical to the `adventure` /
`adventure-mars` images. `make guards` and `crossings.py check crossings/links-demo.json`: ok. No absolute path, ROM
byte or Xanthus-only label in the changed or new files (grep; every Aria name used is in cvaos). The patched words
(Aria 0x08000524, 0x08000528, 0x0800052C, 0x08000538; Fusion 0x08000278, 0x08000280, 0x08000290, 0x08000294,
0x08000298) hold even Thumb addresses of the hook labels, as the `mov pc, r0` dispatchers need; the hooks reach the
kernel's ARM entries with `bx r3` on even addresses. VERIFIED (read in the built image and `objdump` of the units).

**Deliberate breakage, re-run here.** `a-gameover-off` on `adventure`: FAIL, 17 problems (no hand-over at the death,
Soma not as of the save). A source change of this verifier's own (the statue save calls `kernel_save_commit_abort`
instead of `kernel_save_commit`; restored afterwards, `cmp` equal): FAIL, 45 problems (no checkpoint, the death
starts a new adventure). VERIFIED.

**Played by hand** (vanilla demo unless named; frames at 59.73 fps). VERIFIED in the emulator:

| What | Seen |
|---|---|
| Power-on | frame 1: mGBA's white rows 0-126 (before any cartridge code), frames 2-3 black, frame 4 the screen; readable, nothing garbled; the same with L+R held; no store at power-on over a saved chip |
| Menus | FILE 1 / FILE 2, B back at each level, Erase asks with NO first, NO returns, YES erases, "FILE 2 ERASED" |
| New to Samus moving | 29 frames (20 of them black) |
| Crossings, both demos | tube to `03-23` 30 black frames (29 the second time), `03-23` door 1 to the tube 16; MARS identical |
| Aria pause menu | SOULSET, EQUIP, ITEM USE, ABILITY, CONFIG (button set-up only), ENEMY: no route out of play; SLEEP: "It is not possible to pause at this time" |
| Fusion pause screen | map pages (L, R), Sleep Mode (L or SELECT): yes, SELECT+L+R wakes, START back to play |
| Statue save by hand | UP and Aria's own prompts; the record then: castle, both engines committed, SAVES 1 |
| A real death | Soma at 1 HP walked west from `03-20` into `03-06` and was killed by an enemy: Aria's own death sequence (246 frames to game mode 5), then 39 black frames, Soma controllable at the statue 38 frames after mode 5; his gold and Samus's missiles (both changed after the save, Samus's in a later crossing) were back to their values at the save |
| Continue after a power cycle | screen on frame 4 (SAVED IN THE CASTLE, SAVES 1), A on CONTINUE to Soma controllable 38 frames (28 black) |
| Soft resets | Fusion's chord: the screen on the 2nd frame, black in between. Aria's chord (A+B+SELECT, then START): the screen within 3-5 frames, held 8 or 300 frames: the held keys do nothing on the screen until released. All four keys in the same frame opens Aria's map (SELECT) and does not reset (INFERRED vanilla behaviour) |
| Chord through a crossing | pressed after Fusion's exit trigger: Fusion's soft reset, the screen, black only; held into the arrival in Fusion from the save room: Fusion resets during its start-up, the screen, black only |
| FILE 2 | New on FILE 2, Fusion's soft reset, Erase FILE 2 while it is the active file, then Continue FILE 1: Soma as of FILE 1's save |
| MARS warp to start (MARS demo, pause, L, Yes) | MARS's own reload into Main Deck room 0 (the docking bay), energy 99; no front end of either game, the record unchanged (section 17 and `m1-mars-base.md` 10 describe what it does to the worlds) |

**Repaired.** The confirmation line "ITS ADVENTURE WILL BE LOST." is 27 characters from column 4, so the full stop
fell on column 30, outside the 30-column screen, and was cut. Now "ITS ADVENTURE WILL BE LOST" (`front.c`); no check
reads that text. Kernel 9,148 bytes. After it: `make test` 93 unit tests OK and 55/55 PASS (5 min 4 s); `make demo`
SHA-1 `c10834844cb7a9fd5bce4ed77a853194be180db5` and `make demo-mars` `9c66691ca53ffd4a76e78f66639ab63dba9f8141`,
byte-identical to the `adventure` and `adventure-mars` images. VERIFIED.

**Not found:** a route to either game's title, logo, file select, erase menu or game-over menu; a checkpoint changed
by a crossing, a death, a soft reset or a Continue; one file's play changing the other's checkpoint. Not run here (as
in 17.8): real hardware, the endings, a real Fusion death by an enemy, deaths in boss fights, a chip with an original
game's save, a Continue whose committed copy fails to load (the engines then send the player to the screen; Continue
on that file would do the same again, with no loss but no way on), the station side of the demo (none reachable).
