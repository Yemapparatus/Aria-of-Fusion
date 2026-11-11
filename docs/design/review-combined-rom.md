# Review: "One ROM holding both games, and the switch between them"

Reviewed document: `docs/design/feasibility-combined-rom.md` (study key `combined-rom`). Date: 2026-11-10.
Role: adversarial reviewer. I did not edit the study.

Tags: **VERIFIED** = measured in this review, or read at the cited source. **INFERRED** = reasoned from verified facts.
**ASSUMED** = not checked. Addresses are GBA bus addresses.

Review spikes are in `tools/spikes/combined-rom-review/`. Outputs (git-ignored) are in `build/combined-rom-review/`.
I re-ran E3 once with fusecv's list, as a local measurement oracle read in place. The image and its dumps went to the
session scratchpad and were deleted straight after the run. Nothing derived from the list is written here.

---

## Verdict

**Holds with changes.** The layout and the relocation result stand:
- Fusion stays at 0x08000000 with MARS in place.
- Aria moves by +0x800000.
- New code sits at 0x09000000 and is entered through veneers.
- A relocated Aria runs bit-identically to vanilla when given an exact pointer list. I reproduced this.

**The save design (section 5) is wrong as written.** Its key premise came from a test that could not see the failure:
- **Fusion erases the region where the study puts Aria's saves and the shared blocks**, on every boot, which means on every crossing into Fusion. VERIFIED (R1, R2).
- E9 reported that Fusion "leaves the rest at 0xFF". It ran on blank SRAM, which is already 0xFF, so an erase to 0xFF could not show up.
- **Holding L+R while entering Fusion opens Fusion's "erase all saved data?" menu.** VERIFIED (R4).
- **Remapping Aria's 49 SRAM literals does not move Aria's magic check or its whole-SRAM wipe.** Both build 0x0E000000 with `movs/lsls`, at three sites. VERIFIED (R3).

All of these can be patched, but none is on the study's "must patch" list.

**The effort estimate is too low**, by roughly a factor of two:
- The S2 coverage tour and the forked runner's read hook each carry unpriced work. For example, the kept libmgba SDK was built without debugger support.
- Cross-format character-state writing (section 5.2) is unpriced.

**The S2 exit criteria use the oracle as a feedback loop.** That conflicts with the "measurement only" boundary.

---

## Confirmed

| # | Claim | How I checked | Result |
|---|---|---|---|
| C1 | E3: Aria relocated by +0x800000 with fusecv's list runs the scripted route bit-identically to vanilla | Re-ran `build_reloc.py --sites oracle=… --delta 0x800000` into the scratchpad. Then ran `drive.py --ref build/combined-rom/vanilla`. Deleted the image afterwards | **VERIFIED.** Title, file select, in game and control land on frames 911, 979, 1887 and 4119. All 10 tour rooms are entered, ending on frame 5797. At both checkpoints: 0 divergent words, 0 poison words, and 0 differing VRAM, palette and OAM bytes. 44/246 (control) and 54/252 (tour) pointers are correctly relocated in EWRAM/IWRAM. Exactly the study's numbers. Wall time 4.1 s |
| C2 | The diff harness is a real oracle, not a trivially passing one | Read `drive.py`'s `diff()`: word classes, byte compare of VRAM, palette and OAM. Compared with the study's E5 and E6 divergences | VERIFIED as code. Any word that is not equal, and not exactly +delta of an old-window value, counts as divergent. Limits: only 2 checkpoints, and only aligned RAM words are classified (a conservative choice) |
| C3 | MARS stays inside the low 8 MiB, so Aria at 0x08800000 does not collide with it | Read `mars-fusion-asm/src/main.s` and `mars-patcher-py/src/mars_patcher/rom.py` on GitHub | VERIFIED. `.open BASEROM, OUTPUTROM, 08000000h`; EOF 0x0879ECC8; `PatcherFreeSpace` 0x087D0000; `ReservedPatcherAddrs` 0x087FF000; `DataFreeSpace` 0x080F9A28 (+0x20318). The patcher raises "ROM should be 8MB" unless the input is exactly 0x800000 bytes, and contains no code that grows the ROM. Its allocator raises "Ran out of reserved free space" past `PATCHER_FREE_SPACE_END` |
| C4 | cvaos keeps Aria's data as raw `.incbin` blocks | Fetched `asm/data/data_27DF8C.s` | VERIFIED. One `.incbin "cvaos_us_baserom.gba", 0x27DF8C, 0x4F08F8 - 0x27DF8C`. No labels and no `.4byte` |
| C5 | BL reach arithmetic | Recomputed | VERIFIED arithmetic. Thumb BL reaches ±4 MiB. Aria code at 0x088000C0-0x088E0334 can only reach the common window [0x084E0334, 0x08C000C0], and Aria's tail at 0x08E511E8 is out of reach. Fusion code ending near 0x080A54C4 reaches at most 0x084A54C4 |
| C6 | Fuse's list is meant to be complete, not just "enough for Fuse" | Report 11, lines 258-270 | VERIFIED as a source reading. ReplaceLink re-lays the whole code block [0x080000C0, 0x080E0334) and data block [0x080E0334, 0x086511E8), and rewrites every site in addrlist-b. So the list is meant to cover every pointer into those blocks. That is better evidence of completeness than the study gives. Completeness over the whole game is still only INFERRED |
| C7 | Fusion's `InitializeGame` wipes RAM before reading SRAM, so only SRAM survives a warm boot unpatched | Fetched mf `src/init_game.c` | VERIFIED: `DMA3_FILL_32(0, EWRAM_BASE, EWRAM_SIZE)`, `DMA3_FILL_32(0, IWRAM_BASE, IWRAM_SIZE - 0x200)`, then `Sram_ReadAll()`. It also contains the L+R branch to `GAME_MODE_ERASE_SRAM_MENU` (see R4) |
| C8 | gcc, cmake and a libmgba 0.10.5 SDK are present for forking the runner | `which`; `ls` of DS `.tools/mgba/0.10.5/linux-x64/sdk` | VERIFIED. But see M6: the SDK is built without debuggers |

---

## Refuted

### R-a. "Fusion wrote only 0x0000-0x001F and 0x7100-0x711F and left the rest" (E9), and the save layout built on it

- **E9 cannot show an erase.** Blank SRAM is 0xFF, and mf's `EraseSram()` fills with `USHORT_MAX` (0xFF bytes) (`src/sram_misc.c`, VERIFIED read). An erase over blank SRAM leaves the dump unchanged.

**R1** (`fusion_sram_foreign.py`). Boot Fusion for 30 frames. Fill SRAM 0x0100-0x7FFF with 0xA5. Power-cycle with SRAM kept, run 1,500 frames and dump.
- Result: **0x0200-0x6DFF is erased to 0xFF**, along with the blocks at 0x7000, 0x7100 and 0x7F00.
- 0x0100-0x01FF, 0x6E00-0x6FFF and 0x7200-0x7EFF keep 0xA5. VERIFIED.

**R2** (`fusion_sram_slotc.py`). Boot Fusion to its own valid header first, with 1,500 frames and inputs. Write 0xA5 only where the study puts the combined directory (0x0100-0x01FF), Aria's slots (0x4A00-0x697F) and the shared blocks (0x6980-0x6DFF). Then power-cycle.
- After reboot, **all 8,064 bytes of the Aria region and all 1,152 bytes of the shared region are 0xFF**.
- The directory at 0x0100-0x01FF survives. VERIFIED (`build/combined-rom-review/r2-fusion-slotc/`).

**Consequence:** with the study's layout, every switch into Fusion destroys Aria's committed and live saves and both shared blocks. The study does not list this patch. Its Plan B trigger ("save code cannot be redirected without breaking integrity checks") points at the right kind of problem but treats it as hypothetical.

**What was not established:**
- Which Fusion function does the erase. `Sram_ReadAll` and its validation are not in mf's C files that I read, so they are probably still asm.
- Whether Fusion also "repairs" a main slot from its backup, or the reverse. That matters because the study reuses backup addresses as "live" copies.

### R-b. "Aria remap is one mechanism: add 0x4A00 to the 49 SRAM literal sites"

**R3** (`sram_imm_scan.py`) scans Aria's code block for SRAM addresses built with `movs rD,#imm; lsls rD,#sh`.
- It finds 3 sites, at 0x08001008, 0x08001068 and 0x080010A2, all building 0x0E000000. VERIFIED.
- Disassembly with DS `thumb-disasm.js`:
  - The function at 0x08001004 is the **whole-SRAM wipe**. Its loop runs offset 0..0x7FFF in 0x1000-byte chunks through 0x080D72E8, then writes the 16-byte magic from 0x084F0B18 to 0x0E000000.
  - The function at 0x08001094 is the **magic check**. It reads 16 bytes at 0x0E000000 and compares them with 0x084F0B18.

**Consequence:** if only the 49 literals are remapped, Aria still checks for its magic at 0x0E000000. That is Fusion's header, so the check always fails, and Aria then wipes the whole 32 KiB. The remap needs these 3 sites as well. The study lists "check that no slot address is computed without a literal" as not checked. It is now known to be false.

Fusion has 3 equivalent `movs/lsls` sites, at 0x08000C7A, 0x08000C9C and 0x08000DAA. That is harmless, because Fusion stays at its own SRAM base.

### R-c. Section 5.2 address table arithmetic

- Aria's stride is 0x47C, and slot 6 is the literal 0x0E001AF8, so 0x10 + 6×0x47C = 0x1AF8 checks out.
- With the +0x4A00 remap:
  - slots 0-3 are 0x4A10-0x5BFF, not 0x4A10-0x60EF;
  - slots 4-5 are 0x5C00-0x64F7;
  - global slot 6 is 0x64F8-0x6973, not 0x64E0-0x695B.

VERIFIED arithmetic. There is no overlap with 0x6980, so the error does no harm, but the table was not computed.

### R-d. "Warm entry: a hook in the target's init skips logo and title" (implied: init can be steered without other prompts)

**R4** (`fusion_lr_boot.py`): with L+R held at power-on, Fusion shows **"Do you want to erase all saved data?"** at frame 400. Without keys it shows the title. VERIFIED (screenshots `build/combined-rom-review/r4-fusion-lr/`).

- The branch tests `gChangedInput == (KEY_R | KEY_L)`. After a warm reboot the previous-input state is zero, so keys held through the fade count as newly pressed (INFERRED from the init code).
- A Samus player holding L (diagonal aim) and R (missiles) in a tube or elevator would get the erase prompt. Choosing "Yes" runs `EraseSram()`, which fills all of `SRAM_SIZE`, Aria included.
- The study does not list this patch.

---

## Not established

| Claim | Why it is load-bearing | Status |
|---|---|---|
| Switch time 0.4-0.9 s | It is the lead's one-second budget | Only Aria's in-engine teleport (about 10 frames, from a savestate, inside an already-loaded game) was measured. Neither game's path from a cold load of a save to a room was measured. That path includes the area or tileset decompress, the minimap, music start, and each game's own fade-in. Fusion's load path was not even read. Treat 0.4-0.9 s as a guess |
| Fusion warm entry: a hook after `InitializeGame` loads the live struct and sets "in-game" | It is half of every crossing | Not run, not read (the study says so). R-a and R-d show that Fusion's boot has side effects the study did not foresee |
| The oracle list is complete beyond the 11-room route | Without it, the "major risk" fallback (option A) is not risk-free either | INFERRED complete from ReplaceLink's purpose (C6). Never exercised on combat, souls, bosses, cutscenes, saves, Julius mode, Boss Rush or endings |
| E4 (Aria at 0x09000000) bit-identical | Variant B | Not re-run. It uses the same harness as C1, so this is low concern |
| Character state can travel "in its home game's struct" | Section 5.2 keeps the shared block at 0x100 B because of this | Fusion's `SaveFile` is `u8 todo[0x1200]` (report 00), and the layout is undocumented. Aria-hosted Samus code would have to read and write Fusion's save format, and Fusion-hosted Soma code Aria's. Nobody has mapped either format for that purpose |
| Unified save: "saving in one world never changes the other world's bytes" | S3 success criterion | Refuted for Fusion as specified (R-a). Untested for Aria's own load path, for example whether it re-validates or rewrites other slots |
| 32 MiB on the lead's hardware | Layout choice | Unverified (study says so). It needs D2 |
| RegisterRamReset on real BIOS | It sits on the switch path | Only HLE was run. Low concern |

---

## Missed risks

- **M1. Fusion's boot erases foreign SRAM** (R-a). This is the largest finding: it breaks section 5.2 and S3 as written.
- **M2. Fusion's L+R erase prompt on warm entry** (R-d). It is a visible menu, which the lead's directive forbids, and it can lead to data loss. Aria's boot-time key checks were not audited either.
- **M3. Aria's SRAM base is partly built with `movs/lsls`** (R-b). Any other computed SRAM address (`add` from a base register) would also escape a literal-only remap. Only a runtime SRAM write trace, or a full disassembly of the save code, would settle it.
- **M4. Misses in production fail silently, not loudly.**
  - The lesson "a missed site fails loudly" (section 2.2, lesson 1) holds only in the poisoned test image.
  - In the real combined ROM, the old Aria window holds Fusion code and data. A missed pointer reads valid-looking Fusion bytes, and corrupts silently or runs Fusion code.
  - So the poisoned Aria-only image must remain the release gate for every list change and every new coverage route, not only during S2.
- **M5. Coverage cannot reach "all content" by teleporting.**
  - The tour visited 11 of more than 400 rooms on one fixed route.
  - Bosses, soul use, cutscenes, the endings, Julius mode, Boss Rush and the sound test need savestates or scripted progress that do not exist yet.
  - The study's "about 60k frames ≈ 30-60 s per chunk" covers emulation time, not the work of building those states.
  - Any content not exercised remains a silent-corruption risk while the list is not exact.
- **M6. The forked-runner read hook is harder than "add a hook".**
  - The kept SDK is `LIBMGBA_ONLY … Release` with `USE_DEBUGGERS` undefined (`sdk/include/mgba/flags.h`), and `libmgba.a` has no watchpoint symbols. VERIFIED.
  - Two ways forward: wrap the CPU's `memory.load8/16/32` function pointers through internal headers (plausible, ASSUMED to work), or rebuild mGBA with debuggers (needs a source download, so lead approval).
- **M7. Coupling with the character studies on where state lives.**
  - `soma-in-fusion` D8 recommends Soma's saved state in the shared cross-game block. This study puts it in the Aria struct.
  - `samus-in-aria` keeps Samus state in an EWRAM block at 0x02030000 that "survives a character swap and room changes". A warm switch wipes it, so it must be serialized through SRAM at every crossing.
  - These need one decision. Writing the other game's undocumented save format is the expensive option.
  - SRAM budget if character records move to the shared area (about 0x200 B for Soma and about 0x300 B for Samus, per those studies, × 4 copies, which is about 5 KiB):
    - free and surviving Fusion's boot (R1): 0x0100-0x01FF and 0x6E00-0x6FFF;
    - reclaimable if the Fusion erase is patched: Aria spare slots 4-5;
    - this needs a recount (INFERRED).
- **M8. Coupling on addresses.**
  - `samus-in-aria` spike S1 links Samus code at 0x08700000. In the combined image that lies inside Fusion/MARS territory (MARS EOF region 0x0879ECC8+ and Fusion data below it).
  - Every sibling's vanilla Aria addresses (hook sites such as 0x0800F238, 0x08002B54, `JuliusMode` sites) shift by +0x800000. ROM-pointer values in relocated data shift with them.
  - A shared address-translation helper and one agreed layout constant are needed before any sibling writes hooks.
- **M9. MARS free space is only about 0.4 MiB and shared.**
  - MARS writes its per-seed data into `PatcherFreeSpace` (0x087D0000-0x087EFFFF, 128 KiB) and the EOF region.
  - Fusion-side additions (Soma hooks, foreign item tables, cross-world door edits) must go to 0x09xxxxxx. Data there that vanilla Fusion loaders read faces the unreviewed 11 `lsr #24; cmp #8` sites.
  - The study's interim rule ("keep loader-consumed assets in each game's own 0x08 tail") barely fits on the Fusion side.
- **M10. Oracle feedback leakage (licence).**
  - The S2 exit criteria (≥ 99.95% recall, ≤ 20 false positives "by oracle count") turn the oracle into an acceptance gate. Getting from F3's thousands of false positives down to 20 means iterating on candidate lists against oracle counts.
  - When two lists differ by one site, the count change tells you whether that site is in fusecv's list. That copies the list through feedback, which the study itself forbids.
  - The study also publishes per-filter TP/FP/FN tables derived from the oracle. Report 13 goes further and names 7 oracle site addresses (section 2). The task rule says no derived data in project docs.
  - S1's v0 plan to build local dev images from the oracle goes beyond "measurement" and needs D1(c) explicitly. My own E3 re-run followed the same protocol as the study (scratchpad image, deleted).
- **M11. Single-route determinism.** E2 proves determinism for RAM-condition-driven input on one route. Diffing longer routes (RNG seeded by frame counts, lag frames) is plausible but unshown.

---

## Missed alternatives

- **A'. Do the relocation on the DiamondSoul website.**
  - fusecv's permission, as recorded, covers "the public site" (report 11, lines 81-84). If the combined randomizer is generated by the lead's own site at patch time, the list never enters this repository.
  - The lead already has a byte-identical TypeScript port of ReplaceLink.
  - Whether "the site" covers a combined product is fusecv's call, but it is a narrower, more likely-to-succeed request than redistribution inside a GPL patcher. Ask it as part of D1(a).
- **Code-side harvest without cvaos.**
  - The scanner's descent already finds about 9.9k of the about 10.2k code-side sites (lit plus switch tables, report 13). Its lit class is 7,019 true against 30 false.
  - cvaos's `.s` literal pools could close the rest by parsing the source, without building it, for the asm parts.
  - The agbcc build (D7) may be unnecessary for S2. The real work, which the study underprices, is the data side (option C).
- **Reuse resident assets in place.** In one image, Samus's graphics and tables (Fusion half) and Soma's (Aria half) are already on the cartridge. Both character studies lean this way (`soma-in-fusion` says so explicitly). It removes the patch-time extraction step for most assets, and the combined layout should reserve no space for copies.
- **A Fusion entry through its own continue/reload path** (game over → continue loads the save without a title) might be a cleaner warm-entry vector than a hook after `InitializeGame`. Not checked.
- **Variant B (Aria at 0x09000000) gets a better case than the study gives it.** It frees 3.2 MiB of BL-reachable space for Aria-side hooks, and the 0x08 top-byte concern then moves to *Fusion-side* consumers of new data. Fusion has more unreviewed `cmp #8` sites (11) than Aria (6). Keep D3 open until both lists are reviewed.

---

## Required changes

1. **Redo the save design (section 5.2) against Fusion's real boot behaviour.**
   - Either find and patch Fusion's slot validation and erase, so it never touches regions it does not own, or place Aria's slots and the shared blocks only in ranges that R1 shows survive Fusion's boot (0x0100-0x01FF, 0x6E00-0x6FFF, 0x7200-0x77FF, pending 0x7800's checked writes).
   - Gate S3 on a test that seeds every non-Fusion byte with a non-0xFF pattern, which E9 did not do.
2. **Add to the must-patch list:**
   - Fusion's L+R `GAME_MODE_ERASE_SRAM_MENU` branch: disable it, or only allow it on a cold boot with no handoff record;
   - Fusion's boot-time slot erase;
   - Aria's 3 `movs/lsls` 0x0E000000 sites (magic check and wipe) in addition to the 49 literals.

   Then confirm the full set with a runtime SRAM write trace in both games: save, load, new game and erase.
3. **Fix the section 5.2 address table** (slots 0-3 at 0x4A10-0x5BFF, slot 6 at 0x64F8-0x6973).
4. **Decide one home for foreign-character state together with `soma-in-fusion` and `samus-in-aria`.** Either a project-defined record in the shared area (recommended, because it avoids writing the other game's undocumented save format) or the home struct. Then redo the SRAM budget.
5. **Measure the switch, don't estimate it.**
   - Before claiming the one-second budget, measure each game's cold "load save → player in control" path from power-on.
   - Make the 1-second check an S1 gate, run on Fusion first because Fusion is unmeasured.
6. **Remove the oracle from acceptance.**
   - Exit criteria for our own list must use only our evidence: zero poison reads and a zero vanilla diff on the coverage tour, plus static sanity checks.
   - Oracle counts, if used at all, should be an occasional, coarse progress report on frozen list versions, never an inner loop.
   - Get D1 decided before S1 builds any local dev image from the oracle.
   - Note in report 13 that it carries oracle-derived site addresses, for the lead to decide.
7. **Keep the poisoned Aria-only image as the release gate for relocation**, since misses in the real combined image fail silently (M4). Plan and price the coverage-state work: savestates for bosses, endings and modes.
8. **Fix the address coupling now:**
   - one layout constant (`ARIA_DELTA`) and a translation helper shared by all studies;
   - move `samus-in-aria`'s link address off 0x08700000;
   - state that sibling hook addresses are vanilla and get +delta.
9. **Re-estimate effort.** INFERRED:
   - S1: 2-3 weeks. Fusion's file-load path is unread; add the boot patches (erase, L+R) and the switch measurement.
   - S2: 4-8 weeks. Data-side walker for about 26k sites including the unaligned ones, a runner hook without debugger support, and coverage states.
   - S3: 2 weeks. Redesign plus write-trace validation.

   That is about 8-13 engineer-weeks before fusecv's answer, not 4-5.

---

## Review experiments

| # | Script (`tools/spikes/combined-rom-review/`) | What | Result |
|---|---|---|---|
| R0 | study's `build_reloc.py` + `drive.py` | E3 re-run, oracle read in place, image in scratchpad, deleted | Bit-identical, same frames and counts as the study (C1) |
| R1 | `fusion_sram_foreign.py` | Fusion boot over SRAM pre-filled with 0xA5 from 0x100 | 0x0200-0x6DFF, 0x7000, 0x7100 and 0x7F00 blocks reset to 0xFF. 0x0100-0x01FF, 0x6E00-0x6FFF and 0x7200-0x7EFF kept |
| R2 | `fusion_sram_slotc.py` | Fusion-valid header, foreign bytes only in the study's directory, Aria and shared regions, then reboot | Aria and shared regions wiped (0 of 9,216 bytes kept). Directory kept |
| R3 | `sram_imm_scan.py` | Static scan for SRAM addresses built with `movs/lsls`, then DS `thumb-disasm.js` around the hits | Aria: 3 sites (wipe at 0x08001004, magic check at 0x08001094). Fusion: 3 sites |
| R4 | `fusion_lr_boot.py` | Fusion power-on with L+R held for 60 frames vs no keys | Erase-data prompt vs title screen |

Web reads: mf `src/init_game.c`, `src/sram_misc.c`, `src/sram/sram.c`; mars-fusion-asm `src/main.s`;
mars-patcher-py `src/mars_patcher/rom.py`; cvaos `asm/data/data_27DF8C.s`.
Total emulator time: about 20 s, with one run at a time.

**Not checked by me:**
- Aria's boot-time key combinations.
- Fusion's `Sram_ReadAll` source (it is not in the C files I read).
- Fusion main/backup repair semantics.
- E4.
- Any switch timing.
- Real hardware.
