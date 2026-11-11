# Port study: Soma's attacks against Fusion's enemies, and the scope of a reduced Soma

Date: 2026-11-11. Research only: nothing here changes the build. Scripts: `tools/spikes/soma-combat/`
(`fusion_damage.py`, `aria_weapons.py`). Outputs: `build/soma-combat/` (git-ignored). Both scripts read the user's
ROMs at run time and print names and counts; no ROM bytes are written to any committed file.
Tags: **VERIFIED** (measured or read this session, method given), **INFERRED**, **ASSUMED**. Everything ran in mGBA
0.10.5 (diamondsoul's prebuilt runner, read-only use) or as static reads; nothing ran on hardware.

Inputs read: `review-soma-in-fusion.md`, `architecture.md` AD-15 to AD-17, `ref/mf` (Fusion decomp: `projectile.c`,
`block.c`, `bg_clip.c`, `room.c`, `escape.c`, `event_checks.c`, `sprites_AI/sa_x*.c`, `sprites_AI/gate.c`, sprite and
block data), `ref/cvaos` (weapon record use in `code_080211F0.c`), the lead's Aria knowledge base (`aos-kb.md` 2 and
8, `fuse-logic.md` weapon table notes). Table addresses for Fusion come from `ref/mf-zm-info`'s `mf_u.sym`
(addresses only; nothing copied).

## Summary

1. **Fusion decides damage per sprite with a 7-bit weakness mask** in the sprite stat table, and per block with the
   "clipdata affecting action" (CAA) a projectile applies. Soma's attacks therefore have to be presented to Fusion as
   one of its own projectile kinds. Hatches open on **any** beam, bomb, missile or power-bomb CAA if the hatch's
   security level is unlocked. No Fusion door needs a particular weapon. (VERIFIED: `BlockApplyClipdataAction`,
   `BgClipCheckProjectileHitHatch`.)
2. **Of the 143 primary sprite types placed in rooms, 28 can be hurt by an uncharged beam, 15 need a charged beam
   (or a missile: "class" is the cheapest weapon, not the only one),
   7 need a missile, 4 need a super missile, 4 need a power bomb, 4 can only be killed by screw attack or speed
   booster (or frozen), and 6 (the SA-X) can only be frozen.** The remaining 75 have no weakness bits: scenery, pads,
   items and bosses that the game damages by special code. **Every Core-X shell and eye (11 secondary types) is
   missile-only**, so Soma needs a missile-class attack to finish any boss. (VERIFIED, `fusion_damage.py`.)
3. **Aria's 59 weapons fall into 6 classes** (byte `+8` of the weapon record): sword 18, heavy 22, thrust 11, fist 5,
   gun 2, whip 1. An emulator swing of 19 weapons gives each class's hitbox reach and timing (table in section 2).
   (Class counts VERIFIED, `aria_weapons.py`. The reach figures are VERIFIED only as readings of the box table; that
   these are the boxes that deal damage is INFERRED: a damage-based check did not succeed, see "Independent
   verification".)
4. **Proposal:** sword, thrust and fist swings count as an **uncharged beam**. Heavy swings count as a **charged
   beam**. A thrown red soul counts as a **missile** and costs MP the way a missile costs ammunition. Bomber Armor
   counts as a **power bomb**. A downward attack (dive kick or slide) counts as a **bomb** against blocks only.
   Everything applies CAA_BEAM to hatches and shot blocks.
5. **Without help, Soma cannot** break the 381 speed-booster block tiles or the 384 screw-attack block tiles. He also
   cannot freeze any of the 43 freezable sprite types (placed in 184 of 382 rooms) to use them as platforms, and he
   cannot outrun the SA-X on foot (it runs at up to 3 px/frame; Soma walks at 1.5, and dashes at 4.0 with Black Panther, measured). Logic tags or swaps must cover these.
6. **A first Soma:** sword, heavy and thrust (51 of 59 weapons). For souls: the Skeleton throw archetype, which in one
   code function also gives Rock Armor and Bomber Armor, plus Malphas (double jump) and Black Panther (dash).
7. **Timed sequences:** 3 escape timers (6:00, 1:00, 3:00 on the display, which runs at about 0.9x real time) and 6
   SA-X sequences in which it runs. Section 5 lists them.

---

## 1. Fusion's damage model as data

### 1.1 How a sprite takes damage (decomp, VERIFIED by reading `src/projectile.c`)

- Weakness mask, word 3 of `sPrimarySpriteStats[id][7]` (vanilla `0x082E4D4C`) and of
  `sSecondarySpriteStats[id][4]` (`0x082E589E`). The bits are: 0 charge beam, 1 beam and bombs, 2 super missile,
  3 missile, 4 power bomb, 5 speed booster and screw attack, 6 can be frozen. The other words are spawn health,
  contact damage and suit-reduction type.
- Each projectile type has its own `...HitSprite` handler. Every handler first checks the sprite's runtime
  properties: `SP_SOLID_FOR_PROJECTILES` (the shot bounces, with no damage) or `SP_IMMUNE_TO_PROJECTILES`. AI code
  sets these flags, not the stat table. Only then does the handler test the weakness mask. Each handler tests its own
  bits:
  - Uncharged beams (2-3 damage) and bombs (8) need bit 1. Exception (verifier, read in `ProjectileWaveBeamHitSprite`
    and `ProjectileIceBeamDealDamage`): once Samus has the ice beam, an uncharged wave/ice shot is accepted on bit 1
    **or bit 6** and then deals 6 damage on bit 0 or 1, so a freezable charge-only sprite (for example Sidehopper,
    mask 121 = bits 0, 3, 4, 5, 6) is hurt by an uncharged ice shot. This only changes Samus's side, not the Soma
    proposal.
  - Charged beams (9-15) and the flare (6-15) accept bit 0 or bit 1.
  - The normal missile (10) needs bit 3. The super (30), ice (40) and diffusion (45) missiles accept bit 3 or bit 2.
  - The power bomb (50) needs bit 4.
  - Screw attack and speed booster contact (`ProjectileContactDamageHitSprite`) kill outright if bit 5 is set.
  - Freezing happens only with ice beam or ice missile, and only when bit 6 is set.
- `ProjecileDealDamage` subtracts the damage and sets the flash timer to 5, 9 or 17 frames by damage size. That
  timer is also the per-sprite hit cooldown. When health reaches 0 the sprite dies.
- **Samus being hurt:** contact goes through `SpriteUtilSamusAndSpriteCollision` (one caller) to
  `SpriteUtilTakeDamageFromSprite` (`0x0800FE18`, 16 call sites; review-soma-in-fusion C6/C7). The damage is the
  stat table's contact damage reduced by `sSuitDamageReductionPercent[type][suit]` (`0x082E493C`). The paths that
  bypass it are still not audited (review N4).

### 1.2 What hurts each placed enemy (VERIFIED, `fusion_damage.py`)

The script reads both stat tables from the ROM and checks their size: the primary table ends where the secondary one
begins. It then walks all 382 rooms of the 7 areas and their three spriteset variants to find which sprite types are
actually placed. Class = the cheapest weapon that hurts the sprite.

| Class | Placed types | Examples (rooms where placed) |
|---|---|---|
| uncharged beam | 28 | Hornoad (7), Zeela (15), Sciser (16), Kihunter (21+9), Owtch (13), Zoro (12), Omega Metroid. Spawn health min 2, median 12 |
| charged beam (cheapest; most also take a missile, e.g. Zebesian 57, Sidehopper 121) | 15 | Sidehopper (13), Zebesians (ground, wall, aqua, pre-aqua), Yard (5), Nahime (7), Fune, Evir, Geemer, gold Sciser and Zebesian, Serris, Yakuza, Nettori |
| missile | 7 | Geron (missile) x3, Geruboss (7), Missile Hatch (2), mimic tanks x2 |
| super missile | 4 | Geron (super) x4 |
| power bomb | 4 | Geron (power bomb) x4 |
| screw/speed only (or freeze) | 4 | Ripper (11), Kago (6), Powamp (4), Zoro cocoon (13) |
| freeze only | 6 | all SA-X variants (contact damage 500) |
| no weakness bits | 75 | pads, gates, X parasites, items, Gadoras, Nightmare (health 1200: damaged by special code) |

Secondary sprites (projectiles and boss parts, 130 types): 9 beam, 9 charge, 13 missile, 1 power bomb, 98 none. All
eleven Core-X shells and eyes and the Gadora eye need a missile; the Gadora eye also takes a charged beam. The gate
switch takes an uncharged beam. (VERIFIED, same script.)

"No weakness bits" is not the same as "cannot be hurt": bosses such as Nightmare and Box and their parts take damage
through their own AI. Each boss needs its own check (INFERRED).

### 1.3 Blocks and hatches (VERIFIED: decomp rules; ROM counts by `fusion_damage.py`)

The script decodes every room's clipdata (RLE, as in `tools/spikes/world-interleave-review/fusion_clip.py`) and maps
each value through the two behaviour tables (`0x083F11E8`, `0x083BF5C0`). Cross-check: the tank tiles come to
20 energy, 48 missile and 32 power bomb, which is Fusion's real 100 items.

| Block (tiles in all rooms) | Broken by (`BlockCheckClipdataAction`, `sBlockWeaknesses`) |
|---|---|
| shot blocks (never/no/reform, incl. 2x2 squares): 1,006 tiles | any CAA: beam, bomb, missile, power bomb, speed, screw |
| bomb blocks 122, bomb chains 327 | bomb, power bomb, speed, screw; chains only start from bomb or power bomb |
| missile blocks 24 | missile only (CAA_MISSILE) |
| power-bomb blocks 127 | power bomb only |
| speed-booster blocks 381 | speed booster only |
| screw-attack blocks 384 | screw attack only |
| crumble blocks 635 | touched by Samus (`ClipdataProcessForSamus`); review M5 says the Soma proxy must repeat this |

**Hatches:** `BlockApplyClipdataAction` passes beam, bomb, missile and power-bomb CAAs to
`BgClipCheckProjectileHitHatch`, which opens any closed, unlocked hatch whose lock level (grey and levels 1-4) is at
or below `gEquipment.securityHatchLevel`. So doors are gated by **security level, never by weapon**. Hatch tiles by
lock colour, counted as vertical runs: white 501, green 38, red 40, grey 22, blue 15, yellow 22 (VERIFIED as counts;
"one run = one hatch" is INFERRED).

## 2. Aria's weapons as data

### 2.1 The table (VERIFIED, `aria_weapons.py`, static)

The weapon record is 59 x 28 B at `0x08505D3C`. The script reads `+8` class, `+0xA` ATK and `+0x10` attribute bits,
and takes names from string-table entries 123+i. `cvaos` `sub_080221CC` uses `+0x12..+0x15` to choose graphics and
animation.

| Class `+8` | Count | ATK range | Members (examples) |
|---|---|---|---|
| 0 sword, one-handed slash or stab | 18 | 5-100 | Knife, Short Sword, Gladius, Whip Sword, Balmung |
| 1 heavy (greatsword, katana, axe, hammer) | 22 | 1-130 | Broadsword, Claymore, Katana, Hammer, Battle Axe, Death's Sickle, Final Sword |
| 2 thrust (rapier, spear) | 11 | 14-102 | Rapier, Estoc, Spear, Lance, Ronginus' Spear, also Positron Rifle |
| 3 fist | 5 | 5-60 | Cestus, Mach Punch, Whip Knuckle |
| 4 gun | 2 | 1-42 | Handgun, Silver Gun |
| 5 whip | 1 | 2 | Valmanway |

Attribute bit `0x2000` marks heavy handling (`fuse-logic.md` 9). The low bits are elements, bit 0 = slash (INFERRED
from the enemy resistance bit order).

### 2.2 Swing shapes and timing (VERIFIED as box-table readings, emulator, `aria_weapons.py --swing`, about 1 s for 19 weapons; that they are the damaging boxes is INFERRED)

Method: load the soma-in-fusion study's control savestate (first room, flat floor, facing right), write the equipped
weapon byte `0x02013268`, hold B for 2 frames, then for 72 frames sample the weapon entity (slot 2, `0x020005EC`), its
box index `+0x73` and the IWRAM box table `0x03001A58`. Box format x, y, w, h relative to the entity: INFERRED, as in
review C2. Soma's origin is at his feet (INFERRED from the 12x28 standing hurtbox). The first 2-4 sampled frames show
the same default box for every weapon, so "own box from" is the first frame with the weapon's own box. It is a proxy
for start-up, not a measured first damaging frame. "Busy" is how long the player's attack flag (`+0x10` bit 0x20)
stays set.

| Weapon (class) | Own box from (f) | Box until (f) | Busy (f) | Reach x (px, + = forward) | Reach y (px above feet) |
|---|---|---|---|---|---|
| Knife (sword) | 5 | 29 | 30 | 3..29 | 22..32 |
| Short Sword (sword) | 5 | 29 | 30 | 11..39 | 22..33 |
| Gladius (sword) | 5 | 29 | 30 | 3..46 | 22..34 |
| Whip Sword (sword) | 7 | 39 | 40 | 7..72 | 23..32 |
| Balmung (sword) | 3 | 39 | 40 | 4..69 | 16..35 |
| Broadsword (heavy) | 3 | 23 | 34 | -14..35 (arc over the head, from behind) | 5..57 |
| Katana (heavy) | 3 | 23 | 34 | -14..33 | 5..55 |
| Hammer (heavy) | 3 | 28 | 47 | -15..33 | 8..52 |
| Battle Axe (heavy) | 3 | 28 | 47 | -18..40 | 4..56 |
| Final Sword, Death's Sickle (heavy) | 3 | 28 | 47 | -23..60 | -23..89 |
| Rapier (thrust) | 4 | 20 | 27 | 11..36 | 23..31 |
| Spear, Ronginus' Spear (thrust) | 9 / 4 | 36 / 33 | 36 | 8..48 | 8..29 |
| Cestus, Mach Punch (fist) | 5 / 2 | 19 / 18 | 20 | 6..33 | 19..35 |
| Silver Gun (gun) | — | 19 | 20 | bullet travels 8 px/f, to 112 px | 24..32 |
| Positron Rifle (thrust class, beam) | 7 | 36 | 36 | 38..134 | 14..30 |
| Valmanway (whip) | 2 | 18 | — | 12..36 | 8..40 |

In short: swords are a horizontal stab or slash at chest height, 30-46 px long and 30 frames busy. Heavy weapons are
an overhead arc from behind Soma to the ground in front, up to about 57 px above his feet, 34-47 frames busy. Thrusts
reach 36-48 px and take 27-36 frames. Fists are the quickest (20 frames) and the shortest.

Not measured: Aria's damage formula (weapon ATK + STR against enemy DEF, `0x080A4C18` area), hit-once-per-swing
rules, crouching, jumping and upward attacks, and the boxes when Soma faces left.

## 3. Mapping proposal: Soma's attacks as Fusion projectiles (proposal; nothing built)

Soma's attack code runs Aria-shaped hit tests in Fusion units (1 px = 4 sub-pixels). For each sprite his box touches,
it calls the **matching Fusion `...HitSprite` handler**, or a twin of it that does not try to clear a projectile slot.
For the box's leading edge it calls `BlockApplyClipdataAction` with the chosen CAA. Fusion's flash timer gives one hit
per sprite per few frames, the way a beam's does.

| Soma attack | Counts as (sprite) | CAA (blocks, hatches) | Damage proposal | Why |
|---|---|---|---|---|
| sword, thrust, fist, whip swing | uncharged beam: needs weakness bit 1 | CAA_BEAM | 2-3 (power-beam scale); later scaled from ATK, e.g. ATK/10 clamped 2..15 | Hurts the 28 beam-weak types, opens hatches, breaks the 1,006 shot-block tiles, presses gate switches. It does not hurt charge-only enemies, which is how Samus's beam behaves too |
| heavy swing | charged beam: bit 0 or 1 | CAA_BEAM | 10 (charged scale) | Gives the slow heavy class a purpose: it reaches the 15 charge-only types (Sidehopper, Zebesians, Yard, Nahime), as Fusion's charge shot does. Its 57 px vertical arc also reaches high switches and ceiling crawlers |
| gun shot | uncharged beam | CAA_BEAM | 2-3 | It is a real moving projectile; it could reuse a beam slot |
| thrown red soul (Skeleton archetype: bone, rock) | missile: bit 3 | CAA_MISSILE | 10 | MP stands in for missile ammunition. Needed for every Core-X (11 types), Geron (missile) and Geruboss, the Missile Hatch and the 24 missile-block tiles |
| Bomber Armor (same code archetype) | power bomb: bit 4, plus a wide radius | CAA_POWER_BOMB | 50 | The power-bomb Gerons and the 127 power-bomb tiles; high MP cost (its record reads 80, INFERRED to be MP) |
| downward attack: dive kick (Kicker Skeleton) or slide attack box | none against sprites (normal contact rules) | CAA_BOMB at the box's lower edge | — | Bomb blocks (122) and chain starts (327) sit in floors and tunnels; this keeps Soma from needing bombs |
| Soma touching a sprite | Soma takes the sprite's contact damage through his own damage path; he never kills by touch | — | Fusion damage x a scale to Soma's HP | Contact damage is 15-120 for ordinary enemies and 500 for the SA-X |

Supporting facts:
- Red souls Skeleton, Rock Armor and Bomber Armor share one code pointer (`0x08023C85`) in the red-soul table
  (`0x080E1598`). So one archetype yields three souls: VERIFIED as a pointer comparison; the behaviour is INFERRED.
  The record's `+6` u16 reads 8, 22 and 80 for Skeleton, Rock Armor and Bomber Armor; reading it as MP cost is
  INFERRED.
- A missile-class soul must not open hatches above the security level. It cannot, because hatch opening already
  checks the level (VERIFIED, 1.3).

**What Soma cannot do on the station without help** (counts VERIFIED, `fusion_damage.py`; which of them lie on
required paths is not established, review N5):

| Gap | Count | Way out |
|---|---|---|
| speed-booster blocks | 381 tiles | logic tag plus swap to Samus, or a Black Panther dash that applies CAA_SPEED_BOOST (proposal, needs the lead) |
| screw-attack blocks | 384 tiles | logic tag plus swap |
| screw/speed-only enemies (Ripper, Kago, Powamp, Zoro cocoon) | 4 types, placed in up to 34 rooms | avoid them, or swap. Freezing does not help Soma, because he has no ice |
| freezing enemies to use as platforms | 43 freezable types in 184 of 382 rooms | Soma has no ice. Logic must not assume frozen platforms; swap |
| charge-only enemies with a light weapon | 15 types | heavy class, a soul, or avoid |
| missile-only Core-X and bosses | 11 Core-X types and every boss that ends in one | a missile-class soul is required, so it belongs in the reduced Soma |
| 4-block ledges (Soma's jump is 51.8 px) | not counted here | Malphas double jump (86.7 px), review C1/C2 |
| SA-X chases | 6 sequences | section 5 |

## 4. A first Soma: three weapon classes and a few souls

**Weapon classes: sword, heavy, thrust.** Together they hold 51 of the 59 weapons (VERIFIED, 2.1), so almost any
weapon the seed gives Soma works on the station.
- **Sword:** the starting Knife is class 0. It is the general-purpose weapon (uncharged beam).
- **Heavy:** it is the only melee class that can answer charge-only enemies under the proposed mapping. Its arc
  covers 52-57 px above Soma's feet and about 15 px behind him.
- **Thrust:** at 36-48 px it has the longest melee reach and keeps Soma further from contact damage.

Fists (5 weapons), guns (2) and Valmanway (1) can borrow the sword mapping later. Guns are the cheapest to add, since
a gun shot is a moving projectile like a beam.

**Souls (five, from three code paths):**
1. **Skeleton** (red, throw): the missile analogue. It is required for Core-X fights and missile blocks.
2. **Bomber Armor** and **Rock Armor**: from the same code function as Skeleton, so nearly free. Bomber Armor is the
   power-bomb analogue.
3. **Malphas** (double jump): 86.7 px clears Fusion's 4-block ledges, which Samus's plain jump (70.75 px) also
   clears (review C1-C4).
4. **Black Panther** (dash): the only answer to SA-X chases and escape timers short of swapping. Measured: **4.0 px/frame**
   with the blue soul held, against 1.5 walking. That is faster than the SA-X's top run (3 px/f) and Samus's ground cap
   (VERIFIED, `aria_panther.py`: blue soul 3 equipped at `0x0201326A`, RIGHT+R for 90 frames, 337 px against 132 px
   walking; MP fell from 80 to 78 in that time, so the drain rate is not settled).

The dive kick (Kicker Skeleton, ability bit 3 per the review, not yet confirmed: review N8) is the cheapest way to
get bomb-block access, and it is the sixth candidate. Flight souls (Giant Bat, Flying Armor) would bypass too much of
Fusion's logic for a first Soma (ASSUMED; a randomizer decision for the lead).

## 5. Timed and forced sequences a slow walker must survive

Soma walks at 1.5 px/frame (review C2). Samus's ground cap is 3.0 px/frame (report 08).

| Sequence | Limit or pursuer speed | Source | Soma risk |
|---|---|---|---|
| Boiler meltdown escape (after the Wide Beam / leaving the ARC navigation room events) | 6:00 on the display | `EscapeSetDigits` `ESCAPE_MELTDOWN`; events from `EventCheckOn_Escape` | medium: long route at half speed |
| Restricted Lab detachment escape (`EVENT_60_SECONDS_TO_DETACHMENT`) | 1:00 | same, `ESCAPE_RESTRICTED_LAB` | **high**: tight even for Samus |
| Orbit-change escape (end game, from `EVENT_ORBIT_CHANGE_IMPLEMENTED` on) | 3:00 | same, `ESCAPE_ORBIT_CHANGE` | high; includes Omega Metroid, which takes only beam (bit 1) |
| SA-X TRO 1 encounter and escape | runs | `sa_x_tro_1.c` (10 run/chase routines) | pursuit |
| SA-X NOC chase | runs, waits in doors during the chase, lays a power bomb | `sa_x_noc.c` | pursuit |
| SA-X ARC encounter and chase | runs, opens doors during the chase | `sa_x_arc.c` | pursuit |
| SA-X TRO 2 encounter | runs | `sa_x_tro_2.c` | pursuit |
| SA-X boss fight | runs | `sa_x_boss.c` | its stat weakness is freeze only, and the rest is special code (not checked). Soma cannot freeze |
| SA-X with Omega Metroid | runs | `sa_x_omega.c` | end-game sequence |
| Habitation gate (after the animals are released) | closes after 210 frames (3.5 s) | `gate.c` `GateClosed`, `workY = 210` | **high**: a 3.5 s window at half speed |

- **Escape timer rate (INFERRED from `EscapeUpdate`):** the hundredths digit drops by 2 and 1 on alternate frames,
  so 1.5 hundredths per frame, about 89.6 per second at 59.73 Hz. A displayed 6:00 lasts about 6:42 of real time,
  1:00 about 67 s and 3:00 about 3:21. The timer stops while `gPreventMovementTimer` is non-zero.
- **SA-X speed (VERIFIED, read from the ROM at `0x082E6BBC`/`0x082E6BCC` and matching `ref/mf`):** walking ramps from
  1 to 2 sub-pixels per frame (0.25-0.5 px/f). Running ramps from 4 to 12 sub-pixels per frame (1-3 px/f) over about
  64 frames. Soma at 1.5 px/f is caught once it reaches full speed. Its contact damage is 500, and its ice beam does
  200 (secondary stats, VERIFIED).
- Hatch locks during events (`RoomEffectLockHatchesWithTimer`, `sHatchLockEvents`) close doors behind the player.
  They are not time limits.

**Recommendation for logic (needs the lead):** tag the Restricted Lab escape, the habitation gate and all SA-X
pursuits as "Samus, or Soma with Black Panther". Tag the meltdown and orbit escapes as "Samus, or Soma with a
measured margin". Black Panther runs at 4.0 px/f, so the SA-X tags are sound if its MP drain allows a whole chase (not measured).

## 6. Not done, and what to do next

- Not measured: Aria's damage formula; which Aria box frames actually deal damage; Black Panther's MP drain; boss-by-boss
  damage paths in Fusion (Nightmare, Box, Yakuza, Ridley and the rest); which blocks and freeze platforms lie on
  required paths (needs the route graph); left-facing, crouching and aerial swings.
- Next, most valuable first:
  1. Build the mapping as a test unit (`src/kernel/testhooks/<name>/`). On a Fusion image, spawn a box that calls
     `ProjectileNormalBeamHitSprite`'s logic against a Hornoad and `BlockApplyClipdataAction(CAA_BEAM)` on a shot
     block and a hatch. This is the M6 exit test, and it works without Soma's movement.
  2. Walk each escape route and SA-X chase with a Soma-speed model (1.5 px/f, and 4.0 px/f with Black Panther) to
     turn section 5 into logic tags.
  3. Re-run `fusion_damage.py` per required room once the route graph exists, so the counts become logic tags.

## Independent verification (2026-11-11, second agent)

What was re-run, re-measured or re-read, and what changed in this document.

**Re-runs.** `fusion_damage.py` gave a JSON byte-identical to the author's (`cmp`), so every Fusion count in sections
1-3 reproduces. `aria_weapons.py` gave the same class counts and ATK ranges (18/22/11/5/2/1) and the same swing
unions as section 2.2, except that the script's raw union starts at x = 5 for most weapons because it includes the
default box of the first frames; the table's lower x bounds (for example Short Sword 11) are hand-trimmed from the
per-frame data, which matches the stated method. VERIFIED (re-run, outputs compared).

**Decomp re-read.** Bit order 0 charge, 1 beam/bombs, 2 super, 3 missile, 4 power bomb, 5 speed/screw, 6 freeze:
VERIFIED (`include/constants/sprite.h`). Weakness is word index 3 of the 7-word primary stat entry
(`GET_PSPRITE_WEAKNESS`): VERIFIED, and my own read of the ROM at `0x082E4D4C + id * 14` gives Hornoad 122, ground
Zebesian 57, Geron (missile) 56, Sidehopper 121, the same as the author's JSON. The per-handler rules in 1.1 match
`projectile.c`, with one case the author missed (the ice-beam path, now added in 1.1). "Class" in 1.2 means the
cheapest weapon that works; most "charged beam" sprites also take missiles. Wording fixed in the summary and table.

**Emulator, Fusion weakness (VERIFIED, `verify_fusion_weakness.py`, one tracer session, mGBA 0.10.5).** Image: the
soma-proto Sector 1 save-room image (copied to `build/verify-soma-combat/fusion-s1.gba`) with the Soma flag clear, so
vanilla Samus code runs. She walks into room 21; the test moves sprite slot 1 40 px in front of her before each shot
and gives her missiles (`gEquipment.weaponsStatus` bit 0, 20 missiles).
| Sprite (weakness) | Uncharged beam | Missile | Matches decode |
|---|---|---|---|
| ground Zebesian, id 115, as placed (57: no bit 1) | 90 → 90, four shots | 90 → 80 (control: the same placement is hit) | yes: immune to uncharged beam, takes a missile |
| id rewritten to Geron (missile), 65 (56) | 30 → 30, two shots | 30 → 20 | yes: missile needed |
| id rewritten to Hornoad, 18 (122) | 30 → 28 | 28 → 18 | yes: dies to anything; at 2 HP one beam shot took it to 0 and an X parasite (id 56) spawned |
Caveat: cases 2 and 3 rewrite the sprite id byte of a Zebesian, so the weakness lookup is real but the sprite's AI and
hitbox are a test artefact; only case 1 is a genuine placed sprite. The first missile press after arming often did not
fire (count unchanged); only shots where the missile count fell are counted. Damage values 2 (power beam) and 10
(missile) match 1.1.

**Emulator, Aria reach (NOT achieved).** `verify_aria_reach.py` tried to measure reach by effect: move a room entity in
front of Soma at 10-64 px and swing Knife, Broadsword and Spear. The control savestate's room has no enemy with HP;
the entity used (slot 0x1C, update `0x0805B749`, unidentified) never reacted at any distance, with no positive
control, so the run proves nothing. The reach table in 2.2 therefore rests only on the author's reading of the box
table at IWRAM `0x03001A58` (box format x, y, w, h: INFERRED), and its tag is downgraded to say so. Also unexplained:
Final Sword and Death's Sickle reach 23 px **below** the feet (y union -89..23), which may be a second entity (an
effect) rather than the blade.

**What remains unproven.** Which Aria box frames deal damage and their real reach; whether a missile-class swing
should be allowed to break missile blocks that a seed expects Samus to reach (logic, not engine); the boss damage
paths (unchanged from section 6). Central conclusions not refuted: Fusion's damage is a per-sprite mask, and Soma
needs a missile-class attack for Core-X. Hatch rule re-read in `block.c` (`CAA_BEAM`, `CAA_BOMB`, `CAA_MISSILE`,
`CAA_POWER_BOMB` all call `BgClipCheckProjectileHitHatch`, which takes no weapon argument) and `bg_clip.c`: VERIFIED
by reading, with two details 1.3 left out: hatches with the `locked` flag (event locks) are skipped, and the function
returns at once when `securityHatchLevel > 4`. Hatch opening was not tested in the emulator by me.

## Reproduce

```sh
python3 -I tools/spikes/soma-combat/fusion_damage.py              # < 1 s; writes build/soma-combat/fusion_damage.json
DIAMONDSOUL_DIR=<diamondsoul> python3 -I tools/spikes/soma-combat/aria_weapons.py \
    --swing 0,3,5,6,17,18,26,28,34,38,39,40,43,49,50,52,56,57,58   # about 1 s; needs build/soma-in-fusion/aria-control.state
```

`aria_weapons.py` changes directory to the repository root because the runner's command line splits paths on spaces.
`DIAMONDSOUL_DIR=<diamondsoul> python3 -I tools/spikes/soma-combat/aria_panther.py 3` measures walking speed and the
speed with blue soul 3 (Black Panther) held, in under 1 s. The control savestate comes from
`tools/spikes/soma-in-fusion/boot_aria.py`.
