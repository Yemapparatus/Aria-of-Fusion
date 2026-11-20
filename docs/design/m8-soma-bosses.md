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

## 6. Not done (B1)

The vanilla base's briefing with Soma standing on a pad (not the mode's image); the walks inside the rooms between
0/16 and 0/39 and 0/38 (pokes were used); why he stops 3 blocks early in Arachnus's left corridor; a save pad with him
in the mode (`m4-survey-station.md` 4: it takes a hero who drops onto it, as before); the Charge Core-X and Zazabi
(piece B2).

## 7. B2: the Charge Core-X and Zazabi with Soma (2026-11-17)

Piece B2 of the lane. Measured in the mode's image as section 1 says; each boss room was loaded by a poke through one
of its doors (`drive.py` `warp:A/D`: gCurrentArea, gLastDoorUsed, gSubGameMode1 = 3, as Fusion's door code does;
VERIFIED, the room loads and play resumes), since the routes there are not his yet. Spike runs are under
`build/soma-bosses/<tag>/` (c1-c4 the Charge Core-X, z1-z13 Zazabi, a20-a21 Arachnus again).

### 7.1 In short

| Question | Charge Core-X (Sector 1 room 40) | Zazabi (Sector 2 room 18) | Tag |
|---|---|---|---|
| Reach it | walked from the room's right door (82) to the Chozo statue; the way to the room not tried | the corridor from its left door (40) meets a 4-block wall (64 px): his jump (52 px) does not clear it; Malphas's double jump does (by 5 sub-pixels) | VERIFIED |
| Does it start | his swing breaks the statue's fake ball (1 HP, weak to beams): the statue becomes the Core-X (0x56) | Zazabi (0x4B, 100 HP) forms from its waiting Core-X once he is in the arena | VERIFIED |
| Can it hurt him | yes: 19 a touch (contact 15), its charge shots 49 (30); a level-1 Soma 320 to 165 in the won fight | yes: 59 a touch (its parts' contact 35); about 2,000 HP lost in a 5,300-frame fight. Its grab is dropped (he is never swallowed) | VERIFIED |
| Can he hurt it | eye (33 HP, missiles only): his spear yes, his swing no. Before the repair 4-5 a spear; after, 11 | not at all before the repair (no Fusion projectile, weakness none); after, 10 an attack into its falling mouth | VERIFIED |
| Does it end, does its Core-X come | yes: the core goes to its target and one jump from the platform under it absorbs it; Charge Beam bit set; MARS's message frees him after A | yes: ten hits; the High Jump Core-X comes in its shell (40 HP, his spears break it), waits, one jump absorbs it; High Jump bit set; freed after A | VERIFIED |

Built: `boss.c` `boss_k` (his damage scale against bosses, provisional) and `boss_attack` (Zazabi's own damage rule
for his attacks), called by one marked line each in `soma.c` `swing_hit` and `combat.c` `spear_hits`. Checks
`soma-boss-charge` and `soma-boss-zazabi`.

### 7.2 Measured

- **The Charge Core-X's room.** Room 40 of Sector 1 holds the Chozo statue (sprite 0x52) at (352, 1920) with its fake
  ball (secondary 0x27, 1 HP, weak to beam, missiles and power bombs: mf `sSecondarySpriteStats`, read), a Core-X
  target (0x0E) at (1184, 1472), and no Core-X until the ball breaks (mf `chozo_statue.c`: the ball's death makes the
  statue load the Charge Beam Core-X; read, and VERIFIED in the room). The Core-X is a shell (0x28, 1 HP, no weakness)
  and an eye (0x29, 33 HP, weak to missiles only; contact 15 each). It follows the hero at 1.125 blocks above his
  feet (mf `BeamCoreXMoving`), so it sits on him; his spear starts 12 px in front of him and 27 px up and falls at
  22.5 to 28 degrees, so it reaches the eye only with the core 100 to 260 sub-pixels in front of him: the spike's
  fight back-dashes away and throws in that band (`kite`).
- **His damage before the repair** (K 10 for every sprite, `numbers.h`): the Winged Skeleton's spear has ATK 45 and
  costs 12 MP (Aria's red soul table, record 1, read); 4 or 5 a landed spear. In 900 frames of the fight: 7 throws
  (his 80 MP), 22 dealt, the eye at 11, his HP 301 to 40 (VERIFIED, `w4`; again with the mutation, `c4`: 18 dealt,
  eye alive, MP 9). His MP came back at about 1 every 70 frames (4 to 9 in 360 frames, VERIFIED `w4`): a level-1 Soma loses that fight (INFERRED).
- **After the repair** (boss K 4): 4 throws, 3 landed, 11 each, the eye dead about 300 frames into the fight; his HP
  320 to 165 (`c3`), 282 to 214 in the check (VERIFIED). His swings are refused by the eye's weakness, as Samus's
  beam is (VERIFIED: refusals counted).
- **The Charge Core-X absorbed.** The freed core goes to its target and waits (pose 0x5E) at about (1205, 1478), above
  the platform at row 27 (y 1727): one jump of his from there reaches it (his top about 1,407 at the apex), it is
  absorbed (pose 0x5F), Samus's beamStatus gets bit 0 (Charge Beam), his HP is refilled by its `SpriteUtilRefillSamus`
  (233 to 320), and MARS's message lets him go after about 21 to 24 presses of A (VERIFIED, `c2`, the check).
- **Zazabi's room.** Room 18 of Sector 2: from the left door the corridor (rows 5 to 8, floor at y 575) meets a
  wall of solid blocks at x 6-7 rows 5-12, with a 2-block gap above it (rows 3-4) and the arena beyond (floor at row
  21, y 1343) (clip values read in RAM, VERIFIED). His single jump reaches y 392 (feet 183 sub-pixels up): stopped.
  Malphas's double jump (SomaState +0x22 bit 2 set by a poke), RIGHT held: apex y 315, 5 sub-pixels above the wall's
  top (320); he lands on it and drops into the arena (VERIFIED, `z4`, `z5`). Samus without items has the High Jump
  only after this room in vanilla; her own jump is higher than his (not measured here). So the lead's move (Malphas at
  the Quarantine Bay) is what lets him in; with the Giant Bat's flight it would be easy (not tried).
- **Zazabi forms and hurts him.** Its waiting Core-X (0x44, the High Jump core, in its shell 0x5E of 40 HP) turns into
  Zazabi once he is in the arena (VERIFIED). Its parts touch for 35 (mf), 59 to him; standing still a level-1 Soma
  dies in about 1,160 frames (VERIFIED, `z6`: death pose 0x3E, sub-mode 5). Its grab (mf `SSC_ZAZABI_CAN_GRAB`:
  `SAMUS_SET_POSE(SPOSE_GRABBED_BY_ZAZABI)`, 0x3C) is one of the requests his unit drops (`soma.c` `soma_set_pose`;
  VERIFIED: S.dropped counted 2, the last 0x3C, in 1,800 frames of the fight): he is never swallowed and takes the
  mouth's touch as a hit; Zazabi lands and goes on, as when Samus is not caught.
- **Why he could not hurt it.** Zazabi's health moves only in its own `ZazabiProjectilesCollision` (read): a normal
  missile or a charged Charge Beam in a box of 1 block either side and 0.75 block plus a pixel above and below its
  position takes 10, and its idle clamps the health to 80, 60, 40, 0. A missile counts only after
  `ZazabiEnableProjectilesToPassThrough` cleared its "affects the environment" bit: a projectile flying UP through
  the mouth's front while the primary falls (poses 0x1B, 0x1C) after the jumps that cannot be hit (work3 0). His
  attacks are not projectiles, and the sprite loops find no weakness (none) and its parts immune: in 1,800 frames of
  swinging, nothing (VERIFIED, `z7` before the repair). Traced frame by frame (`z8`): in the open-mouth fall the
  body's damage box stays above his sword (the box's bottom reaches y 1,154 on the last falling frame; his sword's top
  is at 1,199); the mouth-front part (secondary 0x5A, slot 0) opens to a box of 80 sub-pixels either side and 64 deep,
  and comes down onto him (mouth y 808 to 1,282 over about 120 frames), then Zazabi lands (pose 0x1E).
- **The repair, Zazabi's rule for him** (`boss.c` `boss_attack`): in that same window (primary pose 0x1B or 0x1C,
  work3 0), an attack of his (a swing frame, a flying soul) whose box meets the mouth-front part's box is one missile:
  10, Zazabi's hurt flash (ISFT 41) and its hurt sound (0x285 through `SoundPlayNotAlreadyPlaying`, vanilla 0x08002854,
  the same 0x40 bytes on MARS and the MARS demo, VERIFIED compared), once an attack. So he swings at the open mouth as
  it comes down on him, where Samus shoots up into it. **Reading:** this is the vanilla window with his reach; the
  lead may prefer another rule.
- **The fight after the repair.** With his HP poked to 9,999 and the spike's bot (under it in the window, swinging as
  the mouth comes within 60 px; else 3 blocks away): ten hits, every health step 10, Zazabi dead after about 5,300
  frames (ten open-mouth falls, about 650 frames apart), his HP 9,999 to about 7,990 (VERIFIED, `z10`, the check).
  Samus can land two missiles in one fall (the clamp then takes a phase a fall: INFERRED from the code, not measured),
  so his fight takes about twice her falls.
- **Its Core-X.** Zazabi dies, the High Jump Core-X comes in its shell (40 HP, weak to missiles; it follows him at his
  height like Arachnus's): his spears break it at 11 a landed spear (12 once the per-sprite remainders add up; 45 in
  all), his swings are refused (VERIFIED, `z11`, the check). The freed core waits at its target (1120, about 1080), 80
  px above the floor; one jump of his from under it absorbs it (pose 0x5F), Samus's suitMisc gets bit 0 (High Jump),
  and MARS's message frees him after about 21 presses of A (VERIFIED, `z12`, the check).
- **Arachnus at boss K 4** (`a21`, put in the arena by a poke as in section 4, HP poked): 1,200 frames of Knife swings
  landed 15 hits for 18 (1.25 each; at K 10 it was 2 in 600 frames); its core's shell (30 HP) took 11 a spear
  (VERIFIED). Arachnus's 150 HP is still about 120 Knife swings: section 7.4.

### 7.3 The checks

- **`soma-boss-charge`** (`tools/emu_checks/soma_boss.py`, mode image, MARS only): as its docstring says. Measured: the
  Core-X formed 145 frames into his swings at the statue; the eye dead 254 frames into the fight, 33 dealt by 3 spears
  on the boss scale, his HP 282 to 214; absorbed at once on the jump; free after 21 presses; beamStatus 0 to 1.
  **Mutation** `SOMA_BOSS_MUTATE=k` (`SOMA_MUT_BOSS_K`, bosses on K 10): the eye outlived him (he died 1,085 frames
  in); fails (VERIFIED).
- **`soma-boss-zazabi`** (same file): measured: over the wall to (948, 1343); Zazabi dead after 5,319 frames, ten steps
  of 10, ten hits counted by `boss.c`, none outside the window; his HP 2,006 down; the shell broken in 566 frames (45
  dealt); absorbed at once; free after 21 presses; suitMisc 0 to 1. **Mutation** `SOMA_BOSS_MUTATE=zazabi`
  (`SOMA_MUT_ZAZABI`: his attacks pass through as before): 9,000 frames, no hit, 65 frames of his attacks in the
  mouth's box counted outside the rule; fails (VERIFIED).

### 7.4 His damage against bosses: a provisional figure for the lead

**Provisional: K 4 for bosses** (`boss.c` `BOSS_DMG_OUT_K`; every other sprite keeps `numbers.h` K 10). The bosses and
cores it covers are Fusion's primary ids 0x3A (Arachnus), 0x4B (Zazabi), 0x3F and 0x44-0x49 (the ability Core-X),
0x56-0x59 (the beam Core-X), and their secondary sprites. Zazabi's own rule (7.2) is a fixed 10 a hit, as vanilla's,
and does not use K.

| Figure | K 10 (before) | K 4 (built) | Source | Tag |
|---|---|---|---|---|
| His first spear (ATK 45, 12 MP) against a boss | 4.5 | 11.25 | Aria's red soul table | VERIFIED read |
| Samus's missile against the same | 10 | 10 | mf `NORMAL_MISSILE_DAMAGE` | VERIFIED read |
| His Knife (ATK 5) against a boss | 0.5 | 1.25 | Aria's weapon table | VERIFIED read |
| Samus's beam | 2 | 2 | mf `NORMAL_BEAM_DAMAGE` | VERIFIED read |
| The Charge Core-X's eye (33) | 8 spears, more than his 80 MP; he lost | 3 spears; he won, HP 320 to 165 | `w4`, `c3` | VERIFIED |
| Arachnus (150) with the Knife | about 300 landed swings | about 120 landed swings | `a21`, section 4 | INFERRED from the measured rate |
| Arachnus's and the High Jump Core-X's shells (30, 40) | 7, 9 spears | 3, 4 spears | `a21`, `z11` | VERIFIED |

Why 4: it makes his first red soul worth about Samus's missile, which is what the Core-X eyes and shells take, so the
early Core-X fights cost him about the shots they cost her (3 against her 4 for the Charge Core-X's eye). It does not
make the Knife a beam: against Arachnus, which Samus fights with missiles and beams, he would still swing about 120
times. A lower K (2: spear 22, Knife 2.5) halves that but makes the Core-X a single throw or two. A weapon found before
Arachnus (the placement's Short Sword or Cestus) changes it more than K does. **For the lead to choose**; the balance
piece (`m8-orchestration.md` 6) may also scale his damage taken from bosses (59 a Zazabi touch against her 35).

### 7.5 What other lanes and the integration must know

- **Lane E:** two marked lines in `soma.c` `swing_hit` and two in `combat.c` `spear_hits` (Lane B comments; the K
  becomes `boss_k(slot)`, and `boss_attack` is called once per attack frame). Noticed, not changed: his sprite loops
  (`swing_hit`, `spear_hits`) do not skip sprites with `SPRITE_STATUS_IGNORE_PROJECTILES` (bit 15) or `HIDDEN` (bit 13),
  which Fusion's projectile code skips (mf `projectile.c`, read): the Charge Core-X's eye can take his spear while it
  is closed, where Samus's missile cannot (INFERRED from the code; not measured).
- **Lane P / the placement:** Zazabi's corridor needs Malphas (or the Giant Bat) before Zazabi; the Charge Core-X needs
  nothing; both cores are reached with one jump. The absorbed core gives Samus's item today (Charge Beam, High Jump);
  what it gives him is the ability-spot piece.
- **Integration:** `m3-heroes.md` 6 gains `boss.c`'s RAM 0x03006484-0x03006489 (u16 Zazabi hits, misses outside the
  window, boss-scale hits) and the symbol `sa_SoundPlayNotAlreadyPlaying` (0x08002854); `CLAUDE.md` and
  `tools/README.md` gain the checks `soma-boss-charge` and `soma-boss-zazabi` (two more emulator checks); the
  provisional boss K belongs with the other numbers (`numbers.h`) once the lead decides.
- **Not done:** the routes to rooms 1/40 and 2/18 (pokes); a level-1 Soma winning Zazabi (it hurts him far more than
  he can take: the balance piece); Samus's own fight measured for comparison; the eye's closed state for his attacks.

## 8. Round 3: Serris, Mega-X and the Wide Core-X with Soma (2026-11-18)

Lane B of round 3 (`m8-orchestration.md` 10): the item bosses after Zazabi in the placement's order (`m8-soma-mode.md`
3.1 and 18, with the lead's two moves): Serris (Black Panther), Mega-X (Galamoth), the Wide Core-X (a weapon,
Hrunting); Yakuza, Nettori, Nightmare, the Wave Core-X and Ridley are left (8.6). Measured in the **playtest image**
(`make samus-mode`'s options: bare MARS base, both hero units, the mode's starts, links, the Samus mode's pickups and
**Soma's pickups**, so that an absorbed Core-X gives the spot's own thing; round 1 built without Soma's pickups). Each
boss room is loaded by a door poke (`warp`, as in 7), since the routes are not his yet; the double jump (Malphas, the
Quarantine Bay's, which `soma-walk` proves he takes by keys) is given by a poke of his ability flags; his HP is set
to 9,999 once the fight starts, so the checks measure what each does to the other, not a level-1 Soma's survival
(the balance piece's). Spike: `tools/spikes/soma-bosses/drive.py`, now with `PICKUPS=soma` (the playtest image),
`IMAGE=NAME` (reuse a built image), `WEAPON=n` (an Aria weapon owned and equipped in the castle before the trip) and
`REFILL=1` (his MP kept up in `kite`); runs `s1`-`s6` (Serris), `m1`-`m6` (Mega-X), `w1`-`w2` (Wide Core-X) under
`build/soma-bosses/`.

### 8.1 In short

| Question | Serris (Sector 4 room 42) | Mega-X (Sector 6 room 13) | Wide Core-X (Sector 3 room 25) | Tag |
|---|---|---|---|---|
| Reach it | right door (26); LEFT over the platforms; it comes when he stands on the third (blocks 33-35) | left door (25); over the room's platforms; it comes when he passes within 4 blocks of it | right door (50); LEFT down the ledges to the lower floor; the scientist stands there | VERIFIED |
| Does it start | yes, as for Samus | yes | his swing (a beam to it) turns the scientist into the Wide Core-X | VERIFIED |
| Can it hurt him | its head's touch 49 (30 in Fusion; 2 x 30 - DEF 11) | the shields 29 (20), Mega-X 69 (40) | 21 a touch (16), 89 (50) | VERIFIED |
| Can he hurt it | his spear (a missile); before the repair 1 or 2 a spear and Serris never reacted; after, 9 or 10 and it reacts as to a missile | only with a heavy weapon (a charged beam to it); the Knife and the spear take nothing | his spear on the eye, 9 or 10 (150 HP: 16 spears) | VERIFIED |
| Does it end, does its Core-X come | yes: the Speed Booster Core-X, its shell (50) broken by spears | yes: the Varia Core-X, its shell (180) broken by 19 spears | yes: the eye dies, the core goes to its target | VERIFIED |
| Does the spot give his thing | absorbed by one jump from the third platform's end: **Black Panther** (blue soul), MARS bit 6 | absorbed by a double jump from the middle block: **Galamoth** (ability soul), bit 9 | absorbed by a double jump from the floor: **Hrunting** (weapon), bit 0xC | VERIFIED |

Built: Serris on `boss.c`'s boss list (8.2). Checks `soma-boss-serris`, `soma-boss-megax`, `soma-boss-wide` (8.5).
Nothing else needed repairing for these three; Mega-X's weakness is a question for the lead (8.3).

### 8.2 Serris

- **Read** (mf `serris.c`, `sprite_data.c`): Serris (primary 0xA6) 50 HP, contact 30, weak to the charge beam and
  missiles; its ten parts (0x5B) no weakness and immune. It waits under the floor until the hero stands on the third
  platform (`SerrisGetCurrentSamusPlatform`: x between 11 and 7 blocks left of its spawn x, y in the platforms' band),
  then its blocks between the platforms crumble and it arcs through the pool. **On a hit whose stun timer is 16 on the
  next frame** (`Serris`: `SPRITE_GET_ISFT == 0x10`) it turns immune for 30 frames and then speed-boosts for 7.5 s
  (`gBossWork5` 450), immune, before it can be hit again. Fusion's `ProjecileDealDamage` (vanilla 0x080835F8) gives a
  hit of more than 3 the stun timer 17, of 3 the timer 9, of 1 or 2 the timer 5 (read). Dead, it spins for 3 s and
  becomes the Speed Booster Core-X (0x45, already on the boss list) with its shell (0x5F, 50 HP, contact 30, missiles
  only). MARS (`nonlinear/bosses.s`, read) spawns Serris only while MajorLocations bit 6 is clear, so a Serris beaten
  by him stays beaten (INFERRED from the read and the bit seen set).
- **His touch.** Each touch of its head costs him 49 (VERIFIED: six falls of 49 in the check; 2 x 30 - DEF 11). Samus
  takes 30 of her 99 (read).
- **Before the repair** (K 10 for Serris, which was not on the boss list): spike `s5`, the old `kite` bot from the
  platform, 2,400 frames: 29 throws, 2 landed, Serris 50 to 47, and its properties never showed the immune bit after
  a hit (VERIFIED). With the round-3 bot and the mutation (below): every spear 1 or 2, the stun timer read 4 the frame
  after (5, counted down), never the reaction; 629 throws and 7,408 frames to kill it (VERIFIED,
  `build/mut-r3-serris`). Not a block (it does die) but not Fusion's fight: Serris never speed-boosts for him.
- **The repair** (`boss.c` `boss_id`): Serris (0xA6) is a boss, so his attacks on it take the boss scale (numbers.h
  `BOSS_DMG_OUT_K`, 2, PROVISIONAL): a new Soma's spear (worth 19, `m8-soma-mode.md` 47) takes 9 or 10, Samus's
  missile 10 (mf `NORMAL_MISSILE_DAMAGE`, read), and the stun timer 17 makes Serris react as it does to her missile.
  His damage taken from it goes through `BOSS_DMG_IN` (1 / 1 now; `life.c` asks `boss_sprite`).
- **After** (the check): six landed spears, 9, 10, 9, 10, 9 and the last 3 it had left, each followed at once by the
  immune bit (the speed-boosting phase); Serris dead 4,523 frames into the bot's fight (110 throws); the shell's 50 in
  984 frames of spears; the core waits at (2018, 385), over the gap left of the third platform, 80 px over the
  platform's top; one jump left from the platform's end absorbs it (11 frames into the jump, the double jump not
  needed); the box "Black Panther" / "Blue soul", his record +0xF9 0x00 to 0x10 and nothing else (lane P's rule,
  `m8-soma-pickups.md` 10), MARS bit 6; after the box RIGHT moves him (VERIFIED). Samus needs 5 missiles (50 / 10,
  read), he 6 spears.
- **Seen, not traced (lane E's water):** walked LEFT past the third platform he steps onto the crumbling blocks and
  falls into the pool; there he stood at y 843 (under the surface) for about 200 frames before sinking to the floor
  (spike `s3`). The check keeps him on the platform.

### 8.3 Mega-X: only a heavy weapon hurts it (for the lead)

- **Read** (mf `mega_x.c`): the primary is the Varia Core-X (0x46, already on the boss list), waiting until the hero
  is within 4 blocks of it across and up (`SpriteUtilCheckSamusNearSpriteLeftRight(4 blocks, 4 blocks)`); then
  Mega-X (secondary 0x78: 100 HP, contact 40, **weak to the charge beam only**) with eight shields circling it (0x4A:
  1 HP, contact 20, charge beam only); on a hit with the stun timer 16 it is immune for 60 frames. It follows the hero
  at 5 or 1.125 blocks above him in turn (128 frames each). Dead, it shrinks into the Varia Core-X, whose shell (0x60:
  180 HP, contact 40, missiles only) is immune for 180 frames after each hit and sends out an X parasite (at most six)
  as its stun timer ends. Samus: 10 charged Charge Beam shots for Mega-X (`CHARGED_CHARGE_BEAM_DAMAGE` 10), 18
  missiles for the shell (read).
- **With the Knife** (a sword, class 0: a beam to Fusion, `soma.c` `swing_hit`): spike `m3`, 1,500 frames of swings
  at it: 4 refused by its weakness (charge beam only), nothing dealt; it and its shields cost him 214 HP (VERIFIED).
  His spear is a missile, which Mega-X does not take (read). **So he cannot beat Mega-X without a heavy weapon** (class
  1, whose swing counts as a charged beam: lane W's and lane E's rule, `soma.c` `swing_hit`).
- **With the Broadsword** (Aria's weapon 18, class 1; owned and equipped in the castle before the trip, so his record
  and figures have it: his ATK 30): 15 a landed swing on the boss scale; seven landed (15 x 6, then 10), each followed
  at once by the 60-frame immunity; Mega-X dead 5,970 frames in (the bot faces it and keeps swinging, B 3 frames in
  12); eight shields killed; his falls 29 (a shield, 2 x 20 - 11) and 69 (Mega-X, 2 x 40 - 11). The shell: 19 spears,
  180, in 3,671 frames (VERIFIED, the check).
- **Reaching the core.** The room's floor (row 25) is 64 px under the middle block (blocks 15-18, row 21, one block
  thick); the core waits at (1121, 1023), 80 px over that block. From the floor a jump (A 14 frames), let go 4 frames,
  and the double jump toward the block (16 frames) land him on it (VERIFIED, spike `m6`: three key timings tried, all
  landed; a single jump does not); then a jump with the double jump under the core absorbs it (16 frames in). The box
  "Galamoth" / "Ability soul", his record +0x138 0x00 to 0x10 and +0x13A 0x00 to 0x20 (its switch, bit 5), MARS bit 9
  (VERIFIED).
- **For the lead.** Mega-X is the Charge Beam's boss in Fusion; the mode's Charge Core-X gives him Vjaya, which is a
  sword (class 0), not a heavy weapon. The heavy weapons the placement puts before Sector 6 (`m8-soma-mode.md` 18) are
  Yasutsuna (Main Deck room 57, a Power Bomb Tank), the Bamboo Sword (Sector 1 room 17), the Tallhammer (Sector 1 room
  32, a metroid spot), the Hammer (Sector 1 room 50, a Power Bomb Tank), the Broadsword (Sector 2 room 9) and
  Dainslef (Sector 2 room 55, a Power Bomb Tank) (read from the table; whether his walk takes one before Mega-X was not
  walked). Choices: keep it (a heavy weapon is his charge beam: the generator's logic must then require one before
  Mega-X), or let any swing count as charged against a sprite weak only to the charge beam, or put a heavy weapon at
  the Charge Core-X. Nothing was changed.
- **Answered** (the lead, 2026-11-19, round 4: "Require a heavy weapon before Mega X", the first choice): built as a
  rule of the logic and checked against the placement, 9.2. (Earlier the same day the lead also had Mega-X take any
  weapon, `m8-soma-mode.md` 58; both stand, 9.2.)

### 8.4 The Wide Core-X

- **Read** (mf `scientist.c`, `beam_core_x.c`): the room holds the boiler's control pad and an infected scientist
  (0x53; 1 HP put back every frame; weak to beams, missiles and power bombs). A hit that leaves its stun timer at 5 or
  more makes it turn and, after 60 frames, become the Wide Core-X (0x57, on the boss list since round 1): its eye
  (0x55, 150 HP, contact 16, missiles only, passed by projectiles while closed) and shell (0x54). MARS spawns it while
  MajorLocations bit 0xC is clear (`bosses.s`, read). Samus: 15 missiles (read).
- **Measured** (the check): his swings turned the scientist into the Wide Core-X 109 frames after he began; the eye
  took 16 spears (9 and 10 in turn, 152 dealt) and died 2,965 frames in; his falls 21 (its touch, 2 x 16 - 11) and 89
  (a shot); the core waits at (539, 958), 96 px over the lower floor: a jump with the double jump from under it
  absorbs it (20 frames in). The box "Hrunting" / "Weapon", his record +0x61 (Hrunting's count) 0x00 to 0x01, MARS bit
  0xC (VERIFIED). Spike `w2`: the old `kite` bot stuck in the room's corner with the core on him (one spear in 3,000
  frames), which is why the round-3 bot walks under a core that sits on him when a wall is at his back.

### 8.5 The checks

All three in `tools/emu_checks/soma_boss.py` (the playtest image as `make samus-mode` builds it, MARS only; one tracer
session each from a blank chip: New as SOMA, Mina's question, Yes, the docking bay; then the door poke). The round-3
bot (`spear_bot`) throws his red soul when a spear thrown now would meet the target on its present course (the
spear's path from `combat.c`: 12 px in front, 27 px up, 4 px a frame, falling by 1/8 px a frame more each frame;
the target's last move kept up), turns to it first, keeps him on a platform when asked, and leaves a Core-X that sits
on him (a back-dash, or under it to the other side with a wall behind him). Each check reads the seed's thing for the
spot from lane P's tables and wants exactly that change in his record.

- **`soma-boss-serris`**: on the third platform Serris comes; with the bot (9,000 frames at most) it dies; every
  step of its health but the last is 4 or more (the boss scale) and each is followed by its immune bit within 40
  frames (the reaction to a missile); it hurt him; the shell (50) is broken by spears; the core waits, a jump from the
  platform's end absorbs it; Black Panther in his record, the box, MARS bit 6; he moves after. About 15 s. **Mutation**
  `SOMA_BOSS_MUTATE=r3` (`SOMA_MUT_BOSS_R3`: Serris off the boss list): steps of 1 and 2, no reaction; fails (VERIFIED,
  `build/mut-r3-serris`).
- **`soma-boss-megax`**: the Broadsword equipped in the castle (his record's weapon byte is 18 on the station); over
  the platforms the Varia Core-X comes; the bot faces Mega-X and swings; Mega-X dies within 9,000 frames, every step
  but the last 4 or more and followed by the immune bit; the shields and Mega-X hurt him; the shell (180) is broken by
  spears; onto the middle block by the double jump; the core absorbed; Galamoth in his record, MARS bit 9; he moves
  after. About 40 s. **Mutation** `SOMA_BOSS_MUTATE=k` (`SOMA_MUT_BOSS_K`: bosses on the common scale): 3 a swing,
  stun timer 9, no reaction; Mega-X outlives 9,000 frames; fails (VERIFIED, `build/mut-k-megax`).
- **`soma-boss-wide`**: down to the scientist; his swings make the Wide Core-X; the eye (150) is killed by spears,
  every step but the last 4 or more; it hurt him; the core waits; a double jump under it absorbs it; Hrunting in his
  record, MARS bit 0xC; he moves after. About 20 s. **Mutation** `SOMA_BOSS_MUTATE=k`: steps of 1 and 2 (the eye still
  dies in 8,909 frames); fails (VERIFIED, `build/mut-k-wide`).

### 8.6 Not done, and for the others

- **Left for the lane:** Yakuza (Main Deck room 86, Hippogryph), Nettori (Sector 2 room 22, Joyeuse), Nightmare
  (Sector 5 room 20, Skula: weakness none in its stats, read: its own damage rule to be read first, as Zazabi's was),
  the Wave Core-X (Sector 6 room 16) and Ridley (Sector 1 room 27, Giant Ghost). Their primaries (Yakuza 0x51,
  Nettori 0x54, Nightmare 0xCE, Ridley 0xCB) are not on the boss list yet (the Space Jump, Gravity and Screw Attack
  Core-X 0x47-0x49 and the Wave Core-X 0x59 are); each joins when it is fought and checked.
- **Not measured:** the routes to the three rooms (pokes); Samus's own fights (her figures above are read); what the
  Varia shell's X parasites do to him (lane X's); a level-1 Soma's survival (HP 9,999 in every fight).
- **For lane E:** Serris's pool (8.2, seen: he stays at y 843 under the surface for about 200 frames after falling
  in); red souls' strength (E10) changes the spear's worth: the checks want only that a hit is more than 3 (the stun
  timer 17), so they hold for any spear worth 8 or more at K 2.
- **For the integration:** no new RAM, tiles, palette rows, patch sites or symbols. `CLAUDE.md` and `tools/README.md`
  gain three emulator checks (`soma-boss-serris`, `soma-boss-megax`, `soma-boss-wide`); `m3-heroes.md` 6 nothing new;
  `m8-soma-mode.md` 7 can point here for the three bosses and Mega-X's question (8.3).

### 8.7 Measured state at the commit

`EMU_SLOTS=3 make test JOBS=3` in the lane's worktree with Serris on the list: 187 unit tests OK, 216 emulator checks
PASS (`soma-boss-serris` among them), none failed or skipped (VERIFIED, run). `soma-boss-megax` and `soma-boss-wide`
were written while that run went on; with the same `src/` they and the other three boss checks were run again on the
final tree, all PASS (VERIFIED, `build/r3final`). The lane's first run of round 3 (before any change) stopped on a full
disk, not on a check (the laptop's disk was full: `build/` of the main checkout holds about 205 GB); the lane's own
outputs were removed to go on. `make samus-mode` at the commit: SHA-1 a0c83ee55e38fdec238cd6f12d6a23b6377e93a0.

## 9. Round 4: Yakuza, Nettori, the Core-X's X and a heavy weapon before Mega-X (2026-11-19)

Lane B of round 4 (`m8-orchestration.md` 12, the lead's round-4 notes in `00-lead-directives.md`): B4 (Yakuza and
Nettori), B5 (the `heavy` mutation key), the lead's "Require a heavy weapon before Mega X" and "add core-x weapon
spawning x". Measured in the playtest image as `make samus-mode` builds it (8's set-up: rooms by warp, the double jump
poked, HP 9999 once a fight starts, the Broadsword equipped in the castle). Spike `tools/spikes/soma-bosses/r4.py`
(scenarios `look`, `keys`, `yakuza`, `nettori`, `samus` with `HERO=samus` for her own fight, `corex`; outputs in
`build/soma-bosses/r4-<tag>/`, removed with the lane's images).

### 9.1 In short

| Question | Yakuza (Main Deck room 86) | Nettori (Sector 2 room 22) | Tag |
|---|---|---|---|
| Reach it | door 3, LEFT down the ledges to the arena's floor (row 31, feet y 1983) | door 51 and its shaft onto the hall's first pillar; the pits' Samus Eaters trap him (9.4), so the check puts him on the pillar before Nettori | VERIFIED |
| Does it start | it comes 7 frames after he reaches the floor (mf: the hero below 28 blocks) | it is there (2,000 HP) | VERIFIED |
| Samus's own fight | her missile up into its open mouth: 10, stun timer 16 the frame after; about seven a mouth | her missile from the pillar: 10, stun timer 16 after | VERIFIED (`HERO=samus`) |
| His hits, off boss.c's list | the Broadsword at the top of a double jump into the open mouth: 3 a hit, timer 8, its eye shut; one hit a mouth | 3 a hit, timer 8, a hit every 78 frames or so | VERIFIED |
| His hits, on the list (built) | 15 a hit, timer 16 after, its eye opens at every hit (its answer to her missile); phase 2: 15 as it comes down | 15 a hit, timer 16 after | VERIFIED |
| Can it hurt him | its touch 49, its fire 79 (boss rule, 2 x figure - DEF 11); off the list 6 and 11 | its touch 29; off the list 23 | VERIFIED |
| Does it end | legs fall at half health; phase 2's bouncing body dies; the Space Jump Core-X's shell (240) to spears | dies; the Plasma Core-X's eye (200) to spears | VERIFIED (health set lower, 9.5) |
| Does the spot give his thing | a double jump from the floor absorbs the core: **Hippogryph** (ability soul), MARS bit 14 | under the core in the room's far part, a double jump: **Joyeuse** (weapon), MARS bit 15 | VERIFIED |

**At round 4's integration** (`m8-soma-mode.md` 65.5, VERIFIED there): with the heavy weapon's turn from IWRAM and lane E's savings merged, the Broadsword's swings no longer lag in these rooms, the same hits land two frames sooner and the timer reads 15 the frame after (no lag frame between); the checks take 15 or 16 (`soma_boss.py` `STUN17`), which a hit of 3 or less (9: 8 or 7) still fails.

Built: Yakuza (0x51) and Nettori (0x54) on `boss.c`'s list (`boss_id`; their parts follow them as secondaries); a
Core-X's shell answers his weapon as it answers Samus's beam (9.3); the rule of 9.2; the `heavy` key's define (9.6).
Checks `soma-boss-yakuza`, `soma-boss-nettori` (new), steps added to `soma-boss-charge` (`xspawn`) and
`soma-boss-megax` (`place`, and its fight's heavy-rule count).

### 9.2 A heavy weapon before Mega-X: the rule, the placement and the logic

- **The rule** (`tools/soma_logic.py` `NEEDS`): Mega-X needs a heavy weapon (Aria's class 1, read from the user's ROM:
  his charged beam, `soma.c` `swing_hit`) before it. `python3 tools/soma_logic.py check` holds a seed to it: a heavy
  weapon at a row the story's deal reaches before Mega-X (the ability spots before it in MARS's list, the other spots
  of the sectors visited before Sector 6) whose own room his kit then reaches.
- **His kit before Mega-X**, read from the seed (VERIFIED, the tool's output): missile, bomb and speed blocks (Slime,
  Buer, Black Panther), the slide and flight (Skeleton Blaze, the Giant Bat at Zazabi), the double jump (Malphas),
  security level 2; not Power Bomb or Screw Attack blocks (Mandragora, the Giant Ghost come after).
- **The placement meets it unchanged** (VERIFIED, `check`): six rows, Yasutsuna (Main Deck room 57), the Bamboo Sword
  (Sector 1 room 17), the Tallhammer (Sector 1 room 32), the Hammer (Sector 1 room 50), the Broadsword (Sector 2 room
  9) and Dainslef (Sector 2 room 55). No row moved.
- **What the logic knows and does not** (INFERRED and ASSUMED): inside a row's room, a coarse block model (promoted
  from the hero-gates spike: two blocks tall, the slide through one-block passages, the blocks his souls break, the
  hatches his level opens) on the MARS base's clipdata; the route between rooms is not modelled. A station-wide walk
  of the same model was tried and dropped: it stopped at vertical door transitions and elevators, which the coarse
  model does not ride. So a row's route is ASSUMED from the story's order: Yasutsuna's and Dainslef's are Power Bomb
  Tank spots that may want Mandragora on the way (not modelled), and lane P's walker measured Sector 2 past room 0
  closed to him until the lead decides the lidded pockets (`m8-soma-pickups.md` 17.5). The rule is the randomizer's to
  ask; a full route model is that piece's.
- **The step** (`soma-boss-megax` `place`): the seed's Sector 2 room 9 row is one `soma_logic.py` finds before
  Mega-X; in the playtest image he takes it at its spot (the room loaded through door 20, his position written into
  block (13, 4), as `soma-pickups-playtest` takes its canisters): the box "Broadsword" / "Weapon", his record's
  Broadsword count (+0x6A) 1 to 2 (the castle's one and this), heavy by Aria's table (VERIFIED). **Mutation** `place`
  (an image from a seed with every heavy weapon of those rows traded for a sword: the Whip Sword at room 9, the Knife
  elsewhere): the logic finds none and the spot gives the Whip Sword (class 0); fails (VERIFIED). Unit tests:
  `tools/tests/test_soma_logic.py` (ten: the deal's order, the kit, the rule met and broken, the room walk).
- **For the lead:** since `m8-soma-mode.md` 58 ("Make it vulnerable to any weapon") every weapon of his hurts Mega-X as
  a charged beam (`boss.c` `boss_any_weapon`); a heavy weapon differs there only by its figure. Whether "Require a
  heavy weapon before Mega X" also means taking the any-weapon rule back is the lead's: both stand as built.

### 9.3 A Core-X's shell sends out an X at his weapon, as at Samus's beam

- **Fusion's rule** (mf `projectile.c`, `beam_core_x.c` `BeamCoreXShellIdle`, `core_x.c`, `mega_x.c`, read): a beam
  (or missile) that meets a sprite it cannot hurt and that is not immune sets its stun timer to 2
  (`ProjectileSetIsftForSolid`); a Core-X's shell sends out an X parasite (`PSPRITE_X_PARASITE_CORE_X_OR_PARASITE`,
  absorbable) on the frame its timer reads 1, while fewer than six exist.
- **Measured** at the Charge Core-X (Sector 1 room 40, its shell 0x28 has no weakness): Samus's beam every 8 frames:
  X at frames 18, 34, 42, 50, 66 and 90, then six (spike `x1`); his Knife every 12 frames before the repair: none in
  600 frames (`x2`). VERIFIED.
- **Built** (`boss.c` `boss_not_weak`, from `soma.c` `swing_hit` and `combat.c` `attack_box`): an attack of his that
  meets a Core-X's shell it cannot hurt and that is not armoured sets the shell's timer to 2 as her shot does; the
  shell's own code makes the X. Shells: Arachnus's (0x1B), the Charge, Wide, Plasma and Wave Beam Core-X's (0x28, 0x54,
  0x56, 0x58), the ability cores' (0x5E-0x63) and the Ice Beam Core-X's (0x75). After: his Knife, X at 17, 77, 137,
  197, 245, 305 (`x3`); with the mutation none (`x4`). VERIFIED. His thrown souls take the same path, as her missile
  sets the same timer (read); not measured for them.
- **Check step** `soma-boss-charge` `xspawn`: once the Core-X forms, his Knife at it: an X within 18 frames, where the
  shell is, the shell counted (`struct Fx` +0xA, `m3-heroes.md` 6). **Mutation** `corex` (`SOMA_MUT_CORE_X_NO_X`):
  none in 240 frames; fails (VERIFIED). The step left him facing right, and the eye fight's bot then back-dashed into
  the dip at the statue's foot and landed nothing; he is turned left again after it, as the check had him before.

### 9.4 Found, not repaired (for lane E and the lead)

- **The Samus Eater pits hold him** (lane E's): in a pit of Nettori's hall the Samus Eater (0x27) pulls the hero 1 px
  a frame to its middle (mf `SamusEaterEatingSamus`, read). His unit takes any change of Fusion's position it did not
  write for a room load (`soma.c` `soma_update`, "re-seed when Fusion moved Samus") and zeroes his speeds: every
  frame, so a jump rises 13 px and stops (VERIFIED, spike `n5`: x pinned at 546-548, never above y 1350, his HP falling
  15 at a time). Samus jumps out. The repair touches the same re-seed as lane E's "position reset at vertical room
  changes".
- **Yakuza's grab is dropped** (the lead's to decide): Fusion's grab (`SSC_YAKUZA_CAN_GRAB`: Samus's pose 0x40; read
  in mf `yakuza.c`, `sprite_util.c`, `samus.c`) pulls her up, holds her 60 frames and slams her (5 x 30, a hurt), its
  hold draining her; wiggling LEFT and RIGHT frees her (a count +11 at each change, -1 a frame, out at 128). His unit
  drops the request (`soma_set_pose`), Yakuza sees no grab and lets go, and grabs again while he stays under it: poses
  1, 0x2F, 0x30, 9, 0xA and again, about every 50 frames, without opening its mouth (VERIFIED, spike `y2`, 5,000
  frames). Walking out from under it ends it; the checks' bot keeps away. To build as Zazabi's (`m8-soma-mode.md` 59)
  with her wiggle, or to keep dropped: **for the lead**.

### 9.5 The fights at full health (for the lead's balance)

The checks set the health to two or three of his hits a phase (as `soma-boss-charge` sets its eye's); at full health
(INFERRED from the measured rates): Yakuza's first phase is 500 / 15 = 34 mouths about 700 frames apart (about 6.5
minutes) with the Broadsword, where Samus's Ice Missiles (40, read) need two mouths; Nettori is 2,000 / 15 = 134 heavy
hits about 78 frames apart (about 3 minutes), 40 Mandragora screams (50 each, `m8-soma-mode.md` 59), or 50 of her Ice
Missiles. His spear (10) also reaches Yakuza's mouth from the double jump's top (the spear starts 27 px up; the mouth's
box is about 96 px over his head) but was not fought that way. The boss scale (`numbers.h` `BOSS_DMG_OUT_K` 2) and
his red souls' strength are the lead's ("I'll take notes on it as I play").

### 9.6 The checks

- **`soma-boss-yakuza`**: phase 1 (its health set to 500 + two hits - 1 at the first open mouth): two hits of 15, the
  stun timer 16 after each, its eye opened at each, boss.c counted both, it hurt him (49, 79); its legs fall 1,458
  frames in. Phase 2 (500 set to two hits): two hits as it comes down, dead (its code puts 1 back for its death, pose
  0x48). The shell (set to 30) broken by three spears in 463 frames; the core rests at (606, 1605); a double jump from
  under it absorbs it; Hippogryph's nibble and switch in his record (+0x138, +0x13A), the box, MARS bit 14; he moves
  after. About 50 s. VERIFIED.
- **`soma-boss-nettori`**: on the pillar, health set to three hits: 15, 15 and the last, the timer 16 after each,
  boss.c counted three; it hurt him (29); dead 163 frames in. The Plasma Core-X's eye (set to 50) killed by spears in
  1,081 frames; the core rests at (1634, 893) past the wall Nettori took away; under it, a double jump; Joyeuse's count
  (+0x6E) 0 to 1, the box, MARS bit 15; he moves after. About 40 s. VERIFIED.
- **Mutation `r4`** (`SOMA_MUT_BOSS_R4`: both off boss.c's list): Yakuza 3 a hit, timer 8, its eye shut, its legs not
  fallen in 6,000 frames; Nettori 3 a hit, timer 8; both FAIL at their fight steps (VERIFIED).
- **B5, mutation `heavy`** (`SOMA_MUT_HEAVY_BEAM` in `soma.c` `swing_hit`: a heavy weapon needs the beam weakness, as a
  sword). The key named no define until now (round 3's note). Since `m8-soma-mode.md` 58 any weapon hurts Mega-X, so
  the Mega-X fight alone would still pass: `soma-boss-megax` now also wants every hit made by the heavy weapon's own
  rule, none by the any-weapon rule (`struct Fx` +2). Measured: 0 such hits, PASS; with the mutation 13 of 13, FAIL;
  `soma-boss-yakuza` and `soma-boss-nettori` FAIL too (no hit lands: both are weak to the charged beam, not the beam)
  (VERIFIED).

### 9.7 RAM, patch sites, tiles

No new RAM: `struct Fx` +0xA (unused until now, lane B's) counts the shells his attacks met (`m3-heroes.md` 6). No
patch site, OBJ tiles, palette row or symbol.

### 9.8 Next

Nightmare (Sector 5 room 20, Skula: weakness none in its stats; its own damage rule to read first, as Zazabi's), the
Wave Core-X (Sector 6 room 16, the Copper Plate; B.O.X. 2's room, `m8-soma-mode.md` 58) and Ridley (Sector 1 room 27,
the Giant Ghost; mf `ridley.c` answers a timer of 16). Nightmare (0xCE) and Ridley (0xCB) join boss.c's list when
fought; the Wave Core-X (0x59) is on it.


### 9.9 State at the commit

- `make test JOBS=10` in the lane's worktree, run beside another lane's suite (load average about 37): 211 unit tests OK
  (the ten of `tests/test_soma_logic.py` new); 250 of 252 emulator checks PASS. `soma-weapon-gfx-mars-demo` FAILS, the
  known failure of `m8-soma-mode.md` 58.2. `soma-walk` stopped at the tracer's 110 s wall-clock limit with the walk
  going on (goal 22 of 25 reached); run again alone it PASSES in 72 s (VERIFIED, both runs).
- The new checks and steps and their mutations as 9.2, 9.3 and 9.6 say (VERIFIED, each run here: `soma-boss-yakuza`,
  `soma-boss-nettori` PASS, `r4` FAILS both; `soma-boss-charge` PASS, `corex` FAILS it; `soma-boss-megax` PASS,
  `heavy` FAILS it and both new checks, `place` FAILS it).
- `make samus-mode` SHA-1 32cefd164ee7dbd2f78b94431f1512665cbf47be. Nobody has played this image.
- The lane's images and outputs under `build/` are removed after the commit.
