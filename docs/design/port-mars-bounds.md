# MARS and Fusion's sector boundaries

Status 2026-11-11 (one-hour push). Research only: no game code, `src/`, `crossings/` or `layout.json` changed.
Scripts: `tools/spikes/mars-bounds/`. Outputs: `build/mars-bounds/` (git-ignored).

The question: Fusion has 17 sector boundaries (7 elevators, 7 sector tubes, 3 one-block passages; the same list as
`build/world-interleave/fusion_connectors.json`). MARS (base patch `ref/mars-fusion-asm` at 32a9896, per-seed patcher
`ref/mars-patcher-py`) has its own ideas about those places. What does it change, how does its shuffle work, and how
do our crossing exits live beside it?

## 1. Result in short

- **MARS's base patch does not touch any of the 34 boundary doors, their 34 area-connection entries, or the clipdata
  of the 17 pairs of boundary rooms.** VERIFIED: `bounds.py` and `door_diff.py` compare vanilla with the bare MARS
  ROM. MARS changes 93 door records elsewhere, and three rooms one door away from a boundary (section 3).
- **The Sector 1 west tube's blockage is the original game's**, not MARS's. The tube room (S1 room 49) is open. The
  room behind it (S1 room 20) has the Screw Attack blocks, the one-block tunnel and the pit, and its clipdata is the
  same, block for block, in vanilla and MARS. VERIFIED (`bounds.py`, 0 changed blocks). All seven tubes have at least
  one side that needs Screw Attack, Speed Booster or several items, and four (S1-S2, S1-S3, S2-S4, S5-S6) need Screw
  Attack on both sides (table in section 4). The verifier walked three of those Screw Attack sides on the emulator
  (S2-S4's S2 side, both sides of S5-S6) and Screw Attack was what let Samus through each one. **Correction
  (verifier):** the model ignores locked hatches on the exits it reaches, so several "nothing" results are wrong. Tube
  12's S4 side, which the model called open, needs Security Level 4 or Speed Booster (shown on the emulator).
  Section 4 and "Independent verification" give the details.
- **MARS's elevator and tube shuffle is pure data, written by the per-seed patcher.** The base patch has no run-time
  code for it. The patcher changes two bytes of a door record (type, destination door) and the area-connection
  table. Vanilla `ConnectionCheckAreaConnection` reads both. VERIFIED by reading `mars_patcher/mf/connections.py`
  and by building a shuffled seed (`shuffle-seed.json`) and diffing it.
- **Our exit hook runs first and wins**, but only on doors whose type is still AREA_CONNECTION. MARS's shuffle can
  turn a boundary elevator door into an ordinary door. It can also turn a non-boundary elevator into a boundary. Both
  happen in the test seed. A seed must therefore describe each boundary once, and MARS's fields must be derived from
  that description, never written separately (section 6).

## 2. The 17 boundaries and what MARS does to each

The ends are given as area/room/door, with doors in decimal (vanilla door list indexes). "MARS list" is the patcher
table that owns the door. "Base": what the bare MARS base patch changes in the door record, the connection entry and
the room's clipdata. VERIFIED by `bounds.py` over the vanilla ROM and `build/mars-bounds/mars.gba`.

| # | Kind | End A | End B | MARS list | Base |
|---|------|-------|-------|-----------|------|
| 1 | elevator | MD r28 d67 | S1 r41 d0 | elevator_connections (MAIN_HUB_TO_SECTOR_1 / SECTOR_1_TO_MAIN_HUB) | nothing |
| 2 | elevator | MD r25 d68 | S2 r29 d0 | elevator (…_SECTOR_2) | nothing |
| 3 | elevator | MD r29 d69 | S3 r20 d0 | elevator (…_SECTOR_3) | nothing |
| 4 | elevator | MD r26 d70 | S4 r27 d0 | elevator (…_SECTOR_4) | nothing |
| 5 | elevator | MD r30 d71 | S5 r25 d0 | elevator (…_SECTOR_5) | nothing |
| 6 | elevator | MD r27 d72 | S6 r17 d0 | elevator (…_SECTOR_6) | nothing |
| 7 | elevator | MD r67 d154 | S1 r31 d65 | elevator (RESTRICTED_LAB_TO_SECTOR_1 / SECTOR_1_TO_RESTRICTED_LAB) | nothing |
| 8 | tube | S1 r48 d104 | S2 r52 d127 | sector_shortcuts (S1 right / S2 left) | nothing |
| 9 | tube | S1 r49 d107 | S3 r38 d86 | sector_shortcuts (S1 left / S3 right) | nothing |
| 10 | tube | S2 r53 d130 | S4 r44 d108 | sector_shortcuts (S2 right / S4 left) | nothing |
| 11 | tube | S3 r37 d89 | S5 r37 d83 | sector_shortcuts (S3 left / S5 right) | nothing |
| 12 | tube | S4 r23 d77 | S5 r50 d123 | **none**: MARS never shuffles it | nothing |
| 13 | tube | S4 r43 d106 | S6 r36 d81 | sector_shortcuts (S4 right / S6 left) | nothing |
| 14 | tube | S5 r31 d2 | S6 r37 d84 | sector_shortcuts (S5 left / S6 right) | nothing |
| 15 | passage | MD r55 d127 | S2 r24 d55 | none | nothing |
| 16 | passage | MD r68 d156 | S2 r36 d83 | none | nothing |
| 17 | passage | MD r62 d143 | S6 r22 d45 | none | nothing |

So MARS can move 13 of the 17 (7 elevators, 6 tubes). It never moves the S4-S5 tube or the three Main Deck
passages. VERIFIED (the patcher's `ELEVATOR_TOPS`, `ELEVATOR_BOTTOMS`, `SHORTCUT_LEFT_DOORS` and
`SHORTCUT_RIGHT_DOORS`, matched against the ends by `bounds.py`, field `mars_list`).

MARS's elevator list also holds six elevator ends that are **not** boundaries: the Operations Deck (MD door 26 /
25), the Main Hub (MD 94 / 50) and the Habitation Deck (MD 178 / 177). A seed may pair one of them with a sector, and
that makes a new boundary (section 5).

Other things checked at the boundary rooms, all VERIFIED by script:

- **Event-based connections** (vanilla 0x083C8C68, which MARS's replacement handler at 0x08069508 still reads): none
  of the 34 boundary doors is a source or a destination, in vanilla or in MARS.
- **Event hatch locks** (0x083C8A5C; vanilla `sHatchLockEvents`, 75 records of 4 bytes; MARS's own `DoorLockEvents`,
  15 records of 5 bytes; both store room + 1): vanilla locks one boundary room, MD room 29 (the Sector 3 elevator
  room, event 59). MARS's table locks none. `lock_events.py`.
- **Hatch levels.** The boundary doors themselves are hatchless area connections. MARS's `door_locks` field writes
  hatch locks into BG1 and clipdata (`mars_patcher/mf/door_locks.py`, `CLIP_VALUES`), so a seed can put a lock on the
  ordinary door next to a boundary. The demo seed does not. VERIFIED: `mars-demo` differs from the bare base in the
  boundary rooms only by three tank blocks (item placement).
- **Elevator behaviour.** The base patch doubles elevator speed (`src/qol/fast-elevators.s`, 0x08009BFC and
  0x08009C0C) and re-maps story events to progress (`room-states.s`, `CheckEvent`), and so changes when vanilla's
  `sElevatorDisabledEvents` apply. INFERRED from source; not run. `src/fusion/elevator.c` says its hook site has the
  same bytes in the MARS base.

## 3. MARS edits next to the boundaries (one door in)

`bounds.py` follows each boundary room's ordinary door into the next room and diffs that room's clipdata too. In
the bare base, only three neighbouring rooms differ. VERIFIED (block diff); reasons from the asm comments:

- **MD room 49** (Central Reactor Core; behind passage 15): 18 blocks changed. A row of 8 Speed Booster blocks added,
  7 shot blocks removed, the Silo Tunnel door moved back one block (`room-31-3B.s`: "prevent weird behaviour in
  Entrance Rando"). Its door 125 moves from x 2 to x 1.
- **MD room 59** (behind passage 16): the same 8 Speed Booster blocks (the same file).
- **S5 room 36** (Crow's Nest; behind tube 11): 12 blocks. 8 enemy-stop blocks become solid, and a level-3 hatch is
  added on the door to Arctic Containment (`sector-5/room-24.s`).

None of these closes the way to a boundary for a Samus coming from the station side. VERIFIED only in the
gravity-free model (section 4); not walked.

## 4. Which boundaries a Samus with few items can pass

Method: `bounds.py` reads the clipdata of each boundary room and of the room behind it. It classifies every block
using mf's `Clipdata` enum (parsed from `ref/mf/include/constants/clipdata.h`) as air, solid, slope, a hatch level,
or the item that clears it. It then flood-fills from the boundary door to the room's other doors with growing item
sets. "Stand" needs two open cells stacked; "morph" needs one. **Gravity, jump height and one-way drops are not
modelled**, so a result is a lower bound on what Samus needs ("needs at least X"), and it is the same in both
directions. Elevator ends in the sectors show "?": Samus rides a platform sprite there, which the model does not
know. `passability.py` prints the table. The results are identical for vanilla and the MARS base.

**Correction (verifier).** The model counts an exit as reached when the fill touches the door's trigger box *grown by
two blocks* (`box(d, 2)`). That puts the cells in front of a hatch inside the goal, so **a locked hatch (security
level 1-4) on the exit is never crossed and never counted**. `verify_goal_hatches.py` lists the locked hatch classes
inside each goal box (`build/verify-mars-bounds/goal-hatches.txt`). On the emulator, a red hatch (`RED_DOOR_SLOT_0`,
which the model classes as hatch-L4) stopped a Samus with no security levels and opened for one with all of them
(VERIFIED, `walk_s4_hatch.py`). The table below has the verifier's corrections in **bold**. The lock levels for hatches
other than red come from the author's mapping of clip values to levels and were not tested: INFERRED.

| # | End A needs | End B needs |
|---|-------------|-------------|
| 1-6 | MD hub side: nothing for 1 (S1) and 2 (S2). **3 and 4: a level-1 hatch; 5 and 6: a level-2 hatch (each hub room's only other exits are locked)** | sector side: ? (platform ride) |
| 7 | MD r67 (Restricted Lab): ? **(its exit has a red, level-4 hatch)** | S1 r31: nothing |
| 8 S1-S2 | S1: Morph + Screw Attack **+ a level-2 hatch** | S2: Screw Attack |
| 9 S1-S3 (west tube) | S1: Morph + Screw Attack (blocks, tunnel, pit: `m1-mars-base.md` 19.3) **+ a level-1 hatch (door 42) or level-2 (door 43)** | S3: Screw Attack |
| 10 S2-S4 | S2: Screw Attack (**emulator: confirmed**) | S4: Screw Attack |
| 11 S3-S5 | S3: several items or a security level | S5: nothing (door 88 of room 36 is unlocked; not walked) |
| 12 S4-S5 | S4: **Security Level 4 (red hatch, door 48) or Speed Booster (door 53); emulator: the hatch stops a Samus without security levels** | S5: Speed Booster |
| 13 S4-S6 | S4: Morph Ball | S6: several items or a security level |
| 14 S5-S6 | S5: Screw Attack (**emulator: confirmed**) **+ a level-3 hatch on room 30's door 67** | S6: Screw Attack (**emulator: confirmed**) |
| 15 MD-S2 | MD: Morph Ball | S2: Morph + Bombs |
| 16 MD-S2 | MD: Morph Ball | S2: Morph + Bombs |
| 17 MD-S6 | MD: Morph Ball (standing: Screw Attack) **+ a red, level-4 hatch** | S6: Morph Ball **+ a red, level-4 hatch** |

What this means:

- **Tubes are late-game by Fusion's own design**, and MARS keeps them that way. Only tube 11's S5 side and (with
  Morph Ball) tube 13's S4 side are open to an early Samus in the model, and the model cannot see one-way drops. It
  originally listed tube 12's S4 side too; that was wrong (Security Level 4 or Speed Booster; corrected by the
  verifier). The S1 west tube (the project's first crossing) is one-way in practice: `m1-mars-base.md` 19.4 found no
  way back up.
- **Only two hub elevators (Sector 1 and Sector 2) are open from the station side with nothing** on the Main Deck
  end. The other four hub elevator rooms lead on only through level-1 or level-2 hatches. The original text said all
  six; corrected by the verifier (model plus hatch audit, INFERRED; not walked). The sector end is open by design
  (Fusion's progression goes through them), but the model cannot confirm it.
- **A crossing does not make a boundary passable.** Samus arriving from Aria at a tube end still meets the same Screw
  Attack blocks. Soma meets them too, if Soma is the hero there.

## 5. MARS's shuffle and our exits: who owns what

**How MARS writes it** (`mars_patcher/mf/connections.py`; VERIFIED by reading, and on `mars-shuffle.gba`):

1. `elevator_connections` = `{elevator_tops: {top: bottom}, elevator_bottoms: {bottom: top}}`, 10 entries each.
   `sector_shortcuts` = `{left_areas: [6], right_areas: [6]}`: the sector that each sector's left (right) tube leads
   to, which lands on that sector's right (left) tube. The two directions are written separately and need not agree.
2. For each source door, the patcher writes the door record at `sAreaDoorPointers[area] + 12 * door`. It sets byte 0's
   low nibble to 1 (AREA_CONNECTION) if the pair crosses areas and to 2 (NO_HATCH) if it does not, and sets byte 6 to
   the destination door. Position and exit offset are not touched. VERIFIED: the shuffled ROM's door diff changes only
   type and dstDoor at the shuffled doors.
3. For the area-connection table, it **copies the table to free space with 8 spare entries and rewrites the pointer
   at 0x0806945C**. It then edits the destination area of the matching entry in place. A pair inside one area
   **blanks the entry to 0,0,0**. A pair that newly crosses areas is **appended**. VERIFIED on the shuffled seed: the
   table moved to 0x0849F014; MD door 72 (hub to Sector 6, paired with the Operations Deck bottom) has its entry
   blanked and its type set to NO_HATCH; MD door 26 (Operations Deck top, paired with Sector 1) is appended as a new
   area connection.
4. The moved table has **no 0xFF terminator**: after the 34 + 8 entries comes unrelated data, and the first 0xFF in
   a source-area position is at entry 430. Vanilla's loop finds every real door before that, so a normal seed works.
   (Verifier: re-read by an independent script, `verify_table.py`. All 34 AREA_CONNECTION doors of the shuffled seed
   find their entry at index 41 or below. The (0,0,0) blanks match only Main Deck door 0, whose type is 0x12, not
   an area connection, so they are harmless. On the emulator, a Samus placed in Sector 1 door 107's trigger on
   `mars-shuffle.gba` loaded area 5 room 37 at door 83, which is the seed's pairing, not vanilla's Sector 3. So
   vanilla's lookup works with the moved table: VERIFIED for one tube door.)
   An unlisted AREA_CONNECTION door, though, would read unrelated data. The old table at 0x083C8B90 is left intact, so
   a tool that reads it directly sees vanilla's pairings, not the seed's. VERIFIED (`door_diff.py`, and a direct read).
5. It also redraws the sector numbers: BG1 number blocks in the tube rooms, BG2 numbers and new graphics in the hub
   and the six hub elevator rooms, and it removes the area numbers from the Main Deck minimap. VERIFIED (room entry
   fields +0x0C and +0x10 differ in those rooms of the shuffled seed).
6. Order inside the patcher: elevators, then shortcuts, … `level_edits`, minimap edits, then `door_locks` last.

**At run time** the base patch adds no code here (`m1-mars-base.md` section 7). Vanilla `ConnectionCheckAreaConnection`
(0x0806937C) looks for an AREA_CONNECTION door of the current room under Samus, takes its dstDoor, looks up the
destination area in the table and loads. Our `fusion_try_exit` (`src/fusion/crossing.c`) is called at that
function's entry. It repeats the door search and, if the door is a listed exit with a target, starts the crossing
**before any table is read**. Otherwise vanilla runs. So:

| Thing | Owner when the door is a listed crossing exit | Otherwise |
|-------|------------------------------------------------|-----------|
| Where walking out of the door goes | ours (exit record + links) | MARS (door byte 6 + table) |
| Whether the hook sees the door at all | **MARS** (door type must stay AREA_CONNECTION) | MARS |
| Arrival position at the door | Fusion's door record (MARS never moves a shuffled door) | Fusion |
| Where the *partner* end leads (the other side of the old pair) | MARS: still into the crossing's room | MARS |
| Hub and tube number graphics | MARS (shows MARS's pairing, not the castle) | MARS |

INFERRED from the code read above. Three ways it goes wrong if the seed is not careful:

- **The hook never fires.** If MARS pairs a boundary elevator with an elevator in its own area (blanked entry, type
  NO_HATCH), `fusion_try_exit` skips the door because its type is no longer 1. The listed crossing does nothing, and
  Samus rides to the Main Deck elevator MARS chose. VERIFIED that the type changes (MD door 72 in the test seed);
  INFERRED that the hook skips it (it checks the door type against AREA_CONNECTION: `src/fusion/crossing.c`, the
  door search in `fusion_try_exit`, read by the verifier; not run).
- **A new boundary nobody lists.** MARS may make the Operations Deck, Main Hub or Habitation Deck elevators cross
  areas. They are then real sector changes that our 17-end list (built from vanilla's table) does not have.
- **One-way partners.** If tube end A becomes a crossing, then B, which MARS pointed at A, still leads into A's tube
  room. Walking back out of A's door now goes to the castle, so B's route back to its own sector is gone unless B is
  a crossing too.

## 6. What `level_edits` can do

Format (`mars_patcher/level_edits.py`; schema `MarsschemamfLevelEdits`, `BlockLayerItem`): `{area: {room: {layer:
[{x, y, value}, ...]}}}`. The keys are decimal strings; `layer` is `bg1`, `bg2` or `clipdata`; x and y are u8;
`value` is u10 (0-1023). For each room and layer the patcher decompresses the layer, sets the blocks, recompresses,
and writes in place if the result fits, or else to free space with the room-entry pointer moved. VERIFIED by reading.

Limits: it cannot resize a room (out-of-range blocks raise an error), cannot touch BG0/BG3, door records, sprites,
scrolls or spritesets, and has no "clear" or "fill" operation, only single blocks. `door_locks` runs after it and
rewrites the hatch blocks of locked doors, so a level edit on a hatch can be overwritten. For clipdata the value is a
`Clipdata` enum value (0x00 air, 0x10 solid, 0x59 Screw Attack block, …). BG1 must be changed to match, or the room
shows walls that are not there. To open S1 room 20's Screw Attack blocks would take 4 clipdata and 4 BG1 entries.
The pit is a level-design problem (the missing way back up); fixing it needs several blocks of new floor or
platform, which is a design decision. INFERRED; nothing was edited here.

## 7. How a seed should describe a boundary

One record per boundary, in our seed. MARS's fields are generated from these records, and neither is ever written by
hand:

```
boundary: {id: "s1-s3-tube",              # stable name, from vanilla's table (17) + MARS's 6 extra elevator ends
           ends: [{area, room, door}, {area, room, door}],
           mode: "fusion" | "crossing",
           fusion_pair: <other boundary end>  # mode fusion: where MARS sends it (vanilla or shuffled)
           crossings: [<exit link per end>]}   # mode crossing: each end gets its own exit + arrival
```

Rules the generator enforces:

1. **A boundary is crossed or kept as a whole.** In mode "crossing" both ends become exits with arrivals, each to its
   own castle end. No Fusion door is left pointing into a crossing's room.
2. **MARS's entries for a crossing's ends are set to a harmless pair that keeps the door type AREA_CONNECTION**:
   for elevators, a top paired with a bottom in another area; for tubes, the vanilla pairing between the two crossing
   ends. The hook then always sees the door, and if the hook were ever off, Samus would at least land somewhere sane.
3. **The shuffle may only pair ends that are in mode "fusion"**, and every elevator pairing must stay cross-area or
   be declared non-boundary. The generator reads the result back from the patched ROM, following the literal at
   0x0806945C and the door types, and refuses the seed if the set of AREA_CONNECTION doors is not exactly the set the
   seed declares.
4. **Number graphics.** For a crossing tube or elevator, the generator adds `level_edits` (BG1 for tubes) or a
   hub-tile fix so the room does not show a sector number for a door that leads to the castle. Open question for the
   lead: what the sign should show.
5. Our tools must read the connection table through the 0x0806945C literal and stop at the patcher's entry count,
   not at 0xFF. `tools/fusion_bounds.py` and `tools/spikes/world-interleave/connectors.py` read 0x083C8B90 directly;
   that is correct for vanilla and the bare MARS base, wrong for a shuffled seed.

## 8. Not done

- The author ran no emulator. Passability is a gravity-free clip model. It found the S1 west tube's blocks, as
  `m1-mars-base.md` 19.3 did on the emulator, but it cannot see jumps or one-way drops, and it ignores locked
  hatches on exits (corrected above). The verifier's emulator runs are listed in "Independent verification".
- The shuffled test seed: the verifier ran one tube connection on the emulator (it works). The appended elevator
  entry (MD door 26) was not shown, because placing Samus in the elevator door's trigger did not start a load, so an
  elevator is probably triggered by the ride, not by position.
- Elevator-disable events under MARS's progress re-mapping were read only, not traced.

## Reproduce

```sh
python3 tools/fusion_base.py write mars build/mars-bounds/mars.gba
python3 tools/fusion_base.py write mars-demo build/mars-bounds/mars-demo.gba
python3 tools/mars_seed.py build tools/spikes/mars-bounds/shuffle-seed.json build/mars-bounds/mars-shuffle.gba
python3 tools/spikes/mars-bounds/bounds.py            # -> build/mars-bounds/bounds.json + summary
python3 tools/spikes/mars-bounds/passability.py mars  # section 4 table
python3 tools/spikes/mars-bounds/door_diff.py build/mars-bounds/mars-shuffle.gba
python3 tools/spikes/mars-bounds/lock_events.py build/mars-bounds/mars.gba
```

## What to build first

1. **Make the exit hook independent of MARS's door type.** In `fusion_try_exit`, also match a listed exit whose door
   is NO_HATCH (any door type the exit list names). Then a seed that leaves an elevator end intra-area cannot
   silently disable a crossing. Add an emulator check with `shuffle-seed.json` that crosses at MD door 72.
2. **One table reader.** Add a `fusion_area_connections(rom)` helper in `tools/` that follows the 0x0806945C literal
   and takes the patcher's count (34 + appended). Switch `tools/fusion_bounds.py` and `connectors.py` to it.
   `tools/spikes/mars-bounds/verify_table.py` is a starting point.
3. **Boundary records in the seed format** (section 7). `tools/mars_seed.py` would generate `elevator_connections`
   and `sector_shortcuts` from them and refuse a seed that breaks rules 1-3, with a post-patch check of the
   AREA_CONNECTION set.
4. **Promote `bounds.py`'s clip model into a tool** for the randomizer core: per end, the items needed one room
   deep. Then add gravity (jump height per item) so one-way drops like S1 room 20's show up.
5. **Ask the lead** whether early crossings should be placed only at the open ends (the Sector 1 and 2 hub
   elevators; tube 11's S5 side; tube 13's S4 side; not tube 12's S4 side, see the correction in section 4), or whether the screw-blocked tube rooms should be opened with
   `level_edits` (4 clip + 4 BG1 blocks for S1 room 20's blocks; the pit needs a design decision).

## Independent verification

Verifier, 2026-11-11, same push. Outputs: `build/verify-mars-bounds/`. Scripts added to `tools/spikes/mars-bounds/`:
`verify_table.py`, `verify_goal_hatches.py`, `clip_ram.py`, `walk_tubes.py`, `walk_s4_hatch.py`, `shuffle_cross.py`.
Every emulator session ran under 60 s in the tracer (mGBA 0.10.5, HLE BIOS). Samus was put at a tube end by a
RAM-poked room load: gCurrentArea, gLastDoorUsed, the `ColorFadingStart(6)` fields, then gSubGameMode1 =
LOADING_ROOM, which is what `ConnectionCheckAreaConnection` does. The image was `build/demo/aria-of-fusion-demo-mars.gba`
(built 13:11; the seeded MARS demo, every ability). No arrivals for these tubes were used from `crossings/fusion.json`.

**Re-run.** All four author scripts re-ran without error. `bounds.json`, the door diff and the lock events came out
byte-identical, and the section 4 model table is unchanged.

**Re-measured by an independent method:**

| Claim | How | Result |
|-------|-----|--------|
| Clip decoder of `bounds.py` | S4 room 23 clipdata dumped from `gDecompClipdataMap` (0x02026000) after a real room load, compared block by block | 0 mismatches in the 2 dumped windows: VERIFIED |
| Tube 10, S2 side needs Screw Attack | `walk_tubes.py 2 130 LEFT`: without Screw Attack, stopped in room 5 at x 1182; with it, through to room 4 | VERIFIED |
| Tube 14, S5 side needs Screw Attack | `5 2 RIGHT`: without, stopped in room 30 at x 993; with, through to room 0 | VERIFIED (all security levels held) |
| Tube 14, S6 side needs Screw Attack | `6 84 LEFT`: without, stopped in room 5 at x 1182; with, past that point (then stuck further on, by my simple inputs) | VERIFIED for the first stop |
| Tube 12, S4 side needs nothing | the model's "door 48" exit is behind a red hatch. `walk_s4_hatch.py`: placed in front of it with no security levels, stopped at x 1246; with all levels, through into room 21. The other exits need Speed Booster (door 53, speed blocks at x 51-52, rows 3-7, from the RAM dump) or Screw Attack (door 78) | **REFUTED**: needs Security Level 4 or Speed Booster |
| Moved connection table works at run time | `shuffle_cross.py` on `mars-shuffle.gba`, Samus poked into S1 door 107's trigger | loaded area 5 room 37 door 83, the seed's pairing: VERIFIED |
| Moved table: every real door found before 0xFF; blanks harmless | `verify_table.py` on vanilla, MARS, shuffled | VERIFIED (34 of 34; blanks match only MD door 0, type 0x12) |
| Hook skips a door that is no longer AREA_CONNECTION | read `src/fusion/crossing.c` | the type test is there: VERIFIED by reading, not run |

**Changed in this document:** the section 1 summary, the section 4 table and its reading, a note in section 5 point
4, the hook tag in section 5, section 8, and step 5 of "What to build first". The main flaw is the 2-block goal box,
which hides locked hatches. Corrected in the table: hub elevators 3-6 (level-1 or level-2 hatches); elevator 7 and
passage 17 (red hatches); tubes 8 and 9 on the S1 side, and tube 14 on the S5 side (level-2, level-1 or level-2, and
level-3 hatches); tube 12 on the S4 side (refuted). The hatch levels other than red are INFERRED from the author's
mapping of clip values to levels.

**Still unproven:**
- Tube 11's S5 side and tube 13's S4 side ("nothing" and "Morph Ball") were not walked; they are model results.
- Tube 10's S4 side: a walk from the S4 tube room reached room 35 and stopped there with and without Screw Attack, so
  it neither confirms nor refutes the claim.
- The appended elevator entry (MD door 26 in the shuffled seed). Placing Samus in the elevator door's trigger did not
  start a load (INFERRED: elevators are started by the ride). Not shown.
- On the plain `mars-shuffle.gba`, Samus did not respond to direction keys after a poked load. Starting from
  position pokes worked around this, but the cause was not found.
- Elevator-disable events under MARS, and all gravity and one-way questions other than those listed.
