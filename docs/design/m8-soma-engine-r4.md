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
