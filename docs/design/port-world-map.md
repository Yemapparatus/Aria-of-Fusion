# One map for one world: boundary cells, the world-graph page and the arrival banner

Research for architecture 7.6 ("one world map"), written during the one-hour push of 2026-11-11. No game code was
changed. Scripts: `tools/spikes/world-map/world_map.py` (page data and mock-up) and `pause_vram.py` (emulator probe). Outputs: `build/world-map/` (git-ignored).

Addresses are vanilla (Fusion USA `AMTE`, Aria USA `A2CE`). Tags: **VERIFIED** (read in source or measured in this
session, how is said), **INFERRED**, **ASSUMED**. Names from Aria code use the cvaos decomp's `sub_<address>` names
or diamondsoul's own symbols, not Xanthus labels (Q11).

## Summary

- Keep both native maps. Mark a boundary that leads to the other world on each native map with **one changed cell**:
  in Fusion a new minimap tile (data only, through MARS's tile creator or a hand-drawn tile); in Aria a new fill colour
  for up to 16 transition-room cells (a hook of about 20 instructions in the map drawer).
- Add one **world-graph page** drawn as a **matrix**, not as a node-and-line graph: 11 castle rows by 7 station
  columns, plus an "IN" column and row for links that stay inside one world. One pip per link. A cursor picks a cell
  and a three-line box names its links. It needs 57 tiles (1,824 bytes 4bpp), 4 BG palette rows, one 32x16 cursor
  sprite and a 1,280-byte tilemap. Mock-up: `build/world-map/page-mock-x3.png`.
- The page is drawn by **one kernel routine** that both engines call. The "discovered" bits (5 bytes for 33 links)
  live in the **shared block** of the adventure file in SRAM and are written **only by the kernel** at a crossing.
  The engines only read them.
- Reach it in Aria with **L or R on the map screen** (both unused there today); in Fusion with **SELECT on the pause
  map**. In vanilla Fusion SELECT is used there only for the in-game-time view (after the game is beaten); under the
  **MARS base SELECT always cycles the sector maps** (`cross-sector-maps.s`), so there the page becomes one more step
  of MARS's cycle, which means editing MARS's hook (section 3). Free VRAM and palette rows for it were measured in
  both pause screens with the emulator.
- Arrival banners: both games already show the name of the area the hero walks into. Keep that; no game ever needs
  the other world's area name in its own banner. The other world's names appear on the world page, on the Fusion
  pause-map room line (MARS room names, data only) and, optionally, in a one-line banner during the crossing fade.

## 1. How each map marks a boundary today, and what it should show

### Fusion

| Fact | Status |
|---|---|
| The pause map and the HUD minimap draw the same per-area data: `sMinimapData[area]`, LZ77-compressed, 32x32 u16 entries (`MinimapGetData`, `src/menus/pause_screen.c`). Bits 12-15 of an entry pick the palette: 0 unexplored (grey), 1 normal (pink), 2 hidden (green) (`include/constants/minimap.h`) | VERIFIED (ref/mf) |
| Visited cells are one bit per cell, 32 words per area, at `gVisitedMinimapTiles` = EWRAM `0x02037C00`, 8 areas (`include/structs/minimap.h`; set in `MinimapSetTileAsExplored`) | VERIFIED (ref/mf) |
| The map tiles are one tileset, `sMinimapTilesGfx`, 0x3800 bytes DMA'd to VRAM `0x06008000` when the pause screen opens, with 3 palette rows `sMinimapTilesPal` | VERIFIED (ref/mf `PauseScreenInit`) |
| Elevator and tube rooms have no flag of their own; they are ordinary cells whose tile shows the shape (MARS's tile model names a tube cell content `TUNNEL`, `constants/minimap_tiles.py`) | VERIFIED (ref/mars-patcher-py) for the tile model; INFERRED for vanilla |

**What it should show.** A Fusion boundary end that leads into the castle gets a **crossing tile** in its connector
room's cell: the tube or elevator shape with a small mark (a door arch, say) in a colour no other cell uses. Cheapest
way: **data only**. The seed generator rewrites that one entry of `sMinimapData[area]` to a new tile index and adds
the tile to the tileset. Under the MARS base this is MARS's own path (`minimap_tile_creator.py` builds tiles from an
edges-plus-content description; a `CROSSING` content is one more pixel pattern). The HUD minimap follows for free,
because it reads the same data (INFERRED). Whether the vanilla tileset has a free tile slot is **ASSUMED** (not
checked); MARS already adds tiles, so the MARS base is the safe target.

### Aria

| Fact | Status |
|---|---|
| The map screen is MenuState 4 (`0x02000064`), substates in `0x02000065` (opened by `sub_08011338`, run by `sub_080110E4`) | VERIFIED (ref/cvaos `src/code_080109F4.c`) |
| It draws BG0 as a **tile framebuffer**: the screen block at `0x0600E000` maps 32x20 tiles one-to-one to tiles 0..639 at `0x06000000`, palette row 0, and `sub_08010C4C` paints each 4x4-pixel map cell into those tiles (`sub_08010D60`) | VERIFIED (ref/cvaos) |
| The cell table is `0x08116650`, 64 x 40 u16, `0xFFFF` empty; walls come from nibbles at `0x08117DD0` | VERIFIED (ref/cvaos; diamondsoul `jbx.md`) |
| Fill colours: explored cell 9, bit 15 of the cell word 2, bit 14 3; a first pass paints colour 4 for cells set in the other map word or revealed by a castle map item | VERIFIED (ref/cvaos `sub_08010D60`) |
| Bit 14 marks **warp** rooms and bit 15 **save** rooms: 8 cells carry bit 14 (there are 8 warp rooms) and 18 carry bit 15. The decomp's comments name them the other way round; diamondsoul's `jbx.md` agrees with the count | VERIFIED (`world_map.py` counted the table in the user's ROM) |
| Bits 6-9 of a cell word are the room's sector (all 16 transition rooms match their sector number) | VERIFIED (same run, `build/world-map/aria_trooms.json`) |
| The 16 transition rooms carry **no** flag: none has bit 14 or 15, so they are drawn as ordinary explored cells | VERIFIED (same run) |
| Explored bits: "visited" A and "explored" B words per row at `0x020000B4 + 8 * row` (x 0..31) and `0x020001F4 + 8 * row` (x 32..63) | VERIFIED (diamondsoul `jbx.md`; re-measured by the verifier: writing all-ones to `0x020000B4`-`0x02000333` and reopening the map draws the whole castle, `verify_probe.py`) |

**What it should show.** A transition room whose door leads to the station gets **its own fill colour**. Cheapest
way: a hook in `sub_08010D60` where the fill colour is chosen (after the bit 14 and bit 15 tests): compare the cell
(x, y) with a seed table of at most 16 cells and use a spare colour index of the map palette (loaded from
`0x081183CC`). With the map open, palette row 0 holds: 1 white, 2 red (save), 3 yellow (warp), 4 dark grey, 9 blue
(explored), 10 green, 11 teal, and **12-15 are zero** (VERIFIED, `pause_vram.py` palette dump; red and yellow also
confirm bit 15 = save and bit 14 = warp). Index 12 can take the crossing colour by a data edit of that palette.
Indices 12-15 are unused by the map screen: VERIFIED by the verifier on a fully explored map (all explored bits set):
the framebuffer draws only indices 0, 1, 2, 3, 9 and 11 (11 is the percentage text), and palette RAM and VRAM did not
change over 64 frames of the open map (the position blink is a brightness effect, not a palette change). The drawer's
only fill colours in the decomp are 2, 3, 4, 9 and wall colours 1 and 5 (`sub_08010D60`, `sub_08010C4C`); colour 4 (castle
map items) was not exercised in the emulator. About 20 Thumb instructions and 32 bytes of seed data (INFERRED). The
drawer's second pass only covers rows 0-34 of the 40-row table (VERIFIED, decomp); the transition rooms lie in
rows 7-31 (`world_map.py` output), so the hook reaches them. Rejected: setting bit 14 or 15 in the cell table (data only, but the cell then reads as a warp or save
room, and the area-name popup and other code test those bits).

A split transition room (one side to the castle, one side to the station) is still one cell. Colour it as a
crossing whenever either side leads out of the castle.

## 2. The world-graph page

### What it shows

- **Nodes:** 11 castle areas in vanilla sector order (Castle Corridor, Chapel, Study, Dance Hall, Inner Quarters,
  Floating Garden, Clock Tower, Underground Reservoir, The Arena, Top Floor, Forbidden Area) and 7 station areas
  (Main Deck, Sectors 1-6). The Underground Cemetery is filed under the Reservoir (its rooms are sector 7, `jbx.md`).
  Chaotic Realm is not a node: it has no transition room.
- **Links:** every boundary of the seed, at most 33: the seed's links plus the vanilla boundaries the seed left
  alone. For the demo seed (`crossings/links-world.json`) the script finds **33 links: 27 seed links** (26 castle to
  station, 1 castle to castle) **and 6 untouched vanilla ones** (the 2 Forbidden Area rooms, the Restricted Lab
  elevator and 3 one-block passages, all excluded) (VERIFIED, `world_map.py` through `tools/world_links.py`).
- **Discovered:** a seed link is hidden until the hero first passes it, from either side (gameplay-loops 3); the
  start link is known from the first frame; a seed may set all bits at start (the race mode's "links known at
  start"). Untouched vanilla links are always shown (they are on the native map anyway).

### Why a matrix

A node-and-line drawing needs diagonal and crossing line tiles; with 33 links between 18 nodes the number of
distinct tiles has no fixed bound and the generator would need a layout solver. A matrix has fixed tiles, one cell
per pair of areas, and is read the way the player asks the question ("where does the Clock Tower lead?": read its
row).

### Layout in 240 x 160 (30 x 20 tiles)

| Tiles (rows) | Content |
|---|---|
| 0 | "WORLD LINKS" and a counter "15/33" (links known) |
| 1 | a rule |
| 2 | column heads MD S1 S2 S3 S4 S5 S6 IN, 3 tiles per column from tile column 4 |
| 3-13 | 11 castle rows, head CC CH ST DH IQ FG CT UR AR TF FA in tile columns 1-2 |
| 14 | the "IN" row: links between two station areas |
| 15-19 | a framed box: line 1 the two areas of the cursor's cell, lines 2-3 its first two links |

A cell is 3 tiles wide: 1 to 3 pips, a "+" when a cell holds more than 3 (the demo seed has one cell with 4). Pips:
gold diamond = crossed, grey ring = not yet crossed, slate square = vanilla link, red cross = excluded vanilla link.
A castle-to-castle link shows a pip in the IN column of both its rows; a station-to-station link in the IN row of both
its columns. The hero's current area has its head in yellow. The cursor (one sprite) moves cell by cell with the
D-pad; an undiscovered link reads "? NOT YET CROSSED". The box can carry a Fusion lock colour later
("S4 R44 TUBE GREEN", gameplay-loops 3), one more field per link.

Mock-ups (made by the script from its own tiles): `build/world-map/page-mock-x3.png` (9 of 27 seed links crossed,
hero in the Castle Corridor) and `build/world-map/page-mock-start.png` (none crossed).

### Tiles and palette (VERIFIED by the script, `build/world-map/stats.json`)

- 57 tiles defined (43 used by the demo page): a blank, a 5x7 font of 43 glyphs, 4 pips, a grid dot, a "+", a link
  arrow and 6 frame pieces. 1,824 bytes at 4bpp. Drawn in this repository; no game graphics.
- 4 BG palette rows of 16 colours (Aria: rows 8-11, empty while the map is open; Fusion: rows 7-10, saved and
  restored; section 3): each row has the same 7 fixed colours (background, frame, grid dot, four pip
  colours) and differs only in the text colour (white, castle rose, station teal, highlight yellow). So the same
  text tiles print in 4 colours by palette row alone.
- 1 OBJ palette row and one 32x16 sprite (8 tiles) for the cursor.
- Tilemap: 32 x 20 entries, 1,280 bytes.

### One drawing for both pause screens

The generator writes per seed, into the kernel's ROM region: the page tilemap with every link in its "not crossed"
state, a link table (for each link: its bit and the one to three tilemap cells to change once crossed), the tileset
and the palette. A kernel routine, Thumb, engine-neutral (INFERRED about 150 instructions):

```
wm_draw(screen_block, tile_dst, tile_index_base, pal_row_base, cursor)
  copy tiles and palette rows; copy the tilemap, adding tile_index_base and pal_row_base;
  read the discovered bits; for each crossed link write the gold pip into its cells;
  write the cursor sprite and the info box for the cursor's cell
wm_input(keys) -> moves the cursor, redraws the box; returns "close" on the page key or B
```

Each engine's hook only says where its free screen block, tiles and palette rows are, and saves and restores what it
borrows. Both run the same code from the same ROM, so the page looks the same in both worlds.

### Where the discovered bits live

- **In the adventure file's shared block** (layout.json `save`: the kernel's reserved rows "shared block file N
  committed" and "live", 0x400 bytes each). 5 bytes for 33 links; reserve 8 (64 links).
- **Only the kernel writes them**, at a crossing: it knows which link it is carrying out, sets that link's bit in the
  live shared block when it writes the live copies, and the next commit copies it with the rest (INFERRED from
  `m1-shared-save.md`'s live and committed rows). A death and reload then forgets a link crossed since the last save,
  like every other progress (consistent; a question for the lead if they want links remembered across deaths).
- **The page reads them straight from SRAM** (8 byte reads at page open), so neither engine needs a RAM copy or a
  write path (INFERRED).
- **A link that stays inside one world** (the demo's Inner Quarters to Top Floor) passes no crossing, so no kernel
  code runs. Its state is derived at draw time from the native explored bit of its transition-room or connector cell
  (Aria B words; Fusion `gVisitedMinimapTiles`). INFERRED.
- **Current area:** Fusion `gCurrentArea` (0-6). Aria: bits 6-9 of the cell word under the hero's map position
  (`0x0200008C`), which is the room's sector (VERIFIED for the 16 transition rooms; INFERRED for the rest); the
  Cemetery reads as sector 7, the Reservoir, which is the node we want.

## 3. Reaching the page with the least code

### Aria (map screen, MenuState 4)

The map screen's run state (`0x02000065` = 2) closes on B or SELECT and reads no other key (VERIFIED,
`sub_080110E4`). Substate 6 already exists as "fade out, redraw the map, go back to fade-in" (VERIFIED, same
function).

Hook state 2: on **L or R**, start the same brightness fade and go to a new substate that calls `wm_draw` into the
BG0 framebuffer (the page's tilemap goes to `0x0600E000`, its 57 tiles over tiles 0-56; palette rows 8-11), then
fades in. On L, R or B in the page, go to substate 6: it fades out and redraws the map with
`sub_08010D60`, which repaints the borrowed tiles (VERIFIED in the decomp: it rewrites the whole 32x20 screen block
and clears `0x06000000`-`0x06005FFF` before drawing). INFERRED: about 40 instructions in the engine hook, plus the
kernel routine. Details the hook must handle (verifier, from the decomp): the map sets BG0 mosaic and a horizontal
offset of 2, so the page must reset both; the page substate must not call `sub_08010FF4` (the position blink drives
window 1 and BLDY every frame); OBJ is off on the map (DISPCNT 0x4100), so the cursor sprite needs OBJ switched on and
OBJ tiles and an OBJ palette row that were not measured here.

L and R on the open map change nothing: VERIFIED twice, in the decomp (substate 2 tests only B and SELECT) and in the
emulator (pressing L, then R, leaves MenuState 4 / substate 2 and VRAM byte-identical, `verify_probe.py`).

Measured with the map screen open (VERIFIED, `pause_vram.py`, one emulator session from
`build/soma-in-fusion/aria-control.state`, MenuState 4, substate 2): only BG0 is on (DISPCNT 0x4100, BG0 and
window 1), char base `0x06000000`; BG palette rows 8-12 are empty, so the page's 4 rows (8-11) need no save and
restore. The map's own tiles need no save either, because substate 6 repaints them.

### Fusion (pause screen)

The pause screen is a state machine in `PauseScreenCallCurrentHandler` (`PAUSE_SCREEN_DATA.unk_28.unk_0`): 0 map,
R opens the status screen (6 appear, 1 run, 7 disappear), L opens the sleep menu (11, 5, 12) (VERIFIED, ref/mf
`pause_screen.c`, `pause_screen_map.c`). SELECT on the map only toggles the in-game time and tank view, and only
when `unk_274` is not 0 (after the game was beaten) (VERIFIED, `PauseScreenMapHandler`).

Measured with the pause map open and with the status screen open (VERIFIED, `pause_vram.py`, one emulator session
from `build/soma-in-fusion/fusion-try.state`, results in `build/world-map/vram/pause_vram.json`): both pages use the
same registers. BG1 (screen `0x0600C800`) and BG2 (screen `0x0600D000`) hold the frame and the status screen, char
base `0x06000000`; BG3 is the map (64x64 screen at `0x0600E000`, tiles at `0x06008000`); BG0 is off (screen
`0x0600C000`, not empty). All-zero VRAM: `0x06006000`-`0x06006FFF` (128 tiles of char base 0) and
`0x0600B800`-`0x0600BFFF`. BG palette row 7 is the only empty row.

Re-measured by the verifier (`verify_probe.py`, 64 frames with the map open): both free VRAM ranges stay zero and no
entry of the BG1-BG3 tilemaps points into them; palette rows 1 and 2 animate, rows 7-10 do not; BG tilemaps on screen
use palette rows 0, 1, 3, 6, 8, 11 and 12, so row 8 is in use and must be restored (as planned). Not in the plan above
and needed: **all 16 OBJ palette rows are in use**, so the cursor must borrow and restore an OBJ row too; OBJ VRAM has
no free 1 KiB block, only six all-zero 256-byte (8-tile) blocks, which is just enough for a 32x16 cursor if the
OBJ mapping lets 8 consecutive tiles form it (ASSUMED); and windows 0 and 1 are on (DISPCNT 0x7E00, WININ 0x3D3F,
WINOUT 0x0035, BG0 enabled in all of them), so the hook should save and restore the window registers as well.

Add three states (13 appear, 14 run, 15 disappear) shaped like 6, 1 and 7, entered by **SELECT** from state 0. When
the time view is available, SELECT cycles map, time view, world page, map. The page puts its 57 tiles at
`0x06006000` (tiles 0x300-0x338 of char base 0, free), saves BG0's 2 KiB screen block and BG palette rows 7-10
(128 bytes) to a buffer, draws into BG0, shows only BG0 and the cursor sprite, and restores all of it on the way
out (INFERRED). About 60 instructions in the Fusion hook, mostly the state glue (INFERRED). What BG0's screen block
holds is not known; saving it makes that question moot.

**SELECT under the MARS base.** MARS's `src/qol/cross-sector-maps.s` (always included by `src/main.s`) replaces the
vanilla time-view call at `0x08075720` with `CycleSectorMaps`, so on the MARS base SELECT on the pause map always
cycles through the sector maps, beaten game or not (VERIFIED: MARS source, and the vanilla SELECT test at
`0x08075710`-`0x08075728` read by disassembly of the user's ROM). On vanilla, pressing SELECT on the pause map before
the game is beaten changes no VRAM (VERIFIED, emulator). So on the MARS base the page must either be one more step of
MARS's sector cycle (a change to MARS's routine, which the project patches rather than forks: a question for the
lead) or move to another key. A, L, R, B, START and the D-pad are all taken on the map (VERIFIED, ref/mf), so there
is no free key on the MARS pause map; the cycle is the cheaper route (INFERRED).

## 4. The arrival banner

| Game | Where the text comes from | What happens at an arrival from the other world |
|---|---|---|
| Fusion | `LocationTextCheckLoad` picks a location id (26 ids, `LT_MAIN_DECK` .. `LT_MAIN_BOILER_CONTROL_ROOM`) from the area and room, only when `gDisplayLocationName` is set, which is bit 6 of the arrival door's type (`room.c`). The string comes from `sLocationTextPointers[language][id]` (the first language's table at `0x0879C680`; which language is first is ASSUMED) and is drawn into a banner sprite | Set bit 6 (0x40) on each arrival door the generator promotes; the banner then names the sector the hero walks into. Data only |
| Aria | `sub_0800FCB8` returns the area to name, or -1 in a transition, save or warp room; `sub_0800FE98` draws one of 13 names per language (tables `0x084F0FB8`, `0x084F0FEC`, `0x084F1020`). It fires on a change of area; text over 104 px breaks the box | The hero arrives in a transition room (no banner there) and the banner fires on the next room, naming the castle area. The "previous area" must be invalid after an engine handoff so it fires; that variable is not found yet (world-interleave S5) |

Sources: ref/mf `location_text.c`, `text.c`, `room.c` (VERIFIED); diamondsoul `jbx.md` and `aos-kb.md` for Aria
(VERIFIED there by disassembly; not re-measured here).

**Recommendation.** The arrival banner names the area the hero walks into, in that world's own banner, as today:
"Sector 4 (AQA)" when Soma walks out of the Dance Hall into the station, "Dance Hall" when Samus walks out of the
station into the castle. That is the one-world reading: an area name, nothing that says "other game". No game ever
needs to show the other world's names in its own banner, so no new strings and no font work are needed in either
engine.

The other world's names appear where the player plans: on the world page; on the **Fusion pause map's room line**
(under the MARS base, its room-name feature reads a per-area, per-room string table, `room-name-display.s`; the seed
names a crossing room "To Dance Hall", data only); and, if the lead wants it, as a one-line banner during the
crossing fade ("SRX tube to Dance Hall", gameplay-loops 3), drawn by the kernel from the page's own font and link
labels. That fade banner must stay inside the one-second fade.

## 5. The data format the page reads

The script writes `build/world-map/page.json` (format `aof-world-page/1`) from a links file:

```
nodes:  [{id, world: castle|station, name, short (<= 13 chars), code (2 chars)}]      18 entries, fixed order
links:  [{bit, kind: seed|native, excluded,
          a: {node, end, label}, b: {node, end, label}}]                              <= 33, castle end first
matrix: {cols: [MD..S6, IN], rows: [CC..FA, IN], cells: [{bit, cells: [[row, col], ...]}]}
discovered_bytes: 5
```

`end` is the boundary end's key from `tools/world_links.py` (Fusion `fusion/area/room/door`, Aria
`aria/room/side`); `label` is at most 13 characters ("T00-34 EAST", "S4 R44 TUBE"). The bit number is the link's
index and is the bit the kernel sets. The ROM form the generator should emit from it, per seed: the tilemap (1,280
bytes), the link table (33 x 8 bytes: bit, three tilemap cell offsets, two label indices), the label strings, the
tileset (1,824 bytes) and the palette (160 bytes): about 4 KiB per seed, in the kernel region (INFERRED).

## What was run, and what was not

- Ran: `python3 tools/spikes/world-map/world_map.py` (reads `crossings/links-world.json`, the connector inventory and
  the Aria cell table from the user's ROM; writes `build/world-map/`). Looked at the mock-up image.
- Ran: `python3 tools/spikes/world-map/pause_vram.py both`: one short emulator session per game from existing save
  states (Aria map screen; Fusion pause map, then R for the status screen), dumping BG registers, BG palette RAM and
  VRAM to `build/world-map/vram/`. Both reached the intended screen (screenshots there).
- Not run: no hook, no page in either game. Unchecked: a free Fusion minimap tile slot, what BG0's screen block holds in Fusion's pause screen, and the language order of
  Fusion's location-text tables.

## Open points for the lead

1. Are crossed links remembered across a death, or lost with the unsaved progress (as written above)?
2. Is a one-line text banner during the crossing fade wanted, or only the native arrival banner?

## What to build first

1. List the tile indices `sMinimapData` uses per area to find a free Fusion minimap tile slot. (The Aria full-map
   palette check is done, see "Independent verification".)
2. Turn `world_map.py`'s matrix into the ROM form (tilemap, link table, labels, tileset, palette) as a promoted tool,
   `tools/world_page.py`, generating from the seed's links file.
3. Write the kernel routine `wm_draw` / `wm_input` in Thumb under `src/kernel/`, and a test image that calls it at
   boot into a blank screen; compare a screenshot with `page-mock.png`.
4. Aria hook: L/R in map-screen substate 2 opens the page, back through substate 6. Check it in the emulator.
5. Fusion hook: states 13-15 on SELECT from the pause map; on the MARS base, as one step of MARS's sector-map cycle
   (lead to decide). Check it in the emulator, on vanilla and the MARS base.
6. Kernel: set the link's bit in the live shared block at each crossing; reserve 8 bytes for it in layout.json's
   shared-block description.
7. Native map marks: the Aria crossing-cell colour hook and the Fusion crossing minimap tile from the generator.
8. Set bit 6 on promoted Fusion arrival doors and find Aria's "previous area" variable so both arrival banners fire
   after an engine handoff.

## Independent verification

Done by a second agent after the author finished (2026-11-11). Script: `tools/spikes/world-map/verify_probe.py`
(one short emulator session per game from the same save states), outputs in `build/verify-world-map/`.

Re-measured and confirmed:
- `world_map.py` re-run: `stats.json` byte-identical (33 links, 27 seed, 6 vanilla, 57 tiles, 1,824 bytes).
- Aria cell table, counted by the verifier's own reader of the ROM: 8 cells with bit 14, 18 with bit 15, 883 non-empty.
- Aria palette indices 12-15: unused on a **fully explored** map and constant over 64 frames (was INFERRED from a
  near-empty map; now VERIFIED). Palette rows 8-11 stay empty on the full map; the screen block uses row 0 only.
- Aria explored-bit addresses: writing them full draws the whole map.
- Aria L and R on the open map: no effect (decomp and emulator).
- Fusion: free VRAM ranges stay zero over 64 frames and no tilemap entry uses them; row 7 the only empty BG row.
- Fusion vanilla SELECT: only the time view, gated on a beaten game (decomp and ROM disassembly); no effect in the
  emulator on an unbeaten save.

Changed in this document:
- Summary and section 3: under the MARS base SELECT is already taken (MARS's sector-map cycle). The original text
  said SELECT was used only for the time view; that is true of vanilla only.
- Section 1: the 12-15 claim upgraded to VERIFIED; the explored-bit row re-measured; the drawer's 35-row limit noted.
- Section 3: the hook details the original left out (BG0 mosaic and offset, the blink, OBJ off in Aria; all OBJ
  palette rows in use, little free OBJ VRAM and the window registers in Fusion; which Fusion palette rows animate).

Still unproven: colour 4 (castle-map items) on the Aria map, not exercised; the Aria cursor's OBJ tiles and palette;
whether Fusion's free OBJ blocks fit the cursor; the MARS pause map (its VRAM and palette were not dumped; only the
vanilla pause map was measured); any other substate of either pause screen than the open map; everything about the
page itself (no hook was built).
