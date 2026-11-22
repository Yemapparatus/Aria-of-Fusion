# M8: the Soma mode's pickups (lane P, 2026-11-17)

Lane P of `m8-orchestration.md`. The placement table of `m8-soma-mode.md` 18, approved by the lead with two moves
(`00-lead-directives.md`, 2026-11-17, evening), made into a seed; a build option that turns the Soma pickups on; and
the first piece of them built: **the station's tank spots give Soma his things while he is the hero.** The second
piece (P2, section 10): **the ability spots, a data room's download and a boss's Core-X, give him the spot's soul or
weapon**, and the event spots through the same call. Section 11 is what the first slice's spots give him in the
playtest image. Section 12 (P3, round 2): **the Quarantine Bay's tank, so that Malphas is taken on his first visit**,
and the gaps round 1 left (the ability Core-X in the playtest image, the five-soul canister's box, hidden tanks, the
bare MARS base's tank slot). Section 13 (P4): **the first slice walked as Soma with real keys**: how far he gets by
himself, and what stops him, by owner. Round 3 (the lead's notes from playing the Soma mode, 2026-11-18): section 14
(P5), **Grave Keeper moves to the last canister** (replaced by section 18: **Grave Keeper is his from New, not a
pickup**); section 15 (P6), **the station's item spots show Aria's own pictures
while Soma is the hero**; section 16 (P7), **a canister he takes is broken as Aria's are, its souls flying out and into
him**; section 17 (P8), **the walker climbs by ledges, and the walk goes on past Arachnus's arena**. Round 5: section
28, **the LEVEL UP sign stands aside where a canister holds the room's one free slot**; section 29, **the logic walks
the station room to room** (the heavy weapon before Mega-X, blocks by the side he meets them, gates and his Wave Beam
once built, the Sector 4-5 tube's ends); section 30 (P11), **the walker on the logic's ways, and what stops him before
Zazabi, by owner**; section 31, the state at the commit. Round 6 (lane P): section 38, **a new Soma starts with Kicker
Skeleton**; section 39, **the Powamps in the logic, passed by Killer Mantle**; section 40, **the charged swing in the
logic**; section 41, the logic's answer for the playtest seed; section 42, **the walker on toward Zazabi (the kick,
the drop)**; section 43, the state at the commit; section 44, **a frozen Powamp in the logic** (the quick batch).
Round 6's playtest batch (the lead's notes of 2026-11-21): section 45, **the logic: the charged swing alone before
Mega-X, the dive kick before B.O.X. and X-B.O.X., Bomber Armor's Power Bombs**; section 46, **the texts**; section 47,
**the canisters: broken by anything that does damage, drawn in the rooms whose set takes every slot, standing aside
for the box**; section 48, the state. The second small batch: section 49, **the Gerons in the logic; Hippogryph's text
back to Aria's**. The third batch: section 50, **the Hard Mode and Boss Rush things and the Chaos Ring in the 100% save and
the pool, and the Chaos Ring's full MP**. Section 51, **"I didn't see those items in that save": not reproduced (the save is the
lead's, both menus list the nine); a menu step in the go-mode save's check**. Claims are tagged as in every design document; addresses are vanilla unless marked "MARS address" (the Fusion half of a MARS-based image is the
MARS ROM, not relocated).

## 1. The lead's two moves, and where the Quarantine Bay is

The lead: "Place Double Jump in the Quarantine Bay, and place Giant Bat at Zazabi." The directives' **Reading** was
"the Main Deck's hidden Missile Tank spot in room 7". **That room is not the Quarantine Bay.**

- mf `LocationTextGetMainDeck` (`ref/mf/src/location_text.c`) switches on `gCurrentRoom`: room 71 shows
  `LT_QUARANTINE_BAY`; room 7 shows `LT_MAIN_DECK` (VERIFIED, read). The room's own background confirms it: Main Deck
  room 71 (`ref/mf/src/data/rooms_data.c`, `sMainDeckRoomEntries[71]`) has `sBg0_QuarantineBaySpotlight`, room 23 the
  `sBg0_BeforeQuarantineBaySpotlight` (VERIFIED, read).
- MARS's room numbers are the same numbers: `mars_patcher` `room_entry.py` reads room `n` at the area's room-entry
  table + n x 0x3C, as `gCurrentRoom` indexes it (VERIFIED, read), and MARS's own minor-location table in the ROM has
  the same rooms as its location list (VERIFIED, read from the bare MARS base: section 5).
- MARS's location list has one spot in Main Deck room 71: a Missile Tank at block (6, 9), not hidden (VERIFIED,
  `locations.json`, read). Room 7's spot is the hidden Missile Tank at block (13, 14).

So **Malphas is at Main Deck room 71's Missile Tank spot (6, 9)**; in the first table that spot held the Copper Plate
(row 49), which goes to the Wave Core-X's spot, which the Giant Bat left for Zazabi's. Room 7's hidden spot keeps the
Lucky Charm. No other row moves: the generator's table and the first table (`m8-soma-mode.md` 18) differ in exactly
rows 5, 16 and 49 (VERIFIED: the two tables compared column by column).

## 2. The approved table

(2026-11-19, the lead's decisions: Catoblepas and Cockatrice left the canisters of rows 65 and 72 for the Ice
Missiles' spot, row 9, with Undine (`m8-soma-mode.md` 61); Mandragora left row 11, Sector 5 data room 2, which MARS
never gives (its data rooms download by the area alone and ARCData2 is listed only under area 7), for the Wide Core-X
with Hrunting, row 10 (`m8-soma-mode.md` 62). Those rows are updated below; the others are as approved on
2026-11-17.)

`python3 tools/soma_pickups.py table` writes it from the seed (`build/soma-mode/placement.md`). The rules are those of
`m8-soma-mode.md` 18 (the spots in vanilla Fusion's order, the castle's room pickups in vanilla Aria's order, the
souls in four- and five-soul canisters), then the two moves, and (round 3, section 14) Grave Keeper moved to the last
canister: rows 40, 43, 47 and 122 are as section 14 has them. Every soul but the Winged Skeleton, which a new game's
Soma has, is given exactly once: 119 souls (54 red, 24 blue, 35 yellow, 6 ability) (VERIFIED, `check`).

| # | Where | Spot | Fusion's item | Soma gets |
|---|---|---|---|---|
| 1 | Main Deck, room 39 | Main Deck data room | Missiles | Slime (red) |
| 2 | Main Deck, room 38 | Arachnus | Morph Ball | Skeleton Blaze (ability) |
| 3 | Sector 1, room 40 | Charge Core-X | Charge Beam | weapon: Vjaya (since round 6, 2026-11-20: the charged swing, lane C, `m13-charged-swing.md` 6) |
| 4 | Sector 2, room 8 | Sector 2 data room | Bombs | Buer (blue) |
| 5 | Sector 2, room 18 | Zazabi | Hi Jump | Giant Bat (blue) |
| 6 | Sector 4, room 42 | Serris | Speed Booster | Black Panther (blue) |
| 7 | Sector 3, room 21 | Sector 3 data room | Super Missiles | Flying Armor (blue) |
| 8 | Sector 6, room 13 | Mega Core-X | Varia Suit | Galamoth (ability) |
| 9 | Sector 5, room 5 | Sector 5 data room 1 | Ice Missiles | Undine (yellow), Catoblepas (blue), Cockatrice (red) |
| 10 | Sector 3, room 25 | Wide Core-X | Wide Beam | weapon: Hrunting, Mandragora (red) |
| 11 | Sector 5, room 5 | Sector 5 data room 2 | Power Bombs | nothing (MARS never gives this spot) |
| 12 | Main Deck, room 86 | Yakuza | Space Jump | Hippogryph (ability) |
| 13 | Sector 2, room 22 | Nettori | Plasma Beam | weapon: Joyeuse |
| 14 | Sector 5, room 20 | Nightmare | Gravity Suit | Skula (yellow) |
| 15 | Sector 4, room 4 | Sector 4 data room | Diffusion Missiles | canister: Harpy, Erinys, Une, Needles, Mimic |
| 16 | Sector 6, room 16 | Wave Core-X | Wave Beam | armour/accessory: Copper Plate |
| 17 | Sector 1, room 27 | Ridley | Screw Attack | Giant Ghost (blue) |
| 18 | Main Deck, room 38 |  | Energy Tank | Potion |
| 19 | Main Deck, room 50 |  | Energy Tank | Potion |
| 20 | Main Deck, room 84 |  | Energy Tank | Potion |
| 21 | Sector 1, room 5 |  | Energy Tank | Potion |
| 22 | Sector 1, room 30 |  | Energy Tank | High Potion |
| 23 | Sector 1, room 40 |  | Energy Tank | Melon |
| 24 | Sector 2, room 17 |  | Energy Tank | High Potion |
| 25 | Sector 2, room 21 |  | Energy Tank | High Potion |
| 26 | Sector 2, room 54 |  | Energy Tank | Tasty Meat |
| 27 | Sector 4, room 10 |  | Energy Tank | Pudding |
| 28 | Sector 4, room 41 |  | Energy Tank | Super Potion |
| 29 | Sector 3, room 8 |  | Energy Tank | Super Potion |
| 30 | Sector 3, room 19 |  | Energy Tank | Super Potion |
| 31 | Sector 3, room 28 |  | Energy Tank | High Potion |
| 32 | Sector 6, room 26 |  | Energy Tank | High Potion |
| 33 | Sector 6, room 34 |  | Energy Tank | Super Potion |
| 34 | Sector 6, room 38 |  | Energy Tank | Super Potion |
| 35 | Sector 5, room 12 |  | Energy Tank | Mind Up |
| 36 | Sector 5, room 14 |  | Energy Tank | High Mind Up |
| 37 | Sector 5, room 34 |  | Energy Tank | Mind Up |
| 38 | Main Deck, room 7 |  | Missile Tank | armour/accessory: Lucky Charm |
| 39 | Main Deck, room 17 |  | Power Bomb Tank | weapon: Cestus |
| 40 | Main Deck, room 35 |  | Missile Tank | canister: Bat, Skeleton, Merman, Zombie Officer |
| 41 | Main Deck, room 45 |  | Missile Tank | weapon: Short Sword |
| 42 | Main Deck, room 46 |  | Infant Metroid | armour/accessory: Cape |
| 43 | Main Deck, room 47 |  | Power Bomb Tank | canister: Axe Armor, Iron Golem, Skull Archer, Killer Fish |
| 44 | Main Deck, room 51 |  | Missile Tank | weapon: Lance |
| 45 | Main Deck, room 54 | Auxiliary power | Infant Metroid | armour/accessory: Leather Plate |
| 46 | Main Deck, room 57 |  | Power Bomb Tank | weapon: Yasutsuna |
| 47 | Main Deck, room 69 |  | Missile Tank | canister: Dead Warrior, Blue Crow, Peeping Eye, Zombie Soldier |
| 48 | Main Deck, room 69 | Animals | Infant Metroid | armour/accessory: Armor of Fire |
| 49 | Main Deck, room 71 |  | Missile Tank | Malphas (ability) |
| 50 | Main Deck, room 72 |  | Missile Tank | armour/accessory: Scarf |
| 51 | Main Deck, room 73 |  | Missile Tank | canister: Ghost, Witch, Succubus, Siren |
| 52 | Sector 1, room 17 |  | Missile Tank | Anti-Venom |
| 53 | Sector 1, room 17 |  | Missile Tank | weapon: Bamboo Sword |
| 54 | Sector 1, room 17 |  | Missile Tank | canister: Tiny Devil, Flesh Golem, Durga, Tsuchinoko |
| 55 | Sector 1, room 32 |  | Infant Metroid | weapon: Tallhammer |
| 56 | Sector 1, room 39 |  | Power Bomb Tank | weapon: Rapier |
| 57 | Sector 1, room 43 |  | Missile Tank | armour/accessory: Silk Robe |
| 58 | Sector 1, room 44 |  | Missile Tank | canister: Rock Armor, Final Guard, Student Witch, Giant Worm |
| 59 | Sector 1, room 47 |  | Power Bomb Tank | Uncurse Potion |
| 60 | Sector 1, room 50 |  | Missile Tank | weapon: Hammer |
| 61 | Sector 1, room 52 |  | Power Bomb Tank | canister: Arachne, Wooden Golem, Fleaman, Great Armor, Evil Butcher |
| 62 | Sector 2, room 6 |  | Missile Tank | armour/accessory: Heart Pendant |
| 63 | Sector 2, room 9 |  | Missile Tank | weapon: Broadsword |
| 64 | Sector 2, room 10 |  | Missile Tank | weapon: Whip Sword |
| 65 | Sector 2, room 25 |  | Missile Tank | canister: Zombie, Waiter Skeleton, Lubicant |
| 66 | Sector 2, room 27 |  | Missile Tank | Ancient Book 1 |
| 67 | Sector 2, room 31 |  | Missile Tank | weapon: Bastard Sword |
| 68 | Sector 2, room 33 |  | Missile Tank | canister: Altair, Mudman, Headhunter, Bone Pillar |
| 69 | Sector 2, room 42 |  | Missile Tank | armour/accessory: Samurai Armor |
| 70 | Sector 2, room 47 |  | Power Bomb Tank | weapon: Cutall |
| 71 | Sector 2, room 50 |  | Power Bomb Tank | Mana Prism |
| 72 | Sector 2, room 50 |  | Power Bomb Tank | canister: Werewolf, Basilisk, Cagnazzo |
| 73 | Sector 2, room 54 |  | Power Bomb Tank | armour/accessory: Sherman Ring |
| 74 | Sector 2, room 55 |  | Power Bomb Tank | weapon: Dainslef |
| 75 | Sector 2, room 55 |  | Missile Tank | Ancient Book 2 |
| 76 | Sector 4, room 6 |  | Power Bomb Tank | canister: Big Golem, Man-Eater, Arc Demon, Ukoback |
| 77 | Sector 4, room 13 |  | Missile Tank | High Mind Up |
| 78 | Sector 4, room 13 |  | Missile Tank | armour/accessory: Ninja Suit |
| 79 | Sector 4, room 15 |  | Missile Tank | canister: Shadow Knight, Fish Head, Poison Worm (Kicker Skeleton owned from New since round 6, 2026-11-20: section 38) |
| 80 | Sector 4, room 17 |  | Missile Tank | Mind Up |
| 81 | Sector 4, room 23 |  | Power Bomb Tank | armour/accessory: Pitch Black Suit |
| 82 | Sector 4, room 24 |  | Power Bomb Tank | weapon: Burtgang |
| 83 | Sector 4, room 28 |  | Missile Tank | canister: Disc Armor, Creaking Skull, Ectoplasm, Nightmare |
| 84 | Sector 4, room 33 |  | Missile Tank | weapon: Mystletain |
| 85 | Sector 4, room 36 |  | Missile Tank | armour/accessory: Pendant |
| 86 | Sector 4, room 38 |  | Missile Tank | canister: Gargoyle, Dryad, Medusa Head, Ripper, Skeleton Knight |
| 87 | Sector 4, room 38 |  | Power Bomb Tank | armour/accessory: Elfin Robe |
| 88 | Sector 4, room 46 |  | Missile Tank | weapon: Rahab's Sword |
| 89 | Sector 3, room 3 |  | Missile Tank | High Mind Up |
| 90 | Sector 3, room 6 |  | Missile Tank | canister: Werejaguar, Persephone, Minotaur, Weretiger |
| 91 | Sector 3, room 8 |  | Power Bomb Tank | Mana Prism |
| 92 | Sector 3, room 9 |  | Missile Tank | weapon: Milican's Sword |
| 93 | Sector 3, room 12 |  | Power Bomb Tank | armour/accessory: Armor of Water |
| 94 | Sector 3, room 19 |  | Missile Tank | canister: Biphron, Golem, Alura Une, Triton |
| 95 | Sector 3, room 25 | Boiler | Infant Metroid | weapon: Ronginus' Spear |
| 96 | Sector 3, room 28 |  | Missile Tank | weapon: Handgun |
| 97 | Sector 3, room 30 |  | Power Bomb Tank | canister: Beam Skeleton, Devil, Skull Millione, White Dragon |
| 98 | Sector 3, room 33 |  | Missile Tank | Ancient Book 3 |
| 99 | Sector 3, room 34 |  | Missile Tank | armour/accessory: Rune Ring |
| 100 | Sector 3, room 35 |  | Power Bomb Tank | weapon: Osafune |
| 101 | Sector 3, room 35 |  | Power Bomb Tank | canister: Giant Skeleton, Quezlcoatl, Gladiator, Manticore, Demon Lord |
| 102 | Sector 3, room 37 |  | Power Bomb Tank | armour/accessory: Eversing |
| 103 | Sector 6, room 0 |  | Missile Tank | armour/accessory: Gold Ring |
| 104 | Sector 6, room 15 |  | Missile Tank | canister: Gorgon, Flame Demon, Curly, Lightning Doll |
| 105 | Sector 6, room 18 |  | Power Bomb Tank | weapon: Laevatain |
| 106 | Sector 6, room 18 |  | Missile Tank | armour/accessory: Black Cloak |
| 107 | Sector 6, room 24 |  | Missile Tank | armour/accessory: Olrox's Suit |
| 108 | Sector 6, room 30 |  | Missile Tank | canister: Dead Crusader, Valkyrie, Red Crow, Sky Fish |
| 109 | Sector 6, room 30 |  | Missile Tank | weapon: Balmung |
| 110 | Sector 6, room 39 |  | Power Bomb Tank | armour/accessory: Rare Ring |
| 111 | Sector 6, room 39 |  | Power Bomb Tank | canister: Bomber Armor, Red Minotaur, Lilith, Legion |
| 112 | Sector 5, room 4 |  | Power Bomb Tank | armour/accessory: Dracula's Tunic |
| 113 | Sector 5, room 4 |  | Missile Tank | Mana Prism |
| 114 | Sector 5, room 18 |  | Power Bomb Tank | weapon: Gungner |
| 115 | Sector 5, room 22 |  | Power Bomb Tank | canister: Imp, Bael, Balore, Killer Doll, Stolas |
| 116 | Sector 5, room 23 |  | Power Bomb Tank | armour/accessory: Satan's Ring |
| 117 | Sector 5, room 26 |  | Power Bomb Tank | Mana Prism |
| 118 | Sector 5, room 30 |  | Missile Tank | weapon: Kaladbolg |
| 119 | Sector 5, room 33 |  | Missile Tank | canister: Alastor, Nemesis, Ghost Dancer, Killer Mantle |
| 120 | Sector 5, room 36 |  | Power Bomb Tank | weapon: Claimh Solais |
| 121 | Sector 5, room 47 |  | Power Bomb Tank | High Mind Up |
| 122 | Sector 5, room 50 |  | Power Bomb Tank | canister: Death, Kyoma Demon, Gremlin, Chronomage |
| 123 | Sector 5, room 51 |  | Missile Tank | Mana Prism |

## 3. The seed and the generator

- `seeds/soma-pickups.json` (`python3 tools/soma_pickups.py gen`): 123 spots. A spot is its area and room
  (Fusion's numbers, from 0) and, for one of the 103 tank spots, its block; an ability or event spot is named in our
  own words (`spot`: "Zazabi", "Sector 4 data room", "Boiler"). `gets` is a list of `[kind, name]`, the kinds `item`,
  `weapon`, `armor` (Aria's one list of armour and accessories), `red soul`, `blue soul`, `yellow soul`,
  `ability soul`, the names Aria's own. `fusion` is a note. No ROM byte and nothing of MARS's data is in it: the
  blocks are the rooms' tank positions, the names Aria's strings, both matched to the ROMs at build time.
- `check` resolves every name in Aria's string table (DSVEdit's ranges, as his page reads them: items 0x5B, weapons
  0x7B, armour 0xB6, red souls 0xE3, blue 0x11A + n with n from 1, yellow 0x133, ability 0x156; each name unique in
  its kind, VERIFIED: the one name twice, Cagnazzo, is blue 0, which is not used), each spot once, and every soul
  once. Edit the seed freely and run it.
- The ability souls' row in the first table (`m8-soma-mode.md` 18) is unchanged by the moves; the generator still
  deals in the story's order, not by a walk of Soma's gates (section 3.2 of the plan): as approved.

## 4. The build option

- `tools/build_combined.py --soma-pickups SEED` (library `build(..., soma_pickups=SEED)`), the mirror of
  `--samus-pickups`: needs the hero units and a MARS base, defines `SOMA_PICKUPS`, adds the generated table
  (`build/<out>/gen/soma_pickups.s`, from `tools/soma_pickups.py asm`) to the Soma unit, and applies the Soma unit's
  patches whose `"define"` is `SOMA_PICKUPS`. `combined.json` gets `soma_pickups` (the minor locations, the things, the
  ROM's entries no seed row names).
- `make demo-mars SOMA_PICKUPS=seeds/soma-pickups.json`; **`make samus-mode` now builds the playtest image with both
  pickups** (`SAMUS_MODE_ARGS`). VERIFIED: it builds; image SHA-1 at this commit in section 9.
- `src/soma/pickups.c` compiles to nothing without the define, but it is one more object in the Soma unit, and the
  linker's long-branch veneers come out in another order: 21 bytes of the unit differ in `make demo` and
  `make demo-mars` (VERIFIED: the same builds with the file moved away give the old hashes; the differing bytes are
  the veneers at the unit's end, `ldr ip, [pc]; bx ip` and `bx pc` stubs, reordered). No behaviour of those images
  changes (INFERRED: the same stubs to the same targets).

## 5. MARS's tank code, measured

Read in `ref/mars-fusion-asm` and disassembled in the bare MARS base built here (VERIFIED, both):

- A tank touch (the function around MARS address 0x0806C360, `randomizer/tank-majors.s` patching its 0x0806C3CE
  area): the touched block's clip value picks a slot (a table at 0x083C93F0: clip 0x24, 0x25, 0x26 are slots 2, 1, 3,
  and 0x2A-0x2C the hidden ones), `LastTankCollected` (0x03004FA4: u16 clip, u8 x, u8 y) is stored, the slot's
  minor-location index is read from `RoomTanks` (0x030053DC, 4 bytes a slot, +2 the index) and
  `ObtainMinorLocation` (MARS address 0x08083BD8, `nonlinear/common.s`) is called at 0x0806C3D8: it stores the
  location's jingle (`ItemJingleFlag` 0x03005730) and calls `ObtainUpgrade` (0x08083C8C), which adds the upgrade to
  `SamusUpgrades` (0x03001310, Fusion's `gEquipment`) and `PermanentUpgrades` (0x0300003B) and sets the message
  (`LastAbility` 0x0300001B). Then the time stop and MARS's message box; when the box closes, `FinishCollectingTank`
  (0x0806C498) calls `SetTankAsCollected` (0x0806CCF8), which finds the spot's index by area, room and block
  (`GetItemIndex`) and sets its bit in `TanksCollected` (0x02037200).
- A minor location is 16 bytes (area, room, index in the room, x, y, upgrade, sprite, message, jingle), the table at
  the address in `MinorLocationsPointer` (MARS address 0x087FF004). In the bare MARS base it has **104** entries, the
  location list 103: the ROM's entry 19 is Sector 1 room 25, block (15, 8), an Energy Tank, which the list does not
  have (VERIFIED, read; what it is was not looked into). The seed does not name it, so it gives MARS's own item to
  either hero.
- **The bare MARS base's tanks give the wrong slot.** MARS's patcher rewrites every tank block's clip value to its
  room slot's (`mars_patcher` `item_patcher.py`, `TANK_CLIP`), but the bare base (`--fusion-base mars`, the playtest
  image's) keeps vanilla's, which name the vanilla kind of tank, not the slot. Measured: Sector 4 room 23's Power Bomb
  Tank (clip 0x26, slot 3) with Samus, on the bare base without this piece: `RoomTanks` slot 3 is empty (0xFF), MARS
  gives nothing, sets message 0x80 and jingle 42 (garbage from past the table's end), the time stop stays at 1000
  and the game stands still for at least 230 frames; with Soma, the same, and his record buffer (EWRAM 0x0203E800) is
  overwritten (VERIFIED, `tools/spikes/soma-pickups/touch.py` and the check's mutation `slot`). A Missile Tank that is
  its room's first tank (clip 0x25, slot 1) gives the right index by chance (INFERRED). The seeded `mars-demo` base
  is not affected (the patcher wrote the clip values; a real tank on it was VERIFIED in `m4-soma-combat.md` 10.3).

## 6. Built: the tank spots give Soma his things

`src/soma/pickups.c`; patches `soma-pk-tank` and `soma-pk-message` (MARS bases, define `SOMA_PICKUPS`).

- **The index.** `soma-pk-tank` replaces the call at MARS address 0x0806C3D8 (with the two instructions after it)
  by `soma_pk_tank_entry`, for either hero. It takes the minor-location index of the block touched (area, room and
  `LastTankCollected`'s block, searched in MARS's own table, as `GetItemIndex` does when the box closes), and MARS's
  slot index only when none matches. So on the bare base every tank gives its own spot's item, to Samus as well
  (section 5); on `mars-demo` the two indexes are the same (INFERRED: the patcher's clip values name the right slot).
- **Samus the hero** (or a spot no seed row names, or his record not valid at the arrival): MARS's own
  `ObtainMinorLocation`, as before. `src/soma/life.c`'s rule (what he takes goes to her record) still holds in images
  without the option, and in these images for the unnamed spot.
- **Soma the hero:** MARS's own call for the jingle and the message box's behaviour, with `SamusUpgrades` (16 bytes)
  and `PermanentUpgrades` (4 bytes) put back as they were before it: nothing is added to her kit. The spot's things
  go into his record (hero.c's buffer, Aria's player block at +0x10) as Aria's own room pickup adds them (cvaos
  `sub_080441F8`, read): an item, weapon or armour count under 9 goes up by one (items +0x38, weapons +0x58, armour
  and accessories +0x93); a soul's owned nibble likewise while its two groups together are under 9 (red +0xC0,
  second group +0xDC; blue +0xF8, +0x105; yellow +0x112, +0x124; ability +0x136; cvaos
  `SoulInventory_AddAmountToSoulTotal`, read), and an ability soul is switched on (+0x13A, as `sub_08032ADC(soul, 1)`
  there). His record is then committed to the kernel at once (`soma_hero_rec_commit`, the page's call: an exit's
  write of his record, never a commit), so the next exit's store, which reads the record back from the kernel first,
  keeps it; and his abilities are worked out again when an ability soul came (`soma_hero_abilities`).
- **The message.** `soma-pk-message` enters MARS's `RenderMessage` (MARS address 0x08079654, r0 the line, r1 the
  address of the text pointer) through `soma_pk_render_entry`, which re-does its first eight bytes. While his message
  is pending, the text pointer is his text, and the second line's call ends it. His text: the things' names, Aria's
  own (read from Aria's string table in the image at run time, as his page reads them), in Fusion's character codes
  (space to '?' + 0x20, capitals + 0x40, small letters + 0x60: VERIFIED, "Missile Tank", "Energy Tank" and
  "acquired." found so encoded in vanilla Fusion's ROM), 26 characters a line, an 8 px gap first; one thing: its name,
  then its kind ("Armor", "Red soul", ...); several (a canister): the names on both lines, as many as fit. Plain first
  version (the lead allowed it): MARS's box, jingle and timing; no Aria icon.
- **The collected flag** is MARS's own, set when the box closes: the spot is gone for both heroes. Nothing of it is
  changed.

**The check `soma-pickups`** (`tools/emu_checks/soma_pickups.py`; bare MARS base, the hero units, the test unit
hero-probe, `--soma-pickups seeds/soma-pickups.json`; two sessions, about 40 s):
- As Soma (his record from Aria's player block, HP 100, MP 10): the probe's hand-over to Sector 4 room 23 (the
  arrival `s4-s5-tube-s4`), his position written onto the Power Bomb Tank at block (57, 19) (out of his reach on foot
  from the tube; the touch, the box and the flag are real). The spot is MARS minor location 68 (read from the image);
  the seed gives the Pitch Black Suit there. Measured: the unit gave one thing for index 68; his record changed in
  exactly one byte, armour count +0x99, 0 to 1; Samus's kit unchanged (`63006300...017f00/00000000` before and after);
  the box read "Pitch Black Suit" / "Armor" (the unit's text decoded, two lines replaced; looked at:
  `build/test/soma-pickups/S-1-box.png`, his HUD above it); MARS's collected bit 68 set when the box closed (frame
  142); the chip's record 1; after the probe's hand-over to Sector 1's west tube room (it writes no record) his
  record there, read from the kernel, 1; after LEFT through that room's crossing, a real exit with his store, the
  chip's record 1; the write trace clean. VERIFIED.
- As Samus: the same hand-over and position: her maximum power bombs 0 to 2 (MARS's TankIncrements figure, read from
  the image), the unit's counters 0, the index used 68 (MARS's slot index was 0xFF), the collected bit set. VERIFIED.
- Lane P's RAM all zero at his arrival; nothing past the text written. VERIFIED.
- Mutations: `samus` (`SOMA_MUT_PK_SAMUS`, his spot gives MARS's item as before): his record unchanged, her power bombs
  in her kit (`...0202...`), MARS's text; fails. `slot` (`SOMA_MUT_PK_SLOT`, MARS's slot index as before): nothing
  given, the game standing in the time stop, his record buffer overwritten, her power bombs 0; fails. VERIFIED, both.

Not checked: a canister of several souls and an ability soul taken (the code is the same loop; ASSUMED right: the
message's line breaking and `soma_hero_abilities` after Malphas were not run); the `mars-demo` base (the check runs
on the bare base only, the playtest image's); a hidden tank; the unnamed entry 19; the playtest image itself driven
to a tank (`make samus-mode` builds it; its own checks are `samus-mode` and `soma-mode`, which build without
`--soma-pickups`: section 8).

## 7. RAM, patch sites, tiles

- **IWRAM 0x03006400-0x0300647F** (lane P's reserve, `m8-orchestration.md` 3), `struct Pk`: +0 pending, +1 spots
  given, +2 the last index, +3 its things, +4 lines replaced, +5 fallbacks while he played, +6 MARS's slot index at
  the last touch, +7 the index used, +0x10 his text (56 halfwords, to 0x0300647F). In `src/` the same addresses are
  the Samus unit's IWRAM code (`src/samus/unit.json`, 0x03006400-0x03006FFF), which is copied in **in Aria** only,
  over an all-zero range (`m3-heroes.md` 6); in Fusion nothing else names the range (VERIFIED, `grep`). The two never
  meet: both engines DMA-fill IWRAM below 0x03007E00 at start-up (`m1-crossing-prototype.md`, VERIFIED there), so
  what this piece leaves in Fusion is gone before her copy looks (INFERRED). Zero at his arrival and nothing past the
  text written in the check (VERIFIED, a canary in that sense).
- **Patch sites** (MARS bases, `SOMA_PICKUPS` only): MARS address 0x0806C3D8, 8 bytes (`soma-pk-tank`, r1); MARS
  address 0x08079654, 8 bytes (`soma-pk-message`, r3). The same bytes on `mars-demo` (one guard each, VERIFIED).
- **Symbols** (`symbols.txt`, lane P's block, `base=mars`): `soma_mars_obtain_minor` 0x08083BD8,
  `soma_pk_tank_resume` 0x0806C400, `soma_pk_render_resume` 0x0807965C.
- No OBJ tiles, no palette rows, no EWRAM beyond his record buffer (hero.c's).

## 8. Next, and for the integration

- **P2, the ability spots:** built (section 10).
- **The integration:** `tools/emu_checks/samus_mode.py` builds the `samus-mode` and `soma-mode` images with the
  options of `make samus-mode` but without `soma_pickups="seeds/soma-pickups.json"` (lane E's file): add it to both
  so that they test the image make builds. `m8-soma-mode.md` 18 should point here for the approved table and note the
  Quarantine Bay is room 71; `m3-heroes.md` 6 gets the RAM and patch sites of section 7; `CLAUDE.md` and
  `tools/README.md` the check count (+1, `soma-pickups`) and the `soma_pickups.py` commands (`gen`, `check`,
  `table`) and `--soma-pickups` / `SOMA_PICKUPS`; `docs/README.md` an index line for this document.
- The bare base's tank defect (section 5) is fixed only in images with `--soma-pickups`; any other bare-base image
  (`BASE=mars`) keeps it. For the lead: whether the playtest image should move to a seeded base, or the fix stay here.

## 9. Measured state at the commit

- `EMU_SLOTS=5 make test JOBS=5` in the lane's worktree: 187 unit tests OK, 175 emulator checks PASS (the 174 before
  and `soma-pickups`), none failed or skipped (VERIFIED, run before the commit).
- `make samus-mode`: SHA-1 6b63c93faea3be55d5391cc8ccaee17e4b6a3ede. `make demo`: 47ba1732...a4296e (was
  0e3bb392...675a3f7739 at the branch point: the veneer order of section 4); `make demo-mars`: 66e28f88...d89c25.
- Not done by this piece: the playtest image played by hand; the ability spots (P2).

## 10. Built (P2): the ability spots give Soma the spot's soul or weapon

`src/soma/pickups.c` (`soma_pk_major_obtain`), patch `soma-pk-major` (MARS bases, define `SOMA_PICKUPS`), the
generator's major table (`tools/soma_pickups.py`: `MAJOR_IDS`, `major_table`, `soma_pk_major` in the generated
data), check `soma-pickups-major`, spike `tools/spikes/soma-pickups/data_pad.py`.

### 10.1 Measured first

- **Where MARS gives an ability.** Every ability and event spot goes through one function, MARS's
  `ObtainMajorLocation(n)` (`nonlinear/common.s`; MARS address 0x08083BAC in the bare base, the same eight bytes on
  `mars-demo`: one guard, VERIFIED by `patchspec.py guard`): it sets bit n of `MiscProgress.MajorLocations`
  (0x030006AC + 8), stores the spot's jingle and calls `ObtainUpgrade` with the spot's upgrade and message, which
  puts the upgrade in `SamusUpgrades` and `PermanentUpgrades`, sets `ReloadWeaponGfxFlag` (0x03005731) and returns
  the message number in r0 (VERIFIED, read in `ref/mars-fusion-asm` and disassembled in the image). Its callers
  (VERIFIED, read): the data rooms (`data-rooms.s`, `CheckOrDownloadDataUpgrade`, from the pad's download step), the
  ability Core-X's absorption (`bosses.s`, in `CoreXAbility_WaitingAtTarget`: Arachnus, Zazabi, Serris, Mega-X,
  Yakuza, Nightmare, Ridley; and in `BeamCoreX_FloatingAtTarget`: the Charge, Wide, Plasma and Wave Core-X), the
  story's consoles (`story-flags.s`: the Boiler, the auxiliary power, the animals, which use the returned message)
  and the security rooms (`security-unlock.s`). The number is MARS's `MajorLocation` enum (`inc/enums.inc`), the
  same order as its location list: 0 the Main Deck's data room ... 0x17 the auxiliary power, with the four security
  levels at 3, 7, 0xA and 0x11 (VERIFIED, both read).
- **The data pad with Soma** (never run with him before; spike `data_pad.py`, the soma-pickups check's image, the
  bare MARS base): he reaches the Main Deck's data room by Fusion's own room load from one of its doors (door 90 of
  the Main Deck, whose room byte is 39: read from MARS's door table, `AreaDoorsPtrs` 0x0879B894, 12-byte entries).
  Walking LEFT he stops at x 556 beside the pad and a jump carries him over it (VERIFIED: the pad presses as he
  passes, x 436 at the top of the jump, he lands at 343); with his position written onto the pad (x 480) the pad's
  own code runs on him as on Samus: the switch presses (sprite 0x1E poses 0x18, 0x1A), it locks him (0x38) and
  downloads (0x3A), the spot's bit is set and the message is MARS's number 5, the box ("Missile data downloaded.",
  picture `build/soma-pickups/pad/soma-330.png` at the measurement) waits MARS's 370 frames, A closes it, and RIGHT
  then walks him away (VERIFIED, without this piece: Samus's missiles went into her kit). So the pad does not seize
  him for good; what Samus's poses do to his picture while it holds him was not looked at (lane B's).
- **The Core-X with Soma:** no boss can be fought as him yet (lane B). A Core-X written into a free sprite slot at
  his middle (pose 0x5E, "waiting at target"; Samus collision `SSC_CORE_X_ABILITY`; a copy of the data pad's slot for
  a valid animation, its work bytes 0, always active; not drawn) is taken by Fusion's own sprite-Samus collision, which uses Samus's box (his position,
  the unit keeps it): the absorption starts, MARS's call gives the spot's bit, and the message box follows
  (VERIFIED, `data_pad.py ... CORE=0x56 0x5e`, and the check). Seen with it: the Core-X refills Samus's energy
  (`SpriteUtilRefillSamus(400, 50, 10)`) and his HP and MP rose to 320 and 60 at the box (VERIFIED, the HUD), which is
  the unit's own reading of the refill (not looked into); and in the data room the Charge Core-X's banner graphics,
  which its code loads into graphics slot 0, overwrite the data pad's (a poke's side effect: a real Core-X's room
  has no pad; INFERRED).

### 10.2 Built

- **The hook.** `soma-pk-major` replaces `ObtainMajorLocation`'s first eight bytes (`ldr r3, =MiscProgress; movs r2,
  #1; lsls r2, r0; ldr r1, [r3, #8]`, r3 free) by a jump to `soma_pk_major_entry`, which calls
  `soma_pk_major_obtain(n)` and returns its value to MARS's caller. `soma_pk_major_orig` is MARS's function as it was
  (the eight bytes re-done, then on at 0x08083BB4 through ip: r0 to r3 are all live there); it ends in
  `ObtainUpgrade`'s return, back to us.
- **Always MARS's call first.** For either hero MARS's own function runs: the spot's `MajorLocations` bit (the room
  states, the music and the data room's "already downloaded" read it: without it the pad would give again), its
  jingle and its message number, returned to the caller. **Samus the hero**, a spot the seed does not name (the four
  security levels) or his record not valid: that is all, as before. **Soma the hero:** `SamusUpgrades` (16 bytes),
  `PermanentUpgrades` (4) and `ReloadWeaponGfxFlag` are put back as they were, and the seed's things go into his
  record exactly as at a tank (section 6: the same `give`, the commit to the kernel, his abilities again after an
  ability soul, his text in the message box through `soma-pk-message`). The box is the larger message banner
  (Fusion's sprite 0x21), which draws through the same `RenderMessage`, so the same replacement works (VERIFIED).
- **The table.** `tools/soma_pickups.py` `MAJOR_IDS` names each of MARS's 24 numbers by area, room and the seed's own
  spot name (None for the security levels); `major_table` finds the seed rows; `asm` writes `soma_pk_major` (24
  pairs: first thing, count) beside the minor table, the things in the same list (204 things in all, under the
  one-byte offsets' 256). The seed is unchanged: 20 of the 24 numbers are named (the 17 ability spots and the three
  event spots), VERIFIED by the build (`combined.json` `soma_pickups.major_locations` 20).
- **RAM:** lane P's `struct Pk` (0x03006400) takes its spare bytes: +8 spots given by the major call, +9 the last
  number, +0xA MARS's major calls seen (either hero), +0xB his fallbacks. No new range, no tiles, no palette rows.

### 10.3 The check `soma-pickups-major`

`tools/emu_checks/soma_pickups_major.py`: bare MARS base, the hero units, hero-probe, `--soma-pickups`; two sessions,
about 15 s together. VERIFIED, run and passed (`build/test/soma-pickups-major/result.json`):

- **As Soma** (his record from Aria's player block, HP 100, MP 10; the probe's hand-over to Sector 1's west tube
  room; Fusion's room load from door 90 into the Main Deck's data room; LEFT, his position on the pad):
  - the download: the spot's bit at frame 45, the box at 210, closed by A at 679; his record changed in exactly one
    byte, the Slime's nibble (+0xCF, 0x00 to 0x10: red soul 31, the high nibble of +0xC0 + 15); Samus's kit
    unchanged (`63006300...017f00/00000000` before and after); the box read "Slime" / "Red soul"
    (`S-1-pad-box.png`); the chip's record holds it; RIGHT then walks him from x 480 to 624.
  - the Charge Core-X (sprite 0x56, Fusion's beam Core-X code; MARS number 2): one byte, Vjaya's count (+0x68, 0 to
    1); the box "Vjaya" / "Weapon" (`S-2-charge-box.png`); Samus's kit unchanged; on the chip.
  - Arachnus's Core-X (sprite 0x3F, the ability Core-X code; number 1): two bytes, Skeleton Blaze's owned nibble
    (+0x136, 0x00 to 0x10) and its switch (+0x13A, bit 1), as Aria's own pickup leaves them; the box "Skeleton
    Blaze" / "Ability soul" (`S-3-arachnus-box.png`); on the chip; his abilities then 3.
  - the write trace clean (no violation).
- **As Samus** (New as SAMUS, the same hand-over, room load and pad): MARS's own download, her kit
  `...0000000000.../` to `...0a000a00000000010001...` (her missiles), the spot's bit set; the unit's major counters:
  one call, nothing given, no fallback.
- **Mutation** `SOMA_PICKUPS_MAJOR_MUTATE=major` (`SOMA_MUT_PK_MAJOR`: his spots give MARS's item, as before this
  piece): his record unchanged at all three spots, Samus's missiles, Charge Beam and Morph Ball in her kit, MARS's
  own texts, the unit's counters 0; fails (VERIFIED, run).

Not checked: a real boss fight (lane B), the event consoles (the same call; the Boiler's and the others' messages are
MARS's number returned unchanged, ASSUMED right), the Sector 4 data room's canister of five souls at a major spot
(the line breaking of section 6's message, ASSUMED), the `mars-demo` base (the same bytes and the same code;
INFERRED), and "his abilities then 3" does not discriminate in this image (the visitor's grant is 3 already; the
playtest image's mode grant is 1).

### 10.4 Measured state at the commit

`EMU_SLOTS=5 make test JOBS=5` in the lane's worktree: 187 unit tests OK, 176 emulator checks PASS (the 175 of P1 and
`soma-pickups-major`), none failed or skipped (VERIFIED, run before the commit).

## 11. The first slice in the playtest image: what his page shows he got (2026-11-17)

Spike `tools/spikes/soma-pickups/slice.py AREA` on the built playtest image (`make samus-mode` at P2's commit, SHA-1
19aa3673570976b4f1a1af409ed1d61584914387): New as SOMA on a blank chip, the castle's opening skipped (A, START),
Mina's "Go to the station?", Yes, Fusion's release under the ship and a RIGHT tap. Then each seed spot of the area:
Fusion's own room load from one of the spot's room's doors, his position written into the tank's block or onto the
data pad, or (a boss's spot) its Core-X poked at him in the Main Deck's data room (no boss can be fought yet); every
box pictured (`build/soma-pickups/slice/<area>-<n>-box.png`); then his page (START, R: `page-<area>.png`) and every
choosing row stepped round with RIGHT, read back from the page's map (`page-<area>.json`). One run per area, a fresh
game each: the Main Deck, Sector 1, Sector 2. MARS's two metroid spots and the two event consoles were not taken.
VERIFIED, all of it, by those runs:

- **The Main Deck** (13 spots tried): given, with their boxes: the data room's Slime; Potion x3; Cestus, Lance,
  Yasutsuna; the Scarf; the canisters of rooms 35 (Grave Keeper, Bat, Skeleton, Merman), 69 (Killer Fish, Dead
  Warrior, Blue Crow, Peeping Eye, Zombie Soldier) and 73 (Ghost, Witch, Succubus, Siren). His page: red souls
  Winged Skeleton, Bat, Skeleton, Merman, Killer Fish, Blue Crow, Zombie Soldier, Ghost, Siren, Slime; blue Witch;
  yellow Dead Warrior, Peeping Eye, Succubus; weapons Knife, Yasutsuna, Lance, Cestus; armour Casual Clothes;
  accessory Scarf; Potion x3; ability Grave Keeper ON (the canister of room 35 holds that ability soul, the back-dash).
  Not given: Arachnus's Skeleton Blaze (below), and the hidden tanks of rooms 7, 45 and 47 (Lucky Charm, Short Sword,
  a canister): MARS's list marks them hidden; standing in a hidden block does not take it (as for Samus, the block
  must be shot open first; INFERRED). **The Quarantine Bay's spot (room 71, Malphas) was not taken:** the room's
  clipdata holds no tank at block (6, 9) at a new game (clip value 0 there and in the blocks around it, read from
  RAM after the room load), so the double jump the lead moved there is not on the station at the start of the game
  in this image. When the room gets its tank (a later event's room state, or never on the bare base) was not looked
  into: **for the lead and the next agent of the lane, this decides whether row 49 works.**
- **Sector 1** (12 spots): the Charge Core-X's Vjaya (by the poke); Potion, Melon, Anti-Venom; Bamboo Sword, Rapier,
  Hammer; Silk Robe; the canisters of rooms 17, 44 and 52. Page: red Winged Skeleton, Tiny Devil, Durga, Rock Armor,
  Student Witch, Arachne, Fleaman, Evil Butcher; blue Final Guard, Great Armor; yellow Flesh Golem, Tsuchinoko, Giant
  Worm, Wooden Golem; weapons Knife, Vjaya, Bamboo Sword, Hammer, Rapier; armour Casual Clothes, Silk Robe; items
  Potion, Anti-Venom, Melon. Not given: the hidden tanks of rooms 30 and 47 (High Potion, Uncurse Potion).
- **Sector 2** (19 spots): the data room's Buer; High Potion, Tasty Meat, Mana Prism, Ancient Book 1; Broadsword,
  Whip Sword, Bastard Sword, Cutall, Dainslef; Heart Pendant, Samurai Armor, Sherman Ring; the canisters of rooms 25
  and 33. Page: red Winged Skeleton, Waiter Skeleton, Altair, Mudman; blue Buer, Catoblepas, Bone Pillar; yellow
  Zombie, Lubicant, Headhunter; six weapons; two accessories, Samurai Armor; four items (the page shows "ANCIENT
  BOO": its item column is 11 characters). Not given: Zazabi's Giant Bat (below), the hidden tanks of rooms 21, 50
  (3, 24) and 55 (10, 26).
- **The ability Core-X poke was not taken up in the playtest image** (Arachnus 0x3F, Zazabi 0x44: the sprite stood,
  no absorption, in both runs), while the beam Core-X's (Charge, 0x56) was, and both kinds are in the check's image.
  Not found why; it is a test poke, not the game's way (a real boss fight's Core-X is lane B's), so it says nothing
  yet about Arachnus's and Zazabi's real spots. The first runs also showed that sprites which are not "always active"
  stand still while he keeps the facing pose the ship's release leaves him in, until a direction is pressed (the
  poke now marks itself always active).
- **A canister of five souls names four in its box:** room 69's box reads "Killer Fish, Dead Warrior / Blue Crow,
  Peeping Eye" (`0-013-box.png`); the fifth, Zombie Soldier, is given (his page lists it) but not named. The message
  is cut at two lines of 26 characters (section 6). A fault for the next piece: a third line, shorter names or a
  count ("+1").
- His HP read 272/320 at the end of the Sector 1 run (something hurt him on the way; not looked into) and 320/320
  elsewhere; level 1, experience 0 (no kills).

## 12. P3 (round 2): the Quarantine Bay's tank, and the gaps round 1 left

Round 2, lane P's first piece (`m8-orchestration.md` 8), in the lane's worktree (branch `soma/r2-pickups`).

### 12.1 When the Quarantine Bay gets its tank: never, without MARS's per-seed patcher

Measured first (VERIFIED unless tagged):

- **Vanilla Fusion has no item in the Quarantine Bay.** Main Deck room 71's clipdata, decoded from the ROM (Fusion's
  RLE, `mf room.c RoomRleDecompress`, read), is air at the seed's block (6, 9) and has no tank value anywhere; every
  other tank spot of MARS's list holds a tank value there (0x62-0x69). The room has no event variant: its room entry
  (`mf rooms_data.c`, `sMainDeckRoomEntries[71]`) names one clipdata and no spriteset events, the room load reads that
  one clipdata (`RoomLoadBackgrounds`), and no code in `ref/mf` writes a tank into a room (`BgClipSetClipdataBlockValue`
  and its kin are called by block code only: read). Its only event is the Quarantine Bay Hornoad's (`hornoad.c`).
- **The tank is MARS's addition, written per seed.** MARS's location list has "area 0, room 71, block (6, 9),
  Missile Tank, not hidden" (`mars_patcher/mf/data/locations.json`), its base minimap edits "Add Item to Quarantine
  Bay", and its per-seed patcher writes every location's tank into its room (`mars_patcher/mf/item_patcher.py`,
  read: the clip value of the location's slot in its room, 0x62, 0x63, 0x68, and for a visible tank the BG1 block,
  the tileset's metatile among 0x40-0x4F whose first tile is the slot's tank tile). MARS's own room edit of this room
  is `room-edits/main-deck/room-47.s` (hex 0x47 = 71: the file names rooms in hex), which only changes its Hornoad.
  On the bare MARS base (the playtest image's: the patcher never ran) block (6, 9) is clip 0, BG1 0; on the seeded
  `mars-demo` base it is clip 0x62, BG1 0x46, and that base's room entry points at a new clipdata and BG1 (read from
  the three bases' ROMs). So **the room never gets its tank on the bare base**, at any event; round 1's reading
  "clip 0 at a new game" was the whole story.
- **Of the seed's other tank spots** only MARS's two metroid spots (Main Deck room 46, Sector 1 room 32) lack a tank
  on the bare base too; they are a sprite's spots, not tanks, and are left as they are (not looked into further).

### 12.2 Built: the tank written into the loaded room

A data-only change in the ROM was looked at first and not taken: the patcher's own way (a new clipdata and BG1 for
room 71, the room entry's two pointers repointed) needs two `word` patches on those pointers, but every patch's guard
is checked on every MARS base (`make guards`), the `mars-demo` base uses the bare base's guards (`"like": "mars"`),
and its two pointers are different there (the patcher repointed them), so no guard serves both; overwriting the old
data in place would put bytes derived from the ROM into `patches.json`. So the same two values are written at the
room's load instead, which changes no room data in the ROM:

- **The generator** (`tools/soma_pickups.py room_adds`, part of `asm`): for every seed tank spot (not a metroid spot)
  whose block in the image base's own room data holds no tank, the tank of its MARS room slot: area, room, block,
  the clip value (`TANK_CLIPS[slot]`) and the BG1 metatile (from the room's tileset, as the patcher finds it), into
  the generated table `soma_pk_adds`. On the bare base exactly one: **Main Deck room 71, block (6, 9), clip 0x62, BG1
  0x46** (VERIFIED, the build's `combined.json` `soma_pickups.room_adds`), the values the patcher wrote on
  `mars-demo` (VERIFIED, read there); on `mars-demo` none (VERIFIED).
- **The hook** (`src/soma/pickups.c soma_pk_room_tanks`, patch `soma-pk-room` at MARS address 0x0806CE40, MARS's
  `RemoveCollectedTanks`, `mf BgClipRemoveCollectedTanks`): the room load calls it once the room's clipdata and BG1
  are decompressed and before they are drawn (`mf room.c RoomLoad`, read). For a table entry of the loaded room whose
  block is air it writes the clip value into the loaded clipdata and the metatile into the loaded BG1, then MARS's own
  function runs as always: it removes the tank when its collected bit is set and otherwise loads the tank's
  graphics (and moves the BG1 block to its alternate picture, 0x53: measured). **What is edited, exactly: the loaded
  copy of Main Deck room 71, block (6, 9): clip 0 to 0x62, BG1 0 to 0x46. No ROM byte of the room.** Images built
  with `--soma-pickups` only (define `SOMA_PICKUPS`: the playtest image); MARS bases only.
- **For either hero**: the room is the same for both. With Samus the spot gives MARS's own item there (a Missile Tank:
  MARS's table entry, read; ASSUMED given as at any tank, not run).
- Measured with Soma (spike `tools/spikes/soma-pickups/quarantine.py` and the check below, the playtest image): Fusion's
  room load from door 167 (the room's only door) puts him at x 472 px; LEFT with A at each wall carries him over the
  room's two 2-block pillars (his jump rises 37 px) to the tank in 385 frames; MARS's touch, the box "Malphas" /
  "Ability soul", his record +0x137 0x00 to 0x01 (Malphas's owned nibble) and +0x13A 0x00 to 0x04 (its switch), his
  abilities 1 to 5; a jump with a second A press then rises 56 px against 37 (VERIFIED).

### 12.3 The five-soul canister's box: the rest counted

`pickups.c message`: on the second line, room for " +N" is kept while more names follow, and the names that did not
fit are counted there. Room 69's canister now reads "Killer Fish, Dead Warrior" / "Blue Crow, Peeping Eye +1"
(VERIFIED, the check below; all five souls are in his record as before). A third line was not tried (MARS's box draws
two). Every canister of the seed has four or five souls, so at most "+1" (INFERRED from the generator's rule, 4.).

### 12.4 The ability Core-X in the playtest image, and hidden tanks

- **The ability Core-X is taken up in the playtest image** (round 1's slice runs said it stood without absorption):
  Arachnus's (sprite 0x3F) and Zazabi's (0x44), written at him in the Main Deck's data room as round 1 did, each set
  MARS's bit within a frame, show the box with the seed's thing (Skeleton Blaze / Ability soul; Giant Bat / Blue
  soul) and change exactly that thing's bytes of his record (VERIFIED, the check below). Why round 1's runs did not
  was not found (ASSUMED: something since, such as lane B's merge or the poke's always-active mark, which round 1
  added after its first runs). A real fight's Core-X is lane B's and lane E's.
- **Hidden tanks: he can reveal and take them.** Fusion reveals a hidden tank with the beam, bomb, missile and power
  bomb actions (`mf block.c`, `TANK_WEAKNESS`, read); his sword has no block action, the Winged Skeleton's spear (the
  soul a new game's Soma has) runs its tip through `ClipdataProcess` with the missile's (`combat.c`, read). Measured on
  Main Deck room 45's hidden tank (block (4, 6), the seed's Short Sword): three B swings beside it leave it hidden
  (clip 0x64); a spear thrown standing beside it does not reveal it either (its tip starts past the block: the spear
  appears 12 px in front, its tip 14 px further, and is first tested after a 4 px move, so beside a wall it is already
  in the next block); **a spear thrown in a jump from the floor below (x 114 px, thrown when his feet are 130 px or
  higher) reveals it** (clip 0x64 to 0x801C, MARS's `RevealTank`), and LEFT with jumps then takes it: the box "Short
  Sword" / "Weapon", his record's count 0 to 1 (VERIFIED, the check). The other souls with those actions (the Slime:
  missile; Buer: bomb; Mandragora: power bomb) reveal them by the same table (INFERRED, not run); the Giant Ghost
  (screw attack) and the Black Panther (speed booster) do not (INFERRED, `TANK_WEAKNESS`). For the lead and lane E:
  the standing throw beside a block missing it is the spear's own geometry, not a pickup fault.

### 12.5 The bare MARS base's tank slot, fixed for every image

Round 1 fixed the wrong-slot defect (section 5) only in images with `--soma-pickups`. Now the Fusion unit fixes it on
every MARS-base image: `src/fusion/tank_index.c`, patch `fusion-mars-tank-index` at MARS address 0x0806C3CE (MARS's
slot lookup, 10 bytes, `bases: ["mars"]`, one guard for both MARS bases: VERIFIED by `make guards`), asks MARS's own
`GetItemIndex` (MARS address 0x08060F62, found as `SetTankAsCollected`'s call: disassembled) for the touched block and
keeps MARS's slot index only when the block is no location. Images on the vanilla base are unchanged (`make demo`
SHA-1 14d2e18b3c4dd75eb523d4c0a37f543d5e0486e3, as at the branch point: VERIFIED). On `mars-demo` both indexes are the
same (INFERRED: the patcher's clip values name the right slot; the suite's `mars-demo` checks are the evidence).
`pickups.c spot_index` stays (it now finds what MARS was given).

### 12.6 Checks and mutations

All run in the lane's worktree, one at a time, each passing on the built code and failing with its mutation (VERIFIED):

- **`soma-quarantine-bay`** (new; the playtest image's options): New as SOMA, the castle's opening skipped, Mina's
  question, Yes, the release under the ship; abilities 1. Room 71 by its door: clip 0x62 and a tank picture at (6,
  9), lane P's add counter 1. Two jumps (one press; two presses): no double jump (both rise 37 px, the unit's flag 0).
  LEFT with A at the walls: he reaches the tank (frame 385), the box reads "Malphas" / "Ability soul", his souls
  change in Malphas's nibble and switch only, the block is gone, abilities 5, the chip's record holds it. The room
  loaded again: no tank (MARS's collected bit). The two jumps again at the door: 37 px and 56 px with the flag set.
  About 20 s. Mutation `SOMA_QB_MUTATE=room` (`SOMA_MUT_PK_ROOM`: nothing written, the bare room as before): clip 0,
  no tank reached, no Malphas, no double jump; fails.
- **`soma-pickups-playtest`** (new; the same image): after the same journey, room 45's hidden tank (the swings, the
  jump-throw, the take: 12.4), room 69's canister (its position written into the block, as the slice spike does: the
  box "Killer Fish, Dead Warrior" / "Blue Crow, Peeping Eye +1", the five nibbles), the data room's two ability Core-X
  (12.4). About 25 s. Mutations (`SOMA_PLAYTEST_MUTATE`): `four` (`SOMA_MUT_PK_FOUR`, the names cut with no count)
  fails the canister; `major` (`SOMA_MUT_PK_MAJOR`) fails both Core-X; `samus` (`SOMA_MUT_PK_SAMUS`) fails the hidden
  tank and the canister.
- **`soma-pickups`** (lane P's, a session added): `bare`, the Samus session on the same options without
  `--soma-pickups`: her power bombs 0 to 2 and the collected bit set. Mutation `bare` (`FUSION_MUT_TANK_SLOT`): power
  bombs 0, the box never closed (the time stop); fails. The existing `slot` mutation now also turns the Fusion unit's
  fix off and still fails.

### 12.7 RAM, patch sites, symbols

- **RAM:** `struct Pk` (0x03006400) +0x0C tanks written into a loaded room, +0x0D the room of the last one (its spare
  bytes; nothing new). Lane P's round-2 reserve (0x03006500-0x0300653F) is not used. No EWRAM, no OBJ tiles, no
  palette rows.
- **Patch sites:** MARS address 0x0806CE40, 8 bytes, `soma-pk-room` (Soma unit, r3, `SOMA_PICKUPS`, MARS bases);
  MARS address 0x0806C3CE, 10 bytes, `fusion-mars-tank-index` (Fusion unit, r1, every MARS-base image; it ends where
  `soma-pk-tank` begins, 0x0806C3D8, and the two chain).
- **Symbols:** Soma unit `soma_pk_room_resume` 0x0806CE48 (`base=mars`); Fusion unit `mars_GetItemIndex` 0x08060F62
  and `fusion_mars_tank_resume` 0x0806C3D8 (`base=mars`).

### 12.8 Measured state, and what is left

- `EMU_SLOTS=4 make test JOBS=4` in the lane's worktree (with three other lanes' suites running): 187 unit tests OK,
  192 of 193 emulator checks PASS, `mars-build` FAIL because its list of MARS-only sites did not name the new
  `fusion-mars-tank-index`; the list was extended (`tools/emu_checks/mars_base.py`) and `mars-build` then PASSED on
  its own (VERIFIED). The suite was not run again whole after that one-line change to a check.
- Lane P's first suite of round 2, started before any change, was spoiled by this piece's edits made while it ran
  (link errors in the images it built after them) and by four suites sharing the laptop; it says nothing.
- Images: `make samus-mode` SHA-1 b142b94274efd9ee3ea7669ccf8c6a6b70f14b90; `make demo` 14d2e18b... (unchanged);
  `BASE=mars make demo-mars` 4e4f010e7f64013dc97d5d860a444de7d9fdf855 (VERIFIED, built).
- Not done: the playtest image walked from the castle to the Quarantine Bay on foot (the checks enter room 71 by
  Fusion's own room load from its door; whether his short jump gets him there from the ship is P4's first-slice walk);
  Samus taking the Quarantine Bay's tank in the playtest image (ASSUMED MARS's Missile Tank); MARS's two metroid
  spots on the bare base; a real boss's Core-X (lanes B and E).

## 13. P4 (round 2): the first slice walked as Soma with real keys, and what stops him

Round 2, lane P's second piece (`m8-orchestration.md` 8): how far a new Soma gets by himself in the playtest image
(`make samus-mode` at P3's commit, SHA-1 b142b94274efd9ee3ea7669ccf8c6a6b70f14b90: New as SOMA, Mina, the station),
and the list of what stops him, each with its owner.

### 13.1 How he was walked

- **The walker** (`tools/emu_checks/soma_walker.py`, promoted from the spike `tools/spikes/soma-pickups/walk.py`, which
  keeps the legs). Only keys move him. Per room it reads the loaded clipdata (`gBackgroundsData`, MARS's rooms as they
  are in RAM, with the sprites' own walls) and each value's kind from the game's own tables
  (`gTilemapAndClipPointers`: collision type and behaviour; the behaviour numbers it uses were checked against the
  live table: crumble 0x23, wall rungs 8, elevators 1/2, shot blocks 0x10-0x15 and 0x1B-0x1F; VERIFIED). It plans
  over the blocks he can stand on: walks, drops and jumps (each checked by a simulation of his flight with soma.c's
  figures: jump 4.953 px/f, gravity 0.2266 px/f² rising, 0.164 falling (measured on him: 168/256 sub-pixel a frame²),
  walk 1.5 px/f, box 12 x 28 px; Malphas's second jump 4.125 px/f), Skeleton Blaze's slide through a one-block
  passage, a wall ladder (jump at it holding the direction, UP). Each step is done with held keys and the same
  steering as the simulation; his block is read back and the plan made again; a step missed twice is struck out. At
  a door he walks in swinging (B opens hatches); an elevator's floor door is ridden. When no plan is left it tries,
  in order: the spear (UP+B, the Winged Skeleton, a missile to Fusion) at a missile gate sprite (Geron 0x41-0x43, the
  missile hatch 0x75, the Gadoras 0x8F-0x9E), waiting for MP when he has under 12; a swing (then a crouched swing,
  then the spear) at a shot block beside a block he reaches; at a hatch that stays shut, the spear at the room's
  stabilizer parasite. Otherwise the goal stops: a block, pictured, with the room's reachable blocks drawn
  (`build/soma-pickups/walk/<leg>/blocked-A-R.txt`).
- **Legs**, each one tracer session of at most a minute: New as SOMA on a blank chip and the journey (as the soma-mode
  check), then the leg's goals. A leg past a block begins with the walk to the Quarantine Bay (Malphas by keys), then
  a room load through a door (`warp`) and, where the block was the pickup itself, its thing written into his record
  (`give`); both are pokes and each is listed below with its block. Routes: the door graph of the MARS base with
  the hatches a new game opens (`gSecurityHatchLevel` 1 at the station, MARS's bitmask: blue; grey hatches open;
  VERIFIED read) and lane B's rooms.

### 13.2 How far he gets by himself (no poke): the ship to the Main Deck's data room

VERIFIED, the check `soma-walk` (13.4) and the spike's legs `qb`, `data`, several runs, all the same frames:

| Rooms | Frame (from power-on) | What happened |
|---|---|---|
| 0/0 docking bay, 0/3 | 1,491 | walked LEFT |
| 0/6 the shaft | 3,164 | climbed in about 20 jumps (some struck out and planned again) |
| 0/7, 0/18, 0/16 | 4,065 | walked; he walks over the navigation pad (lane B's repair), no briefing |
| 0/20, 0/23, 0/71 | 5,686 | 0/20 climbed; 0/23 dropped through; the Quarantine Bay |
| the tank (6, 9) | 6,119 | box "Malphas" / "Ability soul", abilities 1 to 5 (double jump); HP 320 to 282 (its Hornoads) |
| 0/23, 0/20, 0/16, 0/18, 0/70, 0/33, 0/21, 0/9, 0/12, 0/61 | 13,240 | the way back and down; HP to 263 |
| the elevator 0/61 to 0/60, 0/13, 0/32, 0/39 | 16,143 | ridden UP; the data room |
| the data pad | 16,909 | he stops on it: MARS's major location 0 set, box "Slime" / "Red soul", he is let go |

So **a new Soma walks from the ship to the Quarantine Bay (taking the double jump) and on to the Main Deck's data
room (taking Slime) on his own**, about 4.7 minutes of play, at level 1. The double jump is used on the way back
(jumps of 87 px in 0/18, 0/13; INFERRED needed in 0/18's climb, not tried without it).

### 13.3 What stops him, with owners

Each VERIFIED by the leg named (pictures and logs in `build/soma-pickups/walk/<leg>/`), unless tagged.

1. **Arachnus's arena (Main Deck 0/38), both ways in** (`arachnus`, `r10`). From 0/14 (door 89): a one-block passage
   in 0/14 at blocks (5-6, 6) (and lane B's in 0/38 at x 18): the slide. From 0/10 (door 88): he gets there on his own
   (0/13's missile hatch: 2 spears; 0/35's Geron 0x42: 7 spears, MP waited for; 0/35's shot blocks swung open; its
   crumble blocks fallen through; its wall ladder at x 11 climbed; 0/10's Gadora 0x8F: 11 spears), but the corridor
   from door 88 has the arena's Screw Attack floor (36-37, 19-22) below and an 11-row climb with no ledge above.
   **Owner: the lead (placement):** Skeleton Blaze, the slide, is Arachnus's own reward; the other ways want the Giant
   Ghost (Screw Attack blocks) or the Giant Bat (flight, Zazabi's reward). A room edit (0/14's passage opened) or
   moving Skeleton Blaze before Arachnus would open it. In one `arachnus` run the 0/10 Gadora's room killed him while
   he waited for MP (HP 320 to 0); in `r10` he passed it with 320 HP.
2. **The way from the Main Deck to Sectors 1 and 2** (`s1b`, `sector1`, the door graph). Every way without the slide
   is shut: 0/23 to 0/42 is a one-block passage under speed blocks (17-19, 7) (**slide**, or the Black Panther);
   0/7 to 0/47 needs shot blocks in the floor under him (20-21, 10) broken (his swing and spear reach only in front:
   **lane E**) and then speed blocks (Black Panther) and Power Bomb blocks (Mandragora); 0/20 to 0/46 is a yellow
   (level 3) hatch (MARS's security). **Owner: the lead (placement), as 1.** With Skeleton Blaze given (a poke: his
   record's ability soul 1 and switch, abilities | 2) he slides through 0/23 and walks 0/42, 0/40 (elevator), 0/34,
   0/24, 0/28, the elevator to Sector 1 (1/41) and on (13.3.3), or 0/25 and the elevator to Sector 2 (2/29) (13.3.6).
3. **Missile gates cost him minutes.** A Geron has 30 HP (mf `sPrimarySpriteStats`, read; 30 measured); a spear takes
   4-5 (30, 26, 21, 17, 12, 8, 3: VERIFIED, 0/35) for 12 MP; he has 80 MP (6 throws) and gets 1 MP back a second
   (2 MP per 120 frames, measured in 1/3), so the seventh waits about 12 s among the room's enemies. In 1/3 (Geron
   0x43) one run passed it (HP 183 left), another died waiting. **Owner: lane E (the balance piece: spear damage
   against Gerons, MP).**
4. **Sector 1 beyond the Gerons** (`s1c`, `s1d`). In `s1c` (walked on from 1/3) the east hatch of the first
   stabilizer's room 1/4 stayed shut through 400 frames of walking into it swinging; he swung at its parasite (0x2B,
   21 HP, weak to the charge beam, missiles, power bombs, screw: mf, read) for six rounds without taking a point (his
   swing counts as the plain beam) and died to the room's enemies. In `s1d` (a room load into 1/4 by its west door 11,
   past the 1/3 Geron) the same hatch opened at once and he walked 1/5, 1/6, 1/33 and 1/14 (HP 263, MP 34). Why it
   stayed shut in `s1c` was not found (ASSUMED: the parasite's lock while he fought in the room). Then **1/14: a gate**
   (sprite 0x16, Fusion's `PSPRITE_GATE`, block 9, its wall clip 0x800F) shut across the corridor to 1/9 and the
   Charge Core-X's room 1/40; 160 frames of swings walking into it and three spears from the east side leave it shut
   (VERIFIED, `build/soma-pickups/walk/gate.png`); its switch is the device on the gate's west top (INFERRED from the
   picture: struck from the other side or from above). The other way to 1/40 (1/33 to 1/38) is below 1/33's solid
   floor (rows 23-24) and not reachable from its top (VERIFIED, the room's reachable blocks). **Owner: lane E** (what
   his attacks do to Fusion's gate switches) **or the route** (the gate's other side); the Charge Core-X was not
   reached by keys. 1/40 itself is lane B's (reached there by pokes, `m8-soma-bosses.md` 7).
5. **Sector 2's 2/0: a shot block at his feet** (5-6, 32: clip 0x53, a reforming shot block, on the floor row he stands
   on, the way down beside it). Neither his swing, nor a crouched swing, nor the spear breaks it, from 1, 2 or 2.5
   blocks (VERIFIED, a probe with him put there). A shot block in a wall at his body's height breaks with one swing
   (0/35: four blocks at once, VERIFIED). **Owner: lane E** (an attack that reaches a block at his feet: a crouched
   swing's box, or Buer's wheel, which reaches 8 px below his feet but is Buer's, the Sector 2 data room's soul) or a
   room edit.
6. **Enemies at level 1.** Crossing 2/3 (put past 5 by a room load) took him from 320 to 4 HP (its 0x5A enemies; a run
   without Malphas died there); 1/3 and 1/4 took 100-140 HP each run. **Owner: lane E (the balance piece: what
   station enemies do to him, his levels).**
7. **2/31 to the Sector 2 data room**: from the door he arrives by (16, lower right) the room's upper part, where the
   data room's door 17 is, is 10 rows up with no ledge in the clipdata (rows 9-12 a shaft from the lower hall).
   **Owner: the lead (placement) or a room edit**: the Giant Bat (flight) is Zazabi's, after this room. Moving
   platforms or other sprites there were not looked at (ASSUMED none).
8. **Zazabi (2/18)** (`zaz`: a room load into 2/23 through its door 53 from 2/0, past 5): he died in 2/23 within 1,450
   frames (HP 320 to 0, the room's enemies; level 1, Malphas held). Not reached by keys; 6 owns it first.

Not blocks: the navigation pads (walked over), the Main Deck elevator, the area elevators (ridden DOWN), hatches of
blue and grey (swung open), crumble blocks, the wall ladder in 0/35, the missile hatch in 0/13 (2 spears).

### 13.4 The check `soma-walk`

`tools/emu_checks/soma_walk.py`: the playtest image's options (as `soma-quarantine-bay`), one tracer session, about
40 s: the journey, then the walker from the ship through the 25 goals of 13.2 with keys only; every room entered in
order, the Quarantine Bay's box "Malphas" / "Ability soul" with the double jump in his abilities after it, the data
pad's major location 0 with the box "Slime" / "Red soul". PASS (VERIFIED, 35 s of session). **Mutation**
`SOMA_WALK_MUTATE=room` (`SOMA_MUT_PK_ROOM`: the Quarantine Bay with no tank): FAIL, the walk stops at goal 9 of 25
(he stands on the spot, no box, abilities 1; VERIFIED).

### 13.5 RAM, patch sites, tiles

None taken: no source in `src/` changed; the walker only reads (and, in the spike's legs, writes the pokes named
above). New files: `tools/emu_checks/soma_walker.py` (a helper, no CHECKS), `tools/emu_checks/soma_walk.py`,
`tools/spikes/soma-pickups/walk.py`. Image SHA-1s unchanged.

### 13.6 For the lead: the decision that opens the slice

Skeleton Blaze (the slide) opens 1 and 2 and half of the way to Arachnus; it now sits at Arachnus, behind itself.
Options (the lead's): swap it with the data room's Slime (Slime's missile blocks are not on the way measured here;
INFERRED), or put it in a Main Deck tank spot he reaches (13.2's rooms), or edit 0/14's and 0/23's passages open.
Then lane E's 3-6 decide how far Sector 1 and 2 go; 7 asks for flight or an edit before Zazabi.

## 14. P5 (round 3): Grave Keeper in the last canister

**Replaced (2026-11-18, section 18):** the lead answered that Grave Keeper is no pickup: a new Soma owns it from New,
and it leaves the last canister. The first canister keeps this section's contents.

The lead's note of 2026-11-18: "Gravekeeper was in the first bundle of souls when we're already starting with
backdash". The directives' **Reading** (`00-lead-directives.md`, the last entry): Grave Keeper (the back-dash's ability
soul) moves to the last canister and the first canister takes the next soul in the order, no other row moving.

### 14.1 Measured first

- **A new Soma of this mode does not own Grave Keeper's soul**: the back-dash is the mode's grant (`m8-soma-mode.md`
  3.1, "Free back dash"), not his record's. His record's Grave Keeper nibble (+0x136, low) and switch (+0x13A, bit 0)
  were 0 when the last canister was taken and 1 after (VERIFIED, `soma-pickups-playtest`, the record's diff). So the
  first canister gave him nothing he could use early (round 1's slice: "ability Grave Keeper ON" after room 35).
- **The deal**: the canisters (24 tank spots and the Sector 4 data room's) share the souls in one order, four or five
  each (section 2). Grave Keeper, ability soul 0, is first in that order, so it was in the first canister, Main Deck room
  35 (VERIFIED, `tools/soma_pickups.py placement`, read).

### 14.2 Built

`tools/soma_pickups.py` `grave_keeper_to_last` (after the lead's two moves in `placement()`): Grave Keeper leaves its
canister for the last one in the deal's order (Sector 5 room 50); the canister it left takes the first soul of the next
canister, which takes the first of the one after, and so on until a canister of five souls gives one up and keeps four.
**Reading** (mine, of "no other row moving"): no row that is not on that way moves, and no canister falls below four
souls (the approved rule "four or five a canister"); taken literally, the first canister taking the next soul moves
the row it comes from, so the way stops at the first canister that can spare one. `placement(grave_keeper_last=False)`
gives the table as before (the check's mutation). The seed regenerated (`gen`), `check` passes: 123 spots, 119 souls
each given once (VERIFIED). Four rows changed (VERIFIED, the seeds compared row by row):

| # | Where | Before | Now |
|---|---|---|---|
| 40 | Main Deck, room 35 | Grave Keeper, Bat, Skeleton, Merman | Bat, Skeleton, Merman, Zombie Officer |
| 43 | Main Deck, room 47 | Zombie Officer, Axe Armor, Iron Golem, Skull Archer | Axe Armor, Iron Golem, Skull Archer, Killer Fish |
| 47 | Main Deck, room 69 | Killer Fish, Dead Warrior, Blue Crow, Peeping Eye, Zombie Soldier | Dead Warrior, Blue Crow, Peeping Eye, Zombie Soldier |
| 122 | Sector 5, room 50 | Death, Kyoma Demon, Gremlin, Chronomage | Death, Kyoma Demon, Gremlin, Chronomage, Grave Keeper |

Canisters now: 19 of four souls, 6 of five (VERIFIED, counted in the seed). Room 69's canister, which section 12.3's
"+1" was measured on, holds four souls now; the box's count is checked on room 50's instead (14.3). For lane O: the
survey's first canister is Bat, Skeleton, Merman, Zombie Officer; Killer Fish is in the second.

### 14.3 Checked

`soma-pickups-playtest` (lane P's): its canister step took room 69's five; it now takes two (VERIFIED, run and passed):
- **first**: Main Deck room 35 (door 78), his position written into block (14, 65): the box "Bat, Skeleton, Merman" /
  "Zombie Officer"; his record changed in exactly those four souls' nibbles (+0xC0 01 to 11, +0xC1 00 to 11, +0x113 00
  to 01); Grave Keeper's nibble and switch unchanged.
- **canister**: Sector 5 room 50 (door 115), block (13, 8): the box "Death, Kyoma Demon" / "Gremlin, Chronomage +1"
  (Grave Keeper the one counted); his record changed in the five souls' bytes, Grave Keeper's nibble (+0x136 00 to 01)
  and its switch (+0x13A 00 to 01) among them.
- The box is now judged by the names it lists in the seed's order and the count of the rest (`box_names`), not by a
  fixed split into two names a line.
- **Mutation `gk`** (`SOMA_PLAYTEST_MUTATE=gk`: the image built with `placement(grave_keeper_last=False)`): FAIL on both
  steps: the first canister's box "Grave Keeper, Bat" / "Skeleton, Merman" and Grave Keeper's bytes in his record; the
  last canister's box without the "+1" (VERIFIED, run). `four` still fails (on the last canister's box); `major` and
  `samus` are unchanged steps (not re-run).
- Unit tests (`tools/tests/test_soma_pickups.py`, five, no ROMs): the rule on a synthetic table, the case with Grave
  Keeper absent, the failure with no canister of five; and two for section 15.

## 15. P6 (round 3): Aria's pictures at the station's item spots

The lead's note of 2026-11-18: "Are we able to have item sprites for the pickups?" The brief: while Soma is the hero
the station's item spots show Aria's own sprite for what the seed puts there, Aria's item icons for weapons, armour,
accessories and items and a soul canister's own picture, in place of Fusion's tank graphic; Samus sees Fusion's tanks;
Fusion's tank logic kept.

### 15.1 Measured first

**How Fusion draws a tank** (VERIFIED, read in `ref/mf` `bg_clip.c` and `room.c` and MARS's `tank-majors.s` and
`item-check.s`, and disassembled in the bare MARS base):
- A tank is a block of the room: its clipdata value (the touch, the reveal, the collected flag) and a BG1 metatile of
  2 x 2 tiles. A room has up to three tank slots; slot k's tiles are BG tiles 0x50 + 4k to 0x53 + 4k, VRAM
  0x06004A00 + 0x80 k, in the order top left, top right, bottom left, bottom right; its metatiles are 0x40-0x4F in BG
  row 0 (Fusion's common row; read from the tilesets' metatile tables).
- MARS fills those tiles: `RemoveCollectedTanks` (MARS address 0x0806CE40) calls `LoadTankGfx` for each uncollected
  minor location of the room, which records the location's index and upgrade sprite in `RoomTanks` (IWRAM 0x030053DC,
  4 bytes a slot) and copies its first frame; `UpdateTankAnimation` (MARS address 0x08069A98, at vanilla's
  `AnimatedGraphicsUpdateTanks`) copies each slot's next frame every 5 frames by DMA3 from `@TankTiles` (0x08104DCC,
  512 bytes an upgrade sprite, four frames). `LoadTankGfx` writes its first frame to slot 0's tiles whatever the slot
  (its destination adds the sprite shifted right 7: read), so the animation step is what puts a slot right (INFERRED).
- MARS's second item palette: for an upgrade sprite whose `TankPalettes` byte is 1, `LoadTankGfx` switches the visible
  tank's BG1 block to metatile 0x53 + k and `RevealTank` reveals a hidden one as that metatile; 0x53-0x55 name the
  same tiles in the tileset's spare row (13, 14 or 15 by tileset), which MARS's base patch fills with its
  `AltTankPal`. Every tileset of a room holding a seed tank spot has them (VERIFIED, by the build: `alt_rows`, on the
  bare and the seeded MARS base).
- Mapping Aria's icon colours into a tank's own row 0 would cost up to 17.4 (mean 7.4) in 5-bit RGB units (VERIFIED,
  computed): not taken.

**How Aria draws its room pickups** (VERIFIED, `tools/spikes/soma-pickups/aria_icons.py`: Soma, Aria's own hero, on a
cold-boot arrival into the castle on the bare MARS base image, Aria's room request into 00-05 and 01-06; OAM, OBJ
palette and VRAM read; cvaos `sub_08044054`, `sub_0801232C`, `sub_08044980`, `sub_08032B14` read):
- An item, weapon or armour pickup is one 16 x 16 OBJ entry from Aria's icon cache (tile 0x1C0 in both rooms) in **OBJ
  row 6**. Its record (consumables 0x08505B3C + 16 n, weapons 0x08505D3C + 28 n, armour 0x085063B0 + 20 n) names the
  icon at +2 and the row at +3: **every one of the 136 records names row 6**. The icons are cut from three uncompressed
  sheets (0x081C5E00, 0x081C7E04, 0x081C9E08; a 4-byte head, 16 tiles a row): icon n's top two tiles at
  `((q >> 3) << 10) + ((q & 7) << 6)`, its bottom two 0x200 further, q = (n - 1) & 63 (sub_0801232C). Row 6's sixteen
  colours, as the castle holds them, are at 0x08209A40 in the ROM. The sheets rendered with row 6 show every icon
  (`build/soma-pickups/aria-icons/sheet.png`).
- A soul canister is two entities: its body, an 8 x 32 OBJ column drawn twice (the left half flipped) in **OBJ row 8**,
  and its soul, a 16 x 16 cell in front of it in the row its kind names (`sUnk_080E1CD0`: red 7, blue 6, yellow 8,
  ability 9; 00-05's is an ability canister, row 9); and three 8 x 8 sparkles. Both are cells of Aria's common sheet,
  uncompressed at 0x081C15F8, 16 tiles a row (the body column at row 8, column 9; the soul at rows 5-6, columns 9-10:
  found in the ROM by the VRAM tiles' bytes). The soul sways 2 px to either side of the body's middle, one row down:
  offsets (-2, 1) and (2, 1) only, over 64 frames (VERIFIED, the check). The glass is drawn see-through in the castle
  (seen; Aria's blending, not reproduced). A canister is 16 x 32: two of the station's blocks.

**The spare row is free in those rooms** (VERIFIED, `tools/spikes/soma-pickups/alt_row.py`: every layer of the 88
rooms with a seed tank spot on the bare base decoded as the room load reads them, run-length metatile maps and LZ77
tilemaps): in 86 rooms nothing but 0x53-0x55 names it; in two (4/23 and 5/50, tilesets 0x2F and 0x43, spare row 14)
BG0's LZ77 tilemap names it in 960 cells, all of tile 0x3FF, the blank tile Fusion zeroes at each room load
(`RoomLoadTileset` fills VRAM 0xFFE0; INFERRED blank, BG0's character base not read). Fusion's animated palettes
write row 15 only (`AnimatedPaletteUpdate`, read); no tileset whose spare row is 15 has one (VERIFIED, the scan).

**The pause screen** (VERIFIED, `tools/spikes/soma-pickups/pause.py`, Main Deck room 73): closing it reloads the tank
tiles and the room's palette; the screen is black 3 and 6 frames after START, the picture's tiles are back at frame 10
(the next animation step), the spare row holds row 6 in Fusion's `gBackgroundPalette2` from frame 10 and in the
palette RAM from frame 18, when the fade-in ends. Frames 7-9, the fade-in's first, show the reloaded tiles (not looked
at as pictures).

### 15.2 Built

`src/soma/pickups.c` (`soma_pk_room_pictures`, `soma_pk_anim`), patch `soma-pk-anim`, the existing `soma-pk-room` site
now also calling `soma_pk_room_pictures` after MARS's function, the generator's pictures (`tools/soma_pickups.py`:
`picture`, `canister_pictures`, `alt_rows`; generated `soma_pk_pic`, `soma_pk_canisters`).

- **What each spot shows** (the generator, `soma_pk_pic`, one byte by MARS minor-location index): a spot of one item,
  weapon, armour or accessory shows Aria's icon (its record's +2); a spot of souls (the 24 canisters and the Quarantine
  Bay's Malphas) shows a canister in its first soul's kind's colours; MARS's two metroid spots and the unnamed entry 19
  show MARS's own (no tank there or no seed row). In the playtest image: 76 icons, 25 canisters, 3 none (VERIFIED, the
  build's `combined.json` `soma_pickups.pictures`); the same on `mars-demo` (VERIFIED, generated).
- **The canister picture** (the generator, at build time from the user's ROM; build output only): its upper 16 rows
  (one block), the body's column and its flipped copy with the soul in front, one row down, at the middle of its sway;
  every colour mapped to the nearest of Aria's row 6, so one row serves every picture of a room. Largest errors over the
  colours used (5-bit RGB units): the body 8.2 (mean 4.4); the soul red 7.0 (3.8), blue 0 (its row is row 6), yellow
  8.2 (5.3), ability 8.7 (5.3) (VERIFIED, computed by the build). **Reading:** a canister of several kinds shows its
  first soul's; the lower half (the stem and base) is not shown: a spot is one block, and the block above is a wall at 9
  of the 25 soul spots (VERIFIED, read from the rooms).
- **At the room's load** (`soma_pk_room_pictures`, after MARS's `RemoveCollectedTanks` returns), only while Soma is
  the hero with a valid record: for each slot whose location the seed gives a picture, the slot is marked his, its
  `RoomTanks` sprite set to 1 (MARS's security level 0, `TankPalettes` 1, so `RevealTank` reveals a hidden one as the
  spare-row metatile), a visible tank's BG1 block (0x40-0x4F, `LoadTankGfx`'s own test) set to 0x53 + k, and the
  picture copied into the slot's tiles; then Aria's row 6 (from the image's Aria half) is written into the spare row of
  the palette RAM and of `gBackgroundPalette2`. Samus the hero: nothing (MARS's tanks).
- **Each animation step** (`soma-pk-anim` at MARS address 0x08069AD8 in `UpdateTankAnimation`'s loop, where the copy's
  destination is set): a slot of his is drawn by `soma_pk_anim` (the picture again, the row again: into the palette RAM
  in play, `SubGameMode1` 2, else into `gBackgroundPalette2`, as `AnimatedPaletteUpdate` does) and MARS's copy is
  skipped; any other slot gets MARS's copy as before. So a reload of the tiles or the palette (the pause screen) is
  mended within one step.
- **Fusion's tank logic is unchanged**: the clipdata, the touch, MARS's message and collected flag, `RevealTank`, the
  removal at the next load. The icons' tiles are read from Aria's own sheets in the image at run time; only the four
  canister pictures (512 bytes) are made at build time.
- `make demo` unchanged: 503dd7db1ce78cf2be08144466ba2aadd1192b55 at the branch point and with this piece (VERIFIED,
  both built). `make samus-mode`: f9b6fa68ed4acaffe14a4f4c6e570c50129c811f at the branch point,
  4a9b9e907b165c486212a8867ef442eca5a36685 with P5 and P6 (VERIFIED, built); `BASE=mars make demo-mars` (no
  `--soma-pickups`): f96b346049938e76aafe14c7e99c25eb5cf57ace.

### 15.3 The check `soma-pickup-pictures`

`tools/emu_checks/soma_pickup_pictures.py`: the hero image with `--soma-pickups` (bare MARS base, hero units,
hero-probe, as `soma-pickups` builds it); two tracer sessions, about 50 s. VERIFIED, run and passed:
- **S, Soma.** In the castle, Aria's own hero: 00-05's canister drawn by Aria for 64 frames (body halves in row 8, the
  soul in row 9, offsets (-2, 1) and (2, 1)); Aria's own icon cell 0 equals its sheet's icon cut as `sub_0801232C`
  cuts it. Then the probe's hand-over to the station and Fusion's room load into:
  - Sector 2 room 54 (door 132): two slots, 0 the Tasty Meat (item) and 1 the Sherman Ring (armour): each slot's tiles
    are Aria's icon of the seed's thing (its id from Aria's record in the image), the BG1 blocks 0x53 and 0x54, the
    spare row 15 holds Aria's row 6 exactly as the castle held it, and the screen (Soma put two blocks beside each, the
    camera still for 10 frames) shows every pixel of each icon in Aria's colour (126 and 94 pixels judged, 0 wrong).
    After 90 frames the tiles are the same and the unit drew the slots 36 times.
  - Main Deck room 73 (door 170): the canister of Ghost, Witch, Succubus, Siren (red): the red canister picture, BG1
    0x53, 156 pixels on the screen, 0 wrong.
  - Main Deck room 71 (door 167, the Quarantine Bay): Malphas's ability canister against Aria's own in 00-05 with its
    soul at the middle of its sway: the same shape (no pixel transparent in one and not the other), every colour
    within 8.66 of Aria's (the build's largest, 8.7); 156 pixels on the screen, 0 wrong.
  - Main Deck room 45 (door 102): the hidden tank, revealed by his spear in a jump (`soma-pickups-playtest`'s
    `hidden_step`): its slot's sprite 1, its BG1 block then 0x53, its tiles the Short Sword's icon; then taken as
    before.
  - Lane P's round-3 RAM past `struct Px` (0x03006670-0x0300669F, a canary written at the arrival) unchanged.
- **M, Samus** (New as SAMUS, the station), Sector 2 room 54: the unit's slots 0; both slots' tiles a frame of MARS's
  own sprite (25 and 26: the Energy and Power Bomb Tanks, from `@TankTiles` read in the image), BG1 0x48 and 0x49
  (MARS's tank metatiles), the spare row the tileset's own palette.
- **Mutation `pic`** (`SOMA_PICTURES_MUTATE=pic`, `SOMA_MUT_PK_PIC`: no picture set up, MARS's tanks for him as before
  this piece): FAIL, 19 problems (no slot his, the tiles MARS's, BG1 0x48/0x49 and 0x46, the spare row MARS's, the
  screen pixels, the unit's draws 0) (VERIFIED, run).
- Pictures looked at: `build/test/soma-pickup-pictures/S-2-54-slot1.png` (the Sherman Ring in its room),
  `S-qb.png` (the canister on the Quarantine Bay's floor beside a Hornoad).

### 15.4 RAM, patch sites, tiles, palette rows

- **RAM:** lane P's round-3 reserve (`m8-orchestration.md` 9), `struct Px` at IWRAM 0x03006660-0x0300666B: +0 the
  slots that are his, +1 their picture codes (3), +4 the spare row, +5 rooms set up, +6 metatiles switched, +7 slots
  skipped (a tileset without the alternate metatiles: none expected), +8 draws (u16), +0xA row writes (u16).
  0x0300666C-0x0300669F unused (the check's canary covers 0x03006670-0x0300669F). Nothing else in `src/` names
  0x03006600-0x030067FF (VERIFIED, grep).
- **Patch sites:** MARS address 0x08069AD8, 8 bytes, `soma-pk-anim` (Soma unit, r1, `SOMA_PICKUPS`, MARS bases, one
  guard for both: VERIFIED by `make guards`). The `soma-pk-room` site (0x0806CE40) is unchanged; its entry now calls
  MARS's function as a subroutine and then `soma_pk_room_pictures`.
- **Symbols** (`symbols.txt`, lane P's round-3 block): `soma_pk_anim_resume` 0x08069AE0 and `soma_pk_anim_skip`
  0x08069AE6 (`base=mars`); Aria's `soma_pk_aria_icons0`-`2` and `soma_pk_aria_row6`.
- **BG tiles and rows** (Fusion, only in a room where a spot shows his picture, only while he is the hero): MARS's own
  tank tiles 0x50-0x5B of the slots that are his, and the tileset's spare BG row (13, 14 or 15), which MARS's own
  second item palette uses. No OBJ tiles, no OBJ palette row, no EWRAM.

### 15.5 Not done, and for the lead

- **A canister in one block**: its upper half. The whole canister (two blocks, the stem and base too), its glass seen
  through, its sparkles, and breaking it as Aria does with the souls flying into him are P7's (`m8-orchestration.md`
  10).
- The hero changing in place in a room (not possible today: a return to Samus is a fresh start of Fusion,
  `m3-heroes.md` 6) would keep his pictures until the room is loaded again (INFERRED from the code).
- Not run: the `mars-demo` base with Soma (the same code and data; the generated pictures are the same: VERIFIED by
  generation only), a tank in water or in the dark rooms (the spare row is not dimmed differently from the room;
  ASSUMED), every one of the 101 spots on the screen (four rooms looked at).
- The suite at this commit: 15.6.

### 15.6 Measured state at the commit

- The whole suite in the lane's worktree, `EMU_SLOTS=3`, three jobs: `make test-unit` 192 unit tests OK (187 and the
  five of `test_soma_pickups.py`), `make combined`, then all 216 emulator checks (the 215 before and
  `soma-pickup-pictures`) in four runs of 54 with `tools/test_emu.py --jobs 3`, each run's images removed before the
  next because the disk stood at 97-100 % full with five lanes' suites: 216 PASS, none failed or skipped (VERIFIED,
  run before the commit). The lane's first suite, before any change, failed on a full disk and proves nothing.
- Mutations run one at a time: `soma-pickup-pictures` `pic`, `soma-pickups-playtest` `gk` and `four`: each FAIL
  (VERIFIED).

## 16. P7 (round 3): a canister broken as Aria's, its souls flying into him

The lead's note of 2026-11-18: "Are you able to have soul drops resemble breakable canisters as in Aria? with the soul
flying out and then flying into Soma?" The directives' **Reading** (`00-lead-directives.md`, the last entry): "soul
drops" are the canisters he takes on the station; each is broken as Aria's soul canisters are and each soul in it flies
out and then into him, as Aria shows a soul taken. The brief: the record takes the souls as now; the box as now.

### 16.1 Measured first: Aria's canister, broken by Aria's own Soma

Spike `tools/spikes/soma-pickups/canister_break.py` (the `make demo-mars` image with the hero units; New as SOMA,
Aria's room request into 00-05, Soma walked to its soul canister swinging until it broke; then 300 frames of Aria's
pickup pool, the player, every OAM entry, Aria's music players' song ids; `NEW=1` clears the soul's owned nibble first;
`build/soma-pickups/canister-break/`), and cvaos read (`sub_08044840`, `sub_0804459C`, `sub_080446D4`, `sub_080441F8`,
`sub_0806D5C0`, `sub_0806E524`, `sub_08045B44`, `sub_080450C8`, `sub_08045164`, `sub_08045654`, `sub_0802D408`,
`sub_080009E4`). VERIFIED unless tagged:

- **The break** (`sub_08044840`, the hit seen in its state 0): its state goes to 1, it is hidden on that frame (+0x58
  bit 5; not drawn from the next), Aria's song 0xA2 starts (music player 3), and its soul entity is made at its foot.
  On the 9 odd frames 1 to 17 after the break (its counter 16 down to 0, a puff when even) a puff (`sub_0806D5C0`:
  within 4 px across and 4 px up or down of a point 24 px above its foot; flipped across at random) that rises half a
  pixel a frame and is gone when its animation ends: measured, 9 puffs on frames 1, 3, ..., 17, within 3.7 px across
  and 22.3 to 27.2 px above the foot.
- **Aria's common frame set** (vanilla 0x0820ED60, read as the entities read it): a header of u16 frames (126), u16
  animations (23), a pointer to the frames (16 bytes each: +5 the parts, +0xC a pointer to 12-byte parts: s8 x, s8 y,
  two bytes, the cell's x and y in the sheet in pixels, w, h, two bytes, flips (bit 1 across, bit 0 up and down), one
  byte), a pointer, a pointer to the animations ({u16 count, u16 flags}, then {u8 frame, u8 frames shown, u16}). Its
  sheet is Aria's common sheet (0x081C15F4: a 4-byte header, then 16 tiles a row; the same one P6 and lane E's flames
  read). The puff is its animation 0 (frames 12-16, 3+4+6+4+3 frames: cells (0,12), (1,12), (0,13), (1,13), (6,5),
  8 x 8, Aria's OBJ row 7); the flying soul animation 6 (23 entries, 128 frames: frames 41-44 spin by flips (a 16 x 16
  ring at cell (2,6) and an 8 x 8 core at (1,7)), slowing; then 45-48, two more cells), in the row of its kind (red 7,
  blue 6, yellow 8, ability 9); the burst animation 12 (frames 57-62, 17 frames: cells (4,10), (4,11) and a 16 x 16 at
  (5,10), four mirrored quarters of a growing ring), row 6. The sparkle is particle kind 8 of the table at
  0x085251A8 (its +4 an animation: frames 0x49, 0x36, 0x35, 0x34 for 2, 4, 4, 2 frames: cells (3,5), (2,5), (1,5),
  (0,5)), in its soul's row. Every cell uses only colours 1, 8, 9, 10 and 15 of its row (computed from the sheet).
  Aria's OBJ rows 6, 7, 8 and 9 as the castle holds them are at 0x08209A40, 0x08209A60, 0x08209A80 and 0x08209AC0
  (found by their colours; row 9 lies 0x80 on).
- **The soul** (`sub_0804459C`, `sub_080446D4`): it leaves heading away from him (`ArcTan2`, the BIOS's, to 8 px plus
  up to 127/16 px more above his feet, plus 0x8000) at 3 px a frame; every frame it turns toward 16 px above his feet by
  a step (`sub_0802D408`) that grows 0x2A a frame up to 0x4000, its speed grows 0x1800 a frame up to 8 px, its
  velocity is Aria's sine of the angle (`sub_080009E4`, the quarter table `sSineTable`) times the speed; on every
  second frame it leaves a sparkle within 16 px of it, its speed minus a quarter of the soul's and its acceleration a
  sixty-fourth of it. Measured frame by frame: speed 3.09375, 3.1875, ... (0x1800 a frame) and turn step 42, 84, ...
  from the break frame; with Soma 41 px away it looped out to 263, 22 (off the screen) and was taken 55 frames after
  the break.
- **The taking** (`sub_080441F8`): for a soul new to him (`NEW=1`) song 0xBE on the frame it is taken and 0xBC on the
  next (player 2); Aria then stops the game for its window (00-05's ability soul: "Grave Keeper", "Backdash by
  pressing L") while `sub_08045654` draws converging sparkles (`sub_08045350`) for 48 frames; after at least 64 frames
  and A or B, the burst at him (`sub_08045164`, 16 px above his feet, following him) with song 0xBF. For a soul he had
  (the demo image's Soma owns every soul): only the burst and 0xBF, on the frame it is taken.
- Not measured: whether Aria lets him move while the soul flies (a `MOVE=LEFT` run was not made). ASSUMED he may; the
  soul homes on him either way.

### 16.2 Measured first: what the station leaves for it

- **Fusion's sprite slot 7** (OBJ tiles 0x3C0-0x3FF, OBJ row 15): `SpriteLoadSpriteset` (mf `sprite.c`, read) puts the
  unused debug sprite there in every room; the area banner and the escape's digits are its only other users (read).
  **Slot 6** (0x380-0x3BF, row 14) is a room's sprite's only in sets that give it one (MARS's tank-majors.s names those
  sets). **MARS's box** (mf `MessageBanner`, read; spawned at the touch for a tank) loads its graphics into slots 6 and 7
  and its palette into rows 14 and 15 (`sMessageBannerGfx` 4 KiB, `sMessageBannerPal` 32 colours) in its pose 1, nine
  frames from its first update, unless the room's set holds it.
- Spike `tools/spikes/soma-pickups/obj_free.py` (the hero image; the 25 rooms with a canister spot loaded as Soma, 90
  frames each, every OAM entry): no entry used OBJ rows 1, 2, 4, 5, 7, 13, 14 or 15, nor a tile of 0x380-0x3FF, in the
  15 rooms where the room's sprites showed; in the 10 rooms of Sectors 4-6 only his own entries showed (not looked
  into). His HUD uses rows 3 and 6 (minimap); OAM is Fusion's 2D mapping.
- **The frame budget**: the first build did all the preparation at the touch: Fusion's frame counter (mf
  `gFrameCounter8Bit`) stood still for one or two frames (a late frame). MARS's own box also runs late once it loads
  its graphics (measured with the `nobreak` mutation: frames 13 and 15 after the touch in Sector 5 room 50).

### 16.3 Built

`src/soma/pickups.c` (P7: `struct Cb`, `cb_room`, `cb_start`, `cb_prep`, `cb_step`, `soma_pk_draw`), hooks marked for
lane P in `src/soma/soma_gfx.c` (`sa_hero_draw` calls `soma_pk_draw` before his own entries) and `src/soma/sound.c`
(`soma_snd_id`, one of Aria's songs as his own are played), both under `SOMA_PICKUPS`; `symbols.txt` (lane P7's block:
`soma_pk_aria_common`, `soma_pk_aria_frames`, `soma_pk_aria_particles`; lane W's `sa_aria_sine` used).

- **When:** a tank spot whose picture (P6) is a canister, taken while Soma is the hero (`soma_pk_obtain`): the souls go
  into his record at the touch as before (the box's text too). Spots that give souls through MARS's majors (data rooms,
  Core-X) are not canisters and are unchanged; Samus's tanks are MARS's.
- **The station's sequence** (`cb_step`, once a frame from his draw): the break (P6's picture blanked, song 0xA2), the
  puffs on the odd frames 1-17 at the spot block's middle (the picture's soul; 24 px above the canister's foot when the
  block is its upper half), the souls leaving from the block's foot SOUL_GAP (8) frames apart, each on Aria's rule as
  16.1 has it (the unit's own copy of Aria's generator rule for the random parts), heading first away from where
  Aria's Soma stood when he broke it: HIT_REACH (40 px, the one measurement) behind him along his facing, because on
  the station he stands at the canister when he takes it; its sparkles; at each soul's taking (its 16 x 16 inside his
  12 x 28 box, once it has been out of it) Aria's burst at him, with 0xBE then 0xBC for a soul new to him or 0xBF for
  one he had. Then MARS's box: held from its first update (pose 1 before it loads its graphics, or pose 2 before it pops
  up) in a pose MessageBanner has no case for, unseen, until the last particle is gone, then given its pose back: it
  loads, pops up with the jingle and his text, waits and closes as before. Fusion's `PreventMovementTimer` is kept at
  30 or more meanwhile, so he stands still as he does for the box.
- **Drawn from Aria's data in the image at run time** (no picture made at build time): the animations and frames of
  16.1, the sheet's cells copied into the free slots' tiles with their colour indices remapped, Aria's rows' colours
  in rows 15 and 14. Rows: Aria's 6 and 7 (blue, red, the puffs, the burst) in row 15, 8 and 9 (yellow, ability) in
  row 14; only the colours the cells use, each once; exact while a row has room (both canisters run need 15 and 20,
  exact). When the room's set gives slot 6 a sprite: slot 7 and row 15 alone, the colours past 15 put on the nearest
  (`Cb.maxErr2`), cells that do not fit not drawn (`Cb.failed`; a canister of four kinds needs 71 tiles). When the set
  gives slot 7 a sprite (not expected): no sequence, the box as before P7.
- **No late frame:** the animations, frames, cells and colours are made at the room's load (`cb_room`, from
  `soma_pk_room_pictures`, while the screen is dark) for the kinds of the room's canisters; after the touch the cells'
  tiles are put 8 a frame (`cb_prep`), so the break comes 4 to 6 frames after the touch; whatever the load did not make
  (a canister of other kinds, slot 6 taken) is made then, two new frames a frame.
- Design values (for the lead): SOUL_GAP 8 frames, HIT_REACH 40 px, the souls from the block's foot and the puffs at
  its middle, the take box, a soul counted taken after 900 frames.
- **Readings**: MARS's box stands for Aria's window, so the new soul's pause and converging sparkles are not drawn and
  its burst comes at once (Aria's after the window); the souls of one canister leave one after another (Aria's canister
  holds one).

### 16.4 The check `soma-canister-break`

`tools/emu_checks/soma_canister_break.py`: the hero image with `--soma-pickups` (as `soma-pickup-pictures`); one tracer
session, about 20 s. VERIFIED, run and passed:
- **A, the castle (Aria's own, the yardstick):** 00-05's canister (an ability soul, made new to him) broken by his
  swings: 9 puffs on frames 1-17 within 4 px across of its foot's x and 24 +- 5 px above it; the soul's speed and turn
  step on each of its frames (55 of them); 0xA2 playing at the break, 0xBE then 0xBC at the taking; its ring cell as
  drawn (OAM entry at its place, VRAM) and Aria's rows 6-9 (read before the break: the window dims them).
- **S, the station:** the probe's hand-over, Fusion's room load, Soma beside the spot until the camera stands still,
  then onto it. Main Deck room 73 (Ghost, Witch, Succubus, Siren: red, blue, yellow, red): the picture there until the
  break and blank from it; 0xA2 started through Fusion's track group 4 at the break (its header Aria's); puffs on the
  same frames as A's, the first within 4 px of the block's middle, rising half a pixel a frame; the souls leaving at
  0, 8, 16, 24; each soul's speed and turn step on its first 30 frames equal to A's; all four taken inside his box,
  four bursts; 0xBE then 0xBC through group 3 at each taking; sparkles drawn while souls fly on the screen; the box
  held unseen (pose 0x3F, status not drawn) on every frame of the sequence, released, then shown (pose 0x18, drawn)
  with "Ghost, Witch, Succubus" / "Siren", closed with A; his record changed exactly as Aria's own taking changes it
  (a model of `sub_080441F8` on the record before); no frame of Fusion's late from the touch to the release; rows 14
  and 15 hold, for every index the cells use, exactly A's colours; each kind's ring cell in OBJ VRAM equal pixel for
  pixel to A's in that kind's colours. Sector 5 room 50 (Death, Kyoma Demon, Gremlin, Chronomage, Grave Keeper: four
  kinds): the same, five souls, 20 colours over the two rows, exact; Grave Keeper (ability soul 0, the soul A's
  canister gave him) taken as one he had: 0xBF through group 3. Lane P's EWRAM past `struct Cb`
  (0x0201AE80-0x0201AFFF, a canary) unchanged.
- **Mutation `nobreak`** (`SOMA_BREAK_MUTATE=nobreak`, `SOMA_MUT_PK_BREAK`: no sequence, as before P7): FAIL, 6
  problems (no souls taken by the unit, no break, Fusion's frames late as MARS's box loads at once) (VERIFIED, run).
- **Looked at** against Aria's (the spike's crops of 00-05 beside the check's pictures `S-0-73-f007.png` to
  `S-0-73-f066.png`; `tools/spikes/soma-pickups/break_station.py` writes a canister's frames and the unit's state frame
  by frame, `ROOM=area/room/door/x/y`): the same orange puffs, the same ringed orbs in their kinds' colours trailing
  sparkles, the white ring at him at each taking. The puffs are at his shins (the station's canister is one block
  tall), Aria's at the canister's glass.

### 16.5 RAM, tiles, rows, patch sites

- **EWRAM** 0x0201A000-0x0201AFFF (lane P, P7): `struct Cb` to 0x0201AE5B, the rest the check's canary. Inside the
  12 KiB `port-ram-watch.md` measured never written in Fusion (0x02018000-0x0201AFFF), after lane W's
  0x02018000-0x02019BFF; nothing else in `src/` names 0x0201A000-0x0201AFFF (grep). ASSUMED free on every route, as lane
  W's.
- **IWRAM**: `struct Px` +0x0C (0x0300666C), the broken canisters' slots (lane P's round-3 reserve).
- **OBJ tiles and rows, only from the touch to the box's release:** sprite slot 7 (tiles 0x3C0-0x3FF, row 15) and,
  when the room's set leaves it, slot 6 (0x380-0x3BF, row 14). MARS's box loads its own there after the release.
- **OAM**: up to entry 100, before his own entries (in front of him).
- **Fusion RAM written:** `gPreventMovementTimer` (kept at 30 or more while the box is held), the box sprite's pose.
- **Patch sites:** none new. Hooks: `soma_gfx.c` `sa_hero_draw` and `sound.c` `soma_snd_id` (lane E's files, marked,
  `SOMA_PICKUPS` only). `make demo` unchanged: 503dd7db1ce78cf2be08144466ba2aadd1192b55 (VERIFIED, built).

### 16.6 Not done, and for the lead

- The whole canister (its lower half, its glass seen through, its idle sparkles) is still P6's one block.
- Aria's new-soul pause and converging sparkles; the window is MARS's box.
- Whether Aria lets him move while the soul flies (16.1); on the station he stands, as for the box.
- A canister of four kinds in a room whose set gives slot 6 a sprite (one row, 64 tiles): not run.
- The ability spots that give souls through MARS's majors are not canisters (no break).
- Not run: the `mars-demo` base with Soma; all 25 canisters (two run).

### 16.7 Measured state at the commit

- The whole suite in the lane's worktree, `EMU_SLOTS=3`, three jobs: `make test-unit` 192 unit tests OK, `make
  combined`, then all 217 emulator checks (the 216 before and `soma-canister-break`) in four runs with
  `tools/test_emu.py --jobs 3`, each run's images removed before the next (the disk stood at 99-100 % with five lanes'
  suites): 217 PASS, none failed or skipped (VERIFIED, run before the commit). `soma-pickups-playtest`,
  `soma-quarantine-bay` and `soma-pickup-pictures` (which take or draw canisters) passed with the sequence in place.
- Mutation `soma-canister-break` `nobreak`: FAIL (VERIFIED, run).

## 17. P8 (round 3): the walker climbs by ledges, and the walk on past Arachnus's arena

Round 3, lane P's fourth piece (`m8-orchestration.md` 10). The lead's ledge grab (`00-lead-directives.md`,
2026-11-18; `m8-soma-mode.md` 52) opened Arachnus's arena from above, but only by a scripted climb: the walker of
section 13 could not plan with ledges. This piece teaches it Fusion's rule as `soma.c` has it, so that it plans climbs
by ledges itself, then walks on (Arachnus, Sector 1 and the Charge Core-X, Sector 2's data room, Zazabi) and lists
what stops a new Soma, by owner, as section 13 did. Everything is measured in the playtest image (`make samus-mode` at
4f1f6ce, SHA-1 53e100a29ecf5c341f4ec705e9aa927c4089531c, the same at this commit: no source in `src/` changed).

### 17.1 Measured first

- **The rule, read** (`src/soma/soma.c` `ledge_grab`, `ledge_frame`, `ledge_pull`, `pull_frame`; mf `samus.c` as
  `m8-soma-mode.md` 52 reads it; VERIFIED read): at the end of a frame in the air, not rising, the direction he faces
  held; tested at 4 px steps over the stretch his feet crossed that frame: nothing solid 8 px under his feet nor 40 px
  over them at his middle, solid 28 px over his feet and free 32 px over them 7.75 px in front of his middle. His
  feet are then put 34.75 px under the ledge's top. Hanging: UP pulls up (24 frames, ending crouched on the ledge's
  top) where the block over the ledge and the one over him are free and the one above that is free or he has the
  slide; A with the other direction is his jump away from the wall (the double jump given back); A alone a hop of
  4 px a frame; DOWN lets go. The frame of the key moves nothing (`ladder_frame` returns before his movement).
- **Fusion's hatches on the bare MARS base** (read: `ref/mars-fusion-asm` `security-unlock.s` at MARS 0x0806CBAC; RAM
  read in the image, `gHatchData` 0x03004DEC, 4 bytes a hatch, `gHatchDoorIds` 0x03004E04; VERIFIED): a hatch opens
  when bit `lockType` of MARS's `SamusUpgrades` +0xD (0x0300131D) is set; a new game has 1 there (grey hatches only;
  section 13.1 called it blue: wrong). Blue hatches (lock type 1) wait for MARS's level 1, which the Sector 2 security
  room gives (2/26, MARS major location 3, `locations.json` "LEVEL_1"; its pad is the security pad, sprite 0x1C, at
  (1504, 1344)). Blue on the slice's way: 2/31's door 17 and 2/8's door 19 (the Sector 2 data room's), 2/5's door 58
  and 2/26's door 59 (the security room's lower door; its upper door, 2/5's 60, is grey). 0/38's door 88 is lock type
  5, locked while Arachnus's event runs.
- **His spear against a Geron** (0/35's 0x42, 30 HP; spike probe, the room loaded through its door 79, the double jump
  poked; VERIFIED): from 2, 3 or 4 blocks, standing, every throw lands, 1 or 2 a throw (E7's worth 19 at K 10, the
  remainder carried: 30, 29, 27, 25 ... 11 in ten throws), 11 MP each. The Geron's position reads 127 sub-pixels
  over his feet, so the walker's rule "above his chest: throw in a jump" sent its spears over it: 2 dealt in 19
  throws over 9,000 frames (VERIFIED, leg `p8self` before the fix).
- **The raised one-block mouth at 0/38 (18, 26)** (the pillar's open block on the arena's left way out, a mouth open
  above in `m8-soma-mode.md` 16's terms; the hall's floor is row 30): the mid-air slide (`m8-soma-mode.md` 17) from a
  double jump whose A is held k frames, LEFT held, DOWN+A at the top. k 1, 2, 3: tops 440.25, 436.5, 433.25 px, he
  stops at the pillar; k 4: top 430.0 px (2 px over the mouth's floor), through (VERIFIED twice: the probe and leg
  `mdout`). The window is about 3 px of the jump's top: A held exactly 4 frames (67 ms) on the double jump. INFERRED
  hard for a player's hand; the first raised mouth ever walked into (section 17 of `m8-soma-mode.md` proved the move
  in open air only).

### 17.2 Built: the walker's ledges (`tools/emu_checks/soma_walker.py`)

- **The model.** `grab_at` is the rule above, made inside the flight simulation (`fly`, which replaces `sim`), so a
  flight may end on a ledge. The plan's nodes are the blocks he stands in and the ledges he hangs on (`("h", x, y,
  d)`, the ledge's block, d +1 when it is to his right; `Room.ledges` lists every block the rule can catch).
  From a ledge (`hang_edges`, `hang_ways`): UP's pull-up where the rule allows it; the jump away (A with the other
  direction), the hop (A alone) and DOWN, each a simulated flight from where he hangs, the double jump given back.
  Flights from a floor aim also at ledges near him (`ledges_near`); a flight aimed at a block that ends on a ledge is
  kept as a way to that ledge. Repeated simulations are shared (the same launch, keys and target column give the same
  flight), which made planning faster than before.
- **The keys.** `Walker.node` reads the ledge he hangs on (`struct Ladder` kind 4, his facing, his feet); a flight
  stops on a ledge caught; `pull` presses UP and waits for him to stand; from a ledge the first frame is the key that
  leaves it, then the same steering as from a floor.
- **Also changed:** a slide passage may be up to 9 blocks long (slides chained from the crouch; the arena's floor
  passage is 6); the spear throws the other way (standing or in a jump) after a throw that took nothing; how long it
  keeps at one missile gate is the leg's figure (`patience`, 3,000 frames as before by default); new goals for the
  legs: `fight` (a boss formed, swung at), `shell` (a Core-X's shell, lane B's `kite`), `core` (the freed Core-X
  jumped into, MARS's message closed) and `mouth` (17.1's raised mouth, k from 1 up: asked for, not planned).
- **soma-walk unchanged in what it proves:** PASS, the data pad reached at frame 16,174 (16,909 before: the ledge model
  finds shorter ways), HP 240 (VERIFIED, run).

### 17.3 The check `soma-walk-ledge`

`tools/emu_checks/soma_walk_ledge.py`, the playtest image's options (as `soma-walk`), one tracer session, about 20 s:
the journey, the double jump poked (`soma-walk` proves it is taken by keys), then two rooms walked by the walker
alone, with no scripted key:

| Room | Through | Goal | Walked (VERIFIED, run) |
|---|---|---|---|
| 0/38 Arachnus's | door 88 | arena block (52, 30) | 799 frames: a jump onto (39, 14), the jump away to (35, 11), again to (39, 8), the pull-up, the drop into the pit, a jump onto (49, 11), the pull-up into the gap under the overhang, down the right shaft; 4 grabs, 2 pull-ups |
| 2/31 | door 16 | block (4, 8), at the data room's door | 567 frames: two jumps at (27, 13) missed and planned again, the third caught it, the jump away to (23, 9), the pull-up, on to the door; 2 grabs, 1 pull-up |

It wants each goal reached in that room, a jump onto a ledge, the jumps away and pull-ups named, and Fusion's grab and
pull-up counted in `soma.c` (`struct Ladder` +4, `struct Pull` +9). **Mutations** (VERIFIED, run, both FAIL):
`SOMA_WALK_LEDGE_MUTATE=none` (`SOMA_MUT_NO_LEDGE`, the image without the grab): eight planned catches at (39, 14)
missed and struck out, no plan from (38, 18), no grab (`build/mut-walk-ledge-none`; in that run the game left play
after the second room load and showed the castle's start: not looked into); `noplan` (the walker without its ledge
model): no plan at the shaft's foot nor in 2/31 (`build/mut-walk-ledge-noplan`).

### 17.4 How far a new Soma gets by himself now

Leg `p8self` (`tools/spikes/soma-pickups/walk.py`; keys only, no poke, the spear's patience 9,000 frames; VERIFIED):

| Rooms | Frame | What happened |
|---|---|---|
| the ship to the Main Deck data room | 16,174 | as `soma-walk`: Malphas at the Quarantine Bay, Slime at the data pad, HP 240 |
| 0/32, 0/13 | 16,726 | the missile hatch (0x75): 2 spears |
| 0/35 | 17,362 | the Geron 0x42: 17 spears (1 took nothing), 8,470 frames waiting for MP; a shot block swung open |
| 0/10 | 27,893 | HP 249 of 320 |
| Arachnus's door (0/10 door 86) | 30,918 | the eye door (Gadora 0x8F, health read 1): 5 spears, none counted; its sprite went, the hatch stayed shut; he died there (HP 249 to 0) |

So **by himself a new Soma now reaches Arachnus's door, about 7.7 minutes of play** (section 13: the data room). In
round 2 the same door took 11 spears and was passed (13.3 1, leg `r10`); what changed was not traced.

### 17.5 Past that, leg by leg

Each leg one tracer session; every poke named (the double jump: his abilities |= 4, `soma-walk` proves it by keys;
Skeleton Blaze: the `give slide` goal; MARS's level 1: 0x0300131D = 3). VERIFIED, logs and pictures in
`build/soma-pickups/walk/<leg>/`.

- **`arach`** (the double jump): door 88, the climb by ledges, the arena at frame 1,953; Arachnus formed 217 frames
  later; swinging the Knife (the walker's `fight`) he took Arachnus from 150 to 105 and died (320 HP lost, about
  1,400 frames). Its shell and core were not reached.
- **`mdout`** (and Skeleton Blaze, Arachnus's reward, since he cannot win): out of the arena by its 6-block floor
  passage (the slide), the hall, the raised mouth (18, 26) with k 4 (17.1), 0/14 at frame 3,205; there the way to 0/21
  is a mouth at the top of a shaft (0/14 columns 40-44): the passage over the wall at row 3, under a solid row 2, is
  **lidded** (`m8-soma-mode.md` 16: no upright body fits at its height). No plan. There is no other way out of 0/38 and
  0/14 (door 88's hatch locked by the event; the door graph below: nothing from the arena to doors 88 or 200).
- **`s1`** (the double jump and the slide; a room load into 0/28 through door 58): the elevator ridden to Sector 1,
  1/41, 1/2, 1/1, 1/11, 1/0, 1/3 at frame 4,772; the Geron 0x43 went after 41 spears, but he died meanwhile (frame
  8,827).
- **`s1d8`** (the same; a room load into 1/4 through door 11, past 1/3): the stabilizer's hatch stayed shut while he
  speared its parasite (13 spears, 8,590 frames waiting for MP, the parasite alive), then let him through (why not
  traced); 1/5, 1/6, 1/33, 1/14 at frame 13,909 (HP 254): the gate (0x16), no plan, as 13.3 4. The Charge Core-X was not
  reached.
- **`s2a`** (the double jump and the slide; a room load into 0/25 through door 52): the elevator to Sector 2, 2/2,
  2/1, 2/37, 2/0 at frame 4,117; the shot block at his feet (6, 32), behaviour 0x15, not broken by swing or spear (13.3
  5): no plan to 2/3 or 2/4.
- **`s2c`** (the same; a room load into 2/4 through door 11, past it): 2/4 (HP 320 to 162), 2/5; the security room's
  grey door (60) is up a three-block-wide shaft with Zoros (0x5A); 22 of his 25 jumps there rose 19 px (the other three
  87) and missed, and were struck out: no plan. Why they stopped at 19 px was not traced (a ceiling beside the shaft
  at the launch, which the simulation passes and the game does not, or the Zoros: ASSUMED one of these; the walker
  does not fight what is in its way).
- **`s2ledge`, `s2data`** (the double jump; a room load into 2/31 through door 16): the climb to the data room's door
  by ledges (13.3 7 opened); the door is blue; with MARS's level 1 poked (what 2/26 gives) the data room at frame 1,911
  and its pad: the box "Buer" / "Blue soul" (frame 2,678).
- **`s2b`** (the double jump, the slide, level 1; a room load into 2/8): 2/31, 2/3 (HP 320 to 4, its enemies, 13.3 6),
  2/0 at frame 2,740; section 13's way on to Zazabi, 2/0's door 3 to 2/23, is a one-block door at (31, 28) at the end
  of a passage reached up a one-wide shaft (column 28) through a Power Bomb block (clip 0x57, behaviour 0x19, at
  (28, 29)): Mandragora and a lidded pocket. No plan. **Zazabi was not reached.**
- **The door graph** (spike `tools/spikes/soma-pickups/doorgraph.py`: every room of areas 0, 1 and 2 read once in the
  image, 194 rooms, and planned offline door to door with the walker's planner; hatches as open, sprites as at the
  read, no enemies; INFERRED as a model): from Sector 2's elevator there is no way to 2/18 even with the sprites'
  walls, shot blocks and bomb blocks (Buer's) taken as open and the slide and the double jump given: 2/0's two ways
  on (door 3 to 2/23, door 32 to 2/27) are one-block doors where no upright body stands. From the arena no way to
  doors 88 or 200 with the slide.

### 17.6 What stops him, with owners (section 13.3 brought up to date)

- **The lead (lidded pockets, `m8-soma-mode.md` 16, waiting since round 1):** 0/14's lidded mouth, the only way out of
  Arachnus's arena and 0/14 after the fight; 2/0's one-wide shaft and Power Bomb block on section 13's way to 2/23
  and Zazabi. Also 0/38's raised mouth at (18, 26): walkable, but only with the double jump's A held for 4 frames (a
  room edit there, or a forgiving rule for the mid-air slide at a mouth, would make it fair).
- **Lane B:** Arachnus at level 1 with the Knife (150 to 105, he died).
- **Lane E:** missile gates' cost (0/35: 17 spears and 8,470 frames; 1/3: 41 spears and he died; E10 makes the spear
  one missile); Arachnus's eye door in 0/10 (5 spears counted nothing, he died at the door); 1/4's parasite (13
  spears, alive); 1/14's gate; 2/0's shot block at his feet; enemy damage at level 1 (2/3: 320 to 4; 2/4: to 162; 1/3:
  dead).
- **Lane P (the walker, not done):** it does not fight what is in its way (2/5's Zoros); it enters raised mouths only
  when a leg asks (`mouth`), not by its plan; it has no Buer for bomb blocks or Mandragora for Power Bomb blocks; the
  door graph is an offline model.
- **Opened by this piece:** 0/38 from above by the walker's own plan; 2/31's data room door, and with MARS's level 1
  the Sector 2 data room's Buer by keys.

### 17.7 RAM, patch sites, tiles

None: no source in `src/` changed. Files: `tools/emu_checks/soma_walker.py` (the model and the goals),
`tools/emu_checks/soma_walk_ledge.py` (the check), `tools/spikes/soma-pickups/walk.py` (legs `ledge`, `p8a`,
`p8self`, `arach`, `mdout`, `s1`, `s1d8`, `s2a`, `s2c`, `s2ledge`, `s2data`, `s2b`),
`tools/spikes/soma-pickups/doorgraph.py`. Image SHA-1s unchanged (`make samus-mode` 53e100a29ecf5c341f4ec705e9aa927c4089531c).

### 17.8 Measured state at the commit

- The whole suite in the lane's worktree, `EMU_SLOTS=3`, three jobs: `make test-unit` 192 unit tests OK, `make
  combined`, then all 218 emulator checks (the 217 before and `soma-walk-ledge`) in four runs of `tools/test_emu.py
  --jobs 3`, each run's images removed before the next (the disk stood at 99-100 % with five lanes at work): 218 PASS,
  none failed or skipped (VERIFIED, run on the files committed). `soma-walk` and `soma-ledge`, which use the walker,
  passed with the new model.
- Mutations of `soma-walk-ledge`: `none` and `noplan` FAIL (VERIFIED, run; 17.3).

## 18. Grave Keeper his from New, not a pickup (2026-11-18, after round 3)

The lead, answering the Reading of section 14: "Grave keeper won't be a pickup, soma will start with it by default"
(`00-lead-directives.md`, 2026-11-18). This replaces section 14's move to the last canister.

### 18.1 Measured first

- **In the castle, Aria's own back-dash needs Grave Keeper.** On the playtest image built without it (the check's
  mutation `nogk`: the table as before the lead's note, Aria's new game alone), New as Soma, freed by START in 00-00:
  his player block holds Grave Keeper neither owned nor switched on (0x02013392 low nibble 0, 0x02013396 bit 0 clear),
  and L moves him 0 px. With it (this section's build), L moves him 43 px to the left (VERIFIED, `soma-mode`, both
  runs), Aria's 43.1 px (`m3-heroes.md` 5). This agrees with Aria's code, whose back-dash test reads ability soul 0
  (cvaos 0x0801BB9A and 0x0801C618, read by lane E, `m8-soma-engine-r3.md` 1). On the station the back-dash was
  already his (`m8-soma-mode.md` 3.1, "Free back dash": the Soma unit's grant), so the soul only changes the castle.
- **Where the canisters stood**: after section 14, Grave Keeper was in the last canister (row 122, Sector 5 room 50,
  five souls), and the first canister (row 40) was Bat, Skeleton, Merman, Zombie Officer (VERIFIED, the seed).

### 18.2 Built

- **Out of the canisters**: `tools/soma_pickups.py` `grave_keeper_out_of` (it replaces `grave_keeper_to_last`): Grave
  Keeper leaves its canister, the canister takes the next soul in the order as in section 14, and it goes nowhere.
  Against the seed of section 14 one row changes (VERIFIED, the seeds compared row by row): row 122, Sector 5 room 50,
  now Death, Kyoma Demon, Gremlin, Chronomage. Rows 40, 43 and 47 keep section 14's contents. Canisters now: 20 of
  four souls, 5 of five (VERIFIED, counted).
- **His from New**: the seed has a `start` list, the souls a new Soma of the mode owns from New, here only Grave
  Keeper. `check` counts them as given (119 souls: 118 in the spots and 1 in `start`, each once) and refuses a soul in
  both. `start_writes()` turns the list into byte writes on Aria's player block (each soul's owned nibble 1, an ability
  soul's switch bit set; here +0x136 = 0x01 and +0x13A = 0x01). `tools/build_combined.py` puts them in the Aria unit's
  generated start table (`soma_start_asm`) before any `--soma-start` file's bytes, which replace them byte for byte.
  The Aria unit already applies that table after Aria's own new-game set-up, and only when Soma is the hero of the new
  game (`src/aria/crossing.c`, m5's `--soma-start` for the demos); no code in `src/` changed.
  - **Reading** (mine): "start with it" means owned once and switched on, as the soul page would show it after taking
    it in Aria; not a count above one.
  - It is refused if it would write +0xC0, which holds the opening's Winged Skeleton (red souls 0 and 1 share that
    byte). This is a guard for later seeds; Grave Keeper does not touch +0xC0.
- `placement(grave_keeper_out=False)` with `seed_doc(start=[])` gives the table as before the lead's note: the checks'
  mutations `gk` and `nogk`.

### 18.3 Checked

- `soma-mode` gains a step `grave`: in 00-00 after START, Grave Keeper owned and switched on, and L back-dashes him
  40-46 px to the left within 40 frames (measured -43). Mutation `nogk` FAILS on that step alone (owned 0, on 0, 0 px)
  (VERIFIED, run).
- `soma-pickups-playtest`: a step `start` (at the station after the journey, his record has Grave Keeper's nibble and
  switch from New: owned 1, on 1); `first` unchanged; `canister` moved from room 50 (four souls now) to **Sector 1
  room 52** (door 113, block (13, 7)), five souls whose box reads "Arachne, Wooden Golem" / "Fleaman, Great Armor +1"
  (VERIFIED, run and passed). Mutation `gk` FAILS on `start` and `first`; `four` FAILS on `canister` (the box without
  "+1") (VERIFIED, both run). `major` and `samus` were not re-run.
- `soma-canister-break`: its second canister moved from room 50 (five souls of four kinds with Grave Keeper last) to
  the same Sector 1 room 52 canister: five souls of three kinds (red, yellow, red, blue, red). No canister has four
  kinds any more, since the ability souls left the canisters. The last of its souls (Evil Butcher) is put in his record
  before the touch, so one soul taken is his and plays Aria's 0xBF, as Grave Keeper did; the check now also asks that
  exactly one soul is his (VERIFIED, run and passed; 1 owned). Mutation `nobreak` FAILS in both rooms (VERIFIED, run).
- Unit tests (`tools/tests/test_soma_pickups.py`, nine now): the rule with Grave Keeper going nowhere, a last canister
  of five giving one up, the start's byte writes (Grave Keeper's two bytes, nibbles and switches for several souls,
  the refusal at +0xC0).
- Not checked: New as SAMUS in this image leaves Grave Keeper out of the castle's player block. The writes are behind
  the Aria unit's hero test (INFERRED from `src/aria/crossing.c`, the same test the demos' `--soma-start` relies on);
  no check of this image reads her castle block for it, and no mutation of that test was run.

## 19. P9 (round 4): the break's sprite slots counted with the sprites' graphics lengths

Round 4, lane P (`m8-orchestration.md` 12). Section 16's break took sprite slot 7, and slot 6 too, when no sprite of
the room's set **started** in it. A sprite's graphics fill its slot and, when longer, the slots after it (mf
`SpriteLoadSpriteset`: `sSpritesGraphicsLength` bytes from OBJ VRAM 0x06014000 + 0x800 x slot, and as many palette
rows), so the test missed sets whose long graphics reach slot 6 or 7 (lane E counted 17 of Fusion's 130 sets reaching
slot 7, `m8-soma-mode.md` 53.2).

### 19.1 Measured first

The canister rooms' sets, read from the bare MARS base (`sSpritesetPointers` at 0x0879ADD8, found in
`SpriteLoadSpriteset`'s literal pool at 0x0800F76C; room entries' sets at +0x24, +0x2C, +0x34; the lengths at
0x082E4A50) and from Fusion's RAM after each room load in the check below (VERIFIED, both, the same):

| Room | Set | What takes slots 4-7 | Free slots | Before P9 | Now |
|---|---|---|---|---|---|
| Main Deck 69 (the animals) | 74 | 0xB8 at slot 4, 0x2000 bytes: slots 4-7 | none | break in slots 7 and 6, over the animals' graphics | no break, the box as before P7 |
| Sector 4 room 6 | 53 | 0x3C at 4 (4-5), 0x8B at 6 (6-7) | none | break in slot 7 (6 started), over 0x8B's second half | no break |
| Sector 4 room 28 (default set) | 14 | 0x23 at 4 (4-5), 0x3C at 6 (6-7) | none | break in slot 7, over 0x3C's second half | no break |
| Main Deck 35 | 25 | 0x37 at 2 (2-4), the box 0x21 at 5 (5-6), the Gerons at 7 | 1 | no break (slot 7 started) | break in slot 1, row 9 |
| Sector 3 room 19 | 62 | 0x21 at 4 (4-5), 0xA4 at 6 | 7 | break in slot 7 | the same |
| the other 20 | | | 7 and 6 | slots 7 and 6 | the same |

The four rooms whose sets hold MARS's box (0x21) draw it from its own slot; in the others it loads into slots 6 and 7
after the release, as before.

### 19.2 Built

`src/soma/pickups.c`: `set_free_slots` counts every slot a sprite's graphics fill (lane E's `lv_free_slot` rule; the
same `sa_f_sSpritesGraphicsLength` symbol); `pick_slots` takes the two highest free slots, packed in `Cb.slots` (+0xBC,
which held `tileLo`: bits 0-3 the first slot, whose row takes Aria's rows 6 and 7, or all four alone; bits 4-7 the
second, rows 8 and 9; 0xF none); none free: no break. The tiles (`tile_get`), the palette rows (`cb_put`,
`soma_pk_draw`) and the preparation (`build_palette`'s one or two rows) follow the slots taken; the room's load still
prepares for slots 7 and 6, and the touch redoes it for any other choice. **The preparation's order changed:** the
puffs, the burst, each kind's soul, then each kind's sparkle (it was soul and sparkle by kind, then the puffs and the
burst), so that in a room that leaves one slot the cells that do not fit are sparkles, never a soul, a puff or the
burst: Sector 3 room 19 (three kinds, one slot) lost 12 cells in the old order, the puffs' and the burst's among them,
and loses none in the new (VERIFIED, `soma-canisters-a`, both orders run). `struct CbAnim` +2 counts each animation's
cells that did not fit (it was padding).

### 19.3 Checked

`soma-canisters-a` and `-b` (section 20) judge every canister's slots against the set as the check reads it from
Fusion's RAM and the image, and the OBJ tiles of every slot the set takes (but the box's own, which its text is drawn
into) the same at the box as at the touch; `soma-canister-break` now also wants slots 7 and 6 in its two rooms. PASS
(VERIFIED). **Mutation** `SOMA_CANISTERS_MUTATE=slot7` (`SOMA_MUT_PK_SLOT7`: a sprite counts in the slot it starts in
only, as before): FAIL in all four rooms of 19.1 that changed: Main Deck 69 and Sector 4 rooms 6 and 28 broken with
the set's slots 6 or 5 drawn over, Main Deck 35 breaking in slots 6 (the box's) and 4 over slot 4's tiles, Sector 3
room 19 in slots 7 and 5 (VERIFIED, `build/mut-canisters-slot7`).

### 19.4 For the lead

Three canisters (Main Deck room 69, Sector 4 rooms 6 and 28) now open without the break: their rooms' sprites take
every sprite slot, and drawing the break there showed garbage on those sprites (the animals in room 69). Ways to give
them the break, not built: borrow a slot whose sprites are off the screen and load their graphics back after; or put
the break's cells in OBJ tiles below 0x200 that nothing uses while the box stands (not surveyed).

## 20. P11 (round 4): every canister taken, its souls and its box

Section 16's check took two canisters. `tools/emu_checks/soma_canisters.py` takes the other 23 of the seed's tank
canisters (the 24 of four or five souls and the Quarantine Bay's Malphas, less Main Deck 73 and Sector 1 room 52,
which `soma-canister-break` measures frame by frame against Aria's), in two checks of one session each:
`soma-canisters-a` the Main Deck and Sectors 1-3 (13), `soma-canisters-b` Sectors 4-6 (10), about 30 s each.

- **How each is taken:** the probe's hand-over to the station (his record from Aria's player block, HP 320), then per
  canister Fusion's own room load from a door of its room (the first door of MARS's door table whose room is it),
  Soma two blocks beside the spot until the camera stands still, then onto it. Six spots are hidden (Main Deck 47,
  Sector 2 room 50, Sector 4 room 6, Sector 6 rooms 15 and 30, Sector 5 room 33): revealed by writing the clipdata
  MARS's `RevealTank` writes (0x801C + the room's tank slot).
- **Judged:** his record changed exactly as Aria's own taking would change it (`give_model`); the box lists the seed's
  souls in order with the rest counted; the break per section 19 (its slots, every soul flown and taken, a burst
  each, no cell lost but sparkles in a one-slot room); the set's tiles untouched.
- **Measured (VERIFIED, both PASS):** 20 breaks, three rooms with none (19.1); every box as the seed: e.g. "Kicker
  Skeleton" / "Shadow Knight +2" (Sector 4 room 15: two long names fill the lines), "Malphas" / "Ability soul". The
  box shows 95-147 frames after the touch with a break, 28-29 frames without. **Sector 4 room 28's canister is under
  water:** Fusion's finish writes the water value back into the block and leaves it in MARS's `LastTankCollected`
  (0x802C), so the check takes the box's sprite going as its close (the other rooms clear it).
- Not covered: the Sector 4 and Sector 5 data rooms' souls (MARS's majors, `soma-pickups-major`'s way; no break); a
  canister walked to with keys.

## 21. The Mind Up near Sector 5's Mimic: a hidden tank revealed from the wrong slot (round 4)

The lead's note of 2026-11-19: "The mind up in sector 5 near the mimic tank is missing its graphic".

### 21.1 Measured first

- **Which spot:** of the station's rooms only Sector 5 room 12 and Sector 6 room 24 have Fusion's Mimic tanks (sprites
  0xAD and 0xAE, an X as an Energy or Missile Tank) in their sprite set (VERIFIED, every room's sets read from the bare
  MARS base). Sector 5 room 12's spot (3, 10) is MARS's **hidden** Energy Tank (`locations.json`), the seed's Mind Up
  (row 35), in the floor under two breakable blocks at the room's left; its Mimic waits on the floor at block 6.
- **Why no picture** (spike `tools/spikes/soma-pickups/room_look.py`, the hero image, Soma by Fusion's room load;
  VERIFIED): at the load the unit's slot 0 holds the Mind Up's icon (`Px` slots 1, picture 6; `RoomTanks` slot 0 the
  location, index 79), the block is hidden (clip 0x65, BG1 0xBE). MARS's `RevealTank` (`randomizer/tank-majors.s`,
  MARS address 0x08104D04, the same bytes on both MARS bases) takes the room slot from the block's behaviour: hidden
  energy, missile, power bomb are slots 1, 0, 2, the slots MARS's per-seed patcher gives those clip values. The bare
  base keeps vanilla's values, so the revealed block was drawn from slot 1 (BG1 0x54, clip 0x801D), which holds no item:
  no picture. The touch still gave the Mind Up (the Fusion unit's tank-index fix, 12.5, finds the spot by its block).
  Room 45's hidden tank (12.4, 15.3) is a hidden Missile Tank in its room's slot 0, which is why it showed.

### 21.2 Built

`src/fusion/tank_index.c` `fusion_mars_reveal_slot`, patch `fusion-mars-reveal-slot` (Fusion unit, MARS address
0x08104D10, 8 bytes, `bases: ["mars"]`, one guard for both MARS bases: VERIFIED by `make guards`; symbol
`fusion_mars_reveal_resume` 0x08104D18): MARS's `GetItemIndex` for the revealed block, and the room slot that holds
that index; MARS's slot when the block is no location. Every image on a MARS base (Samus's hidden tanks there showed
another slot's MARS sprite the same way; INFERRED, not run), like the touch fix. `make demo` (vanilla base) unchanged
(VERIFIED, the SHA-1 at the commit, 23). `mars-build`'s list of MARS-only sites names it.

### 21.3 Checked

**`soma-pickup-reveal`** (new; the hero image with `--soma-pickups`, one session, about 15 s): Soma with Mandragora
equipped in Sector 5 room 12 (its Mimic put away: it waits where he stands and hurt him so that he could not throw), on
the floor at block 6 facing left, UP+B: the scream's power-bomb action reveals the tank on its first frame; clip 0x801C
and BG1 0x53 (slot 0), slot 0's tiles Aria's Mind Up icon before and 60 frames after; walked onto, the box "Mind Up" /
"Item" and his count 0 to 1. PASS (VERIFIED; `build/test/soma-pickup-reveal/S-revealed.png`: the icon at the spot).
**Mutation** `SOMA_REVEAL_MUTATE=mars` (`FUSION_MUT_REVEAL_SLOT`): clip 0x801D, BG1 0x54; FAIL (VERIFIED).

## 22. Sector 5's Kagos wake with petrification (round 4)

The lead's note of 2026-11-19: "Kagos in sector 5 didn't activate after the data room. Their activation should be tied
to aquisision of petrify".

### 22.1 Measured first

- Fusion's room load picks a room's sprite data by its events: the default, the first event's or the second's (mf
  `RoomEntryRom` +0x20 to +0x34; MARS's spriteset code at 0x080648DA calls its `CheckEvent` for each). Sector 5 rooms
  8, 24 and 39 change at event 0x3A, Fusion's `EVENT_ICE_MISSILE_DATA_DOWNLOADED` (VERIFIED, the room entries read
  from both MARS bases). Room 39's default data places its two Kagos (sprite 0x22) uninfected (placement properties
  0x12: mf `SSP_UNINFECTED_OR_BOSS`, which `KagoInit` makes the short, solid, harmless form); the event's places the one
  at (9, 8) as an X (0x22: the tall form that hurts and throws its insects), and adds Zeelas and X; room 24's and room
  8's event data move or add other sprites (VERIFIED, read).
- **MARS answers event 0x3A with 0 always** (`nonlinear/room-states.s` `@@case_3A`, "downloaded ice missiles ...
  maybe split S5-18 and S5-27": read), so on MARS's bases the Kagos never wake, for either hero; the Soma mode's 5/5
  download (his Ice Missiles: Undine, Catoblepas, Cockatrice, 2) changes nothing there (VERIFIED: the check's first
  step and its mutation).

### 22.2 Built

`src/soma/pickups.c` `soma_pk_event_kago`, patch `soma-pk-event` (Soma unit, MARS address 0x08087A04, `CheckEvent`'s
first 8 bytes, `SOMA_PICKUPS`, MARS bases, one guard for both; symbol `soma_pk_event_resume` 0x08087A0C): event 0x3A
holds while Soma is the hero with a valid record once his record owns Catoblepas (blue soul 9) or Cockatrice (red soul
21); every other event, and 0x3A for Samus, is MARS's own (its eight bytes re-done, the literal it loads read from the
ROM at run time). **Readings** (for the lead): "petrify" is owning either soul (not having it equipped); Samus keeps
MARS's rule, so the Kagos never wake for her (tying hers to the Ice Missiles would be the same hook).

### 22.3 Checked

**`soma-kago`** (new; the hero image with `--soma-pickups`, one session, about 15 s): rooms 24 and 39 by Fusion's room
load, the active Kagos (sprite 0x22 spawned with properties 0x2y) counted against what the sprite data places (read
from the image: the default's none, the event's one in room 39): neither soul: none; Cockatrice in his record: room
39's Kago active (`build/test/soma-kago/cockatrice-5-39.png`: the green column across the corridor); Catoblepas alone:
the same. PASS (VERIFIED). **Mutation** `SOMA_KAGO_MUTATE=mars` (`SOMA_MUT_PK_KAGO`: MARS's answer): no active Kago
with either soul; FAIL (VERIFIED).

## 23. The pickup box: Aria's descriptions, centred, a soul's colour; Galamoth's text (round 4)

The lead's notes: "Add the text descriptions from Aria to the pickups, and center the text in the boxes." and "Is is
possible to make the color of the text boxes match the color of the souls picked up? If so, remove the "blue soul"
description and do that instead" (2026-11-18); "add aria soul descriptions and box colors" and "Change Galamoth
description on pickup and menu to "Resist the effects of cold and heat"" (2026-11-19).

### 23.1 Measured and read first

- **Fusion's box** (mf `MessageBanner`, `TextDrawMessageBanner`; MARS `RenderMessage`, `messages.s`; read): two lines,
  each drawn into a 0x800-byte buffer (EWRAM 0x02000000 and 0x02000800) filled first with 0xFFFF and copied into the
  box's sprite tiles, 28 tiles (224 px) a line (MARS's patcher's `MAX_LINE_WIDTH` 224, which centres its own messages
  by a leading 0x80nn tag, nn pixels on). The fill is so colour 15 of the box's OBJ row. Glyph widths are Fusion's
  `TextGetCharacterWidth` (0x08079118, the same on every base; table at 0x08576234, 0x49F entries): a space 6 px, a
  small "a" 8, "i" 5 (VERIFIED, read from the bare MARS base).
- **Aria's descriptions** (cvaos `sub_08047330`, read: a soul's is its kind's base + its byte - 1; the menu's ids for
  the rest): items 0x15C + n, weapons 0x17C + n, armour 0x1B7 + n, red souls 0x1E4 + n, blue 0x21B + byte, yellow
  0x234 + n, ability 0x257 + n; lines broken by 0x06; 0x0B-0x0E the button of an action (Aria's defaults B, A, L, R,
  which are the station's: `soma.c` L back-dash and Hippogryph, DOWN+A slide), 0x0F and 0x10 up and down (VERIFIED,
  every description scanned: only 0x0B-0x0D, 0x0F, 0x10 occur). In Fusion's font 60 of the 123 soul descriptions do
  not fit one 224 px line, the widest Aria line is 245 px, and the longest description (Sector 6 room 0's Gold Ring)
  needs three lines (VERIFIED, measured).
- **His menu's kind colours** (`amenu.c`, lane M's): a soul's name in the kind's colour, BG rows 8 (red), 9 (blue),
  6 (yellow) of Aria's menu palette (`soma_am_pal`), colour 1; the ability souls in row 3.
- **A major's box comes while Fusion does not draw Samus** (mf `in_game.c`: `SamusDraw` only without
  `gDisableDrawingSamusAndScrollingFlag`): his draw hook does not run then, so the box's work runs in the box's own
  update (patch below).

### 23.2 Built

`src/soma/pickups.c` (`message`, `thing_text`, `fit`, `desc_lines`, `message_page`, `soma_pk_banner_frame`), new
`src/soma/texts.c` (`soma_text_override`), one line in `src/soma/amenu.c` `str()` (marked lane P), patch
`soma-pk-banner` (0x0802ACDC, 8 bytes, `SOMA_PICKUPS`, MARS bases, one guard: VERIFIED by `make guards`), symbols
`soma_pk_char_width` (0x08079118), `soma_mars_render_message` (MARS 0x08079654), `soma_pk_banner_resume` (0x0802ACE4).

- **The text**, in a new buffer `TX` (EWRAM 0x0201AE80-0x0201AF7F, lane P's, after `struct Cb`; the recharge pads'
  text moved there too, `struct Pk`'s 56 halfwords are unused now), each line centred by its width in Fusion's own
  glyphs:
  - one thing: its name; its description from the second line on, wrapped to 224 px, two lines a page on the next
    pages, which A turns in the same box. A description wider than one line keeps Aria's own line breaks, and a line of
    Aria's wider than the box is wrapped within and runs on into the next (so "Resist the effects of" / "cold and
    heat", not "... of cold and" / "heat"). Pages: Malphas one ("Malphas" / "Jump again in mid-jump."), the Sherman
    Ring two ("Sherman Ring" / "Increases experience points", "when you walk wearing this" / "ring."), Galamoth two;
  - several (a canister): the names over both lines about even (the first takes a name while its middle falls in the
    first half of their whole width; when that leaves a name out, the first line as full as it goes), the rest
    counted (" +N"): "Ghost, Witch" / "Succubus, Siren". With pixel widths every canister's names fit but Sector 3
    room 35's ("Giant Skeleton, Quezlcoatl" / "Gladiator, Manticore +1": three of its names are wider than a line)
    (VERIFIED, `soma-canisters-a`, `-b`). `soma-pickups-playtest`'s canister step moved there from Sector 1 room 52
    (whose five names fit now), so that its `four` mutation (names cut, no count) still has a case: FAIL (VERIFIED).
  - **The kind word is gone** ("Blue soul", "Weapon", "Accessory"): the lead's "remove the 'blue soul' description".
- **The colour:** while his box is up, colour 15 of its OBJ row is the soul's kind's colour, Aria's menu colour at half
  brightness (red 0x144F, the ability souls' grey 0x3DEF: VERIFIED, the check): **Reading** (mine, for the lead): half
  so that Fusion's white text stays readable on yellow; a canister takes its first soul's kind (as its picture does);
  an item, weapon or armour keeps Fusion's box. Given back when the box is gone (the box's row is the room's sprite
  set's when the set holds the box).
- **Galamoth's text** (`texts.c`): description 0x25C (ability soul 5) reads "Resist the effects of" / "cold and heat",
  the lead's words, broken as Aria breaks its others; his menu's `str()` and the box both ask `texts.c` first.
- **The page turn** (`soma_pk_banner_frame`, at the end of each update of the box): when A on a page with more to
  come sets the box closing (pose 0x19), its pose goes back to 0x18 in the same update; then over five frames the
  next page is drawn as the box drew the first (both buffers filled with 0xFFFF, MARS's `RenderMessage` for each line
  through `soma-pk-message`, the buffers copied into the box's tiles), its wait set to 20 frames; the A that turned it
  must be let go before A may close or turn again.

### 23.3 Checked

**`soma-pickup-box`** (new; the hero image with `--soma-pickups`, one session, about 40 s): Malphas (Main Deck 71),
the Sherman Ring (Sector 2 room 54), Galamoth (Mega-X's Core-X nucleus, sprite 0x46, written at him in the Main Deck
data room: MARS's major 9), the red canister of Main Deck 73: every page read when the box waits, against
`tools/soma_pickups.py box_pages` (made from Aria's strings in the ROM and Fusion's widths in the image, not from the
unit), each line's 0x80nn tag against (224 - its width) / 2, the fill against Aria's kind colour halved (Fusion's own
for the ring, and Malphas's row given back to it); then his menu (START, ABILITY, Galamoth): the description field,
460 pixels, equal pixel for pixel to the lead's text drawn in Aria's large font from the image. PASS (VERIFIED).
**Mutations** (VERIFIED, both FAIL): `box` (`SOMA_MUT_PK_BOX`: the name alone, Fusion's colour): every box; `galamoth`
(`SOMA_MUT_TEXT_GALAMOTH`: Aria's own "Recognize places in which time" / "has been stopped."): the Core-X's box and
the menu's field (715 pixels differ).

The other checks that read the box now read `TX` and expect the model's first page instead of the kind word
(`soma-pickups`, `-major`, `-playtest`, `soma-quarantine-bay`, `soma-walk`, `soma-canister-break`, `soma-canisters-a`,
`-b`, `soma-pickup-reveal`, `soma-fixes-1118`'s recharge text): all PASS (VERIFIED).

### 23.4 For the lead

- The colours (Aria's kind colour at half brightness; a canister's first soul) are my reading; a canister of mixed
  kinds could instead colour each name (Fusion's glyph colour per name), not built.
- A description of two lines or more takes a second page (60 of the 123 souls, most weapons and armour of two
  lines): Fusion's box has two lines of 224 px and its font is wider than Aria's.

## 24. P10 (round 4): the walker on past 1/3, 2/5 and toward Zazabi

Round 4's P10 (`m8-orchestration.md` 12). The legs were run by a helper agent of this lane (Sonnet, as the plan has
it) on a frozen copy of the playtest image (`make samus-mode` at 73acc0d, SHA-1
552db6345cb7347d2f676602f1719568fb2dfcb8; `IMG=build/p10/playtest-73acc0d.gba`), one tracer session a leg; the logs of
`s1`, `p10s1g`, `p10sec` and `p10zazhp` were read back by me (VERIFIED: the rooms, frames and ends below). Pokes as in
17.5: the double jump (0x03006022 |= 4), Skeleton Blaze (`give slide`), MARS's level 1 (0x0300131D = 3); HP 3000
(0x03006030) only to see a route past enemies, never as a result. New legs in `tools/spikes/soma-pickups/walk.py`:
`p10s1g`, `p10sec`, `p10zaz`, `p10zazhp`, `p10s2d`, `p10s2e`, `p10s2f`, `p10s2g`, `p10s2ahp` (the last hit the
tracer's 110 s limit under the laptop's load, no result). The machine's load average stood at 32-38 (other lanes'
suites); two probes timed out and were not retried.

### 24.1 How far he gets now

| Leg | Pokes | Walked | Ended |
|---|---|---|---|
| `s1` | double jump, slide; room load 0/28 | the elevator, 1/41, 1/2, 1/1, 1/11, 1/0, 1/3 (frame 4,772), **1/4 (5,663)**, 1/5, 1/6, 1/33, 1/14 (9,670) | 1/14's gate, HP 291 |
| `s1d8` | the same; room load 1/4 | 1/5, 1/6, 1/33, 1/14 (5,418) | 1/14's gate, HP 270 |
| `p10s1g` | the same; room load 1/9 (door 88, past the gate) | 1/9 (7 spears at its parasite), 1/10 (6,932) | 1/10 (14, 7), no way to door 84 (1/40); HP 41 |
| `s2a` | double jump, slide; room load 0/25 | the elevator, 2/2, 2/1, 2/37, 2/0 (4,117): its floor shot block broken by a crouched swing | 2/0, dead by 7,128 |
| `s2c` | the same; room load 2/4 | 2/5 (1,698) | 2/5's Zoros shaft, no plan; HP 240 |
| `p10sec` | the same; room load 2/26 (door 61, past the shaft) | the security pad (1,929), 2/5, 2/4, 2/0, **2/3 (4,252)** | dead in 2/3 (5,974) |
| `p10zaz` | + level 1; room load 2/23 (door 53) | 2/23 | dead in 2/23 after 1,575 frames |
| `p10zazhp` | + HP 3000 | 2/23, 2/32 (1,953): three of its pit's wall blocks (0x1B) broken by crouched swings | 2/32 (6, 26), no way to door 71 |
| `p10s2d` | level 1; room load 2/27 | 2/28, 2/13 (HP 320 to 87) | 2/13 |
| `p10s2e`, `-f` | level 1; room load 2/0 (door 2) | 2/0's lower floor | no plan to door 32 or door 3 |
| `p10s2g` | + HP 3000; room load 2/13 (door 31) | 2/13's slope | no plan to door 30 (2/14) |

**What round 3 listed and is gone** (VERIFIED, `s1`, `s1d8`, `s2a`): 1/3's Geron now goes after 5 spears (round 3: 41
spears and he died); 1/4's hatch opens after 7 spears at its parasite (round 3: 13 spears, alive, shut); 2/0's floor
shot block (6, 32) breaks by a crouched swing (round 3: not by swing, crouch or spear). The causes were not traced
(INFERRED: E10's spear as one missile, and the crouched swing's three points, `m8-soma-mode.md` 55).

### 24.2 What stops him, with owners (section 17.6 brought up to date)

1. **1/14's gate** (sprite 0x16), from the east: no plan to door 89, as 13.3 4. **Lane E** (what his attacks do to a
   gate's switch, on its west top: INFERRED from round 2's picture) or **the lead** (a room edit). VERIFIED.
2. **1/9 and 1/10, past the gate** (`p10s1g`): 1/9 costs him 280 HP at level 1; 1/10's only way down to door 84 and
   the Charge Core-X's room 1/40 is a 2 x 2 of breakable kinds (behaviours 0x11-0x14) **under his feet**; its other
   exit (door 92 to 1/43) is behind shot-block kinds at (3-5, 5), not tried. **Lane E** (an attack that reaches down,
   or the lead's room edit); the Charge Core-X was not reached by keys. VERIFIED (blocked-1-10.txt); the blocks' kind
   INFERRED from the behaviour numbers.
3. **2/5's Zoros shaft** (`s2c`): 22 of 25 jumps rose 19 px, as in round 3. **Lane P** (the walker: its flight model
   against the game there, or the Zoros hitting him: ASSUMED one of these; fighting them needs a new rule). Not a
   route block: the security room's pad is walked past it (`p10sec`).
4. **Enemy damage at level 1**: 2/3 (`p10sec`: dead), 2/23 (`p10zaz`: dead in 1,575 frames), 2/27-2/13 (320 to 87).
   **Lane E** (balance). VERIFIED.
5. **2/0's two one-block tunnels** (`p10s2e`, `-f`): door 32's tunnel has a block of behaviour 0x17 at its mouth (27,
   38) (INFERRED the bomb kind), door 3's the Power Bomb block 0x19 at (28, 29) (as 17.5). **Buer** (bomb) and
   **Mandragora** (power bomb) are the souls; the walker has no goal that uses either: **lane P, a new rule**.
6. **2/32's pit** (`p10zazhp`, on the way from 2/23 to 2/19 and Zazabi): its floor is more 0x1B and a 2 x 2 of
   0x1C-0x1F under his feet. **Lane E** (the same reach-down question as 2) or **the lead**. VERIFIED (blocked-2-32.txt).
7. **2/13's hall** (`p10s2g`): no plan from its top door to door 30 (2/14, the other way to 2/19); the blocking kind
   was not read (the probe timed out). **Lane P** to read it.
8. **Zazabi (2/18) was not reached by keys** in any leg: 2 and 6 on one way, 7 on the other, 4 everywhere.
9. **The walker (lane P)**: no goal for a block under his feet (2, 6), none for bomb or Power Bomb blocks with Buer or
   Mandragora (5); it does not fight (3). Each needs a new rule.

`walk.py` defines `s2b` and `s2c` twice (round 3's legs); the later definitions win and the earlier (room load 2/9)
are dead. Left as they were.

## 25. P12 (round 4): the canister drawn whole, colour coded

The lead: "The canister graphic is weird looking. If you're not able to reproduce the actual canister, then maybe
something else that matches the Red/Blue/Yellow/Gray of each soul?" (2026-11-18); "add the canister graphic (color
coded) - I've noticed that many item check locations are only 1 tile, so let me know if the canister is too big and
looks off" (2026-11-19).

### 25.1 Measured first

- **P6's picture** was the canister's upper 16 rows in the tank's BG block, every colour put on Aria's row 6 (the
  spare BG row the item icons need): on the screen an orange round blob on the floor (looked at:
  `build/test/soma-pickup-pictures/S-0-73-slot0.png` before this piece).
- **Aria's canister** (00-05, Aria's own, 64 frames read by `soma-pickup-pictures`, VERIFIED): the body is the 8 x 32
  column of the common sheet at row 8, column 9, drawn twice (the left one flipped) in OBJ row 8, using its colours 1,
  8, 9, 10, 13 and 15; the soul is the 16 x 16 cell at rows 5-6, columns 9-10, using colours 1, 8, 9 and 10 of its
  kind's row, one row below the body's top. **The soul turns, it does not sway:** 2 px left of the body's middle
  unflipped, then 2 px right flipped, two frames each, all 64 frames (section 15.1's "over 64 frames" was wrong: the
  check now records each frame's offset and flip). In the castle the glass is see-through (Aria's blending; not
  reproduced here).
- **The spots** (the room data of the bare MARS base): 9 of the 25 canister spots have a block right above the spot
  (Main Deck 47, Sector 4 rooms 6 and 28, Sector 3 rooms 6, 19 and 30, Sector 6 rooms 15 and 30, Sector 5 room 33),
  five of them hidden tanks in walls (Main Deck 47, Sector 4 room 6, Sector 6 rooms 15 and 30, Sector 5 room 33), drawn
  only once revealed. VERIFIED, read.

### 25.2 Built

`src/soma/pickups.c` (`struct Cn` at IWRAM 0x03006500-0x0300651F, lane P's round-2 reserve unused until now;
`cn_room`, `cn_prep`, `cn_draw`): while Soma is the hero, the room's canister is drawn whole as sprites, 16 x 32, its
foot on the spot block's foot (so it rises one block above the spot), from Aria's own sheet and rows in the image:
the body's two halves as two 8 x 16 cells each (a sprite slot holds two tile rows), the soul in front, turning as
Aria's. The colours are exact: one palette row holds the body's six (at their own indices) and the soul's four (on
indices the body leaves). **Colour coded** (**Reading**, for the lead): the soul shows its kind's colours (Aria's rows
6-9: blue, red, yellow, ability grey), and a canister of several kinds shows each in turn, 64 frames each. Eight tiles
in the **lowest** sprite graphics slot the room's set leaves free (the highest are the LEVEL UP sign's, lane O2's
Shadow Knight's and the break's) and that slot's row; the tiles put again every 16 frames (MARS's box and his menu
may load their own there), the colours every frame. The tank's BG tiles are blank meanwhile (`soma_pk_anim`). Not
drawn while the spot is hidden, once taken, or from the break's frame on; a room whose set takes every slot keeps P6's
picture: Main Deck 69 and Sector 4 rooms 6 and 28, whose sets take all eight (19.1), keep P6's half picture.

### 25.3 Checked

**`soma-pickup-pictures`** (its canister steps rewritten): Main Deck 73's canister and the Quarantine Bay's: its slot
the lowest free (from Fusion's RAM and the graphics lengths), the tank's BG tiles blank, five entries (the soul in
front) with their foot on the spot's, and, rendered from OAM, OBJ VRAM and the palette, Aria's own canister of the
castle pixel for pixel (260 pixels, the frame of Aria's with the soul at the same offset; the body in Aria's row 8,
the soul in the row of the kind it shows); the Quarantine Bay's soul on the other side two frames on. PASS (VERIFIED).
**Mutation** `canbg` (`SOMA_MUT_PK_CAN_BG`: P6's half picture, as before): FAIL (VERIFIED). `soma-canister-break`
now wants the canister's entries drawn until the break and none from its frame (it was drawn one frame into the
break before that fix): PASS (VERIFIED); `soma-canisters-a`, `-b`, `soma-pickup-box`, `soma-quarantine-bay`,
`soma-pickups-playtest`, `soma-walk`, `soma-pickup-reveal`: PASS (VERIFIED).

### 25.4 For the lead: is it too big at the one-block spots?

Looked at (spike `tools/spikes/soma-pickups/room_look.py`): in Main Deck room 73, an open room, it stands like Aria's
(`build/soma-pickups/room-look/0-73/zoom.png`); in Sector 3 room 19, a corridor one block high, its upper half lies
over the ceiling block and the ceiling's layer covers it (only the stand and the soul's lower part show:
`build/soma-pickups/room-look/3-19/zoom.png`). Nine of the 25 spots have a block right above them. Ways if it looks
off there: draw only its lower half at such spots, or move the sprite's priority in front of the walls; not built.
The glass is opaque gold (Aria's own row 8 colours) where the castle shows it see-through by blending.

## 26. Speed Booster blocks struck from straight below: their own gate, Hippogryph's (round 4)

The lead (2026-11-19): "Shinespark blocks that are hit from straight below: These should be separated logically from
horizontal shinespark blocks since Panther can't hit them", then "Instead have Hippogryph break those shinespark
blocks and add that to the logic". Lane E builds the move (Hippogryph's rise breaking a Speed Booster block it
strikes); this section is the logic's side.

- **Where the logic is today**: no randomizer logic for Soma yet (the Soma mode's placement is fixed); the station's
  gates are the lead's table (`m8-soma-mode.md` 4), the requirement words (`port-hero-gates.md` 4) and the crossings'
  boundary facts (`crossings/boundary-facts.json`, made by `tools/spikes/bounds-facts/make_facts.py`). The walker
  (`soma_walker.py`) does not model Speed Booster blocks at all (neither kind). Each now has the new gate:
  - `m8-soma-mode.md` 4: a row "Speed Booster blocks struck from straight below: Hippogryph"; Black Panther's row
    keeps the horizontal ones;
  - `port-hero-gates.md` 4: the requirement `speed_block_below` (Samus: Speed Booster, a vertical shinespark; Soma:
    Hippogryph);
  - the boundary facts: the Sector 4 end of the Sector 4-5 tube (`s4-s5-tube-s4`, room 4/23, its Speed Booster way by
    door 53) now asks Soma for security level 4 **or Hippogryph** (it said Black Panther): its ten Speed Booster
    blocks are a 2 x 5 column (51-52, 3-7) struck from below. `tools/boundary_facts.py check`: 0 errors;
    `tools/world_links.py check`: the 40 links follow the world rules (VERIFIED, run).
- **Which blocks are which** (`tools/spikes/hero-gates/speed_below.py`, new; the vanilla ROM's rooms read as
  `fusion_gates.py` reads them; output `build/hero-gates/speed_below.json`): a block is **beside** when a place he can
  stand (a solid block under two free ones) has it level with his body on its left or right, a run of them followed
  as each breaks; **below** when, not beside, the block under it is free (a shaft's ceiling, a column), a column
  followed upward; the rest **other**. 381 Speed Booster blocks in 34 rooms: **103 beside in 20 rooms, 234 below in 26
  rooms**, 44 other in 4 rooms. INFERRED (a block-grid model: Panther's dash in the air, slopes, and what other gates
  stand in front are not modelled); the list by room is the script's output.
- **For the lead / next**: the Sector 5 end of the same tube (`s4-s5-tube-s5`, room 5/50) has both kinds (4 beside,
  16 below: a column at (17-18, 9-14)); which its way needs was not read, so it still says Black Panther. The walker
  needs a Speed Booster model (Panther's dash, Hippogryph's strike) once lane E's move is in.

## 27. Round 4's lane P: state at the commit, and what is for the lead

- **The suite** in the lane's worktree, `make test JOBS=10` (other lanes' suites running on the laptop): 205 unit tests
  OK (201 and the four of `TestBoxPages`); the emulator run stopped early after three of lane B's boss checks raised
  (they read the box through the helper this lane changed: `soma_boss.py` now reads the first page and expects the
  model's, two lines) and `soma-walk` lost its tracer under the load; the 31 checks without a result were then run
  together with `tools/test_emu.py --jobs 10`. Together: **254 of 255 emulator checks PASS** (the 250 before and
  `soma-canisters-a`, `-b`, `soma-pickup-reveal`, `soma-kago`, `soma-pickup-box`); **`soma-weapon-gfx-mars-demo`
  FAIL**, the known failure of `m8-soma-mode.md` 58.2 (Claimh Solais's picture a frame ahead on the MARS demo base, C 25
  and C 25 crouched), as at the branch point. VERIFIED, run.
- **Mutations**, each run and each FAIL (VERIFIED): `soma-canisters-a`/`-b` `slot7`; `soma-pickup-reveal` `mars`;
  `soma-kago` `mars`; `soma-pickup-box` `box` and `galamoth`; `soma-pickup-pictures` `canbg`; `soma-pickups-playtest`
  `four` (its canister moved, 23.2); `soma-canister-break` `nobreak` (with the P12 canister in place).
- **Images** (VERIFIED, built at the commit): `make samus-mode` 2df71af313ab76612a043c5f6ed777236dfd63c6; `make demo`
  b6f62f142abf7b3e9fc67c09491d1435a9f320f7 and `make demo-mars` 7f7b9fd6b03685dfa9aa3e6629a33ddff1fda318: both changed
  from the branch point, the demo by `texts.c` and `amenu.c`'s `str()` (Galamoth's text in his menu, in every image with
  the hero units), the MARS demo also by `fusion-mars-reveal-slot` (every MARS-base image; INFERRED from the diff, the
  branch point's images not rebuilt here).
- **New checks** (5): `soma-canisters-a`, `soma-canisters-b`, `soma-pickup-reveal`, `soma-kago`, `soma-pickup-box`
  (rows in `tools/README.md`; the `make test` count line is lane I's to bring up to date).
- **Where lanes meet (for lane I):** sprite graphics slots: the LEVEL UP sign and lane O2's Shadow Knight take the
  highest free slot, the canister break the two highest (touch to box), the drawn canister (P12) the lowest; they meet
  only where a room's set leaves one slot, and Shadow Knight with the break wherever two are free (not measured
  together). `amenu.c` (lane M's) has one line of lane P's in `str()`. Lane B's `soma_boss.py` reads the box as above.
- **For the lead** (each a Reading or a question, nothing chosen): the box colours (a soul's kind's colour at half
  brightness; a canister its first soul's: 23.4); a description of two lines or more takes a second page (23.4); the
  canister's soul showing each kind in turn, and whether the canister is too big where a block is right above its spot
  (25.4: 9 of 25; **answered**: the lead, 2026-11-19, "Keep it whole": the canister stays 16 x 32 at every spot, its top
  behind the ceiling where a block is right above it, nothing to change; `00-lead-directives.md`, "round 4's lane
  questions", d14ef30; recorded at round 4's integration, `m8-soma-mode.md` 65.12); the three canisters without a break (19.4); "petrify" read as owning Catoblepas or Cockatrice, and
  Samus's Kagos left as MARS has them (22.2); the Sector 5 end of the Sector 4-5 tube still asking Black Panther (26).

## 28. Round 5: the LEVEL UP sign stands aside in the one-slot rooms

The lead (2026-11-19, `00-lead-directives.md` "after round 4"): "Stand aside the level up sign in those rooms"; the
Reading that Shadow Knight and the element hit graphics keep the slot as built was confirmed ("Correct to all").

- **Where they meet** (`m8-soma-mode.md` 65.8): the canister drawn whole (25) takes the **lowest** sprite graphics slot
  the room's set leaves free, the sign the **highest**; they are one slot only where the set leaves one: Main Deck room
  35 (slot 1) and Sector 3 room 19 (slot 7). VERIFIED by the check below (struct Cn's slot against the set's free slots
  counted from Fusion's RAM and the graphics lengths).
- **Built** (`src/soma/pickups.c`, `src/soma/combat.c`, only with `SOMA_PICKUPS`): `struct Cn` +0x0D (the pad byte
  until now) is `held`, set on every frame the canister's slot is its own (standing: not hidden, taken or broken; its
  slot chosen; on screen or not, since `cn_prep` writes its tiles and colours whenever it stands); `soma_pk_can_slot()`
  answers that slot plus one. `combat.c` `lv_aside()`, at the sign's start (`lv_begin`) and on every frame it would
  draw (`sc_lv_draw`, after `soma_pk_draw` in the same frame), gives up the sign's slot when the canister holds it:
  the sign then has no picture, as when no slot is free (round 3). **Reading:** his level still rises, the sign's song
  plays and the world stands still for the sign's 60 frames, as everywhere; only the word and the sparkles stand
  aside. Images without `SOMA_PICKUPS` compile as before (the test is inside `#ifdef`).
- **Checked: `soma-canisters-a`, step `sign`** (in both rooms, before he takes the canister): he stands upright 2 to 5
  blocks from the spot (in Sector 3 room 19 the spot is in a one-block corridor where he slides and cannot swing: he
  stands at its end, block 22), the canister in the room's one free slot (slot, held, five entries); his experience one
  short of his next level, a Hornoad with 1 health at his chest, B until the kill raises his level; then on every frame
  of the sign the sign has no slot (struct Lv +4 = 0), the canister's five entries are drawn, its slot's eight tiles and
  its body's colours in its row are those of before the kill (the soul's colours turn by kind, 25.2), and one whole
  sign with its stop (struct Lv +3 = 59). PASS in both rooms (VERIFIED: the kill on frame 35; 0/35 slot 1, 3/19 slot 7).
  **Mutation `sign`** (`SOMA_CANISTERS_MUTATE=sign`, `SOMA_MUT_LV_OVER_CAN`: the canister never holds a slot for the
  sign, as before): FAIL in both rooms, the sign in the canister's slot (struct Lv +4 = 2 and 8) and its tiles and body
  colours overwritten on frames 3 to 60 (VERIFIED, run with `SOMA_CANISTERS_ONLY=0/35,3/19`).
- RAM, tiles, rows: nothing new (`struct Cn` +0x0D was its pad; `m3-heroes.md` 6 says so).

## 29. Round 5: the logic walks the station room to room

The plan (`m8-orchestration.md` 13, lane P): reachability between rooms for the heavy weapon before Mega-X
(`tools/soma_logic.py` checked each item's own room only); the Sector 5 end of the Sector 4-5 tube read; his logical
Wave Beam's souls counted only once built (the Reading of 2026-11-19); the dive kick as a beam-block breaker where the
block is under him, once lane O2 has built it (the lead, 2026-11-19: "Beam blocks only").

### 29.1 The model (`tools/soma_logic.py`)

- **The station**: every room of areas 0-6 as blocks (the image's Fusion base, its clipdata read at run time, nothing
  kept; the clip values' names from `ref/mf`'s header), every door list (`fusion_doors.py`), the area connections (the
  table whose address the literal at 0x0806945C holds: MARS moves it, as `mars_seed.py` reads it), the elevators (a
  wide door is ridden from its platform's blocks), each door's hatch level (the colour in or beside its trigger box).
- **His start**: `md-docking-bay-ship` (`crossings/fusion.json`), where the Soma mode's Soma first comes to the station.
- **A room walk** over the room's blocks, each block's kind from its clip value's name and Fusion's collision type
  for it: two blocks tall, one sliding (Skeleton Blaze, the Giant Bat); four blocks up and **at most four
  across in the air** before he lands (six with Malphas's double jump: by `soma.c`'s figures a double jump carries him
  about 7 blocks, INFERRED; any with the Giant Bat or Hippogryph); ladders climbed. Round 4's walk let him drift
  sideways in the air without end (it crossed Sector 1 room 13's five-block gap with no double jump).
- **Blocks by the side he meets them** (the rule this round adds): a beam (shot) block beside or above him by any hit;
  **under his feet only by the dive kick**: Kicker Skeleton (ability soul 3) and Malphas's double jump, as lane O2
  built it (7d246c3, `m8-soma-souls.md` 14 on its branch, 10.1 since round 5's integration: every beam block the kick's box covers, 12 px below his feet,
  breaks, and he rebounds; Zombie Officer's recovery also allows a kick in play, not counted); `DIVE_KICK_BREAKS` is
  True since the coordinating session's word that it is built (2026-11-19); a Speed Booster block beside him by Black Panther, struck from below by Hippogryph (26), never
  from above; bomb blocks by Buer or Mandragora, Power Bomb blocks by Mandragora or **Bomber Armor** (added to the
  model: the lead, d14ef30), missile blocks by Slime, Screw Attack blocks by the Giant Ghost, from any side.
- **Hatches** by MARS's levels, each its own (the levels a set; round 4's story kit "up to level n" still reads as
  before); grey and white hatches open (a white hatch of a stabilizer room opens once its parasite is killed:
  ASSUMED he can).
- **Gates** (`room_gates`): every gate of the rooms' default sprite lists (16 in 15 rooms: Main Deck 52 and 69,
  Sector 1 rooms 14, 28, 33, 36, Sector 2 rooms 57 and 58, Sector 3 rooms 5 and 19, Sector 4 room 36, Sector 5 rooms
  8, 35, 36, Sector 6 rooms 18 and 22; VERIFIED, read), solid four blocks up from its block, open from its switch's side
  (its type, `gate.c`: 1 and 3 left, 2 and 4 right) and from the far side only with his logical Wave Beam. The
  habitation deck's gate (Main Deck 69, type 5, the animals' event) is not counted.
- **His logical Wave Beam** = the lead's twelve **that are built** (`WAVE_BUILT`: Axe Armor and Siren, round 4,
  `m8-soma-souls.md` 7.4). The lane that builds another (lanes O and O2 this round), or the kick's breaking, adds it
  there; lane I at the merges.
- **The walk of the station** (`world_reach`): arrivals (area, door) from the start, each room walked from the door he
  came in by, every other door whose cells he reaches (its hatch open to him) leads on. Mega-X's room is a dead end
  (beyond it is after Mega-X). **Gathered** (`gather`): every seed row whose place he reaches (a tank's block or the one
  under it; an ability or event spot: its room) and every MARS security level whose room he reaches
  (`locations.json`: 2/26, 3/4, 5/10, 4/26), again with the kit grown, until nothing more is reached; Mega-X's own row
  gives nothing.
- **Not modelled** (each ASSUMED or left to the walker): enemies and bosses (a boss's room reached is a boss beaten),
  water, heat, one-way drops (a door he came in by is a way back), the exact reach of his swing and souls.

### 29.2 What it says of the playtest seed (`python3 tools/soma_logic.py check`, VERIFIED, run; about 5 s)

- **The rule holds**: three heavy weapons are gathered before Mega-X: row 46 Yasutsuna (Main Deck room 57 (12, 10)),
  row 53 Bamboo Sword (Sector 1 room 17 (25, 8)) and row 55 Tallhammer (Sector 1 room 32 (29, 9)). Round 4's answer
  (the story's deal, each item's own room) listed six, among them row 63 Broadsword (Sector 2 room 9 (13, 4)), which
  `soma-boss-megax` took.
- **Gathered before Mega-X**: 44 rows in 205 rooms; Slime, Skeleton Blaze, Vjaya (the Charge Core-X), Buer (the Sector
  2 data room), Black Panther (Serris), Flying Armor (the Sector 3 data room), Malphas (the Quarantine Bay), Siren
  (Main Deck room 73's canister: his Wave Beam), levels 1 and 2. **Not reached**: Zazabi (the Giant Bat), levels 3 and
  4, Sector 2 room 9's spot.
- **Why Sector 2 room 9's Broadsword is not before Mega-X**: its spot (13, 4) is in the room's upper left, reached from
  2/43's upper door (16, 5-8), 10 blocks over 2/43's floor: flight only (the Giant Bat at Zazabi, Hippogryph at
  Yakuza). **Why Zazabi is not**: every way down to it meets beam blocks under his feet: Sector 2 room 19's floor
  (10-13, 19-22) on the way to door 41, room 17's (34-35 and 39-40, 11-12) from door 93, room 32's pit (round 4's
  walker). **The kick does not open them for this seed**: Kicker Skeleton is at row 79, Sector 4 room 15 (44, 5),
  whose only door is from 4/14, which the walk reaches only with the kick itself; so by the model he never gets it
  (the whole game, with no stop at Mega-X, reaches 45 of the 123 rows). Given Kicker Skeleton from New, the same seed
  gathers 106 rows before Mega-X, levels 1-4, Zazabi, the Broadsword and Nettori's Joyeuse among seven heavy weapons
  (VERIFIED, run). **For the lead: Kicker Skeleton's spot is behind what only it opens** (by the model; a placement
  question, nothing changed).
- **The lead reached Zazabi in play** (the third playtest, 2026-11-19: "Zazabi doesn't grab Soma when he lands on
  him"): by a way neither this model nor the walker knows (ASSUMED: a soul thrown in an arc, or a block broken
  diagonally). The model stays strict; it errs toward "not reached", which only makes the logic ask more of a seed.
- **Sector 1's Charge Core-X** is reached without 1/14's gate: 1/6, 1/7, 1/8, 1/45, 1/13, 1/12, 1/16, 1/15, 1/35, 1/33,
  1/38, 1/37, 1/40 (`route 1 40`). 1/14's gate has its switch on the west; from the east it asks for his Wave Beam.
- **Two model errors found and fixed on the way** (each changed the answer): Sector 2's wet, dusty and bubbly grounds
  were air to the model (their names say nothing of solid); the collision type is now read from Fusion's own table
  (`collision_types`: `ref/mf`'s `sClipdataCollisionTypes`, parsed at run time; ceiling slopes stay solid, as the
  walker has them). And the air limit above. Before them the walk gathered 53 rows with no floor in 2/5 and the like.

### 29.3 The Sector 5 end of the Sector 4-5 tube (`python3 tools/soma_logic.py tube`, VERIFIED, run)

Room 5/50, from the tube's door 123 to door 115: the way meets two Speed Booster walls **beside** him (columns 16 and
19, rows 15-18): **Black Panther**. The column struck from below (17-18, 9-14) leads only up into a closed chamber
(rows 3-8): Hippogryph opens nothing here. Black Panther reaches door 115, Hippogryph alone none, neither none. So the
fact's Black Panther was right; its row in `crossings/boundary-facts.json` now cites this reading (`tools/
boundary_facts.py check`: 0 errors; `tools/world_links.py check`: the 40 links follow the world rules; VERIFIED, run).
`make_facts.py` has the same row, but the generator no longer writes the committed file (three test-point rows were
added to the file by hand: `castle-start-00-00`, `s1-room0-ledge-test`, `md-docking-bay-ship`), so the row was changed in
the file directly.

**The Sector 4 end disagrees with round 4 (for the lead; nothing changed).** Read the same way, room 4/23 from the
tube's door 77: its way to door 53 meets the ten Speed Booster blocks (51-52, 3-7) as a wall **beside** him at the
height of a jump (they stand on solid blocks 51-52, 8-10; the room is the same in the vanilla ROM and the MARS base,
VERIFIED, read): Black Panther (a dash carried into a jump) reaches door 53, Hippogryph alone does not; door 48 (level
4) and door 78 open to both. Round 4 (26, `speed_below.py` on the vanilla ROM) called them "struck from below" and the
fact asks for level 4 or Hippogryph. Both are block models (INFERRED); whether his Panther dash breaks a Speed Booster
block in the air was not measured. Until it is, the fact stays as round 4 left it.

### 29.4 Checked

- **Unit tests** (`tools/tests/test_soma_logic.py`, 23, 13 new): a beam block under him only with the kick (and the kick
  only with the double jump and once built), beside him any hit; Speed Booster blocks beside (Panther), below
  (Hippogryph), never from above; a bomb block under him with Buer; hatch levels each its own (and round 4's "up to");
  a gate from its switch's side, from the far side only with the Wave Beam; the Wave Beam's souls only once built (and
  never one not on the lead's list); three rooms joined by doors: the route, a bomb block and a blue hatch on the way, a
  boss's room as a dead end, the kit gathered (Buer opens a room whose room gives level 1, which opens the next).
  **Mutation**: the same tests against round 4's `soma_logic.py` (`git show 2e543ba:tools/soma_logic.py`): 3 fail and 8
  raise (VERIFIED, run).
- **`soma-boss-megax`, step `place`** (lane B's check, read through this lane's logic): it took row 63 (2/9's
  Broadsword), which the logic no longer finds before Mega-X. Changed: it takes 2/9's row when the logic finds it, else
  the first tank row the logic finds; the mutation `place` trades every heavy weapon the walk gathers before Mega-X
  (and those of the story's deal) for a sword. PASS in the suite (VERIFIED: row 46, Yasutsuna, in Main Deck room 57,
  the box "Yasutsuna / Said to have killed a demon.", his count +1); mutation `place`: FAIL, "finds no heavy weapon at
  a tank spot before Mega-X" (VERIFIED, run again on the final model). The fight still wears the Broadsword (`megax.weapon`).

## 30. Round 5 (P11): the walker on the logic's ways, and what still stops him before Zazabi

The legs were run on this branch's playtest image (`make samus-mode`, SHA-1 eaf30bd9dba9848bc366f81443bc0da667f90475),
one tracer session each, the double jump and Skeleton Blaze poked as in round 4, MARS's level 1 where named, HP 3000
only to see a route past enemies (never as a result). They follow the ways `soma_logic.py route` finds (29.2), not round
4's. The laptop's load average stood at 30-40 (other lanes' suites); one leg hit the tracer's 110 s limit and was not
run again (the one-minute rule). New in `soma_walker.py`: `("give", "buer")` (Buer owned and equipped; `struct Guard`
+1 too, since `combat.c` reads the record only at the arrival) and `buer_block`: a door goal with no plan switches
Buer's wheels on beside the bomb block nearest the door that is in their reach (the block under him, beside him, one up
and two out), and keeps them out; while they are out the plan treats bomb blocks as open (a reforming block, 0x18,
closes again within seconds). Legs `p11*` in `tools/spikes/soma-pickups/walk.py`.

### 30.1 The legs (VERIFIED, run; logs in `build/soma-pickups/walk/<leg>/`)

| Leg | Pokes; start | Walked | Ended |
|---|---|---|---|
| `p11s1a` | level 1; 1/6 by its door 15 | 1/7, 1/8, 1/45, 1/13 (HP 320 to 230) | 1/13 (4, 8): no plan to door 29 (1/12) |
| `p11s1b` | level 1; 1/12 by its door 27 | 1/16, 1/15 (HP 291) | 1/15's east hatch (door 75, to 1/35) stays shut: the stabilizer's parasite (0x2B) at (27, 5), no place to throw from |
| `p11s2d` | level 1, HP; 2/0 by its door 2 | 2/3, 2/31, 2/8 and its pad (MARS's bit 4, Buer): HP 3000 to 2920 | done |
| `p11sec` | HP; 2/5 by its door 13 | up the shaft to the level-1 hatch (door 58) at row 18; then (door 60 named) jumps from (8, 13) to the ledge (12, 9) | no plan: the jumps miss the ledge, as round 4's 19 px rises |
| `p11s2a` | level 1, Buer; 2/0 by door 2 | Buer's wheels at the nearest bomb block (18, 12), not the tunnel's | dead at level 1 (round 4: so) |
| `p11s2ahp` | + HP | to (25, 38), beside the tunnel's mouth (27, 38) | the tracer's 110 s limit (load 39): not concluded |
| `p11zaz` | level 1, HP, Buer; 2/13 by its door 31 | Buer's wheels break the bomb block (5, 10) in 4 frames | no plan: the way on is a one-block opening (5, 10) into the one-wide shaft at column 4 (slide in, then fall) |

### 30.2 What stops him, by owner (24.2 brought up to date)

1. **1/14's gate** (round 4's first): **not in the way any more.** The Charge Core-X is reached round it (1/7 ... 1/37,
   29.2); the gate's switch is on its west, so from the east it asks for his Wave Beam (logic). VERIFIED (model; gate
   read from the room's sprite list).
2. **1/10 and 2/32, the blocks under his feet** (round 4's): beam blocks (1/10's 2 x 2 at (10-11, 11-12), clip
   `SHOT_BLOCK_NEVER_REFORM` kinds; 2/32's at (5-8, 27-28), `SHOT_BLOCK_NO_REFORM` kinds; VERIFIED, read), so the dive
   kick's; and so are the floors on both of the model's ways down to Zazabi (2/19's (10-13, 19-22), 2/17's (34-35 and
   39-40, 11-12)). **Lane O2 has built the kick's breaking** (7d246c3), and it opens both of the walker's blocks
   (VERIFIED, a scratch probe on an image of this branch merged with 7d246c3, SHA-1
   880b5a93568bbb6635cac2d7acb40c3c7f374ffb, not kept: Malphas and Kicker Skeleton poked, a double jump, DOWN+A):
   **1/10**: standing on the 2 x 2 (10-11, 11-12), one kick breaks all four blocks and he drops to (11, 15);
   **2/32**: the pit is four rows of beam blocks (5-8, 25-28); from its top the kick carries him forward into the
   gap at (5, 25), the next two kicks break (5, 26) and (5, 27), and he falls through the pit's left column to row 38.
   Left: **lane P** (a walker rule: the kick aimed at a block under him; it moves forward 4 px a frame, so the take-off
   is up and behind it), and Kicker Skeleton itself, which the seed puts behind the kick (29.2).
3. **2/0's tunnels** (round 4's): the bomb block at door 32's mouth (27, 38) is Buer's, and the walker now has a Buer
   rule; the leg reached the mouth and was cut by the time limit (not concluded: **lane P**, run again on a quieter
   machine). The Power Bomb tunnel (door 3) is not on the model's way to Zazabi.
4. **2/13** (round 4's open item 7, "the blocking kind not read"): two bomb blocks, (5, 10) and (6, 14), on the way down
   from the top door (read by the model; Buer broke the first in play). What stops the walker now is its own plan: a
   slide through a one-block opening that drops into a shaft. **Lane P.**
5. **2/5's jumps rise 19 px** (round 4's): met again on the way to the security room's upper door 60 (from (8, 13) to
   the ledge (12, 9)); the shaft itself was climbed to the level-1 door 58. The cause is still not found (the ledges
   are wet ground, a solid floor in Fusion's table; HP does not fall, so no hit). **Lane P.**
6. **1/13's gap** (new): from the upper-left door the way is a double-jump crossing of five blocks at row 6 (the model:
   a double jump carries him about 7 blocks, INFERRED from `soma.c`'s figures); the walker's jump plan finds none.
   **Lane P.**
7. **1/15's stabilizer** (new): its white hatch waits for the parasite at the top of the room; the walker finds no
   place to throw from below. **Lane P** (a jumping throw at that height), ASSUMED a player can.
8. **Damage at level 1**: 2/0 kills him (`p11s2a`), 1/7-1/8 cost 90 HP, the Sector 2 data room's way 80 with HP poked.
   **Lane E** (balance), as round 4.
9. **Zazabi (2/18) not reached by keys.** By the model its ways need the kick (2); by keys the walker stops at 4 first.
   **Lane O2** then **lane P**; the fight is lane B's.

## 31. Round 5's lane P: state at the commit, and what is for the lead

- **The suite** in the lane's worktree, `make test JOBS=10` (other lanes' suites running, load average about 40):
  **235 unit tests OK** (222 and 13 new in `tests/test_soma_logic.py`), **280 emulator checks PASS**, none skipped
  (VERIFIED, run). No emulator check added (`soma-canisters-a` gained step `sign`; `soma-boss-megax`'s `place`
  changed); the count lines are lane I's.
- **Mutations**, each run and each FAIL (VERIFIED): `soma-canisters-a` `sign` (28); `soma-boss-megax` `place` (29.4);
  the logic's tests against round 4's `soma_logic.py` (29.4).
- **Images** (VERIFIED, built at the commit): `make samus-mode` eaf30bd9dba9848bc366f81443bc0da667f90475 (changed by the
  sign's code, `SOMA_PICKUPS` only); `make demo` 0c45ac0da21f1e0e33e4d82e457bbb01d0e6c373, the same as round 4's
  (`m8-soma-mode.md` 65.12): the change is inside `#ifdef SOMA_PICKUPS`.
- **For lane I at the merges**: `soma_logic.py` `WAVE_BUILT` takes each of the twelve Wave Beam souls lanes O and O2
  build; `DIVE_KICK_BREAKS` is already True (lane O2's 7d246c3; the logic needs Kicker Skeleton and Malphas for it). `soma_boss.py`'s `heavy_spot` and `place_mutation` (lane B's file) changed here.
  Notes: the shared notes folder, `lane-P-r5.md`.
- **For the lead** (each a Reading or a finding; nothing chosen):
  - the sign standing aside keeps its song and the 60 frames' stop, only the word and the sparkles stand aside (28);
  - the Sector 4 end of the Sector 4-5 tube: by this round's model its ten Speed Booster blocks are a wall beside his
    way (Black Panther), not a column struck from below (round 4's Hippogryph); unmeasured, unchanged (29.3);
  - in the logic Zazabi needs the dive kick's beam blocks (or flight), although the lead reached Zazabi in play: the
    model is strict where his reach is not known (29.2);
  - Kicker Skeleton (row 79, Sector 4 room 15) is placed behind what only the kick opens, by the model; with it from
    New the seed reaches Zazabi and 106 rows before Mega-X (29.2);
  - the walker's list by owner (30.2): lane O2 the kick on beam blocks; lane P its jump, slide-drop, throw and 2/5's
    jumps; lane E the damage at level 1.

## 32. Round 5's notes: a canister breaks by his hit, not by his touch

The lead's note of 2026-11-20 (`00-lead-directives.md`): "Canisters break by touch, ideally they would break by hit";
the directives' reading: "Canisters break by a hit (his swing, thrown weapons and souls), not by touch." None of round
5's other branches touched it (VERIFIED: their diffs from 2e543ba searched).

### 32.1 Read first

- **Fusion's tank touch** (mf `BgClipCheckTouchingTransitionOrTank`, 0x0806C138, read; disassembled on the bare MARS
  base, VERIFIED): four probe points of his body (Samus's); a tank block's behaviour picks a room slot from MARS's
  table (0x083C93F0: behaviours 0x24, 0x25, 0x26 slots 2, 1, 3, the same for 0x2A-0x2C, none for 0x27-0x29; read on
  both MARS bases); then `MinimapCheckIsTileVisited` (the call at 0x0806C3B0, the same eight bytes on all three
  bases); then `gCollectingTank`, `LastTankCollected`, MARS's `ObtainMinorLocation` (lane P's `soma-pk-tank`), the
  time stop (96) and MARS's box (`SpriteSpawnPrimary(0x21, ...)` at 0x0806C446, its message from `LastAbility`).
- A **revealed hidden tank** is a tilemap clip value (0x801C + its slot, MARS's `RevealTank`), whose behaviour comes
  from Fusion's `sClipdataTilemapBehaviorTypes` (0x083BE3A0: 0x1C-0x1E are 0x25, 0x24, 0x26; read on all three bases).
- **His attacks on blocks** all go through Fusion's `ClipdataProcess` with an action (read: `soma.c`, `combat.c`,
  `reds.c`, `souls.c`): a beam's (his swing's cells and points; lane O2's dive kick), a missile's (spears, thrown red
  souls), a bomb's (Buer's wheels), a Power Bomb's (Mandragora, Bomber Armor), the speed booster's (Black Panther's
  dash, Hippogryph's rise) and the Screw Attack's (the Giant Ghost's body). His swing's own box (`weapons.c`
  `struct Ws`) passes to Fusion only the cells that hold a block, so the air cell of a canister's upper half is not.

### 32.2 Built (`src/soma/pickups.c`, patch `soma-pk-touch`; `numbers.h`, a line each in `reds.c`, `souls.c`, `soma.c`)

- **The touch:** `soma-pk-touch` puts `soma_pk_touch` in place of the visited test: the same call, but no for the spot
  block of a standing canister of his (a canister spot of the seed while he is the hero, not broken, its block a tank
  MARS's touch would take). An item, weapon or armour spot (Aria's icon, not a canister) is still taken by the touch.
- **The hit:** `numbers.h` renames the unit's `sa_ClipdataProcess` to `soma_pk_clip` in images with `SOMA_PICKUPS`
  (`reds.c` and `souls.c` now include it): a call with a beam's, bomb's, missile's or Power Bomb's action on either of
  a standing canister's two blocks (its spot and the one above: it stands 16 x 32 on the spot's foot, P12) strikes
  it; so does his swing's live box overlapping them. **Reading** (mine): the speed booster's and the Screw Attack's
  actions are his body (Black Panther, Hippogryph, the Giant Ghost), a touch, so they do not.
- **The taking,** at the start of his next update (`soma.c` `soma_update` calls `soma_pk_step`, marked lane P), where
  his touch's taking ran before: what MARS's touch does from 0x0806C3B8 on, with the spot's block, unless a tank is
  being taken or the room bars it; the box spawned as MARS spawns it. **Reading:** the visited test is not asked (he
  can strike what is on the screen before he has walked into its map tile). The box's text comes once the break's
  preparation is done (P7's `cb_prep`, about five frames) and his record's commit to the kernel on the first frame
  after his attack (from his update or his draw, one a frame); whatever is left is done when MARS's box draws its text
  or goes away, so an exit always stores what he took. Measured (`soma-canister-break`'s late frames): all at once on
  a frame of his attack Fusion ran one frame late; so did the commit alone on the frame after, and the text of five
  names during the preparation; with the touch (the mutation `touch`) none.
- **The souls leave** away from where he is (Aria's rule, `cvaos sub_0804459C`) when he struck it from further than
  HIT_REACH (40 px); nearer, as before (HIT_REACH behind him along his facing, 16.3).
- **RAM:** `struct Ht`, IWRAM 0x03006520-0x03006534 (lane P's round-2 reserve after `struct Cn`). `make demo` unchanged.

### 32.3 Checked

Every check that took a canister by walking onto it now strikes it (`emu_checks/soma_pickups.py` `strike`: three
frames on its spot, which must not take it, then a block beside it, facing it, and B; the walker's `tank` goal and
`soma-quarantine-bay` swing once he has stood three frames in its block). **`soma-canister-break`**: Main Deck room
73's canister taken by his swing (`struct Ht`: by his swing's box) after six refused touches; Sector 1 room 52's by
the Winged Skeleton's spear thrown from two blocks off (by a block test of his with a missile's action); both breaks,
puffs, souls, songs and boxes judged as before. **`soma-canisters-a`, `-b`**: all 23 canisters taken by his swing,
none by his touch; the sign step kills facing away from the canister. `soma-pickups-playtest`, `soma-pickup-box`,
`soma-quarantine-bay`, `soma-walk`: as before, by the swing. **Mutations** (VERIFIED, run, each FAIL): `touch`
(`SOMA_MUT_PK_TOUCH`: taken by his touch, a hit does nothing, as before round 5) in `soma-canisters-a` (25 problems:
every canister taken by his touch) and in `soma-canister-break` (6: Main Deck 73's taken by the touch, Sector 1 room
52's not by the spear).

### 32.4 For the lead

- **Readings:** Black Panther's dash, Hippogryph's rise and the Giant Ghost's body (his body) do not break a canister;
  the map's visited test is not asked of a hit; the canister breaks on the frame after the hit (his next update).

## 33. Round 5's notes: Galamoth at work once got

The lead: "Galamoth needed to be unequipped and re-equipped after getting it to get it to work". Read: Galamoth's flag
(`soma.c` `struct Water` +1, which `life.c`'s protection and `xpar.c`'s blue X read) is set by `combat.c` `sc_resolve`
at the arrival and when his page closes after a change; a pickup made the soul his and switched it on (Aria's own
rule, `give`) and worked out his abilities again (`soma_hero_abilities`), but not that flag (VERIFIED, read). Built:
`combat.c` `sc_galamoth` (only with `SOMA_PICKUPS`, so `make demo` is unchanged), called by `give_all` when an ability
soul came: the flag from the record as `sc_resolve` reads it, nothing else of what he wears.

**Checked** (`soma-pickup-box` step `galamoth`, VERIFIED, run): Galamoth got at Mega-X's Core-X (MARS's major path),
the box closed, his page never opened: the flag 1, and 60 frames of heat (the room's effect poked as `soma-hazard` does)
take nothing. **Mutation** `late` (`SOMA_MUT_PK_GALAMOTH_LATE`: the flag only from his page, as before): the flag 0,
the heat took 18 HP in 6 ticks; FAIL (VERIFIED).

## 34. Round 5's notes: Sector 5's Kagos gone with Mandragora

The lead: "The Kagos in Sector 5 are supposed to be gone if you have Mandragora (PBs)". Read first, as the coordinating
session asked, the rule for Samus with Power Bombs (VERIFIED, read in `ref/mf`, `ref/mars-fusion-asm` and the room data
of both bases; a scratch script printed the rooms' placements, nothing kept):

- Fusion picks a room's sprite data by its events, the second first. **Sector 5 room 24**: its default data places two
  Kagos ((9, 17) properties 0x02, (9, 30) 0x12), its first (event 0x3A, the Ice Missile download) one ((9, 30)), its
  second (**event 0x42, the Power Bomb download**) none (sprite set 58). Room 8's and room 9's data change with 0x42
  too, without Kagos; on MARS's base room 9 has no event data.
- **MARS answers event 0x42 from her Power Bombs** (`room-states.s` `@@case_42`: `PermanentUpgrades`' Power Bomb bit).
  Vanilla Fusion also takes Save Station South's door 0x2D to room 40 (one Kago) instead of room 39 on 0x42 (mf
  `connection_data.c`; MARS's `room-states.s`: "S5-27 => S5-28"); MARS removed that (`room-27-28.s`: the door a
  plain hatch), so **room 39's Kagos stay for her with Power Bombs**.
- A Kago is hurt only by the Speed Booster and the Screw Attack (and frozen) (mf `sprite_data.c`): a Power Bomb does
  not kill one. So "gone" is room 24's second data.

Built: `soma-pk-event` answers event 0x42 too, while Soma is the hero with a valid record: 1 once his record owns
Mandragora (red soul 37), else 0; MARS's own answer for her. **Readings:** owning Mandragora (not equipping it), as
round 4 read petrification; Bomber Armor, which also breaks Power Bomb blocks (29.1), does not count (the lead named
Mandragora); room 39's Kagos stay, as MARS's do for her.

**Checked** (`soma-kago`, VERIFIED, run): room 24 loaded by Fusion's own room load: Kagos there without Mandragora (the
default data places two; one is seen spawned), none with Mandragora, none with Mandragora and Catoblepas (the second
data wins over petrification); room 39 and room 24 with the petrifying souls as round 4. **Mutation** `pb`
(`SOMA_MUT_PK_KAGO_PB`: MARS's answer, her Power Bombs): room 24 keeps its Kago with Mandragora; FAIL (VERIFIED).

## 35. Round 5's notes: the slide breaking beam blocks, in the logic

The lead: "Make slide break beam-breakable blocks"; lane E builds the move and the logic counts it once lane E says it
is built. **Lane E built it** (eada874 on `claude/r5-engine-ac1797`, not yet merged: `combat.c` `sc_slide_blocks`, the
beam blocks of any kind, mf behaviours 16-21 and 27-31, a frame's slide ahead of his front edge at his feet's row; other
blocks stay walls; its check `soma-fixes-1118` step `slide`, mutation `slide`) and said so on 2026-11-20, so
`tools/soma_logic.py` has `SLIDE_BREAKS = True` (the commit after 35b5402).

- **Measured first** (`tools/spikes/soma-pickups/tunnel.py`, VERIFIED, run): Main Deck room 14's only way across is a
  one-block passage six blocks up through a pillar, with two beam blocks two and three blocks in. Held in the air at
  its mouth facing it, one swing of the Knife (his weakest weapon) broke both; the Winged Skeleton's spear broke both
  from there and from a block further back.
- **The rule:** a beam block met sliding in a one-block passage is passed by any hit when a place with room for him
  upright lies within `SWING_REACH` (3) blocks back along the row; deeper, by his slide once built (Skeleton Blaze;
  the Giant Bat's form is not a slide), by Buer's wheels or by the Giant Ghost's body (Fusion breaks a beam block with
  a bomb's or the Screw Attack's action as with any other: mf `block.c` `BlockCheckClipdataAction`, read).
- **What it says of the seed** (VERIFIED, run, with `SLIDE_BREAKS` False and True): unchanged: 44 rows before Mega-X,
  the same three heavy weapons (rows 46, 53, 55); 45 in the whole game; the tube's ends as in 29.3. The passages the
  model meets are opened by the Knife's reach, Buer or the Giant Ghost as well. (Without those, Sector 3 rooms 3 and 6
  hold beam blocks too deep for a swing; the slide now opens them.)
- **Tests** (`tools/tests/test_soma_logic.py`, three new): a beam block five blocks into a passage needs the slide once
  built; one three blocks in is a swing's; the slide needs Skeleton Blaze and `SLIDE_BREAKS`. Against 04ce25c's
  `soma_logic.py` (before these notes) all three fail (VERIFIED).

## 36. Round 5's notes: every soul's text in one banner

The lead: "Can you shrink the text to fit it in one banner or does it have to be two banners sometimes?"

### 36.1 Measured first (Aria's fonts read from the ROM; VERIFIED)

Aria's small font (its menu lists': 8 rows a glyph, a space 4 px, "a" 6) is as wide as its large one and narrower than
Fusion's (a space 6, "a" 8). Every description of the 120 souls fits two rows of 224 px in it, keeping Aria's line
breaks or not; so do every item's, weapon's and armour's (137). Of the souls, 65 already fit Fusion's box (the name and
one line) and stay as they were; 55 went to a second page: in the small font 43 take one row, 12 two. Items, weapons
and armour: 79 as they were, 46 one row, 11 two. The widest row is 223 px (Devil; Gold Ring). Sector 3 room 35's
canister, whose five names Fusion's font cut to four and " +1", fits in three small rows. **None needs a second banner.**

### 36.2 Built (`src/soma/pickups.c` `small_line`, `srows`, `srow`; `tools/soma_pickups.py` `box_small`, `small_pixels`)

- Text that Fusion's font would put on a second page (one thing's description) or cut short (a canister's names) is
  drawn in Aria's small font: two rows of 8 px in each 16 px line of the box, each row centred and word-wrapped to
  224 px, one row in the line's middle; the glyphs in colour 2 (Fusion's glyph body) with a shadow one pixel right and
  down in colour 3 (its outline's), on the fill. One thing: its name stays on the first line in Fusion's font, the
  whole description small in the second. A canister: every name, small, over both lines. Drawn into Fusion's line
  buffers when MARS's `RenderMessage` comes to that line, which then draws an empty one. No OBJ tiles, rows or RAM
  beyond `struct Ht` +0xE, +0xF.
- **Reading** (mine, for the lead): only what does not fit is made small; what fits stays in Fusion's font (the name
  always). The other way, every description small, is one line.

### 36.3 Checked (`soma-pickup-box`, VERIFIED, run)

Every box is one page. The Sherman Ring's ("Increases experience points when you walk" / "wearing this ring.") and
Galamoth's ("Resist the effects of cold and heat", one row) descriptions are drawn small (`struct Ht` +0xE 1): the
box's OBJ tiles for the second line hold, pixel for pixel, what `tools/soma_pickups.py small_pixels` draws from the
ROM's small font; the line's tag is 0; Malphas's fits and stays in Fusion's font (0). A new spot, `five`: Sector 3 room
35's canister, all five names small over both lines ("Giant Skeleton, Quezlcoatl, Gladiator" / "Manticore, Demon
Lord"), every pixel of both lines as modelled. The other checks that read the box read the same logical lines from
`TX` as before. **Mutation** `two` (`SOMA_MUT_PK_TWO_BANNERS`: a second page, names cut, as before): the ring's box two
pages, Galamoth's two, the five names cut to four and " +1"; FAIL (VERIFIED, 12 problems).

### 36.4 For the lead

**None of the souls' texts needs a second banner now** (nor any item's, weapon's or armour's): the 55 souls'
descriptions that took two pages fit the second line in Aria's small font (43 in one row, 12 in two rows of 224 px;
the widest row 223 px), and the one canister whose names were cut shows all five.

## 37. Round 5's notes: lane P's state at the commit

- **Pieces** (the lead's notes of 2026-11-20, each with its check step and mutation, VERIFIED): canisters break by his
  hit (32: `soma-canister-break`, `soma-canisters-a`, `-b`; mutation `touch`); Galamoth at work once got (33:
  `soma-pickup-box` step `galamoth`; `late`); room 24's Kagos gone with Mandragora (34: `soma-kago`; `pb`); the slide in
  the logic, counted since lane E built it (35: three unit tests, all failing against 04ce25c); every soul's
  text in one banner (36: `soma-pickup-box`; `two`).
- **The suite** in the lane's worktree, `make test JOBS=10` (other lanes' suites running, load average 45-65): **238 unit
  tests OK** (3 new in `tests/test_soma_logic.py`); **280 emulator checks PASS**, 279 in the run and `fusion-elevator`
  on a rerun (its runner hit the wall-clock limit under the load; it builds neither the hero units nor the pickups)
  (VERIFIED, run). No emulator check added (steps and spots added to `soma-canister-break`, `soma-canisters-a`, `-b`,
  `soma-pickup-box`, `soma-kago`, `soma-quarantine-bay`); the count lines are lane I's. The five new mutations were
  run again on the final build: each FAIL (VERIFIED).
- **Images** (VERIFIED, built at the commit): `make samus-mode` a10033d530145d119773864571dd38b6c33ccd0f; `make demo`
  0c45ac0da21f1e0e33e4d82e457bbb01d0e6c373, unchanged (every change is inside `#ifdef SOMA_PICKUPS` or in the checks).
- **RAM**: IWRAM 0x03006520-0x03006534 (`struct Ht`, lane P's own reserve). The coordinating session's
  0x03006DA0-0x03006DBF is not used.
- **For lane I at the merges**: `numbers.h` renames `sa_ClipdataProcess` under `SOMA_PICKUPS`, and `reds.c` and `souls.c`
  now include `numbers.h` (a line each; a new file that acts on blocks should include it too); `soma.c` calls
  `soma_pk_step` before `sc_tick`; patch `soma-pk-touch`; a lane whose check walks onto a canister must swing at it
  (`emu_checks/soma_pickups.py` `strike`); `soma_logic.py` `SLIDE_BREAKS` is True (lane E's eada874, to be merged
  with it). Notes: `lane-P-r5.md` in the shared notes folder.
- **For the lead**: the Readings of 32.4 (his body's souls do not break a canister; the hit is not asked the map's
  visited test; the break the frame after the hit), 34 (owning Mandragora; Bomber Armor not counted; room 39's Kagos
  stay, as MARS's for her) and 36.2 (only what does not fit is made small); none of the souls' texts needs a second
  banner (36.4).

## 38. Round 6: a new Soma starts with Kicker Skeleton

The lead (2026-11-20, `00-lead-directives.md` "round 6's questions answered"): "Start Soma with Kicker Skeleton for now
so I can experiment with the movement".

- **Built** (`tools/soma_pickups.py`): `START` is Grave Keeper and Kicker Skeleton (ability soul 3);
  `kicker_from_new` takes Kicker Skeleton out of the canister that held it (row 79, Sector 4 room 15 (44, 5)), which
  keeps Shadow Knight, Fish Head and Poison Worm in their order, no other row moving (as the Ice Missiles' two left
  theirs, `m8-soma-mode.md` 61); `placement(kicker_start=False)` gives the table before it (the checks' mutation).
  `gen` rewrote `seeds/soma-pickups.json`: its comment, `start` and row 79 changed, nothing else (VERIFIED, diffed;
  lane C's Charge Core-X row `["special", "Charged Swing"]` kept); `check`: 119 souls each given once, two from New
  (VERIFIED, run).
- **Kicker Skeleton's old spot** holds the canister of the other three. **Reading** (mine, for the lead): nothing else
  is placed there; a canister of three souls, as Sector 2 rooms 25's and 50's since 2026-11-19. Vjaya, which the seed
  gives nowhere since B1 (lane C's Reading), could take a spot instead; not done (a placement for the lead).
- **His record from New** (the Aria unit writes the seed's `start` after Aria's new game, as for Grave Keeper, 18):
  `start_writes` gives `+0x136 = 0x01`, `+0x137 = 0x10`, `+0x13A = 0x09` (Grave Keeper's and Kicker Skeleton's owned
  nibbles, both switched on). On the station his abilities are 0x09: the back-dash and the kick (the kick asks for a
  double jump first, the lead's rule of 2026-11-19, so it acts once he has Malphas at the Quarantine Bay). New helper
  `start_abilities(seed)`: what the start switches on, read by the checks below instead of "1".
- **Checked** (VERIFIED, run on this branch): `soma-pickups-playtest` step `start`: the seed's `start` is Grave Keeper
  and Kicker Skeleton; at the station both owned once and switched on, his abilities 0x09: PASS. **Mutation `kick`**
  (`SOMA_PLAYTEST_MUTATE=kick`: the seed as before, Kicker Skeleton in its canister and `start` Grave Keeper alone):
  FAIL at `start` only (Kicker Skeleton owned 0, abilities 1). `soma-mode` step `moves`: abilities 0x09 on the first
  trip, 0x0B with Skeleton Blaze, 0x09 when it is switched off: PASS. `soma-quarantine-bay`: journey 0x09; taking
  Malphas changes +0x137 `10->11` and +0x13A `09->0d`, nothing else of his souls: PASS (its want of `00->01` became
  the byte with its low nibble set; its docstring had Malphas's nibble at +0x136's low one: it is +0x137's).
  Unit tests (`tests/test_soma_pickups.py`, 3 new, 21): the start's byte writes, Kicker Skeleton out of its canister
  with no other row moving, absent or twice refused; against this branch's base `soma_pickups.py` (8a5d426, lane I's
  round-6 integration merged into m1) the three fail (VERIFIED).
- `make demo` is unchanged by this (no `src/` change); `make samus-mode` changes (the seed's `start` and row 79).

## 39. Round 6: the Powamps in the logic, passed by Killer Mantle

The lead (2026-11-20): "Killer Mantle: One-shot kill on: ... Powamp (relevant for logic)". Lane O built the kill
(`m8-soma-souls.md` 41.4: `combat.c` `attack_box`, `sight.c` `MANTLE_IDS`, primary sprite 0xBD).

### 39.1 Read first: where Powamps are and what they do to Samus

- **Placed** (`soma_logic.py room_sprites`, every sprite list of every room, read on the vanilla ROM and both MARS
  bases: the same four rooms and blocks on all three, VERIFIED): Sector 4 room 3 (four: three in one-block notches
  under the three one-block passages through the pillar that splits the room, rows 7, 11 and 15, and one at the lower
  floor's end), room 19 (two, on the floors of two-block-tall corridors, (16, 6) and (10, 18)), room 35 (seven, in
  the open water shaft; vanilla's are hidden until an X makes them, slot bit 7, mf `sprite.c SpriteInitPrimary`;
  MARS makes them start spawned: `mars-fusion-asm` `room-edits/sector-4/room-23.s`, its CHANGELOG "Powamp Shaft Powamps
  no longer require X to spawn") and room 36 (one, at (23, 13), in a notch under the one-block passage of row 12, the
  only way between the room's upper door 85 and its lower doors 91 and 92). VERIFIED, read.
- **What a Powamp does** (mf `sprites_AI/powamp.c`, `sprite_util.c`, `data/sprite_data.c`, read): it stands on its
  block's bottom, 0.75 blocks to each side of its middle; at rest its box is 0.3125-0.8125 blocks above its foot; with
  Samus near (5 blocks across) it rises to 2.1875 blocks (measured below: its box top -140 sub-pixels, 35 px). Its
  touch (`SSC_E`) pushes her out of it sideways and hurts her unless she screw-attacks, speed-boosts or pseudo-screws;
  it has 1 health and is hurt only by the speed booster and the screw attack (`WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK`), or
  frozen. So a risen Powamp is a wall in a passage: in 4/3's and 4/36's one-block passages (where she is a ball) and in
  4/19's two-block corridors. INFERRED from the code read; not measured with Samus.
- **MARS's logic** (what its generator asks for a Powamp) is **not read**: none of the local clones holds it
  (`mars-patcher-py` is the patcher, with the location list, the minimap edits and the seed schema; `mars-fusion-asm`
  the base patch; VERIFIED by search). Getting it means a download (the lead's approval).

### 39.2 Built (`tools/soma_logic.py`)

- **A Powamp is a wall** in its block and the two above (`POWAMP_UP` 3: its risen box) in every walk of its room,
  until the walk reaches where his kit kills it (`powamp_killed`); then the room is walked again without it, until no
  more is killed. The rooms' Powamps come with the station (`W["powamps"]`), and a room with one keys its walk's cache
  on `mantle`, `screw` and `speed` (`room_uses`).
- **Killer Mantle** (`GATE_SOULS["mantle"]`, Aria's red soul 52, `KILLER_MANTLE`): from a cell where he stands tall
  one to three blocks before its column (`MANTLE_AHEAD`), with his feet in its foot's row or the row below
  (`MANTLE_ROWS`). The cape's boxes (Aria's soul graphics entry 26, animation 0, frames 2-6, read from the user's Aria
  ROM as `reds.c frame_box` reads them: together 15-46 px ahead of his middle, 21-33 px above his feet) meet the risen
  Powamp only from below its foot; **measured** on 4/36's Powamp (`tools/spikes/soma-pickups/powamp.py`, mars base,
  VERIFIED): killed with his feet 1 px above its foot and 15, 20, 24 and 28 px below it, from three blocks before its
  column and from one; **not** with his feet 31 px below (standing two rows below its foot's row: the boxes alone said
  yes by 2 px, so the measurement set `MANTLE_ROWS` to the next row only); not from the floor of the shaft beside the
  passage (17 px above its foot, facing it two blocks off); the Winged Skeleton's spear never hurts it. Its box rose to
  35 px each time.
- **The Giant Ghost's body** (`screw`) from any cell beside its blocks, sliding too, and **Black Panther's dash**
  (`speed`) from a cell where he stands tall beside its column: `combat.c screw_touch` kills a sprite whose damage
  weakness is the speed booster and screw attack alone (the Powamp's, as the Ripper's), for the ghost's body and the
  dash (lane R). **Reading** (mine, for the lead): his Screw Attack and Speed Booster pass a Powamp as hers do.
  INFERRED from the code; not measured on a Powamp.
- **Not counted** (for the lead): freezing it at rest (Catoblepas and Cockatrice freeze a sprite weak to freezing; a
  Powamp frozen in its notch would leave the passage open), as Samus might with the Ice Missiles; the model never
  counts a freeze.

### 39.3 What it changes, and the checks

- **4/36's Powamp** is the one that matters to the seeds: with Killer Mantle it is killed from the column below the
  passage's west end (x 20, rows 13-14), so the lower half reaches door 85; Black Panther cannot (the passage is one
  block); from the shaft at the east end the cape passes over it. **4/3's** three in the pillar: from the room's right
  half the cape meets the two at x 20 from x 23; from the left half only the middle one (x 19), from x 16. The ghost's
  body passes all of them.
- For round 5's seed (Kicker Skeleton in its canister), the Powamps take row 86 (Sector 4 room 38's canister) and six
  rooms (4/12, 4/18, 4/19, 4/35, 4/38, 4/47) from the walk before Mega-X: 43 rows instead of 44 (VERIFIED, run): its way
  went 4/3, 4/36 and past the Powamp, with Black Panther and no Killer Mantle. For this round's seed it changes nothing
  (41).
- **Checked:** unit tests (`tests/test_soma_logic.py`, 6 new in `TestPowamps`): a corridor blocked with no killer and
  by nothing else of his, passed by each of the three; the cape's reach cell by cell (`powamp_killed`); the passage
  over a notch (the ghost yes, the dash no, the cape from the column below); the cape not from above its foot; Killer
  Mantle in the kit and the cache key. **Mutations** (`tools/spikes/soma-pickups/logic_mutations.py`, VERIFIED, run;
  each fails tests): `mantle` (the cape kills nothing: 3 fail), `nowall` (a Powamp is no wall: 3), `above` (the cape
  from above its foot too: 2). Against the branch's base `soma_logic.py` (8a5d426) all 8 new tests of 39 and 40 fail.

## 40. Round 6: the charged swing in the logic (B1)

The lead (2026-11-20): "Let's try the charged swing ... Use variant B1 on next playtest"; the directives: the Charge
Core-X's spot gives the charged swing in place of Vjaya, "so the randomizer places it where MARS places the Charge
Beam"; heavy weapons stay as they are (their swing already counts as charged). Lane C built the unit's part and the
seed's row (`m13-charged-swing.md`; `["special", "Charged Swing"]`, kind 8).

- **Built** (`tools/soma_logic.py`): `NEEDS["Mega Core-X"]` is now "heavy weapon or the charged swing";
  `charge_rows` lists the rows gathered before Mega-X that give either (a heavy weapon, Aria's class 1, or
  `CHARGED_SWING` = `("special", 0)`); `check` prints them by row ("Charged Swing" by its name). **Reading** (mine,
  for the lead): Mega-X, the Charge Beam's boss, asks for his charge beam, which is now either.
- **What else the charge beam opens:** nothing else in the model. Fusion has no block only a charged beam breaks (the
  model's block kinds, `kind_of`, from mf `clipdata.h`); the enemies a light swing cannot hurt (Fusion's charge-only
  ones, `port-soma-combat.md` 1.2) and the SA-X's monster (lane S: only charged strikes hurt it) are not in the model;
  the monster comes after Mega-X in the story, so a seed that meets Mega-X's rule gives a charged strike before it
  (INFERRED).
- `soma-boss-megax` step `place` takes the tank rows of the list only (the charged swing's row is an ability spot):
  with this round's seed the logic finds row 63, 2/9's Broadsword, again, so `place` takes it there (round 4's
  `HEAVY_SPOT`); its mutation `place` (every heavy weapon walked before Mega-X traded for a sword) still leaves no tank
  row and fails, while `check` itself passes on the charged swing.
- **Checked:** unit tests (`TestChargedSwing`, 2 new): the charged swing meets the rule with no heavy weapon, and both
  are listed by row with the room test; mutation `nocharge` (the charged swing another thing: 1 fails).

## 41. Round 6: the logic's answer for the playtest seed (Kicker Skeleton from New)

`python3 tools/soma_logic.py check` on `seeds/soma-pickups.json` as now (VERIFIED, run; about 15 s with the Powamps'
walks): **the rule holds.** Before Mega-X he gathers **106 rows** in 320 rooms, MARS's levels 1-4, Zazabi (the Giant
Bat, row 5), Malphas (49), Black Panther (Serris, 6), Hippogryph (Yakuza, 12) and Killer Mantle (Sector 5 room 33's
canister, row 119); the kick from New (with Malphas) opens the beam blocks under his feet on the ways to Zazabi
(29.2). Mega-X's rule is met by **the charged swing** (row 3, the Charge Core-X) and **seven heavy weapons**: row 13
Joyeuse (Nettori), 46 Yasutsuna (Main Deck room 57), 53 Bamboo Sword (Sector 1 room 17), 55 Tallhammer (Sector 1 room
32), 60 Hammer (Sector 1 room 50), 63 Broadsword (Sector 2 room 9) and 120 Claimh Solais (Sector 5 room 36). Round 5's
count with Kicker Skeleton from New (29.2: 106 rows, levels 1-4, Zazabi, seven heavy weapons with the Broadsword and
Joyeuse) stands with round 5's slide (`SLIDE_BREAKS`) and this round's Powamps counted: the same 106 with or without the
Powamps, and with or without Killer Mantle (the rooms behind 4/36's Powamp are reached by 4/35's shaft). Over the whole
game (no stop at Mega-X) 107 of the 123 rows; not reached by the model: rows 9 and 11 (Sector 5's data room), 17
(Ridley), 22, 26, 28, 39, 56, 59, 61, 73, 74, 75, 100, 101 and 105. The Sector 4-5 tube's ends (`tube`) read as in
29.3.

**A caution on `route`** (found here): it prints the way with the whole kit gathered before Mega-X, the Giant Bat's
flight included, so its way to Zazabi (2/24, 2/56, 2/57, 2/32 ...) climbs 2/32's tall shaft by flight, which comes
after Zazabi. The first way, the gather replayed round by round (VERIFIED, run; a scratch script, not kept): round 4 of
the gather, with the Slime, Buer, Skeleton Blaze, Malphas, the kick, his Wave Beam and level 1, reaches 2/18 by
2/29, 2/2, 2/1, 2/37, 2/0, 2/27, 2/28, 2/13, 2/14, 2/19, 2/40, 2/39, 2/17. A `route` that prints the first way is for
the next round (lane P).

## 42. Round 6: the walker on toward Zazabi (the kick, the drop)

The plan (`m8-orchestration.md` 14.3, lane P: "the walker on past Zazabi"; 30.2's list). The legs ran on this branch's
playtest image (`make samus-mode`, SHA-1 c3be85464f7b09b339678447496414a0fed07719: Kicker Skeleton from New), one
tracer session each, with Malphas's double jump poked (his abilities 0x0D, then 0x0F with the slide given), MARS's
level 1 and HP 3000 poked as in round 5 (the route, not the balance). Legs `r6*` in `tools/spikes/soma-pickups/walk.py`;
logs in `build/soma-pickups/walk/<leg>/`.

- **Built in the walker** (`tools/emu_checks/soma_walker.py`): `kick_block`, tried after `spear_block` and
  `buer_block` when a door goal has no plan: a beam block under a block he reaches (the one nearest the door), stood
  on and centred, a jump, the double jump once the jump falls, DOWN+A with no direction once that falls (the kick
  straight down: its box 12 px wide under him, `souls.c dk_blocks`), again while he lands on another beam block, at
  most 12 kicks; only with his abilities' kick and double jump bits (`KICK_BLOCKS` switches it). And a slide that
  ends over a drop (`edges`, `SLIDE_DROPS`): a one-block passage whose far end opens over a shaft is a slide to the
  floor at the shaft's foot (2/13's opening at (5, 10) into the one-wide shaft at column 4).
- **The legs** (VERIFIED, run):

| Leg | Start | Walked | Ended |
|---|---|---|---|
| `r6s1` | 1/10 by its door 24 (from 1/9) | no plan to door 84; `kick_block` stands on (10, 10), one kick breaks (10, 11) (behaviour 0x11) and he drops to (10, 15); then door 84 | in 1/40, the Charge Core-X's room (round 4's stop passed) |
| `r6s2b` | 2/19 by its door 42 (from 2/14), Buer and the slide given | 2/19, 2/40, 2/39 by the plan; in 2/17 no plan to door 39, `kick_block` breaks (40, 11) (0x12) and he drops to (40, 18); at door 39 the Gadora (0x91, `PSPRITE_GADORA_ZAZABI`): 23 spears of the Winged Skeleton thrown, none took anything, MP spent | in 2/17 beside Zazabi's door |
| `r6s2c` | as `r6s2b`, the Slime owned and equipped (a poke: the Main Deck data room's, row 1) | as `r6s2b` to the Gadora; the Slime kills it in 4 throws | **in 2/18, Zazabi's room** |
| `r6s2` | 2/13 by its door 31 (from 2/28), Buer, the slide and the Slime | Buer breaks (5, 10) (round 5's stop); the slide out over the drop to (4, 14), on through 2/13 to door 30 | in 2/14 at its door 34 (to 2/19): it stays shut |

- **What stops him now, with owners** (30.2 brought up to date):
  1. **2/14's door 34 and 2/19's door 42** (the model's first way to Zazabi crosses them) are **white hatches**
     (`CLIPDATA_WHITE_DOOR_SLOT_1` on both sides, read from the MARS base, VERIFIED): the walker stood at door 34
     and it did not open (picture `5-door-34.png`). The model counts white hatches as open (29.1: "a white hatch of
     a stabilizer room opens once its parasite is killed: ASSUMED"); 2/14 has no stabilizer. What opens them (an
     event of Fusion's or MARS's) is not read. **Lane P** (the logic: if they open only after Zazabi, the model's
     first way to Zazabi is wrong and another must be found, e.g. 2/32's pit by the kick).
  2. **The Gadora at Zazabi's door** takes nothing from the Winged Skeleton's spear (23 throws) and dies to the Slime
     (4): the logic already gives the Slime first (row 1, the Main Deck data room); the walker's legs must equip it.
     Why the spear does nothing to it is not read (INFERRED: the spear's arc passes the eye, or the eye takes a
     missile only while open; the Slime's ball hits at his own height). **Lane P** (a leg from New with the Slime).
  3. **Zazabi's fight** (lane B) and **past Zazabi**: not walked.
  4. Round 5's other stops (30.2): 1/10 and 2/32's blocks under his feet are the kick's (1/10 walked; 2/32's pit is
     not on the first way); 2/13 walked; 2/0's tunnels, 2/5's 19 px jumps, 1/13's gap, 1/15's stabilizer and the
     damage at level 1 are as round 5 left them (not run again).
- **Checked: `soma-walk-ledge`, steps `1/10` and `2/13`** (in its one session, after the ledge legs; about 15 s more):
  1/10 loaded through door 24: the walker's plan to door 84 has no way; `kick_block` breaks a beam block under him
  (souls.c's counter of blocks the kick broke +1); the plan then takes him through door 84 into 1/40. 2/13 loaded
  through door 31 with Buer and the slide poked: no way to door 30; Buer's block, then a plan whose slide ends lower
  than it starts, and through door 30 into 2/14. PASS (VERIFIED). **Mutations** (VERIFIED, run, each FAIL at its own
  step): `nokick` (`SOMA_WALK_LEDGE_MUTATE=nokick`, `KICK_BLOCKS` False): 1/10 "the dive kick broke no beam block",
  not through; `nodrop` (`SLIDE_DROPS` False): 2/13 no plan after Buer's block, not through.

## 43. Round 6's lane P: state at the commit, and what is for the lead

- **Branch** `claude/r6-pickups-logic-a83be8`: `m1/crossing-prototype` de4fd15 with lane I's round-6 integration merged
  (8a5d426), then 9afb9c9 (38), 307cb46 (39-41), b263df8 (42) and this section. No `src/` change; no RAM taken (the
  round's 0x03006F60-0x03006F7F unused).
- **The suite** in the lane's worktree, `make test JOBS=6`, at b263df8 (other sessions running, load average 15-24):
  **254 unit tests OK** (11 new: 3 in `tests/test_soma_pickups.py`, 8 in `tests/test_soma_logic.py`), **347 emulator
  checks PASS** in one run, none re-run (VERIFIED, run). Also at 307cb46 (before the walker's piece): the same, 254
  and 347/347. No emulator check added: steps added to `soma-pickups-playtest` (`start`), `soma-walk-ledge` (`1/10`,
  `2/13`); `soma-mode` and `soma-quarantine-bay` read his abilities from the seed. The count lines are lane I's.
  Test images removed.
- **Mutations**, each run and each FAIL at its own step (VERIFIED): `soma-pickups-playtest` `kick` (38);
  `soma-walk-ledge` `nokick`, `nodrop` (42); the logic's `mantle`, `nowall`, `above`, `nocharge`
  (`tools/spikes/soma-pickups/logic_mutations.py`, 39, 40); the unit tests against the branch's base files (38-40).
- **Images** (VERIFIED, built on this branch): `make samus-mode` c3be85464f7b09b339678447496414a0fed07719 (the seed's
  `start` and row 79); `make demo` 254435d5e20fc849a58917ba46d651e66362c3e5 (no `src/` change, so as the base's:
  INFERRED, the base's was not built here).
- **For the lead** (each a Reading or a finding; nothing chosen):
  - Kicker Skeleton's old spot (Sector 4 room 15) keeps a canister of the three other souls; Vjaya is given nowhere
    since B1 (lane C's Reading): a spot for it is the lead's to place (38).
  - The Powamps are passed by Killer Mantle where its cape meets them (measured), and by the Giant Ghost's body and
    Black Panther's dash, his Screw Attack and Speed Booster, as hers pass them (Reading, from `combat.c`); a freeze
    is not counted; MARS's own logic for them is not in any local clone and was not read (39).
  - Mega-X's rule takes the charged swing as his charge beam, as well as a heavy weapon (Reading, 40).
  - With Kicker Skeleton from New the seed reaches Zazabi and 106 rows before Mega-X (41); the walker reached Zazabi's
    room by keys from 2/19 (with the Slime for the Gadora), and 2/14's white hatch is the next stop (42).

## 44. Round 6's quick batch: a frozen Powamp in the logic

The lead (2026-11-20, `00-lead-directives.md` "round 6's questions answered; a quick batch"): Giant Ghost and Black
Panther pass Powamps **as built** (39.2's Reading confirmed); **freezing them counts** in the logic.

- **Read first: a frozen Powamp to Samus** (mf `sprite_util.c` `SpriteUtilSamusAndSpriteCollision`, its
  `freezeTimer` branch; `powamp.c`; read, VERIFIED): a frozen sprite is solid to her, whatever its own collision: she
  stands on its top (within 6 px of it), it stops her rising from below and pushes her out at its sides; her speed
  booster passes through it (and a charged spin through a sprite weak to beams, which a Powamp is not:
  `SpriteUtilCheckSamusPassThroughSprite`). A frozen Powamp's
  AI does not run (`Powamp()`: `SpriteUtilUpdateFreezeTimer`, then return), so it keeps the box it had: frozen risen
  (35 px) it is a wall and a platform; frozen at rest (5-13 px over its foot, inside its own block) it leaves the
  passage above a notch open. It is not gone. It rises only with her middle within 5 blocks across of it
  (`POWAMP_SAMUS_NEAR`: x range 5 blocks), so a freeze at rest is made from further off.
- **His freeze** (`combat.c` `ON_FREEZE`: Fusion's Ice Missile's): Catoblepas's clouds and Cockatrice's beam (his Ice
  Missiles, 2026-11-19); the petrify weapon freezes too and stays out of the logic (the lead, 2026-11-19); no Ice
  element freezes (`elements.c`: only the petrify element does). By `souls.c`'s figures (INFERRED, not measured on a
  Powamp): the clouds go about 60-75 px before him, inside its range, so they freeze it risen; Cockatrice's beam goes
  8 + 7 x 32 px down-forward (45-56 degrees below the level), so it freezes it at rest from 5-7 columns off with his
  feet 3-8 rows above its foot.
- **Built** (`tools/soma_logic.py`): kit `freeze` (Catoblepas or Cockatrice) and `freeze_rest` (Cockatrice);
  `COCK_AWAY` (5, 7), `COCK_ABOVE` (3, 8); `powamp_frozen_at_rest`. In a walk, an **unfrozen Powamp is no floor** (its
  touch pushes him off sideways: he neither stands on its cells nor falls into them). **Round 6's first build let him
  stand on an unfrozen Powamp's top** (a model error; it changed no seed's answer, VERIFIED below). With `freeze` its
  cells are a platform; frozen at rest by Cockatrice its wall is its own block only (a platform too).
- **What it says** (VERIFIED, run): the playtest seed's answer is unchanged (41: 106 rows, the same eight rows for
  Mega-X): Catoblepas and Cockatrice are row 9 (Sector 5 data room 1), which the model does not reach. Round 5's seed
  given Cockatrice from New gets 44 rows again (4/36's Powamp frozen at rest from the room's upper floor, row 86
  regained); given Catoblepas, 43 (frozen risen, the passage stays shut). Scratch seeds, not kept.
- **Checked:** unit tests (`TestFrozenPowamps`, 4 new; 38 in `tests/test_soma_logic.py`, 258 in all): an unfrozen
  Powamp no floor, a frozen one a step up to a ledge; the passage over a notch opened only by the freeze at rest (not
  by Catoblepas, nor the cape from above); Cockatrice's places by cell; the freeze souls in the kit (no weapon).
  **Mutations** (`tools/spikes/soma-pickups/logic_mutations.py`, VERIFIED, each fails tests): `slipfloor` (an
  unfrozen Powamp a floor again: 1 fails), `noplatform` (a frozen one no platform: 1), `norest` (no freeze at rest: 2).
  `soma-boss-megax`: PASS (VERIFIED, run at this change). The full suite is lane I's (one for the batch).
- **MARS's logic for the Powamps:** the lead approved downloading it (relayed by the coordinating session, recorded in
  the directives); not downloaded in this piece (see the lane's report).

## 45. Round 6's playtest batch: the logic (the charged swing alone, the dive kick for B.O.X., Bomber Armor)

The lead (2026-11-21, `00-lead-directives.md`): "Dice-kick should be logically required in the rando for BOX and XBOX";
"Add Bomber Armor as an alternate Mandragora. Add it to the logic as another source of Power Bombs"; asked whether
"only the charged shot" reaches Mega-X: "Yes, charged swing only".

- **Built** (`tools/soma_logic.py`): a need is a kit key: `charged` (the charged swing owned) and `kicker` (Kicker
  Skeleton and Malphas's double jump: the dive kick as an attack, whether or not it breaks blocks). `NEEDS` (the spots
  `check` holds a seed to): Mega-X's spot the charged swing (no longer "a heavy weapon or the charged swing", 40), and
  X-B.O.X.'s Wave Core-X the dive kick. The bosses' rooms (`boss_rooms`, `W["boss"]`): Mega-X's (the Mega Core-X's
  room) needs the charged swing; the rooms whose sprite lists hold B.O.X. (`PSPRITE_BOX`: Sector 3 room 23) or X-B.O.X.
  (`PSPRITE_BOX_2`: Sector 6 room 16) need the kick (read on the MARS base, VERIFIED). Such a room is reached but not
  passed, and no spot in it is taken, without its need (`world_reach`, `gather`). **Reading** (mine): a boss's need
  gates its room as its fight does (the room is passed once the boss is beaten). `need_rows` lists what gives a need
  (or "from New").
- **Bomber Armor** (red soul 46, equipped byte 47; lane O's 97931ab: its bomb starts Fusion's own Power Bomb explosion)
  counted for Power Bomb blocks since d14ef30, now for bomb blocks too (a Power Bomb breaks them: mf block.c, a bomb
  block's damage types hold the power bomb's). MARS's event 0x42 (Power Bombs owned: Sector 5 room 24's Kagos gone, 34)
  answers to Bomber Armor too (`pickups.c soma_pk_event_kago`).
- **Geron gates** (lane R's 1d5fec1: the Giant Ghost's touch kills Super Missile and Power Bomb Gerons): the model does
  not hold Gerons (no sprite gate but Fusion's gates and the Powamps), so nothing changed; the walker spears them. A
  Geron gate in the model would be read as the Powamps are (`room_sprites`), its killers the Geron's weapon souls and the
  Giant Ghost: for a later round.
- **`soma-boss-megax` step `place`** (lane B's file, `heavy_spot`): it wants the logic to find the charged swing before
  Mega-X, only at the Charge Core-X's spot (its taking is `soma-charge-pickup`'s); its mutation `place` trades every
  charged swing the walk gathers for Vjaya. (Until now it took a heavy weapon at its tank spot.) Lane C builds the
  fight's rule (the charged swing alone); the fight's own steps are lane C's and B's.
- **The answer for the playtest seed** (VERIFIED, run): the rule holds. Mega-X: the charged swing, row 3 (the Charge
  Core-X); 106 rows before Mega-X, levels 1-4, Zazabi. The Wave Core-X (X-B.O.X.): Kicker Skeleton from New and Malphas
  (row 49, the Quarantine Bay); 105 rows before it. B.O.X.'s room is passed (the kick from New and Malphas early);
  the Wide Core-X has 93 rows before it. The seven heavy weapons are still placed before Mega-X (rows 13, 46, 53, 55,
  60, 63, 120); the rule no longer asks for them. Whole game: 107 of 123 rows, as in 41.
- **Checked:** unit tests (`tests/test_soma_logic.py`, 40: `TestBossNeeds`, 4: the charged swing alone, the kick wants
  both souls, a boss room passed and its spot taken only with its need, Bomber Armor's Power Bombs); mutations
  (`logic_mutations.py`, each fails tests): `heavyok` (a heavy weapon meets Mega-X's need again), `noboss` (the bosses'
  rooms passed without their need), `nobomber` (Bomber Armor no Power Bomb source for bomb blocks), `nocharge`.
  `soma-kago` step `pb_bomber` (Bomber Armor alone: room 24's second data, no Kago): PASS; mutation `bomber`
  (`SOMA_MUT_PK_KAGO_NO_BOMBER`): FAIL (one Kago). `soma-boss-megax`: PASS; mutation `place`: FAIL ("does not find
  the charged swing at the Charge Core-X"). VERIFIED, run.

## 46. Round 6's playtest batch: the texts

- **The pickup texts, audited** (`tools/spikes/soma-pickups/text_audit.py`, VERIFIED, run): every soul's box (120) and
  every canister's (26) as `tools/soma_pickups.py box_pages` lays them out from the user's Aria ROM (the unit's text
  matches it: `soma-pickup-box`, `soma-canisters-a`, `-b`, `soma-pickups-playtest`). No description is cut at the
  unit's 96 characters, none holds a byte the unit drops, no line in Fusion's font is wider than the box; 55 souls'
  descriptions are drawn small (36); the button codes read as the station's buttons (Dead Warrior "Up + B", Grave Keeper
  "L", Skeleton Blaze and Kicker Skeleton "Down + A", Hippogryph "L"). One canister is drawn small: Sector 3 room 35's
  (Giant Skeleton, Quezlcoatl, Gladiator, Manticore, Demon Lord; "Quezlcoatl" is Aria's own spelling, read).
- **"The Giant Skeleton, Quetzacotl etc pickup message has bad text"**: seen (`box_look.py`, a picture): its five names
  wrapped from the box's first line on filled that line's two small rows nearly to the box's edges ("Giant Skeleton,
  Quezlcoatl, Gladiator, Manticore," / "Demon Lord") and left the second line empty, where section 36 meant each line
  its own half of them. **Built** (`pickups.c small_line`, `soma_pickups.py small_lines`): each line draws its own
  names (TX's lines: "Giant Skeleton, Quezlcoatl, Gladiator" / "Manticore, Demon Lord"), one row in its middle.
  `soma-pickup-box` step `five` (every pixel of both lines against the model): PASS; mutation `joined`
  (`SOMA_MUT_PK_SMALL_JOINED`, as before): FAIL (1,382 pixels of line 1 differ).
- **Hippogryph's "mid-jump"**: Aria's own string reads "Perform a high jump by pressing [L] in lid-jump." (the user's
  ROM, read). The lead's text (`src/soma/texts.c`, his box and his menu; the model's `OVERRIDES`): "... in mid-jump.",
  Aria's line break and button code kept. `soma-pickups-playtest` step `core-x` takes Yakuza's Core-X too (sprite
  0x47, MARS number 14): its box reads "Hippogryph" / "Perform a high jump by pressing L in mid-jump.": PASS; mutation
  `hippo` (`SOMA_MUT_TEXT_HIPPOGRYPH`): FAIL ("lid-jump"). Unit test `TestTexts` (no ROM: the overrides).
- **"The recharge room text is off center"**: "HP and MP refilled" went out with MARS's tag 0x8008 (8 px from the
  left); now centred as his boxes' lines are (`emit`: (224 - its width) / 2 by Fusion's glyph widths, 0x8030).
  `soma-fixes-1118` step `recharge` wants the tag: PASS; mutation `left` (`SOMA_MUT_RECHARGE_LEFT`): FAIL.
- **"Elfin Robe label has the wrong color"**: a canister's, not the text's: 47.

## 47. Round 6's playtest batch: the canisters

- **Broken by anything that does damage** (the lead: "Canisters should be breakable via slide, divekick, and any other
  ability that has the capacity to do damage"; "Panther should also break canisters as should all blue souls").
  **Built** (`pickups.c soma_pk_box`): a box of his over a standing canister (its 16 x 32 px) strikes it as his swing's
  box does, from `combat.c attack_box` (every red and blue soul's hit: the familiars and guardians, Catoblepas's
  clouds, Buer's wheels, Black Panther's touch; struct Ht `by` 3), `sc_kick_box` (the dive kick, 4), `sc_slide_blocks`
  (the slide's front at his feet, 5) and `screw_touch` (the Giant Ghost's body and Black Panther's dash, 6). Round 5's
  Reading that his body's souls do not break a canister is replaced by the lead's words. The Winged Skeleton's spear
  now strikes by its box (3) before its missile's block test (2): `soma-canister-break` takes either.
- **"Elfin Robe label has the wrong color"** (measured, `tools/spikes/soma-pickups/can_slots.py`): in Sector 4 room 38
  the canister of row 86 holds sprite graphics slot 6, the slot MARS's tank box takes (mf
  `SPRITE_GFX_SLOT_SPECIAL`), and wrote its colours over the box's row every frame (its colour 15 0x7FFF: the box white
  with orange text) and its tiles every 16 frames. **Built** (`cn_box_over`): while a message box (sprite 0x21) is up
  over the canister's slot (its two slots), the canister stands aside (not drawn, nothing written) and puts its tiles
  again after. Measured after: the box Fusion's own (colour 15 0x3C08, a picture).
- **"The soul canister in animals had a broken graphic"**, **"The canister at the bottom middle of Eastern Reservoir of
  upper sector 4 is graphically wrong"**: Main Deck room 69 (the Habitation Deck's animals) and Sector 4 room 6
  (MARS's "Reservoir East", its hidden Power Bomb tank) are two of the three rooms whose set takes every sprite
  graphics slot (with Sector 4 room 28; `soma-canisters`' counts), where round 4 left P6's picture: half a canister in
  the icons' colours. Those sets hold the message box (sprite 0x21, slots 2 and 3). **Built** (`cn_prep`): the
  canister takes the box's second slot there and stands aside while any box is up (above); the box loads its graphics
  and colours anew when it comes (mf `MessageBannerGfxInit`). **Reading** (mine): no box comes there without loading
  its graphics (the boxes that keep the set's, mf `MessageBannerInit`'s room slots 18-20, belong to pads these rooms
  do not hold; ASSUMED, not read room by room). Pictures: the canister drawn whole in both rooms.
- **Checked: the new check `soma-canister-hits`** (VERIFIED, run; about 40 s): `hits`: Main Deck room 73's canister
  taken four times (MARS's collected bit cleared and the room loaded again each time) by the slide (`by` 5), the dive
  kick (4), Black Panther's dash (its touch, 3) and Catoblepas's clouds (3); `box`: in Sector 4 room 38 the canister
  in slot 6 not held on any frame of Elfin Robe's box from its third, the box's colour 15 never the canister's;
  `full`: Main Deck room 69 and Sector 4 room 6 (its hidden spot revealed): the canister in slot 3 (the set's box's
  second), five entries drawn. PASS. **Mutations**, each FAIL at its step: `nohits` (`SOMA_MUT_PK_BOX_HITS`: none of
  the four takes it), `overbox` (`SOMA_MUT_PK_CAN_OVER_BOX`: held on 136 box frames, colour 15 the canister's),
  `nobanner` (`SOMA_MUT_PK_CAN_NO_BANNER_SLOT`: slot 0xFE in both rooms). `soma-canisters-a`, `-b`,
  `soma-canister-break` (its mutation `touch` still FAIL), `soma-pickup-pictures`, `soma-pickup-reveal`,
  `soma-pickups`: PASS.

## 48. Round 6's playtest batch: lane P's state

- **Commits** on `claude/r6-pickups-logic-a83be8` (m1 90c1df1 merged, a fast-forward): 1893f8c (the boss needs, the
  Kagos and Bomber Armor, `soma-boss-megax`'s `place`), 3ffed6f (Bomber Armor's bomb blocks), and the batch's code and
  these sections (the texts, the canisters, `soma-canister-hits`).
- **Checks run** (VERIFIED; the full suite is lane I's): `soma-kago`, `soma-boss-megax`, `soma-pickup-box`,
  `soma-pickups-playtest`, `soma-fixes-1118`, `soma-canisters-a`, `-b`, `soma-canister-break`, `soma-pickup-pictures`,
  `soma-pickup-reveal`, `soma-pickups`, `soma-canister-hits`: PASS; the unit tests: 262 OK (m1's 258, and test_soma_logic.py
  38 -> 40, test_soma_pickups.py 21 -> 23). The
  mutations named in 45-47: each FAIL.
- **Images** (built here, VERIFIED): `make samus-mode` 2b45b9f3d673cd5ac3e1273c9aaad1d7892bb850; `make demo`
  dd65ca61f2d31bb26b5b2451afa24b5c5b92c545 (texts.c's Hippogryph text is in every image with the hero units).
- **RAM**: none taken. **For the lead**: the Readings of 45 (a boss's need gates its room) and 47 (the canister in the
  box's second slot where the set takes every slot; no box there keeps the set's graphics).

## 49. Round 6's second small batch: the Gerons in the logic; Hippogryph's text back to Aria's

The lead (2026-11-21, `00-lead-directives.md` "the playtest batch's questions answered"): "Gerons should be included in
logic"; "Black Panther: Not kill Gerons"; "Giant ghost kills: Correct"; "Hippogryph: That's funny. In that case leave
it"; "Bosses: Correct" (45's gate kept); "Canisters: Yes, lets try it" (47's slot kept); "Mega X: No, lets go only with
charged weapon shots actually" (45's charged-swing rule kept).

### 49.1 Read first: the Gerons

- **Where** (`soma_logic.py room_gerons`: every sprite list of every room, mf's sprite ids by name; VERIFIED, read on
  the MARS base and the vanilla ROM). MARS base: Missile Gerons in Main Deck rooms 35 (two: (14, 5), (12, 57)) and 36
  ((12, 7)) and Sector 1 room 3 ((37, 6)); Super Missile Gerons in Sector 3 rooms 6 ((20, 9), its first event's list),
  24 ((20, 9)) and 33 ((13, 8)), Sector 4 room 36 ((20, 7), hidden: an X makes it) and Sector 6 room 3 ((16, 18));
  Power Bomb Gerons in Main Deck room 18 ((13, 6), MARS's default list; vanilla's only after event 0x3E) and Sector 5
  rooms 7 and 15 ((6, 16)). Vanilla also has Gerons in Main Deck rooms 12 and 21 and Sector 5 room 8 that MARS's lists
  do not.
- **What one is** (mf `missile_geron.c`, `super_missile_geron.c`, `power_bomb_geron.c`, read): it stands on its block's
  bottom; `GeronSetCollision` makes its column solid clipdata (`CAA_MAKE_SOLID_STOP_ENEMY`) in the four blocks from
  one above its block to two below it, and clears them when it dies; its touch hurts (`SSC_HURTS_SAMUS_SOLID`); its
  death is kept (`gMissileGeronsDestroyed` and its kin).
- **What kills one for him** (lane R's rule, `m11-soma-elements.md` 17, 18, read; the lead's two answers): a Missile
  Geron any red soul (the Winged Skeleton, red soul 0, is Aria's new game's own: always his); a Super Missile Geron the
  17 super souls (`combat.c SUPER_SOULS`, read from the source at run time) and Shadow Knight (blue soul 13); both
  those and a Power Bomb Geron Mandragora's or Bomber Armor's Power Bomb (Fusion makes all three weak to power bombs,
  mf `sprite_data.c`) and the Giant Ghost's touch (Fusion's screw attack: confirmed); never Black Panther's dash.

### 49.2 Built (`tools/soma_logic.py`)

- `W["gerons"]` (`room_gerons`); in each walk a Geron's four cells are walls (`geron_cells`; standable: solid
  clipdata) until his kit kills it from a cell beside them (`geron_killed`), then the room is walked again without it
  (as the Powamps, 39). Kit keys `geron_missile` (always), `geron_super` (`super_souls()` or Shadow Knight), with
  `pbomb` and `screw`. **Reading** (mine): beside it is the strict place to kill it from (his souls fly further).
- **The answer for the playtest seed** (VERIFIED, run): unchanged. The rule holds: Mega-X by the charged swing (row 3);
  X-B.O.X.'s Wave Core-X by Kicker Skeleton from New and Malphas (row 49). 106 rows before Mega-X, 105 before the Wave
  Core-X, 107 of 123 in the whole game, the same with or without the Gerons (his kit before Mega-X holds Power Bombs
  and super souls). For round 5's seed (Kicker Skeleton in its canister, no Power Bomb soul before Mega-X) the Power
  Bomb Gerons cut rows 46 (Main Deck room 57's Yasutsuna) and 117 (Sector 5 room 26) and their rooms: 39 rows before
  Mega-X, not 41.
- **Checked:** unit tests (`TestGerons`, 3: the four cells; each kind passed by its killers and kept by the others,
  Black Panther never; the kit); mutations (`logic_mutations.py`, each fails tests): `nogeron` (no wall),
  `panthergeron` (Black Panther's dash kills a Geron), `anysuper` (a Super Missile Geron killed by any red soul). 43
  tests in `tests/test_soma_logic.py`.

### 49.3 Hippogryph's text

Aria's own string reads "Perform a high jump by pressing [L] in lid-jump."; the lead: "That's funny. In that case leave
it". **Reading** (the coordinating session's): the station shows Aria's own text again. Undone: `texts.c`'s override
and the model's (`OVERRIDES`: Galamoth's alone); `soma-pickups-playtest` step `core-x` wants Yakuza's box to read
Aria's own description; its mutation `hippo` is now the batch's "mid-jump" (`SOMA_MUT_TEXT_HIPPOGRYPH_MID`). Unit
test `TestTexts`: no override for Hippogryph.

## 50. Round 6's third batch: the Hard Mode and Boss Rush things and the Chaos Ring

The lead (2026-11-21, `00-lead-directives.md` "the notes from playing the second batch's image"): "Add the Hard Mode
and Boss Rush items and Chaos Ring to the 100% file and to the rando pool. The Chaos Ring should be very rare". The
directives' **Reading**: the items Aria gives only in its Hard Mode and Boss Rush, read from its data; the Chaos Ring's
effect built with it.

### 50.1 Read first: which they are

VERIFIED, read from the user's Aria ROM (`tools/soma_pickups.py extra_things`, which reads them at every `gen`):

| Thing | Aria's list | Where Aria gives it |
|---|---|---|
| Kaiser Knuckle | weapon 51 | Hard Mode, castle room 02-00 |
| Death's Sickle | weapon 39 | Hard Mode, 06-19 |
| Death's Robe | armour 19 | Hard Mode, 06-23 |
| Silver Gun | weapon 56 | Hard Mode, 08-16 |
| Tear Of Blood | armour 37 (an accessory) | Hard Mode, 09-01 |
| Excalibur | weapon 36 | Boss Rush, a clear under 6:00 |
| Positron Rifle | weapon 57 | Boss Rush, under 5:00 |
| Valmanway | weapon 58 | Boss Rush, under 4:00 |
| Chaos Ring | armour 44 (accessory byte 0x2C) | all souls owned, room 11-00 |

- **Hard Mode:** the castle's room entities of type 5, DSVEdit's "Hard mode pickup". `Load_Entity` loads them only with
  the hard-mode nibble of 0x020000A1 set (diamondsoul `aos-kb.md` 9, read). There are five of them, and every one is a
  weapon or armour.
- **Boss Rush:** three records at 0x08526390. Each is (the clear time in frames, Aria's global item id): (14400, 91),
  (18000, 90), (21600, 69). cvaos `code_08050A3C.s` 0x08051138-0x0805118A gives the first prize whose time the clear
  beats and which he does not own yet, else id 1 (a Potion). The ids are decoded by `sub_08044F24` and `sub_08044F50`
  (read): 1-32 items, 33-91 weapons, 92-136 armour. Research report 08 had the same three prizes from a FAQ.
- **The Chaos Ring:** the castle's one type-6 entity, the all-souls pickup.
- None of the nine is a type-4 room pickup (the pool before this batch) or an enemy's drop. VERIFIED: all 113 records
  of Aria's enemy table (0x080E9644, drops at +8 and +0xA) read.

### 50.2 The 100% file (`tools/gomode_save.py`, lane S's)

- **The nine were already in it.** Lane S's full save (2a, e0da034) gives every weapon index 0-58 and every armour
  and accessory index 0-44. The Chaos Ring (index 44) is the last of the 20 accessories (25-44). VERIFIED from lane S's
  result for the save the lead played: weapons 59, armour 45, `full_missing` empty. Its best gear was even Death's
  Sickle (weapon 39).
- **What changed:** the nine are now named. Session C, on Continue, reads each one's count from his record
  (`extras_held`, result `extras`); `extras_ok` (all nine held) is part of `ok`.
- **Mutation** `GOMODE_SAVE_MUTATE=noextras`: 2a without the nine. Session C then fails (VERIFIED, run: `extras` all
  0, `full_missing` weapons 36, 39, 51, 56, 57, 58 and armour 19, 37, 44).
- **Run on this branch's image** (`make samus-mode` 78df232d, VERIFIED): the save `78df232d9f8f.sav` (SHA-1
  e3db6920). On Continue all nine are held once, and `ok`.

### 50.3 The pool (`tools/soma_pickups.py`)

**The rule.** The pool also holds the nine (`extra_things`, in this order: the Hard Mode things by castle room, the
Boss Rush prizes slowest first, the Chaos Ring last). The station has no surplus spot: every spot gives something, and
the canisters take what the pool leaves. So the additions take the spots of the pool's **surplus restoratives** (the
nine MP items left over after the Energy Tank spots' twenty healing items), in the pool's order (`extras_in`).

- The pool keeps its size, so the canisters, the Energy Tank spots and every other row stay as they were.
- The Chaos Ring comes last, and only when drawn. Not drawn, its spot keeps its MP item.

**Very rare.** A seed holds the Chaos Ring with chance `CHAOS_RING_CHANCE`, one in 32, drawn by the generator's draw
`N` (`gen --draw N`, `chaos_drawn`; 63 of draws 0-1999). The reason: its full MP every frame (50.4) makes every soul
free, so most seeds should not have it, and the go-mode save gives it for trying. **Reading** (mine; the figure is
for the lead).

**The playtest seed.** Its draw is 0, which does not draw the Chaos Ring. The pool forces its rows to change: the
generator places every pool thing once at a fixed number of spots, so the eight common additions can only appear in
place of something. Eight rows changed (VERIFIED, `gen` then a comparison with the committed seed;
`placement(extras=False)` gives the old rows back exactly):

| Row | Spot | Was | Now |
|---|---|---|---|
| 70 | Sector 2 room 50 (3, 7), Power Bomb Tank | Mana Prism | Kaiser Knuckle |
| 76 | Sector 4 room 13 (24, 9), Missile Tank | High Mind Up | Death's Sickle |
| 79 | Sector 4 room 17 (23, 20), Missile Tank | Mind Up | Death's Robe |
| 88 | Sector 3 room 3 (44, 13), Missile Tank | High Mind Up | Silver Gun |
| 90 | Sector 3 room 8 (9, 9), Power Bomb Tank | Mana Prism | Tear Of Blood |
| 112 | Sector 5 room 4 (20, 8), Missile Tank | Mana Prism | Excalibur |
| 116 | Sector 5 room 26 (4, 6), Power Bomb Tank | Mana Prism | Positron Rifle |
| 120 | Sector 5 room 47 (4, 10), Power Bomb Tank | High Mind Up | Valmanway |

Row 122 (Sector 5 room 51, a Mana Prism) is the Chaos Ring's spot. It keeps its Mana Prism at draw 0. The station
keeps four MP items (three at Energy Tank spots, one at row 122) and every HP item.

**The logic's answer** is unchanged (VERIFIED, `soma_logic.py check` run on the new seed): Mega-X by the charged swing
(row 3), the Wave Core-X by Kicker Skeleton from New and Malphas (row 49). None of the nine is in the logic's kit.

**Checked:**
- Unit tests (`TestExtras`, 6, in `tests/test_soma_pickups.py`, now 29):
  - the global ids;
  - the additions in order at the surplus rows, nothing else touched;
  - the Chaos Ring last when drawn;
  - too few rows, or a row that is no one item, refused;
  - very rare (between 1/64 and 1/16 of 3,200 draws; draw 0 not drawn);
  - the committed seed names each of the eight once and no Chaos Ring.
- Mutations (`tools/spikes/soma-pickups/pool_mutations.py`; each fails tests, VERIFIED, run):
  - `noextras`: no spot taken;
  - `chaosfirst`: the Chaos Ring in every seed;
  - `commonchaos`: chance 1/2;
  - `idoff`: the global ids off by one;
  - `oldseed`: the seed as before.
- Check step `extra` in `soma-pickups-playtest` (VERIFIED, PASS): Sector 2 room 50's spot, taken by his touch. The box
  reads "Kaiser Knuckle" and its description, and his record's count (+0x58 + 51) goes 0 -> 1, nothing else. Its
  mutation `extras` (the image built from `placement(extras=False)`) fails `extra` alone (the box "Mana Prism",
  +0x38 + 31).

### 50.4 The Chaos Ring's effect (`src/soma/combat.c sc_mp_regen`)

- **Aria, read:** the regeneration routine ends at 0x08021C12-0x08021C2A. Whatever its branches did before (an
  ailment's drain, the Rune Ring's 16 frames, the plain 64), it compares the accessory byte (player block +0x11) with
  0x2C (`cmp r0, #0x2C` at 0x08021C1C). With the ring worn it stores the maximum MP (+0x24) into MP (+0x20).
- **Aria, measured** (spike `tools/spikes/soma-menu/chaos_ring.py`: the soma-combat lab, New as Soma, castle arrival
  0x8001, maximum MP 200; VERIFIED, run):
  - with the ring's byte written, MP 0 is 200 at the first frame read;
  - MP set to 7 mid-run is 200 again at the next frame;
  - the tracer's store watch names one writer, 0x08021C2A (combined 0x08821C2A);
  - with the ring off, the regeneration again (MP 0 to 1 in the trial's 40 frames).
- **The station before:** the ring did nothing.
- **Now:** with his record's +0x11 at 0x2C, `sc_mp_regen` sets his MP to his maximum every frame, after the
  regeneration, as Aria's does.
- **Check step `chaos`** in `soma-menu-r5` (VERIFIED, PASS): it reads 0x2C from the image's copy of Aria's
  `cmp r0, #0x2C`, then puts the ring on with MP 0. His MP is at its maximum (80) for all 30 frames. MP 7 is back at 80
  by the next frame. With the ring off and MP 0, 70 frames give 1 MP (the regeneration).
- **Mutation** `chaos` (`SC_MUT_NO_CHAOS`, the ring doing nothing, as before) fails `chaos` alone (VERIFIED: MP stays
  0, then 7).

### 50.5 Not done, and for the lead

- **For the lead:** the nine were already in the 100% save he played (50.2). Did his menu not show them? If it did not,
  that is a separate fault to find.
- **For the lead:** the Chaos Ring's chance, one seed in 32, is mine (a **Reading**).
- **For the lead:** where the additions go is mine too: the surplus MP items' spots, the strongest prizes last.
  Choosing other spots would change more rows.
- **Not built: the mirror's MP.** The SA-X's Soma (`mirror.c`) regenerates its own MP, 1 every 64 frames, and reads
  neither ring. That code is the mirror lane's.
- **Not built: the ailment drain.** Aria's ailment that drains MP (status bit 1) is still not on the station (m9 9.7).
- No randomized Soma seed exists yet. `gen --draw N` is the generator's only random choice.
- **Also run on this branch** (VERIFIED, all PASS): seventeen checks that build the playtest image from the seed or
  take its spots, with `soma-combat` for `sc_mp_regen`. They are `samus-mode`, `soma-canister-break`,
  `soma-canister-hits`, `soma-canisters-a`, `soma-canisters-b`, `soma-charge-pickup`, `soma-combat`, `soma-kago`,
  `soma-pickup-box`, `soma-pickup-pictures`, `soma-pickup-reveal`, `soma-pickups`, `soma-pickups-major`,
  `soma-quarantine-bay`, `soma-stone`, `soma-walk` and `soma-walk-ledge`. The suite is lane I's.
- Not run on hardware; mGBA only. Nobody has played the new seed.

## 51. Round 6's third batch: "I didn't see those items in that save"

The lead (2026-11-21, `00-lead-directives.md` "the third batch's questions answered"), of the 100% go-mode save he
played (50.5's first question): "I didn't see those items in that save". The pool's rule (50.3) is confirmed: "Yes".
The coordinating session read this as a fault: the nine in his record but not in his menu.

### 51.1 Looked at: not reproduced

- **The save is the one he had.** Made again with `tools/gomode_save.py` on `make samus-mode` bc171ec6 (lane I's
  bc4727f). The `.sav` SHA-1 is e3db6920f7171d82daee5a46198224b8ca8ee894, byte for byte the save sent to the lead with
  cb304971 (`m8-orchestration.md` 15.3). VERIFIED. `src/soma/amenu.c`, his station menu, has not changed since
  cae016d, the code of that image (`git log`).
- **The station, on Continue** (spike `tools/spikes/soma-menu/full_save_lists.py`; VERIFIED, run). Off the pad,
  START, EQUIP: each slot's list holds every weapon, armour and accessory his record holds (struct Wk's entries: HAND
  "---" and 59, BODY "---" and 25, ACCESSORY "---" and 20; none missing). The pictures show the nine by name:
  - Silver Gun, Positron Rifle and Valmanway on the HAND list's last page;
  - Kaiser Knuckle three pages before them;
  - the Chaos Ring last of the accessories.
  - His HAND slot, on the EQUIP page itself, is Death's Sickle, one of the nine: the full save's best gear.
- **The castle** (spike `tools/spikes/soma-menu/full_save_castle.py`; VERIFIED by picture). This is `gomode_save`'s
  session M up to 2a (New as SOMA at 00-00, everything written into Aria's player block), then Aria's own menu, each
  list paged to its end. Aria's lists show them too: Kaiser Knuckle, Silver Gun, Positron Rifle and Valmanway (HAND),
  Tear Of Blood and the Chaos Ring (ACCESSORY).
- **Not looked at: the castle reached from the station after Continue** (the ship; no check drives Soma aboard).
  - INFERRED to show them as well. At a castle arrival his block is Aria's live slot (`crossing.c`
    `soma_native_apply`; `m10-doppelganger.md` 9), and that slot was written at session M's exit, after 2a.
  - A thing he picked up on the station would not cross back that way. That is the open question of `m10` 9, not
    this save's.

**So no menu or save fault was found**, and nothing in the save or the menus was changed.

**For the lead** (the question that tells his case apart): when he Continued, was his weapon Death's Sickle (with
Demon's Mail and Satan's Ring)?
- If it was, he had this save, and each of the nine is in his EQUIP lists. Weapons are in Aria's index order, so the
  Boss Rush prizes and the guns are on the HAND list's last pages (R pages down eight entries).
- If his weapon was Claimh Solais (with Dracula's Tunic and Satan's Ring), his emulator loaded the playtest batch's
  earlier go-mode save, b7762088. That save held only what the seed places, and none of the nine (15.2).

### 51.2 The check step

`gomode_save.py` Session C, step `menu` (`menu_find`, with the full save). On Continue he steps off the pad, then
START and EQUIP. In each slot's list the cursor is moved, as a player moves it (DOWN, UP, RIGHT), onto each of the
nine. Each must be an entry of its slot's list, under the cursor and within the four rows shown. It takes a picture of
each (`build/gomode-save/menu-*.png`), then B, B, B: back in play, and the walk to the Operations Deck goes on.
`extras_ok` now needs it.
- VERIFIED, run: all nine found (HAND entries 37, 40, 52, 57, 58, 59; BODY 20; ACCESSORY 13 and 20), back in play,
  `ok`.
- **Mutation** `GOMODE_SAVE_MUTATE=listcap`: the save is made and Continued on an image of the playtest options built
  with `SOMA_MUT_EQUIP_LIST_CAP`, so his EQUIP lists stop before index 36. It fails the step (51.3).

### 51.3 Run

- `gomode_save.py` on bc171ec6 (VERIFIED, run): Session M, then Session C with the menu step, `OK`. The save's SHA-1
  is e3db6920, as the lead's.
- `GOMODE_SAVE_MUTATE=listcap` (VERIFIED, run; image ebfdbd42): `FAILED`.
  - Eight of the nine not found; Death's Robe, index 19, still found.
  - `full_missing` empty: his record is whole, and only the menu step catches it.
- `SOMA_MUT_EQUIP_LIST_CAP` is in an `#ifdef`, so `make samus-mode` without it builds the same image.
