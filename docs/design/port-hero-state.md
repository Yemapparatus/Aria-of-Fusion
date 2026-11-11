# Hero state across worlds: the hero records

Status: research and design proposal, 2026-11-11 (one-hour push). No game code changed. Evidence script:
`tools/spikes/hero-state/hero_state.py` (output `build/hero-state/summary.json`; the disassembly it was read from is
`build/hero-state/fusion_sramwrite.txt`, git-ignored). Builds on architecture AD-10, section 3.2 (shared block budget)
and section 4.2, `m1-shared-save.md`, `m1-front-end.md`, `m1-fusion-track.md` 14 and `m1-aria-track.md` 11.

The question: with one body, either hero in either world, a swap at any moment and a crossing that keeps whoever walks
in, where does each hero's own state live while that hero is in the other world, and how does it cross?

## 1. The answer in short

- Each hero has **one record**, owned by the kernel, in the shared block of the save chip. The record is the only
  truth about that hero. Each engine's own save still holds a copy of its native hero's fields (the games write them
  anyway), but **that copy is never trusted**: on every arrival and every continue, the record overrides it.
- In RAM, while an engine runs, both records sit in a **shared-block mirror** in that engine's kernel RAM. The hero
  who is active is "live" in the engine's own variables (native hero) or in the port's block (visiting hero); the
  inactive hero's record sits untouched in the mirror.
- The record is flushed from live variables into the mirror at three moments: **a swap** (the outgoing hero), **a
  crossing exit** and **a save** (the active hero). The mirror goes to the chip at a crossing exit (live copy) and at
  a save (committed copy). A swap writes nothing to the chip.
- The **shared block joins the checkpoint** exactly like a third engine: it has a live and a committed copy per file,
  it is copied live to committed at a save and committed to live at a death or continue, under the same directory
  journal. So both worlds and both heroes always roll back together.
- **Who walks in** is a byte in the shared block's live copy, written in the same write and under the same checksum as
  the records. The 16-bit token does not change.
- Sizes: Samus's record is 0x30 bytes, Soma's 0x1B0; with a 0x40-byte header and the CGI budget the block uses 0x320
  of 0x400. It fits (VERIFIED by the script's arithmetic over sizes read from the decomps).

## 2. What makes each hero

### 2.1 Samus

Fusion's save file is 0x1200 bytes, built by `SramWrite_ToEwram` (vanilla 0x0807F450; byte-identical on MARS,
`m1-mars-base.md`). I read its disassembly and listed which RAM goes where. The script checks that the routine's
45-word literal pool names the RAM addresses in the expected order (VERIFIED: pool check "ok" on the user's ROM). The
offsets below come from reading the store instructions (VERIFIED by reading, and since re-measured at run time on
vanilla and MARS: every RAM-backed entry of the script's map equals the chip's live copy, see "Independent
verification").

| Save offset | Size | RAM | What | Owner |
|---|---|---|---|---|
| 0x20 | 1 | 0x0300001B | `gAbilityCount` (MARS: `LastAbility`, the last pickup message index) | Samus, but only a message index on MARS |
| 0x58 | 8 | 0x0300003B | `gNumberOfCollectedTanks`; on MARS its first 4 bytes are `PermanentUpgrades` (beam, explosive, suit bits owned; infant Metroids count) | **MARS base: Samus** (bytes 0-2); byte 3 is a goal counter (team/CGI). **Vanilla base: world** (tanks collected per area, `gNumberOfCollectedTanks[gCurrentArea]++` in mf `src/bg_clip.c`, VERIFIED by reading) |
| 0x60 | 0x2C | 0x03001244 | `gSamusData`: pose, position, velocity, `weaponHighlighted` at +8 | transient, except `weaponHighlighted` (Samus) |
| 0xC4 | 0x10 | 0x03001310 | `gEquipment` | **Samus** except two bytes (below) |
| 0x1D-0x1F | | area, room, last door | transient (the arrival sets them; the script tags them so) |
| 0x18, 0x1C, 0x21-0x2B, 0x50, 0xD8-0xE7 | | game completion, events, sound events, security backup, never-reform blocks, MARS `MiscProgress` (stabilizers, X barriers, eye doors, major locations, story flags), timer | **world** |
| 0x2C-0x4F, 0x8C-0xD7, 0xE8 | | camera, BG positions, animation, echo, environment timers, music | transient (the arrival replaces them) |

`gEquipment` (16 bytes, layout from mf `include/structs/samus.h`, VERIFIED by parsing it): energy and max (u16 each),
missiles and max (u16 each), power bombs and max (u8 each), `beamStatus`, `weaponsStatus`, `suitMiscStatus`,
`securityHatchLevel`, `downloadedMaps`, `lowHealth`.

- `securityHatchLevel` (+0xD) is a **world** fact: on MARS it is a bit mask of unlocked station levels
  (`m1-mars-base.md`, VERIFIED there). It opens station doors whoever is the hero. It belongs in Fusion's own save (or
  the CGI if the randomizer makes it an item), not in Samus's record.
- `downloadedMaps` (+0xE) is **world** (which station maps are known).
- `lowHealth` (+0xF) is derived from energy.
- On MARS, `beamStatus`/`weaponsStatus`/`suitMiscStatus` are what is **enabled**; `PermanentUpgrades` bytes 0-2 are
  what is **owned** (MARS's item-select screen toggles between them; `src/nonlinear/item-select.s`,
  `common.s`, VERIFIED by reading). Both belong to Samus.

So Samus is about 25 bytes (script: 25 bytes of the save tagged "hero"), plus the beam selection byte. Samus has no
persistent status effects in Fusion (INFERRED: none are saved).

### 2.2 Soma

An Aria slot (0x47C) is three pieces written by `SaveData_SaveSlotToSram` (vanilla 0x08013620; cvaos
`src/code_08012744.c`, VERIFIED by reading; also `m1-aria-track.md` 11.2):

| Piece | EWRAM | Size | Owner |
|---|---|---|---|
| 1 | 0x0201325C-0x020133EB | 0x190 | the player block: **Soma** |
| 2 | 0x02000094-0x020000B3 | 0x20 | file header: name, current sector/room, summary, play time: **world/adventure** |
| 3 | 0x020000B4-0x0200037F | 0x2CC | map bits, room-entry camera and position, event flags, warp rooms, boss flags: **world** |

The player block (cvaos `include/structs/ewram.h`, `struct EwramData_unk1325C`, size 0x190; the script parses it: 40
fields, 27 of them hero stats):

| EWRAM | Field | Owner |
|---|---|---|
| 0x0201325C, 0x02013260 | two unknown words; the low byte of the first is also Aria's slot-0 lock byte (`m1-aria-track.md` risk 1) | unknown, keep verbatim |
| 0x02013264 | total souls collected | Soma |
| 0x02013266 | `currentCharacter` (Soma / Julius mode) | adventure mode, not Soma |
| 0x02013268-0x0201326D | equipped weapon, red/blue/yellow soul, armour, accessory | Soma |
| 0x02013279 | level | Soma |
| 0x0201327A-0x02013280 | HP, MP, max HP, max MP | Soma |
| 0x02013282-0x02013288 | base STR, CON, INT, LCK | Soma |
| 0x0201328C | experience (u32) | Soma |
| 0x02013290 | gold (u32) | Soma (the task says so; a shared purse is a mode question) |
| 0x02013294-0x0201331B | item (0x20), weapon (0x3B), armour (0x19), accessory (0x14) counts | Soma |
| 0x0201331C-0x02013394 | red, blue, yellow soul counts (two nibble rows each), ability souls | Soma |
| 0x02013396 | equipped ability souls | Soma |
| 0x02013398-0x0201339F | button set-up | a setting; keep with Soma |
| 0x020133A0-0x020133EB | 0x4C bytes not yet named | unknown, keep verbatim |

Not in the block: the calculated stats at 0x020131EE.. (recomputed by `Update_Player_Stats` 0x0804AD9C, aos-kb), and
**status effects** (poison, curse, petrify). The swap review found that `Init_Player_Entity` calls
`Reset_Player_Statuses(7)`, so a double swap would cure them (review-character-swap M2). Where the status bits live
is not measured (ASSUMED: the player entity and the ability-block word 0x020131B8, which carries a petrify bit per
aos-kb). The record keeps 16 bytes for them.

Run-time check (VERIFIED, "Independent verification"): across a room change no byte of the block changed, and across
a statue save only HP (0x0201327A, refilled) changed, while the world pieces changed (room, map, play time). Across a kill
with a level-up and a dropped weapon picked up, the hero fields changed as expected and so did two bytes of the
unnamed tail (0x020133A0, 0x020133D0), meaning unknown. A soul gain, a fixed castle item and a boss were not watched,
so "nothing of the world in the block" is shown only for those events, and the tail's owner is open.

**Decision taken here (Reading, for the lead to confirm):** Soma's record is the whole 0x190-byte block verbatim plus
16 bytes of extras. Splitting out the three non-hero fields would save 10 bytes and add risk; instead the loader
leaves `currentCharacter` to the adventure (it is rewritten from the Aria world on load) and treats the unknown bytes
as Soma's. (Verifier: two of the unknown tail bytes change on a kill or level-up; identify them before relying on
this, because if they are adventure-wide a death or a swap would carry them with the wrong owner.)

### 2.3 Hero versus world, the rule

A byte belongs to a hero if it would be wrong for the other hero to have it after a swap: health, ammo, levels,
inventories, equipment, what is owned and enabled. It belongs to a world if it describes a place: maps and map
downloads, events and story flags, doors, security levels, barriers, collected-location bits, boss flags, warp rooms.
Collected-location bits always stay with the world (or the CGI), never with the hero who collected the item, so a
death rolls back the item and its location bit together.

## 3. Where the records live

### 3.1 On the chip

The four reserved 0x400 rows in `layout.json` are the shared block: file 1 committed 0x5C00, file 1 live 0x6000, file
2 committed 0x6500, file 2 live 0x6900 (VERIFIED, `layout.json` "save").

| Offset | Size | Part |
|---|---|---|
| 0x000 | 0x20 | block header: magic "AoFS", version, size, sequence number, CRC-32 over 0x020-0x3FF, seed hash low 8 bytes |
| 0x020 | 0x20 | hero state (section 5) |
| 0x040 | 0x30 | Samus record (section 6.1) |
| 0x070 | 0x1B0 | Soma record (section 6.2) |
| 0x220 | 0x100 | CGI (not this piece; budget of architecture 3.2) |
| 0x320 | 0xE0 | spare |

The architecture's draft budget (0x330) had a 0x20 handoff record and a separate world-state row. The handoff record
is not needed (the token does that job, `m1-front-end.md` 5), and the world-state row merges into the hero-state row.

### 3.2 In RAM

Each engine keeps a 0x400 **mirror** of the active file's shared block in its kernel RAM, loaded at entry and written
back at exits and saves.

- **Fusion:** 0x02033000-0x020333FF, inside the provisional kernel slice 0x02033000-0x020334FF. Today the slice holds
  only `fusion_xing_*` at 0x020334F0-0x020334F8 (VERIFIED, `src/fusion/symbols.txt`), and Fusion's `InitializeGame`
  zero-fills it at every start-up (same source). The slice lies in the BG3 decompression area. A pre-filled canary of
  0x02033000-0x020333FF stayed intact for about 10 s of play (room change and back, pause screen) on vanilla and MARS
  (VERIFIED, "Independent verification"; `port-ram-watch.md` found 0x02033000-0x02033FFF unwritten in 10 sessions).
  Large rooms, elevators and save stations were not covered by either run.
- **Aria:** 0x0203E000-0x0203E3FF, inside the provisional kernel RAM 0x0203E000-0x0203EFFF (architecture 3.3, room-0
  canary VERIFIED there; `port-ram-watch.md` confirms it over 6 sessions). The front end zeroes only
  0x0203F000-0x0203FFFF, but Aria's own `InitializeGame` zeroes **all** EWRAM at every boot (`src/aria/symbols.txt`,
  `m1-aria-track.md` 12), and Fusion's zeroes its slice. So in both engines the mirror never survives a hand-over or an
  engine start-up: it holds nothing between engines, and `kernel_hero_load` must run after the engine's start-up
  (section 4 orders it so). INFERRED from those sources.
- The **visiting hero's live state** is in the port's own block (Samus cache block 0x02030000 in Aria; the Soma block
  in Fusion, not yet assigned, SP-08F). The **native hero's live state** is in the engine's own variables
  (`gEquipment` and its neighbours; the player block 0x0201325C).
- The **inactive hero** is only in the mirror. Nothing reads or writes it until a swap brings that hero in.

While a visitor is active, the host's native hero variables are **host scratch**: the visitor port may let the HUD or
door code read them, but they are not the native hero any more, and the native hero's record in the mirror is the
truth. This is why the record always overrides the native save on load (section 4).

## 4. Who writes what, when

| Moment | Flush live state into the mirror | Chip write | Directory |
|---|---|---|---|
| **Swap** (in place) | the outgoing hero (port or native serializer), then the incoming hero is built from its record | none | none |
| **Crossing exit** | the active hero | after the engine's own live slot: the whole mirror to the file's shared-block live row, verified | live bit 2 (shared block) set with the engine's live bit |
| **Arrival** (token 1..N) | — | read the live row (if its live bit is set) into the mirror; else build a fresh block from the seed's start records | none |
| **Save point** (either world, either hero) | the active hero | inside `kernel_save_commit_begin` / `kernel_save_commit`: mirror to the live row, then live row to the committed row | committed bit 2 joins the checkpoint; the existing journal covers it |
| **Death or Continue** (token 0x7FFE) | — | the kernel's restore copies committed to live for both engines **and** the shared block, then the arriving engine loads it | as today, plus bit 2 |

Ordering at a crossing exit (extends `m1-fusion-track.md` 14 and `m1-aria-track.md` 11): clear live bits (engine and
shared block); the engine writes its own live slot; flush the active hero; `kernel_hero_write_live`; mark both live
bits; hand over. A torn write leaves a bit clear, and the arrival then starts fresh (the existing rule), never with a
damaged record.

Ordering on arrival, in each engine's entry hook, after its own live or committed slot is loaded:

1. `kernel_hero_load(kind)` reads the right row into the mirror and checks the CRC.
2. **Override the native hero from its record** (Fusion: `gEquipment` bytes other than security and maps, `PermanentUpgrades`
   bytes 0-2 on the MARS base only, `weaponHighlighted`; Aria: the player block, keeping `currentCharacter` from the slot).
3. If the hero walking in is the visitor, the port builds it from its record into its block and places it at the
   arrival door; else the native hero is placed as today.

## 5. What the hand-over carries: who walks in

The hero state row (0x20 bytes at shared-block offset 0x020):

| Offset | Size | Field |
|---|---|---|
| 0x00 | 1 | active hero: 0 Samus, 1 Soma (the hero standing in the world at the moment of the write) |
| 0x01 | 1 | engine the block was written in: 0 Fusion, 1 Aria |
| 0x02 | 1 | flags: bit 0 Samus record valid, bit 1 Soma record valid, bit 2 the arrival must hand over to the other hero (staging rule, section 7) |
| 0x03 | 1 | swap state (cooldown frames left, pip), seed-defined meaning |
| 0x04 | 4 | swap counter (statistics, tie-break) |
| 0x08 | 8 | stage capabilities (which hero may exist in which world; copied from the seed, so engines do not hard-code it) |
| 0x10 | 0x10 | reserved, 0 |

**Why not the token.** The token's 16 bits are `engine << 15 | local index`, and the kernel checks the index against
the engine's arrival count (`m1-crossing-prototype.md` 2.1). A hero bit in it would change the kernel's check and the
crossing tables, and it would say who walks in while the records say something else if one write tore. Writing the
hero in the same block as the records, under one CRC, makes them agree by construction. The token stays as it is.

**The directory's spare byte** (0x0F, reserved 0) can carry a copy for the front end's file screen ("continue as
Samus"): bit f = committed hero of file f. It is optional; the shared block stays the authority.

## 6. Byte-level records

All little-endian. Each record starts with the same 0x10-byte header: hero id (1), record version (1), payload size
(2), CRC-16 of the payload (2), engine that last wrote it (1), reserved (9).

### 6.1 Samus record (0x30)

| Offset | Size | Field | From |
|---|---|---|---|
| 0x10 | 0x10 | `gEquipment` image (MARS layout; +0xD and +0xE are written but ignored on load; +0xF recomputed) | 0x03001310 |
| 0x20 | 3 | `PermanentUpgrades` bytes 0-2 (owned beam, explosive, suit). MARS base only: on the vanilla base these bytes are per-area tank counts (world) and must stay in Fusion's save, not travel with Samus | 0x0300003B |
| 0x23 | 1 | `weaponHighlighted` | `gSamusData` +8 (0x0300124C) |
| 0x24 | 1 | ability count (vanilla base only; MARS ignores) | 0x0300001B |
| 0x25 | 1 | status flags (none today; reserved for port statuses) | port |
| 0x26 | 0xA | reserved | |

The infant Metroid count (`PermanentUpgrades` byte 3) is a goal counter and belongs in the CGI. INFERRED (it counts
progress, not a hero ability); the lead may prefer it in the record.

### 6.2 Soma record (0x1B0)

| Offset | Size | Field | From |
|---|---|---|---|
| 0x010 | 0x190 | player block image | 0x0201325C-0x020133EB |
| 0x1A0 | 4 | status bits (poison, curse, petrify, and their timers' high bytes) | port; location ASSUMED |
| 0x1A4 | 2 | status timer | port |
| 0x1A6 | 0xA | reserved | |

## 7. The cases

**Samus saves at a castle statue.** The Samus port in Aria owns the statue touch for Samus. (1) Flush Samus from her
cache block into the mirror. (2) `kernel_save_commit_begin`. (3) Aria's own `SaveData_SaveSlotToSram` writes Aria's
committed slot: the player block it writes is Soma's frozen state (correct, and anyway overridden on load). (4) The
kernel writes the mirror to the shared live row and copies it to the committed row, makes Fusion's committed copy
equal to its live copy (as built), and writes the directory last (made in Aria; committed hero Samus). On Continue the
token 0x7FFE goes to Aria, Aria loads its committed slot, `kernel_hero_load(COMMITTED)` finds hero Samus, the port
builds her at the statue. **Open for the lead:** a statue refills Soma's HP and MP; should it refill Samus's energy
and ammo? (Fusion's save stations do not; recharge stations do.)

**Soma dies on the station.** The Soma port in Fusion detects HP 0 and runs its death animation, then calls
`kernel_restore_entry` (the same entry Fusion's game mode 8 uses today). The kernel copies committed to live for
Fusion, Aria and the shared block, and continues the engine and hero of the checkpoint. Everything since the save is
lost for both heroes and both worlds, including items Samus picked up and their location bits, together. No new
mechanism is needed beyond the shared block joining the copy.

**A swap right before a crossing.** The swap service runs from the main loop and finishes in one frame (create,
purge and record restore in one frame: VERIFIED for Aria, architecture 4.3). The crossing exit is taken in the door
transition. Two rules make this safe: (1) a swap request is not served while a door transition or a crossing fade
is running, and a queued request is dropped at the hand-over (the queue is RAM and dies with it); (2) the exit
flushes whichever hero is active at that frame. So if the swap completed before the door, the new hero walks through
and arrives as the new hero; if the door started first, the old hero crosses and the swap button press is lost.
**Reading:** rule (1) is an engine safety guard (like pause), not a mode rule, so it may live in the engine; the
mode's swap rule stays seed data.

**A hero who cannot exist on the far side yet** (staging, before both ports are built). The exit reads the stage
capabilities in the hero-state row; if the active hero is not allowed in the destination world, it flushes the
active hero, sets the other hero active and sets flag bit 2. The arrival builds the other hero from its record. This
is the first playable's "crossing changes hero" behaviour, as data, and disappears when the capabilities allow both.

**Power cut during a crossing write.** Live bits are cleared first and set last, so a torn shared-block write leaves
bit 2 clear; the arrival then refuses the live row and loads the committed one (both heroes from the checkpoint).
**Reading:** "fresh" for the shared block means "the checkpoint's records", not new-game records, because a new
hero record would hand the player an empty inventory mid-adventure. That differs from the engines' live slots, where
"fresh" means a new game of that world; see question 2 below.

## 8. Kernel calls

New kernel calls (Thumb-callable, beside `kernel_save_*`):

| Call | Does |
|---|---|
| `void *kernel_hero_record(int hero)` | pointer to that hero's record payload in this engine's mirror |
| `int kernel_hero_active(void)` / `void kernel_hero_set_active(int hero)` | read or change the active hero in the mirror (the swap service calls set after a successful swap) |
| `int kernel_hero_load(int kind)` | kind LIVE or COMMITTED: read the active file's row into the mirror, check magic and CRCs; returns 0, or -1 (then the mirror holds the committed row, or the seed's start records if there is none) |
| `int kernel_hero_write_live(void)` | recompute CRCs, write the mirror to the live row through the kernel's RAM-resident SRAM routine, verify; the caller marks the live bit as for the engine slots |
| commit and restore | `kernel_save_commit` and the restore copy the shared rows with the engine rows; directory bit 2 in the live and committed masks |

Engine-side serializers (each port owns its own pair; the native ones live in the engine's hook unit):

| Engine | Native hero | Visiting hero |
|---|---|---|
| Fusion | `fusion_samus_to_record` / `fusion_samus_from_record` | `fusion_soma_to_record` / `fusion_soma_from_record` (Soma port) |
| Aria | `aria_soma_to_record` / `aria_soma_from_record` | `aria_samus_to_record` / `aria_samus_from_record` (Samus port) |

A port never writes the chip itself; it fills or reads the mirror and the kernel does the chip.

## 9. Questions for the lead

1. Does a castle statue refill Samus's energy and ammo (and a station save point Soma's HP and MP)?
2. If a crossing's shared-block write tears, should the arrival take both heroes from the last checkpoint (proposed),
   or refuse the crossing's state altogether and continue from the checkpoint?
3. Is gold Soma's alone, or a team purse? Are the infant Metroid count and security levels team (CGI) facts, as
   proposed?

## 10. What I did and did not do

Ran: `tools/spikes/hero-state/hero_state.py` (no emulator). It disassembled nothing itself; I disassembled
`SramWrite_ToEwram` once with the project's objdump into `build/hero-state/`, read it, and the script checks the
literal pool against the ROM. Did not run: any emulator session; any watch of the save buffer to confirm the offsets
at run time; any check that 0x02033000-0x020333FF stays untouched in Fusion rooms; MARS's own `SramWrite_WorldData`
was not re-read (its world-only role is from `m1-mars-base.md`).

## What to build first

1. **Shared-block format in the kernel**: `struct shared_block` in `src/kernel/`, the CRC, `kernel_hero_load`,
   `kernel_hero_write_live`, `kernel_hero_record`, `kernel_hero_active`; generate the offsets into
   `aof_save_layout.h` from a new `layout.json` "shared_block" section (owner of `layout.json` to add it). Unit-test
   the format in `tools/tests` like the directory record.
2. **Join the checkpoint**: extend `kernel_save_commit` and the restore copy to the shared rows, and directory bit 2
   in the live and committed masks; extend `save-checkpoint` so a death restores a changed record.
3. **Native records at a crossing (SP-18a)**: `fusion_samus_to/from_record` and `aria_soma_to/from_record`, called at
   exit and arrival; an emulator check that crosses out and back and compares `gEquipment` + `PermanentUpgrades`
   and the player block byte for byte, and one that changes Samus's energy, crosses twice and finds it kept.
4. **Canary for the Fusion mirror**: a 60-second run through a large room, a save and an elevator with
   0x02033000-0x020333FF pre-filled, to confirm Fusion never writes it (else move the mirror).
5. **Hero-state row and the staging rule**: active hero, stage capabilities from the seed, and the exit's "hand over to
   the other hero" path, replacing the bound-hero code of the first playable.
6. **Visitor serializers** for the two ports (SP-18b) once their prototypes exist; add status bits after locating
   Soma's status storage (a short watch of poison and petrify).

## Independent verification

Done 2026-11-11 by a second agent, within the same push. Scripts in `tools/spikes/hero-state/` (`verify_*.py`),
outputs in `build/verify-hero-state/` (git-ignored). Each is one tracer session under 60 s (mGBA 0.10.5, HLE BIOS).

What I re-measured:

- **Author's script re-run**: `hero_state.py` runs clean; pool check "ok" (45 words), block sizes and `fits: true`
  reproduce. The arithmetic 0x20 + 0x20 + 0x30 + 0x1B0 + 0x100 = 0x320 <= 0x400, and the four shared-block rows in
  `layout.json` "save" are each 0x400 (0x5C00, 0x6000, 0x6500, 0x6900): VERIFIED by reading `layout.json`. cvaos
  `struct EwramData_unk1325C` is 0x190: VERIFIED by reading `ewram.h`.
- **Fusion save offsets at run time** (`verify_fusion_runtime.py [vanilla|mars]`): a Fusion-only image with the tube
  exit sent back into Fusion (as `fusion-save-resume`); marker values poked into `gEquipment` (energy, missiles,
  power bombs and their maxima), 0x0300003B-0x0300003D and 0x0300001B; RAM read at the exit frame; the exit writes
  Fusion's live copy (chip 0x1400) through Fusion's own save builder. Result on **both vanilla and MARS**: 35 of 36
  RAM-backed entries of `summary.json` "fusion_save_map" are byte-equal to the chip copy, including every "hero"
  entry with its markers (0x20, 0x58, 0xC4). The one difference is the music words at 0xE8, which the map already
  marks as built from other fields. VERIFIED. Not covered: MARS's `SramWrite_WorldData`, and a save at a save station
  (the exit path was used; INFERRED to run the same builder, as the copy matches).
- **Fusion mirror slot canary** (same script): 0x02033000-0x020333FF pre-filled after the arrival, then a walk into
  room 20 and back and the pause screen opened and closed, about 600 frames: 0 words changed, vanilla and MARS.
  VERIFIED for that; large rooms, elevators, a save station and other sectors not covered.
- **Soma's player block** (`verify_aria_block.py`): Aria-only image, new game, snapshots of 0x0201325C+0x190 and of
  0x02000094-0x0200037F. Room change: block unchanged, 10 world bytes changed. HP poked down by 10, then a statue save
  in sector 0 room 14: only HP changed in the block (back to full; the statue refill), 9 world bytes changed. VERIFIED.
- **Kill, level-up and a drop pickup** (`verify_aria_kill.py`): experience poked to 50000, walk right through a room
  change, attack until a kill (third attempt; the first two got none). Level 1 -> 24. In the block: level, HP, max HP,
  max MP, the four base stats, experience, one weapon count (0x020132B7, a dropped weapon picked up), and two bytes in
  the **unnamed** tail: 0x020133A0 (00 -> 01) and 0x020133D0 (FF -> 03). In the world pieces: room, map bits and
  0x02000362, 0x0200037C. VERIFIED. What the two unnamed bytes mean is not known; they change with play, so "the
  unnamed 0x4C bytes are Soma's" is now an open question, not a safe default (they could be adventure-wide, e.g. a
  bestiary or last-event record). A fixed castle item (one with a location bit) and a soul gain were not watched.

What I changed in this document:

- 2.1: the save-offset tag now cites the run-time check; 0x1D-0x1F (area, room, door) moved from "world" to
  "transient" (the author's own script tags them transient).
- 2.1, 4, 6.1: `gNumberOfCollectedTanks` bytes 0-2 are Samus's only on the MARS base. On vanilla they are tanks
  collected per area (mf `src/bg_clip.c`), a world fact; carrying them in Samus's record would move collection
  counts with the hero. The script's "25 hero bytes" is a coarse count (all 8 bytes at 0x58, all 16 of `gEquipment`, the
  ability count); without the tank bytes and the three world/derived `gEquipment` bytes it is 14 on vanilla and 17
  on MARS. The 0x30 record still fits either way.
- 2.2: added the run-time block diff and its limits.
- 3.2: the Fusion mirror canary result; and Aria's `InitializeGame` zeroes all EWRAM at every boot, so neither
  engine's mirror survives a hand-over (the old text implied the Aria mirror is untouched because only the front end
  zeroes 0x0203F000). The design already reloads from the chip after start-up, so the conclusion stands.

What remains unproven:

- That the block holds nothing of the world across a soul gain, a fixed item pickup, a boss kill, Julius mode; and
  what 0x020133A0-0x020133EB holds (two of its bytes change on a kill or level-up).
- Where Soma's status effects live (still ASSUMED, section 2.2).
- The Fusion mirror over large rooms, elevators, save stations, cutscenes and the other sectors.
- Every kernel call, ordering and torn-write rule in sections 4, 5 and 8: designs, none built or run.
