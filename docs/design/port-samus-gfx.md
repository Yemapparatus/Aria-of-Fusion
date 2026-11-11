# Port: drawing Samus in Aria

Status: prototype works for standing and running, in two quiet rooms. One-hour push, 2026-11-11. Everything below
ran in mGBA 0.10.5 with its HLE BIOS (the tracer, `tools/sram_trace.py`); nothing ran on hardware.

Inputs: `feasibility-samus-in-aria.md` 3.3 and `review-samus-in-aria.md` (C4-C6, R3), `feasibility-character-swap.md`
and `review-character-swap.md` (M1, slot contention), the mf decomp (`src/samus.c`, `src/in_game.c`,
`include/structs/samus.h`, `src/data/samus/`), the diamondsoul knowledge base (Aria entity fields), cvaos `main.c`.

## 1. Result in one paragraph

A test unit (`src/kernel/testhooks/samus-gfx/`) runs once a frame in Aria. It reads Samus's animation frame, tiles,
OAM frame and default palette **from the Fusion half of the image at run time**, puts the tiles in Aria OBJ slots B+F,
the palette in OBJ rows 2 and 3, hides Soma, and writes her OAM at Soma's screen position. Screenshots show Samus
standing (both facings) and running (10-frame cycle, arm cannon following), in the Fusion suit colours, in front of
Aria's backgrounds and behind the same foreground BG pieces that cover Soma. She stays correct through an ordinary
Aria door into the next room, and the door's black frames hide her as they hide everything. Cost: 14-15 scanlines
of the VBlank period per frame with a plain C copy loop. No ROM bytes are in any file: the unit names Fusion addresses
in `symbols.txt` and reads the data when it runs.

## 2. Facts

### 2.1 Samus in Fusion

| Fact | Value | Tag |
|---|---|---|
| Animation entry | `SamusAnimData` {pTopGfx, pBottomGfx, pOam, timer}, 16 bytes; arrays end with timer 0. Tables `sSamusAnimPointers_<pose>[acd][dir]`, dir 0 right, 1 left (Standing 0x0828D4C4, Running 0x0828D53C) | VERIFIED: mf `samus.h`, `samus_graphics.c`; the tables read from the Fusion USA ROM give pointers into 0x082B.... and the entries end where mf says (standing 3 frames, running 10) |
| Arm cannon entry | `ArmCannonAnimData` {pOffset, pOam}, indexed by the same animation frame (Standing 0x0828DAE4, Running 0x0828DB5C). Gfx: `sArmCannonGfxPointers_Default_{Right,Left}_{Top,Bottom}[acd]` 0x0828F93C/54/6C/84, 0xC0 bytes each | VERIFIED (mf `SamusUpdateGraphics`; ROM tables) |
| Storage | **Uncompressed 4bpp.** A gfx block is 2 count bytes (tiles in the upper and lower 8-px strip) then the tiles | VERIFIED (mf; the rendered result is clean) |
| Per-frame upload | `TransferSamusGraphics` (mf `in_game.c`): DMA3 of 6 strips to OBJ tiles 0 / 32 (body), 20 / 52 (legs), 64 / 96 (arm cannon); palette `gSamusPalette` (0x03004D28) to OBJ row 0, length 1-2 rows | VERIFIED (source) |
| Tiles per frame | Standing: body 3+2, legs 5+3, cannon 6+6 = 25 tiles (800 B). Running: body 3+2, legs 4-6 + 2-4, cannon 12: 25-29 tiles. Window maximum 32x4 tiles (4 KiB) | VERIFIED (counts read from ROM for standing and running); maximum INFERRED from the strip layout |
| OAM frame | u16 count, then 3 u16 per entry (attr0-2) with y/x relative to her feet; tiles 0-127, palette 0 (body) or 1 (arm cannon). Arm-cannon frame's first u16 = count \| 0x2000 (drawn before the body) or 0x1000 (after) | VERIFIED (mf `SamusDraw`; ROM: standing = 5 body entries, cannon 0x2003) |
| OAM build | `SamusDraw`: x = pixel x - BG1 x, y = pixel y - BG1 y + 2; y added mod 256, x mod 512; priority forced to 2 (1 when `gSamusOnTopOfBackgrounds`, 0 when dying); start slot capped at 106 | VERIFIED (source) |
| Palette rows | Samus rows 0-1 (default: `sSamusPal_Default_Row0_Fusion` 0x0828DD7C, `sSamusPal_Default_Row1` 0x0828DE1C); beams row 2; mode 2D OBJ mapping | VERIFIED (source; review C5 for 2D) |

### 2.2 Soma and Aria's OBJ budget

| Fact | Value | Tag |
|---|---|---|
| Soma's OAM | 2 entries 64x32, tiles 0x390 and 0x398 (slot F), palette 0, **priority 2**, at OAM indices 3-4 | VERIFIED here in 03-23 (the study's "priority 1" is wrong for this room) |
| Player position | slot 0 at 0x020004E4: screen pixel x +0x42, y +0x46 (feet); +0x58 draw flags (0x20 hidden, 0x40 facing left) | VERIFIED: Fusion frames placed at (x, y+2) stand on the floor; flag 0x20 removes Soma's OAM entries |
| Slot table 0x02012FF0 | 16 x 8 bytes: byte 0 in use, byte 1 group size (1, 2 or 4 slots), bytes 4-5 tile base | byte 0 and the bases VERIFIED (read); the meaning of bytes 1-2 INFERRED from the values 01 04 01 / 01 02 01 / 01 01 01 |
| Slots in use | 03-23: 0-3 (one 4-group) and F (Soma). 03-13 (vanilla, probe off): 0-3, 4-7, 8, 9, A+B (a 2-group), F; free C, D, E | VERIFIED (`slots_vanilla.py`) |
| OBJ palette rows used | 03-23: 0, 4, 6, 7, 8, 9, 14. Rows 2, 3, 5 hold one colour | VERIFIED in 03-23 only |
| Frame order | AgbMain: SoftResetCheck, input, `GameModeUpdate`, sprite build, VBlank wait, register / DMA-queue / OAM transfers, loop. The hook in SoftResetCheck runs at VCOUNT 166-169, inside VBlank, after Aria's transfers | VERIFIED (cvaos `main.c`; VCOUNT measured) |

## 3. Design

1. **Tiles: slots B and F**, as the study said. Fusion's 32x4 window maps onto rows 28-31 with a constant tile
   offset of 0x380. No re-tiling and no change to Fusion's frames. F is Soma's slot, so while Samus is the hero F
   is hers; B must be **reserved at every room load while Samus may be the hero** (the "union" remedy, review M1
   A2). In 03-13 the room wants a 2-slot group; with B taken it went to C+D and drew correctly (VERIFIED, section 4),
   so that room fits. Whether every room fits with one slot fewer is not measured (the boss rooms with 4-groups are
   the risk).
2. **Upload in VBlank through Aria's own path.** Use Aria's DMA queue (`DmaQueue_Process`) or a hook right after it,
   with DMA3, not a CPU loop. Data come straight from Fusion's ROM addresses (the image keeps Fusion at
   0x08000000), so there is no extraction step; with the MARS base the addresses must be checked against MARS's
   symbol file (ASSUMED unchanged).
3. **Palette: Samus row 0 -> Aria row 0 (Soma's) or row 2, row 1 -> row 3, beams -> row 5.** The prototype used 2
   and 3 so Soma's row is untouched. Final choice depends on which rows Aria's effects claim (open, section 5).
4. **OAM through Aria's sprite pass, not over it.** The prototype writes hardware OAM after Aria's transfer, at the
   high indices (119-127), so any Aria sprite of the same priority is drawn over her. The real port should emit her
   entries into Aria's shadow OAM (0x03000C58) at the player's place in the order, from her draw function in slot 0
   (`SamusAriaDraw` in the study), so she sorts like Soma.
5. **Soma** is not hidden in the real port: slot 0 *is* Samus (study 3.2), so Soma's create, graphics and DMA never
   run. The 0x20 flag is a prototype shortcut only.

## 4. Prototype

Files: `src/kernel/testhooks/samus-gfx/` (unit `samus-gfx`, test only, region `test_hooks`; one patch, a long jump at
Aria `SoftResetCheck` 0x08000950, guard as `front-probe`, so it cannot be combined with `front-probe` or
`save-probe`), `tools/spikes/samus-gfx/run.py`, `slots_vanilla.py`, `zoom.py`. Outputs in `build/samus-gfx/`.

Control: mailbox 0x03007FE0: [0] = 'S' on, [1] pose (0 stand, 1 run), [2] OBJ priority (0 = 2). Results [4..13]:
entries written, first OAM index, VCOUNT in and out, frame, facing, x, y. The unit has no RAM of its own (units have
no .bss), so animation state lives in mailbox bytes [3], [14], [15].

Run (about 15 s each, one tracer session):

```sh
python3 tools/spikes/samus-gfx/run.py           # builds build/samus-gfx/img (--units aria, cold boot into 03-23)
python3 tools/spikes/samus-gfx/slots_vanilla.py # control: the same walk with the probe off
```

What was seen (I looked at each screenshot):

| Shot | What it shows | Tag |
|---|---|---|
| `01-soma.png` | Soma at the arrival point of 03-23 | VERIFIED |
| `02-samus-stand-right.png`, `03-samus-stand-left.png`, `03-stand-left-zoom.png` | Samus standing, both facings, Fusion-suit colours (blue/cyan body, yellow trim, green visor, grey cannon, the same palette family as the morph ball in `build/verify-mars-open/zoom.png`), feet on the walkway, no Soma | VERIFIED by eye |
| `05-run-zoom.png` | 6 consecutive running frames while Soma walks left: legs animate, arm cannon stays attached, no torn or stale tiles | VERIFIED by eye |
| `06-door-*.png`, `07-next-room.png`, `07-zoom.png`, `08-pause.png` | After the door into 03-13 she is drawn at the arrival point and then on the stairs next to the rail | VERIFIED by eye |
| door frames 633-645 | 13 fully black frames (0 lit pixels); no Samus pixel shows through | VERIFIED (pixel count) |
| pause menu (an earlier run, menu state 6) | the status screen with no Samus on it, although the probe still wrote 9 OAM entries | VERIFIED once; why (OBJ off or the menu's own OAM) not checked |

Cost: VCOUNT 166 at entry, 180-181 at exit: 14-15 scanlines, about 17-18k cycles, about 6 % of a frame, all
inside VBlank (VERIFIED, 8 samples). Most of it is the halfword CPU copy from ROM of about 1.2 KB of tiles and two
palette rows; DMA3 would make it a small fraction (INFERRED).

## 5. What breaks, or is not known

- **Slot contention (the review's M1), confirmed in a real room.** The probe claims B once a frame when free. In
  03-13 it got there before the room's 2-slot group, which moved to C+D. Had the room taken A+B first, Samus's
  per-frame tile writes would have overwritten that object's tiles. Reserve B at room load; do not grab it later.
- **OAM order.** Entries at indices 119-127 lose to every Aria sprite of equal priority (enemies at priority 2 would
  cover her). Soma sits at indices 3-4. Fix: emit through Aria's sprite pass (design 4).
- **Priority.** 2, as Soma here. Fusion's "on top of backgrounds" (1) and "dying" (0) cases are not mapped; Aria
  rooms whose foreground layers use other priorities are not checked.
- **Palettes.** Rows 2 and 3 were empty in 03-23; other rooms, the soul-get flash, damage flash, Aria's palette
  effects (fades by palette rather than by brightness) and Fusion's own palette animations (charging, speed booster,
  hurt flashing, suit changes) are not tested. The prototype rewrites rows 2-3 every frame, which would undo any
  Aria fade that works on palette RAM.
- **Soma's status.** Hidden with draw flag 0x20; his update, hitbox and graphics DMA into slot F still run (the
  probe's write lands after his, inside the same VBlank). Only a prototype shortcut.
- **Shown only:** standing and running, aim forward, default suit. Not shown: other poses, arm-cannon aim angles,
  the per-pose cannon gfx overrides (screw attack, saving, dying...), beams and missiles (Fusion uses OBJ rows 4-5
  and palette row 2 for them; they need their own slot, A or E), SA-X, the echo effect, menu states.
- **Hard-coded VRAM in Fusion code** (review R3: the dying animation writes 0x06010900 / 0x06010D00 directly):
  not used by this path, still owed by the full port.
- Aria's area banner animates on entry to 03-13 and looks broken in mid-animation; it is a BG effect and also
  looks like that without Samus (INFERRED, not compared frame by frame).

## 6. Next steps

1. Move the upload and OAM emission into Samus's slot-0 draw function (with `samus-slot0` / `samus-proto` work) and
   use DMA3 in VBlank.
2. Reserve slot B at room load while Samus can be the hero; measure every room for slot overflow with B and F held
   (one tracer tour, ask the lead first: it is longer than a minute).
3. Measure OBJ palette row use over all rooms and effects, then fix the row map.
4. Map Fusion's pose and aim tables fully (all `sSamusAnimPointers_*` and `sArmCannonGfxPointers_*`).
