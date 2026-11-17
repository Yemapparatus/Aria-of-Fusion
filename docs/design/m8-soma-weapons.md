# M8 lane W: the castle's weapons on the station (2026-11-17)

Lane W of round 2 (`m8-orchestration.md` 8): the castle's 28 placed weapons (`seeds/soma-pickups.json`) drawn as Aria
draws them (W1, this page's first piece), then swung as Aria swings them (W2, the next piece; section 8 is its table).
Before W1 every weapon was drawn with the Knife's graphics (`m8-soma-mode.md` 5, `m4-soma-combat.md` 7): in fact the
station drew the Knife's blade only for sword-class weapons whose graphics index was the Knife's (4) and nothing for any
other (VERIFIED, `soma_gfx.c` read before this piece).
Claims are tagged VERIFIED (measured or read this session, how said), INFERRED or ASSUMED. Addresses are vanilla.

## 1. Result

- **Every weapon is drawn on the station with its own graphics, its own palette and Aria's own drawing**, read from
  the Aria half at run time (`src/soma/weapons.c`). For the 28 placed weapons Aria's rule, written as a Python model
  (`tools/spikes/soma-weapons-draw/model.py`), equals Aria's own OAM on every frame of every swing measured: 28
  weapons standing facing left, 4 crouched, 5 facing right, 1,776 frames (`predict.py`; VERIFIED, section 4).
- **The station's pictures equal Aria's, pixel for pixel and frame by frame**, for one weapon of every kind of drawing
  (the check `soma-weapon-gfx`, section 6): Short Sword, Lance, Gungner, Cestus, Handgun, Claimh Solais and Hammer
  standing, Short Sword and Claimh Solais crouched; 44 frames each from the press; the same on the MARS demo base.
  VERIFIED, with two mutations that fail it.
- **Heavy weapons (class 1) are turned pictures.** Aria draws them through an OAM matrix; the station has no room for
  their 32 x 32 cells in its two rows of weapon tiles, so the turned picture is computed by the unit with the GBA's
  own sampling and shown as plain halves (section 5.2). VERIFIED equal to the hardware's picture of Aria's entry.
- Not built: the Handgun's flying shot and Valmanway's whip (other entities and another rule; W2), the swing classes
  (W2, section 8).

## 2. Aria's weapons as data (read in cvaos, confirmed in the castle)

**The record** (59 x 28 bytes at 0x08505D3C; cvaos `struct Unk_08023368`, `sub_08023368`): +8 class, +0xA ATK,
+0x12 graphics (an index into the pointer list 0x084F10C0), +0x13 sprite (list 0x084F117C), +0x14 the sprite's
animation, +0x15 palette (16 colours each, in the set at 0x082098B8 after its 4-byte header), +0x16 a sub-kind that
picks the swing's speed (section 8), +0x17 a strength figure, +0x18 the swing's sound. VERIFIED by reading
`sub_080221CC` (`src/code/code_080211F0.c`) and by the castle measurements below.

**Loading** (cvaos `sub_080221CC`, `sub_080224BC`, `sub_08022A54`): when a swing starts Aria makes a weapon entity
that loads the graphics into a free slot of OBJ VRAM (`sub_0803B800`), the palette into OBJ row 1 (`sub_0803C7B4`),
registers the sprite (`sub_0803B924`) and starts the record's animation (`sub_0803F2C8`). The entity's update depends
on the class through the table at 0x084F124C: classes 0, 2 and 3 `sub_080221CC`, class 1 `sub_080224BC`, class 4
`sub_08022A54`, class 5 `sub_08022DEC` (VERIFIED, the table's words read in the ROM).

**The graphics**: every weapon's is the same shape, a 4-byte header {0 raw, ?, 16 tiles wide, 4 rows} and a 16 x 4 tile
sheet, rows 0x200 bytes apart (all 59 headers read: VERIFIED). **The sprite**: {u16 frames, u16 animations, frames*,
animations*, animation pointer list*}; a frame is 16 bytes {s8 x, s8 y, u16, u8 hit boxes, u8 parts, u16, hit boxes*,
parts*}; a part is 12 bytes {s8 x, s8 y, u16, u8 tile x, u8 tile y (pixels in the sheet), u8 w, u8 h, u8 shape |
size << 4, u8 (a tile offset in one drawing mode the weapon does not use), u8 flips (bit 0 vertical, bit 1
horizontal), u8 palette mask}; an animation is {u16 count, u16 flags} then {u8 frame, u8 duration, u16}. Read in the
ROM against the OAM builder `sub_0804311C` (`asm/code/code_08040A38.s`: shape from the low nibble, size from the high
one, the part's place mirrored as 2 fx - x - w when the entity is flipped, the part's own flips XORed in) and
confirmed by the castle measurements (section 4). VERIFIED.

The relink list moves every one of these pointers into the Aria half of the combined image: the lists' words read in
`build/combined.gba` point at 0x089AA53C and on (graphics) and 0x08A2B128 and on (sprites). VERIFIED.

## 3. Aria's drawing rule

**Classes 0, 2, 3 and the gun** (`sub_080221CC`; the gun's `sub_08022A54` measured to draw its pistol the same way):
on the screen frame s after the press (s = 1 the first; Aria's OAM shows the entity of the frame before), the frame
the record's animation shows at row s - 1 (it holds its last frame), each part at the part's place from his centre,
mirrored when he faces left, 13 px lower crouched. The weapon is gone once its animation reaches its last row (row >=
total - 1: the entity deletes itself when the animation ends) or the attack state ends. Its OAM entries come before
his body's (in front of him) and use palette row 1. VERIFIED (section 4).

**Class 1, heavy** (`sub_080224BC`): one turned picture. An angle (0x10000 a turn) starts at -0x3000 and grows by 0x980
for 15 frames (record +0x16 = 0: the hammers) or by 0xCC0 for 11 (otherwise); the entity sits 25 px above his centre
(13 crouched) and 1 to 3 px forward (t / 5 + 1, or t / 4 + 1, capped at 3, t = 1 on the press frame); it is gone at
t = 26 (+0x16 = 0) or 21 (otherwise; Aria's byte table 0x080E13B8). Facing left, the angle and the offset are negated
and the matrix's first column with them. The matrix (`sub_0803E058`): pa = pd = cos, pb = sin, pc = -sin, each the
sine table's 16.16 value (`sSineTable` at 0x080E0368, found by its values) cut to 8.8 toward zero. Each part's centre
is turned by the same angle through the 16.16 matrix of `sub_0803E968` and the vector product `sub_0803EAE8`, and
the entry's screen place is that, less half the part, plus the entity's place, cut toward zero (`sub_0804342C`).
The entity's place has no fraction (its high half is written from his each frame; measured: his 147.5 px, its
144.0). VERIFIED (section 4).

## 4. Measured in the castle

`tools/spikes/soma-weapons-draw/aria_draw.py`: New as Soma, a hand-over to 03-23 (`0x8001`), the weapon put in his hands
by writing Aria's equipped-weapon byte, one swing, 48 frames of OAM, VRAM and the weapon entity; `predict.py` sets
every frame beside the model. Results (VERIFIED, runs `g1`-`g5`, `crouch`, `right`, `right2`, `right3` under
`build/soma-weapons-draw/`):

- Standing, facing left: all 28 placed weapons the same on every frame (1,344 frames), palette row 1 always the
  weapon's palette (`pal1 ok` for all 28).
- Crouched: Short Sword, Hammer, Lance, Claimh Solais the same on every frame.
- Facing right: Short Sword, Hammer, Lance, Gungner the same on every frame; Claimh Solais differs on 2 frames by 1 px
  in the model only (its entry's screen place is negative there, where Aria cuts toward zero and the model's
  relative arithmetic floors; `weapons.c` works on the screen place as Aria does). INFERRED from the numbers
  (OAM x 496 = -16).
- Two traps of the castle measurement: walking right from the arrival place of 03-23 crosses to the station (the
  spike's first swing was lost that way until it only walked left), and the first weapon written after that hand-over
  is not taken by the next swing (a warm-up swing first).

## 5. Built (`src/soma/weapons.c`, lane W's)

### 5.1 Plain parts

The frame's parts are cut into pieces of at most 32 x 16 (a 32 x 32 part into two 32 x 16, upside-down parts with their
pieces in the reverse order), each piece's tiles copied from the sheet in the Aria half into lane W's OBJ tiles
(0x10-0x1F, 0x30-0x3F: 16 columns by 2 rows; two-row pieces placed first, then one-row ones), its entry written in the
parts' order (so that overlapping parts cover each other as in Aria: measured on Cestus, whose two parts overlap, when
they were written in the placement order). The copy is made in VBlank by `sw_transfer` (called from `sa_hero_transfer`)
when the frame drawn changes or our tiles were overwritten (the first word compared, as for his body). The 28 placed
weapons need at most 32 tiles a frame (Claimh Solais, Osafune) and 4 entries; none is left out (struct Wd +7 counts
any, 0 in the check).

### 5.2 Turned pictures

A heavy part is 32 x 32; the hardware needs it in four tile rows of 2D-mapped OBJ VRAM and lane W has two. The unit
computes the picture the hardware would show for Aria's matrix and place (mGBA `software-obj.c`'s sampling: screen
pixel (i, j) of the 32 x 32 box shows texel ((pa (i - 16) + pb (j - 16)) >> 8) + 16, and likewise with pc, pd), into an
EWRAM buffer laid out as our tiles, and shows it as two plain 32 x 16 entries at the box's place; VBlank copies the
buffer. Aria's corners cut by the box are cut the same way. The check rasterizes Aria's turned entries with the same
formula and compares pixels, so a fault in the formula would show only if this file and the check shared it; the
pictures were also looked at (section 7).

Speed, measured on the station with Claimh Solais (two parts, 2 x 1,024 pixels a frame): the first version (gcc's own
loop, the sheet's nibbles read per pixel) lagged every second frame; reading an unpacked copy and a hand-written
Thumb loop of nine instructions a pixel left a lag at each of the animation's frame changes (both parts unpacked
again); keeping each unpacked part while any frame still uses it (one part unpacked at a change) removed it: S_ATTACK
advances on every frame of the swing (VERIFIED, the clock read per frame). Not measured: rooms busier than the tube
room; the margin is not known.

### 5.3 Resources taken

- OBJ tiles 0x10-0x1F and 0x30-0x3F (lane W's by `m8-orchestration.md` 8), OBJ palette row 1 (the weapon's palette in
  his hands, every frame, through `soma_update_graphics`).
- IWRAM 0x03006540-0x03006587, struct Wd (in lane W's reserve 0x03006540-0x030065BF; 0x03006588-0x030065BF unused).
  ASSUMED free on the reserve's standing (no canary run).
- EWRAM 0x02018000-0x02019BFF: the turned picture (1 KiB) and two unpacked parts in transparent fields (2 x 3 KiB).
  Inside the 12 KiB `port-ram-watch.md` measured never written in ten Fusion sessions (0x02018000-0x0201AFFF); no other
  claim in `src/` (searched). ASSUMED free beyond that evidence (the ending and other cutscenes were not run there).
- No patch site and no new symbol of Fusion's. Aria symbols appended under lane W's comment in `src/soma/symbols.txt`:
  `sa_aria_weapon_gfx`, `sa_aria_weapon_sprites`, `sa_aria_weapon_palettes`, `sa_aria_sine`, `sa_aria_heavy_life`.
- `soma_gfx.c`: the Knife's table (`SWING`), the sheet copy and `sheet_tile` removed; the weapon is drawn by
  `sw_draw` before his body (Aria's order) and copied by `sw_transfer`; row 1 from `sw_palette`.

## 6. The check: `soma-weapon-gfx` (and `-mars-demo`)

`tools/emu_checks/soma_weapon_gfx.py`. One image as `soma-combat`'s (front end, hero question, both hero units,
hero-probe). In the castle, after a warm-up swing, nine runs facing left; then a hand-over to the tube room with his
record carrying the first weapon (the check asserts the station took it from the record), the others written into the
byte the record fills (0x03006040), the same nine runs. Per frame for 44 frames from the press, each world's weapon
entries (Aria: tiles 0x200-0x38F in row 1; station: tiles 0x10-0x3F in row 1) are rasterized from OAM, OBJ VRAM and
OBJ palette RAM (plain entries with flips, turned entries through their matrix) into pixels relative to his body's
first entry with their colours; the two must be equal on every frame; in both worlds the weapon's entries come before
his body's; the station's use only lane W's tiles; no piece left out; Aria's heavy weapons must be turned entries (so
the reference is what the check was written for).

Runs (VERIFIED, this session): `soma-weapon-gfx` PASS (about 25 s), `soma-weapon-gfx-mars-demo` PASS (14 s).
Mutations (`SOMA_WEAPON_GFX_MUTATE`, a build define of the unit):

| Mutation | What it breaks | Result |
|---|---|---|
| `knife` (SW_MUT=1) | every weapon drawn with the Knife's sheet | FAIL, all 9 runs differ from frame 1 |
| `unturned` (SW_MUT=2) | heavy weapons drawn without their turn | FAIL, the 3 heavy runs differ from frame 1 |

`soma-combat` (the Knife's blade against Aria's) still passes. The whole suite: section 9.

## 7. Pictures looked at

Frames 3, 8 and 14 of every run in both worlds are saved by the check (`build/test/soma-weapon-gfx/`). Looked at,
cropped side by side: Claimh Solais (Aria: the blade raised, swept forward, down at his feet; the station the same
blade at the same places, turned the same way), Lance (held across him), Handgun (the pistol at his hand), Gungner. On
the station much of a weapon that leaves the tube room's glass is hidden behind the room's own foreground layer, as
Samus's beams are there; the pixels compared are the sprites', not the screen's.

## 8. For W2: the swing classes, weapon by weapon

The station has three swing profiles (`soma.c` `sProf`, `combat.c` `SWING_ANIM`): sword (Aria's animation 4, N 27),
heavy (45, 31) and thrust (66, 33); fist, gun and whip borrow the sword's. Measured in the castle (the player
animation during the attack state and its length N, `build/soma-weapons-draw/g1`-`g5`; VERIFIED): Aria picks his
animation by class and record +0x16, not by class alone.

| Class, +0x16 | Aria's animation, N | Placed weapons | On the station today |
|---|---|---|---|
| 0, 1 | 4, 27 | Short Sword, Bastard Sword, Milican's Sword, Hrunting, Rahab's Sword, Laevatain, Burtgang, Kaladbolg, Vjaya | right |
| 0, 0 | 57, 37 | Whip Sword, Balmung | wrong: 4, 27 (their blade is cut at row 26 of 36) |
| 0, 2 | 54, 21 | Mystletain | wrong: 4, 27 |
| 1, 1 or 2 | 45, 31 | Broadsword, Joyeuse, Dainslef, Claimh Solais, Bamboo Sword, Osafune, Yasutsuna | right |
| 1, 0 | 60, 44 | Hammer, Tallhammer | wrong: 45, 31 |
| 2, 1 | 63, 24 | Rapier, Cutall | wrong: 66, 33 |
| 2, 0 | 66, 33 | Lance, Gungner, Ronginus' Spear | right |
| 3 | 69, 17 | Cestus | wrong: borrows 4, 27 |
| 4 | 69, 17, and a flying shot | Handgun | wrong: borrows 4, 27; no shot |

Also for W2: the hit boxes are in the sprite's frames (section 2: each frame's hit-box list, {s8 x, s8 y, u8 w, u8 h},
read but not used yet; the station's are still `sProf`'s three interpolated boxes); the Handgun's shot is another
entity (`sub_08022A54` makes it and moves it 8 px a frame after 3 frames; seen in the castle's pictures as a yellow
streak, not among the weapon's own entries in row 1, so its graphics are not the weapon's sheet: INFERRED; not drawn
here); Valmanway (class 5, not placed) has its own update `sub_08022DEC`; the air swing of the heavy and thrust
classes that lands, and the landing change of animation (`m4-soma-combat.md` 2.3).

## 9. The suite

Before this piece, on this worktree's first checkout (lane W's first agent): 187 unit tests OK, 191 emulator checks
PASS. With it: `EMU_SLOTS=4 make test JOBS=4`, 187 unit tests OK, 193 emulator checks PASS (the two new ones), no FAIL,
no SKIP (VERIFIED). One line of `weapons.c` (struct Wd +E, the palette index noted) changed while that run was going;
after it `soma-weapon-gfx`, `soma-weapon-gfx-mars-demo`, `soma-combat` and `soma-life` were run again: PASS.
