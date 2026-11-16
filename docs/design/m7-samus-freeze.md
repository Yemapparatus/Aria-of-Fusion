# M7: Samus freezes Aria's enemies as Fusion freezes its own (2026-11-15)

The lead, 2026-11-15 (`00-lead-directives.md`, "a playtest mode for Samus in the castle", the approval): *"Also I
just realized ice beam, ice missiles, and diffusion missiles don't freeze enemies and make them standable like
Fusion does. Add that to the implementation list."* Part of the playtest mode's list (`m7-samus-mode.md` 5); built in
its own side session with the RAM and palette row `m7-samus-mode.md` 6 assigned to it.

**What she has now.** In the castle her Ice Beam, Ice Missiles and Diffusion Missiles (and the diffusion missile's
ice flakes) freeze Aria's enemies by Fusion's own rules: a frozen enemy stops where it is, cannot hurt her, is drawn
in Fusion's frozen colours, thaws after Fusion's eight seconds with Fusion's flicker before it, dies to a hit that
kills it, and is a solid block she stands on, bumps her head on and is stopped by. Bosses do not freeze. Code:
`src/samus/freeze.c` (new), `src/samus/weapons.c` (the hit pass), `src/samus/samus.c` (her bridge). Check:
`samus-freeze-mars-demo`.

## 1. Fusion's rule (read in `ref/mf`, VERIFIED by reading; the MARS differences in `ref/mars-fusion-asm`)

* **The freeze.** A freezing hit sets the sprite's `freezeTimer` to 240 (`60 * 4`), sets `standingOnSprite` to 0, its
  palette row to the frozen row and plays `SOUND_FREEZE_SPRITE` (0x146) unless it is already playing
  (`projectile.c` `ProjectileIceBeamDealDamage`, `ProjectileIceMissileDealDamage`, `ProjectileDiffusionFlakeDealDamage`).
  A second freezing hit on a frozen sprite starts the 240 again (the beam's and the missile's, which do not test
  the timer; the flake does).
* **The countdown.** Each frozen sprite's AI returns after `SpriteUtilUpdateFreezeTimer` (`sprite_util.c`; e.g.
  `hornoad.c`), which takes one off the timer on every odd `gFrameCounter8Bit`: 480 frames. For the last 46 counts it
  alternates the frozen row and the sprite's own row by the count's parity. While frozen its animation does not
  advance (`sprite.c` `SpriteUpdateAnimation`). A hit's flash alternates the flashing row with the **frozen** row, not
  its own (`SpriteUtilUpdateStunTimer`).
* **Harmless and solid.** For a sprite whose `freezeTimer` runs, `SpriteUtilSamusAndSpriteCollision` takes a branch
  of its own instead of the sprite's contact rule: no damage, and Samus is held on its top (her feet within 1.5
  quarter blocks of it), put below its bottom with her rise stopped (her head in its lowest quarter block), or put
  against its side with her move towards it stopped (her centre beside it), each only if the place she is put is air.
  Her body box is `drawDistanceLeft/Right` (+-30 sub-pixels standing, `sSamusDrawDistanceOffsets`) and touching is
  `SpriteUtilCheckObjectsTouching`. Not in the poses `SpriteUtilCheckSamusPassThroughSprite` names: a spin with the
  beam charged (`chargeBeamCounter >= 64`), the ledge poses, the Screw Attack, the shinespark, or the Speed Booster
  running.
* **Killing it.** Every damage function that kills a sprite zeroes its `freezeTimer` and palette row with its
  health (`ProjecileDealDamage` and the others): a frozen sprite dies like any other.
* **The 1 HP rule.** The ice missile (and the diffusion missile, which uses the same function) and the flake: a hit
  that would kill a sprite that can be frozen and is not yet frozen leaves it at 1 HP, frozen. The ice beam has no
  such rule: a kill is a kill.
* **The flake.** `ProjectileDiffusionFlakeHitSprite` touches only a sprite that can be frozen and is not frozen yet,
  takes 1 from its health, freezes it, and never ends the flake. A charged diffusion missile that hits a sprite
  bursts into four flakes (`ProjectileDiffusionMissileHitSprite`: the missile becomes their invisible centre for 120
  frames, stage 3, `ProjectileInitSecondary` four times a quarter turn apart).
* **Who can be frozen.** The sprite's `WEAKNESS_CAN_BE_FROZEN` (`sprite_data.c`); no boss has it.
* **Which shots freeze.** Vanilla: only the (charged) wave beam's hit with the Ice Beam owned (no other beam's hit
  function reads `BF_ICE_BEAM`), the ice and diffusion missiles, and the flake. **MARS** stacks beams and missiles and
  decides by what she owns: every beam and charged beam hit goes to the ice function when the Ice Beam is owned
  (`beam-stacking.s` `Beam_HitSprite`, `ChargedBeam_HitSprite`), every missile hit when the Ice Missiles are owned
  (`missile-stacking.s`, the combined missile hit at 0x080846C4); its flake is vanilla's (0x08084B60 is left alone).

## 2. How it is done in Aria

Aria's entity loop (cvaos `sub_08000B64`) calls every live slot's update (entity +0) and, in a second pass, its draw
(+4). A frozen enemy's update is **swapped for the unit's `sm_frozen_update`**, which is Fusion's frozen AI in Aria's
terms: it counts Fusion's timer on Aria's odd frames (0x02000000, advancing once a frame: measured), runs the hit
flash Aria's own update would have run (cvaos `sub_0806AE54`: +0x2D down by one a frame, row 4 on the frames its
bit 1 is set) with the frozen row between, flickers for the last 46 counts, and puts the enemy's own update back at
0. Its draw still runs, so it is drawn where it stopped in the frame it stopped on. Its own update is kept in the
unit's record and put back when a hit kills it (so its own death runs), when the timer ends, or the first frame she
is not the one playing (slot 0's update is not `sm_update`), so nothing frozen outlives her. No patch site is
needed, and an enemy that is not frozen costs nothing.

**Measured before building on it** (`tools/spikes/samus-freeze/aria_stub.py`, vanilla base, rooms 00-06 and 00-10,
Aria's own do-nothing update 0x08000F38 in the pointer): with its update stubbed an enemy keeps its place and its
hitbox-table index and entry for 60 frames; its contact took nothing from her where the same contact unstubbed took
1 and 19; her beam still hurt it; but its flash counter stayed at the 8 Aria's damage step left (so it could be hit
once only), and its drawn row (+0x5A bits 3-6) is what it is drawn with (row 14 appeared in OAM when written there).
VERIFIED. **No Aria code compares an entity's update pointer with a function** (a sweep of `ref/cvaos/asm` for a
`cmp` within eight lines after a ROM literal: 54 hits, all data pointers): INFERRED, a heuristic sweep.

**Which enemies** (`freeze.c` `sf_freezable`). Every **enemy** her hit pass may hurt (Aria's own gate and box,
`weapons.c` `enemy_box`) except a boss. Her hit pass reaches more than enemies -- anything in the room slots with HP
and a box -- and the first build froze 00-35's breakable wall (special object 8, HP 3): its own update, which breaks
it, then never ran, and `samus-walls-mars-demo` failed (found by the full suite, 2026-11-15). Fusion freezes sprites
only. Aria keeps no entity type, but its spawn (`Load_Entity`, vanilla 0x0800F2F0-0x0800F302, read) gives an enemy
its HP and update from the enemy table at 0x080E9644 (36 bytes an entry, by the id it also stores at +0x36) and a
special object its update from another table (0x084F0ED8): so an enemy is an entity whose update (its own, if it is
frozen) is its enemy-table entry's. VERIFIED on every live entity of 00-02, 00-03, 00-05, 00-06, 00-09, 00-10, 00-12
and 00-13: all their enemies match, and the wall and 00-06's three id-0 entities beside its skeleton (its parts or
bones: their hitbox index is 0, the player's entry) do not. An enemy whose own code has moved it to another update is
not frozen while it is there (none seen). Of the rest, everything but a boss can be frozen. **Reading (to be confirmed):** a boss is what DSVEdit and the lead's
diamondsoul notes (`docs/re/diamond/aos-kb.md` 2.1 and 6.1, `room-modifiers.md` 1) say Aria's bosses are: enemy id
(+0x36) 0x6A-0x70, or 0x21, 0x36, 0x3C, 0x45 with var A (+0x30) set (the boss forms of Creaking Skull, Manticore,
Great Armor and Big Golem; their common forms freeze), or a part whose parent (+0x1C, when it is an entity) is one;
and **nothing freezes while Aria's own boss-fight bit (0x0200042C bit 1) is set**, which covers a boss's parts that
carry other ids, and its minions too. Measured: 00-10's 240 HP enemy is id 0x21 with var A 1, Creaking Skull's boss
form; her beam takes it from 240 to 105 HP in 150 frames and it never freezes.

**Which of her shots** (`weapons.c` `ice_rule`): each base's own rule, as in section 1. On the vanilla base the Ice
Beam freezes only on the wave shot (types 4 and 9), as vanilla Fusion's code does; the playtest mode is MARS.

**The hit** (`weapons.c` `sw_hit_pass`, `after_hit`, `hit_saving`, `burst`):
* after any hit, an enemy with no HP left is thawed (its own death runs), and a survivor of a freezing shot that can
  be frozen is frozen or frozen again;
* the ice missile's and the flake's 1 HP rule: the hit is still Aria's whole hit (its handler, its damage step with
  the enemy's defence, its number) but made against a health that cannot run out, so nothing of its death starts;
  what it took comes off its real health, which stops at 1;
* a flake touches only an unfrozen enemy that can be frozen, and goes on (no spark, never ended); its damage is
  Fusion's 1 (`shot_damage[18]`; it was 10, the earlier unit's ASSUMED figure, `m4-samus-weapons.md` 6);
* her charged diffusion missile bursts into Fusion's four flakes on the enemy it hits. Until now the hit pass ended
  the missile, so no flake was ever made by a hit in the castle; and the missile left as the flakes' invisible
  centre after a burst on a wall was then taken for a live missile and ended, which ended its flakes too. A charged
  diffusion missile or a flake that cannot affect its surroundings (Fusion's own test, `ProjectileCheckHittingSprite`)
  no longer hits.
* the frozen enemy's own hit flash and number come from Aria's own step as before.

**Standable** (`samus.c`): its box (the hitbox entry her shots meet) joins the standable boxes of her bridge
(`plats_snapshot`, after Aria's own, nearest first, up to the four the list holds) except in Fusion's pass-through
poses. Its top is answered for her **whole body** (`plat_top`: a probe within her stance answers for her body box,
Fusion's rule), not at the probe's point: Fusion's landing asks at one foot edge, and over 00-06's skeleton, 12 px wide
where her stance is 15, neither edge was over it while her middle was (measured: she crossed its top and fell to the
floor). Its underside and sides are Fusion's own two pushes, ported after Fusion's collision for her
(`frozen_push`), with its box read as Fusion's edges.

**Drawing.** Aria's OBJ row 14 holds Fusion's frozen row (its common sprite palette's row 7, `sm_common_pal` + 0xA0,
read from the image) while anything is frozen; the frozen enemy is drawn with it, Aria's own flash row 4 between on
a hit, and its own row in the flicker. Fusion draws the same Hornoad with row 9, its flash with row 5 and frozen with
row 7 (measured: OAM and `paletteRow` in 1/41).

## 3. Measured (`samus-freeze-mars-demo`, `build/test/samus-freeze-mars-demo/`)

The demo image on MARS (her kit: beams 0x1F, weapons 0x3F). **S**: a Hornoad (Fusion's sprite 0x12, set up by
Fusion's own AI) on the floor of 1/41 24 px left of her; **C**: 00-09's enemy (id 0x0F, 50 HP, held at its place
while she aims at it unfrozen, as `samus-boxes` holds one). VERIFIED (the run of 2026-11-15, after the last change):

| | Fusion (S) | Hers (C) |
|---|---|---|
| frozen after | 1 frame of fire | 7 frames |
| frozen for | 481 frames | 478 (+1 the frame of the hit), within the check's 4 |
| own-row frames in the closing flicker | 44, from 88 before the thaw | 44, from 88 before the thaw |
| the frozen colours | Fusion's OBJ row 7 | Aria's row 14, byte for byte the same |
| moves while frozen | no | no (one place over the whole freeze) |
| contact | - | 2 frames of her energy unfrozen, 0 frozen |
| dropped onto it | - | rests at 202.75 over its top at 203, on the ground |
| set 2 px into its right side | put 7.5 px outside it | put 7.5 px outside it |
| ice missile on it at 1 HP | 1 HP, frozen (240) | 1 HP, frozen |
| beam on it frozen at 1 HP | dies (health 0, timer 0) | its own update back, HP -12, its slot empty 90 frames on |
| charged diffusion missile on it | 4 flakes | 4 flakes, the burst made by the hit |
| Creaking Skull (boss form) | - | 240 to 105 HP, never frozen, 15 refusals |
| 00-35's breakable wall (not an enemy) | - | never frozen, broken by her beam |

Fusion's count held 240 for three frames before its first decrement, hers counted from the frame of the hit; the
check allows 4 frames for where the count starts.

**Mutations** (`SAMUS_FREEZE_MUTATE`, each run 2026-11-15 and each failing the check on its own judgment):
`anything` (`SM_MUT_FREEZE_ANYTHING`: the wall frozen 230 frames and never broken), `none` (`SM_MUT_NO_FREEZE`:
never frozen, row 14 not Fusion's, contact taken, she falls), `solid`
(`SM_MUT_FROZEN_NOT_SOLID`: she falls past it to 312, the side push gone), `point` (`SM_MUT_FROZEN_POINT`: she falls
past it), `top` (`SM_MUT_FROZEN_TOP_ONLY`: left 2 px inside its side), `save` (`SM_MUT_NO_SAVE`: the 1 HP missile
kills it), `bosses` (`SM_MUT_FREEZE_BOSSES`: Creaking Skull frozen 143 frames).

**The suite** (`make test JOBS=5`, `EMU_SLOTS=5`, 2026-11-15): before, on a clean export of be0aaa8, 172 unit tests and
135 emulator checks pass; after, 172 and 136 (with this one). The first after-run failed `samus-walls-mars-demo`
(the frozen wall, section 2); the run after the repair passed every check.

Spikes (`tools/spikes/samus-freeze/`): `aria_stub.py` (section 2), `castle_freeze.py` (the freeze frame by frame on
the cold-boot image, the first measurement of the drop through the narrow skeleton), `station_sprites.py` (the demo
route's Fusion rooms hold no enemy, hence the Hornoad put into 1/41), `survey.py` (the corridor rooms' enemies).

## 4. Not done, not measured, and what the lead may want to decide

* **Not measured:** the vanilla base (its rule is built: the wave shot; no check runs it); the thaw when she stops
  being the one playing (a swap to Soma, her death); a room change during a freeze (the record is let go when its
  entity is gone: read, not run); a flake's own freezing hit on a second enemy (the burst and the flakes are measured,
  a flake reaching an unfrozen enemy is not); more than one enemy frozen at once; the pause menu over a freeze;
  whether row 14 is ever an Aria enemy's own row (`m5-samus-castle.md` 1 found it unused in the rooms surveyed; the
  check sees it drawn only while something is frozen); the cost in scanlines (nothing is done for an enemy that is
  not frozen; `samus-speed` is in the suite).
* **At most five enemies frozen at once** (the 48 bytes assigned hold five records). A sixth freezing hit is a plain
  hit (counted at +0x2E). Fusion has no such limit. **Reading.**
* **The boss rule is a Reading** (section 2): no freezing at all during a boss fight, minions included.
* **What is not an enemy is never frozen** (the wall, 00-06's id-0 entities with HP): Fusion freezes none of its own
  blocks and few of its projectiles. **Reading.**
* **Leaving a boss's room by Aria's room request mid-fight** (as the checks do) leaves Aria's boss-fight bit set, and
  nothing freezes until it is cleared (measured: 27 refusals in 00-35 after 00-10). In play the boss door holds her
  in the room, so this is a check's artefact, not seen otherwise.
* **Fusion's freeze sound** (0x146) is requested through her sound queue (`sound.c`), so it starts on her next frame.

## 5. RAM, sites and rows (also in `m3-heroes.md` 6)

* EWRAM 0x0203DC90-0x0203DCBF (`freeze.c` header): counters, the frozen boxes' place in her list (+0x0C/+0x0D, read
  by `samus.c`), five records of 6 bytes (the enemy's own update, its slot, its timer).
* OBJ palette row 14 while anything is frozen. Asked again by the session that started this one when the pickups
  needed a row, and settled the same day (2026-11-15): row 14 stays the freeze's, because Fusion's look is a whole row
  of its own colours; the pickups use her common-sheet rows 2 and 3.
* No patch site, no IWRAM.

## The lead's freezing notes (2026-11-16): an enemy is frozen whole

**The lead:** "Poison worm (and I assume giant worm) still move while frozen", "Frozen Triton still has a hitbox on his
trident", "Ice doesn't seem to freeze fish head, didn't test on bone pillar". Measured (`tools/spikes/samus-mode/
freezeparts.py`, entities dumped in 07-14 and 07-20): an Aria enemy is often several entities, each with its own update.
Triton (enemy 0x43) has a trident, a child entity whose +0x1C is Triton and which attacks through its own call of
Aria's collision step; a Poison Worm (0x47) is a head and four segments of its id, 12-14 px apart; a Fish Head
(0x41) is a pillar of seven heads of its id, 22 px apart, each with HP 280 and a hit handler but an update of its own
(cvaos 0x080B3AEC), not its table entry's (0x080B3F40, the pillar's base), so no head counted as an enemy and none
could be frozen.

`freeze.c`: an entity with HP and a hit handler is a part of an enemy and may be frozen (`enemy_part`; a breakable
wall has HP but no handler); freezing one freezes the enemy (`freeze_group`): its parent (a +0x1C that is a live
entity), whatever names one of the group as its parent, and the entities of its id within 24 px of one of the group,
as far as that chain goes (at most 40); each part's update is held as the struck one's is, so nothing of it moves or
attacks. The records moved to a larger block of the unit's (EWRAM 0x0203D300-0x0203D3EF, 40 records; the five at
FZ+0x10 are unused).

Check `samus-freeze-parts-mars-demo` (new). VERIFIED (2026-11-16): Triton and his trident frozen; the worm's five
frozen and still for 60 frames; the Fish Head pillar's seven frozen. Mutation `alone` (`SM_MUT_FREEZE_ALONE`): 1 of 2,
3 of 5 (each hit freezes only what it struck), 2 of 7; fails. Not measured: Giant Worm (0x3E, the same build as the
Poison Worm's, INFERRED to behave alike) and Bone Pillar (0x08).

### The audit (the lead: "It might be worth doing a frozen enemy audit on all enemies")

`tools/spikes/samus-mode/freeze_audit.py`: one session per enemy id the castle places (113, the first placement of
each), New as Samus with the demo's kit, put 48 px left of it, her beam fired RIGHT and UP three times each; then every
entity of its id or a child of one: how many froze and whether a frozen one moved in 90 frames. Run 2026-11-16
(build/samus-mode/freeze-audit.json):
- **Bosses refused**, as built: Creaking Skull, Great Armor, Big Golem, Headhunter, Death, Legion, Balore, Graham,
  Chaos, Belmont froze nothing.
- **Groups larger than the first build's 12:** Quetzalcoatl (32 entities, 12 frozen) and Man Eater (15, 12 frozen).
  The records went to 40 (the block holds 42) and the group with them: Quetzalcoatl then froze 24 of its parts in one
  run (`freezeparts.py`, 03-02). INFERRED that a snake longer than 40 would still keep its tail going.
- **"Moved while frozen"** was flagged for Peeping Eye, Wooden Golem, Giant Ghost, Demon Lord and Flame Demon. Re-run
  with the camera still (`freezeparts.py`), Wooden Golem's twelve and Flame Demon's nine stayed exactly where they
  froze, and Peeping Eye's frozen parts were killed by her beam within the minute; the audit compared positions to the
  pixel while she fired upward and the camera moved, so those flags are INFERRED to be the audit's own (a pixel of
  scroll, a death), not a frozen part moving. Giant Ghost and Demon Lord were not re-run.
  **Corrected 2026-11-16** (the lead: "Frozen flame demon wings move with screen"): Flame Demon's flag was real. His
  wing parts are not moved by Aria's camera step (+0x59 bit 1 clear: their own update places them), so frozen they
  kept their place on the screen; the stub now moves such a part (`m7-sixth-report.md` 21, check
  `samus-freeze-camera-mars-demo`).
- **Nothing frozen** for many common enemies (Bat, Zombie, Skeleton, ...): the audit's shots did not reach them from
  where it put her (a flyer above, a corridor wall), not a refusal (none was counted). Not judged by this audit.
