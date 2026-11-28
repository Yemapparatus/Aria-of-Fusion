# M14: foreign items, the one item pool (round R1, lane F, 2026-11-21)

The lead's decision (`00-lead-directives.md`, 2026-11-21, "the combined randomizer: scope, sources, pool, crossings
and name"):

> One pool for both games of all of the items of both games. If Soma picks up a Samus item, that item simply goes into
> Samus's inventory to be used by her after a swap. Same with vice versa with Soma

This is package F of `m14-randomizer.md` 3: the design, and the first build in both engines behind one build option.
Claims are tagged VERIFIED (measured or read in this session, how said), INFERRED or ASSUMED. Addresses are vanilla
unless marked "MARS address". Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`; nothing
ran on hardware.

## 1. Results in one page

- **A pickup always goes to its owner, whoever takes it, in either world.** Built behind `build_combined.py
  --one-pool` (define `AOF_ONE_POOL`, the one flag the units read), which needs the hero units, a MARS base and both
  tables (the castle's `--samus-pickups`, the station's `--soma-pickups`). VERIFIED by two new emulator checks,
  `foreign-station` and `foreign-castle`, both PASS, and seven mutations, each failing its check (section 7).
- **Without `--one-pool` nothing changed:** `make samus-mode` (4e5c1c2c), `make demo` (a808aacf) and `make demo-mars`
  (0979ad03) are byte for byte what m1 53cb484 builds. VERIFIED (each built from this branch and from 53cb484's
  tree, SHA-1 compared; section 8).
- **Where the picker's world holds the owner's state, the world's own code delivers it, as before:** Samus's kit on
  the station is Fusion's gEquipment whoever plays (her record follows it: `src/soma/life.c`), Soma's state in the
  castle is Aria's player block whoever plays. New: the castle's block and Soma's record are now kept as one
  (section 5), so what Samus takes for him in the castle reaches him on the station, and what the station gives
  him reaches the castle (the open question of `m10-doppelganger.md` 9).
- **Where it does not, the item goes into the foreign record** (section 3), a third record of the kernel's shared
  block, which is in the checkpoint as the heroes' records are: a save commits it, a death and Continue bring back
  the committed copy, a crossing carries the live one. The owner gets it when built in play: an arrival as that hero
  in either world, and the swap's re-entry, which is an arrival (lane S). VERIFIED for both directions through a
  save, a death, Continue after a power cycle and a crossing (section 6).
- **Metroids count for go mode whoever takes them:** a Metroid taken in the castle (by either hero) goes into the
  foreign record's station part and into MARS's count at the next start of Fusion, whoever is the hero there; one
  taken on the station is MARS's own, for either hero. VERIFIED for Soma in the castle (MARS's count 0 -> 1 at his
  station arrival, kept through a station save and a death).
- **The box says whose it is:** "Soma: Pitch Black Suit" (Samus on the station), "Samus: Missile Tank" (Soma in the
  castle; Soma taking one of MARS's own items on the station gets the same "Samus: " box). VERIFIED (decoded from
  the unit's text, and Aria's box text id; pictures looked at). **Not built:** the "Soma: " box for Aria's own
  pickups and souls taken by Samus in the castle (section 9).
- **A version 1 chip in a `--one-pool` image is refused cleanly** (the coordinating session's request): Continue
  works from the engines' slots, the kernel reads no block (the heroes' kernel records of that chip are not used),
  and the first hero write makes a fresh version 2 block. VERIFIED (`foreign-station` session V).
- **Found and fixed on the way:** on the MARS bases a *fresh* Fusion arrival (no Fusion live copy yet) reached
  neither `fusion_arrival_pose` nor `fusion_resume_place`, so it took neither Samus's record nor (now) the foreign
  record. In `--one-pool` images it does both (section 4.3). Lane S's swap needs it (section 10).

## 2. The rule, case by case

| Picker | Where | Owner | What happens (`--one-pool`) | Built |
|---|---|---|---|---|
| Samus | station, MARS's own spot | Samus | MARS's own, as always | (vanilla MARS) |
| Soma | station, MARS's own spot | Samus | MARS's own into gEquipment (her kit on the station); her record at his exit or save (`life.c`, as before); the box "Samus: <name>" | yes, box new |
| Soma | station, Metroid | the station | MARS's own count (PermanentUpgrades +3), MARS's box | (MARS) INFERRED, not run |
| Samus | station, a station-table spot | Soma | MARS's touch, jingle and box; her kit put back; the spot's bit in the foreign record; box "Soma: <names>" | yes |
| Soma, record not valid | station, a station-table spot | Soma | the same as Samus (before m14 he got MARS's item there) | yes, not run |
| Soma | station, a station-table spot | Soma | his record, as before (`pickups.c` give) | (lane P) |
| Soma | castle, Aria's own pickup | Soma | Aria's own, as always | (vanilla Aria) |
| Samus | castle, Aria's own pickup or soul | Soma | Aria's own, into his block (his castle state); his record from the block at her next store (section 5) | yes (sync); the "Soma: " box not built |
| Soma | castle, a castle-table spot | Samus | the Fusion item drawn for him too; Aria's contact rule; her part of the foreign record; box "Samus: <name>" | yes |
| either | castle, a castle-table Metroid | the station | the foreign record's Metroid count; box "Infant Metroid" | yes (Soma run; Samus the same code, not run) |
| Samus | castle, a castle-table spot | Samus | her kit, as before (`m7-samus-pickups.md`) | (M7) |

A castle-table **soul canister** broken by Soma still gives Aria's own soul (section 9).

## 3. The foreign record

`src/kernel/include/foreign.h` (its format, the units' helpers); the kernel keeps it opaque.

**Where.** In `--one-pool` images the shared block is **version 2** with its used part grown from 0x220 to 0x260; the
foreign record is the 0x40 bytes at block offset 0x220, its valid flag bit 2 of the hero-state flags byte (bits 0 and 1
are the heroes' records). `kernel_hero_read` and `kernel_hero_write` take it as id 2 (`KERNEL_HERO_FOREIGN`, 0x40
bytes), `kernel_hero_set_active` refuses it. It is inside each 0x400 copy of the block, so no chip row changed hands
(granted by the coordinating session, `R1-ram.md`). `layout.json` "save" -> "shared_block" -> "one_pool" is the single
source; `tools/savelayout.py` emits `AOF_SAVE_SHARED_*_ONE_POOL` and `AOF_SAVE_SHARED_FOREIGN_*` into every image's
header and `src/kernel/save.c` picks them under `AOF_ONE_POOL`; the Python model is `savelayout.load(one_pool=True)`.
Every other image keeps version 1 and 0x220, so no chip they wrote changes meaning. VERIFIED (unit tests
`OnePoolBlockModelTest`; the checks read every chip through the model).

**Why the block and not the owner's record.** A hero whose record is not valid yet (New as Samus: Soma has never
been in play) has no record to write into, and the picker's unit cannot build the other game's state from nothing
(`hero.c`: "the unit cannot build an Aria player block from nothing"). The foreign record holds the item until the
owner is built in play, whatever his or her state then is. It also keeps each engine writing only its own hero's
format.

**Format** (all zero = empty, and what a read gives while it is not valid):

| Offset | Size | Field | Set by | Drained by |
|---|---|---|---|---|
| 0x00 | 1 | format, 1 once written | any writer | |
| 0x04 | 1 each | Samus: Missile, Energy, Power Bomb Tanks not yet hers | the Samus unit (Soma in the castle) | Samus built in play |
| 0x08 | 4 | Samus: bit n = MARS upgrade id n not yet hers | the same | the same |
| 0x0C | 1 | infant Metroids taken in the castle, not yet in MARS's count | the Samus unit (either hero) | every start of Fusion |
| 0x10 | 16 | Soma: bit j = MARS minor location j (a station-table spot) taken for him | the Soma unit (Samus, or Soma without a valid record) | Soma built in play |
| 0x20 | 4 | Soma: bit k = MARS major location k, likewise | the same | the same |
| 0x24-0x2C | 1 each | counters (diagnostic; they roll back with the record): Samus items set, Soma spots set, Metroids set; drains to Samus (Fusion, castle), to Soma (castle, station), of Metroids | | |

Samus's part is by **item** (her items are counted or are bits, so a count is enough); Soma's by **spot** (his things
are many, a spot may give several, and 160 bits cover every spot the station table can name). The things of a spot
are the station table's (`tools/soma_pickups.py asm`), which `--one-pool` builds into the Aria unit as well as the
Soma unit.

**Draining clears at once.** A drain gives the items to the owner's state in RAM and clears them in the kernel's live
copy in the same pass. Every real way out of play after an arrival stores that state first (an exit, a save, SLEEP,
the swap's re-entry: `lane-S-R1.md`), or goes back to the checkpoint (a death, a soft reset, a power cut), where the
foreign record and the owner's state are restored together. INFERRED from the kernel contract (`m3-hero-kernel.md`
7) and the code of every exit; the test probe's hand-over is the one exception (it writes no engine copy), so the
checks store before each probe hand-over that follows a drain.

## 4. As built

### 4.1 The station (`src/soma/pickups.c`, `hero.c`; patches `soma-pk-tank`, `soma-pk-major`, `soma-pk-message` as before)

- `soma_pk_obtain` / `soma_pk_major_obtain`: a station-table spot taken by Samus, or by Soma whose record was not valid
  at the arrival: MARS's own call for the jingle and the box, her gEquipment and PermanentUpgrades (and the weapon
  graphics flag) put back, `fg_spot` sets the spot's bit (one read and one write of the kernel), and the box is his
  things' as for him with the first name "Soma: <name>" (`thing_text`, `struct Fg` +0..+2). An unnamed spot taken
  by Soma: MARS's own call (into her kit, as before) and the box "Samus: <name>" with a blank second line
  (`fg_samus_box`; our own names of MARS's upgrades; none for the security levels, the consoles, the Metroids).
- `soma_pk_foreign_drain` (from `soma_resolve`, once he is the hero with a valid record): every bit of his part gives
  its spot's things into his record as his own take does (`give`), then his record is committed
  (`soma_hero_rec_commit`), his abilities worked out again, and the bits cleared. No box.
- RAM: `struct Fg`, IWRAM 0x03006410-0x0300641F (granted; it was `struct Pk`'s text, unused since round 4; `text`
  shrinks to 48 halfwords at +0x20). +0x0E, +0x0F are the Fusion unit's drain diagnostics.

### 4.2 The castle (`src/samus/pickups.c`, `pickups_hook.s`, `samus.c`; `src/aria/crossing.c`; patches as before)

- The castle table's spots are Fusion items whoever is the hero (`pk_may`; before, Soma got Aria's own there). While
  Soma is the hero and one is on screen, `pk_frame` fills OBJ rows 2 and 3 with Fusion's common OBJ rows 3 and 4 (her
  rows, which `weapons.c` fills while she is drawn; Aria leaves them unused, the survey of `m3-heroes.md` 6), so the
  items have her colours (VERIFIED: palette RAM equals the image's bytes while they are on his screen; pictures
  `build/test/foreign-castle/C-item-17.png`, `-64.png`, looked at: the Missile Tank and the Metroid beside him).
- `pk_foreign_take` (Soma's touch, or a Metroid by either): `fr_add_samus` into the foreign record, Aria's item sound
  0xB6 for him (ASSUMED the right one of Aria's five pickup sounds; not compared by ear), her jingle for her Metroid,
  Aria's box with a text id of ours, 0x7F20 + id ("Samus: <name>", the Metroid's "Infant Metroid"; the text gate
  answers 64 ids in a `--one-pool` image), Aria's flag set, a canister item's own soul let out as before.
- `sm_pk_drain` (from her update, once a boot, the frame after she is built from her record or new): her part into
  her kit by MARS's figures (`sm_life_pickup`, as her own take of each), then cleared. Not run by a check (section 9).
- The infant Metroid in the castle table: `tools/samus_pickups.py` accepts "Infant Metroid" (MARS id 28, drawn with
  MARS's item graphic 30) with `--one-pool` only and refuses it without; without it the generated table is what it was.
- `src/aria/crossing.c`: `aria_foreign_drain` (every boot in play, whoever is the hero, in `aria_player_init` after
  the whole-block apply of section 5): every bit of Soma's part gives its spot's things into the player block as
  Aria's own room pickup adds them (cvaos `sub_080441F8`, the same rule as `pickups.c` `give`), then cleared. A spot
  with one of the station's own "special" things (the charged swing) is left for his next station arrival.
- RAM: the Samus pickups block, EWRAM 0x0203DCE8-0x0203DCFF (+0x28..+0x3F, granted).

### 4.3 Fusion (`src/fusion/crossing.c`)

`fusion_foreign_drain` after `native_apply` at every arrival: the Metroid count into MARS's PermanentUpgrades +3
whoever is the hero; Samus's part, when she is the hero, into gEquipment and PermanentUpgrades by MARS's ObtainUpgrade
figures (TankIncrements through MARS's pointer, MajorUpgradeInfo's bytes and bits, the data increments of Missiles and
Power Bombs, the weapon graphics reloaded); then cleared. **On the MARS bases a fresh arrival** (no Fusion live copy)
runs through `fusion_mars_exit_pos` only, which called neither `native_apply` nor anything after it; in `--one-pool`
images it now calls `native_apply` and the drain there (VERIFIED: before, the castle's Metroid never reached MARS's
count on Soma's first station arrival, `tools/spikes/foreign-items/debug_arrival.py` and the check; after, 0 -> 1).
Every other image keeps the old path: a fresh MARS arrival still ignores Samus's valid record there (section 10).

## 5. Soma's block and his record, kept as one (`--one-pool`)

Before m14 a castle arrival took only HP, MP and the worn sets from his record, and only Soma's own stores wrote it:
the station's gains did not come back to the castle (`m10-doppelganger.md` 9), and what Samus took for him in the
castle never reached his record. In `--one-pool` images:

- **Every Aria store, whoever is the hero** (an exit, a statue, SLEEP; after VISITOR_HOST has put back what her port
  used of the block, H2), writes his record from the block. While she is the hero the record's status bytes (lane D's
  sets, lane C's charged swing) are kept from the record, since `doppel.c` knows them only while he plays.
- **Every Aria arrival, whoever is the hero** (stage `ARRIVAL_MARK`; lane S adds the swap's resume), takes the whole
  block (but +0x0A, the character) from his valid record, before `doppel.c`'s boot reads it.

VERIFIED: Samus's castle exit writes his record from the block (`foreign-station` S; the mutation `sync` fails it), and
a record changed on the station (a stand-in: the probe's write of one more item 0, as his own take there would) is his
block when he walks into the castle.

## 6. The checks

Both build one image: the bare MARS base (the playtest image's), the front end with the hero question, the hero units,
the test unit hero-probe, the two tables (the castle's with 00-05's Energy Tank made an infant Metroid, written into
the check's folder) and `--one-pool`. Every session's chip write trace is clean (VERIFIED: 0 violations of 139,804,
84,178 and 25,776 stores).

**`foreign-station`** (`tools/emu_checks/foreign_items.py`). Session S, New as Samus:
- Sector 4 room 23's Power Bomb Tank spot (MARS minor location 68; the station table's Pitch Black Suit): the box
  "Soma: Pitch Black Suit" / Aria's description; her kit unchanged; MARS's collected bit set; bit 68 in the live
  foreign record.
- A save (the probe: Fusion's own save code and the kernel's commit): the bit committed. A death: Continue on the
  station, the bit kept, the spot gone. A power cycle, Continue: the same.
- LEFT through Sector 1's west tube: the castle (03-23) as Samus; his block holds the suit (1), the bit cleared, the
  castle's drain counted. RIGHT back: his record on the chip holds it.
- Soma made the active hero (the probe) and handed over to the tube room: his record valid, holding the suit. His
  record changed there (the stand-in), LEFT into the castle as Soma: his block is that record.
- Session V: a version 1 chip (the same options without `--one-pool`, New as Samus, a save) Continued on this image:
  the station with Samus, `kernel_hero_state` 0xFF000000 (no block), and after the first hero write and a save a
  version 2 block.

**`foreign-castle`**. Session C, New as Soma:
- 00-05: the table's Missile Tank (flag 17) and Metroid (64) are Fusion items of ours although he is the hero, rows 2
  and 3 hold her colours. Each moved onto him and taken by Aria's contact rule: his inventory unchanged, Aria's flags
  set, boxes 0x7F38 ("Samus: Missile Tank") and 0x7F3C ("Infant Metroid"), the live foreign record one Missile Tank
  and one Metroid.
- A save in Aria (the probe) and a death: Continue in 00-05, neither comes back, the record kept. A power cycle and
  Continue: the same.
- 03-23 and RIGHT: the station as Soma; MARS's count 0 -> 1, the Metroid gone from the record, the Missile Tank still
  there. A station save and a death: the count still 1.
- Samus made active (the probe) and handed over to the tube room: her missiles 0/0 -> 5/5 (MARS's figure, read from
  the image), her part empty, her drain counted.

About 40 s (station) and 30 s (castle) each, image builds included. VERIFIED (run).

## 7. Mutations (`FOREIGN_ITEMS_MUTATE=<name> python3 tools/test_emu.py --out build/fr-mut-<name> <check>`)

| Name | Define | What breaks | Check, problems |
|---|---|---|---|
| `station-lost` | `SOMA_MUT_FR_NO_SPOT` | Samus's take of his spot sets nothing | `foreign-station` FAIL, 6 |
| `castle-drain` | `ARIA_MUT_FR_NO_DRAIN` | the castle never gives him what the record holds | `foreign-station` FAIL, 3 |
| `sync` | `ARIA_MUT_FR_NO_SYNC` | block and record kept apart, as before | `foreign-station` FAIL, 3 |
| `castle-lost` | `SM_PK_MUT_FR_LOST` | Soma's take of her item sets nothing | `foreign-castle` FAIL, 8 |
| `castle-aria` | `SM_PK_MUT_FR_ARIA` | the table's spots are Aria's own for Soma, as before | `foreign-castle` FAIL, 13 |
| `metroids` | `FUSION_MUT_FR_NO_METROIDS` | the castle's Metroids never reach MARS's count | `foreign-castle` FAIL, 2 |
| `samus-drain` | `FUSION_MUT_FR_NO_SAMUS` | her castle items never reach her on the station | `foreign-castle` FAIL, 2 |

All seven run, all fail. VERIFIED. (`SOMA_MUT_FR_NO_DRAIN` and `SM_PK_MUT_FR_NO_DRAIN`, the station's drain for him and
the castle's for her, exist but no check reaches those paths: section 9.)

## 8. What else was run

- `make test-unit`: 273 tests OK (271 and the two of `OnePoolBlockModelTest`). VERIFIED.
- The three shipped images built from this branch and from 53cb484's tree (`git archive` into the scratchpad): equal
  SHA-1s, above. VERIFIED.
- The full suite before the commit: section 11.

## 9. Not done, not run, open

**Round R2 (lane D, 2026-11-22): every item of this section and of section 11 is now built or run, except a Metroid
on the station taken by Soma. See `m14-drops.md` 4.**

- **The "Soma: " box for Aria's own pickups and souls taken by Samus in the castle.** They go to him (his block, now
  his record), but the box is Aria's own name. It needs one more Aria site (the item handler's call of the box,
  `sub_0800EF98`, or its entry while she is the hero) and about 40 bytes of EWRAM for the prefixed string. Asked of
  the coordinating session for R2.
- **The station's Aria pictures for Samus.** She sees MARS's tank graphic at a station-table spot (lane P's pictures
  are drawn only while he is the hero). The randomizer's image needs his pictures for both heroes; a canister then
  needs her way to break it.
- **A castle-table soul canister broken by Soma** still gives Aria's own soul, not the table's Fusion item: Aria's own
  canister break has no gate of ours (hers does, `candles.c`). R2, with the castle's location list.
- **Not run:** Samus's castle drain (`sm_pk_drain`: Soma takes her item in the castle and she is next built in the
  castle, which needs the swap there); Soma's station drain (`soma_pk_foreign_drain`: a spot of his taken while he
  was not in play, drained on the station; the checks drain it in the castle first); a Metroid taken by Samus in the
  castle; a Metroid on the station taken by Soma (MARS's own path); Soma taking a station-table spot with his record
  not valid; the `vanilla` and `mars-demo` bases (the checks build the bare MARS base only; `--one-pool` refuses
  vanilla).
- **The starting souls of the Soma table** (`start`) are written only when New starts as Soma: with New as Samus his
  first record (made by her castle store, section 5) lacks Grave Keeper and Kicker Skeleton. For lane G and the lead:
  the randomizer's starting items belong to each hero's first record whichever hero starts.

## 10. For the other lanes

- **Lane S (the swap):** what is applied at an arrival applies after the swap's re-entry: the foreign drains are in
  `native_apply`'s neighbours (Fusion), `soma_resolve` (station), `aria_player_init` (castle) and the Samus unit's
  first update (castle). The record sync of section 5 is the castle's copy rule for a swap there too; with it
  `soma_native_store` writes his record also while she is the hero (`lane-S-R1.md` assumed it returns then). **On the
  MARS bases a fresh Fusion arrival ignores Samus's valid record** in every image without `--one-pool`
  (`fusion_mars_exit_pos`; section 4.3): a swap to Samus in the castle followed by her first station arrival would
  lose her castle gains there. Fixed for `--one-pool` images only.
- **Lane G (SeedSpec):** agreed in the shared notes: every placement names its item by owner and the owner's words,
  `{"hero": "samus", "kind": ..., "name": "Missile Tank", "mars": 24}` or `{"hero": "soma", "kind": "red soul", "name":
  "Skeleton"}`, with a per-location `"foreign"` flag; "Infant Metroid" counts for go mode whoever takes it. The patcher
  (R2) turns foreign castle placements into castle-table rows and foreign station placements into station-table spots.
- **Lane I:** `--one-pool` is off in every Makefile target; the two checks build their own image. CLAUDE.md's counts:
  273 unit tests, two more emulator checks.

## 11. The lead's later decisions (2026-11-21, relayed by the coordinating session; `00-lead-directives.md` on m1)

**Shared items.** Keycards, Metroids and books are shared: whoever takes one, both heroes have it. They are not
foreign items, and their box names the item alone, with no "Samus: " or "Soma: ".

- *Metroids:* already so. A castle Metroid goes to the station's count (the foreign record's station part, drained at
  every start of Fusion whoever is the hero), never to her kit, and its box is "Infant Metroid"; a station Metroid is
  MARS's own count and box for either hero (`fg_samus_box` names none). VERIFIED for the castle (section 6); the
  station INFERRED (MARS's path, not run).
- *Keycards:* on the station already so: a security level is MARS's own for either hero (no seed row; its byte,
  gEquipment +0x0D, is the world's, which `native_apply` leaves alone), with MARS's box (`fg_samus_box` names none).
  INFERRED from the code, not run. **In the castle not built:** the castle table has no keycard. It would be the
  Metroid's way: MARS's ids 1, 5, 9, 12, 19 accepted by `tools/samus_pickups.py` with `--one-pool`, drawn with their
  item graphics, a station byte of the foreign record (the levels' bits) set by either hero, OR-ed into gEquipment
  +0x0D at every start of Fusion; the box the level's name. Small (INFERRED: the Metroid's code path, about half a
  day).
- *Books:* not in the pool yet (Graham's books and their text are round R2's, `m14-randomizer.md` 6). The rule for
  them: world state of the castle (Aria's own pickup flag and the goal's check), never a hero's inventory. A book on
  the station would go into a castle byte of the foreign record drained at every castle boot whoever is the hero,
  as the Metroids are drained into the station.

**Drops.** Samus's kills in the castle give drops, souls included, and a soul she collects goes to Soma as a foreign
item; every enemy's drop can hold any item of either game, at Aria's drop rate.

- *Already so:* her kills run Aria's own kill path (experience, the soul roll, the item roll: cvaos's enemy death code
  around 0x08068466-0x080685FC, read, which calls `sub_0804459C` for a soul and `sub_08044054(x, y, 0xFF, ..., 0)` for
  an item), and a soul or item she takes from a drop goes into Aria's player block, his castle state (VERIFIED in
  stage 4: "a Merman's soul from a kill", `m3-heroes.md` 1), which `--one-pool` now writes into his record at her
  next store (section 5). An Aria thing in any drop slot is therefore Aria data the patcher writes into the enemies'
  drop table (as Fuse's randomizer does); no code.
- *Not built:* a **Samus item in a drop slot**, and the "Soma: " box for what she takes there (the same gap as section
  9's). What it would take: (1) SeedSpec's drop slots per enemy (lane G's `aria/drop/...` locations) and a generated
  table by enemy and slot; (2) a gate at the kill code's two calls (two guarded Aria sites, the enemy's entity in a
  register there), which makes our Fusion-item entity instead when the slot holds one of hers, as `sm_pk_create` does
  for a room pickup; (3) a rule the lead should decide: a drop of hers is taken once (a bit per drop slot in the
  foreign record or Aria's flags), or a Missile Tank on a common enemy is endless capacity; (4) her items then go
  through the same `pk_foreign_take` / her own take. INFERRED about one agent-week with checks, after lane G's drop
  locations exist.

## 12. Measured state at the commit

`make test JOBS=6` in this worktree on 01f08da (the code of this commit; only this document changed after it): 273 unit
tests OK, 372 of 372 emulator checks PASS (the 370 of m1 53cb484 and `foreign-station`, `foreign-castle`), none
skipped; 44 minutes, the laptop shared with the other lanes' runs. VERIFIED (run).

## 13. Batch 16 (2026-11-27, lane C): a Samus item Soma takes shows vanilla Fusion's message

The lead (`00-lead-directives.md`, 2026-11-27, playtest notes on release 344b): "Samus item descriptions shouid match
vanilla when Soma picks them up". **Reading** (the directive's): the text is the message vanilla Fusion shows for that
item, in either world.

### 13.1 Measured

| Who takes a Samus item, where | Shown before batch 16 | How measured |
|---|---|---|
| Samus, station (MARS's own item) | MARS's message banner: two lines, the item's acquisition line and its effect line | VERIFIED: picture, `foreign-messages` session S |
| Soma, station (MARS's own item: a tank spot or a major) | the item's name alone and a blank second line (`fg_samus_box`, since 2026-11-22) | VERIFIED: picture of the breakage `name-box` (the code of before), session M |
| Samus, castle (a castle-table spot or a drop) | Aria's one-line item box, the name alone (`sm_pk_texts`) | VERIFIED: `seed-castle-boxes` (every kind, both heroes) PASS on this branch, and the code |
| Soma, castle (the same) | the same box and name (`sm_pk_texts_more`, no prefix since 2026-11-22) | the same |

- **What vanilla shows** (`tools/spikes/c16-compass/fusion_msgs.py`; it prints to the terminal only, no game text is
  in any file): each of the 25 messages of the upgrades, the security levels and the tanks is two lines. In Aria's box
  font (its glyph advances, 0x080E2EC0) the lines are 87 to 143 px wide; one message of the 25 has both lines within
  the 113 px Aria's item box holds (`m15-playtest-seed.md` 2), and seven (Missiles, Super Missiles, Bombs, Power
  Bombs, Diffusion Missiles, Morph Ball, Charge Beam) have a control line with Fusion's button glyphs, which Aria's
  font does not have. VERIFIED (read from the user's ROMs).
- **MARS's messages are vanilla's** (`tools/spikes/c16-compass/msg_tables.py`, and the check's `table` part): the
  English table at Fusion's MessageTextPtrs (0x0879CDF4) of a MARS-based image points its entries 1-22 (security
  levels 1-4 and the eighteen upgrades) and 50-52 (the three tanks) at vanilla's entries 0-21 and 39-41, and the text
  bytes there are the vanilla ROM's. So what Samus sees on the station is vanilla Fusion's message. VERIFIED (the
  lead's seed image and the check's image).

### 13.2 Built: the station

`src/soma/pickups.c` `fg_samus_box` (Soma's take of one of MARS's own items, from a tank spot or from
`soma_pk_major_obtain`) no longer makes a box of ours: MARS's own message stands, as for Samus. It still puts back
the state of a box of ours still up (its colour row), clears our pending text and counts the take (`struct Fg` +4,
+6). Breakage `SOMA_MUT_FG_NAME_BOX` (the name and a blank line, as before). No RAM, patch site, tile or palette row.

**Check `foreign-messages`** (`tools/emu_checks/foreign_messages.py`, about 20 s): the station table without Sector 4
room 23's spot (57, 19), so MARS's own Power Bomb Tank lies there; the table part above; Samus (New as Samus, the
probe's hand-over) and Soma (his record written, the same hand-over) each take it: both boxes come and close, both
lines have ink, his two rendered lines (Fusion's text buffers at EWRAM 0x02000000 and 0x02000800, 40 frames after the
touch) are hers byte for byte, nothing of ours was pending, his take counted. VERIFIED (run): PASS; the breakage
`FOREIGN_MESSAGES_MUTATE=name-box` FAILS (his lines differ from hers in 569 and 740 bytes; his second has no ink).
Pictures `build/test/foreign-messages/S-box.png` and `M-box.png` looked at: the same two lines over his HUD as over
hers.

### 13.3 The castle: the options put to the lead (he chose 1, "Two-line dialogue box": section 14)

Aria's item box (cvaos `sub_0800E0E8`, `sub_0800DE4C`) is one line of text in a 32-tile glyph window and breaks past
about 113 px; Fusion's message is two lines up to 143 px, some with button glyphs Aria lacks. So the castle cannot
show it as it is. The options:

1. **A two-line box in Aria's own dialogue style** (the box the statue's question uses: its glyph area
   0x06005000-0x060067FF and BG0 rows, `m7-samus-mode.md` 8, lane S's `swap.c`), both lines at once, the game held
   until A as Fusion's banner holds it; the button glyphs as letters ("R", "B", "Down"). Needs the glyph area, BG0 rows
   and a palette row while it shows (a grant). INFERRED about a day with its check.
2. **Two of Aria's item boxes in turn** (the first line, then the second), through a wider glyph window of ours for
   the lines over 113 px (up to 143 px; Aria's box frame takes up to 28 cells). Aria's look, no hold; the button
   glyphs as letters. INFERRED about a day.
3. **No change in the castle** (the name alone), the station showing vanilla's message.

**Recommended: 1**, for Soma's take and for Samus's own take in the castle alike (the lead asked about Soma; one box
for both keeps the castle's item boxes the same whoever takes the item).

### 13.4 Run

`foreign-messages` and its breakage; `soma-pickups`, `soma-pickups-major`, `soma-pickup-box`, `foreign-station`,
`foreign-castle`, `foreign-boxes`, `foreign-keycards`, `seed-castle-boxes`, `rando-boot`, `rando-equal` PASS on this
branch (VERIFIED, run with 4 jobs). Not run: a major spot taken by Soma (the same `fg_samus_box`; INFERRED), the full
suite.

## 14. Batch 16 (2026-11-27, lane C): the castle's two-line box

The lead (`00-lead-directives.md` a991ca6): option 1 of 13.3, "Two-line dialogue box"; and for Samus's own castle
takes, "Yes, same box". The coordinating session: the game waits for A, the hero held and not hurt; never open with
the glyph area's other users; SWAP, WARP, the pad swap and START refused while it is up.

### 14.1 Built (`src/aria/fmsg.c`, `src/kernel/include/fmsg.h`, `src/samus/pickups.c`, `doppel.s`; one-pool images)

- **Who asks:** the Samus unit, at either hero's take of one of her items in the castle (a castle-table spot or a
  drop): `pk_foreign_take` (Soma) and her own take in `sm_pk_touch` call `fmsg_ask(up)` instead of Aria's item box
  when `fmsg_entry(up)` names a message (her eighteen abilities and three tanks). Keycards, the infant Metroids and
  the Charged Swing keep their own boxes. A take that comes while a box is asked or up waits for it (one deep).
- **The text:** read at run time from the image's Fusion half: the English list Fusion's MessageTextPtrs (0x0879CDF4,
  language 2) names, MARS's on the MARS bases, vanilla's (0x0879C810) on the vanilla base (the entry less 1 or 11).
  Its two lines are put into Aria's text format: Fusion's codes 0x40-0x5F (less 0x20; 0x42 its closing quote),
  0x81-0x9A and 0xC1-0xDA (the letters); its tags give nothing. **The buttons are written by name** ("R", "B", "Down"):
  Fusion's button glyphs are two 8 x 16 halves in its font (`sCharactersGfx`, 4 bits a pixel, its own ink values),
  taller than Aria's 12-pixel text rows, and Aria's text engine cannot draw them: drawing them would need a blitter of
  ours placing pixels beside Aria's text and the font's address on each base. Not cheap; names chosen.
- **The box:** the statue's question box (swap.c's helpers, as mode.c's and the landing's): Aria's text engine into
  the glyph area 0x06005000-0x060067FF, text rows 1 and 2 on a box of colour 2, text colour 15, BG palette row 14
  (read only: rows 13 and 14 hold the same colours 2 and 15 in all 337 castle rooms measured), shown by BG0 map rows
  5-8, centred in columns 3-28 (22 columns for Bombs' message). Zeroed when it closes.
- **While it is up:** the hero held (gEwramData+0x42C bit 0 and SetPlayerInput(1, 0) every frame, the landing's hold),
  not hurt (Aria's invulnerability counter of the player, slot 0 +0x1E, kept at 2 or more), START and SELECT refused
  (gEwramData+0xA074 bit 1 cleared, Aria's own leave for the pause menu and the map, cvaos main.c and
  GameModeInGameUpdate; put back at the close): so neither SWAP nor WARP; the pad swap refuses while bit 0 is set
  (`menu_swap.c` play_refusal; the box's frame runs before it in the HUD hook). It opens only in play with none of
  the statue's question, the landing's, the playtest mode's (`aria_swap_state` +0, +5, `aria_mode_state` +0), a scene
  (gEwramData+0x42C bits 0, 9, 24, 25) or Aria's own item box (+0x422, +0x423) up; they cannot open while it is up
  (the hero is held). A closes it after 20 frames.
- **Resources** (granted, `R2-ram.md` 2026-11-27): the glyph area and BG0 rows 5-8, columns 3-28, only while it is up;
  BG rows 13-14 read only; Aria EWRAM 0x0203F200-0x0203F26F (`fmsg.h`). No patch site.

### 14.2 The check `castle-messages` (`tools/emu_checks/castle_messages.py`, about 30 s)

Its docstring has the steps: 00-05's flag-17 pickup made Bombs; Soma takes it and the Energy Tank, Samus (through
Sector 1's west tube into the castle) takes the Bombs; the box's two lines are compared byte for byte with the vanilla
message read from the user's Fusion ROM (vanilla's own table) and put into Aria's format by the same rule; its cells,
ink, the hold (RIGHT for 30 frames: 0 px), the invulnerability counter, START refused, the clean close with A, and the
hero moving again. VERIFIED (run): PASS. The breakage `CASTLE_MESSAGES_MUTATE=name-box` (`SM_PK_MUT_FMSG_NAME`, Aria's
one-line name box as before) FAILS (34 problems with the world stop's steps). Pictures `build/test/castle-messages/A-bombs-box.png` (Soma),
`B-bombs-box.png` (Samus), `A-energy-tank-box.png`, looked at: the two lines in the statue's box style under the HUD.

Two checks follow the change. `seed-castle-boxes` (`playtest_seed.py`): for her abilities and tanks the two-line box
must come up for that kind with two lines and close with A (both heroes, every kind: the lines seen are vanilla's, e.g.
Missiles' with "R" and "B"); the Metroid, the levels and the swing keep Aria's box, judged as before. Its first run
found the box waiting behind Aria's own item box of the take before (4 s): such a box is now closed by Aria's own
count, set to its last frame. Breakage `PLAYTEST_MUTATE=fmsg-name` FAILS (42 problems); `prefix` now also builds the
old box back (its names are not shown otherwise). `foreign-castle`: the Missile Tank asks for the two-line box (0xF018
recorded), closed with A before the Metroid's take. Both PASS. VERIFIED (run).

### 14.3 Holding the whole world (granted 2026-11-27, built)

Aria's own world stop is a bit, not a site: gEwramData+0xA074 bit 0 (cvaos `sub_08000B64`: while it is set every
entity's update is skipped and their draws still run; main.c sets it with START when bit 1 allows, the pause menu's
way in). Measured first (`tools/spikes/c16-compass/world_hold.py`, Soma in 00-05 with the box up): with the hero held
only, 5 of the room's 17 entities moved over 60 frames; with bit 0 set, none moved, the box stayed and A closed it (its
frame runs from the HP display's draw), and after bit 0 was cleared 6 moved again. VERIFIED (run).

Built: `fmsg.c` sets bit 0 with the hold every frame the box is up and puts bits 0 and 1 back as they were at the
close. Since every entity's update waits, no item can be taken and no soul absorbed while the box is up, so no Aria
item box or soul banner can draw over it (the gap of the first build: closed; INFERRED from `sub_08000B64`, and the
check's item moved onto the held hero is not taken). Samus too: her update is the player slot's, so it waits; her
draw runs. `castle-messages` judges it for both heroes (14.2's steps plus): over the 30 frames of the hold the room's
16-17 entities do not change (update, position), the hero's position neither (Samus: her own gSamusData in the
castle's swap buffer, position and velocities), OAM still shows the hero (1 entry near Soma, 9 near Samus); after A the
hero stands still 10 frames and then walks LEFT as far as before the take (Soma -34 and -34 px, Samus -30 and -31);
for Soma the Energy Tank moved onto him during the Bombs' box is not taken; Samus jumps and is caught in the air by the
Energy Tank's box: she hangs there 30 frames with her velocity kept (y 1645, falling speed 142), and after A lands on
the floor she left in 12 frames. VERIFIED (run): PASS. Breakage `CASTLE_MESSAGES_MUTATE=no-stop`
(`ARIA_MUT_FMSG_NO_STOP`, the hero held alone) FAILS: 7 problems (5 entities moved for each hero, Soma's Energy Tank
taken under the box, Samus falling through it); `name-box` still FAILS.

Two older checks met a box they did not know: `compass` (its room request into 07-03 sets Soma down on a Samus item
there) and `rando-candles` (two of seed 1's candles hold her tanks); with the world stopped, their next take or candle
waited for ever. Both now press A as a player would (`compass.py` `close_fmsg`) and PASS. The one-pool castle checks
(the drops-, foreign-, hammer-, goal- station and castle, seed-, ship-garden-, swap- and warp-start checks, all
with those above: 58) PASS on this branch. VERIFIED (run, 4 jobs).

### 14.4 Not done, not run

- The full suite; a drop's take (the same `sm_pk_touch`); the vanilla base (one-pool images are MARS-based).

## 15. Batch 16, lane G (2026-11-27): the station's pictures, room by room

The lead's playtest of release 344b (`00-lead-directives.md`, 2026-11-27; seed
`AOF1-zKqLNrEwtDQwNjI3NzO0NDE1NNapVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRMjYxSVKKBQA`, data version
344bdc01f5aded68; rebuilt here from m1 43eaa87 with `make rando-bundle` and `python3 -m tools.rando patch --code ...`:
its spoiler is the lead's file byte for byte, VERIFIED):

> * There was a bad cansiter graphic in the following rooms: Arachnus arena, Under lava in Sector 1, above lava in
>   Sector 3 bottom right corner
> * The yellow keycard in Zazabi speedway appeared red
> * The Metroid in Crumble City top had wrong colors

### 15.1 Which locations

From the spoiler, Randovania's database (`ref/randovania`: rooms, blocks, minimap places, nodes) and the rooms' block
maps (`tools/spikes/station-pictures/room_map.py`); what was drawn read in the lead's image
(`tools/spikes/station-pictures/lead_rooms.py`, pictures looked at). VERIFIED unless said.

| The lead's words | Location (spoiler) | Room, block | Held | Drawn before this batch |
|---|---|---|---|---|
| Arachnus arena | Arachnus Arena - Pickup (Energy Tank) | Main Deck 38, (53, 10) | Bat (red soul) | P6's BG picture, the canister halved in the icons' colours |
| | Arachnus Arena - Pickup (Morph Ball) | the boss's major | Potion | MARS's Core-X (no canister) |
| under lava in Sector 1 | Lava Lake - Pickup (Missile Tank in Lava) | Sector 1 room 17, (44, 19) | Siren (red soul) | P6's BG picture |
| above lava in Sector 3's bottom right corner | Sova Processing - Pickup (Missile Tank) | Sector 3 room 19 (minimap 16-19, 9-11), (19, 13) | Biphron (red soul) | whole, its top behind a one-block corridor's ceiling |
| | Sova Processing - Pickup (Energy Tank) | the same room, (43, 10) | Man-Eater (red soul) | P6's BG picture |
| the yellow keycard in Zazabi Speedway | Zazabi Speedway - Pickup (Power Bomb Tank) | Sector 2 room 55, (7, 4) | Level 3 | MARS's keycard in Aria's row 6: red |
| the Metroid at the top of Crumble City | Crumble City - Pickup (Energy Tank) | Sector 2 room 54, (4, 5) | Infant Metroid 4 | MARS's Metroid in Aria's row 6 |

**Reading** for Sector 3: of Sova Processing's two spots the Missile Tank's is the one above the lava (Randovania's
node "Beside Lava" leads to it; the room's lava lies below its corridor); the Energy Tank's corridor is covered by a
layer of the room drawn in front of the sprites (nothing of it shows), so the lead cannot have seen that one. Both are
dealt with below.

### 15.2 Causes

1. **One canister a room.** `struct Cn` (P12) drew one canister whole, the room's first; every other canister of the
   room kept P6's BG picture, the canister halved into its 16 x 16 block in the icons' colours: Lava Lake's Siren
   (beside its Cockatrice), Sova Processing's Man-Eater (beside its Biphron). VERIFIED (struct Px and Cn read).
2. **A boss's loads counted for good.** Lane PC's `SET_LOADS` (batch 14) counted the slots a sprite of the set loads at
   run time as taken whatever happened. Arachnus's arena's set holds the Morph Ball Core-X (0x3F), which forms Arachnus
   over all eight slots, so its canister never had a slot, even after the fight. VERIFIED: once Arachnus is beaten
   (MARS's major-location bit) sprite 0x3F is gone from the room's first frame and slots 5-7 are free
   (`tools/spikes/station-pictures/arachnus.py`); the spot (y 10) is a screen and a half above the fight (y 25).
3. **The spare BG row overwritten.** P6 wrote Aria's OBJ row 6 over the tileset's spare BG row (the row MARS's
   alternate tank metatiles 0x53 + k name) at the room's load and every animation step. MARS draws its items of
   TankPalettes 1 (the security levels, the Infant Metroid, the Speed Booster, the Super and Diffusion Missiles, the
   Plasma Beam) in that row with its own AltTankPal, so in a room with any picture of ours (Zazabi Speedway: the hidden
   Disc Armor canister; Crumble City: the Rune Ring) they showed Aria's colours. VERIFIED (palette RAM row 15 read in
   both rooms: Aria's row 6; pictures looked at).
4. **A canister under a ceiling** (Sova Processing's Missile Tank) is the lead's choice of 2026-11-19 ("Keep it
   whole"): not changed; a question (15.6).

### 15.3 Built (`src/soma/pickups.c`)

- **Every canister of the room stands whole** in the canister's one sprite graphics slot (`cn_draw`, `cn_stands`):
  the body's tiles are shared; the soul's four tiles are there twice (the slot's tiles + 2, + 3, + 34, + 35 and + 4,
  + 5, + 36, + 37), the second set on the next four free indices of the slot's row (`cn_smap_b`), so two kinds show at
  once in their own colours (seed 1's Reservoir Vault: Catoblepas and Axe Armor; Alcove: Harpy and Skula). A third
  kind at the same time shows the first set's colours (INFERRED: three canisters of three kinds in one room; none in
  the sweep's seeds). While a break draws in the canister's slot (a room with one free slot: Sova Processing) the others
  stand aside (`cn_break_over`), as for a box. Struct Cn keeps the first canister and the shared slot; the others are
  read from the room each frame: no RAM.
- **A boss's loads count while it lives** (`loader_slots`, `loader_live`: a primary sprite of the loader's or the
  loaded sprite's id in Fusion's sprite table). A canister with no slot tries again every 16 frames; one whose slot a
  live loader now needs gives it up (`cn_slot_watch`); the slot is chosen from the room's first frame, hidden or not
  (`cn_choose`). The Charge Core Arena's statue lives until it turns into its Core-X: its canister stays in slot 5
  (`seed-canister-slots` PASS).
- **The spare BG row is shared** (`row_plan`, `draw_slot`, `put_row`): while one of MARS's items of that row is in the
  room (hidden or not), the row keeps the tileset's own colours (`sTilesetEntries` in the ROM) at every index the
  item's four frames use, and ours take the rest: each of our colours keeps its own index of row 6 where MARS's item
  leaves it, else (most pixels first) MARS's index of the same colour, else the lowest free index, else the nearest
  colour; our pictures' pixels are mapped to match. Which of MARS's items use that row is MARS's own TankPalettes,
  read where MARS's RevealTank loads it (`tank_alt`, `tools/spikes/station-pictures/tank_palettes.py`; nothing of
  MARS's copied). With no such item the row is Aria's row 6 as before.

Crumble City's two pictures beside the games' own (`tools/spikes/station-pictures/shared_row.py`, looked at): the
Metroid exact; the Rune Ring 3 of its 6 colours exact (its orange among them), the other three the nearest.

**For lane V:** this changes how a **station** tank spot's Infant Metroid is coloured (MARS's AltTankPal again, kept
beside our pictures). A Metroid in the castle (the Samus unit's castle table, OBJ rows 2-3) is unchanged.

### 15.4 The checks (`tools/emu_checks/station_pictures.py`)

Every tank spot of a room, after Fusion's own room load, judged against what the games draw, read from the image:
MARS's item: its frames (@TankTiles) and the BG row its metatile names equal to the tileset's (or `sCommonTilesPal`'s
for rows 0-2, vanilla 0x083734D0, found by its colours: `tools/spikes/station-pictures/common_rows.py`) at the indices
its frames use; Aria's icon: Aria's own icon (its table and sheets) in Aria's row 6, pixel for pixel (sharing the row
with MARS's item: MARS's exact and at least as many of the icon's colours exact as the free indices allow); a canister:
five OAM entries on its block, rendered from OAM, OBJ VRAM and palette RAM, equal to Aria's own canister (its sheet's
body and soul in Aria's row 8 and its kind's), pixel for pixel; the BG picture only where the room's sprites leave no
slot. Hidden spots are revealed for the look.

- `station-pictures-lead`: seed 1 with the lead's ten items moved into the lead's five rooms, both heroes, and
  Arachnus's arena again with its major bit set (after the fight). PASS, 22 rows (VERIFIED, run).
- `station-pictures-sweep`: every station location of seeds 1 and 2 (`AOF1-sdOLNtSprtVRSkwysFSKBQA`,
  `AOF1-bg6LNtKprtVRSkwysFSKBQA`: the generator's codes without a bundle, unchanged by this lane), Samus; the table
  of every room is `build/test/station-pictures-sweep/table.txt`: 252 locations, 206 judged (the 46 majors listed,
  not judged), 206 PASS (VERIFIED, run).

Mutations (`STATION_PICTURES_MUTATE=<name>`), each run and failing (VERIFIED):

| Name | Define | `station-pictures-lead` | `station-pictures-sweep` |
|---|---|---|---|
| `row` | `SOMA_MUT_PK_ROW_OVER` (row 6 over the whole row, as before) | FAIL, 4: Zazabi's keycard, Crumble City's Metroid, both heroes | FAIL, 1: seed 1's Ripper Tower Level 3 keycard (hidden) |
| `one` | `SOMA_MUT_PK_ONE_CANISTER` (one canister a room) | FAIL, 4: Lava Lake's Siren, Sova Processing's Man-Eater, both heroes | FAIL, 2: seed 1's Alcove (Skula), Reservoir Vault (Axe Armor) |
| `static` | `SOMA_MUT_PK_LOADERS_STATIC` (loads counted for good) | FAIL, 3: Arachnus's arena after the fight, both heroes | not run (no fight in the sweep) |

Also run, PASS (VERIFIED): `seed-station-pictures`, `seed-canister-slots`, `seed-swing-break`, `seed-soul-break`,
`soma-pickup-pictures`, `soma-canisters-a`, `-b`, `soma-canister-break`, `soma-canister-hits`, `soma-pickup-reveal`,
`soma-pickups`, `soma-pickups-major`, `soma-pickups-playtest`, `soma-pickup-box`, `soma-levelup`,
`soma-levelup-mars-demo`, `soma-quarantine-bay`, `foreign-canister`, `foreign-canister-break`, `foreign-pictures`,
`foreign-pictures-swap`, `foreign-metroid`, `foreign-keycards`, `samus-pickups-mars-demo`. After them `row_plan`
gained its guard for rows 0-2 (no tileset's spare row is below 12: rows 12-15, VERIFIED from the MARS base's
tilesets), and the two new checks, their five mutations, `seed-station-pictures`, `soma-pickup-pictures`,
`seed-canister-slots` and `soma-canisters-a` were run again on the final code: as above. `make test-unit`: 492
tests OK (1 expected failure). Not run: the full suite (lane I's), hardware, a fight against Arachnus.

### 15.5 Resources

No RAM, patch site, palette row or seed-region range. Four more OBJ tiles of the canister's own slot (the soul's
second set; `m3-heroes.md` 6). The BG row is P6's, now shared. Every image with `--soma-pickups` changes (the Soma
unit); with it the release's code bundle, so every released seed code moves (INFERRED, as with any change to `src/`;
the generator's own data version, without a bundle, does not: seeds 1 and 2 above are m1's).

### 15.6 Open, for the lead

**A canister under a ceiling.** 31 of the station's 103 tank spots have a block right above them
(`tools/spikes/station-pictures/low_spots.py`, the bare MARS base's clipdata; most of them hidden tanks in walls), so
a canister there stands 16 x 32 with its top behind that block, as decided on 2026-11-19 ("Keep it whole"). The lead
now calls Sova Processing's (above the lava, Sector 3's bottom right) a bad graphic. Options: (a) keep it whole;
(b) at those spots only, the canister halved into its own block (16 x 16, as sprites, in its own colours); (c) at those
spots, the whole canister drawn in front of the walls. Recommendation: (b).

**Answered** (the lead, 2026-11-27, `00-lead-directives.md` "station canisters under a ceiling stay whole"): "Keep it
whole", (a). Nothing changes for the 31 spots (noted by lane I3 at the merge).
