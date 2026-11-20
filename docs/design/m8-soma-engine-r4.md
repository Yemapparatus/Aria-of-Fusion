# M8 lane E, round 4: the engine pieces (2026-11-19)

Round 4 of the Soma mode (`m8-orchestration.md` 12; the lead's order of 2026-11-19, `00-lead-directives.md` "Soma's
round 4 with parallel lanes"). Lane E, in its own worktree (branch `claude/r4-engine-24bb03`, from 10d44e6 on
`m1/crossing-prototype`): E14 and E15 of the plan, and the engine notes of the lead's playtest. Each piece was measured
in Aria first (or in Fusion, for the station's own behaviour), then built, with a check step and a mutation define that
makes it fail. Addresses are vanilla unless labelled.

## 1. The Slime ends 64 px off the screen (E14)

### 1.1 Aria, read and measured

- **Read** (cvaos asm `code_080211F0.s`, `SkillSlimeUse` 0x0802D174, and `code_08060B98.s` `sub_0806D128`; VERIFIED):
  after its move, its surface tests and its life's count, the Slime asks `sub_0806D128(e, 6)` whether it is outside the
  screen and is deleted if so (or if it was not drawn: the door rule of `m8-soma-engine-r3.md` 2). `sub_0806D128`
  copies the table 0x08118D08 (seven pairs of s16) and, for entry n, says "outside" when the entity's screen x (+0x42)
  is under `-m` or over `240 + m`, or its screen y (+0x46) under `-m'` or over `160 + m'`. Entry 6 is (64, 64) (read
  from the user's ROM: the table holds (8, 8), (16, 16), (24, 24), (32, 32), (48, 48), (240, 48), (64, 64)).
- **Measured** (`soma-slimehits` part E, the castle; VERIFIED): a Slime thrown free to the right in 00-03 was last
  alive at screen (303, 76) on its 63rd frame and gone on the next step (3 px a frame at most); `m8-soma-engine-r3.md`
  2.2 had seen the same on the left ("alive at -63").

### 1.2 Built (`combat.c` `slime_step`)

After the move, the room test and the life (as before), the Slime ends when its middle's screen place, by Fusion's
camera (`gBg1XPosition`, `gBg1YPosition`, sub-pixels), is under -64 or over 304 across, or under -64 or over 224 down
(`SL_OFF`). The room's edge still ends it too. No RAM, tiles or patch sites; one symbol pair already in `symbols.txt`.

### 1.3 The check: `soma-slimehits` part E (and `-mars-demo`)

Castle: as 1.1, the Slime's screen place every frame until it goes: wanted the first step past 64 px (its last place
inside the bounds and within one step of one), before its 256 frames. Station: the Main Deck's docking hall (arrival 2,
544 px wide; Sector 1's tube room, where the check's other parts run, is 304 px wide and a Slime never gets 64 px off
the screen there), the Slime thrown free while he stands where he arrived: the same rule by his screen, and its last
place more than 64 px from the room's edge (which tells the new end from the old).

VERIFIED, this session: `soma-slimehits` PASS (castle last (303, 76) after 63 frames; station last (-63, 71) after 95
frames, world x 209 of a 544 px room), `soma-slimehits-mars-demo` PASS. Mutation `SOMA_SLIMEHITS_MUTATE=edge`
(`SC_MUT_SLIME_ROOM_EDGE`, the room's edge only): FAIL, 1 problem, the station's Slime bounced on for its 255 frames and
ended at screen (13, 100) (`build/mut-slimehits-edge/`).

## 2. The spear's and Mandragora's re-hit waits (E15)

### 2.1 Aria, read

`m8-soma-engine-r3.md` 3.1: an enemy a red soul (attack kind 5) meets keeps the kind in its hit list for EwramData
+0x1307D + 1 frames, and the last red soul thrown sets +0x1307D (`sub_08042A54(1, n)`). Read now (cvaos asm
`code_080211F0.s`; VERIFIED): the spear's hit is a separate entity, `sub_08025F70`, made by `SkillWingedSkeletonUse`
(0x08026008, the Winged Skeleton's record in the red soul table 0x080E1598 points there) through `sub_08023530`; it sets
n = 0x14 (20) and gives itself a 16 x 16 box (`sub_08042884(e, 0x1010F8F8)`), placed each frame from the spear's.
`SkillMandragoraUse` sets n = 0x3C (60). The red soul table (read from the user's ROM): the spear costs 12 MP, 6 at
once; the Slime 20, 2; Mandragora 110, 1.

### 2.2 Aria, measured (spike `tools/spikes/soma-mode/rehit.py`)

The soma-combat lab's image, New as Soma, 00-03, the soul equipped, MP 400, the nearest zombie faced, UP+B; `HOLD=1`
writes the zombie's place onto the soul's hit entity every frame and holds its HP at 999. VERIFIED, these runs:

- **The spear** (`SOUL=spear HOLD=1 WALK=24:60`; RIGHT held from frame 24 so that the camera keeps the stuck spear on
  the screen: Aria leaves an enemy off the screen out of the hits, seen in the first run, where the zombie followed the
  spear past x 240 and took nothing more): hits on frames 2, 23 and 44, 22 each, the zombie's list holding kind 5 with
  a wait of 20 counted down to 0 between; the spear stopped in the ground on frame 30 and the hit on 44 came while it
  stood there; its hit entity lived to frame 61 (the spear's last frame 62, gone on 63). So: **a hit every 21 frames,
  in flight and stuck**. The station's spear met a sprite once a throw and nothing while stuck.
- **Mandragora** (`SOUL=mandragora HOLD=1`): one hit, on frame 1 (174, the scream's); the wait ran out on frame 61
  while Mandragora still stood (to frame 70), but its +0x72 bit 1 (it gives no hit) is set from its state 2, frame 29:
  its box gives hits only while it screams (frames 1-28). Wait 61 against a scream of 28 and one Mandragora at a time
  (it lives 70 frames): **once a throw**, as the station's mask already has it. Not changed.

### 2.3 Built (`combat.c`)

- The spear meets a sprite through the red souls' wait per sprite slot (`RW`, as the Slime since round 3) with
  `SP_REHIT` 21, not the per-throw mask: a held sprite is hit every 21 frames, and two spears share the wait, as Aria's
  enemy keeps one for the kind.
- A stuck spear (struct Spear +0 = 2) keeps meeting sprites with its box until its last frame (`SP_STUCK`).
- `RW_LEFT` (frames before every wait has run out) takes the longest wait set, not the last.
- Mandragora: unchanged (2.2). Lane O's red souls (`sc_red_hits`) keep the per-throw mask: each sets its own wait in
  Aria (its own `sub_08042A54(1, n)`), not read here (for the souls lanes).

### 2.4 The check: `soma-slimehits` part P (and `-mars-demo`)

Castle as 2.2 (the reference: every 21 frames, a hit while stuck). Station: Sector 1's tube room, combat.c's red soul
byte set to the spear, a Hornoad's middle held on the spear's middle every frame (health 999). VERIFIED, this session:
castle hits 2, 23, 44 (stuck from 30); station 2, 23, 44 (stuck from 31); both PASS. Mutation
`SOMA_SLIMEHITS_MUTATE=spear` (`SC_MUT_SPEAR_ONCE`, once a throw and nothing while stuck): FAIL, the station's Hornoad hit
on frame 2 only (`build/mut-slimehits-spear/`).

Changed with it: `soma-redsouls` S (the spear held on a Zebesian now hits it on frames 1 and 22: every hit must take the
missile's 10, 21 frames apart); `soma-faults` S (the stuck spear would hurt the sprite once its hidden bits were cleared:
the spear is put away first, so that only the throw under the bits is judged).

### 2.5 Not done, and known differences

- **The spear's box** is not Aria's: Aria's hit entity is 16 x 16 about a point 15 px ahead of the spear's middle (its
  tip: 147, 113 against 132, 116 on the throw's first frame), the station's 28 x 8 about its middle (`SP_HALF_W`,
  `SP_HALF_H`, ASSUMED in stage 4). Not changed (it changes what the spear reaches; for the lead).
- Lane O's red souls keep once a throw (2.3).

## 3. No damage numbers on the station

The lead, 2026-11-19: "Remove visible damage numbers" (**Reading**, `00-lead-directives.md`: his hits on the station;
Aria's own numbers in the castle stay). `combat.c`: the numbers of `m8-soma-mode.md` 46 (`num_spawn`, `nums_step`,
`nums_transfer`, `nums_draw` and their clearing at a door) are compiled only with `SOMA_MUT_NUMBERS`; without it nothing
of them runs on any frame (their per-frame tests are gone too), `struct Nums` (0x030064E0-0x030064FF) is untouched and
the five OBJ tiles 0x9D-0x9E, 0xBD-0xBE and 0x9F/0xBF are no longer written. Nothing in the castle changed.

The check: `soma-faults` part N now wants his spear's hit to take health with no number made (struct Nums +0x1A
unchanged) and no OAM entry of the numbers' tiles in the 27 frames after it. VERIFIED: `soma-faults` and
`soma-faults-mars-demo` PASS. Mutation `SOMA_FAULTS_MUTATE=num` (`SOMA_MUT_NUMBERS`, the numbers back): FAIL, 1
problem: a number made, its entries on frames 1-21, 23, 25 and 27 after the hit, as built in round 2
(`build/mut-faults-num/`). `soma-souldoor` no longer writes a number into struct Nums before the hatch (there is none
to end at a door); PASS.

## 4. His speed through a vertical room change (the lead's "position seems to reset")

The lead, 2026-11-19: "Soma's position seems to reset when going through vertical room transitions, this is making it
hard to make some jumps".

### 4.1 Fusion, read and measured

- **Read** (mf `room.c` `RoomReset`, `connection.c` `ConnectionCheckEnterDoor`, `bg_clip.c`; VERIFIED): a door puts the
  body at the destination door's own arrival point (x = its `xStart` block + `xExit` + 8 px, y = its row below `yEnd` +
  `yExit` - 1 sub-pixel, less the offset kept at a hatch; at a NO_HATCH door, the vertical ones, no offset), so **Fusion
  centres Samus on a vertical door too**; nothing on the door's path writes her velocities. Vertical doors are clip rows
  of the behaviours VERTICAL_UP_TRANSITION and VERTICAL_DOWN_TRANSITION, tested every other frame
  (`BgClipCheckTouchingSpecialClipdata`) at points a quarter and three quarters of the body's height above its feet.
- **Measured** (spike `tools/spikes/soma-mode/vdoor.py`; the check below; VERIFIED): Samus falling through Sector 1 room
  21's pit (its cover opened in RAM) into room 51 at 4800 (his units, sub-pixels << 8 a frame; her yVelocity -150) goes
  on at 5184 (-162: two frames of her gravity); her x from 670 to door 111's 1664. Soma the same fall: 4256 before, 0
  after (296 a frame later), his x likewise centred. Samus put at rest at a vertical door's arrival point (the Main
  Deck's room 34 through door 75, a warp as `soma-boss` does it) is sent back through the door at once and goes to
  and fro between rooms 34 and 40 (looked at in the spike's rows): a body at rest in a vertical door's row goes back.
- **So** his re-seed (`soma.c`: Fusion moved the body, his state is set from it) zeroed his speed at every room change:
  a jump up through a vertical door arrived at rest, fell back into the door and came out in the room below again (the
  "reset" the lead saw); a fall restarted from rest. The centring is Fusion's own and the same for Samus.

### 4.2 Built (`soma.c` `soma_update`, the re-seed)

When the room changed under him (gCurrentArea or gCurrentRoom differs from combat.c's struct Door, the room he was last
placed in) and his state was already seeded, his speed (`S.vx`, `S.vy`), his fall's second acceleration and the
Hippogryph's rise (`MV.hippo`, `MV.hippoUsed`) go on; his place is Fusion's, as before. Every other re-seed (a first
seed, an arrival, an elevator, a sprite moving him) is as before. Aria's player entity keeps its own speed across a
room's edge (INFERRED: Aria's rooms scroll into each other; not measured for this piece). No RAM, tiles or patch sites.

### 4.3 The check: `soma-vdoor` (and `-mars-demo`)

`tools/emu_checks/soma_vdoor.py`, two tracer sessions (about 20 s): D, Samus then Soma falling from room 21 into room
51 (the reference: her speed kept); U, Soma in the Main Deck's room 24, on the floor of its shaft, the Hippogryph (UP+L)
through its top door 50 into room 34: his rise on his first update there is his rise before less a frame's gravity
(-6760 to -6296), his feet go 87 px above door 76's arrival point, and when he falls back through door 76 into room 24
he goes on down its shaft.

VERIFIED, this session: `soma-vdoor` PASS, `soma-vdoor-mars-demo` PASS (the MARS bases leave room 21's pit open: the
walk stops short of it). Mutation `SOMA_VDOOR_MUTATE=reset` (`SOMA_MUT_VDOOR_RESET`, a door stops him as before): FAIL, 4
problems: D (4088 before, 296 after), U's rise (352 in room 34), U's height (none), and back in room 24 he stood at
door 50's arrival point and was sent up again (`build/mut-vdoor-reset/`).

Changed with it: `soma-souldoor`'s spear (its offset from him across the hatch): on the frame of the room change he now
also moves by the speed he walked with, so the offset is taken from his place less that move.

### 4.4 Not done

- A slide or a back-dash still ends at a door (the re-seed's crouch-or-stand rule, as before).
- Not walked by the lead's own route: which jumps were hard was not named; the shafts of the Main Deck (rooms 24, 34,
  40) and Sector 1's pit are the cases run.

## 5. The Hippogryph breaks the shinespark blocks struck from below

The lead, 2026-11-19 (`00-lead-directives.md`, efd2172): "Instead have Hippogryph break those shinespark blocks and add
that to the logic"; Black Panther keeps the horizontal ones; the logic is lane P's.

- **Fusion, read** (mf `block.c` `BlockCheckClipdataAction`, `data/block_data.c`; VERIFIED): the speed booster's action
  (CAA_SPEED_BOOST, the damage type SPEEDBOOST) breaks the Speed Booster blocks (behaviours SPEED_BOOST_BLOCK_NO_REFORM
  and _REFORM) and the crumble blocks; it is what Samus's speed booster and shinespark put on the cells she meets, in
  any direction. Black Panther's dash has used it
  since round 1 (`combat.c` `sc_panther_blocks`).
- **Built** (`combat.c` `sc_hippo_blocks`, one call in `soma.c`'s ceiling test): on every frame of the Hippogryph's
  rise (`MV.hippo`), the row his head moves into that frame, at the three columns his ceiling test uses, gets Fusion's
  `ClipdataProcess` with CAA_SPEED_BOOST where the cell holds anything, before the ceiling test: a Speed Booster block
  over him breaks and the rise goes on through it. Nothing runs on a frame without the rise. No RAM, tiles or patch
  sites.
- **The check:** `soma-hippo` part S (and `-mars-demo`): the Main Deck's docking hall, three Speed Booster blocks (clip
  0x58) put in RAM in the row over him; UP+L: the block over him broken, his head past the row (to the hall's own
  ceiling two rows higher). VERIFIED, this session: PASS on both bases (the two blocks over his columns broken, his head
  to 320 against the row's top at 384). Mutation `SOMA_HIPPO_MUTATE=blocks` (`SOMA_MUT_HIPPO_NO_BLOCKS`): FAIL, 2
  problems: the blocks whole, his head stopped at 448 under them (`build/mut-hippo-blocks/`).
- **For lane P (the logic):** the rise from the ground reaches about 220 px (10 px a frame against Aria's gravity), less
  from the air; a block struck from below breaks only where his body's columns pass under it.

## 6. Black Panther flickers as in Aria

The lead, 2026-11-19: "Can you make Panther flicker like it does in Aria?"

- **Aria, measured** (spike `tools/spikes/soma-mode/panther_flicker.py`: New as Soma, Black Panther equipped, the castle
  room of arrival 0x8001, R+LEFT 50 frames; per frame the hardware OAM, his OBJ palette row, the blend registers, the
  player entity and a hash of his frame's 2 KiB of tiles at OBJ 0x390; screenshots looked at, enlarged: `dash-30.png`
  to `dash-35.png`; VERIFIED): nothing but his own two OAM entries, his palette row unchanged, no blending. The flicker
  is the animation itself: Aria's 3 is (frame 43, 2 frames), (40, 1), (43, 2), (41, 1), (43, 2), (42, 1) (read from
  the user's ROM), frame 43 a dark blue figure of him and 40-42 his run in white streaks, and **it loops** while he
  dashes (the entity's entry ran 0, 1, 2, 3, 4, 5, 0 ... and the tiles changed accordingly).
- **The station** (measured the same way): it played 3 once and held frame 42 (soma_gfx.c `step` loops only the stand,
  the walk and the crouch), so after nine frames he ran as one still picture.
- **Built** (`soma_gfx.c` `step`): 3 loops as those do. No RAM, tiles or patch sites.
- **The check:** `soma-panther` part F (and `-mars-demo`): the castle's own run first (New's room 00-00, R+RIGHT: the
  frames' tiles, one frame on six of every nine and three others once each, begun again), then the station's frames
  over part P's dash: the same nine, three times over. VERIFIED, this session: PASS on both bases (the castle
  `abbcbbdbb`, the station 43, 43, 40, 43, 43, 41, 43, 43, 42 round and round). Mutation `SOMA_PANTHER_MUTATE=once`
  (`SOMA_MUT_PANTHER_ONCE`): FAIL, 1 problem: the station's frames stay on 42 after the first nine
  (`build/mut-panther-once/`).
- **Seen on the way, not changed (for the lead or a later piece):** the Giant Bat's hover and flight (Aria's 27 and
  28, six entries each), the Hippogryph's rise (36) and Catoblepas's breath (53) are not in that list either, so on the
  station they play once and hold their last frame; whether Aria loops each was not measured here.

## 7. His slowdown in water

The lead, 2026-11-18: "Soma doesn't seem to slow down in water"; 2026-11-19: "Fix water slowdown". The rule of
2026-11-17 was "sink and move slowly by default (match Aria skula movement)"; `m8-soma-mode.md` 32 built Aria's
movement with Skula as measured there, which walks at 1.5 px a frame under water as on land and only sinks slowly.

- **Measured on the station** (a real water room, not the RAM-poked one of `soma-water`: Sector 4 room 23, arrival 17,
  whose room entry gives water from block row 2 down, read from the user's ROM; VERIFIED, this session): his probes
  report water (struct Water +2 and +3 both 1) and he walked 1536 a frame (1.5 px), as on land. So the rule worked; it
  only slowed his falls, which a walk on the floor never shows.
- **Fusion, read** (mf `samus.c` `SamusUpdatePhysics`; VERIFIED): in water, lava or acid without the Gravity Suit (or
  SA-X's) Samus is "slowed": her gravity is two thirds, her fall's cap 0.375 of it, her ground and mid-air
  accelerations and speed caps halved, no speed boost.
- **Built, a Reading for the lead to confirm** (`soma.c`, the horizontal move): his body in a liquid without Skula (the
  lower probe, as at the last ordinary frame) moves across at half his speed, as Fusion's water halves Samus's; his
  stored speed stays Aria's (so his animations, a slide's or back-dash's run-out and what Fusion's sprites read are
  unchanged), only the move is halved. Aria's sinking stays as built. With Skula, and on the surface with Undine,
  nothing changes. One constant to change if the lead wants another figure (`pv >> 1`).
- **The check:** `soma-water` (and `-mars-demo`): the none session's walk under the poked water is now half the dry walk
  (768 against 1536 a frame) and, new, Sector 4 room 23's real water: the probes report it and his walk there is half
  the dry one. Skula's walk in water is still the dry one. VERIFIED, this session: PASS on both bases. Mutation
  `SOMA_WATER_MUTATE=fast` (`SOMA_MUT_WATER_FAST`, no slowdown across, as before): FAIL, 2 problems (both walks
  1536; `build/mut-water-fast/`). Also run after it, PASS: `soma-fixes-1118` (its no-panther-in-water step),
  `soma-fixes-1119b` to `-1119e`, `soma-hazard` (`-mars-demo`), `soma-buer`, `soma-float`.
- **Not done:** Fusion's other slowings (two-thirds gravity, the lower cap on a fall) are not applied over Aria's own
  sinking; his climb on a ladder in water is not halved (Fusion halves Samus's, `m8-soma-mode.md` 28).

## 8. The lag in Sector 3's room of Novas

The lead, 2026-11-19: "There was a crazy amount of lag in the big room full of Novas prior to the Wide Beam X. I think
it was called by all the Novas" (the cause ASSUMED until measured).

### 8.1 Measured (spike `tools/spikes/soma-mode/nova_lag.py`)

The room is Sector 3 room 17 (its door 49 leads to the Wide Core-X's room 25; `tools/fusion_doors.py`), loaded
through its door 34 as `soma-boss` warps; it holds six Novas (sprite id 61) and four other sprites. Lag is counted as
emulator frames over Fusion's game-loop count (`gFrameCounter16Bit`). The cost of his parts is measured with a test
define, `SOMA_PROF` (VCOUNT at their start and end, in scanlines of 1232 cycles, 228 a frame; IWRAM 0x030067F0-
0x030067FF, the canary range of `soma-bdcancel` and `soma-uppose`, in the spike's and `soma-cost`'s images only).
VERIFIED, these runs (the hero image on the vanilla base, and the playtest image's build on the MARS base, `PLAYTEST=1
BASE=mars`):

| Run | Samus | Soma before | Soma after 8.2 | With the DMA copy too (8.5, off) |
|---|---|---|---|---|
| Standing, 60 frames (vanilla) | 0 lag | 3 lag | 3 lag | 0 lag |
| Walking LEFT 150 frames (MARS playtest) | 0 lag | 6 lag | 0 lag | 0 lag |
| 14 swings of the Knife near the Novas, 308 frames (MARS playtest) | 0 lag (her beam) | 22 lag | 24 lag | 1 lag |
| 14 swings of Claimh Solais, 308 frames (MARS playtest) | | 79 lag | 75 lag | 71 lag |
| His update's mean, standing / walking (scanlines) | Samus's steps about 5 in all | 10.9 / 13.1 | 8.1 / 9.2 | 8.1 / 9.1 |

- **Samus never lags there**; her own steps (SamusUpdate, her velocity and collision steps) take about 5 lines.
- **His update took 10 to 13 lines** (`SOMA_PROF` marks through it: a dozen collision probes through Fusion's
  `ClipdataProcessForSamus`, three liquid probes through `ClipdataCheckCurrentAffectingAtPosition`, about a line
  each group), and on every frame his picture changed the V-blank copied its 2 KiB of tiles from the cartridge with the
  CPU (about 8 lines: Fusion runs the cartridge without prefetch). A burn of N more lines in his update shows the room's
  margin: 10 more lines gave 8 lag frames in 150 walking, 20 gave 41. So the room is heavy (the Novas and their fire),
  and his extra cost tipped it over now and then.
- **A heavy weapon is the "crazy" part:** Claimh Solais's swings lagged a quarter of their frames, its picture's
  drawing taking up to 89-100 lines (the turned parts, `weapons.c`). The integration's merge of the heavy weapon's
  turn from IWRAM (lane W's 68b45fc, `e15c0e2` on `claude/r4-integration-d11520`) lagged 82 of 308 in the same run,
  without this section's savings: that weapon's drawing needs both, and more (for lane W and the integration).

### 8.2 Built (the same results, sooner)

- `soma.c` `soma_clip_kind` (used by `solid` in `soma.c` and `combat.c`): a cell whose collision type is air or solid
  is answered from Fusion's own tables (`gTilemapAndClipPointers` +4, and the tilemap's table at 0x083BF5C0, the literal
  of `ClipdataProcessForSamus`), as `ClipdataConvertToCollision` answers those two types (mf, read); slopes, hatches
  and the rest still go through Fusion.
- `soma.c` `liquid`: a cell with no behaviour is answered from the room's effect and its line, as
  `ClipdataCheckCurrentAffectingAtPosition` answers it (mf, read; its tilemap table at 0x083BE3A0); the global that
  routine also writes is left alone (each reader in Fusion calls the routine first: `ClipdataProcess`, read).
- `soma.c`: Fusion's copy of the body's data at the frame's start a word at a time (the same 0x2C bytes).
- Both tables are at the same addresses with the same bytes on the MARS bases (compared in the images); two symbols
  appended to `symbols.txt`. All of it is undone by one define, `SOMA_MUT_COST_OLD`.

### 8.3 The check: `soma-cost` (and `-mars-demo`)

`tools/emu_checks/soma_cost.py` (about 15 s): the hero image with `SOMA_PROF`, room 17, 60 frames standing and 60
walking; wanted his update's mean within `BUDGET` (9.0 and 10.0 lines; measured 8.1 and 9.1 on both bases); the game
frames are recorded beside it (not judged: 57 of 60 standing on the vanilla base without 8.5). A guard for the per-frame budget: what adds a line to his every frame trips it (raise the figure only
with a measurement). VERIFIED, this session: PASS on both bases. Mutation `SOMA_COST_MUTATE=slow`
(`SOMA_MUT_COST_OLD`, with the DMA copy of 8.5 on at the time): FAIL, 3 problems: 10.88 and 13.12 lines, and 57 game
frames in 60 standing, which the check no longer judges (`build/mut-cost-slow/`).

Also run after it, PASS: `soma-moves-mars-demo`, `soma-ladder` (`-mars-demo`), `soma-ledge`, `soma-walk`,
`soma-walk-ledge`, `soma-hatch-mars-demo`, `soma-knock`, `soma-bat`, `soma-float`, `soma-elevator`, `soma-pads`,
`soma-pictures`, `soma-swing` (`-mars-demo`), `soma-uppose`, `soma-bdcancel`, `soma-buer`, `soma-ghost`, `soma-carried`,
`soma-visitor`, `soma-native`, `soma-life`, `soma-water` (`-mars-demo`), and **`soma-weapon-gfx-mars-demo`, which
fails on this branch's base (58.2's known failure, re-run here at 10d44e6: FAIL) and passes with these savings**.

`soma-life`'s walk into room 21 after the recharge pad (part R) is one frame shorter (117): since section 4 his speed goes
on through the hatch, the 118 frames ended 6 sub-pixels further, over the pit's edge on the MARS bases.

### 8.5 Ready, not on: his tiles by DMA

`soma_gfx.c` `sa_hero_transfer` copies his frame's 2 KiB of tiles from the cartridge with the CPU, about 8 scanlines of
the V-blank on every frame his picture changes. With define `SOMA_DMA_TILES` the same words go by DMA 3 (immediate,
32-bit), as Fusion's `TransferSamusGraphics` moves Samus's: the Knife's swings near the Novas lag 1 frame in 308 instead
of 24, and the vanilla base stops lagging standing (the table's last column; VERIFIED, the spike). **Left off**: with
it, `soma-boss-charge` (lane B's bot reaches the Charge Core-X's eye twice, not three times, before settling in its
corner) and `soma-x-red` (lane P's walker misses its jumps to the Gadora) fail. Bisected to that change, and the same
images with the CPU's copy added back after the DMA (so the same bytes, the old time) pass both: the bots are tuned to
the lag pattern, not broken by wrong data. **For the integration or the lead:** switch it on (one line) and re-tune the
two bots, or leave it. A heavy weapon's lag (Claimh Solais, a quarter of its swing frames) is its picture's drawing in
`weapons.c` (8.1) and needs lane W's work besides.

### 8.4 Not done

- The heavy weapon's drawing (8.1): lane W's code, changed on the integration branch; measure there once merged.
- The Knife's swings still lag about 8 % of their frames near the Novas without 8.5.
- His other parts were not profiled one by one (the souls' step 0.5-0.8 lines with nothing out, his drawing 2-3).

## 9. Attacks from a ladder and a ledge

The lead, 2026-11-18: "Soma can't attack while hanging from a ladder or a ledge, he should be able to, as Samus does";
2026-11-19: "Add ladder and ledge attacking".

- **Samus, read** (mf `samus.c`; VERIFIED read): on a wall ladder her shot turns her away from the wall
  (`SamusHangingOnVerticalLadder`: the direction to the opposite, pose SHOOTING_ON_VERTICAL_LADDER, aim up or down
  with DOWN) and she stays on the ladder; on a ceiling ladder she shoots in her facing (`SamusHangingOnHorizontalLadder`);
  **hanging on a ledge she has no shot** (`SamusHangingOnLedge` tests UP, A and DOWN only). Aria has neither ladders
  nor ledges.
- **Built** (`soma.c` `lad_attack`, before `ladder_frame` while he holds on; `soma_gfx.c` `choose`): B, or UP+B (the
  red soul's throw, or the swing when the throw is refused, as in the air), on a wall ladder, a ceiling ladder or a
  ledge starts his attack in the air's stance where he is: Aria's air swing animation for his weapon, its own box and
  blade (`weapons.c`), or the air throw. On a wall ladder, and **on a ledge (a Reading: Samus has no attack there; he
  turns away from the wall as on a wall ladder)**, he turns away from the wall for it and back to the wall the frame
  after it; on a ceiling ladder he keeps his facing. While the attack state runs he holds still (no climb, no letting
  go), as her shooting poses do; not during a pull-up. The drawing shows the attack's animation to its last frame and
  then his hanging frame. `struct Ladder` +0xA (`lastDir`, otherwise only the ceiling ladder's) keeps the facing to
  turn back to: no new RAM.
- **The checks:** `soma-ladder` part B (and `-mars-demo`): on the wall ladder B with a Hornoad held 24 px out from the
  wall at his chest: the air swing (kind 2) from the press frame, turned away from the wall, still on the ladder at the
  same place, drawn in its animation; the Hornoad hurt; then facing the wall again, and UP climbs; UP+B throws the
  spear (kind 5) away from the wall from the ladder; on the ceiling ladder B swings in his facing, still on it.
  `soma-ledge` step `attack` (the playtest image, Arachnus's room's first ledge): the same on the ledge, hanging on.
  VERIFIED, this session: `soma-ladder`, `soma-ladder-mars-demo`, `soma-ledge` PASS. Mutation `noattack`
  (`SOMA_MUT_LADDER_NO_ATTACK`, B does nothing there as before): `soma-ladder` FAIL, 4 problems (both ladders, the
  throw, the Hornoad untouched; `build/mut-ladder-noattack/`), `soma-ledge` FAIL, 1 (`build/mut-ledge-noattack/`).
- **Not done:** his aim (Samus aims up or down from a wall ladder); a swing's reach against blocks from a ladder was not
  looked at.

## 10. His climbing look on ladders

The lead, 2026-11-19: "Can you make Soma look like he's climbing when he's on ladders (vertical and overhead)".

- **Why it did not** (`m8-soma-mode.md` 28: his borrowed pose, decision 6): he hung in Aria's frame 131 and climbed in
  131 and 143 by turns; the two are one pose (VERIFIED: 60 of their 4096 pixels differ, all in his coat's edge).
- **Frames looked at** (every frame of his sheet drawn from the user's ROM, as `tools/spikes/soma-mode/ladder_frames.py`
  draws them; build/ only): Aria has no climbing frames; the ones with a hand where a climber's hand goes are 131 (an
  arm straight up, a knee raised) and 133 and 134 (Aria's 53, Catoblepas's breath: an arm held out level at his
  chest). **A Reading, for the lead to judge in play:**
  - **wall ladder** (and the pull-up's first frames): 131 (his reach) and 133 (his grip on the rungs before him) by
    turns every 4 moving frames (Samus's ladder frames last 4), so a hand goes up and comes down as he rises; hanging
    still, 131;
  - **ceiling ladder**: 131 (no other frame of his has a hand above him), drawn 2 px higher on every other 4 moving
    frames: the pull of the hand he hangs by; hanging still, 131 at its place;
  - a ledge: 131, as before.
  The frames are three numbers in `soma_gfx.c` (`LAD_FRAME_HANG`, `LAD_FRAME_GRIP`, `ladder_lift`).
- **The check:** `soma-ladder` part K: on the wall the frames while he climbs are {131, 133}, the pull-up's hanging
  part within them; along the ceiling the frame is 131 and his body's OAM entry stands at two heights 2 px apart while he
  moves, one while he hangs still. VERIFIED: PASS on both bases. Mutation `look` (`SOMA_MUT_LADDER_LOOK`, 131 and 143 as
  before): FAIL, 3 problems (`build/mut-ladder-look/`).
- **Looked at:** the attack from the wall ladder (`build/test/soma-ladder/L-wall-attack.png`: the Knife out from the
  ladder over the Hornoad). The climbing frames were judged from the frame sheets, not from a picture of him climbing
  in a room; the lead's eye decides.

## 11. The LEVEL UP sign

The lead, 2026-11-19: "Build level up sign" (in the list answering the overview; `m8-soma-mode.md` 50).

It was built in round 3 (`m8-soma-engine-r3.md` 8: Aria's word and sparkles frame by frame, its song, the world standing
still for its second) and merged with round 3; `m8-soma-mode.md` 50's title still read "measured; not built yet", which
is likely what the overview showed. Nothing rebuilt. **Verified on the build the lead plays:** `soma-levelup` run with
the playtest image's options (the MARS base, `--samus-mode`, both modes' pickups; a throw-away script around the
check, its image under build/): PASS, the same castle-against-station comparison as its own images (VERIFIED, this
session). Section 50's title now says where it was built. If the lead has not seen it in play: a level comes from
station kills' experience (`m8-soma-mode.md` 20), which is slow at the start.

## 12. The suite

**At 8b3c0ef: `make test JOBS=10`: 201 unit tests OK, 254 of 254 emulator checks PASS, none skipped** (VERIFIED,
this session; the four new ones included: `soma-vdoor`, `soma-cost`, each also `-mars-demo`). The run before it, on
386e7d5, had 253 of 254: `soma-water`'s new real-room walk held one still frame (768, 768, 0, 768 ...), which four runs
alone never showed; its judging now passes over one such frame (8b3c0ef; `fast` still FAILS). `soma-weapon-gfx-mars-demo`, 58.2's known failure at this branch's base, PASSES. The earlier run
(with the DMA copy of 8.5 on, 0dcfce3) had `soma-boss-charge`, `soma-x-red` and `soma-life-mars` failing: the first two
are 8.5's, the third section 4's walk (8.4).

New checks: `soma-vdoor`, `soma-vdoor-mars-demo`, `soma-cost`, `soma-cost-mars-demo` (254 emulator checks on this
branch; the integration's count adds its own). Mutation runs each recorded in its section; their output folders are
`build/mut-*` in this worktree (removed with the test images at the end of the round).
