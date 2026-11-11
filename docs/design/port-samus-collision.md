# Samus's collision in Aria's rooms (AD-14, preparation of SP-12)

Status: research and an offline prototype, 2026-11-11. Nothing here runs in a game image yet.

Files: `tools/spikes/samus-collision/` (`aria_rooms.py` census and room export, `aria_clip.h/.c` the bridge,
`test_aria_clip.c` host tests, `verify_decomp.py` one emulator check; `verify_grid.py` and `emu_floors.py` (and `emu_drop_probe.py`) are the
independent verifier's re-measurement, see the last section). Outputs in `build/samus-collision/`
(`census.txt`, `census.json`, `rooms.bin`, `test.txt`) and `build/verify-samus-collision/`.

How to run (repository root; needs the ROMs; about 10 s, plus about 30 s for the emulator check):

```sh
python3 -I tools/spikes/samus-collision/aria_rooms.py          # census.txt/json, rooms.bin
cc -O2 -Wall -o build/samus-collision/test_aria_clip tools/spikes/samus-collision/aria_clip.c \
   tools/spikes/samus-collision/test_aria_clip.c && build/samus-collision/test_aria_clip   # exit 0 = pass
python3 tools/spikes/samus-collision/verify_decomp.py           # vanilla Aria in mGBA, one session
```

Room numbers below are positions in Aria's room pointer list at vanilla 0x0850E9AC (343 entries, as in
`collision_census.py`).

## Summary

1. **The earlier census was off by one 8 px row, and its headline number is wrong.** Aria decompresses a room's
   collision tileset to EWRAM 0x0200E0CC but reads it from 0x0200E0D0, so the first 4 bytes are skipped
   (VERIFIED: cvaos `code_08039340.c` calls `LZ77UnCompWram(..., &gEwramData->unk_E0D0 - 4)`, and
   `verify_decomp.py` read the buffer from vanilla Aria in mGBA: all 244 compared bytes match with the data starting
   at 0x0200E0CC). `collision_census.py` indexed from byte 0. With the fix:
   - standable flat floors off the 16 px grid: **1.5%** (542 of 35,565 cells), not 42.7%;
   - wall faces off the grid: **2.8%**; ceiling faces off the grid: **3.8%** (pixel rows, `test_aria_clip`);
   - 97.0% of all 16x16 px blocks equal a Fusion clip type within 1 px; 3,085 do not (1,901 contain ceiling slopes,
     1,000 have 8 px steps or one-way platforms at 8 px, 184 are 1:4 or off-phase slopes); 108 of 271 room layers
     have at least one such floor block.
   VERIFIED (script output; the floor figure and the 4-byte offset re-measured independently, with a second reader
   and in the emulator on ten floors, see "Independent verification"). The study's and review's numbers
   (feasibility-samus-in-aria.md 4.2, review C2) should be replaced by these. For context: on the 284,616 flat floor
   columns of T3, a 16 px snap is wrong on 4,336 (1.5%); counting slopes as well it is wrong on 10.8% of all floor
   columns, which is why slopes need Fusion's slope formulas or the bridge, not the flat snap.
2. **The bridge works offline.** `aria_clip.c` answers Fusion's three clipdata queries and gives exact floor,
   ceiling and wall faces from Aria's cells. Its ports of Aria's floor and ceiling probes match a pixel brute force
   on every pixel of all 271 layers (87.9 million checks, 0 failures); swept landings at every fall speed up to
   Samus's terminal velocity land on the true surface in all 4.4 million cases; walls and ceilings 0 errors.
   VERIFIED on the host only; nothing has run on the GBA.
3. **Recommendation: answer exactly, and replace only the snap expressions** (option C below, about 1.0-1.5 aw).
   Do not re-grid her code to 8 px.

## 1. The clipdata queries Samus makes

All coordinates are Fusion sub-pixels (4 per px); a block is 16 px (64 sub-px). Read from ref/mf `src/samus.c` and
`src/clipdata.c` (VERIFIED by reading the source; call counts by grep).

| Query (Fusion address) | Calls in samus.c | Returns | What Samus acts on |
|---|---|---|---|
| `ClipdataProcessForSamus(y, x)` 0x08068B1C | 27 | clip type in the low byte, `CLIPDATA_TYPE_SOLID_FLAG` (1<<24) when the point is inside solid geometry. Out of bounds: x → solid, y → air | the solid flag almost everywhere; the low byte for slopes (types 2-7: steep or slight, left or right, upper or lower) and `PASS_THROUGH_BOTTOM` (12) |
| `ClipdataCheckCurrentAffectingAtPosition(y, x)` 0x08068E70 | 21 | movement in the high short (elevator up/down, wall ladder, ceiling ladder), hazard in the low byte (water, lava, acid, heat, cold) | hazard for physics and damage, movement for ladders and elevators |
| `ClipdataGetGroundEffect(y, x)` 0x08069100 | 4 | wet, dusty, very dusty, bubbly or none | landing and footstep effects only |
| `BlockApplySpeedBoosterScrewAttackDamage(x, y, action)` | 9 | none | breaks speed/screw blocks |

The callers inside samus.c, and what they do with the answers:

| Function | Probes | Uses |
|---|---|---|
| `SamusCheckCollisionAtPosition(x, y, *nextX, *nextY, *kind)` | 1 point | the core snap: returns the slope class and key direction, and the block-top y and block-left x (or the slope surface) computed on the 16 px grid. 14 grid expressions |
| `unk_a670(type, *nextX, hitbox)` | 3 points down one side (top, top + 16 px, a given offset) | wall flags; snaps `*nextX` to the 16 px block edge. Slopes are ignored as walls |
| `unk_a8fc(type, y, *flags)` | 2-3 points along the feet | floor flags, treating `PASS_THROUGH_BOTTOM` as floor |
| `SamusCheckCollisionAbove(type, hitbox, prev)` | 4 points across the head, now and last frame | ceiling flags (solid flag only) |
| `SamusCheckWalkingSidesCollision`, `SamusCheckStandingOnGroundCollision`, `SamusCheckLandingCollision`, `SamusCheckJumpingCollision`, `unk_b3c8` | through the above | set position from `nextX`/`nextY` plus 16 px block arithmetic |
| `SamusCheckCollisions` | 4 direct points | ledge grab (solid at 2 and 2.5 blocks above the feet), ladders |
| `SamusHangingOnLedge`, `SamusPullingUpFromHangingGfx`, `SamusSpinning`, `SamusHangingOnVerticalLadder` | 1-3 direct points | ledge and wall-jump tests (solid flag) |
| `SamusCheckStandingOnDropThroughClipdata` | 2 points under the feet | down + A drops through `PASS_THROUGH_BOTTOM` |
| `SamusHazardDamage`, `SamusUpdatePhysics`, `SamusUpdateEnvironmentEffect`, `SamusCheckSetNewEnvironmentEffect`, `SamusStanding`, `SamusUsingElevator`, `SamusSetLandingPose` | affecting / ground effect | hazards, underwater physics, splashes, elevators |

Body sizes (ref/mf `src/data/samus_data.c`, VERIFIED): half-width 30 sub-px (7.5 px; 8 px for one type); top at
-124 sub-px standing (31 px), -60 or -56 morphed (15 or 14 px). Terminal velocity 27.5 sub-px per frame (6.9 px),
horizontal cap 12 sub-px per frame (3 px) without boosters (`include/constants/samus.h`). So she never moves 8 px
in one frame when falling.

Grid expressions (`BLOCK_POSITION_FLAG`, `SUB_PIXEL_POSITION_FLAG`) occur in 15 functions, about 55 sites, 14 of
them in `SamusCheckCollisionAtPosition` (grep, VERIFIED). The rest are wall pushes
(`(x & BLOCK_POSITION_FLAG) - offset + BLOCK_SIZE`), floor snaps (`(y & BLOCK_POSITION_FLAG) - 1`), ceiling snaps
(`... + BLOCK_SIZE`), and a few centring moves (ladders, elevators, environment effect positions).

## 2. Aria's collision cells

Format (VERIFIED by reading cvaos `src/code_08001194.c`, which matches the disassembly in the samus-in-aria study,
and by the emulator read above):

- `sub_08001A00(x, y)` takes room pixels, cell = pixel >> 3, clamped to the layer (W*32 cells, or 30 when the layer is
  one screen wide; H*32, or 26 when one screen tall). The layer is room layer-list entry 0.
- `sub_08001800` finds the 32 px block (u16 at `[meta+0xC]`, bit 14 h-flip, bit 15 v-flip, index 0 = empty) and the
  byte offset `(index-1)*16 + sx + 4*sy`, mirrored by the flips. All 271 layers are LZ77 (metadata +2 bit 1), so the
  byte is decompressed data `[4 + offset]`. Index 0 reads data `[3]`, which is 0 in every layer (census).
- For slope bytes, the block's h-flip toggles bit 2. The v-flip never changes the byte (the stored flip value is
  `(tile & 0xC000) >> 12` and the code tests `& 3`), it only mirrors which row is read.
- Breakable walls stamp 16x16 px boxes in a bitmap (0x0200F0C0) that `sub_08001A00` returns as 3 for air and water
  cells. Not modelled on the host.

Bits: bit 0 = solid from above (floor); bit 1 = solid from below and the sides (wall, ceiling), on a slope = ceiling
slope; bit 2 = mirror for slopes, an effect for flat cells; bit 3 = water; bits 6-7 = slope class (1:1, 1:2, 1:4);
bits 4-5 = the segment's base offset (0, 2, 4, 6 px) along a multi-cell slope. Surface offset in a slope cell
(`sub_08001B40`): `h = base + (x & 7, mirrored if bit 2) >> (class - 1)`. A floor slope is solid where
`(y & 7) >= h`, a ceiling slope where `(y & 7) <= h`. Walls (`sub_080022A8`/`sub_080022E8`) are only flat bit-1
cells; slopes never push sideways.

Every value in the 342 rooms that parse (room 342 does not; 271 distinct layers). Counts over all rooms; full list
with counts per distinct layer and example rooms in `build/samus-collision/census.txt` (VERIFIED, script output):

| Value(s) | Cells | Meaning |
|---|---|---|
| 0x00 | 529,555 | air |
| 0x03 | 296,686 | solid |
| 0x01 | 2,409 | one-way floor (drop-through), 433 runs in 87 rooms |
| 0x08 | 22,208 | water (42 rooms) |
| 0x04, 0x14 | 1,232 | non-solid, effect bit; 0x14 only in rooms 251-252, which hold objects 0x1B and 0x22 |
| 0x27, 0x37 | 632 | solid with effect bit, bits 4-5 = 2 or 3 (rooms 154-163) |
| 0x41 / 0x45 | 1,602 / 1,464 | floor slope 1:1, high on the left / right |
| 0x43 / 0x47 | 1,128 / 922 | ceiling slope 1:1 |
| 0x81, 0xA1 / 0x85, 0xA5 | 325 / 305 | floor slope 1:2 (two cells per 8 px of rise) |
| 0x83, 0xA3 / 0x87, 0xA7 | 328 / 261 | ceiling slope 1:2 |
| 0xC1-0xF1, 0xC5-0xF5 (base 0/2/4/6) | 305 / 343 | floor slope 1:4 (four cells per 8 px) |
| 0xC3-0xF3, 0xC7-0xF7 | 111 / 231 | ceiling slope 1:4 |
| 0x49, 0x4D, 0x4B, 0x4F | 376 | 1:1 slopes with water above or below |
| 0x48, 0x4C, 0x88, 0x8C, 0xA8, 0xAC, 0xC8-0xFC (water variants), 0xF0 | about 100 | slope shapes with water and no solid bit: water surfaces along a slope; 0xF0 (24, rooms 140, 265) has no solid and no water bit and acts as air |
| 0xFF | 0 | the probes' "full 16 px" special case never occurs |

The effect bit on flat cells: Soma's code (cvaos `asm/code/code_08014548.s`, near vanilla 0x08015572) takes the last
floor byte the probes saw (0x03003CBD) and, when `(byte & 0xC4) == 4`, stores `(byte & 0x30) >> 4` (0-3) in an
entity byte at +0x29, else 0xFF. So 0x04, 0x14, 0x27 and 0x37 are floor-effect types 0, 1, 2 and 3 (VERIFIED by
reading the asm). What each type does (conveyor direction, damage) is not established.

Totals per distinct layer (rooms that share a layer counted once; this applies to every count from here on): slope
cells 1:1 4,794 (187 rooms), 1:2 1,003 (44 rooms), 1:4 1,038 (43 rooms); ceiling slopes 2,694 cells (105 rooms).
Effect cells 1,700 in 16 rooms. No spikes in the map: hazards that hurt are entities (ASSUMED from
report 03, which lists them as objects).

## 3. The bridge

`tools/spikes/samus-collision/aria_clip.c` (host C, our code, GPL-3.0-or-later). On the GBA, `AriaCellAt` becomes a
call to Aria's own `sub_08001A00` (vanilla 0x08001A00, in the combined image through `layout.py`), which also
includes breakable walls.

| Fusion query | Bridge |
|---|---|
| `ClipdataProcessForSamus(y, x)` | `AriaClipdataProcessForSamus`: flat bit 1 → `SOLID | FLAG`; flat bit 0 only → `PASS_THROUGH_BOTTOM` (no flag, so Fusion's own one-way code works, including down + A to drop); floor slope → the Fusion slope type of the same direction (1:1 steep; 1:2 and 1:4 slight; base < 4 upper, else lower) with the flag when the pixel is below Aria's surface; ceiling slope → `SOLID` with the flag only inside the exact ceiling shape; water-only slope shapes → air |
| `ClipdataCheckCurrentAffectingAtPosition` | movement none (Aria has no ladders or elevators), hazard water from `sub_08001F3C`'s rule (bit 3, slope-aware) |
| `ClipdataGetGroundEffect` | wet in water, else none |
| floor height under a point | `AriaFloorY(x, y, maxPx)`: first floor-solid pixel at or below; call it with the frame's fall distance so it sweeps |
| ceiling | `AriaCeilingY`: the first open pixel under a ceiling at or above the point |
| walls | `AriaWallX(x, y, dir, maxPx)`: the exact face in the walking direction |
| `SamusCheckCollisionAtPosition` | `AriaSamusCheckCollisionAtPosition`: same contract; `nextY` = exact floor top (walking up the solid run) or the slope surface at x, `nextX` = exact slope x or the 8 px cell's left face; slope class and key returned as Fusion does |
| Aria's own probes | `AriaFloorPush` = `sub_08001D94`, `AriaCeilingPush` = `sub_08001C1C`, `AriaInWater` = `sub_08001F3C`, re-stated from cvaos |

Tests (`test_aria_clip`, all 271 layers, `build/samus-collision/test.txt`, VERIFIED):

| Test | Result |
|---|---|
| T1/T2 floor and ceiling probe ports vs pixel brute force, every pixel | 87,890,432 checks, 0 failures |
| T3 landing on 316,520 floor columns (31,904 on slopes) at 14 fall speeds up to 27 sub-px per frame | swept probe 0 wrong; a single point probe at the feet (as Fusion probes today) lands wrong 195 times, all on 1-3 px slope tips over air in 5 layers |
| T4 162,157 wall faces with open air beside them | 0 wrong; 4,525 (2.8%) are off the 16 px grid |
| T5 184,361 ceiling columns | 0 wrong; 7,008 (3.8%) off the grid |
| T6 188,113 blocks of 16x16 px against Fusion's own slope formulas | uniform 182,510; pass-through 911; steep 1,390; slight 217; no Fusion type 3,085 |

What the tests do not show: that Samus's code, fed by these answers, behaves well. That needs the port.

## 4. Hard cases

| Case | Count and examples | Handling |
|---|---|---|
| Slopes Fusion lacks: 1:4 | 1,038 cells, 43 rooms (0, 2, 9, 12) | exact geometry through the flag and `nextY`; speed class slight (or a new "very slight" in `SamusChangeVelocityOnSlope`, design) |
| Ceiling slopes | 2,694 cells, 105 rooms (0, 2, 5) | Fusion has none. Exact flag; ceiling snaps must use `AriaCeilingY`. Sliding along them is not modelled (Soma does not slide either, ASSUMED) |
| 1:2 slopes | 1,003 cells, 44 rooms | same gradient as Fusion's slight slope; matched within 1 px when the pair sits on the 16 px grid |
| Off-grid floors and 8 px steps | 542 standable flat cells; 1,000 blocks with 8 px steps; 108 of 271 layers have some off-grid floor block | the reason the snap expressions must change (section 5) |
| One-cell (8 px) gaps | 6 tunnels of 8 px clearance in 3 rooms (53, 77, 295) | the 15 px morph ball does not fit; neither does Soma, so no route needs them (INFERRED) |
| 16 px tunnels | 17 runs in 14 rooms (25, 49, 53, 76) | the morph ball fits (15 px). Soma passes them sliding (ASSUMED) |
| Thin floors (8 px slab, air above and below) | 36 cells, 6 rooms (52, 53, 243) | fine at her speeds (6.9 px per frame max), with a swept floor probe |
| Slope tips over air | 5 layers (T3) | a point probe can step over a 1-3 px sliver; use the swept `AriaFloorY` |
| Drop-through platforms | 2,160 cells, 433 runs, 87 rooms (0, 2, 3) | map to `PASS_THROUGH_BOTTOM`; Fusion already has the code (vanilla never uses it, per the decomp's comment; the comment was not re-checked by the verifier), down + A drops, like Soma. INFERRED, not run |
| Water | 19,445 cells with the water bit, 42 rooms (5, 16, 35) | hazard water: Fusion's underwater physics until Gravity. Water is per cell, not one room-wide level, so `gEffectYPosition` stays unused |
| Floor-effect cells | 1,700 cells, 16 rooms (152-163, 251-252) | not bridged; the effect type is known (0-3), what it does is open |
| Breakable walls | runtime boxes | free once `AriaCellAt` calls the game's `sub_08001A00` |
| Platforms that are entities | at least 42 special objects (0x0D 4, 0x1B 1, 0x22 1, 0x29 14, 0x2A 4, 0x32 16, 0x35 2; rooms 48, 135-142, 156, 162-179, 291) and some enemies (Gorgon, Nightmare per cvaos) | these register each frame through `sub_08021278` (vanilla 0x08021278) into a list of up to 7 entity pointers at EWRAM 0x02013170 (count 0x020131B4, kind bytes 0x020131AC); Soma's ground code in `code_08014548.s` reads that count and list (near vanilla 0x08014B66). Read in the cvaos asm, INFERRED. Samus's floor query must also test those entities' boxes and carry her with them. Not prototyped. The object list is a lower bound: only objects whose update calls the register directly were counted |

## 5. Recommendation

| Option | What | Cost | Result |
|---|---|---|---|
| A. Translate the map | build a 16 px Fusion clipdata map per room at load and run her code unchanged | 0.3 aw | wrong by up to 8 px on 3% of blocks, in 108 of 271 layers; ceiling slopes become steps. Good enough only as a staging step |
| B. Exact answers only | replace the three queries and `SamusCheckCollisionAtPosition` | 0.5 aw | the other snap sites still round to 16 px: walls 2.8%, ceilings 3.8%, floors on 8 px steps are pushed to the wrong face |
| **C. Exact answers + face helpers (recommended)** | B, plus replace each snap expression (about 40 sites in 14 functions) with `AriaFloorY` / `AriaCeilingY` / `AriaWallX`, sweep the floor probe, add a mid probe in `unk_a670` so an 8 px wall detail between its 16 px probes is not missed, and add the entity-platform list | 1.0-1.5 aw | exact on all tested geometry; body sizes stay in Fusion units |
| D. Re-grid her code to 8 px | redefine the block grid throughout | 2-3 aw | `BLOCK_SIZE` is also her body unit (`y - BLOCK_SIZE * 2` is head height), so a global change breaks body sizes; high regression risk, no gain over C |

C keeps her code as Fusion's code except at the snap sites. Under review A1 (run Fusion's Samus code in place),
those 14 functions become our C builds of the decomp versions, entered through hooks with a world check; in Fusion's
own world they still run the ROM versions.

## Open questions and next steps

1. What floor-effect types 0-3 do: find the reader of the player entity's +0x29 byte.
2. Entity platforms: read how Soma uses the 0x02013170 list (which kind byte means what), then add it to `AriaFloorY`.
3. Port C into a test unit and run Samus in one room with floor slopes, water and a one-way platform (rooms 5, 16
   and 43 have all three; 15 layers do).
4. Cost on the GBA: `AriaFloorY` walks pixel by pixel; walk by cell (as Aria's probes do) before it ships.

## What other documents should now say

- feasibility-samus-in-aria.md 4.2 and review-samus-in-aria.md C2: the census read the tileset 4 bytes early. The
  corrected numbers are in section 1 of this document (1.5% of standable floors off the 16 px grid, not 42.7%).
- feasibility-samus-in-aria.md 4.1: the flip rule (h-flip toggles bit 2 of slope bytes, v-flip never changes the
  byte) and the decompression offset belong in the table.
- architecture.md AD-14: the re-grid is "replace the snap expressions with exact face queries", about 1.0-1.5 aw.

## Independent verification (2026-11-11, second agent)

Done by a different agent that did not write the sections above. Scripts: `tools/spikes/samus-collision/verify_grid.py`
(own LZ77 and cell reader, written without reusing `aria_rooms.py`) and `emu_floors.py` (vanilla Aria in the runner,
AoS mode, one session under 60 s, from the soma-in-fusion control savestate). Outputs in `build/verify-samus-collision/`.

What was re-measured:

- **The author's scripts reproduce.** `aria_rooms.py` re-run gives an identical `hard_cases` block and a byte-identical
  `rooms.bin`; `test_aria_clip` rebuilt and re-run gives a `test.txt` identical to the author's, exit 0. VERIFIED.
- **The 4-byte offset.** Read in cvaos myself: `code_08039340.c` decompresses with `&gEwramData->unk_E0D0 - 4`
  (`unk_E0D0` is a `u8` array, so 4 bytes), and `sub_08001A00` (`code_08001194.c`) indexes from `unk_E0D0` when
  metadata +2 bit 1 is set, from the ROM pointer otherwise. In the emulator, in each of the ten rooms below, the 512
  bytes at EWRAM 0x0200E0CC equal the first 512 bytes of my own decompression (512/512 every time; the author checked
  one room). VERIFIED. All 271 layers are compressed and decompressed byte 3 is 0 in all of them (my reader). VERIFIED.
- **The floor census.** My reader, reading from byte 4: 543 of 35,850 standable flat floors (32 px clear above) off the
  16 px grid, **1.5%**. Reading from byte 0 with `collision_census.py`'s own standability rule it gives **42.7%**
  exactly, so the old figure is explained by the offset alone. (My totals differ slightly from 542 of 35,565 because
  my reader does not apply the game's 30x26 cell clamp to one-screen rooms.) Counting every flat floor top whatever the
  clearance: 611 of 36,566 off the grid (1.7%). Of the 543 off-grid standable cells, 357 are solid and 186 one-way.
  VERIFIED (script output).
- **The emulator.** Soma teleported above a solid floor in ten rooms from across the room list (indices 84, 92, 113,
  158, 207, 243, 302 with the floor at 8 mod 16 by the byte-4 reading, and 17, 185, 264 at 0 mod 16), chosen so that
  the byte-0 reading predicts a different floor height in every case. Feet height (player y + BG1 camera y) after 90
  frames:

  | Room | byte-4 floor top | byte-0 floor top | Soma's feet | feet mod 16 |
  |---|---|---|---|---|
  | 84 | 232 | 192 | 231 | 7 |
  | 92 | 248 | 224 | 247 | 7 |
  | 113 | 72 | 80 | 71 | 7 |
  | 158 | 184 | 200 | 183 | 7 |
  | 207 | 168 | 160 | 167 | 7 |
  | 302 | 168 | 176 | 167 | 7 |
  | 17 | 256 | 264 | 255 | 15 |
  | 185 | 288 | 256 | 287 | 15 |
  | 264 | 176 | 184 | 175 | 15 |
  | 243 | 632 (8 px ledge) | none in that column | 703 when dropped 40 px above, on the ledge when dropped from 112 px above | see below |

  Feet sit at floor top - 1. Nine rooms match the byte-4 reading to the pixel and none matches the byte-0 reading.
  VERIFIED. Room 243 at first looked like a counter-example: Soma fell through the 8 px ledge to the floor at 704.
  It is a test artefact. Dropped from further up he lands on the ledge (screenshot `probe-243-520.png`, looked at);
  the same happened with a one-way platform in room 3 (dropped 12 px above the platform at 72 he fell through to the
  one at 128; dropped 68 px above, he stood at 71) and room 72 (stood at 87 on the one-way at 88). Floors with solid
  ground below held even from 12 px (room 113). So for some frames after the teleport Soma is not stopped by floors,
  and only thick floors push him back up (INFERRED from these runs, not traced in code). In room 243 the feet read
  626, not 631, after the longer drop, and a drop from 450 stopped at 498; an enemy was on screen and the room has
  wooden stair structures, which may be entity platforms (section 4). Not resolved.

What was changed in this document: the file list; the summary's tag now points here and adds the 16 px snap error per
floor column from `test.txt` (4,336 of 284,616 flat columns, 1.5%; 10.8% counting slopes), which the author's output
had but the text did not; the drop-through row says the decomp comment was not re-checked. Nothing above was found
wrong. Spot checks that held: `ClipdataProcessForSamus` 27 calls and `ClipdataCheckCurrentAffectingAtPosition` 21
calls in samus.c (grep); terminal velocity 27.5 sub-px and horizontal cap 12 sub-px (ref/mf `samus.h`).

What remains unproven: everything about Samus's own code fed by the bridge (no port exists); the bridge on the GBA;
the effect of Aria's breakable-wall bitmap and entity platforms on the census (the census is map-only); the T1/T2
probe ports were re-run but not re-derived from the asm; the emulator test covered solid floors in ten rooms, not
slopes, walls or ceilings.
