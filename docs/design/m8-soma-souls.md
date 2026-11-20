# M8, lane O: every other soul on the station, surveyed by kind; the stat souls built (2026-11-17)

Lane O of the Opus 5.5 round 2 (`m8-orchestration.md` 8). The lead wants every soul working on the station
(`00-lead-directives.md`, 2026-11-17: "We need to get every soul working on the station"), and the plan asks for a
survey by kind before the rest of the souls is sized (`m8-soma-mode.md` 5, 8: "not sized: likely the largest piece").
This page is that survey (sections 1 to 3), the build order it proposes (section 3), and the first kind built (section
4). Round 3 (2026-11-18) builds the souls canister by canister from section 5 on. Claims are tagged as in every
design document: **VERIFIED** (measured or read in this session, how is said), **INFERRED**, **ASSUMED**.

Spikes in `tools/spikes/soma-souls/`: `tables.py` (Aria's three soul tables read from the user's ROM, each record's
routine named from `ref/cvaos`'s labels, each soul's canister), `survey.py` (sections 2 and 3: the table below, from
the kinds this lane assigned), `yellow_stats.py` (section 4: a stat soul in the castle), `red_soul.py` (section 5:
any red soul thrown in the castle, frame by frame). Outputs in `build/soma-souls/`, `build/soma-combat/yellow-stats/`
and `build/soma-combat/red-<name>/`; nothing of the ROM is kept beyond the figures quoted here.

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
  Missile freezes it, or do only their damage. **Decided for the stone** (the lead, 2026-11-19): Fusion's freeze;
  both built, `m8-soma-mode.md` 61. Arachne's web: still open.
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
| 1 | Main Deck room 35, block (14, 65) | Bat (red) | P | a ring of sound about a point over him (measured, section 5; not "straight ahead") | built (5) |
| 1 | Main Deck room 35, block (14, 65) | Skeleton (red) | P | a bone on an arc (variant 3 of a shared thrower) | built (5) |
| 1 | Main Deck room 35, block (14, 65) | Merman (red) | P | a jet of five drops before him (section 6) | built (6) |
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
| 8 | Sector 2 room 25, block (4, 8) | Catoblepas (blue) | P | a cloud breathed before him | built (`m8-soma-mode.md` 61: Fusion's freeze; since moved to the Ice Missiles' spot) |
| 8 | Sector 2 room 25, block (4, 8) | Lubicant (yellow) | F | ATK grows as his HP falls | 0.05 |
| 9 | Sector 2 room 33, block (21, 8) | Altair (red) | C | eagles that fly at enemies | 0.40 |
| 9 | Sector 2 room 33, block (21, 8) | Mudman (red) | P | mud (variant 7 of Arachne's); shares Aria's routine with the souls above | 0.10 |
| 9 | Sector 2 room 33, block (21, 8) | Headhunter (yellow) | F | ATK grows with the souls he has | 0.05 |
| 9 | Sector 2 room 33, block (21, 8) | Bone Pillar (blue) | C | a pillar that breathes flame | 0.40 |
| 10 | Sector 2 room 50, block (3, 24) | Cockatrice (red) | P | a beam (its stone: Fusion's freeze, the lead's choice) | built (`m8-soma-mode.md` 61; since moved to the Ice Missiles' spot) |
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
(lane W's swing). **Corrected (2026-11-18, `m8-soma-engine-r3.md` 6):** Burtgang's ATK is 50, not 306. Aria reads
a weapon's attack as one byte (+0xA); the next byte (+0xB) is Burtgang's DEF, 1, and the two read as one halfword
make 306. Aria's own menu shows ATK 60 with STR 10. The station's 50 was the right figure for the wrong reason.

## 5. Built (round 3): the first canister's Bat and Skeleton (2026-11-18)

Lane O of round 3 (`m8-orchestration.md` 10: "the canisters in the survey's order"). The first canister (Main Deck room
35) holds Grave Keeper, the Bat, the Skeleton and the Merman. Grave Keeper is an ability soul `hero.c` already runs,
and lane P moves it out of that canister (its P5, the lead's note of 2026-11-18); the Merman is measured below and
built in section 6. Spike `tools/spikes/soma-souls/red_soul.py` (any red soul, by name); code `src/soma/souls.c`
(`souls_red_*`) with seven marked hooks in `combat.c`; check `soma-souls-red` and `soma-souls-red-mars-demo`.

**How Aria was measured** (VERIFIED, `red_soul.py`, the soma-combat lab's image: New as Soma, the soul owned and
equipped by a poke of his player block, a hand-over to the room of arrival 0x8001, 40 frames walking LEFT, UP+B; then
per frame every entity that was not there before, its 16.16 place relative to him, velocity, acceleration, state,
angle and its hit box from Aria's table at 0x03001A58 + 8 x its +0x73, the hardware OAM and the entity's OAM matrix,
and at chosen frames the OAM's tiles and palette found in the ROM; outputs in `build/soma-combat/red-<name>/`). Every
figure below is from those runs unless it says "read". The records (read from the image by the spike): the Bat cost 5
MP, 3 at once, multiplier 60; the Skeleton 8, 3, 75, +0xE 3; the Merman 14, 1, 65, +0xC 4. Aria plays its throw
animation 22 for all three, as for the spear.

- **The Bat** (`SkillBatUse` 0x08026C54, read): one entity made at his whole pixel and 26 px above his feet, which
  never moves (measured: (-0.25, -26) from his 172.25, 111 on every frame); it lives 17 frames (frames 0-16 from the
  press; Aria deletes it when its animation ends, read). Its hit box is its animation frame's (`sub_08042848`, read),
  measured: none on frames 0-3, 16 x 16 on 4-9, 32 x 32 on 10-11, 48 x 48 on 12-15, 64 x 64 on 16, centred on it.
  So it is a ring of sound about a point over his head, not "sound waves straight ahead" as the survey had read from
  its description (section 3 corrected), and it reaches 6 px below his feet at the most (the survey of the gate souls
  had measured the same ring, `m8-soma-mode.md` 4). Its picture, Aria's OAM frame by frame (shown one frame after the
  entity's state): on frames 1-2 one 8 x 8 cell at the centre, flipped; then four quadrants of one cell mirrored about
  the centre (north-east as drawn, south-east flipped vertically, south-west both ways, north-west horizontally),
  each cell shown two frames pulled in by 1 to 3 px and two at its place: the 8 x 8 cell of sheet row 1 (frames 3-6),
  the 16 x 16 cell at column 1 (7-10), the 32 x 32 cells at columns 4 (11-14) and 8 (15-17); nothing on frame 18. Its
  sheet is Aria's soul graphics entry 3 (the table at 0x080E13BC, 12 bytes an entry: tiles, palette, sprites, each
  after a 4-byte header; `SkillBatUse` loads entry 3, read); the cells use colours 14 and 15 only (read from the ROM).
- **The Skeleton** (the shared thrower `Skill_Skeleton_..._BomberArmor_Use` 0x08025784 with variant 3, read): the
  variant's record in Aria's table at 0x084F12C8 (24 bytes) has vx 0.5, vy -4, gravity 0.125 px a frame, graphics
  entry 7, frame 0, flags 0x0080 (turning only: no collision, no bounce, no blast) and a turn of 2816 / 65536 a frame
  (+0x14). The bone is made 8 px in front of him and 26 px above his feet (whole pixels: 164.0 from his 172.25) and
  does not move on its first frame; then each frame vy += 0.125 and it moves (measured: -29.875, -33.625, -37.25 ...
  exactly). Its angle is (frame + 1) x 2816, negative thrown left (0xF500 on frame 0). It passes through walls. It goes
  the frame after its whole-pixel place on screen is more than 48 px outside the screen (`sub_0806D128(e, 4)` and the
  margins at 0x08118D08, read; measured: below the screen at 215 on frame 87, gone on 88). Its picture: one 16 x 16
  affine OAM entry (not double size, so its corners are cut as it turns) 8 px up and left of its place, the cell at its
  sheet's start (entry 7); its matrix for angle a thrown left is (-cos a, -sin a, -sin a, cos a) in 8.8 from Aria's
  sine, measured on frames 1-5 as (-246, 68, 68, 246), (-219, 131, 131, 219), (-176, 185, 185, 176), (-120, 225, 225,
  120), (-56, 249, 249, 56), and at frames 20, 40, 60, 80 the same rule. Its hit box 16 x 16 centred (read:
  `sub_08042884(e, 0x1010F8F8)`); a hit sets its +0x20 and nothing else for this variant (read: the blast is variant
  flag 0x100), so it flies on.
- **The Merman** (`SkillMermanUse` 0x08026F74 and its drops `sub_08026DB8`, read; measured; built in section 6): one
  entity at his whole pixel and 26 px up that follows him and lives its animation's length (gone on frame 5), and five
  drops made with it (graphics entry 0, the Winged Skeleton's sheet), at vx 1 to 5 px a frame forward, slowed by a
  128th of their first speed each frame, a 16 x 16 box each; each leaves a splash once, and after 16 frames (read:
  their +0xD counts 16 down) they fall under their 0.125 px gravity (+0x54; measured, section 6), and go 32 px off
  the screen (margin 3, read). Its picture is a 16 x 8 cell per drop (tiles at 0x081CC148, found by the spike) and a
  16 x 16 cell for the mouth.

**On the station** (`souls.c`; VERIFIED by the check unless said):

- combat.c's six `struct Spear` slots hold these souls too, so Aria's cost and "most at once" are taken from the
  record by `sc_soul_throw` as for the spear, the souls are cleared for a ride with the others, and a door clearing
  them (lane E's E9) will clear these. A slot whose `on` is 0x10 or more is souls.c's: the Bat 0x10, the bone 0x11.
  Which soul is which is Aria's own record: a red soul is the Bat when its record's routine is `SkillBatUse`, the
  bone when it is the thrower's with variant 3 (`souls_red_kind`); the bone's figures are read from the variant's
  record and its graphics through Aria's soul graphics table (`symbols.txt`: `soma_a_red_bat_use`,
  `soma_a_red_thrower_use`, `soma_a_thrower`, `soma_a_soul_gfx`). No soul is named in the code.
- **The Bat:** made at his whole pixel, 26 px up, for 17 frames; its box by its age as measured; each frame the box
  exists it goes through `combat.c` `sc_red_hits` (the spear's rule: a missile's weakness, Aria's red-soul worth, one
  hit a sprite a throw); each frame the box grows, the cells it covers that hold anything go through Fusion's
  `ClipdataProcess` with the missile's action, as the spear's point and the Slime's do. **Reading, for the lead:** a red
  soul is a missile to the station's blocks and hatches (`m8-soma-mode.md` 7's rule), so the Bat breaks missile blocks
  within its ring; the Slime, the gate soul for them, comes before this canister in the placement (the Main Deck data
  room against Main Deck room 35), and the spear already breaks them at its point.
- **The bone:** made 8 px in front and 26 px up, flying by the variant's figures in the station's units (1/1024 px:
  vx 512, vy -4096, gravity 128: exact), turning as Aria's, through walls; its centre goes through `ClipdataProcess`
  with the missile's action each frame (a missile block it passes breaks), its 16 x 16 box through `sc_red_hits`; it
  goes the frame after its place is 48 px off the screen (the screen being Fusion's camera).
- **Their pictures:** drawn from `sc_draw` in OBJ row 2 (the thrown soul's row; `sc_soul_palette` gives the sheet's
  colours while one is out). The Bat's cell of its age is copied each VBlank into OBJ tiles 0x90-0x97 and 0xB0-0xB7 (a
  32 x 32 cell as two 32 x 16 halves, as the Giant Ghost's), only the newest Bat drawn (its 17 frames end within the
  throw's own animation, so two never show at once in practice: INFERRED). The bone's cell in 0x80-0x81 and 0xA0-0xA1,
  one affine entry with OAM matrix 31 - slot, as the spear's. Both tile ranges are the spear's and Mandragora's: red
  souls are thrown one at a time, so they are time-shared (a soul thrown, then another equipped on his page while it
  flies, ends the first: `souls_red_step`).
- **The check** (`tools/emu_checks/soma_souls_red.py`, the soma-life image; New as Soma with the Bat, MP 80, Sector 1
  room 21 by soma-faults S's walk, its sprite in slot 1 at health 999 kept on the soul). B: MP 80 to 75; slot 0 is the
  Bat from the press frame to frame 16, at (224, 597) = his whole pixel and 26 up, unmoving; the sprite on it loses 2
  once, on frame 4, as combat.c counted; a missile block put where only the 48 px box reaches breaks on frame 12 (16
  on mars-demo, where the air cell found was one only the last box reaches), one out of reach stays; hardware OAM on
  frames 1-17 is exactly Aria's measured list relative to the centre, nothing on 18; the OBJ tiles hold Aria's cell on
  the five frames a new cell first shows; OBJ row 2 is the sheet's colours. S (his red soul poked to the Skeleton):
  MP 80 to 72; the bone's place relative to his whole pixel on every frame of its flight equals Aria's arithmetic from
  the variant read from the image, which equals Aria's measured first six places; its OAM entry is the 16 x 16 affine
  one 8 px up-left of its place of the frame before; its matrix on frames 1-5 is Aria's measured five; it goes on frame
  88, the frame after it is 48 px below the screen (87); a missile block on its path breaks; the sprite loses 3 once.
  VERIFIED on the vanilla and mars-demo bases (about 25 s each). Mutations, each recorded failing in
  `build/mut-souls-red-<name>/`: `none` (`SOULS_MUT_RED_NONE`, the souls not built: 15 problems), `noblocks`
  (`SOULS_MUT_RED_NO_BLOCKS`: both blocks stay), `flat` (`SOULS_MUT_BONE_FLAT`, the bone not turned: its matrix).
- **Two checks changed:** `soma-faults` U and `soma-combat` E used the Bat as "a red soul the unit does not have";
  they now use Ukoback (byte 28, canister 12).
- **Taken:** no RAM (the slot holds everything: the bone's angle is its age's); OBJ tiles 0x80-0x81, 0xA0-0xA1,
  0x90-0x97 and 0xB0-0xB7 shared with the spear and Mandragora while one of these souls is the one equipped; OBJ row
  2 as every thrown soul; OAM matrices 26-31 as the spear's; no patch site. Lane O's IWRAM reserve
  (0x03006700-0x0300677F) is still unused.

Not built: their sounds (Aria plays song 0xE2 for the Bat on its throw and the variant's +0x10, 0xE6, for the bone;
`sound.c` is lane E's, and the spear's own throw sound is not played on the station either); the
thrower's other variants (Rock Armor 0, Waiter Skeleton 1, Bomber Armor 2, Giant Skeleton 4, Zombie Soldier 5: their
flags ask for bounces, blasts and frame boxes); the bone thrown right (its matrix (cos, sin, -sin, cos) INFERRED from
the left one and Aria's flip, not measured); how often Aria lets one Bat or bone hit the same enemy (one hit a throw,
the spear's rule, ASSUMED; lane E's E9 measures Aria's rule for the Slime). Their damage on the station is the red
souls' rule of `m8-soma-mode.md` 47 through `sc_red_hits`, which repeats `spear_hits`' two lines: lane E's E10 (the
red souls' strength) should change both alike.

## 6. Built (round 3): the first canister's Merman (2026-11-18)

The first canister's last soul (section 5 has Aria's measurement). `src/soma/souls.c` (the Merman's branches of
`souls_red_*`), one more symbol (`soma_a_red_merman_use`, its routine), the check `soma-souls-red`'s part M.

- **Aria, measured further** (`red_soul.py Merman --frames 90 --again 30`; VERIFIED): the five drops' places follow one
  closed form of the frame a: with n = a + 1 moves (a + 2 from frame 16, when Aria moves a drop twice: its last flying
  move and its first falling one, read: `sub_0806D430` then `sub_0806D3D8` in the same frame), drop i (0-4) is at
  -6 + (i + 1)(-n + n(n + 1) / 256) px from his whole pixel thrown left, and from frame 16 it falls by
  0.125 m(m + 1) / 2 px, m = a - 15 (its +0x54 gravity); this equals the measured places of all five at frames 0, 1,
  15, 16, 17, 30 and 45 to the 1/1024 px. Their hit boxes (16 x 16) are on from frame 0 to 15 and off from 16 (their
  +0x72 bit 1, as for the Bat's empty frames). They are drawn 8 px left and 5 px up of their places, flipped thrown
  left, the cell of sheet row 1 on frames 1-2 and row 0 on 3-4, by turns (all five alike); the mouth on frames 1-5,
  16 px left and 8 px up of his whole pixel 26 px up, flipped, and on frames 4-5 flipped both ways 1 px higher. The
  last two drops on screen went on frames 49 and 58 there. **A second UP+B on frame 30, the throw's animation over and
  the drops still out, threw nothing and did not swing** (MP and animation unchanged): the drops count against the
  record's "1 at once" (INFERRED from that and from each drop's deletion lowering Aria's count +0x131BE, read), and
  Aria's refusal here is not the ordinary attack, against `m8-soma-mode.md` 45's reading for "as many out" (INFERRED
  there; lane E's rule, not changed here: on the station the refused UP+B swings).
- **On the station:** one `struct Spear` slot (0x12) for the whole Merman, so the drops count against "1 at once" as in
  Aria. The drops' places are the closed form of the slot's age (no RAM); +0xC holds which drops have gone and which
  were off the screen at the end of the frame before (gone now, as Aria's state 3). Each frame while they fly, their
  boxes go through `sc_red_hits` and their middles through `ClipdataProcess` with the missile's action, merged into one
  call each: the drops fly in one row, each within 15 px of the next (16 x 16 boxes overlapping), and the outermost
  leave the screen first, so the union is one box and every cell between the outer middles holds a middle (INFERRED
  from the closed form). The first build made five calls of each a frame: on the mars-demo base the game then lost
  frames (the slot's age stood still on frames 3 and 5 of the check, VERIFIED), which the merged calls do not.
  The mouth follows his place each frame (soma.c's state, as Aria's parent follows him) and is drawn from its
  16 x 16 cell; thrown right its place mirrored (16 px right of the left one; INFERRED, not measured).
  OBJ tiles 0x90-0x91 and 0xB0-0xB1 (the mouth), 0x92-0x95 (the drops' two cells): inside the Bat's, the same
  time-share. OBJ row 2: graphics entry 0's colours (the Winged Skeleton's palette).
- **Hits:** one hit a sprite a throw for the five drops together (the slot's mask, the spear's rule). In Aria each drop
  is its own entity and may hit an enemy the others hit (not measured: ASSUMED one hit, as for the other red souls).
- **The check** (part M, after B and S in the same session; his red soul poked to the Merman, byte 4): MP 80 to 66;
  the slot lives from the press frame to the frame after its last drop is 32 px off the screen (58 there, 44 for the
  fastest drop on mars-demo); hardware OAM on frames 1-20 is exactly the five drops and the mouth as measured; the
  tiles and row 2 are entry 0's; the sprite kept on the middle drop loses 3 once; a missile block on the last drop's
  path breaks on frame 8. VERIFIED on the vanilla and mars-demo bases. Mutations `none` and `noblocks` fail part M
  as well (recorded in `build/mut-souls-red-none/`, `-noblocks/`).

Not built: the Merman's splashes (`sub_0802DAD4`, one a drop at its +0xD = +0xB: a visual only), its sound (0xED).

## 8. Built (round 4, lane O2): the second canister's yellow souls, Iron Golem and Zombie Officer (2026-11-19)

Lane O2 of round 4 (`00-lead-directives.md`, 2026-11-19, "continue building souls"; the brief: canister 2's yellow
souls first, "Zombie Officer stays a yellow soul he equips"). Code `src/soma/souls.c` (block "Lane O2"), two marked
hooks in `soma.c`, `numbers.h` `SOMA_IG_IFRAMES`; check `soma-souls-flags` (`-mars-demo`); spike
`tools/spikes/soma-souls/o2_hits.py`.

**Aria, read** (VERIFIED, `ref/cvaos` at `bc23d84`): both souls are records of the flag routine
(`Skill_Undine_..._ArcDemon_Use`, 0x08032204), which ORs the record's +8 into `gEwramData + 0x13260` (Iron Golem
0x20000, Zombie Officer 0x400000; section 1's table). Iron Golem's bit is tested in the player's hurt switch
(0x0801B536): for the ordinary hit kinds (not 2 and 3) with the bit set and the Giant Bat's 0x200 clear, the hit sets
the hurt flash (+0x74 = 8) and 30 frames of invincibility (+0x78 = 0x1E) and returns, leaving his state alone.
Zombie Officer's is tested in the air knockback's state routine (`sub_080199A0`, 0x08019A34): airborne, the bit set and
the jump key (`jumpButton`, 0x1339A) newly pressed: vertical speed (+0x4C) and its second acceleration (+0x54) 0, his
state 0, song 0xB9 (his jump's). The survey's readings (section 3: "a jump while hurt heals him", "no flinch") are
replaced by these.

**Aria, measured** (VERIFIED, `o2_hits.py`, the soma-combat lab's image, a fresh New for each run, the castle's
00-00 by arrival 0x8002 and a walk RIGHT into its zombie, which touches him on the 355th frame; jumps begun on frames
348-352 meet it in the air):

| Run | What follows the touch |
|---|---|
| no soul, ground | state 12 for 26 frames (flinch, animation 14), the walk run out 0.5 a frame; next touch 50 frames after the first |
| no soul, air | state 13 (air knockback, animation 17): -1.492, -1.773 px a frame, then the knockback's rule (lane E's, `numbers.h`) |
| Iron Golem, ground | state 0 throughout: the walk's stop (animation 25), 1.25, 1.0 ... 0 px a frame with no key; next touch 30 frames after the first |
| Iron Golem, air | state 0 throughout: no knockback; he goes on rising and falling (the jump cut as A was let go) |
| Zombie Officer, air, A on the 7th frame | state 0 on that frame; vertical speed 0.227, 0.344, 0.477, 0.625, 0.789 px a frame from that frame (his ordinary fall from 0); sideways -1.445 on it, then 0.25 less a frame |
| Zombie Officer, ground, A on the 7th frame | nothing: the flinch runs its 26 frames |
| Zombie Officer, air, A held from the jump | nothing (A not newly pressed) |

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- `souls_yellow_flags()` reads the equipped yellow soul's +8 when its record's routine is the flag routine (the
  symbol `soma_a_yellow_flag_use`); no soul is named in the code, as for the stat souls.
- **Iron Golem** (`soma.c` `soma_set_pose`, hook "Lane O2"): a hurt request (not Fusion's push without damage, not
  while he is the Giant Bat) takes his HP as before, plays the hit's sound, keeps his facing and sets Fusion's
  invincibility timer to 30 (`SOMA_IG_IFRAMES`), and returns: no flinch, no air knockback, a swing goes on. The check:
  the room's sprite held on him touches him again after 30 frames (Aria's 30), his knock counter never set, and in a
  jump no knockback and no knockback speed. **Reading:** Fusion's push without damage (bosses, the knockback cold) is
  not one of Aria's ordinary hits, so it still pushes him.
- **Zombie Officer** (`soma.c`'s knockback, hook "Lane O2"): in the air knockback, A newly pressed ends it: vertical
  speed and second acceleration 0, that frame's knockback slowing, his jump's sound asked for, and A spent for that
  frame (no double jump on it). The check: none's air knockback runs on through the same A; with the soul his knock
  counter is 0 from the press frame and his vertical speed is Aria's five figures exactly (232, 352, 488, 640, 808 in
  1/1024 px); a sound is asked of sound.c on that frame. The jump's song is mostly refused there by Fusion's
  `InitTrack` rule: the touch's own sound (179) still plays on the same group, as for any jump that soon after a hit.
- **Found, not changed (lane E's):** with no soul the station lets the held sprite touch him again after 60 frames,
  not Aria's 50 (VERIFIED by the check's none and Zombie Officer sessions). Fusion stops counting its invincibility
  timer while Samus's pose is `SPOSE_GETTING_HURT` (mf `samus.c`, read: `if (pose != SPOSE_GETTING_HURT && timer)
  timer--`); INFERRED: the station's hurt request leaves that pose set for about 10 frames. `soma-life` asks only
  for "at most 50 at the hit".
- **Taken:** IWRAM 0x030065C0-0x030065C1 (`struct O2` +0 Iron Golem's kept hits, +1 Zombie Officer's recoveries; the
  struct takes lane O2's claim 0x030065C0-0x030065FF, the first half of lane O's round-2 reserve). No OBJ tiles, palette
  row or patch site.
- **Mutations** (`SOMA_FLAGS_MUTATE`), each recorded failing: `ig` (`SOULS_MUT_IG_NONE`; the Iron Golem session: touch
  again after 60, the flinch, the air knockback: 5 problems, `build/mut-flags-ig/`), `zo` (`SOULS_MUT_ZO_NONE`; the
  knockback runs on, vertical speed -424 ... at the press, no sound, no recovery: 4 problems, `build/mut-flags-zo/`).

Not done: Aria's hurt flash (+0x74) is the station's ordinary hit drawing either way (not compared); Zombie Officer
in water (Aria's knockback under water not measured).

## 9. Built (round 4, lane O2): Shadow Knight, his shadow fighting beside him (2026-11-19)

The lead's "add shadow knight" (2026-11-19, round 4) and the 18th Super Missile soul. Code `src/soma/souls.c`
("Shadow Knight"), hooks marked "Lane O2" in `combat.c` (`guard_step`, `sc_draw`, `sc_transfer`, `sc_spear_active`,
the new `sc_blue_box` and `sc_free_gfx_slot`); three symbols (`soma_a_sk_sheet`, `soma_a_sk_palette`,
`soma_a_sk_sprite`); check `soma-souls-sk` (`-mars-demo`); spike `tools/spikes/soma-souls/blue_soul.py` (any blue soul).

**Aria, read** (VERIFIED, `SkillShadowKnightUse` 0x0802F548 and the helpers it calls): its record (blue 13: +4 = 5,
+5 = 2) makes it a toggled soul as Buer: R calls it, R again deletes it at once (`sub_0802DE5C`). Called (state 0) it
loads its sheet, colours and sprite, plays its animation 1, sets the guardians' base `gEwramData + 0x131C2` to 0x23 and
their re-hit wait (`sub_08042A54(2, 0x3C)`: 60 frames), song 0x1A6; state 1 grows its scale (+0x28 by 0x1000, +0x2C by
0x800 a frame, to 0x10000) for 32 frames (+0x0D); state 2 waits until his weapon's attack entity exists
(`gEwramData + 0x1311C`), then state 3 plays animation 0 to its end and goes back to 2 with animation 1 from its start.
Each frame it takes his place (`+0x42`, `+0x46`: his whole pixel and his feet) and his flip, inverted (its pictures face
left). Its hit box is its sprite frame's own (`sub_0802E1D0`: frame +8, set when the frame changes); its hits take
Aria's guardian worth `base + (base >> 3) x (INT >> 1)` (`code_080211F0.c:327`), which is `combat.c blue_worth`.

**Aria, measured** (VERIFIED, `blue_soul.py 13`, two runs in the castle's 00-00 facing left; `build/soma-combat/blue-13*`):
the knight from the R frame, at his whole pixel (172.0 for his 172.25) and feet; MP 80 to 79 on the 12th frame, then
every 12 (Aria's MP return adding one now and then); scale and matrix 0 as read (on frame f of the growth the matrix
is `0x1000000 / (0x1000 f)` across, `0x1000000 / (0x800 f)` down: 4096, 8192; 2048, 4096; 1365, 2730 ...); state 2 from
frame 32; animation 1: frame 0 for 26 frames, then 13, 14, 15, 16 (27 frames), 15, 14, 13, a loop of 79; B at frame 46:
state 3 on that frame, animation 0 (0 x 3, 1 x 4, 2 x 4, 3 x 7, 4, 5, 6, 7, 8, 7, 8, 7 x 6, 8 x 9, 9 x 5, 10 x 4,
11 x 4: 53 frames), state 2 again on frame 99; its box (x, y, w, h about its place, facing left) on frames 4 (`[-32, -40, 32, 8]`: 0 to 32 px in front, 32
to 40 up), 6 (`[-48, -40, 40, 16]`), 7 and 8 (`[-56, -40, 40, 16]`: 16 to 56 px in front, 24 to 40 up), off on 5 and
from 9; `0x131C2` = 35, `0x131C4` = 1 while it is out. An UP+B
throw (the Winged Skeleton) did not make it attack. Its OAM entries come after his body's (behind him); opaque (OBJ
mode 0), affine only while growing (matrix 0, not double size). **On every unscaled frame of both runs (173) its OAM
entries are exactly its sprite frame's parts (the frame before's) about his whole pixel and feet.** Its tiles are a
16-tile-wide sheet of 4 rows at 0x081DF160 (after a 4-byte header), its colours at 0x0820B5C0, both found by the spike
from VRAM. While growing, Aria's parts are placed by IWRAM code (`sub_0803AC40` calls through 0x03004560) that was not
read: the measured places fit no simple scaling about his feet (1 to 4 px off any rule tried).

**On the station** (VERIFIED by the check, vanilla and mars-demo, unless said):

- `guard_step` takes R, the MP (1 every 12 frames, as Buer's: MP fell on frames 11, 23, 35, 47 and 59 of the check) and
  the end (at once, as Aria's delete); while it is out `souls_sk_step` runs its states and animations exactly as
  above (states and frames compared frame by frame with animations 1 and 0 read from the image), takes his whole pixel,
  feet and facing each frame, and puts the frame's box (mirrored when he faces right) to the sprites through
  `sc_blue_box` (`blue_touch`: base 35, Aria's guardian worth, a sprite once every 61 frames, as Buer's wait of 24 hits
  every 25). The check: the room's sprite held 40 px in front of him and 32 px up takes one guardian hit in an attack,
  of `(35 + 4 x (INT >> 1) + carried) / 10` (5 with INT 11). It attacks when `sc_swing_clock()` runs (a weapon's swing,
  not a throw, as in Aria), from the press frame.
- **Super Missile Gerons:** `blue_touch` gives every blue soul's hit `WEAK_ANY`, which holds the super missile's
  weakness, so the knight hurts them (INFERRED from the code; not run on a Geron).
- **Its pictures:** the room's highest free sprite graphics slot (`sc_free_gfx_slot`, the LEVEL UP sign's
  `lv_free_slot`; slot 7 in Sector 1 room 21 on both bases), chosen when it is called and again at each room change:
  the frame's parts copied there in the VBlank when the frame changes (a 32-tall part as two 32 x 16 halves; 16-tall
  pieces from column 0, 8-tall from column 31 down), its 16 colours into the slot's row (8 + slot) every frame it shows.
  The check compares, frames 34-59, its hardware OAM entries with the parts of the frame before (halves split the same
  way) about his whole pixel and feet, every tile with the sheet's cell and the row with Aria's colours. Drawn behind
  his souls (the end of `sc_draw`); facing right, each part mirrored as Aria mirrors it (INFERRED: Aria measured
  facing left only). No slot free (17 of 130 sets reach slot 7; then a lower free one): it fights undrawn
  (ASSUMED rare; not met). While the LEVEL UP sign or a broken canister holds its slot it is not drawn, and its tiles
  are copied again after.
- **Growing:** its parts affine with OAM matrix 25 (the Giant Ghost's; one blue soul at a time), Aria's matrix exactly
  (the check: frames 1-31); each part's middle scaled about his feet. Its places then differ from Aria's by up to about
  4 px (the IWRAM placement above, not read): a picture difference for 32 frames only.
- `sc_spear_active` no longer counts the knight, so OBJ row 2 is not borrowed while it is out (it has its own row).
- **Taken:** IWRAM 0x030065C2-0x030065D5 (`struct Sk` in `struct O2`); OBJ tiles: the free sprite slot's 64 (0x3C0-0x3FF
  for slot 7) and its palette row while it is drawn; OAM matrix 25 while it grows. No patch site.
- **Mutations** (`SOMA_SK_MUTATE`), each recorded failing: `none` (`SOULS_MUT_SK_NONE`: R calls nothing; 12 problems,
  `build/mut-sk-none/`), `idle` (`SOULS_MUT_SK_IDLE`: it never attacks; 4, `build/mut-sk-idle/`), `back`
  (`SOULS_MUT_SK_BACK`: its box behind him; no hit, 2, `build/mut-sk-back/`).

Not built: its song as it comes (Aria's 0x1A6: `sound.c` is lane E's; a one-line `soma_snd_menu(0x1A6)` would play it,
not measured for its frame); blocks (Aria's knight breaks no walls that were seen; the station's blocks are left to his
sword); its hits on bosses beyond `blue_touch`'s boss scale.

## 10. Built (round 4, lane O2): the dive kick, and its rebound off enemies (2026-11-19)

The lead (2026-11-19): "We haven't seen dive-kick yet. Let's have it be a random soul in the pool. It's a + down in
midair should override the midair slide we implemented (the player can turn divekick off if they need to use it). We'll
have to make sure Soma can divekick off enemies the same way he does in Aria." Code `src/soma/souls.c` ("The dive
kick"), hooks marked "Lane O2" in `soma.c` (the air input chain, the kick's frames, the fall cap, the frame's end, the
jump cut), `soma_gfx.c` (its animations) and `combat.c` (`sc_kick_box`); check `soma-souls-dk` (`-mars-demo`); spike
`tools/spikes/soma-souls/dive_kick.py`.

**In the pool:** Kicker Skeleton (ability soul 3) is already one soul of the Soma mode's pool (Sector 4 room 15's
canister, `m8-soma-pickups.md`); a randomized seed places it as any soul. Nothing changed there (lane P's). It can be
switched off on his menu's ABILITY page as the other ability souls (VERIFIED, read: `amenu.c` toggles any owned ability
bit, `hero.c` reads bits 0-4 into `S.abil`, bit 3 among them).

**Aria, read** (VERIFIED: `sub_08017D90` the start, `sub_08018020` the motion, `sub_08017F94` the hit,
`sub_08021530` the damage): ability soul 3 owned and on (`sub_08032AB8(3)`), airborne, his flags `& 0x800004 == 4`, DOWN
held and the jump key newly pressed: state 7, attack kind 2 (+0x70), vertical speed 0x4E000 and second acceleration
0x2000; LEFT or RIGHT held: 4 px a frame that way and he faces it, else his sideways speed slides to 0 by 0.25 a frame;
animation 38 when that speed is over 1 px a frame, else 39. A hit (flags 0x80000): flags `|= 8`, `&= ~5`, vertical
speed -3.5, second acceleration -0.125, song 0xB9, state 0. Kind 2's damage is STR x 8 / 16 (the table at 0x080E1320).
**Flag bit 2 is set by the double jump** (`sub_080190E0`, which also gives -4.125) and by Zombie Officer's recovery
(section 8) only, among the sites found.

**Aria, measured** (VERIFIED, `dive_kick.py`, the castle's 00-00 and 00-03, Kicker owned and on): DOWN+A after a
plain jump, rising (A held through) or falling (A pressed again), with or without a direction: **no kick**. After a
double jump (Malphas owned too): state 7 on the press frame; vertical speed 5.102, 5.266, 5.430, 5.594 ... px a frame
(+0.164: his ordinary fall's gravity from 4.875 with the second acceleration 0.125), measured to 6.578 with no cap;
no direction: sideways 0, animation 39, box `[-6, -4, 12, 16]` about his feet; RIGHT held: 4.0, animation 38, box
`[6, -8, 20, 16]`. Landing: state 4, animation 19 for 28 frames, then 10 for 6 (state 0), the sideways speed slowing
0.1875 a frame (4.0 to 3.812 on the landing frame): the knockback's landing. Kicked into a zombie of 00-03 (two of three
timings): the flag on frame N; on N + 1 he still moved down by the kick's speed, then state 0, vertical speed -3.273
(-3.5 and that frame's gravity), then -3.047, -2.820, -2.594 ... with A let go (no jump cut: flag bit 3), animation 11,
his air walk 1.5 from N + 2 with RIGHT held; his HP unchanged.

**The rule, decided by the lead** (`00-lead-directives.md`, 2026-11-19, "Only after double jump"): Aria's. The kick
comes only after a double jump or Zombie Officer's recovery in this flight; before it DOWN+A stays the air slide (in
the Soma mode, where the slide is built). See the rule's piece below; the first build had any DOWN+A in the air kick,
which is now only the mutation `anyair`.

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- `souls_dk_try` (in the air input chain, before the air slide and the double jump): Kicker switched on, not already
  kicking, and the kick allowed (`struct Dk` +0xB, Aria's flag bit 2: soma.c sets it at the double jump and at Zombie
  Officer's recovery and clears it on landing and at the Hippogryph, Aria's mask 0xFFEFFBFB; the rebound clears it, as
  Aria's flags & ~5): the kick's speeds as Aria's, `S.move` 0. The check (now on an image with the Soma mode built, so
  that the air slide is there; Skeleton Blaze, Malphas and Kicker owned): a plain jump's DOWN+A slides (no kick); a
  double jump's DOWN+A kicks; with Kicker off, a double jump's DOWN+A slides. The station's own fall rule then gives Aria's speeds exactly (the
  check: 5224, 5392, 5560, 5728 in 1/1024 px from the press frame). While it kicks: no air control, no swing, jump or
  back-dash (A, B and L are spent), the sideways speed kept or (no direction) sliding to 0, and the fall cap raised from
  6 to 8 px a frame (`DK_VMAX`, ASSUMED: Aria showed no cap to 6.578; 8 keeps the floor test's step bounded).
- `souls_dk_after` (each frame's end): landing: the knockback's landing count (34: animations 19 and 10) with its own
  kind (5) so that no invincibility is held for it, the sideways speed slowing 0.1875; else its box (Aria's two, by its
  speed, mirrored by his facing) through `sc_kick_box`: every sprite a weapon of Samus's hurts (as the blue souls,
  `WEAK_ANY`), kind 2's worth (STR x 8 / 16 with the yellow soul's STR) through the unit's scale, each sprite once a
  kick; a sprite met (hurt or not) is the rebound at the end of the next frame: -3.5 with that frame's gravity, second
  acceleration -0.125, his jump's sound, the kick over, and no jump cut until he lands (`air_ctl` skipped). The check:
  the room's sprite put under him: met on the press frame, then -3352, -3120 (Aria's), animation 11, the air walk
  -1536 from the next frame, the sprite's loss kind 2's figure, his HP unchanged.
- A hit, a ride, a ladder or the bat end the kick.
- **Blocks:** the kick breaks none (the old design note `port-soma-combat.md` 2 had it as a bomb against blocks; no
  rule of the lead's yet: a logic choice for him).
- **Taken:** IWRAM 0x030065D8-0x030065E3 (`struct Dk` in `struct O2`: the sprites met, kicking, the rebound due, no
  direction at its start, kicks, rebounds, landings, after a rebound). No OBJ tiles (his own animations 38, 39), no patch
  site.
- **Mutations** (`SOMA_DK_MUTATE`), each recorded failing: `none` (`SOULS_MUT_DK_NONE`: no kick; 5 problems,
  `build/mut-dk-none/`), `nobounce` (`SOULS_MUT_DK_NO_BOUNCE`: it kicks on through; 5, `build/mut-dk-nobounce/`),
  `anyair` (`SOULS_MUT_DK_ANY_AIR`: any DOWN+A in the air kicks, the first build's rule: the plain jump's DOWN+A kicks
  instead of sliding; 7, `build/mut-dk-anyair/`).
- After a rebound he rises with animation 11 as in Aria.

- **The rebound gives the double jump back** (the lead, 2026-11-19: "The bounce does refresh the jump and the kick";
  VERIFIED in Aria with `dive_kick.py`, a kick off the zombie of 00-03 and then: A four frames after the rebound is a
  double jump, -3.898, -3.672, -3.445 ..., animation 20; DOWN+A there instead is the double jump too, not a kick, since
  the rebound clears flag bit 2; DOWN+A after that double jump kicks again, 5.102 ...). The station: the rebound clears
  `S.djUsed` (and the kick's allowance, as Aria's); the check: A on the 5th frame after the rebound gives the double
  jump's speed (-3992, then -3760, -3528: Aria's), animation 20, and DOWN+A after it kicks again. Mutation `norefresh`
  (`SOULS_MUT_DK_NO_REFRESH`: the double jump stays spent) fails it (3 problems, `build/mut-dk-norefresh/`). The drawing
  exception of the first build (no animation 20 after a rebound) is gone: with the double jump given back, 20 shows only
  after a new double jump, as in Aria.

Not measured: Aria's kick from a long drop (its cap), the kick under water.

## 11. Built (round 4, lane O2): Arc Demon, Giant Worm, Wooden Golem and Basilisk; what remains (2026-11-19)

Four yellow souls whose work is a figure the station already has (HP, MP, ATK, DEF). Code `src/soma/souls.c` ("Kind
4"), hooks marked "Lane O2" in `life.c` (`soma_take_damage`: the hit's cost) and `combat.c` (`sc_mp_regen`, once a
frame); Basilisk inside souls.c's own `souls_swing_atk` and `souls_def`; three symbols; check `soma-souls-yellow`
(`-mars-demo`).

**Aria, read and measured** (VERIFIED; `o2_hits.py` with `--mp 20`, the zombie of 00-03, 300 frames after its touch):

| Soul | Aria's rule (read) | Measured |
|---|---|---|
| Arc Demon | the flag routine's bit 0x80000: `sub_08022028(damage x 2)` in the hurt routine (`code_080211F0.c` 440) | a touch of 7: MP 22 to 36; the next 37 to 51 |
| Wooden Golem | `SkillWoodenGolemUse` 0x080322E8: its entity's +0x0D counts frames, 1 MP each 32nd | MP every 32 frames beside Aria's own 1 every 64 (none: every 64 only) |
| Giant Worm | `SkillGiantWormUse` 0x080320D8: HP under the maximum, sideways speed 0, no flag 0x360: +0x0D counts (kept between), 5 HP (`sub_08021FEC`, capped) on the 61st | 306 to 311 on the 61st counted frame, then every 61 frames to 320 |
| Basilisk | `SkillBasiliskUse` 0x08032154: DEF + DEF / 4, ATK - ATK / 2 after his figures | ATK 15 to 8, DEF 11 to 13 (section 4) |

**On the station** (VERIFIED by the check, five sessions, vanilla and mars-demo; Aria's ATK and DEF with the soul read
in the castle in each session before leaving): Arc Demon gives 2 x the hit's HP cost as MP, up to his maximum (a touch
of 50: +58 to 80); Wooden Golem 1 MP every 32 frames of his beside the ordinary 1 every 64 (130 frames: 6 against 2;
its counter starts when the soul changes, as Aria's entity is made anew); Giant Worm 5 HP on the 61st frame he stands
hurt with speed 0, not swinging and not the bat, then every 61 (frames 60, 121, 182 of the check); Basilisk's swing ATK
8 (Aria's 8) and a touch's cost the area's rule for Aria's DEF 13 (48 against 50). Every other session: nothing of
these. **Mutation** `none` (`SOULS_MUT_Y4_NONE`): 6 problems, recorded in `build/mut-y4-none/`.
**Taken:** IWRAM 0x030065E4-0x030065E8 (`struct O2` +0x24: which of the two the yellow soul is, then Wooden Golem's
count, Giant Worm's, the soul they count for, gifts). No tiles, rows or patch sites.

### 11.1 What remains of lane O2's souls (none chosen for the lead)

- **Yellow, read but not built:** Lubicant and Headhunter were built after this (section 13). The flag souls Succubus (bit 0x10000, tested in every red soul's routine), Flesh Golem (0x100000),
  Dead Warrior (0x800000), Peeping Eye (0x1000000, `Object08Update`, `Object09Update`: breakable walls) and Erinys
  (0x2000000) were not read beyond finding their bits.
- **Yellow with nothing to act on** (section 2's kind N): Tsuchinoko, Mimic, Zombie, Poison Worm, Ectoplasm, Gargoyle;
  equipped, their bits are read by no station code (INFERRED: `souls_yellow_flags` callers test only Iron Golem's,
  Zombie Officer's and Arc Demon's).
- **Blue, not built** (17): Witch, Final Guard, Great Armor, Bone Pillar, Cagnazzo, Big Golem, Creaking Skull, Medusa
  Head, Persephone, Alura Une, Devil, Manticore, Curly, Sky Fish, Imp, Alastor, Death. `tools/spikes/soma-souls/
  blue_soul.py INDEX` measures any of them in the castle as it measured Shadow Knight; the knight's drawing in a free
  sprite slot (section 9) is the pattern for the companions.
- **Ability souls:** all six now work on the station (the dive kick, section 10, was the last).

## 12. Lane O2's frame time, and the knight's RAM corrected (2026-11-19)

The whole suite after section 11 (VERIFIED, `make test JOBS=10`): `soma-swing` and `soma-swing-mars-demo` failed besides
the known `soma-weapon-gfx-mars-demo`. Both swing checks lost one frame at an air swing's first frames (weapons 34
and 27, "A+B": the jump and the swing on the same frame): the station's rows were exactly the passing run's, one frame
late, and the landing two frames early against Aria's. Bisected in a worktree of the base (VERIFIED): `soma-swing`
passed at 10d44e6 and at 7911763 and failed from 324b57f (the dive kick); within it, removing the kick's one test in
soma.c's horizontal chain made it pass with everything else in. The hooks are logically neutral without a kick: that
frame is within a few cycles of Fusion's frame on this branch's base (`m8-soma-engine-r3.md` 2.3; lane I's notes:
68b45fc, merged on the integration branch, gives about 25,000 cycles back there), and a handful of instructions tipped
it. Given back (all VERIFIED by the two checks passing again, and by the lane's checks):

- soma.c reads the kick's flags as bytes (`DK_ON`, `DK_BOUNCED`; one halfword for both at the frame's end), never by
  a call; the frame-end call only while one is set or the kick's landing counts.
- `guard_step` calls `souls_sk_off` only while the knight's state is set (it ran on every frame with no toggled blue
  soul); `sc_transfer` tests the knight's "drawn" byte before calling.
- The Wooden Golem and Giant Worm kind is decided in `sc_resolve` (an arrival, his menu) and `sc_mp_regen` tests one
  byte; Basilisk's record is read only when a yellow soul is equipped.
- **Corrected:** the knight's last two bytes (`struct Sk` +0x12, +0x13: 0x030065D4-0x030065D5) overlapped the yellow
  counts of section 11 as first placed; those moved to 0x030065E4-0x030065E8 (section 11 and `m3-heroes.md` 6 now say
  so). `struct Dk`'s "after a rebound" byte moved to +5 (next to "kicking") and "rebound due" to +0xA.

**For the integration:** any further per-frame work on Soma's update may tip these two checks again on a branch without
68b45fc; on the integration branch the margin is larger. INFERRED, not run here: lane O2's branch merged with the
integration's.

## 13. Built (round 4, lane O2): Lubicant and Headhunter; the yellow figures kept in bytes (2026-11-19)

Continued after the lead's "fix that then continue" (2026-11-19). Code `src/soma/souls.c` (`souls_bal`, the new
`souls_swing_atk` and `souls_def`), one hook marked "Lane O2" at the end of `combat.c` `sc_bal` (it replaces the one in
`sc_resolve` of section 11); spike `tools/spikes/soma-souls/yellow_scaled.py`; check `soma-souls-yellow` (two more
sessions).

**Aria, read** (VERIFIED): `SkillLubicantUse` 0x08032360: with m = (max HP - HP) << 8 and f = max HP << 8, STR += STR x
m / f, CON += (CON x m / f) >> 3, INT += INT x m / f, then ATK and DEF recomputed (`sub_08021C44`: ATK = STR +
equipment, DEF = CON / 2 + equipment). `SkillHeadhunterUse` 0x080323DC: n = min(totalNbrSoulsCollected >> 4, 32); STR,
CON and INT + n + 1; then the same recompute.

**Aria, measured** (VERIFIED, `yellow_scaled.py`, a new Soma: STR 10, CON 12, INT 11, ATK 15, DEF 11, max HP 320):

| Soul | Set | ATK | DEF | STR | CON | INT |
|---|---|---|---|---|---|---|
| Lubicant | HP 320, 240, 160, 80, 1 | 15, 17, 20, 22, 24 | 11 | 10, 12, 15, 17, 19 | 12, 12, 12, 13, 13 | 11, 13, 16, 19, 21 |
| Headhunter | souls 0, 15, 16, 48, 511, 512, 600 | 16, 16, 17, 19, 47, 48, 48 | 11, 11, 12, 13, 27, 27, 27 | 11, 11, 12, 14, 42, 43, 43 | 13, 13, 14, 16, 44, 45, 45 | 12, 12, 13, 15, 43, 44, 44 |
| none | HP 320, 160, 1 | 15 | 11 | 10 | 12 | 11 |

**On the station** (VERIFIED by the check, vanilla and mars-demo; Aria's own ATK and DEF with the soul read in the castle
in each session): `sc_bal` (an arrival, his menu, a level) hands `souls_bal` his CON with what he wears and his
record's souls collected, and the yellow soul's kind and stat amounts are kept in bytes; the swing's ATK and his DEF
read only those (and his HP, for Lubicant). Lubicant at HP 160 of 320: swing ATK 20 (Aria's 20), a touch's cost by
Aria's DEF 11; Headhunter with 48 souls: ATK 19, DEF 13 (Aria's), the touch costing 48 against none's 50. The stat
souls, Basilisk and the others are unchanged (`soma-souls-stats` and the earlier sessions pass). **Mutation** `lub`
(`SOULS_MUT_Y5_NONE`): 3 problems, `build/mut-y5-lub/`; `none` still fails (6).

**Not built:** their INT (the station's thrown and blue souls' worth reads his INT from what he wears only, as for the
INT stat souls, section 4); Headhunter's count while he plays (read when `sc_bal` runs: a canister taken on the
station counts from his next arrival or menu, INFERRED from where the record is read). **Taken:** IWRAM
0x030065E9-0x030065EB and 0x030065EE-0x030065F1 (`struct O2` +0x29 kind and stat amounts, +0x2E u16 CON, +0x30 u16
souls). The swing's first frame now reads no soul record at all (section 12's margin).
