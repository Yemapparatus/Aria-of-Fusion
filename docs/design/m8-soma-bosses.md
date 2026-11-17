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
