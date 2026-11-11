# World page: the ROM form and the host renderer

Written during the one-hour push of 2026-11-11. This is the data side of the shared world-links page described in
`port-world-map.md` section 2. No game code and no kernel code was written; nothing ran in the emulator.

Tool: `tools/world_page.py` (generator, decoder, the kernel's drawing steps in Python, PNG renderer). Tests:
`tools/tests/test_world_page.py` (14 tests, synthetic links, no ROMs). Renders: `tools/spikes/world-page/render_all.sh`,
outputs in `build/world-page/` (git-ignored). Tags: **VERIFIED** (run here, how is said), **INFERRED**, **ASSUMED**.

```sh
python3 tools/world_page.py build [LINKS_FILE] --out build/world-page --name world_page   # .bin, .h, .json
python3 tools/world_page.py render [LINKS_FILE] --discovered 9 --here 0 --cursor 3,4 --scale 3
python3 -m unittest tests.test_world_page        # from tools/
```

`LINKS_FILE` is any file `tools/world_links.py` accepts (default `crossings/links-world.json`). Page links come out
the same way as in the spike `tools/spikes/world-map/world_map.py`: one page link per coupled pair of the seed, plus
each vanilla boundary the seed left alone, castle end first.

## Result

- The bridged world gives a **5,224-byte** blob: 33 links (27 seed, 6 vanilla), 57 tiles, 87 strings, one cell with
  more than 3 links (VERIFIED, `world_page.py build`). The generated C header compiles with the project's
  arm-none-eabi-gcc 14.3 (`-mthumb -mcpu=arm7tdmi -Wall`, no warnings, 5,232 bytes of `.text`) (VERIFIED).
- Output is deterministic: two runs of `render_all.sh` gave the same MD5 for all four blobs (VERIFIED).
- 14 unit tests pass, including every link count in one cell from 0 to 64 (VERIFIED, `python3 -m unittest
  tests.test_world_page` from `tools/`). Not added to `make test-unit` (the Makefile is not mine to edit).
- Renders looked at (VERIFIED, read the PNGs): `bridged-9.png` (9 of 27 crossed, hero in the Castle Corridor, cursor
  on Dance Hall x S4: line 1 the two areas, line 2 a crossed link `T03-23 EAST <-> S4 R23 TUBE`, line 3 `? NOT
  CROSSED`), `bridged-none.png`, `bridged-all.png` (33/33, cursor on IN x MD shows two station-station ducts),
  `seed7-half.png`, `seed42-half.png`, `seed1234-half.png` (13 seed links crossed, hero in S4: its head in yellow).
  Seed 1234 makes 26 pairs, not 27, so two vanilla castle links show as slate squares in the IN column; seed 42's
  cursor sits on an empty cell, and the box shows only the area line. All match the spike mock-up's look.

## The ROM form (format `AOFW` version 1, little-endian, every section 4-byte aligned)

| Offset | Size | Content |
|---|---|---|
| 0 | 4 | `AOFW` |
| 4 | 4 | version, link count, string count, tile count (u8 each) |
| 8 | 16 | 8 x u16: offsets of tiles, BG palette, tilemap, links, strings, cursor tiles, OBJ palette, total size |
| 24 | 16 | geometry (u8): first link column 4, first castle row 3, cell width 3, IN row 11, IN column 7, counter x 22, counter y 0, box y 16, arrow x 14, right text x 16, gold pip tile, arrow tile, tile of "0", number of always-known links, 11 castle rows, 7 station columns |
| 40 | 8 | zero |
| 48 | 1,824 | 57 tiles, 4bpp: tile 0 blank, tiles 1-43 the font (` A-Z 0-9 - ? / . : ( )`; a character's tile index is its position in that string), then 13 symbols |
| | 128 | 4 BG palette rows (BGR555): 7 shared colours, colour 1 = text (white, castle rose, station teal, highlight yellow) |
| | 1,280 | tilemap, 32 x 20 u16: tile index in bits 0-9, palette row 0-3 in bits 12-15, both **relative** (the kernel adds its bases). Every seed link is drawn as a grey ring ("not crossed"); the counter reads `--/NN` |
| | 8 per link | link records |
| | 16 per string | strings: 15 tile indices (0 = blank) then the palette row to print with. 0-17 node names, 18 `STATION`, 19 `CASTLE`, 20 `? NOT CROSSED`, then each distinct end label |
| | 256 | cursor: one 32x16 OBJ, 8 tiles in 1D order, a 26x10 outline |
| | 32 | 1 OBJ palette row (colour 1 white) |

**Link record (8 bytes)**: `flags, dbit, string_a, string_b, pos0 (u16), pos1 (u16)`.
- `flags` bits 0-1: 0 seed link, 1 vanilla link (square), 2 excluded vanilla link (cross); bit 2: the link stays
  inside one world (IN row or column).
- `dbit`: the discovered-bit number (0-63), `0xFF` for vanilla links (always known).
- `pos0`, `pos1`: the tilemap index (0-639) of the link's pip in each cell it shows in; `0xFFFF` = no second cell;
  bit 15 set = the link is held under the cell's `+` and has no pip (the index then points at the cell's first tile).

**Why this record and not the one `port-world-map.md` proposed** ("bit, three tilemap cell offsets, two label indices"):
a link shows in at most two cells (two only for an IN link), so a third offset is never used; the record stores the
pip's own tilemap index, so the kernel needs no slot arithmetic to draw gold pips; and the info box finds a cell's
links by testing whether `pos & 0x3FF` falls in the cell's three tiles, so no separate cell-to-link index is needed.
The discovered bit is stored explicitly so a seed can number bits independently of record order (INFERRED: useful if
the kernel's link ids differ from page order). Area nodes are not stored per link: the box's first line comes from
the cursor's row and column.

**Limits**: 64 links (8 discovered bytes, as `port-world-map.md` reserves), 255 strings, 15 characters per string
(13 shown per end label). The generator refuses more (VERIFIED by tests). Per cell any count up to 64 works: 1 pip in
the middle slot, 2-3 pips from the left, more than 3: two pips and a `+`.

## What the kernel routine must do (`wm_draw`)

`world_page.py`'s `wm_draw` runs exactly these steps on a copy of the tilemap; the renderer then draws BG and OBJ
from the blob bytes alone. A Thumb `wm_draw` should produce the same screen block.

1. Copy the 57 tiles to the engine's tile slot (`tile_dst`), the 4 BG palette rows to `pal_row_base`, the cursor's
   8 tiles and the OBJ row to the engine's OBJ slots.
2. Copy the 640 tilemap entries into the screen block, adding `tile_index_base` to bits 0-9 and `pal_row_base << 12`
   to each entry. Entries 640-1023 of the 32x32 block: blank.
3. Read the 8 discovered bytes (from SRAM's shared block). For each link record: it is known if `dbit == 0xFF` or the
   bit is set. Count known links. For a known seed link (`flags & 3 == 0`), write the gold pip tile at `pos0` and
   `pos1` unless the position is `0xFFFF` or has bit 15 set.
4. Write the count as two digits (space for a leading zero) at counter x, y.
5. If the hero's current area is a node, set the palette row of its two head tiles to the highlight row (castle row
   heads at tile column 1-2 of row 3 + node; station heads at row 2, column 4 + 3j + 1).
6. Info box for cursor (row, col): line 1 string `row` (or 18 for the IN row), the arrow, string `11 + col` (or 19 for
   the IN column). Lines 2-3: the first two records, in record order, whose `pos0` or `pos1` (masked `0x3FF`) falls in
   the cell's three tiles; a known one prints `string_a`, the arrow, `string_b`; an unknown one prints string 20.
   Strings print their non-zero bytes only, with the row in their byte 15.
7. Place the cursor OBJ at pixel (8 x (4 + 3 col) - 1, 8 x (3 + row) - 1), size 32x16, 4bpp.

`wm_input` then moves (row, col) inside 12 x 8 (skipping nothing; the IN x IN cell is empty) and repeats steps 6-7,
restoring the box lines from the base tilemap first (rows 16-18, tiles 1-28).

## Open points and limits

- **Inside-one-world links** (flag bit 2) get a discovered bit, but no crossing sets it (`port-world-map.md`: derived
  from a native explored bit). The ROM form does not yet say which native bit; one more table (engine, area or room,
  cell) is needed before such a link can turn gold. Today such a link stays a grey ring unless something sets its bit.
- **Backdrop**: the renderer paints palette entry 0 of the page's row 0. On the GBA the backdrop is BG palette entry
  0 of row 0 of palette RAM, which the page does not own when `pal_row_base` is not 0 (Aria rows 8-11, Fusion 7-10).
  The engine hook must set that colour or accept its own (INFERRED).
- The `+` tile uses colour 1, so it prints in the cell's palette row (row 0, white).
- Not done: no Thumb `wm_draw`, no comparison against a GBA screenshot; the renderer's GBA fidelity is by
  construction (4bpp decode, BGR555 `<< 3`, index 0 transparent, OBJ over BG), not measured. No ROM bytes are read or
  written by the tool.
