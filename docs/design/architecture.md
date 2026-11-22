# Architecture: Fusion x Aria combined randomizer

Document key: `architecture`. Version 3, 2026-11-10. Author: bootstrap architect agent. Version 3 applies the
architecture critic's findings (section 15 lists what changed and what was declined).
Status: **authoritative**. This replaces the first draft. Where another design document disagrees with this one, this one
wins, except `00-lead-directives.md`, which outranks everything.

Readers: the lead, and every agent session that picks up the project after the bootstrap phase. It is written to be
usable without the bootstrap conversation.

**Inputs, all read in full:** `00-lead-directives.md`; the first draft of this file;
`feasibility-character-swap.md` and `review-character-swap.md`; `feasibility-world-interleave.md` and
`review-world-interleave.md`; `gameplay-loops.md`. The first draft had already folded in
`feasibility-{combined-rom,samus-in-aria,soma-in-fusion,randomizer-core}.md` and their four reviews; I re-read
`review-combined-rom.md` in full and consulted research reports 01 and 13 and the combined-rom study for single facts.
Version 3 also used the critic's findings, the "Required changes" lists of the samus, soma, randomizer-core,
world-interleave and combined-rom reviews, reports 03 and 10 (save and symbol sections), the reset and save code in
`ref/mf` and `ref/cvaos`, and a search of `loops/*.md`.

**Rules used in this document.**
- Tags: **VERIFIED** = measured, or read at a cited source, by a study, a review or this document (section 13 lists
  what I checked myself). **INFERRED** = reasoned from verified facts. **ASSUMED** = nobody has checked it.
- Where a review refuted a study claim or found it unestablished, this document sides with the review and says so
  (**review wins**).
- **All Aria addresses are vanilla addresses** unless written "combined". In the combined image, Aria ROM addresses are
  vanilla + `ARIA_DELTA` (0x00800000 under layout A). RAM and SRAM addresses of each engine never move, except Aria's
  SRAM base, which the project remaps (section 3.2).
- **Paths** are relative to the repository root. "DS" is the lead's read-only diamondsoul project, outside this
  repository; tools find it through a configured path (for example an environment variable `DIAMONDSOUL_DIR`), never a
  path written into a committed file.
- **"fusecv's list"** is the Aria relink pointer list. The lead relays that fusecv approves its use by this project
  and, on 2026-11-11, that it is fine to commit. A byte-identical copy of
  `DS/vendor/fuse/relink-data/relink-data.json` is included as `third_party/fusecv-relink/relink-data.json`: fusecv's
  work, credited to fusecv, not relicensed by this project. The build reads that copy by default and checks its
  SHA-256. Data derived from the list may be committed.
  - The builder reads **only the `pointerSites` field** of that JSON (a newline-separated text of hex addresses, 36,384
    entries). The other fields, `blSites` (22,896 Thumb BL sites) and `gameConfig.armBranchSites`, are not needed for a
    uniform `ARIA_DELTA`: a relative branch and its target move together (INFERRED).
  - Every VERIFIED relocation result so far (combined-rom E3/E4, the review's re-run C1) and the existing builder
    `tools/spikes/combined-rom/build_reloc.py` used a different file, `DS/research/fuse-data/addrlist-b.txt`. For this
    version I compared the two in memory (nothing written): the `pointerSites` text is byte-identical to
    `addrlist-b.txt`, and both give the same set of 36,384 addresses (VERIFIED, section 13). The production builder
    must still be re-run from the JSON in M0, because the existing builder reads the text file.
- **Words.** What the player experiences is a **crossing**: walking through a door, tube or passage, with a fade of
  about one second. The internal mechanism is an **engine handoff**. Never describe a crossing to players as a reboot,
  a reset or switching games.
- **Estimates** are judgement unless a cell says otherwise. Where a review raised a study's estimate, the review's
  figure is used. **Units:** every figure in the spike, milestone and roll-up tables is **effort**, not calendar time.
  "aw" = agent-weeks of focused implementation work by one worker; the reviews' "engineer-weeks" (ew) are the same
  unit and are written aw here. "d" = agent-days. "Agent-months" = about 4.3 aw. Calendar time depends on parallelism
  and appears only where a sentence says "calendar".
- **Aria identifiers.** Function and variable names come from DSVEdit (MIT), from diamondsoul's own symbol files, or
  are neutral descriptions plus an address. Names whose only source is Xanthus's Ghidra labels (report 10 appendix A
  tag "GH" or "GH-label") are not used as identifiers until question Q11 is answered; where such a name helps a reader
  find the place in report 10, it is written as "GH label, pending Q11". Ghidra's automatic names (`FUN_xxxxxxxx`) are
  plain addresses, not labels.

**Superseded documents and sections.** On the body model, the character-change rule at crossings and the save
budget, these are superseded by this document and must not be built from:
- `docs/design/loops/duo.md` in full (a two-body design with parked positions and a partner pulled through portals;
  its "Relay" means handing control to the parked partner).
- `gameplay-loops.md`: finalist 3 "Separate Paths" (section 3.3), the "Call partner" action, Regroup, park records in
  the shared block, the two-agent generator search and swap-to-parked-partner (its engine list item 10), and the
  shared-block size estimate (about 6 KiB), which section 3.2 replaces.
- `feasibility-character-swap.md` section 5 (two bodies) and its CS-8 spike.
- `loops/race.md`, `loops/staged.md`, `loops/wildcard.md` and `loops/adventure.md` contain no parked-partner design (I
  checked by search), so they are not superseded on the body model. Note the clashing word: "Relay" in `staged.md` is
  couch play passing the console, in `race.md` a tracker board, and in `adventure.md` the crossing rule that this
  document now calls the **crossing hero policy** option `relay-to-native` (AD-25).

---

## 1. The architecture on one page

**One 32 MiB cartridge image holds both game engines.** Each engine owns the whole machine while it runs. A crossing
between the two maps is an engine handoff hidden inside a door fade. A visiting hero is new code hosted by the other
engine behind a proxy, so the host engine keeps working unchanged. There is **one body**: one hero in the world at a
time, and a swap changes who that hero is, where it stands.

```text
0x08000000  Fusion + MARS base patch (in place, base unchanged)   <- MARS .org addresses stay valid
0x08800000  Aria, relocated by ARIA_DELTA = +0x800000 using fusecv's list (third_party/fusecv-relink/)
0x09000000  Kernel: boot selector, handoff stub, SRAM driver, CGI projection, veneers
0x09010000  Samus-in-Aria adapter (+ Samus code, unless option (d) runs Fusion's own Samus in place)
0x09800000  Soma-in-Fusion code; Soma's art and tables are read in place from the Aria half
```

1. **Crossing = engine handoff with an SRAM handoff record.** At a cross-world exit the outgoing engine writes its own
   save struct to a "live" SRAM copy, the kernel writes the shared block (team inventory, hero records) and then the
   handoff record, quiesces the hardware, calls `RegisterRamReset` and enters the other engine's start-up code. Entry
   hooks skip logo, title and file select, load the live state and place the hero at the destination door. SRAM is
   the only channel that survives both engines' RAM clears (VERIFIED). The 1 s budget is **not measured** (review
   wins); measuring it is the first gate (SP-01, milestone M1).
2. **SRAM is shared by patching both games' boot-time save code.** Fusion erases 0x0200-0x6DFF and the blocks at
   0x7000, 0x7100 and 0x7F00 on every boot (VERIFIED). Aria zero-fills all 32 KiB on its first boot, whenever its
   16-byte magic is missing (VERIFIED), and part of that code builds 0x0E000000 without a literal (VERIFIED). Both
   must be patched before any shared layout can work (section 3.2).
3. **One save file per adventure** (two if the space works out, AD-11). Each file has a committed and a live copy of
   both worlds plus a shared block. Death reloads one consistent checkpoint of both worlds.
4. **Hero state lives in project-defined hero records** in the shared block, never in the other game's save format.
   Each record uses its home engine's in-RAM layout and now also carries the hero's status effects.
5. **The world is interleaved through buffer rooms.** Both games already put an enemy-free, walk-through room at every
   area boundary: Aria's 16 transition rooms and Fusion's 12 tube rooms (VERIFIED). A cross-game link joins a buffer
   room to the far side's next room. The lead's example (Sector 1 west tube to the Dance Hall) needs no room edit on
   either side (VERIFIED arrivals). Extra Fusion boundary ends come from promoted door pairs, which are data-only only
   for the 34 hatchless pairs; lockable-hatch pairs and Sector 1 need room edits or hatch code (review wins).
6. **Character swap = one swap service per engine, called from a main-loop hook through a request queue.** It
   checks predicates, snapshots the outgoing hero's record, releases everything that hero owns, creates the incoming
   hero from its record at a safe placement, and redraws the HUD. In Aria the create, purge and record restore are
   shown for Soma and Julius inside one frame (VERIFIED, spike v1); the main-loop trigger and the hero selector are
   design (SP-16, SP-06). OBJ VRAM contention on a mid-room swap is the main open problem (VERIFIED in a simulated case,
   review wins). The engine bakes in no rule; modes choose through a data table.
7. **Samus in Aria** runs as Aria's slot-0 player behind a "Soma proxy", selected by a separate hero-selector byte
   (Aria's `JuliusMode` stays 0; the swap never writes it, review wins). A clip bridge gives exact 8 px surfaces.
8. **Soma in Fusion** is new code against Fusion's engine behind a "Samus proxy" that writes `gSamusData` each frame.
   It ships first as a reduced Soma. Whether he fits Fusion's 32 px tube corridors standing is unmeasured, and it
   decides whether every tube crossing is open to him (AD-39).
9. **Randomizer:** JSON logic, a SeedSpec contract, pinned unmodified MARS on the Fusion half with our guarded writes
   on top, one global item pool in a cross-game inventory (CGI). The project is **GPL-3.0** (decided by the lead).
   Fuse data is never shipped or committed.
10. **One front end, owned by the kernel.** The player only ever sees the kernel's title and adventure-file select.
    Both games' native title screens and file selects are unreachable: soft reset, game over, "quit" and the endings
    of both engines are routed to the kernel (section 4.5). Without this, a soft reset in Fusion would show Fusion's
    own title and three-file select, where "New game" would overwrite the adventure (VERIFIED from mf
    `src/softreset.c`).

**First playable** is milestone M3, a full seed with natives only: Soma in the castle, Samus on the station, a shared
item pool and walk-through crossings that change the hero at the door (approved by the lead as a temporary step). A
walkable crossing demo of the lead's own example comes earlier, at M2. **Biggest risks:** Fusion's warm entry and the
crossing time; SRAM coexistence; OBJ VRAM on swap; Samus's collision re-grid; Soma's RAM home and his fit in Fusion
geometry; coverage of fusecv's list over content nobody has toured.

---

## 2. Directives and where they are satisfied

| # | Directive (`00-lead-directives.md`) | Where this architecture satisfies it |
|---|---|---|
| D1 | Samus fully playable in Aria | Section 5.1; AD-12, AD-13, AD-14; milestones M4, M5 |
| D2 | Soma fully playable in Fusion | Section 5.2; AD-15, AD-16, AD-17, AD-39; milestones M6, M7 |
| D3 | Randomize and connect the worlds through area transitions; randomize abilities, progression, enemies | Sections 6 and 7; AD-19 to AD-22, AD-28, AD-36 to AD-38 |
| D4 | Discuss gameplay loops | `gameplay-loops.md`; this document builds the engine its flagship needs, minus the two-body parts (section 4.4) |
| D5 | One integrated world; walk from a Fusion sector through an ordinary exit into an Aria area (Sector 1 side tube to the Dance Hall) | Section 7; AD-36; the example is a data-only pairing (section 7.4) and is milestone M2's exit test |
| D6 | A crossing takes about 1 s of fade; no title, logo, save or load prompt, or menu | Section 4.1 (budget, input latch, L+R erase-menu patch, Aria key audit); section 4.5 and AD-45 (kernel front end; soft reset, game over and endings never reach a native title or file select); AD-07, AD-08; M1 and M2 exit criteria measure it |
| D7 | Two engines underneath are fine; a visible restart is not | Section 4.1; AD-07; player-facing wording rule (preamble) |
| D8 | Either character can exist in either world | AD-25; sections 5.1, 5.2; M5 (Samus in the castle), M6 (Soma on the station) |
| D9 | Change character at any moment and place; a crossing does not force a change | AD-30, AD-31 (swap service, any frame the predicates allow); the crossing hero policy is seed data with a "keep" option, and the kernel can keep or change the hero at any crossing (AD-25). Only the lead-approved first-playable Bound policy changes the hero at every crossing |
| D10 | The rule for when a mode allows a swap is not baked in | AD-25, AD-33: predicates, per-room flags and the crossing hero policy are seed data; the engine has mechanisms only. The default policy is the lead's call (Q9) |
| D11 | One body; no engine work, save space or roadmap time for two bodies | AD-30; section 4.4; no park records anywhere in sections 3, 4 or 9 |
| D12 | GPL-3.0; the Fusion side builds on MARS | AD-24, AD-18; section 8 |
| D13 | Nothing without a compatible licence (no Fuse data, Xanthus patches, CopperSoul templates) | Section 8; AD-05 (fusecv's relink list is the one exception: included by permission, credited, not relicensed; other Fuse data and logic stay reference-only); Xanthus-only names kept out of identifiers (preamble) |
| D14 | fusecv's lists approved and fine to commit (lead, 2026-11-11); included in `third_party/fusecv-relink/`, credited to fusecv | AD-05, AD-06, AD-44; pipeline step 3 (section 6) |
| D15 | Downloads approved only for what was listed | AD-27 (toolchain installed); AD-18, AD-23, AD-44 name what still needs approval; question Q2 |
| D16 | First playable may change hero at crossings (castle Soma-only, station Samus-only), temporarily | AD-25; milestone M3; the stage gate AD-29 marks such seeds |
| D17 | Target a 32 MiB ROM for emulators and standard flashcarts | AD-03; section 3.1; flashcart check in milestone M3 |
| D18 | DS is read-only | AD-44; section 8 |
| R1 | Reading: one save file covers the whole adventure | AD-11 (one file, two if space allows); confirmation is question Q4 |
| R2 | Reading: a swap may be refused or deferred where the hero cannot fit, if predictable | AD-33 (deterministic predicates, modelled in logic); confirmation is question Q9 |

---

## 3. Memory maps

### 3.1 Combined ROM (32 MiB, layout A)

| Range | Content | Notes |
|---|---|---|
| 0x08000000-0x080000BF | Combined header: Fusion's logo, a new title, a new game code, recomputed complement. Word 0 = ARM `b` to the kernel base (0x09000000 under layout A). The kernel base, like `ARIA_DELTA`, comes from the layout manifest, never from a constant in code | ARM `b` reaches ±32 MiB. The logo is identical in both games (VERIFIED, report 13). Header identity is question Q7. The BIOS soft reset (`swi 0`) also lands here, so word 0 is how Aria's soft reset reaches the kernel (section 4.5) |
| 0x080000C0-0x0879ECC7 | Fusion with MARS's base patch (`m4rs.bps`, mars-fusion-asm 0.14.1), in place | MARS is applied to the 8 MiB Fusion before the image is assembled |
| 0x0879ECC8-0x087FFFFF | MARS's EOF region, `PatcherFreeSpace` (0x087D0000) and `ReservedPatcherAddrs` (0x087FF000). **Seed-variable** | Ours only through MARS. No EXPECT checks here |
| 0x08800000-0x08E511E7 | Aria relocated by +0x800000 (vanilla data end 0x086511E8) | Its header copy at 0x08800000 is inert. Its start-up code is at 0x088000C0 |
| 0x08E511E8-0x08FFFFFF | Aria-side free space, 1,764,888 B | Aria tables that vanilla Aria loaders consume stay below the 0x09 top byte until SP-09 |
| 0x09000000-0x0900FFFF | Kernel: boot selector (ARM), handoff stub, SRAM routines (copied to RAM to run), handoff record code, CGI projection, swap request queue, veneers | |
| 0x09010000-0x097FFFFF | Samus-in-Aria adapter and code; Aria-side swap service; foreign-item art for Aria; Aria-side seed tables (connector side table, arrival records, per-room swap flags) | Under AD-12 (d) only the adapter and the re-gridded functions live here |
| 0x09800000-0x09FFFEFF | Soma-in-Fusion code; Fusion-side swap service; Fusion-side seed tables MARS does not own (foreign-link table, our repointed `sAreaConnections`, per-room swap flags) | Soma's art is read in place at vanilla address + `ARIA_DELTA` |
| 0x09FFFF00-0x09FFFFFF | Kept clear (EEPROM-mapping habit) | |

**Reach (VERIFIED arithmetic, combined review C5).** Thumb BL reaches ±4 MiB, so no vanilla code reaches 0x09xxxxxx and
Aria code cannot reach its own tail at 0x08E511E8. Every call between regions is a veneer or a long call (gcc
`-mlong-calls` or 8-byte `ldr/bx` veneers). Count veneer cycles in each CPU budget.

**Top byte (ASSUMED risk).** Data at 0x09xxxxxx handed to a vanilla loader may trip a `lsr #24; cmp #8` check: 6 sites
in Aria and 11 in Fusion are unreviewed (SP-09, done in M0). This matters for the Fusion seed tables above that
vanilla code reads (the repointed `sAreaConnections`, first needed by M2's Fusion exit). M0 builds layout A behind the
manifest; if SP-09 favours layout B, only the manifest changes.

### 3.2 SRAM (32 KiB): layout v2, gated on SP-02

> **As built, 2026-11-11 (this note outranks the text below it).** The save chip is shared and proven by a write trace
> on the real image; the layout and patches below were the design before that work and differ from it. The record
> is `m1-shared-save.md` (built and measured) with `m1-sram-findings.md` (the research), and the rows are in
> `layout.json` "save" (`python3 tools/savelayout.py show`).
> - **Patches.** Seven choke-point patches replace the per-site remap of this section (VERIFIED, write trace over
>   whole sessions: every store in its writer's rows, every load from RAM). Fusion: its write routine `SramWrite`
>   (0x08004C54) becomes a firewall for Fusion's rows; the start-up validation leaves the backup slot alone
>   (0x0807FC0C) and validates files A and B only (0x0807FCEE). Aria: write, read and verify (0x080D81A4, and the
>   words at 0x080D8280 and 0x080D82BC) go through a constant shift of 0x4A00 into Aria's window and see zeros
>   outside it; the format routine (0x08001004) formats Aria's rows only. The L+R erase prompt is gated at
>   0x08000824.
> - **Layout.** Two adventure files. Fusion file f: committed copy in the main slot, live copy in the backup slot
>   (so Fusion's own second backup generation is given up). Aria file f: committed copy in slot 2f, live copy in
>   slot 2f+1. Aria's global data is 8 bytes (0x1AF8-0x1AFF in Aria's offsets), not a 0x47C slot. Fusion writes
>   0x7000-0x70BF and 0x7FE0-0x7FEF at every start-up; they are Fusion's rows. The kernel directory is a 32-byte
>   record at 0x0100 with a backup at 0x6D00. Fusion's file C and Aria's third file are unusable.
> - **Pending the lead:** the two-file choice (it costs Fusion's backup generation), and the rule that a cold boot
>   starts a new adventure until a front end exists. **Not built:** the native-save commit hooks, the shared block's
>   contents, the handoff record in SRAM (the hand-over uses a 3-byte token in IWRAM instead).
> - A save file of the original Aria of Sorrow is destroyed by this layout (its offsets fall in Fusion's rows); an
>   original Fusion save keeps files A and B (VERIFIED in the emulator).

**Facts the layout is built on** (each tagged; not all are verified).
- **Fusion erases at every boot**, so at every crossing into Fusion: 0x0200-0x6DFF, and the blocks at 0x7000, 0x7100 and
  0x7F00, were reset to 0xFF over foreign contents, while 0x0100-0x01FF, 0x6E00-0x6FFF and 0x7200-0x7EFF kept foreign
  bytes (VERIFIED, review-combined-rom R1/R2). That the reset happens *because* the contents do not validate is
  INFERRED; the validation code is unread (SP-02).
- **Fusion's file interleave** is A at 0x0200, A-backup at 0x1400, B at 0x2600, B-backup at 0x3800, C at 0x4A00,
  C-backup at 0x5C00: `sSaveDataSramPointers` = 0x200 + 0x1200 × {0, 2, 4} and `sSaveDataSramBackupPointers` =
  0x200 + 0x1200 × {1, 3, 5} (VERIFIED, mf `src/data/generic_data.c`). 0x0200-0x6DFF is exactly these six copies.
- **A native Fusion save writes both copies:** mf `src/sram_misc.c` has `WriteMostRecentFileToSram` and
  `WriteMostRecentFileBackupToSram` (VERIFIED, read). The second copies from a separate EWRAM backup buffer. Because
  this layout gives the backup address the role "live copy", a native save would overwrite the live copy with the
  committed one; SP-02 must redirect it (patch 6 below).
- **Fusion's L+R boot branch** opens "erase all saved data?", and "Yes" erases all of SRAM (VERIFIED, R4).
- **Fusion keeps a full 32 KiB SRAM mirror** in EWRAM at 0x02038000-0x0203FFFF (VERIFIED, report 01). Whether any save
  path writes the whole mirror back is unknown (SP-02).
- **Aria zero-fills all 32 KiB on first boot**, when the 16-byte magic at its SRAM base is missing, then writes the magic
  and a byte at base+0x1AFC (VERIFIED, combined-rom E9). The wipe is the function at 0x08001004 and the magic check is
  at 0x08001094. The literal scan found 49 literals and the R3 scan found 3 `movs/lsls` sites (0x08001008,
  0x08001068, 0x080010A2); those 52 sites exist (VERIFIED, R3). **Whether they are all** is UNVERIFIED: an address
  computed by adding to a base register would escape both scans (review-combined-rom M3). Only the SP-02 write trace,
  or a full disassembly of the save code, settles completeness.
- Aria's slot stride is 0x47C; slot n is at base + 0x10 + n × 0x47C; its global slot 6 is at base + 0x1AF8 (VERIFIED).
- **Aria's slots 3-5 are not known to be unused.** Report 03 says the six slots are "3 files + 3 quicksaves", and
  report 10 (section 3.6) says "each file has a main slot and a sleep/suspend slot". So vanilla Aria has a write
  path into slots other than the three file slots. The combined-rom study called slots 4-5 "spare" without evidence,
  and version 2 of this document inherited that. "Slots 4-5 unused" is **REFUTED as stated / UNVERIFIED**: which
  code writes a suspend or quicksave slot, and which slot index it computes, is unknown (SP-02).

**Required patches** (the "must-patch list"; AD-09):
1. Fusion's boot validation and erase touch only Fusion-owned ranges (table below). The function is probably asm, not
   in mf's C files (SP-02 locates it).
2. Fusion's L+R erase menu is unreachable whenever the kernel directory is valid; on a cold first boot it may stay.
3. Aria's SRAM base moves by +0x4A00 at every site the literal and `movs/lsls` scans and the write trace find (52
   known so far).
4. Aria's wipe is restricted to Aria-owned ranges (0x4A00-0x5BFF and 0x64F8-0x6973), so it never touches the shared
   blocks inside its old slots 4-5.
5. **Aria's suspend/quicksave writes.** SP-02 finds every Aria path that writes a suspend or quicksave slot, by index
   arithmetic as well as by literal, and either patches it to the slot-role table (so it writes only slots 0-3 under
   their roles) or disables it. If such a path cannot be confined, the shared blocks F1-C and F1-L move out of
   0x5C00-0x63FF into kernel space that survives Fusion's boot (0x7600-0x77FF plus a reclaimed range, which forces the
   one-file fallback below).
6. **Fusion's backup write.** Patch or redirect `WriteMostRecentFileBackupToSram` (and the reverse direction, any load
   or repair that copies the backup over the main copy) so that a committed save never overwrites the live copy and a
   live write never overwrites the committed copy.
7. Validation: an SRAM **write trace** in both games (save, load, new game, erase, death, game over, ending, soft reset,
   crossing, and Aria's suspend/quicksave if it exists) over SRAM pre-seeded with a non-0xFF pattern, which the first
   study's E9 run could not see. Exit criteria include **"Aria never writes 0x5C00-0x64F7"** and "each engine writes
   only its own ranges".

**Layout.** F1 and F2 are the adventure files; C is the committed copy and L the live copy.

| SRAM range | Size | Owner and content | Survives an *unpatched* Fusion boot? |
|---|---|---|---|
| 0x0000-0x00FF | 0x100 | Fusion header (native) | Fusion-owned |
| 0x0100-0x01FF | 0x100 | **Kernel directory:** magic, layout version, seed hash, valid flags per file, last file, sequence numbers | yes (VERIFIED) |
| 0x0200-0x13FF | 0x1200 | F1-C Fusion struct (native file A) | Fusion-owned |
| 0x1400-0x25FF | 0x1200 | F1-L Fusion struct (file A backup address, role redirected) | Fusion-owned. **Main/backup repair semantics unknown** |
| 0x2600-0x37FF | 0x1200 | F2-C Fusion (file B) | Fusion-owned |
| 0x3800-0x49FF | 0x1200 | F2-L Fusion (file B backup) | Fusion-owned |
| 0x4A00-0x4A0F | 0x10 | Aria magic (moved from 0x0000) | **no** (vanilla Fusion file C area) |
| 0x4A10-0x5BFF | 4 × 0x47C | Aria slots 0-3 = F1-C, F1-L, F2-C, F2-L (0x4A10, 0x4E8C, 0x5308, 0x5784) | no |
| 0x5C00-0x63FF | 2 × 0x400 | Shared blocks F1-C, F1-L (inside Aria's old slots 4-5, 0x5C00-0x64F7, which vanilla Aria may write as suspend/quicksave slots: patch 5). Kernel-owned | no |
| 0x6400-0x64F7 | 0xF8 | reserved (kernel) | no |
| 0x64F8-0x6973 | 0x47C | Aria global slot 6 | no |
| 0x6974-0x697F | 0x0C | unused | no |
| 0x6980-0x6D7F | 0x400 | Shared block F2-C. Kernel-owned | no |
| 0x6D80-0x6DFF | 0x80 | reserved (kernel) | no |
| 0x6E00-0x6FFF | 0x200 | Kernel directory backup copy | yes |
| 0x7000-0x71FF | 0x200 | Fusion misc (0x7000, 0x7100; semantics unread) | Fusion-owned |
| 0x7200-0x75FF | 0x400 | Shared block F2-L. Kernel-owned | yes |
| 0x7600-0x77FF | 0x200 | reserved (kernel) | yes |
| 0x7800-0x7FFF | 0x800 | Fusion misc (0x7800 and 0x7FE0 literals; 0x7F00 block erased at boot) | Fusion-owned. The review advises treating 0x7800+ as Fusion's because of the 0x7800 literal |

Ownership summary: **Fusion** 0x0000-0x00FF, 0x0200-0x49FF, 0x7000-0x71FF, 0x7800-0x7FFF. **Aria** 0x4A00-0x5BFF,
0x64F8-0x6973. **Kernel** everything else. Each patched engine may erase only its own ranges.

**First boot of the cartridge (blank or foreign SRAM).** The kernel boot selector finds no valid directory, writes the
directory and its backup and formats the shared blocks. It then enters the start engine; each patched engine formats
only its own ranges the first time it finds its own magic missing. Because the Aria wipe is restricted (patch 4), the
order of first entry into the two engines does not matter. A bad directory falls back to the backup copy.

**Fallback to one adventure file.** Slot 6 is not a reason for the fallback: whether Aria finds slot 6 by stride or by
a literal, it moves with the remapped base either way. The fallback is needed if SP-02 shows that Fusion's repair
logic fights the live copy and cannot be redirected (patch 6), or that an Aria suspend/quicksave path cannot be
confined (patch 5). Then use one file: that frees Fusion file B and its backup (0x2600-0x49FF) and Aria slots 2-3,
which leaves room for the shared blocks outside Aria's old slots. Nothing yet *guarantees* that Aria never writes
slots 4-5: the slot-role table and the bypassed Aria file select are intended to, which is ASSUMED until patch 5 and
the write trace show it.

**Shared block, 0x400 per copy (budget INFERRED; the draft's total of 0x340 was an addition error and included park
records that are now removed).**

| Part | Size |
|---|---|
| header (magic, version, sequence number, CRC16) | 0x10 |
| seed hash | 0x10 |
| world state: active engine, active hero, stage capabilities, swap pip/cooldown state, swap-input mapping | 0x10 |
| handoff record (meaningful in L copies only; section 4.1) | 0x20 |
| CGI: item bits and counters, location bits for both games (about 252), events, boss bits, discovered-link bits (≤ 64 links), multiworld receive counter | 0x100 |
| Soma hero record: image of Aria's player block 0x0201325C-0x020133EB (0x190) plus statuses and extras | 0x1A0 |
| Samus hero record: MARS `gEquipment` layout, beam and missile selection, statuses and flags | 0x40 |
| **total** | **0x330** (0xD0 spare) |

**Write discipline.** Byte writes from a WRAM-resident routine, with IME off. The handoff record is written last. The
sequence number stops a stale handoff replaying. A bad CRC boots the committed state. **Identification:** all
accesses are 8-bit inside 0x0E000000-0x0E007FFF; both games' `SRAM_` ID strings remain, so mGBA autodetects 32K SRAM
(VERIFIED rule). Never use 64 KiB or Flash.

### 3.3 RAM while Aria is the running engine

| Region | Use | Tag |
|---|---|---|
| EWRAM 0x02000000+ | Aria reaches it as `[0x084F0B14] + offset` (combined: the literal moves, the value stays 0x02000000) | VERIFIED |
| 0x02000014, 0x02000016 | held and newly pressed keys (KEYINPUT bits) | VERIFIED (swap study E2) |
| 0x02000064/65, 0x020000A1 | Menu/transition state and sub-state (1 = in play, 3 = door, 4 = map, 8 = teleport; "MenuState" in report 10 is a GH label, pending Q11); `GameMode` | VERIFIED |
| 0x02000360-0x0200037F | pickup flags (bit = var A), then boss flags from 0x0200037E | VERIFIED (pickups); boss flags INFERRED |
| 0x020003F8-0x02000400 | teleport fields (room, camera, screen) | VERIFIED |
| 0x020004E4-0x02007863 | 0xE0 entities × 0x84; slot 0 = player; 0x02-0x11 weapons and helpers; 0x16-0x19 HUD | VERIFIED |
| 0x0200A074-0x0200A09E | room flags, camera (0x0200A098/9C, 16.16) | VERIFIED |
| 0x0200E0D0, 0x0200F0C0 | decompressed collision; 16 px dynamic-box bitmap | VERIFIED |
| 0x020121DC, 0x02012FF0 | OBJ palette buffer; OBJ VRAM slot table (16 slots) | VERIFIED |
| 0x02013110, 0x02013168 | player entity pointer; the pointer enemies target | VERIFIED |
| 0x02013110-0x020133EB | globals and the player block (`JuliusMode` 0x02013266, HP/MP 0x0201327A) | VERIFIED |
| up to about 0x02025554 | highest statically referenced EWRAM | INFERRED |
| **0x02030000-0x02030FFF** | **Samus cache block** (her runtime state plus 1 KiB of OAM staging) while Samus is active in Aria; refilled from her hero record | Proposed. Room-0 canary: 0 bytes written in 0x02025560-0x0203FFFF (VERIFIED). Whole game unwatched: SP-08A (a watch over a boss, a cutscene, the map, a save and an area load) is a **blocking gate** for SP-12 and any Samus C work beyond SP-05 (review-samus-in-aria #10) |
| 0x02031000-0x02031FFF | Option (d) only: IWRAM overlay swap buffer for Fusion's Samus globals | Proposed; SP-05 |
| **0x0203E000-0x0203EFFF** | **Kernel RAM in Aria:** SRAM routine copy, swap request queue, handoff state, shared-block mirror (CGI and both hero records) at a fixed address for trackers | **Provisional for M1/M2**: inside the room-0 canary's untouched range (VERIFIED); M1 re-checks it with a short canary run (≤ 60 s) over a door, the map and a save. Confirmed or moved by SP-08K before M3 |
| 0x0203F800-0x0203FA8F | Used by the swap spike as debug RAM only. Not reserved for production | VERIFIED spike use |
| IWRAM 0x03000058, 0x03000C58 | sprite list; shadow OAM | VERIFIED |
| IWRAM 0x03001A58, 0x03002CB0+, 0x03003CD0 | hit/hurt box table; player-code IWRAM block; IRQ handler | VERIFIED |
| IWRAM stacks | sys 0x03007F00, IRQ 0x03007FA0 | VERIFIED |
| Free IWRAM | **none reliable** | INFERRED (report 10) |

**Hero state in Aria.** Soma's record is authoritative in the native player block while Soma is active; it is copied
to the kernel mirror at swap-out, crossing and save. Samus's runtime state lives in her cache block and her persistent
state in her record in the mirror. Under option (d), Fusion's Samus globals are swapped into their native IWRAM
addresses only for the duration of her update.

### 3.4 RAM while Fusion is the running engine

Fusion's `InitializeGame` DMA-fills all EWRAM and all IWRAM except the top 0x200 bytes before reading SRAM (VERIFIED),
so every kernel structure below is rebuilt from SRAM at each entry.

| Region | Use | Tag |
|---|---|---|
| 0x02010000+ | cutscene and decompression buffer base (length unknown) | VERIFIED use; extent unknown |
| 0x0201C000 | `gSpriteGfxBackup` | VERIFIED (linker script) |
| 0x02024000-0x020253FF | DMA0/HBlank effect buffer (likely 2 × 0xA00). **Not free** | VERIFIED use |
| 0x02026688.., 0x02029688.., 0x0202C688.., 0x0202F688.. | clipdata and BG0-BG2 map buffers; tails used in bigger rooms | INFERRED |
| 0x02032000-0x02032FFF | BG3 map | INFERRED |
| 0x02037200 | MARS minor-location flags | VERIFIED |
| 0x02038000-0x0203FFFF | Fusion's SRAM mirror (0x8000) | VERIFIED |
| IWRAM 0x03000140, 0x03000960, 0x03000DE8 | `gSpriteData`; `gProjectileData` (16 × 0x20); `gOamData` | VERIFIED |
| IWRAM 0x030006B4, 0x03000BE8 | MARS major-location bits; IRQ handler | VERIFIED |
| IWRAM 0x03001244, 0x03001310, 0x03004D28 | `gSamusData`; `gEquipment`; `gSamusPalette` | VERIFIED |
| IWRAM 0x03003658-0x03003D5C | sound code | VERIFIED |
| IWRAM 0x03005630-0x030079FF | MARS's declared free pool. MARS uses part of it (for example 0x03005671), and the stacks grow down into it | VERIFIED declared; use unaudited |
| IWRAM stacks | user 0x03007E60, IRQ 0x03007FA0 | VERIFIED |
| **0x02033000-0x020334FF** | **Kernel RAM in Fusion** (about 0x500: RAM-resident SRAM routine, handoff state including the exit hook's foreign-link index, swap request queue, shared-block mirror) | **Provisional for M1/M2.** Untouched by the soma study's canary run (two doors, pause and map, vanilla Fusion; VERIFIED, reproduced by its review C10). Report 01's map lists decompressed maps up to 0x02033FFF, so M1 re-checks this slice on the MARS image with a short canary run (≤ 60 s) through a large room, a save and an elevator. If it is touched, the fallback is a small slice of MARS's IWRAM pool after the MARS audit. Confirmed or moved by SP-08K before M3 |
| **Soma block (3-6 KiB)** | **Not yet assigned.** Candidates: 0x02017FE0-0x0201AFFF (12 KiB, the study's best candidate; unknown until watched) and 0x02033500-0x02033FFF (2.75 KiB, too small alone). Decided by SP-08F | — |

**Hero state in Fusion.** Samus's record is authoritative in `gEquipment` and her selection state while she is active.
Soma's runtime state lives in the Soma block; each frame, before Fusion's camera, door and sprite code run, he writes
`gSamusData` (position, direction, velocity, a neutral pose, draw distances). His persistent state lives in his record
in the kernel mirror. His tiles are DMA'd from Aria's uncompressed pages in ROM, so he needs no RAM tile buffer
(INFERRED).

---

## 4. Runtime sequences

### 4.1 Crossing (engine X to engine Y)

> **As built, 2026-11-11 (this note outranks the table below it).** A crossing exists and is measured; the record is
> `m1-crossing-prototype.md`, `m1-fusion-track.md`, `m1-aria-track.md` and `m1-shared-save.md`. Differences from the
> sequence below, all VERIFIED in the emulator only (mGBA 0.10.5, HLE BIOS):
> - **Steps 4-6.** No `RegisterRamReset` and no forced blank (forced blank shows white): the kernel quiesces the
>   hardware itself, shows a black backdrop with no layers, and both engines clear their own RAM at start-up. The
>   pending arrival is a 3-byte token at IWRAM 0x03007FF4, not a record in SRAM. The only BIOS call is Halt, used to
>   enter the target at a fixed scanline.
> - **Step 2.** Each engine writes its live copy with its own save routines before the hand-over and marks it valid
>   in the kernel directory; the shared block, hero records and CGI do not exist yet.
> - **Steps 9a and 9b.** Fusion's entry hook is in `InitializeGame`'s epilogue (0x0800088A), after the L+R test; a
>   fresh arrival uses the new-file path and a resumed one Fusion's own continue path. Aria's entry is through the
>   game-mode jump table (the word at 0x08000558) and a resumed arrival uses Aria's own slot load. Neither shows a
>   location banner yet.
> - **Budget.** Measured: 29 black frames to the castle and 16 back; the hero responds 50 and 28 frames after the
>   exit trigger. The checks fail a crossing over 60 black frames.
> - **Not built:** the crossing hero policy (the prototype is "bound"), refusal of a crossing, the front end and
>   every path into it (section 4.5), the banner, death and reload (section 4.2).

| # | Who | What | Tag |
|---|---|---|---|
| 0 | Trigger | One of: a boundary exit (seed table, section 7.3); a death reload (section 4.2); a front-end "Continue" (section 4.5); a debug trigger in dev builds | design |
| 1 | X, native | The ordinary door fade-out. Optional one-line banner ("SRX tube → Dance Hall") drawn during the black hold | INFERRED |
| 2 | Kernel via veneer | IME off. X's **own** save routine writes X's struct to the live copy (slot role redirected). The active hero's record and the CGI are written to shared-L | INFERRED |
| 3 | Kernel | Applies the seed's **crossing hero policy** (AD-25): keep the hero, hand over to Y's native hero, or (decided before step 1) refuse the crossing with the native locked behaviour. The kernel only executes the policy the seed names. At the first playable the policy is Bound, so the hero always changes | design |
| 4 | Kernel | Writes the handoff record **last**: {magic, seq, target engine, arrival-end id, area/sector, room, door, x, y, facing, pose, active hero, CRC} | INFERRED |
| 5 | Kernel (ARM, from ROM) | Quiesce: X's own sound stop (Aria `m4aMPlayAllStop` + `m4aSoundVSyncOff`; Fusion's equivalent), SOUNDCNT_X off; DMA0-3 off, sound FIFO DMAs first; timers off; IE = 0, IF cleared; forced blank | INFERRED |
| 6 | Kernel | `swi 0x01 RegisterRamReset` (clears EWRAM, IWRAM except the top 0x200, palette, VRAM, OAM, registers); it runs from ROM | INFERRED; emulator HLE BIOS only |
| 7 | Kernel | System mode, then `bx` to Y's start-up code: 0x080000C0 (Fusion) or 0x088000C0 (Aria, combined) | VERIFIED that Aria starts at its moved base (combined-rom E3) |
| 8 | Y init, patched | Y's own RAM clear, IRQ install, WAITCNT, audio init, SRAM read, with the must-patch list applied (section 3.2) and Aria's boot-time key checks audited | must-patch list |
| 9a | Fusion entry hook (AD-08 vector) | Validate the handoff. Load the live Fusion struct through Fusion's own load path. Project the CGI. Load the active hero's record (Samus native, or Soma into the Soma block). Set area, `gLastDoorUsed` and offset 0, and enter room load (MARS start-location hook 0x08064E38 is the precedent). Set flag 0x40 so the location banner shows | not run (SP-01, SP-22) |
| 9b | Aria entry hook at the boot-logo state (vanilla 0x08002B54) | Validate. Load the live Aria slot. Project the CGI. Load the hero record (Soma native, or Samus into her cache block). Enter the target room through the teleport fields with the arrival record {room, camera x/y, player x, **player y**, facing}; Aria inherits y from the previous room, so the record must supply it. Force the "previous sector" to an invalid value so the area banner fires | room entry about 10 frames (VERIFIED); the rest unrun. Teleport-path arrival at a room edge is not yet compared with a real door arrival (world review) |
| 10 | Kernel in Y | **Input latch:** set "previous keys" to the keys held now, so keys held through the fade do not count as new presses; swallow input until fade-in ends. Clear the handoff magic once the hero is controllable | INFERRED |
| — | **Budget** | Fade-out to control ≤ about 1 s (lead). **Unmeasured.** SP-01 measures each engine's cold "load save → hero controllable" path first, Fusion first. The in-engine parts are measured: Aria door transition 11-15 frames, Fusion area-connection fade about 15 frames (VERIFIED, world study E2/E3) | review wins over the study's 0.4-0.9 s |

**Music.** Each crossing restarts the music because the driver is re-initialised; the arrival plays the destination's
native track (Aria sector table 0x084F106C, Fusion room `musicTrack`) (VERIFIED for in-engine transitions).

**Failure handling.** A bad handoff CRC or sequence number boots Y from the committed state. A power cut before step 4
leaves the previous consistent state. An engine entry hook that finds **no valid handoff record** does not fall
through to its native title: it hands over to the kernel front end (section 4.5). Soft reset, game over and the
endings are covered in section 4.5; version 2's statement that Fusion's soft-reset chord re-enters Fusion and resumes
the adventure was wrong (Fusion's `SoftReset` goes to its own title, VERIFIED from mf).

**Crossings are refused** while an escape timer runs or a scripted lock is active; the exit plays the native "locked"
behaviour (AD-42).

### 4.2 Death and reload

> **As built, 2026-11-11 (this note outranks the text below it).** Built and proven in the emulator; the record is
> `m1-front-end.md`. A save at a statue or a station is a commit: the saving engine wraps its own write between the
> kernel's begin and commit calls (Fusion at `Sram_QuickSave`, 0x0807F3AC; Aria at `SaveData_SaveSlotToSram`,
> 0x08013620), the kernel makes the other engine's committed copy equal to its live copy, and the directory is
> written last, with a journal so a power cut leaves the old save or the new one. A death runs the engine's own
> death sequence and then goes to the kernel's restore entry (Fusion's game mode 8; Aria's game mode 5 before GAME
> OVER is drawn), which makes both live copies equal to the committed ones and continues the engine the save was
> made in, at the save point. There is no "continue" card. Dying before the first save starts the adventure again.
> There is no shared block yet, so "item bits roll back with the items" holds only as far as each game's own save
> holds them.

The kernel copies committed to live for both worlds and the shared block, then enters the engine named in the
committed shared block, which may be the other engine, through steps 5-10. Item location bits roll back with the items,
so nothing can be both kept and collectable again.

**Where death is caught.** Both engines' native game-over flows end in a title screen, a file select or a reload
prompt. The kernel hooks the **entry** of each engine's game-over state (Fusion's game-over game mode; Aria's game-over
state) and runs the reload above instead, after an optional short kernel-drawn "continue" card that has no file or
save choices. Which native states these are, and whether any of them writes SRAM, is part of SP-25 and the SP-02
write trace. Status: design; nothing has run.

### 4.3 In-place swap (one body; no engine handoff)

**The swap service contract (both engines).** One service per engine, called only from a **main-loop hook after input
is read**, through a **request queue** (the spike's HUD-entity hook pauses for 117 frames during area banners, VERIFIED,
and deleting the running HUD entity from inside its own update is fragile; review M4). Steps:

1. **Predicates** (AD-33): refuse, defer (stay queued until the first legal frame) or allow.
2. **Snapshot** the outgoing hero's persistent record, including status effects (closes the double-swap status cure;
   review M2).
3. **Release** everything the outgoing hero owns, from a **per-character resource list**, not a slot range: entity slots,
   OBJ VRAM slots, palette rows, affine slots, live projectiles and projectile proxies (Samus's proxies sit in the
   particle range 0x49-0xCF, outside 0x01-0x11).
4. **Reserve and create** the incoming hero from its own record at the placement the placement test returns (section
   4.3.2), with OBJ VRAM and palette availability checked first (AD-32). Velocity zero, facing kept, no i-frames
   granted, momentum, shinespark and speed-boost charge cleared.
5. **Redraw the HUD** for the incoming hero.

The visible swap cost (a swirl of about 20 frames during which the hero can be hit, and a pip that refills) is a
transitional state the engine must implement: who owns the hitbox, which sprite shows and what input does during it
(review M3). Its length is seed data; 0 frames is legal.

#### 4.3.1 Aria sequence (mechanism shown for Soma ↔ Julius by spike variant v1; each step tagged)

"v1" = run in the swap spike's variant v1 (`feasibility-character-swap.md` 1.2), which was triggered from the HUD
entity's update and wrote `JuliusMode`. "design" = not run. Provenance: D = DSVEdit name, DS = diamondsoul's own
symbols or RAM map, N = neutral description (the only name source is a GH label, pending Q11).

| # | Step | Identifiers (provenance) | Tag |
|---|---|---|---|
| 1 | Guard: menu/transition state 0x02000064 == 1; predicates | 0x02000064 (N) | guard: v1; predicates: design |
| 2 | Save screen position +0x40/+0x44 (16.16) and facing (+0x58 bit 6) | | VERIFIED (v1) |
| 3 | If the outgoing hero is Soma: blue-soul entity clear 0x0802DFF0, **before** the selector changes (it returns at once unless `JuliusMode` = 0) | 0x0802DFF0 (N) | VERIFIED (v1) |
| 4 | Snapshot the outgoing record (Soma: the 0x190-byte block 0x0201325C) | | VERIFIED (v1 saved and restored the whole block). A per-hero record that also carries status effects: design |
| 5 | Delete the HUD entity and slot 0 | `DeleteEntity` 0x08000E14 (D) | VERIFIED (v1) |
| 6 | Purge the outgoing hero's entities from its resource list (spike: slots 0x01-0x11, each through the sprite-graphics release 0x0803E6BC, then `DeleteEntity`) | 0x0803E6BC (N), 0x08000E14 (D) | VERIFIED (v1) clean over 20 rapid swaps for the slot range; per-character resource list: design |
| 7 | **Write the hero selector (AD-13), never `JuliusMode`**; call the player create 0x0801487C (create table indexed by the selector) | `JuliusMode` 0x02013266 (DS RAM map); 0x0801487C (N; report 10 also carries a GH label, pending Q11) | create call: v1. Writing a selector instead of `JuliusMode`: **design** (v1 wrote `JuliusMode`; review wins, M6); needs SP-06 |
| 8 | Restore the record (the create writes into the shared player block: equipment 0x02013268/69/6C, ability bits 0x02013396, the word at 0x02013260, the soul list 0x02013144) | | VERIFIED (v1) |
| 9 | Restore position and facing | | VERIFIED (v1) |
| 10 | Free the outgoing hero's OBJ VRAM allocations and restore borrowed palette rows | `LoadOBJTilesGfx` 0x0803B800 (D) | **design; not done.** The allocator path is under 0x0803B800 (type-dependent 0x08039E90, 0x0803A1E8, 0x0803A544). 0x0803AFB8 is a **lookup** of already-loaded graphics, not an allocator; freeing its result would free shared graphics such as the HUD's (review wins). Whether the allocator dedupes or refcounts must be checked before anything is freed (SP-14) |

The main-loop trigger and the request queue that replace v1's HUD-entity hook are design (SP-16).

Cost: 36-53 scanlines (16-23% of a frame) for Soma/Julius creates in two light rooms; no lag frame (VERIFIED). A Samus
create in a busy or boss room is unmeasured (SP-13).

Stale objects: Aria cutscene events choose their branch when created at room load; pickups decide at spawn
(VERIFIED code reads). Handling: read traits at collect time; per-room `deferUntilEvent`; or the **same-room reload**
fallback (AD-32).

#### 4.3.2 Placement test

`fits(hero, pose, x, y)` is true when every sample point of the hero's **terrain box for that pose** is non-solid
(Aria: every 8 px through `FUN_08001A00`, slopes through `FUN_08001B40`, dynamic boxes through the 16 px bitmap; Fusion:
every 16 px through `ClipdataProcess`). The service tries a pose ladder (Samus: stand 31 px, crouch, morph 15 px if
owned; Soma: stand 32 px, crouch 16 px, slide pose or bat if owned) and nudges of 0, ±4, ±8 px that never pass through a
wall. If nothing fits, the swap is refused. The test is deterministic and is run offline by the generator to tag
`swapSafe` nodes. **Terrain boxes are unmeasured for both heroes** (SP-15).

#### 4.3.3 Fusion sequence (design only; nothing has run)

Fusion has no player entity: Samus *is* the globals. The swap is a mode flip of a new `gCharacter` byte plus a stash:
guard (`SUB_GAME_MODE_PLAYING`, `gPoseLock` == 0, no forced pose); stash the outgoing record; clear the outgoing hero's
projectiles and particles (`gProjectileData` status = 0) or Soma's weapon and soul instances; set `gCharacter`; init the
incoming hero at the feet position (`SamusSetPose` per the placement test, or `SomaInit`); reload OBJ tiles 0x00-0x7F and
palette 0; redraw the HUD. About one frame (INFERRED). It depends on the Soma proxy (SP-07) and his RAM home (SP-08F).

### 4.4 Two bodies: out of scope

By the lead's decision ("One body", 2026-11-10), this architecture contains **no** parked partners, park records,
swap-to-partner across engines, "Call partner" action, Regroup, two-agent generator search or "Separate Paths" mode, and
spends no SRAM, engine work or roadmap time on them. The documents and sections that describe them are listed as
superseded in the preamble (`loops/duo.md` in full; the two-body parts of `gameplay-loops.md` and
`feasibility-character-swap.md`). If the lead asks for them later, start from `feasibility-character-swap.md` section 5.

### 4.5 Front end and exits from play

> **As built, 2026-11-11 (this note outranks the text below it).** The kernel's new/continue screen exists
> (`m1-front-end.md`): two files with New, Continue and Erase, drawn by kernel code with the project's own font; no
> seed hash or build version on it yet. On images with the screen, Fusion's soft reset, title, erase menu and file
> select, and Aria's Konami logo, title and file select, go to the kernel's reset entry; Aria's soft reset reaches
> the screen through the BIOS as designed (VERIFIED in the emulator, also with the chord held). Deaths are as in the
> 4.2 note. Aria's SLEEP menu item is refused with the game's own message. **Not built:** the endings (untouched and
> untested), the goal plumbing of item 3, and anything for MARS's own "warp to start".

The directives forbid a title screen, logo, save or load prompt or menu at a crossing, and the save design assumes one
adventure owns the whole of SRAM. Both are broken if the player can reach either game's native title or file select:
Fusion's three-file select offers "New game", copy and erase on files B and C, which would overwrite F2-C/F2-L, Aria's
slots and the shared blocks. This section closes every route.

**1. The only file UI is the kernel's** (AD-45). At cold boot the kernel boot selector shows a kernel-owned title and
adventure-file select, drawn by kernel code before either engine runs:
- title: the combined game's name, the seed hash (pipeline step 6 draws it here and on the file screen, nowhere else),
  build version;
- files F1 and F2 (F1 only under the one-file fallback): New, Continue, Erase (with a confirmation that names what is
  lost; it resets that file's Fusion struct copies, Aria slots and shared blocks, each through its owner's range).
  Copy is left out of 1.0;
- New writes a fresh shared block, marks the file valid in the directory and enters the seed's start engine through
  the warm-entry path (section 4.1 steps 5-10) with a "new game" handoff record; Continue enters the engine the
  committed shared block names.
The M0 dev menu is the first version of this screen. Status: design; effort 1-2 aw (judgement).

**2. Every reset path reaches the kernel.**

| Path | What happens in vanilla | Patch | Tag |
|---|---|---|---|
| Fusion soft-reset chord | `SoftresetCheck` sets `GAME_MODE_SOFT_RESET`; `SoftReset()` re-inits RAM, calls `Sram_ReadAll` and sets `GAME_MODE_TITLE` | Replace the `GAME_MODE_SOFT_RESET` handler (or the tail of `SoftReset`) with a jump to the kernel's reset entry: quiesce, `RegisterRamReset`, kernel front end | VERIFIED vanilla path (mf `src/softreset.c`); patch is design |
| Fusion reboot | `AgbMain` breaks out of its loop when `gRebootGame` is set and returns to crt0, which runs `b _start` (0x080000C0), Fusion's own start-up | Fusion's entry hook already runs on every start; with no valid handoff record it hands over to the kernel front end instead of Fusion's title. The only `gRebootGame` setter found in mf's C is the erase-SRAM menu, which is unreachable anyway (patch 2) | VERIFIED read (mf `src/agbmain.c`, `asm/crt0.s`); other setters in asm unchecked |
| Fusion title / file select reached any other way | Game over "quit", ending, credits end in `GAME_MODE_TITLE` (INFERRED from mf mode flow) | The `GAME_MODE_TITLE` and file-select handlers jump to the kernel front end. This is the backstop for routes not yet found | design |
| Aria soft-reset chord | `SoftResetCheck` in the main loop, then `SoftReset(RESET_ALL)`: `svc 1` (RegisterRamReset) then `svc 0` (BIOS SoftReset) | BIOS SoftReset jumps to 0x08000000 when the flag byte at 0x03007FFA is 0, which is word 0 of the combined header, the branch to the kernel. No patch needed if the flag is 0. Neither engine is known to set it; SP-25 checks that, and if one does, Aria's `SoftReset` call is patched to jump to the kernel directly | VERIFIED read (cvaos `src/main.c`, `asm/libagbsyscall.s`); the BIOS rule is standard GBATEK behaviour, INFERRED for this image; **the chord has not been run** (SP-25) |
| Aria title / file select reached any other way | Game over and the ending return to title (INFERRED) | Aria's title and file-select states jump to the kernel front end | design |

Soft reset from play returns to the kernel title, where Continue resumes the committed state (AD-11). It never resumes
the live state: a soft reset is how a player abandons an unsaved stretch.

**3. Game over, continue and endings.** Game over in either engine is caught as in section 4.2. Each engine's final
boss defeat and ending sequence is hooked to the goal (Two Hearts by default):
- the defeat sets that finale's boss bit in the CGI and commits a save;
- if the goal is not yet met, the native ending does not run; the player is returned to a playable state in that
  world (for Fusion, after the escape sequence completes; for Aria, outside the final area). Exactly where is
  per-engine design work in SP-25;
- when the goal is met, the native ending and credits of the engine where it was met play, followed by a kernel "adventure
  complete" screen with the seed hash and time, then the kernel front end. Native "clear data" writes go through the
  slot-role table and appear in the write trace.

**4. Native file selects are unreachable**, by four means together: entry hooks skip logo, title and file select on
every warm entry; entry with no handoff record goes to the kernel; the native title and file-select handlers are
patched to jump to the kernel; Fusion's L+R erase menu is disabled while the directory is valid.

Work items: SP-25 (below) in M1 for resets and game over; endings in M3 with the Two Hearts plumbing. M1's exit
criterion includes "soft reset and death from both engines show no native title, file select or prompt".

---

## 5. The two character ports and their adapter boundaries

Both ports implement one shared **Hero Interface**, so damage, death, pickups, HUD and swapping follow the same rules
on both sides.

| Hero side | Host side |
|---|---|
| `update(input)`, `draw()`, `onDamage(amount, dir)`, `serialize()` / `deserialize()` (hero record), `fits(pose, x, y)`, `attackBoxes()`, `resources()` (the per-character release list) | `collide(x, y)` and surface queries, `hitPass(attackBoxes)`, `grant(itemId)` through the CGI, `hudShow(stats)`, `playSfx(id)`, `objSlots()` / `palRows()` with an availability check, `deathHook()`, a proxy write (the host's player fields) |

### 5.1 Samus in Aria

| Boundary | Adapter (Aria side, vanilla addresses) | Status |
|---|---|---|
| Player slot | Slot 0, update and draw replaced. A "Soma proxy" writes +0x40/+0x44 (screen position, 16.16), +0x48/+0x4C, +0x0A, +0x10..13, +0x1E, +0x58, and the hurtbox through `SetHurtbox` 0x080428F0 | which fields Aria really reads: SP-06 |
| Selector | Separate hero-selector byte (AD-13), 3-entry create/update tables replacing 0x084F10AC/B4, traits byte (pickups, souls, menus, cutscenes, starting stats 0x08033DB2, growth 0x08033E76) | census: SP-03/SP-06 |
| Collision | Clip bridge over `FUN_08001A00` and `FUN_08001B40`; exact surfaces (`AriaFloorY`, `AriaCeilingY`, `AriaWallX`); breakable-wall boxes come free | re-grid: SP-12 |
| Damage in | Hook on `DamagePlayer` 0x08021654, Aria damage converted to energy (scale is a design value) | SP-06 |
| Damage out | Each live Fusion projectile owns an invisible Aria entity (particle range 0x49-0xCF) that goes through Aria's hit pass; `GetPlayerDamage` 0x08021530 hooked; a body-attack proxy covers screw and speed | spike |
| Graphics | OBJ slots B+F (body) and A+E (beams, missiles); palette rows 0/2/3 (Julius's create already loads rows 2-3; each create reloads every row it uses and each release restores borrowed room rows). Hard-coded VRAM 0x06010900/0x06010D00 and IWRAM byte 0x0300144E in `SamusUpdateGraphics` must be remapped | SP-13, SP-14 |
| HUD and menu | Swap the per-frame HUD pointer literal at 0x08043104; Samus status quick-menu (AD-35) | later |
| Sound | Map Fusion SFX ids to Aria ids first | later |
| MARS parity | MARS's `gEquipment` layout and behaviour; free under option (d) once the MARS patches touching Samus are listed with their IWRAM use | AD-12, SP-05 |
| Doors | Samus must open the wooden-door object (special 0x00) present in all 32 transition-room neighbours | not checked (SP-21 follow-up) |

### 5.2 Soma in Fusion

| Boundary | Adapter (Fusion side) | Status |
|---|---|---|
| Player | Hook `SamusUpdate` (through the pointer at 0x0828FD00), `SamusUpdateCollisionData` 0x08004FEC, `TransferSamusGraphics` 0x0800DF94 and `SamusDraw` 0x0800C594. When `gCharacter` is Soma, run `SomaUpdate` and write the `gSamusData` proxy | SP-07 (incl. the pose-0x17 gate at 0x0806BFC4) |
| Scripted pads, elevators | Soma code detects elevator and pad tiles itself, then hands over to Samus's pose code with a fixed Soma frame; swaps are refused while a pad or elevator runs | SP-07 |
| Collision | Soma's probes answered from Fusion clipdata, incl. slopes and block-touch side effects. **Terrain box unmeasured; 32 px tube corridors and 16 px passages decide his reach** (AD-39) | SP-07, SP-15 |
| Damage in | Patch `SpriteUtilTakeDamageFromSprite` 0x0800FE18 (16 call sites); hazards drained by Soma code; boss direct writes to energy unaudited | spike |
| Damage out | New hit pass after `ProjectileUpdate` against `gSpriteData`, gated by `ProjectileGetSpriteWeakness`; blocks through `BlockCheckClipdataAction` 0x0806ACBC; hatches through 0x0806CB44; attack class → weakness flag table | spike |
| Graphics | OBJ tiles 0x00-0x7F and palette 0; frames read in place from Aria's pages (vanilla 0x081604A8 / 0x081AA53C + `ARIA_DELTA`) | spike |
| HUD | Energy digits show HP, the missile counter shows MP; Soma loadout quick-menu (AD-35) | spike |
| Timed content | Escape timers, SA-X chases and ambushes, closing gates, against Soma's 1.5 px/f walk: inventoried and tagged for logic; swap or hand-over before them where he cannot make it | SP-07 |
| Data dependency | Every Aria table Soma reads must be correctly relocated; the release gate (AD-06) covers it | gate G |

---

## 6. The randomizer pipeline (two user ROMs to one seeded image)

```text
settings + seed ─► generator (JSON logic: regions/doors per game, capability tables per (hero, world),
                   swapSafe node tags, per-room swap flags; single-agent union search; arrival_free per hero;
                   tier matching; self-test) ─► SeedSpec.json + spoiler
SeedSpec + fusion.gba + aria.gba ─► patcher:
 1. Verify SHA-1 of both ROMs (Aria abd71fe01ebb201bcc133074db1dd8c5253776c7,
    Fusion ca33f4348c2c05dd330d37b97e2c5a69531dfe87). MARS does not hash its input, so this gate is ours
 2. Fusion half: MARS on the clean Fusion ROM. Dev builds until Q2: the base patch m4rs.bps (0.14.1) through our
    own standard-library BPS applier. Seeded builds: pinned mars-patcher (commit 3a250c8) with MARS JSON translated
    from SeedSpec; MARS gets only own-group door records (AD-22)
 3. Aria half: relocate the clean Aria by ARIA_DELTA with the pointerSites field of fusecv's list, read from
    third_party/fusecv-relink/ (AD-05) and checked by SHA-256, count and block bounds against layout.json
 4. Assemble the 32 MiB image per the layout manifest
 5. Base layer: kernel, hooks, ports. Template writes with EXPECT checks at every vanilla or MARS base-patch site;
    refusal of any write outside the allocation map
 6. Per-seed tables: Aria pickups and door records, foreign-item tables, the Aria connector side table and arrival
    records, a repointed sAreaConnections with foreign-link entries (AD-22), per-room swap flags, the swap rule
    table, the crossing hero policy, initial CGI, stage capabilities, the seed hash shown by the kernel front end
    (section 4.5)
 7. Header complement ─► output .gba + spoiler.json
```

- **Distribution of step 3 is settled** (lead, 2026-11-11, question Q1): fusecv's list is committed to this
  repository with credit, so the relocation step runs anywhere the two ROMs are. Our own list (track H) remains
  optional hardening, for completeness only.
- **Build split.** The base layer reads base ROMs at assemble time, like MARS. Public CI runs logic and generator tests
  only.
- **Logic sources.** Randovania's Fusion database (GPL-3.0) through a converter (needs a download approval; fidelity
  unproven). The cvaos apworld CSVs only after its maintainer confirms the licence; otherwise hand-written with the
  lead. Samus-in-Aria and Soma-in-Fusion tables are new, from measured metrics.
- **Archipelago.** Stable numeric IDs, a requirement vocabulary that maps onto AP's rule builder, SeedSpec as the
  contract, and a receive mailbox in the CGI.

---

## 7. The interleaved world

### 7.1 Connector inventory (VERIFIED, world study E1, re-run by its review)

| Game | Fact |
|---|---|
| Aria | 12 sectors, 343 rooms, 725 door records. 16 inter-sector links (32 records), all horizontal, each through a 1×1 **transition room** with an empty entity list (no enemies, candles, pickups or objects). All 32 neighbours hold a wooden-door object (special 0x00); none a boss door. The 16-entry transition list is at 0x0850E968 (read at 0x080017DC and 0x080017FC by a map/room-class lookup). The Chaotic Realm has no door link |
| Fusion | 7 areas, 382 rooms, 898 door slots (891 doors + 7 terminators). 17 area connections (34 records): **6 sector tubes** (12 identical 19×14 tube rooms, each a 32 px corridor between the tube trigger and a lockable hatch), **1 AQA-ARC side link** (large rooms, not buffers, not in MARS's schema), **3 one-block passages** (16 px tall corridors; MD/55 and MD/62 hold probably-breakable blocks), **7 elevators** (vertical). So 10 vanilla horizontal links, of which 4 are non-buffer or character-gated |
| Fusion events | **54** `LOAD_EVENT_BASED_ROOM` doors (not 33; `gameplay-loops.md` and `feasibility-randomizer-core.md` carry the wrong figure). No area-connection door is an event source or target |

### 7.2 Pairing rules

| Property | Rule |
|---|---|
| Facing | A walk-left exit pairs with an end the player enters walking left; never turn the player around |
| Coupling | Links are coupled and two-way by default. Every cross-game link built from a vanilla link leaves two **orphan ends**, which pair with each other (facing-correct) or with another end. A bare orphan arrival (no buffer room) gets a cloned Aria transition room (about 1 day each, INFERRED) as its buffer (AD-40) |
| `arrival_free` | From every arrival, **each hero allowed there** can walk back out with no items. Buffer rooms give this for Samus; for Soma in Fusion tubes it is unestablished (AD-39). Hatch locks at arrival are event-driven as well as level-driven, so the generator must model the lock state of the onward hatch (AD-42) |
| Elevators | Fusion elevator ↔ Fusion elevator, or the **mixed form**: Fusion elevator ↔ Aria horizontal buffer end (AD-38). Never into an Aria vertical shaft |
| Exclusions | The 54 event-variant doors and their target rooms; the Restricted Lab elevator MD/67/154 ↔ S1/31/65; rooms in `sHatchLockEvents` / `sNavigationRoomHatchLockEvents` until resolved; the Forbidden Area links `02-13` and `10-07` at first; the Chaotic Realm |
| Groups | `boundary` (may cross), `own` (game-internal shuffle, MARS for Fusion elevators and tubes left internal), `none` (fixed). Each door record has exactly one writer (AD-22) |
| Difficulty | The generator tags each end with its area's vanilla depth tier and pairs within ±1 tier by default; spawn-time scaling comes later (AD-41) |

### 7.3 Exits and arrivals in each engine (AD-36)

| Need | Aria | Fusion |
|---|---|---|
| "Leave this engine" | A seed **side table keyed by door-record address**, looked up when the menu/transition state 0x02000064 goes to 3 (the trigger frame still has the old room pointer, VERIFIED). The vanilla destination stays as the fallback. Whether anything reads the destination header in that frame is untraced; `CheckShouldEnterDoor` 0x08011A44 is DSV-INFERRED | An `sAreaConnections` entry whose destination area is ≥ 0x80 = foreign-link index. Caught **inside** `ConnectionCheckAreaConnection`, after the table lookup and **before** `sAreaDoorPointers[gCurrentArea]`, `EventCheckPlayCutsceneDuringTransition`, `RoomEffectSetCurrentNavigationRoom` and `PlayRoomMusicTrack` read it. The hook restores a valid `gCurrentArea`, stores the link index in kernel RAM (provisional area, section 3.4), still starts the fade, and prevents the vanilla room load. `gCurrentArea` never holds 0x80+ outside the hook (review wins). Other readers of `sAreaConnections` are unchecked; finding them is an SP-21 deliverable |
| Table capacity | ≤ 64 entries, binary search | Two entries per promoted pair (one per end). The generator repoints the table itself after MARS (MARS reserves 8 spare entries; vanilla has 1) |
| Arrival | Teleport fields with the per-end arrival record; camera = destination + (0, 48) (VERIFIED for 3 doors); player x 4 or 236; player y supplied | Area, `gLastDoorUsed`, offset 0, room load; arrival x = door x + exit offset, y = (yEnd+1)·64 − 1 (VERIFIED) |
| Banner | Native on sector change; must be forced after a handoff | Native through `DISPLAY_LOCATION_NAME`; set flag 0x40 on promoted doors |
| Signs and maps | Transition-room cell marks the link; optional marker | Tube sign blocks rewritten MARS-style with a new "castle" glyph |

### 7.4 The lead's example

**Sector 1 west tube 1/49/d107 ↔ Dance Hall transition room `03-23` door 1** (VERIFIED facing-correct by both the study
and its review). The player walks left through tube room 49, crosses, arrives at the right edge of `03-23` (empty
1×1 room) and walks left into `03-13` Dance Hall. Both arrivals were measured in the vanilla engines from door data alone
(E2, E3). The orphan ends, PYR tube 3/38/d86 (walk right) and Inner Quarters `04-03` d1 (walk left), pair as a second
cross-game link; IQ `04-03` is a bare arrival with 3 enemies, so it gets a cloned buffer room or stays a known
exception. The east tube 1/48 can reach the Dance Hall walking right only by promoting a Dance Hall double-door opening
through the Aria side table (data-only on the Aria side). Note: in the lead's sentence ("walk right from Sector 1
through a side tube into the Dance Hall") "right" reads as "directly", not as a direction, so the facing-correct
pairing, which walks left, honours it; no question is open.
**Soma** walking this route depends on AD-39.

### 7.5 Supply of boundary ends (review wins over the study's 257 / 65)

- **Vanilla, data-only:** Aria 16 links (32 ends); Fusion 6 tube links + AQA-ARC (14 ends) + 3 one-block passages
  (6 character-gated ends). Maximum 20 cross-game links with every Fusion horizontal end; 12 with tube-class ends
  only (14 if the AQA-ARC pair, which is not a buffer, is counted).
- **Promoted interior pairs.** What can be cut *at the same time* is the cycle rank, not the count of individually
  non-bridge pairs: Fusion 88 (MD 26, S1 **3**, S2 18, S3 9, S4 10, S5 16, S6 6), Aria 21 (Chapel 3, Dance Hall 2,
  Floating Garden 7, Reservoir 4, Arena 1, Top Floor 4; the other six 0), before exclusions. Of Fusion's 257 candidates,
  94 touch event doors and 4 are not mutual; **34 are clean and hatchless** (MD 12, S1 **0**, S2 8, S3 4, S4 6, S5 3,
  S6 1) and are the only data-only candidates. 125 clean pairs have a lockable hatch: retyping one leaves a closed,
  solid hatch (VERIFIED, review R2), so they need a room edit (hatch removal in clipdata and BG1) or code that serves a
  hatch for an area-connection door.
- **Design target** (INFERRED): every Fusion area touches the castle at least twice, the Main Deck by walkable ends,
  and each area keeps an internal link. That needs about 5-6 more Fusion pairs; Sector 1's share needs room edits.
- **Mixed elevator links** (AD-38) add up to 7 more Fusion ends without room edits, if the elevator arrival survives
  an engine handoff.

### 7.6 One world map

Both native maps stay unchanged. A shared **world-graph page** in both pause screens shows the seed's links between
11 Aria sector nodes and 7 Fusion area nodes, discovered on first pass (one bit per link in the CGI), drawn from a
per-seed tilemap and one shared tileset (2-3 aw, INFERRED).

---

## 8. Licence position and hygiene

**Licence: GPL-3.0** (decided by the lead, AD-24). MARS (`mars-fusion-asm`, `mars-patcher`) is GPL-3.0 with the
"any later version" option (VERIFIED, `ref/mars-fusion-asm/LICENSE.md`); MARS's graphics are CC-BY-SA-4.0. Whether this
project is "GPL-3.0-only" or "GPL-3.0-or-later" is to be confirmed before the LICENSE file is finalised (question Q5).

What it forces:
1. **Source availability.** Patcher, asm, C and generator are published under GPL-3.0. Derived MARS art carries
   CC-BY-SA-4.0 attribution and share-alike.
2. **No ROM bytes** in the repository, docs, patches or scripts. Art and data are read from the user's ROMs at patch
   time or referenced in place in the combined image. Generated images and dumps go under `build/` (git-ignored).
3. **fusecv's list** is included in `third_party/fusecv-relink/` with fusecv's permission as relayed by the lead (fine
   to commit, 2026-11-11). It is fusecv's work, credited to fusecv, kept byte-identical (the build checks its SHA-256)
   and not relicensed by this project. Data derived from it may be committed.
4. **Unlicensed material is read for understanding only:** Fuse data and logic other than the relink lists, Xanthus's Ghidra labels and patches,
   CopperSoul QoL templates, `ref/mf-zm-info` (no licence). Nothing is copied from them.
5. **List-derived data is no longer contamination.** Report 13 names 7 site addresses derived from fusecv's list
   (review-combined-rom #6), and the combined-rom study publishes per-filter tables derived from it. Version 3 made
   their removal an M0 task; the lead's answer of 2026-11-11 allows list-derived data to be committed, so they stay.
   The only open hygiene question is whether documents may use Xanthus's Ghidra labels as names
   (Q11). Until it is answered, this document uses DSVEdit names, diamondsoul's own symbols, or neutral names plus
   addresses (preamble); report 10 and the soma-in-fusion study still carry GH labels and are marked for the same
   decision.
6. **Nintendo-derived code.** Option (a) for Samus would ship machine code compiled from the MIT decomp; option (d)
   ships none (AD-12, question Q6).
7. **Konami-derived behaviour.** Soma-in-Fusion is a reimplementation informed by disassembly. Say so plainly; never
   commit cvaos asm or extracted Konami code.
8. **Attribution only:** mf and cvaos decomps (MIT), DSVEdit and DSVRandom (MIT), SMZ3 and OoTMM (MIT).

**References in place (git-ignored, read-only).** `ref/mf` @ b1e9f25 (MIT); `ref/cvaos` @ bc23d84 (MIT);
`ref/mars-fusion-asm` @ 32a9896 (= release 0.14.1; GPL-3.0, graphics CC-BY-SA-4.0); `ref/mars-patcher-py` @ 3a250c8
(after 0.18.1, which pins asm 0.14.1; GPL-3.0); `ref/mars-release-0.14.1/extracted/bin/m4rs.bps` (the base patch
mars-patcher applies, VERIFIED in `mf/misc_patches.py`); `ref/mf-zm-info` @ 2a0bc87 (no licence: reference only).

---

## 9. Decision records

Status values: **decided by the lead**, **settled by evidence**, **design decision** (the architect's choice, resting
on evidence where cited but neither measured end to end nor approved by the lead), **needs a spike**, **needs the
lead**. Where a record needs a spike and then the lead, it says which comes first. IDs AD-01 to AD-29 are the draft's;
AD-30 to AD-44 are version 2's; AD-45 is new in version 3.

### AD-01 One cartridge image
- **Decision.** One combined image with engine handoffs. Plan B (two ROMs switched by an emulator script) cannot run on
  flashcarts, gives two saves and a visible reload, so it is demoted to a prototyping aid, not a product fallback.
- **Declined: review-samus-in-aria #1's Plan B fallback section.** That review asked to keep a fallback where Samus's
  code is extracted and relocated into a standalone Aria ROM again. This architecture **drops the Samus extraction
  path**: a two-ROM product breaks the lead's directives (one integrated world, no visible restart, one 32 MiB image),
  so no design or effort is kept for it. If the combined image itself ever fails, the project returns to design rather
  than to Plan B.
- **Evidence.** A relocated Aria runs bit-identically to vanilla over the scripted route (VERIFIED, re-run in review).
- **Status.** Settled by evidence; the lead's 32 MiB target confirms it.

### AD-02 Fusion keeps base 0x08000000; Aria moves
- **Evidence.** Fusion has no pointer list; MARS hard-codes 0x08000000 and rejects any ROM that is not 8 MiB (VERIFIED).
- **Status.** Settled by evidence.

### AD-03 32 MiB image
- **Decision.** 32 MiB, for emulators and standard flashcarts. mGBA runs it (VERIFIED); no flashcart has been tried.
- **Status.** Decided by the lead. A flashcart boot is part of M3's exit criteria.

### AD-04 Aria base: 0x08800000 (layout A) or 0x09000000 (layout B)
- **Evidence.** Both ran bit-identically on the scripted route (B not re-run by the review). B gives 3.2 MiB of
  BL-reachable space for Aria hooks and moves the top-byte question to Fusion-side consumers (11 unreviewed sites vs 6).
- **Recommendation.** Layout A by default; every tool takes `ARIA_DELTA` and the kernel base from the layout manifest.
  M0 builds layout A behind the manifest, so a switch to B changes the manifest only.
- **Status.** Needs a spike (SP-09, 1-2 d, done in M0).

### AD-05 Source of the Aria pointer list
- **Decision.** Use fusecv's list, from the copy included in `third_party/fusecv-relink/` (committed on 2026-11-11
  with fusecv's permission as relayed by the lead). Building our own list (data walker, cvaos literal pools, scanner,
  trace-driven gap closing) is **optional hardening** (track H), off the critical path, worth doing only if the
  release gate finds the list incomplete.
- **Evidence.** fusecv's list is meant to be complete (ReplaceLink re-lays both blocks, VERIFIED reading) and passes the
  scripted route bit-identically; completeness over all content is INFERRED only. The bit-identical runs used
  `DS/research/fuse-data/addrlist-b.txt`; the `pointerSites` field of `relink-data.json` is byte-identical to it
  (VERIFIED in this version, preamble), and M0 re-runs E3 with the builder reading the JSON.
- **Status.** Decided by the lead: use (2026-11-10); commit and credit as fusecv (2026-11-11).

### AD-06 Release gate for relocation
- **Decision.** Zero poison reads and zero vanilla diff (EWRAM, IWRAM, VRAM, palette, OAM, frame numbers) on the
  **poisoned Aria-only image** over our own coverage tour, rerun on every list or delta change and every new coverage
  route. In the real combined image a missed pointer reads Fusion bytes silently, so only the poisoned image can show
  misses (review M4). This gate plus the coverage-state library is the condition for any public build.
- **Status.** Settled by evidence.

### AD-07 Crossing mechanism

- **As built (2026-11-11).** The hand-over enters the target's start-up code as decided, but without
  `RegisterRamReset` and with an IWRAM token in place of the SRAM handoff record (section 4.1 note;
  `m1-crossing-prototype.md` Part B section 6 gives the reasons). RAM templates were not needed: the budget holds.
- **Decision.** Engine handoff through `RegisterRamReset` and the target's start-up code, with an SRAM handoff record.
  RAM templates are an optimisation only if the time budget fails.
- **Evidence.** Fusion's `InitializeGame` clears EWRAM and IWRAM before reading SRAM (VERIFIED).
- **Status.** Settled by evidence for the mechanism. The time budget is AD-08 / SP-01.

### AD-08 Fusion warm-entry vector

- **As built (2026-11-11).** Option (a): the hook is in `InitializeGame`'s epilogue (0x0800088A). SP-01's question is
  answered in the emulator: Fusion is entered with only black on screen, 16 black frames from Aria, and the L+R
  prompt and the white start-up frames are gated. MARS's start-location hook was not used; the MARS-based variant
  is separate work (`m1-mars-base.md`, if present).
- **Options.** (a) A hook in `AgbMain` after `InitializeGame`, plus MARS's start-location mechanism (hook 0x08064E38).
  (b) Fusion's own game-over/continue reload path.
- **Evidence.** Neither was run or read. Fusion's boot has had unpredicted side effects (slot erase, L+R prompt).
- **Status.** Needs a spike (SP-01). Riskiest item in the project.

### AD-09 Sharing one 32 KiB SRAM

- **As built (2026-11-11).** Done with seven choke-point patches instead of the 52-site remap, and proven by a write
  trace on the real image (section 3.2 note; `m1-shared-save.md`). Aria's suspend writes are handled by clearing
  unflagged odd slots at a normal Aria start-up; the redirect of Fusion's backup write became "the backup slot is
  the live copy".
- **Decision.** Patch Fusion's boot erase to its own ranges, disable its L+R erase branch while the directory is valid,
  remap Aria's base by +0x4A00 at every site found (52 sites found by the literal and `movs/lsls` scans; completeness
  UNVERIFIED until the SP-02 write trace), restrict Aria's wipe to Aria's ranges, confine Aria's suspend/quicksave
  writes, redirect Fusion's backup write; layout and the full must-patch list in section 3.2.
- **Evidence.** The surviving ranges (about 2.25 KiB) cannot hold the design; patching is required (INFERRED from
  VERIFIED facts).
- **Status.** Settled by evidence that the patches are needed. Locating Fusion's erase and repair code needs SP-02.

### AD-10 Where a hero's persistent state lives
- **Decision.** In project-defined hero records in the shared block, each in its home engine's in-RAM layout, now
  including status effects. The engine hosting the hero reads and writes the record; on load the record overrides the
  home struct. Separate health pools by default (a shared pool is a mode option).
- **Declined: review-samus-in-aria #7**, which asked that Samus's state live in the Fusion save struct (MARS layout)
  and travel through the handoff's live copy. That conflicts with review-combined-rom #4, which recommends a
  project-defined record in the shared area because the other game's save format is undocumented. This document
  follows combined-rom #4. The samus review's underlying aims are kept: Samus's record uses MARS's `gEquipment` layout
  (so MARS parity holds), and her EWRAM block in Aria is a per-session cache only (section 3.3).
- **Status.** Settled by evidence (Fusion's save format is undocumented; the swap spike shows a shared block corrupts).

### AD-11 Save and death semantics
- **Recommendation.** Unified checkpoint of both worlds; soft reset goes to the kernel front end, whose Continue
  resumes the committed state (section 4.5); two files if SP-02 confirms section 3.2, otherwise one.
- **Status.** Decided by the lead on 2026-11-11 as recommended: one checkpoint for both worlds, made by a statue or
  save-station save; Continue, death and soft reset return to it; a crossing does not save; two files.

### AD-12 How Samus's code gets into Aria
- **Options.** (a) Compile mf `samus.c`/`projectile.c` (MIT) with gcc against an adapter. (b) Transplant machine code.
  (c) Reimplement. (d) Run Fusion's own MARS-patched Samus code in place, with an IWRAM overlay swapped around each
  update and world-checking hooks on her callees.
- **Evidence.** MARS changes Samus, so compiling vanilla mf gives a different Samus. (d) ships no Nintendo code and is
  identical to MARS. Under (d) Aria's sprite list and shadow OAM overlap Fusion's Samus globals, so IRQ safety is open.
- **Recommendation.** Spike (d) first; mixed (d) + our own C for re-gridded functions.
- **MARS parity (review-samus-in-aria #3).** SP-05 delivers a list of every MARS patch that touches Samus, projectile
  or equipment code, with the MARS IWRAM pool addresses each one uses. Option (d) needs it because those patches run
  inside Aria under the overlay and their IWRAM must be part of what the overlay swaps; option (a) needs it to decide
  how each patch is reproduced (and, for porting GPL logic, a licence note: compatible, since this project is GPL-3.0).
  MARS's `gEquipment` layout is the single source of truth for Samus's equipment.
- **Status.** Needs a spike (SP-05); the lead's ruling (Q6) matters only if (d) fails.

### AD-13 How Aria knows which hero is the player
- **Decision direction.** A **separate hero-selector byte** indexes the 3-entry create/update tables; `JuliusMode`
  (0x02013266) stays 0 while Soma or Samus is active, and **the swap writes the selector, never `JuliusMode`** (review
  wins: about 32 sites read `JuliusMode` live, so flipping it would make pickups, candles and cutscenes part of every
  swap). Sites where Soma behaviour is wrong for Samus are patched to read the traits byte; starting stats and growth
  are traits either way. Type-4 pickups spawn only when `JuliusMode` is 0 (VERIFIED), which this direction keeps.
- **Status.** Needs a spike: the runtime read census (SP-03, then SP-06) sizes the patch set.

### AD-14 Samus collision on Aria's 8 px grid
- **Evidence.** One byte per 8×8 cell; 42.7% of standable floor cells at 8 mod 16; grid constants in 20+ `samus.c`
  functions (VERIFIED/review).
- **Recommendation.** Exact-surface queries behind the clip bridge; evaluate redefining the grid macros. 4-6 aw of
  implementation (the re-grid is a work package, not a spike).
- **Gate (review-samus-in-aria #10, kept).** The re-grid (SP-12) and any Samus C work beyond SP-05 start only after the
  slot-0 contract (SP-06) and the Aria part of the RAM watch (SP-08A) pass.
- **Status.** Needs SP-05, SP-06 and SP-08A first, then SP-12.

### AD-15 How Soma is built in Fusion
- **Decision.** New code against Fusion's engine, delivered first as a reduced Soma; a reimplementation informed by
  disassembly. Running Aria's own player code needs at least about 76 KiB of Aria-shaped RAM (INFERRED from VERIFIED
  offsets, review-soma-in-fusion C11) against a largest measured hole of 12 KiB (VERIFIED), so it is rejected. The
  study's "about 150 KiB sandbox" figure is INFERRED, not VERIFIED (its offset scan counted fixed-point constants;
  review R4), and is not quoted. Soma's Hippogryph height is **not measured** (the study's figure was contaminated by
  room geometry, review R5); SP-15 re-measures it in an open shaft.
- **Fallback, costed (review-soma-in-fusion #10): A1 "cosmetic proxy".** Keep Samus's pose handlers and physics in
  Fusion, draw Soma's frames, and add his weapon swings and a few souls as projectile types. It solves ladders, ledges,
  slopes, elevators, pads and tunnels for free and gives a working Soma on the station early, but it is not the real
  Soma moveset the lead asked for, so it is a staging fallback only. Estimate 3-5 aw (judgement: graphics path from
  SP-07, a projectile type per weapon class, HUD). Chosen only if SP-07 or SP-15 shows the reduced Soma cannot reach
  M6 in budget.
- **Status.** Settled by evidence. Soul scope for 1.0 needs the lead (Q13; 77 distinct soul functions).

### AD-16 Soma's runtime RAM in Fusion
- **Status.** Needs a spike (SP-08F, whole-game watch; needs coverage states). Nothing is committed until then. The kernel's own Fusion RAM is assigned provisionally (section 3.4) so M1 and M2 do not wait for it.

### AD-17 Fusion geometry Soma cannot use (ladders, ledges, tunnels)
- **Recommendation.** Logic tags plus swap first (no engine work). Per-character clip overlays consulted only by Soma's
  probes for edges on required paths in single-hero modes. No permanent room edits that change Samus's rooms.
- **Status.** Needs a spike (SP-07, SP-15 inventory), then the lead (Q13).

### AD-18 How MARS is consumed
- **Decision.** Pinned, unmodified MARS: base patch `m4rs.bps` 0.14.1, per-seed `mars-patcher` at commit 3a250c8. Our
  layer follows with EXPECT-checked writes; Soma hooks are a separate layer. Fork only if unavoidable. MARS writes
  seed data into 0x0879ECC8-0x087FFFFF; our Fusion additions go to 0x09xxxxxx.
- **Note.** Running mars-patcher locally needs `jsonschema` and `frozendict`, which are not installed (VERIFIED);
  installing them needs a download approval (Q2). Until then dev images use the base patch only.
- **Status.** Settled by evidence. The obtain hook needs SP-11.

### AD-19 Foreign-item pickups
- **Evidence.** Aria sends every pickup subtype ≥ 5 to the soul creator with no bound (VERIFIED); var A 158-239 unused by
  pickups (VERIFIED).
- **Recommendation.** Aria: a dispatch patch at 0x0800F374-0x0800F378 (or inside 0x08044980). Fusion: MARS `NONE`
  upgrade plus a hook on MARS's obtain path reading our per-location table. Locations from our own ROM census.
- **Status.** Needs a spike (SP-11).

### AD-20 Item model
- **Decision.** One global pool with stable numeric IDs; the CGI in the shared block is the single source of truth; a
  projection routine maps it onto the host's native inventory for the active hero on entry and after every grant.
- **Status.** Settled by evidence (SMZ3 and OoTMM precedent, report 05).

### AD-21 Cross-game connection pool
- **Decision.** Section 7: vanilla buffer-class ends first; hatchless promoted pairs as data; lockable-hatch pairs and
  Sector 1 additions as room edits or hatch code; mixed elevator links if SP-24 passes; cloned transition rooms for bare
  orphans. Supply figures are cycle ranks, not the 257 / 65 counts (review wins). "About 10 Fusion links" means 10
  vanilla horizontal links, 4 of them non-buffer or character-gated.
- **Status.** Needs a spike (SP-23 hatch promotion and lock decode, SP-24 elevators), then the lead for the room-edit
  budget (Q3).

### AD-22 Who writes each door record
- **Decision.** Exactly one writer per record. `boundary` records are kept out of MARS's `elevator_connections` and
  `sector_shortcuts` input and written by our layer after MARS; our layer repoints `sAreaConnections` itself, with two
  entries per promoted pair, rather than relying on MARS's 8 spare slots (review wins).
- **Status.** Settled by evidence.

### AD-23 Generator language
- **Options.** TypeScript core with MARS in a Pyodide worker; a Python core in Pyodide that doubles as the Archipelago
  apworld; TypeScript with MARS's per-seed writers reimplemented.
- **Status.** Needs the lead (Q8), after SP-10, which needs a Pyodide download approval (Q2). The JSON logic and
  SeedSpec contract are fixed whatever the language, so generator work starts in M0 regardless.

### AD-24 Project licence
- **Decision.** GPL-3.0 (section 8). "Only" or "or later" to confirm (Q5).
- **Status.** Decided by the lead.

### AD-25 Character policy (split in version 3)
- **Part 1, mechanism.** The engine provides mechanisms and no rule: the in-place swap service in each engine
  (AD-31), the predicate and per-room flag tables (AD-33), and at a crossing the kernel can **keep** the hero or
  **change** it (load the other hero's record at the arrival). **Status: decided by the lead** (flexibility, no
  baked-in rule, one body, either hero in either world, 2026-11-10).
- **Part 2, crossing hero policy.** Which of those the kernel does at a crossing is **seed data**, one value per seed
  (optionally overridden per link), chosen from:
  - `bound`: the world decides; every crossing hands over to the destination's native hero. **The first playable's
    policy, approved by the lead as a temporary step** (castle Soma-only, station Samus-only).
  - `relay-to-native`: keep the hero if the seed's stage and mode allow that hero in the destination engine;
    otherwise hand over to the native hero. (Called "the Relay rule" in version 2 and in `loops/adventure.md`.)
  - `refuse`: keep the hero if allowed; otherwise the exit is refused with the native locked behaviour, and the
    player must swap first.
  - `keep-always`: the hero always continues. Legal only once both visiting heroes exist (stage S3); the stage gate
    (AD-29) refuses it earlier.
- **Decided by the lead on 2026-11-11:** from stage S2 (Samus can enter the castle) a crossing keeps whichever hero
  walks into it; a crossing is not a swap. `bound` therefore ends with the first playable.
- **Still open (Reading in the directives):** what an S2 seed does when the hero cannot exist on the far side yet
  (Soma walking onto the station before stage S3). `relay-to-native` hands over to the native hero there; `refuse`
  blocks the exit. The proposal on file is `relay-to-native`; at S3 both collapse into `keep-always`. The engine does
  not depend on the answer.
- **Status.** Part 1 decided by the lead; `bound` for the first playable decided by the lead; the default policy for
  later stages needs the lead (Q9).

### AD-26 Address hygiene
- **Decision.** One layout manifest (`ARIA_DELTA`, kernel base, region table) and one address-translation helper used by every tool
  and patch; documents keep vanilla addresses; no code is linked at 0x08700000 (inside Fusion in the combined image).
- **Status.** Settled by evidence.

### AD-27 Toolchain
- **Decision.** Arm GNU Toolchain 14.3.rel1 (`arm-none-eabi-gcc` and binutils, in `.tools/`, git-ignored; archive
  SHA-256 8f6903f8ceb084d9227b9ef991490413014d991874a1e34074443c2a72b14dbd), Thumb for arm7tdmi, freestanding, for all
  new C; armips v0.11.0 (DS prebuilt) for hooks; `-mlong-calls` or veneers across 0x08/0x09. agbcc is deferred: needed
  only if AD-12 lands on compiling unmodified mf files for fidelity.
- **Status.** Decided by the lead (download approved); installed and verified compiling Thumb (section 13).

### AD-28 Enemy randomization scope
- **Decision.** Within each game only. Cross-game enemies are deferred indefinitely (AI ports, 4 room OBJ palettes).
- **Status.** Settled by evidence.

### AD-29 Stage gating
- **Decision.** Each seed records the hero and engine capabilities it needs; the patcher refuses a seed the build cannot
  host. Seeds built for the first playable are marked "natives only".
- **Status.** Settled by evidence (design rule; needed because stages ship at different times).

### AD-30 One body only
- **Decision.** One player body; a swap changes who it is, in place. Two bodies are out of scope (section 4.4).
- **Status.** Decided by the lead.

### AD-31 Swap service and trigger
- **Decision.** One swap service per engine with the common contract of section 4.3, run from a main-loop hook after
  input through a request queue; never call the stock create path bare (it leaks entities and corrupts the shared
  block, VERIFIED) and never use the HUD entity as the trigger.
- **Status.** Mechanism shown for Aria by spike v1 (in-frame create, purge and record restore, section 4.3.1). The
  main-loop trigger, the request queue and the hero selector are design and need SP-16 and SP-06. The Fusion side
  needs SP-17 after the Soma proxy exists. **As built (round R1, 2026-11-21, `m14-swap.md`):** with swaps only in
  save rooms (the lead, 2026-11-21), the swap is AD-32's option (c), a re-entry in place through the kernel (the
  outgoing record and the live copy written as an exit, `kernel_hero_set_active`, the engine's resume entry at the
  hero's spot); built at Aria's save statues, Fusion's station designed. The in-place sequence above is not built.

### AD-32 OBJ VRAM and palette contention on a mid-room swap
- **Evidence.** Room loads reserve OBJ slots only for the hero active at load. With slots A-D taken, Julius's create
  neither failed nor refused: it drew him from wrong tiles (VERIFIED in a simulated case, review M1). Samus needs
  B+F+A+E where Soma reserves only E+F, and vanilla room 1 already uses 12 of 16 slots.
- **Options.** (a) Reserve the union of all allowed heroes' slots at every room load. (b) A `no_vram` refusal predicate
  computed from the live slot table. (c) **Same-room reload** fallback: re-enter the current room through the in-engine
  teleport (about 10 frames under the swirl) with the incoming hero active, which also re-creates cutscene events and
  pickups under that hero; it respawns enemies, so not mid-boss. (d) Re-layout Samus's slots.
- **Recommendation.** Census real rooms first; prefer (a) if rooms can afford it, with (c) for event rooms and (b) as
  the last guard. Palette rows follow the same rule.
- **Status.** Needs a spike (SP-14).

### AD-33 Swap predicates and per-room flags as data
- **Decision.** One predicate table, evaluated by both engines, rows enabled per mode: `engine_busy` (defer),
  `scripted_pose` (refuse), `no_fit` (refuse), `no_vram` (refuse or reload, AD-32), `airborne` (defer until grounded or
  swimming; on in logic presets), `hurt` (off by default), `status_active` (option), `cooldown` (N frames),
  `incoming_not_allowed_here` (stage), `room.noSwap`, `room.nativeOnly` (auto-swap to the native hero on entry),
  `room.autoSwapTo(hero)`, `room.deferUntilEvent`, `global.escape`. One byte of flags per room per engine, in ROM,
  written by the generator. Refusals are deterministic, so logic can model them; mid-air swaps never enter logic.
- **Open evidence.** Mid-air velocity zeroing is shown only for vy ≈ 0; a swap at full rising speed is untested (review
  wins), so momentum carry is not yet proven closed. Per-airtime counter resets are INFERRED.
- **Status.** Settled by evidence for the mechanism. Default rules per preset are a later lead choice
  (`gameplay-loops.md` questions 1, 6) and do not block engine work.

### AD-34 Swap input
- **Constraints (VERIFIED).** Aria opens the map on SELECT, L+SELECT, R+SELECT and L+R+SELECT; L+SELECT is the
  community's telestart convention; Fusion's `samus.c` does not read SELECT, but MARS's optional instant-morph patch
  (`src/physics/instant-morph.s`) morphs on a SELECT press, and MARS 0.14.0 added an option for R to toggle weapons.
  L+R is a poor chord for gameplay reasons (not boot reasons, since the boot branch is patched anyway).
- **Candidates.** Hold SELECT + press R with Aria's map moved to "SELECT released alone" and MARS instant morph off or
  moved; a pause-menu "Swap" entry in both engines as the guaranteed fallback; remappable in the shared block. That the
  handler can consume the R press before the player update reads it is ASSUMED until the main-loop hook exists (review
  wins).
- **Status.** Needs a spike (SP-16), then the lead (Q9).

### AD-35 Menus for the visiting hero
- **Decision.** A quick-menu overlay in the host engine (Soma loadout on the station; Samus status in the castle),
  2-3 aw per engine; full home-menu access in home-world save rooms as the early fallback. Rejected: hopping into the
  home engine to open its menu, which reloads the room and would feel like leaving the game.
- **Status.** Settled by evidence (the rejected option conflicts with directive D7).

### AD-36 Crossing exits and arrivals
- **Decision.** Section 7.3: buffer rooms as connectors; per-end arrival records computed by the generator from the
  vanilla door into that end; Aria exit by side table when 0x02000064 goes to 3; Fusion exit by a mid-function
  interception in `ConnectionCheckAreaConnection` that keeps `gCurrentArea` valid.
- **Evidence.** Both vanilla arrivals of the lead's example VERIFIED (E2, E3); the Fusion hook placement corrected by
  the review (VERIFIED in mf `src/connection.c`).
- **Status.** Needs a spike (SP-21, the lead's example end to end, and SP-22 banners).

### AD-37 Adding Fusion boundary ends
- **Decision.** Data-only promotion only for the 34 clean hatchless pairs; lockable-hatch pairs, Sector 1 (cycle rank
  3, no hatchless candidate) and cloned tube rooms are priced as room edits (cloned tube room 2-4 d each, INFERRED)
  or hatch code (1-2 aw once, INFERRED).
- **Status.** Decided by the lead on 2026-11-11: room edits are approved as far as they are necessary. SP-23 still has
  to show whether a retyped hatch can be opened at all, which decides how many edits "necessary" means.

### AD-38 Elevators in the boundary pool
- **Decision direction.** Test the **mixed form** first: Fusion elevator ↔ Aria horizontal buffer end (the rider leaves
  Fusion by elevator and walks out of an Aria transition room; walking back in arrives standing on the platform).
  Excluding elevators would narrow the directive's own list of ordinary exits.
- **Status.** Needs a spike (SP-24: Samus elevator arrival after an engine handoff).

### AD-39 Soma in Fusion's 32 px corridors and 16 px passages
- **Evidence.** All 12 tube rooms are 32 px corridors; the three one-block passages are 16 px (VERIFIED). The Soma study
  rates 32 px "Tight" and his terrain box is unmeasured. If he cannot stand in 32 px, every tube crossing needs slide
  or bat for Soma, including the lead's example.
- **Options if he does not fit.** (a) Tag tube ends `requires: slide/bat` for Soma and, under a `relay-to-native`
  policy, hand over to Samus where she is allowed; (b) a crouch-walk move for Soma; (c) room edits raising 12 tube
  corridors; (d) per-character clip overlay in tube rooms.
- **Status.** Needs a spike (SP-15) first, then the lead (Q10) if he does not fit. Not blocking before M6.

### AD-40 Orphan ends and bare arrivals
- **Decision.** Orphan ends pair facing-correct; any arrival into a non-buffer room gets a cloned Aria transition room
  (Aria side) or is excluded from `boundary` unless curated (Fusion side); the generator reports the share of bare
  arrivals per seed.
- **Evidence.** Nobody has cloned an Aria transition room yet: adding a room to a sector's room list, its map cell and
  an entry in the transition list at 0x0850E968 are all untested. Per-clone cost (about 1 day) is INFERRED.
- **Status.** Needs a spike: clone one transition room and walk through it (part of SP-21, which already builds the
  orphan pairing of the lead's example; IQ `04-03` is the natural test case).

### AD-41 Difficulty across interleaved areas
- **Decision direction.** Generator tier matching (±1 tier) first, at no engine cost; spawn-time HP/damage scaling hooks
  (Aria entity load 0x0800F1FC, Fusion sprite init) later.
- **Status.** Needs the lead (`gameplay-loops.md` question 10); not blocking.

### AD-42 Crossing safety
- **Decision.** Crossings are refused during escape timers and scripted locks; the generator models the event-driven
  lock state of each arrival's onward hatch (a vanilla Main Deck hatch stayed shut at event 0, review R2 control);
  `arrival_free` is checked per allowed hero; a never-logical **warp-to-start** is provided in both engines and
  crosses engines if needed.
- **Engine work.** Neither game has a warp-to-start; it has to be built: a pause-menu entry in each engine that
  issues a kernel crossing to the seed's start room with the current live state (it is a crossing, so section 4.1
  applies). Estimate 1-2 aw for both engines (judgement), in M3.
- **Status.** Design decision (refusal rules and lock modelling rest on review evidence: R2 control; the warp is new
  work).

### AD-43 Julius in the combined game
- **Options.** Drop him from the combined game, or keep him as a third hero with his own record (his create corrupts a
  shared block, VERIFIED). Under v1 he plays with Soma's equipment bytes, so a correct Julius is unproven.
- **Recommendation.** Leave him out of the swap set until S2 ships; revisit as a mode.
- **Status.** Needs the lead (Q15; low priority).

### AD-44 Build dependencies outside the repository
- **Facts.** Builds currently rely on DS's prebuilt armips, `aos-runner-1.1.0` (pass `--no-aos` for anything that is not
  plain Aria, which includes **every** combined-image run; AoS mode is only for the poisoned Aria-only image) and Node.
  DS is read-only. (fusecv's list no longer comes from DS: the build uses the copy in `third_party/fusecv-relink/`.)
- **Decision.** Tools locate DS through a configured path, execute only its prebuilt binaries, never write inside it and
  never run its npm scripts. Getting the project its own copies of armips and the runner needs a download approval.
- **Status.** Needs the lead (Q2).

### AD-45 Front end and exits from play
- **Decision.** The kernel owns the only title and adventure-file select. Fusion's soft reset, its reboot path, both
  engines' title and file-select states, game over and endings are routed to the kernel or to section 4.2; native file
  selects are unreachable (section 4.5).
- **Evidence.** Fusion's `SoftReset` goes to `GAME_MODE_TITLE` after `Sram_ReadAll`, and `gRebootGame` returns to
  crt0's `b _start` (VERIFIED, mf `src/softreset.c`, `src/agbmain.c`, `asm/crt0.s`). Aria's soft reset calls BIOS
  `swi 0` after `swi 1` (VERIFIED, cvaos), which lands at word 0 of the combined header (INFERRED; chord not run).
- **Status.** Settled by evidence that it is needed; the hook points need a spike (SP-25).

---

## 10. Roadmap

### 10.1 What is on the critical path now

With fusecv's list approved and the toolchain installed, relocation no longer blocks anything. The critical path to the
first playable is: **combined image (M0, incl. SP-09) → Fusion warm entry and crossing time (SP-01) → SRAM
coexistence (SP-02) and the kernel front end with reset and death routing (SP-25) → the lead's example crossing
(SP-21, SP-22) → generator and pickups → kernel RAM confirmed by the whole-game watch (SP-08K) → first seed (M3).**
M1 and M2 use provisional kernel RAM areas (sections 3.3 and 3.4) checked by short canary runs, so they do not wait
for SP-08; M3 does wait for SP-08K, which needs a few coverage states (a boss, a cutscene, the map, a save, an area
load and an ending in each engine) from track G. The full release gate (coverage tour v1 and the poisoned image) runs
beside the critical path and gates public builds only. The hero ports and swap run on parallel tracks and do not block
the first playable.

All runs on the lead's laptop stay under about 60 s, one at a time, no sweeps. Longer coverage tours need another
machine (Q12).

### 10.2 Spikes and work packages (riskiest first within each track)

Effort is in aw or d (preamble), judgement.

| # | Spike | Settles | Effort | Depends on |
|---|---|---|---|---|
| SP-01 | **Fusion warm entry and crossing time.** Measure each engine's cold "load save → controllable" path; prototype entry vectors (a) and (b); L+R gate; input latch | AD-07, AD-08; directive D6 | 1-2 aw | M0 image |
| SP-02 | **SRAM write trace and coexistence.** Locate and patch Fusion's erase and repair; redirect `WriteMostRecentFileBackupToSram` and any backup-to-main repair (patch 6); remap Aria at every site the scans and the trace find; restrict Aria's wipe; **find every Aria path that writes a suspend or quicksave slot (index arithmetic as well as literals) and confine it** (patch 5); non-0xFF seeding; trace over save, load, new game, erase, death, game over, ending, soft reset and 20 crossings. Exit includes "Aria never writes 0x5C00-0x64F7" | AD-09, AD-11 | 1.5-2.5 aw | — |
| SP-03 | **Runner read hook** on the debugger-less libmgba SDK (wrap the CPU memory load callbacks) | release-gate poison trace; `JuliusMode` read census | 3-5 d | — |
| SP-04 | **Aria warm entry.** Boot-logo hook, load a remapped slot, arrive at a door edge via the teleport fields; compare with a real door arrival; audit boot-time keys | AD-07 Aria half | 3-5 d | SP-02 partly |
| SP-05 | **Samus option (d).** Static map of Aria IWRAM against Fusion's Samus globals; IRQ-masked overlay run of `SamusUpdate` inside Aria; **list of every MARS patch touching Samus, projectile or equipment code, with the MARS IWRAM it uses** (review-samus-in-aria #3) | AD-12 | 1-1.5 aw | — |
| SP-06 | **Aria slot-0 contract and hero selector.** Dummy player; fields Aria reads; a door; enemy targeting; selector byte with 3-entry tables | AD-13 | 1 aw | SP-03 |
| SP-07 | **Soma proxy in Fusion.** Stub character with Soma's constants; pose-0x17 gate, elevator detection, a door, sprite contact; **inventory of Fusion's timed sequences** (escape timers, SA-X chases and ambushes, closing gates) against Soma's 1.5 px/f walk, each tagged for logic (review-soma-in-fusion #6) | AD-15, AD-17 | 1.5-2.5 aw | — |
| SP-08K | **Kernel RAM, whole-game watch (both engines).** Confirm or move the provisional kernel areas 0x0203E000 (Aria) and 0x02033000 (Fusion, MARS image) over a boss, a cutscene, the map, a save, an area load and an ending per engine | kernel RAM (sections 3.3, 3.4) | 3-5 d + coverage states | track G states; **gates M3** |
| SP-08A | **Aria EWRAM watch** 0x02025554+ over a boss, a cutscene, the map, a save and an area load | Samus cache block | 3-5 d + coverage states | track G states; **blocking gate for SP-12** |
| SP-08F | **Fusion RAM watch and MARS IWRAM audit** for the Soma block | AD-16 | 1 aw + coverage states | track G states; gates M6 |
| SP-09 | **Top-byte review** of the 6 Aria and 11 Fusion `lsr #24; cmp #8` sites | AD-04; the repointed `sAreaConnections` | 1-2 d | — (in M0) |
| SP-10 | **mars-patcher in Pyodide** | AD-23 | 1-2 d | Q2 download |
| SP-11 | **Foreign pickups.** Aria dispatch patch; MARS obtain hook | AD-19 | 1 aw | — |
| SP-12 | **Re-grid (implementation)**, a work package, not a spike: macro approach vs hand edits, exact surfaces | AD-14 | 4-6 aw (counted once, inside M5) | SP-05, SP-06, SP-08A |
| SP-13 | **Pressure in busy and boss rooms:** OBJ, palettes, OAM, CPU, incl. a Samus create | port budgets | 3-5 d | track G |
| SP-14 | **Aria swap resources and OBJ census** (was CS-1, corrected): record allocations under 0x0803B800 during each create, check dedupe/refcount, free on swap-out; census of real rooms' slot use; prototype union reservation and same-room reload | AD-31, AD-32 | 1-1.5 aw | — |
| SP-15 | **Terrain boxes and `fits()`** (was CS-2): Soma's probes, Samus's per-pose boxes from `sSamusCollisionData` 0x0828D794; offline `fits()`; per-room `swapSafe` census; **Soma in 32 px tubes and 16 px passages**; Hippogryph height re-measured in an open shaft | AD-33, AD-39, AD-17 | 3-5 d | — |
| SP-16 | **Main-loop swap queue and input** (was CS-3): hook after input; SELECT+R with map on release; deferral; a rising-speed mid-air swap | AD-31, AD-33, AD-34 | 2-3 d | — |
| SP-17 | **Fusion stash swap** (was CS-4) | AD-31 Fusion | 3-5 d | SP-07, SP-08F |
| SP-18a | **Native hero records at a crossing** (was CS-6, part 1): the native hero's record is written at a crossing and reads back byte-identical after a round trip | AD-10 | 1-2 d | SP-01, SP-02, SP-04 (part of M1) |
| SP-18b | **Visiting hero records at a crossing** (was CS-6, part 2): a visiting hero crosses both ways with byte-identical records | AD-10 | 1-2 d | M5 (Samus), M6 (Soma) |
| SP-19 | **Event and object audit** (was CS-7): per `JuliusMode`/traits reader and cutscene event, decided at creation or read live | AD-33 flags | 1 aw | SP-03 |
| SP-21 | **The lead's example end to end** (world spike 1): S1 west tube ↔ `03-23`, both directions, native heroes; **find every other reader of `sAreaConnections`** (review-world-interleave #4); **clone one Aria transition room** for the orphan arrival IQ `04-03` and walk through it (AD-40) | AD-36, AD-40 | 1.5-2.5 aw | M1 |
| SP-22 | **Banners and state after a handoff** (world spike 2); find Aria's "previous sector" | AD-36 | 2-3 d | M1 |
| SP-23 | **Hatch promotion from a cold room load and lock decode** for all 891 doors (world spike 3, moved ahead of generator work that uses promoted pairs) | AD-37 | 3-5 d | — |
| SP-24 | **Mixed elevator link**: Samus elevator arrival after a handoff | AD-38 | 1 aw | M1 |
| SP-25 | **Front end and exits from play** (section 4.5): kernel title and file select; Fusion `GAME_MODE_SOFT_RESET`, `gRebootGame` and title/file-select handlers to the kernel; run Aria's soft-reset chord and confirm `swi 0` reaches the kernel; locate and hook both engines' game-over states | AD-45, AD-11 | 2-3 aw (front end 1-2 aw included) | SP-01, SP-04 |

(SP-20 is unused: the two-body spike CS-8 was dropped.) A **coverage-state library** (savestates at bosses, cutscenes,
endings and modes, plus scripted teleport tours) is a named work item in track G: 2-4 aw plus some of the lead's play
time (judgement). The states SP-08K and SP-08A need come first.

### 10.3 Milestones

All estimates are effort in aw (judgement); each milestone's figure is the work on that milestone itself.

| Milestone | Deliverable | Exit criterion | Effort |
|---|---|---|---|
| **M0 Foundations** | Repository skeleton (GPL-3.0 LICENSE draft, README, `.gitignore`); layout manifest (layout A; `ARIA_DELTA` and the kernel base both read from it) and address helper; SP-09; image builder: SHA-1 check, BPS applier for `m4rs.bps`, Aria relocation reading the `pointerSites` field of fusecv's list, 32 MiB assembly, kernel boot selector with a dev menu; E3 re-run with the builder reading the JSON; generator skeleton (JSON logic schema, SeedSpec v0); fix `tools/spikes/randomizer-core/fusion_census.py` (remove the 64-entry cap; take the `sEventBasedConnections` length from the decomp's symbol size, review-randomizer-core #5); the hygiene cleanup of list-derived data planned here was dropped on 2026-11-11 (section 8 item 5) | The 32 MiB image boots into each game from the dev menu on `aos-runner` **with `--no-aos` for every combined-image run**; the poisoned Aria-only image (the only image run in AoS mode) passes the existing scripted tour with the JSON-read list (zero poison words, zero diff); no committed file contains ROM bytes | 1-2 aw |
| **M1 One cart, two engines** | SP-01, SP-02, SP-04, SP-18a, SP-25 (resets and game over) integrated: handoff stub, entry hooks, SRAM patches, layout v2, input latch, kernel front end, provisional kernel RAM in both engines with canary checks | Debug-trigger round trips Fusion → Aria → Fusion at 3 doors, the hero controllable at the right door; **measured black time ≤ 1.0 s**; no logo, title, menu or prompt even with L+R held; **soft reset and death from both engines show no native title, file select or prompt**; non-0xFF-seeded SRAM intact after 20 crossings; write trace clean, including "Aria never writes 0x5C00-0x64F7"; native hero records byte-identical after a round trip (SP-18a); death reloads one consistent checkpoint; provisional kernel RAM untouched in the canary runs | 4-7 aw |
| **M2 The lead's example (first walkable demo)** | SP-21, SP-22: S1 west tube ↔ Dance Hall, both directions, with exit hooks, arrival records and banners; crossing hero policy `bound` (the hero changes at the door) | Samus walks S1 → `03-23` and is Soma in `03-13`; Soma walks back and is Samus in room 49; ≤ 1.0 s black, correct music and banners both ways, 20 repetitions with no divergence. The lead plays it | 2-3 aw |
| **M3 First playable seed (S1, natives only)** | Generator in native mode; boundary pool from vanilla buffer-class ends plus hatchless promoted pairs (SP-23); foreign pickups both ways (SP-11); CGI; unified save; Two Hearts goal plumbing including both engines' endings (section 4.5); warp-to-start (AD-42); SP-08K; per-seed MARS (needs Q2); stage gate; world-graph page optional | The lead plays one seed from start to both finales on mGBA, and the first finale returns to play while the second ends the adventure; generator self-test passes on 1,000 seeds; save, death and reset tests pass; the image boots on one standard flashcart. **Private builds only** until gate G passes and Q1 allows distribution | 7-12 aw of integration (incl. warp-to-start 1-2 aw); the generator and patcher (10.4) run in parallel from M0 |
| **G Release gate** (parallel from M0) | Coverage-state library (SP-08K/A states first); coverage tour v1 (every room by teleport, every enemy spawned, every soul used, menus, bosses, endings); SP-03 read hook | Zero poison reads and zero vanilla diff on the poisoned Aria-only image over tour v1 with the list in use. **Gate for any public build** | 3-6 aw, partly the lead's time |
| **M4 Samus in Aria prototype** (parallel from M0) | SP-05, SP-06, SP-08A. SP-12 does not start until all three pass (review-samus-in-aria #10) | 60 s scripted run with no fault: stands, runs, jumps, morphs, shoots in Aria's first corridor; feet within 1 px of the floor; one door; one enemy damaged through the proxy; Aria damages her; the Samus cache block untouched by Aria over the SP-08A watch | 4-6 aw |
| **M5 Samus in the castle (S2)** | Re-grid implementation (SP-12) on all slope classes; traits; pickups; HUD and quick-menu; hero records; SP-18b for Samus; Aria swap service with SP-14/15/16/19; a crossing hero policy that keeps Samus in the castle (`relay-to-native` or `refuse`); Samus-in-Aria logic tables | Scripted runs over 1:1, 1:2, 1:4 slopes and 8-mod-16 ledges with no float or sink above 1 px; 100 swap round trips with no state drift, including a room whose enemies hold OBJ slots (renders correctly or refuses predictably); Samus crosses both ways with byte-identical records; S2 seeds generate and are beaten | 22-33 aw for the Samus port (the 6-9 agent-month total of 10.4 minus M4; includes the re-grid's 4-6 aw), plus MARS parity, her logic tables and the Aria share of the swap services (10.4) |
| **M6 Soma on the station, first playable (S3 reduced)** | SP-07, SP-08F, SP-15; proxy; movement; 3 weapon classes; a few souls; combat both ways; pads delegated; HUD; reduced-Soma logic incl. the timed-sequence tags; SP-18b for Soma | Kill a Hornoad; blocked by a Geron with a melee weapon; break a shot block; open an L0 hatch; take damage with i-frames; pass 3 doors, a tube crossing and a delegated elevator; Soma crosses both ways with byte-identical records | 6-9 aw; can start after M1. Fallback A1 (AD-15) 3-5 aw instead, if chosen |
| **M7 Free swap everywhere** | Fusion swap service (SP-17); quick-menus both engines; per-room flags; promoted-pair room edits per Q3; mixed elevators per SP-24; difficulty tiers; Archipelago | Defined at the M5/M6 review | not estimated until that review |
| **H Own pointer list** (optional hardening) | Data walker, cvaos literal pools, scanner, trace-driven gap closing | The same gate G, with our list instead of fusecv's | 4-8 aw; only if gate G requires it |

**Earliest playable things** (calendar, judgement, one agent on the critical path): a dev-menu cart running both games
(M0, internal only), the lead's own crossing walked both ways (M2, about 7-12 calendar weeks from start), a full
natives-only seed (M3, about 14-24 calendar weeks from start).

### 10.4 Effort roll-up (effort in aw, judgement; reviews' figures replace the studies')

| Item | Estimate |
|---|---|
| Combined image, handoff, save and front end (M0-M1, incl. the save redesign and SP-25) | 5-9 aw |
| World interleave (exit/arrival hooks, hatch handling, orphan buffers, elevator spike, banners, sign and map markers, world-graph page) | 12-18 aw (review) |
| Generator and patcher for M3, broken down (review-randomizer-core #8): core generator, SeedSpec and self-test 2-3; patcher base layer and per-seed tables 2-3; Randovania Fusion converter and its fidelity checks 1-2; Aria logic authored by hand without the cvaos CSVs 2-3 (plus the lead's review time); a Python core in Pyodide, if Q8 chooses it, +1-2 | 7-11 aw (8-13 with the Python-in-Pyodide core) |
| Coverage states and gate G | 3-6 aw |
| Warp-to-start, both engines (AD-42) | 1-2 aw |
| Swap services, both engines, with OBJ contention and the event audit | 5-8 aw (review) |
| Quick-menus | 2-3 aw per engine |
| Samus in Aria | 6-9 agent-months (about 26-39 aw) in total: M4 4-6 aw, M5 22-33 aw including the re-grid; plus MARS parity and her logic tables |
| Soma in Fusion | 6-9 aw first playable (M6); a further 6-10 agent-months full (77 distinct soul functions). Fallback A1: 3-5 aw |
| Own pointer list (optional) | 4-8 aw |

The first playable (M3) is roughly 14-24 calendar weeks with parallel tracks. The full vision is well over a year of
agent work. The two-body variant's 1-2 aw is removed.

---

## 11. Risk register

L = likelihood, I = impact (H/M/L). "Gate" is the spike or milestone that retires or confirms the risk.

| ID | Risk | L | I | Evidence | Mitigation | Gate |
|---|---|---|---|---|---|---|
| K1 | fusecv's list misses sites in content nobody has toured; misses corrupt silently in the real image | M | H | completeness INFERRED; 11 of 343 Aria rooms toured | Gate G over coverage tour v1; track H if needed | G |
| K2 | **Closed 2026-11-11** (was: fusecv's approval does not cover public distribution). The lead relays that the list is fine to commit, credited to fusecv. Residual: the permission is relayed, with no written record on file | L | M | lead's answers of 2026-11-10 and 2026-11-11 | Keep the credit and the permission note beside the file; track H if the permission is ever withdrawn | closed |
| K3 | Fusion warm entry cannot be made invisible, or a crossing exceeds 1 s | M | H | unrun; boot side effects found late | SP-01 first; continue-path vector; RAM templates as optimisation | SP-01 / M1 |
| K4 | Fusion's save code (erase, repair, backup write, mirror write-back) or Aria's suspend/quicksave writes resist coexistence | M | H | R1/R2; repair semantics unknown; reports 03 and 10 show Aria quicksave slots | Erase patch; backup-write redirect; confine Aria's suspend writes; one-file fallback; write trace | SP-02 |
| K5 | Coverage gaps hide relocation misses, RAM collisions and mode-dependent branches | H | H | 11 rooms toured | Coverage-state library; runtime censuses | G, SP-08K/A/F |
| K6 | OBJ VRAM or palette contention makes mid-room swaps draw garbage | H | M | VERIFIED in a simulated case; room 1 uses 12 of 16 slots | Union reservation, `no_vram`, same-room reload | SP-14 |
| K7 | Samus re-grid larger than planned | H | M | 20+ functions; `projectile.c` uncounted | Macro approach; exact surfaces | SP-12 |
| K8 | Option (d) overlay unsafe under Aria IRQs, and (a) ruled out | M | H | address overlap; Q6 open | SP-05; mixed fallback | SP-05, Q6 |
| K9 | No RAM home for Soma or the kernel in Fusion | M | H | 0x02024000 not free; others unknown; kernel area provisional | Provisional kernel area with canary checks in M1; whole-game watch; minimise state; MARS IWRAM slice as fallback | SP-08K (kernel), SP-08F (Soma) |
| K10 | Soma cannot stand in 32 px tubes, gating every tube crossing for him | M | H | 32 px VERIFIED; box unmeasured | AD-39 options | SP-15 |
| K11 | Promoted lockable hatches cannot be made passable as data; Sector 1 has no data-only candidate | H | M | review R2; S1 cycle rank 3 | Hatchless pairs; cloned tube rooms; hatch code; mixed elevators | SP-23, Q3 |
| K12 | Fusion exit hook mis-placed leaves `gCurrentArea` invalid during the fade; IRQ-time readers misbehave on hardware | M | M | mf `connection.c` | Mid-function interception; audit other readers | SP-21 |
| K13 | Bare orphan arrivals and event-locked hatches box the player in | M | M | review missed risks 1-2 | Cloned buffers (SP-21 clone test); lock-state modelling; warp-to-start (new engine work) | SP-21, SP-23, M3 |
| K14 | Hidden `JuliusMode` readers give Samus Julius behaviour | H | M | 33 literal + indirect readers | Selector byte; runtime census; traits | SP-03/06 |
| K15 | Swap exploits (momentum at rising speed, counter resets, status cure, event branch) | M | M | rising-speed case untested | Statuses in records; deferral rows; event flags | SP-16, SP-19 |
| K16 | Swap input collides with Aria's map, MARS instant morph or MARS's R toggle | M | L | VERIFIED reads | Map on release; MARS options fixed per seed; pause-menu fallback | SP-16 |
| K17 | MARS updates move hook sites; MARS and our writes collide on door records | M | M | review M3/M4 | Pinned commit; EXPECT checks; AD-22 | SP-11 |
| K18 | 32 MiB or the SRAM layout fails on a standard flashcart | L-M | M | untested | Flashcart boot in M3 | M3 |
| K19 | Real BIOS `RegisterRamReset` or timing differs from emulation | L | M | HLE only | Flashcart test | M3 |
| K20 | Licence or hygiene breach (Xanthus labels, unlicensed refs; list-derived data is no longer one, section 8 item 5) | M | H | GH labels in reports | Section 8 rules; GH-only names kept out of identifiers | Q11 (labels) |
| K21 | Builds depend on DS binaries and on DS's location | M | M | AD-44 | Configured path; own copies after approval | Q2 |
| K22 | Per-seed MARS cannot run locally (missing Python dependencies) | H | M | VERIFIED not installed | Base patch for dev builds; approval | Q2 |
| K23 | Effort underestimate stalls the vision before anything is playable | H | M | every review raised the estimates | M2 demo early; natives-only M3; staged heroes | M2, M3 |
| K24 | Soul breadth: 77 bespoke functions | H | M | soma review R1 | Archetype engine; scope by Q13 | M6 review |
| K25 | Sound: Fusion's modified MP2K against foreign SFX | M | L | soma review M9 | Map to native SFX first | later |
| K26 | Generator duplicated across TypeScript and a Python apworld | M | M | randomizer review M5 | Python-in-Pyodide option | SP-10, Q8 |
| K27 | A route to a native title, file select or erase screen is missed, and "New game" or erase overwrites the adventure | M | H | Fusion soft reset and reboot go to native title (VERIFIED, mf); Aria chord unrun | Kernel front end; title/file-select handlers patched as a backstop; write trace over resets | SP-25, M1 |
| K28 | Timed sequences (escape timers, SA-X chases, closing gates) are impossible for Soma at 1.5 px/f | M | M | review-soma-in-fusion M4; not inventoried | Inventory and logic tags; swap or hand-over before them | SP-07 |

---

## 12. Questions genuinely open for the lead, ranked by what they unblock

1. **Scope of fusecv's approval.** *Answered by the lead on 2026-11-11:* the list is fine to commit to this
   repository, credited to fusecv. It is now in `third_party/fusecv-relink/`. See `00-lead-directives.md`. The
   passages of this document that said otherwise were corrected the same day.
2. **Downloads beyond the approved set.** *Partly answered by the lead on 2026-11-11:* the Python packages
   mars-patcher needs (`jsonschema`, `frozendict` and the four they pull in) are approved and installed, pinned in
   `third_party/mars-patcher-pydeps/wheels.json`. Still open: Pyodide for SP-10; Node packages for the generator and web UI; Randovania's Fusion logic
   database; the project's own copies of armips and the mGBA runner (AD-18, AD-23, AD-44).
3. **Room-edit budget for Fusion boundary ends.** *Answered by the lead on 2026-11-11:* yes, as far as necessary
   (AD-37). Mixed elevator links (AD-38): the lead's direction of 2026-11-11 that crossing must be possible
   wherever a sector or an area changes is read as "yes" (a Reading in `00-lead-directives.md`; SP-24 still has to
   show an elevator arrival works after a hand-over).
4. **Save semantics.** *Answered by the lead on 2026-11-11:* two adventure files (confirmed after the layout was
   built). A statue or save-station save records both heroes and both worlds together; Continue, death and soft reset
   return to it; a crossing does not save (AD-11, AD-45; see `00-lead-directives.md`).
5. **Licence wording.** *Answered by the lead on 2026-11-11:* GPL-3.0-or-later (AD-24).
6. **Samus's code:** may the patch carry machine code compiled from the MIT Fusion decomp, if running her code in place
   (option d) fails (AD-12)?
7. **Header identity:** a new title and a new game code for the combined image?
8. **Generator language** after SP-10: TypeScript core, or a Python core in Pyodide that doubles as the apworld (AD-23)?
9. **Swap behaviour:** confirm the Reading that a swap may be refused or deferred where the hero cannot fit; the swap
   input (AD-34); default swap rules per preset (`gameplay-loops.md` questions 1 and 6); and the **default crossing
   hero policy** for S2/S3 seeds (`relay-to-native`, `refuse` or `keep-always`; AD-25 proposes `relay-to-native`).
   None of these blocks engine work. *Crossing hero policy answered by the lead on 2026-11-11:* from S2 a crossing
   keeps whichever hero walks in and is not a swap (AD-25). Still open there: hand over or refuse when the hero cannot
   exist on the far side yet.
10. **If Soma does not fit Fusion's 32 px tubes** (after SP-15): gate tubes on slide/bat, add a crouch-walk, or edit the
    tube rooms (AD-39)?
11. **Xanthus's labels:** may documents use Xanthus's Ghidra labels as names for Aria functions and variables, with
    attribution, or must they stay neutral (section 8 item 5)? (List-derived data is not part of this question: the
    lead's answer of 2026-11-11 allows it to be committed.)
12. **Spare machine:** can another machine or CI runner host long coverage tours (track G)?
13. **Soma scope:** soul count for 1.0, real or buffed physics, Samus-only edges versus per-character overlays, and
    whether the A1 "cosmetic proxy" (3-5 aw) is acceptable as a staging fallback if the reduced Soma misses its budget
    (AD-15, AD-17).
14. (Withdrawn in version 3: "walk right" in the lead's example reads as "directly"; section 7.4.)
15. **Julius** in the combined game (AD-43).
16. **Contact** with the cvaos-apworld and MARS maintainers about licences and collaboration.

Process reminder from the directives: once the project is established, remind the lead to switch Ultracode off.

---

## 13. What was verified for this document, and what was not

Verified by running or reading, in this session:
- Compiled a Thumb test function with `.tools/arm-gnu-toolchain-14.3.rel1/bin/arm-none-eabi-gcc -mcpu=arm7tdmi -mthumb`
  and disassembled it with `arm-none-eabi-objdump` (in the scratchpad, not in the project).
- DS's armips v0.11.0, `aos-runner-1.1.0` and `vendor/fuse/relink-data/relink-data.json` exist at the expected
  places (version 2, listed only).
- Version 3: opened `relink-data.json` in memory with `python3 -I` (nothing written anywhere). Top-level keys: `note`,
  `source`, `gameConfig` (with `armBranchSites`), `counts`, `blSites`, `pointerSites`. `pointerSites` is a
  newline-separated string, byte-identical to `DS/research/fuse-data/addrlist-b.txt`; both parse to the same set of
  36,384 addresses; `blSites` holds 22,896 entries.
- Version 3, read in ref clones: mf `src/data/generic_data.c` (`sSaveDataSramPointers` /
  `sSaveDataSramBackupPointers`), `src/sram_misc.c` (`WriteMostRecentFileToSram`,
  `WriteMostRecentFileBackupToSram`, `ReadAllFilesToEwram`), `src/softreset.c` (`SoftReset` ends in
  `GAME_MODE_TITLE`), `src/agbmain.c` (`gRebootGame` breaks the main loop; its only C setter is the erase-SRAM menu),
  `asm/crt0.s` (`b _start` at 0x080000C0); cvaos `src/main.c` (`SoftResetCheck`, `SoftReset(RESET_ALL)`) and
  `asm/libagbsyscall.s` (`SoftReset` = `svc 1` then `svc 0`).
- Version 3, read in reports: report 03 ("3 files + 3 quicksaves") and report 10 section 3.6 ("a main slot and a
  sleep/suspend slot"); report 10 appendix A provenance tags for the Aria names used here.
- Reference clone commits (`git log -1`): mf b1e9f25, cvaos bc23d84, mars-fusion-asm 32a9896 (tag 0.14.1),
  mars-patcher-py 3a250c8 (changelog shows 0.18.1 plus unreleased changes), mf-zm-info 2a0bc87.
- mars-patcher applies `asm/m4rs.bps` as its Fusion base patch (`mf/misc_patches.py`); its dependencies `jsonschema`
  and `frozendict` are not importable with the system Python 3.12.
- MARS `src/physics/instant-morph.s` reads a SELECT press; MARS's LICENSE.md carries the "any later version" clause.

Not checked here: no emulator run, image build or disassembly was done for this document, in either version. E3 has
not been re-run from the JSON (M0). Neither soft-reset chord was pressed in an emulator. Every other VERIFIED tag cites
a study or review measurement. The SRAM layout v2 is arithmetic on verified sizes; which Aria code writes a suspend or
quicksave slot, whether the 52 Aria SRAM sites are complete, and how Fusion repairs a main copy from its backup are
open (SP-02). The provisional kernel RAM areas in 3.3 and 3.4 rest on short canary runs by the studies (Aria room 0;
Fusion two doors and the map, vanilla, not MARS) and are re-checked in M1. The game-over and ending states of both
engines were not located.

---

## 14. Glossary

| Term | Meaning |
|---|---|
| **Crossing** | What the player experiences: walking through a door, tube, passage or elevator into the other game's map, with about one second of fade. Never called a reboot or a game switch in player-facing text |
| **Engine handoff** | The internal mechanism of a crossing: save live state, write the handoff record, reset RAM, enter the other engine's start-up code, load and place the hero |
| **Engine** | One of the two games' code running the machine. "Host engine" = the one running now; "home engine" = a hero's own game |
| **Native hero / visiting hero** | Soma in Aria and Samus in Fusion are native; Samus in Aria and Soma in Fusion are visiting |
| **One body** | The single hero in the world. A swap changes who it is, in place. Two bodies are out of scope |
| **Swap** | Changing the active hero in place, inside one engine, without a handoff |
| **Swap service** | The per-engine routine that performs a swap: predicates, snapshot, release, create, HUD |
| **Swap predicate** | A rule that refuses or defers a swap (for example `airborne`, `no_fit`, `no_vram`, `room.nativeOnly`). Data, enabled per mode |
| **Placement test, `fits()`** | Whether a hero's terrain box for a pose is free of solids at a spot; chooses the arrival pose or refuses |
| **Terrain box** | A hero's collision extent for terrain, per pose (not the hurtbox) |
| **swapSafe node** | A logic node where both heroes pass the placement test and the room allows swaps |
| **Same-room reload** | Fallback swap that re-enters the current room through the in-engine teleport with the new hero active |
| **Crossing hero policy** | Seed data saying what the kernel does with the hero at a crossing: `bound`, `relay-to-native`, `refuse` or `keep-always` (AD-25). Replaces version 2's "Relay rule", which is now the option `relay-to-native` |
| **Bound** | The crossing hero policy where the world decides the hero (castle Soma, station Samus); the first playable's behaviour, approved by the lead as temporary |
| **Kernel front end** | The kernel's own title and adventure-file select, the only file UI the player sees (section 4.5) |
| **S1 / S2 / S3** | Stages: natives only; Samus can be in the castle; Soma can be on the station |
| **Hero record** | A hero's persistent state (stats, equipment, statuses) in the shared block, in its home engine's layout |
| **Hero selector** | The new Aria byte that picks the player's create/update functions; distinct from `JuliusMode` |
| **Traits byte** | Per-hero flags that patched Aria sites read instead of `JuliusMode` (pickups, souls, menus, stats) |
| **Shared block** | Kernel-owned SRAM block per file and copy: CGI, hero records, world state, handoff record |
| **CGI** | Cross-game inventory: the global item, location, boss, event and discovered-link bits |
| **Handoff record** | The part of the live shared block that tells the target engine where and as whom to arrive |
| **Committed / live copy** | The last real save versus the state carried across crossings |
| **Kernel** | Project code at the kernel base (0x09000000 in layout A, from the layout manifest): boot selector and front end, handoff stub, SRAM driver, CGI projection, veneers |
| **Veneer** | A long-call stub between code regions more than 4 MiB apart |
| **`ARIA_DELTA`** | The offset of the relocated Aria (0x800000 in layout A) |
| **fusecv's list / relink list** | The `pointerSites` field of `DS/vendor/fuse/relink-data/relink-data.json`, used to relocate Aria; identical to `DS/research/fuse-data/addrlist-b.txt`. A byte-identical copy is included as `third_party/fusecv-relink/relink-data.json` by permission, credited to fusecv, and is what the build reads |
| **Poisoned image** | An Aria-only test image whose old window is filled with a poison pattern, so any missed pointer shows up |
| **Gate G** | The release gate: zero poison reads and zero vanilla diff over the coverage tour |
| **Coverage-state library / tour** | Savestates and scripted routes that reach bosses, cutscenes, endings and every room |
| **Buffer room** | An enemy-free walk-through room at an area boundary: Aria transition rooms, Fusion tube rooms |
| **Transition room (T room)** | One of Aria's 16 empty 1×1 rooms between sectors |
| **Tube room** | One of Fusion's 12 identical 19×14 rooms at sector tubes, a 32 px corridor |
| **Connector end** | One side of a link; it has a facing (entered walking left or right) |
| **Arrival record** | Per-end data the arrival hook needs (Aria room, camera, x, y, facing; Fusion area and door) |
| **`arrival_free`** | Logic rule: from every arrival, each allowed hero can walk back out with no items |
| **Promoted pair** | An interior door pair turned into two boundary ends; data-only only when hatchless |
| **Cycle rank** | How many door pairs of an area can be cut at the same time without disconnecting it |
| **Orphan end** | An end left unpaired when a vanilla link is split to make a cross-game link |
| **Boundary / own / none** | Connector groups: may cross games / game-internal shuffle / fixed |
| **Foreign-link index** | Fusion `sAreaConnections` destination area ≥ 0x80, meaning "leave this engine" |
| **Soma proxy / Samus proxy** | Fields the visiting hero writes so the host engine's camera, doors and enemies keep working |
| **Clip bridge** | Samus's collision adapter answering exact surfaces from Aria's 8 px grid |
| **MARS** | Metroid Advance Randomizer System: `mars-fusion-asm` and `mars-patcher`, GPL-3.0 |
| **EXPECT check** | A guard that verifies the original bytes before a template write |
| **SeedSpec** | The generator-to-patcher contract |
| **DS** | The lead's diamondsoul project, read-only, outside this repository |
| **Home Finales** | Default where Soma meets Graham, Julius and Chaos and Samus meets the SA-X and Omega |
| **Two Hearts** | The flagship goal: both finales must fall |

---

## 15. Changes in version 3 (critic's findings) and what was declined

**Applied.**
- SRAM (3.2): "Aria slots 4-5 unused" re-tagged REFUTED as stated / UNVERIFIED (reports 03 and 10); new patch 5
  (confine Aria's suspend/quicksave writes, or move the shared blocks); write-trace exit "Aria never writes
  0x5C00-0x64F7"; fallback rationale corrected (slot 6 moves with the base either way); Fusion's file interleave
  re-tagged VERIFIED from mf; the "does not validate" condition tagged INFERRED; patch 6 redirects
  `WriteMostRecentFileBackupToSram`; the 52 Aria sites tagged "found by scans, completeness UNVERIFIED".
- New section 4.5 and AD-45: kernel front end; Fusion soft reset, reboot and title/file-select handlers routed to the
  kernel; Aria's soft reset traced to `swi 0` (read, not run); game over hooked into 4.2; endings hooked to Two Hearts;
  native file selects unreachable; SP-25; M1 exit criterion; risk K27.
- fusecv's list: the builder reads only `pointerSites`; `blSites` and `armBranchSites` not needed (INFERRED); the
  existing evidence used `addrlist-b.txt`; the two were compared in memory and are identical (section 13); M0 re-runs E3
  from the JSON.
- AD-25 split into a lead-decided mechanism and a seed-data crossing hero policy with four options; `relay-to-native`
  proposed as default, needs the lead (Q9); "Relay rule" renamed throughout.
- Provisional kernel RAM for M1/M2 in both engines (3.3, 3.4) with canary checks; SP-08 split into SP-08K (gates M3,
  on the critical path), SP-08A (gates SP-12) and SP-08F (gates M6). The Fusion area is 0x02033000-0x020334FF rather
  than the critic's 0x020333FF, because the kernel needs about 0x500 bytes.
- SP-18 split into SP-18a (M1) and SP-18b (M5/M6).
- SP-12 depends on SP-05, SP-06 and SP-08A; SP-08A is in M4; SP-12 is called a work package and counted once in M5.
- 4.3.1 tagged per step; AD-31 status narrowed to "mechanism shown by v1".
- AD-40 now needs a spike (clone one transition room, inside SP-21); AD-42 is a design decision with warp-to-start as
  new engine work (1-2 aw, M3).
- SP-09 moved into M0; the kernel base comes from the layout manifest.
- Section 8 item 5: list-derived cleanup is an M0 task (dropped on 2026-11-11: the lead allows list-derived data); Q11 reduced to the Xanthus-label question; GH-only names
  replaced by neutral names plus addresses, with a provenance column in 4.3.1.
- Superseded-documents list added to the preamble.
- Units defined (all table figures are effort in aw/d; calendar only where stated); M5 reconciled with 10.4
  (22-33 aw = 6-9 agent-months minus M4); K1 corrected to 11 of 343 rooms.
- M0 exit: `--no-aos` for every combined-image run; AoS mode only for the poisoned Aria-only image.
- 7.5: 12 tube-class ends (14 with AQA-ARC); Q14 withdrawn, with a note in 7.4.

**Review changes resolved.**
- review-samus-in-aria #10 (S2 and S4 as blocking gates): applied (AD-14, SP-12, M4).
- review-samus-in-aria #3 (list of MARS patches touching Samus): applied as an SP-05 deliverable (AD-12).
- review-samus-in-aria #1 (Plan B fallback section): **declined** in AD-01; the Samus extraction path is dropped.
- review-samus-in-aria #7 (Samus state in the Fusion struct): **declined** in AD-10 in favour of review-combined-rom #4.
- review-soma-in-fusion #6, second half (timed-sequence and SA-X inventory): applied as an SP-07 deliverable; risk K28.
- review-soma-in-fusion #10 (A1 cosmetic proxy costed): applied in AD-15 (3-5 aw fallback).
- review-soma-in-fusion #3 (150 KiB INFERRED; Hippogryph not measured): applied in AD-15 and SP-15.
- review-randomizer-core #5 (`fusion_census.py` cap; `sEventBasedConnections` length): applied as an M0 task.
- review-randomizer-core #8 (re-estimate with Pyodide, converter fidelity, Aria logic without cvaos): applied in 10.4.
- review-world-interleave #4, second half (other readers of `sAreaConnections`): applied as an SP-21 deliverable.
- review-combined-rom #6 (report 13 carries list-derived addresses): applied as a required M0 cleanup (dropped on 2026-11-11: the lead allows list-derived data).

**Declined in part.**
- 4.3.1 step 4: the critic said the snapshot never ran. The swap study (1.2 and its build notes) records that v1 saved
  and restored the whole 0x190-byte player block, so the snapshot of Soma's block is tagged VERIFIED (v1); only the
  per-hero record with status effects is design.
- Superseded list: the critic named the two-body sections of `loops/race.md`, `staged.md` and `wildcard.md`. A search
  found no parked-partner or two-body design in them; they are listed as not superseded on the body model, with a note
  on their different uses of "Relay".
