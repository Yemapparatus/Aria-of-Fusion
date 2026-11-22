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
- Not built by W1: the Handgun's flying shot and Valmanway's whip (other entities and another rule), the swing classes.
  **W2 (sections 10 to 16) built the swing classes and the Handgun's shot** (its hit, not its picture).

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
| `sickle` (SW_MUT=7, 2026-11-21, section 19) | a heavy frame of more than two parts drawn the two-part way (Death's Sickle without its blade, as before section 19) | FAIL, Death's Sickle's 3 runs differ on all 25 frames drawn, 75 pieces left out |

`soma-combat` (the Knife's blade against Aria's) still passes. The whole suite: section 9.

## 7. Pictures looked at

Frames 3, 8 and 14 of every run in both worlds are saved by the check (`build/test/soma-weapon-gfx/`). Looked at,
cropped side by side: Claimh Solais (Aria: the blade raised, swept forward, down at his feet; the station the same
blade at the same places, turned the same way), Lance (held across him), Handgun (the pistol at his hand), Gungner. On
the station much of a weapon that leaves the tube room's glass is hidden behind the room's own foreground layer, as
Samus's beams are there; the pixels compared are the sprites', not the screen's.

## 8. For W2: the swing classes, weapon by weapon (as W1 left them; W2 built them, sections 10 to 16)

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

# W2: the swing classes (2026-11-17)

Lane W's second piece (`m8-orchestration.md` 8): every placed weapon swung on the station as Aria swings it: his
animation and its length in each stance, the weapon's attack box frame by frame, the gun's shot, the landing of a swing
begun in the air; and the round-1 finding of `m8-soma-mode.md` 20 (does Aria's standing slash reach a low enemy?)
measured in the castle, with the station made to match. Claims are tagged as above. Addresses are vanilla.

## 10. Result

| | Before W2 (VERIFIED, read in `soma.c` and `combat.c` at 1234fe5) | Now |
|---|---|---|
| His animation and the attack state's length | three rows by class only (sword 4, heavy 45, thrust 66 and their air and crouched forms); fist, gun and whip as the sword | Aria's own table by class and record +0x16, read from the Aria half (section 11). Equal to Aria's on every frame of 18 swings (`soma-swing`, section 15) |
| The weapon's attack box against sprites | three hand-made profiles (`sProf`: three key boxes per class, interpolated over a fixed window) | Aria's own: the weapon sprite's hit box of each frame, placed as Aria places its weapon entity (section 12). Equal to Aria's box table on every frame of the same 18 swings |
| Blocks, hatches, Zazabi's own rule | `sProf` | **unchanged, still `sProf`** (section 12: with Aria's box every hatch needs a step closer and Zazabi's mouth is met only as it reaches his head; for the lead to choose) |
| The Handgun | swung as a sword (animation 4, 27 frames), no shot | animation 69 (17 frames) and Aria's shot: a 16 x 8 box flying 8 px a frame from 8 px in front of him, gone at the first wall or enemy (section 13) |
| A swing begun in the air that lands | sword class ended, the others went on as a ground swing keeping the air animation | by the weapon's record (+0x10 bit 0x2000), as Aria: the ground animation takes over at the same entry and tick and the attack state ends when it runs out, or the swing ends (section 14). Both worlds follow that rule in the check |
| Sprites hidden or ignoring projectiles | swung at | skipped, as Fusion's own projectile tests do (lane B's note; section 12) |
| A low enemy (`m8-soma-mode.md` 20) | the station's standing slash ran from 18 to 39 px above his feet | **Aria's standing slash does not reach an enemy lower than 23 px; crouched it does** (measured by effect in the castle, section 16); the station now does exactly the same (`soma-swing-reach`). A Hornoad (16 px) is hit only crouched, in Aria's terms |

## 11. His animation: Aria's table

Read in cvaos (`sub_080233BC`, `src/code/code_080211F0.c`): his attack animation is
`sUnk_084F1238[stance][class * 3 + record +0x16]` for stance 0 (ground), 1 (crouched), 2 (air), and
`sUnk_084F1238[3 or 4][class]` for the recovery standing or crouched. The list's five pointers, read in the ROM, all
point into one 0x48-byte block from 0x080E1374 (ground +0, standing recovery +0x12, crouched +0x18, crouched recovery
+0x2A, air +0x30); `weapons.c` reads that block in the Aria half (`sa_aria_swing_tables`). VERIFIED (ROM read,
`tools/spikes/soma-weapons-swing/`; the values are not written here).

What it gives for the placed weapons, measured in the castle with `aria_swing.py` (VERIFIED, runs `p1`-`p5`, `c1`-`c3`,
`a1`-`a3`, `r1` under `build/soma-weapons-swing/`): the ground animations and lengths of section 8's table (57/37,
54/21, 60/44, 63/24, 69/17), crouched 59, 56, 62, 65, 71, in the air 58, 55, 61, 64, 70; the fist's and the gun's
standing recovery is 72 (as the thrust's), every crouched recovery 7. Class 5 (Valmanway, not placed) has 0xFF there
(Aria swings the whip by another path, not measured); the station swings it as the Knife (ASSUMED harmless: no placed
weapon is class 5).

Built: `sw_anim`, `sw_end_anim` in `weapons.c`, called from `combat.c` `sc_swing_begin` (a marked lane-W hook in place
of stage 4's `SWING_ANIM` and `END_ANIM`, removed). The attack state's length stays `combat.c`'s: the animation's own
length, read from Aria's data.

## 12. The attack box

**Aria's rule, read** (cvaos `sub_080221CC` for classes 0, 2, 3; `sub_080224BC` for class 1; `sub_08041688` for the
test): the weapon entity's attack box lives in the IWRAM box table (0x03001A58, 8 bytes by the entity's +0x73: attack
box {s8 x, s8 y, u8 w, u8 h}, then the hurt box). It is written only when the entity's sprite frame changes: the new
frame's first hit box (frame +4 the count, +8 the list), and the entity's collision byte +0x72 bit 1 cleared; a frame
without a hit box sets that bit (no box). The frame it starts on never sets one. The entity sits at his place, 13 px
lower crouched; the heavy one at W1's place (25 px above him, 13 crouched, 1 to 3 px forward). Two boxes touch when
their inclusive ranges overlap; a flipped entity's box runs from X - bx - w + 1 to X - bx; a box 1 px wide or tall
touches nothing. The entity is gone (no box) at the row its own drawing ends (section 3). All VERIFIED: read, and the box
table measured per frame in the castle for the 28 placed weapons standing facing left, nine crouched, ten in the air,
six facing right (`aria_swing.py`), and the station's box equal to it in the check.

**Built** (`weapons.c` `sw_box`, struct Ws): the row's entry in the weapon's animation, back to the last entry whose
frame differs from the one before, that frame's first hit box, at the entity's place, in Fusion sub-pixels (4 a pixel;
a pixel row k of Aria's box is sub-pixels 4k to 4k + 3 from his place). `soma.c` `swing_step` tests it against the sprites on
every frame of the attack state (row = the swing clock - 1) through `swing_hit`, as before with the old box.

**Blocks, hatches and Zazabi keep stage 4's reach (a decision for the lead).** Fusion's blocks and hatches (the
box's leading edge with `CAA_BEAM`) and lane B's rule for Zazabi (`boss.c` `boss_attack`, the falling mouth) have no
counterpart in the castle. With Aria's box in their place the first suite run failed 17 checks (VERIFIED,
`build/laneW-w2-suite1.log`): the hatch of Sector 1's save room that `soma-life`, `soma-knock`, `soma-hatch`,
`hero-sound-soma` and others swing at from where the arrival puts him is 39 px from him, which stage 4's sword reached
and Aria's Knife (28 px) does not (VERIFIED, `tools/spikes/soma-weapons-swing/hatch.py`: he stands at 70.5 px, the
Knife's edge reaches 42.5 px, the hatch's right edge is at 32); and Zazabi took 4 hits in 9,000 frames, not 10, because
the Knife's box (23 to 32 px up, live 9 frames) meets the falling mouth only on the frame it reaches his head, where its
touch cancels his swing (VERIFIED, the fight logged frame by frame; varying when the check's player presses B did not
change it). So `soma.c` `swing_clip` keeps stage 4's box and window for those two, exactly as before W2; sprites take
Aria's box. If the lead wants Aria's reach for hatches too, the checks that open hatches must step closer first; for
Zazabi, a player would stand beside the mouth rather than under it (not tried).

**One known difference, not repaired:** the station computes the box from his place before the frame's move, Aria from
the place after (its weapon entity copies his place after he moves). On the ground and crouched nothing moves during a
swing; in the air the box is one frame of fall behind (INFERRED: at most his fall speed, a few pixels). The check
compares the box relative to the place each world used (struct Ws +0x10 keeps the station's).

**Sprites hidden or ignoring projectiles** (lane B's note, round 1): `swing_hit` now skips a sprite unless its status
has EXISTS and neither HIDDEN (bit 13) nor IGNORE_PROJECTILES (bit 15), as mf `projectile.c`'s own tests do (read).
Not driven by a check (INFERRED from the code); lane E's E6 covers his other sprite loops, the integration keeps one of
the two if both touch `swing_hit`.

## 13. The gun's shot

Read in cvaos `sub_08022A54` and measured (Handgun, standing and crouched; VERIFIED): the gun entity's box is a fixed
{-8, -4, 16, 8} (the word 0x0810FCF8 written whole), off until row 2; the entity starts 8 px in front of him and 28 px
above (16 crouched) and from row 3 moves on 8 px a frame (112 px by row 15); gone at row 16 (its animation's end). It
stops, its box gone, when the room is solid at its place (a spark, sound 0x14E) or when it touches an enemy (its hit
function `sub_080234B0`). It also throws a cartridge case (an entity of its own, `sub_080228F8`, sound 0x14F at its
bounce) and Aria draws a streak at the muzzle.

Built: `sw_box`'s gun branch, `soma.c` `solid()` for the wall, `sw_gun_hit` after the first sprite touched. Equal to
Aria's box on every frame in the check (the station's tube room had no wall in the shot's 112 px). **Not verified:** the
wall stop and the enemy stop on the station (read in Aria, built, not driven). **Not built:** the spark, the case, the
muzzle streak, the two sounds.

## 14. A swing in the air that lands

Read (cvaos, the attack state's handler from 0x0801C4D4, with `sub_08023424` = record +0x10 & 0x2000): when he lands
during an air swing of a weapon with that bit, Aria sets the ground animation and puts back the entry and tick the air
animation had; the tick then runs on with the ground animation's durations, and the attack state ends when its entries
run out. Without the bit the swing ends on landing. Measured (VERIFIED): Whip Sword, Broadsword, Hammer went on (their
end frames 37, 35, 46 after a landing on frame 17, each equal to the rule); Short Sword, Bamboo Sword, Mystletain ended.
So the rule is the weapon's, not the class's: Whip Sword and Balmung (sword class) go on; Bamboo Sword, Osafune,
Yasutsuna (heavy, bit clear) and every fist end. Stage 4's "sword class ends, the others go on" was the Knife's and the
Broadsword's case.

Built: `combat.c` `sc_landed` (a marked lane-W hook) asks `sw_lands_on`; if it goes on, `sw_land_n` computes the new
length from the entry and tick his drawing had (`soma_gfx.c` struct Anim, the same as Aria's +0x6E, +0x6F) and Cmb +7
(`C_KEEP`) tells `soma_gfx.c` `choose()` to change animation without starting it over. The check follows both worlds'
own landings (the two jumps differ, `m4-soma-combat.md` 2.3) and holds each to the rule.

## 15. The check: `soma-swing` (and `-mars-demo`)

`tools/emu_checks/soma_swing.py`, the image of `soma-weapon-gfx`. The castle (03-23, Aria's own Soma) and the station
(Sector 1's tube room; the save room for the air) with the same weapons; per frame from the press for 56 frames: his
animation (Aria's player entity's animation pointer as an index of its list; the station's drawn animation), the attack
state, and the weapon's attack box relative to his place (Aria's from the box table and the weapon entity, which
`gEwramData + 0x1311C` points at; the station's struct Ws). Ground: Short Sword, Whip Sword, Mystletain, Hammer, Bamboo
Sword, Rapier, Lance, Cestus, Handgun; crouched: Whip Sword, Hammer, Rapier, Handgun: animation and box equal on every
frame to the end of the attack state, and its length equal. In the air (A let go at the press, so that the swing lands):
Whip Sword, Hammer, Bamboo Sword, Mystletain, Cestus compared up to either world's landing; then Whip Sword and Hammer
must go on by the rule of section 14 in both worlds (the castle's own landing is held to the rule too, so the reference
is what the check was written for) and Bamboo Sword must end on landing in both. Also: the castle's swings used 57, 54,
60, 63 and 69.

VERIFIED, this session: `soma-swing` PASS (about 25 s), `soma-swing-mars-demo` PASS (15 s). Mutations
(`SOMA_SWING_MUTATE`, a build define of the unit):

| Mutation | What it breaks | Result |
|---|---|---|
| `classes` (SW_MUT=3) | the station's swing table before W2 (three classes by class only) | FAIL, 28 problems: Whip Sword 27 frames for 37, animation 4 for 57; Mystletain, Hammer, Rapier, Cestus, Handgun likewise (`build/mut-swing-classes/`) |
| `low` (SW_MUT=4) | every box 12 px lower than Aria's | FAIL, 16 problems: the box of every swing but the gun's differs from frame 3-9 on (`build/mut-swing-low/`) |

## 16. Does the standing slash reach a low enemy? (`soma-swing-reach`, and `-mars-demo`)

**Measured in the castle by effect** (`tools/spikes/soma-weapons-swing/lowhit.py`, then the check): a Zombie of the Castle
Corridor (cvaos `EnemyZombieUpdate`), live, held on the floor 20 px in front of him; its animation held (else its own
frame change writes its own box back within the frame: measured, the first try hit through it); its hurt box written to
8 px wide and H px tall; its health 18 (the byte at +0x34: the Knife took it to 1). The Knife standing: H = 15 no hit,
22 no hit, 23 hit, 24 and 25 hit; crouched, H = 15 hit. VERIFIED. So Aria's standing slash reaches only what stands
23 px tall or more (its lowest box row, frame 12's {5, -30, 24, 8}, is 23 px up); a lower enemy must be hit crouched.
The same is INFERRED for every weapon from its own boxes (the check's 13 ground and crouched swings are equal to Aria's).

**The station:** a Hornoad in the tube room held the same way (frozen, so its AI does not move it within the frame; its
hitbox written to the same H; his remainder of ATK / K primed so that a touch takes 1 health): the same four answers as
the castle (no, yes, no, yes). VERIFIED by `soma-swing-reach` PASS (11 s) and `soma-swing-reach-mars-demo` PASS. Mutation
`low`: FAIL, the station hits the 15 and 22 px enemies standing (`build/mut-swing-reach-low/`).

**What it means for the lead's play:** a Hornoad (Fusion's hitbox 16 px tall) and other low station enemies are not
reached by a standing slash, as Aria's own low enemies are not; he crouches to hit them. Before W2 the station's
standing slash reached down to 18 px (stage 4's profile), so this is stricter than what round 1 had, and Aria's. If the
lead wants the station kinder than the castle here, that is a choice for the lead, not a fault (`m8-soma-mode.md` 20).
Where the station's floor and his place meet: his place is the row above the floor's first (575 on a floor at 576,
read), and the Hornoad was held with its place on the floor's row, as a standing sprite has it (INFERRED from Fusion's
floor alignment); a quarter-pixel either way does not change any of the four answers (the boxes are whole pixels).

## 17. Resources, changes and the suite

- IWRAM 0x03006588-0x0300659B, struct Ws (in lane W's reserve 0x03006540-0x030065BF; 0x0300659C-0x030065BF still free).
  ASSUMED free on the reserve's standing (no canary run).
- No OBJ tiles, palette rows, patch sites or Fusion symbols. One Aria symbol appended to lane W's block in
  `src/soma/symbols.txt`: `sa_aria_swing_tables`.
- Lane W's files: `weapons.c` (the W2 section at its end), `soma.c`'s swing functions (`swing_hit` now the sprites
  only and returning how many it touched; `swing_clip` new, blocks, hatches and `boss_attack` with stage 4's `sProf`,
  `swing_box`, `lerp`, kept for them; `swing_start`, `swing_step`). Marked lane-W hooks in lane E's files: `combat.c`
  `sc_swing_begin`, `sc_landed` (and its `SWING_ANIM`, `END_ANIM` removed; struct Cmb +7, unused before, is now
  `C_KEEP`), `soma_gfx.c` `choose()` (the keep branch) and the `C_KEEP` define.
- Spikes: `tools/spikes/soma-weapons-swing/` (`aria_swing.py`, `station_swing.py`, `lowhit.py`, `enemies.py`).
- The suite (VERIFIED, this session, `EMU_SLOTS=4 make test JOBS=4`): before W2, at 1234fe5, 187 unit tests OK and 193
  emulator checks PASS (W1's own run, section 9). With W2's first version (Aria's box for blocks and hatches too) 17
  checks failed (section 12); with the final version: 187 unit tests OK, 197 emulator checks PASS (the four new ones), no
  FAIL, no SKIP. The three mutation runs of sections 15 and 16 were made again on the final version: FAIL as recorded.
- Not done: the gun's wall and enemy stop driven on the station; the gun's spark, case, muzzle streak and sounds;
  Valmanway's own whip rule; the air box's one frame of lag (section 12); hardware (nothing ran on hardware).

# The heavy weapon's time (2026-11-19)

## 18. A heavy swing without a lag (`m8-soma-mode.md` 58.2)

`soma-weapon-gfx-mars-demo` failed after the batch of `m8-soma-mode.md` 58: Claimh Solais's turned picture was a frame
off Aria's, and whether it was turned on where code landed in the ROM (58.2). This piece measured why and removed the
cause. Spike: `tools/spikes/soma-weapon-timing/timing.py` (the check's image, inputs and runs; per frame from the press
the turn step Aria shows, read back from its OAM matrix, the station's frame counter and swing clock, and which castle
frame the station's picture equals; `SW_PROF` images add the scanline at each step of the heavy draw).

### 18.1 When each world shows the picture

| Measured (the check's nine runs, Claimh Solais standing) | Result |
|---|---|
| Aria, both bases | the turn step t = f on the frame f read after the press (t = 1 the first), from its matrix (VERIFIED) |
| The station, vanilla base (the check passed) | no lag in the swing (Fusion's frame counter +1 every frame); its picture equals Aria's on every frame (VERIFIED) |
| The station, MARS demo base (the check failed) | the press frame's main-loop pass ran past its V-blank (the frame counter stood at f = 1); from f = 2 the station's picture is Aria's of the frame before: a frame **behind**, not ahead (VERIFIED). In the spike's own order (Claimh Solais the first weapon after the hand-over) five lags in one swing (frames 1, 6, 11, 15, 17), each a frame more behind (three at frame 12; later steps share one picture) |

So 58.2's reading was not right: without a lag the station already shows Aria's turn step on Aria's frame (both take
t = 1 on the press frame's pass and show it on the next frame), and a lag can only put it behind. Fusion's V-blank
copies OAM every V-blank and a pass that misses one waits for the next (mf `agbmain.c`, `in_game.c`
`VBlankCodeInGame`, read): from the lag on, his swing clock and body are a frame later too, so no rule for the picture
alone can make up for it. Showing the picture a frame later on purpose would have put the station a frame behind on
every swing without a lag (INFERRED from the table). The piece therefore removes the lag.

### 18.2 Where the frame went

Fusion runs the cartridge without the prefetch buffer (mf `init_game.c`: WAITCNT 3/1 wait states, the prefetch bit
clear; read), so the Thumb loop of `turn32` cost about 24 cycles a pixel (INFERRED: 20 scanlines for 1,024
pixels). Scanlines after the V-blank's start (1,232
cycles each, 228 a frame; `SW_PROF`, MARS demo base, the check's runs; VERIFIED):

| Claimh Solais, MARS demo base | Before | After |
|---|---|---|
| One part's turn (32 x 32) | about 20 | 10 to 11 |
| One part unpacked (at a frame change) | about 12 (19 the first time, its border cleared) | 5 |
| The press frame's heavy draw | about 80 (both parts unpacked, both turned); ended at line 203 (MARS: lag) and 198 (vanilla: no lag) | 23 (both parts unpacked on the frames before); ended at 146 |
| The heaviest frame of the swing | the press frame | the frame after it (the draw starts at line 151, ends at 173) |
| t = 11 and on (the angle no longer changes) | 40 a frame | about 1 (the turns are not made again) |

### 18.3 Built

- `src/soma/weapons_iw.s`: `sw_turn_iw` and `sw_unpack_iw`, `turn32`'s loop and `tex_field`'s unpack as ARM code
  run from IWRAM (six instructions a pixel, the texel load from EWRAM the slow one), the same words in the same places
  as the cartridge's versions, which stay as the fallback.
- `src/soma/unit.json` `"iwram"`: **IWRAM 0x03006840-0x03006BFF** (the image 0x03006840-0x03006A3B, 508 bytes). Above
  lane X's 0x03006800-0x0300683F; inside the IWRAM the soma-in-fusion canary found untouched in vanilla
  (0x03005630-0x03007BFF); inside MARS's declared free pool (0x03005630-0x030079FF, `ref/mars-fusion-asm`
  `src/main.s`), which MARS allocates from its bottom only (about 0x170 bytes, `inc/structs.inc`; read); Fusion's
  start-up clears it (mf `init_game.c`: IWRAM below 0x03007E00). `weapons.c` `sw_iw_ready` copies the image in when
  the range reads all zero (after every boot and crossing) and calls it only while both sentinel words read right;
  a range holding something else is left alone and counted (struct Wc +F), and the cartridge's loops run. As the
  Samus unit's IWRAM code in Aria (`m5-samus-speed.md` 9); each engine's start-up clears IWRAM, so the two never meet.
- A turn is not made again when the buffer's columns hold its picture already (the same field's content, angle and
  facing; `tex_field` drops the key of a field it unpacks again).
- With a heavy weapon in his hands and no swing, the first frame's parts are unpacked, one a frame, so that the press
  frame only turns them.
- IWRAM 0x0300659C-0x030065AB, `struct Wc` (lane W's unused reserve after struct Ws): the cache's keys, the fields'
  unpack counts, +A the last heavy frame ran from IWRAM, +B parts unpacked ahead, +C turns not made, +E copies into
  IWRAM, +F frames (a heavy draw or an unpack ahead) that found the range foreign. 0x030065B0-0x030065B6: `SW_PROF`'s scanlines (spike images only).
  No OBJ tile, palette row, patch site or symbol.
- Spike-only defines: `SW_PROF`, `SW_BURN=n` (n turns of an empty loop on every heavy frame, about 100 to a scanline),
  `SW_ROM` (the cartridge's loops, nothing unpacked ahead, every turn made: the cost before this piece).
- The check `soma-weapon-gfx` also asserts that Claimh Solais's turns ran from IWRAM with the range never foreign, and
  names the castle frame a differing station picture equals. Mutations `lag` (SW_MUT=5: an empty loop of more than a
  frame on the press frame) and `rom` (SW_MUT=6: the IWRAM copies never used).

### 18.4 Results

| Measured (VERIFIED, this session) | Result |
|---|---|
| `soma-weapon-gfx`, `soma-weapon-gfx-mars-demo` | PASS, PASS |
| The spike, the check's nine runs, both bases | every station frame equals Aria's; no lag in any swing |
| Margin, MARS demo base (`SW_BURN` on every heavy frame) | +20 scanlines (about 25,000 cycles): no lag; +25: a lag at the frame after the press. Vanilla: +25 no lag. Before: none on MARS (a lag with nothing added); on vanilla the press frame's draw ended 5 lines before MARS's |
| The lag probe (`notes_1119c.py lag`, the playtest image, MARS demo base, `DEFINE=SW_ROM` for before) | Main Deck room 8 standing 10 lags, crouched 9; Sector 1's tube room standing 7, crouched 1. **After: 0 in all four** |
| Mutation `lag` | FAIL, FAIL (from frame 1: the station drew nothing while its press frame overran) |
| Mutations `knife`, `unturned` (run again on this code) | FAIL, FAIL each (all nine runs; the three heavy runs), as in section 6 |
| Mutation `rom` | FAIL, FAIL (vanilla: the IWRAM assertion; MARS: that and a lag at frame 10 of the crouched swing, a frame behind: the cartridge's loops still lag there with the cache and the unpacking ahead) |
| Unrelated code moved (padding added to another unit file, then removed) | 0x126 bytes at the end of `amenu.c` (links first: `sw_draw` moved by 0x128): PASS, PASS. 0x80A bytes in `soma_gfx.c` (moved by 0x80C): PASS, PASS |
| The suite (`make test JOBS=10`, on the final code) | 197 unit tests OK, 247 emulator checks PASS, none skipped |
| The cartridge's loops (`SW_ROM`) in the same three placements (the spike) | vanilla: equal on every frame each time; MARS demo base: a lag each time, in the crouched swing at frame 9. With `SW_PROF`'s few more instructions the lag came at the standing swing's press frame instead: that path sits on the edge |

**Re-measured at round 4's integration** (`m8-soma-mode.md` 65.2, the spike's default runs, MARS demo base): on 68b45fc
itself `SW_BURN=2000` gives 30 station frames off Aria's, as on the merged code; there `SW_BURN=1000` gives no lag
and 1500 a lag. The margin in these runs is about 10 to 15 scanlines, not 20 (VERIFIED, run there); how the +20
above was run is not written.

**Reading:** with about 20 scanlines spare on the MARS demo base's heaviest frame, the check no longer turns on code
placement (58.2's builds moved by a few lines; INFERRED). It would fail again if his swing frames grew by about 25,000
cycles elsewhere: the check then reports the station a frame behind. Not measured: rooms busier than Main Deck room 8,
heavy weapons other than Claimh Solais and the Hammer in the spike, hardware.

# Death's Sickle (2026-11-21)

## 19. "The Death Sickle sprite looks wrong" (the lead's final playtest notes)

The lead's note of 2026-11-21 (`00-lead-directives.md`, "final playtest notes"; what it fixes: Death's Sickle's picture
as Aria draws it). Spike: `tools/spikes/death-sickle/` (`capture.py`: the check's image, hand-overs and swings, standing,
crouched, in the air and facing right, every frame of both worlds kept; `turns.py`, `pieces.py`, `ranges.py`: Aria's
turned picture from the user's ROM by the drawing model; `mirror.py`: the SA-X's Soma). Pictures under
`build/death-sickle/<base><tag>/`: `pic-<run>-<frame>.png` (the two weapon pictures, the castle's left, the station's
right, his body's cell outlined) and `aria-*`, `fusion-*` (the screens). Addresses are vanilla.

### 19.1 What was wrong

- **Death's Sickle (weapon 39) is the only heavy weapon with three parts a frame.** Class 1, record +0x16 0 (the
  hammers' turn), its own graphics and sprite (39), palette 2. Each of its seven sprite frames holds the same three 32 x
  32 parts: the skull and ribs (sheet x 0, at -16, -62), the shaft (x 32, at -16, -32) and the blade (x 64, at 0, -62).
  Every other heavy weapon has one or two (Claimh Solais, Final Sword, Osafune, Excalibur two). VERIFIED (all 59 records
  and their frames read in the ROM, `pieces.py`); Aria's OAM holds three turned entries on every frame of its swing
  (the check, below).
- **The station drew two of them.** `weapons.c` showed each turned part as two 32 x 16 halves (16 of lane W's 32 tiles)
  and kept two unpacked parts, so a third part was left out ("at most two a frame"): the blade was missing on every
  frame. Measured before the repair (`capture.py`, vanilla, `before`): standing, crouched and in the air all 25 frames
  drawn differ, the station's picture Aria's less 129 to 144 pixels (the blade) and nothing else (no pixel of its own,
  no colour different), one piece left out a frame (struct Wd +7). VERIFIED.
- **Not the cause:** its cells, palette, turn, size and offset. The two parts drawn were Aria's to the pixel. VERIFIED
  (the same run).
- **The SA-X's Soma had the same limit.** `mirror.c` draws his weapon from its own copy of the sheet with the hardware's
  matrix, but took the first two parts only, and drew them double size (a turned part's corners outside its 32 x 32
  box showed, where Aria cuts them). `mirror.py` on `soma-sax`'s image with Death's Sickle: none of the mirror's 259
  turned frames equal to Aria's, the blade missing (129-144 pixels) and 0-8 corner pixels of its own. VERIFIED.

### 19.2 The other weapons of its shape or sheet

| Weapons | Result |
|---|---|
| Its sheet and sprite (39) | Death's Sickle's alone (ROM). VERIFIED |
| The heavy weapons the check does not swing: Final Sword, Excalibur, Osafune, Warhammer, Tallhammer, Battle Axe | equal to the castle on every frame, standing, before and after the repair (`capture.py`, vanilla). VERIFIED |
| Claimh Solais, the Hammer and Death's Sickle facing right (the check faced left only) | equal on every frame (`right`). VERIFIED |
| Palette 2 (also the hammers', Excalibur's, Battle Axe's) | right: no colour differed. VERIFIED |
| The weapons that are not heavy (the 31 not placed on the station included: the 100% save holds all 59) | no piece left out on any frame by `weapons.c`'s plain rule (`pieces.py --plain`, the allocation simulated: at most 5 pieces, the Positron Rifle). INFERRED (not swung in the emulator beyond the 28 placed ones) |
| Valmanway (class 5) | not drawn on the station at all, as before (section 3: its whip rule was never built). Not repaired here; built in section 20 |

### 19.3 The repair (`src/soma/weapons.c`, `weapons_iw.s`, `mirror.c`)

- **A frame of more than two parts is packed.** Each part is turned tile by tile (the same pixels as before: Aria's
  matrix, the GBA's sampling) into only its tiles that hold a pixel, one after another in lane W's 32 tiles
  (`weapons_iw.s` `sw_pack_iw`, ARM from IWRAM; `pack32` the cartridge's version, used only while the IWRAM range is
  not this image's), and shown as one-row entries 8, 16 or 32 px wide in the parts' order (the first part in front, as
  Aria's first entry is). Death's Sickle needs at most 29 tiles on any frame, either facing, standing or crouched
  (`pieces.py`, from the ROM). Frames of one or two parts are drawn as before (struct Wd +2 kind 1); a packed frame is
  kind 3, its tiles' count and each part's tiles in struct Wt. The picture is not made again while its fields, angle and
  facing are the same (struct Wc key[0] with bit 23: its last steps, where the angle no longer changes).
- **Three unpacked parts.** The unpacked parts are now three fields side by side in one block (47 rows of 128 bytes,
  each part at row 8, column 8 + 40 k) in the same EWRAM, so that Death's Sickle's three parts stay unpacked through
  its swing (none is unpacked during it; one a frame before the press, as before). A turned 32 x 32 box samples texels
  -7 to 38 of its part at every angle and either facing (`ranges.py`, all 65,536 angles), inside the transparent
  border. `sw_turn_iw`, `sw_unpack_iw` and their cartridge versions step rows by 128 bytes; the field a part goes into is
  an empty one, else the first the frame's other parts do not hold.
- **The mirror** (`mirror.c` `draw_weapon`): every part of a heavy frame, and no double size (its corners cut at the
  box, as Aria's). A spike-only define `SOMA_MUT_MIRROR_TWO_PARTS` puts the two-part limit back.

Resources (`m3-heroes.md` 6):

- IWRAM 0x03006E90-0x03006E9F, `struct Wt` (lane E's unused 16 bytes of 0x03006E80-0x03006E9F, given for this batch by
  the coordinating session): the third field's part and its unpacks, the packed picture's tiles and each part's tiles,
  counters. Fusion's start-up clears it. ASSUMED free on lane E's standing (no canary run).
- EWRAM, inside lane W's 0x02018000-0x02019BFF: the picture 0x02018000-0x020183FF (as before), the packer's spare tile
  0x02018400-0x0201841F, the three fields 0x02018420-0x02019B9F; 0x02019BA0-0x02019BFF unused.
- The unit's IWRAM code: 924 bytes, 0x03006840-0x03006BDB (was 508), inside `unit.json`'s 0x03006840-0x03006BFF.
- OBJ tiles: lane W's 32, as before. OAM: Death's Sickle up to 19 entries a frame on the station (Aria 3); every other
  weapon as before. The mirror: three entries for Death's Sickle. No patch site, symbol or palette row.

### 19.4 Measured after the repair

| Run (VERIFIED, this session) | Result |
|---|---|
| `capture.py`, vanilla, Death's Sickle standing, crouched, facing right | equal to the castle on every frame (25 drawn) |
| The same on the MARS demo base, with Claimh Solais standing and crouched and the Hammer | equal on every frame |
| `SW_PROF`, MARS demo base, Sector 1's tube room | the heavy draw ends at most 154 scanlines after the V-blank began standing (145 crouched), Claimh Solais's 139 (134): each part's turn 11 lines, the entries 4-5; once the angle stops the picture is kept (the draw then ends at 105-119) |
| `SW_BURN` (MARS demo base, about 100 loop turns a line): 2,000 and 4,000 | no lag with Death's Sickle or Claimh Solais; 6,000: both lag. So about 40 lines spare in that room |
| The lag probe in Main Deck room 8 (`tools/spikes/soma-mode/notes_1119c.py lag`, `WEAPON=39`, MARS demo base) | no lag standing or crouched |
| `SW_ROM` (the cartridge's loops), vanilla | every station picture equals a castle frame; each step shown on two frames (a lag a frame), as expected of the fallback |
| `mirror.py` (the mirror facing left) | Death's Sickle 259 of 259 turned frames equal to Aria's; Claimh Solais 126 of 126; the Broadsword 244 of 244 |
| In the air (`capture.py`, Sector 1's save room) | equal except on the frames where a turned entry's screen place is negative in one world only, by 1 px; the same for the Hammer, Claimh Solais and Final Sword. Aria cuts a turned entry's screen place toward zero (section 4) and `weapons.c` does the same on its own place: different places, not a different rule (with him 12 frames further from the screen's edge the Hammer was equal on every frame; `edge.py`). INFERRED; not repaired |

### 19.5 The check and what was run

`soma-weapon-gfx` (and `-mars-demo`) swing Death's Sickle standing, crouched and facing right after the nine runs
(12 runs), compared frame by frame as the others; Aria's frames must hold three turned entries (so the reference is
the three-part one). Mutation `sickle` (SW_MUT=7: a heavy frame of more than two parts drawn the two-part way, as before
this section) fails it: Death's Sickle's three runs differ on all 25 frames drawn, and 75 pieces were left out.
VERIFIED, this session: `soma-weapon-gfx` PASS (19 s), `soma-weapon-gfx-mars-demo` PASS; mutations `sickle`, `rom`,
`unturned` FAIL; `soma-swing`, `soma-swing-mars-demo`, `soma-combat`, `soma-bdcancel`, `soma-sax`, `soma-sax-monster`
PASS; `make test-unit` 271 OK. Not run: the whole suite (lane I's), hardware, the mirror facing right.

# Valmanway (2026-11-21)

## 20. "Valmanway should be in the pool as well and playable" (the lead)

The lead's answer of 2026-11-21 (`00-lead-directives.md` on m1, "Valmanway in the pool and playable"). It is in the pool
already (lane P: a Boss Rush prize; the playtest seed places it in Sector 5 room 47). Before this section the station
did not draw it and swung it as the Knife (section 3; `m8-soma-mode.md` 5). Spike: `tools/spikes/valmanway/castle.py`
(the check's image; in the castle and on the station: tap, crouched, in the air, B held, B pressed every 4 frames, walking,
facing right, turning round under it, standing up under it; every frame's state, animation, the weapon entity, box and
picture). Pictures: `build/valmanway/<base><tag>/` (`pic-<run>-<frame>.png`, the castle left, the station right).

### 20.1 Aria's whip (read in cvaos, measured in the castle)

| | Aria (VERIFIED: read, and `castle.py`, vanilla, `m1`, `m2`) |
|---|---|
| The press | B makes the class-5 weapon entity (cvaos `sub_08022DEC`) and **no attack state**: the attack code skips his animation for class 5 (0x08019812). His state stays 0, his animation and movement go on (idle, walk, crouch, jump, landing) |
| Its drawing | the rule of classes 0, 2 and 3 (section 3): its animation (8 frames of 2 rows, one 32 x 32 part each, the last four upside down) at his place each frame; gone at row 15 (total - 1). Its place follows him (x with its fraction, y's whole pixels) |
| Crouched | 13 px lower if he was crouched when it began, to its end (standing up under it changes nothing) |
| Facing | his facing when it began, to its end (turning round and walking away under it changes nothing) |
| Its box | the frames' boxes ({12, -40, 24, 16} and the like: columns 12 to 35 in front of him), from row 2, Aria's inclusive whole-pixel test (`sub_08041688`) |
| Presses | a press while it is out does nothing; the next press after it starts another (B pressed every 4 frames: one every 16); B held starts one only |
| Hits | the record's re-hit wait (+0x17 7): **two hits a swing** on an enemy that stays in it, rows 2 and 10 (lane R's `multihit.py` run again: 2 at frames 2 and 10, attack state never on; the castle check below the same). Not one: the brief's "one per swing" is not what Aria does |
| Sound | its record's +0x18 song (194) at the press, his attack voice now and then: the other weapons' rule (`sub_08022DEC` as `sub_080221CC`) |

### 20.2 Built

- **`weapons.c`** (the section at its end): `struct Wv` (IWRAM 0x030065B8-0x030065BF, lane W's reserve): the whip's clock,
  its crouch and facing at its start; `sw_whip_begin` (refused while one is out), `sw_whip_tick` (its clock a frame,
  gone at its animation's total; ended if the weapon in his hands is no longer a whip), `sw_whip_pose`, `sw_whip_end`.
  `sw_draw` draws it by the plain rule (kind 0; 32 x 32 parts as two 32 x 16 pieces, 16 of lane W's tiles) with its own
  crouch and facing, with no attack state needed.
- **`soma.c`**: `swing_start` with a class-5 weapon begins the whip in place of the attack state (its worth from
  `combat.c` `sc_whip_worth`, a marked lane-W hook; its sound as every swing's, `soma_snd`; the charged swing's
  `soma_chg_take` as every swing's) and returns; `swing_step` runs its clock as W.t when no attack state runs, with its
  own facing and crouch for `sw_box`, so its box, hits (lane R's re-hit wait), blocks and hatches (`swing_clip`) are a
  swing's. Samus's code taking his body ends it (`carried_begin`). His animation, movement and state are left alone.
- **`mirror.c`**: the mirror's whip is drawn (it was left out). Its attack is still lane S's: an attack state with the
  Knife's swing (the brief asked for its picture; see 20.4).

### 20.3 Measured

| Run (VERIFIED, this session) | Result |
|---|---|
| `castle.py`, vanilla, `after`: tap, crouched, in the air, held, pressed every 4 frames, walking, facing right, turning, standing up | the station's picture equal to the castle's on every frame of all nine runs (the whip drawn 15 frames, 45 when pressed again); its box equal on every frame; the station's attack state never on; his animation equal but on two frames (the air run's landing, the walk's first frame: the jumps and walk starts differ, `m4-soma-combat.md` 2.3) |
| `mirror.py --plain` (the SA-X fight, the mirror with Valmanway) | 174 of 175 frames equal to Aria's drawing at the mirror's step (the other: its clock had reset, the step unknown) |
| Frame margin, MARS demo base, Sector 1's tube room (`SOMA_PROF_BURN`: N more lines in his update every frame) | the whip: no lag at +70 lines, a lag at +80 (tap, frame 13); the Short Sword: no lag at +80, a lag at +90. So its heaviest frame leaves about 70 lines, some 10 less than a sword's |
| The lag probe in Main Deck room 8 (`notes_1119c.py lag`, `WEAPON=58`, MARS demo base) | no lag standing or crouched |

### 20.4 Checks, and what is left

- `soma-weapon-gfx` (and `-mars-demo`): Valmanway standing, crouched and facing right (15 runs). Mutation `whip` (SW_MUT=8:
  not drawn, as before) fails its three runs (15 frames each). VERIFIED.
- `soma-swing-reach` (and `-mars-demo`), new step: the whip at an enemy whose first column is its box's last (35 px, read
  from Aria's data) and one pixel beyond. The castle's Zombie steps toward him within a frame whatever its pinned place,
  so the castle's hits are held to Aria's rule over the Zombie's own places after each frame ([2, 10] and [2, 11] here);
  the station's Hornoad stays where it is held: [2, 10] at 35 px, none beyond, the rule's. Neither world's attack state
  runs. Mutation `whip` (`SOMA_MUT_WHIP_SWING`: swung as the Knife, as before) fails it (the attack state ran). VERIFIED.
- `soma-sax-weapons` `whip`: the mirror's whip in OAM on 10 frames or more of its attack (15); its box row by row as his
  (13 of 13). Mutation `whiphidden` fails it. VERIFIED.
- Run, this session: those checks and `soma-swing`, `soma-swing-mars-demo`, `soma-sax`, `soma-combat`, `soma-swingscale`,
  `soma-charge` PASS; `make test-unit` OK. Not run: the whole suite (lane I's), hardware.
- **Left, for the lead:** the mirror swings Valmanway in an attack state with the Knife's pose (it stands still under
  it); Aria's Soma, and now his, keep moving. On a ladder (the station's own) his attack turns him from the wall, and
  with no attack state he turns back the next frame; the whip keeps the first facing to its end (Aria's rule; INFERRED
  from the code, not tried). Not tried: a weapon change in the menu under the whip (it ends: `sw_whip_tick`).
