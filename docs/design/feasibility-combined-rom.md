# Feasibility study: one ROM holding both games, and the switch between them

Study key: `combined-rom`. Date: 2026-11-10. Author: bootstrap engineering agent.
Inputs: research reports 00, 06, 13, 11, 12, 01-03 (`docs/research/`), the lead directives
(`docs/design/00-lead-directives.md`, which outrank this study), and the experiments listed under "Experiments run".

Tags: **VERIFIED** = measured this session or read at the cited source. **INFERRED** = reasoned from verified facts.
**ASSUMED** = not checked. Addresses are GBA bus addresses. "DS" = `<diamondsoul>` (read-only).
"Oracle" = fusecv's pointer-site list in DS (`research/fuse-data/addrlist-b.txt`). It was used only as a local
measurement oracle, read in place. Images built from it were written outside the project tree and deleted after the run.
This document reports only aggregate counts derived from it, never site addresses.

---

## Verdict and recommendation

**Feasible, with one major risk: a licence-clean, exact relocation list for Aria.**

1. **Layout.** Use a **32 MiB** image:
   - **Fusion stays at 0x08000000**, with MARS applied in place. Every MARS fixed address stays valid.
   - **Aria moves by +0x00800000 to 0x08800000.**
   - **0x09000000-0x09FFFFFF** holds new code and assets: the shared kernel, Samus-in-Aria and Soma-in-Fusion.
   - Neither engine can reach new code with a direct Thumb BL. All entry goes through `ldr/bx` veneers, as diamondsoul already does.
2. **Relocating Aria works mechanically.**
   - Aria moved to 0x08800000 and to 0x09000000 with an exact pointer list boots and plays the scripted route **bit-identically to vanilla**. That means the same frame at every step, 0 divergent RAM words, and 0 differing bytes of VRAM, palette or OAM. (VERIFIED, experiments E3 and E4.)
   - Only absolute pointers need fixing. **Unaligned pointer sites matter**: the aligned-only list diverges (E5).
   - Every list this project can produce today **fails**:
     - The scanner's F1 and F3 filters hang at new-game start.
     - "All aligned candidates" runs, but corrupts the graphics.
     - An oracle-free fix-up loop driven by RAM evidence plateaus after 3 rounds.
3. **Getting an exact list without shipping fusecv's data.** Do two things in parallel:
   - **(a) Ask fusecv now** for redistribution rights to the pointer list, or for a patcher that embeds it. This is cheap and decisive.
   - **(b) Build our own list** from four sources, plus differential emulation against vanilla:
     - cvaos for the code side (literal pools are explicit in the decomp);
     - DSVEdit's documented data formats (MIT) for the structured data;
     - the scanner for the remainder;
     - a new **poison-window read trace** in a forked runner, to catch misses.

   Use the oracle only to report recall and precision counts. The Double Pack diff is a long shot.
4. **Do not move Fusion.** Its decomp is not shiftable. It has no pointer list (about 45-54k sites estimated, no oracle). MARS is pinned to 0x08000000.
5. **The switch is a warm boot into the other game's own crt0, hidden inside a door fade.**
   - **Sequence:** the outgoing game writes its resume state and the handoff record to SRAM, then quiesces IRQ, DMA, timers and sound, calls `RegisterRamReset`, and jumps to the target crt0. A hook in the target's init skips the logo and title, loads its resume state, and spawns at the door.
   - **Estimated time:** 0.4-0.9 s. That fits the lead's "one second door transition" with no title, logo or prompt.
   - **Measured so far:** only Aria's in-engine room change, at about 10 frames (VERIFIED). The rest is INFERRED.
6. **Save.**
   - One 32 KiB SRAM. Fusion's header and miscellaneous region stay where they are. The rest becomes **2 adventure files**. Each file holds a *committed* copy (written at save rooms) and a *live* copy (written at every crossing) of:
     - Fusion's 0x1200 save (which also holds Samus's state);
     - Aria's 0x47C save (which also holds Soma's state);
     - a 0x100 shared block (active character and world, cross-game flags, handoff record).
   - **Death reloads the committed copy of both worlds together**, so neither world rolls back alone.
   - **Must patch (VERIFIED):** Aria's boot zero-fills all 32 KiB when its magic is missing.
7. **Plan B (emulator-side two-ROM switching)** is the fallback only if the Aria list cannot be made exact on all content, or if 32 MiB images fail on the lead's target hardware.

---

## 1. Layout

### 1.1 Which game stays at 0x08000000

| Factor | Fusion at 0x08000000, Aria moves | Aria at 0x08000000, Fusion moves |
|---|---|---|
| Pointer list | Exists for Aria (oracle, 36,384 sites) but not licensed for us. The scanner reaches 99.98% aligned recall with 10,783 false positives (E6) | None for Fusion. Estimated 45.9k-53.6k aligned sites plus unknown unaligned ones (report 13, INFERRED). No oracle exists to measure against |
| Decomp help | cvaos (MIT): code side explicit, data is `.incbin` (section 2.4, VERIFIED) | mf (MIT): 91% of functions, 85% of data, README says "not shiftable" (VERIFIED by report 00) |
| Randomizer patch | MARS (GPL-3.0) keeps every fixed address: `.org` hooks, `PatcherFreeSpace` 0x087D0000, `ReservedPatcherAddrs` 0x087FF000 (VERIFIED via report 07) | MARS breaks: every `.org` and reserved pointer would need translating |
| diamondsoul knowledge | All Aria addresses shift by one constant (+0x800000) | Unchanged |
| Spike evidence | Moving Aria is proven with an exact list (E3, E4) | Not testable without a list |

**Decision: Fusion stays, Aria moves.** (INFERRED from the VERIFIED rows.)

### 1.2 16 MiB or 32 MiB

| | 16 MiB | 32 MiB |
|---|---|---|
| Free space | Aria tail 0x08E511E8-0x08FFFFFF (1,764,888 B). The Fusion tail 0x0879ECC8-0x087CFFFF (201,528 B) is shared with MARS's autoregions. **About 2.0 MiB in total** (VERIFIED arithmetic, report 13) | The above plus 16 MiB at 0x09000000 |
| Needs | Two foreign player engines, Samus tiles and Soma tiles. Soma alone streams from about 300 KiB of tile pages (report 00). Sound effects ported across. Randomizer tables | Fits easily |
| Compatibility | Everything that runs the Double Pack (a 16 MiB retail cart) | The GBA ROM window is 32 MiB, and mGBA handles it (the runner booted a 32 MiB image, E4). EZ-Flash Omega supports 32 MiB (LIKELY, report 06). EverDrive X5 support is not stated. MiSTer needs a 64 MB+ SDRAM module. Analogue Pocket is untested |

**Recommendation: 32 MiB.** Fall back to 16 MiB only if the lead's target hardware rules 32 MiB out (lead decision D2).

### 1.3 Address map (recommended)

| Range | Content | Notes |
|---|---|---|
| 0x08000000-0x080000BF | Combined header: Fusion's logo, new title and game code, recomputed complement | Word 0 = ARM `b 0x09000000` (boot selector; `b` reaches ±32 MiB) |
| 0x080000C0-0x0879ECC7 | Fusion with MARS applied in place | MARS runs on the 8 MiB Fusion first (it checks the ROM size), then the image is assembled |
| 0x0879ECC8-0x087CFFFF | MARS EOF free region (its autoregions) | Leave it to MARS |
| 0x087D0000-0x087FFFFF | MARS `PatcherFreeSpace` / `CreditsMusicSpace` / `FutureReservedSpace` / `ReservedPatcherAddrs` 0x087FF000 | Unchanged |
| 0x08800000-0x08E511E7 | Aria, relocated by +0x800000 (vanilla data end 0x086511E8 → 0x08E511E8) | Aria's header copy at 0x08800000 is inert data |
| 0x08E511E8-0x08FFFFFF | Aria-side free space (1,764,888 B) | Our Aria randomizer tables and hooks. Fuse's fixed-address layout does **not** apply here |
| 0x09000000-0x0900FFFF | Shared kernel: boot selector, switch stub, SRAM driver (copied to IWRAM to run), handoff code, veneers | |
| 0x09010000-0x097FFFFF | Samus-in-Aria engine and assets | |
| 0x09800000-0x09FFFEFF | Soma-in-Fusion engine and assets | Keep the last 256 B clear: 32 MiB EEPROM carts map the top 256 bytes (irrelevant for SRAM, kept as a habit) |

**BL reach (±4 MiB, INFERRED by arithmetic):**
- Aria code 0x088000C0-0x088E0334 reaches [0x084E0334, 0x08C000C0]. Inside that window only MARS's region 0x0879ECC8-0x087CFFFF is free.
- Fusion code 0x080000C0-~0x080A54C4 reaches up to 0x084A54C4. Inside that window only MARS's reclaimed 0x080F9A28 (+0x20318) is free, and MARS uses it.
- So **every call from vanilla code into new code is an 8-byte `ldr rX,=target|1 ; bx rX` stub or a hijacked function pointer.** This is the diamondsoul convention (report 12, VERIFIED).
- New code is compiled with long calls (`-mlong-calls`) for calls back into vanilla.

**Variant B, for the record:**
- Layout: Fusion at 0x08000000, new code at 0x08800000, Aria at 0x09000000.
- Gain: [0x08CE0334, 0x08FFFFFF] (3.2 MiB) becomes BL-reachable from all Aria code.
- Cost: Aria's pointers change top byte to 0x09.
- Evidence: Aria at 0x09000000 also ran bit-identically over the scripted route (E4, VERIFIED). But 6 `lsr #24; cmp #8` sites in Aria's first MiB are unreviewed (report 13).
- Recommendation: start with layout A. The relocation tools take the delta as a parameter, so switching costs a rebuild (decision D3).

**Top-byte risk for new assets (INFERRED):** assets at 0x09xxxxxx that are handed to *vanilla* loaders could trip an address-range check. Report 13 lists 6 candidate sites in Aria and 11 in Fusion. Review them in spike S2. Until then, keep assets that vanilla loaders consume inside each game's own 0x08 tail.

### 1.4 Header, entry stub, save-type string

| Item | Decision | Basis |
|---|---|---|
| Logo 0x04-0x9F | Fusion's (identical to Aria's: CRC32 D0BEB55E) | VERIFIED, report 13 |
| Title 0xA0 | New, e.g. `MFAOSRANDO` | ASSUMED name |
| Game code 0xAC | New code with first character `2`, e.g. `2MAE`. EverDrive treats a leading `2` as "SRAM", so a code not in emulator or flashcart databases is still detected correctly | VERIFIED rule (report 06, krikzz notes). Exact code: lead decision D6 |
| Complement 0xBD | Recomputed | standard |
| Word 0 | `b 0x09000000` (boot selector) | INFERRED. ARM `b` reaches ±32 MiB |
| Boot selector | ARM. Copies a 64-byte SRAM-read routine to IWRAM and reads `shared.current_game` from the committed or live copy (section 5). Then `bx 0x080000C0` (Fusion crt0) or `bx 0x088000C0` (Aria crt0). With blank SRAM it starts the game the seed names | INFERRED. The spike's entry stub (`ldr pc,[pc,#-4]` at 0x080000C0) proved that entering Aria's crt0 at a moved base works (E3) |
| Save-type ID | No change needed. Fusion's `SRAM_V112` (0x08289970) and Aria's `SRAM_F_V102` (moves to 0x08A7B224) are both SRAM. There is no Flash or EEPROM string. mGBA autodetects SRAM from the first 8-bit 0x0E read | VERIFIED strings (report 13). mGBA rule VERIFIED (report 06) |
| SoftReset | Aria's `swi 1; swi 0` at 0x080D814A (moves to 0x088D814A) goes to 0x08000000, which is now the boot selector. Because `current_game` says Aria, Aria's soft reset still returns to Aria. Fusion's soft reset is a manual re-init and stays in Fusion | VERIFIED sites (report 13). Behaviour INFERRED |

---

## 2. Relocating Aria: the spike

### 2.1 What was built

`tools/spikes/combined-rom/build_reloc.py` writes a test image (layout below). VERIFIED (it ran):

| Part | Content |
|---|---|
| [0, 0xC0) | Aria's own header (entry word `b 0x080000C0` kept) |
| 0x080000C0 | ARM `ldr pc,[pc,#-4]` + `.word base+0xC0`, which enters Aria's own crt0 at its new base |
| Rest of the low window | **Poison**. Every halfword is 0xDExx: undefined in Thumb, and a CDP (undefined on GBA) in ARM. Each word encodes `offset>>7`, so poison copied into RAM tells which 128-byte block it came from |
| Aria at +delta | Every selected site with value v in [0x08000000, 0x08800000) is rewritten to v + delta |

`tools/spikes/combined-rom/drive.py` drives the image in `aos-runner-1.1.0` with RAM-condition waits only:
- power-on → title → file select → new game → Soma controllable (checkpoint `control`);
- pause menu → teleport to room 0 of sectors 1-10, 150 frames each (checkpoint `tour`).

At each checkpoint it dumps EWRAM, IWRAM, VRAM, palette and OAM, and diffs them against a vanilla run.

A correctly relocated image executes the same instructions with the same timing (both windows are WS0). It must therefore match vanilla **on the same frame**, word for word, except that ROM pointers in RAM are +delta. The diff classifies each RAM word:

| Class | Meaning |
|---|---|
| identical | same value in both runs |
| relocated-ok | vanilla v in the old window and relocated v + delta |
| stale | same value, inside the old window |
| divergent | anything else |
| poison | a 0xDExxDExx word appeared in RAM |

Determinism was checked: two vanilla runs matched in every byte (E2).

### 2.2 Results

| # | Image (delta) | Sites rewritten | Title / file select / in game / control (frame) | Tour | Result vs vanilla |
|---|---|---|---|---|---|
| E2 | vanilla, run twice | n/a | 911 / 979 / 1887 / 4119 | 10/10 rooms, frame 5797 | identical (0 differences in all regions) |
| E1 | none (+8 MiB), negative control | 0 | crash at frame 0: illegal Thumb 0xDE03 at PC 0x080001F4 (main reached through the unrelocated literal into poison) | n/a | the poison works |
| E3 | **oracle (+8 MiB)** | 36,384 (34,837 aligned + 1,547 unaligned) | **911 / 979 / 1887 / 4119** | **10/10, frame 5797** | **0 divergent words. VRAM, palette and OAM: 0 bytes differ. 0 poison words.** 44+246 (control) and 54+252 (tour) pointers correctly relocated in EWRAM+IWRAM |
| E4 | **oracle (+16 MiB, Aria at 0x09000000, 32 MiB image)** | 36,384 | 911 / 979 / 1887 / 4119 | 10/10, 5797 | **identical to E3** |
| E5 | oracle aligned-only (+8 MiB) | 34,837 | 911 / 979 / 1887 / 4119 | 10/10 | Diverges. Control: 31 EWRAM + 151 IWRAM words, 2 palette bytes. Tour: 284 + 27 words. **Unaligned sites are live.** |
| E6a | scanner F1 (+8 MiB) | 30,489 | 911 / 979 / **hang at 2110** (new-game start; PC 0x348, a BIOS routine, likely decompressing a garbage header) | none | fail |
| E6b | scanner F3 (+8 MiB) | 35,901 | identical to F1: hang at 2110 | none | fail |
| E6c | all aligned candidates (+8 MiB) | 45,613 | 911 / **1081** / 1989 / 4221 (the title needed extra presses) | 10/10 | Runs, but **the room background is garbage** (screenshot `build/combined-rom/run8-all/control.png`). 48,960 VRAM bytes and 1,252 EWRAM words diverge at control. False positives cause **silent corruption**, not crashes |
| E7 | F3 + oracle-free RAM fix-up, 3 rounds | 35,901 + 24 found | reaches control on frame 4119. 4 of 10 tour rooms, then hang entering sector 5 | 4/10 | At control: 48 poison words in EWRAM, 159 palette bytes differ. The 4th round found no new evidence (plateau) |

All rows VERIFIED (commands in "Experiments run"). Each run took 4-5 s of wall time, at about 1,300-2,600 fps.

**Stale words in the exact runs (E3/E4).**
- Count: 78 (control) and 327 (tour) EWRAM words stay inside the old window.
- Almost all are byte-pattern data (top values 0x08080808, 0x08070706, ...).
- A few look pointer-like: 0x0818E205, 0x0849C501 in IWRAM, and words inside the IWRAM copy of the IRQ handler at 0x03003CD0+.
- They caused no divergence, so none was dereferenced on this route. INFERRED: coincidences.
- A stale-word census is therefore a **hint, not a verdict**. The vanilla diff plus poison is the verdict.

**Measured against the oracle** (local measurement, counts only; aligned sites unless noted):

| Source | Accepted | In oracle | Not in oracle (false +) | Oracle sites missed | of which aligned |
|---|---|---|---|---|---|
| F1 | 30,489 | 29,857 | 632 | 6,527 | 4,980 |
| F3 | 35,901 | 32,987 | 2,914 | 3,397 | 1,850 |
| all aligned | 45,613 | 34,830 | 10,783 | 1,554 | 7 (the zero-tail objects past 0x08651164) |
| F3 + E7 fix-up | 35,925 | 32,992 | 2,933 | 3,392 | 1,845 |
| E7 fix-up additions alone | 24 (12 unaligned) | 5 | 19 | n/a | n/a |

**Lessons (INFERRED from the table):**
1. A missed site usually fails *loudly*: a hang, a crash or poison in RAM. An extra site fails *silently*: corrupted bytes. A plain boot test therefore cannot validate a list. **The vanilla diff is required.**
2. The scanner cannot separate the 1,547 unaligned real sites from 39,748 unaligned coincidences, and E5 shows unaligned sites are exercised in the first minutes of play.
3. RAM-only evidence is too weak to drive fix-up:
   - it added 19 wrong sites for 5 right ones, then stalled;
   - the culprit pointer usually lives only in a register.

   A per-access read hook on the poison window (PC, address, value) is needed. The lead's runner has no access watchpoint (report 12, VERIFIED). It must be forked and given one (spike S2).
4. Coverage is the residual risk of every dynamic method. The tour touched 11 rooms out of more than 400. Each unvisited room, enemy, soul, cutscene and menu holds its own pointers.

### 2.3 How Aria's crt0 and init behave at the new base (VERIFIED by E3)

- The entry stub enters crt0 at base+0xC0 in ARM state. crt0 computes the IRQ handler address PC-relatively. It loads `main` through the literal at old 0x080001EC, which is in the oracle list.
- Main copies the IRQ handler into IWRAM 0x03003CD0 from a relocated literal.
- No header self-check or game-code check runs: the image's game code was A2CE, but the outcome is unchanged when it is not (report 13 found no checks; INFERRED).
- The ROM-base-relative SoftReset problem is real: Aria's `swi 0` would go to 0x08000000. It was not exercised.

### 2.4 Getting an exact list without shipping fusecv's data

Size of the problem (VERIFIED, report 13): 36,384 sites, of which about 10.2k are in code (7.0k `ldr`-pc literals and 2.9k switch tables) and about 26.2k in data. 1,547 are unaligned.

| Option | What it gives | What it does not | Residual risk | Effort |
|---|---|---|---|---|
| **A. Ask fusecv for permission** to ship the list, or a patch that embeds it | An exact, already-proven list: E3/E4 bit-identical over the scripted route | Needs explicit written scope: redistribution inside a GPL/MIT patcher, or a binary blob. diamondsoul's informal permission covers only the website (report 11) | Low technical risk. Process risk: the answer may be no, or slow | Days of calendar time, hours of work |
| **B. cvaos decomp (MIT) symbols and relocations** | **Code side.** C files compile pointers as relocations. asm files mark each literal-pool word (`_08014714: .4byte sub_08021494` or raw `.4byte 0x082097D4`), so a pool word holding 0x08xxxxxx is a pointer. Covers about 10.2k sites (28%) with near-certainty (VERIFIED: sample of `asm/code/code_08014548.s`) | **Data side.** cvaos data are raw `.incbin` blocks: `data_0E5364.s` covers 0x0E5364-0x27B210 (37 incbins), `data_27DF8C.s` covers 0x27DF8C-0x4F08F8 (one incbin), `data_4F1444.s` covers 0x4F15A8-0x650A1C (7 incbins). There are no `.4byte` symbols (VERIFIED, raw files on GitHub). About 26k data sites, and most unaligned ones, are untouched | High if used alone (72% of sites unresolved) | 1-2 days to harvest the code side (needs the cvaos build: agbcc and binutils, not on this machine) |
| **C. Format-driven data walk** (DSVEdit, MIT, documents Aria's data formats: room headers, layers, entity lists, door records, enemy DNA, sprite and animation frames, item and soul tables, text). Walk every table from its root pointer and emit each pointer field, at any alignment | Exact pointers for every format DSVEdit understands, **including packed (unaligned) fields** | Formats DSVEdit does not model: some cutscene and script data, menus, HUD, sound (MP2K songs and voicegroups have known formats, so add an MP2K walker) | Medium. Each unmodelled table is a gap. Measurable by oracle recall counts | 1-2 weeks |
| **D. Scanner + poison window + dynamic validation with iterative fix-up** (spiked, E6/E7) | Catches misses on visited content. With a read-trace hook, each poison read gives PC and address, so the culprit literal or table is found directly | Unvisited content. False positives are silent and need the vanilla diff plus bisection (delta debugging) to find | High alone. Medium-low as the closing step after B + C. Needs a coverage plan: a scripted all-rooms teleport tour, every enemy spawned, every soul used, every menu, cutscenes, boss fights, endings | 1 week for the tooling, then compute |
| **E. Diff against a self-dumped Castlevania Double Pack** | If Konami placed a byte-identical Aria (pointers aside) in the 16 MiB cart, the words that differ by a constant are exactly the pointer list, unaligned ones included | Unknown layout. Konami rebuilt at least Harmony from source (report 06), so Aria may be recompiled, which floods the diff with noise. Needs the lead to own and dump the cart (EU AGB-BXKP-0 / USA AGB-BXKE-0) | Unknown, possibly zero. Legally cleaner than A (facts measured from one's own cart). Not checkable here | 1 day, if the cart exists |

**Recommended path:**
- **Do A immediately.**
- **In parallel, build B + C + D as the project's own list.**
- Measure recall and precision against the oracle as aggregate counts only. This is allowed use: a local measurement oracle. Never use the oracle to accept or reject an individual site, because that would copy it through feedback. (Lead decision D1 confirms this boundary.)
- **Exit criteria for our own list:**
  - oracle-measured aligned recall ≥ 99.95% and unaligned recall ≥ 99%;
  - false positives ≤ 20 sites;
  - zero poison reads and zero vanilla-diff divergence over the full coverage tour.

**Note on Fuse outputs.** A Fuse-randomized Aria cannot be relocated with the vanilla list alone. Fuse writes its own fixed addresses into 0x08651200-0x087ABFFF (report 13). This project's Aria randomizer must be its own patch, applied to the relocated vanilla Aria. (INFERRED)

---

## 3. Moving Fusion instead (for the record)

| Need | Status |
|---|---|
| Pointer list | None exists. About 45.9k-53.6k aligned sites (INFERRED from scanner counts × Aria precision and recall), plus unaligned. Fusion has 11.7k switch-table words, which are certain |
| Decomp relink | metroidret/mf is "not shiftable". About 15% of data is still blobs (VERIFIED, report 00). Making it shiftable means finishing the data symbolisation upstream and running a padding shift test. Build needs agbcc + binutils (absent here) |
| Validation oracle | None. The poison + vanilla-diff harness would work the same way, but nothing would measure recall |
| MARS | All `.org` hooks, reserved pointers (`ReservedPatcherAddrs` 0x087FF000) and the patcher's ROM offsets assume 0x08000000. Every one would need translating, and they would need re-translating on every MARS update |
| Sound | Fusion's modified MP2K driver keeps code in IWRAM, but its ROM pointers are in data tables. No extra difficulty (INFERRED) |

**Recommendation: do not move Fusion.** Revisit only if fusecv refuses and options B-E for Aria all fail, and mf has become shiftable by then. (INFERRED)

---

## 4. The switch

### 4.1 Constraints from verified facts

| Fact | Source |
|---|---|
| Fusion `InitializeGame` DMA-fills all EWRAM and IWRAM except the top 0x200 bytes, installs its IRQ handler, sets WAITCNT, then calls `Sram_ReadAll`. Its soft reset re-inits manually, with no BIOS SoftReset | VERIFIED, report 00 (init_game.c, softreset.c) |
| Aria `InitializeGame` sets WAITCNT, DMA-clears RAM, puts the IRQ vector in IWRAM, then runs audio init and SRAM init | cvaos main.c via report 03 (not re-checked by me) |
| Stacks: Aria sys 0x03007F00, Fusion 0x03007E60, IRQ 0x03007FA0 for both. IRQ handlers in IWRAM: Aria 0x03003CD0, Fusion 0x03000BE8 | VERIFIED, report 13 |
| **SRAM is the only channel that survives both inits without patching their RAM clears** | INFERRED from the rows above |
| Aria boot sequence: game state 0x0C (licence, frame 14) → 0 (Konami, 155) → 1 (title, 431) → 2/7 → 4 | VERIFIED, DS EMULATOR-TESTS.md table, matched by E2 |
| Precedent for Aria booting straight into a room: armips `aos_room_test.asm` hooks the boot-logo state at 0x08002B54 to load save 0 and enter a chosen sector and room | report 03 (VERIFIED there) |
| Aria in-engine room change (TeleportPlayer: room 0x020003F8, camera 0x020003FC, screen 0x02000400, sub-state 0x02000065 = 0, then state 8 at 0x02000064) takes **about 10 frames** from trigger to menu state 1 | **VERIFIED this session (E8)** |
| Fusion start location: MARS `start-location.s` hooks 0x08064E38 (`SetSamusExitPos`). The patcher writes {area, room, door, x, y}. Door entries are 0xC bytes | VERIFIED, reports 06/07 |

### 4.2 Sequence: leaving game X at a cross-world exit, entering game Y

| Step | Who | What | Time (INFERRED) |
|---|---|---|---|
| 1 | X's door/tube hook (new code via veneer) | Detects that the exit leads to the other world (seed table), and starts X's normal door fade-out | the normal fade, about 15-30 frames |
| 2 | kernel | Waits for VBlank. Builds X's **resume state**: X's own save struct, written by X's own save routine, redirected to the live copy (section 5). If a foreign character is active, also writes its state to its home game's live struct. Writes the **shared block**: active character, cross-game flags | Fusion 0x1200 B + Aria 0x47C B + shared 0x100 B of byte writes, about 6-10 ms |
| 3 | kernel | Writes the **handoff record** last: {magic, seq, target game, area/sector, room, door index, x, y, facing, active character, checksum} | <1 ms |
| 4 | kernel, ARM, from ROM | Quiesce: IME=0, IE=0, IF=0xFFFF. DMA0-3 CNT_H = 0 (the sound FIFO DMAs 1/2 first). TM0-3CNT_H = 0. SOUNDCNT_X = 0 (master off) after X's own stop-all (Aria `m4aMPlayAllStop` + `m4aSoundVSyncOff`; Fusion's equivalent). DISPCNT force blank | <0.1 ms |
| 5 | kernel | `swi 0x01 RegisterRamReset(0xFF)`: clears EWRAM, IWRAM except the top 0x200, palette, VRAM, OAM, SIO and sound/other registers, mimicking post-BIOS state. The stub runs from ROM, so clearing EWRAM is safe | about 2-4 ms |
| 6 | kernel | Sets `cpsr` to System mode and `bx` to Y's crt0: 0x080000C0 (Fusion) or 0x088000C0 (Aria) | instant |
| 7 | Y crt0 + Y init | Y's own stacks, IRQ install, RAM clear, WAITCNT, audio init, SRAM read | 15-40 ms (INFERRED) |
| 8a | Fusion: hook in `AgbMain` after `InitializeGame` | If the handoff is valid: load the live Fusion struct into the EWRAM save mirror and through Fusion's own load path; apply the shared block (character state); set the spawn {area, room, door} through MARS's start-location mechanism; set the main game mode to in-game. This skips the intro, title and file select | |
| 8b | Aria: hook at the boot-logo state (0x08002B54 → 0x08802B54) | If the handoff is valid: load the live Aria slot (`SaveData_LoadSlotFromSram`); apply the shared block; enter the target room by door or position (TeleportPlayer fields); game state 4. This skips the licence, Konami and title screens | |
| 9 | Y | Room load and fade-in. Clear the handoff magic once the player is in control | Aria about 10 frames measured for an in-engine room change, plus fade. Fusion: not measured, assume 20-40 frames |
| **Total** | | Black or fade time seen by the player | **About 0.4-0.9 s** (INFERRED), inside the lead's "one second" |

**What the player sees:** X's ordinary door fade to black, a short black hold (about 3-10 frames), then Y's ordinary room fade-in with the same character (or the swapped one). No logo, title, file select or save prompt. Music changes with the world. This matches the lead's "two engines switching under the hood during that fade". (INFERRED)

**Character independence (lead directive).** The handoff carries the *active character*. Each character's complete state travels in its home game's live struct (section 5.2). Y's hook spawns that character's engine: the native player, or Samus-in-Aria / Soma-in-Fusion. Swapping character without crossing worlds is an in-engine operation and is out of scope here. (INFERRED)

**Failure modes and guards (INFERRED):**
- A handoff with a bad checksum boots Y normally from its committed save.
- The seq counter stops a stale handoff from replaying after a power cut. The handoff is written last, so a cut before it leaves the previous consistent state.
- An SRAM write must never be interrupted by the switch: IME stays off from step 2.

### 4.3 What must be patched (summary)

| Game | Patch |
|---|---|
| Fusion | Door/tube exit hook; boot hook after `InitializeGame`; save-slot redirection (section 5); file select limited to 2 files; MARS start-location reused for spawn; sound stop before switch |
| Aria | crt0 entry at the new base (nothing beyond relocation); SoftReset site 0x088D814A left pointing at the boot selector, which is correct (section 1.4); boot-logo hook (0x08802B54); door/area-boundary exit hook; SRAM base remap (49 literal sites, 5 values: 0x0E000010 ×16, 0x0E0001A0 ×18, 0x0E0001C0 ×10, 0x0E001AF8 ×3, 0x0E001AFC ×2, report 13); **disable the whole-SRAM wipe** (section 5.2) |
| Both | Shared-block code: read and write, character-state import and export |

---

## 5. Save design

### 5.1 Facts

| Fact | Basis |
|---|---|
| Fusion SRAM: header 0x0000-0x00FF (0x80 + copy). Slot A 0x0200, backup 0x1400. Slot B 0x2600, backup 0x3800. Slot C 0x4A00, backup 0x5C00 (end 0x6DFF). Further regions at 0x7000, 0x7100, 0x7800, 0x7FE0 (literals). `SaveFile` = 0x1200 bytes, layout undocumented | Data Crystal mirror map (report 06), literal census (report 13), save_file.h (report 00) |
| After boot and a few button presses with blank SRAM, Fusion wrote only 0x0000-0x001F and 0x7100-0x711F. The rest stayed 0xFF | **VERIFIED, E9** |
| Aria SRAM: magic at 0x0000-0x000F, slots of 0x47C from 0x0010 (6 slots plus a global slot 6: 0x0010-0x1F73) | reports 00/03. Literal 0x0E001AFC VERIFIED (report 13) |
| **On first boot with blank SRAM, Aria zero-fills all 32 KiB** (32,751 zero bytes, then the magic at 0x0000-0x000F and a byte at 0x1AFC) | **VERIFIED, E9.** In a combined ROM this would erase Fusion's data and the shared block |
| SRAM is byte-only and is read by code running from WRAM | GBATEK via report 06 |

### 5.2 Layout (32 KiB, 2 adventure files)

An adventure file holds *one* consistent state of both worlds. Each file has a **committed** copy (written at any save room or statue in either world) and a **live** copy (written at every cross-world crossing).

| SRAM range | Size | Content | Owner |
|---|---|---|---|
| 0x0000-0x00FF | 0x100 | Fusion header (+ copy). Unchanged, so Fusion's own header code stays valid | Fusion (native) |
| 0x0100-0x01FF | 0x100 | **Combined directory**: magic `XSAVE001`, layout version, seed hash, per-file valid flags, last-used file, write sequence numbers | kernel |
| 0x0200-0x13FF | 0x1200 | File 1 committed: Fusion struct (Fusion's native slot A address) | Fusion |
| 0x1400-0x25FF | 0x1200 | File 1 live: Fusion struct (slot A backup address, repurposed) | Fusion via redirect |
| 0x2600-0x37FF | 0x1200 | File 2 committed: Fusion (slot B) | Fusion |
| 0x3800-0x49FF | 0x1200 | File 2 live: Fusion (slot B backup address) | Fusion via redirect |
| 0x4A00-0x4A0F | 0x10 | Aria magic (moved from 0x0000) | Aria via remap |
| 0x4A10-0x60EF | 4 × 0x47C | Aria native slots 0-3 at stride 0x47C, as roles: file 1 committed, file 1 live, file 2 committed, file 2 live | Aria via remap (slot index → role table) |
| 0x60F0-0x64DF | 2 × 0x47C | Aria native slots 4-5: spare (overflow for the shared block if needed) | none |
| 0x64E0-0x695B | 0x47C | Aria native slot 6, the global slot (language) | Aria |
| 0x6980-0x6D7F | 4 × 0x100 | Shared blocks: file 1 committed, file 1 live, file 2 committed, file 2 live. Contents: active character, active world, cross-game location bits (about 30 B for about 230 locations), progression and portal flags, seed hash, handoff record (live copies only), CRC16 | kernel |
| 0x6D80-0x6DFF | 0x80 | Reserved (Fusion's old slot C backup tail) | none |
| 0x6E00-0x6FFF | 0x200 | Untouched (unknown, ASSUMED free) | none |
| 0x7000-0x7FFF | 0x1000 | Fusion misc regions, untouched (semantics not checked) | Fusion (native) |

Notes:
- **Aria remap** is one mechanism: add 0x4A00 to the 49 SRAM literal sites. Those holding 0x0E000010 become 0x0E004A10 and so on. Aria's 7 native slots (0x0010 + 7×0x47C = 0x1F74) then occupy 0x4A10-0x695B, inside Fusion's old slot C area (INFERRED; check that no slot address is computed from 0x0E000000 without a literal, spike S3).
- **Character state lives in its home game's struct, whatever world the character is in.** Soma's state (player block 0x190 B from 0x0201325C, souls, equipment) is in the Aria struct. Samus's state is in the Fusion struct. The engine hosting a foreign character reads and writes the home struct's live copy, so the shared block stays small. (INFERRED design)
- **Fusion** keeps its native slot addresses. Only "which slot and backup is read or written" is redirected (INFERRED: function names in mf `src/sram/*.c`, not read).
- Fusion loses its slot C and its backup copies. The committed/live pair replaces the backups. Optionally add a CRC check on load (D5).

### 5.3 Rules (death, reload, no rollback of one world alone)

| Event | Action |
|---|---|
| Save room or statue in either world | The game writes its own struct to the committed copy. The kernel copies the *other* game's live struct to its committed copy, and copies shared live → committed. One adventure checkpoint |
| Cross-world crossing | Outgoing game writes its live struct; shared live updated; handoff written last |
| Death / game over / reload in either world | The kernel copies committed → live for **both** games and the shared block, then boots the game named in the committed shared block, which may be the other world. **Both worlds roll back to the same checkpoint**, so an item can never be both kept and re-collectable |
| Soft reset (Aria `swi 0`, Fusion chord) | Through the boot selector: resume from live (the last crossing) or committed (lead decision D4) |
| Item pickup | A location bit is written to shared live at once (byte writes). Because death restores committed, the bit and the item roll back together |

This follows the lead's reading "one save file covers the whole adventure". The alternative also works: per-world saves plus a monotonic shared block, where items persist across deaths. Its weakness is that item and location duplication must then be prevented by the shared location bits. That is a gameplay-loop decision (D4).

**What must be patched (save):**
- Aria: SRAM base remap (49 sites); slot-role mapping; **the whole-SRAM zero-fill on missing magic** (restrict it to Aria's region, or replace it with the kernel's directory init).
- Fusion: slot and backup redirection; file select limited to 2 files; the death/continue path routed through the kernel.
- Both: hooks for save-room commit and game-over reload.

**Emulator and flashcart detection:**
- Both SRAM ID strings stay in the image, and all accesses are 8-bit to 0x0E000000-0x0E007FFF. mGBA autodetects SRAM 32K (VERIFIED rule).
- EverDrive: a game code starting with `2` forces SRAM.
- Never use 64 KiB or Flash (report 06).

---

## 6. Plan B: emulator-side two-ROM switching

Mechanism: an mGBA 0.10+ Lua script.
- Two patched 8 MiB ROMs, `Core.loadFile`, a save state per game, memory writes to inject the handoff, and a key or RAM trigger at doors.
- BizHawk Lua is the alternative.
- Each ROM keeps its native base and its own save, so no relocation is needed.

**Fall back to Plan B if any of these holds:**

| Trigger | Threshold |
|---|---|
| fusecv says no **and** our own list fails its exit criteria | own list still below 99.9% oracle-measured aligned recall, or any poison read or vanilla divergence on the coverage tour after S2 plus 3 weeks |
| Warm entry cannot be made invisible | either game's init cannot be steered past its title without regressions, or the switch exceeds about 1.5 s on mGBA |
| Hardware | the lead's target devices reject 32 MiB images **and** 16 MiB cannot hold both foreign engines |
| SRAM | Fusion's or Aria's save code cannot be redirected without breaking its integrity checks |

Cost of Plan B (INFERRED):
- mGBA (GUI) or BizHawk only, so no hardware or flashcarts. The lead's runner has no Lua.
- Crossings become emulator-level reloads of about 1-2 s. They are seamless only with save states.
- The "one save file" becomes two saves plus a script-side state file.

It remains a good **prototype path** for the gameplay-loop panel. It needs no relocation, so it can start today.

---

## 7. Test plan

| Layer | Test | Tool | Gate |
|---|---|---|---|
| Relocation, static | Site-list sanity: every site holds a value in the old window; no overlaps; unaligned sites inside known packed formats | Python | every build |
| Relocation, oracle counts | Recall and precision of our list vs the oracle, **counts only**, printed locally and never committed | local script reading DS in place | each list change |
| Relocation, dynamic | Bit-identical diff vs vanilla (EWRAM, IWRAM, VRAM, palette, OAM, frame numbers) over a scripted route. Poison read trace = 0 | `drive.py` → forked runner with a read hook | each list change. Full coverage tour weekly |
| Coverage tour | Every room by teleport (about 400) with 120 frames each and camera sweeps; spawn each enemy id; use each soul; open every menu; play cutscenes; one save/load; ending sequences from savestates | forked runner. Run headless, one at a time; about 60k frames ≈ 30-60 s per chunk | before each release |
| Combined image boot | Cold boot into Fusion; cold boot into Aria (directory flag); Aria SoftReset returns to Aria | runner `--no-aos` plus per-game probes | each build |
| Switch | Round trips Fusion→Aria→Fusion at 3 different exits. Checks: the target room and position are right, character state round-trips exactly, and no RAM canary in the target game is damaged. Measures the switch frames | runner | each build |
| Save | Blank SRAM init leaves both regions sane; Aria's wipe is disabled; save in each world; die in each world; reload consistency (section 5.3 rules); power-cut simulation by stopping mid-switch and rebooting | runner `dump 0x0E000000` | each build |
| Compatibility | mGBA 0.10.5 (headless and GUI); then the lead's hardware or flashcart | manual | milestones |

---

## Experiments run

All commands run from the project root. Outputs are under `build/combined-rom/` (git-ignored). Oracle images and dumps were written to the session scratchpad and **deleted** after use. Runner: `DS/.tools/mgba/0.10.5/linux-x64/bin/aos-runner-1.1.0`, HLE BIOS.

| # | What | Command | Result |
|---|---|---|---|
| E1 | Negative control: Aria at +8 MiB, nothing relocated | `python3 -I tools/spikes/combined-rom/build_reloc.py "$ARIA" --delta 0x800000 --sites none --out build/combined-rom/img/aria8-none.gba`, then `python3 -I tools/spikes/combined-rom/drive.py build/combined-rom/img/aria8-none.gba --delta 0x800000 --out build/combined-rom/run8-none --ref build/combined-rom/vanilla` | crash at frame 0: illegal Thumb 0xDE03 at 0x080001F4 (poison) |
| E2 | Vanilla reference and determinism | `drive.py "$ARIA" --delta 0 --out build/combined-rom/vanilla`; again into `vanilla2` with `--ref build/combined-rom/vanilla` | identical in all 5 regions at both checkpoints. 5,797 frames in about 4 s |
| E3 | Oracle list, +8 MiB, 16 MiB image | `build_reloc.py "$ARIA" --delta 0x800000 --sites oracle=DS/research/fuse-data/addrlist-b.txt --out <scratchpad>/o8.gba`, then `drive.py` with `--ref` | bit-identical to vanilla at both checkpoints (section 2.2) |
| E4 | Oracle list, +16 MiB (Aria at 0x09000000), 32 MiB image | as E3 with `--delta 0x1000000` | bit-identical |
| E5 | Oracle, aligned sites only | as E3 with a filtered list in the scratchpad | runs, but diverges (unaligned sites are live) |
| E6 | Scanner F1, F3, all aligned | `build_reloc.py ... --sites f1|f3|all --out build/combined-rom/img/aria8-<k>.gba`, then `drive.py` | F1 and F3 hang at frame 2110. "all" runs with corrupted graphics |
| E7 | Oracle-free fix-up loop on F3 | `python3 -I tools/spikes/combined-rom/fixup_loop.py "$ARIA" --kind f3 --iters 6 --work build/combined-rom/fixup-f3` (about 25 s) | +24 sites in 3 rounds (5 real, 19 false by oracle count). Reaches control and 4/10 rooms, then plateaus |
| E8 | Aria in-engine teleport duration | runner script: loadstate `vanilla/control.state`, TeleportPlayer fields, sample every 2 frames | menu state 8 → 1 after about 10 frames (frame 4121 → 4131) |
| E9 | SRAM footprint at boot | Aria: `dump 0x0E000000 0x8000` from `vanilla/control.state`. Fusion: `--no-aos`, run 1500, START ×2, A ×2, dump | Aria zero-filled all 32 KiB except magic 0x0-0xF and 0x1AFC. Fusion wrote 0x0-0x1F and 0x7100-0x711F only |
| W1 | cvaos data encoding | WebFetch of `linker.ld`, `asm/data/data_27DF8C.s`, `data_4F1444.s`, `data_0E5364.s`, `asm/code/code_08014548.s` on raw.githubusercontent.com/testyourmine/cvaos/main | data are `.incbin` blocks; code literal pools are explicit, with mixed symbolic and raw values |

`$ARIA` = `roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba`. Total emulator time across all runs was about 1.5 minutes, one run at a time.

---

## Alternatives considered

| Alternative | Why not (now) |
|---|---|
| Aria stays, Fusion moves | No pointer list, no oracle, decomp not shiftable, MARS pinned (section 3) |
| 16 MiB image | About 2 MiB free, shared with MARS. Too tight for two foreign engines and their graphics (section 1.2). Keep as a fallback |
| Aria at 0x09000000 (variant B) | Works (E4). Gains BL reach for Aria-side code but changes the pointer top byte. Second choice (D3) |
| SMZ3-style RAM/VRAM templates instead of a warm boot | Fusion's init wipes RAM anyway (VERIFIED). Templates cost ROM and add little. Revisit only if switch time misses 1 s |
| EWRAM mailbox that survives the clears | Requires patching both games' DMA fills, and Fusion's free EWRAM is unknown. SRAM needs no clear patches |
| 64 KiB SRAM or Flash | mGBA does not autodetect 64 KiB SRAM; Flash needs both save drivers replaced (report 06) |
| Pure scanner relocation | Fails (E6). False positives corrupt silently |
| Plan B emulator switching | Not hardware-capable, and not invisible. Kept as a fallback and as a prototype path (section 6) |

---

## Spikes, in order

1. **S1: Combined image v0 and warm switch (about 1 week).**
   - Build a 32 MiB image: vanilla Fusion at 0x08000000, Aria at 0x08800000, a kernel at 0x09000000 with boot selector, switch stub and SRAM directory.
   - Relocation source for v0: the oracle in local-only builds (outside the tree, never committed) **only if D1 allows it**. Otherwise the "all aligned" list, accepting corrupted graphics during v0.
   - Success:
     - (a) the boot selector cold-boots each game from a directory flag;
     - (b) a debug trigger in Fusion switches into Aria room (sector 1, room 0) with Soma controllable, and back into Fusion at a chosen door with Samus controllable;
     - (c) no title, logo or file select is shown;
     - (d) measured black time ≤ 1.0 s per crossing;
     - (e) Aria soft reset returns to Aria.
2. **S2: Our own Aria pointer list (about 2-3 weeks).**
   - Fork `aos-runner.c` into the project and rebuild it against DS's kept libmgba SDK (gcc and cmake are local). Add a read hook that logs PC, address and value for any access to a poison window.
   - Harvest the code side from cvaos (build needed: agbcc + binutils, which needs the lead's approval to download).
   - Write a DSVEdit-format data walker and an MP2K walker.
   - Close the gaps with the trace and delta-debug false positives against the vanilla diff.
   - Success: oracle-measured aligned recall ≥ 99.95%, unaligned ≥ 99%, false positives ≤ 20; then zero poison reads and zero divergence on the full coverage tour.
3. **S3: Unified save and handoff (about 1 week).**
   - Remap Aria's SRAM base (+0x4A00) and remove its whole-SRAM wipe; redirect Fusion slots; implement the directory and shared blocks.
   - Success:
     - blank-SRAM boot leaves both games' regions valid;
     - saving in one world never changes the other world's bytes, except through the committed copy;
     - death in either world reloads one consistent checkpoint of both;
     - a power cut simulated mid-switch recovers to the last valid state;
     - the handoff carries {room, door, x, y, character} exactly.

---

## Decisions needed from the lead

| # | Question | Options | Recommendation |
|---|---|---|---|
| D1 | May fusecv's pointer list be used, and how? | (a) ask fusecv for redistribution rights now; (b) local measurement only, counts only (current rule); (c) also allow local-only dev images built from it, outside the repo | (a) now, plus (b) and (c) during development, never shipped |
| D2 | Target hardware | mGBA and emulators only; plus EverDrive / EZ-Flash; plus Analogue Pocket / MiSTer | State the list. It decides 32 vs 16 MiB |
| D3 | Aria base | 0x08800000 (A) or 0x09000000 (B) | A |
| D4 | Death and reset semantics | unified checkpoint of both worlds (recommended, matches "one save file"); per-world saves with a monotonic shared block; soft reset to live or committed | Unified checkpoint; soft reset to committed |
| D5 | Fusion save robustness | drop backups (2 files, committed + live) or keep backups with 1 file | 2 files, CRC per block |
| D6 | Header identity | title and game code (first character `2` for EverDrive SRAM) | e.g. `2MAE`; any unused code |
| D7 | Download approval | ARM toolchain + agbcc for cvaos and our C code | Approve; S2 needs it |
| D8 | Double Pack | Does the lead own a Double Pack cart to dump? | If yes, a 1-day diff experiment |

---

## Not checked

- Whether the oracle list covers content outside the scripted route: 11 rooms, one pause menu, no combat, souls, bosses, cutscenes, saves or endings. "Bit-identical" holds only for that route.
- Fusion's warm entry: nothing was run that enters Fusion's crt0 from another game's state. Fusion's file-load path and the name of its main game-mode variable were not read in mf.
- Aria's `InitializeGame` RAM clear and the 0x08002B54 boot hook were not re-read in cvaos.
- The meaning of Fusion's SRAM regions 0x7000-0x7FFF and whether 0x6E00-0x6FFF is free. The Fusion E9 run did not confirm that file select was reached. Only the written ranges were measured.
- Whether any Aria SRAM address is computed without one of the 49 literals.
- The 6 (Aria) and 11 (Fusion) `lsr #24; cmp #8` sites.
- Switch time end to end: only Aria's in-engine room change was measured.
- 32 MiB support on real flashcarts, Pocket and MiSTer.
- Double Pack layout (no dump available).
- cvaos: only three data files and one code file were sampled. Other asm data files (`data_0E0B68`, `data_0E1CD0`, `data_27B2C0`, `data_4F0B18`) were not opened.
- Real BIOS: all runs used mGBA's HLE BIOS. `RegisterRamReset` behaviour on the real BIOS was not exercised.
