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
(scenarios `look`, `keys`, `yakuza`, `nettori`, `samus` with `HERO=samus` for her own fight, `corex`, `grab`; outputs in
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
- **Answered (the lead, 2026-11-19, `00-lead-directives.md` "round 4's lane questions": "Keep both"):** since
  `m8-soma-mode.md` 58 ("Make it vulnerable to any weapon") every weapon of his hurts Mega-X as a charged beam
  (`boss.c` `boss_any_weapon`); a heavy weapon differs there only by its figure. The question was whether "Require a
  heavy weapon before Mega X" also takes the any-weapon rule back: it does not. Both stand as built; nothing changed.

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
  changes". **Repaired in round 5** (lane E, `m8-soma-engine-r5.md` 1): a pull of a pixel keeps his speed and state,
  and he jumps out onto the pillar as Samus does (`soma-eater`); walking out does not, his walk in the pits' liquid
  being half (round 4's water Reading).
- **Yakuza's grab was dropped** (answered and built: 9.10): His unit dropped the request (`soma_set_pose`), Yakuza saw
  no grab and let go, and grabbed again while he stayed under it: poses 1, 0x2F, 0x30, 9, 0xA and again, about every
  50 frames, without opening its mouth (VERIFIED, spike `y2`, 5,000 frames). The lead answered "Hold, wiggle free".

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

No new RAM for 9.2-9.6: `struct Fx` +0xA (unused until now, lane B's) counts the shells his attacks met
(`m3-heroes.md` 6). Yakuza's grab (9.10) takes `struct Yg`, 0x030066E8-0x030066EF (0x030066C8 on lane B's branch; moved at round 4's integration, `m8-soma-mode.md` 65.12, since `struct Efx` takes 0x030066C8 there), from lane B's unused reserve. No
patch site, OBJ tiles, palette row or symbol.

### 9.8 Next

Nightmare (Sector 5 room 20, Skula: weakness none in its stats; its own damage rule to read first, as Zazabi's), the
Wave Core-X (Sector 6 room 16, the Copper Plate; B.O.X. 2's room, `m8-soma-mode.md` 58) and Ridley (Sector 1 room 27,
the Giant Ghost; mf `ridley.c` answers a timer of 16). Nightmare (0xCE) and Ridley (0xCB) join boss.c's list when
fought; the Wave Core-X (0x59) is on it.


### 9.9 State at the first commit (68be6bb)

- `make test JOBS=10` in the lane's worktree, run beside another lane's suite (load average about 37): 211 unit tests OK
  (the ten of `tests/test_soma_logic.py` new); 250 of 252 emulator checks PASS. `soma-weapon-gfx-mars-demo` FAILS, the
  known failure of `m8-soma-mode.md` 58.2. `soma-walk` stopped at the tracer's 110 s wall-clock limit with the walk
  going on (goal 22 of 25 reached); run again alone it PASSES in 72 s (VERIFIED, both runs).
- The new checks and steps and their mutations as 9.2, 9.3 and 9.6 say (VERIFIED, each run here: `soma-boss-yakuza`,
  `soma-boss-nettori` PASS, `r4` FAILS both; `soma-boss-charge` PASS, `corex` FAILS it; `soma-boss-megax` PASS,
  `heavy` FAILS it and both new checks, `place` FAILS it).
- `make samus-mode` SHA-1 32cefd164ee7dbd2f78b94431f1512665cbf47be. Nobody has played this image.
- The lane's images and outputs under `build/` are removed after the commit.

### 9.10 Yakuza's grab: held, and his wiggle frees him (the lead, 2026-11-19: "Hold, wiggle free")

The lead's answer to 9.4 (`00-lead-directives.md`, "round 4's lane questions: Yakuza's grab, Mega-X, Bomber Armor's
blast, the canister's size"): Yakuza's grab holds Soma as Zazabi's does (`m8-soma-mode.md` 59), and he escapes it with
Samus's wiggle.

**Fusion's grab, read** (mf `sprite_util.c` `SSC_YAKUZA_CAN_GRAB`, `yakuza.c`, `samus.c` `SamusGrabbedByYakuza`):
Yakuza's legs meeting the hero from below (`SPRITE_COLLISION_FLAG_ON_BOTTOM`) ask `SPOSE_GRABBED_BY_YAKUZA` (0x40) and
put Yakuza in pose 0x27. While her pose is 0x40, Yakuza writes her place every frame (its x, 3 blocks, 192 sub-pixels,
under it: `YakuzaUpdateGrabbedSamus`) and drains her (`SpriteUtilTakeConstantDamageFromYakuza`: its contact damage / 10,
3, every 16 frames). It goes 0x28 (grabbed), 0x2A (pulls up to row 16), 0x2C (60 frames high), 0x2E (slams down: when
the floor meets her, `SpriteUtilTakeDamageFromYakuzaSlamming`, 5 x 30 = 150 and a hurt request), 0x2F and 0x30 (lets
go), 9 and 0xA (back to its rounds, able to grab again when 0xA ends). Any frame her pose is not 0x40, Yakuza lets go
(0x2F). Her side: each newly pressed LEFT or RIGHT adds 11 to `gSamusData.counter` and turns her that way; any other
frame takes 1 off it; when it is over 128 at the start of her frame she is let go in mid-air with 48 frames of
invincibility.

**Measured with Samus** (spike `r4.py grab` with `HERO=samus`, the playtest image; VERIFIED):

| Her input while held | Held | How it ends |
|---|---|---|
| none | 336 frames: 0x28 29, 0x2A 200 (her y 1987 to 1215), 0x2C 60, 0x2E 47 | the slam at the floor: energy 801 to 651 (150), pose 0x11 (hurt), invincibility 48; 63 drained before it (21 x 3) |
| RIGHT held | 336 frames, as none | the same: a held key counts once (the counter reached 11) |
| LEFT/RIGHT in turn, a press every 2 frames | 25 frames | let go in mid-air (pose 4), invincibility 47 the frame after, counter 0; Yakuza 0x2F at once |
| the same, every 4 frames | 61 frames | the same (counter 131 the frame before) |
| the same, every 8 frames | 241 frames (held high) | the same; she falls from row 16 |

**Built** (`soma.c`, beside Zazabi's grab; `struct Yg`): `soma_set_pose` honours 0x40 (not while dying or held by
Zazabi): his attack, the bat, a ladder and the Hippogryph are ended as for Zazabi's, Fusion's pose 0x40 is kept so
Yakuza goes on as with Samus. While held, `yak_held` runs instead of his frame: Samus's handler, the same numbers
(`YAK_FREE` 128, `YAK_PRESS` 11, `YAK_IFRAMES` 48, read from `SamusGrabbedByYakuza`), on Fusion's own newly pressed
keys; he is put where Yakuza puts the body and faces the way he last pressed. Free: in mid-air where he was held,
Fusion's pose 4 (Yakuza lets go), Fusion's invincibility timer 48. Yakuza's drain is charged to his HP by life.c's
drain rule (`m8-soma-mode.md` 58); the slam's hurt request ends the hold and goes on as his ordinary hurt (his HP by
`soma_drain_cost`, Aria's air knockback); his death the same way. No other request moves him while held. If Fusion's
pose is no longer 0x40 when his frame begins (Samus's code ran the body in between, as after a swap), the hold ends;
if she is still held, he goes on held (built for the swap rule; no swap during a hold was run: ASSUMED to work). Nothing is
drawn of his own for it: held, he is drawn in his mid-air frame (INFERRED from `soma_gfx.c`: not grounded, no attack).

**Measured with Soma** (spike `r4.py grab`, the same image; VERIFIED):

| His input while held | Held | How it ends |
|---|---|---|
| LEFT/RIGHT in turn, a press every 4 frames | 61 frames, as Samus | let go in mid-air, invincibility 47 the frame after, Yakuza 0x2F at once; 4 HP drained |
| none | 338 frames (Samus 336: Yakuza grabbed him 6 sub-pixels lower), the same poses | the slam at the floor: 48 HP (Fusion's 150 on his scale); 18 HP drained before it; his air knockback, then he lands |

**Check step** `soma-boss-yakuza` `grab`, before phase 1: under Yakuza with a jump every 30 frames until its legs
grab him (Yakuza's 0x27 or 0x28); held with LEFT and RIGHT pressed in turn every 4 frames: Fusion's pose 0x40 kept,
his place Yakuza's own (its x, 192 under its place of the frame before, which it writes before it moves), lifted
(0x2A), freed in 50 to 70 frames (measured 61) with 45 or more frames of invincibility, Yakuza letting go. Then
grabbed again and left alone: lifted, held high and slammed (0x2A, 0x2C, 0x2E; 300 frames or more, measured 307 from
the grab's first frame seen), the slam's hurt 30 HP or more (measured 45) at the floor; `struct Yg` two grabs, one
wiggle, one slam. Phase 1's bot wiggles too if a grab catches him. **Mutation** `grab`
(`SOMA_MUT_YAKUZA_GRAB_DROP`: the request dropped, as before): his unit drops the request at the same frame of the
step as the normal image's grab (504), Yakuza goes 0x27, 0x28 and 0x2F inside one sprite update, he is never held
(held 0); fails at the step (VERIFIED). The step finds a dropped grab by his unit's record of dropped requests
(`SomaState` +0x3A, the last +0x3B: 0x40).

**Phase 2's bot, rewritten.** The step moved the fight's timing, and the old phase-2 bot (swing once it falls low) then
went 4,000 frames without a hit: his blade was live 89 frames, each while Yakuza rose spun and immune (VERIFIED, a
logged run). Yakuza's legless body (mf `YakuzaPhase2`, read) falls hittable with a box 2 blocks over its middle and 1
under, and bounces at the floor or, at random, from up to 5 blocks over it; his standing Broadsword's box is live from
4 frames after B and reaches about 230 sub-pixels over his feet. The bot now stands facing where it will be 5 frames
on and presses B as it falls toward that window (its middle under 420 over his feet, within 160 across): two hits in
324 frames; under the `grab` mutation's different timing, two in 2,061 (VERIFIED, both runs).

**The stun timer's frame-after reading.** A hit of more than 3 sets 17 and Fusion counts it down once a frame in
`SpriteUpdate` (mf `sprite.c`, read). The checks read it the frame after the health fell, and had wanted 16 (Samus's
missile's). With the timings this step brings, a hit of his read 15 in phase 2, and in phase 1 of the `grab`
mutation's run; in the suite at this commit, Nettori's second hit read 15 too (it read 16 before soma.c changed);
under mutation `r4` a hit of 3 reads 8 and 7 by turns (VERIFIED). Why one hit reads one less than
another is not settled (where in the frame his hit lands against Fusion's sprite update, or a lag frame: INFERRED
causes, not measured). `soma-boss-yakuza` and `soma-boss-nettori` now take 16 or 15 (`STUN17`), which still tells 17
from 9.

**RAM:** `struct Yg` at 0x030066E8-0x030066EF (0x030066C8 on lane B's branch, moved at round 4's integration; lane B's reserve; `m3-heroes.md` 6): +0 held, +1 grabs, +2 wiggled
free, +3 let go by the slam (or his death), +4 Fusion's counter, +5 presses this hold, +6 u16 frames this hold.

**State at the second commit** (VERIFIED, each run here):

- `make test JOBS=10` in the lane's worktree, beside two other lanes' suites: 211 unit tests OK; 251 of 252 emulator
  checks PASS; `soma-weapon-gfx-mars-demo` FAILS, the known failure of `m8-soma-mode.md` 58.2.
- `soma-boss-yakuza` PASS: grabbed 504 frames after Yakuza came; wiggled free 61 frames in (invincibility 46 two frames
  after, Yakuza 0x30); grabbed again 6 frames after it could, slammed 307 frames in at y 1972 (the hold high at
  1213): 45 HP, 19 drained before; `struct Yg` 2 grabs, 1 wiggle, 1 slam. Phase 1 two hits (15, timer 16), phase 2
  two in 324 frames, the core absorbed. Mutation `grab` FAILS it at the step (held 0); `r4` FAILS it at phase 1 (3 a
  hit, timer 8 or 7), its grab step passing.
- `make samus-mode` SHA-1 5e21ed17b22430d164b11fbe2a1b264a23ae702e. Nobody has played this image.
- The lane's images and outputs under `build/` are removed after the commit.



## 10. Round 5: Nightmare, Ridley, B.O.X. 2 and its Wave Core-X, the Omega Metroid (2026-11-19)

Lane B of round 5 (`m8-orchestration.md` 13; the lead's words in `00-lead-directives.md` from "after round 4" on, the
Omega in "the Omega Metroid as in MARS", ac4dbd9). Measured in the playtest image as `make samus-mode` builds it (8's
set-up: rooms by warp, the double jump poked, the Broadsword equipped in the castle), each boss first with Samus
(`HERO=samus`). Spike `tools/spikes/soma-bosses/r5.py` (scenarios `look`, `keys`, `fight BOSS FRAMES MODE HPSET`,
`omega`, `event N SCENARIO...`; `GRABLOG=1` logs a grab, `NOREFILL=1` leaves his HP alone; outputs in
`build/soma-bosses/r5-<tag>/`, removed with the lane's images). Every figure below that is not tagged otherwise is
VERIFIED by those runs or by the checks of 10.7.

### 10.1 In short

| Question | Nightmare (Sector 5 room 20) | Ridley (Sector 1 room 27) | B.O.X. 2 (Sector 6 room 16) | The Omega Metroid (Main Deck room 63) |
|---|---|---|---|---|
| Reach it | door 58; RIGHT 60 frames: it rises from below the floor (870 frames to its pose 0x3A) | door 58, LEFT off the ledge to the floor: the frozen body (0xCC) becomes Ridley (302 frames) | door 31 into the arena; it runs at once | door 145 at event 0x68: the room sets 0x69 (EVENT_ENTERED_SHIP_ROOM); to the husk and back 10 blocks: it comes |
| Its own damage rule (read) | none of its own: the generator (part 9, 600) and the eye (part 2, its health 1,200) are weak to the charged beam and missiles; body, arms and turrets armour | none: the body (4,500) weak to the charged beam and missiles; its tail parts armour; the Wave Beam stopped (`RidleyWaveBeamCollision`) | none: legs and centre (500 each) weak to the charged beam and missiles; the front leg covers armour; the centre's death ends it | immune until the event reaches 0x6B (the SA-X's X absorbed); then the beam's weakness |
| Samus's own fight (measured) | her missile 10, stun timer 16 the frame after; under 480 the gravity (Nightmare 0x3B) | missile 10, timer 16 after; its claw grabs her (585 frames in) and carries her | missile 10 on the centre, timer 16 after | the swipe: energy to 1, thrown, kneeling (0x3F), the SA-X comes and dies, its X frees her; absorbed: energy 1 to her maximum (99), the Omega's immunity gone 100 frames later |
| His Broadsword off boss.c's list | 3 a hit, timer 8 | 3, timer 8 | 3, timer 8 or 7 | 3, timer 7 (after the event) |
| On the list (built) | 15 a hit, timer 16 after; his first hit turns the gravity on | 15, timer 16 | 15, timer 15 | 15, timer 15 |
| Can it hurt him | its touch 89 to 178 | its touch 49; its claw grabs him as her (10.3) | 46 a touch (once 169) | its touch 89; a swipe before the X: HP to 1 (10.4); after it: 45, and 180 frames kneeling |
| Does it end | dies; the Gravity Suit Core-X's shell (30) to spears | dies; the Screw Attack Core-X's shell (30) to spears | dies; its brain becomes the Wave Beam Core-X, the eye (30) to spears | dies: event 0x6C |
| His thing (the seed) | **Skula** (yellow soul), MARS bit 0x10 | **Giant Ghost** (blue soul), MARS bit 0x14 | **Copper Plate** (armour), MARS bit 0x13 | none (no spot) |

Built: Nightmare (0xCE), Ridley (0xCB), B.O.X. 2 (0x55) and the Omega (0xC3) on `boss.c`'s list (mutation
`SOMA_MUT_BOSS_R5`); the Omega's swipe as in MARS for him (`boss.c` `boss_omega_swipe`, patch site `soma-omega-swipe`,
`soma.c` `omega_frame`; 10.4). Checks `soma-boss-nightmare`, `soma-boss-ridley`, `soma-boss-box2`, `soma-boss-omega`
and `soma-boss-omega-vanilla` (10.7).

### 10.2 Nightmare: its own damage rule, read first

The lead's plan asked for Nightmare's own rule first, as Zazabi's (5), since its stats say weakness none. Read in mf
`nightmare.c` and `sprite_data.c` (VERIFIED): the primary (0xCE, 1,200) is weakness none and immune to projectiles from
its init: armour. Its fourteen parts are one secondary sprite (0x80, `SSPRITE_NIGHTMARE_PART`, 600, weak to the charged
beam and missiles), told apart by their room slot. The arms and turrets are immune, health 1. Two parts can be hurt:

- **The generator** (slot 9), ignoring projectiles until Nightmare's pose 0x3A (`NightmarePartGenerator`). Under 4/5 of
  its 600 it starts the gravity: Samus slowed (`gSamusPhysics.slowed`, `NightmareReduceSamusXVelocity`), her ice
  missiles falling (MARS: every missile, `nonlinear/bosses.s`), Nightmare's pose 0x3B. At 0 it dies.
- **The eye** (slot 2), hidden until the mask goes (Nightmare's pose 0x1A). It then takes the primary's health (1,200),
  the face sagging at 2/3 and 1/3; at 0 Nightmare dies and becomes the Gravity Suit Core-X.

Both play Nightmare's hit sound when the stun timer reads 16 and its hurt sound on 5. There is no collision code of
its own: Fusion's projectile loops and the weakness table make the whole rule, so his weapons need only the boss
scale. The heavy weapon (the charged beam) and his red souls (missiles) hurt both parts; a sword (the beam) does not,
as Samus's uncharged beam does not.

**Nightmare's gravity on him: built since (10.10, the lead's answer of 2026-11-20).** Before it his unit moved him by
its own speeds and never read the flag, so the slowing did not reach him (VERIFIED since, 10.10: with the flag on his
walk and jump were unchanged). His thrown souls are not Fusion's missiles, so they do not fall, as the lead wants.

### 10.3 Ridley: his weapons, and its claw

- Ridley (4,500, weak to the charged beam and missiles) answers Fusion's hits only: its hit sound when the stun timer
  reads 16, a scream once the damage since the last one passes 500 (`RIDLEY_SCREAM_HEALTH_THRESHOLD`, read), its death
  at 0. On the list his heavy swing takes 15 and sets the timer 17 (16 the frame after).
- **Its claw grabs him as it grabs Samus.** Its contact code (`SSC_RIDLEY_CLAW_GRABBED`) writes the hero's place under
  the claw each frame and hurts through `SpriteUtilTakeDamageFromSprite` with 30 frames of invincibility between. His
  unit takes the place Fusion wrote, so he is carried. Measured with `GRABLOG=1`: grabbed 788 frames in (Samus 585),
  carried round the room, 49 HP every 30 frames (Fusion's 30 by the boss rule), not let go in 3,200 frames; Samus the
  same, not let go in 3,400 (her energy refilled each frame). Fusion's way out is damage: a scream drops the hero
  (`RidleyScreamingInit`, a hurt request) once 500 is taken. His swing reaches Ridley's body while held, his spears
  too. Nothing was changed: it is Samus's rule, and he gets out by hitting it, as she does.

### 10.4 The Omega Metroid as in MARS (built)

**Fusion's fight (read in mf `omega_metroid.c`, `ice_beam_ability.c`, `samus.c`, `sprite_util.c`; measured with Samus,
VERIFIED):**

- The Omega (1,200, the beam's weakness) is immune to projectiles from its init. `OmegaMetroidKilledSaX` clears that
  once the event is at `EVENT_ICE_BEAM_ABILITY_RECOVERED` (0x6B), and only then does it count its damage (a sound on
  timer 16, a step back past 300, defeat at 0, event 0x6C).
- **MARS's `CheckOmegaMetroidVulnerable`** (MARS address 0x0801006E) is that same event test (`Event_SaxAbsorbed` =
  0x6B). It is called inside `SpriteUtilTakeDamageFromOmegaMetroidSwiping` (vanilla 0x08010028), where vanilla tests
  the Ice Beam bit. So MARS's flag is not the Omega's hurt test but the swipe's own rule:
  - before the flag the swipe sets her energy to 1, with a screen shake and a sound;
  - after it, it takes twice the claw's damage (2 x 50).
- After any swipe the contact code sets `gPoseLock` 0x80 and throws her back. `SamusUpdate` then runs only
  `SPOSE_HIT_BY_OMEGA_METROID` (0x3F), which she lands in.
- Its handler frees her after 3 s (a second counter growing each frame by 1 and by her wiggle counter; UP adds 10),
  but counts only while her energy is 99 or more.
- With her energy under 99 and her in that pose, the Omega waits for the SA-X. The SA-X comes, is killed (0x6A) and
  leaves the X. The X, reaching its target, clears the lock and frees her; absorbed, it sets 0x6B and fills her energy
  and missiles (`SpriteUtilHealSamusOfOneTank` each frame).

Measured with Samus (event 0x68 before the room, as a run reaches it):

| Event | Frame |
|---|---|
| energy 99 to 1, the lock (kneeling at 491) | 462 |
| the SA-X | 1,096 |
| 0x6A | 1,566 |
| freed | 1,785 |
| absorbed (0x6B), energy 1 to 99 | 2,011 |
| the Omega's immunity gone | 2,111 |

After the event a swipe took 100 and held her 181 frames.

**With Soma before the repair (measured):** each swipe went through his ordinary hurt: 44 HP by the drain rule, and
Fusion's energy put back to 99. So the Omega never saw him low. It swiped him each time it came, standing where he was
(a hurt on the ground is Aria's flinch, no push), and killed him in seven swipes; no SA-X came. The fight could not be
won.

**Built (the lead: "the same behavior should apply here"):**

- **`boss.c` `boss_omega_swipe`**, reached by a longjump at 0x08010028 (`soma-omega-swipe`, the same 8 bytes on every
  base). With his switch clear, Fusion's routine runs through `boss_orig.s`: each base's own rule for Samus. With it
  set, MARS's rule on every base:
  - Before 0x6B: his HP to 1 as her energy; Fusion's energy left at 1 (with soma.c's mark and life.c's drain mark, so
    nothing puts it back); her screen shake and sound; his hurt, made his air knockback away from the Omega (Fusion
    turns her to the right after the routine: it swipes leftwards).
  - From 0x6B: twice the sprite's damage from Fusion's energy, and his ordinary hurt (his cost by the drain rule, or
    his death).
- **`soma.c` `omega_frame`**, in `soma_update` after Yakuza's grab, runs while the lock has 0x80, while held, or until
  the heal is given:
  - thrown: no keys;
  - landed: kneeling (his crouch, Fusion's pose 0x3F, no attack), freed by her handler's rule on Fusion's energy;
  - the lock cleared by the X: he stands;
  - after a swipe that lowered him, once the event reaches 0x6B: his HP and MP to his maxima, as her energy and
    missiles. This goes through life.c's X refill, capped by his record; it was given 101 frames after the absorption.
- **"Hurt only once the X is absorbed"** is Fusion's own immune bit: nothing of his. His weapons all carry the beam's
  weakness (`swing_hit`'s `need`: the sword the beam, the heavy weapon the charged beam and the beam), so from the
  clearing on every one hurts it: the swing and a thrown weapon's (the gun's) shot.
  - **Reading:** "regular weapons" are those; his souls are not named. A red soul is a missile and does not hurt it, as
    her missiles do not.
- **Its Ice weakness** (the lead's table) is lane R's row for 0xC3. It applies through `swing_hit` and `attack_box` on
  lane R's branch (`lane-R-elements.md`): nothing of lane B's (10.8).

**Measured with Soma after the repair (`soma-boss-omega`, MARS; VERIFIED):**

| Step | What happened | Frame |
|---|---|---|
| Before the swipe | his Broadsword refused 17 times by the Omega or its parts; its health 1,200 kept; boss.c counted nothing | 274 frames |
| The swipe | HP 1, Fusion's energy 1, the lock 0x80 | |
| Kneeling (0x3F) | | 54 frames after |
| The SA-X | | 633 |
| 0x6A | | 1,103 |
| Freed | | 1,322 |
| Absorbed by a double jump | (top y 480) | 20 frames into the jump |
| 0x6B | his HP 320 of 320, MP 80 of 80; the Omega's immunity gone | |
| The fight | three hits of 15, timer 15 after; nine swipes of 45, four holds ended by her count | 1,042 frames |
| 0x6C | | |

`soma-boss-omega-vanilla` (the same image on the vanilla base, without the Samus playtest pickups, which are MARS's)
gives the same figures, frame for frame.

**Since round R2 (lane SX, `m14-sox.md` 5.3, 5.4):** with Soma the SA-X's place is the SO-X's. It bursts into his
souls, which fly back into him and do what the X does when absorbed: the lock cleared, the event 0x6B, Fusion's energy
filled by its own `SpriteUtilHealSamusOfOneTank`. No X is left to jump into, and the checks' absorb step takes the
souls for it. Without the energy heal the holds after 0x6B never freed him (measured: 80 holds in 6,000 frames).

### 10.5 B.O.X. 2: what it needs of him (built), and its Wave Core-X

Read in mf `box_2.c` (VERIFIED). B.O.X. 2 itself (0x55) is weakness none and immune; its parts are one secondary
(0x6C, 500, weak to the charged beam and missiles):

- the front leg covers: immune;
- the legs: open after its start;
- the centre: immune only while it fires missiles with a leg alive. The centre's death ends the fight (`Box2PartCenter`
  puts B.O.X. 2 in its dying pose); its brain rises and becomes the Wave Beam Core-X.
- Its reaction to a hit: on the stun timer's 4 (which a timer of 17 and of 9 both pass) it adds to its jump counter and
  plays its hurt sound.
- Its missiles (0x6D, 5 HP) can be hit by any of his weapons (the beam's weakness); its electric water (0xC5) hurts
  through Fusion's sprite damage like any touch. MARS makes it look both ways before jumping (read).

What it needs of him:

1. The boss scale (built: on the list). Off it his swing takes 3 and the fight takes 167 hits of the centre; Samus's
   missile takes 10.
2. The leg covers hide the centre from his blade as they do from her shots. This was already built for B.O.X. (`boss.c`
   `boss_shielded`, `m8-soma-mode.md` 58) and holds for B.O.X. 2: his hits landed on the centre from beside it, 545
   to 636 frames apart.
3. Nothing else. His touch damage from it is life.c's ordinary rule (46 by the boss rule; 169 once, not traced: a
   missile's or the water's).

The Wave Core-X (0x59, already on the list): its eye (secondary 0x59, 170, weak to missiles) took his spears (10 each,
E10). Its shell sends out an X at his weapon (round 4's rule, 9.3). It went to its target (1189, 1025) and a double
jump from the floor absorbed it: the Copper Plate, the box, MARS bit 0x13.

### 10.6 The fights at full health (for the lead's balance)

The checks set each boss's health to two or three of his hits. At full health, the times below are INFERRED from the
measured hit rates (the Broadsword, his ATK 30, the boss scale `BOSS_DMG_OUT_K` 2: 15 a hit):

| Boss | Health | His hits | Time (INFERRED) | Samus, for scale (read) |
|---|---|---|---|---|
| Nightmare's generator | 600 | 40, about 70-140 frames apart | about 1 minute | 60 missiles, or 20 super missiles (30 each) |
| Nightmare's eye | 1,200 | 80, about 65 apart | about 1.5 minutes | 120 missiles, or 40 super missiles |
| Ridley | 4,500 | 300 (240 with lane R's Sword weakness, 10.8) | Not timed: it is in reach only while low, two hits 48 frames apart at its rise and then a few in 800 frames | 450 missiles, or 150 super missiles; she is grabbed too |
| B.O.X. 2's centre | 500 | 34, about 600 apart | about 6 minutes | 50 missiles |
| The Wave Core-X's eye | 170 | 17 spears | | 17 missiles |
| The Omega | 1,200 | 80 | about 7.5 minutes: three hits in 1,042 frames, between swipes that take 45 HP and hold him 180 frames | Her beam's rate was not measured |

What they take from him (his DEF 13 at level 1, HP 320): Nightmare's touch 89 to 178, Ridley's 49 (and 49 every 30
frames while its claw holds him), B.O.X. 2's 46, the Omega's touch 89 and a swipe 45 after the event. A level-1 Soma
dies in a few touches. The boss scale (`numbers.h`) and his figures are the lead's ("I'll take notes on it as I play").

### 10.7 The checks

The four new checks use the playtest image (his pickups too); `soma-boss-omega-vanilla` uses the vanilla base without
pickups. Each check wears the Broadsword, sets his HP to 9999 once each fight starts (for the Omega only after the X),
pokes the double jump, and reaches its room by a door warp. VERIFIED, each run here; about 30 s each.

- **`soma-boss-nightmare`**
  - Nightmare rises and opens its generator.
  - The generator is set to 480 + one hit - 1: his first hit turns the gravity on (Nightmare's pose 0x3B). It is then
    set to two hits; each hit is 15, timer 16 after, counted by boss.c.
  - The eye shows and is set to three hits: 15, timer 16; Nightmare hurt him (89, 178, 129, 89).
  - The Gravity Suit Core-X's shell (set to 30) is broken by three spears. The core rests at (669, 1021); a double jump
    from under it absorbs it: Skula's nibble in his record (+0x112), the box "Skula", MARS bit 0x10. He moves after.
- **`soma-boss-ridley`**
  - Ridley comes; its health is set to two hits: 15 and 15, timer 16 after the first, in 66 frames. It hurt him (49).
  - The Screw Attack Core-X's shell (30) is broken by spears (10 throws). The core rests at (606, 964); absorbed: the
    Giant Ghost (+0xFA), MARS bit 0x14. He moves after.
- **`soma-boss-box2`**
  - The centre is set to three hits: 15 each, timer 15 after; B.O.X. 2 dies.
  - The Wave Core-X's eye (30) is killed by spears; the core rests at (1189, 1025); absorbed: the Copper Plate
    (+0x9D), MARS bit 0x13. He moves after.
- **`soma-boss-omega`** (MARS) and **`soma-boss-omega-vanilla`**: the steps of 10.4. The rule is checked in four steps:
  - `immune`: before the swipe his weapon meets the Omega or its parts at least once and is refused; its health is
    unchanged and boss.c counts none.
  - `swipe`: his HP 1 and Fusion's energy 1; kneeling in 0x3F within 200 frames; the SA-X comes and dies; the X frees
    him after it.
  - `absorb`: event 0x6B; his HP and MP at his maxima; the Omega no longer immune.
  - `fight`: its health set to three hits, each 15 with the timer 16 or 15 after, boss.c counting; event 0x6C.

**Mutations (VERIFIED: each run here FAILS its check at the step named):**

| Mutation | Define | What it makes | Where it fails |
|---|---|---|---|
| `r5` | `SOMA_MUT_BOSS_R5`: the four off the list | 3 a hit, timer 8 (7) | `soma-boss-nightmare` at the generator (and its first hit no longer starts the gravity: 3 is too little) and the eye; `soma-boss-ridley` at the fight (five hits of 3 in 2,000 frames); `soma-boss-box2` at the fight; `soma-boss-omega` at the fight |
| `omega` | `SOMA_MUT_OMEGA_SWIPE`: the swipe as before, no hold | swipe: HP 320 to 276, Fusion's energy 99, never kneeling, no SA-X | `soma-boss-omega` and `soma-boss-omega-vanilla` at the swipe |
| `early` | `SOMA_MUT_OMEGA_EARLY`, in `soma.c` `swing_hit`: the Omega's immunity passed | its health 1,200 to 1,110 before the X (six hits) | `soma-boss-omega` at `immune` |
| `gravity` (10.10) | `SOMA_MUT_NM_GRAVITY_NONE`, in `soma.c`: the flag moves nothing of his | under the gravity his walk 6 and his jump 208, as without it | `soma-boss-nightmare-gravity` at `on` |

### 10.8 RAM, patch sites, tiles; for the other lanes and the lead

- **RAM:** `struct Om` at 0x03006D60-0x03006D6F, from lane B's round-5 range 0x03006D60-0x03006D7F (`r5-ram.md`);
  0x03006D70-0x03006D7F unused. Row in `m3-heroes.md` 6.
- **Patch site:** Fusion 0x08010028, 8 B, every base (`soma-omega-swipe`, guard checked on vanilla, mars, mars-demo).
- **Symbols:** six, appended to `symbols.txt`: `sa_OmegaSwipe_resume`, `soma_f_secondary_stats`,
  `soma_f_event_counter`, `sa_gPoseLock`, `sa_ScreenShakeStartVertical`, `sa_SoundPlay` (addresses from mf's
  `linker.ld` and MARS's `mf_u.sym`). New file `src/soma/boss_orig.s` (the stub).
- **OBJ tiles, palette rows:** none.
- **Lane R:** its table rows for 0xCE, 0xCB, 0x55 and 0xC3 apply to these fights through `swing_hit` and
  `attack_box`, with no call of lane B's (`lane-R-elements.md`).
  - The Broadsword is Slash: its record +0x10 is 0x2001, read from the user's Aria ROM. By lane R's rule only Ridley's
    "Weak to Sword" changes these checks' figures, to about 18 a hit (INFERRED).
  - The checks want 4 or more a hit, not 15, so they hold after the merge.
  - The Omega's Ice weakness is seen only with an Ice weapon or soul. No check here makes one: a step for after the
    merge (lane I or a later round).
- **Lane S:** the Omega's flag is its own room's X (the reformed SA-X's, `ice_beam_ability.c`), not the SA-X boss's
  Core-X that lane S's fight ends in. So lane S owes the Omega nothing (INFERRED from the read; nothing of lane S's was
  run here).
- **For the lead (asked through the session that started this lane):**
  1. **Nightmare's gravity:** should it slow him and make his thrown souls fall, as it slows Samus and makes her
     missiles fall? Answered 2026-11-20: "Slow soma, but not make thrown souls fall". Built (10.10).
  2. **Reading:** the Omega's swipe before the X takes his HP to 1, as her energy, and the X gives him back his
     maxima. To be confirmed in play.

### 10.9 State at the commit

- `make test JOBS=10` in the lane's worktree, run beside the other lanes' suites (load average 44 to 50 on 16 cores):
  222 unit tests OK. Of the 285 emulator checks, 256 passed in that run, 3 failed at the runner's or tracer's
  wall-clock limit, and 26 never reported, because two killed tracers took their job workers down. Run again (those
  29 at `--jobs 6`, then the last two, `fusion-elevator-mars` and `soma-walk`, together), all 29 pass. So every one
  of the 285 passes, though not in one run (VERIFIED, the logs of each run).
- The new checks and their mutations as 10.7 says (VERIFIED, each run here).
- `make samus-mode` SHA-1 848daaead36fc8e5b42fac9f2450b57257421dfd; `make demo` 4d78290e896b2b21e19eb9e724fe9fd31ed571be.
  Nobody has played these images.
- The lane's images and outputs under `build/` are removed after the commit.

### 10.10 Nightmare's gravity slows him; his thrown souls do not fall (the lead, 2026-11-20)

The lead's answer to 10.8's first question: "Slow soma, but not make thrown souls fall" (`00-lead-directives.md`).
Spike `tools/spikes/soma-bosses/r5.py` scenario `gravity` (`poke`: the flag written while Nightmare rises; `fight`:
left to the generator, its health set under 4/5 once Nightmare is up; `early`: the same set while it rises). Each
measure: to the floor's left end, still, RIGHT 70 frames, still, A held 45 frames to the landing. Figures in Fusion
sub-pixels (4 a pixel) a game frame.

**Fusion's rule (read, mf).** Under 4/5 of its 600 the generator sets `gSamusPhysics.slowed` (0x03001330) to 0x80 and
clears it in its spin-down after its death (`NightmarePartGenerator`); Fusion's room load clears it too (`SamusInit`).
While it is 0x80, `SamusUpdatePhysics` gives Samus the liquids' slowed figures:

- half her horizontal caps and accelerations, on the ground and in the air;
- 2/3 of her gravity;
- her vertical move capped at 3/8 of her 4 px a frame.

Each frame the generator also takes 1/16 px off her horizontal speed above 1/8 (`NightmareReduceSamusXVelocity`). Her
Space Jump, wall jump, bomb jump and Speed Booster are barred while slowed. MARS changes none of this: only its missiles
fall (`nonlinear/bosses.s`). The generator starts the gravity only in its pose 2, after Nightmare is up: health set
under 4/5 while it rises does nothing until then (`early`, measured).

**Samus there (measured, `HERO=samus`, `poke` and `fight` alike; VERIFIED):**

| | Off | On |
|---|---|---|
| Her run's top speed | 12, reached in 22 frames | 6, reached in 50 |
| Her jump's height | 283 (71 px) | 216 (54 px), 0.76 of off |
| Her vertical move at most | 16 | 6 |
| Her jump's top | frame 28 | frame 41 |
| In the air | 56 frames | 83 frames |

**Soma before the build (measured, VERIFIED).** The flag changed nothing of his: walk 6, jump 208, vertical move at
most 19, with it on or off. 10.2's inference stands measured.

**Built (`soma.c`, beside his water rule; `NM_GRAVITY`, `NM_VCAP`).** **Reading:** Fusion's rule on his own figures.

- His horizontal move is halved, once: not again in a liquid, where his water rule already halves it.
- The frame's change of his vertical speed is 2/3 of what it would be.
- His vertical move is at most her 1.5 px a frame (6), up or down. The Hippogryph's rise is the exception, as Fusion
  does not cap her shinespark.
- His ledge grab tests the stretch his feet crossed, which is now the capped move, not his speed. Otherwise it could
  catch a ledge above his real path.

This covers every move his unit makes: the walk, the back-dash, the knockback, Black Panther's dash, the jump, the
double jump, the Buer hop and the dive kick. **Reading:** his double jump is kept under the gravity, slowed like his jump,
although Fusion bars her Space Jump. Without it the generator, high above the floor, is hard to reach with a blade.
His walk has no acceleration of its own, so the generator's drag has nothing of his to act on.

**Soma after the build (measured, VERIFIED):**

| | Off | On |
|---|---|---|
| His walk | 6, from the first frame | 3 (half) |
| His jump's height | 208 (52 px) | 166 (42 px), 0.80 of off; Samus's 0.76 |
| His vertical move at most | 19 | 6 |
| His jump's top | frame 22 | about frame 34 (36 counted, two of them lag frames); her ratio is 1.46, his about 1.5 |

**His thrown souls (the lead: not changed).** They are `combat.c`'s own objects, never Fusion projectiles
(`sc_soul_throw`, read). Fusion moves only its ice missiles; MARS moves every missile type, in Fusion's projectile
slots (`NightmareMakeMissilesFall`, read). Neither has anything of his to move, and nothing of his reads the flag.
Nothing was built for them; the check's `throw` step guards it.

**The check `soma-boss-nightmare-gravity`** (the playtest image, his pickups too; about 30 s; VERIFIED, PASS):

- `off`: with his double jump off, measured while Nightmare rises: walk 6, jump 208, vertical move 19.
- `on`: the generator's health is set to 470; it starts the gravity itself (0x80). His walk is 3, his vertical move at
  most 6, his jump 159, 0.76 of off. The check wants 0.6 to 0.9. In this run Nightmare touched him during the fall (one
  knockback, recorded as `hurt`); the clean measure is the spike's 166.
- `throw`: his red soul is thrown (11 MP spent) and no Fusion projectile is out in the 40 frames after.
- `end`: the generator's health is set to 0 in its spinning pose (0x1A). It dies, Fusion clears the flag 150 frames
  later, and his walk is 6 again.

`soma-boss-nightmare` still passes with the slow: three hits on the generator under the gravity, 270 frames.

**Mutation `gravity`** (`SOMA_MUT_NM_GRAVITY_NONE`): FAILS at `on`, with walk 6, jump 208 and vertical move 19 under
the gravity (VERIFIED, run here).

**Found, not repaired (for lane E and the lead): Nightmare's fight lags with him.** With Nightmare up, 22 of 70 frames
were lag frames with the gravity off and 25 with it on. Lag is counted as emulator frames over Fusion's
`gFrameCounter16Bit`. Samus had none in the same runs. So with Soma the whole fight runs at about two-thirds speed:
his update's cost on top of Nightmare's many parts, as in round 4's room of Novas (`m8-soma-engine-r4.md` 8; the cause
here is INFERRED, not profiled). The slow is measured in game frames, so the lag does not change it, but a player feels
both.

**RAM, patch sites, tiles:** none taken. It reads Fusion's `gSamusPhysics.slowed` (0x03001330, mf `linker.ld`; the
same in MARS's `structs.inc`).

## 11. The lag in Serris's, Nettori's and Nightmare's rooms and in Sector 4 (the lead, 2026-11-20)

The lead's notes after playing round 4 (`00-lead-directives.md` 2026-11-20): "Serris is really laggy", "Nettori is
really laggy", "Nightmare is super laggy", "Sector 4 overall was very laggy". Asked of lane B by the session that
started it: measure Fusion's own frame with Samus against his, then his cost by part, on code with lane E's tile copy
by DMA (`m8-soma-engine-r5.md` 2.1), find each cause and repair it.

### 11.1 How it was measured

- **Spike** `tools/spikes/soma-bosses/r5.py`. Scenario `lag PLACE [SCRIPT]` (serris, nettori, nightmare, or a room by
  its door): stretches of keys, still 90, LEFT 60, RIGHT 60, B 3 frames in 12 for 120, A 40 for 80. Scenario `sweep
  AREA DOORS`: room after room, 30 frames to settle, then still 30, LEFT 60, RIGHT 60. His HP (or her energy) is kept
  full. The playtest image (`make samus-mode`'s options), on a scratch copy of this branch with lane E's round 5
  (c5b3af3) merged; the repair was measured there, then brought here.
- **Lag:** emulator frames against Fusion's own game-loop count (`gFrameCounter16Bit`), as lane E counts it.
- **Where the frame goes** (test define `SOMA_PROF`; test images only): VCOUNT stamps, in scanlines of 1,232 cycles and
  228 a frame.
  - Lane E's stamps: his update (+0), its swing (+2), its souls (+4), his drawing (+6), his update's start (+0xF).
  - New, at 0x03006D70 (lane B's round-5 range, test images only): +0 the line the in-game frame's work ends on (`life.c`
    `soma_low_health`, the last call of Fusion's in-game loop, either hero), +2 the start of HudDraw (`hud.c`), +3 the
    start of SamusUpdateGraphics (`soma_gfx.c`), +4 the start of SamusDraw, +5 to +8 inside his HUD.
  - The spare is 160 less the end line: the lines left before the next V-blank.

### 11.2 Measured before (VERIFIED, these runs)

Samus never lagged in any of these rooms, and with Soma the frame differed in one place only. Every segment of
Fusion's in-game loop (to his update, the sprites and scroll, graphics and projectiles, after his drawing) took the same
lines with either hero, within a few lines, except **from HudDraw to SamusDraw: about 62 lines with him, 24 with her**
(Nightmare's room). Inside it:

| His HUD, a frame (`hud.c` `sa_hud_draw`) | Lines |
|---|---|
| Fusion's HudUpdateGfx | 0.2 |
| **His labels "HP" and "MP"**, drawn pixel by pixel by `put_glyph` every frame | **34.5** |
| His HP digits (three divisions, twelve tiles) every frame | 4.7 |
| His MP digits and the HUD's OAM | 2.0 |
| **His HUD in all** | **41.2** |
| Samus's own HUD (Fusion's HudDraw, which redraws a digit only when it changes) | 3.4 |

The rest of his frame costs about 7 lines more than hers: his update with his collision about 8.5 (she takes 4.8 with
her steps), his drawing 2.5 (hers 1.4). That is round 4's figure (`m8-soma-engine-r4.md` 8). So his HUD took 38 of the
45 lines he cost over Samus, in every room of the station. The lead met it where the rooms are heaviest.

| Place (410 frames) | Samus: lag, spare mean / least | Soma before: lag, spare | Soma after: lag, spare |
|---|---|---|---|
| Nightmare (Sector 5 room 20, Nightmare up) | 0, 47 / 20 | **111**, 8 / 1 | **0**, 36 / 8 |
| Serris (Sector 4 room 42, on the third platform) | 0, 66 / 10 | **49** (48 of them swinging), 26 / 1 | **0**, 58 / 7 |
| Nettori (Sector 2 room 22, on the pillar before it) | 0, 68 / 48 | **5** (swinging), 24 / 1 | **0**, 56 / 26 |

**Sector 4, its 48 rooms** (`sweep`, 150 frames each, standing and walking):

- Before: his spare was 40 to 45 lines under hers in every room, down to 1 to 6 at its least in rooms 9, 15, 24 and 36.
  Rooms 9 and 15 lagged while he only walked (10 and 6 frames). A swing (4 to 10 lines more) or a soul there lags.
- After: he is within 8 to 12 lines of her everywhere, and rooms 9 and 15 do not lag. One lag frame remains in room
  10, where she lags one too. The elevator room (27, area connection) lags in its arrival with either hero: Samus 13
  frames, him 22 before and after.
- In all 48 rooms: Samus 19 lag frames, him 41 before, 23 after.

**Reading:** the lead's "Sector 4 overall" is this HUD cost, not the water. Lane E's water rule (round 4) costs him no
more there than elsewhere: his difference from her is the same in the wet rooms as in the dry ones (INFERRED from the
sweep; his update was not timed room by room).

### 11.3 Built

- **`hud.c` `draw_labels`.** The labels are `put_glyph`'s output, worked out once as two masks a row, the outline's
  pixels and the fill's (`tools/spikes/soma-bosses/hud_labels.py` prints the tables `LBL_OUT` and `LBL_FILL`). They are
  coloured with the sampled indices and written every frame, because HudUpdateGfx overwrites tiles 0x58-0x59 when the
  missile highlight changes. 34.5 lines become 1.8. `put_glyph` and the glyphs remain only under the mutation define.
- **`hud.c` `draw_hp`.** The HP block is drawn again only when it may differ from the screen:
  - his HP changed;
  - Fusion's HUD drew a frame since (Samus the hero);
  - or the ones digit's tile (0x74, always drawn) no longer holds that digit, as after a reload of the HUD's graphics.

  Otherwise it costs one compare of 8 words: 4.7 lines become 0.9. IWRAM 0x03006D7A-0x03006D7C (lane B's round-5
  range; `m3-heroes.md` 6): +0 u16 the HP last drawn, +2 u8 drawn and not overwritten.
- **His HUD:** 41.2 lines a frame become 4.9 (Samus's 3.4). The HUD's tiles (OBJ 0x50-0x79) are byte for byte what they
  were: the same SHA-1 in Nightmare's room with and without the repair.

### 11.4 The check `soma-lag` (`tools/emu_checks/soma_lag.py`)

The playtest image with `SOMA_PROF`, in Nightmare's room (the tightest measured), Nightmare up; about 40 s. VERIFIED,
PASS:

- `hud`: the label tiles hold what `put_glyph`'s rule draws with the sampled colours. The check works the tiles out
  itself from the glyphs, and the old drawing matches its tiles too.
- His HP 1234, 5 and 9999 show as Fusion's energy digits, read from the image, leading zeros blank.
- Tiles 0x71 and 0x74 are overwritten with his HP unchanged, and are drawn again within 2 frames.
- `frame`: 300 frames (still, LEFT, RIGHT, swings). 0 lag frames; his HUD 4.89 lines on average (budget 6.0); spare
  40 on average, 11 at the least.

**Mutations (VERIFIED: FAIL at the step named):**

| Mutation | Define | What it makes | Where it fails |
|---|---|---|---|
| `slow` | `SOMA_MUT_HUD_SLOW` | the labels by `put_glyph` and the HP block every frame, as before | `frame`: 91 lag frames in 300, HUD 41.2 lines |
| `stale` | `SOMA_MUT_HUD_STALE` | the screen is not looked at before the HP block is skipped | `hud`: the overwritten digits never come back |

### 11.5 Not repaired: a heavy weapon's swing (for lane W and lane E)

With Claimh Solais (Aria's weapon 25, the heaviest) lag remains on his swings. Over 240 frames of
swinging, after the repair: Serris 23 lag frames, Nettori 3, Nightmare 31; Samus 0. Each heavy swing frame's drawing
takes up to 31-32 lines (`weapons.c`'s turned parts), which is round 4's and lane E's finding (`m8-soma-engine-r5.md`
2.4). Lane S drew its mirror's heavy weapon with an OAM matrix instead (`m12-sax-soma.md` 3.2), and the same is open
for his own. With the Broadsword (draw up to 5 lines) none of these rooms lags now.

### 11.6 RAM, patch sites, tiles

- IWRAM 0x03006D7A-0x03006D7C: the HP block's cache (shipping).
- 0x03006D70-0x03006D78: the scanline stamps, `SOMA_PROF` test images only.
- 0x03006D79, 0x03006D7D-0x03006D7F unused.
- No patch site, no OBJ tile, no palette row.

### 11.7 The suite, and a walker that leaned on the lag (2026-11-20)

`make test JOBS=10` on this branch (23d777e, f5cefb3, 8deac88) while other lanes ran (load 29-42), VERIFIED:

- 222 unit tests OK.
- 259 of 287 emulator checks passed. 26 never reported: one tracer's broken pipe in `fusion-bounds-mars` took its worker
  down. `fusion-elevator` failed at the wall-clock limit.
- Run again at `--jobs 6`, those 26 and `fusion-elevator` passed except two checks.
  - `soma-boss-charge`: its bot hangs on frame timing on this branch alone and passes with lane E's 260560b (section
    10, hand-over).
  - `soma-x-red` fails here every time (run alone too): leg R's walker misses the jump from cell (8, 20) to (13, 17)
    (51 px of rise for a 48 px step) and never reaches the Gadora.

**`soma-x-red` follows the frame time, not anything the HUD writes.** VERIFIED, each run alone on this branch:

| `src/soma` as | soma-x-red |
|---|---|
| this branch | FAIL |
| `soma.c` as at 23d777e (no gravity) | FAIL |
| `hud.c`, `life.c`, `soma_gfx.c` as at f5cefb3 (the old HUD) | PASS |
| this branch plus a 36-line wait at the start of his HUD (the old HUD's cost, not committed) | PASS |
| this branch plus lane E's c5b3af3 (the scratch copy) | PASS |

INFERRED: the game's rules are the same in all five. His movement runs in the main loop's update; his VBlank hooks only
copy tiles and colours. Nothing else touches 0x03006D7A-0x03006D7C. What changes is where the lag frames fall, so the
walker's per-emulator-frame keys (`soma_walker.py` `flight`: A held at most 40 emulator frames, the steering by
position) meet different game frames. The jump is marginal either way. Not repaired here: `soma_walker.py` is shared by
other lanes' checks, and the merge with lane E passes.

**With lane E merged** (the scratch copy: this branch plus lane E's c5b3af3, as lane I will merge them), `make test
JOBS=6` in one run, VERIFIED: 222 unit tests OK, all 289 emulator checks PASS (`soma-boss-charge`, `soma-x-red`,
`soma-lag` and `soma-boss-nightmare-gravity` among them).

## 12. Round 6's playtest batch: the lead's boss notes of 2026-11-21

Lane B of the batch (`m8-orchestration.md` 15; the lead's notes in `00-lead-directives.md`, the two entries of
2026-11-21). Branch from m1 at 90c1df1 with lane C's 3fe44d2 merged (the charged swing alone is charge damage; the
coordinating session asked for it before B.O.X.'s overhead rule). Each boss measured first with Samus (`HERO=samus`),
then with him, before and after, in the playtest image as `make samus-mode` builds it. Spike
`tools/spikes/soma-bosses/r6.py` (scenarios `ledge`, `corex SOUL`, `box AREA`, `slam [AFTER MODE]`, `ridley MODE`;
outputs in `build/soma-bosses/r6-<tag>/`, removed with the lane's images). Every figure below not tagged otherwise is
VERIFIED by those runs or by the checks named.

### 12.1 Arachnus's rumble knocks him off a ledge (as Samus)

The lead: "When Arachnus rolls into the wall, the rumble should knock Soma off the ledge grab".

- **Fusion (read).** `SamusHangingOnLedge` (mf `samus.c`) first asks the horizontal screen shake: with
  `gScreenShakeX.timer` at 30 or more (half a second) she lets go (her mid-air request). Arachnus's bonk starts a shake
  of 40 (`ArachnusRolling`: `ScreenShakeStartHorizontal(40, 0x81)`); so do a power bomb (120) and a super missile's
  explosion (40). Arachnus rolls at a hero hanging on a ledge (`ArachnusDetermineAttack`:
  `SpriteUtilCheckSamusHangingOnLedge`, which reads her pose 0x18) once its own count (work1, from 100) has run down:
  stopped at the arena's left wall it counts once every 41 frames, about 4,100 frames in all.
- **Samus (measured, Main Deck room 38).** Arachnus's arena has no ledge but the notch one block deep in each side
  wall at row 24; she hangs in the left one (3102, 1739), pose 0x18. With Arachnus's count put to 1 (spike only) it
  rolls, bonks 68 frames later (the shake's timer 39 that frame), and she lets go the frame after and lands 25 frames
  later.
- **Soma before.** His ledge grab (`soma.c` `ledge_grab`) held him in the same notch, but Fusion's pose read 0x04
  (mid-air), so Arachnus never rolled at him (with its count at 0 it idled at the wall); and nothing of his read the
  shake.
- **Built** (`soma.c`): Fusion's pose reads 0x18 while he hangs on a ledge (struct Ladder kind 4), for the sprites that
  ask it; and before his ledge frame (and before his attack on a ledge could keep him there) a shake of 30 or more
  lets him go (`lad_let(8)`: struct Ladder +6 why 8; struct B6 +0 counts it). After: Arachnus rolls at him, bonks, he
  lets go the frame after and lands 26 frames later (spike, its count put to 1).
- **What the pose brings with it.** Fusion's `BgClipCheckGrabbingCrumbleBlock` (mf `bg_clip.c`, every frame of play,
  outside `SamusUpdate`) asks a hero in pose 0x18 for the block at her hand (half a block toward her direction, 1.9375
  blocks over her feet): a crumble block there breaks, and a crumble block or no solid block asks her mid-air pose, which
  lets her go. His mid-air request now lets go of a ledge too (`soma.c` `soma_set_pose`, struct Ladder why 9). Measured
  (spike `ledgecut`: the notch's ledge block made air while hanging): Samus and he both let go the frame after and fall.
  No crumble-block ledge was tried (INFERRED the same path). His attack on a ledge (a Reading of round 4: Samus has
  none) turns him from the wall, so while it runs Fusion's pose stays 0x04 as before: with 0x18 the hand test faced
  the shaft and dropped him (measured: `soma-ledge`'s step `attack` failed so, and passes with the exception).
- **Check `soma-boss-arachnus`** (new, `soma_boss.py` `arachnus`; the playtest image, MARS only, about 20 s): room 38
  through door 88, put beside the notch with LEFT held: he hangs (Fusion's pose 0x18), Arachnus forms (390 frames
  after), rolls at him by its own count (3,443 frames after), bonks (3,505; the shake's timer 39), he is off the ledge 1
  frame after the bonk (why 8) and on the floor 27 frames after it. **Mutation `rumble`** (`SOMA_MUT_LEDGE_RUMBLE_OLD`:
  the shake leaves him hanging): still on the ledge 90 frames after the bonk; FAIL.

### 12.2 The Core-X takes his red souls only

The lead: "Buer and Mandragora (as bomb analogs) should not be able to damage Core-X. Only red souls".

- **Fusion (read, mf `sprite_data.c`).** Every Core-X's shell and eye with health is weak to missiles alone: the beam
  Core-X's eyes (0x29, 0x55, 0x57, 0x59, 0x76), the ability Core-X's shells (0x5D-0x63) and Arachnus's (0x1B); the beam
  Core-X's shells have no weakness. Samus's bombs and power bombs do nothing to one (`ProjectileBombHitSprite`,
  `ProjectilePowerBombHitSprite`).
- **Before (measured, the Charge Core-X, Sector 1 room 40, the core sitting on him).** Buer's wheels (a blue soul's
  touch takes any of Samus's weapons' weaknesses, `combat.c` `blue_touch`'s `WEAK_ANY`) killed the eye: 33, 25, 16,
  8, dead in 593 frames. Mandragora (thrown three times there) took nothing: its scream and blast carry the power
  bomb's weakness alone (11 shell meetings counted, the eye's health kept). The Winged Skeleton's spear: 10 a throw.
- **Built** (`boss.c` `boss_core_x_soul`, asked by `combat.c` `attack_box` for a sprite the attack would hurt): a
  Core-X's shell or eye takes a hit only when it is a red soul's carrying the missiles' weakness and not Bomber Armor's
  (equipped byte 47: a power bomb's analog, which lane O makes a second Mandragora in this batch). Every other attack
  `attack_box` makes (blue souls, Mandragora's scream and blast, the dive kick) is refused there, counted (struct B6
  +0xA, +0xC) and treated as a sprite it cannot hurt (a shell then sends out its X, as at Samus's bomb: mf
  `ProjectileSetIsftForSolid`). His weapons were already refused by the eye's weakness, as her beam. **Reading:** "only
  red souls" also takes the dive kick away from a Core-X (its hit counted as a weapon of Samus's, as the blue souls').
- **Check `soma-boss-charge`, step `souls`** (before `xspawn`): with the core on him, Buer's wheels out 300 frames,
  then Mandragora thrown three times (240 frames apart: its life and its blast): the eye's 33 kept, 6 refusals
  counted; the spears then take 30 in three as before. **Mutation `souls`** (`SOMA_MUT_COREX_ANY_SOUL`): the wheels
  took the eye to 16 in the 300 frames; FAIL.

### 12.3 B.O.X. and X-B.O.X.: a wider opening from above, ten dive kicks, the overhead charged swing

The lead: "The BOX and XBOX fights are super annoying right now as Soma doesn't have much native ability to attack
straight downwards. Widen the opening for the hitbox from above, and make a special case for Dive-Kick. ... I need you
to make it so 10 Divekicks kill them (don't make dive-kick way stronger in general, I only want the extra damage
specifically on BOX and XBOX", and "BOX and XBOX should be hittable with a charged weapon swing (if it's an overhead
swing weapon like Claymore, Broadsword, Joyuse, Claimh, Final Sword, Yatsutsuna, Kunitsuna, Katana etc)". The logic's
part ("Dive-kick should be logically required") is lane P's.

- **Fusion (read, mf `box.c`, `box_2.c`, `sprite_data.c`).** Each one's weak point is its centre part
  (`SSPRITE_BOX_PART` 0x31 and `SSPRITE_BOX_2_PART` 0x6C, roomSlot 6): 300 and 500 health, weak to the charge beam and
  missiles; its death ends the fight. The two front leg covers (roomSlot 0 and 2) are immune; the brain (the primary)
  and the launcher (roomSlot 9) are immune too.
- **Their boxes (measured at rest, Sector 3 room 23; X-B.O.X. in Sector 6 room 16 the same shape).** Covers 16 px across
  and 36 px tall (left (1264-1328, 1156-1300), right (1424-1488)); the centre 16 px across between them, 4 px from each,
  its top 3 px under the covers' (1344-1408, 1168-1280); the brain (1328-1424, 1176-1280) and the launcher (1312-1440,
  1176-1240) over all of it but its top 2 px. Samus's downward shot meets the centre before the brain and launcher
  (its draw order is lower); from the side the covers stop her shots.
- **His attacks before.** From the side the covers hid the centre (`boss_shielded`, `m8-soma-mode.md` 58); from above
  only the centre's own 16 px, and he has no attack that goes down but the dive kick and his souls' fall. The kick's hit
  was its ordinary figure (Aria's attack kind 2: 2 a kick on X-B.O.X., measured under the mutation). Since lane C's
  merge only his charged swing hurts the centre among his swings (the charged beam's weakness).
- **Built** (`boss.c` `boss_box_open`, `boss_box_kick`, `boss_box_hit`; asked by `soma.c` `swing_hit` and `combat.c`
  `attack_box` for a centre, by id and roomSlot, before their own box tests):
  - **The opening** is the covers' outer edges across and from the covers' tops to the centre's bottom (56 px across
    where the centre is 16). While his feet are over the centre's top, an attack of his whose box meets the opening
    hits the centre and nothing in front hides it (his souls' fall, Buer's wheels under him).
  - **The dive kick** meets it from anywhere (the special case: it only goes down) and takes a tenth of the centre's
    spawn health (`sSecondarySpriteStats`: 30 and 50), whatever his figures: ten kill it. Nowhere else does the kick
    change. It still rebounds and gives back the double jump (Aria's), so kicks chain.
  - **The charged swing of an overhead weapon** (lane C's `soma_charged_overhead`: Aria's class 1, every weapon the lead
    named; also Scimitar, Great Sword, Dainslef, Ascalon, Bamboo Sword, Osafune, Onikiri, Muramasa, the hammers,
    Excalibur, Battle Axe, Death's Sickle, read from the user's ROM) meets it from anywhere: its arc comes down over the
    covers. Its figure is the charged swing's own.
  - From the side every other attack of his is hidden as before, as Samus's shots are.
  - **Readings:** the opening's width and depth; "from above" as his feet over the centre's top; the kick and the
    overhead charged swing through the opening wherever they meet it.
- **Check `soma-boss-box`** (new, `soma_boss.py` `boxes`; the playtest image, MARS only, the Broadsword equipped in the
  castle, the charged swing given; about 20 s), on B.O.X. (gEventCounter at its rumble, 39) and then X-B.O.X., each once
  out:
  - `charged`: put beside the left cover facing it, the Broadsword's charged swing hits the centre (B.O.X. 13, X-B.O.X.
    45: B.O.X. is not on boss.c's list, so the common scale), counted as the overhead rule's (struct B6 +0xF); its plain
    swing takes 0, the Knife's charged swing 0 (a sword: hidden by the cover).
  - `above`: Buer's wheels with him held 8 px over the left cover and 14 px left of it (the wheels can meet the cover's
    top, never the centre's own box): the centre takes them (B.O.X. 287 to 282, X-B.O.X. 455 to 430; three hits each
    counted from above).
  - `kick`: the centre's health set back to 300 or 500, kicks aimed at the left cover's top: every hit exactly 30 and
    50, the tenth leaves it at 0 (B.O.X.: ten hits in 15 kicks, the others missed while it jumped; X-B.O.X.: ten in 10).
  - **Mutation `box`** (`SOMA_MUT_BOX_OLD`: the centre's own box, hidden from the side, as before): the charged
    Broadsword took 0 on both, the wheels 0 on X-B.O.X., and the kicks at its cover's top one hit of 2 in 40; FAIL.
- **`soma-fixes-1119c` changed to match** (its step `box`, `m8-soma-mode.md` 58): its side swing (held beside B.O.X.,
  the blade over the left cover into the centre) was the Broadsword's charged swing since lane C's merge, which now
  hits through the cover by the lead's note; it is now Vjaya's (class 0, a sword) charged swing with Vjaya's own box
  offsets: shielded 12 frames, 0 taken; above, the Broadsword's: 45. Its mutation `shield` (`SOMA_MUT_NO_SHIELD`) still
  fails it (the side swing took 90).
- **For the lead:** B.O.X. (0x62) is not on boss.c's list, X-B.O.X. (0x55) is: his hits on B.O.X.'s centre are on the
  common scale (13 a charged Broadsword swing against X-B.O.X.'s 45), and its touches on him are not the boss rule's.
  Not changed here (the bosses' scale is the lead's); one line in `boss_id` would put it there.

### 12.4 Yakuza's slam: Fusion's damage, Samus's throw and control

The lead: "The Yakuza slam didn't seem to do damage, also I kinda got stunlocked and instantly got grabbed again after
being slammed. I don't know if the slam needs to throw Soma further or he needs more i-frames maybe? Compare to Fusion".

Measured with both, held and left alone (Main Deck room 86), from the frame Yakuza let go:

| | Samus | Soma before | Soma after |
|---|---|---|---|
| The slam's cost | 150 energy (mf `SpriteUtilTakeDamageFromYakuzaSlamming`: 5 x its 30); 63 drained before | 45 to 48 HP (the drain's rule on the area's scale, with the hold's drain); its legs' touch costs him 119, its body's 49 | 289 HP (the boss rule, 2 x 150 - DEF 11) |
| Thrown | 27 px (her hurt pose), on the floor 35 frames after | 34 px (Aria's air knockback), on the floor 22 frames after | 25 px, on the floor 22 frames after |
| Control back | 19 frames (her hurt pose's end: 0.2 s and falling) | 56 frames (the knockback 22, the landing 34) | 19 to 20 frames |
| Invincibility | 48, held through the hurt pose: 47 at frame 19, 0 at 66 | 49 from the letting go, 0 at 56 | 47 at frame 19, 0 at 66 |
| Left alone | grabbed again 317 frames after | grabbed again 83 frames after (still in his landing, invincible 30) | grabbed again 83 frames after |
| Walking away once possible | RIGHT: not grabbed in 400 frames; LEFT: grabbed 318 after | (no control before 56) | RIGHT or LEFT: not grabbed in 400 frames |

Yakuza is the same for both: letting go (0x2F, 0x30) by frame 6, down (9, 0xA) by 30, able to grab again (pose 1,
samusCollision 0x1C) from 53, then its sweep (pose 0x18: 8 sub-pixels across and 3 up a frame). Invincibility does not
stop its grab (mf `SSC_YAKUZA_CAN_GRAB`, read).

- **Built** (`soma.c` `soma_set_pose`, `knock_bosses`; `boss.c` `boss_yakuza_slamming`; `life.c` `soma_damage_boss` made
  public). The slam (the hurt request that ends Yakuza's hold while Yakuza is in its slamming pose 0x2E) costs him the
  boss rule's figure for Fusion's own 5 x Yakuza's damage, as Yakuza's touch and fire do (`m8-soma-mode.md` 49);
  **Reading:** it is Yakuza's hit, so the boss rule, not the drain's. Its knockback then ends as her hurt pose does:
  after 19 frames, or when he lands if that is sooner (no landing lock), and Fusion's invincibility is then at least 48.
  So the throw stays (his 25 px against her 27) and his control and invincibility are hers. A level-1 Soma (320 HP)
  survives one slam (289) and the hold's drain only just: the boss scale is the lead's (`numbers.h` `BOSS_DMG_IN`).
- **Not matched, for the lead:** left standing where the slam threw him, he is grabbed again 83 frames after (Samus 317).
  Yakuza's sweep asks that its middle be over the hero's head (`SPRITE_COLLISION_FLAG_ON_BOTTOM`): it comes over his 28 px
  body as it passes and never over her taller one (INFERRED from the boxes logged in the spike: its middle 2 px over his
  head on the grab frame). Moving either way once his control is back, he is not grabbed (measured).
- **Check `soma-boss-yakuza`, step `slam`** (after `grab`'s slam): the slam's raw 150, its cost 2 x 150 - DEF (289 at
  DEF 11) and his HP's fall at least that; his control back by frame 21 (measured 20) with Fusion's invincibility 45 or
  more (47); then RIGHT 60 frames away from Yakuza and no grab in 200 frames. **Mutation `slam`**
  (`SOMA_MUT_YAKUZA_SLAM_OLD`): the slam cost 45, his control back at 57, and walking away he was grabbed again 26
  frames on; FAIL.

### 12.5 Ridley's claw no longer holds him for ever in a knockback

The lead: "I had a softlock when Ridley grabbed Soma, he got like grabbed in a flinching animation and wasn't taking
damage but also couldn't move and Ridley wouldn't let him go, I had to reset".

- **Fusion (read, mf `ridley.c`, `sprite_util.c`).** The claw holds the hero while Ridley's samusCollision reads
  `SSC_RIDLEY_CLAW_GRABBED` (0x1B), writing her place under it each frame; it hurts her when her invincibility is 0 and
  sets it to 30. Ridley lets go when it screams (`RidleyScreamingInit`, a hurt request) after 500 damage since the last
  scream (`gBossWork5`), or when it dies.
- **Reproduced** (spike `ridley flinch`): his air knockback begun on the grab's first frame (as if hit the frame before).
  Held 1,500 frames, his HP 9,999 untouched, SomaState +3 at 0xFE (in the air) throughout, Fusion's invincibility at 1
  or 2. Cause: Aria's air knockback lasts until he lands, and the lead's rule of 2026-11-19 keeps his invincibility up
  until then; under the claw he never lands, so it never ends: no control, no attack, no damage, and Ridley, unhurt,
  never screams. Without the knockback (a plain grab) the claw hurts him 49 every 30 frames (her 30 on his scale).
- **Samus** (her hurt pose set at the grab, 48 frames of invincibility): the pose ends 16 frames in (0.2 s and falling,
  `SamusGettingHurtGfx`), her invincibility runs out, and the claw takes 30 every 30 frames until she died.
- **Built** (`soma.c` `knock_bosses`, `boss.c` `boss_ridley_holds`): in Sector 1, while the claw holds him, his air
  knockback ends after 16 frames, as her hurt pose. After: the knockback ends at 16, the claw hurts him 49 at frames 31,
  61, 91; he can attack while held.
- **Check `soma-boss-ridley`, step `flinch`** (before the fight): jumps until the claw takes him (498 frames), his air
  knockback begun on that frame; the knockback over by frame 18 (16), held 100 of 120 frames or more (120) and hurt at
  least twice (three times, 49 each); then, with Ridley's count since its last scream set to 499 (standing for the
  damage his hits would add up), his charged swing while held hurts Ridley (4,500 to 4,445), it screams and drops him
  (67 frames in). **Mutation `ridley`** (`SOMA_MUT_RIDLEY_FLINCH_HOLD`): held 120 frames, never hurt, never let go;
  FAIL.

### 12.6 RAM, patch sites, symbols, files

- **RAM:** `struct B6`, IWRAM 0x03006F80-0x03006F95 (0x03006F97 since 12.9), from lane B's range of the batch
  0x03006F80-0x03006F9F (the shared notes' `r6-ram.md`); 0x03006F98-0x03006F9F unused. Lane B's round-5 leftover (0x03006D79, 0x03006D7D-0x03006D7F) not
  taken. Row in `m3-heroes.md` 6. No OBJ tiles, palette rows or OAM matrices.
- **Patch sites:** none new.
- **Symbols:** one appended to `src/soma/symbols.txt`: `soma_f_screen_shake_x` (mf `gScreenShakeX`, 0x030000F4, the
  same on MARS's `mf_u.sym`).
- **Code:** `boss.c` (the end: struct B6, `boss_ridley_holds`, `boss_box_open`, `boss_box_kick`, `boss_box_hit`,
  `boss_yakuza_slamming`, `boss_core_x_soul`); `soma.c` (`knock_bosses` before `soma_breath_ok`, its call before
  PROF_MARK(1), the shake test before the ladder branch, the ledge pose at the frame's end, the slam in
  `soma_set_pose`'s Yakuza branch, the mid-air request's let-go, `swing_hit`'s B.O.X. test); `combat.c` (`attack_box`'s
  Core-X and B.O.X. tests, `sc_kick_box`'s B6 +0x12, `SOUL_BOMBER_ARMOR`); `life.c` (`soma_damage_boss` no longer
  static). Lane C's `soma_charged_overhead` (merged, 3fe44d2) is called, not changed.
- **Checks:** `tools/emu_checks/soma_boss.py`: two new checks (`soma-boss-arachnus`, `soma-boss-box`), new steps in
  three (`souls`, `slam`, `flinch`), five mutation keys (`rumble`, `souls`, `slam`, `ridley`, `box`);
  `soma_fixes_1119c.py`'s step `box` (12.3). Count lines (`tools/README.md`, `CLAUDE.md`) are lane I's: **+2 emulator
  checks, no unit test**.
- **Spike:** `tools/spikes/soma-bosses/r6.py` (new).

### 12.7 What was run

On this branch (m1 90c1df1, lane C's 3fe44d2 merged), at 465a31e, VERIFIED, each run here:

- The touched checks, one run at `--jobs 10`, all 34 PASS: the 15 `soma-boss-*` (the two new among them),
  `soma-fixes-1119c`, `soma-buer` (and `-mars-demo`), `soma-knock`, `soma-ledge`, `soma-ladder`, `soma-walk`,
  `soma-walk-ledge`, the seven `soma-sax*`, `soma-shells` (and `-mars-demo`), `soma-souls-dk` (and `-mars-demo`).
- Each new mutation FAILS at its own step, run on the same code: `rumble` (`soma-boss-arachnus`), `souls`
  (`soma-boss-charge`), `slam` (`soma-boss-yakuza`), `ridley` (`soma-boss-ridley`), `box` (`soma-boss-box`); and
  `soma-fixes-1119c`'s `shield` still fails its changed step (run before the ledge's last change, which it does not
  touch).
- `make samus-mode` at 465a31e: SHA-1 363c52cd3a686b3c1235fb5611ae941f911b0378. Nobody has played it.
- Not run: the whole suite (lane I's, for the batch); `make guards` (no patch site changed).

### 12.8 For the lead

1. **Yakuza, left standing after its slam, grabs him again 83 frames on (Samus 317):** its sweep's middle passes over
   his 28 px body and not over her taller one. Moving either way once his control is back (now as hers, 19 frames)
   escapes it. Should its grab use Samus's height for him? Not built.
2. **Reading, the slam's cost:** the boss rule's 2 x 150 - DEF (289 at DEF 11), as Yakuza's other hits: a level-1 Soma
   (320 HP) survives one slam only just. The scale is `numbers.h` `BOSS_DMG_IN`.
3. **Reading, "only red souls":** the dive kick, which hurt a Core-X as the blue souls did, does not any more.
4. **B.O.X. is not on boss.c's list** (X-B.O.X. is): his hits on its centre are on the common scale (a charged
   Broadsword swing 13 against X-B.O.X.'s 45) and its touches on him are not the boss rule's. One line would change it.
5. **Readings, B.O.X.:** the opening's size (the covers' outer edges, from their tops down), "from above" as his feet over
   the centre's top, the kick and the overhead charged swing through it wherever they meet it.

Answered (the lead, 2026-11-21, `00-lead-directives.md` "the playtest batch's questions answered"): 1 "Yakuza grab:
Match to Fusion" (built: 12.9); 2 "Keep the damage" (289 stays); 4 "Sounds fine for now" (built: 12.9); 3 and 5
confirmed ("Correct").

### 12.9 The second small batch: Yakuza's grab as Fusion's, B.O.X. on the bosses' scale

Branch as above with lane I's `claude/r6-integration-269128` (683ab2d, which holds this lane's 887b64a) merged first, as
the coordinating session asked.

- **Yakuza's grab as Fusion's** (the lead: "Yakuza grab: Match to Fusion"; the coordinating session's Reading: the grab's
  test uses Samus's height for him). Yakuza grabs a hero whose box's top is under its middle
  (`SPRITE_COLLISION_FLAG_ON_BOTTOM`), so its sweep after the slam caught his 28 px (112 sub-pixels) where it passed over
  Samus's standing 126 (12.4). Built (`soma.c` `soma_draw_distance`, `boss.c` `boss_yakuza_can_grab`): in the Main Deck,
  while Yakuza's samusCollision is `SSC_YAKUZA_CAN_GRAB` (0x1C), his box's top is Samus's for the pose he is in
  (standing 126, in the air 120, crouched 94: mf `sSamusDrawDistanceOffsets` by `sSamusCollisionData`'s hitbox type,
  read). **Reading:** in those frames every sprite meets that taller box (Yakuza's legs too, as they meet hers); at
  other times his box is his own. Measured, left alone where the slam threw him: grabbed again 530 frames after the
  letting go (spike), and not within 317 in the check (Samus 317; before, 83). The first grab of the check's step `grab`
  (jumping under it) came at the same frame as before (504), and the whole fight passed.
- **The slam keeps its damage** (the lead: "Keep the damage"): 289, unchanged.
- **B.O.X. on boss.c's list** (the lead: "Sounds fine for now"): `boss_id` takes 0x62 as it takes X-B.O.X.'s 0x55
  (`SOMA_MUT_BOX_COMMON` takes it off). Measured: the charged Broadsword's hit on its centre 45 (before 13), the same as
  X-B.O.X.'s; a cover's touch 79, the boss rule's 2 x 45 - DEF 11 (before 57, the areas' rule); the dive kicks still 30
  each (`boss_box_kick` does not use the scale), ten killing it.
- **Checks:**
  - `soma-boss-yakuza`, step `slam`: after his control is back he is left alone and not grabbed again before frame 317
    (Samus's), his box having taken her height (struct B6 +0x16 counted; 362 frames in the run). It replaces the step's
    walk away. **Mutation `reach`** (`SOMA_MUT_YAKUZA_REACH_OWN`): grabbed again 83 frames after; FAIL.
  - `soma-boss-box`, step `scale` (on both): a cover's touch, walked into, costs the boss rule's 2 x its damage - DEF
    (B.O.X. 45, X-B.O.X. 90: 79 and 169), and the charged Broadsword's hit is his ATK over the bosses' K times the
    charged multiplier (45) on both. **Mutation `boxscale`** (`SOMA_MUT_BOX_COMMON`): B.O.X.'s hit 13 and touch 57;
    FAIL.
- **Run** (VERIFIED, here, on the final code of this batch): `soma-boss-yakuza`, `soma-boss-box`, `soma-boss-box2`,
  `soma-fixes-1119c`, `soma-elements`, `-b`, `-c` (each also `-mars-demo`: their stand-in B.O.X. 0x62's figures) all
  PASS; mutations `reach` and `boxscale` FAIL their steps. **RAM:** struct B6 +0x16 u16 (0x03006F96-0x03006F97); the
  struct now 0x03006F80-0x03006F97.

## 13. The third playtest batch: the final sequence after the SA-X (the lead, 2026-11-21)

The lead played `make samus-mode` cb304971 with the 100% go-mode save (`00-lead-directives.md`, "the notes from playing
the second batch's image") and wrote, of the final sequence:

> Soma does a weird slide to the back of the room after he gets hit by the Omega for all his HP but 1, can you make
> that look more natural?
>
> The Timer graphic looks messed up in the final boss
>
> The Omega should always do 100HP of damage per slash during the regular fight portion
>
> The warp tunnel graphic of the ship looked a little wrong

Lane B's branch `worktree-agent-a93cda490b558316a`, from `m1/crossing-prototype` 5505069. Measured in the playtest image
as the `soma-boss-omega` checks build it (`make samus-mode`'s, the Samus mode's pickups, not his), New as SOMA (or as
SAMUS for the comparisons), the station, then the Omega's room as in 10.7. The spike is
`tools/spikes/soma-bosses/final.py` (scenarios `swipe`, `escape`, `fight`, `ending`; its pictures and raw dumps of
palettes, OAM and OBJ tiles in `build/soma-bosses/final-<tag>/`, never committed). The scenes with Samus for comparison:
`final-swipe-samus`, `final-esc-samus` (MARS, the timer), `final-esc-samus-vanilla` (the vanilla base, the timer from
the operations room), `final-end-samus` and `final-end-samus-vanilla` (the ship and the ending).

| Note | Cause found | Repair |
|---|---|---|
| the slide | his throw was his short air knockback; the Omega, waiting for the SA-X, pushes the hero to the wall | his knockback starts with her throw's speeds, so it carries him to the wall as it carries her (13.1) |
| 100 HP a slash | after the X a swipe cost twice the claw's damage through his drain rule (45 at DEF 13) | exactly 100 of his HP (13.2) |
| the timer | his pictures (hit effects, the LEVEL UP sign) took graphics slot 7, where Fusion keeps the escape's sheet | slot 7 is never free to them while an escape is on (13.3) |
| the warp tunnel | the gunship's beam is drawn from the same sheet; his hit effects wrote over its tiles | the same rule (13.4) |

### 13.1 The Omega's first swipe: thrown to the wall, as Samus (no slide)

**Samus** (MARS base, the spike's `swipe`, VERIFIED; mf `sprite_util.c` and `samus.c` read):

| | Samus | Soma before | Soma after |
|---|---|---|---|
| Thrown | in her hurt pose (0x11) at the contact code's sideways speed (`SSC_OMEGA_METROID_SWIPING`: -0x12C past 100 px of the screen, -0xC8 from 40, else -0x64; after the X -0x64 or -0x46) and her hurt's upward one (`HURT_Y_VELOCITY` 96, half in the air: 48 measured) | his air knockback (Aria's, 1.5 px a frame back, 2 up) | his air knockback picture (Aria's 17), started with her two speeds |
| Distance | 513 sub-pixels (128 px) in 14 frames, to the arena's left wall (x 1118), up 24 px | 125 sub-pixels (31 px) in 20 frames, up 8 px | 522 sub-pixels (130 px) in 15 frames, to the wall (x 1119 to 1122), up 18 px |
| Landing | 34 frames after the swipe, kneeling at once (0x3F; `SamusCopyData` zeroes her speeds) | 20 frames after: Aria's landing (28 frames down on a knee, 6 rising) | 29 frames after, no skid, kneeling at once (his crouch drawn on the landing frame; since 13.9) |
| The kneel | at frame 34 | at frame 55, his crouch (Fusion's pose 0x3F) | at frame 30 (57 before 13.9) |
| While the Omega waits for the SA-X | her place unchanged | pushed 8 sub-pixels a frame for 49 frames, 392 (98 px), kneeling: **the slide** | his place unchanged |

**Why he slid** (mf `omega_metroid.c` `OmegaMetroidWaitingForSaX`, read; measured): every frame of its wait the Omega
moves the hero a quarter block's eighth (8 sub-pixels) toward the wall until `SpriteUtilCheckCollisionAtPosition` finds a
solid block a quarter block behind the hero's left edge. Her throw has put her there, so it moves nothing; his short
knockback left him 98 px off, so it slid him there on his knees 100 frames after he knelt.

**Built** (`soma.c` `omega_throw_begin`, `omega_frame`; `boss.c` `boss_omega_swipe`; struct Fin, 13.6), for every swipe
(before the X and after it):

- `boss_omega_swipe` asks a throw (Fin +0 = 1) and notes whether he was in the air.
- The next frame, where his air knockback begins (`KNOCK_START`), its speeds become hers: the sideways speed the contact
  code has just given Fusion (x 32: Fusion's 1/8 sub-pixel to his 1/256) and her hurt's upward speed (3 px a frame, 1.5
  in the air). His own gravity and his hurt picture stay. Without the hold or a leftward speed (his death) nothing
  changes.
- Landed: no skid (his landing's slide-out is Aria's after an ordinary hit; her landing stops her), and (13.9) the
  kneel at once.
- **Reading** (the brief's: "make it end in his own hurt pose and knockback, as a hit throws him elsewhere"): his own
  pictures and fall, her speeds; the post-X swipes alike. His throw is a little shorter than hers (his gravity: 29
  frames in the air against her 34, measured; about 270 px of reach at -0x12C against her 320, INFERRED), so a swipe
  farther than that from the wall would leave him short of it and the Omega's push would finish the distance, as it
  would for her (INFERRED; with the camera held at the arena's left in this fight, 1088 in every run, the farthest the
  screen allows is about 232 px).

### 13.2 A slash after the X takes 100 HP

Before: after the X (`EVENT_ICE_BEAM_ABILITY_RECOVERED`, 0x6B) the swipe took twice the sprite's damage from Fusion's
energy (MARS's rule for her: 2 x 50, measured with Samus in 10.4: 100 of her energy), charged to him by the drain rule:
45 HP at DEF 13 (measured, 10.4). **Built** (`boss.c` `boss_omega_swipe`): exactly `OMEGA_SLASH` (100) of his HP, whatever
his DEF or his guarding souls (**Reading** of "always"), Fusion's energy left as it was so that `soma_set_pose`'s own
measure finds nothing more; a slash that leaves him nothing is his death (Fusion's energy 0, its rule). His hurt and
throw as 13.1. The Omega's touch (`SSC_OMEGA_METROID_BODY`) is not a slash: the boss rule as before (89 at DEF 13).
Measured in the checks: two slashes in the fight, 100 each (the mutation: 45 each).

### 13.3 The escape timer

**Fusion** (mf `escape.c`, `particle.c`, `sprite.c`, read): `EscapeStart`, and at every room load while
`EventCheckOn_Escape` says an escape is on `EscapeCheckReloadGraphics`, copy the escape's sheet (2,048 bytes, 64 tiles) to
OBJ tiles 0x3C0-0x3FF and its colours to OBJ row 15: sprite graphics slot 7, which the rooms an escape crosses leave out
of their sets. The timer's particle draws its digits from it (row 15, tile 0x3C0 + the digit and the tile under it).
**MARS** (`open-escape.s`, `music.s`, read): no countdown from the orbit change; its `EventCheckOn_Escape` answers the
orbit change's escape only for events 0x69 to 0x6C, and its music sub-event 0x9B, met by the door transition into the
Omega's room (Main Deck 0x3F, `PlayRoomMusicTrack`), calls `EscapeStart`: 3 minutes from there. The vanilla base runs it
from the operations room (Main Deck room 82, its pad: event 0x67, message 11; measured with Samus, `final-esc-samus-vanilla`).

**Measured** (VERIFIED, the spike's `escape`, `fight` and `ending`): with Samus slot 7 and row 15 stay as Fusion put
them through the Omega's story and the ship. With Soma, his first hit on the Omega after its X made an element hit effect in the room's highest free sprite slot,
slot 7 (the room's set: the husk slots 0-1, the Omega 2-6): row 15 took the colours of Aria's effect row (the digits
brown) and the effect's tiles went to 0x3C8-0x3C9 and 0x3E8-0x3E9 (digits 8 and 9: an orange slash for an 8), and stayed
so for the rest of the escape (nothing gives row 15 back); after the kill the LEVEL UP sign's word took 0x3C0-0x3C4
(digits 0 to 4 showed its letters as the timer rose off the screen at the ship).

**Cause:** `combat.c` `gs_set_free`, the free-slot rule every picture of his asks (the element hit graphics, the LEVEL UP
sign, the bonk pieces, the blue companions and Shadow Knight, Red Minotaur's axe), counts only the room's sprite set;
Fusion's escape sheet is not one of its sprites.

**Built:** `boss.c` `boss_fusion_slots` answers bit 7 while Fusion's `EventCheckOn_Escape` (vanilla 0x08060EEC, MARS's
body at the same entry) says an escape is on; `gs_set_free` adds it to the set's slots. So slot 7 is never free to his
pictures during an escape, the boiler meltdown's and the restricted lab's countdowns too (the same sheet). A companion
that took slot 7 before an escape began in its room chooses again (`blues.c`, one condition; `combat.c` `sc_slot_fusion`).
In the Omega's room no slot is then free: his hit effects are dropped (3 in each check's fight), the LEVEL UP sign of his
kill shows no picture (its song and the stop stay, as in any room with no free slot), a companion uses its fallback (the
red souls' tiles and row 2), the axe is drawn partly.

### 13.4 The ship's "warp tunnel"

**Measured** (VERIFIED, the spike's `ending`, Samus and Soma on MARS, Samus on vanilla):

- **The ending** (game mode 9 after the gunship's take-off: the station's fall, the ship leaving, its front view with the
  light behind it): every 4th frame from its first compared, both palettes, the OAM, all OBJ tiles and the display
  registers: identical with Samus and with Soma from its 12th frame to its end, about 680 frames. Its first 8 frames are a
  black screen where a one-pixel line shows at y 19 (OAM entries 2-5 left from play, INFERRED), white with her and green
  with him: not repaired (a few frames of black screen).
- **The ship in the Omega's room:** after the Omega's death its gunship (mf `OmegaMetroidDying3`: graphics into slots 0-6,
  rows 8-14) comes down and its beam takes the hero up; the beam's OAM entries take tiles 0x3CB and 0x3CD of slot 7 (and
  0x3D2) in the gunship's row 10: the escape's sheet (with Samus on vanilla and MARS, with him in the checks).
- **Reading:** the lead's "warp tunnel graphic of the ship" is this beam, the column of rings that carries the hero into
  the ship; the ending itself matches hers.
- **Before the repair, with Claimh Solais** (Aria's weapon 25, Holy: the strongest weapon of a level-30 Soma with every
  weapon, as the go-mode save equips him, INFERRED from `gomode_save.py --equip best`'s rule): its hit effect, four
  columns wide, wrote over tile 0x3CB (VERIFIED, `final-end-soma-mut-claimh`, the mutation's image): the beam was drawn with
  red blocks and a dark box with the effect's crosses. The Broadsword's plain effect (two columns, 0x3C8-0x3C9) misses
  the beam's tiles.
- **Repair:** 13.3's rule; slot 7 is as Fusion left it through the beam (both checks, both bases).

### 13.5 The checks

`soma-boss-omega` and `soma-boss-omega-vanilla` gain four steps; `soma-boss-escape` (new) runs the same story with Claimh
Solais. On MARS the hero walks into the Omega's room from room 4 (door 4 leads to door 145) with the sub-event at 0x9B,
so that the countdown starts as in play; slot 7 and row 15 are read 30 frames after the room's load (Fusion's own copy)
and compared with that.

| Step | Wanted | Mutation (define), where it fails | Measured after the repair |
|---|---|---|---|
| `throw` | one throw at Fusion's speed, his hurt picture (KK 2 or 3) in the air, his landing, no rise, the kneel within 70 frames, his place unchanged while the Omega waits | `throw` (`SOMA_MUT_OMEGA_THROW_OLD`): no throw, the rise (6 to 1), the slide (x 1127 ... 1519) | 130 px, landed at 29, knelt at 57, one place (1122; vanilla 1119) |
| `slash` | every swipe after the X 100 HP | `slash` (`SOMA_MUT_OMEGA_SLASH_OLD`): 45, 45 | 100, 100 |
| `escape` | slot 7 and row 15 as Fusion left them at each of his hits and every 60 frames, effects dropped; on MARS the countdown running and drawn | `escape` (`SOMA_MUT_ESCAPE_SLOT_FREE`): 0x3C8-0x3C9, 0x3E8-0x3E9 and row 15 changed at his first hit (Claimh: 0x3C8-0x3CB too) | 25 comparisons equal, 3 effects dropped, the timer 16 OAM entries |
| `ship` | the gunship comes, its beam drawn from slot 7, slot 7 as Fusion left it on those frames, the ending (mode 9) begins | `escape`: slot 7 changed on 15 beam frames; with Claimh the beam's own 0x3CB | 74 beam frames, tiles 0x3CB, 0x3CD, 0x3D2, the ending at frame 1,392 |

Each check about 20-25 s (the fight's health is still three of his hits; the story now runs on to the ending). The
earlier steps (`immune`, `swipe`, `absorb`, `fight`) are unchanged and pass.

### 13.6 RAM, patch sites, symbols, OBJ, files

- **RAM:** `struct Fin`, IWRAM 0x03006FE0-0x03006FEF, from lane B's range for the final sequence 0x03006FE0-0x03006FFF
  (the shared notes' `r6-ram.md`); 0x03006FF0-0x03006FFF unused. Lane B's batch range 0x03006F98-0x03006F9F not taken.
  Row in `m3-heroes.md` 6.
- **Patch sites:** none. `make guards` not needed (no `patches.json` change).
- **Symbols:** one appended to `src/soma/symbols.txt`: `sa_EventCheckOn_Escape` (0x08060EEC, mf `event_checks.c`; MARS
  rewrites its body in place, `.org 08060EECh`).
- **OBJ tiles, palette rows:** none taken; a rule in `m3-heroes.md` 6 (slot 7 and row 15 are Fusion's while an escape is
  on).
- **Code:** `boss.c` (struct Fin after struct Om's defines; `boss_omega_swipe`'s throw request and the slash; at the end
  `boss_fusion_slots`); `soma.c` (struct Fin, `omega_throw_begin` and (13.9) `omega_throw_landed` before `omega_frame`,
  one test at `omega_frame`'s head (and the mutation's old landing there), one call in `soma_update`'s `KNOCK_START`
  branch, one in its landing after `S.knock = SOMA_KNOCK_LAND_FRAMES + SOMA_KNOCK_RISE_FRAMES;`); `combat.c` (`gs_set_free`, `sc_slot_fusion`); `blues.c` (one
  condition in the companion's slot test, one extern).
- **Checks:** `tools/emu_checks/soma_boss.py` (four steps in the Omega's story, `ship`, `omega_holy`, the check
  `soma-boss-escape`, three mutation keys). Count lines (`tools/README.md`, `CLAUDE.md`) are lane I's: **+1 emulator check
  (`soma-boss-escape`), no unit test.**
- **Spike:** `tools/spikes/soma-bosses/final.py` (new).

### 13.7 What was run

On this branch, VERIFIED, each run here:

- `soma-boss-omega`, `soma-boss-omega-vanilla`, `soma-boss-escape` and the checks of the pictures that ask for a free
  slot, one run at `--jobs 10`, all 22 PASS: those three, `soma-levelup` (and `-mars-demo`), `soma-fixes-1118`,
  `soma-fixes-1119f`, `soma-hippo` (and `-mars-demo`), `soma-reds6` (and `-mars-demo`), `soma-souls-sk` (and
  `-mars-demo`), `soma-souls-pe` (and `-mars-demo`), `soma-souls-fb` (and `-mars`), `soma-elements`, `soma-knock`,
  `soma-boss-yakuza`, `soma-boss-ridley`, `soma-sax-monster`.
- The mutations on the final code: `throw` (`soma-boss-omega`) FAILS `throw`; `slash` (`soma-boss-omega-vanilla`) FAILS
  `slash`; `escape` (`soma-boss-escape`) FAILS `escape` and `ship` (the beam's 0x3CB). Earlier on this branch `escape`
  also failed `soma-boss-omega`'s `escape` and `ship`.
- Not run: the whole suite (lane I's, for the batch); `make guards` (no patch site); `make samus-mode` (lane I's image).

### 13.8 For the lead

1. **Reading, the throw:** his own hurt picture and fall with Samus's speeds, so that the swipe carries him to the wall
   as it carries her and the Omega's wait has nothing to push; then his landing picture (about half a second down on a
   knee, Aria's) and the kneel. Samus kneels the moment she lands; should he too (no landing picture)? The swipes after
   the X throw him the same way (her -0x64 or -0x46). Answered: "Kneel at once" (built, 13.9).
2. **Reading, "always 100HP":** 100 whatever his DEF, armour or guarding souls (Final Guard, Iron Golem do not lessen it).
3. **During an escape slot 7 is Fusion's.** In the Omega's room no other slot is free, so the Omega shows no hit effect
   of his and the LEVEL UP sign of his kill has no picture there (its song and pause stay). Acceptable, or should those
   pictures find room elsewhere (his own tiles, as the companions' fallback does)?
4. **Reading, "the warp tunnel":** the gunship's beam in the Omega's room (repaired). The ending's cutscene was measured
   identical to Samus's from its 12th frame; if the lead saw something wrong in the ending itself, a screenshot or the
   moment would let it be found.

Answered (the lead, 2026-11-21, `00-lead-directives.md` "the third batch's questions answered"): 1 "Kneel at once"
(13.9); 2 "Correct"; 3 "That's acceptable"; 4 "Correct".

### 13.9 He kneels the moment he lands (the lead: "Kneel at once")

Lane I's `claude/r6-integration-269128` (bc4727f, which holds this lane's 3417783) merged first, as the coordinating
session asked (a fast-forward).

- **Built** (`soma.c` `omega_throw_landed`, called where his air knockback meets the floor): when the Omega's throw lands
  (struct Fin +0 = 2) his knockback ends there: no skid, no landing picture, no rise, his crouch (`S.move` 1) drawn on
  the landing frame; `omega_frame` holds him in Fusion's pose 0x3F from the next frame, as `SamusSetLandingPose` puts
  Samus into 0x3F on hers. Fin +0 goes back to 0 (3 is now used only by the mutation's old landing).
- **Measured** (`soma-boss-omega`, VERIFIED): landed 29 frames after the swipe, crouched on that frame, 0x3F at 30 (before:
  57; Samus kneels at 34, her throw a little longer), at the wall (x 1122), his place unchanged while the Omega waits.
  Pictures every second frame (the spike's `swipe`, `build/soma-bosses/final-swipe-kneel/`): his hurt picture in the air
  to frame 28, crouched at the wall from 30.
- **Step `throw`** now wants: on the landing frame his crouch and no frame of his landing picture (KK 4 counting down),
  0x3F at most a frame after the landing, the kneel within 45 frames of the swipe (was: the landing picture without the
  rise, within 70); the rest as before. **Mutations:** `throw` (`SOMA_MUT_OMEGA_THROW_OLD`, his own knockback) still
  FAILS it (no throw, the landing picture, the slide); new `land` (`SOMA_MUT_OMEGA_LAND_PICTURE`: 3417783's landing,
  the picture for 28 frames, 0x3F at 57) FAILS it at the kneel.
- **Run** (VERIFIED, here, after the merge): `soma-boss-omega`, `soma-boss-omega-vanilla`, `soma-boss-escape` PASS;
  `land` on `soma-boss-omega` and `throw` on `soma-boss-omega-vanilla` FAIL step `throw`. Nothing else touches
  `omega_throw_landed` (it acts only while struct Fin +0 is 2, set by the Omega's swipe). No RAM, patch site or symbol
  added; count lines unchanged by this step.

## 14. The final playtest batch: the Omega's weak point opened for his straight weapons (the lead, 2026-11-21)

The lead played `make samus-mode` 030063c7 (`00-lead-directives.md`, "final playtest notes") and wrote:

> The Omega Metroid's weak point is quite hard to hit with most weapons, open the hitbox a bit so that straight weapons
> like Rahab's Sword are more viable

Lane B's branch `worktree-agent-a5b50a047dd4149af`, from `m1/crossing-prototype` 524d0d5. Measured in the image the
`soma-boss-omega` checks build (MARS base, the Samus mode's pickups), New as SOMA (or SAMUS for her beam), the station,
then the Omega's story as in 13 up to the X's absorption (0x6B). The spike is `tools/spikes/soma-bosses/omega_box.py`
(scenarios `geo`, `reach`, `fight`, `beam`; outputs in `build/soma-bosses/obox-<tag>/`, never committed). Every figure
below is VERIFIED by those runs or by the checks of 14.4 unless tagged otherwise. Heights are px over the arena's floor
(his feet at y 703), Fusion's boxes inclusive.

### 14.1 In short

| | Before | After |
|---|---|---|
| The weak point (the primary, the torso) | 40 px across, 44 px tall, its bottom 43 to 47 px over the floor | the same for Samus and for the Omega's own body; for his attacks its bottom 20 px lower, 23 to 27 px |
| A straight weapon swung standing (Rahab's Sword, the Short Sword, the Rapier, the Lance) | never met it: 0 hits in 9 swings each | 8 of 8, 8 of 8, 7 of 8, 7 of 8 |
| The same from a short jump (Rahab's Sword, the Rapier) | 4 of 5, 6 of 7 | Rahab's Sword 4 of 5 (unchanged) |
| Crouched (Rahab's Sword) | 0 of 9 | 0 of 9 (unchanged) |
| The heavy weapon standing (the Broadsword) | 8 of 9 | 9 of 9 |
| Samus's beam | straight 0 of 8 shots, aimed up 4 of 4 | the same (not changed) |

### 14.2 Measured before the change

**The weak point** (mf `omega_metroid.c` `OmegaMetroidInit`, read; the spike's `geo`, 900 frames after the X with him
kept 170 sub-pixels from the Omega's x, facing it, not attacking):

- Fusion's weak point is the primary sprite (0xC3, roomSlot 3, the torso): box -1.75 to +1 block high, -1.5 to +1 block
  across, so 44 px tall and 40 px across. The seven parts (secondary 0x70, health 1) are immune; the right arm also
  ignores projectiles.
- **When it is open:** from the absorption on, on every frame measured (900 of 900: status 0x0003, never ignoring
  projectiles; properties 0x00, not immune). Its poses in the 900 frames: 0x10 (the scream after the X), 0x1F/0x20
  (idle), 0x23/0x24 (walking), 0x29/0x2A (swiping).
- **Its height:** its bottom 43 to 47 px over the floor, its top 87 to 91 px, by pose.
- **What covers it from his side:** its front edge stands 27 to 30 px behind the head's and 50 to 60 px behind the
  right claw's. The head spans 43 to 99 px over the floor (by pose), the claw 43 to 68 px while it idles or walks, and
  down to 7 to 33 px in a swipe. Taking every armoured part whose box starts nearer him (`boss.c` `boss_shielded`'s
  rule, computed from the measured boxes), the torso is covered top to bottom on 555 of the 900 frames; on the others
  only a band of 2 to 8 px at 43 to 54 px is open (under the claw), and on 36 frames a sliver at 84 to 89 px.

**His swings** (the spike's `reach`: each weapon swung in the Omega's room before it comes, weapons.c's live box
(struct Ws) every frame; heights over the floor of the box's bottom to its top over the swing's live frames, and how
far it reaches in front of his x):

| Weapon (Aria's class) | Standing | Crouched | Short jump (A 4 frames, the swing at once) | At a jump's top | Forward |
|---|---|---|---|---|---|
| Rahab's Sword (0) | 17-33 | 4-20 | 29-49 | 59-79 | 49 |
| Short Sword (0) | 22-33 | 9-20 | 37-50 | 66-80 | 38 |
| Rapier (2) | 23-31 | 10-18 | 38-48 | 67-78 | 35 |
| Lance (2) | 8-28 | -5-15 | 8-42 | 8-72 (the thrust outlasts the jump) | 49 |
| Broadsword (1, heavy, for comparison) | 5-57 | -7-45 | 13-74 | 43-104 | 34 |

So a straight swing from the floor tops out 10 to 19 px under the weak point's bottom, and the heavy one's overhead arc
reaches 57 px. A short jump already lifts a straight swing to 42 to 50 px, into the band under the claw.

**Samus's beam** (HERO=samus, the spike's `beam`, 1,500 frames, by turns of 150 frames from 170 sub-pixels): her beam
straight leaves level with her arm, 18 to 22 px over the floor (crouched 9 to 13), and never hit it (0 of 8 shots,
crouched 0 of 3: it passes under the torso, where the legs' immune boxes, up to 31 and 55 px, stand in its way,
INFERRED). Aimed up (L held) it rises from 34 to 38 px to 46 to 50 px and hit it with every shot (4 of 4). Her jumping
shots were not fired by the spike's keys: not measured.

**The fight** (the spike's `fight`, 1,200 frames from the absorption, the Omega's health kept at 1,200, his HP kept; the
bot as `soma-boss-omega`'s, within 170 sub-pixels of its x, facing it, B 3 frames in 12; hits are falls of its health):
the table of 14.1. Only 5 to 9 swings come in 1,200 frames because after the X its swipes throw him and hold him
kneeling (about 180 frames each, 13.1). Before the change every standing straight swing met the legs (immune, behind
the torso's front: refused) and nothing of the torso. A full jump's swing was not measured in the fight (the spike's
`jump` mode made no swing; its keys were not looked into); its heights are in the table above.

### 14.3 Built: the box his attacks meet, 20 px lower

- **`boss.c` `boss_open_bottom`:** the bottom of the box his attacks meet on a sprite: for the Omega's primary (0xC3, not
  a secondary) the torso's own plus `OMEGA_OPEN_DOWN`, 80 sub-pixels (1.25 blocks, 20 px); for any other sprite its own.
  Used by `soma.c` `swing_hit` (every weapon swing, the gun's shot), `combat.c` `attack_box` (his souls' attacks) and
  `boss_shielded` (what hides the target from him, so a part nearer him still hides the opening as it hides the belly:
  the claw's swipe comes down over it). Its top and sides are the torso's own.
- **Fusion's box is not changed:** Samus's shots, the Omega's touch and its parts' boxes are as they were. Her beam on the
  new image: the same 0 of 8 straight and 4 of 4 aimed up, the same heights.
- **`boss_open_hit`** (called by both where a hit lands on the Omega's primary) counts in struct Ob (14.5) the hits and
  those whose attack box lay wholly below the torso's own box (met through the opening alone), for the check.
- **Why 20 px** (for the lead to judge): the straight weapons' standing swings top out at 28 to 33 px (the Lance 24 to 28
  by frame, the Rapier 31, Rahab's Sword and the Short Sword 32 to 33). The weak point's bottom moves between 43 and 47
  px with its pose, so a bottom 20 px lower (23 to 27) lies under every live frame of Rahab's Sword, the Short Sword and
  the Rapier at both stances, and under the Lance's on 20 of its 24 live frames at the higher stance (all 24 at the
  lower).
  - 16 px (one block, bottom 27 to 31) would leave the Rapier at its edge at the higher stance (31 against 31), the Short
    Sword on 3 of its 9 live frames there, and the Lance never.
  - 24 px (1.5 blocks, bottom 19 to 23) would let crouched swings of Rahab's Sword and the Short Sword (tops 19 to 20)
    reach it too: more than "a bit" (**Reading**).
- **Readings:** "straight weapons" are Aria's classes 0 and 2 swung standing; "open the hitbox a bit" is this one rule
  for all of his attacks (his souls' too, through `attack_box`), not only his weapons'; a crouched swing still misses.
  The few tests of their own (the Giant Ghost's body in `combat.c`, `blues.c`'s shot shields, `reds.c`'s count of
  sprites in a box) are not changed.
- **Damage:** unchanged; only where it can be met. Hit effects in this room are dropped (13.3: no slot free during the
  escape), so where the effect would be drawn for a hit through the opening does not show; `elemfx.c` would put it at the
  belly's bottom edge (INFERRED from the code read: it clamps the effect to the sprite's own box).

### 14.4 The check: step `straight`

`soma-boss-omega`, `soma-boss-omega-vanilla` and `soma-boss-escape` (`tools/emu_checks/soma_boss.py` `straight`), after
`absorb`: Rahab's Sword (Aria's weapon 11) owned and equipped in his record and in the unit; swung standing where the
fight's bot stands (on the floor in front of the Omega, within 170 sub-pixels of its x, facing it; no jump, no crouch).
Wanted within 1,200 frames: two hits on the weak point, each with his feet on the floor and not crouched, his box's top
below the torso's own bottom and the bottom met 80 sub-pixels below it (struct Ob), both counted as below its own box,
and its health fallen. Then his own weapon again; he waits, not swinging, until a swipe after the X meets him (after
this step the fight can end before one comes, measured: 316 frames and none), which the step `slash` counts with the
fight's.

| Run | Measured |
|---|---|
| `soma-boss-omega` | two hits 36 frames apart, 102 frames into the step; his box's top 32 px, the torso's own bottom 45 px, the bottom met 25 px; 145 sub-pixels from the Omega's x; its health 1,200 to 1,140 |
| `soma-boss-omega-vanilla` | the same heights and timing, 151 sub-pixels from its x |
| `soma-boss-escape` | as `soma-boss-omega`; its health 1,200 to 968 |
| mutation `obox` (`SOMA_MUT_OMEGA_BOX_OLD`, the torso's own box), `soma-boss-omega` | **FAIL** at `straight`: no hit in 1,200 frames, its health 1,200 kept, six swipes met him meanwhile; every other step passes |
| mutation `obox`, `soma-boss-omega-vanilla` | **FAIL** at `straight` alike (seven swipes); every other step passes |

The two hits take 30 each with the Broadsword's record and 116 each with Claimh Solais's: twice the fight's hit of each
(15 and 58), so his ATK (`combat.c` struct Bal) is still the castle weapon's after the step's poke, and the Omega's Ice
weakness (lane R's table; Rahab's Water is Aria's ice) doubles it (INFERRED from those figures; the step asserts the
landing, not the figure).

### 14.5 RAM, patch sites, symbols, files

- **RAM:** `struct Ob`, IWRAM 0x03006F98-0x03006F9F (the unused end of lane B's batch range 0x03006F80-0x03006F9F); row
  in `m3-heroes.md` 6.
- **Patch sites, symbols, OBJ tiles, palette rows:** none. `make guards` not needed.
- **Code:** `boss.c` (`boss_open_bottom`, `boss_open_hit` and struct Ob at its end; one line in `boss_shielded`);
  `soma.c` `swing_hit` and `combat.c` `attack_box` (the box's bottom test, one call where a hit lands).
- **Checks:** `tools/emu_checks/soma_boss.py` (step `straight`, helper `equip`, mutation key `obox`). No new check and no
  unit test: the count lines are unchanged.
- **Spike:** `tools/spikes/soma-bosses/omega_box.py` (new).

### 14.6 What was run

On this branch, VERIFIED, each run here: the spike's scenarios above (before: the image of 524d0d5's code; after: with
the change; the mutation's image); `soma-boss-omega`, `soma-boss-omega-vanilla` and `soma-boss-escape` PASS (one run
at `--jobs 3`, after the last change to `src/`); the mutation `obox` on `soma-boss-omega` and on
`soma-boss-omega-vanilla` FAILS `straight` and nothing else; `make test-unit`. Not run: the whole suite (lane I's, for the batch), `soma-elements`
(its `bossmd-omega` swings Rahab's Sword at the Omega placed by it: the larger box can only add a meeting, INFERRED),
`make samus-mode`.

### 14.7 For the lead

1. **The figure:** 20 px (1.25 blocks) lower for his attacks, so that a straight weapon swung standing reaches it.
   Enough, or should it be 16 px (the Rapier and the Lance then barely or not at all) or 24 px (crouched swings reach it
   too)?
2. **Reading:** the same opening for his souls' attacks (one rule for all of his attacks). Or weapons only?
3. **Reading:** crouched swings still miss it (their tops 15 to 20 px). Intended?

