# M15: the compass in both worlds (the playtest batch after R2, lane CP, 2026-11-22)

The lead (2026-11-22, `00-lead-directives.md` "the swap's refusals and setting; the seed played; the compass in both
worlds"): the compass counts, in both worlds, what Fuse's Soul Compass counts plus Missile Launcher, Super Missiles,
Ice Missiles, Diffusion Missiles, Charge Beam, Soma Charge, Wide Beam, Plasma Beam, Wave Beam, Ice Beam, Varia Suit,
Gravity Suit, High Jump/Jumpball, Morph Ball, Space Jump, Speed Booster, Screw Attack, Bombs and Power Bombs. Fuse's
compass (`majctr`) shows a number next to the HP bar: the soul canisters and books left in the current area
(VERIFIED by reading `<diamondsoul>/docs/re/fuse-settings.md`, which paraphrases Fuse's option text; nothing of Fuse's
code is used, only that behaviour). The directive's **Reading**, built here: the number of locations left in the
current area (a castle area, a station sector) that hold a soul in a canister, a book or one of the listed items,
beside each hero's HP in each world, a setting on by default.

## 1. Results in one page

- **The generator decides what counts** (`tools/rando/gen/compass.py`): a location counts when it is a fixed spot (a
  castle pickup or a station spot) holding a soul of any kind, an Ancient Book, one of the lead's eighteen Samus items
  (exactly the pool's eighteen abilities: unit test) or the charged swing. SeedSpec gets `compass: {on, locations}`.
  Seed 1: 67 locations (41 in the castle, 26 on the station; VERIFIED, run).
- **The setting `compass`** (generator settings, default `true`) places nothing: it is left out of the fill's random
  streams (`settings.COSMETIC`, `core._stream`), so a seed with it off has the same placements (unit test).
- **The table** `compass` (seed region, 0x097EC100, lane CP's grant), written by `tools/rando/patch/compass.py` from
  the SeedSpec and the image's own data: per castle area (the sectors, and the Underground Cemetery split off: the
  lead's "Split the Cemetery", section 2.3) the collected-flag indexes, per station area MARS's minor
  indexes and major numbers.
- **"Left" is read from the games' own records**, set by every take whoever the hero is: Aria's collected flags in the
  castle, MARS's TanksCollected and MajorLocations on the station (section 3).
- **The four HUDs** draw the number (section 4); pictures in `build/test/compass/` (looked at: section 5).
- **Check `compass`** (emulator, about 50 s): the number before and after a counted item is taken, in castle sector 0,
  the Cemetery
  and station Sector 4, as Soma and as Samus in each; four mutations each fail it. Unit tests `TestCompass`
  (generator) and `CompassTableTest` (writer), with a generator mutation.
- **Resources taken, granted after use** (section 6): two BG0 tiles and two BG0 cells in the
  castle, 8 bytes of Aria EWRAM, OBJ tile 0x7B (Soma) and 0x3F (Samus) and one OAM entry on the station. No new patch
  site, palette row or save-chip byte.

## 2. What counts, and the table

### 2.1 The generator (`tools/rando/gen/compass.py`; SeedSpec `compass`, `m14-seedspec.md` 1 and 8.3)

| Counted | How it is recognised in SeedSpec |
|---|---|
| a soul in a canister ("what Fuse's compass points to") | item kind `red soul`, `blue soul`, `yellow soul`, `ability soul`, at a castle pickup or a station spot |
| a book | the pool's books: world item `Ancient Book 1`-`3`, wherever it lies (castle pickup or station spot) |
| the lead's eighteen Samus items | Samus's `ability` kind, by the pool's names (`LEAD_SAMUS` maps the lead's words: Missile Launcher = Missiles, High Jump/Jumpball = Hi-Jump) |
| Soma Charge | `aria.charged_swing` (the pool's "Charged Swing") |

- **A drop never counts** (**Reading**): an enemy's drop is no place, and a soul there is not in a canister. The
  generator never puts a book, a Samus ability or the charged swing at a drop: none in seeds 1-30 (VERIFIED, run:
  every such item was at a fixed spot), since each is needed by the logic and the fill keeps needed items off drops
  (`m14-seedspec.md` 2). The writer refuses a drop in the list. So lane D's drop bits are never read.
- Not counted: tanks, keycards, the infant Metroids, Soma's weapons, armour and items (other than books).

### 2.2 The table (`tools/rando/patch/compass.py`, `TABLES` after `goal_fusion`; `layout.json` seed table `compass`)

0x097EC100-0x097EC2FF (0x180 bytes used) of the granted 0x097EC100-0x097ECFFF:

| Offset | Size | What |
|---|---|---|
| +0x00 | 1 | version (2 since the Cemetery's split, section 2.3) |
| +0x01 | 1 | flags: bit 0 on (the setting) |
| +0x02, +0x03 | 1 each | the castle's areas indexed (16), the station's areas (8) |
| +0x04 | 16 x 2 | per castle area (0-11 the sectors, 12 the Underground Cemetery): first entry, count |
| +0x24 | 8 x 2 | per station area: first entry, count |
| +0x34, +0x35 | 1 each | the split area (12; 0xFF none) and the sector its rooms are taken from (7) |
| +0x38 | 8 | that sector's rooms in the split area, a bit by room (room r: byte r >> 3, bit r & 7) |
| +0x40 | 0xC0 | the castle's entries: Aria collected-flag indexes (1-255) |
| +0x100 | 0x80 | the station's entries: MARS minor index (0-103: the MARS base's list has 104 entries, though its `structs.inc` says 103), or 0x80 + MARS major number (0-23) |

The writer finds each location's place from the image (no ROM byte in the source):

- **a castle pickup** (SeedSpec ref `entity`, a vanilla address): its room's area (the sector, or the Cemetery: section
  2.3), by walking the room lists from GetRoomPointer's literal (0x08001990, as `tools/aria_doors.py` walks the ROM)
  through the layout's delta; its collected flag, the entity's +8 (refused unless the entity's type byte is 4, a room
  pickup). Batch 14 (lane D2, 2026-11-26): one of the three candles the patcher makes room pickups
  (`compose.CANDLE_FLAGS`) whose entity the image keeps as the ROM's candle, as an image built with `--seed-tables`
  does, is left out instead (`m14-drops.md` 0);
- **a station minor** (`mars: minor`, area, room, block): its area, and its index in MARS's MinorLocations list
  (through MinorLocationsPointer, MARS address 0x087FF004, the image's own list);
- **a station major** (`mars: major`, MARS's source): MARS's major number (`compose.MARS_SOURCES`) and its area
  (`tools/soma_pickups.py` MAJOR_IDS, SECURITY_SPOTS).

An image built without a SeedSpec, or with one that has no `compass`: version 1, flags 0, empty lists (no number).

**The castle's area is Aria's own `currentArea`** (EWRAM 0x0200009E, the room's sector; DSVEdit's twelve), except the
Underground Cemetery (section 2.3). **The station's area is Fusion's `gCurrentArea`** (IWRAM 0x0300002C: 0 Main Deck,
1-6 the sectors).

### 2.3 The Underground Cemetery, its own area (the lead, 2026-11-22: "Split the Cemetery")

Fuse's logic names 13 castle areas; its Reservoir, Eastern Reservoir and Cemetery locations are all in Aria's sector 7
(VERIFIED, run: lane L's castle locations placed by the ROM's room lists). The first build counted the Cemetery with
the Underground Reservoir; the lead chose to split it off.

- **Aria's own data:** the area-name banner (cvaos `sub_0800FCB8`, read) takes the area from the map position and
  makes it 12 for room 13 of sector 7 (and 13-15 for rooms 9-11 of sector 8, the Arena's): area 12 is the Underground
  Cemetery, named for its entrance room 7-13 alone. The game keeps no list of the Cemetery's other rooms (they are
  sector 7's, `currentArea` 7, on the map too).
- **Its rooms:** room 7-13 and every room that no way from the castle's start (0-0) reaches without passing through
  it, by the rooms' own door lists. VERIFIED (run, the vanilla ROM and the writer on the image alike): **7-13, 16, 22,
  34-37, 41 and 51-55** (13 rooms; 7-13's doors lead to 7-10, the Reservoir, and 7-16). The same thirteen rooms as
  diamondsoul's own fixed list (`<diamondsoul>/docs/DIAMONDSOUL.md`, its area modes; read, not used).
- **The table** names them (+0x34: area 12, sector 7, a bit per room); the writer works them out from the image's door
  lists at patch time (`compass.py` `castle_rooms`, `behind`, `cemetery`), so a pickup there counts in area 12.
- **The castle's lookup** (`src/aria/compass.c` `area_now`): sector 7 and a room whose bit is set is area 12; every
  other room is its sector. Aria's own `currentRoom` (EWRAM 0x0200009F) gives the room.
- Fuse's four "Cemetary" locations (rooms 7-22, 34, 51, 54) are in these rooms and none of its Reservoir's or Eastern
  Reservoir's are (VERIFIED, run: lane L's locations placed by the ROM's room lists), so the split agrees with Fuse's.

Measured (VERIFIED, run): `tools/spikes/compass/seeds.py` runs the writer's lists for seeds 1-40 (default settings) on
a built image of the bare MARS base: every counted location of all 40 placed (the totals agree with each SeedSpec's
list; seeds 36-40, the lines kept, 67 each), the largest area 11 entries, so two digits always do. Its first run
found MARS's minor list one entry longer than MARS's own `structs.inc` says (Sector 6 room 39's second spot is entry
103), which the writer now reads to its all-zero end.

## 3. "Left": the games' own records

| World | Location | Taken when | Set by (whoever takes it) |
|---|---|---|---|
| castle | room pickup | its bit of Aria's collected flags (EWRAM 0x02000360, by the entity's +8) | Aria's own take (cvaos sub_080441F8); Samus's or Soma's take of a castle-table item (`src/samus/pickups.c`, "Aria's flag set as for every take"; the charged swing's the same) |
| station | minor spot | its bit of MARS's TanksCollected (MARS address 0x02037200) | MARS's FinishCollectingTank (SetTankAsCollected), which runs for the station table's spots too (`src/soma/pickups.c`) |
| station | major spot | its bit of MARS's MiscProgress MajorLocations word (MARS address 0x030006B4) | MARS's ObtainMajorLocation, which the station table's spots run too (`soma_pk_major_obtain`: "MARS's own call always runs") |

(VERIFIED by reading the code named; and in play for a castle pickup taken by Soma and by Samus, and a station minor
spot taken by Samus and by Soma: section 5.) The foreign record is not read: it holds what a take gives to the other
hero, not whether the place is taken, and its bits are cleared when drained; the places' own flags above are set by
the same takes. A major spot was not taken in a check (section 7).

## 4. The four HUDs

| HUD | Code | Where | Drawn with |
|---|---|---|---|
| Soma in the castle (Aria's HUD) | `src/aria/compass.c` `aria_compass_hud`, from `aria_dg_hud_hook` (`doppel.s`, the existing `doppel-hud` site) at every draw of the HP display | BG0 cells (6, 3) and (7, 3): x 48-63, y 18-25 (BG0 is scrolled 6 px up), under the bars, right of the Doppelganger's mark (4, 3) with a cell between | Aria's small menu font (the mark's), BG palette row 13 as the HUD holds it (its lightest colour the digits, its darkest round them), into BG0 tiles 0x39-0x3A of char base 0 |
| Samus in the castle (her HUD there) | the same call: her HP display's draw is Aria's own (`src/samus/life.c` `sm_hud_draw` calls sub_08042E98 first) | the same cells, left of her missile count | the same |
| Samus on the station (Fusion's HUD) | `src/soma/hud.c` `compass_draw`, after `sa_HudDrawOam` in `sa_hud_draw` (the Soma unit's HudDraw, MARS bases) | one 8 x 8 OBJ at x 100, y 10: right of the power-bomb counter (x 84-99), on the counters' digit row; the OAM entry after the HUD's (`gNextOamSlot`, then one more) | Fusion's own ammo digits (sAmmoDigitsGfx, two 4-pixel digits as the counters' bottom cells are built), OBJ palette row 3 (the HUD's), OBJ tile 0x3F |
| Soma on the station (his HUD) | the same, after his HUD's entries (`draw_oam`) | the same place: right of his MP counter and the mark | the same, OBJ tile 0x7B |

- **The castle** draws only while the HUD stands as in play (BG0CNT 0x1C00, BG0 on, no other shown layer on char
  base 0, the HP display not hidden: the mark's test); otherwise the two cells are emptied if they are the compass's.
  The digits are drawn again only when the number, the row's colours or the tiles' words differ from the last
  drawing (the pause menu loads its art over char base 0), kept at EWRAM 0x0203F2B8-0x0203F2BF.
- **The station** writes its tile (32 bytes) and entry every frame: no RAM.
- Up to 99; an area with nothing counted shows 0. Off (the setting, or an image without a compass list): nothing.

## 5. The check `compass` and its mutations

`tools/emu_checks/compass.py` (module docstring). One image: the bare MARS base, the front end with the hero question,
the hero units, the hero probe, both playtest pickup tables, `--one-pool`, and seed 1 given to the writers
(`--seed-tables`) with two locations added to its compass list: 00-05's pickup with flag 17 (the castle table's
Missile Tank) and Sector 4 room 23's spot (57, 19) (MARS minor 68). The number wanted is worked out by the check, not
read from the table: the SeedSpec's counted locations of the area, placed by the vanilla Aria ROM's room lists and the
image's MARS list, less those the RAM flags say are taken. The number shown is read from VRAM and OAM and matched to
the digits' pixels (Aria's font from the ROM, Fusion's ammo digits from the image).

VERIFIED (run, `python3 tools/test_emu.py compass` with the Cemetery's split, on m1 5fe7640; seed 1 is
`AOF1-VX6LNtSprtVRSrVINlGKBQA`, its compass list with the check's four places added):

| Session | Before | After the take |
|---|---|---|
| A: Soma in 00-05 (castle sector 0), the flag-17 item moved onto him | 10 | 9, flag 17 set |
| A: then 07-03 (the Underground Reservoir, area 7; read only) | 5 | |
| A: then 07-51 (the Underground Cemetery, area 12), the flag-104 item moved onto him | 2 | 1, flag 104 set |
| B: Samus in Sector 4 room 23, on the tank spot (MARS's touch and box) | 11 (her OAM entry 4) | 10, bit 68 set |
| B: then Samus into the castle (Sector 1's west tube, LEFT), 00-05, the flag-17 item | 10 | 9 |
| B: then 07-51, the flag-104 item | 2 | 1 |
| C: Soma (his record written) in Sector 4 room 23, on the tank spot | 11 (his OAM entry 6) | 10 |

The table's split names the same thirteen rooms the check works out from the vanilla ROM. Every session's save-chip
write trace clean. Pictures looked at (`build/test/compass/*-before.png`, `*-after.png`; the first four in an earlier
run whose seed 1 had 11 and 5): the castle's "A  11" under Soma's bars, "11" under Samus's; the station's "5" right of
Samus's empty counter place in the counters' dark box, "4" right of Soma's MP and mark; in 07-51 "A  2" with the item
beside him.

The mutations were run on a0a6918's code and check (the code they break has not changed since; seed 1's numbers then
were 11 and 5, and 4 and 8 in the `table-area` run, which already had the setting left out of the random streams):

| Mutation (`COMPASS_MUTATE`) | Breaks | Fails with (VERIFIED, run) |
|---|---|---|
| `castle-flags` | `ARIA_MUT_CP_NO_FLAGS`: the castle never reads Aria's flags | A and B-castle: after the take still 11 |
| `station-flags` | `SOMA_MUT_CP_NO_FLAGS`: the station never reads MARS's records | B-station and C: after the take still 5 |
| `table-area` | the built table's index with castle sectors 0/1 and station areas 3/4 exchanged | all four: the number before is another area's (5 shown, 4 wanted; 4 shown, 8 wanted) |
| `no-split` (run with the split, on m1 5fe7640) | `ARIA_MUT_CP_NO_SPLIT`: the castle's lookup ignores the split | A and B in 07-51: 5 and 6 shown (sector 7's), 2 wanted, before and after the take |

Unit tests: `tools/tests/test_rando.py` `TestCompass` (the lead's list is the pool's eighteen; seed 1's list is exactly
the fixed spots holding a counted item, 18 abilities and the charged swing among them, no drop; the setting changes
only `on`, not the placements; a non-boolean setting refused); mutation `AOF_RANDO_MUTATE=compass_drops` (drops
counted) fails `test_counted_locations` (VERIFIED, run). `tools/tests/test_patch.py` `CompassTableTest` (the writer's
lists by area on a stand-in reader, the setting's bit, no compass list without reading the image, refusals of a drop,
a non-pickup entity and an unknown id; `test_cemetery`: on a stand-in door graph, a pickup behind 7-13 in area 12, one
elsewhere in sector 7 in area 7); `SeedLayoutTest` names lane CP's range.

**The full suite at e7edff5** (on m1 159f680; VERIFIED, `make test JOBS=10`, 2026-11-22): 406 unit tests OK plus the
one expected failure; emulator checks: 399 passed and 2 failed of the 401 that reported while three lanes' suites
shared the laptop (load about 45 on 16 cores): `fusion-checkpoint` ("tracer exited") and `fusion-elevator-mars`
(the runner's wall-clock limit), and one worker stopped on `fusion-elevator`'s broken pipe (its runner killed by the
same limit), so its 39 remaining checks never ran. Those 41 were run again at once with the laptop quiet
(`test_emu.py --jobs 8`): all pass. So **440 of 440** (`--list`'s count), none skipped.

## 6. Resources (granted by the coordinating session after use, R2-ram.md, 2026-11-22)

| Resource | Where, when | Why it is free (how measured) |
|---|---|---|
| Seed table `compass` 0x097EC100-0x097EC2FF | the seed region | granted to lane CP (`R2-ram.md`, 0x097EC100-0x097ECFFF); 0x097EC300-0x097ECFFF still free |
| BG0 tiles 0x39-0x3A of char base 0 (VRAM 0x06000720-0x0600075F), BG0 map cells (6, 3) and (7, 3), BG row 13 read | the castle, either hero, while the HUD stands as in play | the Doppelganger mark's measurement (`src/aria/doppel.c`, `castle_bg0.py`, ten rooms): in play BG0 names only the HUD's tiles and char base 0 holds no other pixel; Aria's map names neither 0x38-0x3D; row 3 holds only the HP box's tassel (columns 0-3) and the frame's right end. INFERRED from that measurement, not measured again |
| Aria EWRAM 0x0203F2B8-0x0203F2BF (8 B) | always (the castle's last drawing: number, colours, tiles' xor) | the first 8 of the 48 B lane D released (`R2-ram.md`, back in the pool); nothing on this branch names them (grep of src, tools) |
| OBJ tile 0x7B (VRAM 0x06010F60) | the station, Soma the hero | the power-bomb counter's second digit tile, which his HUD never shows, as the mark's 0x7A; the counter's cache is emptied on the way back to Samus (`sa_hud_draw`), so Fusion redraws it (INFERRED from mf hud.c, as lane M2's) |
| OBJ tile 0x3F (VRAM 0x060107E0) | the station, Samus the hero | Samus's legs-bottom row (tiles 0x34 on): her frames copy at most 8 tiles there (0x34-0x3B), the body's bottom row at most 16 from 0x20 (VERIFIED: every frame's counts in the decomp's `samus_graphics.c`, the largest 20, 16, 12 and 8); no in-game OAM frame table of Fusion names it (VERIFIED: every `OAM_ENTRY` of `ref/mf/src/data` but the sprites', menus, cutscenes and endings); MARS's asm names no write to it (grep); ASSUMED that MARS adds no Samus frame. While Soma is the hero it is his weapon's (`m3-heroes.md` 6), which is why he uses 0x7B |
| one OAM entry after the HUD's (`gNextOamSlot` + 1) | the station, either hero | the HUD's entries are the first; sprites start after it (mf HudDrawOam); OBJ row 3 read, not changed |

No new patch site (the castle's `doppel-hud` hook and the Soma unit's HudDraw replacement are reused), no palette
row taken, no save-chip byte, no IWRAM.

## 7. Not done, not run

- A major station location taken while the number shows (its record is MARS's own word; read the same way).
- A book, a soul canister or a Samus ability taken in a check: the checks take a Missile Tank and a station-table spot
  added to the list; the count does not look at what a place holds, only at its flag.
- After the Cemetery's split only the compass check and `make test-unit` were run (410 OK plus the one expected
  failure; VERIFIED, run; the coordinating session's word:
  lane I runs the full suite); the full suite above is e7edff5's, before the split.
- The compass in an image made by `make rando`: the checks use `--seed-tables`; `rando-equal` and `rando-boot` build
  the randomizer's image with the table (the suite).
- The castle's cost per frame was not measured (the count reads at most a sector's entries, about ten bits; the
  digits are drawn only when they change).
- The pictures were looked at in the check's four rooms only.

## 8. The lead's answers (2026-11-22, `00-lead-directives.md`)

1. **The castle's areas** (the number counted by sector, the Cemetery with the Reservoir; recommended: keep): "Split
   the Cemetery". Built: section 2.3.
2. **No label** (recommended: no icon, as Fuse's): "Match Fuse". As built.

No question is open.

## 9. Batch 16 (2026-11-27, lane C): the compass in the Stormy Towers, and in every castle room

The lead (`00-lead-directives.md`, 2026-11-27, playtest notes on release 344b): "I lost my soul compass in Stormy
Towers".

### 9.1 Reproduced, and why

On the lead's seed (`AOF1-zKqLNrEwtDQwNjI3NzO0NDE1NNapVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRMjYxSVKKBQA`, built
from m1 43eaa87 with `make rando-bundle` and the patcher, image SHA-1 a92e4f97), New as Soma, then every castle room
by Aria's room request (`tools/spikes/c16-compass/sweep.py`), and the Stormy Towers and the other rooms below as Samus
(the swap at 00-14's statue): in **23 rooms the compass and the Doppelganger mark are not drawn, for either hero**,
though the HUD stands as in play: 04-00 and 04-10 (the Stormy Towers), 05-14, 06-04, 06-05, 06-10, 06-12, 06-13,
06-14, 06-21, 06-22, 06-25 (the Clock Tower's gears), 07-37, 11-00, 11-07, 11-20, 11-32 to 11-35, 11-38 to 11-40.
VERIFIED (run; pictures: in 04-02 the number beside her HP, in 04-10 none).

In each of them BG2 is a mode-1 affine layer of 8-bit tiles on char base 0 (BG2CNT 0x7EC2, 0x5EC1, 0x5EC2, 0x7EC3 or
0x5E81; set up and shown, or set up only in 05-14 and 11-32) whose map names its tiles up to 255, so its graphics fill
VRAM 0x06000000-0x06003FFF (`tiles.py`) and BG0 tiles 0x38-0x3A, the mark's and the compass's, are the sky's there.
Lane PA's fix of batch 14 (the broken sky in 04-00, `m15-playtest-castle.md` 12) made both draw nothing while such a
layer is set up: the sky was kept whole and the compass lost. VERIFIED (the sweep's registers; the code). Nothing
held or worn changes it: the castle's count reads only the table and Aria's flags (`aria_compass_left`), and the place
test only the display registers and the HUD's flag. INFERRED from the code.

The sweep also showed what does hide the compass rightly: a scene (the HUD hidden: gEwramData+0x42C bit 5, BG0 on
char base 1), a door's transition, Chaos's room 11-40 (its scene hides the HUD).

### 9.2 Where the three tiles go instead

An affine layer's tiles (64 bytes, at most 256) end at 0x06003FFF. BG0's own half above it (its tiles 0x200-0x3FF of
char base 0: the HUD's 0x208-0x24C, Aria's text boxes from 0x280, the scenes' portraits up to 0x3DF) was sampled for
pixels and for BG0's map naming a tile (`free.py`): as Soma 1,229 samples (every room, the opening scene's text, the
statue's question), as Samus 12,119 (sectors 0-5 whole, 6-9 in part, her HUD and the swap): **tiles 0x3E0-0x3EF never
held a pixel nor were named**. Scenes reach 0x3F0-0x3F3 (03-06's), the pause menu's SWAP label and the SOULSET mark
are 0x3F0-0x3F5 and 0x3F8-0x3FB while the menu shows (`R2-ram.md`). VERIFIED (run, on the lead's image).

### 9.3 Built (`src/aria/compass.c` `aria_hud_tiles`, used by the compass and `doppel.c`'s mark)

Where the mark and the compass are drawn: nowhere (outside play, BG0 not the HUD's, the HP display hidden, or a text
layer set up on char base 0, which can name any BG0 tile); **BG0 tiles 0x3E0-0x3E2** (VRAM 0x06007C00-0x06007C5F)
when an affine layer (mode 1's BG2, mode 2's BG2 and BG3) is set up on char base 0; tiles 0x38-0x3A otherwise, as
before. The cells stay (4, 3), (6, 3), (7, 3); a cell naming either place's tile is emptied when nothing is drawn. The
compass's last drawing keeps the place too (EWRAM 0x0203F2BA, +2 of its granted 8 bytes, unused before). PA's
breakage `ARIA_MUT_DG_MARK_SHOWN_ONLY` keeps its meaning (the test of before batch 14, the first place).
Breakages: `ARIA_MUT_CP_SKY_NONE` (nothing there, as before) and `ARIA_MUT_CP_SKY_LOW` (the first place there too).

### 9.4 The check `compass-rooms` (`tools/emu_checks/compass_rooms.py`, about a minute)

The compass check's image. New as Soma and New as Samus (Sector 1's west tube into the castle) each visit the 23 rooms
above; four more sessions of New as Soma visit all 343 castle rooms. In each room, once the HUD stands as in play
(Aria's own conditions for its HP display), the cells must show the number wanted (`compass.py`'s count from the
vanilla ROM's room lists and Aria's flags, read against the ROM's small font), the mark (Soma) the tile before them
with his set's letter, and in the 23 rooms BG2 must be the affine layer on char base 0 and no store of our code may
reach VRAM 0x06000700-0x0600075F from the room's request on (the tracer's watch). A scene left running by the check's
own request leaves Aria's scene hold and hidden HP display set; the check clears them once the hero is controllable
in the next room, as the scene's end does (a player cannot leave a room during its scene).

VERIFIED (run): PASS: 22 of the 23 rooms judged for each hero (11-40's scene hides the HUD), 333 of 343 in the sweep,
every judged room right. `COMPASS_ROOMS_MUTATE=sky-none` FAILS (66 problems: the number not shown in the 22 rooms,
for both heroes and in the sweep), `=sky-low` FAILS (66: 24 stores of ours into the sky's tiles in each room).
`compass`, `soma-stormy-sky`, `doppel-castle`, `doppel-castle-mars-demo`, `doppel-castle-r5`, `soma-menu-r5` PASS.
Pictures `build/test/compass-rooms/soma-04-10.png`, `samus-04-10.png` and the sweep's own of the lead's seed
(`build/c16-compass/fix-samus-sky-04-10.png`) looked at: the number beside the HP in the stormy sky.

### 9.5 Resources

Granted by the coordinating session (`R2-ram.md`, 2026-11-27): castle VRAM, BG0 tiles 0x3E0-0x3E2 of char base 0
(0x06007C00-0x06007C5F), only in rooms where an affine layer uses char base 0, while the HUD stands as in play (the
mark's and the compass's there), measured free above; and EWRAM 0x0203F2BA (+2 of the compass's own 8 bytes). Rows in
`m3-heroes.md` 6. No other new resource (the cells are the mark's and the compass's own).

### 9.6 Not done, not run

- The lead's seed played through: the rooms were reached by Aria's room request, not walked; scenes were gone through
  with A and START.
- Samus's free-tile samples cover sectors 0-5 whole and 6-9 in part (the session's minute ran out); the check's Samus
  session covers the 23 rooms.
- The full suite.
