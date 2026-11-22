# M12: a Soma in the SA-X's place (Soma's rounds 5 and 6, lane S)

While Soma is the hero, the SA-X boss's first phase is a Soma (here "the mirror"): his own body's frames recoloured,
the set he wears when the fight begins, moving as he moves. Defeated, it kneels and Fusion's own monster and Ice Beam
Core-X follow, as before. Code: `src/soma/mirror.c`; checks `soma-sax`, `soma-sax-souls`, `soma-sax-slime`,
`soma-sax-mandragora`, `soma-sax-monster`, `soma-sax-kick`, `soma-sax-blues`, `soma-sax-gomode`, and round 6's third batch's
`soma-sax-knock`, `soma-sax-swap`, `soma-sax-weapons`, `soma-sax-time`, `soma-sax-morph`, `soma-sax-omega`
(`tools/emu_checks/soma_sax6c.py`), and the final playtest batch's `soma-sax-air` (`tools/emu_checks/soma_sax6d.py`);
spikes `tools/spikes/sax-soma/`. Section 12 is the second
night's work (its Slime and Mandragora, Buer and Flying Armor, its sounds); section 13 is round 6's (the monster hurt
only by his charged strikes and the Core-X only by his red souls, the lead's rule; the mirror's dive kick; what is left
for the mirror); section 14 the lead's answers for the mirror (its Catoblepas petrifies him, its Alura Une and
Persephone heal the SA-X); section 15 go mode in the playtest images and a go-mode save; section 16 the lead's notes
from playing the second batch's image (its knockback, its set mid-fight, every weapon class, its Cockatrice and
Chronomage, its passage to the monster, the SA-X's picture in the Omega's cutscene); section 17 the final playtest
note on the mirror (it stays on the screen, and its attacks from above are shown first).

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
  the lead (section 9). **Answered by the lead on 2026-11-20 and built in round 6: section 13.**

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
(double size until 2026-11-21; since then without, as Aria's, and every part: `m8-soma-weapons.md` 19). Its body's 2 KiB frame is copied by DMA in the V-blank only when its frame changes (as his), and its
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
turned by matrix 23 from Aria's angle (-0x3000 by 0x980 or 0xCC0 a frame) and placed as `weapons.c` places it (since
2026-11-21 every part of the frame, Death's Sickle's three, with no double size, so a part's corners are cut at its
32 x 32 box as Aria's: VERIFIED equal to Aria's drawing on every turned frame, `m8-soma-weapons.md` 19). The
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

- **His blue soul: Black Panther, Buer and Flying Armor act for the mirror** (section 12 for the last two). Not for
  the mirror: the Giant Bat (a bat cannot attack, and its picture is his body's own bat frames: the mirror's AI has no
  use for it in this room), the Giant Ghost (on the station the ghost hurts nothing, `m8-soma-mode.md` 26: for the
  mirror it would be a picture only), Shadow Knight and round 5's companions (Witch, Bone Pillar, Cagnazzo, Big Golem:
  lane O2's `souls.c`/`blues.c`; one companion's state at a time in lane O2's RAM, so the mirror would need an owner
  interface there as lane O's red souls have), Catoblepas (its breath and clouds are lane O's `souls.c`, without an
  owner).
- **The Slime and Mandragora**: built (section 12). Red souls of lane O's that read his state another way: none known.
- **Its sounds**: built (section 12): his swing, jump, landing, back-dash, Hippogryph, the dash, the hit, Mandragora's
  and Buer's songs, on the SA-X's own sound group. Not his voice (his own), not the Slime's throw (combat.c plays none).
- **Its Mandragora's figure and reach** (question for the lead): Aria's rule gives a new Soma's mirror a scream of
  figure 175 (multiplier 400), 339 HP at DEF 11, against 111 for its Slime and 27 for the spear; over Aria's own box
  (128 x 128 px about it). His Mandragora reaches the whole screen since 2026-11-20 (lane O builds it) and does a power
  bomb's damage (2026-11-19); for the mirror's, the whole screen could not be dodged. Kept to Aria's figure and box
  until the lead says.
- **The monster and the Core-X's scale**: as before with Soma (not on `boss.c`'s list, only a heavy weapon hurts the
  monster). Question: should the monster and its core take his attacks on the bosses' scale, and every weapon of his?
  **Answered (the lead, 2026-11-20): "SA-X Monster should only be damaged by charged weapon strikes, Core X should only
  be damaged by red souls"; built in section 13, the scale a Reading there.**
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
| `soma-sax` (section 12) | sounds (after swing) | `silent` (SOMA_MUT_MIRROR_SILENT) fails sounds |
| `soma-sax-slime` (section 12) | appear (red soul the Slime, blue soul Buer), buer, slime, axe (Axe Armor, a reds.c kind: 12.5) | `buer` (SOMA_MUT_MIRROR_NO_BUER) fails buer; `slime` (SOMA_MUT_MIRROR_NO_SLIME) fails slime; `soul` (SOMA_MUT_MIRROR_SOUL) fails slime and axe |
| `soma-sax-mandragora` (section 12) | appear (red soul Mandragora, blue soul Flying Armor), armor, mandragora | `armor` (SOMA_MUT_MIRROR_NO_ARMOR) fails armor; `mandragora` (SOMA_MUT_MIRROR_NO_MANDRAGORA) fails mandragora |

VERIFIED: each mutation run (`build/sax-mut-*`, on the final code) failed at exactly the steps named, and the
unmutated checks pass. The full suite (`make test JOBS=10`) on 98e01bb: 222 unit tests OK, 280 of 282 emulator checks
PASS; `fusion-elevator` (an image without the hero units: none of this code is in it) and `soma-walk` were stopped by
the runner's 60 s wall-clock limit with the machine at a load of about 60 (other lanes' emulators); both passed when
run again alone (`build/test-rerun`), so all 282 pass. The working tree's Soma mode image is byte-identical to 98e01bb's (the mutation switches only).

Second night (section 12), VERIFIED on the final code: all sixteen mutation runs (the ten above, `silent`, `buer`,
`slime`, `soul` on `soma-sax-slime`, `armor`, `mandragora`; `build/sax-mut-*`) failed at exactly the steps the table
names and no other, and the four unmutated checks pass, run together (each with its own image folder).

## 11. Resources (also in `m3-heroes.md` 6)

| What | Where | When |
|---|---|---|
| Patch site | Fusion word 0x0879A59C, every base (`soma-sax-boss`) | always (images with the hero units) |
| IWRAM | 0x03006C40-0x03006C4F `struct Mh` (lane S's round-5 reserve 0x03006C40-0x03006D3F, `r5-ram.md`) | always; Fusion's start-up clears it |
| IWRAM | 0x03006C60-0x03006CBF: the mirror's copy of lane O's round-5 per-slot side state (8.1) | reserved; used once `reds_owner` is merged |
| EWRAM | 0x02019C00-0x02019DFF `struct Mir` (its six `struct Spear` at +0x100) | from the mirror's coming; 0x02019E00-0x02019FFF the checks' canary |
| OBJ tiles | 0x200-0x23F (body), 0x280-0x2EF (weapon sheet); its red soul his souls' 0x80-0x9C, 0xA0-0xBC; its Slime and Mandragora 0x300-0x30D, 0x320-0x32D (section 12); its blue soul's picture 0x240-0x247, 0x260-0x267 | Main Deck room 13 in go mode, while the mirror is drawn |
| OBJ rows | 8 (body), 10 (weapon); its red soul row 2 (the Slime and Mandragora row 11); its blue soul's picture row 9 | the same |
| Fusion sound | track group 5 (the SA-X's own), its header copy at `struct Mir` +0x1D0 | while the mirror runs the sprite |
| OAM matrices | 23 (heavy weapon); 26-27 (its red soul's slots 4-5) | the same |
| Shared files | `soma.c` (swing_hit), `combat.c` (sc_red_hits, sc_stone_hits, attack_box), `souls.c` and `reds.c` (missile_box, th_screen_pb), `boss.c` (boss_id 0xC0, boss_any_weapon), `life.c` (soma_take_damage: mirror_raw), `soma_gfx.c` (sa_hero_draw, sa_hero_transfer, soma_update_graphics) | one marked line or block each |

## 12. The second night: its Slime and Mandragora, Buer and Flying Armor, its sounds (2026-11-20)

The coordinating session asked for the rest of section 9's list that needs no answer from the lead: the mirror's Slime
and Mandragora, its guardian blue souls and its sounds. Lane O changes his Mandragora tonight (50 MP, the Power Bomb's
explosion at its end, the whole screen), so the mirror's Mandragora is its own code in `mirror.c`, not a call into
`combat.c`'s (which lane O is rewriting): only the cost follows the lead's ruling now, the reach is the question of
section 9. Everything here runs only while the mirror runs the SA-X sprite (`struct Mh` +1), so no image without the
mirror, and no frame of his outside the SA-X's room, does anything new.

### 12.1 The Slime and Mandragora

`combat.c`'s own red souls (not lane O's entry points), flown as `combat.c` has them from Aria (`m8-soma-mode.md` 23,
25, 36, 39), on the mirror's slots 4 and 5 with their own `on` values (0xE3, 0xE4: lane O's code never steps them):

- **The Slime**: made 12 px in front of the mirror and 26 px above its feet, 3 px a frame at 0x1000 plus a random 0 to
  0x3FF (mirrored when thrown left), a floor or ceiling 4 px ahead turns the angle to -angle, a wall to 0x8000 - angle,
  256 frames, gone off the room or 64 px off the screen; Aria's cost (20 MP) and limit (2 out). Its 8 x 8 box hurts him
  by Aria's red-soul figure for its multiplier, 140: figure 61 for a new Soma's STR 10 and INT 11, **111 HP** at DEF 11
  (VERIFIED, `soma-sax-slime` step `slime`: life.c's record raw 61, cost 111; the slime's steps 12.08 sub-pixels a frame,
  3 px, frame after frame; drawn from OBJ 0x300 with row 11). Its head and trail as `combat.c` draws them (the trail kept
  in `struct Mir` +0x190).
- **Mandragora**: made 16 px in front and 26 px above its feet; it screams for 28 frames and is gone at 71; its scream
  hurts him once a throw while he is in its reach (Aria's 128 x 128 px box). Its cost is **50 MP**, the lead's ruling
  for Mandragora of 2026-11-20 (Aria's record says 110). Figure 175 (multiplier 400), **339 HP** at DEF 11 (VERIFIED,
  `soma-sax-mandragora` step `mandragora`: MP 78 to 28 on the throw's frame, life.c raw 175, cost 339; its stalk drawn
  from OBJ 0x30C/0x30D with row 11). The AI throws it only while he stands in that reach (its centre 16 px in front, 26 px
  up; he at least 8 px inside it), and never from range. Its picture is `combat.c`'s table (MD_PIC, measured by
  `soma-pictures`), copied into `mirror.c` (keep the two alike); lane O's new end (the Power Bomb's explosion) is not
  the mirror's: whether the mirror's reaches the screen and ends that way is the question of section 9.

Both break nothing, as every soul of the mirror's. They have the mirror's own tiles (0x300-0x30D, 0x320-0x32D) and row 11,
so, unlike the spear and lane O's kinds, they are thrown whatever soul he wears. The tiles are lane S's own (`r5-ram.md`:
0x300-0x31C, 0x320-0x33C, row 11, given to lane O's owner record for the mirror's other red souls once it is merged);
one red soul is worn, so the two uses never meet.

### 12.2 Buer and Flying Armor

- **Buer** (`combat.c` guard_step's rule, Aria's: `m8-soma-mode.md` 24, 40): when he comes within 96 px (the AI; one
  frame in 8) the wheels come out; the radius grows 1 px a frame to 28 (shrinks 2 when going), the centre at its x rises
  from 16 to 20 px above its feet, the wheels turn 0x200 a frame, 1 MP every 12 frames; they go after a second of his
  being farther than 160 px, or at 0 MP. Each wheel's 20 x 20 px box hurts him by Aria's figure for Buer's touch,
  12 + 1 x INT / 2 (`combat.c` blue_worth): figure 17, **23 HP** at DEF 11 (VERIFIED, `soma-sax-slime` step `buer`:
  radius 28 reached, two entries from OBJ 0x240 with row 9 drawn, life.c raw 17 and cost 23). Aria's and his wheels
  break bomb blocks; the mirror's break nothing. Its songs: Aria's 0x1A5, and 0x92 the frame after. Buer's flames
  (`m8-soma-mode.md` 40) are not drawn for the mirror.
- **Flying Armor** (`soma.c`'s float, Aria's: `m8-soma-mode.md` 31, 37): held while the mirror falls toward him from
  more than 48 px away (the AI: his float is for the gaps), 1 MP every 12 frames held, acting from the frame after (as
  Aria's): 0.15625 px a frame off its fall before the gravity. Its fall then grows by 1/128 px a frame, as m8 31
  measured in Aria (VERIFIED, `soma-sax-mandragora` step `armor`: 46 frames floated as it came, 36 frames running at
  +8 in 1/1024 px a frame; the armour drawn from OBJ 0x240 and 0x244 with row 9, in front of it, its two cells by turns
  every 10 frames as `combat.c` draws his).

One blue soul is worn, so its picture is one at a time: the SA-X's own beam tiles 0x240-0x247 and 0x260-0x267 (rows
18-19; Fusion's SA-X shoots from them, and its AI does not run while the mirror holds the sprite: 3.1) and the SA-X's
beam row 9. Fusion's monster writes rows 9-12 and tiles from 0x240 at its transformation, after the mirror's last
frame.

### 12.3 Its sounds

Fusion's sound entries 600-609 (mf `SOUND_SA_X_*`: the SA-X's footsteps, landing, Screw Attack, beam, missiles, morph,
power bomb) all name **track group 5** (VERIFIED: read in mf's `sound/sound_entries.s`, and from the ROM: Fusion's
`sSoundDataEntries`, which follows `sMusicTrackDataRom` at 0x080A8D3C; the check reads entry 600's group in each image:
5). His own sounds use groups 2, 3, 4, 6 and 7 (`sound.c`). So the mirror's sounds are started on group 5, the
SA-X's own, which nothing else uses in that room while the SA-X's AI does not run: they never cut his. The start is
`sound.c`'s (an Aria song's header copied with its priority put on Fusion's scale, through Fusion's InitTrack, his
volume held each frame while the group plays the copy), with the mirror's own header copy (`struct Mir` +0x1D0).

Its songs, at the frames his are played: the weapon's swing song (its record +0x18) at each swing; his jump's (185) at
each jump and at its coming; his landing's (187) when it lands from a fall; the back-dash's (169); the Hippogryph's
(186); Black Panther's dash (154) the frame after a dash begins; the hit's (179) when he hurts it; Mandragora's (223) the
frame after its throw; Buer's two. Not his voice (it is his own), nothing for a double jump (his has none).

VERIFIED (`soma-sax` step `sounds`): its first song was 185 as it came; on the frame its next swing began, group 5's
track played the header at 0x02019DD0 (`struct Mir` +0x1D0) whose track pointers are the Broadsword's swing song's
(199, one track, from Aria's song table in the image). INFERRED, not measured by ear: the songs sound as his do (the
same headers and volume).

### 12.4 Frame time, checks

All of it runs only when the mirror wears those souls; the step adds a few loads a frame for the sounds (the waiting song,
the volume hold) and a song start per action. `soma-sax`'s fight (the Broadsword, both swinging) still missed no frame
of Fusion's main loop (VERIFIED, step `fight`: 0 missed in 139 frames). The two-heavy-swings measure of 3.2 run
again on this code (`frametime.py night 0`: both wearing Claimh Solais, the start's souls, so of this section only the
songs run): **39 of 1,200 frames missed** (34 before; Fusion's own SA-X 32 and 39 in two runs: within the runs'
spread), the mirror's step at most 13 scanlines (11 before, on its first frame: its first song's start), its drawing 4
(VERIFIED, `build/sax-soma/frametime-night.json`). Slime, Mandragora, Buer and the armour were not measured for frame
time (INFERRED small: a box test or two a frame, Mandragora's leaf copy of at most 20 tiles in the VBlank by DMA).

New checks `soma-sax-slime` (red soul the Slime, blue soul Buer, he at the arena's left end; and the step of 12.5) and `soma-sax-mandragora`
(red soul Mandragora, blue soul Flying Armor, he on the arena's floor as `soma-sax`), and the step `sounds` of
`soma-sax`; mutations in section 10. Each check now builds its own image folder (`build_variant` rebuilds in place
without a lock, and the four checks run at once in the suite: two sharing one folder once made a tracer exit).

The suite on the final code (`make test JOBS=10`, the machine at a load of 50-70 from other lanes' emulators): 222 unit
tests OK; 272 of 284 emulator checks PASS in the run; one worker's tracer died at `soma-combat-mars-demo` (a broken
pipe: the tracer gone under the load) and its ten remaining checks never ran, and `soma-walk` stopped with "tracer
exited". Those twelve (none of them reaches the SA-X's room; no shared file changed tonight) were run again with
`--jobs 4`: all PASS. So all 284 pass (VERIFIED, `build/suite-night2.log` and the rerun).

### 12.5 For the integration: a reds.c kind, and struct Mir's layout

Lane I merged this branch's ee97e47 with lane O's `reds_owner` (ffe0269) and made the switch of 8.1 (its merge
045f6a0). It asked for a check of the mirror throwing one of `reds.c`'s kinds, which had not run anywhere, and put the
mirror's `struct RedOwner` at `struct Mir` +0xC4..+0xDF. So:

- `soma-sax-slime` step `axe`: after the slime step, his red soul and the mirror's are set to Axe Armor (5, `reds.c`
  K_AXE 0x14), the mirror's slots emptied and its MP filled (test shortcuts); it throws the axe through lane O's code
  and it hurts him by Aria's figure for Axe Armor's multiplier, 60: figure 26, 41 HP at DEF 11 (VERIFIED: a slot held
  0x14; life.c raw 26, cost 41). Here it runs through the owner byte and his own tiles (8.1); after the merge, through
  `reds_owner` and the mirror's tiles 0x300 on.
- `struct Mir` +0xC4..+0xDF is kept free (`own[0x1C]`) for lane I's `struct RedOwner`; Buer's fields are at +0x1E0..
  +0x1FB. The Slime and Mandragora never call `reds.c` (only `solid()` and `mirror_red_hits`), so `reds_owner` set
  around them does nothing to them.
- Frame time measured by lane I on the merge of all seven lanes (b2160ae, `frametime.py`, MARS, 1,200 frames, before
  this section's code): the mirror 17 missed at burn 0 (48 at 6, 86 at 10), Fusion's SA-X 14 (49, 75); the mirror's
  step at most 12 scanlines, its drawing 4. Lane E's DMA copy of his tiles halved the misses (3.2's 34 and 32).

## 13. Round 6: the monster and its Core-X; the mirror's dive kick; what is left (2026-11-20)

The lead (`00-lead-directives.md`, "2026-11-20: round 6's questions answered"): "SA-X Monster should only be damaged by
charged weapon strikes, Core X should only be damaged by red souls". The plan's row (`m8-orchestration.md` 14.3, lane
S): that rule (with lane C's charged swing), and the mirror's leftovers of sections 9 and 12.

### 13.1 Measured first: Fusion's monster and Core-X with Samus

`tools/spikes/sax-soma/samus_monster.py` (new): the Soma mode's image (MARS base), New as SAMUS, go mode, the
Operations Deck, the SA-X woken and put straight into Fusion's kneel (its pose 0x51, health 0), so that Fusion's own
defeat path brings the monster; her kit then poked (beams `BEAMS`, every missile kind, 99 missiles), her energy held.
She faces it on the floor and fires each mode in turn; a line on every fall of a watched sprite's health. VERIFIED (run
here, `build/test/sax-soma/samus-*/log.jsonl`), and the stats read in both ROMs (Fusion's primary sprite stats at
0x082E4D4C, 14 bytes a sprite, vanilla and MARS the same for the three primaries; mf `sprite_data.c` agrees, and gives the
secondaries' (read there, vanilla only)):

| Sprite | Health | Contact | Weakness | Samus's fire, measured |
|---|---|---|---|---|
| The monster (PSPRITE_SA_X_MONSTER 0xC1) | 600 | 50 | the charged beam alone (1) | plain beam (Charge, Wide, Plasma, Wave): nothing in 400 frames; charged shot: 13, then 27 a frame for 8 frames (229), the next 243: **three charged shots** kill it; Charge Beam alone: 6 + 20, then 20 a shot (about 30 shots); missiles and super missiles: nothing |
| The Ice Beam Core-X (0xC2) | 1 | 1 | none | (nothing reaches it but through its eye) |
| its shell (SSPRITE_ICE_BEAM_CORE_X_SHELL 0x75) | 1 | 40 | none | her plain beam makes it send out X parasites (6 in 400 frames); charged beam and missiles: none |
| its eye (SSPRITE_ICE_BEAM_CORE_X_EYE 0x76) | 240 | 40 | missiles (8) | missiles (every kind held): 45 a hit, stun timer 17; plain and charged beam: nothing. Open 160 frames, then it shoots and shuts (mf `beam_core_x.c`, read), ignoring projectiles while shut |

So Fusion's own rule already is "the monster: the charged beam only; the Core-X: missiles only". INFERRED: a charged
plasma shot passes through and hits on each frame it overlaps (the 27s), which is why her full set kills it in three.

### 13.2 The rule for him, as built

`mirror.c` (lane S's file): `mirror_sax_rule(slot)` names a slot the monster (0xC1 or a part of it) or the Core-X
(0xC2, its shell or its eye; a secondary sprite answers for its primary, SpriteData +0x23). Two hooks, one marked block
each:

- `soma.c` `swing_hit`: `weak = mirror_sax_swing(slot, weak)`. The monster keeps its weakness (with the charged beam's
  bit) only while his swing is a **charged strike**, lane C's `soma_charged_strike()`: the charged swing, or any swing of
  a heavy weapon (Aria's class 1, which already counted as the charged beam, `m8-soma-bosses.md` 8.3). Any other swing
  meets it as a sprite it cannot hurt (Fusion's answer to her plain beam: lane R's `boss_turned`). **No swing hurts the
  Core-X** (its shell still sends out an X at his weapon, as at her beam: `boss_not_weak`, unchanged).
- `combat.c` `attack_box` (every soul of his: red, blue, the dive kick, the guardians, the familiars): `if (sw &&
  !mirror_sax_soul(slot, weak & ON_MISSILE)) sw = mk = 0`. **No soul hurts the monster** (Fusion's weakness let his blue
  souls, the kick and the guardians through: their "any weakness" includes the charged beam's bit, `m8-soma-mode.md`
  60); **only a red soul** (`ON_MISSILE`: `red_weak`, Mandragora's blast) **hurts the Core-X** (through its eye, as her
  missile). Killer Mantle follows (a red soul: its ordinary damage on the eye, nothing on the monster).
- `combat.c` `sc_red_target` and `sc_blue_target` (the seekers' and familiars' choice): the monster is no red soul's
  target, neither is any blue soul's; one line each.

The rule is written out rather than left to Fusion's weakness table, which agrees today for the swing and the red souls
but not for the other souls; the counters of `struct SaxRule` (IWRAM 0x03006C50-0x03006C57: swings refused, charged
strikes taken, soul hits refused, red hits taken on the Core-X) are for the checks.

**The scale** (Reading, for the lead to judge in play): the monster and the Core-X join `boss.c`'s list (`boss_id`
0xC1, 0xC2), as the SA-X's first phase and every other boss and Core-X are. So:

- **His damage out:** a charged strike on the monster is Aria's figure (his ATK after the elements: the monster is weak
  to Water, lane R's table) x 5 (lane C's charged multiplier) / `BOSS_DMG_OUT_K` 2, without lane R's x 3/2 (regular
  sprites only). VERIFIED (`soma-sax-monster` step `mcharged`): Durandal at level 1 (his swing's worth 68) takes 170, so
  600 health is 4 charged swings. INFERRED from the rule: a new Soma's Knife (15) 37 a charged swing, 17 swings; the
  Broadsword (30, heavy) 15 a plain swing (40 swings) or 75 charged (8). Samus at the same place: 3 charged shots with
  vanilla's beams, about 30 with the Charge Beam alone (13.1). His red souls are not changed by the scale (E10: a red
  soul takes Samus's missile's figure from a boss's sprite as from any other): a new Soma's spear takes 10 from the eye,
  24 spears for its 240, as Samus's plain missile (10); her best missile took 45 (6 missiles).
- **His damage in:** on the bosses' scale too (`life.c`, 2 x figure - DEF, `m8-soma-mode.md` 49). VERIFIED (step
  `mtouch`): the monster's touch (50) costs a new Soma (DEF 11) 89, where the Main Deck's area scale took 13 (the
  `scale` mutation's run). The Core-X's shell (40) likewise. This is the larger change of the Reading: the monster hit
  him for 13 before round 6.
- One line each to undo: `boss.c`'s two ids (the `scale` mutation is that change).

### 13.3 The mirror's dive kick (Kicker Skeleton)

The mirror wears his abilities (`soma.c` SomaState +0x22, copied when it comes); the back-dash, Malphas's double jump
and the Hippogryph acted for it, Kicker Skeleton's dive kick (bit 3, lane O2's `souls.c`, `m8-soma-souls.md` 10) did
not. The lead's playtest image starts a new Soma with Kicker Skeleton (round 6, lane I), so the mirror now kicks, by
`souls.c`'s numbers (Aria's, measured there), in `mirror.c` alone (no shared file):

- **When** (its AI): Aria kicks only after a double jump, and so does the mirror (its own flag, `struct Mir` +0x1FC, set
  by its double jump, cleared on landing and by the Hippogryph, as Aria's bit 2). On the ground, with Kicker Skeleton
  and Malphas, him level with it 64 to 140 px away and no ceiling over it, one decision in eight is a jump toward him
  meant for a kick (+0xBD), whose double jump comes at the top whatever his height. In the air after its double jump,
  when the kick's path meets his middle (him more than 16 px below, across 0.4 to 1 of the drop), one frame in two it
  kicks toward him.
- **The kick**: 4 px a frame across, 4.875 px a frame down with the second acceleration 0.125 (then its ordinary fall:
  VERIFIED, `soma-sax-kick`: 5.102 then 5.266 px a frame after its first two frames, Aria's measured 5.102 and 5.266),
  animation 38 (39 under 1 px a frame across); its box Aria's by the animation (38: [6, -8, 20, 16], 39: [-6, -4, 12, 16]
  px about its feet facing right) against him through Fusion's path, worth Aria's attack kind 2 for its STR (`STR x
  kinds[2] / 16`, its yellow soul's STR in: `combat.c` `sc_kick_box`'s rule). VERIFIED: a new Soma's figure 5, cost
  max(1, 2 x 5 - 11) = 1 (Aria's kick is weak).
- **After**: on the frame after it meets him, its rebound (-3.273 px a frame, -0.125, its double jump back, his jump's
  song, no cut until it lands: VERIFIED -3352/1024 then +232 a frame); landing from a kick, Aria's hard landing (19 for
  28 frames, then standing up), a hit taken there still knocks it.

`soma-sax-kick`: the same start, Kicker Skeleton and Malphas added to his abilities before the fight, he at the arena's
left end with his invincibility held at 0 (and put 100 px away again whenever it stands within 48 px, so that it
has the chance again): it kicks him, the figures above. Mutation `kick` (SOMA_MUT_MIRROR_NO_KICK) fails it. Frame time
not measured (INFERRED small: one box test a kick frame).

### 13.4 What is left for the mirror (not built: written up)

His blue souls act for him on the station (lane O2's rounds 4 to 6); for the mirror only Black Panther, Buer and Flying
Armor do. What the others would take, grouped by what they need (effort ASSUMED):

- **Need an answer from the lead first** (what the soul does to him):
  - **Catoblepas** (9): its breath's clouds freeze or petrify what they touch (Fusion's Ice Missile freeze, `m8-soma-mode.md`
    61). Thrown by the mirror they would meet him: should he be frozen (he has no frozen state of his own; Fusion
    freezes no Samus), slowed, or only hurt?
  - **Alura Une** (17) and **Persephone** (round 6): each heals the user (its HP while held; the drain's 5 a frame of a
    sprite with health). For the mirror that is the SA-X's health: should the boss heal, and by what scale?
  - **Giant Ghost** (6): on the station the ghost is a picture whose body is his Screw Attack (it kills Rippers,
    `m11-soma-elements.md` 10). For the mirror: a picture only, or should its body hurt him?
- **Need an owner interface in another lane's file**, as lane O's `reds_owner` gave the red souls (`m12` 8.1): the
  companions of `blues.c` (Witch 5, Bone Pillar 10, Cagnazzo 11, Big Golem 12, lane O2c's 14 and 16, Imp 22, Alastor
  23, Death 24, the Devil family of round 6) and `souls.c`'s Shadow Knight (13). Each keeps one companion's state in
  lane O2's IWRAM (`struct Cd`, 0x03006C00-0x03006C3F) and takes a free sprite graphics slot (`combat.c`
  `sc_gfx_slot_held` answers "every slot" in this room). The mirror's companion needs its own state (about 64 bytes:
  lane S's 0x03006CD8-0x03006D3F would hold it), a target that is him and hits through a callback (as `own_hit`), and
  OBJ tiles and a row in room 13: 0x340-0x3FF (sprite graphics slots 5-7 of spriteset 84, which holds only the SA-X in
  slot 0) and row 12 look unused while the mirror runs (ASSUMED: to be measured as 3.1 measured the rest). About 0.5 aw
  for the interface and the first companion, then a little per companion; to be agreed with lane O2.
- **Need only `mirror.c`** (could be built next, no question): **Final Guard** (7: a guard pose, its sprite immune to
  his attacks while held, 1 MP a frame), **Medusa Head** (15: held in mid-air), **Great Armor** (8), **Sky Fish** (its
  prayer: STR up), the **Giant Bat** (2: its flight; it cannot attack, so the AI has little use for it here), and his
  **slide** (an ability, bit 1: the mirror does not slide; Aria's slide hurts nothing). Water souls (Undine, Skula)
  have no water in this room.

### 13.5 Checks and mutations

| Check | Steps | Mutations (`SOMA_SAX_MUTATE`) |
|---|---|---|
| `soma-sax-monster` | appear (Durandal, a class-0 sword; blue soul Buer), then the mirror's health 0 and his record given the charged swing; monster; `mplain` (three plain swings beside it: nothing taken, the rule refused them), `mcharged` (B held 70 frames beside it: the charged swing takes Aria's figure x 5 / `BOSS_DMG_OUT_K`, once), `mred` (his spear meets it, `boss_turned`'s count: nothing taken), `mblue` (Buer's wheels about him: nothing taken, the rule refused them), `mtouch` (its touch, his invincibility let go: 2 x 50 - DEF); `core` (its health 1, a charged swing: the Ice Beam Core-X); then the core held before him and its eye turned to him: `cblue` (Buer's wheels on the eye: nothing taken, refused), `cswing` (a charged swing at the eye: nothing, refused), `cred` (his spear at the eye: 10, `SOMA_RED_MISSILE`) | `rule` (SOMA_MUT_SAX_RULE_OLD: Fusion's weakness alone) fails mblue and cblue; `swing` (SOMA_MUT_SAX_ANY_SWING) fails mplain (and mcharged: the press's plain swing hits first); `scale` (SOMA_MUT_SAX_SCALE_OLD) fails mcharged and mtouch; `nored` (SOMA_MUT_SAX_CORE_NO_RED) fails cred |
| `soma-sax-kick` | appear (Kicker Skeleton and Malphas added to his abilities), `kick` | `kick` (SOMA_MUT_MIRROR_NO_KICK) fails kick |

The rigs (VERIFIED needed): the monster is followed (he is put beside it each frame, on the arena's middle side,
chosen once a step so that no turn cuts a held B); the Core-X, which comes to sit on him, is held at a place before him
(its x and y written each frame) and its eye's turn (its work1) held toward him, since the eye turns only 1/128 of a turn
a frame and not always the short way. VERIFIED on this branch: both checks pass; each mutation's run
(`build/sax-mut-*`) failed at the steps the table names and no other; `soma-sax`, `soma-sax-souls`, `soma-sax-slime`
and `soma-sax-mandragora` pass on this code (run together, `build/sax-fam`).

The suite on the final code (`make test JOBS=6`, 824a629, the machine shared with two other lanes' suites, load 8-16):
**243 unit tests OK, 349 of 349 emulator checks PASS** in one run (347 before + `soma-sax-monster` and `soma-sax-kick`),
no SKIP, no load timeout, so nothing re-run; `soma-boss-charge` and `soma-lag` (the frame-sensitive ones) among them
(VERIFIED, `build/suite-r6-laneS.log`). `make samus-mode` 64eee42b3a87c3d14fe0858f63e4a9d07bc63ab5, `make demo`
86ea27a6e2389f80f331f4656dfe15a8368e52ed. Test images removed.

### 13.6 Resources (also in `m3-heroes.md` 6)

| What | Where | When |
|---|---|---|
| IWRAM | 0x03006C50-0x03006C57 `struct SaxRule` (lane S's round-5 leftover 0x03006C50-0x03006C5F; 0x03006C58-0x03006C5F still unused) | the rule's counters, written whenever his attack meets the monster or the Core-X; Fusion's start-up clears it |
| EWRAM | `struct Mir` +0xBD (was a pad: a jump meant for a kick), +0x1FC..+0x1FF (were pads: may kick, the rebound, kicks, kicks that hurt him) | inside struct Mir's 0x200 bytes |
| Shared files | `soma.c` (swing_hit: one block), `combat.c` (attack_box: one block; sc_red_target, sc_blue_target: one block each), `boss.c` (boss_id: 0xC1, 0xC2) | marked "Lane S, round 6" |

No patch site, OBJ tile, palette row or OAM matrix is new. Lane S's 0x03006CD8-0x03006D3F is still unused.

## 14. The lead's answers for the mirror: Catoblepas, Alura Une and Persephone (2026-11-20, the quick batch)

The lead (`00-lead-directives.md`, "round 6's questions answered; a quick batch before the next playtest"), on 13.4's
questions: Catoblepas "Freeze Soma"; Alura Une and Persephone heal the SA-X, "Yes"; "Giant Ghost should reflect
projectiles"; and on 13.2's scale, "Keep that". The coordinating session's Readings: the freeze is Aria's petrified
player, freed by wiggling, as Yakuza's hold; the heals by Aria's rule on the SA-X's own health, scaled as its damage
is; the ghost sends his thrown weapons and red souls back at him. This section builds the first two; the ghost is 14.4.

### 14.1 Catoblepas: Soma petrified, as Aria petrifies its player

**Aria, read and measured first.** Read (cvaos `code_080211F0.c`): a hit whose element has the stone bit (and that his
resistances do not stop) sets his ailments' bit 2 (player block +0x14) and the stone count (+0x1A) to the table's 15
(0x080E1338 [2]: 15, song 177; the read table's other rows are poison's and curse's 600-frame timers), with song 0x198;
while the count is not 0, each newly pressed A, B or direction takes 1 off (`sub_08021994`; song 0xB0 on an odd count
left), and at 0 he is free (song 0xAF, four pieces); a hit on him meanwhile costs twice (`sub_08021654`: the cost x 2
before its floor of 1); there is no timer. The hurt path puts his player entity in state 15 (+0x0A) with flags +0x10 |
0x80 (`code_08014548.s` at 0x0801B414). Measured (`tools/spikes/sax-soma/aria_stone.py`, the soma-combat lab's image,
his ailment and state set as the hurt path sets them; VERIFIED, `build/soma-combat/stone-player-b/rows.json`): in
state 15 he does not move (RIGHT held 30 frames, A held 20: x and y unchanged), a held key counts once, each new press
takes 1 off, he is drawn in animation 73 while bit 1 of the count is set and 74 otherwise, and the frame after the
count reaches 0 he is in state 0 and walks. With the ailment alone (his state not 15) he walks and jumps as ever: the
hold is the state, not the bit.

**The mirror's Catoblepas** (`mirror.c`, its own copy of `souls.c`'s rules, m8-soma-mode.md 61): on the ground, with him
12 to 80 px before it and level, one decision in four, it breathes (state MS_BREATH: it stands, Aria's animation 53, 1
MP every 4 frames); a cloud every 5 frames 16 px before it and 28 px up, moving by `souls.c`'s figures for 25 frames
(the table's vertical speeds, read from the Aria half); each cloud's 20 x 20 box meeting him hurts him by Aria's blue
touch (10 + 10 / 8 x INT / 2) through Fusion's path and **petrifies him**. The breath ends once he is petrified, after
45 frames, or without MP (its clouds end with it, as his); then 90 frames before another. Its clouds are drawn from the
cloud sprite's animation 0 (by each one's age) out of its sheet, copied to OBJ 0x340-0x34F, 0x360-0x36F, 0x380-0x38F
and 0x3A0-0x3AF (rows 26-29, columns 0-15) with row 13. INFERRED free in the SA-X's room while the mirror runs: its
spriteset loads only the SA-X's graphics slot 0; `combat.c`'s free-slot rule gives the LEVEL UP sign and the element
effects the highest free slot, 7 (0x3C0-0x3FF, row 15); Fusion's own OAM there named nothing above 0x27F (3.1).

**Soma petrified** (`struct Stone`, IWRAM 0x03006C58-0x03006C5F): `soma.c` `soma_update`, after Yakuza's hold: while it
is on, his keys are withheld (his fall and his hit's knockback go on; a charge is dropped), `mirror_stone_frame` counts
the new presses of A, B and the directions (Fusion's newly pressed keys) off Aria's 15 and draws him in Aria's 73 or 74
by the count's bit 1 through lane O2's pose hook (`SOUL_POSE`, IWRAM 0x03006EE0, set only while he is held, as its
rule asks); on the frame the count reaches 0 he is freed (his keys from the next frame, as Aria's state 15 runs one more
frame). `life.c` `soma_take_damage`: a hit while petrified costs twice. His songs: 0x198 and 177 when petrified, 0xB0
on an odd count, 0xAF free (`sound.c` `soma_snd_song`, his groups). It ends at his death or out of Main Deck room 13.

VERIFIED (`soma-sax-blues`): step `stone`, a cloud's hit raw 15, cost 19 (2 x 15 - 11), the count 15, the clouds drawn
(OBJ 0x340-0x3AF, row 13); `held`, RIGHT held 30 frames: x unchanged, the count 14 (one press), animation 73 at 14;
`double`, the mirror's spear while he is petrified: raw 19, cost 54 (2 x (2 x 19 - 11)); `wiggle`, 14 more presses of A
free him on the 14th, then RIGHT moves him.

### 14.2 Alura Une and Persephone heal the SA-X

- **Alura Une** (blue 17): held, as Aria keeps it, while the SA-X's health is under its most (its health when the
  mirror came, 350) and it has MP; the AI holds it when he is more than 64 px away and lets go nearer than 40 px or when
  hurt; 1 MP a frame; every 17 frames (its count passes 15: `souls.c`, measured in Aria) Aria's 10 HP, which on the
  bosses' scale (`BOSS_DMG_OUT_K` 2, as his hits on it take) give the SA-X **5 health**; song 0x140. Its flower is not
  drawn (as his is not). VERIFIED (`alura`): the SA-X's health set to 300 rose by 5 three times, 17 frames apart.
- **Persephone** (blue 16): called when he stands 8 to 40 px before it, level, one frame in four while it stands; the
  maid at its feet (Aria's animation 0: frames 0-3, 8 each), 1 MP every 4 frames, let go after 120 frames, when he is
  more than 56 px away, when hurt or without MP, then drawn every other frame for 16 frames (`blues.c`'s rules, Aria's).
  Its frame's box (Aria's, from its first change of frame) meeting him hurts him by Aria's guardian touch (10 + 10 / 8 x
  INT / 2), once every 21 frames, and gives the SA-X Aria's **5 HP for the hit, on the bosses' scale: 2 or 3 health**
  (the remainder kept, `struct MBlue` +0xE). Drawn from its sheet in OBJ 0x340 on with row 13 (as the clouds; one blue
  soul is worn). VERIFIED (`persephone`): raw 15, cost 19, the SA-X's health 300 to 302 (frac 0 + 5 = 5, / 2), its maid
  drawn from OBJ 0x340-0x3AF with row 13.
- Neither heals past the SA-X's most, nor at 0 health; both end when the mirror is defeated.

Reading kept from the lead's "Yes": the heals are Aria's HP figures on the SA-X's scale (halved). His own Persephone
heals him only from sprites with health (the lead's round-6 rule); the mirror's has only him to meet, so the rule holds.

### 14.3 Checks, mutations, resources

| Check | Steps | Mutations (`SOMA_SAX_MUTATE`) |
|---|---|---|
| `soma-sax-blues` | appear (Broadsword; blue soul Catoblepas), `stone`, `held`, `double`, `wiggle`; the mirror's blue soul poked to Alura Une, the SA-X's health to 300: `alura`; poked to Persephone: `persephone` | `nostone` (SOMA_MUT_MIRROR_NO_STONE) fails stone (held, double and wiggle are then not reached); `noheal` (SOMA_MUT_MIRROR_NO_HEAL) fails alura and persephone |

| What | Where | When |
|---|---|---|
| IWRAM | 0x03006C58-0x03006C5F `struct Stone` (Soma petrified); 0x03006CD8-0x03006CF7 `struct MBlue`, 0x03006CF8-0x03006D33 its five clouds (lane S's leftovers; 0x03006D34-0x03006D3F still unused) | the stone while he is petrified; MBlue from the mirror's coming |
| OBJ tiles, row | 0x340-0x34F, 0x360-0x36F, 0x380-0x38F, 0x3A0-0x3AF, row 13: the clouds' or the maid's sheet | Main Deck room 13, while the mirror runs and wears Catoblepas or Persephone |
| Shared files | `soma.c` `soma_update` (one block after Yakuza's hold), `life.c` `soma_take_damage` (one block); lane O2's `SOUL_POSE` written while he is petrified | marked "Lane S, round 6" |

### 14.4 Giant Ghost reflects his projectiles: not built in this batch

The Reading asks the mirror's Giant Ghost (its picture: one 32 x 32 cell, OAM matrix-grown as his, `m8-soma-mode.md` 35)
to send his thrown weapons and red souls back at him. That needs, besides the ghost itself in `mirror.c`: a reflected
mark per soul slot and per thrown weapon's shot; each kind's motion turned round (the spear's in `combat.c`,
each of lane O's kinds in `souls.c` and `reds.c`, which move each its own way, and `weapons.c`'s shots); and their hits
routed to him (through the owner's hit, as `reds_owner` routes the mirror's) instead of the sprites. About 1 aw
(ASSUMED), across lane O's files; committed apart so that the image is not held up.

VERIFIED on this code (the batch's runs only, as asked: no full suite): `soma-sax-blues` passes; `nostone` failed
stone alone and `noheal` alura and persephone alone (`build/sax-mut-*`); `soma-sax`, `soma-sax-souls`, `soma-sax-slime`,
`soma-sax-mandragora`, `soma-sax-monster` and `soma-sax-kick` pass (`build/sax-fam`).

## 15. Go mode in the playtest images, and a go-mode save (round 6's playtest batch, 2026-11-21)

The lead (`00-lead-directives.md`, "2026-11-21: a go-mode save for the final sequence"): "I had collected everything,
but since it was a MARS build with no Metroids or Metroid requirement, the final boss wouldn't spawn ... can you provide
me a save file that's set to Go-mode so I can test the final sequence?". The directive's Reading: a seed with no Metroid
requirement reaches go mode without any.

### 15.1 Why the SA-X did not come

- The playtest image (`make samus-mode`) is built on the **bare MARS base** (`--fusion-base mars`), not the seeded MARS
  demo base; its seed is the Soma unit's (`seeds/soma-pickups.json`), not a MARS seed. VERIFIED (read: the Makefile's
  `SAMUS_MODE_ARGS`, `layout.json` `samus_mode.base`).
- MARS's required count there is the base patch's default: **TotalMetroidCount 5, RequiredMetroidCount 4** (VERIFIED: the
  two bytes MetroidCountPointer, MARS address 0x087FF010, names, read in the bare base's ROM; in the MARS demo base the
  seed's patcher wrote 4 and **0**).
- MARS's go mode asks for that count in CheckEvent's case 0x63 (`nonlinear/room-states.s`: the Operations Deck's room
  state S0-0D => S0-55, the one that holds the SA-X boss, and the event's spritesets) and in `@CheckSaxShouldSpawn`
  (`bosses.s`): infant Metroids held >= required, read.
- With Soma as the hero every station spot gives his things (`pickups.c`: MARS's own call runs and what it gave Samus is
  put back), so no infant Metroid is ever held and the count stays 0 < 4. VERIFIED: `soma-sax-gomode` with the repair
  undone (mutation `mars-req-metroids`): in the Operations Deck no SA-X boss, the room's other state.

### 15.2 The repair

MARS reads RequiredMetroidCount through five literal-pool words (MARS addresses 0x08087B98 in CheckEvent's case 0x63,
0x08081544 in `@CheckSaxShouldSpawn`, 0x08083DD0 the Metroid pickup's message, 0x08079718 `messages.s`, 0x0807E700
`item-select.s`; VERIFIED: the only five words holding its address 0x08060FDB in either MARS base, each found with its
`ldr` and the code around it). In the playtest images (patch group `samus-mode`, MARS bases) each is pointed at a 0 in
the Fusion unit (`src/fusion/gomode.c` `fusion_required_metroids_none`; `patches.json` `fusion-mars-req-metroids-*`):
MARS then behaves as with a seed whose required count is 0, as the MARS demo base's seed already is. The guard is the
same four bytes on both MARS bases (one guard; on the demo base nothing changes). **Not in the MARS seed**
(`seeds/demo-open.json`): that seed is the MARS demo base's, which the playtest image is not built on, so `layout.json`'s
hashes are unchanged.

Reading, for the lead: in the playtest image go mode is then on from the start for **Samus too**. Her station items are
the bare base's own (MARS's defaults, which hold infant Metroids at some tank spots, `optimization/item-check.s`); they
are no longer needed for the SA-X. Scoping the rule to Soma alone would need a byte the units keep for either hero (not
built).

Checks: `soma-sax-gomode` (`soma-sax`'s start without its go-mode poke: no infant Metroid held, yet the SA-X boss waits
in the Operations Deck, his walk on the ledge wakes it and the mirror takes it); mutation `AOF_TEST_MUTATE=mars-req-metroids`
(the five words put back) fails it. VERIFIED both. And `soma-sax`'s step `corex` now ends the monster with the charged
swing (lane C's batch makes the charged swing the only charged strike: a heavy weapon's plain swing would no longer
hurt it); `soma-sax` and `soma-sax-monster` pass on this code.

### 15.3 The go-mode save (`tools/gomode_save.py`)

What it does is in its docstring and `tools/README.md`. In short, from a blank chip through the tracer on the given
image: New as Soma; every thing the seed places given into Aria's player block in the castle as `pickups.c give()`
gives it (counts up to 9, souls' nibbles, ability souls switched on), the charged swing into the castle's copy of his
status byte (`doppel.c` struct Dg +0xF, which the castle's exit writes into his record); the trip; on the station every
MARS major location's bit (bosses, Core-X, data rooms, security rooms, the three consoles with their story flags), every
seed tank spot collected (TanksCollected by MARS's minor index, `soma_pickups.minor_table`), every security level; his
HP and MP full; **the Operations Deck's save room, Main Deck room 44** (MARS's name for room 0x2C, `nonlinear/music.s`;
its save pad: the room's sprite data; the nearest save room, two doors from the Operations Deck through the recharge
room 81); onto the pad, still until it takes him, A: **the station's own save** (the kernel's commit); the chip to
`build/gomode-save/<image SHA-1, 12 digits>.sav`.

Its check session, VERIFIED on this branch's `make samus-mode` (746204325dff863645f24c2692774bccb055bc23): Continue on
the new/continue screen puts him in room 44 as Soma with his record as saved (14 kinds of items, 28 weapons, 24 armours,
every red, blue, yellow and ability soul, the six ability souls switched on, the charged swing); RIGHT (his swing opening
the hatches) through room 81 into the Operations Deck by its bottom-left door; the SA-X boss waits there; put on the
top-left ledge (where the SA-X's own test, mf `SaXBossWaitingToAppear`, wakes it: x 224-416, more than 5.5 blocks above
it; from the floor he climbs there), it shows itself and the mirror takes it 93 frames later. The save is the same, byte
for byte, on two runs (SHA-1 d5319a0034ca9bc6ef7b69d8d3f93d4e105a06e9 for that image).

Not in the save: the infant Metroids (none, by 15.2), the story's other flags (the water, B.O.X., the restricted sector:
events of play, not seed spots). ASSUMED harmless for the final sequence; the lead plays it.

### 15.4 Level 30, best gear on (the lead's answers, 2026-11-21)

The lead: "Level 30, best gear on" and, on 15.2's Reading, "Both heroes" (the zero requirement stays for Samus and Soma,
as built). So the tool now also (options `--level N`, default 30, and `--equip best|new|W,A,X`, default `best`):

- **His level by Aria's own rule** (cvaos `sub_08033CAC`, read; the Soma unit's `hero.c` `level_up` is the same rule):
  his experience is Aria's figure for level N, f(N) = N (N + 1) (3N + 8) (level L rises while the experience reaches
  f(L + 1)): **91,140 for level 30**; his maxima and stats are what Aria's level-up adds on the way from New's (maximum
  HP + 12 a level; maximum MP, STR and CON from Aria's tables at 0x080E1E08, 0x080E1DCC and 0x080E1DE0 by level / 5;
  INT from 0x080E1DF4, but + 1 at a level divisible by 4; LCK + 1), the tables read from the Aria ROM; HP and MP full.
  Level 30 from New's 320, 80, 10, 12, 11, 9: **maximum HP 668, MP 300, STR 59, CON 56, INT 55, LCK 38**. Put into
  Aria's player block in the castle before the trip (not by kills: computed by the rule, not measured by playing the
  levels; ASSUMED equal, the rule being Aria's own code read).
- **The best gear he holds**, by what each adds to his ATK and DEF as the unit adds it (`combat.c` `sc_bal`): the weapon
  with the highest ATK + STR (record +0xA, +0xC), the body armour (Aria's armour list 0-24) and the accessory (25-44)
  with the highest ATK + STR + DEF + CON / 2 (+0xA, +0xC, +0xB, +0xD), the first in Aria's order on a tie. With the
  playtest seed: **Claimh Solais** (106), **Dracula's Tunic** (47), **Satan's Ring** (9). His red, blue and yellow souls
  stay New's (the Winged Skeleton's spear, none, none), for the lead to choose.
- **The check session** confirms on Continue his level 30, experience 91,140, the maxima and stats above, HP 668 and MP
  300, the three items equipped, and the unit's figures from them (`combat.c` struct Bal: **ATK 173, DEF 79, STR 74, INT
  70**, as `sc_bal`'s rule gives them for that level and gear). VERIFIED on `make samus-mode` 746204325dff: all hold,
  and the SA-X's coming as before (the mirror 93 frames after the ledge). The .sav's SHA-1 for that image is now
  b77620888ae8defead5666fe13da8d0a1af5c514.

### 15.5 The full save (the lead's answer, 2026-11-21, defa4f9: "Go mode save: Give Soma all souls, all equipment, all items, Hundred% save")

`tools/gomode_save.py` now makes the full save by default (`--seed-only` gives what the seed places alone, 15.3-15.4):

- **Every soul** of Aria's lists owned (red 0-54, blue 1-24, yellow 0-34, ability 0-5: each owned nibble at least 1, the
  Doppelganger's second set left alone), **the six ability souls switched on**; his red, blue and yellow souls equipped
  stay New's, for the lead to choose.
- **Every weapon (59), armour (25) and accessory (20)** of Aria's lists at least once.
- **Every item of Aria's list (32) at Aria's maximum**, used rather than a 100% file's counts (which depend on play):
  9 for the 25 consumables (the count Aria's pickup code and the unit's `give()` stop at), 1 for the seven key items
  (the Skull Key, the three Ancient Books, the three castle maps: Aria has one of each).
- **A 100% station:** every one of MARS's 103 minor locations collected (MinorLocations_Len, every tank whatever the seed
  names), every major location's bit (every ability spot, boss and console), every security level, as before.
- **Level 30 and the best gear he holds**, now chosen among all of it by the same rule (15.4): **Death's Sickle** (ATK +
  STR 130), **Demon's Mail** (58), **Satan's Ring** (9); his figures on the station then ATK 200, DEF 84, STR 70, INT 57.

The check session now also confirms every soul, weapon, armour and accessory owned, the ability souls on and each item
at its count (`full_ok`). Its walk to the Operations Deck swings at a shut hatch only when he stands against it, RIGHT
held (VERIFIED needed: a swing on the way stood him on the recharge room's pad with Death's Sickle's long swing, and a
swing with RIGHT let go left the blade short of the hatch). VERIFIED on `make samus-mode` 6b11c12c (this worktree's build
at 683ab2d, the same SHA-1 as lane I's batch image): all hold, the mirror 93 frames after the ledge; the full save's
SHA-1 for that image is e3db6920f7171d82daee5a46198224b8ca8ee894.

## 16. The notes from playing the second batch's image (round 6's third batch, 2026-11-21)

The lead (`00-lead-directives.md`, "2026-11-21: the notes from playing the second batch's image; fix and merge"), on the
mirror: "Mimic Soma's sword attacks don't seem to knock back correctly"; "Mimic Soma needs to be able to switch weapons
and souls mid fight. If the player swaps weapons or Souls, Mimic Soma should as well"; "The Mimic's weapon didn't work
when I used the handgun"; "The Mimic's Cockatrice should freeze Soma like petrify does in Aria"; "The Mimic's
Chronomage didn't freeze me. A full freeze feels unfair so let's go with a slowdown instead"; "The transition from
Mimic Soma to Monster second phase could be smoother"; "The SAX graphic is broken in the Omega cutscene". Code:
`mirror.c` (lane S's), one marked block each in `soma.c` (two) and `soma_gfx.c` (two), one symbol; RAM `struct Mx`
(16.8). Checks `soma-sax-knock`, `-swap`, `-weapons`, `-time`, `-morph`, `-omega` (`tools/emu_checks/soma_sax6c.py`).

### 16.1 Its knockback: Aria's quarter rule and the hitting entity's side

**Aria, read and measured first.** Read (cvaos `sub_08021654`, `code_080211F0.c`): a hit on Soma stores its kind (+6
of the hit record; 0 for an enemy's touch) and the hitting entity's place (+8, +0xC: the entity's +0x40, +0x44; read
in its callers, e.g. `code_080C0A1C.s` `sub_080C13DC`), and a kind-0 hit whose cost is more than **a quarter of his
most HP** becomes kind 1. His hurt state (`code_08014548.s` 0x0801B4A0-0x0801B9C8, read) makes a kind-0 hit on the
ground the flinch (state 12, animation 14 or 16) and a kind-1 hit, or any hit in mid-air, the knockback (state 13:
x speed -1.5 px a frame when the hitting entity's x is greater than his, else +1.5, slowed 1/128 a frame; y speed -2,
second acceleration -1/16; animation 17 or 16 by his facing; song 0x195). Measured
(`tools/spikes/sax-soma/aria_bighit.py`: the castle corridor's zombies, his most HP set to 20, a zombie's 7 HP each;
VERIFIED, `build/sax-soma/aria-bighit/bighits.json`): on the ground, state 13 from the frame after the hit, vx -1.4922
then 1/128 less a frame, vy -1.7734 then +0.2266 a frame, 20 frames in the air in animation 17 (16 for the hit from
behind, pushed forwards), then 19 for 28 frames (the speed falling 0.1875 a frame) and 10 for 6, 29.5 px back in all.
The same hit with his 320 (m5-station.md) is the flinch: the rule is the cost against his most HP, not the enemy.

**The station before:** every hit of the mirror's on the ground was the flinch (the station never had the quarter rule:
`m5-station.md`), and `hurt_hero` turned him toward the middle of the hit's box, so a blade whose box reached past him
pushed him toward the mirror in mid-air. With the lead's save (level 30, 668 HP; the mirror's Death's Sickle swing costs
him about 316) Aria throws him on every such swing; the station only flinched him.

**Now** (`mirror.c` `hurt_hero_at`, `mirror_knock`; one marked condition in `soma.c` `soma_set_pose`): the mirror's
swing and kick turn him toward the mirror's own x (Aria's hitting entity; for its thrown souls, wheels, clouds and maid
the box's middle, their own place), and while a hit of the mirror's is being made (`struct Mh` +4), one whose cost is
more than a quarter of his most HP (life.c's cost of this hit, hero.c's maximum) takes `soma.c`'s mid-air knockback
from the ground too: the same speeds, animations and landing, which `soma-knock` has shown equal to Aria's. Only the
mirror's hits: whether every hit on the station should follow the rule is a question for the lead (16.9).

VERIFIED (`soma-sax-knock`): `flinch`, the Broadsword's 49 of his 320 (under 80): on the ground 10 frames, KK_FLINCH,
not counted big; `big`, his most HP set to 160 (a quarter 40): the next swing (49) throws him: the frame after, off the
ground, kind KK_AIR_BACK, vx -1528 / 1024 (Aria's 1.4922) then 8 less a frame for six frames, vy -1816 / 1024 (Aria's
-1.7734); away from the mirror (its x 1108, his 1100: pushed left, 125 sub-pixels by the window's end); animation 17
for 19 frames in the air, then 19 for 28 and 10 for 6. Mutation `knock` (`SOMA_MUT_MIRROR_KNOCK_OLD`: the box's middle
and no quarter rule) fails `big`.

### 16.2 Its set follows his, mid-fight

His menu's close and the Doppelganger's swap both end in `combat.c` `sc_resolve` (read: `amenu.c`, `doppel.c` take),
which writes his weapon, red, blue and yellow soul bytes and his figures. `begin()` read them once. Now `take_set`
(`mirror.c`, each frame of the fight before the AI) compares them, his abilities and his figures (`struct Bal`) with
what the mirror wears, and on any difference takes the new set at once: its weapon (class, swing, reach; the sheet in OBJ
0x280 copied again in the next V-blank with its colours), its red soul (its soul slots of the old one end, as lane O's
step ends his of a soul he no longer wears), its blue soul (Buer, Flying Armor, Catoblepas's breath, Persephone and
Alura Une of the old one end, the new one's picture copied in), its yellow soul, its abilities and its figures. A swing or
throw in progress ends. Its MP stays its own.

VERIFIED (`soma-sax-swap`): mid-fight, the Doppelganger's other set (Durandal, the Skeleton, Black Panther, owned in his
record) and SELECT (`doppel.c`, as in play): within two frames the mirror wears 12, 3, 3 (class 0), its ATK 68 (his new
swing's worth), DEF 11, STR 10, INT 11 his, its reach 199 sub-pixels (the Broadsword's 139); after the V-blank OBJ 0x280
on holds Durandal's sheet (hashed against Aria's data in the image); its next swing hurts him by 68 (2 x 68 - 11 = 125);
far from him it dashes with Black Panther; SELECT again and it wears 18, 1, 0. Mutation `fixed`
(`SOMA_MUT_MIRROR_SET_FIXED`) fails `take` (and `dash`). Two older checks set the mirror's soul behind his back and
now set his too (`soma-sax-blues` `alura`, `persephone`; `soma-sax-slime` `axe` takes his blue soul off: with his
invincibility held at 0 Buer's wheels outlasted his HP once its axe was slower to come), and `soma-sax-slime`'s `slime`
puts him 100 px before the mirror with its MP filled (a Slime's hit, 111 of his 320, now throws him, and two of them in
the Buer step had left him against the arena's wall). Not tried: the menu's own close mid-fight (INFERRED the same: the
same bytes, the same `sc_resolve`).

### 16.3 Every weapon class

`w_box` had no box for the gun (class 4) and the whip (class 5, Valmanway), so neither hurt him. Now as `weapons.c`
`sw_box` has them for him (read): the gun's shot (cvaos `sub_08022A54`) a fixed box {-8, -4, 16, 8} live from row 2,
8 px before it and 28 above its feet, moving 8 px a frame from row 3, stopped by a wall at its place or by him, gone at
row total - 1; the whip by the frames' boxes as classes 0, 2 and 3 (and his). The AI's reach for the gun is its shot's
(its last box less a frame's flight). The gun is drawn as his (its parts from the sheet), the whip not drawn (as his).
Since 2026-11-21 (lane W, `m8-soma-weapons.md` 20) the whip is drawn too, as his and Aria's (VERIFIED equal to Aria's
drawing at the mirror's step, `tools/spikes/death-sickle/mirror.py --plain`; `soma-sax-weapons`'s `whip` wants it drawn,
mutation `whiphidden`). The mirror still holds its attack state and plays the Knife's swing for it; his own whip no
longer does (Aria's leaves him free).

VERIFIED (`soma-sax-weapons`): for Durandal (0), the Broadsword (1), a spear (40, class 2), a fist (50, class 3), the
Handgun (55, class 4) and Valmanway (58, class 5), each taken by the Doppelganger's swap: his own swing (the mirror held
by its freeze timer) and the mirror's give the same box, row by row, on every row both have (12, 17, 10, 8, 10 and 13
rows; the gun's until its shot met him), and the mirror's attack of each class hurts him (the Handgun's shot at 90 px,
row 11). Mutation `gun` (`SOMA_MUT_MIRROR_GUN_OLD`) fails `gun` and `whip`.

### 16.4 Its Cockatrice petrifies him

Its Cockatrice (`souls.c`'s beam on the mirror's slot) already hit him through `sc_stone_hits` and lane O's owner
record with the stone bit (`worth` bit 31), which `mirror_red_hits` ignored. Now a stone hit petrifies him as its
Catoblepas does (14.1: Aria's stone, set after the hit's cost). The AI throws it when he stands 0 to 40 px before it and
level: the beam (from 8 px before it and 26 up, turned 56 to 45 degrees down: `souls.c`, Aria's) meets a body level with
it only that near (INFERRED from its numbers; the check's rig at 28 px meets it).

VERIFIED (`soma-sax-time` `cockatrice`): his red soul Cockatrice (22; the mirror's follows): a slot of lane O's kind 0x13,
its hit Aria's figure for multiplier 134 (58; cost 105), and he is petrified (the count 15, `struct Mx` +0xF). Mutation
`cock` (`SOMA_MUT_MIRROR_COCK_OLD`) fails it.

### 16.5 Its Chronomage slows his time (Reading: half)

Its Chronomage is lane O's `reds.c` kind 0x33 on the mirror's slot: the clock above the mirror, its 300 frames, its
sounds; with the owner record set `reds.c` stops nothing (`chr_step`: `if (!OWN)`), so nothing happened to him. Aria's
Chronomage stops the time of everything but its user for 300 frames (SkillChronomageUse's count: read). **Reading, for
the lead to judge in play:** the mirror's slows **his** time to half for those 300 frames. `soma.c` `soma_update` (a
marked block after the stone's) runs on one frame of two: on the other it returns at once (nothing of his moves: walk,
jump and fall, swing and charge, his thrown souls, his knockback), and `soma_gfx.c` does not step his animation on
those frames; a key newly pressed on a skipped frame is given to his next update, so no press is lost. Every move keeps
its shape and reach and takes twice as long; what is not his (Fusion's invincibility timer, the mirror and its souls,
the room's damage) runs at full speed. **Why half:** it is the one factor that keeps every move of his frame for frame
(no fraction of a frame to carry, nothing rounded), and he can still do all he could, which the freeze did not allow;
a third (1 frame in 3) would be harsher, two in three milder. `mirror.c` `MIRROR_SLOW_OF` is the factor (frames for
each one his time runs). It ends with its count, the mirror's defeat, his death or his leaving the room. The AI
throws it as its other red souls (out of its swing's reach), not again while its clock runs. Aria's own screen effect
(the palettes' negative, the held music) is not shown for the mirror's (`sight.c`'s, lane O's: not touched).

VERIFIED (`soma-sax-time` `chrono`): his red soul Chronomage (55; it costs 96 MP, so the mirror's MP is held at 150: a
new Soma's most is 80, the lead's level-30 save's 300), he 120 px away: it throws (a slot of kind 0x33) and his time
slows: 40 frames of a held direction move him on 19 (his first frame's speed is set, not moved, as always), his
animation steps on none of the skipped frames; a tap of A on a skipped frame makes him leave the ground on the next
(his jump, cut at once as a one-frame tap is); after its 300 frames (150 updates run, 150 skipped) his walk moves 39 of
40 frames. Mutation `chrono` (`SOMA_MUT_MIRROR_CHRONO_OLD`) fails it.

### 16.6 Its passage to the monster: Fusion's own transformation

Measured first (`tools/spikes/sax-soma/transition.py`, both heroes, he held beside it; VERIFIED,
`build/sax-soma/trans-*`): Fusion's SA-X kneels 120 frames (pose 0x52, work1), then its picture plays the
transformation (gSaXData.pose 12, frames 0 to 33 over 150 frames: the SA-X rises, the monster grows out of it, its last
frames in the monster's colours), and the monster is spawned on its last frame (frame 268 from the kneel with Samus and
with the mirror alike), so the picture's last frame becomes the monster's first. The mirror stayed a crouched Soma,
flashing white every 4 frames, for the 150 frames, and then the monster stood in its place from one frame to the next.

Now (`mirror.c` `morph_frame`, `mirror_sax_frames`): over the kneel's last 12 frames its colours whiten (0 to 32 of 32);
on the frame Fusion's transformation begins Fusion's own SA-X picture takes its place (gSaXData.screenFlag as Fusion
sets it; its frames and colours copied as for Samus, 16.7), white at first and its own colours back over 16 frames, and
from then on Fusion's transformation runs as for Samus: the mimic shows what it was and becomes the monster.

VERIFIED (`soma-sax-morph`): the mirror kneels drawn through the kneel (119 frames); its white rises 2, 5, 8, ... 32 over
the last 12; on the hand-over frame (gSaXData.pose 12) OBJ row 8 is white; for the 149 frames of the transformation
Fusion's picture has entries in OBJ 0x200-0x23F with row 8 on every frame and none of the mirror's, its tiles the frames
gSaXData names on 148 (the first frame's copy is the next V-blank's); its white 30, 28, ... 0 in 16 frames; no frame from
the kneel to the monster without one of the two pictures; the monster at frame 268. Screenshots
`build/test/soma-sax-morph/morph-*.png`, and the spike's every-2-frames run looked at: red crouched mirror, white,
the white kneeling SA-X, its colours, it rises, the monster grows out of it. `soma-sax`'s `kneel` step now wants the
mirror kneeling until the transformation and nothing of its own after. Mutation `morph` (`SOMA_MUT_MIRROR_MORPH_OLD`)
fails it.

### 16.7 The SA-X's picture in the Omega's cutscene

Fusion's TransferSamusGraphics copies, after Samus's frame, the SA-X's (gSaXData.pTopGfx and pBottomGfx, their lengths,
to OBJ 0x200 and 0x220) and, when it updates the palette, gSaXPalette (IWRAM 0x03004D90: its literal pool names it on
vanilla and MARS, read) to OBJ row 8, whenever gSaXData.screenFlag is 2 (mf `in_game.c`, read). The Soma unit replaces
the routine while he is the hero (`soma_gfx.c` `sa_hero_transfer`) and copied only his own, so every SA-X Fusion draws
itself with Soma (the Omega's cutscene; on the vanilla base its appearances in the story) was drawn from whatever those
tiles held. Not the mirror's rows, nor lane O's slot users or the companions (they take the slots a room's spriteset
leaves free; the SA-X's frame tiles are written by TransferSamusGraphics whatever its slot). Measured
(`tools/spikes/sax-soma/omega_sax.py`, `soma-boss-omega`'s start; VERIFIED): with Soma, OBJ 0x200 held none of the 512
frames' pictures and the picture was scrambled (screenshots); with Samus 454 of 512 frames held the frame named that
frame and the rest the frame before's (the V-blank copies what the main loop chose before it).

Now `sa_hero_transfer` calls `mirror_sax_frames` when screenFlag is 2 (one byte tested in the shared file) and the
mirror does not draw itself (`struct Mh` +1 0, or its transformation handed over, 16.6): the same copies. VERIFIED: the
spike again, with Soma: 454 of 512 frames this frame's picture and the rest the frame before's, the same pointers frame
for frame as Samus's run; `soma-sax-omega`: on all 512 frames the SA-X is on the screen OBJ 0x200 and 0x220 hold its
frames (this frame's or one of the two before's) and row 8 its colours. `soma-boss-omega` and `soma-boss-omega-vanilla`
pass. Mutation `omega` (`SOMA_MUT_SAX_OMEGA_OLD`) fails it.

**Since round R2 (lane SX, `m14-sox.md` 5.3):** while Soma is the hero the SO-X takes the SA-X's place at the Omega (his
body recoloured, Lightning Doll, its souls back into him), so Fusion's SA-X is no longer drawn there with him.
`soma-sax-omega` keeps this section's path checked in an image built with `SOX_OMEGA_OFF` (Fusion's SA-X as before).

### 16.8 Resources (also in `m3-heroes.md` 6)

| What | Where | When |
|---|---|---|
| IWRAM | 0x03006FC0-0x03006FDB `struct Mx` (lane S's share of the batch's pool, `r6-ram.md`: 0x03006FC0-0x03006FDF; Fusion's start-up clears it); 0x03006FDC-0x03006FDF and lane S's 0x03006D34-0x03006D3F unused | the slowdown from its Chronomage's throw; the rest from the mirror's coming (+0xC on cleared by `begin`) |
| OBJ tiles, row | none new; the SA-X's own 0x200-0x23F and row 8 (Fusion's) copied for it while he is the hero | whenever the SA-X draws itself |
| Symbol | `sa_gSaXPalette` 0x03004D90 (Fusion, every base) | |
| Shared files | `soma.c` `soma_set_pose` (the hurt's condition: `mirror_knock` while `struct Mh` +4) and `soma_update` (one block after the stone's: `struct Mx` +0), `soma_gfx.c` `sa_hero_transfer` (one block: screenFlag 2) and `sa_hero_draw` (the animation's choice and step not on a skipped frame: `struct Mx` +1); since 16.10 `souls.c` `cock_angle` (one line: the slot's vy added) | marked "Lane S, round 6's third batch" |

No patch site, OAM matrix or palette row is new. Frame time: the follow test is a few loads a frame; the SA-X copy two
DMAs in the V-blank while it shows itself (Fusion's own for Samus); the slowdown's tests one load each.

### 16.9 Questions for the lead (answered: 16.10)

- **The slowdown's factor** (16.5): half for Aria's 300 frames, as built. Milder (two frames of three) or harsher (one
  of three), or a shorter time?
- **Aria's quarter rule for every hit** (16.1): built for the mirror's hits only. Aria throws Soma from the ground for
  any hit that costs more than a quarter of his most HP; on the station the bosses' hits (Yakuza, Nightmare, the Omega's
  regular slashes at 100 HP, the monster's touch) would then often throw him too. Should every station hit follow it?
- **The mirror's Chronomage screen** (16.5): Aria's time stop turns the palettes negative; the mirror's shows only its
  clock. Should the screen show the slowdown (lane O's `sight.c` effect)?
- **Cockatrice's reach** (16.4): its beam points down and meets him only within about 40 px; the AI throws it there.
  Keep Aria's beam, or should the mirror's reach him level at range?

### 16.10 The lead's answers (2026-11-21, "the third batch's questions answered")

The lead: "Half speed is good"; "No, only the Mimic"; "Yes"; "More reach". So the slowdown stays at half
(`MIRROR_SLOW_OF` 2) and the quarter-HP throw stays the mirror's alone (both as built: nothing changed). Two changes,
each a step and a mutation of `soma-sax-time` (branch on lane I's bc4727f, which holds 16.1-16.9):

- **Its Chronomage shows Aria's negative palettes.** Lane O's `sight.c` makes them for his own clock: the bit SG_NEG,
  set by `reds.c` `chr_step` while his clock is out and taken by `sight_update` at the end of his souls' step, turns
  every BG row and OBJ rows 4, 5 and 7-15 to their negative through Fusion's faded-palette path and puts them back in the
  same room. `reds.c` sets nothing for another owner's clock, so `mirror.c` sets the same bit (`sight_soul`, lane O's own
  entry) on each of its frames while a slot of its holds the clock (from its throw to the clock's going, 300 + 32
  frames, as his), and `sight.c` does the rest: its code reused, no line of it changed. Its music hold and its stop of
  the sprites are not the mirror's (its time runs, not his; the lead asked for the palettes). The mirror's own rows (8, 10)
  are written each V-blank by `mirror_transfer`, so the user keeps its colours, as Soma does with his. VERIFIED
  (`soma-sax-time` step `chrono_neg`): three frames after its throw `struct Sight` +6 is 1 and all 256 BG colours shown are
  the negative of those `sight.c` kept (gBackgroundPalette3); after its clock goes +6 is 0 and 254 of 256 are back (two
  are Fusion's own animated colours, INFERRED). Mutation `noneg` (`SOMA_MUT_MIRROR_CHRONO_NO_NEG`) fails it alone.
- **Its Cockatrice gets more reach (Reading: the beam aimed at him, thrown from further off).** Aria's beam is kept
  (its start 8 px before the user and 26 up, its 32 frames, its sweep of 64 a frame upward, its eight boxes 32 px apart to
  232 px, its picture), but the whole sweep is turned so that it points at his middle at the sweep's middle (age 15):
  `mirror.c` `cock_aim` finds the line's angle (Aria's units, by halving on the cross product's sign) and puts the turn
  from Aria's middle angle (0x2400) in the slot's vy, which `souls.c` `cock_angle` adds (one marked line in lane O's
  file; vy is 0 for his own beam, `souls_red_begin` clears it, so his is Aria's as before: `soma-stone` passes). The
  picture follows (`cock_draw` takes the same angle: INFERRED from the code, not looked at). **The reach chosen: up to
  150 px before it** (the range its other red souls are thrown from) and up to 64 px above or below, thrown when one of
  the beam's eight points meets his middle within 10 px (`cock_lined_up`: points 32 px apart and his body 12 px wide, a
  level beam can pass him between two points), one frame in four; its other red souls' throw at range no longer throws
  it unaimed. VERIFIED (`soma-sax-time` step `cockatrice_far`): he held 103 px before it (his middle 96 px from the beam's
  start, its fourth point): it throws from 103 px with the beam turned -8008 (to Aria's 0x04B8, 6.6 degrees down: his middle
  12 px below the start over 95 px), and the beam petrifies him there (Aria's figure 58, cost 105, the count 15). The
  near step (28 px) passes with the aim too. Mutation `cocknear` (`SOMA_MUT_MIRROR_COCK_NEAR`: Aria's own beam, thrown
  within 40 px) fails `cockatrice_far` alone.

Checks run on this code: `soma-sax-time` (with the steps above), `soma-sax-souls`, `soma-sax-swap`, `soma-stone`,
`soma-sight`: PASS. Mutations on `soma-sax-time`: `noneg` fails `chrono_neg`; `cocknear` fails `cockatrice_far`; `cock`
fails `cockatrice` and `cockatrice_far`; `chrono` fails `chrono` (its later step `chrono_neg` is then not reached).

## 17. It stays on the screen; its attacks from above are shown first (the final playtest batch, 2026-11-21)

The lead (`00-lead-directives.md`, "2026-11-21: final playtest notes"): "Mimic Soma has a habit of flying up really high
offscreen and then dropping directly on the player with an attack without warning, doing pretty unavoidable damage.
Curb this behavior please". The directives' **Reading**: it stays on the screen (its jumps and flights capped so it is
seen), and an attack from above is shown before it lands, as his own air attacks are, so it can be avoided. Code:
`mirror.c` alone (no shared file); RAM `struct Ma` (17.5); check `soma-sax-air` (`tools/emu_checks/soma_sax6d.py`).

### 17.1 Measured first: where it went, and what came down

`tools/spikes/sax-soma/air_reach.py` (new): `soma-sax`'s start, with what the lead's full save gives (15.5) and the
mirror copies: all five ability souls on (the back-dash, the slide, Malphas, Kicker Skeleton, the Hippogryph) and
Death's Sickle (Aria's 39) or the Broadsword (18); his HP and the SA-X's health kept up; every frame the camera
(`gBg1YPosition`), his place, its place, state and counters. Its scenarios are in its docstring. The old behaviour is
also the mutation `SOMA_MUT_MIRROR_AIR_OLD` (17.2): every new test is behind it and the random numbers are drawn in the
same order, and its `hippo` run gives what the same scenario gave on 524d0d5's code before the change, frame for frame
(VERIFIED: 4 Hippogryphs, the same frames and heights). VERIFIED (run here):

- **The arena** (Main Deck room 13, its clipdata dumped): the floor at y 1855 (row 29); two platforms at row 18, 176 px
  over the floor (blocks 11-14 and 19-22); a column, blocks 23-26, open from the floor to the ceiling (row 5, 384 px
  over the floor). With him on the floor the camera rests at `gBg1YPosition` 1408: **the screen's top is 111.75 px over
  his feet**, and the platforms are then over the screen.
- **Its body**: the top row of its picture (OBJ 0x200-0x23F) stands 31-36 px over its feet (36 in the kick and the
  take-off; `AIR_PICS=1`).
- **Its rises** (a Python model of `move_y`, soma.c's and Aria's numbers: INFERRED; the double jump's top checked in
  the emulator at 79.75 px): its jump 46-52 px (A held 14-29 frames); with Malphas's second jump 79-85 px; then the
  Hippogryph, Aria's fixed rise of about 216 px, to 294-300 px.
- **What it did** (the old behaviour):

| Scenario | What took it up | Measured |
|---|---|---|
| `hippo` (the Broadsword; he jumps, double-jumps and takes his Hippogryph when it is near, his invincibility held) | its Hippogryph after its double jump, taken whenever he was 24 px or more over its feet | 4 in 1,500 frames; its feet up to 127, 184, 154 and 140 px over the screen's top; its whole body off the screen 55-76 frames each time (the screen followed him down while it was still rising) |
| `kick` (Death's Sickle; `soma-sax-kick`'s rig) | its kick plan: a jump toward him, its double jump at the top | 7 kicks, each begun with its feet 32-37 px under the top (its head at the top edge, -4 to +1 px) and 74-79 px over his feet, its whole body on the screen 0 frames before; each met him 7-8 frames after it began |
| the same | coming down from its double jump | 10 air swings begun with its feet over his head, after 10-223 frames in view and with nothing first; those that hit met him 4-43 frames after they began; Death's Sickle's swing cost him 269 (a new Soma's DEF; about 316 of 668 at the lead's level 30, 16.1) |
| `soma-sax-air`'s `hover` (he the Giant Bat, still; Death's Sickle) | its Hippogryph | its head 24 px over the screen's top (its feet 12.25 px under it), 38 frames over it |

His own dive kick (`air_reach.py hiskick`, the mirror frozen): from the top of his double jump, 68 and 77 px over the
floor, he lands **12 and 13 frames** after the kick begins (VERIFIED).

**The cause** (INFERRED from the above): (1) its Hippogryph, a fixed rise of about 216 px (Aria lets no release of A
cut it), taken whenever he is still over it at the top of its double jump; the screen shows 111.75 px over the floor,
so the rise takes it out at the top, and when he comes down the screen leaves it there; it comes back at up to 6 px a
frame and swings as soon as he is in its weapon's box. (2) Its kick plan's double jump to the top edge, and from there a
kick of 7-8 frames, under a player's reaction time (ASSUMED: the usual 0.2-0.25 s, 12-15 frames) and shorter than his
own kick. (3) Nothing waited for it to be seen. The Giant Bat is not built for the mirror (13.4) and plays no part.

### 17.2 The curb, as built

In `mirror.c` (`screen_frame`, `seen_ok`, `room`, `tell_begin`, `tell_frame`, and `move_y`, `decide_ground`,
`decide_air`):

1. **The line.** Its feet never rise over the screen's top plus `BODY_TOP` 36 px (its tallest picture) plus `CAP_MARGIN`
   4 px: its whole body stays on the screen, its head at least 4 px under the top. A jump with A held is let go of at the
   line (Aria's cut, as he lets go of A for a lower jump); a rise it cannot let go of (the Hippogryph, a kick's rebound,
   a knockback) stops at the line as at a ceiling (its speed 0, the Hippogryph's rise over). Malphas's second jump is
   taken only with `DJ_ROOM` 16 px of room under the line, the Hippogryph with `HIPPO_ROOM` 48 px and not while he comes
   down (his vertical speed over 0: the screen would follow him faster than its rise can be seen). The line applies from
   its first landing (its coming is Fusion's SA-X showing itself with his jump, whole: `soma-sax`'s `moves`). With him on
   the floor its feet now rise at most 71.75 px: its jump (46-52) as before, its double jump (79-85) let go of at 71.75,
   no Hippogryph there.
2. **Seen first.** It begins no attack (a swing on the ground or in the air, a throw, Mandragora, Cockatrice,
   Catoblepas's breath, the dive kick) until its whole body (its head under the screen's top, its feet over the bottom,
   its middle between the sides) has been on the screen `SEEN_MIN` 16 frames running. Buer's wheels, Persephone's maid
   and Alura Une are as they were.
3. **The tell.** An attack from above, its dive kick or an air swing begun with its feet over his head, is shown first:
   it holds still in the air `TELL_T` 16 frames in the attack's first picture (the kick: Aria's 38, its leg out; the
   swing: its first frame, the weapon's row 0 drawn), the kick's side chosen when the tell begins; then the attack goes
   as Aria's (the kick 4 px a frame across and 4.875 down, the swing's rows). A hit during the tell ends it (its flinch
   or knockback, as before). An air swing level with him is not held back (as his own).

**The figures, and why** (a Reading, for the lead to judge in play):

- **The line 40 px under the top** (`BODY_TOP` + `CAP_MARGIN`): "it is seen" read as its whole body. A looser line (its
  feet 16 px under the top: half its body) would let its double jump go whole with him on the floor (85 px against
  95.75): 17.6.
- **`SEEN_MIN` 16 frames** (0.27 s): about a player's reaction time to something coming into view (ASSUMED: the usual
  0.2-0.25 s).
- **`TELL_T` 16 frames**: his own kick from the top of his double jump lands in 12-13 frames; the mirror's, from the
  line, now meets him 5-6 frames after it begins, so from its first still frame to the hit it is 21-24 frames
  (0.35-0.4 s), about twice his own kick's flight: one reaction time, then time to step away or jump (his back-dash
  moves him about 19 px in 6 frames, the kick's box is 20 px wide: INFERRED from soma.c's numbers).
- **`DJ_ROOM` 16 px, `HIPPO_ROOM` 48 px**: with less room the move would be stopped almost at once and look like a twitch
  (INFERRED).

### 17.3 Measured after

VERIFIED (run here, on this code):

- `soma-sax-air` `hover` (he the Giant Bat, still, 147 px over the floor; the camera still at 884): 2 Hippogryphs, each
  stopped exactly at the line (its feet 40 px under the top; in the spike's `bat` run, 5 of them, each begun 149-153 px
  under the top); no frame with its head over the top. `kick`: its kick began after its 16 still frames in Aria's 38, its feet 40.5 px under the top, its
  body seen 147 frames before; it met him 6 frames later, 22 frames from its first still frame; an air swing from above
  came after its tell. In a 2,000-frame run of the same step with the Broadsword (the check's first form): 12 kicks, every
  one after its tell, 21-24 frames from the first still frame to the hit; 13 jumps let go of at the line.
- `air_reach.py` on this code: `kick` (Death's Sickle): 7 kicks, each begun with its feet 45-50 px under the top (61-66
  px over his feet; 74-79 before), after 76 frames or more in view and its 16-frame tell, meeting him 5-6 frames later;
  8 air swings from above, each after its tell, those that hit 15-16 frames after the swing began (31-32 after its first
  still frame). `hippo` (the Broadsword): 1 Hippogryph instead of 4, begun from under the screen's bottom (none refused
  for room, `struct Ma` +9 0; INFERRED: the others not taken while he was coming down); an air attack it chose held back on 22
  frames for not having been seen long enough (`struct Ma` +8).
- **What remains.** In that `hippo` run he flies to the ceiling and drops; the screen follows him at up to 6 px a frame
  while the mirror, its rise stopped at the line, starts its fall from rest: its feet were up to 76 px over the top for
  43 frames. It is over the top because the screen left it, not by a rise of its own, and it attacks only after 16
  frames in view (from above, after its tell). The same holds while it stands on a platform over the screen and he is
  on the floor. INFERRED: no rule of its own can keep it on a screen that moves faster than Aria's fall (17.6).
- The `soma-sax` family, the 15 checks together (`--jobs 8`): all PASS (`build/sax-fam`).

### 17.4 Check and mutation

| Check | Steps | Mutation (`SOMA_SAX_MUTATE`) |
|---|---|---|
| `soma-sax-air` | `appear` (his five ability souls on, Death's Sickle, the Giant Bat); `hover` (he hovers as the bat in the arena's column, the camera still: at least one Hippogryph; every frame its whole body on the screen, every rise under the line, a Hippogryph stopped at the line); `kick` (on the floor, `soma-sax-kick`'s rig: each kick and each air swing from above after 16 still frames, before them 16 frames on the screen; the kick then Aria's; its jumps let go of at the line and no rise over it; the warning time recorded) | `air` (`SOMA_MUT_MIRROR_AIR_OLD`) fails `hover` and `kick` |

VERIFIED: `soma-sax-air` passes (about 16 s); `SOMA_SAX_MUTATE=air` fails `hover` (its head 24 px over the top, its
Hippogryph not stopped at the line) and `kick` (a kick without its tell, an air swing from above without one and seen 0
frames, no jump let go of, rises over the line), and nothing else.

### 17.5 Resources (also in `m3-heroes.md` 6)

| What | Where | When |
|---|---|---|
| IWRAM | 0x03006D34-0x03006D3F `struct Ma` (lane S's leftover after `struct MBlue`; Fusion's start-up clears it; `begin()` clears it for each fight): +0 frames its whole body has been on the screen, +1 the tell's frames left, +2 what follows (1 the kick left, 2 right, 3 the air swing), +3 the line applies, +4 u16 frames a rise was stopped at the line, +6 tells, +7 jumps let go of at the line, +8 air attacks held back (not seen long enough), +9 second jumps and Hippogryphs refused for room, +0xA u16 the line (Fusion sub-pixels) | while the mirror runs the SA-X sprite |

No patch site, OBJ tile, palette row, OAM matrix or shared file. 0x03006FDC-0x03006FDF is still unused. Frame time: a few
loads and compares a frame (INFERRED small; not measured).

### 17.6 Questions for the lead

- **The line**: its whole body kept on the screen (as built), which also cuts its double jump short while he is on the
  floor; or only half its body, which leaves that jump whole?
- **The tell**: 16 frames still in the air in the attack's first picture. Longer or shorter, or a flash with it?
- **What remains**: after his own flight to the ceiling the screen can leave it over the top for about 40 frames as it
  falls (it attacks only once seen). Is that acceptable, or should the mirror not follow him up with its Hippogryph at
  all?
