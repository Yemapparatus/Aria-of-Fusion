# M8, lane O: every other soul on the station, surveyed by kind; the stat souls built (2026-11-17)

Lane O of the Opus 5.5 round 2 (`m8-orchestration.md` 8). The lead wants every soul working on the station
(`00-lead-directives.md`, 2026-11-17: "We need to get every soul working on the station"), and the plan asks for a
survey by kind before the rest of the souls is sized (`m8-soma-mode.md` 5, 8: "not sized: likely the largest piece").
This page is that survey (sections 1 to 3), the build order it proposes (section 3), and the first kind built (section
4). Claims are tagged as in every design document: **VERIFIED** (measured or read in this session, how is said),
**INFERRED**, **ASSUMED**.

Spikes in `tools/spikes/soma-souls/`: `tables.py` (Aria's three soul tables read from the user's ROM, each record's
routine named from `ref/cvaos`'s labels, each soul's canister), `survey.py` (sections 2 and 3: the table below, from
the kinds this lane assigned), `yellow_stats.py` (section 4: a stat soul in the castle). Outputs in
`build/soma-souls/` and `build/soma-combat/yellow-stats/`; nothing of the ROM is kept beyond the figures quoted here.

## 1. Aria's soul tables

Read with `tables.py` (VERIFIED, the user's Aria ROM and `ref/cvaos` at `bc23d84`):

- **Red souls**: 0x080E1598, 16 bytes a soul, indexed by the equipped byte (`gEwramData + 0x13269`; soul n is n + 1,
  0 none; cvaos `sub_0802D284`): +0 the routine of the soul's use, +6 u16 MP cost, +8 u8 most at once, +0xA u16
  damage multiplier, +0xE a variant number for a shared routine (`m4-soma-combat.md` 3 had +6 to +0xA). Julius has his
  own table at 0x080E1ED8 (chosen when `0x13266` is non-zero), not used by the Soma mode.
- **Blue souls**: 0x080E192C, 12 bytes a soul, indexed by the equipped byte `0x1326A` (index 0 unused; cvaos
  `sub_0802DE5C`): +0 the routine, +4 the MP drained, +5 flags.
- **Yellow souls**: 0x080E1B08, 12 bytes a soul, indexed by the equipped byte `0x1326B` (soul n at n + 1; cvaos
  `sub_08031FC4`, `sub_080321A0`): +0 the routine of the soul's entity, +4 u16, +6 u16 the stat, +8 u32 an amount or
  a flag. Equipping makes an entity (`EntityCreateInRange(0x11, 0x11)`) whose update is the routine, with +6 and +8
  copied into it (+0x1A, +0x1C); each frame of play Aria copies his stats with equipment into `currentStats`
  (`sub_08021FA4`) before the entity runs (`code_08014548.s`, the player's frame: `sub_08031F3C` makes the entity if
  it is missing, then `sub_08021FA4`).

Aria shares routines between souls, which is what groups them into kinds (VERIFIED, the routine each record names):

| Routine (cvaos label) | Souls | What it does |
|---|---|---|
| `Skill_Skeleton_ZombieSoldier_RockArmor_WaiterSkeleton_GiantSkeleton_BomberArmor_Use` | 6 red | one thrower; the record's +0xE picks the object (Rock Armor 0, Waiter Skeleton 1, Bomber Armor 2, Skeleton 3, Giant Skeleton 4, Zombie Soldier 5) |
| `SkillArachneUse` | Arachne (+0xE 6), Mudman (7) | |
| `Skill_EvilButcher_Ripper_Use` | 2 red | |
| `Skill_Werejaguar_Weretiger_Use` | 2 red | |
| `Skill_Witch_GiantGhost_Use` | 2 blue | (Giant Ghost built, `m8-soma-mode.md` 26) |
| `Skill_Devil_Manticore_Curly_Use` | 3 blue | variant at +8 (0, 1, 2) |
| `Skill_Undine_Skula_..._ArcDemon_Use` (0x08032204) | 12 yellow | ORs the record's +8 into `gEwramData + 0x13260`: one flag a soul, bits 14 to 25 (Undine 14, Skula 15, Succubus 16, Iron Golem 17, Mimic 18, Arc Demon 19, Flesh Golem 20, Tsuchinoko 21, Zombie Officer 22, Dead Warrior 23, Peeping Eye 24, Erinys 25); the code that reads each flag does the work. Unequipping clears 0x07FFC000 (`sub_080321C4`) |
| `Skill_PoisonWorm_Ectoplasm_Gargoyle_Use` | 3 yellow | +8 0x40, 0x80, 0x100: the immunities |
| `Skill_SkeletonKnight_Minotaur_Golem_Triton_WhiteDragon_Quezlcoatl_Gorgon_DeadCrusader_RedCrow_Lilith_Bael_Stolas_GhostDancer_Gremlin_Use` (0x0803226C) | 14 yellow | adds +8 to `currentStats[+6]` and recomputes ATK and DEF (`sub_08021C44`): STR + 4, 8, 12, 16 (Skeleton Knight, Minotaur, Golem, Triton), CON the same (White Dragon, Quezlcoatl, Gorgon, Dead Crusader), INT the same (Red Crow, Lilith, Bael, Stolas), LCK + 4, + 8 (Ghost Dancer, Gremlin) |
| own routines | Giant Worm, Wooden Golem, Zombie, Lubicant, Headhunter, Basilisk (`SkillBasiliskUse`: DEF + a quarter, ATK less a half) | |

Every other red and blue soul has a routine of its own.

## 2. The survey: what each kind needs on the station

The souls nothing on the station runs yet: 104 (52 red, 19 blue, 33 yellow; VERIFIED by `survey.py` against the
seed: every soul of the 25 canisters but the ability souls Grave Keeper and Kicker Skeleton, which hero.c already
runs). The built ones are the Winged Skeleton, Slime, Mandragora, Buer, Giant Ghost, Giant Bat, Black Panther, Flying
Armor, Skula, Undine and the six ability souls (`m8-soma-mode.md` 23 to 33).

The kinds are this lane's reading (**INFERRED** from the routines of section 1 and from Aria's own one-line
description of each soul, read from its string table at 0x08506B38, strings 0x1E4 onward; no soul was run on the
station for this survey, and only the stat souls were measured in the castle, section 4):

| Kind | What it needs on the station | Souls | First of a routine, aw | Another of a routine built, aw | Total, aw |
|---|---|---|---|---|---|
| F, a figure | a number in a rule the station has, or one small rule; nothing drawn | 23, of which the 8 STR and CON souls are built (section 4) | 0.05 | 0.02 | 0.6 (the other 15) |
| P, a projectile | an object of a known shape: Aria's graphics found (as the Slime's were, `m8-soma-mode.md` 23), its motion measured in the castle, Fusion's missile or beam contact and block breaking | 32 | 0.2 | 0.1 | 5.8 |
| C, a companion | a creature or object with its own behaviour (seeks enemies, follows, orbits, is summoned): its AI ported or rewritten against Fusion's sprites | 19 | 0.4 | 0.2 | 7.6 |
| B, his body | his own body or move changes: a punch or axe drawn with him, a hop, a hover, a transformation and its rush (the Giant Bat's kind, `m8-soma-mode.md` 29) | 9 | 0.35 | 0.15 | 2.5 |
| S, a station rule | a rule the station lacks: time stopped, invisible to enemies, enemy shots sent back, hidden blocks shown, the whole screen | 8 | 0.3 | 0.15 | 1.9 |
| N, no meaning there | what it acts on does not exist on the station: shops, money to spend, poison, curses, stone; INT and LCK, which no station rule reads yet. Equipping one is harmless; nothing to build unless the station gains the thing | 13 | 0.02 | 0.02 | 0.3 |
| **all** | | **104** | | | **about 19** (what is left) |

The estimates are ASSUMED, scaled from the built souls: the gate souls were sized at 3 aw for ten
(`m8-soma-mode.md` 8) and each took one piece. The total, about 19 aw, replaces the plan's "8 aw or more". The two
large kinds are the companions and the projectiles; a shared routine halves the cost of its later souls. Not counted:
what the souls do to enemies beyond damage (lane E's E7), the bosses' reactions, sounds.

Notes on meanings that are a choice for the lead (ASSUMED readings, not decided):
- **Stone and webs**: Cockatrice's and Catoblepas's stone and Arachne's web could hold an enemy as Fusion's Ice
  Missile freezes it, or do only their damage.
- **Peeping Eye**: Aria shows breakable walls; the station's hidden blocks (shot, bomb, Screw Attack) could be drawn
  as their kind while it is equipped, as Fusion's scan does.
- **Witch, Dead Warrior**: Fusion's enemy shots are secondary sprites; sending them back is a rule to write.
- **Bomber Armor**: its blast could break Power Bomb blocks as Mandragora's scream does (`m8-soma-mode.md` 25).
- **Killer Fish**: hunts only under water; the station's water rooms (`m8-soma-mode.md` 32) give it a meaning.
- **INT, LCK**: if the balance piece gives his thrown souls INT (Aria's rule not measured, `m4-soma-combat.md` 3) the
  INT souls become F with no further work in this lane (section 4's rule reads the stat from the table).

## 3. The survey, canister by canister, and the build order

The canisters in the order he reaches them (`seeds/soma-pickups.json`'s own order of the tank spots: the sector's first
visit in vanilla Fusion, then the room; the Sector 4 data room's canister among Sector 4's rooms; VERIFIED by
`survey.py`). "aw" is the soul's estimate when built in this order (a later soul of a routine already built costs
less). Kinds as section 2.

| # | Canister | Soul | Kind | Station needs | aw |
|---|---|---|---|---|---|
| 1 | Main Deck room 35, block (14, 65) | Bat (red) | P | sound waves straight ahead | 0.20 |
| 1 | Main Deck room 35, block (14, 65) | Skeleton (red) | P | a bone on an arc (variant 3 of a shared thrower) | 0.20 |
| 1 | Main Deck room 35, block (14, 65) | Merman (red) | P | a water jet | 0.20 |
| 2 | Main Deck room 47, block (4, 3) | Zombie Officer (yellow) | F | a jump while hurt heals him | 0.05 |
| 2 | Main Deck room 47, block (4, 3) | Axe Armor (red) | P | a spinning axe on an arc | 0.20 |
| 2 | Main Deck room 47, block (4, 3) | Iron Golem (yellow) | F | no flinch when hit; shares Aria's routine with the souls above | 0.02 |
| 2 | Main Deck room 47, block (4, 3) | Skull Archer (red) | P | an arrow | 0.20 |
| 3 | Main Deck room 69, block (29, 29) | Killer Fish (red) | C | a fish that hunts in water only (the station's water rooms) | 0.40 |
| 3 | Main Deck room 69, block (29, 29) | Dead Warrior (yellow) | S | a guard that sends back enemy shots; shares Aria's routine with the souls above | 0.15 |
| 3 | Main Deck room 69, block (29, 29) | Blue Crow (red) | C | crows that fly at enemies | 0.40 |
| 3 | Main Deck room 69, block (29, 29) | Peeping Eye (yellow) | S | hidden blocks shown (the station's breakable blocks drawn); shares Aria's routine with the souls above | 0.15 |
| 3 | Main Deck room 69, block (29, 29) | Zombie Soldier (red) | P | a grenade on an arc and its blast (variant 5); shares Aria's routine with the souls above | 0.10 |
| 4 | Main Deck room 73, block (6, 10) | Ghost (red) | C | a spirit that seeks enemies | 0.40 |
| 4 | Main Deck room 73, block (6, 10) | Witch (blue) | S | a shield that sends back enemy shots (Fusion's secondary sprites) | 0.30 |
| 4 | Main Deck room 73, block (6, 10) | Succubus (yellow) | F | his swing's hits give him HP; shares Aria's routine with the souls above | 0.02 |
| 4 | Main Deck room 73, block (6, 10) | Siren (red) | S | a song over the screen's enemies, as Mandragora's scream | 0.30 |
| 5 | Sector 1 room 17, block (44, 19) | Tiny Devil (red) | C | a blade vortex that goes to an enemy | 0.40 |
| 5 | Sector 1 room 17, block (44, 19) | Flesh Golem (yellow) | F | spoiled food on his page heals him; shares Aria's routine with the souls above | 0.02 |
| 5 | Sector 1 room 17, block (44, 19) | Durga (red) | P | thrown katanas | 0.20 |
| 5 | Sector 1 room 17, block (44, 19) | Tsuchinoko (yellow) | N | cheaper shops; the station has none; shares Aria's routine with the souls above | 0.02 |
| 6 | Sector 1 room 44, block (4, 8) | Rock Armor (red) | P | a boulder on an arc (variant 0); shares Aria's routine with the souls above | 0.10 |
| 6 | Sector 1 room 44, block (4, 8) | Final Guard (blue) | C | a guard that blocks attacks before him | 0.40 |
| 6 | Sector 1 room 44, block (4, 8) | Student Witch (red) | C | a cat that runs along the floor | 0.40 |
| 6 | Sector 1 room 44, block (4, 8) | Giant Worm (yellow) | F | HP restored while he stands still | 0.05 |
| 7 | Sector 1 room 52, block (13, 7) | Arachne (red) | P | a web that holds an enemy (Fusion's freeze could hold it) | 0.20 |
| 7 | Sector 1 room 52, block (13, 7) | Wooden Golem (yellow) | F | his MP comes back faster | 0.05 |
| 7 | Sector 1 room 52, block (13, 7) | Fleaman (red) | B | he hops about | 0.35 |
| 7 | Sector 1 room 52, block (13, 7) | Great Armor (blue) | F | STR raised while held: his swing's ATK | 0.05 |
| 7 | Sector 1 room 52, block (13, 7) | Evil Butcher (red) | P | thrown knives | 0.20 |
| 8 | Sector 2 room 25, block (4, 8) | Zombie (yellow) | N | stronger when poisoned; nothing poisons on the station | 0.02 |
| 8 | Sector 2 room 25, block (4, 8) | Waiter Skeleton (red) | P | a dish on an arc (variant 1); shares Aria's routine with the souls above | 0.10 |
| 8 | Sector 2 room 25, block (4, 8) | Catoblepas (blue) | P | a cloud breathed before him | 0.20 |
| 8 | Sector 2 room 25, block (4, 8) | Lubicant (yellow) | F | ATK grows as his HP falls | 0.05 |
| 9 | Sector 2 room 33, block (21, 8) | Altair (red) | C | eagles that fly at enemies | 0.40 |
| 9 | Sector 2 room 33, block (21, 8) | Mudman (red) | P | mud (variant 7 of Arachne's); shares Aria's routine with the souls above | 0.10 |
| 9 | Sector 2 room 33, block (21, 8) | Headhunter (yellow) | F | ATK grows with the souls he has | 0.05 |
| 9 | Sector 2 room 33, block (21, 8) | Bone Pillar (blue) | C | a pillar that breathes flame | 0.40 |
| 10 | Sector 2 room 50, block (3, 24) | Cockatrice (red) | P | a beam (its stone: Fusion's freeze, or nothing) | 0.20 |
| 10 | Sector 2 room 50, block (3, 24) | Werewolf (red) | P | a fountain of fire before him | 0.20 |
| 10 | Sector 2 room 50, block (3, 24) | Basilisk (yellow) | F | DEF up, ATK down | 0.05 |
| 10 | Sector 2 room 50, block (3, 24) | Cagnazzo (blue) | C | a fist that punches | 0.40 |
| 11 | Sector 4 data room (room 4) | Harpy (red) | P | a spread of feathers | 0.20 |
| 11 | Sector 4 data room (room 4) | Erinys (yellow) | F | more experience from station kills; shares Aria's routine with the souls above | 0.02 |
| 11 | Sector 4 data room (room 4) | Une (red) | P | mines left on the floor | 0.20 |
| 11 | Sector 4 data room (room 4) | Needles (red) | P | mines thrown up that burst after a time | 0.20 |
| 11 | Sector 4 data room (room 4) | Mimic (yellow) | N | money when hurt; nothing to spend it on there; shares Aria's routine with the souls above | 0.02 |
| 12 | Sector 4 room 6, block (22, 29) | Big Golem (blue) | C | a fist that punches (as Cagnazzo) | 0.40 |
| 12 | Sector 4 room 6, block (22, 29) | Man-Eater (red) | P | a rippling laser | 0.20 |
| 12 | Sector 4 room 6, block (22, 29) | Arc Demon (yellow) | F | MP when hurt; shares Aria's routine with the souls above | 0.02 |
| 12 | Sector 4 room 6, block (22, 29) | Ukoback (red) | P | fire set in the air | 0.20 |
| 13 | Sector 4 room 15, block (44, 5) | Shadow Knight (blue) | C | his shadow fighting beside him | 0.40 |
| 13 | Sector 4 room 15, block (44, 5) | Fish Head (red) | P | fireballs | 0.20 |
| 13 | Sector 4 room 15, block (44, 5) | Poison Worm (yellow) | N | poison; none on the station | 0.02 |
| 14 | Sector 4 room 28, block (9, 6) | Disc Armor (red) | P | a spinning disc | 0.20 |
| 14 | Sector 4 room 28, block (9, 6) | Creaking Skull (blue) | C | a skull fighting behind him | 0.40 |
| 14 | Sector 4 room 28, block (9, 6) | Ectoplasm (yellow) | N | curses; none on the station; shares Aria's routine with the souls above | 0.02 |
| 14 | Sector 4 room 28, block (9, 6) | Nightmare (red) | C | summoned creatures | 0.40 |
| 15 | Sector 4 room 38, block (22, 10) | Gargoyle (yellow) | N | stone; none on the station; shares Aria's routine with the souls above | 0.02 |
| 15 | Sector 4 room 38, block (22, 10) | Dryad (red) | C | a plant that drains enemies | 0.40 |
| 15 | Sector 4 room 38, block (22, 10) | Medusa Head (blue) | B | he stops in mid-air | 0.35 |
| 15 | Sector 4 room 38, block (22, 10) | Ripper (red) | P | a knife (Evil Butcher's routine); shares Aria's routine with the souls above | 0.10 |
| 15 | Sector 4 room 38, block (22, 10) | Skeleton Knight (yellow) | F | STR: his swing's ATK | built |
| 16 | Sector 3 room 6, block (5, 17) | Werejaguar (red) | B | a straight punch with his body | 0.35 |
| 16 | Sector 3 room 6, block (5, 17) | Persephone (blue) | C | an object that draws enemies' HP to him | 0.40 |
| 16 | Sector 3 room 6, block (5, 17) | Minotaur (yellow) | F | STR: his swing's ATK; shares Aria's routine with the souls above | built |
| 16 | Sector 3 room 6, block (5, 17) | Weretiger (red) | B | an uppercut (Werejaguar's routine); shares Aria's routine with the souls above | 0.15 |
| 17 | Sector 3 room 19, block (19, 13) | Biphron (red) | P | a row of bursting fireballs | 0.20 |
| 17 | Sector 3 room 19, block (19, 13) | Golem (yellow) | F | STR: his swing's ATK; shares Aria's routine with the souls above | built |
| 17 | Sector 3 room 19, block (19, 13) | Alura Une (blue) | F | HP restored while held | 0.05 |
| 17 | Sector 3 room 19, block (19, 13) | Triton (yellow) | F | STR: his swing's ATK; shares Aria's routine with the souls above | built |
| 18 | Sector 3 room 30, block (4, 13) | Beam Skeleton (red) | P | a long beam | 0.20 |
| 18 | Sector 3 room 30, block (4, 13) | Devil (blue) | B | transformed, he rushes (variant 0) | 0.35 |
| 18 | Sector 3 room 30, block (4, 13) | Skull Millione (red) | P | a short claw strike before him | 0.20 |
| 18 | Sector 3 room 30, block (4, 13) | White Dragon (yellow) | F | CON: his DEF (half); shares Aria's routine with the souls above | built |
| 19 | Sector 3 room 35, block (15, 86) | Giant Skeleton (red) | P | a giant skull (variant 4); shares Aria's routine with the souls above | 0.10 |
| 19 | Sector 3 room 35, block (15, 86) | Quezlcoatl (yellow) | F | CON: his DEF (half); shares Aria's routine with the souls above | built |
| 19 | Sector 3 room 35, block (15, 86) | Gladiator (red) | P | thrown wheels | 0.20 |
| 19 | Sector 3 room 35, block (15, 86) | Manticore (blue) | B | transformed, he rushes (variant 1); shares Aria's routine with the souls above | 0.15 |
| 19 | Sector 3 room 35, block (15, 86) | Demon Lord (red) | P | a barrage of shots | 0.20 |
| 20 | Sector 6 room 15, block (3, 3) | Gorgon (yellow) | F | CON: his DEF (half); shares Aria's routine with the souls above | built |
| 20 | Sector 6 room 15, block (3, 3) | Flame Demon (red) | P | a large flame (its own update routine) | 0.20 |
| 20 | Sector 6 room 15, block (3, 3) | Curly (blue) | B | transformed, he rushes (variant 2); shares Aria's routine with the souls above | 0.15 |
| 20 | Sector 6 room 15, block (3, 3) | Lightning Doll (red) | P | lightning before him | 0.20 |
| 21 | Sector 6 room 30, block (9, 13) | Dead Crusader (yellow) | F | CON: his DEF (half); shares Aria's routine with the souls above | built |
| 21 | Sector 6 room 30, block (9, 13) | Valkyrie (red) | C | a summoned sword fighter | 0.40 |
| 21 | Sector 6 room 30, block (9, 13) | Red Crow (yellow) | N | INT: no reading on the station yet; shares Aria's routine with the souls above | 0.02 |
| 21 | Sector 6 room 30, block (9, 13) | Sky Fish (blue) | F | STR and LCK raised while he prays: ATK, and a pose | 0.05 |
| 22 | Sector 6 room 39, block (33, 10) | Bomber Armor (red) | S | a blast over the screen (variant 2): Mandragora's power-bomb rule; shares Aria's routine with the souls above | 0.15 |
| 22 | Sector 6 room 39, block (33, 10) | Red Minotaur (red) | B | a large axe swung with him | 0.35 |
| 22 | Sector 6 room 39, block (33, 10) | Lilith (yellow) | N | INT: no reading on the station yet; shares Aria's routine with the souls above | 0.02 |
| 22 | Sector 6 room 39, block (33, 10) | Legion (red) | P | an array of lasers | 0.20 |
| 23 | Sector 5 room 22, block (3, 48) | Imp (blue) | C | a familiar | 0.40 |
| 23 | Sector 5 room 22, block (3, 48) | Bael (yellow) | N | INT: no reading on the station yet; shares Aria's routine with the souls above | 0.02 |
| 23 | Sector 5 room 22, block (3, 48) | Balore (red) | B | a giant fist with him | 0.35 |
| 23 | Sector 5 room 22, block (3, 48) | Killer Doll (red) | S | a doll that acts on enemies | 0.30 |
| 23 | Sector 5 room 22, block (3, 48) | Stolas (yellow) | N | INT: no reading on the station yet; shares Aria's routine with the souls above | 0.02 |
| 24 | Sector 5 room 33, block (14, 3) | Alastor (blue) | C | a familiar | 0.40 |
| 24 | Sector 5 room 33, block (14, 3) | Nemesis (red) | S | invisible to enemies: no contact damage | 0.30 |
| 24 | Sector 5 room 33, block (14, 3) | Ghost Dancer (yellow) | N | LCK: no reading on the station yet; shares Aria's routine with the souls above | 0.02 |
| 24 | Sector 5 room 33, block (14, 3) | Killer Mantle (red) | N | swaps enemies' HP and MP; Fusion's enemies have no MP | 0.02 |
| 25 | Sector 5 room 50, block (13, 8) | Death (blue) | C | sickles that fly about him | 0.40 |
| 25 | Sector 5 room 50, block (13, 8) | Kyoma Demon (red) | F | his invincibility for a time (Fusion's timer) | 0.05 |
| 25 | Sector 5 room 50, block (13, 8) | Gremlin (yellow) | N | LCK: no reading on the station yet; shares Aria's routine with the souls above | 0.02 |
| 25 | Sector 5 room 50, block (13, 8) | Chronomage (red) | S | time stopped: the station's sprites frozen | 0.30 |

**Proposed build order:** canister by canister, so that whatever slice the lead plays gives only souls already built
(`m8-soma-mode.md` 5). Within a canister the cheap kinds first (F, then P, then S, B, C). When a soul's routine is
shared with later souls, those come with it when the cost is mostly in the routine (the Skeleton's thrower brings
Zombie Soldier, Rock Armor, Waiter Skeleton, Giant Skeleton and Bomber Armor; Arachne brings Mudman; Evil Butcher
brings Ripper; Werejaguar brings Weretiger; Devil brings Manticore and Curly), each soul's own object still drawn and
measured. The N souls need nothing but a line in the check that equipping them changes nothing. So the first pieces
are: canister 1 (Bat, Skeleton and its thrower's five, Merman), canister 2 (Zombie Officer, Iron Golem, Axe Armor,
Skull Archer), canister 3 (Killer Fish, Dead Warrior, Blue Crow, Peeping Eye), canister 4 (Ghost, Witch, Succubus,
Siren), then on through Sector 1.

The stat souls built here (section 4) are out of that order (canisters 15 to 25): the brief asked for the first kind
that is data only, which they are.

## 4. Built: the yellow souls that raise a stat

The data-only kind (the brief: "the yellow souls that change a stat or a resistance, if Aria's rule can be read").
Aria's resistances (Poison Worm, Ectoplasm, Gargoyle) have nothing to resist on the station (section 2, kind N); the
stat souls are fourteen records of one routine, so one rule runs all of them from Aria's own table.

- **Aria's rule, measured** (`yellow_stats.py`, the soma-combat lab's image, New as Soma, the castle room of arrival
  0x8001; each soul owned and equipped by a poke in a fresh New, its numbers read 1, 30 and 90 frames later; VERIFIED):
  a new Soma has ATK 15, DEF 11, STR 10, CON 12, INT 11, LCK 9. Skeleton Knight, Minotaur, Golem, Triton: STR and ATK
  + 4, 8, 12, 16. White Dragon, Quezlcoatl, Gorgon, Dead Crusader: CON + 4, 8, 12, 16 and DEF + 2, 4, 6, 8. Red Crow,
  Stolas: INT + 4, + 16 and nothing else; Ghost Dancer, Gremlin: LCK + 4, + 8 and nothing else (Lilith and Bael not
  run: the same routine with + 8 and + 12). Steady from the first frame read. For comparison Basilisk (its own
  routine): ATK 15 to 8, DEF 11 to 13; Skula: nothing. Two traps for whoever measures yellow souls next: the soul's
  entity, once made, stays whatever the equipped byte says next (Aria's menu deletes and remakes it,
  `sub_08031FC4`), so each soul wants its own New; and a hand-over restores Aria's player block from the kernel's
  copy, which undoes a poke made before it (measured: the equipped byte read 0 after one).
- **The rule on the station** (`src/soma/souls.c`, two hooks marked "Lane O"): the swing's ATK is the weapon's
  (`soma.c` `swing_start`, `m4-soma-combat.md`) and his DEF a fixed 11 (`numbers.h` `SOMA_DEF`, `life.c`
  `soma_damage_in`); the hooks add what Aria's rule adds: STR + n gives ATK + n, CON + n gives DEF + n / 2 (every
  amount in the table is even, so exactly n / 2 whatever his CON: `sub_08021F84` takes CON >> 1, read; the + 2 to + 8
  measured above).
  The soul is the yellow soul his record has equipped, as `combat.c` `sc_resolve` reads it (`struct Water` +0,
  `m8-soma-mode.md` 32), so his page's change counts at once. A soul is of this kind when its record's routine is the
  stat routine; its stat and amount are its record's, read from the image (`symbols.txt` `soma_a_yellow_souls`,
  `soma_a_yellow_stat_use`). No soul is named in the code. INT and LCK: equipped, nothing changes on the station (no
  rule reads them yet; section 2).
- **Taken:** no RAM, no OBJ tiles, no palette row, no patch site. Two symbols (above), two hooks of one line in lane
  E's files (`soma.c` `swing_start`, `life.c` `soma_damage_in`).
- **The check `soma-souls-stats`** (`tools/emu_checks/soma_souls.py`; and `soma-souls-stats-mars-demo`): four sessions
  on the soma-life image (no soul, Triton, Dead Crusader, Red Crow), each measuring Aria's own ATK and DEF with the
  soul in the castle first, then on the station (Sector 1 room 21, as soma-life): the room's large sprite on him, and
  a swing of the Broadsword (heavy; the sprite takes only what counts as a charged beam) at it. VERIFIED, vanilla and
  mars-demo the same: a hit of raw 94 costs 177 HP with no soul, Triton and Red Crow, 169 with Dead Crusader (2 x 94
  - 19, Aria's DEF + 8); the swing's ATK is 20 (the Broadsword's), 36 with Triton (Aria's ATK + 16), and the first hit
  takes 2 of the sprite's health, 3 with Triton (ATK / 10). About 11 s with one emulator. Mutation `none`
  (`SOULS_MUT_STATS_NONE`, souls.c adds nothing): Triton's swing 20 and 2, Dead Crusader's hit 177; five failures;
  recorded in `build/mut-souls-none/soma-souls-stats/`.

Not done here: the stat souls with the castle's armour and accessories (the station counts no equipment DEF or ATK yet:
lane E's balance piece, which should keep these two hooks or fold them into its own ATK and DEF); his thrown souls'
damage (Aria's multiplier, not ATK; INT not read); Zazabi's fixed damage (lane B's `boss_attack`; other bosses take
the swing's ATK through `boss_k`, so the soul counts there, INFERRED); INT and LCK (no reading); the soul changed on
his page (the hook reads what `sc_resolve` read, and his page calls `sc_resolve` on a change: INFERRED, not run).
Unrelated, seen while measuring: Aria's Burtgang (weapon 14) has ATK 306, and `soma.c` keeps the swing's ATK in a
byte, so on the station it swings for 50 (306 - 256); `souls_swing_atk` caps at 255 but receives the byte's value
(lane W's swing).
