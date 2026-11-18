# M7: a playtest mode for Samus in the castle (design, 2026-11-15; the placement table approved by the lead)

The lead's request and answers are in `00-lead-directives.md` ("a playtest mode for Samus in the castle", 2026-11-15,
night). This document is the plan and the placement table for the lead to approve. Nothing of the mode is built yet.

## 1. The journey, as the games already have it

- **The start: the docking bay, coming down from her ship.** This is Fusion's own new game: the gunship sprite (mf
  `sprites_AI/gunship.c`, `GunshipInit`) starts in pose 0x18 with her in `SPOSE_ON_SAVE_PAD` when no file is being
  loaded, and its beam lowers her (VERIFIED, read). The mode's New as Samus enters there instead of the demo's ride
  into 1/41.
- **Boarding: Fusion's own sequence.** The gunship is Fusion's save point: standing under it, its beam locks her
  (`GunshipLockingSamus`), pulls her up (`GunshipPullingSamusUp`), refills her, then asks to save and lowers her again
  (VERIFIED, read). In the mode the sequence stops after the pull-up: no refill, no save prompt (no prompt may appear
  at a crossing).
- **The departure: the ship-leaving shots of Fusion's ending** (the lead's choice). `ending_cutscene.c` draws the ship
  leaving the station far away and close up (`95830`, `957cc`) inside the cutscene of the station falling into SR388
  (VERIFIED, read). Only those shots are played, cut before the station reaches the planet; then the engine handoff.
  This is the least certain piece: the shots are stages of one cutscene, and running them alone is a study of its own.
- **The arrival: the castle's start, outside, with Mina and Arikado.** Aria's opening room 00-00, where the opening
  scene holds the hero for its dialogue (the unit already holds her through scenes and START skips them).
- **The way back** (the lead asked whether it is possible: it is): talking to Mina (or Arikado) offers a return to the
  station, with Aria's own text box and choice; yes is the engine handoff to the docking bay, coming down from the
  ship as at the start.

## 2. What becomes a Fusion pickup

The castle's room pickups, read from the user's ROM (`tools/spikes/samus-mode/pickups.py`): **115**, each with its
own collected flag (EWRAM 0x02000360). By kind (the pickup's subtype; codes as fusecv's, read in the lead's
diamondsoul notes): money bags 18, consumables (potions, food, books) 36, weapons 28, armour and accessories 23, soul
canisters 10 (3 blue, 2 yellow, 5 grey). These are what the lead listed. Every pickup becomes a Fusion one; Aria's
own collected flag still says whether it was taken, so it does not come back.

**Reading (to be confirmed):** the HP, MP and Heart max-ups, the Magic Seals, and what enemies, bosses and candles
drop stay Aria's (not on the lead's list; the max-ups and seals are not room pickups of this kind).

## 3. Her upgrades and the castle's progression

The ten soul canisters are **vanilla Aria's movement souls** (the soul ids of the canisters, named as in fusecv's
progression codes): Flying Armor (float), Giant Bat (flight), Black Panther (dash), Undine (walk on water), Skula
(walk under water), Gravekeeper (back-dash), Skeleton Blaze (slide), Malphas (double jump), Hippogryph (high jump),
Galamoth (time stop). So the progression is kept where it lives: each canister gets the Fusion upgrade that does the
same job for her where there is one.

| Soma's soul (canister) | Room | Her upgrade | Why |
|---|---|---|---|
| Gravekeeper (back-dash) | 00-05 | Missiles | no gate for her; her first upgrade, as in Fusion |
| Flying Armor (float) | 00-16 | Charge Beam | float carries Soma over gaps her own jump clears; an early beam |
| Malphas (double jump) | 02-05 | Hi-Jump | higher ledges |
| Skeleton Blaze (slide) | 03-10 | Morph Ball | low passages |
| Undine (walk on water) | 04-10 | Bombs | without the Gravity Suit she floats on water already (2026-11-12) |
| Skula (walk under water) | 06-17 | Gravity Suit | moves under water as on land |
| Galamoth (time stop) | 07-22 | Ice Beam | freezing for stopping |
| Giant Bat (flight) | 08-00 | Screw Attack | late |
| Black Panther (dash) | 09-00 | Speed Booster | the dash |
| Hippogryph (high jump) | 09-06 | Space Jump | any height |

The other eight go to equipment spots, area by area, in the order Fusion gives them: Wide Beam (Chapel 01-06), Super
Missiles (Study 02-08), Varia Suit (Dance Hall 03-16), Ice Missiles (Inner Quarters 04-00), Power Bombs (Floating
Garden 05-03), Plasma Beam (Clock Tower 06-09), Diffusion Missiles (Reservoir 07-24), Wave Beam (Top Floor 09-02).
Every upgrade that needs another comes after it (Morph Ball before Bombs and Power Bombs; Missiles before the other
missiles).

**Tanks** fill the other 97: an energy tank where armour was (20, Fusion's number), a power bomb tank at a consumable
or money spot from the Floating Garden on (25: before Power Bombs they would hold nothing she can use), a missile
tank everywhere else (52). Each gives what Fusion's does (energy +100, missiles +5, power bombs +2; MARS's figures
to be read when it is built).

**What only the playtest can tell:** whether every place Soma reaches with his souls she reaches with this kit in
the same order (her own jump, wall jump and the morph ball differ from his moves), and whether any of Aria's gates
asks for something she has no counterpart for (the time stop, the float's longest gaps). The table is the lead's to
change.

The area names are DSVEdit's order of Aria's twelve sectors (INFERRED; they agree with every room this project has
worked in).

## 4. The full table

Generated by `tools/spikes/samus-mode/placement.py` (rules in its header; build/samus-mode/placement.json).

| Room | Area | x, y | Was | Becomes |
|---|---|---|---|---|
| 00-00 | Castle Corridor | 384, 184 | armour or accessory 38 | Energy Tank |
| 00-02 | Castle Corridor | 256, 472 | weapon 16 | Missile Tank |
| 00-02 | Castle Corridor | 456, 584 | weapon 50 | Missile Tank |
| 00-05 | Castle Corridor | 208, 248 | weapon 3 | Missile Tank |
| 00-05 | Castle Corridor | 256, 88 | armour or accessory 25 | Energy Tank |
| 00-05 | Castle Corridor | 256, 376 | Gravekeeper (back-dash) | **Missiles** |
| 00-09 | Castle Corridor | 48, 1096 | weapon 45 | Missile Tank |
| 00-11 | Castle Corridor | 48, 144 | consumable 5 | Missile Tank |
| 00-13 | Castle Corridor | 128, 176 | consumable 0 | Missile Tank |
| 00-15 | Castle Corridor | 48, 296 | consumable 0 | Missile Tank |
| 00-15 | Castle Corridor | 720, 296 | armour or accessory 9 | Energy Tank |
| 00-16 | Castle Corridor | 1136, 104 | Flying Armor (float) | **Charge Beam** |
| 00-25 | Castle Corridor | 32, 88 | weapon 32 | Missile Tank |
| 00-35 | Castle Corridor | 208, 152 | consumable 29 | Missile Tank |
| 00-38 | Castle Corridor | 80, 152 | armour or accessory 21 | Energy Tank |
| 00-38 | Castle Corridor | 176, 136 | consumable 0 | Missile Tank |
| 00-39 | Castle Corridor | 176, 104 | armour or accessory 10 | Energy Tank |
| 00-40 | Castle Corridor | 176, 136 | armour or accessory 30 | Energy Tank |
| 00-41 | Castle Corridor | 48, 152 | money 4 | Missile Tank |
| 00-44 | Castle Corridor | 192, 152 | consumable 0 | Missile Tank |
| 01-01 | Chapel | 48, 120 | consumable 8 | Missile Tank |
| 01-03 | Chapel | 128, 152 | consumable 6 | Missile Tank |
| 01-03 | Chapel | 128, 856 | money 3 | Missile Tank |
| 01-03 | Chapel | 312, 632 | weapon 27 | Missile Tank |
| 01-03 | Chapel | 320, 152 | consumable 1 | Missile Tank |
| 01-03 | Chapel | 784, 152 | consumable 5 | Missile Tank |
| 01-05 | Chapel | 400, 184 | money 3 | Missile Tank |
| 01-06 | Chapel | 448, 120 | weapon 37 | **Wide Beam** |
| 01-07 | Chapel | 616, 216 | weapon 40 | Missile Tank |
| 01-08 | Chapel | 208, 664 | money 5 | Missile Tank |
| 01-08 | Chapel | 672, 152 | money 3 | Missile Tank |
| 01-09 | Chapel | 200, 120 | armour or accessory 17 | Energy Tank |
| 02-00 | Study | 24, 120 | consumable 20 | Missile Tank |
| 02-01 | Study | 448, 127 | money 3 | Missile Tank |
| 02-02 | Study | 128, 184 | consumable 9 | Missile Tank |
| 02-05 | Study | 24, 112 | Malphas (double jump) | **Hi-Jump** |
| 02-08 | Study | 120, 184 | weapon 34 | **Super Missiles** |
| 02-09 | Study | 48, 127 | armour or accessory 29 | Energy Tank |
| 02-10 | Study | 416, 280 | weapon 18 | Missile Tank |
| 02-11 | Study | 48, 232 | weapon 5 | Missile Tank |
| 02-14 | Study | 184, 440 | consumable 26 | Missile Tank |
| 02-17 | Study | 128, 191 | money 3 | Missile Tank |
| 02-21 | Study | 48, 152 | weapon 4 | Missile Tank |
| 03-01 | Dance Hall | 120, 184 | armour or accessory 16 | Energy Tank |
| 03-03 | Dance Hall | 48, 184 | money 3 | Missile Tank |
| 03-06 | Dance Hall | 40, 344 | weapon 42 | Missile Tank |
| 03-07 | Dance Hall | 224, 104 | consumable 7 | Missile Tank |
| 03-08 | Dance Hall | 199, 447 | consumable 1 | Missile Tank |
| 03-10 | Dance Hall | 120, 176 | Skeleton Blaze (slide) | **Morph Ball** |
| 03-12 | Dance Hall | 192, 184 | money 3 | Missile Tank |
| 03-16 | Dance Hall | 48, 184 | armour or accessory 42 | **Varia Suit** |
| 04-00 | Inner Quarters | 256, 184 | weapon 23 | **Ice Missiles** |
| 04-00 | Inner Quarters | 358, 159 | consumable 27 | Missile Tank |
| 04-03 | Inner Quarters | 64, 88 | consumable 6 | Missile Tank |
| 04-05 | Inner Quarters | 48, 152 | consumable 1 | Missile Tank |
| 04-09 | Inner Quarters | 192, 191 | armour or accessory 4 | Energy Tank |
| 04-10 | Inner Quarters | 112, 184 | weapon 9 | Missile Tank |
| 04-10 | Inner Quarters | 656, 184 | Undine (walk on water) | **Bombs** |
| 04-18 | Inner Quarters | 384, 184 | consumable 5 | Missile Tank |
| 05-03 | Floating Garden | 184, 216 | consumable 31 | **Power Bombs** |
| 05-04 | Floating Garden | 192, 328 | money 5 | Power Bomb Tank |
| 05-04 | Floating Garden | 832, 328 | money 5 | Power Bomb Tank |
| 05-09 | Floating Garden | 392, 152 | money 4 | Power Bomb Tank |
| 05-10 | Floating Garden | 392, 152 | money 4 | Power Bomb Tank |
| 05-13 | Floating Garden | 392, 152 | money 4 | Power Bomb Tank |
| 06-03 | Clock Tower | 72, 184 | armour or accessory 6 | Energy Tank |
| 06-09 | Clock Tower | 720, 120 | weapon 14 | **Plasma Beam** |
| 06-17 | Clock Tower | 120, 176 | Skula (walk under water) | **Gravity Suit** |
| 06-21 | Clock Tower | 208, 440 | money 6 | Power Bomb Tank |
| 06-27 | Clock Tower | 120, 120 | weapon 10 | Missile Tank |
| 07-00 | Underground Reservoir | 64, 440 | armour or accessory 28 | Energy Tank |
| 07-01 | Underground Reservoir | 2384, 120 | consumable 4 | Power Bomb Tank |
| 07-02 | Underground Reservoir | 48, 152 | armour or accessory 18 | Energy Tank |
| 07-03 | Underground Reservoir | 112, 88 | weapon 11 | Missile Tank |
| 07-08 | Underground Reservoir | 208, 88 | consumable 6 | Power Bomb Tank |
| 07-09 | Underground Reservoir | 48, 120 | consumable 18 | Power Bomb Tank |
| 07-12 | Underground Reservoir | 496, 72 | consumable 7 | Power Bomb Tank |
| 07-14 | Underground Reservoir | 480, 440 | consumable 2 | Power Bomb Tank |
| 07-15 | Underground Reservoir | 192, 152 | consumable 2 | Power Bomb Tank |
| 07-17 | Underground Reservoir | 672, 120 | weapon 8 | Missile Tank |
| 07-21 | Underground Reservoir | 688, 152 | armour or accessory 22 | Energy Tank |
| 07-22 | Underground Reservoir | 192, 136 | Galamoth (time stop) | **Ice Beam** |
| 07-24 | Underground Reservoir | 48, 120 | weapon 49 | **Diffusion Missiles** |
| 07-25 | Underground Reservoir | 240, 728 | money 5 | Power Bomb Tank |
| 07-25 | Underground Reservoir | 256, 952 | weapon 55 | Missile Tank |
| 07-28 | Underground Reservoir | 160, 216 | consumable 28 | Power Bomb Tank |
| 07-29 | Underground Reservoir | 48, 216 | money 6 | Power Bomb Tank |
| 07-31 | Underground Reservoir | 400, 88 | armour or accessory 41 | Energy Tank |
| 07-32 | Underground Reservoir | 176, 120 | weapon 29 | Missile Tank |
| 07-33 | Underground Reservoir | 472, 152 | consumable 2 | Power Bomb Tank |
| 07-33 | Underground Reservoir | 416, 1176 | armour or accessory 15 | Energy Tank |
| 07-34 | Underground Reservoir | 48, 136 | money 6 | Power Bomb Tank |
| 07-51 | Underground Reservoir | 48, 136 | consumable 1 | Power Bomb Tank |
| 07-54 | Underground Reservoir | 976, 136 | armour or accessory 43 | Energy Tank |
| 08-00 | The Arena | 80, 128 | Giant Bat (flight) | **Screw Attack** |
| 08-02 | The Arena | 464, 408 | weapon 13 | Missile Tank |
| 08-08 | The Arena | 184, 152 | armour or accessory 27 | Energy Tank |
| 08-15 | The Arena | 200, 136 | armour or accessory 7 | Energy Tank |
| 08-16 | The Arena | 200, 136 | weapon 17 | Missile Tank |
| 08-17 | The Arena | 200, 136 | armour or accessory 39 | Energy Tank |
| 08-18 | The Arena | 200, 127 | consumable 1 | Power Bomb Tank |
| 09-00 | Top Floor | 64, 167 | armour or accessory 8 | Missile Tank |
| 09-00 | Top Floor | 120, 168 | Black Panther (dash) | **Speed Booster** |
| 09-01 | Top Floor | 88, 423 | consumable 7 | Power Bomb Tank |
| 09-02 | Top Floor | 128, 103 | weapon 48 | **Wave Beam** |
| 09-06 | Top Floor | 152, 144 | Hippogryph (high jump) | **Space Jump** |
| 09-08 | Top Floor | 464, 151 | armour or accessory 36 | Missile Tank |
| 09-16 | Top Floor | 176, 151 | consumable 7 | Power Bomb Tank |
| 09-21 | Top Floor | 144, 151 | consumable 2 | Power Bomb Tank |
| 09-23 | Top Floor | 80, 119 | weapon 15 | Missile Tank |
| 10-04 | Forbidden Area | 48, 88 | weapon 25 | Missile Tank |
| 10-06 | Forbidden Area | 208, 88 | weapon 22 | Missile Tank |
| 11-24 | Chaotic Realm | 48, 184 | consumable 2 | Power Bomb Tank |
| 11-28 | Chaotic Realm | 176, 184 | consumable 6 | Power Bomb Tank |
| 11-29 | Chaotic Realm | 24, 120 | consumable 7 | Power Bomb Tank |

totals: {'Energy Tank': 20, 'Missile Tank': 52, 'upgrades': 18, 'Power Bomb Tank': 25} upgrades: 18

## 5. The pieces, once the table is approved

| Piece | What | Estimate |
|---|---|---|
| Start | New as Samus enters Fusion's own new game in the docking bay (the gunship lowers her) | 0.5 aw |
| Boarding and departure | the gunship's pull-up without refill or save prompt, the ending's ship-leaving shots alone, the handoff | 1.5 aw (the shots are the uncertain part) |
| Arrival | the castle's start in 00-00 with the opening scene of Mina and Arikado, her held through it | 0.5 aw |
| The way back | a choice in Mina's (or Arikado's) conversation, the handoff to the docking bay | 1 aw |
| Pickups | the 115 pickups drawn as Fusion items (MARS's own item tiles, read from the MARS-patched ROM at build time), collected into her kit with Fusion's jingle and a box naming the item, Aria's flag kept | 2 aw |
| Checks and the image | each piece with its check and a mutation; a `make` target for the mode's image | with each piece |
| Freezing (added 2026-11-15) | her Ice Beam, Ice Missiles and Diffusion Missiles freeze Aria's enemies as Fusion's freeze its own, and a frozen enemy is standable | 1 aw; **built** in its side session (`m7-samus-freeze.md`, check `samus-freeze-mars-demo`) |

## 6. Who builds what, and what each may take (2026-11-15)

The lead allowed a fan-out. Three streams, each on its own branch; what they share is assigned here so that none
claims what another does (the map of `m3-heroes.md` section 6 is still the record, each stream adds its own rows):

| Stream | Where | EWRAM it may take | OBJ palette row | Patch sites |
|---|---|---|---|---|
| The journey (start, boarding, departure, arrival, the way back) | the session that wrote this, `m1/crossing-prototype` | the Fusion and Aria units' own and the kernel's own areas; none of the Samus unit's | none | Fusion's gunship and new game, Aria's start and Mina's conversation |
| Freezing | side session, own worktree | 0x0203DC90-0x0203DCBF (48 bytes) | 14, if one is needed (never used by an Aria entry: `m5-samus-castle.md` 1) | its own, in `src/samus` |
| Pickups | side session, own worktree | 0x0203DCC0-0x0203DCFF (64 bytes) | none without asking: OBJ tiles and rows for the item graphics are its first study | its own, in `src/samus` (the canister gate is already there: `samus-aria-canister`) |

## 7. Built: the start, the boarding, the departure, the castle's start (2026-11-15)

`make samus-mode` builds the mode's image: `build/samus-mode/aria-of-fusion-samus-mode.gba` (bare MARS base, both hero
units, `build_combined.py --samus-mode`, `layout.json` `samus_mode`, links `crossings/links-samus-mode.json`, none).
Check `samus-mode` (`tools/emu_checks/samus_mode.py`). VERIFIED unless marked.

- **The start.** A Fusion arrival through door 0 of Main Deck room 0, the no-hatch door under the gunship that is
  Fusion's own new-game start (`crossings/fusion.json` `md-docking-bay-ship`, read with `tools/fusion_doors.py`). A
  fresh arrival is Fusion's first room load of a game, so the gunship starts in its new-game pose and lowers her as in
  Fusion: measured, pose 0x20 on the pad, y 119 to 178 over 60 frames, then 0x39 facing the screen
  (`tools/spikes/samus-mode/ship_start.py`). No code of ours does this; on the MARS demo base the same arrival gives
  that seed's kit, which is why the mode is built on the bare MARS base (a new game with 99 energy and nothing).
- **The boarding and the departure** (`src/fusion/crossing.c` `fusion_mode_board`, `fusion_mode_depart_frame`;
  `hooks.s`; patches `fusion-mode-gunship-refill` at 0x0801FE78 and `fusion-mode-ending`, the ending's jump-table word
  at 0x0800029C, both of group `samus-mode`, so only the mode's images have them). Standing under the ship, Fusion's
  own lock and pull-up take her; the step after, which would refill her and ask to save, writes the live copy and the
  records as an exit does and starts Fusion's own fade of the final escape, which takes the main loop to its ending.
  The ending's first cutscene shows the station falling towards SR388 and the ship leaving it; when its sub-stage
  reaches the impact, the picture is faded to black over 16 frames and the kernel hands over to the castle's start,
  before the impact is drawn. Measured: boarding at frame 124, the ending at 126, the ship leaving for 189 frames,
  the impact's sub-stage at 339, the handover at 359. The first version waited with the BIOS's VBlankIntrWait and
  hung: Fusion's interrupt handler sets its own `gVBlankRequestFlag`, never the BIOS's flag, so the fade waits as
  Fusion's main loop does. State: Fusion IWRAM 0x03006370.
- **The castle's start** (`crossings/aria.json` `castle-start-00-00`, with the new arrival field `opening`). Where
  vanilla's new game puts its hero after the prologue (measured on vanilla, `tools/spikes/samus-mode/vanilla_start.py`:
  screen (120,141), camera (32,560), facing right; the opening scene holds him about 50 frames later). Every other
  arrival marks the opening as seen (event flag 0x20 and the first red soul, what the scenes leave behind); this one
  leaves it unseen, so Aria plays it: the mosaic, then Soma's "Oh...Mmm......" with Arikado, Mina beside her.
  Measured with her: the hold from her first frame, x 168 as vanilla's hero, A takes the conversation on.
- **Not yet as vanilla: the end of the opening.** After its first conversation the opening holds her and does not go
  on; on vanilla the hero is free at that point and the next parts follow. INFERRED: a step of the scene waits for
  something of Soma's own update (his getting up), which her update does not do. START, Aria's own skip, frees her
  (measured: she walks on into 00-03). Making the rest of the opening play for her is a study of Aria's scene script.

`samus-mode` judges each part against the games' own figures: Fusion's release (poses 0x20 to 0x39, 60 px), the
boarding leading into the ending with no save prompt, the ship-leaving stage for at least 120 frames and the handover
within 20 frames of the impact's sub-stage, vanilla's start x (168) with the scene holding her within 120 frames, A
taking the conversation on, START freeing her and RIGHT moving her. Mutations: `nodepart`
(`FUSION_MUT_NO_DEPART`, the ship refills and asks to save as on the station: 4 judgments fail) and `seen`
(`ARIA_MUT_OPENING_SEEN`, the opening marked seen at the castle's start: she stalls there, 2 fail).

**Still to build:** the pickups and the freezing come from the two side sessions' branches (section 6). The way back
through Mina's conversation is section 8.

### 7.1 The way back: what is measured so far (2026-11-15)

- **Talking to Mina works for her.** After the opening (START once its first conversation ends), UP beside Mina (x 120
  to 139 in 00-00) takes the player through Aria's hold and opens Mina's own dialogue box (her portrait, "Mina
  Hakuba"); A ends it and the hold is lifted. It is the opening's own scene object (00-00's special object 0x20 with
  script 3, slot 27 when measured) that runs it: the opening and Mina's later conversation are one scene
  (`tools/spikes/samus-mode/mina_talk.py`, `HERO=samus`).
- **Still to find:** where that conversation ends in the scene's script, and Aria's own yes/no prompt (the statue's)
  with a text of ours, so that "return to the station?" follows it; yes is the handover to `fusion:md-docking-bay-ship`
  (`AOF_MODE_RETURN_ARRIVAL`). Found and built: section 8.

> The departure was changed on 2026-11-16 (the lead's sixth play report): the station is taken out of the scene and the
> hand-over follows the ship pulling out, `m7-sixth-report.md` 2.

## 8. Built: the way back, "Return to the station?" (2026-11-15)

The lead's question was "Would it be possible to add an option to return to the station via a dialogue interaction
with Arikado or Mina?" Built in `src/aria/mode.c` (all of it under `AOF_SAMUS_MODE`), reached by one patch of group
`samus-mode` (and one on the Fusion side, 8.4), so only the mode's images have it; `make demo` and `make demo-mars`
are byte-identical to before (SHA-1 6f474d72... and 7689bb62..., compared before and after). VERIFIED unless marked.

### 8.1 Where the conversations end

Read in the cvaos disassembly (`ref/cvaos/asm/code/code_08050A3C.s`, `code_08060B98.s`) and measured:

- **The opening's scene, script 3** (`sub_0805CED0`; its create `sub_0805CE28` makes Mina and Arikado as the scene's
  entities +0x14 and +0x18). After the opening its state is 10: beside Arikado (checked first) or Mina, and UP or B
  pressed, it takes the hold (`gEwramData+0x42C` bit 0), stops the player and starts that one's dialogue with
  `sub_08067934` (Mina 0xD, whose whole line is "......", her portrait and name; Arikado 0xE). State 11 waits for
  `sub_08067A04` to say the dialogue is over, then ends the talk with `sub_0805B66C` (box closed, hold lifted) and goes
  back to state 10. So "Mina's conversation ends" is script 3 going from 11 to 10.
- **Mina is there on the first visit only.** Script 3's create deletes the scene once event flag 0x20 (the opening
  seen) is set, so leaving 00-00 and coming back finds no Mina: the room's other scene object, **script 27**
  (`sub_08066094`, create `sub_08066024`, needs flag 0x20), is there instead, Arikado alone. Its state 1 waits for
  UP or B beside him, state 2 for the dialogue's end, state 3 for a walk that follows some talks; both end in state 1
  through `sub_0805B66C`. His first talk on a later visit is a long story conversation (64 presses of A, measured);
  later ones are short. Measured with `tools/spikes/samus-mode/mina_later.py`. This matters for the mode: every
  arrival at the castle's start after the first resumes the live copy, where the flag is set, so only Arikado can
  offer the way back on those visits.

**Reading** (the lead's words were "Arikado or Mina"; the task named Mina): every conversation with either of them in
00-00 ends with the question -- Mina's and Arikado's in the opening's scene, and Arikado's on every later visit.
Without the later one the way back would vanish after the first trip.

**Reading:** whichever hero is in play is asked. A crossing keeps its hero and nothing in `mode.c` looks at who the
hero is. Measured with Soma too (New as Soma on an image whose Soma start is the castle's start,
`tools/spikes/samus-mode/way_back.py` `HERO=soma`): the question, No, Yes, and he arrives in the docking bay under the
ship with his own HUD. That was measured on an image where Fusion is a fresh game at the return, before the repair of
8.4; Soma's return after a whole journey is not measured.

### 8.2 The question: Aria's statue prompt with our text

Aria's own yes/no is the save statue's (00-14, special objects 28 and 29; `Object1CUpdate` 0x0805474C, its prompt
drawn by `sub_08054280`), looked at with `tools/spikes/samus-mode/statue_prompt.py`. It has three parts:

- **the text**: "Save the game?", "Yes" and "No" (strings 0x34A, 0x34B, 0x34D), drawn by Aria's text engine into the
  glyph area 0x06005000 and shown on BG0 by map cells of BG row 14 (rows 5-6, 8-9);
- **the boxes**: OBJ sprites from the statue's own graphics set, **in OBJ palette row 14** (measured: the box entries'
  rows), drawn by a child entity (`sub_080544E8`) that picks the red or the dark box from the statue's cursor;
- **the keys and sounds** (state 2): LEFT for Yes and RIGHT for No (held keys), A answers, B is No; sound 0xF1 on a
  move, 0xF0 for No, 0xF3 for a save.

`mode.c` keeps the first and the third and draws the boxes differently. Why: the boxes need the statue's graphics in
OBJ VRAM, which is short while she is in the castle (`m5-samus-castle.md` 11), and OBJ palette row 14, which section 6
gives to the freezing stream (this stream has no OBJ row). The text engine draws each glyph cell in two colours, the
glyph's and a background one (`sub_0803FEA4`: `gEwramData+0x115C4` and `+0x115C6`). So each box is its text's own
cells, with a run of spaces on the text row above for its top. The BG palette needs nothing new. Every room already
holds the statue's two rows: BG rows 13 and 14 were measured identical in 00-00 and 00-14, and 00-00's own layers use
rows 0-5 only. The question box is index 2 (near black) with white text. An option is index 1, which is red in
row 14 and dark in row 13, so the cursor moves by rewriting the option's map cells between the two rows. The text is
"Return to the station?" (116 pixels in Aria's font, centred in an 18-cell box), with "Yes" and "No" where the
statue's are. A picture: `build/test/samus-mode/6-question.png`.

The text engine's state (48 bytes from `gEwramData+0x11598`) is put back after the drawing, and the glyph area and the
map cells are zeroed when the question closes.

Two choices differ from the statue, both against an answer the player did not mean:
- the cursor starts on **No** (the statue's on Yes): a talk ends with A, and a second A should not cross the world;
- A and B do not answer in the question's **first 10 frames**. Arikado's talk closes its box a few frames after its
  last A, so a player pressing on through it met the question already answered (measured with the frame-by-frame
  probe behind `way_back.py` `WHO=later`).

### 8.3 How it is reached, and what Yes does

- **The hook** (`hooks.s` `aria_hook_scene_script`, patch `mode-scene-script`, a long jump over 0x0805B598-0x0805B59F
  in `Object20Update`, guard 18 bytes up to the resume instruction at 0x0805B5A8): `aria_mode_scene(entity)` calls the
  scene's script itself, through the same table (0x085266D8). When script 3 has just gone from 11 to 10, or script 27
  from 2 or 3 to 1, in room 00-00, the question opens. While it is up the script does not run (its own trigger would
  answer UP or B), and the player is held through the scene's own hold. The hook sets bit 0 of `gEwramData+0x42C`
  again after the talk's end cleared it, and `Object20Update` then calls `SetPlayerInput(1, 0)` every frame.
- **No** (or B): the boxes are cleared and the talk is ended again with `sub_0805B66C`, as the talk's own end did; the
  hold is lifted on the next frame (measured: 1 frame) and she walks on.
- **Yes**: the boxes are cleared, BLDCNT and BLDY (Aria's shadow registers) darken the picture one step a frame from
  1 to 16, and on the frame after the black one has been shown she leaves through `aria_leave` (crossing.c), exactly
  as an exit does. The live copy and the hero records are written, nothing is committed, and the kernel hands over to
  `AOF_MODE_RETURN_ARRIVAL` (`layout.json` `samus_mode.return_arrival`, `fusion:md-docking-bay-ship`, entry 0x0026).
  Measured: 19 frames from the A press to the hand-over, 17 black frames, the station lit 35 frames after the press.
  The first version handed over in the same frame as it wrote BLDY 16, so the darkest frame never reached the screen
  (Soma's picture was still partly lit at the hand-over); it now waits one frame.
- **RAM**: four bytes at EWRAM 0x0203F7F8, between the Aria unit's visitor hook and its adventure word: phase,
  cursor, a frame counter (the 10-frame guard, then the fade), the scene's slot.

### 8.4 The station's side of the return

**Found:** after a whole journey Fusion does not lower her at the return arrival. Fusion resumes its live copy, written
when she boarded, so `gIsLoadingFile` is 1 when the room loads. `GunshipInit` (mf `sprites_AI/gunship.c`,
0x0801FC18) then takes its idle pose 0x2, not the new-game release 0x18, which only a fresh game gets. She stood under
the ship (pose 4, y 175), `GunshipIdle` locked her on the pad after 36 frames, and the mode's boarding and departure
ran again: Yes sent her straight back to the castle. The spike `way_back.py` had not shown it, because its image
started Samus in the castle and Fusion was a fresh game at the return. The extended check below found it.

**Repaired on the Fusion side** (`src/fusion`, mode only; the session that owns the journey agreed it belongs with this
feature). When the arrival that resumes is `AOF_MODE_RETURN_ARRIVAL`, `fusion_arrive` sets a request byte
(`FUSION_MODE_RELEASE`, Fusion IWRAM 0x03006371, next to the departure's 0x03006370; 0x03006371-0x0300637F are the way
back's). Patch `fusion-mode-gunship-release` (group `samus-mode`) puts a long jump (through r1) over `GunshipInit`'s
test of `gIsLoadingFile` at 0x0801FC6C. `hooks.s` `fusion_hook_gunship_init` clears the request and goes on at
0x0801FC8C, the new game's branch (gunship pose 0x18, Samus `SPOSE_ON_SAVE_PAD`). Without a request it re-does the test.
Nothing global changes: `gIsLoadingFile` and 0x03000BE3 stay as the resumed load set them (the room load and MARS's
start location read them). The release, not Fusion's own continue at the ship (0x1A), because section 1 promises she
comes down from the ship as at the start, and the release ends in gunship pose 0x46, which waits until she has walked
away, so standing still cannot board her again. The guard covers 0x0801FC6C-0x0801FC8F, the same bytes on vanilla, mars
and mars-demo. Measured: the release after the way back is New's to the frame (poses 0x20 to 0x39, y 119 to 178, facing
at frame 92). The second boarding then has the first's figures: the boarding at frame 124, the ending at 126, 189 frames
of the ship leaving, the hand-over at 359.

### 8.5 The check

`samus-mode` goes on after the journey's own parts (the docstring of `tools/emu_checks/samus_mode.py` has the
details):

- **question**: Mina's talk, then the question on No; RIGHT held for 20 frames does not move her; LEFT gives Yes and
  RIGHT No.
- **no**: B closes it within 30 frames and she stays in 00-00, with no hand-over, walking on.
- **yes**: Mina again, LEFT, A. The fade (at most 24 frames to the hand-over), then a crossing judged as every crossing
  is: black until Fusion is lit and in play, within the 60-frame budget, no kernel screen. The entry must be the
  return arrival's and New's own. At the station Fusion must release her as at the start (poses 0x20 to 0x39,
  lowered 60 px), and in 120 frames standing still after that she must not be boarded again (the departure byte
  stays 0, Fusion stays in play, never on the pad). On the chip, every committed copy of both games and the
  directory's save count and committed bytes are as before, and Aria's live copy is flagged.
- **again**: board and depart again, the castle's start resumed with no opening, Arikado's talk, the question, Yes,
  the station.

Breakages, each run (VERIFIED, 2026-11-15):
- `noquestion` (`ARIA_MUT_NO_QUESTION`, a talk ends as in vanilla Aria) fails question, no, yes and again;
- `noreturn` (`ARIA_MUT_NO_RETURN`, Yes answers as No does) fails yes and again ("no hand-over"), while question and
  no still pass;
- `norelease` (`FUSION_MUT_NO_RELEASE`, the return arrival makes no request: the fault of 8.4) fails yes and again;
- the journey's own `nodepart` and `seen` still fail boarding, departure and castle, and now everything after them
  too (11 and 7 judgments).

`samus-mode` takes about 11 s with one emulator.

## 9. The playtest image, all four pieces together (2026-11-16)

The lead said "Yes, merge them": the side sessions' branches are merged into `m1/crossing-prototype` (the way back,
freezing, the pickups), and `make samus-mode` now builds the mode with the pickups as well (`--samus-pickups
seeds/samus-pickups.json`; the check `samus-mode` builds the same image). Freezing applies to her in the castle in
every image (`m7-samus-freeze.md`); the pickups only in the mode's (`m7-samus-pickups.md`).

`make test` on the merged tree: 186 unit tests, 138 of 138 emulator checks. Images: the mode
`build/samus-mode/aria-of-fusion-samus-mode.gba` SHA-1 b0c78580, demo 7694264e, MARS demo 4af4cb79.

**Not as in vanilla, known:** the opening holds her after its first conversation until START (7); the Energy
Tank's capsule is drawn grey-green (the items share her rows 2 and 3: `m7-samus-pickups.md` 3).
**Not run:** a whole playtest by hand; Soma's own return after a whole journey (the way back's note, section 8).


## 10. A randomized seed (2026-11-17)

The lead: "Can you make a randomized seed of Samus in the castle that's logically beatable?", and "copying Fuse's
requirements is allowed if you can assign equivalents to the samus powers" (`00-lead-directives.md`).
`make samus-random SEED=n` (`tools/samus_random.py n`) writes `seeds/samus-random-n.json`, her 115 castle pickups
shuffled, and builds `build/samus-random-n/aria-of-fusion-samus-random-n.gba` (the mode's image with that seed in
place of the approved table; everything else as `make samus-mode`).

- **The logic** is Fuse's normal requirement file (`third_party/fuse-logic/`, copied, credited in `THIRD-PARTY.md`),
  its 118 locations matched to the castle's 115 pickups by their room entity record (all 115 matched). Each of its Aria
  tokens is read as what does that job for Samus, section 3's own mapping: Malphas Hi-Jump, Skeleton Blaze Morph Ball,
  Hippogryph and Giant Bat Space Jump, Black Panther and the rush souls Speed Booster, Skula Gravity Suit, Galamoth Ice
  Beam; Flying Armor, Undine and Gravekeeper nothing (her jump, her floating, no gate), Kicker Skeleton never (its gate
  also opens with Hippogryph); the Ancient Books and the ending's three souls are not pickups and count as held. The
  six items those tokens name are the progression; the other twelve upgrades and the tanks are filler.
- **The fill:** each progression item in turn goes to a spot reachable with every progression item not yet placed
  (assumed fill), never to Graham's, Julius's or the Chaotic Realm's spots; the rest at random. A sweep from nothing
  must then collect all six and reach Graham (Fuse's `dracula` with the souls and books counted as held: the Top Floor
  and the Space Jump), or the seed is refused.
- **Stricter than the game, on purpose:** the approved table itself fails this logic (the sweep collects 4 of the 6:
  with Space Jump for every Hippogryph and Giant Bat gate, the Top Floor and its Space Jump close each other), though
  the lead played it through. So a seed this tool accepts asks no more of her than the logic says, and possibly less.
- **Seed 1** (`seeds/samus-random-1.json`): Morph Ball 05-10, Gravity Suit 04-10, Hi-Jump 05-04, Ice Beam 07-32,
  Speed Booster 03-10, Space Jump 02-17; all 115 spots reachable at the end. Its rows pass `samus_pickups.py check`;
  the image boots and Fusion's release lowers her under the ship (run once). Not played.
