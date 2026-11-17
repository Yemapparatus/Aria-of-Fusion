# M8, lane B: the story's pads and bosses with Soma on the station (2026-11-17)

Lane B of the Opus 5.5 round (`m8-orchestration.md` 1): the Soma mode's story steps and item bosses, with Soma as the
hero on the station. The plan is `m8-soma-mode.md` (sections 1-9, approved); its section 6 lists "navigation pads seize
either hero; on the vanilla base Adam's briefing never ended with Soma; not tried on MARS", its section 7 the bosses.
Claims are tagged as in every design document: **VERIFIED** (measured or read in this session, how is said),
**INFERRED**, **ASSUMED**.

Everything here was measured in the Soma mode's image as `make samus-mode` builds it (bare MARS base, both hero units,
the mode's starts, links and the Samus mode's pickups), New as SOMA on a blank chip, Mina's question, Yes, and the
station. The spikes are in `tools/spikes/soma-bosses/`: `drive.py` (the image, the trip to the station, then a list of
steps: keys, steered jumps, door-to-door pokes, sprite and RAM dumps, pictures; outputs in `build/soma-bosses/<tag>/`)
and `rooms.py` (which Main Deck rooms hold the story's sprites, read from the ROM through mf's own structures).

## 1. In short

| Step | With Soma | Tag |
|---|---|---|
| Docking bay 0/0 to the first navigation room 0/16 (0/3, the shaft 0/6, 0/7, 0/18) | walked, the shaft climbed with his own jump | VERIFIED |
| The navigation pad in 0/16 | before the repair it took him whenever he walked over it; after it, only when he stops on it | VERIFIED |
| Adam's briefing (on MARS: MARS's hint screen) | ends: about 21 to 27 presses of A, then he is free | VERIFIED |
| 0/16 to the Quarantine Bay 0/71 (0/20 climbed, 0/23) | walked; its Hornoads hurt him (320 to 301 HP) | VERIFIED |
| The Main Deck data room 0/39 | reached door to door by pokes, the Main Deck elevator (0/61 to 0/60) ridden by him; the data pad takes him, the download runs and ends, MARS's message, he is free | VERIFIED |
| Arachnus's arena 0/38 | its two ways in want a one-block passage or Screw Attack blocks, for Samus without items as for him; entered by a poke | VERIFIED |
| Arachnus | forms from its Core-X when he comes; can hurt him (53 HP a touch) and kills him | VERIFIED |
| His swing and spear against Arachnus | they count (beam and missile weaknesses) but do almost nothing: 0.5 a swing against 150 HP | VERIFIED |
| Its Core-X | its shell (30 HP) takes his spear (missile), not his swing; once free the core waits higher than he can jump | VERIFIED |
| Absorbing it | works when he is put there: MARS's "Morph Ball ability recovered", and Samus's equipment gets the ball | VERIFIED |

Repaired in this lane: the pads (section 3), with the check `soma-pads`. Not repaired, for other lanes (section 5): his
damage against bosses (the balance piece), his reach to a waiting Core-X (his jump: the Giant Bat, Malphas), the
arena's ways in (the slide, Skeleton Blaze, or an edit), what a data pad and a Core-X give him (lane P's ability
spots).

## 2. The walk, room by room

- **Rooms.** Read from the ROM (`rooms.py`, mf `RoomEntryRom` +0x20 default sprite data, +0x24 spriteset;
  `sSpritesetPointers` 0x0879ADD8; VERIFIED): navigation pads in Main Deck rooms 9, 16, 32, 56, 66 and 89; the data pad in 39
  (block 7, 10); save pads in 1, 11, 33, 37, 44, 58; Arachnus's Core-X target and its Morph Ball core in 38. Which
  room is the Quarantine Bay: **room 71** (mf `location_text.c`: `case 71: LT_QUARANTINE_BAY`, VERIFIED read), whose
  item spot in MARS's location list is block (6, 9), a Missile Tank (`locations.json`, VERIFIED read; no tank there
  on the bare base, as MARS's seed places it). The first navigation room is 16 (mf `connection_data.c`: the hatches
  `EVENT_NAVIGATION_ROOM_BEFORE_QUARANTINE_BAY` locks are room 16's, VERIFIED read). Arachnus is room 38 (MARS
  `ARACHNUS`, area 0 room 38).
- **The docking bay to the shaft** (0/0, 0/3): walked LEFT (VERIFIED). **The shaft 0/6** (19 x 44 blocks, platforms
  every 2 or 3 blocks): climbed with his own jump in 12 jumps, steered to each platform; two needed a start from the
  platform's far edge, where the next platform's underside stops a jump from the near one (VERIFIED, `build/soma-
  bosses/a10`). His jump: 52 px from the floor with A held (208 sub-pixels, measured in 0/38), enough for 3 blocks.
  The shaft's platforms are Screw Attack blocks (clip value 0x59, `sClipdataBehaviorTypes` 0x083F11E8 says
  `CLIP_BEHAVIOR_SCREW_ATTACK_BLOCK_NO_REFORM` on vanilla and MARS, VERIFIED read): with the Giant Ghost out his body
  would break them under him (INFERRED from `m8-soma-mode.md` 26; not tried).
- **0/7, 0/18 to 0/16**: walked. The event counter stays 0 throughout (MARS's null event; VERIFIED at every step).
- **0/16 to 0/71**: 0/20 climbed in 9 jumps (one start from a slope, VERIFIED), 0/23 dropped through, 0/71 crossed
  with two jumps over its 2-block crates. His HP fell 320 to 301 in the Quarantine Bay (its enemies; VERIFIED).
- **To the data room and Arachnus**: door to door by pokes (`drive.py` `door:N`: put beside the door inside its room
  and walked into it, swinging to open hatches). The walks inside those rooms were not tried. The Main Deck elevator
  0/61 to 0/60 was ridden by him (UP after a tap, as `m4-survey-station.md` found; VERIFIED). Routes: 0/16, 18, 70,
  33, 21, 9, 12, 61, (elevator) 60, 13, 32, 39; and 0/16, 18, 70, 33, 21, 14, 38.
- **Lane B's RAM** 0x03006480-0x030064FF (`m8-orchestration.md` 3): a canary written over it at the station stayed
  intact from the docking bay to Arachnus's fight (VERIFIED, `build/soma-bosses/p4`); boss.c now uses 0x03006480-
  0x03006483.

## 3. Built: the pads take him only when he stops on them

- **What seized him** (VERIFIED read, mf `navigation_pad.c`): every pad of the story (navigation, data, security,
  operations room, recharge) asks `NavPadDetectSamus` (vanilla 0x0802A0B8, 0x38 bytes, the same on MARS: compared in
  the bare MARS base) whether the hero stands on it: feet exactly one sub-pixel above the pad's y and x within a block
  of its middle. The pad's idle sees the hero, plays its 16-frame press (four frames of 4, `sNavigationPadOam_31e278`),
  and then, if it sees the hero again, takes the body (pose 0x36 for a navigation pad, 0x20 for a data pad). Samus
  runs at up to 12 sub-pixels a frame (`SAMUS_X_VELOCITY_CAP`, an eighth of a block plus a pixel) and leaves the
  two-block window in about 11 frames, before the press ends; Soma walks at 6 sub-pixels a frame (VERIFIED: 1,194 in
  200 frames in 0/0) and is still on it after 21. So any walk of his over a pad was a seizure (VERIFIED in 0/16, LEFT
  held: pose 0x36, MARS's hint screen).
- **The repair** (`src/soma/boss.c` `boss_pad_detect`, patch `soma-pad-detect`: a longjump at the function's entry,
  r3 free, the caller's lr kept): the vanilla test, and with Soma's switch set, no while his horizontal speed
  (SomaState +0x0C) is not 0. A hero who stops on a pad is taken as Samus is; one who walks over it is not; one who
  walks off after the conversation lets the pad go at once, as Samus does. With the switch clear nothing changes.
  **Reading:** "the pads seize either hero" (`m8-soma-mode.md` 6) is read as the walk-over seizure; standing on a pad
  to use it is kept, since the station's navigation hints and data downloads need it.
- **The briefing, on MARS:** MARS replaces Adam's briefings with its hint screen (game mode 3, "No traces of your
  equipment from this N...") and its null event (`nonlinear/null-event.s`, read). With Soma it ends: back in play
  after 21 to 27 presses of A (two runs), then he walks (VERIFIED). On the vanilla base (not the mode's image) it was
  not looked at again; with the repair a Soma who walks over a pad is no longer taken there either (INFERRED: the patch
  has the same bytes and guard on every base).
- **The data pad, on MARS:** taken (0x20) 20 frames after he stops, the download (0x37) 29 frames later, then
  `EventCheckDownloadedDataItem`: MARS's message ("Missile data downloaded") and Samus's Missiles (gEquipment's maximum
  missiles 0 to 10); after the message A and a direction free him (VERIFIED). What the spot gives him is lane P's
  (`m8-orchestration.md` 1, P2).
- **The check `soma-pads`** (`tools/emu_checks/soma_pads.py`, the mode's image): as its docstring says. Measured: in
  0/16 he walks over the pad to x 457 (sub-pixels) with 21 refusals and no frame taken; stops at 612, is taken 20
  frames later at 608; the hint 105 frames after; free after 27 presses, walks 43.5 px. In 0/39 over the data pad to
  331, 21 refusals; stops at 486, taken at 480 after 20 frames, the download 29 frames later, Missiles 0 to 10, free
  after 34 presses, walks 43.5 px. VERIFIED. **Mutation** `walk` (`SOMA_MUT_PAD_WALK`: the pads take him as before):
  taken 140 frames while walking over the navigation pad and out of play 34 frames; taken while walking over the data
  pad; fails (VERIFIED, `build/lane-b-mut/soma-pads`).
- **`soma-life` changed to match** (`tools/emu_checks/soma_life.py`, its recharge-pad step, marked "Lane B"): it
  walked him onto a stand-in recharge pad with 60 frames of RIGHT and relied on the walk-over seizure; with the repair
  he walked past it and the check failed on all three bases (VERIFIED). It now walks him to the pad's middle and stops
  there 30 frames before its A presses; it passes on vanilla, mars and mars-demo (VERIFIED). The recharge pad itself
  behaves as the other pads: taken when he stops.
- **Patch site** 0x0802A0B8 (8 bytes, guard on vanilla, mars and mars-demo: `make guards`, VERIFIED). **RAM** 0x03006480
  u16 calls that found him on a pad standing, 0x03006482 u16 calls that refused him moving. No tiles, no palette row.

## 4. Arachnus with Soma (measured, nothing built)

- **The arena's ways in.** From room 14 (door 28 to 38's door 89, x 2, rows 24-26) the corridor meets a pillar at x 18
  with one open block at row 26: a one-block passage. From room 10 (door 86, behind the Gadora at block (30, 16), to
  38's door 88) the corridor's floor at x 36-37, rows 19-22, is four rows of Screw Attack blocks (0x59, read as in 2).
  The right side's shaft (crumble blocks at x 58-59) leads only up to room 84, which has no other door. Samus without
  items stops at both, as he does (VERIFIED: `HERO=samus`, `build/soma-bosses/s1`, `s2`). So the arena wants the Morph
  Ball (Samus) or a slide through a one-block passage (him: Skeleton Blaze, `m8-soma-mode.md` 17), or Screw Attack.
  He was also stopped in the left corridor at x 944 sub-pixels, 3 blocks before the pillar, where Samus walks on to
  1,121 (VERIFIED; the cause was not traced). He was put in the arena by a poke for what follows.
- **It forms and fights.** With him on the arena's floor the Core-X comes down and becomes Arachnus (150 HP, contact
  damage 32, weaknesses beam/bombs, missiles, power bomb, speed/screw: mf `sPrimarySpriteStats`, read) about 870
  frames after he arrives (VERIFIED). Each touch costs him 53 HP (2 x 32 - 11, his rule in `numbers.h`; 320 to 267,
  VERIFIED) and it **kills him**: 320 HP to 0 in about 300 frames of standing and swinging, the death pose 0x3E and
  sub-mode 5 (VERIFIED, `build/soma-bosses/c11`).
- **Can he hurt it.** His swing counts as a beam (`m8-soma-mode.md` 7; `soma.c` `swing_hit`) and Arachnus is weak to
  beams: with the Knife (ATK 5, divided by `SOMA_DMG_OUT_K` 10) a landed swing is half a point. In 600 frames of
  swinging: 2 points dealt, 5 swings refused (they hit its parts, which have no weakness), Arachnus 150 to 148
  (VERIFIED). At that rate a level-1 Soma cannot win (INFERRED: about 300 landed swings, against 6 touches that kill
  him). The figure is the balance piece's (`numbers.h` already says "Bosses would want K = 3-5").
- **Its Core-X.** Arachnus put at 1 HP and swung at: it dies and its Core-X (the Morph Ball core, sprite 0x3F) comes
  out in its shell (30 HP), follows him at his height and hurts him on contact. The shell is weak to missiles only:
  his swings are refused (VERIFIED: refusals counted, its HP unchanged); his spear (the Winged Skeleton, a red soul,
  counted as a missile) takes 4 to 5 a throw (30 to 26 to 21, VERIFIED). With the shell broken the core rises to its
  target and waits there (pose 0x5E) at about 95 px above the floor; his jump's apex leaves his head about 6 px below
  it (feet 52 px up, his box 28 px; the core at 1,604 to 1,621 sub-pixels against his top at 1,663; VERIFIED). **He
  cannot reach it** with a single jump.
- **Absorbing it.** Held at the core by a poke for 20 frames: absorbed (the core gone), MARS's message "Morph Ball
  ability recovered", and Samus's equipment gets the Morph Ball (gEquipment +0xC, 0x00 to 0x40); after the message he
  falls and plays on (VERIFIED, `build/soma-bosses/c18`). The core's touch is Samus's own contact code, which his body
  already feeds (INFERRED from the absorption and the contact damage).

## 5. For other lanes and the integration

- **Lane P (pickups):** the Quarantine Bay is Main Deck room **71** (mf `location_text.c`), not room 7 (the lead's
  directive's Reading says room 7; room 7's hidden Missile Tank at (13, 14) sits behind Power Bomb blocks, 0x57, on
  both sides: VERIFIED read of the MARS base's clipdata). Room 71's spot (6, 9) is walkable from the docking bay
  without anything (section 2). The data pad and the Core-X give Samus's items today (sections 3, 4).
- **Lane E or the placement:** his jump does not reach a waiting Core-X (Arachnus's; INFERRED the same for the others,
  whose targets were not measured): Malphas or the Giant Bat before the first boss, or the core brought lower for
  him. The arena of Arachnus needs his slide (Skeleton Blaze) to enter; the placement must give it before Arachnus or
  an edit must open the arena.
- **The balance piece:** his damage against bosses (half a point a Knife swing against Arachnus's 150) and theirs
  against him (53 a touch).
- **Integration:** `m3-heroes.md` 6 gains the patch site 0x0802A0B8 (`src/soma`, `soma-pad-detect`) and the RAM rows
  0x03006480-0x03006483 (`boss.c`, pads); `CLAUDE.md` and `tools/README.md` gain the check `soma-pads` (one more
  emulator check) and the note that `soma-life`'s recharge step now stops him on the pad; `docs/README.md` an index line for this page.

## 6. Not done

The vanilla base's briefing with Soma standing on a pad (not the mode's image); the walks inside the rooms between
0/16 and 0/39 and 0/38 (pokes were used); why he stops 3 blocks early in Arachnus's left corridor; a save pad with him
in the mode (`m4-survey-station.md` 4: it takes a hero who drops onto it, as before); the Charge Core-X and Zazabi
(piece B2).
