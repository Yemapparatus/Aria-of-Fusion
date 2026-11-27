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
| B.O.X. 0x62 | anywhere | Ice (Sector 3's; Thunder before 2026-11-26, m14-sox.md 13.2) | Fire (Sector 3's, batch 15, m14-sox.md 14.1) |
| B.O.X. 2 0x55 | anywhere | Holy (Sector 6's; Thunder before 2026-11-26) | Dark (Sector 6's, batch 15) |
| Yakuza 0x51 | anywhere | Fire, Holy | none (the Main Deck's, batch 15; Dark before) |
| Nettori 0x54 | anywhere | Fire | none (Sector 2's, batch 15; Ice before) |
| Nightmare 0xCE | anywhere | Fire (Sector 5's; Holy and Thunder before 2026-11-26) | Ice (Sector 5's, batch 15; Dark before) |
| Ridley 0xCB | anywhere | Sword | none (Sector 1's, batch 15; Fire before) |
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
**Answered** (the lead, 2026-11-20: "Panther can kill a Ripper"): built in round 6, section 14.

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
**Answered** (the lead, 2026-11-20: "Leave the red soul strength where it is and scale up the weapon a little"): option
3's direction, x 3/2 on his weapons' hits on sprites that are no boss; built in round 6, section 13.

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

## 13. His weapons' swings scaled up a little (round 6)

The lead (2026-11-20, `00-lead-directives.md` "round 6's questions answered", answering section 10's options): "The
primary issue with damage scaling is that Soma's red souls are too strong compared to his weapons. Leave the red soul
strength where it is and scale up the weapon a little." The directive's **Reading**: option 3's direction (a lower
divisor for swings alone); the lane proposes the factor with figures; the lead judges it in play.

### 13.1 The figures, before and after

From `tools/spikes/soma-elements/damage_scale.py` (round 5's spike; it now reads `SOMA_SWING_NUM` / `SOMA_SWING_DEN`
from `numbers.h`, and `SCALE=n/d` tries another), the ROMs' figures and the unit's rules, which the checks measure in the
emulator (section 10; `soma-swingscale` below for the scale itself). INFERRED from those, as section 10's tables; like
them, they leave the elements out (Sector 1's Slash weakness adds a quarter, a resisted hit takes half).

Fusion health a hit on a regular enemy (the Knife, the Short Sword, Durandal, Claimh Solais), in Casual Clothes, by
Aria's level-up:

| Level | x 1 (round 5) | **x 3/2 (built)** | x 2 (for comparison) | the spear (unchanged) | a swing on a boss (unchanged) |
|---|---|---|---|---|---|
| 1 | 1.5, 1.8, 6.8, 10.9 | **2.2, 2.7, 10.2, 16.3** | 3.0, 3.6, 13.6, 21.8 | 10.0 | 7.5, 9, 34, 54.5 |
| 10 | 2.4, 2.7, 7.7, 11.8 | **3.6, 4.0, 11.5, 17.7** | 4.8, 5.4, 15.4, 23.6 | 11.4 | 12, 13.5, 38.5, 59 |
| 20 | 4.4, 4.7, 9.7, 13.8 | **6.6, 7.0, 14.5, 20.7** | 8.8, 9.4, 19.4, 27.6 | 14.3 | 22, 23.5, 48.5, 69 |
| 30 | 6.4, 6.7, 11.7, 15.8 | **9.6, 10.0, 17.5, 23.7** | 12.8, 13.4, 23.4, 31.6 | 17.3 | 32, 33.5, 58.5, 79 |

Mandragora (88 to 151) and Buer (1.7 to 3.9) do not change.

Swings to kill each area's median regular enemy (x 1 / x 3/2 / x 2), against the castle areas it stands for by Aria's
own enemy rule (x 1 there: the castle does not change), and the Knife against the area's toughest kind:

| Area (median / max health) | Knife, level 1 | Knife, level 10 | Short Sword, level 10 | Durandal, level 10 | Claimh Solais, level 10 | castle, level 10 (Knife, SS, Dur, Claimh) | Knife on the toughest, level 10 |
|---|---|---|---|---|---|---|---|
| Main Deck (2 / 90) | 2 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 1 / 1 / 1 | 2, 1, 1, 1 | 38 / 25 / 19 |
| Sector 1 (6 / 135) | 4 / 3 / 2 | 3 / 2 / 2 | 3 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 3, 2, 1, 1 | 57 / 38 / 29 |
| Sector 2 (16 / 120) | 11 / 8 / 6 | 7 / 5 / 4 | 6 / 4 / 3 | 3 / 2 / 2 | 2 / 1 / 1 | 7, 7, 2, 2 | 50 / 34 / 25 |
| Sector 3 (24 / 90) | 16 / 11 / 8 | 10 / 7 / 5 | 9 / 6 / 5 | 4 / 3 / 2 | 3 / 2 / 2 | 4, 4, 2, 1 | 38 / 25 / 19 |
| Sector 4 (10 / 90) | 7 / 5 / 4 | 5 / 3 / 3 | 4 / 3 / 2 | 2 / 1 / 1 | 1 / 1 / 1 | 15, 12, 3, 2 | 38 / 25 / 19 |
| Sector 5 (8 / 90) | 6 / 4 / 3 | 4 / 3 / 2 | 3 / 2 / 2 | 2 / 1 / 1 | 1 / 1 / 1 | 70, 47, 6, 4 | 38 / 25 / 19 |
| Sector 6 (6 / 90) | 4 / 3 / 2 | 3 / 2 / 2 | 3 / 2 / 2 | 1 / 1 / 1 | 1 / 1 / 1 | 67, 50, 8, 5 | 38 / 25 / 19 |

The spear kills the median in 1 to 3 throws at level 10 in every area, as before.

### 13.2 The factor proposed: x 3/2

- **"A little":** +50%. x 2 would put the first heavy weapon above the spear (Durandal 13.6 against 10 at level 1).
- **His first weapon at her first weapon:** the Knife's 1.5 was under Samus's plain beam (2 a shot, mf
  `NORMAL_BEAM_DAMAGE`, read); 2.2 is just over it, and a new Soma's Knife no longer hits for 1 (it takes 2, then 3 every
  few swings with the remainder; 1 only where the area resists the weapon).
- **The first heavy weapon at a missile:** Durandal at level 1 takes 10.2, as the spear and her missile take 10.
- **The red souls stay stronger, by less:** the spear over the Knife falls from 6.7 to 4.5 at level 1 and from 3.3 to
  2.2 at level 20 (Aria's own is 1.3: 19 against 15). Their worth is unchanged, as the lead said.
- **Against the castle:** at level 10 the Knife now kills Sector 2's median in 5 (the Dance Hall's in 7), Sector 1's in
  2 (3); Sector 3's needs 7 (the Reservoir's 4). From Sector 4 on the station's enemies have far less health than the
  castle's (section 10) and stay quicker, as before. The toughest kinds (90 to 135 health) still take 25 to 38 Knife
  swings at level 10 (38 to 57 before): the scale is one figure for every area, as the lead chose; section 10's option 1
  (a per-area scale) is not built.

### 13.3 The bosses keep their own scale

On a boss's sprite (or its parts, or its Core-X: `boss.c boss_k`) a swing is already Aria's figure / 2: the Knife 12 at
level 10 against the spear's 11.4, Durandal 38.5, Claimh Solais 59. So there his weapons are not weaker than his red
souls, which is the lead's complaint; the figures show no reason to raise them, and they are unchanged (INFERRED from the
table; `soma-swingscale`'s `boss` step measures it). Swings to kill at level 10 (Knife, Short Sword, Durandal, Claimh
Solais; spears): Arachnus 150 (13, 12, 4, 3; 14), Serris 50 (5, 4, 2, 1; 5), SA-X 350 (30, 26, 10, 6; 31), Yakuza 1,000
(84, 75, 26, 17; 89), Nightmare and the Omega Metroid 1,200 (100, 89, 32, 21; 106), Nettori 2,000 (167, 149, 52, 34;
177), Ridley 4,500 (375, 334, 117, 77; 397). Samus's missiles for each: health / 10.

For lane C (the charged swing, round 6): Fusion's charged Charge Beam takes 10 where the plain one takes 2 (x 5; Wide 15
and 3, x 5; Plasma and Wave 9 and 3, x 3; Ice 12 and 6, x 2: mf `include/constants/projectile.h`, read). At x 5 on the
bosses' scale a charged Knife would take 37.5 from a boss at level 1, about four of her missiles where her charged shot
is one. That is lane C's figure and the lead's to judge; nothing here changes the bosses' scale.

### 13.4 Built

`numbers.h` `SOMA_SWING_NUM` 3, `SOMA_SWING_DEN` 2 (each overridable by a define); `soma.c swing_hit`: on a sprite that
is no boss (`boss_k` gives `SOMA_DMG_OUT_K`) his weapon's hit is Aria's figure after the elements (`soma_el_worth`) x 3
/ 2, before the slot's remainder and the division by 10. That is every weapon hit of his: the swing of every class and a
thrown weapon's shot (the guns), which share `swing_hit`. Not his souls (`combat.c attack_box`: red, blue, the dive
kick), not Zazabi's fixed 10 (`boss.c boss_attack`), not a Curse weakness's quarter of the health (added after the
division).
- The remainder stays in `SOMA_DMG_OUT_K`'s unit (the scale is applied to Aria's figure, not folded into the divisor),
  as his souls' hits on the same slot use the same remainder (`combat.c W_FRAC` is `soma.c W.frac`). The integer
  division by 2 loses at most half an Aria point a hit (0.05 Fusion health).
- The swing's worth stays a byte (`WeapState +2`, capped at 255 as before); the product is taken in the hit's 32-bit
  figure.
- Lane C's charged multiplier goes in the same place: proposed to lane C (2026-11-20), its multiplier first (on every
  sprite, bosses included), then this scale (regular sprites only), both before the remainder and the division. Lane C's
  answer: see section 15.

### 13.5 For the lead to judge in play

A new Soma's Knife now takes 2 or 3 from a station enemy where it took 1 or 2: Sector 1's Hornoads (6 health) die in 3
swings, not 4; Sector 2's median (16) in 8 at level 1, not 11. Durandal and the spear take about the same from a regular
enemy at level 1 (10). Bosses are as round 5 left them. To try another figure: `SOMA_SWING_NUM` / `SOMA_SWING_DEN` in
`src/soma/numbers.h` (the check and the other checks read them; `damage_scale.py` with `SCALE=n/d` prints its tables).

### 13.6 Check

`soma-swingscale` (and `-mars-demo`; `tools/emu_checks/soma_swingscale.py`): the soma-life image, Sector 1's save room
(weak to Sword), sprites put and held as in `soma-shells`, the slot's remainder 0 and health 400 before each hit. What
each step wants: Aria's figure (the swing's worth as the unit keeps it, `WeapState +2`, which `soma-balance` measures
against Aria's rule) through the table and Aria's rule (`soma_elements.table`, `rule`), the scale (`soma_elements.swung`)
and the divisor.
- `knife`: a Hornoad; a new Soma's Knife (worth 15, measured): 18 after Slash's quarter, x 3/2 = 27: it takes 2 and
  leaves 7 (round 5: 1, 8).
- `regular`: Durandal at ATK 200 (struct Bal): 250, 375: 37 and 5 left; a second swing 38 and 0 left.
- `boss`: Arachnus (a boss), its front toward him, Durandal at 200: 250 / 2 = 125, unscaled.
- `spear`: the spear on the Hornoad: its own figure (worth 100 at INT 200: 125 after the quarter: 12), unscaled. A guard
  with no mutation of its own (`soma-redsouls` and `soma-elements` measure the red souls' figures too).
Mutations (`SOMA_SWINGSCALE_MUTATE`): `old` (`SOMA_MUT_SWING_OLD`, x 1) fails `knife` (1 for 2) and `regular` (25 for
37); `boss` (`SOMA_MUT_SWING_BOSS`, the scale on bosses too) fails `boss` (187 for 125). VERIFIED: the check PASSES on both
bases and each mutation fails at its own steps only (vanilla; `build/mut-swingscale-<name>/`).

**Other checks changed** (they want the scale on a swing's exact damage on a sprite that is no boss, through
`soma_elements.swung`): `soma-elements` (every swing and the Silver Gun's shot; the bosses' stand-in is a Hornoad to
`boss_k`, so scaled), `soma-balance` (W, the swing on a Hornoad), `soma-souls` (the Broadsword on room 21's pirate).
Each on both bases.

## 14. Black Panther's dash kills a Ripper (round 6)

The lead (2026-11-20, answering section 9's question): "Panther can kill a Ripper". The directive: "Black Panther's dash
kills a Ripper (as her Speed Booster does), besides Giant Ghost's body."

**Fusion** (section 9, VERIFIED by reading in round 5): her screw attack, shinespark and speed booster read one weakness
bit (`WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK`) and kill on touch a sprite weak to it (`SpriteUtilCheckSamusDamagingPose`,
`ProjectileContactDamageHitSprite`); the Ripper's only damage weakness is that bit.

**Built** (`combat.c`): round 5's `ghost_screw` is now `screw_touch(l, r, t, b, count)`: in the box, a sprite whose damage
weakness is that bit alone (the Ripper) has its health put to 0 through Fusion's damage call (his kill's experience), one
solid for or immune to projectiles takes nothing. The Giant Ghost's body calls it as before (struct El +0x1A counts);
Black Panther's dash calls it on the frames his dashing body breaks speed blocks (`sc_panther_blocks`, the box its touch
already uses: 6 px either side of where he moves to, his height), and struct El +0x1B counts those kills. Every other
sprite keeps what the dash's touch did to it (Aria's blue-soul figure every 25 frames: **Reading**, as for the ghost:
only the Ripper's rule changes). INFERRED: the dash kills a Ripper wherever it runs (on the ground, in the air, in water
with Skula), as her boosting body does wherever she boosts; it does not need her run-up, since Black Panther is his
speed booster at once (m8 30).

**Check** `soma-swingscale` step `panther`: a Ripper on his body while R and RIGHT are held (Black Panther on; his place
held, so the dash runs every frame): it is destroyed and El +0x1B counts 1 (+0x1A 0). `pantherhornoad`: a Hornoad there
loses a little (398 of 400 at the round's figures) and lives; +0x1B unchanged. Mutation `panther`
(`SOMA_MUT_PANTHER_NO_RIPPER`, round 5's dash) fails `panther` (the Ripper keeps its 1). VERIFIED. `soma-shells`' `ripper`
step and its `ghost` mutation are unchanged (the mutation now sits at the ghost's call).

RAM: struct El +0x1B (lane R's round-5 range 0x03006D40-0x03006D5F, `m3-heroes.md` 6 updated); nothing of round 6's
0x03006F40-0x03006F5F was needed.

## 15. State at round 6's commit (de5b591)

- Branch `claude/r6-swing-scale-20a0c4` from 92d4f92; de5b591 the swing scale, the Panther, the check, the changed checks
  and these sections; then this state commit. Not pushed, not merged (lane I merges).
- The suite (`make test JOBS=6`) on de5b591's tree before its last two comment-only edits: 243 unit tests OK; 339 of 339
  emulator checks PASS in one run (VERIFIED, run here; `soma-boss-charge` among them). The two edits after it change
  comments only (`numbers.h` at `SOMA_DMG_OUT_K`, `combat.c` at `SOMA_MUT_PANTHER_NO_RIPPER`).
- Mutations (VERIFIED, run here on vanilla, each failing at its own steps only; results in `build/mut-swingscale-<name>/`):
  `old` (knife, regular), `boss` (boss), `panther` (panther); `soma-shells`' `ghost`, moved to the ghost's call, still
  fails `ripper` alone (`build/mut-shells-ghost-r6/`).
- `make samus-mode` SHA-1 cb8d57e674a3abbc4a2c90748d79cc0a40b70b08; `make demo` 5a64c4f1e74ca50c99cc59556f8f5821fb479fd4.
  The test images are removed.
- **Lane C** (the charged swing): the order was proposed to it on 2026-11-20 (its multiplier first, on every sprite; then
  this scale, regular sprites only; both before the remainder). No answer by this commit, but its working tree (read,
  not committed there) already calls its `soma_chg_worth(dmg)` on the line after `soma_el_worth`, that is first. For lane
  I: both branches add lines after `dmg = soma_el_worth((u32)i, el, W.atk);` in `swing_hit`, so git shows a conflict
  there; keep lane C's block first, then this one. Lane C's charged-swing checks then want, on a sprite that is no boss,
  the charged figure x 3/2 (`soma_elements.swung`), and on a boss the charged figure alone.
- Nobody has played it. The factor is the lead's to judge in play (13.5).

## 16. His weapons' multi-hits, as Aria's (round 6's playtest batch)

The lead (2026-11-21, `00-lead-directives.md` "the lead's notes from playing round 6's quick-batch image"): "Multi hits
don't work with weapons (tested with Cutall), do a multihit audit". The souls' multi-hits are lanes O's and O2's.

**Aria, measured** (`tools/spikes/soma-elements/multihit.py`; VERIFIED): the soma-combat lab's image, the castle's 00-03,
one zombie held with its hurt box's middle 18 px in front of him, its HP held at 999, every other enemy of the room
held off; each of the 59 weapons equipped and swung once (eight run again at 24 px, where an earlier pass had lost them
to his hurt state: Gungner, Kaladbolg, Ascalon, the Katana, the Positron Rifle, Final Sword, the Tallhammer, Onikiri). The zombie's hit list (entity +0x74, kinds; +0x78, waits) takes kind 3 with the weapon
record's +0x17 at each hit, and the next hit comes (+0x17) + 1 frames later while the box still meets the enemy:

| Weapon record +0x17 | Weapons | Hits in one swing (frames from the press) |
|---|---|---|
| 6 | Cutall | 2 (4, 11) |
| 6 | Vjaya | 2 (5, 12) |
| 6 | Onikiri, Kunitsuna, Yasutsuna, Muramasa | 2 (8, 15) |
| 6 | Tallhammer | 2 (12, 19) |
| 6 | Gungner | 3 (7, 14, 21) |
| 6 | Final Sword | 1 (11), and its own other entity at 47 (hit list empty: not the blade) |
| 6 | Positron Rifle | its beam starts 38 px out: not met at 18 or 24 px |
| 7 | Kaiser Knuckle, Mach Punch | 2 (2, 10) |
| 7 | Valmanway (not placed on the station) | 2 (2, 10) |
| 2 | Handgun, Silver Gun | 1 (the shot ends at the enemy) |
| 10 | Combat Knife, Gram, Mystletain | 1 |
| 15 | the Knife and the other swords, Rapier, Estoc, Cestus, Whip Knuckle, Poison Fist | 1 |
| 20 | Whip Sword, Balmung, the broadswords, the other katanas, the hammers, Battle Axe, Death's Sickle | 1 |
| 30 | the spears | 1 |

The station (round 6): one hit a sprite a swing (`soma.c` `W.hitMask`), so Cutall and the rest hit once.

**Built** (`soma.c`): `W.hitMask` is now "met and still waiting". Each slot a swing meets gets Aria's wait (record +0x17
+ 1) in `WWAIT` (IWRAM 0x03006FA0, 24 bytes); `swing_step` counts the met slots down on every frame of the swing, live
box or not, and frees a slot when its wait runs out. A slot met again is not held back by the ordinary flash of the
swing's own hit (Fusion's `ProjecileDealDamage` sets 5, 9 or 17; her projectiles do not wait for it, mf
`ProjectileCheckHittingSprite`, read; `combat.c`'s Slime has the same rule since round 3); a longer window (bit 7, or
over 17: lane B's bosses) still holds. Bit 31 of the mask (Zazabi's, `boss.c`) is left as it was. The gun's shot still
ends at the first sprite (`sw_gun_hit`).

**Check** `soma-swingscale` step `multihit`: Cutall, the Knife, the Katana, Gungner and Mach Punch on the held Hornoad;
the hits come on the frames Aria's rule gives over the station's own live box, frame by frame. VERIFIED on this branch:
Cutall 4 and 11, the Knife 5, the Katana 8, Gungner 7, 14 and 21, Mach Punch 2 and 10. These are the same frames as
Aria's own above. Mutation `multihit` (`SOMA_MUT_WEAPON_ONCE`, one hit a swing) fails it.

**Other checks changed:** `soma-souls-stats` (both bases) took the hit mask read after the swing as "the swing met
it"; a slot now leaves the mask when its wait runs out, so it reads the mask or `WMET`. `soma-fixes-1119f` compares
one hit's effect with Aria's frame by frame; Vjaya now hits twice (frames 5 and 12, Aria's own), and the second hit draws
its own effect, as Aria's does, so the frames are compared up to the second hit. Its mutation `fx` still fails (run).

**For lane C and the lead:** a charged swing with a multi-hit weapon hits as often as its plain swing, and lane C's
charged multiplier applies to every hit (charge.c's `soma_chg_worth`). So a charged Cutall takes two charged hits. Fusion's
charged shot hits once. Not changed here; for lane C.

## 17. What hurts a Super Missile Geron (round 6's playtest batch)

The lead (2026-11-21): "Buer damages Super Missile Gerons and it shouldn't".

**Fusion** (mf `sprite_data.c`, read): the Super Missile Geron (0x78-0x7F, 90 health) is weak to super missiles, power
bombs and the speed booster or screw attack; the Power Bomb Geron (0x80-0x87) to power bombs and the speed booster or
screw attack; the Missile Geron (0x41-0x43) to missiles too. Among the primary sprites, only these, the Ripper, the
Kago, the Zoro cocoon and the Powamp have no ordinary weakness (beam, charged beam, missile); among the secondaries, the
Evir's collision part. MARS has an option to cut the Gerons' extra weaknesses (`nerf_gerons`, off in our seeds: read).

**Why Buer hurt it:** since `m8-soma-mode.md` 60 his blue souls and the dive kick hurt "any sprite some weapon of
Samus's can hurt", every weakness bit from the charged beam to the screw attack, and the Geron has three of them.

**Built** (`combat.c`, `WEAK_ANY`): "some weapon of Samus's" is her ordinary weapons only, the beam, the charged beam
and the missile. Her super missile, power bomb and screw attack or speed booster are the gates the logic counts. Each
of those is one of his souls, and it carries the weakness itself: the 17 super-missile red souls (`red_weak`) and
Shadow Knight (the lead's 18th, 2026-11-19: `sc_blue_box` adds the super missile's weakness while it is out);
Mandragora's blast (the power bomb); the Giant Ghost's touch (section 18). So Buer, the other blue souls, Catoblepas's
cloud and the dive kick no longer hurt a Super Missile or Power Bomb Geron; they still hurt a Missile Geron (a missile
is one of her ordinary weapons) and every sprite they hurt before. A Geron they meet answers as to her beam (stun timer
2) and hides what lies behind it from them (section 8's shield rule; INFERRED from the code, not run). Black Panther's
touch is a blue soul's here; his dash kills on touch only what section 14 says.

**Check** `soma-swingscale` step `geron`: Buer's wheels where a Super Missile Geron stands, 160 frames: its health
stays 90 and the wheels met it 5 times (struct El +0x17); where a Missile Geron stands: 30 to 22. Mutation `geron`
(`SOMA_MUT_GERON_ANY`, every weakness as before) fails it.

**Reading, for the lead** (through the coordinating session): Fusion's speed booster also kills Gerons on touch (the
same bit as the Ripper's). Black Panther's dash is left killing only what that bit alone hurts (the lead named Rippers).
That includes the Kago, the Zoro cocoon and the Powamp since round 6, as her speed booster kills them. Lane P's logic may
count it for Powamps.
**Answered** (the lead, 2026-11-21: "Black Panther: Not kill Gerons"): as built; a check step holds it (section 20).

## 18. The Giant Ghost: Fusion's screw attack (round 6's playtest batch)

The lead (2026-11-21): "Giant Ghost should break all the same blocks that Screw-Attack can, Giant Ghost also isn't
reliably breaking blocks on contact" and "Giant Ghost should insta kill any enemy that Soma touches while it's on".

**Blocks.** Fusion (mf `samus.c SamusCheckScrewSpeedboosterAffectingEnvironment`, `block.c`, read): her screw attack
applies `CAA_SCREW_ATTACK` at her body's top corners, the side she moves to, and below her feet (the ground's speed-booster
action while she stands). `BlockApplyClipdataAction` with it breaks the shot blocks, the bomb blocks and the Screw Attack
blocks, and reveals the others (`BlockCheckClipdataAction`, `sBlockWeaknesses`). The ghost's twelve points
(`m8-soma-mode.md` 26) go through `ClipdataProcess` with the same action, which calls the same
`BlockApplyClipdataAction`, so the set of blocks was already hers. What failed was the reach, measured
(`tools/spikes/soma-elements/ghost_blocks.py`, VERIFIED): walking into a wall of Screw Attack blocks three cells right
of him, `soma.c`'s look-ahead stops his walk when the next frame's move would meet the wall, here with his edge 5
sub-pixels (1.25 px) short, and the ghost's side points 1 px past his edge stay in the air. He stands at the wall for
as long as he walks into it. From two cells, the phase of his walk put him 1 sub-pixel past the point, and it broke.
So about half of all approaches failed. INFERRED: both of the lead's block notes are this one fault; no block that her
screw attack breaks and the ghost's action does not was found.

**Built** (`combat.c` `sc_ghost_side`, `sc_ghost_out`; `soma.c` move): while the ghost is out, the move code puts the
Screw Attack's action at three heights a frame's move ahead of his edge (his edge + 1 px + this frame's new speed,
before the look-ahead can put it to rest: the look-ahead's own reach, as the slide's and the dash's blocks). Its twelve
points of round 2 are kept.

**Enemies.** Fusion (mf `projectile.c`, read): her screw attack's contact loop takes every sprite that exists, is not
hidden, does not ignore projectiles, has health and is not turning into an X (pose under 0x5B). It skips one solid for
projectiles, and one immune to them except the SA-X boss and the Gold Zebesian. It kills on touch one weak to
`WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK` (health 0 and the dying pose: the same kill as `ProjecileDealDamage`'s). **Built**
(`combat.c screw_touch`, the ghost's call): that rule, so his body kills on touch every sprite her screw attack kills
(most enemies, both Gerons, the Ripper; "any enemy" as her screw attack has it, so also Arachnus's body, which Fusion
makes weak to it, and the B.O.X. 2 and Yakuza projectiles: **confirmed** by the lead, 2026-11-21, "Giant ghost kills:
Correct"), with his kill's experience. Not built: Fusion's
10 to the SA-X boss and her own hurt there (the mirror is lane S's); the debris effect. Black Panther's dash keeps its
own rule (section 14).

**Checks** `soma-swingscale`, second session (Sector 1's west tube room, the Giant Ghost owned, equipped and out):
- `ghostwall`: a two-block wall three cells right of him, walked into from six places a sub-pixel apart: it broke every
  time (frame 22; VERIFIED). Mutation `ghostwall` (`SOMA_MUT_GHOST_SHORT`, the side points of before) fails it.
- `ghostkill`: a Hornoad (weak to the screw attack among others) on his body: killed, El +0x1A counts 1; Nettori's plasma
  beam (weak to nothing) on his body: untouched. Mutation `ghostkill` (`SOMA_MUT_GHOST_RIPPER_ONLY`, round 5's rule)
  fails it.

RAM: `WWAIT` 0x03006FA0-0x03006FB7 and `WMET` 0x03006FB8-0x03006FBB (section 16), in the range 0x03006FA0-0x03006FBF
the coordinating session gave lane R from `r6-ram.md`'s pool (2026-11-21); `WREHIT` 0x03006FBC (section 20);
0x03006FBD-0x03006FBF unused.

## 19. State at the playtest batch's commit

- Branch `claude/r6-swing-scale-20a0c4`, m1 merged at 90c1df1 (round 6 at 8f3fcbc); the batch's commit follows.
- Run here (VERIFIED): `soma-swingscale` and `-mars-demo` PASS; its seven mutations each fail at their own steps only
  (`build/mut-swingscale-<name>/`): `geron` (geron), `multihit` (multihit), `ghostwall` (ghostwall: 2 of 6 places),
  `ghostkill` (ghostkill), `old` (knife, regular), `boss` (boss), `panther` (panther).
- The checks these changes touch, 56, run together (`--jobs 6`): 53 PASS and 3 FAIL (`soma-souls-stats` on both bases
  and `soma-fixes-1119f`: their expectations, above); with those two checks changed, all 5 run again PASS
  (`soma-souls-yflags` with them). Among the 56: `soma-ghost`, `soma-shells`, `soma-buer`, `soma-balance`, the three
  `soma-elements`, `soma-fixes-1119b`/`d`/`e`/`f`, `soma-souls-sk`, `-dk`, `-blue`, `soma-swing`, `soma-swing-reach`,
  `soma-weapon-gfx`, `soma-combat`, `soma-charge` (and `-pickup`, `-keep`), `soma-panther`, `soma-levelup`, the canister
  checks, `soma-boss-charge`, `-yakuza`, `-nettori`, `-megax`, `-serris`, `soma-sax`, `soma-lag` (each with its
  `-mars-demo` where it has one). Not run: the rest of the suite (lane I's one suite).
- Not done: Fusion's 10 to the SA-X from her screw attack; the ghost kill's debris effect; whether a charged multi-hit
  swing should be charged on each hit (lane C). Questions sent to the coordinating session: Black Panther and Gerons
  (section 17). Test images removed. Nobody has played it.

## 20. The second small batch (the lead's answers of 2026-11-21)

The lead (`00-lead-directives.md`, "the playtest batch's questions answered"): "Charged multi hits: Only the first
hit", "Black Panther: Not kill Gerons", "Giant ghost kills: Correct". Lane I's 683ab2d and m1's defa4f9 merged here
first.

**A charged swing of a multi-hit weapon is charged on its first hit only** (`soma.c`). While `swing_hit` tests a slot
it meets again (its `WMET` bit, section 16), `WREHIT` (IWRAM 0x03006FBC) is set and lane C's `soma_charged_strike()`
answers 0. So a re-hit is the swing's ordinary one: its worth (lane C's x3 by `soma_chg_worth` on the first hit
alone), and **Reading:** its weakness too. The swing's need is now computed per slot, a plain beam on a re-hit; lane B's
B.O.X. opening (`soma_charged_overhead`) and lane S's SA-X monster rule (`mirror_sax_swing`) ask the same function.
So a charge-only sprite (Mega-X and its shields, the SA-X's monster) takes the first hit and not the re-hits, as
Fusion's charged shot hits once. Proposed to lane C (2026-11-21) and built here. Lane C first proposed ending the
charged state after the swing's first landing frame, then agreed to this per-sprite rule (a sprite the charged swing
first meets later in the swing still takes its charged hit) and the Reading; it adds nothing to `swing_hit` or
`charge.c` for this.
- **Check** `soma-swingscale` step `chargedmulti`: the charged swing owned (lane C's record bit), B held 100 frames
  and let go, Cutall at ATK 200 on the Hornoad. Two hits, 4 and 11 frames after the let-go: 112 (250 after the elements
  x 3 x 3/2 = 1,125, 5 carried) and 38 (375 + 5), VERIFIED. Mutation `chargedmulti` (`SOMA_MUT_CHG_EVERY_HIT`) gives
  112 and 113 and fails it.
- Step `chargedpirate` (lane C asked for it): the same charged Cutall on a ground Space Pirate (0x73: weak to the
  charged beam and missiles, not the plain beam). The first hit lands on frame 104, charged (90: 200 x 3 x 3/2); the
  swing meets it again on frame 111 and that plain hit takes nothing (the pirate answers as to her plain beam, El +0x17),
  VERIFIED on both bases. Mutation `chargedmulti` gives the second hit 90 too and fails it.

**Black Panther's dash does not kill Gerons** (as built, section 17). **Check** step `panthergeron`: a Super Missile
Geron 40 px ahead (solid to him, as to Samus), his place not held, R and RIGHT: he dashes up to it and it keeps its 90,
the dash counting no kill. Mutation `panthergeron` (`SOMA_MUT_PANTHER_ANY`, the ghost's rule for the dash) kills it on
the dash's touch and fails the step (and `pantherhornoad`), VERIFIED. A first form of the step put the Geron on his
body: there Fusion's solid-sprite collision holds him in another state and he never dashes (his move byte 16), so it
could not fail; the step was rewritten as a run into it.

**The Giant Ghost's kills, confirmed.** Section 18's claim that his touch kills a Geron had not been run, and now has:
step `ghostgeron` (the tube room, a Super Missile Geron 40 px ahead, walked into with the ghost out): killed, his Screw
Attack counting 1, VERIFIED. The ghost's box (7 px either side) reaches past his body (6 px), which Fusion's
solid-sprite push keeps out of the Geron. Mutation `ghostkill` now fails `ghostgeron` as well.

**Checks run** (this batch's code; VERIFIED): `soma-swingscale` and `-mars-demo` PASS; mutations `chargedmulti`,
`panthergeron`, `ghostkill` fail at their steps. The 39 checks this touches (`soma-charge` and its three others,
`soma-sax`, `soma-sax-souls`, `soma-fixes-1119c`, every `soma-boss-*`, `soma-souls-stats`, `soma-swing`,
`soma-weapon-gfx`, `soma-lag`, `soma-panther`, `soma-shells`, the `soma-elements` checks and `soma-balance`, each with its
`-mars-demo` where it has one): all PASS (`--jobs 6`). Not run: the rest of the suite (lane I's). Test images removed.
