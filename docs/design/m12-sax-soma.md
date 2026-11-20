# M12: a Soma in the SA-X's place (Soma's round 5, lane S)

While Soma is the hero, the SA-X boss's first phase is a Soma (here "the mirror"): his own body's frames recoloured,
the set he wears when the fight begins, moving as he moves. Defeated, it kneels and Fusion's own monster and Ice Beam
Core-X follow, as before. Code: `src/soma/mirror.c`; checks `soma-sax`, `soma-sax-souls`; spikes
`tools/spikes/sax-soma/`.

Claims are tagged VERIFIED (measured or read here, how said), INFERRED or ASSUMED.

## 1. What was asked, and the Readings

The lead (`00-lead-directives.md`, ac4dbd9, ba8b2b1, a5016ec; `m8-orchestration.md` 13 item 7 and lane S's row):

- While Soma is the hero the SA-X boss's first phase is a Soma "recolored to red or black", using "the one he's
  wearing": his weapon, his souls and his figures, not the Doppelganger's other set.
- It moves as Soma does ("Move like Soma"): a new AI, not the SA-X's.
- Defeated, it becomes the SA-X's monster (phase 2), then the Core-X, as in Fusion.
- The SA-X's other appearances stay as they are (on MARS they do not occur).

Readings of this lane (for the lead to confirm in play):

- **Red, not black**: his colours mapped by their brightness to a dark red (white coat red, black hair black). One
  function (`recolour`); a black scheme is a change of three figures.
- **The weapon keeps its own colours** (Aria draws a weapon with its own palette; only his body is recoloured).
- **Its hits are worth Aria's own figure for that attack of his** (a swing his ATK, Aria's `sub_08021530` kind 3; a red
  soul Aria's `(STR x m / 10 + INT / 4 + 6m) / 16`; its touch its ATK, as an Aria enemy hurts by its attack), and they
  cost him what Aria's `DamagePlayer` takes for an enemy of that attack, on the station's boss scale:
  `2 x figure - DEF`, at least 1 (`numbers.h` BOSS_DMG_IN 1/1). A new Soma with the Knife: a swing 19 HP, the spear 27
  (VERIFIED: `probe.py` m3, `life.c`'s record of the two hits).
- **Its health is the SA-X's** (350, its touch 99, on vanilla and MARS alike: VERIFIED, read in both ROMs' primary
  sprite stats at 0x082E4D4C; 350 seen in the fight; not changed, as asked), on the bosses'
  scale against his attacks (`boss.c` `boss_id` now lists 0xC0: his swing takes ATK / BOSS_DMG_OUT_K 2). With the
  Knife (ATK 15) that is 47 swings; with the Broadsword (30) 24 (INFERRED from the scale). Whether that is right is the
  lead's to judge in play.
- **Every weapon and soul of his hurts it** (the SA-X is weak to freezing alone on vanilla, 0x40, and to the Charge
  Beam and freezing on MARS, 0x41: VERIFIED, the same tables): `boss.c` `boss_any_weapon` answers yes for the mirror,
  as for Mega-X, and one marked line each in `soma.c` `swing_hit` and `combat.c` `attack_box` lets any weapon and any
  soul through whatever the base's weakness. Lane R's table gives it its Ice weakness on top (its interface note: "his attacks on the SA-X boss
  sprite (0xC0) take its Ice weakness through swing_hit").
- **It reacts to his hits as he does** (Aria's flinch on the ground, the knockback in the air, `soma.c`'s numbers),
  whenever Fusion's stun timer says a hit landed (more than 3 of damage); its invincibility is Fusion's stun timer,
  as every boss's.
- **It kneels crouched** (Aria's 9 then 2: Soma has no kneeling frame of his own), flashing white every 4 frames from
  the kneel's second half to the monster's coming, where Fusion's SA-X flashes in its transformation's palette.
- **The monster and the Core-X are as they were with Soma** (not on `boss.c`'s list: his swings take ATK / 10 there;
  the monster is weak to the Charge Beam only, so only a heavy weapon hurts it). Not changed by this lane; a question for
  the lead (section 9).

## 2. How the fight goes

The SA-X's own set-up is kept: on MARS the Operations Deck (Main Deck room 13) loads its go-mode sprite data (MARS's
CheckEvent case 0x63: the infant Metroids at the required count; spriteset 84, the SA-X boss alone), the SA-X waits
hidden until he walks along the top-left ledge (mf `SaXBossWaitingToAppear`), the screen shakes, MARS's
`StartSaxFight` locks the hatches, and 80 frames later it shows itself (pose 0x45). VERIFIED (`probe.py`, the fight
reached with go mode poked).

From that frame the mirror holds the sprite. It comes in with his jump toward him, lands, and from then on:

- **On the ground**: it turns to face him; with him in its swing's reach (its weapon's own box over the whole swing,
  read from Aria's data when the fight begins) and level with it, it swings; nearer than the box's nearest edge it
  steps back (his back-dash if he has it); with him above and near it jumps toward him, first walking out from under a
  ceiling if one would stop the jump; at a distance (out of reach, up to 150 px, level) it throws his red soul, one
  chance in eight a frame, as long as its MP and the soul's count allow; else it walks toward him (a wall in the way is
  jumped). After each swing or throw it waits 14 to 45 frames (its reaction time).
- **In the air**: it steers toward him at his walking speed, holds A for 14 to 29 frames (his float at the top),
  takes Malphas's second jump near the top and then the Hippogryph's rise if he has them and he is still above, and
  swings in the air when he comes into reach.
- **Hit** (his attack took more than 3 health): Aria's flinch on the ground (27 frames, its walk running out at
  0.5 px a frame, animation 14) or Aria's knockback in the air (1.5 px a frame away, 2 px up; animation 17, then 19 on
  landing for 28 frames and 10), as `soma.c` reacts.
- **Frozen** (his Ice Missile souls): still, tinted ice blue, thawing as the SA-X thaws (3 a frame: mf
  `SaXUpdateFreezeTimer`).
- **Its MP** is his maximum when the fight began, 1 back every 64 frames (Aria's, `combat.c` `sc_mp_regen`).

Its movement is `soma.c`'s, number for number (walk 1.5 px a frame; the jump -4.95 px a frame; Aria's two-step gravity
and its second acceleration; the cut when A is let go; the float near the top; Malphas's -4.125; the Hippogryph's
-10 px a frame; the back-dash 3.59 px a frame less 0.156 a frame for 27 frames), and its animations are Aria's (the
walk's start, the walk, its stop, the turn, the take-off, the rise, the landing, the swing of its weapon's class and
its recovery, the throw, the back-dash, the hurt). VERIFIED for the jump: `soma-sax` step `moves`, its vertical speed
equals his frame for frame over the first 14 frames of the same jump; for Black Panther's dash (`soma-sax-souls` step
`blue`, 4 px a frame). The walk, the back-dash, the double jump and the Hippogryph use the same numbers but are not
checked one by one (INFERRED; the walk's 1.5 px a frame and the back-dash were seen in `probe.py`'s logs).

At 0 health the mirror ends: the sprite's pose becomes 0x51 and Fusion's own SaXBoss runs from there (the kneel,
two seconds, the transformation's sound and two more seconds, the monster's graphics and colours copied in, the
monster spawned at the sprite's place, the sprite gone); the mirror is drawn kneeling until the monster comes, and
gSaXData.screenFlag is kept 0 so that the SA-X's own picture never shows. The monster, its death and its Ice Beam
Core-X are Fusion's. VERIFIED: `soma-sax` steps `kneel`, `monster`, `corex`.

## 3. Measured first

### 3.1 The room, its OBJ tiles and palette rows

`tools/spikes/sax-soma/probe.py` (the check's start; OAM read every frame for 60 frames, the sprites, the clipdata):

- The fight is in **Main Deck room 13** in go mode: room 13's first sprite data (event 0x63) holds the SA-X boss at
  block (26, 16), spriteset 84, whose only sprite is the SA-X boss in gfx slot 0. MARS's doors of room 13 are 193 (top
  left, the arrival at (288, 703)) and 141 (bottom right). VERIFIED (read from the MARS-patched ROM through mf's
  `RoomEntryRom` and the spriteset table, `tools/spikes/soma-bosses/rooms.py`'s reader; and in the emulator: the SA-X
  boss is slot 1, pose 0x42, at (1696, 1088)).
- **With Soma as the hero, Fusion's OAM in phase 1 names palette rows 0, 3, 6, 8 and 9 and OBJ tiles below 0x140, 0x16E,
  0x200-0x20D, 0x220-0x226, 0x240-0x241 and 0x260** (his body and HUD, the minimap, the SA-X's own frame tiles 0x200
  on with row 8, its beam's tiles 0x240 on with row 9). VERIFIED (`probe.py` second, dump `after`).
- The SA-X's frames are copied to OBJ 0x200-0x23F by Fusion's TransferSamusGraphics, and its colours to row 8; the
  Soma unit replaces that routine while he is the hero (`soma_gfx.c` `sa_hero_transfer`), so with Soma the SA-X was
  drawn from whatever those tiles held. VERIFIED read (mf `in_game.c` TransferSamusGraphics; `patches.json`'s note)
  and seen (`probe.py` second: an orange Samus-shaped figure).
- Fusion's monster takes OBJ 0x240-0x3FF (28 copies of 0x200 bytes from 0x06014800, one a frame) and rows 9-12
  (0x70 bytes at row 9) only during its transformation (pose 0x54), when the mirror's weapon is not drawn. VERIFIED read
  (mf `SaXBossTransformingIntoMonster`).

So the mirror takes, in that room and only while it is drawn: **OBJ 0x200-0x23F** (the SA-X's own frame tiles) for
its body, **0x280-0x2EF** (rows 20-23, columns 0-15) for its weapon's 16 x 4 sheet, **row 8** (the SA-X's own) for its
colours and **row 10** for the weapon's, and **OAM matrix 23** for a heavy weapon.

### 3.2 The frame time of two Somas swinging on MARS

`tools/spikes/sax-soma/frametime.py`, the Soma mode's image (the MARS base) with the scanline probes (`soma.c`
SOMA_PROF, `mirror.c` MIRROR_PROF), both wearing Claimh Solais (the heaviest swing frame of `m8-soma-mode.md` 65.2);
he presses B on the frame the mirror's swing begins and every 48 frames; the SA-X's health and stun timer are kept up
so that the mirror is never knocked out of a swing; 1,200 frames counted by Fusion's 8-bit frame counter against the
emulator's. VERIFIED (run here, 2026-11-19; `build/sax-soma/frametime-*.json`, a row per frame):

| Image | Main-loop frames missed | Frames both swing clocks ran | His update, most | The mirror's step | Its drawing |
|---|---|---|---|---|---|
| Fusion's own SA-X (`SOMA_MUT_SAX_OLD`), first run | 32 of 1,200 | (none) | 15 lines | | |
| The mirror, first run (98e01bb's step) | 34 of 1,200 | 179 | 15 lines | 1 to 3 lines a frame (440 frames 1, 592 frames 2, 164 frames 3); 39 on its first frame | 4 lines at most |
| Fusion's own SA-X, final code | 39 of 1,200 | (none) | 15 lines | | |
| The mirror, final code | 34 of 1,200 | 179 | 15 lines | 1 to 3 lines a frame (446 frames 1, 598 frames 2, 152 frames 3); 11 on its first frame, 7 on two frames of its swings (row 6, where its blade met him: Fusion's damage path and his hit's sound run then, INFERRED) | 1 to 4 lines (4 on 109 frames) |

With SOMA_PROF_BURN (lines burnt at the end of his update): the mirror 0, 6, 10, 14, 18 lines: 34, 75, 87, 106, 133
frames missed; Fusion's SA-X 0, 10, 14, 18: 32, 88, 134, 183.

**So the frame time figure:** in the SA-X's room his own Claimh Solais swings already run past the frame on some of
their heaviest frames, with Fusion's SA-X as with the mirror (with the mirror 28 of the 34 misses fall on his swing
clock 2 and 3, the frame after the press: `weapons.c`'s turned picture, `m8-soma-weapons.md` 18); the mirror's own
cost is 1-3 scanlines a frame, about what Fusion's SA-X cost there (34 misses against Fusion's SA-X's 32 and 39 in two
runs: the SA-X's own fight varies from run to run), and its heavy
weapon costs nothing of the CPU (3.3). The 10-15 lines of margin `m8-soma-mode.md` 65.2 found in the docking bay are
not there in this room even before the mirror (INFERRED: misses at burn 0 with Fusion's own SA-X). The mirror's first
frame took 39 lines (its swing's reach computed row by row); it is now computed once a frame of the weapon's
animation, and the first frame takes 11. These figures are this branch's, with his frame's tiles still copied by the CPU; lane E's
round-5 branch makes his copy a DMA (`SOMA_DMA_TILES` the default: at most 3 scanlines in the V-blank instead of 14,
lane E's note `lane-E-r5.md`), which lowers his side of every frame here too. To be measured again on the merged
branch (`frametime.py`, both images). `soma-sax` step `fight` wants no frame missed over its fight (the Broadsword, both swinging): none was.

### 3.3 Why the mirror costs little

His own heavy weapon costs about 23 scanlines on its heaviest frame because the station has no room for a 32 x 32
cell in his two rows of OBJ tiles: `weapons.c` turns the picture in software (`m8-soma-weapons.md` 18). The mirror's
room has room: its weapon's whole sheet is copied once (2 KiB by DMA when the fight begins) and drawn as Aria draws
it, each part one OAM entry from the sheet, a heavy weapon's 32 x 32 parts turned by the hardware with OAM matrix 23
(double size). Its body's 2 KiB frame is copied by DMA in the V-blank only when its frame changes (as his), and its
step takes 1 to 3 scanlines (3.2): its wall and floor tests are `soma.c`'s `soma_clip_kind` (Fusion's tables, not
Fusion's ClipdataProcessForSamus), its search for open sky under a ceiling is made at most once every 32 frames, and
each hook in the shared files tests the mirror's on-byte (IWRAM 0x03006C41) before calling into `mirror.c` (with the
calls unguarded the lag-sensitive bot of `soma-boss-charge` failed once). The mirror's soul uses lane O's code (and its spear `combat.c`'s numbers), whose
cost is lane O's (about 2.5 scanlines a box test, `lane-O-r5-red-souls.md`).

## 4. The hook

One patch site: the primary sprites' AI table word of PSPRITE_SA_X_BOSS (0xC0), vanilla and MARS 0x0879A59C
(`patches.json` `soma-sax-boss`; the word 0x0801B251 on both: VERIFIED with `patchspec.py guard` on vanilla and mars,
and read). `mirror.c` `soma_sax_boss`:

- Samus the hero: Fusion's SaXBoss (0x0801B250), nothing else. If he swaps to Samus mid-fight the sprite is handed back
  to the SA-X's AI from a fall (pose 0x43). ASSUMED to work (a swap in that room was not tried).
- Soma the hero, poses below 0x45 (its set-up, MARS's go-mode test, the wait, the shake): Fusion's SaXBoss.
- The frame it shows itself (pose 0x45): the mirror is set up from his state (`begin`) and holds the sprite from then
  on: the sprite's place and facing written each frame, `NOT_DRAWN` kept (Fusion draws nothing for it), hidden and
  ignore-projectiles cleared, its immunity to projectiles cleared (the SA-X's spin jump sets it).
- At 0 health: the pose 0x51 and Fusion's SaXBoss again, every frame, to its end.

Everything Fusion does around a sprite still happens to it: its contact with him (Fusion's own collision code, through
SpriteUtilTakeDamageFromSprite), its stun timer, its freeze, its place on the screen.

## 5. The drawing

His body's frame (soma_gfx.c's pages, Aria's frame number from Aria's animation as the mirror plays it) is copied to
OBJ 0x200-0x23F: row r of the 64 x 64 picture (8 px) to tile row 16 + (r & 1), columns 8 (r >> 1) to + 7, so that each
16-px strip is two 32 x 16 entries. Eight entries, mirrored when it faces left. Its colours: his 16 recoloured into row
8 each V-blank (blended toward white for its hit flash and the transformation, toward ice blue while frozen). The
weapon: its sheet in rows 20-23 and its colours in row 10, its parts drawn as Aria draws them (`weapons.c`'s rule:
the animation's frame at the swing's row, each part's place from his centre, mirrored to the left), the heavy weapon
turned by matrix 23 from Aria's angle (-0x3000 by 0x980 or 0xCC0 a frame) and placed as `weapons.c` places it. The
mirror's entries come after his own and his souls' (`soma_gfx.c` `sa_hero_draw`), so he is in front of it.
VERIFIED: `soma-sax` step `drawn` (eight or more entries in 0x200-0x23F with row 8, the row's colours red); pictures
`build/test/soma-sax/drawn.png`, `kneel.png`.

## 6. The set and the figures

When the fight begins (`begin`): the weapon in his hands (`soma.c` 0x03006040), his red soul (`combat.c` Cmb +5), his
blue soul (Black Panther acts: section 9) and yellow soul (kept; not used), his abilities (`soma.c` +0x22: the back-dash, Malphas, the Hippogryph),
his figures as the unit computes them from what he wears (`combat.c` struct Bal: ATK with the yellow stat souls,
DEF, STR, INT) and his MP maximum. Kept for the whole fight: a set swapped by the Doppelganger afterwards changes him,
not the mirror. VERIFIED: `soma-sax` step `appear`.

## 7. Its swing: Fusion's sprite-to-hero path

Each frame of its swing the attack box of its weapon at that row (`weapons.c` `sw_box`'s rule on the mirror's weapon,
from its feet) is tested against his box as Fusion's collision tests a sprite's (`gSamusData`'s draw distances); once
a swing, if he is not invincible, he is turned to face it and Fusion's own SpriteUtilTakeDamageFromSprite(TRUE, slot,
1) is called for the SA-X's slot, the routine every sprite's contact hurts Samus through (on the station `life.c`
`soma_take_damage`). `life.c` asks `mirror_raw` what the hit is worth: the mirror's figure for that hit instead of the
SA-X's 99. So his flinch or knockback, his invincibility, his hit sound and voice, his death and its HUD are what any
sprite's hit gives. VERIFIED: `soma-sax` step `swing` (a hit counted by `life.c`, the raw figure 30 = the mirror's ATK
with the Broadsword, the cost 49 = 2 x 30 - 11, his HP down by 49).

## 8. Its red soul

### 8.1 The interface with lane O

Agreed in the shared notes (`lane-S-sax-soma.md`), proposed to lane O on 2026-11-19; lane O has since proposed a fuller
owner record (`lane-O-r5-red-souls.md`: `reds_owner(&o)`, the soul, place, tiles, matrices, row and a hit callback),
which lane S accepted as the form to replace this one once it is on a merged branch. As built on this branch:

- The mirror throws his red soul with lane O's own entry points (`souls.c` `souls_red_kind`, `_begin`, `_step`,
  `_draw`, `_transfer`) on its own six `struct Spear` (EWRAM 0x02019D00; slots 4 and 5 only, so that the bone's OAM
  matrix 31 - k never meets his slots 0-3).
- Around each call `struct Mh` +0 (IWRAM 0x03006C40) is 0xA5 and `soma.c`'s S_X, S_Y hold the mirror's place (put back
  after). While it is 0xA5: `combat.c` `sc_red_hits` and `sc_stone_hits` hand the box to `mirror_red_hits` (the box
  against him, the soul's figure for the mirror's STR and INT), and `missile_box` (`souls.c`, `reds.c`) and Bomber
  Armor's screen blast (`reds.c` `th_screen_pb`) break nothing. Five marked lines in lane O's files, one in each of
  those functions.
- The rule for lane O's souls: read the owner only through S_X, S_Y, RED_SOUL and the slot; hurt only through
  `sc_red_hits` and `sc_stone_hits`; break blocks only through `missile_box`. No soul of lane O's is known that does
  not keep it (read: the Merman's mouth, the Crow's circle and Cockatrice's place read S_X, S_Y, which the mirror's
  place fills); one that did would need a skip in `mirror.c` (not built).
- It throws only while he wears the same red soul (lane O's step ends a slot whose kind is not his worn soul's), and
  its soul shares his souls' tiles and row 2 (the same soul's pictures). Both go with lane O's owner record.

VERIFIED: `soma-sax-souls` (his red soul the Skeleton: the mirror's slot holds lane O's kind 0x11, the bone hurts him
for 2 x 32 - 11 = 53, his own slots threw nothing).

**State a soul keeps outside its slot** (raised by the coordinating session before the merge). Read on this branch
(a5016ec's `souls.c` and `reds.c`, VERIFIED by reading every per-slot index): no soul keeps state of its own by slot
index outside the slot, but for two shared things of `combat.c`'s:

- the Skull Archer's arrow stops when `combat.c` struct Cmb's hit mask of its slot k changes (`reds.c`, `HIT_MASK[k]`,
  0x03006210 + 4k). For the mirror's slots 4 and 5 that is his slots' mask: the mirror's arrow does not stop on him
  (its hits go to `mirror_red_hits`, which keeps no mask) and would stop if his own slot 4 or 5 met a sprite then;
- the Axe Armor's pictures take OAM matrices 26-31 by angle over the slots of the array they are given: his axes and
  the mirror's, out at once, can take the same matrix.

Both are slight, both in play only while he and the mirror throw the same soul at once, and both go with lane O's
owner record (its hit callback decides the arrow's stop; mtx0 gives the mirror matrices 17-22). **Lane O's round-5
souls** (on lane O's branch: the Ghost, the Tiny Devil and later ones) keep a trail and a fraction at 0x03006600 + 8k
and 0x03006630 + 2k, picture frames at 0x0300675C + 4k and a target at 0x03006774 + k, by slot index (lane O's notes).
After the merge the mirror's slots 4 and 5 would share his slots 4 and 5's. The mirror gets its own copy: **IWRAM
0x03006C60-0x03006CBF** (lane S's range, 96 bytes: 16 a slot for slots 0-5, in lane O's own order: +0 the trail, two
u32; +8 the picture frames, u32; +0xC the 16.16 fraction, u16; +0xE the target, u8; +0xF spare), reserved now and given to lane O's code by a pointer in its owner record (asked of
lane O, 2026-11-19). Until `reds_owner` is merged nothing writes it; on this branch no soul the mirror can throw
uses that state (the round-5 souls are not on it).

**The owner record as lane O built it** (agreed 2026-11-20; committed on lane O's branch `claude/r5-souls-red-3f0d7b`
at ffe0269, `m8-soma-souls.md` 14.13 there, its check `soma-reds5` step O; not on this branch): `reds.c` `void reds_owner(const struct RedOwner *o)`, set before and cleared (0) after the mirror's calls,
the pointer kept at IWRAM 0x03006DC0 (lane O's). `struct RedOwner`: +0 the six slots (`struct Mir` +0x100), +4 six u32
hit masks (the mirror's hit sets bit 0 when a box meets him: **IWRAM 0x03006CC0-0x03006CD7**, lane S's range, reserved),
+8 the side state (0x03006C60), +0xC the hit callback (`worth` bit 31 = Cockatrice's freeze), +0x10 the hero's middle in
whole px (what seekers aim at), +0x14 tile0 0x300, +0x16 mtx0 17, pal 11, +0x18 the soul the slots run. S_X and S_Y are
still swapped to the mirror's place around the calls. While it is set: `sc_red_hits` and `sc_stone_hits` call the
callback; no block or hatch breaks; `souls_red_step` ends a slot only if its kind is not the owner's soul's; the arrow,
seekers and the web stop on the owner's mask; `reds.c`'s kinds draw at tiles 0x300-0x31C and 0x320-0x33C, row 11,
matrices 17-22 (a slot's own 22 - k). `souls.c`'s Bat, bone, Merman and Cockatrice still draw in his tiles, row 2 and
matrix 31 - k (their hits and blocks are the owner's). **The switch, once both branches are merged** (lane I or lane S):
`mirror.c` fills the record in `begin`, calls `reds_owner(&o)` / `reds_owner(0)` where `own_begin` / `own_end` set the
owner byte, its callback calls `mirror_red_hits` and sets mask bit 0 on a hit; the five owner-byte lines in lane O's
files go; `soma-sax-souls` is the test (and the mirror may then throw whatever its own set holds, not only the soul he
wears).

### 8.2 The Winged Skeleton's spear

`combat.c`'s own soul (not one of lane O's entry points: its step is inline in `sc_souls_step`). `mirror.c` flies
the mirror's spear by `combat.c`'s numbers (12 px in front, 27 up, 4 px a frame, -1 up, 1/8 down; stuck 34 frames,
blinking) and draws it as `combat.c` does (OBJ 0x80-0x83 and 0xA0-0xA3 from the soul's sheet, row 2, matrix 31 - k,
turned one unit a frame). VERIFIED: `soma-sax` step `soul` (19 = (10 x 45 / 10 + 11 / 4 + 270) / 16; 27 = 2 x 19 - 11).
The Slime and Mandragora (`combat.c`'s other two) are not built for the mirror: it throws nothing for them.

## 9. Not done, and questions for the lead

- **His blue soul: only Black Panther acts for the mirror** (far from him, more than 64 px, it dashes at his dash's
  4 px a frame with Aria's 3, 1 MP every 30 frames: VERIFIED, `soma-sax-souls` step `blue`). The guardian souls
  (Buer's wheels, the Giant Ghost, Flying Armor's body, Shadow Knight) need the soul code to take an owner as the red
  souls do (lane O2's files); the other movement souls (Flying Armor's float, the Giant Bat) are the mirror's own
  movement, a small piece each (a float was written and taken out again for want of a check).
- **The Slime and Mandragora** (above), and red souls of lane O's that read his state another way (none known).
- **Its sounds**: none of its own (its swing, jump, voice). His sound groups are his; the mirror's would interrupt them.
- **The monster and the Core-X's scale**: as before with Soma (not on `boss.c`'s list, only a heavy weapon hurts the
  monster). Question: should the monster and its core take his attacks on the bosses' scale, and every weapon of his?
- **His armour's resistances** to the mirror's elements (its weapon's, its soul's): not applied (the station has never
  applied his armour's resistances; `m8-soma-mode.md` 47).
- **The LEVEL UP sign** comes at the mirror's 0 health (`hero.c` gives the kill's experience: Fusion's own figure for
  the SA-X boss), its world-stop overlapping the kneel; the monster's graphics overwrite slot 7 during the
  transformation, where the sign may still stand (seen once in `kneel.png`: the sign whole there; not measured over the
  transformation).
- **A swap to Samus during the fight**: handed back to the SA-X's AI (section 4), not tried.

## 10. Checks and mutations

| Check | Steps | Mutations (`SOMA_SAX_MUTATE`) |
|---|---|---|
| `soma-sax` | jump, appear, drawn, moves, swing, soul, fight, kneel, monster, corex, canary | `old` (SOMA_MUT_SAX_OLD: Fusion's SA-X) fails appear; `draw` (SOMA_MUT_MIRROR_NO_DRAW) fails drawn and kneel; `float` (SOMA_MUT_MIRROR_FLOAT: the jump with a gravity of 1/8 px) fails moves; `swing` (SOMA_MUT_MIRROR_SWING) fails swing; `figs` (SOMA_MUT_MIRROR_FIGS: its hits worth Fusion's 99) fails swing and soul; `soul` (SOMA_MUT_MIRROR_SOUL) fails soul; `kneel` (SOMA_MUT_MIRROR_NO_KNEEL) fails kneel and monster |
| `soma-sax-souls` | appear, blue (Black Panther's dash), soul (lane O's Skeleton) | `old` fails appear; `blue` (SOMA_MUT_MIRROR_NO_BLUE) fails blue; `soul` fails soul |

VERIFIED: each mutation run (`build/sax-mut-*`, on the final code) failed at exactly the steps named, and the
unmutated checks pass. The full suite (`make test JOBS=10`) on 98e01bb: 222 unit tests OK, 280 of 282 emulator checks
PASS; `fusion-elevator` (an image without the hero units: none of this code is in it) and `soma-walk` were stopped by
the runner's 60 s wall-clock limit with the machine at a load of about 60 (other lanes' emulators); both passed when
run again alone (`build/test-rerun`), so all 282 pass. The working tree's Soma mode image is byte-identical to 98e01bb's (the mutation switches only).

## 11. Resources (also in `m3-heroes.md` 6)

| What | Where | When |
|---|---|---|
| Patch site | Fusion word 0x0879A59C, every base (`soma-sax-boss`) | always (images with the hero units) |
| IWRAM | 0x03006C40-0x03006C4F `struct Mh` (lane S's round-5 reserve 0x03006C40-0x03006D3F, `r5-ram.md`) | always; Fusion's start-up clears it |
| IWRAM | 0x03006C60-0x03006CBF: the mirror's copy of lane O's round-5 per-slot side state (8.1) | reserved; used once `reds_owner` is merged |
| EWRAM | 0x02019C00-0x02019DFF `struct Mir` (its six `struct Spear` at +0x100) | from the mirror's coming; 0x02019E00-0x02019FFF the checks' canary |
| OBJ tiles | 0x200-0x23F (body), 0x280-0x2EF (weapon sheet); its red soul his souls' 0x80-0x9C, 0xA0-0xBC | Main Deck room 13 in go mode, while the mirror is drawn |
| OBJ rows | 8 (body), 10 (weapon); its red soul row 2 | the same |
| OAM matrices | 23 (heavy weapon); 26-27 (its red soul's slots 4-5) | the same |
| Shared files | `soma.c` (swing_hit), `combat.c` (sc_red_hits, sc_stone_hits, attack_box), `souls.c` and `reds.c` (missile_box, th_screen_pb), `boss.c` (boss_id 0xC0, boss_any_weapon), `life.c` (soma_take_damage: mirror_raw), `soma_gfx.c` (sa_hero_draw, sa_hero_transfer, soma_update_graphics) | one marked line or block each |
