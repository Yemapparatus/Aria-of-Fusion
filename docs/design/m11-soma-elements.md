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
