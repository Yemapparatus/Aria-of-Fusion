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
  both built, `m8-soma-mode.md` 61. **Decided for the web** (the lead, 2026-11-20, "Damage only, as Aria", recorded in
  `00-lead-directives.md` by the top session): its damage and its picture, no freeze; built so (14.5).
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
  there; lane E's rule, not changed here: on the station the refused UP+B swings). **Corrected in round 5** (lane E,
  `m8-soma-engine-r5.md` 3.2): measured again, the same spike and command show the swing (animation 4, state 1, the
  weapon's entity) from frame 30, and so do the Merman, Mandragora, the Skeleton and the Axe Armor at their limits in
  a new spike; the station's swing is Aria's.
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

## 7. Round 4 (2026-11-19): the other red souls

Lane O of round 4 (`m8-orchestration.md` 12; the lead, 2026-11-19: "continue building souls", "We need the rest of
them built first"). The red souls in the order the seed places them (`seeds/soma-pickups.json`: canister 2 now holds
the Axe Armor, the Skull Archer and the Killer Fish). Code `src/soma/reds.c`, handed its kinds (from 0x14) by six hooks
in `souls.c` marked "round 4"; check `soma-reds` (`tools/emu_checks/soma_reds.py`, and `-mars-demo`); spikes
`tools/spikes/soma-souls/red_soul.py` (any red soul in the castle, frame by frame, as in round 3) and `sprite_dump.py`
(a soul graphics entry's sprite frames and animations, offsets and sizes only). Lane O2 builds the blue, yellow and
ability souls the same round (its own sections from 8 on).

### 7.1 How

- **Measured in Aria first** (VERIFIED by `red_soul.py`, the soma-combat lab's image, New as Soma, the room of arrival
  0x8001, thrown left), and read in `ref/cvaos` (routine and its helpers), as rounds 2 and 3 did. Outputs in
  `build/soma-combat/red-<name>/`.
- **Pictures from Aria's own sprite data** where a soul draws its entity's animation (`reds.c` `frame_put`): each frame's
  parts (offset, sheet place, size, flips) read from the image through the soul graphics table, mirrored when thrown
  left as Aria mirrors them, cut into pieces of at most 32 x 16 (the souls' tiles are two rows tall), and each piece's
  cell copied into the red souls' time-shared tiles (0x80-0x9C, 0xA0-0xBC) at the VBlank by the same plan the draw
  used (one cell drawn twice shares its tiles).
- **Margins** (Aria's `sub_0806D128(e, i)` reads pair i of the table at 0x08118D08, read): 0: 8 px, 1: 16, 2: 24,
  3: 32, 4: 48, 6: 64 (the bone's and the axe's 48, the Merman's 32, the arrow's 24).
- **Walls:** each soul's flight is read for a test of the room's clipdata; "passes walls" below means Aria's routine
  makes none (a fact about Aria's routine; the lead's logical Wave Beam is his own list of twelve, section 7.4).
- **Boxes as Aria's** (cvaos `sub_080415A8`, read): an entity's box (x, y, w, h from its routine or its sprite frame's
  +8) is x + bx .. x + bx + w - 1 about its whole pixel, and x - bx - w + 1 .. x - bx when its facing bit (+0x58 bit 6)
  is set; the same vertically with bit 7 (upside down). `reds.c` `aria_box` puts exactly that to the station's sprites
  (Aria's pixel p as Fusion sub-pixels 4p .. 4p + 3). (Rounds 2 and 3 used boxes about the soul's middle, one pixel
  wider; they are unchanged.)

### 7.2 Axe Armor (built)

Aria (`SkillAxeArmorUse` 0x08024274 and its copies `sub_080240A0`, read; `red_soul.py "Axe Armor"`, VERIFIED): cost 22,
3 at once, multiplier 60. An axe at his whole pixel, 26 px above his feet, flying forward at 3.25 px a frame and slowed
by 1/16 px a frame per frame (x += v, then v += a while above 8 px a frame back), so it turns about 86 px out (frame
52) and comes back past him: measured at -3.25, -6.4375, -9.5625, -12.625, -15.625 px on frames 0-4, -86.0625 to
-85.75 on 50-55, 0 on 104, +43.875 on 116, all Aria's arithmetic exactly. It turns 1/32 of a turn a frame (its angle
+0x2A << 11, counted by its facing), unflipped, Aria's matrix (cos, sin, -sin, cos) measured on frames 1-7. Its 20 x 20
box is centred (`sub_08042884(e, 0x1414F6F6)`); nothing tests walls (passes walls); it goes the frame after it is
48 px off the screen. Picture: soul graphics entry 0's sprite frame 6 (the 32 x 32 cell at sheet column 8; Aria's
tiles in VRAM are those, VERIFIED), one affine 32 x 32 entry; and two copies (`sub_080240A0`), OAM mode
semi-transparent, at the axe's whole-pixel place 3 and 6 frames before and turned as it was (age - 2) and (age - 5)
frames in (the copies' angle starts one step ahead). Its sound 0xE3 (read).

On the station (`reds.c`, VERIFIED by `soma-reds` A on both bases): its place every frame is Aria's arithmetic in the
station's units (exact), with 26 px up; it breaks a missile block at its middle; its box is Aria's (its facing bit is
never set: x - 10 .. x + 9 either way, INFERRED from the throw left, measured 0); it goes through `sc_red_hits` (one hit a
sprite a throw, ASSUMED as for the other red souls: in Aria it may meet an enemy again on its way back once Aria's wait
has run out; lane E's E15 measures that wait); it goes the frame after it is 48 px off the screen. Each of its pictures
is two 32 x 16 halves, affine and double size, with one matrix, centred where that half of the turned 32 x 32 lies (as
combat.c's growing ghost): the middle of the two halves is Aria's centre to within 1 px and the matrices are Aria's
measured ones (VERIFIED, frames 1-12 and 50-56). **Fusion shows a semi-transparent sprite opaque** (Sector 1 room 21:
BLDCNT 0x3F40, BLDALPHA 16/0, VERIFIED), so the station draws each copy on every other frame by turns (the first on even
ages, the second on odd), still marked semi-transparent for a room that blends: **a Reading for the lead** (drawn every
frame they were three solid axes). Matrices 26-31 by angle, the axes first; with three axes out a copy may find none and
is not drawn that frame (INFERRED: up to nine angles, six matrices). Not built: its sound.

### 7.3 Skull Archer (built)

Aria (`SkillSkullArcherUse` 0x08028D68, its arrow `sub_08028BC4`, read; `red_soul.py "Skull Archer"`, VERIFIED): cost 8,
4 at once, multiplier 80. An archer made 12 px behind his whole pixel and 24 px above his feet, where it stays, playing
animation 0 of soul graphics entry 18 (18 entries, 64 frames: its life; Aria deletes it when the animation ends). When
the animation reaches its entry 14 (`+0x6E == 14`, frame 53) it looses an arrow from its place: 6 px a frame forward,
moved on the frame it is made, through walls (`sub_0806D3D8` adds speed and acceleration and moves: no clipdata test,
read), its box 2 x 2 at 8 px before it (`0x0202FF08`), its picture the sprite's frame 1 (16 x 8, 10 px behind and 5 px
above its place thrown left). The first enemy it meets stops it (its `+0x20`): it stays 16 frames more and goes on the
17th. Off the screen by more than 24 px it is deleted at once (measured: at -20 on frame 86, gone on 87). Its sounds:
0xC8 at the arrow (read).

On the station (`reds.c`, VERIFIED by `soma-reds` R on both bases): the archer at his whole pixel 12 px behind and 24 px
up, fixed, from the press frame to frame 63; hardware OAM on frames 1-70 is exactly the sprite data's frames of
animation 0 (and the arrow's frame 1) read from the image and mirrored, which equals Aria's measured OAM on frames 1, 3,
6, 8, 10, 12, 23, 37, 53 and 54; the arrow from frame 53 at the archer's place moved 6 px, 6 px a frame; a sprite 64 px
before him is hit once, on the frame the arrow's box first meets its box, and the arrow stays there 16 frames and goes on
the 17th; a missile block on its path breaks on the frame its box reaches the cell; the tiles hold their cells of entry
18 and row 2 its colours. The arrow's box is Aria's (x - 9 .. x - 8 thrown left, x + 8 .. x + 9 right; the check's
first meeting and the block's frame are computed by that rule). The slot (one for the archer and its arrow) counts once against "4 at once" (in Aria the archer
and the arrow are two entities, both counted while both exist: frames 53-63 of each throw; a difference only for a
fourth throw in those frames, INFERRED). The stopped arrow meets nothing more (in Aria its box stays live while it
waits, ASSUMED harmless: Aria's per-enemy wait outlasts 16 frames for the enemy it hit). Not built: its sounds.

Mutations of `soma-reds` (each recorded failing in `build/mut-reds-<name>/`, VERIFIED): `none` (`REDS_MUT_NONE`, 20
problems), `noblocks`, `straight` (the axe never slows), `flat` (not turned), `ghosts` (both copies every frame),
`arrowon` (the arrow flies on through what it meets).

### 7.5 Killer Fish (built, out of water)

Aria (`SkillKillerFishUse` 0x08027C58, read; `red_soul.py "Killer Fish"`, VERIFIED): cost 16, 3 at once, multiplier
180. A fish made 20 px in front of his whole pixel and 12 px above his feet (`sub_08031EA4(e, him, 20, -12)`), facing
against him (its sprite, soul graphics entry 11, faces left: shown unflipped when he faces left), its box 48 x 32 about
it (0x2030F0E8) live from the throw. It plays animation 1 (24 frames) where it was made; at its end it asks whether it
is in water (`sub_08001F3C` at its place and 16 px above, read). Out of water: it leaps: speed (-+1.25, -3.5),
gravity 0.125 (each frame v += a, capped at 8, then the move: `sub_0806D3D8`), upside down (+0x58 bit 7), playing
animation 0 and shown only on even frames of the leap, leaving water drops every fourth frame (`sub_08045CEC`, Aria's
common particle sheet); measured at (-20, -12) to frame 24, (-23.75, -21.75) on 27, (-46.25, -56.625) on 45, (-65,
-54.75) on 60, (-117.5, 100.125) on 102, all Aria's arithmetic. It goes the frame after it is 48 px off the screen. In
water it swims instead: toward the nearest enemy of Aria's four tracked ones (its vertical speed 1/128 of the height to
it, its acceleration 1/128 of that), forward at 2.5 px a frame, with a move that tests walls (`sub_08069CF4`: a wall
ends it) and keeps it under the surface (read, not measured). Its sounds 0x19C at the throw, 0x1AD and 0xDB at the leap,
0xDA in water (read).

On the station (`reds.c`, VERIFIED by `soma-reds` F on both bases): made and leaping as above, its places exact on every
frame, its picture the sprite data's frames (animation 1, then animation 0 upside down on even frames of the leap),
equal to Aria's measured OAM on frames 1, 5, 13, 17, 21, 25, 26 and 31; its box Aria's (mirrored when he faces right,
upside down while it leaps); a sprite put on it as it leaps is hit once at once; a missile block at its middle breaks.
**Not built: its swim in water** (built in round 5, 40.32; on the station it leapt everywhere: a Reading for the lead; the swim needs Aria's
measurement in a castle water room and the station's water test), its water drops (Aria's common particle sheet is
not on the station), its sounds. Passes walls while it leaps (no test in `sub_0806D3D8`).

### 7.6 Blue Crow (built)

Aria (the routine at 0x0802C488, which cvaos labels `sub_SkillBlueCrowUse` inside `SkillBaloreUse`'s range, read;
`red_soul.py "Blue Crow"`, VERIFIED): cost 10, 3 at once, multiplier 65. No seeking: a crow (soul graphics entry 31,
animation 2) that flies one loop about him and back in 51 frames. Its count d starts at 50 and falls by one a frame;
its distance r = 60 sin(d x 0x28F / 65536 turn) whole pixels (toward 0: 0 at the start and the end, 60 at the
middle), its angle starts at 0x1000 (he faces right) or 0x7000 (left) and turns -0x147 or +0x147 a frame (once before
its first place); its place is his place (16.16, his fraction kept) plus r (cos, sin) of the angle, 18 px up, each
frame: it follows him. Facing against him (its sprite faces left). Its box is its animation frame's (the frame's +8:
three boxes, measured [-2, -20, 5, 17], [-7, -18, 14, 9], [-4, -14, 8, 20]), mirrored by its facing. On count 0 it goes
the next frame. Measured places (from his exact place) at frames 0, 1, 5, 10, 20, 25, 30, 40, 49, 50 equal that
arithmetic to 1e-5 px. Its sound 0xEE (read).

On the station (`reds.c`, VERIFIED by `soma-reds` C on both bases): its place on every frame within 1/512 px of the
arithmetic from his place (the station keeps 1/1024 px), out from the press frame to frame 50; its picture the
sprite data's frames of animation 2 at its whole pixel (equal to Aria's measured OAM on frames 1, 9 and 13); its box
Aria's from the frame; a sprite put on its path is hit once; missile blocks in its box break. The station's souls
step before his move, so while he moves the crow follows his place of the frame before (Aria's: of the same frame;
INFERRED, not measured). Not built: its sound. Passes walls.

Mutations added to `soma-reds`: `fishstill` (the fish never leaps), `fishsteady` (shown every frame of its leap),
`crowstill` (the crow stays over his head); each recorded failing in `build/mut-reds-<name>/`, and `none` now fails all
four parts (30 problems) (VERIFIED).

### 7.4 The wave-gate rule: any soul through, no weapon; his logical Wave Beam is twelve souls (built)

The lead's first rule of 2026-11-19 ("Disallow weapons to hit wave gates from behind, this behavior should only be
allowed for red souls that phase through walls. We'll add this as a logical equivalent to wave beam") was built first
(52ad9d8: a list of the built red souls that pass walls, `WAVE_SOULS`); the lead then replaced it
(`00-lead-directives.md`, "the souls that are his logical Wave Beam; any soul hits a wave gate", b380b82): "Allow any
soul to hit it, from any angle, just no weapons from through the gate", and named the twelve souls of his logical
Wave Beam.

- **Fusion's gates** (mf `sprites_AI/gate.c`, read): a gate (`PSPRITE_GATE`, solid four blocks tall, ignoring
  projectiles) spawns its switch (`SSPRITE_GATE_SWITCH`, 0x0F) at its own place; the switch's box lies 1.8125-2.3125
  blocks (29-37 px) to one side of the gate, 3-4 blocks up: the left for its roomSlot 1 and 3, the right for 2 and 4
  (`GateSwitchInit`). It has 1 health and is weak to beams and bombs only (`sSecondarySpriteStats`: `WEAKNESS_BEAM_BOMBS`),
  so Samus opens it with her beam from its side and with the Wave Beam through the gate from the other. Killed, it is
  pressed and opens the gate.
- **In play** (`combat.c` `attack_box`, `sc_gate_behind`; `soma.c` `swing_hit`; VERIFIED by `soma-wave` on both
  bases): **any soul** of his meets a gate's switch from either side and any angle, as a beam (every path through
  `attack_box` is a soul's: the red souls, the spear, Mandragora, Cockatrice's beam, the blue souls' touch); **his
  weapons** (`swing_hit`: the swing, a thrown weapon's shot) never meet it while he stands on the gate's far side from
  it (his x against the switch's, which is its gate's). No soul list is left in play.
- **In the logic**, his Wave Beam is exactly these twelve: **Altair, Arachne, Axe Armor, Beam Skeleton, Demon Lord,
  Legion, Lightning Doll, Nightmare, Siren, Tiny Devil, Valkyrie** (red) and **Creaking Skull** (blue). A gate
  approached from its far side asks for one of them, and so does anything else the seed's logic gates on the Wave
  Beam. Walls no longer decide it: the souls of the first list that pass walls but are not named (the Skeleton, the
  Merman, the Skull Archer, the Killer Fish, the Blue Crow, Durga, Cockatrice, the Giant Skeleton) are not his Wave
  Beam. Recorded in the gate table (`m8-soma-mode.md` 4, "Wave gates approached from the far side"), the requirement
  words (`port-hero-gates.md` 4, `wave_gate`) and the boundary facts' word (`make_facts.py` `SOMA_OF["wave"]`; no end
  of the facts asks for the Wave Beam, so `crossings/boundary-facts.json` is unchanged, VERIFIED by reading).
  **Reading (not confirmed by the lead):** a listed soul counts in the logic only once it is built on the station.
  Built today: **Axe Armor** (7.2) and **Siren** (7.8), both this round; none of the twelve was built before round 4
  (VERIFIED: no routine of Altair, Arachne, Beam Skeleton, Demon Lord, Legion, Lightning Doll, Nightmare, Tiny Devil
  or Valkyrie in `souls.c` or `reds.c`, and Creaking Skull nowhere in `src/soma`, nor on lane O2's branch at ee9c1e5).
- **Checks.** `soma-wave` (`tools/emu_checks/soma_wave.py`, and `-mars-demo`; about 20 s): Sector 1 room 21, the room's
  sprite made a gate switch in RAM (its id, secondary, roomSlot 1; Fusion's own `GateSwitchInit` runs on it), its box
  put in his swing's live box: a swing from the switch's side opens it (health 1 to 0); from behind (the gate 40 px on
  his other side) it stays 1; the Axe Armor thrown from behind opens it; the Winged Skeleton's spear thrown from behind
  (a soul not among the twelve, which stops at walls in Aria) opens it. Mutations `behind` (`SOMA_MUT_WAVE_BEHIND`:
  the swing from behind opens it) and `old` (`SOMA_MUT_WAVE_OLD`, the replaced soul test: the spear from behind leaves
  it), each recorded failing in `build/mut-wave-<name>/` (VERIFIED). The logical list: `tools/tests/test_soma_gates.py`
  (the three records list exactly the twelve; mutation `SOMA_GATES_MUTATE=wave13`, a Bat added, fails three tests,
  VERIFIED).
- `tools/spikes/soma-souls/walls.py` still reads which red souls test walls (7.9 uses it): a fact about Aria's
  routines, no longer the logic's rule.
- Not checked in a real gate room (the station's gates: Sector 1 room 14's among them, `m8-soma-mode.md` 53): the
  synthetic switch runs Fusion's own switch code, but its box and place are the check's.

### 7.7 The shared thrower's variants: Zombie Soldier, Rock Armor, Waiter Skeleton, Bomber Armor, Giant Skeleton (built)

The Zombie Soldier is canister 3's (after the Blue Crow); its routine is the Skeleton's thrower
(`Skill_Skeleton_..._BomberArmor_Use` 0x08025784, read whole), so its four other variants come with it (section 3's
proposal). Aria (`red_soul.py` for each, VERIFIED; the variants read from 0x084F12C8 by the check): Rock Armor (byte
14, variant 0: cost 22, 2 at once, multiplier 120), Waiter Skeleton (19, 1: 30, 1, 60), Bomber Armor (47, 2: 80, 2,
420), Giant Skeleton (41, 4: 19, 1, 163), Zombie Soldier (9, 5: 14, 3, 100).

- **The routine, read.** Made 8 px in front of his whole pixel and 26 px up, not moved on the throw's frame; from the
  next, v += a (each capped at 8 px a frame) then the move. Flags (+0x12): 0x80 turning (+0x14 a frame, as the
  Skeleton's bone); 0x01 its animation +0xE, else its frame +0xD; the box 0x1010F8F8 (16 x 16), the frame's (0x200),
  or with 0x60 the blast's 0x2838E2E4 (56 x 40, off until the blast); 0x02 and 0x04 a move that meets the room
  (`sub_0806CAF8`/`sub_0806C828` with the probe table 0x084F1388, or 0x084F139C with 0x400: +0 the side probes, +2 the
  ceiling probe's y, +4 the floor's, +6 the sides' x, +8 their y; a probe in a wall or floor puts it back out by whole
  pixels, its fraction kept, and the floor or ceiling sets its vertical speed 0). With 0x02 a wall stops it across;
  on the floor 0x10 breaks it (gone the next frame) and 0x420 stops it across. With 0x04 a wall turns it back; on
  the floor it goes back up at half the speed it fell with (read before the move) while that was more than 1 px a
  frame, else it stops across. Neither: through walls. 0x60: 80 frames after the throw the blast (its box on, 2
  frames, then 16, gone the frame after: frames 80-100); 0x20 also flashes the screen white twice. 0x400: it rests
  until 200 frames after the throw, shown every other frame for the last 16 (Aria's +0xF blink, read in
  `sub_0803AC40`). Gone the frame after it is 48 px off the screen. The variants: 0 flags 0x12, 1 0x40A, 2 0x23, 4 0x280,
  5 0x44.
- **Measured** (thrown left in 0x8001): every flight Aria's arithmetic from its variant; the boulder breaks on frame
  45; the dish lands on 34 and goes on 201; the bomb lands on 48, blasts on 80, goes on 101; the skull falls through the
  floor and goes on 64; the grenade bounces on 37 (-2.875 to -1.4375 px a frame), stops on 56, blasts on 80, goes on 101.
  Their pictures: entry 0 frame 13 (boulder), entry 1 frame 11 (dish), entry 0 animation 2 (bomb: frames 11 and 12),
  entry 18 frame 0 (skull, 32 x 32 affine), entry 7 frame 3 (grenade); mirrored thrown left. The blast's explosion is
  Aria's common effect sheet (tiles 0x100-0x1AF, rows 6 and 7), and after the blast the soul's own picture shows in
  another palette row until it goes.
- **On the station** (`reds.c` `th_*`, VERIFIED by `soma-reds-thrower` on both bases): the flights exact; the room is
  Fusion's clipdata (its solid bit) at Aria's probe points from the image's tables, with Aria's rules above; in Sector
  1 room 21 the boulder breaks on 45 and the grenade's first bounce is on 37 at -1.4375 px a frame, as in Aria (the
  floors agree there); its later bounces follow the rule by the station's floor; the dish lands and stays to 200 (since
  42.10 it breaks the blocks it rests on 41 frames after landing, the lead's figure from Aria's meetings); the
  bomb's blast states are Aria's frame by frame; the skull's matrix equals Aria's measured on frames 1-5 (two 32 x 16
  halves of matrix 31 - slot, centred within 1 px). Their boxes are Aria's (mirrored by facing); the blast's box breaks
  missile blocks in it (the floor's too: the check puts them back between throws). **Not built:** the blast's
  explosion and white flashes (Aria's common effect sheet is not on the station; a Reading for the lead: Fusion's own
  explosion could stand in), the soul's palette after the blast, the dish's and bomb's particles, their sounds, slopes
  (Aria's move asks about them only with flags the thrower does not pass). Bomber Armor's blast is its 56 x 40 box as a
  red soul (a missile, and a Super Missile Geron soul: 59); since decided: it also breaks the screen's Power Bomb
  blocks (7.10). Mutations `none`, `bounce` (`REDS_MUT_TH_NO_BOUNCE`), `flat` (`REDS_MUT_TH_FLAT`), each
  recorded failing in `build/mut-reds-th-<name>/` (VERIFIED).

### 7.8 Siren and Durga (built)

Canister 4 holds the Ghost and the Siren, canister 5 the Tiny Devil and Durga. The Siren and Durga fly straight
from his hand; the Ghost's spirits and the Tiny Devil's blades seek enemies (section 7.9, not built yet).

- **Siren** (`SkillSirenUse` 0x08026368, read; `red_soul.py "Siren"`, VERIFIED): cost 10, 8 at once, multiplier 60. A
  note 8 px in front of his whole pixel and 26 px up, moving from the throw's frame: 1 px a frame forward, and a
  vertical speed that is the sine of its angle (`+0x24`), the angle starting by chance (`RandomNumberGenerator`) and
  turning 0x400 a frame (a wave every 64 frames, at most 1 px a frame up or down); its 8 x 8 box (0x0808FCFC) never
  mirrored (its facing bit cleared); its picture soul graphics entry 0's frame 2 or 3, also by chance; 16 px off the
  screen (`sub_0806D128(e, 1)`) it goes the next frame. Through walls (no test). Its sounds by chance (0x084F13A6,
  read). Measured: its angle was 0x5B08-0x5B17 (one sine entry) in the run, and from it Aria's arithmetic gives every
  measured height (-25.213 on frame 0, -36.916 on 30, -40.989 on 100 ...).
- **Durga** (`SkillDurgaUse` 0x0802B808, read; measured): cost 20, 3 at once, multiplier 90. A katana 8 px in front
  and 26 px up, 4 px a frame forward from the throw's frame (measured -12, -16, -20 ...), soul graphics entry 24's
  frame 2 (a 32 x 32 cell) mirrored as he faces, its box the frame's (32 x 8: [-16, -4, 32, 8]); more than 32 px off
  the screen (`sub_0806D128(e, 3)`) it is deleted at once, so it meets nothing that frame. Through walls. Its sound 0xC7.
- **On the station** (`reds.c` `siren_step`, `durga_step`; VERIFIED by `soma-reds` N and K on both bases): the note's
  angle and picture by the station's chance (combat.c's Slime's: his frame count), its heights the arithmetic from the
  angle read back from the slot (in 1/1024 px), gone the frame after it is 16 px off the screen; the katana's places
  exact, deleted the frame it is 32 px off; both pictures the sprite data's (the katana's 32 x 32 as two 32 x 16
  pieces); the sprite kept on each hit once. Both pass walls; the Siren is one of the lead's twelve (7.4). Not built: their sounds. Mutation
  `sirenflat` (the note flies straight; recorded failing).

### 7.9 Read and measured for the next pieces (not built)

What this lane found for the souls that come next in the seed's order, so that the next session starts from it
(VERIFIED by `red_soul.py` runs and by reading `ref/cvaos`; nothing of it is built):

- **Ghost** (canister 4; `SkillGhostUse` 0x0802A8D4, its spirits `sub_0802A49C`): cost 16, 2 at once, multiplier 65.
  A parent at his place 24 px up makes two spirits 16 px from it at headings (chance 0-0xFFF) - 0x7800 and that +
  0x6000 (soul graphics entry 21, animation 1 for 15 frames: frames 20 to 16). Then each takes the nearest of Aria's
  four tracked enemies (gEwramData + 0x13194; a lock at + 0x13220 first) and turns toward it 0x300 a frame (ArcTan2),
  its speed rising 0.125 a frame to 4 px a frame, for 64 frames or until the target dies; with no enemy it turns toward a
  point drawn by chance each frame (x 0-511, y 0-255); then it flies on straight; 24 px off the screen it is deleted at
  once. Box 16 x 16. Measured with no enemy: the spirits at (-15.82, -27.67) and (14.95, -29.0) from him, moving from
  frame 15, gone on 50 and 61.
- **Tiny Devil** (canister 5; `SkillTinyDevilUse` 0x08029FB0, its blades `SkillTinyDevilUpdate` 0x08029C68): cost 18, 1
  at once, multiplier 70. Three blades 8 px in front, 26 px up, headings -0x1800, 0, 0x1800 (mirrored: 0x8000 - h);
  entry 21's animation 0 (16 frames), then a frame by heading (a draw callback `sub_0802D9B4`, not read: measured 14,
  12, 10 for the three thrown left) and the same seeking as the Ghost's with a turn of 0x100, speed + 0.25 to 5 px a
  frame, 64 frames; with no enemy straight on. Box 16 x 16. Measured with no enemy: a fan from frame 15 (each speed
  0.25 n, capped at 5).
- **Shared need:** a station rule for "Aria's four tracked enemies" (which Fusion sprites a seeking soul may choose:
  a Reading for the lead), and per-object state beyond the slot (lane O's RAM 0x03006600-0x0300663F and
  0x0300675C-0x0300677F is still free: six objects of 16 bytes fit).
- **Wall test** of every red soul's routine: `tools/spikes/soma-souls/walls.py --all --depth 3` (section 7.4): of the
  ones not built, Student Witch, Fleaman, Evil Butcher and Ripper, Werewolf, Harpy, Une, Biphron, Gladiator and
  Killer Doll reach a clipdata reader; the shared Arachne/Mudman routine and the others do not (each to be confirmed
  when built: the thrower showed that a shared routine decides by its flags).

### 7.10 Bomber Armor's blast breaks the screen's Power Bomb blocks; a Power Bomb gate in the logic (built)

The lead (`00-lead-directives.md`, 2026-11-19, "round 4's lane questions", commit d14ef30): "it's box, but also any
power bomb blocks on screen. Logic change included."

- **Its box** (part 1): unchanged, the blast's 56 x 40 box (7.7) hurts what it touches, once a throw, from frame 80 to
  100. VERIFIED (`soma-reds-thrower` 2: a sprite put beside the bomb is hit once, on frame 80; mutation `nobox`,
  `REDS_MUT_BOMBER_NO_BOX`: not hit).
- **The screen's Power Bomb blocks** (part 2; `reds.c` `th_screen_pb`): when the blast goes off (frame 80), every cell
  in the camera's view whose clip is a Power Bomb block (its behaviour by the room's table at
  `gTilemapAndClipPointers` + 8 is mf `CLIP_BEHAVIOR_POWER_BOMB_BLOCK_NEVER_REFORM`, 25) goes through Fusion's own
  `ClipdataProcess` with the power bomb's action (`CAA_POWER_BOMB`): `BlockCheckClipdataAction`'s path, the one mf
  `PowerBombExplosion` takes through `BlockApplyClipdataAction` for the cells its blast covers (read), and the one
  `combat.c`'s Mandragora uses. So each breaks as a power bomb breaks it (its tile, its debris, never reforming). Only
  Power Bomb blocks: a bomb block or a hidden block on the screen stays (a real power bomb would take them; the lead
  named the Power Bomb blocks: a Reading if he meant all a power bomb breaks). Once, at the blast; the variant is the
  one with the white flash (flag 0x20), Bomber Armor's. VERIFIED (`soma-reds-thrower` 2, both bases: two Power Bomb
  blocks put on the screen far from the bomb stand on frame 79 and are broken after the blast; one put 3 blocks above
  the screen and a bomb block on it stand; the room's table makes 0x57 a Power Bomb block (25) and 0x55 a bomb block
  (23), read in RAM; mutation `nopb`, `REDS_MUT_BOMBER_NO_PB`: none broken).
- **The logic** (part 3): Bomber Armor is a Power Bomb gate besides Mandragora: the lead's gate table
  (`m8-soma-mode.md` 4, a row of 2026-11-19), the requirement words (`port-hero-gates.md` 4, `pbomb_block`: Mandragora
  or Bomber Armor) and the boundary facts' word for Power Bombs (`tools/spikes/bounds-facts/make_facts.py` `SOMA_OF`:
  "soul:power-bomb (Mandragora, Bomber Armor)"). No end of `crossings/boundary-facts.json` asks Soma for Power Bombs
  (VERIFIED by reading: no requirement of `make_facts.py`'s rows uses the word), so the file is unchanged. Lane B's
  `tools/soma_logic.py` (on its branch, not on this one) lists the gate's souls by Aria's index: its `"pbomb"` entry
  should gain Bomber Armor (`("red soul", 46)`) when it is merged (for lane I). Check: the unit test
  `tools/tests/test_soma_gates.py` (the four records name both souls); its mutation `SOMA_GATES_MUTATE=nobomber`
  (Bomber Armor's name taken out of the records) fails three of its four tests (VERIFIED, run).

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

### 10.1 Round 5 (lane O2): the dive kick breaks beam blocks and rebounds off each (2026-11-19)

(Section 14 on lane O2's branch, `refs/heads/claude/r5-souls-other-8f4d1f`; lane O's round-5 section took the number,
so round 5's integration put this one under section 10, `m8-soma-mode.md` 67.)

The lead (`00-lead-directives.md`, "after round 4": "Yes, breaks blocks but bounces, like candles in aria"; then "Beam
blocks only"). Code `src/soma/souls.c` (`dk_blocks`, called from `souls_dk_after` before the landing test); check
`soma-souls-dk` (`-mars-demo`), sessions Q and R; spike `tools/spikes/soma-souls/candle_kick.py`.

**Aria, measured** (VERIFIED, `candle_kick.py`: New as Soma, Kicker and Malphas owned and on, Aria's room request to
00-03 under its candle, a jump, a double jump, DOWN+A with the candle 4 px to his right and 12 px below his feet):
the kick from frame 49 (5.102 px a frame); on frame 50 his flags gain 0x80000 (the hit) and the candle goes to its
breaking state (its +0x0A 1, +0x0D counting down from 40), so the candle breaks; on frame 51 he still moves down by the
kick's speed (5.27 px), then state 0, vertical speed -3.273, second acceleration -0.125, flags 0x1006 to 0x100A (bit 2
cleared, bit 3 set: no jump cut). That is the rebound off an enemy of section 10 exactly (VERIFIED, the same figures):
Aria's candle is met as an enemy is, and the rebound is `sub_08017F94`'s for both.

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- Each frame of a kick, before the landing test, every cell of the kick's box (section 10's two boxes about his feet,
  mirrored by his facing) whose clip is a beam block (mf ClipBehavior 16-21 and 27-31: the shot blocks, never-reform,
  reform and no-reform, single or 2 x 2) goes to Fusion's `ClipdataProcess` with the beam's action (`CAA_BEAM`), as his
  swing's blade passes cells (`soma.c` `swing_clip`); a beam block met is the rebound at the end of the next frame, as a
  sprite met is (the beam's action breaks every shot block: mf `BlockCheckClipdataAction`, read). No other block is
  passed to Fusion: bomb, missile, Power Bomb, speed booster, Screw Attack and crumble blocks are floor to him, and no
  hatch or hidden tank is touched. The box reaches 12 px below his feet, so a block he falls onto is met the frame
  before he would land on it.
- The check: the air cell over the floor of Sector 1 room 21 made each kind in turn (a clip value of that behaviour
  found in the room's own table) and he put on it. The three beam kinds: met on the kick's 4th frame, broken (the cell
  0), speeds 5224, 5392, 5560, 5728 then -3352, -3120 (1/1024 px; Aria's rebound), one rebound counted. Missile, bomb,
  bomb reform, Power Bomb, speed booster, Screw Attack: he lands on it (the kick's hard landing), no rebound, the cell
  unchanged. The room's own 2 x 2 shot block in its floor (blocks 10-11, rows 39-40; vanilla only, the MARS base's room
  21 has none: its four cells are air there): all four cells break, the same rebound. Session K (the kick's landing)
  now kicks on plain floor (block 13): it used to kick onto that 2 x 2, which the kick now breaks.
- **Mutations** (`SOMA_DK_MUTATE`), each recorded failing: `noblocks` (`SOULS_MUT_DK_NO_BLOCKS`: no block breaks; 7
  problems, `build/mut-dk-noblocks/`), `anyblock` (`SOULS_MUT_DK_ANY_BLOCK`: he rebounds off any block in the box; 19,
  `build/mut-dk-anyblock/`); the four of section 10 still fail it (`none` 28, `nobounce` 15, `anyair` 8, `norefresh` 3).
- **Taken:** IWRAM 0x030065D6 (`struct O2` +0x16: beam blocks the kick met, a count). No OBJ tiles, rows or patch sites.
- **The logic** (lane P, `tools/soma_logic.py`): the kick is a way to break beam blocks where the block is under him
  or in front of him in the air (after a double jump), which his swing does not reach: told to the session that started
  this lane for lane P. Not changed here.

Not measured: Aria's kick into a breakable wall (the castle's hidden walls; the lead's rule names beam blocks only).
Aria's candle drop and the station's: a broken block drops nothing on the station.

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
  Head, Persephone, Alura Une, Devil, Manticore, Curly, Sky Fish, Imp, Alastor, Death. Round 5 built Great Armor, Alura
  Une, Final Guard and Medusa Head (sections 17, 18) and the five flag yellows (15, 16); section 19 lists the rest as
  measured. `tools/spikes/soma-souls/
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

## 14. Round 5 (lane O, 2026-11-19): the red souls after round 4's

Lane O of round 5 (`m8-orchestration.md` 13: "Red souls, part 1, in the seed's canister order from canister 4", then
part 2). Code `src/soma/reds.c` (its "round 5" section, handed its kinds from 0x1B by round 4's hooks), the songs
through `sound.c` `soma_snd_soul`, the seeking souls' targets through `combat.c` `sc_red_target`; check `soma-reds5`
(`tools/emu_checks/soma_reds5.py`, and `-mars-demo`). Aria measured with `tools/spikes/soma-souls/red_soul.py` as in
7.1 (thrown left in the room of 0x8001); routines read in `ref/cvaos`.

**Each soul's element** is its record's +0xC (Aria's attack attribute bits, read: 1 Slash, 2 Flame, 4 Water, 8 Thunder,
0x10 Dark, 0x20 Holy; the Merman's 4, the Ghost's 0x20, the Tiny Devil's 1). Every red soul's hit goes through
`combat.c` `sc_red_hits`, where lane R's element rule reads it (`m8-orchestration.md` 13, lane R); `reds.c` names no
element, so each soul's element lives in one place, its record, and hooks in when lane R's rule is merged. (VERIFIED:
the check reads +0xC from the image for each soul it throws; lane R's rule not on this branch.)

### 14.1 The frame time of a soul that makes several objects

The first build of the Ghost lost a frame of Fusion's now and then (the check's slots stood still one frame). Measured
with `SOMA_PROF` (`soma.c`, scanlines of 1232 cycles; `SOMA_REDS5_PROF=1` builds the check's image with it; the mean
of frames 16-35 of a Ghost throw in Sector 1 room 21, two spirits seeking): the souls' step took 11.1 lines (3.0 with
none out) and his drawing 16.3 (5.3 with the spirits' trails left out). VERIFIED, four builds. What cost:

- **`sc_red_hits`, about 2.5 lines a call.** Every red soul of rounds 3 and 4 calls it each frame for each object out.
  `reds.c` `aria_box` now first asks whether any sprite's box meets the soul's (the test `attack_box` and `boss.c`
  `meets` make, over the sprite slots that exist, taken once a frame); when none does, `sc_red_hits` would deal nothing
  and is not called. The same rule, so every round-4 soul keeps its hits (INFERRED from the code; `soma-reds` and
  `soma-reds-thrower` pass). Mutation `REDS_MUT_HITS_ALWAYS` (a measurement switch, not a check's) puts every box
  through as before: 9.9 lines against 6.8.
- **A missile block test each frame.** A seeker's middle goes through `ClipdataProcess` once as it enters a cell (its
  slot's dx keeps the cell), not every frame (0.6 line a spirit before).
- **The drawing.** `reds.c` now keeps each frame's pieces once planned (`struct Plan`'s cache: `plan_frame`,
  `put_cached`), and the seekers write their entries straight from it; the Ghost's spirit is drawn once (Aria draws
  its picture and the trail's first, the same frame at the same place). The drawing's own figure moves by whole V-blank
  handlers (leaving out three stores an entry took 3 lines off), so it is not a clean figure: VERIFIED only that no
  frame is lost in the check's runs on either base since.
- **The soul's kind kept.** `souls.c` `souls_red_kind` is asked every frame (`combat.c` `sc_soul_palette`) and walks
  every built soul's routine; round 5's three more compares (Ghost, Tiny Devil, Student Witch) tipped one frame of
  `soma-boss-charge`'s bot (its spears are thrown on frame timing tuned to round 4's lag; lane E re-tunes it this round):
  it failed with `reds.c` alone, passed with that one call left out (VERIFIED, bisected in a worktree of a5016ec). The
  kind of the soul last asked is kept (0x0300677A, with a check, as IWRAM is not cleared at boot), so each frame costs
  one compare, less than round 4's walk; `soma-boss-charge` passes with it (VERIFIED). **For lane I and lane E:** the
  bot is that sensitive to the frame's work; a later per-frame change of any lane may tip it again.
- **After:** souls' step 5.2 lines with two spirits out (about 1.1 a seeker), drawing about 11.5 (VERIFIED, the same
  run). **For lane I:** a seeker adds about a scanline to his update while it flies; the heaviest swing on MARS has
  10-15 to spare (`m8-soma-mode.md` 65.2), so a heavy weapon swung while three spirits are out may lose frames
  (INFERRED, not measured).

### 14.2 Ghost (canister 4; built)

Aria (`SkillGhostUse` 0x0802A8D4, its spirits `sub_0802A49C`, their trail `sub_0802A330` drawn by `sub_0802DC10`, the
hit callback `sub_0802D9B4`; read whole. `red_soul.py "Ghost"`, measured with no enemy in the room): cost 16, 2 at once,
multiplier 65, element 0x20. The parent at his whole pixel 24 px up plays song 0xD6 and makes two spirits 16 px from it
at headings (chance & 0xFFF) - 0x7800 and (chance & 0xFFF) - 0x1800, each its own draw (16.16 by Aria's sine), then
goes. A spirit plays animation 1 of soul graphics entry 21 (frames 20 to 16, 3 frames each: 15 frames) where it was
made; on its last frame it chooses the nearest of Aria's four tracked enemies (squared distance of whole pixels; a lock
at +0x13220 first), turns its box on (16 x 16 about it, 0x1010F8F8) and starts its trail and a count of 64. Then each
frame: its speed + 0.125 (to 4 px a frame); with a target, its heading turned 0x300 toward the target's place (the
BIOS's ArcTan2 of the whole-pixel difference; the shorter way, toward minus when it is dead ahead); with none, toward a
point drawn by chance (x 0-511, y 0-255 of the screen: Aria's entity places are screen places, read in
`sub_0802DC10`); moved by (sin >> 8) x (speed >> 8) along its heading; count - 1; with a target, its health gone or the
hit callback's flag (+0x18, set when its box met something) ends the seeking; at 0 the count ends it; then straight on.
More than 24 px off the screen it is deleted at once. Its trail draws frames 16-20 at its places 0, 2, 4, 6, 8 frames
before. Measured: the spirits stood at (-15.82, -27.67) and (14.95, -29.0) from him to frame 14 and moved from 15
(speed 0.125: (-0.1235, -0.0200) a frame at heading 0x8675), gone on 50 and 61; the trail's five pictures on frame 30
as the rule places them (VERIFIED).

On the station (`reds.c` `seek_*`; VERIFIED by `soma-reds5` G on both bases): two slots (kind 0x1B), so "2 at once"
counts the spirits as Aria's count does (a second throw once one spirit has gone; INFERRED from the count's increments
read in the routines); their places Aria's to the 1/65536 px (the fraction below 1/1024 kept at 0x03006630); unmoved
for the animation; the target any enemy or boss on the screen (`combat.c` `sc_red_target`: the lead, 2026-11-19,
"Target any and all enemies and bosses"; Fusion's on-screen bit for Aria's tracked list, **a Reading**), the nearest by
the middle of its box (**a Reading**: Aria's place of an enemy is its own origin; a Fusion sprite's origin is often its
feet); every frame from the choice equal to Aria's rule from the frame before (the turn's way asserted except within 64
of its edges, where the BIOS's rounding decides); the sprite hit; a spirit's heading fixed from the frame after its hit;
deleted the frame it is 24 px off the screen; its OAM the sprite data's frames and trail as above; the tiles under them
entry 21's cells, row 2 its colours; 0xD6 started the frame after the press (as Aria's entity's first update, as the
Giant Ghost's song in `sound.c`). With no enemy to choose (G2), points of the screen by the station's chance for 64
frames, then straight. Its middle breaks a missile block as it enters the cell (the red souls' rule, 5). The station's
chance is his frame count mixed with a salt (`chance`), not Aria's generator.

### 14.3 Tiny Devil (canister 5; built)

Aria (`SkillTinyDevilUse` 0x08029FB0, its blades `SkillTinyDevilUpdate` 0x08029C68, their copies `sub_0802383C` and
`sub_08023724`; read whole; measured with no enemy): cost 18, 1 at once, multiplier 70, element 1 (Slash). Song 0x1A3 at
the throw. Three blades 8 px in front and 26 px up, headings -0x1800, 0, 0x1800 (0x8000 - h thrown left: measured
0x9800, 0x8000, 0x6800), animation 0 of entry 21 (frames 6, 8, 10, 12, 14, 0, 2, 4, 2 frames each: 16), never mirrored
(Aria's OAM on frames 1 and 15 is the sprite data's frames 6 and 4 unmirrored, measured). On its last frame each
chooses one of the tracked enemies by chance (the first held from a random index on), plays 0x134, turns its box on
(16 x 16) and makes two copies of itself. Then as the Ghost's spirit with a turn of 0x100 and its speed + 0.25 a frame
to 5 px; with no target straight on from the start. Its picture from then is the frame of its heading, ((h + 0x4000)
toward 0 by 0x1000) & 15 (measured 14, 12, 10 for the three thrown left). Its copies keep eight frames of its places and
pictures and show the one 7 frames back (blinking) and 3 frames back, semi-transparent (measured: frames 16, 20, 24, 26,
30 of the run).

On the station (VERIFIED by `soma-reds5` T on both bases): three slots (kind 0x1C, "1 at once": no throw while one is
out, as Aria); headings and place as measured; unmoved for 16 frames; then Aria's rule each frame (as G); the sprite
hit; OAM the animation's frames unmirrored, then the heading's frame and one copy at its place and picture 3 frames back
on even ages and 7 back on odd, marked semi-transparent (**a Reading**, the Axe Armor's rule of 7.2: Fusion shows a
semi-transparent sprite opaque, so two copies every frame would be two more solid blades); 0x1A3 the frame after the
press, 0x134 as they choose. The station's choice is the first eligible sprite from a slot drawn by chance.

Mutations of `soma-reds5` (each recorded failing in `build/mut-reds5-<name>/`, VERIFIED): `none` (`REDS_MUT_NONE`: 12
problems), `blind` (`REDS_MUT_SEEK_BLIND`: no target chosen), `straight` (`REDS_MUT_SEEK_STRAIGHT`: never turned),
`silent` (`SOMA_SND_MUT_REDS`: no song).

### 14.4 Student Witch (canister 6; built)

Aria (`SkillStudentWitchUse` 0x08025360, read whole; `red_soul.py "Student Witch"`, VERIFIED): cost 20, 5 at once,
multiplier 65, element 0. A cat (soul graphics entry 4) made 8 px in front of his whole pixel and 26 px up, facing as
he does, playing animation 0, or 1 one time in eight by chance, looped. From the throw's frame it runs 2 px a frame
forward under a gravity of 0.125 (capped at 8) through Aria's room move (`sub_0806CAF8` with the probe table
0x084F12BC, flag 8: `sub_0806C828`, the move the thrower's variants use, 7.7; the probe table read: one side probe 5 px
out at 7 px up, the floor probe at its feet, the ceiling 12 px up). Its first landing plays song 0xD0. A wall puts it
back where it was across (and on a floor where it was up and down) and ends its run: it stands 16 frames, blinking
(+0xF), and goes. Its box 24 x 16 above its feet (0x1018F0F4), mirrored by its facing. 48 px off the screen it goes
the next frame. Measured thrown left: (-10.25, -25.875) from his exact place on frame 0 (moved on the throw's frame),
-12.25 and -14.25 on 1 and 2, landed on 20 at its feet's row, 2 px a frame to frame 99; its OAM the sprite data's
frames of animation 0 mirrored (VERIFIED frames 1-3, 10, 11).

On the station (`reds.c` `cat_*`; VERIFIED by `soma-reds5` W on both bases): made and moved as on Aria's frame 0; 2 px
a frame while it runs; lands on frame 20 (as Aria) with 0xD0; runs with its feet on the floor's row; a wall (the
check puts the floor's own clip value 72 px before him, and fills a two-cell hole of room 21 where the cat lands) puts
it back where it was across, and it stands 16 frames and goes on the 17th; its OAM the sprite data's animation looped,
mirrored as it faces, shown every other frame while it stands (the parity of round 4's rest blink, 7.7: INFERRED,
Aria's blink not measured for the cat). The room is Fusion's clipdata through the thrower's `th_move`. **Not built:**
Aria slows it on a slope (flag 8, its +0x3F); on the station a slope is met as a block's top. Mutation `catfloat`
(`REDS_MUT_CAT_FLOAT`: no floor, no wall).

### 14.5 Arachne and Mudman (canisters 7 and 9; built)

Aria (`SkillArachneUse` 0x08028EC0, its hit callback `sub_0802DB84` and the stick it makes `sub_080239E4`; read whole;
`red_soul.py` for each, VERIFIED): the two share the routine and take the thrower's variant table by the record's
+0xE: Arachne (byte 16) variant 6: cost 15, 2 at once, multiplier 87, vx 3, vy -1, gravity 0.125, entry 16, animation 0
(not looped; it ends on frame 5, the web), song 0xD1 at the throw, flags 0x1; Mudman (byte 21) variant 7: cost 20, 5 at
once, multiplier 110, vx 2.5, vy -2, gravity 0.125, entry 17, animation 1 looped, no song, flags 0x101. Element 0 both.
Made 8 px in front and 26 px up and moved from the throw's frame (`sub_0806D3D8`: no walls); its box its animation
frame's. The first enemy its box meets: its one hit (the callback turns the box off and makes a stick that, from the
next frame on, puts it at its place against that enemy when it hit, every frame, until the enemy has no health). Then
Arachne's web (no flag 0x100) shows frame 5 for 16 frames blinking and goes; Mudman's mud (flag 0x100) plays 0xD2,
throws three bits of mud (Aria's common particle sheet) and plays its animation 2 to the end, then goes. Either goes at
once when the enemy has no health. More than 24 px off the screen it is deleted at once. **Nothing in these routines
holds the enemy still** (read): the "web that holds an enemy" of section 3 is a picture that holds on to it. Measured
(no enemy in the room): their places from frame 0 to frame 40 are the variant's arithmetic (Arachne (-11.25, -26.875) on
frame 0, (-131.25, 40.625) on 40; Mudman (-10.75, -27.875), (-110.75, -0.375)).

On the station (`reds.c` `web_*`, kind 0x1E; VERIFIED by `soma-reds5` A and M on both bases): the flight Aria's
arithmetic from the variant read from the image; the sprite on its path hit once; from the next frame held at its place
against the sprite (the check moves the sprite: it follows); the web 16 frames blinking, then gone; the mud's 0xD2 the
frame after its hit, and gone when the sprite's health is 0; its OAM the sprite data's frames. **Decided** (the lead,
2026-11-20, "Damage only, as Aria"; `00-lead-directives.md`): the web freezes nothing; built so. **Not
built:** the mud's three bits (Aria's common particle sheet is not on the station). Mutation `webloose`
(`REDS_MUT_WEB_LOOSE`: they fly on through what they hit). Arachne is one of the lead's twelve Wave Beam souls (7.4).

### 14.6 Fleaman (canister 7; built)

Aria (`SkillFleamanUse` 0x080299A0, read whole; `red_soul.py Fleaman`, VERIFIED): cost 15, 3 at once, multiplier 75,
element 0. Not his body hopping (section 3's reading): a flea (soul graphics entry 20), made 8 px in front and 26 px up,
song 0x19C. For 160 frames it hops: 1.5 px a frame forward under a gravity of 0.125 through Aria's room move
(`sub_0806CAF8`, probe table 0x084F13BE: one side probe 5 px out at 7 px up, its feet, a ceiling 16 px up; flag 8 as the
cat's); after the move its frame by its vertical speed (below -0.5: 0, above 0.5: 2, else 1); a wall turns it round
(back where it was across); on the floor it springs, three times in four by chance a hop of -1 px a frame, else a leap of
-5 px a frame plus a chance fraction. Its box its frame's (frame 1: x -4, y -14, 7 x 9), mirrored by its facing (its
sprite faces left). Then it fades: frame 10 (its animation 1), blinking, Aria's common sparkles every 4 frames, 16
frames, and goes. More than 24 px off the screen it is deleted at once. Measured thrown left: (-9.75, -25.875) on frame 0
(moved on the throw's frame), -11.25, -12.75, -14.25 on 1-3, a hop (-1) on landing at frame 20, a leap (-3.75 at frame
40), turned round by a wall by frame 100.

On the station (`reds.c` `flea_*`, kind 0x1F; VERIFIED by `soma-reds5` F on both bases, between two walls the check
puts on a whole floor): its first frames Aria's measured places; every frame 1.5 px its way, or back and turned at a
wall; its gravity; on landing a hop or a leap of Aria's sizes (the station's chance: his frame count mixed); fades on
frame 160 and goes on 176; its OAM the sprite data's frame by its speed, mirrored as it moves right; 0x19C the frame
after the press. **Not built:** the fading sparkles (Aria's common particle sheet). Mutation `fleaflat`
(`REDS_MUT_FLEA_FLAT`: it never springs).

### 14.7 Altair (canister 9; built)

Aria (`SkillAltairUse` 0x08027A04, read whole; `red_soul.py Altair`, VERIFIED): cost 22, 3 at once, multiplier 95,
element 0. Not a seeker (section 3 had "eagles that fly at enemies"): an eagle (soul graphics entry 10) made 20 px in
front of his whole pixel and 26 px up, facing against him (its sprite faces left), song 0xD6. It appears where it was
made, animation 1 to its end (26 frames), then animation 2 (6 frames) flashing between OAM palette rows 2 and 4 every
two frames, then flies straight forward at 2.5 px a frame, animation 0 looped, song 0xEE while that animation is at its
entry 2 (a wing beat). Its box 32 x 16 (0x1020F8F0) live only once it flies. More than 24 px off the screen it is
deleted at once. Measured thrown left: at (-20.25, -26) from his exact place through frame 32, moving from 33 (-27.75 on
35, -140.25 on 80); state 2 on frames 26-31.

On the station (`reds.c` `eagle_*`, kind 0x20, a closed form of its age; VERIFIED by `soma-reds5` E on both bases): its
place Aria's measured on every frame; the sprite kept where it is made hit once, on frame 32 when its box goes live;
gone the frame it is 24 px off the screen; its OAM the sprite data's animations by its age, mirrored thrown right; 0xD6
the frame after the press, 0xEE at its first wing beat (frame 39). **A Reading:** the flash of animation 2 (Aria's row 4)
is not drawn: the station's row 4 is not Aria's. Altair is one of the lead's twelve Wave Beam souls (7.4). Mutation
`eaglestill` (`REDS_MUT_EAGLE_STILL`: it never flies).

### 14.8 Beam Skeleton, Legion and Demon Lord: the souls that stand with him (built)

Three of the lead's twelve Wave Beam souls (7.4) and of the Super Missile souls (`combat.c` `SUPER_SOULS`). Each is one
picture, its soul graphics entry's animation 0 played once, facing as he faced at the throw (VERIFIED by reading and by
`red_soul.py` for each, thrown left):

- **Beam Skeleton** (byte 39; `SkillBeamSkeletonUse` 0x080289B4): cost 28, 2 at once, multiplier 180, element 2. Entry
  19, at his whole pixel 20 px in front and 16 px up on every frame (it follows him); its box its frame's (the beam: 88 x
  16 from frame 10), mirrored; song 0x1A9 at the throw, the looped hum 0xCE from its animation's entry 10 (frame 22) to
  its end, where Aria stops it (`sub_08013D60` / `sub_08013E18`: the looped sounds' list, read in cvaos
  `src/code_08013960.c`). Out 59 frames (its animation; gone the frame after its end). Measured at (-20.25, -16) from his
  exact place on every frame 0-58.
- **Legion** (byte 49; `SkillLegionUse` 0x0802C0D4): cost 66, 1 at once, multiplier 320, element 0x10. Entry 29, at his
  whole pixel every frame; its box its frame's (128 x 40 once its lasers are out); 0x1A9, and 0xCE from its entry 12. It
  goes as its animation's last frame is reached (76 frames shown, measured: frames 0-75). Aria also ends it while his
  flags +0x10 hold bit 0x80, whose meaning is not read (**not built**).
- **Demon Lord** (byte 43; `SkillDemonLordUse` 0x0802BF68, its flame `SkillFlameDemonUpdate` 0x0802BD1C): cost 38, 2 at
  once, multiplier 200, element 2. Entry 28, the demon where it was made (8 px in front, 16 px up), no box of its own,
  song 0x1A4; at its 29th frame (frame 28) a flame, song 0x12A, from 10 px in front of it and 2 px up: frame 9 of the
  entry (an affine 32 x 32 cell), its box 24 x 24 about it, moving from that frame at 1.5 px a frame forward and 1/64
  more a frame (v += a, then the move), turning 0x234 a frame (back thrown left), mirrored thrown left; deleted at once
  more than 32 px off the screen; its sparks every 8 frames (Aria's common sheet) **not built**. The demon goes as its
  animation's last frame is reached (37 frames). Measured: the flame at -19.766 from his exact place on frame 28, -21.297
  on 29, ..., -97.531 on 70, 18 px up; its matrices on frames 29-33 [-255, 13, 13, 255] ... [-246, 68, 68, 246].

On the station (`reds.c` `att_*`, kinds 0x21-0x23; VERIFIED by `soma-reds5` B, L, D on both bases): the places Aria's
measured on every frame; out for Aria's frames, none lost; the flame's places and matrices Aria's measured; the sprite in
the way hit once; a missile block in the beam's way breaks; OAM the sprite data's frames mirrored as he faced, the flame
two 32 x 16 affine halves of matrix 31 - slot; the songs, and the hum stopped at the end (`sound.c` `soma_snd_soul_stop`
through Fusion's `StopMusicOrSound`, 0x08004664: the station's group is not left playing it). Mutations `attplace`
(`REDS_MUT_ATT_PLACE`), `flamestill` (`REDS_MUT_FLAME_STILL`). Their pictures fit the red souls' tiles (Legion's
largest frame: 6 cells, 13 columns of the 29; read from the sprite data).

**The frame time again** (14.1): Legion first lost a frame in four on vanilla, then on the MARS demo base: its 128 x 40
box went through the block test cell by cell every frame (now only when the box's place or frame changes: the slot's dx
keeps a key), its 14-17-part frames overflowed the plan's piece cache (now 12 frames, 32 pieces; the plan stays under
about 300 bytes of stack, where the soma-in-fusion canary found the stack never below 0x03007C00 with free IWRAM below,
INFERRED adequate), and its 34-entry animation was walked from its start several times a frame (now stepped once a frame
in the slot). With the three, no frame is lost on either base (VERIFIED, the check).

### 14.9 The songs of rounds 3 and 4's red souls (built)

Read in each routine (VERIFIED by reading; the ids are Aria's song numbers, played through `sound.c` as every sound of
his): at the throw, the frame after the press (Aria's entity plays it in its first update), the Bat 0xE2
(`SkillBatUse`), the Skeleton's bone and the thrower's other variants their variant's +0x10 (Rock Armor, Waiter
Skeleton, Bomber Armor, Giant Skeleton, Zombie Soldier: read from the image), the Merman 0xED, the Axe Armor 0xE3, the
Killer Fish 0x19C, the Blue Crow 0xEE, Durga 0xC7, the Siren one of the two songs at 0x084F13A6 by the chance bit that
also picks its frame; the Skull Archer's arrow 0xC8 as it is loosed (`sub_08028BC4`); the Killer Fish's leap 0x1AD and
0xDB as it begins. VERIFIED by `soma-reds5` S on both bases (the song started last on the frame after each throw is the
one read; the arrow's on frame 53); mutation `silent4` (`SOMA_SND_MUT_REDS4`). **Not built:** the thrower's blast
(0xD7), boulder break (0xD3) and bounce (0x11B) songs; the Killer Fish's in water (its swim is not built); Cockatrice's
looped beam song (all but the fish's built in 40.3).

### 14.10 Lightning Doll and Valkyrie (built)

Two more of the lead's twelve Wave Beam souls and of the Super Missile souls, the same family as 14.8 (VERIFIED by
reading and by `red_soul.py`, thrown left):

- **Lightning Doll** (byte 45; `SkillLightningDollUse` 0x080277B0): cost 46, 1 at once, multiplier 196, element 8
  (Thunder). Entry 9, where it was made, 16 px in front and 28 px up, upside down by chance; songs 0x1A9 (0x1A2 when
  Aria's lock holds a nearly beaten enemy: the station has none) and 0xE9; its box (0, -16, w, 32), w 16 and 8 more a
  frame once its animation is past its entry 3 while w is at most 127 (an s8 test: to 128), mirrored as it faces;
  measured w 16 on frame 0, 40 on 10, 80 on 15, 120 on 20; it goes as its animation's last frame is reached (24 frames
  shown, measured 0-23). **Not built:** the flash palette Aria loads at its entry 8 (0x0820B188); while its animation
  is before its entry 4 Aria puts it at him again when his flags +0x10 hold bit 0x100 (not read).
- **Valkyrie** (byte 46; `SkillValkyrieUse` 0x08024CBC): cost 50, 1 at once, multiplier 300, element 0x20 (Holy).
  Entry 2, where it was made, 20 px in front and 16 px up; song 0x1AF; its box its frame's (her strikes, 48 x 48);
  its animation (58 frames), then 10 frames blinking on its last frame (68 shown, measured 0-67). **Not built:** Aria's
  sparkles every 4 frames from its 20th (its common sheet); the blink's phase is INFERRED (every other frame).

On the station (`reds.c` `att_*`, kinds 0x24 and 0x25; VERIFIED by `soma-reds5` X and V on both bases): at Aria's
measured places for Aria's frames, none lost; the doll's widths Aria's and the sprite 80 px before him hit on the frame
its box reaches it (frame 12); OAM the sprite data's frames, the doll's upside down as its chance said; their songs.
Mutation `dollshort` (`REDS_MUT_DOLL_SHORT`).

**The frame time** (14.1): Valkyrie's largest frames (8 cells, 24 of the 29 columns) lost a frame late in her
animation on both bases. The cells are now copied by DMA 3 (immediate, 32 bits, one copy a cell row: a row of a cell is
contiguous in the sheet and in the souls' tiles), as Fusion moves Samus's tiles; every soul of `reds.c` that draws
through the plan uses it. A first try, copying only when the plan's cells changed, needed a second plan each frame and
lost more frames (Legion on the MARS demo base): the plan, not the copy, was the cost there. With the DMA no frame is
lost in the check on either base (VERIFIED).

### 14.11 Nightmare (canister 14; built)

The last red soul of the lead's twelve Wave Beam souls (the twelfth, Creaking Skull, is blue: lane O2's), and a Super
Missile soul. Aria (`SkillNightmareUse` 0x0802A9DC, read; `red_soul.py Nightmare`, VERIFIED): cost 30, 2 at once,
multiplier 228, element 2. A body (soul graphics entry 23, animation 0 looped, 64 x 32) made 8 px in front of his whole
pixel at his feet, facing against him (its sprite faces left); songs 0x19C and 0xE1. From the throw's frame it moves
forward: v += a, then the move (`sub_0806D3D8`), from 0.25 px a frame and 0.125 more each frame (capped at 8). For its
first 16 frames it materializes: affine, stretched across by 4096 / (age + 1) in 8.8 (measured pa 4096, 2048, ... 409 on
frame 10, 256 from 16), semi-transparent, with sparks of Aria's common sheet. From its 17th frame two copies follow it,
3 and 7 frames behind, semi-transparent, the 7-frame one blinking (as the Tiny Devil's, 14.3). Its box its frame's (56 x
32), mirrored by its facing. More than 32 px off the screen it is deleted at once. Measured thrown left: -8.625 from his
exact place on frame 0, -19.25 on 10, -42.375 on 20, -126.125 on 40; gone after frame 52.

On the station (`reds.c` `nmare_*`, kind 0x26, a closed form of its age; VERIFIED by `soma-reds5` N on both bases): its
places Aria's measured on every frame, none lost; deleted the frame it is 32 px off the screen; the sprite in its way hit
once; OAM its looped frames (four 32 x 16 pieces), marked semi-transparent for its first 16 frames, then one copy by
turns, 3 frames behind on even ages and 7 on odd; 0xE1 and 0x19C. **Readings:** it is drawn at its own width from the
start (the materializing stretch is an affine scale of a 64 x 32 picture the station cuts into four pieces: not built);
the copies show its current frame (two of its frames take 32 tile columns, the red souls have 29). **Not built:** the
sparks. Mutation `nmarestill` (`REDS_MUT_NMARE_STILL`).

### 14.12 What round 5's lane O leaves (2026-11-20)

- **Built this round** (each with a `soma-reds5` part on both bases and a mutation): Ghost, Tiny Devil, Student Witch,
  Arachne, Mudman, Fleaman, Altair, Beam Skeleton, Legion, Demon Lord, Lightning Doll, Valkyrie, Nightmare; the songs of
  rounds 3 and 4's red souls. **The lead's twelve Wave Beam souls:** every red one is built (Altair, Arachne, Axe Armor,
  Beam Skeleton, Demon Lord, Legion, Lightning Doll, Nightmare, Siren, Tiny Devil, Valkyrie); Creaking Skull (blue) is
  lane O2's. The logic's list stays the lead's twelve (`tools/tests/test_soma_gates.py` unchanged and passing).
- **Super Missile souls** (`combat.c` `SUPER_SOULS`) built: Giant Skeleton, Bomber Armor (round 4), Beam Skeleton,
  Demon Lord, Lightning Doll, Valkyrie, Legion, Nightmare. **Not built:** Disc Armor, Werejaguar, Weretiger, Skull
  Millione, Gladiator, Flame Demon, Red Minotaur, Balore, Killer Mantle.
- **Not built, part 1 in the seed's order:** Evil Butcher and Ripper (read: a knife at 6 px a frame that sticks in a
  wall and falls, or in the enemy it hits; the Ripper's stays stuck and stabs again, `Skill_EvilButcher_Ripper_Use`
  0x08023A70 with its stick `sub_0802D9BC`), Werewolf, Harpy, Une, Needles, Man-Eater, Ukoback, Fish Head, Dryad,
  Biphron, Killer Doll, Nemesis, Kyoma Demon, Chronomage (and the Super Missile souls above). Measured in Aria already:
  Evil Butcher, Ripper, Werewolf, Harpy, Une, Needles, Disc Armor, Skull Millione (`build/soma-combat/red-<name>/`,
  not committed).
- **Not built, part 2:** the blasts' explosion graphics (Aria's common effect sheet), the Killer Fish's swim in water,
  the thrower's blast, break and bounce songs.
- **Lane S** (a Soma in the SA-X's place): the interface is agreed and built (14.13).
- **For lane R:** each red soul's element is its record's +0xC; every hit goes through `combat.c` `sc_red_hits`.

### 14.13 Another owner of the red souls: `reds_owner`, for lane S's mirror (built)

Agreed with lane S (`m12-sax-soma.md` 8.1 on its branch; the shared notes): the mirror throws its worn red soul with
the existing `souls.c` entry points (`souls_red_kind`, `_begin`, `_step`, `_draw`, `_transfer`, `_palette`, signatures
unchanged) on its own six `struct Spear` slots, between `reds_owner(&o)` and `reds_owner(0)` (`reds.c`; the pointer at
IWRAM 0x03006DC0, lane O's round-5 range), with soma.c's S_X / S_Y holding the mirror's place around the calls (every
soul reads its thrower's place there). `struct RedOwner`: +0 its slots, +4 its six hit masks, +8 its per-slot state
(16 B a slot: +0 the trail, two u32; +8 the frames, u32; +12 the 16.16 fraction, u16; +14 the target; +15 spare), +0xC
its hit function (k, l, r, t, b, worth; worth bit 31 a freeze), +0x10 s16 the hero's middle (whole px), +0x14 u16 its
first OBJ tile, +0x16 its first OAM matrix, +0x17 its OBJ row, +0x18 the soul its slots run. While set: `combat.c`
`sc_red_hits` and `sc_stone_hits` call its hit function (the stone with bit 31), and nothing of Fusion's sprites is met;
`souls.c` and `reds.c` break no block (`th_screen_pb` too); `souls.c` `souls_red_step` keeps a slot whose kind is the
owner's soul's (not his Cmb+5); the arrow, the seekers and the web stop or hold on its masks; the seekers aim at the
hero's middle (target 0xFF) and the web holds on to it; `reds.c`'s pictures use its tiles (29 columns x 2 rows from
tile0), row and matrices (the axes' six from mtx0, a slot's own mtx0 + 5 - slot). **Not covered:** `souls.c`'s Bat,
bone, Merman and Cockatrice still draw in his tiles 0x80-0x9C, row 2 and matrix 31 - slot (their hits and blocks are
covered); `combat.c`'s spear, Slime and Mandragora (the mirror flies its own copy of the spear).

VERIFIED by `soma-reds5` O on both bases: the check writes an owner into RAM around his own Ghost throw (his slots and
masks, its side state at 0x03006DE0, no hit function, tiles 0x300, row 11, matrices from 17, a point 60 px before him
and 40 up): the spirits seek the point by Aria's turn, keep their state in the owner's (target 0xFF; his own untouched),
hurt nothing, break no block put on their way, and draw in tiles 0x300-0x33C and row 11, none in row 2. Mutation
`ownerignored` (`REDS_MUT_OWNER_IGNORED`). Lane S's own check (`soma-sax-souls`, on its branch) tests it from the
mirror once both are merged; until then lane S's branch keeps its own five one-line hooks (lane I removes them).
## 15. Built (round 5, lane O2): the five other flag yellows; the six with nothing to act on (2026-11-19)

The flag routine's souls not built in round 4 (section 1's table, section 11.1). Code `src/soma/souls.c` ("round 5:
the other flag yellows" and "Peeping Eye"), hooks marked "Lane O2" in `soma.c` (`swing_step`, the ground swing's lock),
`combat.c` (`sc_tick`, the new `sc_dw_throw`), `hero.c` (`soma_hero_kill`) and `amenu.c` (`item_use`); one symbol
(`sa_BgClipSetBg1BlockValueCommon`); check `soma-souls-yflags` (`-mars-demo`); spike
`tools/spikes/soma-souls/yellow_plan.py`. Aria's own one-line texts (its string table, read at run time by
`tools/soma_pickups.py`, not kept) name what each is for; the code says how.

| Soul (bit) | Aria, read | Aria, measured (VERIFIED, `yellow_plan.py`) | On the station (VERIFIED by the check, both bases) |
|---|---|---|---|
| Succubus (0x10000) | the player's frame (0x0801CF04): his entity's "attack met" flag 0x80000 (set by his weapon or kick meeting an enemy, the flag the kick's rebound reads) gives 5 HP (`sub_08021FEC(5)`, capped) | the zombie of 00-00, HP 100: the swing's hit sets the flag on frame N, HP 105 on N + 1, 110 after the next swing's hit; with no soul the flag is set and HP stays 100 | the frame his swing meets a sprite (`soma.c` `swing_step`: `swing_hit` met one, hurt or not, as the kick's rebound counts a meeting) or his kick meets a sprite or a beam block, 5 HP at the next frame's start (`combat.c` `sc_tick`): room 21's sprite met on frame 5, HP 200 to 205 on frame 6, once; none: 200 throughout |
| Dead Warrior (0x800000) | the attack state (state 1, 0x0801C494): UP held and B newly pressed, none of his flags 0x540 (the air, a throw, a crouch): the red soul's use (`sub_08019478`), refused as ever for lack of MP | B, then UP+B on the swing's 9th frame: state 2 (the throw), animation 22, the weapon entity gone and MP 80 to 68 on that frame; with no soul the swing runs to its end | in the ground swing's lock, UP+B newly pressed: a ground swing (kind 1, clock running) becomes the red soul's throw when it is allowed (`sc_dw_throw`; the blade and its box go that frame): with the Winged Skeleton, combat.c's state the throw (kind 4) from the press frame, a spear out, MP 80 to 68 (its cost 12, as Aria's); none: still the swing, MP 80 |
| Flesh Golem (0x100000) | the item use (`sub_0804B36C`): a harmful food (item type 3: the rotting beef, item 23, and the old milk, 24) restores its amount instead | not measured (read only) | `amenu.c` `item_use` (lane M's, built from Aria's rule) now asks the soul he wears (`souls_flag_bits`), not his record's saved flags word, which only Aria updates: from HP 250, the rotting beef (amount 200) gives 320 (his maximum) with the soul, 50 without, even with a stale Flesh Golem bit poked into that word |
| Erinys (0x2000000) | the kill (`sub_080683BC`, 0x0806843E): the experience x 0x133 / 256 | not measured (read only) | `hero.c` `soma_hero_kill`: the kill's experience x 0x133 >> 8 before its minimum of 1: room 21's sprite killed by the Winged Skeleton's spear gives 67 with none, 80 with Erinys |
| Peeping Eye (0x1000000) | Aria's breakable wall objects (`Object08Update`, `Object09Update`) test it through `sub_08021E38`: while set, each makes a sparkle at its place every 16 frames | not measured (read only) | section 16 |

- **Taken:** IWRAM 0x030065EC-0x030065ED (`struct O2` +0x2C: the flag soul's bits >> 16, decided in `souls_bal`, which
  `combat.c` `sc_bal` calls at an arrival, his menu and a level) and 0x030065F2-0x030065F5 (+0x32: the frame's work,
  bit 0 Succubus's heal due, bit 1 Peeping Eye worn; Succubus's heals, Dead Warrior's throws, Erinys's kills). No OBJ
  tiles, palette rows or patch sites. Per frame: one byte test in `sc_tick` while neither is due or worn.
- **Mutations** (`SOMA_YFLAGS_MUTATE`), each recorded failing: `none` (`SOULS_MUT_Y6_NONE`: the five do nothing; 6
  problems, `build/mut-yflags-none/`), `dw` (`SOULS_MUT_DW_NONE`: Dead Warrior throws nothing; 1, `build/mut-yflags-dw/`).
- **Readings:** Succubus heals on a meeting, hurt or not (room 21's sprite takes no damage from a blade; Aria's flag is
  the same one the kick's rebound reads, set for its candle too, section 10.1), and on a beam block the kick breaks (as
  off Aria's candle: INFERRED from the shared flag, not measured with Succubus). Dead Warrior's air swing and crouched
  swing do not throw (Aria's mask 0x540, read; not measured in the air).

**The six with nothing to act on** (section 2's kind N; no code, nothing to build until the station gains the thing
they act on; equipping one changes nothing there, INFERRED: no station code reads their bits or routines):

| Soul | Aria's rule (read) | Why nothing on the station |
|---|---|---|
| Tsuchinoko | flag 0x200000: shop prices lowered | the station has no shop |
| Mimic | flag 0x40000: money when hurt (`sub_08044F80(damage x 5)` in the hurt routine) | money buys nothing there (no shop) |
| Zombie | `SkillZombieUse`: STR raised while poisoned | nothing poisons him on the station (the lead: "Poison is meaningless") |
| Poison Worm | the immunity routine, +8 0x40: no poison | no poison there |
| Ectoplasm | the immunity routine, +8 0x80: no curse | no curse on him there (Space Pirates and Kihunters are weak to Curse, a different thing: lane R) |
| Gargoyle | the immunity routine, +8 0x100: no petrification | nothing petrifies him there |

## 16. Built (round 5, lane O2): Peeping Eye shows the station's breakable blocks (2026-11-19)

The brief's reading of "Identifies breakable walls" on the station (section 2: "the station's hidden blocks could be
drawn as their kind while it is equipped"). Code `src/soma/souls.c` (`souls_peep`), run from `combat.c` `sc_tick`
through the frame's work byte of section 15; check `soma-souls-yflags` session P.

- **Aria** (read): no wall changes; each breakable wall object makes a sparkle (`sub_08045CEC`, the particle Great
  Armor's aura uses too) at its place every 16 frames while the bit is set.
- **On the station:** the station's breakable walls are its blocks. While the soul is worn, from a room's first frame
  (its area and room byte changed) and four rows a frame, every single block of a breakable kind gets Fusion's own
  graphic of its kind in BG1 through Fusion's `BgClipSetBg1BlockValueCommon` (vanilla 0x0806C6E4; the same bytes on the
  MARS demo base, VERIFIED by comparing the built images with the ROM), the common tilemap Fusion draws a revealed or
  reforming block with (mf `ClipdataTilemap`: shot 12, missile 6 and 13, bomb 5, Power Bomb 7, speed booster 8 and 9,
  Screw Attack 10, crumble 11). Only BG1 changes: the clipdata, and so what breaks each block, is Fusion's as before.
  A block already drawn so is passed over.
- The check (VERIFIED, both bases): with Peeping Eye room 21 is scanned on arrival (`struct O2` +0x36: area 1, room 21,
  done; three of its own blocks redrawn); six air cells near him given a clip of each kind and the scan asked again: each
  cell's BG1 is 0x8000 | its kind's entry (6, 5, 7, 10, 8, 12; the screenshot shows the six graphics). With none: no
  scan, BG1 unchanged. Mutation `none` fails it (section 15).
- **Readings for the lead:** a block that was visible already is redrawn with the common graphic of its kind (the same
  kind, perhaps another shade than the room's own); the 2 x 2 shot blocks (mf ClipBehavior 17-20, 28-31) keep their
  own drawing (the common tilemap has no 2 x 2 block), so a hidden 2 x 2 stays hidden; hidden tanks are not walls and
  are not shown; the drawing stays for the room after the soul is taken off (as Fusion's own reveals stay).
- **Taken:** IWRAM 0x030065F6-0x030065FB (`struct O2` +0x36: area, room scanned, the next row, unused, u16 cells
  redrawn). No OBJ tiles, palette rows or patch sites; one symbol.

## 17. Built (round 5, lane O2): the blue souls held for a figure: Great Armor and Alura Une (2026-11-19)

Code `src/soma/souls.c` ("the blue souls held for a figure"; Great Armor in `souls_swing_atk`), hooks marked "Lane O2"
in `combat.c` `guard_step` (both kept as Black Panther's held souls: on while R is held and he has MP); check
`soma-souls-blue` (`-mars-demo`); spike `tools/spikes/soma-souls/yellow_plan.py --blue N`.

| Soul | Aria, read | Aria, measured (VERIFIED, `yellow_plan.py`) | On the station (VERIFIED by the check, both bases) |
|---|---|---|---|
| Great Armor (blue 8) | `SkillGreatArmorUse` 0x08031948: held (+5 = 1, +4 = 60); each frame currentStats[its +8 = 0: STR] x 0x133 / 256, then ATK again (`sub_08021C44`); its aura's sparkles every 8 frames, song 0x94 every 32 | MP 80 to 79 on the press frame, 1 a frame after; STR 10 to 11, ATK 15 to 16 while held, back at once; with Skeleton Knight (STR + 4): STR 14 to 15, ATK 19 to 20 (the multiplication is on his STR before the yellow soul's) | 1 MP a frame from the press frame; a swing begun with R held has ATK 16 (his STR with what he wears x 0x133 >> 8, the yellow soul's after), one begun after R is let go 15 |
| Alura Une (blue 17) | `SkillAluraUneUse` 0x0802E960: held, only while HP is under the maximum (else the entity deletes itself); a flower 16 px before him, 26 px up, growing in; its count gives 10 HP and song 0x140 when it passes 15 | HP 200: 1 MP a frame, HP 210, 220, 230, 240 on the 17th, 34th, 51st, 68th frames from the press; at full HP no MP taken, no entity | the same HP on the same frames, 1 MP a frame, Aria's song 0x140 asked of `sound.c` at each; at his maximum HP R holds nothing (no MP, the soul not out) |

- **Not built:** Great Armor's aura and song; Alura Une's flower (it would need the free sprite slot of section 9;
  the heal is what it does).
- **Taken:** IWRAM 0x030065D7 (`struct O2` +0x17: Alura Une's count), 0x030065FC-0x030065FD (+0x3C: combat.c's
  `G.starts` when it came out, +0x3D its heals). No OBJ tiles, rows or patch sites.
- **Mutation** (`SOMA_BLUE_MUTATE`): `b17` (`SOULS_MUT_B17_NONE`: both do nothing; 2 problems, `build/mut-blue-b17/`).

## 18. Built (round 5, lane O2): Final Guard's guard and Medusa Head's stop in mid-air (2026-11-19)

Two held blue souls that change him, not a companion: no pictures of their own. Code `src/soma/souls.c` ("Final
Guard and Medusa Head"), hooks marked "Lane O2" in `combat.c` `guard_step` (held as Black Panther's), `soma.c`
(`soma_set_pose`: no flinch from a blocked hit; the dive kick's branch of the input chain, comment only), `soma_gfx.c`
(the kick's drawing branch: animation 53) and `life.c` (`soma_take_damage`: a blocked hit costs nothing); check
`soma-souls-blue` sessions FG and MH.

**How they run, and the frame time** (VERIFIED): both mark the dive kick's byte (`struct Dk` +4: 2 while Final Guard
guards, 3 while Medusa Head holds him), which `soma.c`'s input chain (the kick's branch: no control), its frame end
(`souls_dk_after`) and `soma_gfx.c`'s chooser already test every frame; `souls_dk_frame` keeps Medusa Head's hold (his
speed set so that `soma.c`'s fall step leaves 0) and ends either when its soul is no longer out. An ordinary frame tests
nothing more. The first build gave each its own test (the input chain, the fall, the chooser): `soma-boss-charge` then
failed (the Charge Core-X bot's eye fight outlived it), and passed again with the three tests removed (bisected on this
branch: the commits before passed; each test removed alone did not suffice). Its bot is lane E's to re-tune this round
(`m8-orchestration.md` 13); section 12's warning stands: per-frame work in `soma_update` tips it.

| Soul | Aria, read | Aria, measured (VERIFIED, `yellow_plan.py --blue N`) | On the station (VERIFIED by the check, both bases) |
|---|---|---|---|
| Final Guard (blue 7) | `SkillFinalGuardUse` 0x0802FC5C: held (+4 = 60), on his feet and not busy (flags & 0x1001A2 == 0x100000): state 10, animation 53, song 0x1A7; while held the flags word's bit 0x2000 and 0x131B8 bits 0x820 (his sideways speed stopped); the hurt routine (`sub_08021654`) tests bit 0x2000 first: song 0x13B, the guard's mark (`sub_08042A7C(0, 0)`), and nothing else (no HP lost, no flinch) | 00-00, walking right then R held: state 10, animation 53, 1 MP a frame, he stays where he stood (0.25 px of the walk's last speed on the press frame), until MP runs out (the zombie did not reach him: the blocked hit is read, not measured) | on while R is held on his feet, standing, not attacking; 1 MP a frame; no control (LEFT held: his place unchanged); animation 53; the room's sprite put on him: no HP lost, no knock, a block counted (`struct O2` +0x15), Aria's song 0x13B asked of `sound.c`; with R let go the same touch costs 50 |
| Medusa Head (blue 15) | `SkillMedusaHeadUse` 0x08030CC8: held (+4 = 10), in the air (flags & 0x01008082 == 2): keeps his fall speed (0 if rising), then sets his vertical speed and its second acceleration to 0 each frame with 0x131B8 bit 0x20 (sideways 0); let go or no longer in the air: the kept speed back and second acceleration 0x2800 | a jump left in 00-00, R in the air: vertical speed 0 from the press frame, sideways 0 from the next, held still; 1 MP every 6 frames from the 6th; let go: 0.320, 0.578, 0.742, 0.906 px a frame (+0.258, then +0.164) | on the ground R holds nothing; in the air with LEFT held: vertical speed 0 throughout, sideways 0 from the second frame, his place still, MP one every 6 frames from the 6th (the station's own MP return beside it); let go: one more still frame, then his kept fall speed + 264 (the second acceleration 0x2800 and the fall's step), then + 168 a frame (Aria's 0.164); Aria's first frames after letting go (0.320, then + 0.258) are not matched exactly |

- **Readings:** a blocked hit gives Fusion's invincibility timer Iron Golem's 30 frames, so that a sprite held on him is
  not a hit every frame (Aria's repeat of a blocked hit not measured); a hit while Medusa Head holds him ends the hold
  without giving back the kept speed (the knockback's own speed stands). Final Guard's song 0x1A7 as it begins is not
  asked for.
- **Fixed on the way:** `souls_held_off`'s tests of a hit, a ride, a ladder and the bat apply to Final Guard and Medusa
  Head only (the first build also ended Black Panther's dash and Flying Armor's float on them).
- **Taken:** IWRAM 0x030065D4 (`struct O2` +0x14: Medusa Head's hold begun), 0x030065D5 (+0x15: Final Guard's blocks),
  0x030065FE-0x030065FF (+0x3E: his kept fall speed); `struct Dk` +4's values 2 and 3. No OBJ tiles, rows or patch
  sites. Per frame: nothing more than the dive kick's tests.
- **Mutation** (`SOMA_BLUE_MUTATE`): `b18` (`SOULS_MUT_B18_NONE`: nothing blocked, nothing held; 5 problems,
  `build/mut-blue-b18/`); `b17` fails as before.

## 19. Round 5, lane O2: the blue souls measured but not built, and what each needs (2026-11-19)

Built this round: Great Armor, Alura Une (17), Final Guard, Medusa Head (18). The other thirteen were measured in the
castle with `tools/spikes/soma-souls/blue_soul.py N` (VERIFIED: the castle's 00-00 facing left, R pressed or held, then
B; per frame the entities the soul makes, their places about him, animations and boxes, his MP and the guardian base
`gEwramData + 0x131C2`; outputs `build/soma-combat/blue-N/`) and some read in `ref/cvaos`; none is built. MP rates are
Aria's record +4 per second (section 1), measured where said.

| Soul (blue n, record +5) | What Aria does (measured unless marked read) | What the station needs |
|---|---|---|
| Witch (5, toggle) | 1 MP every 20 frames; a shield entity at his place (animation 3, four frames looping), box (16, -32, 16, 32), base 30, the blue souls' wait 10 (`sub_08042A54(2, 0xA)`, read); read: its touch handler (`sub_0802F8CC`) makes a bolt that flies away from the shield's middle at 4 px a frame (`sub_0802F7E8`, not read further) | the shield drawn in the free sprite slot (section 9's pattern); its box against Fusion's secondary sprites (the enemies' shots: removed, and a bolt sent back that hurts sprites) and as a blue touch; the bolt drawn |
| Cagnazzo (11, toggle) | 1 MP every 12 frames; a fist at his whole x +-16 (before him) and his feet -32 each frame (read), animation 0 looped (16 entries, 40 frames), song 0x1AA; base 12, wait 20 (read); a 20 x 20 box at the fist's (+10, +5) on every frame, set by code (its frames carry none): measured facing left only, which puts it over his own body; to be measured with a zombie before and behind | a generic companion drawer (section 9's knight generalised: the soul sheets share one form, 16 x 4 tiles, header 0x04100400; sprite data as the knight's) and the box's side settled by measurement |
| Big Golem (12, toggle) | 1 MP every 12 frames; a golem at (12, -4); states 1, 2, then 3 when his weapon swings (as the knight); its punch's box from about 23 frames after the swing begins, reaching 61-86 px before him, 19 high; base 30, wait 60 (read); its sheet at 0x0825FB1C is not the soul sheets' form (an enemy sheet: read) | the drawer for a larger sheet; the punch as the knight's attack |
| Creaking Skull (14, toggle; the twelfth Wave Beam soul of the logic) | 1 MP every 12 frames; a skull entity 20 px over him and three neck pieces swinging out behind him on an arc (to about 24 px back, 26 up), states 1 to 4 with counts; a separate entity with a 32 x 32 box; base 40 | the heaviest: four drawn pieces and its attack read (`SkillCreakingSkullUse` 0x08030A24); until it is built the logic must not count it (lane P's rule: the Wave Beam's souls counted once built) |
| Bone Pillar (10, held) | 1 MP every 2 frames; his state 10 and animation 53 (Final Guard's pose); a pillar at (-16, -28) and a flame with a 20 x 20 box; base 20 (only three frames held in the run: to be measured held) | the pillar and flames drawn; flames' boxes as blue touches |
| Persephone (16, held) | an entity at his place, base 10 (three frames held in the run: to be measured held); "absorb enemies' HP with a magical item" (Aria's text) | measurement held, then its drain read |
| Devil (18, held) | 1 MP every 2 frames; he is state 9 (transformed), animations 25, then 32 to 35; a box (-24, -64, 48, 68) about him, base 60; more entities from frame 59 (its rush's afterimages, INFERRED) | his body drawn as the demon (Aria's frames of the transformation: lane E's drawing of his body), its rush; Manticore (19) and Curly (20) are the same routine's variants 1 and 2 (read), not measured |
| Sky Fish (21, held) | read only: a prayer state with its own entity (sheet 0x081DD950), song 0x99, then the player block's +0x1325C bit 0 and a timed STR and LCK rise | his praying pose, the timed rise on his swing's ATK |
| Imp (22, toggle) | 1 MP every 20 frames; a familiar starting 16 px over him and drifting (to about (19, -21)), small boxes (4 x 4, 8 x 8) appearing; base 15 | its AI read (`SkillImpUse` 0x080310AC) and drawn |
| Alastor (23, toggle) | 1 MP every 20 frames; a familiar 16 px over him rising to 33 px; no box in 125 frames (it attacks on a trigger not met); base 25 | its AI read (`SkillAlastorUse` 0x080314AC) and drawn |
| Death (24, toggle) | 1 MP every 6 frames; a centre entity 32 px over him and a sickle flying out (from (21, -46) to (59, -79) in 120 frames) with a 16 x 16 box; base 20 | the sickles' paths and drawing |

**Shared piece first:** every one of them but Devil's kind needs pictures in the room's free sprite slot (section 9),
which Shadow Knight, the LEVEL UP sign and the element hit graphics already share (`m8-soma-mode.md` 65.7-65.8): a
generic companion drawer (the knight's `sk_pieces` and its VBlank copy, made per soul from a table of sheet, palette and
sprite addresses) is the next piece of work, then the companions one by one. RAM: `struct O2` is full; the coordinating
session gave lane O2 IWRAM 0x03006C00-0x03006C3F for them (the shared notes' `r5-ram.md`; `m3-heroes.md` 6), not used
yet. Lane P's 0x03006520-0x0300653F and lane W's 0x030067A8-0x030067BF, proposed first, are not to be taken.

## 20. Built (round 5, the blue souls' lane): the companion drawer (2026-11-20)

Section 19's shared piece. Code `src/soma/blues.c` (new; "The drawer"), hooks marked "Lane O2, round 5" in `combat.c`
(`sc_draw`, `sc_transfer`, `guard_step`, `sc_spear_active`), `souls.c` (the knight's step and end) and `elemfx.c`
(`SLOT_HELD`). Proved by `soma-souls-sk` (`-mars-demo`), whose exact comparisons of the knight's matrix, OAM entries,
tiles and row now run through it, and by each companion's own check.

- **What it is** (VERIFIED by the companions' checks): section 9's knight drawing made generic. A companion is named
  by an entry of `CD_GFX`: Aria's sheet after its 4-byte header, its 16 colours after theirs, its sprite (frames +4,
  animations +12), as `Skill...Use` loads them (read), and the function that gives its objects this frame (each one of
  the sprite's frames at a world pixel, or with `CD_REL` an offset from his whole pixel and feet read when drawn,
  mirrored with `CD_MIRROR`; up to eight). The objects are read from the companion's own state when drawn, not kept by
  the drawer (Bone Pillar's six would not fit lane O2's 64 bytes otherwise). Each new companion is three lines of
  `symbols.txt`, a table row and that function. The step sets its scale and whether it is affine (`cd_scale`; Aria
  keeps a companion affine for the whole of its growing or shrinking state, at full size too: measured for Witch,
  frame 8, matrix -256, 256).
- **The slot** as the knight's (section 9): the room's highest free sprite graphics slot (`sc_free_gfx_slot`), chosen
  when the companion comes out (`cd_begin`) and again at a room change. **Its layout is decided by the set of frames
  drawn**, frame by frame in rising order: each part a cell of the sheet (a 32-tall part as two 32 x 16 halves;
  16-tall cells from column 0, 8-tall from column 31 down in the row with more room), and **a cell another part
  already uses takes its tiles** (objects showing one frame, and frames that are one cell flipped: Bone Pillar's flame
  frames 3-5). The cells are copied in the VBlank when that set (a bit a frame) or the room changes; a part with no room
  left is not drawn. Its colours into row 8 + slot every frame it shows. Not drawn while the LEVEL UP sign or a broken
  canister holds the slot. Drawn behind his souls (the end of `sc_draw`).
- **The element hit graphics** stand aside while any companion is out (`elemfx.c` `SLOT_HELD` reads `struct Cd` +0),
  as they did for the knight (`m8-soma-mode.md` 65.7).
- **The knight's frames are unchanged:** its step now gives the drawer its frame, facing, scale and "affine through
  its state 1" (as section 9 drew it); `soma-souls-sk` passes unchanged but for reading the slot from `struct Cd` +2.
- **Taken:** IWRAM 0x03006C00-0x03006C15 (`struct Cd`: the companion out, affine, slot + 1, drawn this frame, the
  rooms its slot and tiles were taken in, the frames drawn and the frames copied (a bit each), its scale, frames drawn,
  the MP count), the companion's own state from 0x03006C16 (42 bytes; +0 its state, nonzero while out, which
  `guard_step` tests to end it when another soul is worn); the free slot's tiles and row while a companion is drawn,
  OAM matrix 25 while it grows or shrinks (as the knight's). `struct Sk`'s drawing bytes (+6, +7, +0xB-+0xF, +0x12,
  +0x13) are unused since.
- **Where it is called:** `combat.c guard_step` hands the souls in `BLUES_BUILT` (a bit a soul; `combat.c` and
  `blues.c` define it alike) to `blues_step`, which keeps R (a toggled soul, record +5 bit 1: R calls with MP left, R
  again sends away; a held one: out while R is held, he has MP and its own test passes), the MP (Aria's record +4 is
  MP a second: 1 every 60 / +4 frames, from the press frame, as measured for the knight, Witch, Bone Pillar and
  Cagnazzo; at 0 a toggled soul goes, a held one ends) and the companion's own step. The Shadow Knight keeps its
  round-4 path in `guard_step`.
- **Its tiles go by DMA 3** (one transfer a row of a cell, immediate, 32 bits, as Fusion moves Samus's): Big Golem's
  punch changes up to 60 tiles a frame, and with the CPU's copy from the cartridge (as the knight's first was) the MARS
  demo base lost a frame right after the golem's hit (`soma-souls-bg-mars-demo`: its punch counted 65 frames, its own
  count standing still for one); with DMA none (VERIFIED, both runs). Lane E keeps his own body's copy on the CPU on
  this base because the charge bot and a walker were tuned to that lag (`soma_gfx.c`); no bot fights with a companion
  out. `BLUES_MUT_CPU_COPY` builds the CPU copy back, for measuring.
- **Frame time (section 12's warning met again):** the first build tested `BLUES_BUILT` and the companion's state byte
  before `guard_step`'s list of its own souls, a handful of instructions on every frame with no blue soul, and
  `soma-boss-charge`'s bot failed (the eye outlived the fight; deterministic: it failed alone too) while the other 285
  checks passed (VERIFIED, `make test JOBS=10`). `guard_step` now reads the soul once into a mask and tests its own
  souls (`GUARD_SOULS`, `HELD_SOULS`) and the companions' with three mask tests where ten volatile compares stood: the
  frame with no blue soul costs fewer instructions than before this lane. `soma-boss-charge` passes again, and with it
  `soma-swing`, `soma-cost` and the blue souls' checks on both bases (VERIFIED). INFERRED: the bot's fight sits on a
  frame within a few cycles of Fusion's, as section 12 found for the swing; any lane adding per-frame work to
  `soma_update` should run it.

## 21. Built (round 5, the blue souls' lane): Witch, "Repels bullets with shield" (2026-11-20)

Canister 4's blue soul (section 3), the first companion on the drawer. Code `src/soma/blues.c` ("Witch"), three symbols
(`soma_a_witch_sheet`, `_palette`, `_sprite`); check `soma-souls-witch` (`-mars-demo`).

**Aria, read** (VERIFIED, `Skill_Witch_GiantGhost_Use` 0x0802F96C, the Giant Ghost's routine with its +0x1C 0; its touch
handler `sub_0802F8CC`; its bolt `sub_0802F7E8`; the box test `sub_080415A8`; its text, Aria's string table: "Repels
bullets with shield."): R calls it and R again sends it away (record +5 = 2), +4 = 3 (1 MP every 20 frames). Called: song
0x97, sheet 0x081DE958, colours 0x0820B598, sprite 0x0823693C (one 32 x 32 part a frame at (-8, -32), frames 0-3),
animation 0, guardians' base `gEwramData + 0x131C2` = 30 and their wait 10 (`sub_08042A54(2, 0xA)`), its box
(16, -32, 16, 32) of kind 7 with the touch handler. State 1 grows +0x28 by 0x2000 a frame and, once it is over 0xFFFF,
state 2 clears its box's bit 1 (live). The upkeep (`sub_0802DF2C`, every frame before state 3) ends it on R or at 0
MP: state 3 sets that bit again and shrinks 0x2000 a frame, then deletes it at 0. Each frame it takes his whole pixel,
feet and flip (bit 0x40, not inverted: its pictures face right). **Boxes are mirrored by their entity's flip**
(`sub_080415A8`: flipped, right = x - box x, left = right - (w - 1)): the shield's box is 16 to 32 px in front of him,
0 to 32 px up, either way. Kind 7 is in no damage switch (`sub_08041864` names 3, 5, 6, 9): the shield hurts nothing.
An enemy's attack meeting it calls the handler, which makes a bolt at the meeting point (`sub_0806B658`), its angle
from the shield's middle (his x; his feet - 16 less a random 0-3, `sub_0802D5EC(4)`) by `ArcTan2`, speed 4 px a frame
(Aria's sine, 16.16, times 4), song 0x98, its box (-4, -4, 8, 8) of kind 6 (a guardian's hit of base 30); its hit
handler `sub_08031F04` is a bare return, so it flies through what it hits, and it ends 24 px off the screen
(`sub_0806D128(e, 2)`; the margins at 0x08118D08: 8, 16, 24, 32, 48 ...). It draws sparkles as it flies (effect 5,
`sub_08045B44`), not read.

**Aria, measured** (VERIFIED, `blue_soul.py 5`: lane O2's run facing left, `build/soma-combat/blue-5/`, and this lane's
facing right, `--plan "RIGHT:2,none:10,R:3,none:20" --tag R`): from the press frame, +0x28 0x2000, 0x4000 ... 0x10000 on
frames 0-7, state 2 from frame 8; matrix 0 on frames 1-8 -2048, -1024, -682, -512, -409, -341, -292, -256 across
(negative: mirrored facing left) and the same positive down; from frame 9 one 32 x 32 entry at (148, 79) for his
(172.25, 111) facing left (x - 24: mirrored), at (171, 79) for his 179 facing right (x - 8: not mirrored); animation 0's
frames 0, 2, 1, 3, four frames each; MP down on frames 19, 39, 59, 79, 99, 119 (Aria's own MP return adding one at 27
and 91). Not measured: a shot meeting the shield (the castle's first rooms have none; read only).

**On the station** (VERIFIED by the check, vanilla and mars-demo, unless said):

- R calls it (MP left) and R again sends it away; 1 MP every 20 frames from the press frame (MP fell on frames 19 and
  39); its states 1 on frames 0-7 and 2 from 8 (`struct Wi` +0), its frame animation 0's at its count (the check: the
  tiles of each frame's entry are that frame's cell), mirrored facing left; the
  growth's hardware matrix 25 exactly Aria's matrix 0 on frames 1-8; from frame 10 its entries the frame's part about
  his whole pixel and feet, mirrored (as two 32 x 16 halves), the sheet's tiles and Aria's colours in the free slot
  (slot 8 in Sector 1 room 21). Its growth places the part's middle scaled about his feet: Aria's affine frames sit up
  to 3 px from that (its frame 8: (147, 82) where the plain frame after is (148, 79)), a picture difference for 8
  frames, as the knight's (section 9).
- **Its box hurts nothing** (step N: the room's sprite held in it 30 frames: no hit, no health lost).
- **Enemy shots:** while its box is live, every enemy shot (Fusion's secondary sprites by id: Hornoad, Kihunter,
  Namihe, Fune, Choot and Genesis spit, Sciser, Zeela, Sova, Yard and Evir projectiles, Zebesian beams (wall, ground,
  aqua), Arachnus's beam and fire ball, Dessgeega spike, Gadora beam, the Beam Core-X's four beams, Samus Eater spore,
  Nettori's plasma beam; not the SA-X's, lane S's) whose box meets the shield's is removed, and a bolt made at the
  middle of where they met, flying away from his x, 16 px over his feet (the random 0-3 left out), at 4 px a frame;
  song 0x98. The bolt hurts what it meets through `combat.c` `sc_blue_box` (base 30, `blue_touch`'s rule: every sprite
  a weapon of Samus's hurts, bosses on their scale; a sprite once every 11 frames, as Buer's wait 24 is a hit every 25)
  and flies on through it until 24 px off the screen. The check: a Hornoad spit put in the box is gone on the next
  frame, the bolt starts at the meeting point and moves -4, 0 a frame, hits the room's sprite 80 px ahead once for
  `(30 + 3 x (INT >> 1) + carried) / 10` (4 with INT 11), and is gone 70 frames on. The shot list is a reading of
  "bullets" (ASSUMED complete; a shot not on it passes the shield). **A real shot met:** on the MARS demo base the
  room's Space Pirate fires Zebesian ground beams (secondary sprite 0x3F, two pieces) at him; with the pirate held in
  front of him (step N) the piece in the shield's box was removed, the bolt flew back and hit the pirate once (VERIFIED,
  `soma-souls-witch-mars-demo`'s `n_log`); the other piece, outside the box, went on.
- R again: its box goes at once and it shrinks 8 frames affine (state 3), then is gone (state 0, G.on 0, no entry).
- **Elements** (for lane R's rule once merged): the bolt goes through `sc_blue_box`, which lane R's branch gives
  `soma_el_blue(G.blue)`; Witch's elements are not in lane R's measured table (ASSUMED none: its bolt sets none in the
  code read).
- **Taken:** `struct Wi` at 0x03006C16-0x03006C29 (state, its frame count, eighths of its size, the bolt's flag,
  shots repelled, G.starts at its call, facing, the bolt's place and speed in 1/256 px); the drawer's slot (16 of its
  64 tiles) and row while it is drawn; OAM matrix 25 while it grows or shrinks. No patch site. (The first commit put it
  at 0x03006C2A; the drawer's revision for Bone Pillar moved it.)
- **Mutations** (`SOMA_WITCH_MUTATE`), each recorded failing: `none` (`BLUES_MUT_NONE`: R calls nothing; 17 problems,
  `build/mut-witch-none/`), `back` (`BLUES_MUT_WI_BACK`: its box behind him; the shot not repelled, 6,
  `build/mut-witch-back/`), `norepel` (`BLUES_MUT_WI_NOREPEL`: shots pass the shield; 6, `build/mut-witch-norepel/`).

Not built: **the bolt's picture** (Aria's sparkles, effect 5 of the table at 0x085251A8, not read: the bolt flies
undrawn); one bolt at a time (a second shot repelled while one flies takes its place; Aria makes one entity a shot,
ASSUMED rare on the station); the random 0-3 px of its angle's origin.

## 22. Built (round 5, the blue souls' lane): Bone Pillar, "Radiates flame" (2026-11-20)

Canister 9's blue soul. Code `src/soma/blues.c` ("Bone Pillar"), one line in `souls.c` (`souls_o2_mode`: the pose),
three symbols (`soma_a_bp_sheet`, `_palette`, `_sprite`); check `soma-souls-bp` (`-mars-demo`).

**Aria, read** (VERIFIED, `SkillBonePillarUse` 0x0802E730, its flame `sub_0802E638`; text "Radiates flame."): held
(record +5 = 1), +4 = 30 (1 MP every 2 frames); deleted unless his flags & 0x1001A2 == 0x100000 (on his feet and not
busy: Final Guard's test). Called: sheet 0x081DC948, colours 0x0820B508, sprite 0x082362B8, the guardians' base 20
(`+0x131C2`) and wait 15 (`sub_08042A54(2, 0xF)`); he takes state 10 and animation 53 (Final Guard's pose; not its
guard, which is the flags word's 0x2000 that only Final Guard sets) and his flags 0x820 (no sideways speed). Each frame
the pillar stands at his whole pixel +-16 (in front) and his feet - 28, his flip copied, no box and no animation (its
frame 0). Its +0xD counts 5 frames: at 0 a flame from the pillar's place, speed (1.5 px a frame forward + his own
sideways speed, its table's turn + 1.25 down), second accelerations (1/64 forward, -0x1800/65536 down), its flip his;
the turns are Catoblepas's table at 0x080E1A64 (0, -1/8, +1/8; `soma_a_cato_vy`), its +0x26 counting 0-2. The flame:
animation 0 (frames 0, 1, 2 for three frames each, 3 and 4 four, 5 three, 6 and 7 two: 24), box (-10, -10, 20, 20) of
kind 6, +0xD 26 counted down from its first frame (25 frames), then deleted. Song 0x91 with the first of each five
flames (the pillar's +0xB at 0) and, by Aria's random, half the time with the third.

**Aria, measured** (VERIFIED, `blue_soul.py 10 --plan "R:70,none:20" --walk 20 --tag H`, the castle's 00-00 facing
left, `build/soma-combat/blue-10H/`): R held from frame 0: his state 10, animation 53; MP 80 to 79 on frame 1 and one
every 2 frames after; the pillar at (-16.25, -28.0) about his place (his whole pixel - 16), flip 0x60; flames made on
frames 0, 5, 10 ... at most five at once, each 25 frames (its +0xD 25 to 1), its frame Aria's animation 0 at its age,
box (-10, -10, 20, 20), places the formula above gives to within the spike's 1/1000 px for all three turns and all 25
frames (75 places, compared in this lane's notes). Let go on frame 70: the pillar and every flame gone on that frame,
his state 0 on frame 71.

**On the station** (VERIFIED by the check, vanilla and mars-demo, unless said):

- Held (`blues_step`): out while R is held, he has MP and Final Guard's test passes (`souls.c souls_held_off(7)`);
  1 MP every 2 frames from frame 1 (MP fell on frames 1, 3, 5 ... 49). His pose: `struct Dk` +4 = 2, Final Guard's
  (no control, animation 53; `souls_o2_mode` keeps it for Bone Pillar too), not its guard (that one tests the soul):
  he neither moves nor turns with RIGHT held (the check, 10 frames).
- The pillar (frame 0) 16 px in front of his whole pixel and 28 over his feet, and a flame every 5 frames from it,
  each moving as Aria's (the formula: x0 + m vx + a m (m + 1) / 2 after m frames), its frame Aria's animation 0 at its
  age, 25 frames: the check compares every OAM entry of its slot's row on frames 2-49 with the pillar's and each live
  flame's parts at Aria's measured places (floored), mirrored facing left; tiles the sheet's cells, its row Aria's
  colours. Its six cells (16 x 16 at (0, 0), (16, 0), (0, 16); 32 x 32 at (32, 0), (64, 0), (96, 0)) take 60 of the
  slot's 64 tiles: the drawer's cell sharing makes frames 3-5 (one cell, flipped) one copy. At most 10 entries.
- Each flame's box (20 x 20 about its place) to the sprites through `sc_blue_box` (base 20, a sprite once every 16
  frames: the room's sprite in their path was hit on frames 0, 16 and 32, each `(20 + 2 x (INT >> 1)) / 10`).
- Let go: G.on 0, his pose gone, the pillar and every flame gone at once.
- **Elements:** lane R's measured table names Bone Pillar's hits Flame (`soma_el_blue`), which `sc_blue_box` takes
  once merged.
- **Taken:** `struct Bp` at 0x03006C16-0x03006C3F (state, the next flame's count, flames made, facing, the pillar's
  place, boxes put, five flames: start, age, turn and facing); the drawer's slot (60 tiles) and row. No patch site.
- **Mutations** (`SOMA_BP_MUTATE`), each recorded failing: `none` (`BLUES_MUT_NONE`), `nopose`
  (`BLUES_MUT_BP_NOPOSE`: not Final Guard's pose), `harmless` (`BLUES_MUT_BP_HARMLESS`: the flames hurt nothing).

Not built: the random song with the third flame; a flame's own sideways speed from his (he stands still in the pose,
so Aria adds 0; INFERRED).

## 23. Built (round 5, the blue souls' lane): Cagnazzo, "Punches enemies" (2026-11-20)

Canister 10's blue soul. Code `src/soma/blues.c` ("Cagnazzo"), three symbols (`soma_a_cag_sheet`, `_palette`,
`_sprite`); check `soma-souls-cag` (`-mars-demo`).

**Aria, read** (VERIFIED, `SkillCagnazzoUse` 0x0802E4EC; text "Punches enemies."): R calls it and R again deletes it at
once (record +5 = 2), +4 = 5 (1 MP every 12 frames). Called: sheet 0x081DC144, colours 0x0820B4E4, sprite 0x082361A4,
animation 0 looped (16 entries, 40 frames), song 0x1AA, the guardians' base 12 and their wait 20 (`sub_08042A54(2,
0x14)`), its box (10, 5, 20, 20) of kind 6 set once and live on every frame. Each frame the fist stands at his whole
pixel +-16 (in front) and his feet - 32, his flip copied (its pictures face right). **Its box is mirrored with it**
(`sub_080415A8`): 26 to 45 px in front of him, 8 to 27 px over his feet, a fist pummelling what stands before it
(section 19 read it unmirrored, "over his own body").

**Aria, measured** (VERIFIED, lane O2's `blue_soul.py 11`, facing left, `build/soma-combat/blue-11/`): the fist at
(-16.25, -32) about his place from the press frame; animation 0 from the press frame (frames 0, 0, 12, 12, 1, 1, 2 x 4
...); MP 80 to 79 on frame 11. Not measured: a hit (read only).

**On the station** (VERIFIED by the check, vanilla and mars-demo): R calls it, R again: gone at once; its count from
the press frame, MP on frames 11, 23, 35; its OAM entries on frames 2-39 Aria's parts of animation 0's frame (one or
two parts, a 32-tall one as halves) mirrored about his whole pixel - 16 and feet - 32, tiles and colours Aria's; its box
to the sprites through `sc_blue_box` (base 12, a sprite once every 21 frames): the room's sprite 35 px in front and 17
up was hit on frames 0, 21 and 42, each `(12 + 1 x (INT >> 1)) / 10`; 35 px behind him, never. Lane R's table: its
hits have no element (`soma_el_blue` 0). **Taken:** `struct Cg` at 0x03006C16-0x03006C1B; the drawer's slot (at most 20
tiles) and row. **Mutations** (`SOMA_CAG_MUTATE`), each recorded failing: `none` (`BLUES_MUT_NONE`), `back`
(`BLUES_MUT_CG_BACK`: the box unmirrored, section 19's reading: over his body; step P, 1 problem). The others: `none` 7
problems, Bone Pillar's `none` 8, `nopose` 4, `harmless` 1 (step F), Witch's again on the revised drawer: `none` 17,
`back` 6, `norepel` 6 (`build/mut-<check>-<name>/`).

## 24. Built (round 5, the blue souls' lane): Big Golem, "Punches enemies" (behind him) (2026-11-20)

Canister 12's blue soul. Code `src/soma/blues.c` ("Big Golem"), three symbols (`soma_a_bg_sheet`, `_palette`,
`_sprite`); check `soma-souls-bg` (`-mars-demo`).

**Aria, read** (VERIFIED, `SkillBigGolemUse` 0x08031ACC): R calls it and R again deletes it at once (record +5 = 2),
+4 = 5 (1 MP every 12 frames). Called: sheet 0x0825FB1C, colours 0x082664B8, sprite 0x082677B8, animation 0 looped
(71 frames), song 0x1A6, the guardians' base 30 and wait 60 (`sub_08042A54(2, 0x3C)`), affine, its count 32. It grows
as Shadow Knight does (+0x28 by 0x1000, +0x2C by 0x800 a frame) until its count runs out (state 2, frame 32). In state 2,
the frame his weapon's attack entity exists (`gEwramData + 0x1311C`), animation 1 (the punch, 64 frames; its frames
15-19 carry boxes) and state 3; song 0xC5 at the animation's 5th entry (+0x6E == 4: its frame 22); at its end state 2
and animation 0 from its start. Each frame it stands at his whole pixel - 12 (+ 12 with his flip, facing left), his
feet - 4, his flip copied (its pictures face right). **Section 19's "not the soul sheets' form" was wrong:** its sheet
has the same 4-byte header (00 04 10 04) and 16 tiles a row (VERIFIED, read from the ROM), so the drawer takes it as is.

**Aria, measured** (VERIFIED, `blue_soul.py 12 --plan "R:3,none:40,B:3,none:60" --shots 20,70,85 --tag P`, the castle's
00-00 facing left, `build/soma-combat/blue-12P/`): the golem at (+11.75, -4) about his place (his whole pixel + 12)
from the press frame; matrix 0 on frames 2-32 -0x1000000 / (0x1000 f) across (to -256 on frame 16) and 0x1000000 /
(0x800 f) down (to 256 on frame 32); on frame 1 (the press frame's) +4096, 8192: its flip is copied after its matrix is
set, so its first frame is drawn unmirrored; MP on frames 11, 23, 35 ...; B on frame 43: state 3 that frame, frame 15
and its box on frame 70 (27 frames on); its OAM entries from his x + 0 to + 46 and the punch's box 30 to 95 px to his
right. **It stands behind him and punches behind him** (the screenshot `blue-085.png`: the golem's fist to the right of
him while he faces left). Section 19's "reaching 61-86 px before him" is corrected by this run.

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- R calls it, R again: gone at once. States 1 for 32 frames then 2; its frame animation 0's at its count; MP on frames
  11, 23, 35; the growth's hardware matrix 25 Aria's on frames 2-31; its OAM entries on frames 34-59 its frame's parts
  mirrored about his whole pixel + 12 and feet - 4 (behind him, facing left), tiles and colours Aria's.
- On any frame `sc_swing_clock()` runs in state 2 (a weapon's swing, as the knight) it punches: by its own count,
  state 3 for 64 counts, its frames animation 1's, then state 2 at animation 0's start; song 0xC5 at count 22. The
  frame's box, mirrored with it, to the sprites through `sc_blue_box` (base 30, a sprite once every 61 frames): the
  room's sprite 50 px behind him and 18 up was hit once, 27 frames after the press (as Aria's frame 15), for
  `(30 + 3 x (INT >> 1)) / 10`; 50 px in front of him, never.
- Not built: Aria's first frame drawn unmirrored (1/16 x 1/32 of its size, one frame).
- **Elements:** not in lane R's measured table (ASSUMED none until `aria_rule.py` measures it).
- **Taken:** `struct Bg` at 0x03006C16-0x03006C1F; the drawer's slot (its widest frame 30 of the 32 columns, 60
  tiles) and row; OAM matrix 25 while it grows. No patch site.
- **Mutations** (`SOMA_BG_MUTATE`), each recorded failing: `none` (`BLUES_MUT_NONE`; 13 problems), `idle`
  (`BLUES_MUT_BG_IDLE`: it never punches; 5), `front` (`BLUES_MUT_BG_FRONT`: its punch in front of him; 3: no hit
  behind, a hit in front), `build/mut-bg-<name>/`.

## 25. The blue souls' lane: what remains, and Creaking Skull as read so far (2026-11-20)

Built in round 5 on the drawer (sections 20-24): Witch, Bone Pillar, Cagnazzo, Big Golem; with Great Armor, Alura Une,
Final Guard and Medusa Head (17, 18), Shadow Knight (9), Catoblepas (`m8-soma-mode.md` 61) and the round-2 souls, the
blue souls left are, in canister order: **Creaking Skull** (14), **Persephone** (16), **Devil** (18) with Manticore (19)
and Curly (20), **Sky Fish** (21), **Imp** (22), **Alastor** (23), **Death** (24). Section 19's table holds what O2
measured of each. Creaking Skull stays out of the logic's Wave Beam count until it is built (lane P's rule; built by lane O2c: section 27).

How a next one goes on the drawer: three `symbols.txt` lines (sheet after its 4-byte header, colours after theirs,
sprite), a `CD_GFX` row with the function giving its objects from its own state (`struct Cd` +0x16 on, 42 bytes; and
since 2026-11-20 IWRAM 0x03006E00-0x03006E3F, given by the coordinating session for companions with more pieces), its
step in `blues_step`, its bit in `BLUES_BUILT` in both `blues.c` and `combat.c`, a check in the form of
`soma-souls-cag`/`-bg` (frames, MP, OAM against Aria's parts, tiles, colours, its box against the room's sprite, a
mutation per step). Measure facing right too where its placement depends on his flip: Aria mirrors every box by its
entity's flip (`sub_080415A8`), which section 19 did not apply (Cagnazzo, Big Golem).

**Creaking Skull, read so far** (`SkillCreakingSkullUse` 0x08030A24, `sub_08030650`, `sub_08030754`; not measured
beyond lane O2's run): toggled (record +5 = 2), +4 = 5. Called: sheet 0x081E1970, colours 0x0820B670, sprite
0x0823767C; it makes four pieces with `sub_0802DD00`: three `sub_08030754` (the neck: each takes its own index at
+0x31, its frame from the byte table 0x080E1AF8 by that index, and an angle +0x2C from the current script record, which
it then turns toward the next record's angle over the record's count (+0x2E the step, `__divsi3`)), and one
`sub_08030650` (the skull: box (-16, -16, 32, 32) of kind 6, live only while the parent's +0x31 is set, i.e. while a
script runs; its distance from its parent alternates 0x30 and 0x10 each frame (+0xD's low bit), its angle the parent's
+0x2C, mirrored by his flip: x = parent + r cos, y = parent + r sin with Aria's 16.16 sine). The guardians' base 40
(0x131C2 = 0x28), wait 30 (`sub_08042A54(2, 0x1E)`); grows (+0x28 by 0x1000 a frame) to state 2. Scripts: 0x084F13DC
(waiting) and 0x084F13E8 (attacking, chosen the frame his weapon's attack entity exists, as the knight), each a list of
record pointers, each record {u8 count, ..., u16 at +2 its value for +0x31}; song 0x9B at the attacking script's 4th
record; the parent stands at his whole pixel and his feet - 20. Still to read: `sub_08030754`'s states 2-4 to their end,
the scripts' records in full, and the angle table 0x080E1AA8 (its +0x2C at the start); then measure with
`blue_soul.py 14` facing both ways with a swing.

## 26. Round 5: the blue souls' songs (the lead, 2026-11-20: "Souls don't make sounds like they are supposed to")

The coordinating session's note (00-lead-directives.md 2026-11-20, "Sounds"): each blue and yellow soul this lane builds
plays Aria's songs, and lane O2's of round 5 are checked for theirs. Code: `blues.c` (`song`, `blues_held_begin`,
`blues_ga_frame`, `blues_au_full`), one line each in `combat.c` (`guard_step`, a held soul's first frame) and `souls.c`
(the knight's call, Great Armor's frame, Alura Une's heal), and `sound.c` (`soma_snd_as`, lane E's file: below).

**Aria, read** (VERIFIED, every `PlaySong` in each routine): Shadow Knight 0x1A6 as it comes; Witch 0x97 as it comes,
0x98 for each bolt; Bone Pillar 0x91 with the first of each five flames (and, by Aria's random, half the time with the
third); Cagnazzo 0x1AA; Big Golem 0x1A6 as it comes, 0xC5 at its punch's 5th entry; Great Armor 0x94 on each 32nd
frame of its count and, by Aria's random, half the time on the 16th between; Alura Une 0x140 at each heal and, after a
heal that leaves his HP at its maximum, 0x1AC one time in eight (Aria's random & 0x3F <= 7); Final Guard 0x1A7 as it
comes (and 0x13B on a blocked hit: lane O2's); Medusa Head 0x8C as it comes. **The flag yellows have none of their
own:** Succubus's heal is `sub_08021FEC` (the recovery mark: no song), Peeping Eye's sparkle `sub_08045CEC`, Dead
Warrior's throw the red soul's own, Erinys and Flesh Golem nothing (read).

**On the station** (VERIFIED by the checks, vanilla and mars-demo, through `sound.c`'s count of songs started and the
last one's id): Shadow Knight 0x1A6 on the press frame (`soma-souls-sk`), Witch 0x97 on the press frame and 0x98 when
the shot is repelled (`-witch`), Bone Pillar 0x91 on frames 0 and 25 (`-bp`), Cagnazzo 0x1AA (`-cag`), Big Golem 0x1A6
and 0xC5 at the punch's count 22 (`-bg`), Great Armor 0x94 on frames 15 (the random half) and 31, Alura Une 0x140 on
frames 16, 33, 50 and 67, Final Guard 0x1A7 and Medusa Head 0x8C on the press frame (`-blue`). Not checked in an
emulator: Alura Une's 0x1AC and the random halves (their source: Fusion's frame counter mixed as the LEVEL UP sign
seeds its own, ASSUMED close enough in rate; not Aria's sequence); Bone Pillar's random third.

**Found and repaired: Aria's player 1.** Alura Une's heal song (0x140, built by lane O2) and Great Armor's (0x94) are
on Aria's music player 1, which `sound.c`'s `group_of_player` maps to no Fusion group: `play` refused both, so Alura
Une's heal had never sounded on the station (VERIFIED: no song started at its heals before this change). `sound.c`
gains `soma_snd_as(id, player)`, which plays a song on another Aria player's group (`play` passes none, so every other
sound is as before); `blues.c` plays those two on player 2's group (group 3), the one Witch's and Bone Pillar's songs
use. **Reading, for lane E (sound.c) and the lead:** whether player 1's songs belong on that group; other souls or
sounds on Aria's player 1 are refused the same way (not surveyed).

- **Taken:** IWRAM 0x03006E00-0x03006E01 (Great Armor's count and the call it counts from). No patch site.
- **Mutation** `nosongs` (`BLUES_MUT_NO_SONGS`), recorded failing: `soma-souls-bg` (2 problems: its two songs) and
  `soma-souls-blue` (4: Great Armor's, Alura Une's, Final Guard's, Medusa Head's).

## 27. Built (round 5, lane O2c): Creaking Skull, its neck of bones and its bite (2026-11-20)

Lane O2c continues the blue souls' lane (O2b, sections 20-26; its context ran out) and numbers its sections from 27.
Canister 14's blue soul, the twelfth soul of his logical Wave Beam. Code `src/soma/blues.c` ("Creaking Skull", and
the drawer's turned objects `cd_draw_rot`), one bit in `combat.c` (`BLUES_BUILT`), six symbols (`soma_a_cs_*`);
check `soma-souls-cs` (`-mars-demo`). `tools/soma_logic.py` `WAVE_BUILT` now counts it (lane P's rule: a Wave Beam
soul counts once built; its bite meets a gate's switch as every soul's box does, `combat.c` `blue_touch`).

**Aria, read** (VERIFIED, `SkillCreakingSkullUse` 0x08030A24, its neck `sub_08030754`, its bite `sub_08030650`, the
matrices `sub_0803E058`, `sub_0803E968`, `sub_0803E86C`, `sub_0803E8FC`): R calls it and R again deletes it with its
pieces (record +5 = 2), +4 = 5 (1 MP every 12 frames). Called: sheet 0x081E1970, colours 0x0820B670, sprite 0x0823767C
(frame 0 the head, two 32 x 32 parts; frames 1 and 2 one each), the guardians' base 40 and wait 30. Its main entity
stands at his whole pixel and feet - 20 each frame and is not drawn; **its flip is the opposite of his at the call and
is never set again**. Its scale +0x28 grows 0x1000 a frame from the call (0x10000 on frame 15, state 2 on 16). It runs
**scripts of records** (0x080E1AA8 on, 8 records of 10 B: u16 frames, u16 the bite, u16 an angle per neck piece): the
waiting script (records 0, 1) and the attacking one (0, 2, 3, 4, 5, 6, 7, 0), chosen on the first frame his weapon's
attack entity exists while +0xC allows it (+0xC is set each time the waiting script begins); **the attacking script
starts at the record index the waiting one had reached** (+0xB is not reset); after a script's last record two frames
pass before the waiting script loads its first. Song 0x9B as the attacking script's record 3 ends. Three neck pieces
(indices 0-2, sprite frames 2, 1, 0 by the table 0x080E1AF8): on a record's first frame each takes the step
`(s16)(angle - its angle) / frames` and adds it each frame (records follow each other before its snap to the target
runs, so the rounding is kept); each is placed from the piece before it (the first at the main) by its radius
(0x080E1AFC: 0, 24, 30) times the scale, along that piece's angle - 0x8000 (or minus it when flipped), and drawn turned
by its own angle (negated when flipped) with an OAM matrix of its own: `(cos, sin; -sin, cos) / scale` in Aria's 8.8
arithmetic, its first row negated when flipped. A fourth entity is the bite, undrawn: while the record's bite is set
(records 5 and 6: 18 frames), 48 and 16 px by turns (48 first) beyond the head along the head's direction, a 32 x 32
box of kind 6 (a guardian's hit).

**Aria, measured** (VERIFIED, `blue_soul.py 14 --plan "R:3,none:40,B:3,none:150" --tag S` facing left and
`--plan "RIGHT:2,none:10,R:3,none:30,LEFT:2,none:30,R:3,none:20" --tag T` facing right then turning; the castle's
00-00; `build/soma-combat/blue-14S/`, `blue-14T/`; the spike now records every matrix the new entries name): a model of
the reading above (the check's `Model`) gives Aria's three angles, three places and the bite's place on every frame of
both runs (196 and 64 frames, to the spike's 1/100 px), the bite live on frames 99-116 after B on 43, MP down every 12
frames from the press. Facing left the neck reaches **in front of him** (section 19's "behind him" read it unmirrored);
called facing right it reaches right and **stays there when he turns** (T: LEFT on frame 45, the pieces still to his
right). R again: the main and every piece gone on that frame. The OAM matrices are the reading's on every frame of both
runs; the entries' places (each part's middle the floor of the piece's 16.16 place plus the forward matrix times the
part's middle) match on every full-size frame and on 42 of 51 growing frames (a part 1 px off on the 9 others:
the drawing routine Aria reaches through 0x03004560 was not read).

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- R calls it, R again: gone at once; MP on frames 11, 23, 35. Its state, record index and count, scale, the three
  angles and the places of the pieces about the first one equal the model's step by step from the call, through the
  waiting script (W, 40 frames: the room's sprite held at the head, no hit) and an attack (A: B, from the record index
  reached), 271 steps; the bite live on 18 steps; 0x9B once as record 3 ends. Called facing right (R step): the model
  mirrored for 40 steps, and its side kept after he turns left.
- **Drawing (the drawer's turned objects):** each piece is a `CD_ROT` object: its 16.16 place (the first piece's at
  his place when drawn, as the drawer's other companions), its angle and a matrix. Each 32 x 32 part is drawn as its
  two 32 x 16 halves (the slot's layout, section 20), **affine double size** so that no turn clips them, each half's
  middle at the floor of the piece's place plus Aria's forward matrix times the half's middle (mirrored, x negated):
  the check compares every entry of its row on frames 2-70 with that, and each piece's hardware matrix with Aria's for
  its angle and scale. Aria clips its square parts at their corners when turned; the halves do not (a picture
  difference). Its four cells (eight halves) fill all 64 tiles of the slot; tiles the sheet's, its row Aria's colours.
- **Matrices:** the head's is 25 (the companions' own); the two other pieces take the matrices of the two highest
  Fusion sprite slots that hold no sprite that frame (Fusion turns a sprite with its own slot's matrix, `mf`
  `sprite.c` `SpriteDraw`; slots 0-16 only in Main Deck room 13, where lane S's mirror uses 17-23). No free slot: that
  piece is not drawn (INFERRED rare: a room with 23 sprites). ASSUMED: no sprite is made after the soul's drawing and
  drawn turned in the same frame (one frame's wrong picture at worst).
- The bite's box through `sc_blue_box` (base 40, a sprite once every 31 frames), with lane R's rule and Creaking
  Skull's elements (`elements.c` `BLUE_EL[14]`: none, read by lane R): the room's sprite held at the head was hit once
  per attack for `E.rule((40 + 5 x (INT >> 1)), none)` / 10.
- Not built: the bite's place uses his place as the frame's step reads it, before his own move of the frame (one frame
  behind while he walks; its picture is not). Aria's growing frames' 1 px differences (above).
- **Taken:** `struct Cs` at 0x03006C16-0x03006C37 (in O2's range, the companion's own state); `struct CsPos` at
  IWRAM 0x03006E04-0x03006E23 (the lane's second range, after Great Armor's two bytes): the pieces' and the bite's
  16.16 places. The drawer's slot (all 64 tiles) and row; OAM matrix 25 and, while it is drawn, the matrices of two
  empty Fusion sprite slots. No patch site.
- **Mutations** (`SOMA_CS_MUTATE`), each recorded failing (`build/mut-cs-<name>/`): `none` (`BLUES_MUT_NONE`, 11
  problems), `idle` (`BLUES_MUT_CS_IDLE`: it never attacks; 4), `harmless` (`BLUES_MUT_CS_HARMLESS`: the bite hurts
  nothing; 2), `nosongs` (`BLUES_MUT_NO_SONGS`; 1: no 0x9B).
- Frame time: the drawer's frame with no companion out gained nothing measurable; `soma-boss-charge`, `soma-swing`,
  `soma-cost` and every companion check passed on both bases after this change (VERIFIED, one run of 19 checks).

**Merged first** (round 5's integration, 4870095): every blue soul's song goes through lane I's `soma_snd_song` (its
own Aria player's group), not `soma_snd_menu` (lane E's menu group 5 since 17b83b1); this lane had found the same
and took lane I's version.

## 28. Built (round 5, lane O2c): Persephone, the maid who takes enemies' HP (2026-11-20)

Canister 16's blue soul. Code `src/soma/blues.c` ("Persephone"), one bit in `combat.c` (`BLUES_BUILT`), three
symbols (`soma_a_pe_sheet`, `_palette`, `_sprite`); check `soma-souls-pe` (`-mars-demo`).

**Aria, read** (VERIFIED, `SkillPersephoneUse` 0x080300A4, its box's handler `sub_08031F28`, its frame's box
`sub_0802E1D0`, the held sound `sub_08013DA8` and its stop `sub_08013E18`): held (record +5 = 1), +4 = 15 (1 MP every 4
frames). Called: sheet 0x081E0968, colours 0x0820B628, sprite 0x08237464 (frames 0-3, each with the box (16, -24, 16,
16)), animation 0 looped (frames 0-3, eight frames each), song 0x9C as a held sound (played once, kept in Aria's list of
four), the guardians' base 10 and wait 20. Each frame it stands at his whole pixel and feet with his flip (its pictures
face right). Its box is a guardian's hit (kind 6) **whose handler gives him 5 HP** (`sub_08021FEC(5)`, Succubus's heal,
section 15) when the box it meets is of kind 8, the kind 132 of Aria's routines give their bodies (an enemy's body,
INFERRED from that count). Let go (or MP gone): 0x9C stopped (`PlaySong(id | STOP_SONG)`), state 3 for 16 frames where it
stands, no longer animated or turned, drawn every other frame (its +0xF 1), its box still live; then deleted.

**Aria, measured** (VERIFIED, `blue_soul.py 16 --plan "R:60,none:30" --tag H`, the castle's 00-00 facing left,
`build/soma-combat/blue-16H/`): the maid at (-0.25, 0) about his place (his whole pixel, his feet), mirrored, frame 0
on frames 0-7, 1 on 8-15, 2, 3, then 0 again on 32; its box set (+0x72 bit 1 clear) from frame 8, the first change of
frame; MP down on frames 3, 7, 11 ... 59; his own animation 25 while held until frame 57, then 0 (not used here). Let go
on frame 60: state 3 with its count 15 to 0 on frames 60-75, its entries on the screen on 61, 63 ... 75 (every other
frame), gone on 76. Not measured: a hit and its heal (the castle's first rooms have no enemy; read only).

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- Held (`blues_step`): out while R is held and he has MP; 1 MP every 4 frames from the press (MP fell on frames 3, 7,
  11, 15 ...); 0x9C on the press frame; its frame animation 0's at its count; its OAM entries on frames 2-49 its frame
  before's parts (a 32-tall part as halves) mirrored about his whole pixel and feet (facing left); tiles the sheet's,
  its row Aria's colours. Its four frames' cells take 20 of the slot's 32 columns.
- Its box (the frame's, mirrored with it) live from its first change of frame (count 8), through `sc_blue_box` (base
  10, a sprite once every 21 frames; lane R's `BLUE_EL[16]`: none) and **5 HP for him on each frame that box hurt a
  sprite** (combat.c's count of blue hits; capped at his maximum; the HUD's mailbox as Succubus's heal): the room's
  sprite held in it 45 frames was hit on frames 0, 21 and 42 and he gained 15 HP.
- Let go: state 3 for 16 frames where it stood, drawn on the first and every other frame after, then gone; 0x9C stopped
  by `sound.c` `soma_snd_soul_stop` (lane O's stop of a held song; not checked in the emulator).
- Not built: his animation 25 while it is held (whether Aria holds him still was not measured); two sprites hurt on one
  frame heal 5, where Aria's handler would heal 5 for each (ASSUMED rare).
- **Taken:** `struct Pe` at 0x03006C16-0x03006C21 (state, count, fade, facing, box live, frame, G.starts, heals, its
  place); the drawer's slot (40 of its 64 tiles) and row. No patch site.
- **Mutations** (`SOMA_PE_MUTATE`), each recorded failing (`build/mut-pe-<name>/`): `none` (`BLUES_MUT_NONE`, 12
  problems), `noheal` (`BLUES_MUT_PE_NOHEAL`: its hits heal nothing; 1), `nofade` (`BLUES_MUT_PE_NOFADE`: gone at once
  when let go; 2), `nosongs` (`BLUES_MUT_NO_SONGS`; 1).

**For the lead: Persephone's drain on the station.** Built as Aria's (option 1); the lead may choose another:

1. As Aria: 5 HP for each hit of its box (a sprite every 21 frames), whatever the sprite. Every sprite of the station
   heals him, the X parasites and the bosses too, while R is held and MP lasts (1 MP every 4 frames: 5 HP every 21
   frames for 5 MP from one sprite; more with several).
2. As Aria, but only from sprites with health (not the X parasites floating free, nor a boss's armoured parts).
3. Heal the damage it dealt instead of a flat 5 (its base 10 is low: about 1-3 HP a hit at his INT).
4. No heal on the station (the maid only hits).

## 29. Round 5, lane O2c: Devil, Manticore and Curly measured, not built; their elements set (2026-11-20)

**Aria, read** (VERIFIED, `Skill_Devil_Manticore_Curly_Use` 0x0802EFB0): one routine for the three, its record's +8
the variant (0 Devil, 1 Manticore, 2 Curly); held (+5 = 1), +4 = 30 (1 MP every 2 frames). It ends at once while his
flags & 0x81A2 (busy, in the air ...). It sets his state (+0x10 | 0x21) and waits for his own state machine's step
3 (`gEwramData + 0x13110` -> +0xB), then reads the variant's row of the table 0x080E1A74 (12 B: +0 the routine of its
pieces, +4 u16 the guardians' base, +6 u16 the elements, +8 u16 its song): Devil 60, Slash, 0x1B1; Manticore 70,
none, 0x1B2; Curly 50, Slash, 0x1B0 (0x19F instead when `sub_080213F4` says so, not read); its box (-24, -64, 48, 68)
about him, a guardian's hit, wait 15. **His body is the demon**: Aria's player state 9 with the transformation's own
animations, and its rush is his own movement in that state (his player code, not this routine).

**Aria, measured** (VERIFIED, `blue_soul.py 18|19|20 --plan "R:90,none:40" --tag E`, the castle's 00-00 facing left,
`build/soma-combat/blue-18E/` ...): R held: his state 9 from the press frame; animation 25 (frame 0), then the
transformation (Devil 32 for 46 frames, 33 for 12; Manticore 32, 43; Curly 32, 76); on frame 59 its box live and the
base and elements set (`+0x131C2` 60 / 70 / 50, `+0x131C4` 1 / 0 / 1), the rush's animation (34 / 42 / 75) and its
pieces (afterimages `sub_0802ECF5`, sparks `sub_0802EDD5`); he moves forward and faster (Devil: x 172.25 on frame 59,
163.75 on 75, 141.25 on 90). Let go on frame 90: the box and pieces gone, the return animation (35 / 44 / 77) for 13
frames, his state 0 on frame 103. MP down by 1 every 2 frames from frame 1.

**Elements set** (lane R's `elements.c` `BLUE_EL`, at the coordinating session's request): 18 Devil Slash, 19 Manticore
none, 20 Curly Slash (lane R's measure held R 40 frames, before frame 59 sets them).

**What the station needs, not built by this lane:** his body drawn as the demon from Aria's player animations 32-35,
42-44 and 75-77 (lane E's drawing of his body: `soma_gfx.c`, which draws his Aria frames by animation), his state 9
(no control; the rush's speed curve to be measured frame by frame), the box through `sc_blue_box` with the variant's
base and wait 15 (cool 16), the afterimages (drawn copies of his body: lane E's OBJ budget), the songs. Proposed order:
lane E gives `soma_gfx.c` a hook to draw an Aria player animation by id while a soul holds his pose (as Final Guard's
`struct Dk` +4 = 2 holds animation 53), then this lane's `blues.c` runs the state and box.

## 30. Round 5, lane O2c: Sky Fish measured, not built: a choice for the lead (2026-11-20)

**Aria, read** (VERIFIED in part, `SkillSkyFishUse` 0x0802F1A4; lane O2's reading in section 19): held (+5 = 1), +4 = 60
(1 MP a frame). It ends while his flags & 0x1A2 (busy, in the air). Called: sheet 0x081DD950, colours 0x0820B550,
sprite 0x08236868, song 0x99; a prayer state with its own entity (its sparkles, effect `sub_08045B44` by Aria's sine);
then the player block's `gEwramData + 0x1325C` bit 0 and a random part, the timed rise of STR and LCK (section 19,
read; its duration and size not read).

**Aria, measured** (VERIFIED, `blue_soul.py 21 --plan "R:150,none:60" --tag H`, `build/soma-combat/blue-21H/`): his
animation 25, then 9 (kneeling) from frame 2, then 52 (praying) from frame 17 with its entity in state 2; MP down by one
a frame from 80 to 0 on frame 81; the entity's state 5 at frame 81, his animation 10 (standing up) on 82 and 0 on 88.
R let go after 3 frames: no prayer (its entity gone on frame 4). Not measured: his STR and LCK after the prayer.

**For the lead: Sky Fish's prayer on the station.** It costs all of his MP while he kneels still, and gives a timed
STR and LCK rise. Options:

1. As Aria: he kneels and prays while R is held (no control), 1 MP a frame; when his MP runs out the rise starts: STR
   raises his swing's damage on the station; LCK has no use on the station (no drops; Aria's LCK also weighs critical
   hits, not ported), so only STR counts.
2. As Aria, with LCK given a station meaning (for example the chance of an energy or missile drop from a killed sprite).
3. Not built on the station (the soul does nothing, as the flag yellows with nothing to act on, section 15).

This lane did not build it; the measurement above is for the lane that does once the lead has chosen.

## 31. Round 5, lane O2c: Imp, Alastor and Death, not reached (2026-11-20)

The lane's context ran out after sections 27-30. What is known is section 19's table (lane O2's measurements); the
next lane reads `SkillImpUse` 0x080310AC, `SkillAlastorUse` 0x080314AC and `SkillDeathUse` 0x08030518, measures each with `blue_soul.py N` facing both ways (Alastor attacks on a trigger
not met in 125 frames: try with a swing and with an enemy, `--arrival`), and builds them on the drawer as sections 21-28
do. Their elements are in lane R's `BLUE_EL` (Imp Slash and Dark and Alastor Slash, read; Death Slash, measured). IWRAM left for them: `struct Cd` +0x16..+0x3F (one
companion at a time) and 0x03006E24-0x03006E3F.

## 32. Built (round 5, lane O2d): Imp, the familiar that flies at enemies (2026-11-20)

Lane O2d continues the blue souls' lane after lane O2c (sections 27-31) and numbers its sections 32 on (Imp 32,
Alastor 33, Death 34). Canister 21's blue soul (`m8-soma-pickups.md`: Sector 5 room 22). Code `src/soma/blues.c`
("the familiars" and "Imp"), `combat.c` `sc_blue_target` and one bit in `BLUES_BUILT`, three symbols
(`soma_a_imp_sheet`, `_palette`, `_sprite`); check `soma-souls-imp` (`-mars-demo`); the model
`tools/emu_checks/_familiar.py`; spike `tools/spikes/soma-souls/familiar_model.py`.

**Aria, read** (VERIFIED, `SkillImpUse` 0x080310AC and what it calls: `sub_0806CD38`, `sub_0806CD78` (the player's
16.16 place), `sub_0806E43C` (a move toward a point), `sub_0806E3F8` (a distance), `sub_0806D3D8` (a move by speed),
`sub_0802D484` (the nearest tracked enemy), `sub_0802E1D0` (the frame's box), `sub_0802DF2C` (the upkeep), `sub_08068CDC`):
R calls it and R again sends it away (record +5 = 2), +4 = 3 (1 MP every 20 frames). Called: song 0x19E, sheet
0x081E317C, colours 0x0820B6DC, sprite 0x08237AC4, animation 0 looped (frames 2, 3, 4 three times, then 5: 61 frames;
frames 2-5 each carry a box), the guardians' base 15 (`gEwramData + 0x131C2`), elements 0x11 (`+0x131C4`: Slash and
Dark), wait 60 (`sub_08042A54(2, 0x3C)`); it starts at his whole pixel and feet - 16 with his flip, rising 0.25 px.
Its home is his 16.16 place 40 px up. States:

- 2 (home): by chance (`RandomNumberGenerator & 0xFF` = 0) state 4; else a move toward home by its whole-pixel distance
  (the BIOS's `Sqrt` of the whole-pixel differences) << 16 >> 5 along the BIOS's `ArcTan2` of the whole-pixel difference
  (x += (speed >> 8) (cos >> 8), y += (speed >> 8) (sin >> 8), Aria's sine), its flip set while that move is not
  leftward; that speed 0x7FFF or less: state 3.
- 3 (hover): by chance (`& 0xFF` 1 or less) state 4; else +0xD + 1 and a move of (sin(+0xD << 8) / 4, sin((+0xD << 9) +
  0xC000) / 4): a figure of eight about 20 px wide and 10 high; more than 48 whole pixels from home: state 2.
- 4 (seek): the nearest of Aria's four tracked enemies (`gEwramData + 0x13194`, the squared whole-pixel distance; a lock
  at `+ 0x13220` first): none, state 2 and +0xD 128; one, a point 16 + (chance & 7) px over its origin, state 5 at once.
- 5 (at it): +0xD - 1 (it chases as long as the hover's count it had), and state 2 when the enemy has no health (+0x34)
  or +0xD is 0; else a move toward the point by 1/16 of the distance, its flip by the move; under 0x4000: state 2.
- 6 (sent away: R or MP gone; the upkeep is not run in it): 16 frames where it is, not animated, drawn every other
  frame (+0xF 1), its box still live; then deleted.

Its box is its frame's (`sub_0802E1D0`: set at each change of frame; frames 2-5 all carry one), mirrored with its flip,
a guardian's hit (kind 6) in every state. Its pictures face left (flip 0x40 draws it facing right).

**Aria, measured** (VERIFIED, `blue_soul.py 22 --plan "R:3,none:300,R:3,none:20" --tag M`, the castle's room of arrival
0x8002 facing left, no enemy; `--dir RIGHT --walk 120 --settle 160 --late --plan "R:3,none:300" --tag Z`, the next room
right facing right with its two zombies; `build/soma-combat/blue-22M/`, `blue-22Z/`; the spike now records the
entities' 16.16 places, +0x1C, +0x30, +0x34 and chosen memory each frame, and can write the soul after the walk):
on the press frame state 2 at his whole pixel and feet - 16.25, the base 15 and elements 0x11 set; home in 14 frames,
then the hover; MP down on frames 19, 39, 59 ...; a seek with no enemy on frames 187 and 246 (state 2, +0xD 128 the
frame after); in the zombies' room seeks on frames 27, 158 and 270: chases of 11 frames (+0xD ran out), 17 frames (the
zombie's HP 18 to -6: it died) and 21 frames (the other zombie, killed); R again: state 6, +0xD 15 to 0 on 16 frames,
its entries on every other frame, gone on the 17th. **The model** (`_familiar.py`, the reading above with the BIOS's
ArcTan2 as the emulator computes it) **equals Aria's state, +0xD, 16.16 place and flip on every one of 604 steps of the
two runs** (`familiar_model.py imp`, 0 differ; Aria's chance taken from its next state, the target's place from the
frame before: the zombies run after it).

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- R calls it, R again sends it away; 1 MP every 20 frames (MP fell on frames 19, 39, 59, 79); song 0x19E on the press
  frame (`sound.c`'s count).
- **Every step is the model's**: its state, +0xD, 16.16 place, flip and frame (animation 0 at its count) equal the
  model's step from the frame before on all 100 frames with no enemy on the screen and all 70 of a chase, the station's
  chance computed as `blues.c` computes it (soma.c's frame count hashed, `reds.c`'s chance), the targets
  `combat.c sc_blue_target`'s: every sprite on the screen a blue soul hurts (not hidden, has health, not immune, a
  weakness to any of Samus's weapons or a boss part), their origin (Fusion's sprite place) the point's base.
- Drawn by the drawer at its whole pixel (mirrored with its flip): its entries on frames 2-100 its frame's parts, tiles
  the sheet's cells, its row Aria's colours; its four frames' cells take 18 of the slot's 64 tiles.
- A chase (C: the room's sprite held 64 px in front of him, a seek forced by writing state 4 and +0xD 60): it chose the
  sprite, flew at it, and its box hit it once in 70 frames (base 15, a sprite once every 61 frames) for
  `E.rule(15 + (INT >> 1), 0x11, ...) / 10`, lane R's rule with Imp's elements (`elements.c` `BLUE_EL[22]` Slash and
  Dark, now measured).
- R again: state 6 for 16 frames, its place and frame kept, drawn on the first and every other frame, then gone.
- **Taken:** IWRAM 0x03006C16-0x03006C17 (the familiar's state and +0xD, `struct Cd` +0x16, +0x17), `struct Im` at
  0x03006C18-0x03006C2F (word-aligned: its 16.16 place and move, its count, frame, flip, the call it counts from, its
  target, the point's height, two diagnostic counts); the drawer's slot (18 of its 64 tiles) and row. No OAM matrix, no
  patch site.
- **Mutations** (`SOMA_IMP_MUTATE`), each recorded failing (`build/mut-imp-<name>/`): `none` (`BLUES_MUT_NONE`, 16
  problems), `blind` (`BLUES_MUT_FAM_BLIND`: no target is chosen; 5), `harmless` (`BLUES_MUT_FAM_HARMLESS`: the box hurts
  nothing; 2), `noblink` (`BLUES_MUT_IM_NOBLINK`: drawn every frame as it goes; 1), `nosongs` (`BLUES_MUT_NO_SONGS`; 1),
  `nodoor` (`BLUES_MUT_FAM_NODOOR`: its world place kept at a door; 2).
- **A door** (`blues.c` `fam_door`, shared by Imp, Alastor and Death; **Reading**, marked for the lead: no room change
  was measured in Aria with a familiar out): Aria's entities' places are the screen's, so a familiar keeps its place on
  the screen through a door; the station's are the room's, and without a change the Imp flew from its old room's place
  (the mutation: 163 px across and 452 down from him on the first frame after the hatch). At a room change each
  familiar (and each sickle) is moved by his own move, keeping its place about him; one flying at an enemy goes home
  (a sickle seeking one goes on its way). The check (D): called, then through the hatch to his right (room 21 to 19):
  its place about him kept within 4 px across the change and within 64 px of him after (VERIFIED, both bases).
  Taken: IWRAM 0x03006E3A-0x03006E3F (the room and his whole pixel at the familiar's last frame).
- Frame time: `soma-boss-charge`, `soma-swing`, `soma-cost` (both bases where they have them) and the companions'
  checks passed after it (VERIFIED, one run of ten checks). It adds nothing to a frame with no companion out.

Not built: Aria's lock (`gEwramData + 0x13220`, an enemy the game itself asks the souls to strike first; nothing on the
station sets one). **Reading** (marked for the lead): the Imp chases and hurts every sprite a blue soul hurts, bosses'
parts too (the lead's 2026-11-19 rule for the blue souls); Aria chooses among the four enemies it tracks, the station
among all on the screen.

## 33. Built (round 5, lane O2d): Alastor, the sword that spins at enemies (2026-11-20)

Canister 22's blue soul (`m8-soma-pickups.md`: Sector 5 room 33). Code `src/soma/blues.c` ("Alastor", on the familiars'
shared moves of section 32 and the drawer's turned objects of section 27, which now take a scale of their own), one bit
in `BLUES_BUILT` (both files), three symbols (`soma_a_al_sheet`, `_palette`, `_sprite`); check `soma-souls-al`
(`-mars-demo`).

**Aria, read** (VERIFIED, `SkillAlastorUse` 0x080314AC; the same helpers as Imp's, and `sub_0806D490` (a speed times
(n - 1) / n), `sub_0803E654` (an OAM matrix taken), `sub_0803E058` (its matrix), `sub_08042884` (a box set)): R calls it
and R again sends it away (record +5 = 2), +4 = 3 (1 MP every 20 frames). Called: an OAM matrix of its own (none free:
it deletes itself), song 0x19E, sheet 0x081E3980, colours 0x0820B700, sprite 0x08237AFC (one frame: a sword of two 32 x
32 parts at (-16, -31) and (-16, -1), its point up), the guardians' base 25, elements Slash (+0x131C4 = 1), wait 60; at
his whole pixel and feet - 16; **its flip the opposite of his** and its spin (+0x2E) 0x100 a frame, -0x100 when he faces
left. States:

- 1: its angle (+0x2C) + the spin, its scale (+0x28) + 0x1000 a frame until over 0xFFFF (16 frames), then state 2.
- 2 (home, its box off): by chance (`& 0x7F` = 0) state 4; else Imp's move home with 1/32 of the distance (shift 5),
  then +0xD + 1, its angle + sin(+0xD << 9) / 512 (toward 0), and + its move >> 8 while that leaves it within 0x2000 of
  upright on that side (it leans with its flight); its move under 0x8000: state 3.
- 3 (hover, box off): by chance (`& 0x7F` 1 or less) state 4; else +0xD + 1, its move down cos(+0xD << 8) / 4 and
  across 63/64 of its last, until more than 48 px from home (state 2).
- 4 (seek): the nearest tracked enemy: none, state 2 and +0xD 128; one, a point (chance & 15) px over its origin, state
  5 at once.
- 5 (at it, **its box live**): +0xD - 1; the enemy without health or +0xD 0: state 2; else a move toward the point by
  1/32 of the distance, its angle + the move >> 6 (toward 0) + 4 x the spin; its move 0x1FFF or less: state 2. Its box
  is set after the step while in state 5: 20 x 20 about 16 px along its angle - 1/4 turn (the sword's point), each
  figure toward 0 (its flip negates x and the box test's mirroring puts it back: the same place either way); on the
  frame state 5 ends the box is still live where it was.
- 6 (sent away; no upkeep): its angle + 16 x the spin, its scale - 0x1000 a frame; at 0 it is deleted. Its box as it
  was.

**Aria, measured** (VERIFIED, `blue_soul.py 23 --plan "R:3,none:300,R:3,none:24" --tag M` (the room of arrival 0x8002
facing left, no enemy) and `--dir RIGHT --walk 120 --settle 160 --late --plan "R:3,none:400,R:3,none:30"
--mem 02013194:10,02001564:84,020015E8:84 --tag Z` (the zombies' room facing right), `build/soma-combat/blue-23M/`,
`blue-23Z/`): base 25 and elements 1 on the press frame; called facing left its flip clear and spin -0x100, facing
right its flip set and spin 0x100; seeks with no enemy on frames 54, 204 and 263 (M); chases from frames 35, 99, 334
and 398 (Z), the box set on each chase's frames, a zombie killed on frame 351; R again: 16 frames shrinking, gone on
the 17th. **The model** (`_familiar.py al_step`) **equals Aria's state, +0xD, 16.16 place, angle and scale on all 736
steps of both runs, its box (place and live) on every chase frame, and its OAM matrix (`matrix`: Aria's 8.8
arithmetic) on every frame** (`familiar_model.py al`, 0 differ); its two parts' entries' middles are the model's (the
floor of its place plus Aria's forward matrix times the part's middle) on 674 of 676 full-size frames (2 frames of
the Z run 1 px off at the screen's left edge) and 58 of 60 growing or shrinking ones.

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- R calls it, R again sends it away; 1 MP every 20 frames (frames 19, 39, 59, 79); 0x19E on the press frame; called
  facing left its flip clear and spin -0x100 (K), facing right its flip set and spin 0x100 (F).
- **Every step is the model's** (state, +0xD, 16.16 place, angle, scale, its box flag, and in a chase its target, the
  point's height and its box's place): 100 frames with no enemy (a seek by chance included), 70 of a chase, its 16
  shrinking frames and 20 frames called facing right; the station's chance as `blues.c` computes it.
- **Drawn turned** by the drawer (a `CD_ROT` object with its own scale): its two parts as four 32 x 16 halves, affine
  double size, each half's middle the floor of its place plus Aria's forward matrix times the half's middle, OAM matrix
  25 Aria's matrix for its angle, scale and flip (the check: every frame's entries and matrix, both the frame before's);
  tiles the sheet's cells (16 of the slot's 32 columns: 32 tiles), its row Aria's colours. Not drawn at scale 0.
- A chase (C: the room's sprite held 64 px in front of him, a seek forced): it chose the sprite and spun at it, its box
  hit it once in 70 frames (base 25, a sprite once every 61 frames) for `E.rule(25 + 3 x (INT >> 1), Slash, ...) / 10`
  (`elements.c` `BLUE_EL[23]` Slash, now measured).
- **Taken:** IWRAM 0x03006C16-0x03006C17 (the familiar's state and +0xD), `struct Al` at 0x03006C18-0x03006C37 (its
  16.16 place, move and scale, angle, spin, flip, the call it counts from, target, the point's height, its box's place
  and flag, a diagnostic count); the drawer's slot (32 of its 64 tiles) and row; OAM matrix 25 while it is drawn. No
  patch site.
- **Mutations** (`SOMA_AL_MUTATE`), each recorded failing (`build/mut-al-<name>/`): `none` (`BLUES_MUT_NONE`, 17
  problems), `blind` (`BLUES_MUT_FAM_BLIND`; 5), `harmless` (`BLUES_MUT_FAM_HARMLESS`; 2), `sameflip`
  (`BLUES_MUT_AL_SAMEFLIP`: its flip his own; 2), `nosongs` (`BLUES_MUT_NO_SONGS`; 1), `nodoor`
  (`BLUES_MUT_FAM_NODOOR`; 1: the check's D, its place about him kept through the hatch as Imp's, section 32).

Not built: Aria clips its 32 x 32 parts to their squares when turned; the halves are drawn double size and do not clip
(a picture difference, as Creaking Skull's, section 27). Aria's 1 px differences on 2 full-size and 2 growing frames
(the drawing routine reached through 0x03004560 is not read).

## 34. Built (round 5, lane O2d): Death, his sickles (2026-11-20)

Canister 24's blue soul. Code `src/soma/blues.c` ("Death"), one bit in `BLUES_BUILT` (both files), three symbols
(`soma_a_de_sheet`, `_palette`, `_sprite`); check `soma-souls-de` (`-mars-demo`).

**Aria, read** (VERIFIED, `SkillDeathUse` 0x08030518, its sickle `sub_08030238`, the children `sub_0802DD00` and
`sub_0802DD84`, the upkeep `sub_0802DE5C`, the turn `sub_0802D408`, the chance `sub_0802D5EC`, the screen's edge
`sub_0806D128` with its margins at 0x08118D08, and the helpers of section 32): R calls it and R again deletes it and
every sickle at once (record +5 = 2; `sub_0802DE5C` runs `sub_0802DD84`, which deletes its children), +4 = 10 (1 MP every
6 frames). Called: the guardians' base 20, elements Slash (`+0x131C4` = 1), wait 20 (`sub_08042A54(2, 0x14)`). Its main
entity is not drawn: each frame at his whole pixel and feet - 32, its +0xD counted from 8 (7 on the press frame); at 0
a sickle (`sub_0802DD00`: one of up to seven children) at the main's whole pixel + `sub_0802D5EC(0x40)` each way ((chance
& 63) - 32), and +0xD 56. A sickle (sheet 0x081E2174, colours 0x0820B694, sprite 0x08237770; an OAM matrix of its own, none
free: deleted), on its first frame: its angle (+0x2C) and heading (+0x34) one draw of chance, its flip (bit 0x40)
another, its spin (+0x2E) -0x900 a frame (+0x900 flipped), song 0x96, animation 0 once (frames 0-3 one 16 x 16 part,
4-6 one 32 x 32; 26 counts). Then:

- 1: its scale (+0x28) + 0x2000 while 0xFFFF or less (full on its 8th frame), its angle + the spin; on its animation's
  last count (the 25th) the nearest tracked enemy: state 2 if one, else 3; its box (-8, -8, 16, 16), a guardian's hit,
  live from that frame; +0xD 64.
- 2 and 3: its speed (+0x1C) + 0x2000 while 0x1FFFF or less (2 px from its 16th frame), its angle + the spin, and a
  move by the speed along its heading ((sin >> 8) x (speed >> 8)). In 2 the heading turns 0x555 toward the enemy's
  origin (`sub_0802D408`: the BIOS's ArcTan2 of the whole-pixel difference against the heading taken as an s16), and
  after 64 frames, or once the enemy has no health, state 3; in 3 it turns the spin / 16 a frame (toward 0): a circle of
  about 145 px.
- After each frame, more than 16 px off the screen (`sub_0806D128(e, 1)`: x under -16 or over 256, y under -16 or over
  176): deleted.

**Aria, measured** (VERIFIED, `blue_soul.py 24 --plan "R:3,none:330,R:3,none:10" --tag M` (the room of arrival 0x8002
facing left, no enemy) and `--dir RIGHT --walk 120 --settle 160 --late --plan "R:3,none:300,R:3,none:20"
--mem 02013194:10,02001564:84,020015E8:84 --tag Z` (the zombies' room facing right), `build/soma-combat/blue-24M/`,
`blue-24Z/`): base 20 and elements 1 from the press frame; sickles made on frames 7, 63, 119, 175, 231 and 287 of both
runs; three at most at once in both (lifetimes 66 to about 190 frames); in Z the sickles sought the zombies and killed
both. **The model** (`_familiar.py de_sickle_step`, `de_new`, `de_off`) **equals every sickle's state, 16.16 place,
angle, heading, scale, speed, count, frame and box on all 1185 steps of the two runs**, and each new sickle's first
frame (its angle its heading + its spin, a whole pixel within 32 px of the main's), and the 8 that left the screen
(`familiar_model.py de`, 0 differ).

**On the station** (VERIFIED by the check, vanilla and mars-demo):

- R calls it, R again: the main and every sickle gone at once; 1 MP every 6 frames (frames 5, 11, 17, 23); a sickle on
  frames 7, 63, 119 and 175, each with Aria's 0x96.
- **Every frame is the model's**: the main's count and each of the three sickles' state, count, 16.16 place, angle,
  heading, flip, scale, speed, seek count and target equal the model's frame from the frame before (the sickles out
  step and leave the screen, then the main's count makes one in the lowest free place), on 180 frames with no enemy and
  120 with the room's sprite held 48 px in front of him; the station's chance as `blues.c` computes it.
- **Drawn turned** by the drawer: each sickle a `CD_ROT` object with its own scale (its frame's part, a 32 x 32 one as
  two halves, affine double size, each middle the floor of its place plus Aria's forward matrix times the part's
  middle), the first drawn with OAM matrix 25, the others with the two highest empty Fusion sprite slots' (Creaking
  Skull's way, section 27): the check compares every entry of its row on every frame and each entry's matrix with
  Aria's for that sickle; tiles the sheet's cells, its row Aria's colours. Its seven frames' cells fill the slot's 32
  columns at most (three sickles show three frames at most).
- A seek (C): each sickle chose the sprite at its animation's end and turned at it as the model; their boxes hit it on
  frames 70 and 98 (never closer than 21 frames: base 20, a sprite once every 21 frames), the first for
  `E.rule(20 + 2 x (INT >> 1), Slash, ...) / 10` (lane R's rule; `elements.c` `BLUE_EL[24]` Slash, measured again).
- **At most three sickles at once** (Aria's seven: the RAM given; three were the most either run held): a sickle due
  while three are out is not made (`DE_N`).
- **Taken:** IWRAM 0x03006C16-0x03006C17 (Death's state and count), two `struct DeS` at 0x03006C18-0x03006C3F and a third
  at 0x03006E24-0x03006E37 (20 B each, word-aligned: 16.16 place, angle, heading, state, flip, count, scale, speed, seek
  count, target), 0x03006E38 (the call it counts from), 0x03006E39 (sickles made, diagnostic); the drawer's slot (its
  64 tiles at most) and row; OAM matrix 25 and, while drawn, the matrices of up to two empty Fusion sprite slots. No
  patch site. 0x03006E3A-0x03006E3F: the familiars' door (section 32).
- **Mutations** (`SOMA_DE_MUTATE`), each recorded failing (`build/mut-de-<name>/`): `none` (`BLUES_MUT_NONE`, 13
  problems), `blind` (`BLUES_MUT_FAM_BLIND`; 2), `harmless` (`BLUES_MUT_FAM_HARMLESS`; 2), `straight`
  (`BLUES_MUT_DE_STRAIGHT`: on its way a sickle flies straight; 2), `nosongs` (`BLUES_MUT_NO_SONGS`; 1), `nodoor`
  (`BLUES_MUT_FAM_NODOOR`; 1: the check's D, the sickle out at the hatch kept about him; without it, off the screen
  and deleted).
- Frame time: `soma-boss-charge`, `soma-swing`, `soma-cost` (both bases) and every companion check passed after it
  (VERIFIED, one run of 18 checks).

Not built: Aria's clipping of turned square parts (the halves are double size, as sections 27 and 33).

**For the lead** (not chosen by this lane): **Death's fourth to seventh sickles.** Aria allows seven at once; both
measured runs held three at most, and the station holds three (the 64 bytes of `struct Cd` +0x16 and the lane's
second range hold three sickles of 20 bytes). A fourth would need 20 more bytes of IWRAM (none is left in the lane's
two ranges) and a third free OAM matrix: options (1) keep three; (2) the coordinating session gives 80 more bytes (0x03006E60 on
is not given) for seven.

## 35. Round 5, lane O2d: what the blue souls' lane leaves (2026-11-20)

Built by lane O2d: Imp (32), Alastor (33), Death (34). Not built and not this lane's: Devil, Manticore and Curly (29:
his body drawn as the demon, lane E's drawing hook), Sky Fish (30: the lead's choice). The familiars' moves
(`blues.c` "the familiars": `fam_toward`, `fam_dist`, `fam_target`, `fam_tgt`, `fam_rand`) and the model
`tools/emu_checks/_familiar.py` serve any later soul that flies at enemies in Aria's way (`sub_0806E43C`,
`sub_0802D484`). **Readings for the lead:** the familiars' targets are every sprite on the screen a blue soul hurts,
bosses' parts too (Aria: the four enemies it tracks); their chance is the station's (his frame count hashed), not
Aria's sequence, at Aria's rates; at a door they keep their places about him (section 32, not measured in Aria).
**For the lead:** Death's fourth to seventh sickles (section 34).

## 40. Round 5, lane O3 (2026-11-20): the lead's notes for the red souls, then part 2

(Section 15 on lane O3's branch, `worktree-agent-af455b2e2b3dbbe80`; lane O2's 15-19 and the blue souls' lane's 20 on
had the numbers, so round 5's integration made it 40, `m8-soma-mode.md` 67.6. Lane O's line of round 5 is 14 and 40.)

Lane O3 continues lane O (section 14; its session ran out of context) on the lead's notes of 2026-11-20
(`00-lead-directives.md`, "the lead's notes from playing round 4"), then part 2 in 14.12's order. Code in
`src/soma/combat.c`, `reds.c`, `souls.c`; check `soma-reds5b` (`tools/emu_checks/soma_reds5b.py`, and `-mars-demo`),
in the session `soma-reds5` uses (Sector 1 room 21, the ground Zebesian of sprite slot 1 kept where a part says).

### 40.1 Mandragora: 50 MP, Fusion's Power Bomb explosion at its end, every sprite on the screen (built)

The lead: "Mandragora should have the power bomb explosion animation to finish it, and it should hit the entire
screen", "Mandragora is too expensive, make it cost 50MP instead". Lane E owns "usable while crouched" (its branch);
nothing of the crouch is touched here.

- **Its cost** is 50 MP, its record's 110 overridden in one place, `combat.c` `sc_red_cost`, which the throw and his
  menu's MP box (`amenu.c`) both read (VERIFIED: `soma-mandragora`, MP 200 to 150; `soma-reds5b` P).
- **Fusion's Power Bomb blast, read** (`ref/mf` `power_bomb_explosion.c`, `haze.c`, `projectile.c`
  `ProjectileCheckHittingSprite` and `ProjectilePowerBombHitSprite`, `block.c`): `PowerBombExplosionStart(x, y,
  owner)` (vanilla 0x080683B4; no MARS source names it or `CurrPowerBomb`'s explosion code, VERIFIED by search, and
  the checks pass on the MARS demo base) begins the explosion when none is going: Fusion's haze (an ellipse growing 3
  a frame to 159, then shrinking), the BG tint and white backdrop, the screen shake and sound 0xE0. Its box
  (`gCurrentPowerBomb` +8..+F, set in `RoomUpdate` after the sprites' turn) is the ellipse's: 0.95 x 8 x the
  semi-minor axis across and 4 x down, so 302 x 151 px each way at its largest, more than the screen from anywhere on
  it. Each frame its box's edges go through `BlockApplyClipdataAction` with `CAA_POWER_BOMB`. Every sprite whose box
  touches it (it exists, is not hidden, does not ignore projectiles, has health, has no stun bit 7) is hit once: 50
  when weak to a power bomb, else a flash of 2; each one hit gets bit 7 of its flash timer (the stun), which is
  cleared on every sprite when a power bomb is laid (`ProjectilePowerBombInit`), never at the blast's end; an X
  parasite touched is stunned and pulled to the centre as it shrinks. That check runs only while Samus's kit holds
  power bombs (`gEquipment.weaponsStatus` bit 5). No pause while it goes (`ProcessPauseButtonPress`), so none of his
  menu either.
- **On the station** (`combat.c` `md_blast_begin`, `md_blast_step`; VERIFIED by `soma-mandragora` and `soma-reds5b` P
  on both bases): as its picture goes (frame 70, Aria's) Fusion's own explosion starts at the Mandragora's place
  (owner Samus's), unless one is already going; the slot stays, kind 5 (`MD_BLAST`), drawing nothing, until Fusion's
  explosion has ended (seen the frame after), so one Mandragora and its blast at a time, as Fusion has one explosion
  at a time (**a Reading**: UP+B while the blast goes does nothing). Its picture, sound, shake and blocks are Fusion's
  own (the block outside the scream's box breaks; the haze values 8 and 9 seen). **His hits by Fusion's rule (a
  Reading of "hit the entire screen")**: each frame from its first, over the box Fusion's check reads, the scream's
  worth (Fusion's 50 to a sprite weak to a power bomb, `MD_PB_DAMAGE`, on a boss's scale with `ON_MISSILE`, as the
  scream) through `attack_box`, with the throw's mask: one hit a sprite a Mandragora, scream or blast (**a Reading**:
  a sprite the scream hit is not hit again by the blast; measured: P2, one hit of 50). Pillars it touches extend
  (`pillar_touch`, as a power bomb makes them). **The stun:** while Samus's kit holds power bombs Fusion's own check
  runs on his blast too; so each frame the sprites the Mandragora has hit get bit 7 just before it (in his update) and
  lose it again after it (`sc_draw`, after `ProjectileUpdate`): Fusion passes them by, and his own attacks, which wait
  out any flash (`attack_box`), still meet them. The bit is cleared on every sprite as the blast begins (as
  `ProjectilePowerBombInit`) and ends. Measured with her kit given power bombs: one hit of exactly 50, on the first
  frame the blast's box meets the sprite 182 px from him (frame 96), none from Fusion's own check, no bit 7 left after
  any frame; with the stun not set (mutation `nostun`) Fusion's check hit it again every frame.
- **The scream's frame time.** In room 21 the scream lost a frame of Fusion's after each of its block passes (every
  fourth frame: the 64 cells of its 128 x 128 box through `ClipdataProcess`, twice each solid one), seven in all, so
  its picture went at frame 77, not 70 (VERIFIED: P1, the slot's age stood still on frames 1, 6, 11, ...). Only a cell
  an action can change goes through it now: a clip value with a behaviour (the room's table, as `reds.c`
  `th_screen_pb` reads it) or a tilemap value (bit 15: a hatch); a plain solid cell (behaviour 0) has no weakness for
  `BlockCheckClipdataAction` and is no hatch (INFERRED from `block.c` and `bg_clip.c`, read). No frame lost since, on
  either base (VERIFIED: P1).
- **Not built:** the X parasites' pull to the centre (Fusion's, only while her kit holds power bombs); the flash of 2
  Fusion gives a sprite the blast does not hurt. **Not covered:** a hand-over to Samus or a hero swap during the blast
  leaves Fusion's explosion going as hers (her rule then).
- Mutations (each recorded failing, `build/mut-o3-*`): `soma-mandragora` `cost` (`SC_MUT_MD_COST`), `noblast`
  (`SC_MUT_MD_NO_BLAST`), `noblocks` (as before); `soma-reds5b` `noblast`, `nostun` (`SC_MUT_MD_NO_STUN`), `allcells`
  (`SC_MUT_MD_ALL_CELLS`: the scream's every cell, frames lost). Checks changed for the new cost and the blast:
  `soma-mandragora` (rewritten for both), `soma-sounds` M (the MP figure), `soma-fixes-1119d` (waits out the blast
  before its next part); `soma-redsouls`, `soma-pictures`, `soma-pickup-reveal`, `soma-souldoor` and `soma-balance`
  pass unchanged (VERIFIED, on both bases where they have both).
- Symbols (`symbols.txt`, "Lane O3"): `sa_PowerBombExplosionStart`, `sa_gCurrentPowerBomb`. RAM: none new (the slot).

### 40.2 Waiter Skeleton (and Killer Doll) draw the enemies: options for the lead (not built)

The lead: "Waiter Skeleton and Killer Doll need to attract enemy aggro"; **Reading** (directives, 2026-11-20): while
the dish or the doll is out, the enemies that go for him go for it instead. In Aria neither does (the records'
descriptions: Waiter Skeleton "Slings hot curry at its foes", Killer Doll "Mesmerizes the enemy"; the Waiter's dish is
the thrower's variant 1, which rests 200 frames on the floor, 7.7; read). Killer Doll is not built: its part waits.

**How Fusion's sprite AIs find Samus** (`ref/mf`, read; VERIFIED by search): `SpriteUpdate` (`sprite.c`) runs, each
frame, `SpriteUtilSamusAndSpriteCollision` (her touch with every sprite) once, then for each sprite its AI through the
primary or secondary pointer table, then `SpriteUtilSamusStandingOnSprite`. The AIs read her place two ways: through
the shared helpers of `sprite_util.c` (`SpriteUtilCheckSamusNearSpriteLeftRight` 55 calls, `...FrontBehind` 15,
`SpriteUtilMakeSpriteFaceSamusDirection` 20 and `...XFlip` 14, a few others: detection and facing), and directly
(`gSamusData.xPosition` 156 times and `.yPosition` 122 times in 48 AI files: their moves, aims and shots). Those 48 are
enemies (Zebesians, Kihunters, Geruta, Skree, Memu, Reo, Choot, Yameba, Moto, Kago, the Metroid, ...), bosses (Arachnus,
Serris, Yakuza, Nettori, Nightmare, Ridley, B.O.X., the Core-X, Mega-X, the SA-X, the Omega Metroid, ...) and objects
(the save, recharge, data, navigation and security pads, the gunship, the message banner, the electric water). The X
parasites fly to her through `x_parasite_util.c`. So a redirect is a choice of which AIs see the dish, which the lead
should make. The way it would be built in every option: while a dish (or a doll) is out, the chosen AIs run with its
place written into `gSamusData`'s place for their call only (a guarded patch on `SpriteUpdate`'s AI call), so every
read of hers in them, helper or direct, sees the dish; her touch and standing (before and after the AI) keep his
place, so a sprite still hurts him where he is. AIs that write her place (grabs, pushes) must be left out whatever the
choice.

- **Option 1 (recommended): the ordinary enemies only.** A list of Fusion's primary sprite ids, every one that is
  neither a boss, a pad, an item nor an event sprite, the X parasites apart. Bosses and objects ignore the dish.
- **Option 2:** as 1, with the X parasites too (they fly to the dish instead of him; absorbing them stays his touch).
- **Option 3:** as 1, the bosses too (their attacks aim at the dish; their scripted reads of her place, which also
  start events, would need a list of their own: risky).
- **Option 4:** detection only: the shared helpers answer with the dish's place for every caller (six helpers patched),
  the direct reads keep his: an enemy may turn to the dish and still come at him. Cheapest, partial.

**Also for the lead:** whether an enemy that reaches the dish does anything to it (Aria's dish has no health and rests
its 200 frames whatever touches it). Nothing is built for this item; it stops here, as the lane's brief says.

### 40.3 The red souls' later songs, as Aria plays them (built)

The lead: "Souls don't make sounds like they are supposed to" (round 4's image; 14.9's songs of rounds 3 and 4 are on
lane O's branch, not in that image). What 14.9 left, each read in its routine (`ref/cvaos`) and measured in Aria
(`tools/spikes/soma-mode/sound_probe.py RED=n`, the room of 0x8001, thrown left: the frame from the press each song's
header was set, VERIFIED):

- **The shared thrower** (`Skill_Skeleton_..._BomberArmor_Use` 0x08025784): 0xD7 as a blast goes off (flags 0x60; Zombie
  Soldier and Bomber Armor: frame 80), 0xD3 as the floor breaks it (flag 0x10; Rock Armor: frame 45), 0x11B as it
  bounces off the floor falling faster than 1 px a frame (flag 0x04; Zombie Soldier: frame 37, one bounce). Its 0xD2
  (with a particle of the mud's graphics) is reached only with flag 0x100 and no room move, which none of the variants
  this routine runs has (their flags read from the image: 0x12, 0x40A, 0x23, 0x80, 0x280, 0x44); Mudman's 0x101 runs
  `SkillArachneUse`, whose own 0xD2 is built (14.5). So it plays nowhere: INFERRED, nothing built for it.
- **Cockatrice** (`SkillCockatriceUse` 0x0802968C): its looped 0xCD (`sub_08013D60(0xCD)` as it sets itself up),
  stopped as the beam goes (`sub_08013E18(0xCD)`, at its 33rd update or off the screen); measured: the header set as
  it is thrown, the player busy to frame 31.
- **The Killer Fish's 0xDA** belongs to its swim in water, which is not built (7.5); it comes with the swim (part 2).

On the station (`reds.c` `th_step`, `souls.c` `souls_red_begin` and `cock_step`; VERIFIED by `soma-reds5b` S on both
bases, the floor's row put whole at his feet): each thrower song on the frame of its event, and those frames Aria's
(37 and 80, 45, 80); 0xCD the frame after the press, its group playing it to frame 31 and stopped after. Mutation
`thsilent` (`REDS_MUT_TH_SONGS`).

### 40.4 A red soul already thrown flies on when the Doppelganger changes his set (built)

The lead: "bullet souls in midair despawn if the loadout changes, the bullet itself should persist". Before: a set's
change (`doppel.c`, through `combat.c` `sc_resolve`) changed `C.soul` (Cmb +5), and every slot read the soul he wears:
`souls.c` `souls_red_step` ended a slot whose kind was not the worn soul's; `reds.c` `th_variant` (and the web's) read
its variant from it; `combat.c` `sc_red_hits`, `spear_hits` and `red_weak` took its worth and Super Missile weakness
from it (and lane R's element, on its branch, reads it there too); his pictures, tiles and row 2 were its.

- **Now** (`combat.c`): the soul each of his six slots was thrown with is kept (`SLOT_SOUL`, IWRAM 0x03006DC4 + k, set
  at the throw for its slot and every other slot its routine took: the Ghost's second spirit, the Tiny Devil's
  blades). `sc_souls_step` puts each slot's own soul in `C.soul` for that slot's step and the worn one back after, so
  every reader above (lane R's too, once merged) takes the slot's soul with no change of its own. The soul that is
  out when it is not the worn one is kept as the step finds it (`OUT_DIFF`, 0x03006DCA), and `sc_draw`, `sc_transfer`
  (the V-blank's) and `sc_soul_palette` run with it in `C.soul`, so its pictures, tiles and row 2 stay its own.
- **One soul's pictures at a time: a Reading.** Two different souls out at once would share the red souls' tiles
  (0x80-0x9C and 0xA0-0xBC) and OBJ row 2; `m3-heroes.md` 6 leaves no other row (every OBJ row is in use while he
  plays) and no other run of 29 x 2 tiles. So the new set's soul cannot be thrown while the old one is out: UP+B is
  his ordinary swing, as at a soul's limit (`sc_soul_throw` returns 2), until it has gone. Mandragora's blast (40.1),
  which draws nothing, does not hold the new set's soul back. **For the lead:** whether that is what he wants, or
  whether the old soul should rather end at the change (as before) when the new set's soul is thrown.
- **The frame time:** a first build that looked at the six slots in each of the three drawing calls a frame tipped
  `soma-boss-charge`'s bot (its spears thrown on frame timing: two hits in 3,000 frames, not three in 451); with the
  soul kept by the step it passes as before (VERIFIED: both builds, and the commit before them, 451 frames, three
  hits). **For lane I and lane E:** that bot is still that sensitive.
- **Also mended:** `reds.c`'s live sprite mask (`LIVE_MASK`, a u32 at 0x03006638) lay over the 16.16 fractions of
  slots 4 and 5 (`SIDE_FRAC`, 0x03006630 + 2k): a seeker in slot 4 or 5 had its fraction overwritten, and its writes
  could spoil the mask for `aria_box`'s test. Moved with its stamp to 0x03006DCC and 0x03006DD0 (INFERRED from the
  addresses; slots 4 and 5 hold seekers only when four other slots are out, not seen in a check).
- **VERIFIED by `soma-reds5b` D on both bases:** Altair (set A) thrown twice with the sprite where its eagle is made,
  once as it is and once with SELECT on frame 20 (set B, the Tiny Devil: the unit's soul and his record's worn byte
  change) and UP+B on frame 50: the eagle's places by its age, its life, its one hit (the eagle's worth, 21), its
  row-2 OAM and the tiles and colours under it on frames 40 and 60 equal the first throw's; the UP+B while it flies
  throws nothing and costs nothing; once it is gone UP+B throws the Tiny Devil for 18. The swap itself costs a frame
  of Fusion's (both bases: the eagle's age stood still one frame at SELECT; `doppel.c`'s record write, not measured
  further), so the check compares the two throws by the eagle's age. Mutation `swapends` (`REDS_MUT_SWAP_ENDS`: the
  slots step and draw as the worn soul, as before; the eagle ends at the swap). `soma-reds5`, `soma-reds`,
  `soma-souls-red`, `soma-stone`, `soma-pictures`, `soma-faults`, `soma-x-red`, `soma-boss-charge` and
  `doppel-station` pass (VERIFIED, both bases where they have both).
- **Not covered:** lane S's mirror (an owner) keeps one soul for its slots (`RedOwner` +0x18), as before.

### 40.5 Evil Butcher and Ripper (canister 7 and on; built)

Part 2's first pair in 14.12's order. Aria (`Skill_EvilButcher_Ripper_Use` 0x08023A70, decompiled in cvaos
`src/code/code_080211F0.c`, and its hit callback `sub_0802D9BC`, read whole; `red_soul.py "Evil Butcher"` and
`"Ripper"`, thrown left, no enemy, VERIFIED): Evil Butcher cost 5, 5 at once, multiplier 55; Ripper cost 35, 3 at
once, multiplier 65; both element 1 (Slash). The record's +0xE picks the knife's entry in Aria's table 0x084F128C (16 B:
tiles, palette, sprite as a soul graphics entry, +0xC the frame; Evil Butcher 0, frame 0; Ripper 1, frame 1; the
entry's +0xF, 0 for both, would keep a knife stuck in a wall: the table's entry 2 has it, no red soul names it). Each
throw: a knife at his whole pixel 26 px up, facing as he does, song 0xE6, Aria's red-soul wait 10 (Evil Butcher) or 20
(Ripper), moved 6 px a frame forward from the throw's frame (measured -6.25 from his exact place on frame 0, -222.25 on
36), its box 2 x 2. A side probe 6 px out at its middle (`sub_08002058` / `sub_0800207C`) in a wall puts it back out
of the block and bounces it: song 0x138, 1.5 px a frame back and 2 up, 0.125 down more a frame, turning (Aria's matrix
for (n << 16) / 20, n counting frames from 0), its box off, blinking (+0xF 1, then 2 for the last 10), 50 frames, then
gone. The first enemy its box meets (the callback): a stick (`sub_080239E4`, Arachne's, 14.5) holds it at its place
against the enemy, its box 20 x 16 (0x1014F8F6), a count of 120; Evil Butcher's goes on the next update; Ripper's
stays, meeting the enemy again as Aria's wait allows, and goes when the count runs out (then 15 frames blinking, box
off), when the enemy has no health, or when more than 20 frames pass with no new meeting (the callback zeroes +0x26).
More than 48 px off the screen it goes (`sub_0806D128` entry 4: the table 0x08118D08 read, 48 px each way).

On the station (`reds.c` `knife_*`, kind 0x27; VERIFIED by `soma-reds5b` K on both bases): its flight Aria's measured
to the frame it meets the sprite; Evil Butcher's one hit, held the next frame, gone; Ripper's held against the sprite
as the check moves it, a stab every 21 frames (Aria's wait of 20, as the spear's measured 21: INFERRED), held to the
119th frame after the first hit, then 16 frames blinking (Aria's count of 15 and the frame it is set; shown every other
frame: **a Reading**, Aria's two blink modes not measured), gone; at a wall (the check's) it stops on the frame its
probe enters the block, 0x138, and falls by Aria's arithmetic, 50 frames; its pictures the sprite's frame, mirrored as
it faces (Aria's affine entry with the facing's matrix, measured, gives the same pixels), affine with Aria's turning
matrix while it falls (as the flame's, 14.8; not compared with a measured matrix: INFERRED); 0xE6 the frame after the
press. **Readings:** a held Ripper knife meets again only its own enemy (Aria's box meets any; its wait is each
enemy's own); a full block is its only wall (Aria's probes also read slopes). Mutations `knifeloose`
(`REDS_MUT_KNIFE_LOOSE`), `knifewall` (`REDS_MUT_KNIFE_NO_WALL`). Symbols `soma_a_red_knife_use`, `soma_a_knives`.
Not measured in Aria: the wall's bounce and the hold (the castle room of the spike has neither a near wall nor an
enemy): the station follows the routine as read.

### 40.6 What lane O3 leaves (2026-11-20)

- **Built** (each with a `soma-reds5b` part on both bases and a mutation): Mandragora's 50 MP and its end in Fusion's
  Power Bomb explosion over the whole screen (40.1); the thrower's later songs and Cockatrice's (40.3); a thrown soul
  flying on through a set's change (40.4); Evil Butcher and Ripper (40.5).
- **For the lead** (none chosen here):
  1. Waiter Skeleton and Killer Doll drawing the enemies: which AIs the dish (and the doll) draws, options 1-4 in
     40.2 (option 1, the ordinary enemies only, recommended), and whether an enemy that reaches the dish does anything
     to it. Nothing is built for it.
  2. 40.4's Reading: the new set's soul waits until the old one has gone (one soul's pictures at a time), or the old
     one ends as the new one is thrown.
  3. 40.1's Readings: one hit a sprite a Mandragora (its scream's or its blast's), and one Mandragora and its blast at
     a time (UP+B does nothing while Fusion's explosion goes).
- **For lane I:** two checks more (`soma-reds5b`, `soma-reds5b-mars-demo`); `soma-mandragora`, `soma-sounds`,
  `soma-fixes-1119d` (it waits out Mandragora's blast; its `super` part, which makes the Winged Skeleton's spear
  Balore's by writing his red soul after the throw, now writes the slots' souls too, as 40.4 keeps them) and
  `soma-reds5` (its owner part's RAM) changed. The full suite on this branch at c94d209: 222 unit tests and 283 of
  284 emulator checks passed, `soma-fixes-1119d`'s `super` part failed on 40.4 until that change, then passed alone
  (its mutation `super` still fails it) (VERIFIED). `combat.c` `sc_souls_step` now puts each slot's own soul in `C.soul` for
  its step, so lane R's element read (`soma_el_red()`, from `C.soul`) takes the slot's soul unchanged; `sc_draw`,
  `sc_transfer` and `sc_soul_palette` are wrappers now (the old bodies `draw_souls`, `transfer_souls`, `soul_palette`).
  `soma-boss-charge`'s bot tipped on a few hundred cycles a frame (40.4): keep per-frame work out of the common path.
  A Doppelganger swap (SELECT) costs a frame of Fusion's (40.4; lanes D and M2).
- **Not built, part 2 in 14.12's order:** Werewolf, Harpy, Une, Needles, Man-Eater, Ukoback, Fish Head, Dryad, Biphron,
  Killer Doll, Nemesis, Kyoma Demon, Chronomage; the Super Missile souls Disc Armor, Werejaguar, Weretiger, Skull
  Millione, Gladiator, Flame Demon, Red Minotaur, Balore, Killer Mantle; the blasts' explosion graphics (Aria's common
  effect sheet); the Killer Fish's swim in water with its 0xDA (7.5, 40.3). Measured in Aria already (lane O's
  `build/soma-combat/red-<name>/red.json`, copied to this worktree, not committed): Werewolf, Harpy, Une, Needles,
  Disc Armor, Skull Millione. The routines are decompiled in cvaos `src/code/code_080211F0.c` for some (Evil Butcher's
  was); read there first.

### 40.7 Lane O4 (2026-11-20): part 2 of the red souls, how

Lane O4 continues lanes O and O3 (their contexts ran out) on 40.6's list, in its order. Code `src/soma/reds.c` (its
"Lane O4" section: kinds from 0x28, handed on by round 5's hooks `reds5_kind`, `_begin`, `_step`, `_gfx`, `_plan`);
check `soma-reds5c` (`tools/emu_checks/soma_reds5c.py`, and `-mars-demo`), in `soma-reds5`'s session (Sector 1 room 21,
the ground Zebesian of sprite slot 1 kept where a part says). Each soul measured in Aria first
(`tools/spikes/soma-souls/red_soul.py`, thrown left in the room of 0x8001; Aria's frame f is the slot's age f, its
first step running on the throw's frame) and its routine read in `ref/cvaos` (asm; of this lane's routines only
Chronomage's, Killer Doll's and Nemesis's are decompiled). Places are quoted relative to his whole pixel where the
station's are (Aria's exact place was 172.25: its offsets + 0.25 in x). Each soul's element is its record's +0xC (lane
R's rule in `sc_red_hits`, as every red soul's; `reds.c` names none). Aria's hit callback (`sub_0802D9B4`) sets the
entity's +0x18 in the collision pass after its update, so a routine reacts to a hit the frame after: the station keeps
that order (a slot's "hit seen" bit, set when its box met a sprite it had not met). **Taken:** no RAM beyond lane O's
per-slot state (14.13's side state: `SIDE_FRAMES_P` for an animation stepped once a frame, `SIDE_TRAIL_P` for the
soul's own), no tiles or row beyond the red souls' (0x80-0x9C, 0xA0-0xBC, row 2), OAM matrix 31 - slot for the
Ukoback's scale (as the flame's, 14.8); no patch site. Symbols (`symbols.txt`, "Lane O4"): each soul's routine, the key
of its kind, and Une's probe table.

### 40.8 Werewolf (canister 10; built)

Aria (`SkillWerewolfUse` 0x080284FC, read; measured): cost 28, 3 at once, multiplier 70, element 2 (Flame). A pillar of
fire (soul graphics entry 14, animation 0, 70 frames) made 20 px in front of his whole pixel and 10 px up, then put on
the floor below (`sub_0802393C`: the pixels 0, 8, ... 32 below tried; none, or the place in a block: deleted at once,
no song); song 0xD9. From the throw's frame it moves 0.25 px forward a frame with Aria's room move (`sub_0806CAF8`, flag
4, the cat's probe table: a wall puts it back, and it does not move without a floor under it); its box its frame's
(none on some frames: no box), mirrored; no off-screen test; it goes as its animation's last frame is reached
(measured: frames 0-68 shown, at his feet, -20.5 from his exact place on frame 0, 0.25 more a frame).

On the station (`reds.c` `wolf_*`, kind 0x28; VERIFIED by `soma-reds5c` W on both bases, the floor's clip value put
whole at his feet): 20 px in front on the floor (the last free pixel above the floor's row: his feet's), 0.25 px a
frame more on every frame, frames 0-68; the sprite at its place hit once; 0xD9 the frame after the press; a wall (the
floor's clip value just before it at its height) holds it where its side probe (5 px out, 7 up) meets the wall; the
tiles under its entries its sheet's. **INFERRED:** "no floor under it" is the pixel below its place (Aria's floor probe
follows slopes; a slope is met as a block's top, 14.4). Mutation `wolfair` (`REDS_MUT_WOLF_AIR`: it stays where made).

### 40.9 Harpy (canister 11; built)

Aria (`SkillHarpyUse` 0x0802CC84, its daggers `sub_0802CAC0`, their trail `sub_0802C9E8` / `sub_0802C944` /
`sub_0802DC60`; read; measured): cost 25, 1 at once, multiplier 100, element 1 (Slash). From 20 px in front and 26 up,
two daggers (Durga's entry 24, frame 1), one forward and one back whatever his facing, 5 px a frame from the throw's
frame (measured -15.25 and -25.25 on frame 0), song 0xE6; a box 2 x 2; a probe 6 px out at its middle in a block stops
it there (its box still live), 16 frames blinking, then gone; the frame after its first hit it moves once more and
goes; more than 48 px off the screen it goes. A trail of three (frames 3, 4, 5 at its places 1, 2, 3 frames before;
before it was made, where it was made).

On the station (`harpy_*`, kind 0x29; VERIFIED by `soma-reds5c` H on both bases): two slots, "1 at once" counting both
(Aria's count; no throw while one is out); 5 px a frame each way; the sprite 60 px before him hit by the forward one,
which moves once more and is gone the frame after; a wall behind him stops the back one on the frame its probe enters
it, gone 18 frames later; four row-2 entries a dagger. **INFERRED:** the blink's 16 frames as read (+0x0D counted to
0), drawn every other frame (as 40.5's). Mutation `harpywall` (`REDS_MUT_HARPY_NO_WALL`).

### 40.10 Une (canister 11; built)

Aria (`SkillUneUse` 0x080265C0, read; measured to frame 229): cost 20, 5 at once, multiplier 85, element 0. A seed
(entry 0, frame 14) made 8 px in front and 26 up, 0.625 px a frame forward, -1.5 up and 0.125 down more a frame (v += a,
then the move: `sub_0806CAF8` with the probe table 0x084F13AA), no song at the throw (read); a wall puts it back and
sends it back at half speed; its box off while it flies. Landed: song 0xE0, its box its frame's (8 x 8), 128 frames
(or to the frame after its first hit), then it sprouts (animation 4, 58 frames, its frames' boxes, up to 8 x 40), song
0xE8, and goes the frame after the animation ends. More than 48 px off the screen it goes. Measured: landed on frame 35
at his feet's row, sprouting from 163, last shown 221.

On the station (`une_*`, kind 0x2A, through the thrower's room move `th_move` with Une's probe table; VERIFIED by
`soma-reds5c` U on both bases, on a whole floor): its flight Aria's arithmetic to the 1/1024 px, landed on frame 35
with 0xE0, sprouting on 163 with 0xE8, gone after 221 (Aria's frames); with the sprite where it lands, hit on its
landing frame and sprouting the frame after. Mutation `unefloat` (`REDS_MUT_UNE_FLOAT`).

### 40.11 Needles (canister 11; built)

Aria (`SkillNeedlesUse` 0x080280B0, its drawing `sub_08028018`; read; measured to frame 179): cost 15, 5 at once,
multiplier 90, element 1. A ball (entry 12, animation 0) 20 px in front and 26 up, unmoving, its box 16 x 16, song 0xE0;
on frame 127 (its count of 128) or the frame after its first hit it bursts: song 0xD7, a vertical speed of -(1 + a
chance fraction below 0.5) and 0.125 down more a frame, four needles at headings 0xF000 + i 0x3333 + (chance & 0x3FF),
each further by n / 8 px on the frame its count is n (32 down to 1: about 66 px), two drawn a frame by turns (frame i
where (count & 1) != (i & 1)); the box stays 16 x 16 about the ball; gone when the count runs out (last shown 159). More
than 32 px off the screen it goes. Aria's burst effect (`sub_08045CEC`, its common sheet) is **not built** (40.6's
explosion graphics).

On the station (`needles_*`, kind 0x2B; VERIFIED by `soma-reds5c` N on both bases): unmoving to its burst on frame 127
with 0xD7, its fall by the rule from a speed between -1.5 and -1, two needle entries a frame, gone after 159; the sprite
on the ball hit on frame 0 and the burst on frame 1. **A Reading of Aria's:** the needles hurt nothing themselves (its
box stays on the ball, read). The station's chance is not Aria's generator. Mutation `needlesstill`
(`REDS_MUT_NEEDLES_STILL`).

### 40.12 Man-Eater (canister 12; built)

Aria (`SkillManEaterUse` 0x0802C6EC, read; measured): cost 22, 5 at once, multiplier 108, element 4 (Water). A ripple
(entry 32) of one of three variants by chance (frames 0-4, 5-9, 10-14; measured variant 2), 8 px in front and 26 up,
1.125 px a frame forward through walls, box 12 x 12, song 0x15E; its frame the variant's + age / 10 for 30 frames, 48
frames more, then 16 blinking (shown on odd frames from its start, measured), gone (last shown 95); its first hit stops
it the frame after (it moves once more), its frame the variant's fifth, 16 frames, then the blink. More than 24 px off
the screen it goes.

On the station (`me_*`, kind 0x2C; VERIFIED by `soma-reds5c` M on both bases): its places Aria's, blinking from 78 on
odd frames, gone after 95; hit, stopped from the frame after and gone 35 frames after the hit. Mutation `meon`
(`REDS_MUT_ME_ON`).

### 40.13 Ukoback (canister 12; built)

Aria (`SkillUkobackUse` 0x0802A0DC, read; measured): cost 12, 5 at once, multiplier 130, element 2. A fire (entry 22,
animation 1 looped, affine) 8 px in front and 26 up where it stays, box 16 x 16, song 0xDC; its scale 1/16 more a frame
to 1 (measured matrix pa -4096, -2048, -1365, ..., -409 on frame 10, -256 from 16: mirrored thrown left), 240 frames or
to the frame after its first hit, then 1/8 less a frame and gone at 0. More than 24 px off the screen it goes.

On the station (`uko_*`, kind 0x2D; VERIFIED by `soma-reds5c` K on both bases): an affine entry with Aria's measured
matrices (OAM matrix 31 - slot), gone after frame 247; with the sprite on it, hit on frame 0 and gone after frame 1.
Mutation `ukoforever` (`REDS_MUT_UKO_FOREVER`).

### 40.14 Fish Head (canister 13; built)

Aria (`SkillFishHeadUse` 0x0802B350, read; measured): cost 18, 3 at once, multiplier 115, element 2. A fireball (entry
17, animation 0 looped) 8 px in front and 26 up, 2 px a frame and 1/16 more each frame (v += a, then the move, capped
at 8), through walls, box 12 x 12, song 0xD8; gone the frame after its first hit, or at once more than 24 px off the
screen. Measured -10.3125 from his exact place on frame 0, -64.6875 on 20, -193.125 on 50.

On the station (`fh_*`, kind 0x2E, a closed form of its age; VERIFIED by `soma-reds5c` F on both bases): its places
Aria's, gone the frame it is 24 px off the screen; hit, gone the frame after. Mutation `fhsteady`
(`REDS_MUT_FH_STEADY`).

### 40.15 Dryad (canister 15; built)

Aria (`SkillDryadUse` 0x080282DC, its hit callback `sub_0802D9BC` and stick `sub_080239E4`, the Ripper's (40.5); read;
measured with no enemy): cost 33, 1 at once, multiplier 59, element 0. A seed (entry 13, frame 0) 20 px in front and 26
up, 1 px a frame forward, -2 up and 0.125 down more a frame (each axis capped at 4 px), through walls, box 2 x 2, song
0xE5. The first enemy its box meets: it holds on at its place against the enemy (the stick), box 20 x 16, and plays its
animation 0 (162 frames) from the frame after; the frame after each hit (the first: two frames after it) it plays 0xD5
and heals him 8 HP (`sub_08021FEC(8)`, capped; Aria also shows the 8, **not built**); it meets the enemy again as Aria's
wait allows (20: every 21 frames, as the Ripper's); 21 frames with no hit, or the enemy with no health, and it goes;
its animation ended, 16 frames blinking, then gone. More than 48 px off the screen it goes. Measured (no enemy):
(-21.25, -27.875) from his exact place on frame 0, (-69.25, 29) on 48, gone after 66.

On the station (`dryad_*`, kind 0x2F; VERIFIED by `soma-reds5d` D on both bases): its flight Aria's arithmetic; the
sprite on its path hit, held on as the sprite moves, hit again every 21 frames, his HP + 8 with 0xD5 two frames after the
first hit and the frame after each later one (eight heals in the check's 230 frames), gone 179 frames after the first
hit (its animation, 16 blinking: as read, not measured in Aria: the castle room has no enemy). Mutations `dryadloose`
(`REDS_MUT_DRYAD_LOOSE`), `dryadnoheal` (`REDS_MUT_DRYAD_NO_HEAL`).

### 40.16 Biphron (canister 17; built), and a frame-time fix for every red soul of `reds.c`

Aria (`SkillBiphronUse` 0x08028800, its fires `sub_080286BC`; read; measured): cost 35, 1 at once, multiplier 85, element
2. An unseen runner made 20 px in front and 10 px up and put on the floor below (as the Werewolf's), song 0x1A4, its
speed 0.5 px a frame + 1/16 a frame to 2, moved forward with the room move of flag 4 (a wall turns it round); on frames
0, 8, ... 64 it leaves a fire (entry 15, animation 0, shown 47 frames, its frames' boxes; song 0xD9) where it is, then
goes. Measured: the runner at -20.8125 from his exact place on frame 0, the last fire gone after frame 110.

On the station (`biph_*`, kind 0x30; VERIFIED by `soma-reds5d` B on both bases, on a whole floor with no wall): one slot
for the runner and its nine fires (their places whole-pixel offsets in the slot's side state); the runner Aria's on
every frame, the fires where it was on frames 0, 8, ... 64, 0xD9, the last gone after 110; a wall turns the runner.
**Readings:** one hit a sprite a Biphron (the red souls' rule; Aria's fires are entities of their own); **half its fires
are drawn a frame, by turns, and only those meet the sprites that frame** (as Aria draws Needles' needles): all six a
frame took about 3 scanlines a fire and lost 5 frames of Fusion's on vanilla, and with the fires drawn by turns but every
box met each frame it still lost 2 now and then on the MARS demo base (measured with `SOMA_PROF`, `SOMA_REDS5D_PROF=1`:
now about 5 lines his souls' step, 16 the drawing, at its six fires). Mutation `biphturn` (`REDS_MUT_BIPH_NO_TURN`).

**The frame-time fix** (`reds.c` `any_sprite`): a box held over a sprite its slot has already hit called `sc_red_hits`
(about 2.5 scanlines, 14.1) every frame for nothing; the sprites in the slot's mask are now passed by before it, as
`attack_box` passes them (one hit a sprite a throw), so nothing dealt changes (INFERRED from `attack_box` and
`boss_attack`, read; `soma-reds`, `soma-reds5`, `soma-reds5b`, `soma-redsouls`, `soma-elements` and `soma-boss-charge`
pass, VERIFIED). The Biphron's souls' step went from about 15 scanlines to 6.

### 40.17 Nemesis (canister 24; its figure built, its effect for the lead)

Aria (`SkillNemesisUse` 0x080251F0, decompiled; measured): cost 65, 1 at once, element 0, no box. A figure (entry 21,
animation 2 looped) at his whole pixel, 8 px up and rising a pixel a frame to 38, following him, song 0x97; 300 frames,
then 30 blinking (shown on odd frames from the blink's start), gone (measured: frames 0-329). Its effect: while it is out
the enemies' target (`gEwramData + 0x13168`) is none, so Aria's shared enemy helpers (`sub_0806CD38` ...: the target's
place, distance, side) answer with each enemy's own place: the enemies lose him; enemies with +0x3E bit 4 always see the
real player; their touch is the player's own box, unchanged (read).

On the station (`nem_*`, kind 0x31; VERIFIED by `soma-reds5d` E on both bases): the figure, its rise, its blink from
frame 299 on odd frames and its end after 329; 0x97. **Not built, for the lead** (the station's sprites read Samus's
place directly in 48 AI files, 40.2):
1. **(recommended) As Aria:** while it is out, the chosen sprites' AIs run with their own place written into Samus's
   place for their call only (40.2's hook on `SpriteUpdate`, with "none" as the target), so they lose him; their touch
   still hurts him. Which sprites: 40.2's options 1-4.
2. No touch damage while it is out (the survey's reading, section 2): Fusion's invincibility timer held, as Kyoma
   Demon's (40.18) but for 330 frames, and he blinks.
3. Both.

### 40.18 Kyoma Demon (canister 25; built)

Aria (`SkillKyomaDemonUse` 0x0802BB44, read; measured): cost 80, 1 at once, element 0, no box. A figure (entry 27, frame
0, affine, semi-transparent) at his whole pixel, following him, song 0x97, its width sine(count << 10) with its count
from 32 down (measured matrix pa 32767 on frame 0, 2621, ..., 256 on 16, ..., 2621 on 31; Aria's matrix for a scale is
0x10000 / (scale >> 8), which those figures fit exactly); on frame 32 it is hidden and `sub_08022134(0xB4)` makes him
invincible for 180 frames (the player's +0x1E: no damage while it counts; +0x34: he blinks), and it goes 180 frames later
(measured: frames 0-211).

On the station (`kyo_*`, kind 0x32; VERIFIED by `soma-reds5d` Y on both bases): its affine pieces' matrix Aria's
measured on every frame of the check's list, each piece's middle moved with the width (Aria draws a figure of several
parts so: measured, its entries' places on frames 1 and 17), hidden from frame 32; Fusion's invincibility timer
(`gSamusData` +5) set to 187 that frame; the sprite then kept on him (not frozen) for 100 frames took no HP; gone after
211. **A Reading:** 187 = 180 + 7, because Fusion's touch hurts once the timer is under 8 (mf `sprite_util.c`
`SpriteUtilSamusAndSpriteCollision`, read): 180 frames with no damage, as Aria's, and he blinks 187 (Fusion's timer also
keeps the save and recharge pads from working while it runs: Fusion's own rule after a hit). Mutation `kyonone`
(`REDS_MUT_KYO_NONE`).

### 40.19 Chronomage (canister 25; its clock built, its stop for the lead)

Aria (`SkillChronomageUse` 0x08024950, decompiled; measured with his MP raised: its cost is 96, his castle maximum 80):
1 at once, element 0, no box. A clock (entry 1, animation 0: its hands, 30 frames a step, two parts) 48 px above his whole
pixel, following him, unmirrored, affine, its scale 1/16 more a frame to 1 (measured pa 4096, 2048, ..., 256 from frame
16), songs 0x19D and 0xEC (and 0x1030, which holds the music); time stops for 300 frames (`gEwramData + 0x4BE`: every
enemy not immune, bit 0x400 of its table entry's +0x1C, skips its update, 86 call sites; the music is held; a looped tick
0x16E from the count's first multiple of 16, frame 12; the palettes fade to their negative over 16 frames); then the
tick stops and the clock shrinks 1/16 a frame, gone 32 frames later (measured: its end on frame 299, gone after 331).

On the station (`chr_*`, kind 0x33; VERIFIED by `soma-reds5d` C on both bases): the clock, its matrices (Aria's measured,
growing and shrinking), its end on 299 and its last frame 331; 0x19D; the tick 0x16E from frame 12, stopped at the end.
**Not built, for the lead:** the stop itself, the held music and the negative palettes.
1. **(recommended) Their AIs not run:** for 300 frames the chosen sprites' AI call in `SpriteUpdate` is skipped (one
   guarded patch, the hook 40.2 would add); they stand still in their pose, their touch still hurts (Aria's frozen
   enemies keep their boxes). Which sprites: 40.2's options (the ordinary enemies; with or without the X parasites;
   bosses too, which in Aria are mostly immune).
2. Fusion's freeze (the Ice Missile's): blue, a platform, at most 255 frames, bosses not frozen.
3. Whether to build the negative palettes (Fusion's palette buffers faded over 16 frames) and the held music.

### 40.20 Skull Millione (canister 18; a Super Missile soul; built)

Aria (`SkillSkullMillioneUse` 0x0802B1B8, its skulls `sub_0802B028`; read; measured): cost 25, 1 at once, multiplier
180, element 0x41 (Slash and Poison). An unseen spawner that follows him at (20 + its age, -20) from his whole pixel,
song 0xC9; on frames 1, 3 and 5 it leaves a skull (entry 7, animation 0 once: frames 8, 9, 10, 8 frames, each its
frame's box) where it is (measured: 21.25, 23.25, 25.25 px in front of his exact place, 20 up; shown frames 1-8, 3-10,
5-12).

On the station (`mil_*`, kind 0x34; VERIFIED by `soma-reds5e` S on both bases): one slot, the skulls' places as offsets
in its side state, equal to Aria's (21, 23, 25 px in front of his whole pixel, 20 up), drawn on frames 1-12, the slot
gone after 12; the sprite at the second skull hit once (one hit a sprite a throw: **a Reading**, as the Biphron's).
**Not verified:** 0xC9 (the check sees his throw's 0xA4 last on the frame after the press; not investigated).
Mutation `milone` (`REDS_MUT_MIL_ONE`: one skull).

### 40.21 Flame Demon (canister 20; a Super Missile soul; built)

Aria (`SkillFlameDemonUse` 0x080293C4, its fireballs `sub_080292B4`; read; measured): cost 44, 1 at once, multiplier
124, element 2. From 8 px in front and 16 up, three fireballs (five one time in eight, by chance) at headings 0x1000 / n
apart about 0 (three: -0x555, 0, 0x555, 7.5 degrees), each 2 px a frame along its heading and 1/64 of that more each
frame (v += a, then the move, capped at 8), through walls; entry 17, animation 3 looped; box 16 x 16; song 0xD8 (and an
effect of its common sheet: **not built**); each goes the frame after its first hit, or more than 24 px off the screen.
(Not Demon Lord's `SkillFlameDemonUpdate`, which only Demon Lord makes: 14.8.) Measured: (-10.264, -16.264), (-10.281,
-16), (-10.264, -15.736) from his exact place on frame 0.

On the station (`fd_*`, kind 0x35, a slot a fireball; VERIFIED by `soma-reds5e` L on both bases): three (or five) from
Aria's place, each Aria's arithmetic on every frame (its first places Aria's measured within 1/256 px: the station's
1/1024 px), the one that hit the sprite gone the frame after (the others pass: the sprite's red-soul wait, lane E's);
0xD8. Mutation `fdone` (`REDS_MUT_FD_ONE`).

### 40.22 Killer Mantle (canister 24; a Super Missile soul; its swap for the lead)

Aria (`SkillKillerMantleUse` 0x0802B9A8, read; measured): cost 19, 1 at once, multiplier 199, element 0x800. A cape
(entry 26, animation 0 once, 23 frames) at his whole pixel, following him, its frames' boxes, song 0xD1 (measured:
frames 0-22). Its element 0x800 is its effect: an enemy it hits whose own table entry (0x080E9644 + id x 0x24, +0x1A)
has that bit (21 of Aria's 113) has its HP and MP swapped, once (the enemy damage routine `sub_0806B7D8`, read).

On the station (`mantle_*`, kind 0x36; VERIFIED by `soma-reds5e` T on both bases): at his whole pixel frames 0-22, the
sprite in its boxes hit once, 0xD1. **For the lead:** Fusion's sprites have no MP, so it deals its damage only (built
so: the survey's kind N). Options: (1) as built; (2) a swap's likeness on the station, e.g. a sprite's health set to
what Aria's swap would give for its kind (needs a table of the station's sprites; not proposed further). Mutation
`mantlenobox` (`REDS_MUT_MANTLE_NO_BOX`).

### 40.23 Gladiator (canister 19; a Super Missile soul; built)

Aria (`SkillGladiatorUse` 0x0802B4C8, read; measured): cost 30, 2 at once, multiplier 182, element 1. A wheel (entry 24,
frame 0, 32 x 32, affine) made 8 px in front and 26 up, 2 px a frame forward, -2.5 up and 0.125 down more a frame, with
Aria's room move (flag 2, probe table 0x084F13C8: side probes 12 px out, the ceiling 14 up, the floor 14 down); its
speed 1/128 px a frame less each frame (256 frames from 2 px); a wall sends it back at half its speed, song 0x15F, and a
landing plays 0x15F; it turns by its speed / 64 a frame (0x800 at 2 px), unmirrored; box 32 x 32; stopped, it blinks 17
frames (an effect every 4: **not built**) and goes; more than 32 px off the screen it goes; song 0xC5. Measured:
(-10.25, -28.375) from his exact place on frame 0, (-12.242, -30.625) on 1, its matrix [251, -49, 49, 251] on frame 1.

On the station (`glad_*`, kind 0x37, through `th_move` with its probe table; VERIFIED by `soma-reds5e` G on both bases,
on a whole floor): its roll Aria's arithmetic to the 1/1024 px to the frame it is 32 px off the screen; landed 14 px
above the floor; its matrix on frame 1 Aria's measured (`o4_rot32`: the 32 x 32 picture as two 32 x 16 halves of one
matrix, the matrix's terms truncated toward 0 as Aria's); a wall sends it back at half its speed. **Not heard:** 0x15F
is on Aria's player 1, which `sound.c` maps to no station group (refused; lane E's map). Mutation `gladendless`
(`REDS_MUT_GLAD_ENDLESS`).

### 40.24 Disc Armor (canister 14; a Super Missile soul; built)

Aria (`SkillDiscArmorUse` 0x08027340, its chain `sub_08027140` and drawing `sub_0802DB3C`; read; measured): cost 34, 1
at once, multiplier 150, element 1. A disc (entry 7, frame 1, 32 x 32, affine) about the point 24 px above his exact
place (it follows him), at trunc(60 sin(n 0x4EC)) px (n its count from 26 down) along a heading from 0x2000 (thrown
right; 0x6000 thrown left) turning 0x276 a frame toward his front's top: out and back in 27 frames (measured: frames
0-26); its scale sin of the count after the frame, its spin 0x1B00 a frame (back thrown left), mirrored thrown left; box
32 x 32 all along; song 0xD4. Its chain (frame 2) is drawn twice between the point and the disc, a quarter and three
quarters of the way, turned to the heading and stretched across by the distance / 64. Measured: (-5.512, -19.685) from
his exact place on frame 1, (-59.892, -27.587) on 13, (-16.535, -36.945) on 23; its matrix [-1714, 1339, 1339, 1714] on
frame 1.

On the station (`disc_*`, kind 0x38; VERIFIED by `soma-reds5e` A on both bases): its arc by Aria's rule on every frame
(Aria's measured places within 1/64 px: the station keeps 1/1024), out frames 0-26; its matrix on frame 1 within 1% of
Aria's ([-1721, 1344, 1344, 1721]: the station's matrix from Aria's sine table and the scale's 0x10000 / (scale >> 8);
Aria's own product's rounding not read); the sprite on its arc hit once; 0xD4. The chain's matrix is the next slot's
(31 - (slot + 1) mod 6: only one Disc Armor is out at a time); its pictures are not compared with Aria's (INFERRED from
the routine). Mutation `discstill` (`REDS_MUT_DISC_STILL`).

### 40.25 Red Minotaur (canister 22; a Super Missile soul; not built)

Aria (`SkillRedMinotaurUse` 0x080269BC, its hit `sub_08026858`; read; measured with his MP raised): cost 150, 1 at once,
multiplier 760, element 1. An axe (entry 5, frame 0: four 32 x 32 parts, a 64 x 64 picture) swung about the point 26 px
above where he was at the throw, from 0x4000 (right; 0xC000 left) turning 0x800 a frame less 0x40 a frame, its scale
growing to 2 over 16 frames (128 x 128 on the screen) and shrinking after frame 80; an unseen box 64 x 64 at 80 px from
the point along its angle hits from frame 16 to 80 (measured: the hit's place (-78.7, -41.6) on frame 0, its matrices).
**Not built: the picture does not fit the red souls' tiles** (64 tiles in four 32 x 32 parts; the red souls have 29 x 2,
`m3-heroes.md` 6), and turning a picture of several parts needs each part's place turned too (as Kyoma Demon's are
scaled, 40.18). **For the lead:** (1) the axe's swing and hits with its picture drawn from a smaller part of it (its
blade only, 32 x 32 at most, about the box's place); (2) the hits only, with no picture; (3) more OBJ tiles for the
red souls while it is out (none are free while he plays, `m3-heroes.md` 6).

### 40.26 What is left after this commit (lane O4)

Werejaguar, Weretiger and Balore (Aria moves him: his own pose and speed, through `UseSoul`, `sub_08019478`, by the
record's use type: Weretiger -3.5 up, Werejaguar 3 px forward less 0.25 a frame, Balore a lunge of 4 px at its pose's
third key frame; 16, 16 and 50 frames of invincibility; their pictures on him, ended when he leaves the pose), the
blasts' explosion graphics, the Killer Fish's swim (Killer Doll: 40.27).

### 40.27 Killer Doll (canister 23; its throw built, its drawing of the enemies for the lead)

Aria (`SkillKillerDollUse` 0x08024F38, decompiled; measured): cost 20, 1 at once, multiplier 0, element 0. A doll
(entry 6, animation 0 or 1 by chance, looped) made 8 px in front and 16 px up, 1.5 px a frame forward and -2.5 up; each
frame it moves, then 0.125 down more (to 8); falling, the pixel below it in a block puts it on that block's top row
(measured at rest 1 px below his feet) and its speed across loses 1/4 px a frame there (1/256 in the air); rising, a
block 32 px above stops it; a block 8 px before it at 16 px up puts it back and sends it back at half its speed; 180
frames, then 30 blinking, gone; more than 24 px off the screen it goes; song 0xE5. **It has no box** (no hit is set up:
read): it hurts nothing. Its effect: the enemies' target (`gEwramData + 0x13168`) is the doll while it is out, so Aria's
enemies go for it (40.2; read in the routine and the shared enemy helpers). Measured thrown left: (-9.75, -18.5) from his
exact place on frame 0, at rest (-68.191, 1) from frame 78, blinking from 180.

On the station (`kd_*`, kind 0x39; VERIFIED by `soma-reds5c`'s session, check `soma-reds5e` K on both bases, on a whole
floor): its flight Aria's arithmetic (its measured places on frames 0 and 1), at rest on the floor's top row, blinking
from 180, gone after 209 (as read: 30 frames; Aria measured to 199); the sprite on its path not hurt; 0xE5. **Not built:
its drawing of the enemies** (the lead's choice, 40.2: which sprites' AIs see the doll's place as Samus's). Mutation
`kdfloat` (`REDS_MUT_KD_FLOAT`).

### 40.28 What lane O4 leaves (2026-11-20)

- **Built** (each with a part of `soma-reds5c`, `soma-reds5d` or `soma-reds5e` on both bases and a mutation recorded
  failing): Werewolf, Harpy, Une, Needles, Man-Eater, Ukoback, Fish Head (40.8-40.14); Dryad, Biphron, Kyoma Demon
  (40.15, 40.16, 40.18); Nemesis's figure and Chronomage's clock (40.17, 40.19: their effects for the lead); the Super
  Missile souls Skull Millione, Flame Demon, Killer Mantle, Gladiator, Disc Armor (40.20-40.24); Killer Doll's throw
  (40.27). `reds.c` `any_sprite` now passes by the sprites a slot has already hit (40.16: frame time, nothing dealt
  changes).
- **For the lead** (none chosen here):
  1. Nemesis (40.17): its effect: as Aria (the chosen sprites lose him: 40.2's hook with no target; recommended), no
     touch damage while it is out, or both.
  2. Chronomage (40.19): its stop: the chosen sprites' AIs not run for 300 frames (recommended), Fusion's freeze, or
     with the bosses too; and whether to build its negative palettes and its held music.
  3. Killer Mantle (40.22): its HP and MP swap has nothing to act on (Fusion's sprites have no MP): damage only, as
     built, or a likeness of the swap.
  4. Red Minotaur (40.25, not built): its 64 x 64 axe does not fit the red souls' tiles: a smaller picture, no
     picture, or more tiles while it is out.
  5. Killer Doll (40.27): its drawing of the enemies is 40.2's question (the same hook as the Waiter Skeleton's dish).
  6. Readings to confirm: Kyoma Demon's 187 frames of Fusion's timer for Aria's 180 of no damage (40.18); one hit a
     sprite for a soul that makes several objects in one slot (Biphron, Skull Millione: 40.16, 40.20); the Biphron's
     fires drawn and met by turns, half a frame (40.16, frame time on the MARS demo base).
- **Not built:** Werejaguar, Weretiger and Balore (Aria moves him: his pose, his speed and his invincibility through
  `UseSoul` `sub_08019478` by the record's use type, 40.26; their pictures on him and ended with the pose: on the
  station they need `soma.c`'s movement, not `reds.c` alone); Red Minotaur (above); the blasts' explosion graphics and
  the other effects of Aria's common sheet (Needles' burst, Flame Demon's, the Gladiator's end; `sub_08045CEC`); the
  Killer Fish's swim in water and its 0xDA (7.5); the Dryad's healed number.
- **For lane E (sounds):** `sound.c` refuses Aria's songs on player 1 (no station group): the Gladiator's 0x15F (its
  landing and its bounce) is not heard (40.23); Skull Millione's 0xC9 was not seen started (40.20, not investigated).
- **For lane I:** six checks more (`soma-reds5c`, `soma-reds5d`, `soma-reds5e`, each with `-mars-demo`); the
  `any_sprite` change touches every soul of `reds.c` (40.16; `soma-reds`, `soma-reds5`, `soma-reds5b`,
  `soma-redsouls`, `soma-elements`, `soma-boss-charge` pass); `soma-combat` E and `soma-faults` U threw Ukoback as a
  soul not built: they throw Weretiger (36) now; `tools/spikes/soma-souls/red_soul.py` raises Aria's
  maximum MP when `--mp` is above it (the dearer souls). Measured in Aria for this lane (`build/soma-combat/red-<name>/
  red.json`, not committed): every soul above, Balore and Red Minotaur with MP raised.

### 40.29 Lane O5 (2026-11-20): the souls that move him, how; Werejaguar (canister 16; a Super Missile soul; built)

Lane O5 continues lanes O, O3 and O4 (their contexts ran out) on 40.28's list. Its souls move HIM, so they are built in
`src/soma/soma.c` (`struct Body`, `soma_body_begin`, `body_late`, and his ground-lock branch, fall and landing) as the
Giant Bat's and Black Panther's moves were (`m8-soma-mode.md` 29-30), with their pictures and boxes in `src/soma/reds.c`
("Lane O5": kinds 0x3A and 0x3B through round 5's hooks) and the throw's pose in `combat.c` `sc_soul_throw`. Check
`soma-reds5f` (`tools/emu_checks/soma_reds5f.py`, and `-mars-demo`), in `soma-reds5c`'s session. Each measured in Aria
first with a new spike, `tools/spikes/soma-souls/body_soul.py` (his entity per frame: place and speeds, flags, state,
animation, the no-damage count, his body's OAM; with keys held, or thrown in a jump), and `red_soul.py` for the soul's
entity.

**Aria, read** (cvaos `UseSoul` `sub_08019478` and the player's state 2 at 0x0801C6D8; VERIFIED read): a red soul's
record +4 is its use type: 0 for every red soul but these three (Weretiger 1, Werejaguar 2, Balore 3: read from all 56
records). His pose while a soul is used is the table 0x080E1918 by `use type * 2 + in the air` (0: 22 and 49; 1: 78 and
78; 2: 79 and 79; 3: 80 and 80). On the ground the throw sets, by type, Weretiger: his vertical speed -3.5 px a frame
(0xFFFC8000) and his fall's second acceleration (+0x54) -1/16; Werejaguar: his speed 3 px a frame forward; Balore: his
+0x0B, which the state-2 handler turns into a lunge of 4 px a frame forward with song 0xEB on the frame his pose's
entry index (+0x6E) is 3; and a count at the player's +0x1E of 16, 16 and 50 frames. In the air only Balore's count is
set (20). His hit routine (`sub_08021654`) returns at once while +0x1E is not 0: no damage and no hurt. The soul's own
entity (40.29-40.31: `Skill_Werejaguar_Weretiger_Use` 0x08027608, `SkillBaloreUse` 0x0802C2C4) is a picture on him,
deleted when his flags leave the pose (+0x10 & 0x180 not 0x100).

**Aria, measured** (`body_soul.py`, VERIFIED; the castle room of 0x8001, thrown left, frame f the f-th after the
press): every move is by the speed of the frame before, then the state handler (so the dash's first 3 px is frame 1);
in state 2 on the ground his speed slides to rest by 0.25 px a frame; in the air a direction held sets the walk's
1.5 px a frame (his facing kept: RIGHT held thrown left, he turns only after the pose); A held or not changes nothing of
the pounce (no cut, no float); thrown in a jump the A cut applies (A let go: -0.023 px a frame, as an ordinary jump);
a landing ends state 2 (Balore thrown in a jump: state 0 and animation 13 on its landing frame, its soul gone). The
no-damage count reads 15 on the press frame and 0 on frame 15 (Balore 49 and 0 on frame 49; in the air 19 and 0 on
19). His body's two OAM entries are drawn on every frame: **no blink**.

**Werejaguar** (byte 35; cost 40, 1 at once, multiplier 260, element 0; Aria measured): his pose 79 for its 36 frames
(state 0 on 36 with 79 held, 0 on 37); his place 3 px on frame 1, then 0.25 less a frame, 19.5 px to frame 12, then
still; its soul (entry 8, animation 1, the record's +0xE) at his whole pixel every frame 0-20 (its 22-frame animation
less one), its frames' boxes (none to frame 5; then (4, -29, 16, 8) to (18, -40, 32, 32)), its pictures in OAM on
frames 1-21; song 0xEB; the red souls' wait 15 (`sub_08042A54(1, 0xF)`: one hit a sprite a throw, the box being out 15
frames).

**On the station** (VERIFIED by `soma-reds5f` J on both bases): `sc_soul_throw` sets his pose from Aria's table and
`soma_body_begin` his speed (3 px a frame); his ground-lock branch slides it (combat.c `sc_slow`), so his place is
Aria's measured on every frame 0-15 to 1/1024 px; the pose 79 for its 36 frames; Fusion's invincibility timer read 8
after frames 0-14 and 0 after 15 with his colours not flashed (below); the slot (kind 0x3A) on his whole pixel frames
0-20, its pictures in OAM frames 1-21 from entry 8's sheet, the sprite in its boxes hit once; MP 40; 0xEB on the frame
after the press. **The no-damage count** (**a Reading** for Aria's +0x1E): while it runs `body_late` holds Fusion's
invincibility timer at 9 (Fusion counts it down to 8 before its sprites meet him: every touch skips him while it is not
0, mf `sprite_util.c`), `soma_gfx.c` shows no flash while the timer is the count's (struct Body +4 and the timer 9 or
less: Aria shows no blink), and the timer is put back to 0 when the count ends (a timer above 9, a hit's, is left
alone). Mutations `bodystill` (`REDS_MUT_BODY_STILL`: his speed not changed), `bodyhurt` (`REDS_MUT_BODY_HURT`: no
count), `bodynobox` (`REDS_MUT_BODY_NO_BOX`), `bodynone` (`REDS_MUT_BODY_NONE`: the ordinary throw's pose, nothing
moved): each fails J (VERIFIED, `build/mut-o5-<name>/`, not committed).

### 40.30 Weretiger (canister 16; a Super Missile soul; built)

Aria (byte 36; cost 40, 1 at once, multiplier 280, element 0; the same routine, animation 0; measured): his pose 78
for its 24 frames, then 12 (state 0 on frame 24, in the air); his height -3.273 px on frame 1 and his fall's rule on
(the top -25.312 px on frame 15, landed on frame 35: every frame's place in `soma_reds5f.py` TIGER_Y); its soul at his
whole pixel frames 0-22, its box frames 2-12 ((4, -43, 16, 24), (5, -44, 16, 56)), its pictures in OAM frames 3-13 (its
first and last frames have no parts); 0xEB. With RIGHT held from frame 3: 1.5 px a frame from frame 4 to the landing,
facing left to frame 24.

On the station (VERIFIED by `soma-reds5f` T on both bases): `soma_body_begin` sets struct Body +1 (`pend`) and the pounce
starts on the frame after the press (`S.vy` -3.5 px a frame and `MV.ay` -1/16 before that frame's fall: the station's
fall moves by the frame's own speed, Aria's by the speed before, so starting it a frame later gives Aria's places);
his ground-lock branch keeps it from the A cut and float, as Aria's state 2; his height Aria's measured on every frame
0-35 to 1/1024 px; the frame after the pose shows 12 (the throw's end animation 0xFE for a pounce from the ground);
RIGHT held moves him 1.5 px a frame from frame 4 to the landing with his facing kept (struct Body +0 lasts the pose and
the frame after it, Aria's state 0 already there); the slot frames 0-22 on him, its OAM frames 3-13; the sprite above him
hit once; 15 frames with no damage; 0xEB. Mutations as 40.29 (each fails T).

### 40.31 Balore (canister 23; a Super Missile soul; built)

Aria (byte 50; cost 120, 1 at once, multiplier 660, element 0; measured with MP raised): his pose 80 for its 61 frames
(state 0 on 61, 80 held; 0 on 62); still to frame 24, then the lunge: 3.75 px on frame 25, 0.25 less a frame, 30 px to
frame 39; 0xEB on frame 24 (read: the state-2 handler); its soul (entry 30, animation 0) at his whole pixel frames 0-41,
its boxes from frame 20 ((-18, -37, 24, 24): behind him, then in front), its pictures in OAM frames 1-42; 0x1A1 (0x19F
while `sub_080213F4` sees a scene's entity counting 1-199: not on the station); the red souls' wait 60 (once a throw);
no damage for 50 frames. Thrown in a jump: no lunge, 20 frames with no damage, the landing ends the pose and its soul.

On the station (VERIFIED by `soma-reds5f` B on both bases): his place Aria's measured on every frame 0-41; the lunge's
frame from Aria's animation 80 (combat.c's attack clock 1 + the first three entries' durations, read at the throw);
0xEB on frame 24; the pose 80 for its 61 frames; the slot (kind 0x3B) frames 0-41 on him, its OAM frames 1-42; the
sprite before him hit once; 49 frames with no damage; 0x1A1. Thrown in a jump: no lunge, 19 frames with no damage, and
on the landing frame the pose has ended (combat.c's clock 0), the slot is gone and he shows 13 (soma.c's landing ends
a body soul's pose). Mutations as 40.29, and `bodylandon` (`REDS_MUT_BODY_LAND_ON`: the pose goes on after a landing),
each fails B.

**Not built or not checked:** what the three do when another owner throws them (lane S's mirror): its soul's picture and
box follow the mirror and only its animation ends it; the mirror is not moved (**a Reading**; not run by a check). A
hit or a back-dash (L) during the pose ends it and its soul at once (soma.c's cancel; Aria's own rule there not
measured: INFERRED from the soul's end test). The Werejaguar's dash and Balore's lunge stop at walls as his walk does
(not run by the check). **Seen, for lane I or the lead:** Aria ends state 2 on a landing (measured above for Balore);
the station's ordinary air throw (kind 5) goes on as a ground throw after a landing (combat.c `sc_landed`: ASSUMED
there, not measured), and the station draws the ordinary throw's pose 22 in the air where Aria's table gives 49. Neither
is changed here (other souls' checks expect them); the body souls follow Aria's.

**Taken:** IWRAM 0x03006DD4-0x03006DDB, `struct Body` (soma.c: +0 the use type while the pose and the frame after run,
+1 the pounce's start, +2 the lunge's clock, +3 frames with no damage left, +4 the timer is the count's, +5..+7
counters), in lane O's round-5 range (0x03006DD2-0x03006DFF was free: lane O3's hand-over); no OBJ tiles or row beyond
the red souls' (entry 8's frames take at most 6 columns, entry 30's 10, of 0x80-0x9C and 0xA0-0xBC; row 2); no patch
site. Symbols (`symbols.txt`, "Lane O5"): the two routines and the pose table.

### 40.32 The Killer Fish's swim in water, with its 0xDA (canister 3; built)

7.5 built its leap; this is its other half. **Aria, read** (`SkillKillerFishUse` 0x08027C58 states 1 and 3, its move
`sub_08069CF4`, the surface's `sub_0806E5FC`; VERIFIED read): at its animation 1's end (frame 24) it asks for water at
its place and 16 px above (`sub_08001F3C`); in water it swims: song 0xDA, animation 0 upright, its box on; toward the
nearest of Aria's four tracked enemies (`gEwramData + 0x13194`, by squared distance; a scene's entity at +0x13220
first): when that one is more than 32 px above or below (0x200000), its vertical speed 1/128 of the height and its
acceleration 1/128 of that (16.16, `asr 7` toward 0), else none; each frame its speed across (the throw's 2.5 px a
frame forward) and then v += a capped at 3 px a frame (the move's stack argument 0x30000) and the move; a probe 8 px
before it in a wall puts it back out (the flags' bits 0-1) and ends it (a splash of Aria's common sheet, `sub_08045CEC`,
and state 4, deleted the frame after); whenever the pixel 7 px above it is not water (bit 7 of the flags) it is put
down to the first of the next 8 pixels that is (`sub_0806E5FC`), its vertical speed 0 and its acceleration 1/64; its
floor and ceiling probes push it out (not read further); more than 48 px off the screen it goes.

**Aria, measured** (`red_soul.py "Killer Fish" --arrival 0x8022 --dir RIGHT --walk 200 --idle 200 --then
"RIGHT:60,none:90"` with the room's fish moved away: he stands in the pool of 07-04, `--kill`, `--idle` and `--then`
added to the spike for this; VERIFIED): state 3 on frame 24, its place unchanged that frame, then 2.5 px a frame across
from frame 25 (no enemy: no vertical move); its box's +0x72 is 5 from frame 24 and 7 before (bit 1 set: the box off, as
the Werejaguar's routine marks a frame without a box), shown every frame; at a wall on frame 38 its place went back
from 153 to 151 (the probe at 159, a face at 160) and it was gone on 39, the splash (OBJ tile 0x180, row 7) shown after.

**On the station** (`reds.c` `fish_swim`, from `fish_step` at its animation's end; VERIFIED by `soma-reds5f` F on both
bases): water is soma.c's liquid at the room pixel (`soma_liquid_px`: his own probes', Fusion's water, lava and acid:
**a Reading**); the check makes the room's water by its effect line (`gCurrentRoomEntry.effectY`, Fusion's water
movement offset measured and allowed for). In water at frame 24 it swims (lane O's per-slot side state: the target byte
1, its vertical speed in the slot's `vy` and its acceleration in the frames word, 16.16), 0xDA that frame, its places
Aria's rule to 1/1024 px on every frame to its last (homing on the sprite 34 px above, put under the surface), drawn
upright every frame, the sprite in the water hit once (its box 48 x 32 about it, as the leap's); before a wall put back
out (the probe on the face + 1, the fraction kept) and gone the frame after. Out of water nothing changed (`soma-reds`
F passes on both bases). The enemies it chooses among are the sprites a seeking soul may choose (combat.c
`sc_red_target`), by their middles (**a Reading** for Aria's tracked four and their places); its floor and ceiling:
its middle moving into a block stays where it was, vertical speed 0 (**a Reading**, not run by the check). Mutation
`fishdry` (`REDS_MUT_FISH_DRY`: it leaps in water too) fails F (VERIFIED). Not built: the splash at a wall and the
leap's water drops (Aria's common sheet: 40.33).

**For the lead (new; none chosen here):** Aria's leaping Killer Fish has its box off (+0x72 7 through its wait and
leap, measured; on only while it swims), so out of water it hurts nothing in Aria. The station's leaping fish has hit
since round 4 (7.5: "a sprite put on it as it leaps is hit once"). Options: (1) as built (it hits while it leaps:
more useful on the station, which has little water); (2) Aria's (it hits only while it swims). Nothing changed here.

### 40.33 The blasts' explosion graphics: they do not fit the red souls' row (not built)

The brief: build them if they fit the red souls' tiles and row (0x80-0x9C and 0xA0-0xBC, row 2), else say why and
stop. **Aria, read:** the thrower's blast (Bomber Armor's bomb, Zombie Soldier's grenade: `Skill_Skeleton_..._Use`
0x08025784 state 2) makes, every other frame for 16 frames, an effect of Aria's common sheet (`sub_08045CEC(x, y, anim,
row)`: animation 4 in palette row 6, at a random place within 4 px; the sprite 0x0820ED60 and the sheet 0x081C15F4,
resident in Aria's OBJ tiles 0x100-0x1AF). **Measured** (`red_soul.py "Bomber Armor" --gfx 70,84,95`, VERIFIED): during
the blast (frames 80-100) up to 25 OAM entries at once from that sheet, 8 x 8 sparks and 16 x 16 fire and smoke (tiles
0x102, 0x144, 0x145, 0x164, 0x180, 0x181, 0x18A, 0x18B, 0x1A0, 0x1AA: about 12 of the red souls' 29 columns), in **two**
palette rows, 6 and 7 (colours 0x08209A40 and 0x08209A60), while the bomb itself is drawn on in a **third** (row 4,
colours 0x080E2AE4, in place of its own row-2 colours before the blast). **Why not built:** the tiles would fit; the
colours do not. The red souls have one palette row (2), and no other OBJ row is free while he plays (`m3-heroes.md` 6),
so the blast's three palettes cannot be shown at once (in row 2 alone the bomb or the fire would take the other's
colours). Not built; nothing changed.

The other effects of the common sheet (Needles' burst, Flame Demon's, the Gladiator's end, the Killer Fish's splash
and drops; Aria's single `sub_08045CEC` calls in one row each) were not built either: each is drawn while the soul's
own picture still shows in row 2 (the splash after the fish is gone is the one exception), so each needs a second row
too. **For the lead (new; none chosen here):** (1) leave them out (as now); (2) a row for the souls' effects (none is
free: one of Fusion's own would have to be borrowed while a soul is out, as row 2 is, `xpar.c`); (3) the effects in
row 2 with the soul's own colours (wrong colours, Aria's shapes); (4) Fusion's own explosion (its sprite and row, as
Mandragora's end uses Fusion's Power Bomb explosion, 40.1) for the blasts.

### 40.34 What lane O5 leaves (2026-11-20)

- **Built** (each with a part of `soma-reds5f` on both bases and a mutation recorded failing): Werejaguar, Weretiger and
  Balore, who move him (40.29-40.31: his pose, speed, time with no damage, their pictures and boxes on him); the Killer
  Fish's swim in water with its 0xDA (40.32).
- **Not built:** Red Minotaur (40.25: the lead's choice); the blasts' explosion graphics and the other effects of
  Aria's common sheet (40.33: they need more palette rows than the red souls have).
- **For the lead** (none chosen here): the Killer Fish's leap with or without its box (40.32); the common sheet's
  effects (40.33, options 1-4). Seen for lane I (40.31): Aria ends any throw's pose (state 2) on a landing, and shows
  49 for the ordinary throw in the air; the station's ordinary throw goes on as a ground throw after a landing and
  shows 22 in the air (both unchanged here: other checks expect them).
- **For lane I:** two checks more (`soma-reds5f`, `soma-reds5f-mars-demo`); `soma-combat` E and `soma-faults` U throw
  Red Minotaur (48) as the soul not built (Weretiger is built); `tools/spikes/soma-souls/red_soul.py` gained `--idle`,
  `--then` and `--kill` (a castle water room: 40.32); a new spike `tools/spikes/soma-souls/body_soul.py`. RAM: struct
  Body, IWRAM 0x03006DD4-0x03006DDB (`m3-heroes.md` 6). `soma.c` exports `soma_body_begin` (combat.c's throw) and
  `soma_liquid_px` (reds.c's fish); `soma_gfx.c` shows no flash while Fusion's invincibility timer is a body soul's
  count.
- **The suite** on this branch at 5d50a16 (lane O4's d0f98be and lane I's 5497be4 merged; `make test JOBS=6`): 243 unit
  tests OK and all 327 emulator checks passed, no re-run needed (VERIFIED). Mutation results in `build/mut-o5-<name>/`
  (not committed); the test images removed.

## 41. Round 6, lane O (2026-11-20): the lead's answers for the red souls

The lead answered round 6's questions on 2026-11-20 (`00-lead-directives.md`, "round 6's questions answered"; the plan
`m8-orchestration.md` 14.3, lane O). Code: `src/soma/sight.c` and `sight_orig.s` (new: what the enemies see),
`reds.c` (the souls that set it, the Biphron, the Killer Fish, the blasts), `combat.c` (Killer Mantle's kill, the
Biphron's waited hits). Checks: `soma-sight` (`tools/emu_checks/soma_sight.py`) and `soma-reds6` (`soma_reds6.py`), each
with `-mars-demo`, in `soma-reds5c`'s session (Sector 1 room 21); `soma-reds` F and `soma-reds5d` B changed for the new
rules. Every part passes on both bases and each mutation below fails its part (VERIFIED; results in
`build/mut-o6-<name>/`, not committed). `soma-boss-charge` and `soma-lag` pass with the hook in (VERIFIED).

### 41.1 Waiter Skeleton and Killer Doll draw the enemies (built)

The lead: "Waiter Skeleton and Killer Doil should attract all enemies that aggro towards Soma, as well as X-Parasites.
No bosses affected"; "Killer doll doesn't do contact damage, only draw". This is 40.2's option 2.

- **The hook** (VERIFIED read, mf `sprite.c` and the disassembly): Fusion's `SpriteUpdate` (vanilla 0x0800E7E8) runs
  `SpriteUtilSamusAndSpriteCollision` once, then for each sprite its AI through `_call_via_r0`, then
  `SpriteUtilSamusStandingOnSprite`. Two guarded longjumps take the AI calls (0x0800E84C, secondary sprites;
  0x0800E870, primary; 8 B each, r3 free; the routine's 0x2D4 bytes are equal on vanilla, mars and mars-demo, VERIFIED
  with `patchspec.py guard`). `sight_orig.s` re-does the displaced instructions and enters the AI at once while struct
  Sight +0 is 0; else `sight.c` `soma_ai_call`. For a chosen sprite the AI runs with another place in `gSamusData`'s x
  and y (+0x16, +0x18) for its call only, the real place put back after: every read of her place inside the AI (the
  shared `sprite_util.c` helpers and the direct reads) sees it, and her touch and standing (outside the call) keep his,
  so a sprite still hurts him where he is. No AI of the chosen set writes her place (mf, VERIFIED by search: only the
  pads, the gunship and the bosses Nettori, Omega Metroid, Ridley, Yakuza and Zazabi do).
- **The chosen set** (`sight.c` CHOSEN, a 256-bit table by mf primary id; a secondary sprite counts as its primary,
  `primarySpriteRamSlot`): 72 ids, every enemy and the X parasites that fly at her (0x34, 0x36, 0x38 and the blue X
  0x74); no boss, no X that forms a boss or an event's Zebesian, no pad, item, platform, spawner, hazard, animal, event
  sprite or Geron (**a Reading** of "all enemies that aggro towards Soma": the list is in `sight.c`'s comment). Never
  redirected: a sprite whose touch with him Fusion found this frame (`SPRITE_STATUS_SAMUS_COLLIDING`: an X he absorbs,
  a grab), one dying, spawning from or turning into an X (poses 0x57-0x5B), an X being absorbed (0x5E), anything while
  he is not the hero, and the souls of another owner (lane S's mirror) set nothing.
- **The place**: the dish's (Waiter Skeleton: the thrower's variant that rests, flag 0x400, `th_step`), at the floor its
  rest probe stands on, from the throw to its end; the Killer Doll's (`kd_step`) through its rest and blink. Both at
  once: the later slot's place. **Reading** (the directives): an enemy that reaches the dish or the doll does nothing
  to it (neither has health; Aria's rest their time whatever touches them). The Killer Doll has no box (as built in
  40.27, VERIFIED again: K, the Zebesian's health unchanged).
- **On the station** (VERIFIED by `soma-sight` D and K on both bases): the room's Zebesian put 38-39 px before him,
  facing him, walking (Fusion's `ZebesianGroundCheckInRange`: Samus in front within 4 blocks starts its jump warning,
  0x17; behind within 13 its turn, 3): with the dish (rested 76 px before him, Aria's 76.25) or the doll (78 px in room
  21's geometry) behind it, it turns round to it and never jumps at him; struct Sight counts the AI calls run with the
  place and holds it; with the soul gone it jumps at him at once. Mutation `off` (`SIGHT_MUT_OFF`) fails D.

### 41.2 Nemesis, as in Aria (built)

The lead: "Nemesis, as in Aria, enemies can't see Soma, they can still hit him". **Aria, read** (40.17): while it is out
the enemies' target (`gEwramData + 0x13168`) is none and the shared helpers answer with each enemy's own place.
**Aria, measured** (new spike `tools/spikes/soma-souls/nemesis_aria.py`: the room left of 00-00, its Minotaur moved 34 px
before him; VERIFIED): with the target held at none (Nemesis's own effect, without the throw, which the stairs there
refused) the Minotaur stayed in its state 0 for 330 frames and never hurt him; without it, it turned to state 1, walked
to him and hit him for 51. So in Aria an enemy that has not seen him stays idle.

**On the station:** Fusion's detection helpers test her place against ranges (`SpriteUtilCheckSamusNear*`, read), so
the sprite's own place would put "her" in every range (the opposite of Aria's result). While Nemesis is out (`nem_step`,
330 frames) a chosen sprite's AI sees her place at its own x and 0x2000 sub-pixels (128 blocks) below it: out of every
range (the helpers test the y range first or both) and no way across for a chaser; the X parasites, which fly to her
whatever the range, see their own place and hover (Aria's chasers stop: their speed toward their own place is 0, read).
**Readings** both. Their touch still hurts him (the collision is outside the call). VERIFIED by `soma-sight` N on both
bases: the Zebesian 40 px before him facing him neither jumped, shot nor turned in 60 frames (it stood: pose 9-0xA),
struct Sight +0xA counted; put on him (not frozen) with his invincibility let go, it hurt him on frame 12. Mutation
`off` fails N (and D, K, C).

### 41.3 Chronomage: chosen sprites stand, negative palettes, held music (built)

The lead: "Chronomage: Chosen sprites don't run, add negative palettes and held music"; **Reading** (the directives):
the chosen sprites are 41.1's set.

- **The stop** (`chr_step` while Aria's count 0x4BE runs: frames 0-299, 40.19): a chosen sprite's AI is not called and
  its animation does not advance (its `animationDurationCounter` put back by one before `SpriteUpdateAnimation` adds
  one), as Aria's stopped enemies skip their whole update; its stun flash still counts down and his attacks still meet
  it; a sprite he kills meanwhile dies at once (its dying poses run). VERIFIED (`soma-sight` C, both bases): the
  Zebesian placed 40 px before him in the stop kept its place, pose, animation frame and counter to frame 300 and
  acted from 301 (jumped at him).
- **The held music**: Fusion's own hold and its letting go (mf `unk_3190` and `unk_3338`, DecreaseMusicVolume's and
  ResetMusicVolume's: they hold the groups of mask 0x4D and back up their channels; same 0x320 bytes on every base,
  VERIFIED), with his groups 2, 3 and 6 marked busy around the call (TrackData +0x1C) so that only the music holds.
  Measured in room 21: the music plays on group 0 while `gMusicInfo` +0x20 is 0, which makes the routine take group 1,
  and it holds a track only while its +0x1E has bit 1 (read): the call alone held nothing (VERIFIED). So for the call
  +0x20 names the playing group and bit 1 is set on it; both are put back. VERIFIED: group 0's +0x1E bit 0 (held) from
  the stop's first frame to its last, clear after. Mutation `nohold` (`SIGHT_MUT_NO_HOLD`) fails C.
- **The negative**: while the clock is out (frames 0-331), Fusion's faded-palette path (`gColorFading` +4 asks
  `ColorEffectCheckTransferFadedPalette_SkipSamus` to copy EWRAM palette 1 at V-blank, OBJ rows 2-15 only) with each
  colour's channels 31 - c (c ^ 0x7FFF): every BG row and OBJ rows 4, 5 and 7-15 (rows 0-2 his and his souls', 3 and 6
  the HUD's and minimap's, which Fusion's own fades keep too). The colours as they were wait in Fusion's palette 3
  (ASSUMED unused while he plays: only special fades read it) and go back at the end in the same room (another room
  has loaded its own). Aria fades in over 16 frames and out over 32 (`SkillChronomageUse`'s 0x12FE4, read); the
  station's is whole from the first frame to the last (**a Reading**: a fade's steps would each cost a frame's time).
  VERIFIED: BG colours 1, 33, 100, 200 and OBJ row 8-9 colours the negative on frames 30, 200, 310; as before after the
  clock (BG row 1, the hatches', which Fusion cycles itself, left out of the comparison); the HUD's row unchanged.
  Mutation `noneg` fails C. Not covered: Fusion's hatch cycle and animated BG rows write their own colours during the
  stop (not inverted until the end); a power bomb or a door's fade during the stop uses the same buffers (ASSUMED
  rare; not run). A door during the stop: the new room's colours are its own (no negative there, nothing put back);
  the music held goes on held when the next room plays the same track, and a new track starts unheld (INFERRED from mf
  `music_wrappers.c`, not run). A swap to Samus while a soul of his is out: the first sprite update after it lets the
  music go on, puts the colours back and stops every redirect (`soma_ai_call` with his switch clear; INFERRED from the
  code, not run).

### 41.4 Killer Mantle kills the lead's seven at once (built)

The lead: "Killer Mantle: One-shot kill on: Gold Space Pirates, Kagos, Rippers, Namihe, Fune, Gerubus, Powamp (relevant
for logic). Regular damage on other enemies and bosses". By mf id (`sight.c` MANTLE_IDS, VERIFIED read in
`include/constants/sprite.h`): GOLD_ZEBESIAN 0xA2, KAGO 0x22, RIPPER 0x88, NAHIME 0x60 (mf's spelling of Namihe), FUNE
0x61, GERUBOSS 0x71, POWAMP 0xBD; primary sprites only (a Kago's insects, the Fune's and Namihe's shots are not on the
list; the gold Zebesians' door lock 0xC8 is another sprite). In `combat.c` `attack_box`, the one path every red soul's
hit takes: Killer Mantle's hit on a listed sprite meets it whatever its weakness (the Ripper's Screw Attack rule
included) and deals its whole health; every other sprite and boss its ordinary damage. VERIFIED (`soma-sight` M, both
bases): the Zebesian took 44; with its id read as 0xA2, 0x88 and 0xBD for the cape's hit, each lost all 500 and struct
Sight +0x14 counted the kill. Mutation `mantle` (`SIGHT_MUT_MANTLE_NONE`) fails M. **For lane P:** Powamps are passed
by Killer Mantle (the lead: "relevant for logic").

### 41.5 Biphron hits as many times as Aria's (built)

The lead: "Biphron multihits, compare to Aria". **Aria, measured** (`nemesis_aria.py run biph --soul 37 --dump 37`,
the Minotaur 70 px before him on the flat floor of the room left of 00-00; VERIFIED): five hits of 29 (its HP at
entity +0x34: 200, 171, 142, 113, 84, 55) on frames 25, 38, 51, 64, 77 after the press, 13 apart; its +0x74 set at each
hit and clear 12 frames later (read: the fires are entities of their own, `sub_080286BC`, each with its own hit
record, `sub_0804277C(e, 5, 0, 0)`). **On the station:** a fire's box goes through the red souls' wait (combat.c
`sc_red_hits_wait`, the Slime's and the spear's `RW`, 13 frames; the sprites whose wait runs passed by first for the
frame's cost) instead of once a throw; Zazabi's own rule stays once a throw. VERIFIED (`soma-reds6` B, both bases, the
Zebesian 70 px before him on a whole floor): hits on frames 25, 38, 51, 64 and 77 (Aria's five); `soma-reds5d` B (the
sprite at the first fire) five hits 13 apart. Mutation `biphonce` (`REDS_MUT_BIPH_ONCE`) fails B. Skull Millione stays
once a throw (the lead: confirmed).

### 41.6 The Killer Fish hurts only while it swims (built)

The lead: "Killer Fish should only hurt when it swims in water". Aria's box is off through the wait and the leap
(+0x72 bit 1, measured, 40.32) and on only while it swims; the station's leap no longer meets sprites (`fish_step`);
its swim (40.32) keeps its box; the blocks on the leap's path break as before (souls.c's missile rule, not Aria's).
VERIFIED: `soma-reds` F, the sprite put on the leaping fish not hurt (round 4 wanted one hit); `soma-reds5f` F, the
sprite in the water still hit once. Mutation `fishleap` (`REDS_MUT_FISH_LEAP_HITS`) fails `soma-reds` F.

### 41.7 The blasts end in Fusion's own explosion (built)

The lead: "Use Fusion's explosion for the blasts"; **Reading** (the directives): the other common-sheet effects
(Needles' burst, Flame Demon's, the Gladiator's end, the fish's splash) stay out. As a blast goes off (Zombie
Soldier's grenade, Bomber Armor's bomb: the thrower's flags 0x60, frame 80) `th_step` starts Fusion's explosion at the
middle of the blast's box (the slot's x, its y less 10): mf `ParticleSet` with PE_0xD,
`ParticleSuperMissileExplosionNoScreenShake`, a super missile's explosion with no sound or shake of its own (read; the
first 0x60 bytes of `ParticleSet` equal on every base, VERIFIED), its tiles Fusion's common particle tiles and its row
3 (mf `particle_data.c`, read), so the souls' row 2 is untouched. **Readings:** one explosion for Aria's sixteen frames
of sparks and fire; Aria's 0xD7 stays the blast's sound. VERIFIED (`soma-reds6` X, both bases, on a whole floor): for
both souls a new particle 0x0D at the blast's middle on frame 80, 0xD7 that frame, four OAM entries in row 3 with its
tiles the two frames after. Mutation `noboom` (`REDS_MUT_TH_NO_EXPLOSION`) fails X.

### 41.8 Red Minotaur, its axe in a free sprite graphics slot (built)

The lead: "More OBJ tiles if possible for Red Minotaur". Rows 0-5 hold nothing free while he plays (his cell, the
weapon, Fusion's HUD at 0x50-0x5F and 0x70-0x7F, the souls' 0x80-0x9C and 0xA0-0xBC, the numbers; `m3-heroes.md` 6).
Proposed to the coordinating session and taken with its OK (2026-11-20; its four conditions below).

- **Aria, read** (`SkillRedMinotaurUse` 0x080269BC, its hit `sub_08026858`; VERIFIED read) and **measured** (40.25):
  cost 150, 1 at once, multiplier 760, element 1. The axe (soul graphics entry 5, frame 0: four 32 x 32 parts) about
  the point 26 px above his place at the throw (it does not follow him), songs 0x1A0 and 0xCF; its angle from 0x4000
  (0xC000 thrown left) and its turn -0x800 (0x800) changed by 0x40 (-0x40) a frame; its scale 1/8 more a frame to 2; a
  count of 80 from the throw; then the turn changes twice as fast the other way and the scale falls 1/8 a frame to 0,
  and it is gone. Its hit: an unseen 64 x 64 box 80 px from the point along the angle, live from scale 2 to the count's
  end (frames 16-79). That rule gives Aria's measured angle on every frame 0-97 (VERIFIED: the measured run's angles
  against the rule, no difference) and its hit places within 1/64 px.
- **On the station** (`reds.c` "Lane O, round 6", kind 0x3C: `mino_begin`, `mino_step`, `mino_plan`): the axe by
  Aria's rule, its box through `aria_box` (once a throw, the red souls' rule; Aria's wait is 60 frames), drawn as eight
  32 x 16 halves of the four parts with one matrix (`mslot`), each half's middle turned and scaled about the point (the
  Gladiator's and Disc Armor's way, 40.23-40.24).
- **Its tiles** (`combat.c` `sc_axe_slot`): while it is out, the second-highest of Fusion's sprite graphics slots the
  room's set leaves free when there are two or more, else the highest (mf `SpriteLoadSpriteset`: slot n is OBJ tiles
  0x200 + 0x40 n and palette row 8 + n), only a slot nobody holds; the eight halves in its 32 columns (copied once in the
  V-blank, again after a door), the soul's colours in its row each V-blank. Chosen at the throw and again at a room
  change. Room 21 (Sector 1) leaves slots 7, 6, 5: the axe takes 6 (tiles 0x380-0x3BF, row 14). **With no such slot**
  (none free, or the free ones held, and always in the SA-X's room and for lane S's mirror) **it is drawn partly**:
  seven halves from the red souls' tiles 0x80-0x9B and row 2, the half whose middle is nearest the point (part 3's
  lower half: the handle) left out. Counted from the ROM's 130 spritesets (VERIFIED by a script): 108 leave slot 7 or a
  lower slot free, 22 none of slots 0-6, 15 all eight.
- **One owner test** (the coordinating session's condition 1; agreed with lane O2 on 2026-11-20, its branch
  `claude/r6-blue-souls-905f04` at 1661cc7: `struct Cd` +0 and +2 keep their meaning, blues.c asks only
  `sc_free_gfx_slot` and adds no check of its own once this is merged, and its drawer chooses again whenever a companion
  is out with no slot, so one that came out while the axe held the only free slot is drawn the frame after the axe
  goes): `combat.c`
  `sc_gfx_slot_held(slot + 1)` says who holds a slot: the axe (`struct Mino` +0), a blue companion or Shadow Knight
  (blues.c `struct Cd` +0, +2), the LEVEL UP sign (`struct Lv` +0, +4), the bonk pieces (`struct Bonk` +0, +3), a broken
  canister (`struct Cb` +0, +0xBC; playtest images), and in the SA-X's room every slot (lane S's `struct Mh` +1, or
  Fusion's SA-X or its monster present: the mirror's tiles 0x200-0x33C and rows 8, 10, 11, the monster's 0x240-0x3FF and
  rows 9-12; condition 2). The axe takes only a slot it says nobody holds, and `lv_free_slot` (which the sign, the
  element effects, the bonk pieces, the companions and Shadow Knight call) never gives the axe's slot to another user
  while an axe of his is out (the flag cleared when none is). **If lane S's mirror wears Red Minotaur** its axe always
  draws partly from the mirror's own tiles (reds_owner's), and his own axe in that room draws partly too: no axe takes a
  slot there.
- VERIFIED by `soma-reds6` R on both bases: MP 150; the station's angle equal to Aria's rule on every frame 0-97 and
  to Aria's measured on its sample frames; the hit's middle within 1/64 px of Aria's measured; the matrix on frames 1,
  2, 16, 40, 80, 90 within 2% of Aria's; out frames 0-97, gone on 98; the sprite at Aria's frame-40 hit place hit once.
  R1 (the slot): slot 6 taken, the halves on screen (six of eight there) in row 14 with the slot's tiles, its 64 tiles
  the sheet's cells, the row the soul's colours, the slot let go after. R2 (the owner test): with the bonk pieces put
  on slot 6 for the throw's frame the axe took 7. R3 (partly; condition 3): with the set made to take all eight slots
  for the throw's frame, no slot, five halves on screen (seven drawn at most) in row 2 from tiles 0x80-0x9B, the handle's
  half left out. Mutations `noslot` (`REDS_MUT_MINO_NO_SLOT`) and `drophead` (`REDS_MUT_MINO_DROP_HEAD`) fail R1 and R3
  (`build/mut-o6-<name>/`). **Readings:** once a throw (Aria's wait 60 would let a sprite be hit again after 60 frames
  in the box, which its sweep hardly allows); no blocks broken by its box (a 64 x 64 box's cells each frame would cost
  frames, as Mandragora's scream did, 40.1).
- **For `soma-combat` E and `soma-faults` U**, which threw Red Minotaur (48) as the soul not built: every red soul is
  built now. They throw the byte 56, one past Aria's last red soul (55, Chronomage), which `combat.c` `sc_resolve`
  reads as no soul (any byte from 0x38): his ground swing at no cost, as with none (U "pastlast"; E as before: nothing
  thrown, no MP). The branch of `sc_soul_throw` for a soul the unit has no code for stays, reachable from no record.

### 41.9 What lane O leaves (round 6)

- **Built:** 41.1-41.8, each with a check part on both bases and a mutation recorded failing. Every red soul of Aria's
  is now built on the station.
- **For lane P:** Powamps are passed by Killer Mantle (41.4).
- **For lane I:** four checks more (`soma-sight`, `soma-sight-mars-demo`, `soma-reds6`, `soma-reds6-mars-demo`);
  `soma-reds` F and `soma-reds5d` B changed (the leap harmless; the Biphron's waited hits), `soma-combat` E and
  `soma-faults` U (byte 56 for the soul not built, 41.8); two patch sites (0x0800E84C, 0x0800E870), struct Sight (IWRAM
  0x03006EA0-0x03006EBF), struct Mino (0x03006EC0-0x03006ECB) and the axe's sprite graphics slot in `m3-heroes.md` 6;
  `combat.c` `lv_free_slot` now passes over the axe's slot, and `sc_gfx_slot_held` is the one owner test of the free
  slots (agreed with lane O2, whose companion drawer chooses again while it has no slot); symbols under "Lane O, round 6"; a spike
  `tools/spikes/soma-souls/nemesis_aria.py`.
- **The suite** on this branch at 929ab65, Red Minotaur in (`make test JOBS=6`): 243 unit tests OK and all 341
  emulator checks passed, no re-run needed (VERIFIED; also at 8cffdc3 before it). Mutation results in
  `build/mut-o6-<name>/`; the test images removed.

## 50. Round 6, lane O2: the blue souls after the lead's answers (2026-11-20)

Lane O2 of round 6 (`m8-orchestration.md` 14.3) builds the lead's answers about the blue souls
(`00-lead-directives.md`, "round 6's questions answered"). Numbered 50 so that the red souls' sections after 40 (lane O)
do not clash. Code `src/soma/blues.c` (marked "round 6"), small marked hooks in `combat.c`, `souls.c` and
`soma_gfx.c`; checks `soma-souls-pe`, `soma-souls-de` (extended), `soma-souls-sf`, `soma-souls-dv` (new), each
`-mars-demo`. Aria's measurements in `build/soma-combat/blue-*` (copied from the main checkout; the new runs `blue-21S`,
`blue-21L` made here).

### 50.1 Persephone heals only from sprites with health

The lead: "Persephone: Only sprites with health".

- **What round 5 did** (VERIFIED by reading `combat.c` and the check below): 5 HP on each frame its box dealt damage.
  Its box already met no sprite without health (`attack_box` skips health 0), no free X parasite (Fusion gives them
  health 1 and `IGNORE_PROJECTILES`, `mf` `XParasiteInit`, and his attacks pass such sprites as Fusion's projectiles
  do) and hurt no armoured part (immune to projectiles). But two sprites hit on one frame gave 5 where Aria's handler
  gives 5 for each enemy body it meets, and a hit whose damage rounded to 0 on a boss's scale gave none.
- **Built:** `attack_box` counts each sprite with health it hits (`BLUE_MET`, IWRAM 0x03006EE1; a hit the sprite's
  weakness lets through, whatever the damage after the scale), and Persephone gives 5 HP for each (capped at his
  maximum, the HUD's mailbox as before).
- **Check** (VERIFIED, vanilla and mars-demo): H, the room's sprite and a copy of it (its 0x38 bytes in the highest
  empty slot, 23) held in its box: hits on frames 0, 21 and 42, two sprites each, 30 HP; X, both set to health 1: its
  next hit kills both (two sprites, 10 HP); their dying (health 0, flickering, about 100 frames) and the free X
  parasites they become (frame 121 on: id 56, status with `IGNORE_PROJECTILES`) held in its box to frame 170: no hit,
  no HP. Mutations recorded failing (`build/mut-pe-<name>/`): `frame` (`BLUES_MUT_PE_FRAME`, round 5's rule: 15 HP for
  six sprites hit, 5 for the kill of two), `any` (`BLUES_MUT_PE_ANY`, Aria's rule unchanged: the dying sprites and the X
  parasites heal 10 and 20 a hit window), `noheal`.
- **Reading** (for the lead): "sprites with health" is read as Fusion's sprites with health above 0 that his souls can
  hurt, by Fusion's own projectile rules. A gate's switch has health 1 in Fusion's table: a soul's hit opens it and
  heals 5 once.

### 50.2 Death's seven sickles

The lead: "Death's Sickles. 7 if it's not too difficult. Otherwise 3 is ok".

- **Built:** seven at once, as Aria's `sub_0802DD00` makes at most seven (read): `DE_N` 7, the fourth to seventh
  `struct DeS` at IWRAM 0x03006EF0-0x03006F3F (the lane's round-6 range); a sickle due while seven are out is not made.
  Each is drawn turned as before: the first with OAM matrix 25, the others with the matrices of the **six** highest
  Fusion sprite slots holding no sprite that frame (`CD_FREE_N`; `CD_MTX_FREE` is now 0xF0, so that up to 16 can be
  named); a sickle with no free matrix that frame is not drawn.
- **Check S** (VERIFIED, vanilla and mars-demo): the main's count set to 1 before each of nine frames with the room's
  sprite held 48 px before him: sickles out 1, 2 ... 7, 7, 7, made 7; then 40 frames with seven out, all seeking and
  hitting: every entry and matrix the model's (matrices 18-23 and 25, all different), **no lost frame** (soma.c's
  frame count one more on every frame; the baseline before the call lost none either).
- **Frame time** (VERIFIED, `SOMA_DE_PROF=1`: the image with `SOMA_PROF`, the frame's spare lines = 160 - the line the
  in-game frame's work ended on): Sector 1 room 21, vanilla: 97.1 spare lines on average (worst 89) without Death,
  59.8 (worst 50) with seven sickles seeking; MARS demo: 85.0 (76) without, 52.9 (41) with seven; the souls step 9.9
  lines a frame on average with seven out (22 at most). **INFERRED:** in the rooms the lead found laggy (lane B measured
  7 to 30 spare lines with Soma there before its HUD repair, `m8-soma-bosses.md` 11) seven sickles at once could cost
  frames; Aria's own two runs never held more than three at once (one is made every 56 frames, each lives 66 to about
  190), so seven at once needs a long stay in one place.
- Mutations recorded failing: `three` (`BLUES_MUT_DE_THREE`, round 5's three: S fails), `heavy`
  (`BLUES_MUT_DE_HEAVY`, about 30,000 cycles more a sickle: S counts the lost frames, both bases). The round-5
  mutations are unchanged.

### 50.3 Sky Fish: the prayer at Aria's MP rate, the STR rise only

The lead: "Sky Fish doesn't cost all his MP, it's just very expensive/second. Luck hardly works in vanilla Aria, so
disregard it".

**Aria, read** (VERIFIED, `SkillSkyFishUse` 0x0802F1A4): held (+5 = 1), +4 = 60. Called on the ground and not busy
(his flags & 0x82; else deleted at once): song 0x99, +0xD 16, state 1. State 1 (he kneels): +0xD - 1 a frame; at 0
state 2 (+0x30 = 1, his animation 52, song 0x1A8). State 2 (he prays, his restriction bit 0x800 each frame): song 0x95
when its count +0x32 % 60 is 0, then +0x32 + 1, to 300 (over 299 the prayer ends). The upkeep (states 1-3: R let go,
MP gone, his flags & 0x1A2) ends it: state 4 and at once 5 with +0xD 240 if he prayed (else 0); state 5 counts +0xD
down and deletes it at 0; at the 300 cap state 4 comes on the next frame. **Every frame it lives, his STR
(EwramData +0x131F2, `currentStats[0]`) gains +0x32 >> 1 and his LCK (+0x131F8) +0x32**, and `sub_08021C44` makes his
ATK from it.

**Aria, measured** (VERIFIED, `blue_soul.py 21 --mp 400 --plan "R:200,none:300" --mem 020131EE:12 --tag S` and
`--plan "R:50,LEFT:30,none:260" --mem 020131EE:12 --tag L`, the castle's 00-00 facing left, `build/soma-combat/
blue-21S/`, `blue-21L/`): his MP was capped at his maximum, 80; **1 MP a frame** from frame 1 (none on the press
frame); his animation 25 on frames 0-1, 9 on 2-16, 52 from 17; STR 10, then 10 + (f - 17) >> 1 from frame 18 (LCK
+ (f - 17)); S: MP 0 on frame 81 (63 frames prayed): STR 41 (ATK 46) held to frame 321, back to 10 on 322; L: let
go on frame 50 after 32 frames prayed: STR 26 held to frame 290, his animation 10 on 51, a walk from 52 (his first
step on 53).

**The rate, and its basis.** Built at Aria's own rate: **1 MP a frame, 60 MP a second, while he kneels and prays**
(record +4 = 60, measured above). That is what the lead describes: the prayer is not a fixed cost of all his MP; he
prays as long as he holds R and pays 60 MP a second for it. Each second of prayer raises his STR by 30 (to 150 at the
300-frame cap, 316 MP), and the rise lasts 4 seconds after he stops. A new Soma's 80 MP buys about 64 frames of
prayer: STR + 32 for 4 seconds.

**On the station** (VERIFIED by `soma-souls-sf`, vanilla and mars-demo):

- R held on the ground (not hit, carried, on a ladder, in the bat, crouched, sliding, attacking or in another soul's
  pose): he kneels and prays with no control (`souls.c` struct Dk +4 = 4, `DK_POSE`); his pose is Aria's animation by
  frame through the pose hook (50.5): 25, 25, 9 x 15, then 52 (the check compares `soma_gfx.c`'s drawn animation on
  every frame); MP one a frame from frame 1 (`blues_step`: the press frame's MP skipped); the songs 0x99 (frame 0),
  0x1A8 (17), 0x95 (18, 78); his STR's rise `SF_STR` = max(0, f - 17) >> 1 on every frame; his place still (LEFT on
  frames 40-49 moved nothing). In the air R does nothing.
- Let go: on that frame state 5 with 240 to run and the rise of the frames prayed (82: 41); the next frame his pose 10
  and his control back (struct Dk +4 = 0); his first step on E + 3, Aria's frame 53 in L. The rise to frame E + 240,
  gone on E + 241 (the game's frames, soma.c's count).
- **The rise counts where his STR counts on the station:** his swing's ATK (`souls.c` `souls_swing_atk`: Aria's ATK is
  STR + his equipment), his red souls' STR (`combat.c` `red_worth`) and the kick's STR (`sc_kick_box`); `SF_STR` at
  IWRAM 0x03006EE2. Measured: a Hornoad (the room's Zebesian is not weak to an uncharged swing, Fusion's rule) lost 1 to
  his swing before and 7 during the rise of 41. LCK is not built (the lead).
- A hit (his knockback, seen by Sky Fish the frame after Fusion sets it) ends the prayer with its rise; his pose and
  struct Dk +4 cleared at once (the knockback's own animation is drawn). The 300 cap: frame 317 at 300, 318 the
  state-4 frame (no MP after it), the rise 150, held 241 frames.
- Mutations recorded failing (`build/mut-sf-<name>/`): `none`, `norise` (`BLUES_MUT_SF_NORISE`), `nolock`
  (`BLUES_MUT_SF_NOLOCK`: a hit does not end it), `nopose` (`SOMA_GFX_MUT_NO_SOUL_POSE`: without the hook `soma_gfx.c`
  draws the kick's 39 for struct Dk +4 = 4), `nosongs`.
- Not built: its own entity's picture (a 128 x 64 light of two 64 x 32 cells, mirrored, wider than the drawer's
  parts), the sparkles (`sub_08045B44`, `sub_08045CEC`), the song 0x1A2 at the end (Aria plays it when the player's
  flag 0x20 is set, not read). **ASSUMED** (not measured in Aria): R does nothing while the rise lasts (a second prayer
  needs the first's rise over); R held as he lands begins a prayer on the ground. Taken: `struct Sf` at
  `struct Cd` +0x16..+0x1D; 0x03006EE0 and 0x03006EE2.

### 50.4 Devil, Manticore and Curly: his body as the demon, its rush

Section 29's measurement, built now that his body can be drawn with an Aria animation (50.5).

**Aria, read** (VERIFIED, `Skill_Devil_Manticore_Curly_Use` 0x0802EFB0 to its song at 0x0802F11C; his player state 9,
the jump table at 0x0801A9A4, its step 3 at 0x0801ABD2): as section 29; besides: the rush's song (the variant's
table +8: 0x1B1, 0x1B2, 0x1B0, or 0x19F when `sub_080213F4` says so) plays as the rush starts, with the box, base,
elements and wait 15 (`sub_08042A54(2, 0xF)`); in step 3 his speed (+0x48) grows 0x1000 (1/16 px) a frame toward his
facing to 0x60000 (**6 px a frame**), +0x25 = 240 each frame (meaning not read), and a solid block at his head (55 px
up, or 50 px up 8 px either side) ends it (`sub_0802DFF0`).

**Aria, measured** (VERIFIED, `blue-18E`, `19E`, `20E`, frame by frame): the three runs are the same but for their
figures: still to frame 58 (animation 25 on frame 0, 32 on 1-46, the second 33 / 43 / 76 on 47-58); the rush from
frame 59 (34 / 42 / 75), its box (-24, -64, 48, 68) and base 60 / 70 / 50 from 59, his move (f - 59) / 16 px a frame
from 60; let go on frame 90: the box gone, the move 1.9375 on 90 and 2.0 on 91, then 1.625, 1.25, 0.875, 0.5, 0.125
and 0 on 97; the return (35 / 44 / 77) on 91-103, his state 0 on 103, animation 0 on 104; MP one every 2 frames
from frame 1.

**On the station** (VERIFIED by `soma-souls-dv`, vanilla and mars-demo, all three variants in one session):

- R held on the ground (as Sky Fish's test): his pose by frame through the hook, struct Dk +4 = 4 to frame 102, his
  control back on 103's next frame; his move each frame exactly Aria's (mirrored: the check faces right); the song on
  frame 59; its box through `sc_blue_box` with the variant's base, a sprite once every 16 frames, the first hit lane
  R's guardian worth through the unit's scale (the Hornoad's 17-frame flash after a hit, Fusion's, holds the next one
  to 17 frames, as for every blue soul); MP on the odd frames.
- **Found:** soma.c moves him by the speed set on the frame before (the souls step runs after the move on this path),
  so `struct Dv` keeps his next frame's speed; and Sector 1 room 21 has a wall about 4 px to his right where the
  checks stand him (soma.c stopped the rush there), so the check runs in s1-west-tube (Sector 1 room 49) with a
  spawned Hornoad, as `soma-balance` does.
- Mutations recorded failing (`build/mut-dv-<name>/`): `none`, `still` (`BLUES_MUT_DV_STILL`), `harmless`
  (`BLUES_MUT_DV_HARMLESS`), `nopose`, `nosongs`.
- Not built: the head's block test (his walls stop him: soma.c), the afterimages and sparks (copies of his body: OBJ
  room), the screen's colour effect (`sub_0803D18C`), the song 0x19F, Aria's +0x25 = 240 (if it is his invincibility,
  he is not invincible in the rush on the station). **ASSUMED:** let go before frame 59, he returns at once with no
  rush; running off a ledge ends it (Aria: his flags & 0x81A2). Taken: `struct Dv` at `struct Cd` +0x16..+0x1D.

### 50.5 The pose hook (proposed for lane E)

The task gave the hook to lane E ("a `soma_gfx.c` hook to draw an Aria player animation by id", `m8-orchestration.md`
14.3); lane E's round-6 session had not started when Sky Fish and the Devil's kind needed it, so this lane wrote the
smallest form and marked it for lane E to adopt or replace (the interface is in the shared note `lane-O2-r6.md`):

- `soma_gfx.c` `choose()`: after the death and ride branches, before the bat, ladder and kick branches, **while
  `SOUL_POSE` (IWRAM 0x03006EE0) is not 0 it plays Aria's player animation `SOUL_POSE - 1`** (`play`: from its first
  entry when the number changes, then stepped as any of his animations). One byte test a frame otherwise.
- The soul that writes it holds his pose with struct Dk +4 = 4 (`souls.c` `souls_o2_mode`: no control; a hit clears
  both). `soma-boss-charge`, `soma-swing` and `soma-cost` are in the suite run below.
- Mutation `SOMA_GFX_MUT_NO_SOUL_POSE` (in `soma-souls-sf` and `soma-souls-dv`).

### 50.6 For the lead, and what remains

- **Readings** (marked, not chosen by the lead): Persephone's gate switches (50.1); Sky Fish's R during its rise and R
  held as he lands (50.3); the Devil's kind not invincible in its rush, and its let-go before the rush (50.4).
- Seven sickles are built; their cost is measured (50.2). If the lead finds lag with many sickles out in the heavy
  rooms, `DE_N` is one constant.
- Lane E: the pose hook (50.5) is its to adopt.

### 50.7 The drawer and lane O's slot owners (Red Minotaur's axe)

Lane O (round 6, `claude/r6-red-souls-06ef1d`) gives Red Minotaur's axe a free sprite graphics slot and one owner test
for those slots in `combat.c` (`sc_gfx_slot_held`; `lv_free_slot`, so `sc_free_gfx_slot`, never returns the axe's
slot). Agreed with lane O (2026-11-20): `struct Cd` +0 (the companion out, 0 none) and +2 (its slot + 1, 0 none) keep
their meaning, which lane O's test reads; the drawer asks no owner test of its own. **Built here:** the drawer
chooses a slot again on every frame a companion is out with none (`cd_draw`; before, only at a room change), so a
companion called while the axe holds the only free slot is drawn from the frame after the axe goes. Cost: one call
a frame, only while a companion is out with no slot. Check `soma-souls-pe` S (VERIFIED, both bases): its slot taken
away as H begins, chosen again (slot 8) and drawn on that frame; mutation `rechoose` (`BLUES_MUT_NO_RECHOOSE`)
recorded failing. Not run here: with the axe itself (lane O's branch; INFERRED from the interface).

## 42. Round 6's playtest batch, lane O (2026-11-21): the lead's notes on the red souls

The lead's notes of 2026-11-21 (`00-lead-directives.md`, two entries; `m8-orchestration.md` 15, lane O), on m1 at
90c1df1. Code in `src/soma/combat.c`, `reds.c`, `sight.c`. Each repair has a check step (both bases) and a mutation
recorded failing (`build/mut-o6-<name>/`, not committed). RAM: IWRAM 0x03006F40 (one byte of lane O's batch range
0x03006F40-0x03006F5F, `r6-ram.md`) and 0x03006F41-0x03006F46 (lane O-c's curry, 42.10); 0x03006F47-0x03006F5F unused.

### 42.1 Mandragora: only its Power Bomb blast breaks and hurts (built)

The lead: "Mandragora breaks blocks twice, once on the initial Flash and again on the Power Bomb animation. Have only
the single Power Bomb animation do damage, as it does in Fusion". The scream (Aria's flash, frames 1-28) hurt the
sprites in its 128 x 128 box and put its cells through the power bomb's action (40.1); Fusion's explosion then did it
again. Now (`combat.c` `mandragora_step`) the scream hurts nothing and breaks nothing; the explosion (Fusion's own
blast breaks the blocks; `md_blast_step` his hit over its box, once a sprite) does both. VERIFIED: `soma-mandragora`
(both bases): its four blocks stand to frame 60 and all four are broken by the blast from frame 73 (the missile block
too: Fusion's power bomb breaks it, measured, its breaking tile 0x8006); `soma-reds5b` P2: the sprite in the scream's
box hit once, for 50, by the blast (frame 70 on); `soma-redsouls` D: one hit of 50. Mutation `screamhits`
(`SC_MUT_MD_SCREAM_HITS`, the scream as before) fails `soma-mandragora` (round 3's `noblocks` has nothing left to break).

### 42.2 Bomber Armor: an alternate Mandragora, Fusion's own Power Bomb (built)

The lead: "Add Bomber Armor as an alternate Mandragora. Add it to the logic as another source of Power Bombs, and make
the bomb animation match the Power Bomb animation, screen wipe, damage, destroy all blocks etc." As its bomb goes off
(frame 80, the thrower's flags 0x20) `reds.c` `th_step` calls `combat.c` `sc_pb_blast`: Fusion's
`PowerBombExplosionStart` at the bomb's place and the slot becomes its blast (Mandragora's `MD_BLAST`: one hit a sprite
of Fusion's 50 to a sprite weak to a power bomb, the stun, pillars; Fusion's picture, haze, sound, shake and every
block a power bomb breaks in its reach). When Fusion's explosion does not start (one is already going: Bomber Armor
allows two bombs, Fusion one explosion) the bomb's own blast stays (**a Reading**). VERIFIED: `soma-reds-thrower` 2
(both bases): the explosion starts on frame 80 at the bomb's place, the slot kind 5, the sprite beside it hit once for
50 (frame 81), the two Power Bomb blocks and the bomb block on the screen broken; mutation `oldblast`
(`REDS_MUT_BOMBER_OLD_BLAST`) fails it. Aria's 0xD7 no longer plays for Bomber Armor (`soma-reds5b` S), nor round 6's
particle (`soma-reds6` X: Zombie Soldier alone). **For lane P (the logic):** Bomber Armor is the equipped red-soul byte
47 (`lane-O-r6.md`).
- **The stun at the explosion's end** (`combat.c` `sc_souls_step`, `PB_WAS` 0x03006F40): with power bombs in her kit
  Fusion's own blast check stuns (bit 7 of the flash timer) every sprite it touches, and only a new power bomb clears
  that in Fusion; his attacks pass a stunned sprite by. The stun was taken off only by the blast's slot, so a slot gone
  first left those sprites out of his reach (measured on the MARS demo base: `soma-elements-b`/`-c`, B.O.X. and
  Nightmare met by no swing after Mandragora's and Bomber Armor's blasts). Now it is taken off every sprite whenever
  Fusion's explosion ends. VERIFIED: `soma-reds-thrower` 2 (both bases): with power bombs in her kit and his slots
  cleared on frame 85 the sprite's stun (128 during) is gone after the explosion; mutation `pbstun`
  (`SC_MUT_PB_STUN_STAYS`) fails it.

### 42.3 The pause during a Power Bomb: Fusion's own rule (nothing changed)

The lead: "Unable to pause while PB explosion is on screen". Fusion's `ProcessPauseButtonPress` refuses the pause while
`gCurrentPowerBomb.animationState | powerBombPlaced` (mf `process_pause_press.c`, read; the routine's first 0x60
bytes equal on vanilla, mars and mars-demo, VERIFIED): Samus cannot pause during her own Power Bomb either. His menu
goes through the same routine (`amenu.c`), so the station already has Fusion's rule. **For the lead:** keep it (as
Fusion), or let his menu open during the blast (unlike Fusion).

### 42.4 Waiter Skeleton's curry and blocks (built: 42.10)

### 42.5 Chronomage: every chosen sprite stands (built)

The lead: "Chronomage didn't fully freeze enemies, I still had some Space Pirates moving, and their projectile beams
didn't freeze". In room 21 a shooting Zebesian and both its beams (secondary sprites, their primary slot its) stood for
the whole stop on both bases (VERIFIED: `soma-sight` B), so the beams' link holds. What the stop let run were 41.3's
exemptions, made for the redirects: a sprite touching him, and one dying, **forming from an X** or turning into one
(poses 0x57-0x5B) — Fusion's Space Pirates often come out of X parasites. During the stop now only a dying sprite (its
kill goes on) and an X he touches or absorbs run (`sight.c` `soma_ai_call`); the redirects keep their exemptions.
VERIFIED: `soma-sight` B (both bases): a sprite forming from an X (pose 0x59) keeps its pose through the stop; mutation
`stopexempt` (`SIGHT_MUT_STOP_EXEMPT`) fails it. **Not exercised:** a sprite touching him (Fusion sets its touch flag
only while he can be hurt; the check holds his invincibility); its rule is in the code (INFERRED).

### 42.6 Gladiator against Aria: its halves clipped as it rolled (built)

The lead: "Gladiator seems to have slightly broken behavior and graphics". **Compared with Aria frame by frame**
(`build/soma-combat/red-gladiator/red.json` against the station's wheel thrown left on a whole floor, 150 frames; a
one-off probe, not kept): its place across Aria's to 0.01 px on every frame, its matrix Aria's on every frame, its
height Aria's in the air and within 0.5 px while it rolls (its bounce on the floor's sub-pixels has another phase:
Aria's falls 1/8 px a frame between snaps, the station's 1/8, 1/4, 3/8; not changed, **a Reading** that it is not what
the lead saw). **The fault:** the station draws the 32 x 32 wheel as two 32 x 16 affine halves (the souls' tiles are two
rows tall), each in its own 32 x 16 box, not double size at scale 1, so what turned out of the box was cut off (at a
quarter turn a half needs 16 x 32); Aria's single 32 x 32 entry never loses anything (a disc stays in its box). Now
every turned half is drawn double size (`reds.c` `o4_rot32`: the Gladiator's wheel, Disc Armor's disc and its chain;
and the Red Minotaur's axe), as the Axe Armor's always were. VERIFIED: `soma-reds5e` G (both bases): all 78 turned
row-2 entries it draws on frames 5-40 are double size; mutation `rotclip` (`REDS_MUT_ROT_CLIPPED`) fails it.

### 42.7 Demon Lord's shots: one ball, as Aria's (nothing changed)

The lead: "Demon Lord shoots only one ball? Shouldn't it be 3? Compare to Aria". **Aria, measured**
(`build/soma-combat/red-demon-lord/red.json`, `red_soul.py`, thrown left; VERIFIED): one flame entity (slot 3,
`SkillFlameDemonUpdate` 0x0802BD1C) moving away from frame 30, drawn as one 32 x 32 ball (OAM tile 792), with up to five
small trail effects of Aria's common sheet (tiles 258-386, 8 x 8 and 16 x 16) dropped behind it, which can look like
more balls. The station's one ball is Aria's; the trail is one of the common-sheet effects left out (41.7's Reading;
40.33: they need a palette row the red souls do not have). (Flame Demon, a different soul, throws three or five.)
**For the lead:** the trail, if wanted, is 40.33's question again.

### 42.8 The red souls' multi-hits, as Aria's (built)

The lead: "Skeleton doesn't seem to multihit (you may want to do an Audit on multi-hit properties of souls, there seems
to be several multi-hits that aren't working)", "Nightmare was another soul that seemed to be missing multi-hits".

- **Aria, read** (VERIFIED): each red soul's routine sets the red souls' hit wait, `sub_08042A54(1, N)`
  (`gEwramData + 0x1307D`); an enemy met by a red soul is met by a red soul again only after it. Scanned in every
  routine of `code_080211F0.s` (the main object's N; the second figure of a routine is its trail copies' or second
  object's, except the Ripper's, below): Winged Skeleton 20, Bat 15, Skeleton 30, Merman 30, Axe Armor 15, Skull Archer
  10, Killer Fish 30, Blue Crow 30, the thrower's variants 30 (the Waiter's resting dish 40), Ghost 15, Siren 10, Tiny
  Devil 20, Durga 30, Student Witch 10, Arachne and Mudman 30, Fleaman 20, Evil Butcher 10, Ripper 20, Altair 30,
  Cockatrice 60, Werewolf 12, Harpy 20, Une 20, Needles 15, Man-Eater 20, Ukoback 20, Fish Head 20, Disc Armor 10,
  Nightmare 20, Slime 15, Dryad 20, Werejaguar and Weretiger 15, Biphron 12, Mandragora 60, Beam Skeleton 16, Skull
  Millione 12, Gladiator 30, Demon Lord 15, Flame Demon 4, Lightning Doll 10, Valkyrie 60, Red Minotaur 60, Legion 15,
  Balore 60, Killer Mantle 20.
- **Aria, measured** (`nemesis_aria.py run hits<byte> --soul ...`, the Minotaur moved 60 px before him; VERIFIED):
  Nightmare hits every 21 frames while it covers the enemy (88 on frames 551, 572, 593: N + 1); the Skeleton's bones
  hit once each (three presses, three hits of 24 a bone 33 frames apart: a bone passes); the Biphron every 13 (41.5).
- **On the station** (`combat.c` `sc_red_hits`, table `RED_WAIT`): every red soul's box meets a sprite through the red
  souls' wait (`RW`, shared by all red souls per sprite slot, as the spear's and the Slime's already were) with its N + 1,
  and what it met is still recorded in the slot's mask, which several souls read as "it has hit" (the archer's arrow,
  Man-Eater, Ukoback, Fish Head, Dryad, the knives). Once a throw stays for Skull Millione (the lead, 2026-11-20:
  "Skull Millione hits once per throw"), the souls with no box, and the Power Bomb blasts (Fusion's one hit). So a soul
  whose box stays on an enemy longer than its wait hits it again, as Aria's: VERIFIED on both bases with the sprite held
  in the box: the Axe Armor's axe every 16 frames (`soma-reds` A), Beam Skeleton every 17, Legion and Demon Lord every
  16, Lightning Doll every 11, Nightmare every 21 (`soma-reds5` B, L, D, X, N), the Werewolf's fire every 13
  (`soma-reds5c` W), Disc Armor every 11 (`soma-reds5e` A), a bone held on the sprite every 31 (`soma-souls-red` S);
  Valkyrie once (its box is out less than its wait 60). Mutation `once` (`REDS_MUT_ONCE_A_THROW`) fails `soma-reds5`
  B, L, D, X, V, N. The Skeleton's bones thrown at a sprite in its way hit once each, as Aria's (each bone passes).
  **Readings:** the table holds each routine's figure read, not measured soul by soul (two measured: Nightmare and the
  Skeleton; the Biphron, spear and Slime earlier); the Ripper's 20 is its routine's second figure, which matches its
  knife's measured re-stab every 21 frames (40.5).

### 42.9 What lane O leaves (the batch, so far)

- **Built:** 42.1, 42.2, 42.5, 42.6, 42.8; 42.3 and 42.7 are Fusion's and Aria's own (nothing to change).
- **Not built by lane O:** the curry's blocks (42.4), handed over (`lane-O-r6.md`); built since by lane O-c (42.10).

### 42.10 The curry breaks the blocks it rests on, 41 frames after it lands (built, lane O-c)

The lead: "Curry should break breakable blocks when it lands on them (compare to Aria behavior, there's a delay on the
breakage, as if the plate is so hot it breaks the blocks via heat.)" Lane O-c, on lane O's batch (16e2173), built it
first with Aria's whole delay, 123 frames (7483697). Then the lead, told the measurement (`00-lead-directives.md`, "the
playtest batch's questions answered", defa4f9 on m1): "Curry: Make it break after 41 frames instead" — one of Aria's
meeting spacings rather than its three; now built so (on lane I's 683ab2d).

- **Aria, measured** (new spike `tools/spikes/soma-souls/curry_aria.py`, the soma-combat lab's image, Aria's own
  Soma; VERIFIED): room 04-04 (sector 4, room 4 by Aria's room request), whose floor at room (112, 976) is a breakable
  wall (special object 8, the wall list's entry 11, 80 x 32 px, HP 3; `m5-samus-walls.md` 1). He stands on the ledge
  left of it and throws the dish right (run `r40`): it lands on the wall on frame 39 and its box meets the wall on that
  frame (HP 3 to 2), again on 80 (to 1), on 121 (to 0) and on 162, which breaks it (the entity gone, Aria's box bitmap
  clear); the dish falls through from frame 163 and goes, 48 px below the screen, on 197. With the wall's HP poked to
  0 first (run `hp0`) it breaks on the landing frame, 39. So the delay is the wall's HP and the dish's meeting every
  41 frames: **123 frames from the landing to the break**, the fourth meeting. The 41 is the hit wait of 40 the dish's
  routine sets while it rests (42.8, read; INFERRED: the spacing measured, the figure read; the byte gEwramData +
  0x1307D reads 40 throughout, the wait's figure, not a count). Which blocks: Aria has one breakable kind, that object
  (walls, floors and ceilings alike; its list holds 18), and its update takes a hit from his weapon's or a soul's
  entity with no soul named (`m5-samus-walls.md` 1, read), so the dish breaks any of them; their HP 3 is measured on
  two (00-35 in `m5-samus-walls.md`, 04-04 here), the other 16 ASSUMED the same.
- **On the station** (`reds.c` `th_curry`, from `th_step` for the variant that rests, flag 0x400): the station's
  blocks have no HP, so the break is one delay, the lead's 41 frames (`CURRY_BREAK`). While the dish rests (stopped,
  and the pixel below its floor probe solid, the test its own move makes) it counts the frames since it landed
  (`CURRY`, a byte per spear slot at IWRAM 0x03006F41 + k, k < 6: 1 on the landing frame, 0 on the throw's frame and
  on any frame it is not resting); on the 41st frame after the landing the cells its box covers (Aria's 16 x 16 box
  0x1010F8F8, mirrored as `aria_box` mirrors it: the floor's top row under it, and a wall it rests against) go once
  through a missile's action (`missile_box`, the red souls' rule: Fusion's `ClipdataProcess` with CAA_MISSILE).
  Fusion's own rule (`BlockCheckClipdataAction`, mf `block.c`, read) then breaks the shot blocks and missile blocks
  among them, reveals a hidden block of another kind, opens a hatch a missile opens, and leaves the rest; the dish
  falls where the floor went, as Aria's falls through. The mirror's dish counts nothing (an owner's souls break no
  block, 14.13).
- **VERIFIED** by `soma-reds-thrower` step 1c (both bases): a missile block (0x54) put as the floor cell under where
  the dish landed and another in the floor cell beside its box; thrown again it lands on the same frame (34), the
  block stands to frame 74 and is broken on 75 (landing + 41), the dish's whole pixel stays to the break and is lower
  from frame 76, and the block beside its box stands. Mutations, each recorded failing in `build/mut-o6-<name>/`:
  `currynow` (`REDS_MUT_CURRY_NOW`: the blocks go on the landing frame), `curryaria` (`REDS_MUT_CURRY_ARIA`: on
  landing + 123, Aria's whole delay, as first built: broken on 157) and `currynone` (`REDS_MUT_CURRY_NONE`: the
  resting dish breaks nothing; two judgments fail). The step puts his frame count and Fusion's 8-bit counter back
  after its throw: its 214 frames had moved the Giant Skeleton step's MP read onto a frame where his MP comes back (the
  cost read one short; `soma_souls_red.pin_phase`'s reason). `soma-sight` (the dish at rest, 41.1) passes on both bases
  with it.
- **Readings** for the lead: (1) the delay is counted from the landing on any floor and only the cells its box
  covers break: a dish resting on plain floor beside a block breaks nothing. (2) A dish that falls through and lands
  again counts again from that landing, so it can break a stack of such blocks one every 41 frames or so while its 200
  frames last (INFERRED from the code; not run). (3) Aria's wall keeps the HP a dish took when the dish goes; the
  station's blocks have no HP, so each dish needs its own 41 frames, and one that lands more than 159 frames after the
  throw (it rests to frame 200) breaks nothing. (4) The blocks are a missile's, as for every red soul's touch: not
  bomb, Power Bomb, Speed Booster or Screw Attack blocks. (5) Nothing shows the heat before the break: Aria throws
  debris and plays 0xD3 at each of the wall's first three meetings (`m5-samus-walls.md` 1, read; its debris is an Aria
  entity); on the station nothing happens before the break, and the break is a missile's (its picture and sound not
  looked at).

## 51. Round 6's playtest batch, lane O2 (2026-11-21)

The lead's notes from playing round 6's quick-batch image (`00-lead-directives.md` 2026-11-21; `m8-orchestration.md`
15, lane O2's row). Round 6 merged into this branch first (m1 at 90c1df1).

### 51.1 The companions that did not appear: rooms with no free sprite graphics slot

The lead: "Creaking Skull wouldn't appear when I tried to use it in the BOX fight. This happened with Creaking Skull and
other familiar souls in multiple rooms", "Big Golem soul did not appear", "Blue souls not coming out during XBOX".

- **The cause** (VERIFIED in B.O.X. 2's room, Sector 6 room 16, the lead's X-B.O.X. fight, by `soma-souls-fb` step N
  on both bases): the companion comes out (its state runs, its box hurts) but `sc_free_gfx_slot` gives 0 there, so the
  drawer had no tiles or row and drew nothing. The room's set takes all eight of Fusion's sprite graphics slots, as a
  boss's set can (`combat.c gs_set_free`: a sprite's graphics fill its slot and the next ones when longer). **INFERRED:**
  the other rooms the lead met (the B.O.X. fight in Sector 3, Big Golem's room, not named) are rooms of the same kind;
  not measured there. The companion's sound, MP and hits were never affected.
- **Built** (`blues.c` `cd_draw`, `cd_transfer`, `cd_row2`; `combat.c` `sc_red_tiles_free` and `soul_palette`;
  `soma_gfx.c`'s row-2 test): with no free slot the companion is drawn in **the red souls' tiles** (0x80-0x9C and
  0xA0-0xBC: 29 columns of a slot's 32, the drawer's layout limited to them; a part with no room left is not drawn, so
  Creaking Skull shows 7 of its 8 halves) with **its colours in OBJ row 2**, through the path that gives a thrown soul's
  colours to row 2 and Fusion's back after (lane X's `soma_x_row2`). Only while nothing else of his holds those tiles
  and row 2 (`sc_red_tiles_free`: no red soul out, the ghost not leaving, not the SA-X's Soma's soul): a red soul
  thrown takes them back (lane O's axe, a red soul, included), the companion stands aside and its cells are copied
  again after. A free slot found later (the drawer asks every frame it has none, 50.7) takes it back to the slot. No
  change to how slots are chosen (lane O's owner test `sc_gfx_slot_held` unchanged; told to lane O).
- **Its cost to Fusion:** while a companion is drawn this way, Fusion's OBJ row 2 holds its colours, as with a thrown
  red soul: a red X parasite in that room shows them meanwhile (Fusion's row 2 colours 11-15).
- **Check** `soma-souls-fb` (vanilla base) and `-mars` (the Samus playtest mode's image as `soma-boss` builds it, New
  as SOMA with Creaking Skull, Mina's question, the warp into Sector 6 room 16): N no free slot; F 7 entries in row 2
  with tiles in 0x80-0xBC from the second frame, row 2 its colours, the tiles the sheet's cells; T UP+B, the opening's
  red soul: the companion aside while it is out, drawn there again after. Mutation `none` (`BLUES_MUT_NO_FALLBACK`)
  recorded failing. The other companions' checks pass unchanged (VERIFIED, one run of 14).
- **Taken:** IWRAM 0x03006EE3 (`CD_FB`: drawn there this frame), 0x03006EE4 (`CD_FB_CELLS`: where its cells are);
  the red souls' tiles and row 2 while no red soul is out, in a room with no free slot.

### 51.2 The rush souls' colours

The lead: "The Rush souls seem to have improperly colored graphics when summoned" (Devil, Manticore, Curly, 50.4).

- **Aria, measured** (VERIFIED, `blue_soul.py 18|19|20 --plan "R:80,none:30" --mem 05000200:20 --tag G`, the castle's
  00-00, `build/soma-combat/blue-18G/` ...; each row-0 value found in Aria's ROM): his body stays in OBJ row 0, but its
  colours change: Soma's own palette (0x082097D8) to frame 47; **Devil** 0x08209818 from frame 48 (its animation 33
  began on 47), **Manticore** 0x08209838 from 48, **Curly** 0x08209878 from 60 (its rush 75 began on 59: its second
  animation 76 keeps his own); his own again the frame after the return began. They are palettes 2, 3 and 5 of his
  own set (0x082097D8 + 0x20 k). Not per frame: the returns 35 / 44 / 77 show the same frames as 33 / 43 / 76 in his
  own colours (Aria's animation entries carry no palette, read: their flags are 0), so the palette goes with the
  animation.
- **On the station** the body was drawn in his own colours throughout. **Built:** `soma_gfx.c`
  `soul_body_palette`: while a soul holds his pose (`SOUL_POSE`), animations 33 and 34 take palette 2, 43 and 42
  palette 3, 75 palette 5, in his row (every effect on his row, the hurt blink and the charge glow, blends it as before).
- **Check** `soma-souls-dv` (both bases, VERIFIED): his row 0 frame by frame equals Aria's palette for each of the
  three (2, 3, 5 from frame 48, 48, 60 to 91; his own otherwise); the check no longer holds Fusion's invincibility timer
  (its blink would blend the row; the Hornoad's touch is held off instead). Mutation `colours`
  (`SOMA_GFX_MUT_DEMON_COLOURS`) recorded failing.

### 51.3 Sky Fish's and Alura Une's pictures

The lead: "Sky Fish didn't have a visible graphic when used", "Alura Une didn't have a visible graphic when used".

- **Aria, read** (VERIFIED, the sprites' data in Aria's ROM): Sky Fish's sprite 0x08236868 (sheet 0x081DD950, colours
  0x0820B550): animation 1 (the kneel: frames 1, 2, 3, 4 for 10, 3, 3, 3 ...) and animation 0 (the prayer, looped:
  frame 0 for 49, frame 7 for 25); frame 0 is a 128 x 64 light of four 64 x 32 parts (two cells, each also mirrored).
  Alura Une's (`SkillAluraUneUse` 0x0802E960: sheet 0x081DE154, colours 0x0820B574, sprite 0x082368A8, animation 0, an
  OAM matrix of its own): frame 0, a 64 x 64 flower of two 64 x 32 parts.
- **Aria, measured** (VERIFIED): Sky Fish (`blue-21S`): its entries from frame 1, the kneel's frames to 16, the light
  from 18, frame 7 from 67, nothing of its own in the rise (its sparkles are a common effect, not built); **Aria draws
  an entity's state of the frame before** (its entries at frame 17 are the kneel's frame 4, its state's at 16), as the
  station's drawer does. Alura Une (`blue_soul.py 17 --hp 100 --plan "R:70,none:20" --gfx 20,40 --tag F`, the spike
  now takes `--hp`): the flower 15.75 px **behind** him (section 17's "before" corrected) and 26 px up, mirrored with
  him, affine from frame 1, its scale 0x1000 more a frame to full on frame 15; let go on frame 70: drawn that frame,
  gone on 71.
- **Built:** the drawer (`blues.c` `cd_layout`) splits a part wider than 32 into 32-wide pieces (OAM has no 64 x 16;
  Sky Fish's light and Alura Une's flower each fill the slot's 64 tiles); `CD_SKYFISH` (its frame by its state:
  animation 1 while he kneels, 0 by the prayer's count while he prays; none in the rise, the drawer given back at the
  prayer's end) and `CD_ALURA` (`souls.c` `souls_held_step` calls `blues_au_frame` each frame it heals; the flower
  16 px behind him and 26 up, affine with matrix 25 at the drawer's scale, 1/16 more a frame; gone when it is no longer
  held). Alura Une no longer borrows OBJ row 2 as a thrown soul (`combat.c` `sc_spear_active`, as the companions):
  its colours are its slot's row (or row 2 through 51.1 where no slot is free). Not copied: Aria's matrices while the
  flower grows lag a frame in x (measured, not followed).
- **Check** `soma-souls-sf` (both bases): P, Sky Fish's entries every frame of K equal Aria's frame of the frame before
  (the drawer's pieces of it, mirrored about him); its row its colours. U, Alura Une worn with his HP 100: the flower
  from the frame after the press, at full size Aria's frame 0 16 px behind him and 26 up, every entry affine with matrix
  25, its colours; let go: drawn that frame, gone the next. Mutations `pic` (`BLUES_MUT_SF_NOPIC`), `aupic`
  (`BLUES_MUT_AU_NOPIC`) recorded failing. `soma-souls-blue` (Alura Une's heal, both bases) and the companions' checks
  pass unchanged.
- **Taken:** IWRAM 0x03006EE5 (`AU_T`), 0x03006EE6 (`AU_STARTS`); the drawer's slot (64 tiles) and row while either
  shows; OAM matrix 25 while the flower shows; symbols `soma_a_sf_*`, `soma_a_au_*`.

### 51.4 The blue souls' multi-hits against Aria's

The lead: "do an Audit on multi-hit properties of souls, there seems to be several multi-hits that aren't working"
(lane O audits the red souls, lane R the weapons; Giant Ghost is lane R's).

**How Aria re-hits** (VERIFIED, read in `ref/cvaos` `code_08040A38.s` by the audit, a subagent of this lane):
`sub_08042A54(2, N)` stores N at EwramData +0x1307E; a guardian's box (kind 6) that hits an enemy puts kind 6 in the
enemy's own hit list with a wait of N + 1 (`sub_08041864`), counted down by `sub_080426B0`; `sub_080421AC` skips a kind
already listed. So: **one hit on one enemy every N + 1 frames while they overlap**, shared by every entity of the soul
(all its flames, clouds, sickles), and no hit flash in it.

| Soul (blue n) | Aria (frames between hits on one enemy) | How known | Station before | Now |
|---|---|---|---|---|
| Black Panther (3) | 61 | read `SkillBlackPantherUse` 0x0802E3DC (wait 60); measured: a zombie held in its box hit on frames 1 and 62 of one dash | Buer's 25 (`BLUE_TOUCH_COOL`) | **61** (`PANTHER_COOL`) |
| Devil, Manticore, Curly (18-20) | 16 | read 0x0802EFB0 (wait 15); measured 16 | 16, but **17** in effect: the hit's Fusion flash (17 frames for a hit of 4 or more) held it back | **16** |
| Witch's bolt (5) | 11 | read (wait 10) | 11, 17 in effect (the flash; INFERRED, not measured) | 11 |
| Bone Pillar (10) | 16 | read 0x0802E730, measured 16 | 16; 17 once its hits reach 4 (the flash) | 16 |
| Buer (4), Cagnazzo (11), Persephone (16), Catoblepas (9), Shadow Knight (13), Big Golem (12), Creaking Skull (14), Imp (22), Alastor (23), Death (24) | 25, 21, 21, 31, 61, 61 (one a punch), 31, 61, 61, 21 | read; most measured (`build/audit-blue/`, `build/soma-combat/blue-*Z`) | the same | unchanged |

Flying Armor, Giant Bat, Final Guard, Great Armor, Medusa Head, Alura Une and Sky Fish make no kind-6 box in Aria
(read) and hit nothing on the station either.

- **Built:** `combat.c`: Black Panther's own wait 61 (`PANTHER_COOL`); and in `attack_box` a blue soul's wait (`CD`), as
  the Slime's (`RW`) already was, is no longer held back by an ordinary Fusion hit flash (5, 9 or 17 frames; the
  power-bomb stun bit and a flash longer than 17, lane B's bosses' windows, still hold it). This also gives back the
  guardian hits lost when his swing or a red soul hit the same sprite.
- **Check** `soma-souls-dv` (both bases, VERIFIED): V's hits now on frames 60 and 76 (16 apart, Aria's); P, Black
  Panther's dash (RIGHT+R in s1-west-tube) with the Hornoad held in his body: hits on frames 1 and 62 (Aria's
  measured). Mutations `flash` (`SC_MUT_BLUE_FLASH`: V gives 77) and `panther` (`SC_MUT_PANTHER_25`: 1, 26, 51, 76)
  recorded failing. The 25 checks that time soul hits pass (VERIFIED, one run: `soma-balance`, `soma-buer`, the three
  `soma-elements`, `soma-panther`, `soma-slimehits`, `soma-shells`, `soma-swingscale`, `soma-reds6` and every
  companion's).
- **For the lead (not changed):** Black Panther's box in Aria is 48 x 48, from 12 px behind him to 35 px in front and from
  40 px up to 7 px below his feet (read and measured by the audit); the station's is his body (6 px either side, his
  height). Aria's Witch sends one bolt per shot repelled; the station one at a time.

### 51.5 Lubicant and Headhunter: his menu's figures and his INT

The lead: "Headhunter and Lubicant don't modify stats yet?"

- **What the station did** (VERIFIED by reading and by the mutations below): section 13 gave their STR and CON to his
  swing's ATK and his DEF, so his fighting changed; but **his menu's figures** (`amenu.c figures`) added only the stat
  souls, so its STR, CON, INT, ATT and DEF stayed at his own (measured: 10, 12, 11, 15, 11 with either worn), and his
  **INT** (the red and blue souls' worth) took nothing from any yellow soul (the INT stat souls neither).
- **Built** (Aria's rules, section 13: Lubicant STR + STR x m / f, CON + (CON x m / f) >> 3, INT + INT x m / f;
  Headhunter + min(souls / 16, 32) + 1 on all three): `souls.c souls_yellow_more` for the menu's figures of any yellow
  soul it shows (worn or chosen), and `souls_int` for the souls' worth (`combat.c blue_worth`, `red_worth`), which also
  adds an INT stat soul's INT (`YF_INT`, IWRAM 0x03006EE7, set in `souls_bal`).
- **Check** `soma-souls-yellow` step Y (both bases, VERIFIED; none, Lubicant at HP 160 of 320, Headhunter with 48
  souls): his menu's main page shows STR, CON, INT, ATT, DEF equal to Aria's own with the soul read in the castle
  (Lubicant 15, 12, 16, 20, 11; Headhunter 14, 16, 15, 19, 13; none 10, 12, 11, 15, 11), and a red soul's worth used
  Aria's INT (16, 15, 11; `SOULS_INT_LAST`, IWRAM 0x03006EE8, a diagnostic). Mutations `menu` (`SOULS_MUT_Y6_MENU`)
  and `int` (`SOULS_MUT_Y6_INT`) recorded failing. `soma-souls-stats`, `soma-menu`, `soma-menu-r5`, `soma-balance`,
  the red souls' and the companions' damage checks pass unchanged (VERIFIED, one run of 12).
- **Found, not changed (for the lead):** Basilisk's ATK - ATK / 2 and DEF + DEF / 4 (section 11) reach his fighting but
  not his menu's ATT and DEF either (the same `figures`). Headhunter's count is read when `sc_bal` runs (an arrival,
  his menu, a level: section 13).

### 51.6 What round 6's playtest batch leaves (lane O2)

Built: 51.1 to 51.5. Not built or for the lead: the B.O.X. room in Sector 3 and Big Golem's room were not visited
(INFERRED the same cause as 51.1); Black Panther's box (51.4); the Witch's one bolt at a time (51.4); Basilisk in the
menu (51.5); Sky Fish's sparkles and Aria's flower matrices while growing (51.3).

### 51.7 Round 6's second batch: Black Panther's box and the Witch's bolts as Aria's

The lead (`00-lead-directives.md`, "the playtest batch's questions answered"): "Panther: Match hitbox to Aria",
"Witch: Match Aria" (the two findings of 51.4).

- **Black Panther** (`combat.c sc_panther_blocks`): its hit box is Aria's 48 x 48 (read and measured by the audit,
  51.4): 12 px behind him to 36 in front, 40 px up to 8 below his feet, by his facing, in place of his body; its wait
  61 kept. The Ripper kill on touch (lane R's, his body) is unchanged. Check `soma-souls-dv` P (both bases, VERIFIED):
  the Hornoad held 26 px in front of him and 12 up, clear of his body, hit on frames 1 and 62 of the dash; mutation
  `pbody` (`SC_MUT_PANTHER_BODY`: his body's box) recorded failing (no hit). `soma-panther`, `soma-balance` (both
  bases), `soma-swingscale` and `soma-fixes-1118` pass.
- **Witch** (`blues.c` "Witch"): a bolt for each shot repelled, as Aria makes one entity a shot (read, section 21), up
  to three at once (bolt 0 in `struct Wi` +8, bolts 1 and 2 at IWRAM 0x03006F60-0x03006F77, the batch's range;
  `struct Wi` +4 a bit a bolt; a fourth while three fly takes the first's place: Aria's entity pool not read). Every
  bolt's hit goes through the soul's one wait per sprite, as Aria's kind 6 is shared by all its entities. **Found:**
  bolt 0's record sits at 0x03006C1E, not word-aligned; the bolts are read and written byte by byte (a packed record).
  Check `soma-souls-witch` M (both bases, VERIFIED): two shots put in its box 12 frames apart are both repelled and
  two or more bolts fly at once (the room's pirate adds its own beams), the room's sprite hit by two; step S now follows
  the bolt its own shot made. Mutation `onebolt` (`BLUES_MUT_WI_ONEBOLT`) recorded failing; `back` and `norepel` still
  fail.

## 52. Built (the final playtest notes, lane Bat): the Giant Bat's easter eggs (2026-11-21)

The lead (`00-lead-directives.md`, "2026-11-21: final playtest notes"): "Implement the Giant Bat form easter egg
abilities": attack in the bat's form throws the Bat with Bat and Giant Bat equipped, Blue Crow's throw with Blue Crow,
Giant Bat and Red Crow, Flame Demon's throw with Flame Demon, Giant Bat and Succubus. Measured in Aria first. Spike
`tools/spikes/soma-souls/bat_egg.py`; code `src/soma/combat.c` (`sc_bat_throw`, `sc_soul_throw`'s case 3) and
`src/soma/soma.c` (the bat's branch of `soma_update`); check `soma-bat-egg` and `soma-bat-egg-mars-demo`.

- **Aria, read** (`ref/cvaos` `code_08014548.s`, VERIFIED read): the player's state 8 (the state table's case 8 calls
  `sub_08019EF8`) is the bat's flight. With +0x0B 0 it shows animation 29 and sets +0x0B 1 on the same frame; with
  +0x0B 1, each frame before the flight's move (`sub_08019D20`), a new press (EwramData +0x1E) of the attack binding
  (EwramData +0x13398; UP+B's own test, held UP and the same binding, calls the same routine with 0: INFERRED to be B,
  the attack button) calls `sub_08019478(player, 1)` when the red byte (EwramData +0x13269) is 2, or the word at
  +0x13268 masked with 0xFF00FF00 (the red and yellow bytes) is 0x1E000800 or 0x07002C00. The Giant Bat (blue) is not
  tested: state 8 is its flight. `sub_08019478` is UP+B's use of the red soul: its tests (the soul's routine, two flags
  not decoded, the count of soul entities out against the record's "most at once", the soul out against the soul worn,
  the cost against MP, a free entity slot), the entity (`EntityCreateInRange(2, 0x10, routine)`) and the cost; with its
  second argument not 0 it returns there, before UP+B's state 2 and throw animation. With +0x0B 2 (the change back,
  animation 30) no button is tested. The bytes are Aria's equipped bytes (VERIFIED: Aria's soul names from the user's
  ROM, `tools/soma_pickups.py` `names`, index + 1): red 2 the Bat, 8 Blue Crow, 0x2C Flame Demon; yellow 0x1E Red Crow,
  7 Succubus.
- **Aria, measured** (`bat_egg.py`: the soma-combat lab's image, New as Soma, the Giant Bat, the red soul and the yellow
  given and equipped, the castle room of 0x8001 after a step left, MP 200, R, then B; nine runs, VERIFIED):

  | Set | Thrown, from where, which way | MP | How often | Song |
  |---|---|---|---|---|
  | Bat, Giant Bat | one Bat (`SkillBatUse`) at his whole pixel, 26 px up ((-0.25, -26) from his 172.25), standing, its boxes by its age and its 17 frames as UP+B's (section 5) | 5 | one a press, three at once (presses 2 frames apart: three thrown, the fourth and fifth nothing) | 0xE2 |
  | Blue Crow, Giant Bat, Red Crow | one crow (`sub_SkillBlueCrowUse`) about his place 18 px up, UP+B's arithmetic (7.6) on every frame, 51 frames | 10 | one a press, three at once | 0xEE |
  | Flame Demon, Giant Bat, Succubus | three fireballs (`sub_080292B4`) from 8 px in front and 16 up, UP+B's first places (40.21: (-10.264, -16.264), (-10.281, -16), (-10.264, -15.736) from his exact place) and flight; they do not follow him | 44 | one at once: B 2 frames later, and again 15 frames later while flying, threw nothing while they flew | 0xD8 |

  The bat itself does not change: state 8 with +0x0B 1 and animation 27 (hovering) or 28 (flying) on the press frame
  and after, no throw pose, the flight's 2 px a frame unchanged through the press. Thrown while flying right, the Bat
  stands at his whole pixel after that frame's move (192.0 from 192.25), and the crow circles his place of the same
  frame (its offsets while he flew equal its offsets while he hovered); both face as he faces, as UP+B's. B on the
  first frame of the change (animation 29) throws (MP 200 to 194); B in the change back throws nothing. No wait between
  throws but the soul's limit at once and MP (none in `sub_08019478`, read). Each song's header is set on the press
  frame, the same frame as UP+B's measured the same way (the Bat thrown with UP+B on the ground: 0xE2 on the press
  frame). Without the set nothing is thrown and only the upkeep's MP goes: Blue Crow with no yellow, Flame Demon with
  Red Crow, the Skeleton (red 3) with Red Crow.
- **On the station:** `combat.c` `sc_bat_throw` tests Aria's three sets (the red soul he wears, struct Cmb +5, and the
  yellow, struct Water +0, by Aria's bytes) and calls `sc_soul_throw(3)`: UP+B's tests, cost, limit at once, slot,
  place and song (`souls_red_begin`, `reds_begin`), and it returns before the throw's pose and attack state (struct Cmb
  kind, anim and t stay 0). `soma.c` calls it while he is the bat for B newly pressed with the Giant Bat on (struct
  Guard +0 1: from the change's first frame to the R that ends it, as Aria's +0x0B 1; not in the change back). Without
  a set B does nothing, as before. **Also changed:** while he is the bat his place of the frame is written before his
  souls step (the bat's move is all that moves him there), so a soul thrown from the flight starts from his place after
  that frame's move, and the crow, or any soul that follows him, follows his place of the same frame, as Aria's
  measured. Before, the station's souls stepped from his place of the frame before (7.6's "INFERRED, not measured";
  now measured, for the flight only); on foot the order is unchanged. Songs: as UP+B's on the station (sound.c's one
  frame later, 14.9), so their relation to Aria's is UP+B's (INFERRED from the shared path).
- **The check** (`tools/emu_checks/soma_bat_egg.py`; s1-west-tube, the Giant Bat and the Bat in his record; each part
  sets the souls in RAM, MP 300, R, then B; VERIFIED on the vanilla and mars-demo bases, about 15 s each): B the Bat:
  MP 5 (with the upkeep's 1 at most), out frames 0-16 at his whole pixel 26 px up, 0xE2 the frame after the press, the
  bat hovering with no attack state; five presses three Bats for 15 MP; thrown flying right, at his whole pixel after
  that frame's 2 px move, the bat flying on at 2 px a frame. C Blue Crow with Red Crow: MP 10, out frames 0-50, every
  place within 1/512 px of Aria's arithmetic about his place of the same frame while he hovers and while he flies 38
  px right; 0xEE; four presses three crows; without Red Crow nothing. F Flame Demon with Succubus: MP 44, three
  fireballs at Aria's arithmetic's first places, 0xD8, B again while they fly nothing; with Red Crow nothing. N the
  Skeleton with Red Crow nothing; B in the change back (phase 3) nothing. Mutations, each recorded failing in
  `build/mut-bat-egg-<name>/` (VERIFIED): `nobat` (`SC_MUT_EGG_BAT`: 6 problems, B), `nocrow` (`SC_MUT_EGG_CROW`: 4,
  C), `nofd` (`SC_MUT_EGG_FD`: 3, F), `any` (`SC_MUT_EGG_ANY`, any red soul from the bat: 6, C's, F's and N's sets
  without the yellow), `pose` (`SC_MUT_EGG_POSE`, UP+B's pose and attack state: 5), `lag` (`SOMA_MUT_EGG_LAG`, his
  place of the frame before: 2, the Bat thrown in flight and the crow's places while he flies). Also run and passing
  after the change: `soma-bat` (both bases), `soma-souls-red`, `soma-reds` (both), `soma-reds5e`, `soma-fixes-1118`,
  `soma-fixes-1119b`, `soma-souls-dk`, `soma-water`, `soma-sounds`.
- **Taken:** no RAM, no patch site, no OBJ tiles or palette row beyond the thrown souls' own (as UP+B's; `m3-heroes.md`
  6 unchanged). IWRAM 0x03006FF0-0x03006FFF, offered to this lane, is still unused.

Not run by the check: the souls' hits on a sprite when thrown from the bat (the slots step as UP+B's: INFERRED the
same), B and R on the same frame (the throw first, then R ends the flight, on the station; Aria's the same order:
INFERRED from the player's entity updating before the soul's, not measured), a hit or a door while souls thrown from
the bat are out.

## 43. The playtest notes of 2026-11-21, lane PT: Chronomage, Red Minotaur at Ridley, Giant Ghost, Power Bombs at gates

The lead's notes (`00-lead-directives.md`, 2026-11-21, "the generator's eight questions; playtest notes; the SO-X
ending"), one small fix batch on `m1/crossing-prototype` at 713f48c. Each cause was measured in the playtest image's own
rooms (`make samus-mode`'s image: the spike `tools/spikes/pt-notes/survey.py`, which loads a room through one of its
doors after the docking bay's release, as `soma-boss` does); each fix has a check part in that image (`soma-pt-a`,
`soma-pt-b`, `tools/emu_checks/soma_pt.py`, MARS base, skipped without MARS's patch) and a mutation recorded failing
(`build/mut-pt-<name>/`, not committed). RAM: IWRAM 0x03006E48-0x03006E4B and 0x030067A8-0x030067BF (lane PT's ranges,
the coordinating session's `R1-ram.md`); no patch site, OBJ tile or palette row.

### 43.1 Chronomage: Sector 5's Space Pirates and their beams stand too

The lead: "Space Pirates still don't freeze during Chronomage, including their lasers" (after 42.5's repair).
**Cause** (VERIFIED, measured): 41.1's chosen set (`sight.c` `CHOSEN`) left out mf `PSPRITE_ZEBESIAN_PRE_AQUA` (0xB4),
the walking, shooting Space Pirates of Sector 5 rooms 45 and 46 (their AI is the ground Zebesian's, `zebesian_ground.c`,
read), and the X one turns into when killed (`PSPRITE_X_PARASITE_AQUA_ZEBESIAN`, 0xB9, the X parasites' AI). In room 46,
with the stop on (struct Sight +0 bit 2), three of them changed pose and their beams (secondary 0x3F) flew 10
sub-pixels a frame (`survey.py engage 5:46`). In the rooms of the other pirate ids (Sector 1 rooms 8, 16, 18, 22, 25,
35, 51, Main Deck rooms 50 and 51) no pirate or beam moved under the stop (`survey.py chrono`, thrown where he arrives;
many stood idle there anyway, so this is weaker evidence than room 46's; their ids are chosen, and 42.5's check covers
a shooting ground Zebesian). The census
of the ROM's room lists (`tools/spikes/soma-elements/census.py ZEBESIAN`): 0x14, 0x73, 0xA2, 0xB3 and 0xB4 are the
pirates rooms place; only 0xB4 was missing.
**Fix:** 0xB4 and 0xB9 are chosen (74 ids), and 0xB9 counts as an X that flies (`X_FLIES`: it runs while he absorbs it,
and Nemesis lets it hover). So the dish, the doll and Nemesis now redirect Sector 5's pirates too (the same rule as
every enemy, 41.1).
**Check** `soma-pt-a` C: room 46, he is put 2.5 blocks beside a pirate until one shoots; Chronomage: the stop on for
frames 6-289, pirates and a beam out, none of them moves or changes pose; after the stop they act again. Mutation
`preaqua` (`SIGHT_MUT_NO_PRE_AQUA`, the set as before) fails it (two pirates moved on the stop's 7th frame).

### 43.2 Red Minotaur in Ridley's fight: no slot is free there

The lead: "Red Minotaur messed up Ridley's graphics during his fight when used".
**Cause** (VERIFIED, measured in Sector 1 room 27, `survey.py ridley`): Ridley's sheet comes into OBJ VRAM at run time,
not by the room's set. The set holds only the frozen body (mf `PSPRITE_PRE_SPAWN` 0xCC in slot 0, two slots), and
`RidleyPreSpawnTurningIntoRidley` (pose 0x1C, read) loads `PSPRITE_RIDLEY`'s sheet, eight slots (tiles 0x200-0x3FF),
and its eight palette rows (8-15). `combat.c` `gs_set_free` reads only the set, so slots 2-7 looked free: the axe took
slot 6 (41.8: tiles 0x380-0x3BF, row 14) and his hit effects slot 7 (columns 8-31, row 15). Measured: 69 of Ridley's
tiles changed (Ridley's own OAM entries use 0x396, 0x39A, 0x39E, 0x3DA and 0x3DE in those slots) and its rows 14 and
15. The same holds for every user of the free slot (the LEVEL UP sign, the bonk pieces, the companions, Shadow Knight)
and for two more bosses Fusion loads the same way: Zazabi and Arachnus, formed by their Core-X (`core_x.c`
`CoreXAbilitySpawningBoss`, pose 0x1A of the High Jump and Morph Ball Core-X: "Loads 8 graphics rows", read; Zazabi's
room's set holds the Core-X alone, five slots).
**Fix:** `boss.c` `boss_fusion_slots` (which `gs_set_free` already takes: 13.3's escape rule) answers every slot while
Ridley (0xCB), Zazabi (0x4B) or Arachnus (0x3A) is there, or the sprite turning into one (0xCC in pose 0x1C; the High
Jump or Morph Ball Core-X in pose 0x1A). So in those fights the axe is drawn partly (41.8's way: seven halves in his red
souls' tiles 0x80-0x9B and row 2, which are his anyway), and the sign, the hit effects, the bonk pieces and the
companions have no picture, as in any room whose set fills all eight slots. An axe already in a slot when Fusion takes
it (Ridley forming while it flies) is drawn partly from that frame (`reds.c` `mino_step`, `sc_slot_fusion`). No hero row
or tile is taken. **Reading:** "give the axe room" is read as room that is not Ridley's; the whole axe needs a slot of
64 tiles and a row, and Ridley's fight has none free (all eight are its sheet), so it is drawn partly there, as in the
SA-X's room.
**Check** `soma-pt-a` R: room 27, Ridley forms; its tiles 0x200-0x3FF and rows 8-15 kept; Red Minotaur thrown with
Ridley's health held: no slot taken (struct Mino +0 stays 0), drawn partly (+6 counts 96 frames), and after its 140
frames, its hit and the hit's effect included, Ridley's tiles and colours unchanged. Mutation `ridley`
(`SOMA_MUT_RIDLEY_SLOTS_FREE`) fails it (the axe in slot 6, 69 tiles changed). `soma-boss-ridley`, `soma-boss-zazabi`
and `soma-boss-arachnus` pass with the rule.

### 43.3 Giant Ghost: the touch at his place of the frame

The lead: "I hippogryphed into two Space Pirates while using Giant Ghost, the first pirate died on contact as it should,
but the second one traded a hit with Soma as it died."
**Cause** (VERIFIED, reproduced: `survey.py ghost 1:18` with the old code): the ghost's touch (`combat.c` `ghost_body`,
lane R's `screw_touch`) ran in `sc_souls_step`, before his move, so it tested his place of the frame before, while
Fusion's touch (`SpriteUtilSamusAndSpriteCollision`, at the start of `SpriteUpdate`, after his update) tests the new one.
A Hippogryph rises about 10 px a frame: a pirate 40 px over the first was met by Fusion's touch first (50 HP on the
rise's 11th frame, his invincibility 49) and killed by the ghost the frame after; the first, already in reach of the
old place, died clean. **Fix:** `sc_ghost_late`, called by `soma.c` at the end of his update once `gSamusData`'s x and
y are this frame's, runs the touch (the same box and rule); a sprite it kills is passed by Fusion's touch that frame
(`ProjecileDealDamage`'s kill sets `ignoreSamusCollisionTimer`, read). The blocks his body breaks are as before.
**Check** `soma-pt-b` H: room 18, an open floor with nine empty cells over it; the ghost out; the room's pirate and a
copy of it in a free sprite slot held over his head, the second 40 px over the first; UP+L: both die (the screw kills
+2), his HP kept. Mutation `early` (`SC_MUT_GHOST_EARLY`, the touch where it was) fails it.

### 43.4 Giant Ghost repels shots

The lead: "Giant Ghost doesn't seem to reflect projectiles like pirate lasers and Scizer balls, he took damage when he
should be immune" (and of the mirror, 2026-11-20: "Giant Ghost should reflect projectiles").
**Aria, read** (`Skill_Witch_GiantGhost_Use` 0x0802F96C, VERIFIED): the Giant Ghost and the Witch's shield are one
routine; both register the same touch handler `sub_0802F8CC` with a box of kind 7 before it parts on +0x1C, so the
ghost repels an enemy's attack as the shield does (the shot taken, a bolt sent back from where they met, section 21).
The ghost's box is `sub_08042884`'s word 0x2830D8E8: (-24, -40, 48, 40), 24 px either side of his whole pixel and 40 px
up from his feet (the shield's 0x2010E010). Not measured in Aria (read only, as the shield's shots in section 21).
**Cause on the station:** the ghost's body killed on touch (its screw attack, round 6's batch) but nothing took shots.
Measured (`survey.py reflect 1:18`): with the ghost out, a pirate 80 px away hurt him with its beam on frame 33.
**Fix:** `blues.c`'s shield repel is shared (`repel`, `bolts_step`) and the ghost uses it with its own box once grown
(its 9th frame, as the shield's state 2), from `sc_ghost_late` (his place of the frame: a shot that would meet his body
meets the ghost's larger box first and is gone before Fusion's touch). The shots are the shield's list (section 21: the
station's spits, beams and balls, the Zebesian beams and the Sciser ball among them; a boss's shot on the list, as
Nettori's plasma beam, too). Two bolts at a time (`struct Gr` at 0x03006E48: +0 the bolts flying, +1 shots repelled,
+2 u16 frames its box was live; the bolts at 0x030067A8 and 0x030067B4, 12 bytes each), base 30, a sprite once every 11
frames, flying on after the ghost has gone (`combat.c` `sc_ghost_late` steps them). **Readings:** two bolts, not the
shield's three (24 bytes of RAM); the shots' list is the shield's.
**Check** `soma-pt-b` F: room 18, the ghost grown, the pirate held 80 px before him facing him for 240 frames: four
beams repelled, bolts flown, his HP kept; room 38, a Sciser held 40 px before him until a ball comes, the ball made to
fly (its pose 2 and its touch, as `SciserProjectileInit` sets them) and put on his body: gone the next frame, repelled,
his HP kept. Mutation `norepel` (`BLUES_MUT_GHOST_NOREPEL`) fails both (a beam took 68 HP, the ball 10).
`soma-swingscale`'s ghostkill now wants Nettori's plasma beam on his body untouched by his touch (no hurt, no kill
counted) and taken by the ghost's repel; its mutation `ghostkill` still fails. `soma-souls-witch` (both bases) passes
with the shared code.
**Frame time:** `soma.c` calls `sc_ghost_late` only while the ghost is out or a bolt of its flies (struct Guard's
halfword and struct Gr +0 tested inline; the bolts step there). With an unconditional call and a bolt test in
`guard_step`, `soma-cost-mars-demo`'s standing mean was 9.02 lines (budget 9.0); now 8.93 and 8.95 standing, 10.25 and
10.27 walking (vanilla, MARS demo), as at 713f48c (8.92, 8.93; 10.23, 10.25) (VERIFIED, run).

### 43.5 Power Bombs do not press a gate's switch

The lead: "Power bombs are not supposed to activate wave gates".
**Fusion, measured** (`survey.py samusgate`, Samus in the same image: Fusion's own code): in Sector 1 room 14, with
Morph Ball and five power bombs given, her Power Bomb laid 2 blocks right of the gate went off (`gCurrentPowerBomb`
states 3-5, a bomb spent) and the switch kept its 1 health; her beam aimed up under the switch's box pressed it (the
control). Read: the switch is weak to beams and bombs alone (`sSecondarySpriteStats`), and
`ProjectilePowerBombHitSprite` hurts only a sprite weak to `WEAKNESS_POWER_BOMB`. So Samus's Power Bomb is Fusion's and
needs nothing.
**Cause, his:** 7.4's rule lets any soul meet a switch as a beam, so Mandragora's and Bomber Armor's blasts (Fusion's
explosion with his hit over its box, 42.1-42.2: `md_hit`) pressed it (measured: Mandragora 32 px right of the gate:
the switch pressed, pose 0x1A). **Fix:** `attack_box` gives a switch the beam's weakness for every attack but his Power
Bombs (an attack with Fusion's power-bomb weakness), which meet it as Fusion's Power Bomb does. **Reading:** the lead's
"power bombs" are his (Mandragora, Bomber Armor); Samus's already behave so. His logical Wave Beam (7.4's twelve souls)
is unchanged: neither soul is on it.
**Check** `soma-pt-a` G: room 14, he is put 2 blocks right of the gate; Mandragora, then Bomber Armor: each ends in
Fusion's explosion, whose box at its largest covers the switch's, and the switch keeps 1. Mutation `pbgate`
(`SOMA_MUT_PB_GATE`) fails it (both pressed it).

### 43.6 What lane PT leaves

- Not run: a pirate of Sector 5 forming from its X (0xB9) under the stop (chosen now; INFERRED from 42.5's rule);
  Zazabi's and Arachnus's fights with a free-slot picture out (the same test as Ridley's; `soma-boss-zazabi` and
  `soma-boss-arachnus` pass, neither looks at the pictures); the ghost's touch while Zazabi or Yakuza holds him (his
  update returns before its end there, so the late touch does not run; INFERRED harmless: those holds are bosses'); the
  bolts' picture (none, as the shield's).
- For the lead: 43.2's Reading (the axe drawn partly in Ridley's, Zazabi's and Arachnus's fights; the sign, the hit
  effects and the companions without a picture there); 43.4's two Readings; 43.5's Reading.
