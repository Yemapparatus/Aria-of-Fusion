# M11: the station's enemies' elements (Soma's round 5, lane R)

The station's enemies and bosses are weak to, or resist, the elements of Soma's attacks, by the lead's table
(`00-lead-directives.md`, 2026-11-19, "after round 4" ae18819 and "round 5's questions answered" 7f62546), with Aria's
own effect on damage. Code: `src/soma/elements.c` (new), hooks in `soma.c` `swing_hit`, `combat.c` `attack_box`,
`boss.c` `boss_attack`, `elemfx.c`, `sound.c`. Checks `soma-elements`, `soma-elements-b`, `soma-elements-c` (each with
`-mars-demo`). Spikes `tools/spikes/soma-elements/aria_rule.py` (Aria measured) and `census.py` (where Fusion's sprites
are).

Claims are tagged VERIFIED (measured or read here, how said), INFERRED or ASSUMED.

## 1. Aria's rule, read and measured

**Read** (cvaos `sub_0806B7D8`, Xanthus's `CalcDamageToEnemy`, 0x0806B7D8-0x0806BAB8): every hit on an enemy goes
through it.

- **The attack's elements** (r8): for a weapon's hit (attack flag 2) the weapon's record +0x10 (`GetCurrentWeaponPointer`);
  for a red soul's (flag 8) the red soul's record +0x0C (`sub_0802D244`); for a blue soul's touch (flag 0x10)
  EwramData +0x131C4, which each blue soul's own code sets. A hit with none of those flags (the dive kick) has no element
  (INFERRED: no other source is read). A weapon's bit 0x1000 halves its hit (the Handgun; not built on the station).
- **W = the enemy's weaknesses (table +0x1A) & the attack's.** If W is not 0: a status in W (bits 0xFC0) is put on the
  enemy (Stone 0x100 petrifies it and the hit is worth 0 before DEF; Poison 0x40 sets its DEF to 0 and takes a quarter of
  its +0x3C); a Curse (0x80) adds a quarter of its HP (`asrs #18` of its s16 HP) to the hit; then if W has a bit of
  0x3F: **x1.25 when that is Slash alone** (`d + d >> 2`), **x2 otherwise**, and the effect index n is W's highest
  element (Holy 6, Dark 5, Thunder 4, Water 3, Flame 2, Slash 1).
- **Else, resisted** (table +0x1C) when every element of the hit but Slash is resisted, or when the hit is Slash alone and
  Slash is resisted: **d - d >> 1** (half, rounded up), n 0.
- **Else** n is the hit's own highest element, Slash made 0 (the plain effect).
- Then the enemy's DEF (+0x3D): (d - DEF / 2) x (256 - DEF) / 256, at least 1; a petrified enemy takes it twice, n 0.
  Aria plays song n of 0x08526D0C and makes the hit effect n (`sub_0806B5DC`) for every hit.

**Measured** (VERIFIED, `aria_rule.py`, the soma-combat lab's image: New as Soma, 00-03, the zombie nearest him held
at his blade, its HP 999 and its DEF 0 before each swing, its enemy id (+0x36) changed so that Aria reads another row of
its table while the zombie's own update runs on; one swing each; the HP lost and the effect entity's index read):

| Weapon (elements) | Neither (0x06) | Weak | Resisted |
|---|---|---|---|
| Durandal (Slash) | 68, n 0 | Slash (0x00): 85 (x1.25), n 1; Slash with Flame resisted (0x2A): 85, n 1 | Slash (0x3A): 34, n 0 |
| Laevatain (Slash, Flame) | 75, n 2 | Flame (0x22): 150, n 2; Slash with Flame resisted (0x2A): 93, n 1 (weakness first); Slash and Flame (0x03): 150, n 2 | |
| Rahab's Sword (Slash, Water) | 62, n 3 | Slash with Water resisted (0x03): 77, n 1 | Water (0x07): 31, n 0 |
| Vjaya (Thunder) | 40, n 4 | Thunder (0x3C): 80, n 4; Thunder with Slash resisted (0x3A): 80 | |
| Kaladbolg (Slash, Dark) | 94, n 5 | Slash (0x00): 117, n 1 | Dark (0x02): 47, n 0 |
| Mystletain (Slash, Holy) | 46, n 6 | Holy (0x02): 92, n 6; Slash (0x00): 57, n 1 | |
| Muramasa (Slash, Curse) | 54 | Curse (0x23): 303 = 54 + 999 / 4, n 0; Slash and Curse (0x03): 378 = (54 + 249) x 1.25, n 1 | |
| Bamboo Sword (none) | 11, n 0 | Slash (0x00): 11, n 0 | |

So the lead's confirmed Reading ("weak and resist take Aria's own effect on damage") is: **x1.25 for a Slash-only
weakness, x2 for any other weakness, half when resisted, a quarter of the enemy's HP added for Curse**.

**The bits** (Aria's code orders them; the names are DSVEdit's): 0x01 Slash, 0x02 Flame, 0x04 Water, 0x08 Thunder,
0x10 Dark, 0x20 Holy, 0x40 Poison, 0x80 Curse, 0x100 Stone. The lead's **"Sword" is Slash** (VERIFIED: bit 0 is on every
blade of Aria's below and is the one bit the x1.25 rule singles out); **"Fire" is Flame** (Laevatain, the Flame souls);
**"Ice" is Water** (Rahab's Sword, whose hits draw Aria's ice effect, `m8-soma-mode.md` 63); **petrify is Stone**.

**Which weapons carry which** (VERIFIED, read in the user's ROM, the records' +0x10; 0x2000 on the heavy weapons, spears
and hammers is not read by the rule):

- Slash alone: the Knife, Baselard, Combat Knife, Short Sword, Bastard Sword, Gladius, Gram, Durandal, Burtgang,
  Katana, Osafune, Onikiri, Kunitsuna, Yasutsuna, Rapier, Estoc, Cutall, Silver Gun, Valmanway; and with 0x2000 the Whip
  Sword, Balmung, Broadsword, Scimitar, Claymore, Great Sword, Joyeuse, Ascalon, Final Sword, Battle Axe, Spear, Trident,
  Lance, Partizan, Gabolg. The Handgun: Slash and 0x1000 (halved in Aria).
- Flame: Laevatain (with Slash), the Positron Rifle. Water: Rahab's Sword (with Slash). Thunder: Vjaya, the Tallhammer,
  Gungner. Dark: Kaladbolg, Dainslef, Death's Sickle (with Slash). Holy: Mystletain, Claimh Solais, Ronginus' Spear
  (with Slash). Curse: Muramasa (with Slash). Stone: Milican's Sword (with Slash). Poison: Hrunting (with Slash), the
  Poison Fist.
- None: the Bamboo Sword, the Hammer, Warhammer, Excalibur, Cestus, Kaiser Knuckle, Mach Punch, Whip Knuckle.

**Which red souls** (VERIFIED, read, the records' +0x0C; by the equipped byte):

- Slash: Winged Skeleton, Axe Armor, Skull Archer, Killer Fish, Tiny Devil, Durga, Evil Butcher, Harpy, Needles, Disc
  Armor, Ripper, Gladiator, Red Minotaur. Flame: Zombie Soldier, Werewolf, Ukoback, Fish Head, Nightmare, Biphron,
  Mandragora, Beam Skeleton, Demon Lord, Flame Demon, Bomber Armor. Water: Merman, Man-Eater. Thunder: Lightning Doll.
  Dark: Legion. Holy: Ghost, Valkyrie. Curse: Siren. Stone: Cockatrice. Slash and Poison: Skull Millione.
- None: Bat, Skeleton, Blue Crow, Rock Armor, Student Witch, Arachne, Fleaman, Waiter Skeleton, Altair, Mudman, Une,
  Slime, Dryad, Werejaguar, Weretiger, Giant Skeleton, Balore, Killer Doll, Nemesis, Kyoma Demon, Chronomage (Killer
  Mantle: 0x800 only, no element of the rule).

**Which blue souls** (VERIFIED, `aria_rule.py MODE=blue`: +0x131C4 set to 0xBEEF, the soul equipped, R held 40 frames):
Black Panther Slash (its base +0x131C2 8), Buer Flame (12), Giant Ghost Holy (30), Catoblepas Stone (10), Bone Pillar
Flame (20), Cagnazzo none (12), Shadow Knight Slash (35), Persephone none (10), Death Slash (20). Read, not measured:
the Witch Holy (the Giant Ghost's routine), Creaking Skull none, Imp Slash and Dark, Alastor Slash. Not read: Big Golem,
Devil, Manticore, Curly (lane O2 measures them when it builds them). The others set nothing.

## 2. The station's table

The lead's words (ae18819, 7f62546) by Fusion's area (gCurrentArea) for every enemy there, then rows by the sprite's
owner (its primary id; a secondary sprite's, the primary it belongs to, SpriteData +0x23, as `boss.c` `boss_k`):

| Area | Weak | Resists |
|---|---|---|
| Main Deck (0) | Sword (every enemy not below) | |
| Sector 1 SRX | Sword | |
| Sector 2 TRO | Fire | |
| Sector 3 PYR | Ice | Fire |
| Sector 4 AQA | Thunder | Fire, Ice |
| Sector 5 ARC | Fire | Ice |
| Sector 6 NOC | Holy | Dark |

| Owner (mf `include/constants/sprite.h`) | Where | Weak | Resists |
|---|---|---|---|
| Zombie 0x37 | anywhere | Sword, Holy | |
| Space Pirates: Zebesian wall 0x14, ground 0x73, gold 0xA2, aqua 0xB3, pre-aqua 0xB4, gold door lock 0xC8 | anywhere | Dark, Holy | |
| Space Pirates (the same) and Kihunters (flying 0x5B, ground 0x5C, hive 0x5D) | anywhere | + Curse | |
| Arachnus 0x3A | anywhere | Sword | |
| B.O.X. 0x62, B.O.X. 2 0x55 | anywhere | Thunder | |
| Yakuza 0x51 | anywhere | Fire, Holy | Dark |
| Nettori 0x54 | anywhere | Fire | Ice |
| Nightmare 0xCE | anywhere | Holy, Thunder | Dark |
| Ridley 0xCB | anywhere | Sword | Fire |
| The SA-X: the boss 0xC0, its monster 0xC1, and its other sprites (0x11, 0x8C, 0x8D, 0xA0, 0xBC, 0xC9, 0xCD) | anywhere | Ice | |
| The Omega Metroid 0xC3 | anywhere | Ice | |
| Zazabi 0x4B, Serris 0xA6, Mega Core (the Varia Core-X 0x46 with Mega-X and its shields) | (no row) | their sector's | |
| Every other Core-X: the ability cores 0x3F, 0x44, 0x45, 0x47-0x49, 0x4D; the beam Core-X 0x56-0x59, 0xC2; the formation 0x40 | anywhere | neutral | |

Poison does nothing ("Poison is meaningless"): no enemy is given it and the rule ignores it. The petrify element is
not in the table: it freezes what Samus's Ice Missile freezes (section 3).

**Where the classes are** (VERIFIED, `census.py`: every room's default and event sprite lists through their spritesets,
on the vanilla, mars and mars-demo bases alike, events aside): zombies in Main Deck rooms 10, 12, 14, 21, 35 and Sector 1
room 0; Space Pirates in Main Deck rooms 50, 51, Sector 1 rooms 8, 16, 18, 21, 22, 25, 35, 51, Sector 4 room 17 and
Sector 5 rooms 15, 28, 36, 45, 46; Kihunters in Main Deck rooms 6 and 49 (after events) and across Sector 2.

**Readings, and the open question:**

- **Answered (the lead, 2026-11-19, asked by this lane; recorded in `00-lead-directives.md` by the coordinating
  session):** the class rule goes with the enemy everywhere. Space Pirates: "Dark and Holy everywhere" (plus Curse), not
  their sector's rule; the zombie in Sector 1 room 0: "Sword and Holy", as every zombie. Only the Main Deck's "every
  other enemy is weak to Sword" is the Main Deck's alone. Built: the class rows' area is any (`CLASS_AREA`); the
  reading built before the answer (the classes on the Main Deck only, the sector's rule elsewhere) is the checks'
  mutation `classmd` (`SOMA_EL_MUT_CLASS_MAIN_DECK`).
- **Reading:** "Mega Core" is the whole Varia Core-X fight (its core 0x46, Mega-X and the shields, and the core after
  Mega-X); the other bosses' Core-X are "every other Core-X", neutral.
- **Reading:** the SA-X's other appearances carry its Ice weakness too (Fusion's own rules keep them out of harm).
- **Reading:** on an enemy weak to Slash, Aria plays Slash's own hit song (158) and draws Slash's effect, even for
  Rahab's Sword or Mystletain (their Ice and Holy are not in W). The station draws Slash's effect and plays no element
  song there (n under 2, as the plain hit), keeping the station's own sounds, as plain hits always have.

## 3. Built

- **`src/soma/elements.c`**: the table (ROM, const) and Aria's rule. `soma_el_sprite(slot)` gives the sprite's weak and
  resisted elements; `soma_el_worth(slot, atk, d)` applies the rule to a hit's worth before the station's scale (Aria
  applies it to its own figure, so the station applies it to the same figure: the swing's ATK, a soul's worth) and
  records the effect index, the multiplier and a Curse; `soma_el_bonus(slot)` gives the Curse's quarter of the sprite's
  Fusion health by the same multiplier, added after the scale; `soma_el_weapon`, `soma_el_red`, `soma_el_blue` give
  the attack's elements (the blue souls' as measured, section 1).
- **The swing and the gun's shot** (`soma.c` `swing_hit`): the weapon's elements on every landed hit; the effect drawn
  with the rule's index; the frame's highest index plays its song.
- **Red souls** (`combat.c` `attack_box`, its new last argument): the spear, the Slime, `sc_red_hits` (lane O's souls),
  `sc_stone_hits` (Cockatrice), Mandragora's blast: the red soul's record elements. Bomber Armor's blast goes through
  `sc_red_hits`. Each hit draws its element's effect (elemfx.c, at Aria's point from the soul's box) and the call's
  highest index plays its song (`m8-soma-mode.md` 65.1's open item).
- **Blue souls**: Buer's wheels (Flame), Black Panther's dash (Slash), Catoblepas's clouds (Stone: no damage rule; its
  freeze as before), `sc_blue_box` (Shadow Knight and lane O2's guardians: the elements of the blue soul out). The dive
  kick none.
- **Zazabi** (`boss.c` `boss_attack`): its fixed 10 a hit (Fusion's, as Samus's missile) through the rule with the
  attack in hand's elements (`soma_el_set_attack`, set by the swing and the red souls before the call): a Fire attack
  takes 20. Not run in the emulator (a Zazabi fight is lane B's; section 4).
- **Sounds** (`sound.c` `soma_snd_hit`): the song of the rule's index when 2 or more. Rahab's ice song and
  Mystletain's holy song are silent on an enemy that resists them (index 0). The song is asked on the hit's frame and,
  as every sound of his, may be refused by Fusion's `InitTrack` priority while another plays on its player (the checks
  read what was asked).
- **Effects** (`elemfx.c` `soma_efx_hit(slot, n, ...)`): the rule's index; Slash's own effect (index 1) now shows on a
  Slash weakness.
- **Milican's Sword** (`soma.c` `swing_hit`, the Stone element of the weapon): a sprite Fusion's Ice Missile freezes
  (`WEAKNESS_CAN_BE_FROZEN`, not immune) is frozen as `attack_box`'s `ON_FREEZE` freezes for Catoblepas and Cockatrice
  (`m8-soma-mode.md` 61): solid for projectiles, frozen and not hurt; not hurt by his sword (a Ripper), frozen; hurt,
  hurt and frozen (a hit that would kill it unfrozen leaves 1 health). **The logic does not count it**: nothing in
  `tools/soma_logic.py`, `tools/soma_pickups.py` or the gate facts names it (VERIFIED, `grep -i milican tools/`).
- **RAM**: `struct El` at IWRAM 0x03006D40-0x03006D5F (lane R's round-5 range, the coordinating session's `r5-ram.md`;
  `m3-heroes.md` 6), used to +0x16. No OBJ tile, palette row or patch site (the effects keep elemfx.c's slot).
- **Frame time**: the rule runs only on a hit (a table scan of 46 rows); the swing frames gain one call
  (`soma_el_set_attack`) and the weapon's elements read (INFERRED: tens of cycles against the 10-15 scanlines of
  `m8-soma-mode.md` 65.2; `soma-weapon-gfx-mars-demo` in the suite is the measure).

## 4. The checks

`soma-elements`, `soma-elements-b`, `soma-elements-c` (vanilla), each with `-mars-demo` (`tools/README.md`). The soma-life
image with `SOMA_EL_TEST`; New with SOMA, his record with the weapons owned, a hand-over to Sector 1's save room, then
warps into each area (its save room, room 1; the Main Deck's room 8). He is held where he arrives; a Hornoad (an "other
enemy") is held at his chest, health 400, its slot's remainder 0; his ATK and INT put to 200 so that the multipliers
show. Each step: the Fusion damage taken equals the lead's table through Aria's rule, computed in the check from the
directives' words and Aria's ROM (not from `src/soma`); the hit's index (struct El +0); the song asked (Aria's of that
index, or none); the effect drawn with that index. Steps by area: section docstring of
`tools/emu_checks/soma_elements.py`.

**The bosses' stand-in:** a boss cannot be fought in each run, so the held Hornoad's slot answers for the boss's owner id
(struct El +0xC slot, +0xD id; compiled only with `SOMA_EL_TEST`) in the boss's own area. This proves each boss's row
on the real damage path; it does not prove the boss's own fight (its Fusion weakness and scale, its parts' owner), which
lane B's fights cover. Zazabi's fixed hit (`boss_attack`) is not run.

**Mutations** (`SOMA_ELEMENTS_MUTATE`): `none`, `slash`, `resist`, `curse`, `petrify`, `sound`, `fx`, `soulfx`, an area
each (`md`, `s1`-`s6`), a row each (`zombie`, `pirate`, `pcurse`, `kihunter`, `arachnus`, `ridley`, `yakuza`, `sax`,
`omega`, `nettori`, `corex`, `box`, `nightmare`, `box2`), and `classmd` (the classes on the Main Deck only). Results:
section 7. Each check has a Space Pirate outside the Main Deck (Sectors 1, 2, 6) and `soma-elements` a zombie in
Sector 1.

## 5. For the other lanes

The interface is in the shared notes (`lane-R-elements.md`) and section 3. Lane O's and O2's souls get the elements
through `sc_red_hits`, `sc_stone_hits` and `sc_blue_box` with no call of their own; lane B's bosses through the rows;
a boss path of its own calls `soma_el_worth` and `soma_el_bonus`. A blue soul whose entry in `BLUE_EL` is 0 and not
measured (Big Golem, Devil, Manticore, Curly) should be measured with `aria_rule.py MODE=blue` when built.
Since the second part (sections 8-11): `boss.c boss_shielded` takes the Fusion weakness bits the attack acts on (a
path of another lane's own passes them; `attack_box` and `swing_hit` already do), `boss_turned` answers a sprite an
attack cannot hurt, a Ripper is hurt only through `ON_SCREW`, and every hit sings (a check that wanted silence on a
plain hit wants Aria's 164).

## 6. Other checks the table changed

The table changes his figures on the Main Deck and in Sector 1 (every Slash weapon x1.25) and in the sectors that
resist; four existing checks asserted the old figures, and two placed element steps on the Main Deck. Each now computes
what it wants through the same independent model (`soma_elements.py`'s `table` and `rule`), so a change of the table
moves them together:

- `soma-balance` (W: Burtgang x1.25 in Sector 1's tube room; B: Buer's Flame meets nothing; P: the dash's Slash x1.25),
  `soma-souls-stats` (the Broadsword on room 21's Space Pirate: x1.25 by the sector's Sword), `soma-souls-sk` (Shadow
  Knight's Slash on the same), `soma-redsouls` (the spear's Slash x1.25 on the same pirate, its hits 12 and 13 by turns
  where Samus's missile takes 10; the Slime none; Mandragora's Flame none). Each on both bases.
- `soma-fixes-1119b`'s element step and `soma-fixes-1119f`'s fx step moved from Main Deck room 8 to Sector 2 room 46,
  where no weapon of theirs meets a weakness or resistance but Laevatain's Fire, whose index stays Flame's: their
  expectations hold as written. `soma-fixes-1119b`'s mutation `element` (`SOMA_SND_MUT_ELEMENT`) now also silences
  `sound.c` `soma_snd_hit` (it still fails, VERIFIED).
- With the lead's answer (section 2) room 21's Space Pirate takes its class rule in Sector 1 (Dark, Holy, Curse), so
  the Broadsword, Shadow Knight's Slash and the spear meet nothing there: those three checks' figures are x1 again (the
  spear's 10, as Samus's missile), through the same model; `soma-balance`'s Hornoad keeps Sector 1's Sword (x1.25).

## 7. State at the commit

- The suite (`make test JOBS=10`) at 3fdef59, with the lead's answer built: 227 unit tests OK; 286 emulator checks PASS
  (VERIFIED, run here), though not in one run: under the laptop's load (about 60, other lanes' suites) the run lost
  `fusion-elevator` and `fusion-elevator-mars` to the runner's wall-clock limit, and a tracer of `fusion-checkpoint`
  that timed out ended the job pool with 49 checks unreported; those 51 were run again together (`--jobs 10`, load
  about 11) and all PASS. On the run before the answer (63a86f0) the four checks of section 6 had failed on both bases
  and passed after their update. `soma-weapon-gfx-mars-demo` (the MARS frame budget) and every `soma-boss-*` PASS.
- `soma-elements`, `soma-elements-b`, `soma-elements-c` and their `-mars-demo` PASS (about 35-50 s each under load).
- Mutations, all 30 run again on 3fdef59 and each FAILING at its own steps and only those (VERIFIED, results in
  `build/mut-elements-<name>/`): `none` (60 problems, every weak or resisted step), `slash`, `resist`, `curse`,
  `petrify`, `sound`, `fx`, `soulfx`, `md`, `s1`-`s6`, `zombie`, `pirate`, `pcurse`, `kihunter`, `arachnus` (its stand-in
  in Sector 2: in Sector 1 its row equals the sector's), `ridley`, `yakuza`, `sax`, `omega`, `nettori`, `corex`, `box`,
  `nightmare`, `box2`, `classmd` (`s1pirate`, `s1zombie`; on `-b` and `-c` also `s2pirate` and `s6pirate`, run on the
  first build of the step). `soma-fixes-1119b`'s mutation `element` still FAILS.
- `make samus-mode` SHA-1 e656620540ba0d0ff3f8e4ecd2ea717af7e7f35d; `make demo` ffa3ecf7def976a70a27b5985c673a27ccae66cd.
- Not done: Zazabi's fixed hit through the rule is not run in an emulator (no Zazabi fight in these checks; lane B's
  `soma-boss-zazabi` throws the spear, whose Slash meets nothing in Sector 2, and passes); the Handgun's halving (Aria's
  0x1000, not an element of the table) is not built. The test images are removed. Nobody has played it.

## 8. What turns Samus's shots away turns his attacks away (the lead's notes of 2026-11-20)

The lead, playing round 4's image (`00-lead-directives.md` 2026-11-20): "Arachnus's shell doesn't block attacks",
"Stabilizer shells in Sector 1 don't block attacks", "The bulls in sector 1 don't block attacks like they are supposed
to", "Nettori's plasma beam doesn't block attacks". The directive's Reading: where Fusion turns a beam or missile away
(a sprite's immunity, a side, a shell), his swing, thrown weapons and souls are turned away the same way; the bulls are
the Motos. Round 5's branches were read first (`git diff a5016ec..` of each lane's branch): none changed this.

**Fusion's rule** (mf `projectile.c`, read; VERIFIED by reading): a shot meets the sprites it touches in draw order
(`ProjectileCheckHittingSprite`: SpriteData +0x22, lower first, among sprites that exist, are not hidden, do not ignore
projectiles and have health) and **every handler ends the shot at the first sprite it meets, whatever that sprite's
weakness**; a sprite not weak to it takes nothing and gets the stun timer 2 (`ProjectileSetIsftForSolid`, also for a
sprite solid for projectiles; one immune to projectiles gets nothing). A normal beam moves 0x18 sub-pixels a frame.
The four things the lead named are such sprites, not armour (`sprite_data.c`, read; positions from their AI, read, and
checked in RAM by the check below):

| The lead's words | Fusion's sprite | What it is weak to | Where |
|---|---|---|---|
| Arachnus's shell | `SSPRITE_ARACHNUS_SHELL` 0x15, health 1 | nothing | on its back: 80 sub-pixels behind its middle, 160 tall; its body 128 |
| the Sector 1 bulls (Reading: Motos) | `SSPRITE_MOTO_FRONT` 0x0B, health 6, drawn at 3 | charged beam, missiles, power bombs, screw, freezing; **not the plain beam** | 44 sub-pixels before the Moto (0x18, weak to the plain beam), as tall |
| the stabilizer shells | the fan (`PSPRITE_ATMOSPHERIC_STABILIZER_1-5` 0x2C-0x30, health 1, drawn at 12) and its two covers (0x13, 0x23, 0x24) | nothing | around the X parasite (`..._PARASITE` 0x2B, weak to the charged beam and missiles), open on one side (right: 1, 3; left: 4, 5; down: 2) |
| Nettori's plasma beam | `SSPRITE_NETTORI_PLASMA_BEAM` 0x53, health 1, drawn at 3 | nothing | travels from Nettori toward the hero, 104 wide, 56 tall |

Fusion's sprites, `Bull` (0x6F) included, were placed by the census (`tools/spikes/soma-elements/census.py`): the Motos
stand in Sector 1 rooms 7 and 12, the Bull only in Sector 6, so "the bulls in sector 1" are the Motos (VERIFIED by the
census; the Reading holds).

**Why his attacks passed:** the shield rule of `m8-soma-mode.md` 58 (`boss.c boss_shielded`, lane B's, built for
B.O.X.'s leg covers) let only armour (solid for or immune to projectiles) hide what lies behind it. None of the four is
armour.

**Built** (`src/soma/boss.c` `boss_shielded`, `turns_away`, `boss_turned`; callers `soma.c swing_hit`, `combat.c
attack_box`):
- **A shield is any sprite the attack cannot act on**: armour as before, or a sprite with no Fusion weakness to the
  attack (the caller passes the weakness bits it hurts or freezes; a red soul also Mega-X's any-weapon rule, his Screw
  Attack its own bit). A sprite Fusion's shots pass is none (an X, pose 0x5B or more: `unk_84cac`), nor a gate's switch.
  What the attack can hurt keeps Aria's rule: his blade passes through one enemy into the next (INFERRED to be wanted:
  the lead named only things that turn shots away).
- **The way is from him:** the box is taken back to his x, so a shield between him and a thrown soul's box hides what
  the soul meets (a shot from him would have stopped there). INFERRED: a soul that flew round a shell (an arc, the
  seeking souls) is still taken as flying from him.
- **Shields together:** the hidden part (the target's part inside the box) is covered when every height of it is covered
  by some shield nearer. The downward stabilizer needs this: its fan covers its parasite down to 32 sub-pixels under the
  fan's middle, its lower cover from there (VERIFIED in the check: neither alone hides it).
- **Draw order within a beam's step:** a shield that is not armour and leads the target by less than 0x18 hides it only
  when it is not drawn behind it, as Fusion's loop meets both in one frame in draw order. So a beam Core-X's eye (drawn
  at 3, 32 sub-pixels out of its shell toward the hero, 80 wide; the shell 128, drawn at 4: `beam_core_x.c`, read) is
  reached at every angle, as Samus reaches it. Armour keeps the measured rule (nearer is enough).
- **What answers:** a sprite his attack meets and cannot hurt now gets the stun timer 2, as from her shot (immune ones
  nothing). That is how such a sprite answers in Fusion: Arachnus turns to face the hero when its shell's timer is set
  while it walks (`arachnus.c ArachnusShell`), a Moto's front passes its timer to the Moto, which then sees the hero
  (`moto.c`), toxic gas explodes when its timer reaches 1 (`toxic_gas.c`: his swing now sets it off, as her beam does).
  INFERRED from the code read; only the shells' timers are checked.
- Not built: Fusion's deflection spark (`ParticleSet` effect 7) where a shot is turned; his attack shows nothing there.
  A thrown soul is not ended at a shell (Fusion's missile is): it flies on and hurts nothing behind the shell. The
  plasma beam is 56 sub-pixels (14 px) tall: a blade taller than it reaches Nettori above or below it, as her shot at
  that height would (the rule of lane B's B.O.X. covers).

**Check** `soma-shells` (and `-mars-demo`; `tools/emu_checks/soma_shells.py`). In Sector 1's save room each sprite is put
in Fusion's sprite RAM as its spawn leaves one (its own AI sets it up, its parts included) and held, every part at its
own offset, at his blade's height (Durandal's first live box x 300-459, y 447-478 with him at x 288, feet 575;
Claimh Solais's x 340-499, y 383-574; measured, `weapons.c`'s live box):
- `moto`: its front toward him, Durandal (a plain beam to Fusion): the Moto and its front take nothing, the front hid
  the Moto (struct El +0x18, +0x19 its slot) and answered (its timer); its back toward him: the Moto is hurt.
- `arachnus`: its shell toward him: nothing, the shell hid it and answered; its front toward him: hurt (13).
- `stabfan`, `stabopen`, `stabdown`: Claimh Solais (heavy: a charged beam) on the parasite of a stabilizer whose fan
  faces him (nothing), one open toward him (hurt), one open downward from the side (nothing: the fan and the cover
  together).
- `plasma`: the beam between him and a Hornoad: Durandal and the Winged Skeleton's spear take nothing; without the beam
  both hurt it.
- `order`: the beam leading the Hornoad by 12 sub-pixels: the Hornoad drawn behind it (6) is hidden, drawn in front (2)
  is hurt.
Mutations (`SOMA_SHELLS_MUTATE`): `old` (`SOMA_MUT_SHELLS_OLD`, the rule of before: armour only, one shield, the box's
own way) fails `moto`, `arachnus`, `stabfan`, `stabdown`, `plasma`, `order`; `one` (`SOMA_MUT_SHELLS_ONE`) fails
`stabdown`; `noorder` (`SOMA_MUT_SHELLS_NO_ORDER`) fails `order`; `nostun` (`SOMA_MUT_SHELLS_NO_STUN`) fails `moto`,
`arachnus` (and the Ripper's step below, whose wheels then meet it unanswered). VERIFIED: each run on this branch.

## 9. The Ripper

The lead: "Buer killed a Ripper, Rippers are supposed to be immune to everything except Screw Attack". Reading (the
directive): only his Screw Attack, the Giant Ghost's body (the soul that breaks Screw Attack blocks), hurts a Ripper;
what else Fusion lets act on a Ripper is kept.

**Fusion** (`sprite_data.c`, read): the Ripper (0x88) has 1 health and two weaknesses, `WEAKNESS_SPEEDBOOSTER_SCREW_
ATTACK` and `WEAKNESS_CAN_BE_FROZEN`: her beams and missiles do nothing to it, her Ice Beam and Ice Missile freeze it,
and her screw attack, speed booster and shinespark kill it on touch (`ProjectileContactDamageHitSprite` reads the one
bit for all three; `SpriteUtilCheckSamusDamagingPose`: screw attacking, shinesparking, or speed boosting). VERIFIED by
reading.

**Why it died:** since `m8-soma-mode.md` 60 his blue souls hurt "any sprite some weapon of Samus's can hurt" (any
weakness bit from the charge beam to the screw attack), and the Ripper's one damage bit is the screw attack's.

**Built** (`combat.c`): `attack_box` refuses a sprite whose only damage weakness is the speed booster and screw attack
(the Ripper) to every attack but his Screw Attack (`ON_SCREW`): Buer, Black Panther, Shadow Knight, Catoblepas's cloud
and the dive kick no longer hurt it (and, by section 8, it now turns them away as it turns her beam). Freezing is kept:
Catoblepas, Cockatrice and Milican's Sword freeze it, not hurting it (the `soma-elements` `milican` step). While the
Giant Ghost is out his body (the box the ghost already breaks Screw Attack blocks from, `ghost_body`) kills such a
sprite on touch, as her screw attack does (`ghost_screw`: its health to 0 through Fusion's own damage call, his kill's
experience; struct El +0x1A counts). Every other sprite keeps what it had: the Giant Ghost stays harmless to them, as
the lead's reading of 2026-11-19 had it ("the Giant Ghost and the Giant Bat, which hurt nothing in Aria, stay
harmless").

**Question for the lead** (asked through the coordinating session; not chosen here): Fusion's Ripper also dies to her
**speed booster** and shinespark (the same weakness bit). If Black Panther's dash is his speed booster (the logic and
"Panther shouldn't work underwater" treat it so), should the dash also kill a Ripper? Built as the Reading says: no.

**Check** `soma-shells` step `ripper`: a Ripper where Buer's wheels pass: its health never drops and it is not
destroyed while the wheels meet it (they meet it: struct El +0x17 counts); the Giant Ghost out and the Ripper on his
body: it is killed (El +0x1A is 1). Mutations: `ripper` (`SOMA_MUT_RIPPER_ANY`, any soul hurts it, as before) and
`ghost` (`SOMA_MUT_GHOST_NO_SCREW`, his body kills nothing) each fail the step. VERIFIED.

## 10. Damage scaling, measured

The lead: "Damage scaling is very off, some things hit for 1dmg, some hit for way too much". Measured with
`tools/spikes/soma-elements/damage_scale.py` (ROM figures at run time and the unit's own rules, each of which the
`soma-balance`, `soma-redsouls` and `soma-fixes-1119c` checks measure in the emulator; the table is INFERRED from those
verified rules and the ROMs' figures). His figures by Aria's level-up (`hero.c level_up`), in Casual Clothes:

| Level | STR / CON / INT | DEF | swing, regular enemy (Knife, Short Sword, Durandal, Claimh Solais) | swing, boss | spear | Mandragora | Buer |
|---|---|---|---|---|---|---|---|
| 1 | 10 / 12 / 11 | 11 | 1.5, 1.8, 6.8, 10.9 | 7.5, 9.0, 34, 54.5 | 10.0 | 88 | 1.7 |
| 10 | 19 / 21 / 20 | 15 | 2.4, 2.7, 7.7, 11.8 | 12, 13.5, 38.5, 59 | 11.4 | 100 | 2.2 |
| 20 | 39 / 36 / 38 | 23 | 4.4, 4.7, 9.7, 13.8 | 22, 23.5, 48.5, 69 | 14.3 | 125 | 3.1 |
| 30 | 59 / 56 / 55 | 33 | 6.4, 6.7, 11.7, 15.8 | 32, 33.5, 58.5, 79 | 17.3 | 151 | 3.9 |

(Fusion health a hit; a swing is his Aria ATK / 10 on a regular enemy, / 2 on a boss; the spear is pegged to Samus's
missile, 10, at level 1; Mandragora is Aria's proportion of the spear; Buer a touch every 25 frames.)

The station's regular enemies (every room's default list, bosses and objects left out) against the castle areas each
stands for (`numbers.h SOMA_EXP_PER16`'s pairs), and swings to kill the median enemy (station / castle by Aria's own
enemy rule) at level 10:

| Area | health min / median / max | castle (median HP, DEF) | Samus's beam, missiles | Knife | Short Sword | Durandal | Claimh | spear |
|---|---|---|---|---|---|---|---|---|
| Main Deck | 1 / 2 / 90 | Corridor (25, 1) | 1, 1 | 1 / 2 | 1 / 1 | 1 / 1 | 1 / 1 | 1 |
| Sector 1 | 1 / 6 / 135 | Chapel, Study (45, 5) | 3, 1 | 3 / 3 | 3 / 2 | 1 / 1 | 1 / 1 | 1 |
| Sector 2 | 1 / 16 / 120 | Dance Hall, Inner Quarters (110, 15) | 8, 2 | 7 / 7 | 6 / 7 | 3 / 2 | 2 / 2 | 2 |
| Sector 3 | 10 / 24 / 90 | Reservoir (80, 3) | 12, 3 | 10 / 4 | 9 / 4 | 4 / 2 | 3 / 1 | 3 |
| Sector 4 | 1 / 10 / 90 | Garden, Clock Tower (150, 25) | 5, 1 | 5 / 15 | 4 / 12 | 2 / 3 | 1 / 2 | 1 |
| Sector 5 | 1 / 8 / 90 | Forbidden Area, Chaotic Realm (280, 38) | 4, 1 | 4 / 70 | 3 / 47 | 2 / 6 | 1 / 4 | 1 |
| Sector 6 | 1 / 6 / 90 | Arena, Top Floor (400, 35) | 3, 1 | 3 / 67 | 3 / 50 | 1 / 8 | 1 / 5 | 1 |

Bosses (Fusion health; swings at level 20 with the four weapons; spears): Arachnus 150 (7, 7, 4, 3; 11), Serris 50
(3, 3, 2, 1; 4), SA-X 350 (16, 15, 8, 6; 25), Yakuza 1,000 (46, 43, 21, 15; 70), Nightmare and the Omega Metroid 1,200
(55, 52, 25, 18; 84), Nettori 2,000 (91, 86, 42, 29; 140), Ridley 4,500 (205, 192, 93, 66; 315). Samus's missiles for
each: the health / 10.

Damage in (his HP a touch, `life.c`'s area knots then 2 x ATK - DEF, at least 1): the lowest, median and highest contact
figure of each area cost him, at level 10, Main Deck 1 / 7 / 42, Sector 1 2 / 24 / 54, Sector 2 32 / 41 / 96,
Sector 3 2 / 77 / 120, Sector 4 28 / 58 / 120, Sector 5 14 / 94 / 160, Sector 6 46 / 92 / 140 (of 320 + 12 a level).
At level 20 7 of the Main Deck's 12 enemy kinds and 3 of Sector 1's 14 cost 1 (his DEF has outgrown them, as the
castle's first areas' do: the Corridor's median ATK then costs 6).

**What the figures show** (INFERRED from the table):
- **No defect of the plain kind was found.** Each rule is applied once (the elements' multiplier and the curse's
  quarter once a hit; a red soul's boss scale cancels its own conversion; damage in takes her suits off before her
  energy is read, so no suit reduction is added to his DEF); the 1s are Aria's own floors (2 x ATK - DEF at least 1),
  not an underflow. His ATK is recomputed on arrival, at a level-up and when his equip page commits (a weapon changed
  in RAM by a check alone is not: the 1 of `soma-shells`' Durandal is that, not play).
- **"Hit for 1"**: the swing's scale is one K of 10 for every area, so his first weapons take 1 or 2 a swing (1.5 and
  1.8 at level 1, the remainder carried). Against most station enemies that is still about the castle's pacing (the
  station's median enemy has 2 to 24 health), but each area's toughest kinds have 90 to 135, which take 60 to 90 Knife
  swings (the castle's toughest were not measured kind by kind); the blue souls' touches are 1.7 to 4 (Buer), the dive
  kick under 1.
- **"Way too much"**: the red souls are pegged to Samus's missile (the lead, 2026-11-18): the spear is 10 at level 1,
  six Knife swings, Mandragora 88; on bosses a swing is / 2 (lane B's K), so heavy weapons take 34 to 79 from a boss
  while the spear takes 10. From Sector 4 on, the station's enemies have far less health than the castle's (median 6 to
  10 against 150 to 400): Durandal and Claimh Solais kill the median there in one or two hits where the castle's takes
  3 to 8, and the Knife in 3 to 5 where the castle's takes 15 to 70.
- Damage in follows the castle's ATK by area (`m8-soma-mode.md` 58) and looks as intended; its top (Sector 5's 160 at
  level 10) is the castle's late areas' own.

**Options for the lead** (the balance target is the lead's; nothing below is built):
1. **Per-area damage-out scale** (as damage in has): each area's enemy health spread mapped onto its castle areas' HP
   spread, so a weapon takes the same share of a station enemy as of the castle enemy it stands for (the Knife in
   Sector 2 needs what it needs in the Dance Hall; the toughest kinds no longer take 90 swings, and Sectors 4-6 last
   as long as their castle areas).
2. **One scale for all his attacks**: the red and blue souls on the swing's K instead of the missile, so their worth to
   his swing is Aria's (the spear 1.9 at level 1, Mandragora 17.5, as before the 2026-11-18 decision).
3. **A lower K** for swings alone (5: the Knife 3, Claimh Solais 22), red souls left at the missile.
4. **Bosses by their health**: a per-boss scale so that each takes about the hits its castle counterpart takes, in place
   of one K of 2 (this meets the open "charge beam equivalent" question of `m8-orchestration.md` 14).
Options 1 and 4 can go together; 2 and 3 are alternatives.

## 11. The hit sound

The lead: "The sound effect of a sword (like the ice puff) should be on hit, not on kill". Measured on this branch
(`tools/spikes/soma-elements/hit_sound.py`, both bases; VERIFIED): an element song (the index 2-6 songs 160-168 on
Fusion's group 4, Aria's player 3) starts on the frame of a hit that leaves the enemy alive and plays on (25 of 25
frames watched, nothing refused by InitTrack's priority test or cut), exactly as on a killing hit, against a Hornoad,
Geruta, Zeela, Waver and Choot. So with an element weakness the hit sang already; what was silent was **every other
hit**: the unit played nothing for index 0 (a plain hit, or a resisted one) and 1 (a Slash weakness), "keeping the
station's own sounds" (`m8-soma-mode.md` 63), but the station has none for his hits (Fusion's hit sounds are her
projectiles' own), so a plain sword was heard only at the kill (the sprite's own death). INFERRED: that is what the lead
heard (round 4 had no table, so only weapons with an element other than Slash sang: Rahab's Sword's ice puff).

**Built** (`sound.c soma_snd_hit`): every hit plays Aria's song of its index, as Aria does (`cvaos sub_0806B7D8` plays
entry n of its hit sounds for every hit, read): 164 a plain or resisted hit, 158 a Slash weakness, 160-168 the elements.
His souls' hits likewise (the same call). **Check** `soma-shells` step `hitsound`: in Sector 1 (weak to Sword) Durandal
on a Hornoad with 400 health: the hit asks for song 158 and it plays on group 4 for the 10 frames from the hit; the
Hornoad lives. Mutation `hitsound` (`SOMA_SND_MUT_HIT_ELEMENT_ONLY`, indices 0 and 1 silent, as before) fails it. Two
checks changed with it: `soma-elements` now wants Aria's song for every index; `soma-fixes-1119b`'s element step wants
the Short Sword's plain 164 and no element song.

## 12. State at the second part's commits (4a7f400, 7eb820f)

- The suite (`make test JOBS=10`) at 7eb820f: 227 unit tests OK; 287 of 288 emulator checks PASS (VERIFIED, run here),
  though not in one run: under the laptop's load (about 30-45, other lanes' suites) the job pool lost 25 checks to a
  tracer that timed out, and `fusion-elevator` and `fusion-checkpoint-mars` stopped at the runner's limits; those 27 were
  run again together (`--jobs 8`) and all PASS. `soma-shells` and `soma-shells-mars-demo` PASS.
- **`soma-boss-charge` FAILS on this branch alone** (lane B's check: the bot lands two spears on the Charge Core-X's eye
  where it wants three). Not the new rules: it fails the same with the shell rule, the stun answer and the new hit
  sound all switched off at build time, and passes on a6d23d8. The two images run frame for frame alike until the
  fight's frame 964; then this branch's drops a frame (the station already drops frames in this fight: 87 to 178 of
  2,463-4,363) where a6d23d8's does not, and the bot's fight goes otherwise (measured with Fusion's frame counter
  against the emulator's frames). With lane B's round-5 HUD commit 8deac88 applied (his HUD's label redraw, about 36
  scanlines a frame less) the check **PASSES** on 7eb820f (VERIFIED, run here with the commit's three source files
  applied and then removed). So it passes once lane I merges both; on this branch alone it does not, and the bot remains
  sensitive to the frame's cost (lane B's own note: "The bot reaches the eye about three times").
- 7eb820f makes the new rules cheaper with the same results: `attack_box` reads a sprite's weakness only when it is used,
  and `boss_shielded` asks the draw order before the weakness.
- Mutations, all 7 run on 7eb820f, each FAILING at its own steps and only those (VERIFIED, results in
  `build/mut-shells-<name>/`): `old` (moto, arachnus, stabfan, stabdown, plasma, order), `one` (stabdown), `noorder`
  (order), `nostun` (moto, arachnus, ripper), `ripper` (ripper), `ghost` (ripper), `hitsound` (hitsound).
- Changed checks: `soma-elements` (Aria's song for every index), `soma-fixes-1119b` (the Short Sword's plain 164),
  `soma-levelup` (song 188 among the songs started on the kill frame, every group whose header word changed: the
  killing hit's own song starts there too; lane I's version, e21a0f1, taken here in place of 7eb820f's; PASS on both
  bases, VERIFIED).
- `make samus-mode` SHA-1 23e913cd9f8ba6d9f2b6a317067e94edb669f6f9; `make demo` 3a14981604bb0a39cd9788f7556e84de7b5f7b65.
- Not done: Fusion's deflection spark; a thrown soul is not ended at a shell; the damage scale (section 10) and Black
  Panther against a Ripper (section 9) wait for the lead. The test images are removed. Nobody has played it.
