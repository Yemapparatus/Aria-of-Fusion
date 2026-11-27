# M15: the lead's playtest of R2's seed 1: the station's pictures, the castle's box, the elevator ride up (lane PC, 2026-11-22)

The lead played R2's seed 1, code `AOF1-Q3qLNtSprtVRMjewNFKKBQA`, image SHA-1 00b57066 (`00-lead-directives.md`,
2026-11-22, "the seed played"). This lane took three of the notes (`00-lead-directives.md`, "three answers ..., the
playtest notes of R2's seed, and swap anywhere"):

> There are wrong pickup graphics on the station. Morph ball looked like a missile tank, speed booster looked like a pb
> tank. Use the sprites from MARS for those pickups

> There was also a pb tank that looked like a missile tank

> There was a pb tank pickup in corridor with no text label

> When a castle door leads to a sector elevator heading up, the player starts on the elevator pad phasing into the top
> of the elevator station. The player arrives fine but the elevator cutscene is all messed up

Claims are tagged VERIFIED (measured or read in this session, how said), INFERRED or ASSUMED. Addresses are vanilla
unless marked "MARS address". Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`; nothing
ran on hardware. The lead's image was rebuilt here from m1 552148d (`make rando-bundle`, `python3 -m tools.rando patch
--seed 1`: the same code and SHA-1, VERIFIED). R2's batch 3 (m1 8ee230b) was merged into this branch during the work;
seed 1 on that tree is `AOF1-8C6LNtSprtVRMrawSFSKBQA` (the data version changed), and the checks below run on it.

## 1. The station's pictures (notes 1 and 3 of the four above)

**Cause.** A minor spot (one of MARS's 103 tank spots) is drawn by the sprite byte of its entry in MARS's minor table
(+6; `tank-majors.s` LoadTankGfx loads `@TankTiles` + 0x200 x sprite into the room's tank slot, VERIFIED by reading
`ref/mars-fusion-asm`). MARS's patcher writes that byte only when the patch data names an `item_sprite`
(`mars_patcher/mf/item_patcher.py`; Randovania's exporter names one for every minor spot, VERIFIED by reading both).
Our MARS writes (`tools/rando/patch/mars.py` `patch_data`) named none, so every spot kept its vanilla tank's picture.
Major spots are drawn by their item (MARS's major table has no sprite byte), so they were right.

**Measured on the lead's image** (VERIFIED, read from 00b57066's MARS minor table): 43 minor spots hold one of MARS's
items (the other 60 hold Soma's things or the world's, drawn by the station's table); **30 of the 43 were drawn as
another item**, among them the lead's three:

| Spot (the spoiler's label) | Item | Drawn as |
|---|---|---|
| Reservoir Vault - Pickup (Upper Missile Tank) | Morph Ball | Missile Tank |
| Silo Catwalk - Pickup (Energy Tank) | Speed Booster | Energy Tank |
| Crab Rave, Zig-Zag-Zone, Oasis Storage - Pickup (Missile Tank) | Power Bomb Tank | Missile Tank |

The Speed Booster was drawn as an Energy Tank, not a Power Bomb Tank. **Reading:** the lead's "pb tank" is the Energy
Tank's picture; no Speed Booster spot of seed 1 drew a Power Bomb Tank (VERIFIED: the only one is Silo Catwalk).

**Fix** (f04968b): `patch_data` gives every minor spot that holds one of MARS's items `"item_sprite"`, the item's own
name (MARS names its pictures as its items: `ItemSprite`, `ItemType`; `mars.MINOR_SPRITES`, all in MARS's schema,
VERIFIED). A spot of Soma's or the world's (MARS's `NONE`) keeps its byte, so the station's table draws there as
before. The lead's SeedSpec through the fixed writes and MARS's own `patch_mf`: 0 of 43 drawn as another item, the
lead's spots as their items (VERIFIED, `tools/spikes/m15-playtest/lead_seed_sprites.py`, run).

**Check `seed-station-pictures`** (`tools/emu_checks/playtest_seed.py`). Seed 1's image (the build's way,
`rando_build`, with the probe; the patcher's image is the same bytes, `rando-equal`):

- *image*: every station location against the item the spoiler's "Every location" line names there (its label
  matched): a minor spot holding one of MARS's items holds it in MARS's minor table, drawn as itself (the sprite
  byte); a major spot holds it in MARS's major table; a spot of Soma's or the world's holds `NONE`;
- *play*: New as Samus, then Fusion's own room load (a door of the room) of each of the 43 rooms with such a spot:
  the room's tank slot for the spot (MARS `RoomTanks`, by its location index) holds, in BG VRAM 0x06004A00 + 0x80 k,
  one of the four frames of MARS's own graphics of the spoiler's item (`@TankTiles`, from the image).

PASS, 46 spots in 43 rooms (VERIFIED, run). Mutation `AOF_TEST_MUTATE=check:station-sprite` (the image built with no
picture named, as before): FAIL, 64 problems (32 in the image, 32 in play) (VERIFIED, run). Unit test
`SeedComposeTest.test_mars_patch_data` now also asks every minor spot's `item_sprite`.

## 2. The castle's box (note 2)

**Which hero and why.** The Castle Corridor holds three Power Bomb Tanks in the lead's seed: the room pickup
`aria.loc.item_0f` ("InnerCorridor - Float Gap Upper Potion"), the Zombie's item drop 1 and the Zombie Officer's
item drop 1. Taken by **Soma** each asks Aria's box for text id 0x7F3A, which was "Samus: Power Bomb Tank"; taken by
Samus, 0x7F1A, "Power Bomb Tank". Reproduced on the lead's image (VERIFIED, `tools/spikes/m15-playtest/castle_box.py`):
the Zombie's death called through the probe until it dropped the tank, Soma took it, Aria accepted id 0x7F3A, and the
box was drawn **empty** (picture `soma-drop-05.png`).

Aria's box holds one line: cvaos `sub_08040970(0, buffer, 0x14, 1)` sets a window of 6-px cells whose right edge is
cell 18, and `sub_08040C60` wraps past it and writes the rest over the same row (VERIFIED by reading the
disassembly); the box is then as wide as what is left. By Aria's own glyph widths (the table at 0x080E2EC0, +1 the
advance, the one `sub_08040C60` reads), "Samus: Power Bomb Tank" is **114 px** and "Samus: Diffusion Missiles", the
next widest of the castle's names, 110 px (VERIFIED, read from the user's ROM). Measured: 110 px is drawn whole, 114 px
as an empty box (the mutation below). INFERRED: 113 px is the most a name may be. So it was the prefix: only Soma's
take of a Power Bomb Tank had a name that wide.

**Fix:** lane D's R2 batch 3 (merged into m1 at 8ee230b; the lead's answer 2 of 2026-11-22) drops the "Samus: "
prefix; the widest castle name is now "Station: Charged Swing", 104 px. Nothing more was needed here.

**Check `seed-castle-boxes`.** Seed 1's image with the probe; for Soma, and for Samus made the hero by the probe, in the
Castle Corridor (the probe's hand-over to `bound-00-04-left`, 00-04): each of the 28 Samus item kinds the castle can
hold (MARS's upgrades 1-26, the infant Metroid, the Charged Swing) dropped beside the hero as a drop of ours
(`sm_pk_drop`, through the probe's CALL) and taken. Judged: Aria's box asks for an id of ours; the text gate's name for
it has no "Samus: "; the box's text row (BG0 map row 0x13) holds ceil(w / 8) text tiles, w the name's width by Aria's
glyph table, and its last tile has ink. PASS, 56 boxes (VERIFIED, run). Mutation `PLAYTEST_MUTATE=prefix`
(`SM_PK_MUT_PREFIX`, the prefix put back): FAIL, 22 problems; among them "Samus: Power Bomb Tank" draws 0 text tiles of
15, the lead's empty box (VERIFIED, run).

**On the way:** New as Soma on a randomizer image starts in 00-00 with Aria's own opening scene (Arikado's talk, about
118 presses of A). While it runs Aria's flags (EWRAM 0x0200042C bits 0x20 and 0x200) refuse every item box; that is
Aria's own rule (cvaos `sub_0800EF98`, `sub_0800CA40`, VERIFIED by reading), not a defect. A check that takes items
after New as Soma must leave 00-00 first (this one hands over to 00-04).

## 3. The elevator ride up (note 4)

**Measured on the lead's image** (VERIFIED, `tools/spikes/m15-playtest/elevator_up.py`): from the castle, the probe's
hand-over to `md-s4-elev-md` (Main Deck room 26, ridden into from below), for both heroes. Fusion's camera
(`gBg1XPosition`, `gBg1YPosition`) was (0, 0), the room's top left, from the fade-in until the ride stopped; the hero
started at y 1599, 400 px below it, so Fusion drew her at OAM y 400 mod 256, at the pad's place at the top of the
station; she then rose out of sight and the camera jumped 128 units when she stopped. Riding down (`md-s4-elev-s4`)
the start was right but the camera's x panned from 0 to 128 during the ride.

**Fusion's own ride** (VERIFIED, `tools/spikes/m15-playtest/elevator_vanilla.py`: links without elevator ends, a ride
UP from Sector 4's platform into Main Deck room 26, and DOWN from Main Deck into Sector 4 room 27): at the fade-in the
camera is (128, 768) riding up and (128, 128) riding down, the rider 2 frames into the ride (y 1591 = the door's exit
1407 + 192 - 8; y 7 = 191 - 192 + 8), and the camera's x never moves.

**Cause.** mf `RoomLoad` sets the camera (`ScrollProcessGeneral`) with the rider at the door's exit, and only at its end
moves a rider three blocks back along the ride ("Adjust spawn position if using an elevator", skipped on a game's
first room load). Our arrival (`src/fusion/elevator.c`, m2-boundaries-elevators.md) made that move in RoomReset's tail,
before the camera, so the camera was worked out for a place outside the room's scrolls.

**Fix** (8ce8301): RoomReset's tail only gives her the riding pose and direction (`fusion_elevator_arrive`); the move is
made by `fusion_elevator_ride_in`, called at the start of SpriteLoadAllData through the existing hook at 0x0800F6B4
(`fusion-resume-sprites`; InitAndLoadGenerics calls SpriteLoadAllData after RoomLoad, VERIFIED by reading mf
`in_game.c`). It acts only on a first room load whose hero is in the riding pose at an elevator door's exit, which only
our arrival makes. After the fix the ride up is Fusion's own frame for frame from the start of the ride: camera
(128, 768) at the fade-in, y 1599 to 639, the camera following at y - 383 as Fusion's does (VERIFIED, both heroes,
seed 1's image and the x-elevators tours). Riding down: camera (128, 128) at the fade-in and its x constant. The one
difference left is the 2 frames (8 units) Fusion's own ride runs during its room load.

**Check:** `x-elevators-*` (and through the same `Tour.elevator_arrive`, `x-back-*` and `x-lab-*`) now also judge, at
every elevator arrival: the hero three blocks beyond the door's exit along the ride at the fade-in (the ROM's door
table; within 8 units); the camera at the fade-in shows the door's exit (within a tile of the screen); from the
fade-in to the stop the camera's x never changes and the hero's screen y stays within -64 to 224 px. PASS:
`x-elevators-samus`, `-soma`, both `-mars-demo`, `x-lab-samus`, `-soma`, `x-back-samus`, `-soma`, `fusion-elevator`,
`-mars`, `heroes` (VERIFIED, run). Mutation `X_MUTATE=elev-early` (`AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE`: the move
before the camera again): `x-elevators-samus` and `-soma` FAIL at the first end, "the camera (0, 0) at the fade-in does
not show the door's exit", "the camera's x moved during the ride", "the hero rode off the screen (screen y 156.8 to
399.8 px)" (VERIFIED, run).

## 4. Resources taken

No RAM, no new patch site, no OBJ tile, palette row or save-chip byte. The Fusion unit's existing hook
`fusion_hook_spriteload` (patch `fusion-resume-sprites`, 0x0800F6B4) gains one call. Test-only defines:
`AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE` (src/fusion), `SM_PK_MUT_PREFIX` (src/samus). Every image with the Fusion hook
unit changes (the hook and `elevator.c`); the randomizer's seeds also change by MARS's sprite bytes.

## 5. Not done, not reproduced

- Nothing was played by hand; the pictures were looked at (`build/test/seed-*`, `build/m15-playtest/`).
- The "pb tank" look of the Speed Booster was not reproduced: it was drawn as an Energy Tank (section 1).
- The lead's seed itself cannot be rebuilt on the merged tree (seed 1's code moved with the data version); the fix of
  section 1 was run on the lead's SeedSpec through MARS's patcher, and the checks run on today's seed 1.
- The other notes of the same playtest are other lanes'.

## 6. The suite

VERIFIED (run, `make test JOBS=10` at 38daecf, whose code is c9b8269's; the laptop shared with two other lanes'
suites, about 70 minutes): **400 unit tests OK** (one expected failure); **441 emulator checks, 441 PASS, 0 FAIL,
0 SKIP** (the count `python3 tools/test_emu.py --list` gives: m1 8ee230b's 439 and `seed-station-pictures`,
`seed-castle-boxes`). The images of the run (`build/test/images-j*`) were deleted after it.

Images (VERIFIED, built): `make demo` f35d33f5, `make demo-mars` 1791f9d5 (both change with the elevator fix, section
4).

# Batch 14 (lane PC, 2026-11-26): two pictures from the lead's playtest of 2026-11-26

The notes (`00-lead-directives.md`, 2026-11-26, "more playtest notes"):

> There was a broken charged swing canister pre-Mega X E-tank check in sector 6

> Charge Core boss had a broken graphic

The lead's seed is not named; the checks below run on today's seed 1 with the spots set as needed. Merged first: m1
183999e (batches 5-12).

## 7. The Charged Swing's canister, and every canister with no sprite slot

**Which spot.** On the way to the Varia Core-X (the "Mega-X", MARS's `MEGA_X`, Sector 6 room 13) the route runs
Nocturnal Playground, Clogged Cavern, **Catacombs (room 26), whose Energy Tank spot** is the one before it, then the
Warehouse and the Data Room (VERIFIED by reading Randovania's `Sector 6 NOC` database). Its sprite set (0x36: the
SA-X of Sector 6 in slots 0-1) leaves slots 2-7 free (VERIFIED, `tools/spikes/m15-playtest/slot_census.py`): no clash.

**Cause: not a clash.** The station's table gives the seed's Charged Swing at a tank spot the ability canister's
picture code (`tools/soma_pickups.py` `picture`, R2 lane P), but the canister drawn whole as sprites (round 4, P12,
`src/soma/pickups.c` `cn_room`) took its kind from the spot's souls only, and the swing is no soul: `cn_room` returned
and the spot kept P6's BG picture, the upper half of a canister in a 16 x 16 block, at every spot, for both heroes
(VERIFIED: struct Cn off in Catacombs as Soma and as Samus, `tools/spikes/m15-playtest/canister_rooms.py`; the picture
looked at: half a canister). **Fix:** a canister picture holding no soul takes the kind its picture names, so the swing
stands whole in the ability kind's colours (VERIFIED: Cn on, slot 2, five entries drawn, both heroes; picture looked
at). It still breaks by a hit and is taken as before; no soul flies out (it holds none).

**The same half picture elsewhere.** A canister also kept P6's half picture where the room's sprite set leaves no
graphics slot and holds no message box (round 6 gave a canister the box's second slot where the set holds one). By a
count of every sprite set every tank room can load (`slot_census.py`, the MARS base and vanilla): **Sector 2 rooms 10,
27 and 31 under MARS's reactor outage** (their second set 0x1E, MARS's event 0x47, which holds once Yakuza's or
Nettori's major is taken, `room-states.s`), and, with section 8's rule, Main Deck room 38 (Arachnus's arena). Rooms 10
(map x 1) and 31 (map x 2) are at Sector 2's left. **Reading:** lane D's unreproduced "far left check in sector 2 has a
broken canister graphic when playing as Samus" (`m14-drops.md`) was one of them, after Yakuza or Nettori. **Fix:** that
BG picture is now the whole canister halved (`canister_pictures`: every other row of Aria's body column, the soul
halved both ways in front of its upper half), not its upper half (VERIFIED: Data Courtyard, room 31, with Yakuza's bit
set: Cn has no slot, 0xFE, and the picture's lower half is Aria's body's rows 18-30; the four pictures looked at,
`tools/spikes/m15-playtest/canister_preview.py`).

## 8. The Charge Core-X's graphics

**Cause.** The Charge Core Arena (Sector 1 room 40) has a tank spot of its own (its Energy Tank, block (12, 8)). Its
sprite set holds only the Chozo statue (0x52) in slot 0, so a canister there took slot 1 (VERIFIED on seed 1 of before
this batch: Arachne there, Cn slot 1, `tools/spikes/m15-playtest/core_x.py`). When the fight starts the statue loads
the Charge Beam Core-X's graphics into slots 0-4 and its colours into OBJ rows 8-12 (mf `chozo_statue.c`:
`SpriteLoadGfx(PSPRITE_CHARGE_BEAM_CORE_X, 0, k)`, `SpriteLoadPal(.., 0, 5)`; its graphics 5 slots long in the image,
VERIFIED by reading), and the canister wrote its tiles over slot 1 every 16 frames and its colours over row 9 every
frame: a broken Core-X, for either hero (the canister stands for Samus too in the one pool). VERIFIED by the
`loaders` mutation below: with the old count, after the statue's load (done through the probe), slot 1 and row 9 are
not the Core-X's. The fight itself was not run (the spikes could not start it by placing the hero).

Thirteen other sprites load another sprite's graphics this way at run time, from slot 0 (read in mf: a boss's Core-X
appearing, Arachnus and Zazabi forming over all eight slots, Ridley, the gunship's end, the SA-X's cutscene). The sets
of the tank rooms hold two of them: the arena's statue and Main Deck room 38's Morph Ball Core-X (VERIFIED, counted).
**Fix** (`src/soma/pickups.c` `set_free_slots`, `SET_LOADS`): a set holding such a sprite counts the loaded sprite's
slots from 0 as taken (every palette loaded so has no more rows than its graphics has slots, VERIFIED by reading). In
the arena the canister now stands in slot 5 (VERIFIED, both heroes); in room 38 it has no slot and shows section 7's
whole BG picture (INFERRED from the count; not run). The canister's break uses the same count. Not changed: the LEVEL UP
sign and the element effects (`combat.c`) take the highest free slot, 7, above every 5-slot Core-X, and already count a
live sprite outside the set (lane SX); INFERRED enough for the two formations, not run.

**Without the MARS base:** no image on the vanilla base has the station's table (the one pool and the station's table
need MARS), so no canister stands there and no picture of ours writes a sprite slot (INFERRED from the build's options;
no fight run on the vanilla base).

## 9. The check, its mutations, resources

**`seed-canister-slots`** (`tools/emu_checks/playtest_seed.py`): seed 1 with its Charged Swing at Catacombs' spot and
a soul at the arena's and at Data Courtyard's (swapped in from other station spots), for Soma (the probe's hand-over to
the station) and Samus (New as Samus):

- Catacombs: the swing stands whole as sprites (Cn on, a slot, five entries);
- the Charge Core Arena: the canister's slot is past the Core-X's graphics (its length from the image); then the
  statue's load done as the statue does it (`SpriteLoadGfx(0x56, 0, k)`, `SpriteLoadPal(0x56, 0, 5)` through the
  probe's CALL) and 40 frames: slots 0-4 and OBJ rows 8-12 hold the Core-X's own graphics and colours, byte for byte
  as the image has them;
- Data Courtyard with MARS's Yakuza bit: no slot (0xFE), and the BG picture's lower half where Aria's canister body has
  its rows 18-30 (the user's ROM).

PASS (VERIFIED, run). Mutations (VERIFIED, run; each FAILs where it should, for both heroes):
`SOMA_CANISTERS_MUTATE=swing` (`SOMA_MUT_PK_SWING_HALF`): Catacombs; `=loaders` (`SOMA_MUT_PK_LOADERS`): the arena,
"slot 1, among the Charge Beam Core-X's 0-4", "slots [1] and OBJ rows [9] are not its own";
`AOF_TEST_MUTATE=check:half-canister` (the image's BG pictures put back to the half ones): Data Courtyard.

Also run, all PASS: `soma-pickup-pictures`, `soma-canisters-a`, `-b`, `foreign-canister-break`,
`seed-station-pictures`. `make test-unit`: 459 tests OK, one expected failure (VERIFIED, run). The full suite is lane
I's.

**Resources:** no RAM, patch site, OBJ tile or palette row; the canister keeps choosing among the slots its room leaves
free, by a stricter count. **Seed codes move:** `tools/soma_pickups.py` is one of the patcher's files the data version
hashes (`tools/rando/gen/data.py` `PATCH_FILES`), so this batch gives every seed a new code (seed 1 is
`AOF1-HgKLNtSprtVRMrcwNleKBQA` on this branch).

## 10. Batch 15 (2026-11-26): the Charged Swing's canister breaks open

The lead's answer to section 9's question ("Yes", `00-lead-directives.md`, "batch 14 merged; Hammer, the swing's
break, ..."): taking the Charged Swing's canister breaks it open as a soul canister breaks, with no soul flying out.
Merged first: m1 ef45db9 (batch 14).

**Built** (`src/soma/pickups.c`, `cb_start`, `cb_step`). The break (P7) began only for a canister with souls. A
canister with none (the swing; section 7's whole canister) now breaks too: the break's own sequence, as for souls,
with its song and the nine puffs rising where it stood, the canister and its BG picture gone, and MARS's box held until
the last puff is gone; it ends after the puffs (with no soul there is nothing else to wait for). Both heroes: his swing
and her shots break it, as any canister of the station's table.

- **Rooms whose set leaves no slot** (section 7's half-size fallback rooms, Sector 2 rooms 10, 27 and 31 under MARS's
  reactor outage; and the sets with the box, Main Deck room 69, Sector 1 rooms 32, 43 and 47, Sector 4 rooms 6, 28 and
  33): the swing's break takes the two slots MARS's box takes there at that touch, the set's box slot and the next, or
  6 and 7 where the set has no box (mf `MessageBannerInit`, `SPRITE_GFX_SLOT_SPECIAL`). The box is held until the break
  is over (as everywhere) and loads its graphics and colours there afterwards: measured, MARS's box for a station spot
  is held in its loading pose (1, workY 9) in all three kinds of room, so it loads them anew in any case; when a box is
  held already loaded (pose 2) in the slots the break drew in, it is now sent back to its loading pose
  (`cb_step`). A soul canister in those rooms keeps P9's rule (no break there): **Reading**, the lead asked about the
  swing only; the same would work for souls (a question below).

**Check `seed-swing-break`** (`tools/emu_checks/playtest_seed.py`): seed 1 with the Charged Swing at the tank spots of
Catacombs (free slots), Data Courtyard (with MARS's Yakuza bit: no slot, no box in the set) and Habitation Deck (Main
Deck room 69: no slot, the box in the set at slot 2); for Soma (his record made valid by the probe, then the station)
and Samus (New as Samus; her ship's pad pose put to standing, which the rando image's start keeps through the probe's
room loads), each room: struck (his swing) or shot (her beam from two blocks); judged:

- the break: begun once (struct Cb `starts`), no soul, nine puffs, run to its end; its slots 6-7, 6-7 and 2-3;
- MARS's box then shows (pop-up) with its own graphics in its two slots, byte for byte as the image's
  (`sSpritesGraphicsPointers[0x21]`), and closes;
- the swing given: his record's status byte +8 bit 0, or for her the foreign record's bit of the spot;
- nothing left drawn: struct Cn's and Cb's entries none, the spot's BG picture blank.

PASS, six rooms (VERIFIED, run; pictures looked at: the puffs where the canister stood, for both heroes). Mutation
`SOMA_SWING_MUTATE=nobreak` (`SOMA_MUT_PK_SWING_NO_BREAK`, as before this batch): FAIL, 14 problems, every room of both
heroes (VERIFIED, run).

Also run, all PASS (VERIFIED): `seed-canister-slots`, `soma-pickup-pictures`, `soma-canisters-a`, `-b`,
`foreign-canister-break`. `make test-unit`: see the batch's report. **Resources:** none (no RAM, patch site, OBJ tile or
palette row; the break borrows only the box's own slots, before the box loads them). No generator or patcher source
changed: the data version moves only through the release's code bundle, as with any change to `src/`.

**Question for the lead:** in the rooms where a canister has no free slot, soul canisters still give their souls with no
break (round P9's rule). Should they break open there too, in the box's slots, as the swing now does? (Answered
"Yes": section 11.)

## 11. Batch 16 (2026-11-26): soul canisters break open in the rooms with no slot too

The lead's answer to section 10's question: "Yes". **Built** (`src/soma/pickups.c` `cb_start`): where the room's set
leaves no sprite graphics slot, a soul canister's break now takes the two slots MARS's box takes there (the set's box
slot and the next, or 6 and 7), as the swing's does since batch 15; its souls fly out and are taken as anywhere else,
and the box loads its own graphics there after the break. P9's "no break there" is gone for every canister; its
breakage is kept as `SOMA_MUT_PK_SOULS_NO_SLOT`. `soma-canisters` now expects the break in the box's slots in its
rooms whose set leaves none (Main Deck room 69, Sector 4 rooms 6 and 28) instead of no break; its other judgements are
unchanged (the souls, the cells, the set's own slots untouched).

**Check `seed-soul-break`** (`tools/emu_checks/playtest_seed.py`): seed 1 with a red soul swapped into the tank spots of
Data Courtyard (with MARS's Yakuza bit: no slot, no box in the set) and Habitation Deck (no slot, the box in the set at
slot 2); for Soma (his swing) and Samus (her beam), each room: the break begun once, one soul flying out and taken, its
burst, nine puffs, to its end (slots 6-7 and 2-3); MARS's box then shows with its own graphics in its slots, byte for
byte as the image's, and closes; the soul given (his record as Aria's own taking gives it,
`soma_canister_break.give_model`, or the foreign record's bit of the spot for her); nothing of the canister left drawn.
PASS, four rooms (VERIFIED, run). Mutation `SOMA_SOUL_MUTATE=noslot` (`SOMA_MUT_PK_SOULS_NO_SLOT`): FAIL, 10 problems,
both rooms of both heroes (VERIFIED, run).

Also run, all PASS (VERIFIED): `seed-swing-break`, `seed-canister-slots`, `soma-pickup-pictures`, `soma-canisters-a`,
`-b`, `foreign-canister-break`. **Resources:** none (the break borrows only the box's own slots, before the box loads
them).
