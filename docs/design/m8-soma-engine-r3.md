# M8 lane E, round 3: the engine pieces of the lead's playtest notes (2026-11-18)

Lane E of round 3 (`m8-orchestration.md` 10): the lead's notes from playing the Soma mode (`00-lead-directives.md`,
2026-11-18) that fall to the engine, one piece a section. Claims are tagged **VERIFIED** (measured or read in this
session, how is said), **INFERRED** (reasoned from verified facts) or **ASSUMED** (not checked). Addresses are vanilla
(Aria USA, Fusion USA) unless labelled. The lane works in the worktree `.claude/worktrees/soma-r3-e`, branch `soma/r3-e`.

Before any change, on this worktree's first checkout (9ae70bf): 187 unit tests OK, 215 emulator checks PASS, no FAIL
(VERIFIED, the suite run three checks at a time with each check's images removed after it, the disk being full; section
1.8).

## 1. The back-dash and the swing (E8)

The lead: "Backdash doesn't cancel a weapon animation like it should. Make sure to check the vanilla Aria behavior for
this one, it's very important." Before this piece the station took no key at all during a ground swing but let the
stored speed slide to rest (stage 4, `soma.c` "the attack state on the ground"), and took nothing but A during a back-dash
(VERIFIED, read in `soma.c` at 9ae70bf). So L did nothing until the swing was over, and B did nothing until the back-dash
was.

### 1.1 In short

| | Aria (measured) | The station before | Now |
|---|---|---|---|
| L during a ground swing, frames P+1 .. P+N-1 (P the press of B, N the attack state's length) | the swing ends that frame, the back-dash begins | nothing | as Aria, frame by frame |
| L on P+N (the attack state's last frame) | nothing (lost) | nothing | nothing |
| L on P+N+1 or later | the ordinary back-dash | the ordinary back-dash | the ordinary back-dash |
| L during a crouched swing, an air swing, a throw (UP+B), or UP+L | nothing | nothing | nothing |
| B and L on the same frame | the swing, carrying the back-dash's first speed, which slides to rest under it | the back-dash only | as Aria |
| B (UP+B) during a back-dash | the swing (the throw) at once, the back-dash's speed sliding to rest under it | nothing | as Aria |
| L during a swing begun in a back-dash | nothing, unless the swing began on the back-dash's last frame | (could not happen) | as Aria |

The cancel is the same for all nine swing classes the castle's placed weapons have (`m8-soma-weapons.md` 8). On the
cancel frame the blade, its box and the gun's flying shot go; the back-dash's sound starts; the back-dash's first move
is 3.75 px, then 3.59375 and on as the ordinary back-dash (46.875 px in all, against the ordinary 43.125).

### 1.2 Aria, measured in the castle

The spike `tools/spikes/soma-mode/bdcancel.py` (the soma-combat lab's image: New as Soma, a hand-over to 03-23, the
back-dash's soul given in his player block, the weapon put in his hands): for every press frame K of L asked for, he is
walked to the same place facing left, B is pressed on frame 0 (held 2 frames) and L on frame K; per frame his state,
flags, animation, place and speed, the weapon entity and its attack box (as `soma-swing` reads it), the weapon's OAM
entries and Aria's music players. Outputs `build/soma-combat/bdc-<tag>/bdc.json`. All VERIFIED, these runs:

**Ground swings, L on every frame K from 0 to N+2** (runs `ss-a`, `ss-b`, `whip`, `myst`, `bamboo`, `hammer-a`,
`hammer-b`, `rapier`, `lance`, `cestus`, `gun`; 279 trials with L, and one plain swing of each weapon):

| Weapon (Aria index) | Class, +0x16 | N (state 1 on frames 0 .. N-1) | L cancels on | L lost on | Ordinary back-dash from |
|---|---|---|---|---|---|
| Short Sword (3) | 0, 1 | 27 | 1 .. 26 | 27 | 28 |
| Whip Sword (5) | 0, 0 | 37 | 1 .. 36 | 37 | 38 |
| Mystletain (10) | 0, 2 | 21 | 1 .. 20 | 21 | 22 |
| Bamboo Sword (27) | 1, 2 | 31 | 1 .. 30 | 31 | 32 |
| Hammer (34) | 1, 0 | 44 | 1 .. 43 | 44 | 45 |
| Rapier (40) | 2, 1 | 24 | 1 .. 23 | 24 | 25 |
| Lance (45) | 2, 0 | 33 | 1 .. 32 | 33 | 34 |
| Cestus (50) | 3 | 17 | 1 .. 16 | 17 | 18 |
| Handgun (55) | 4 | 17 | 1 .. 16 | 17 | 18 |

The heavy weapons' entity is gone long before the attack state ends (Bamboo Sword's after frame 19, the Hammer's after
24): L still cancels the rest of the state. In every one of the 242 trials that cancelled (checked by a script over the
runs' frames): on the cancel frame K the player's state is 0 (state 1 on frames 0 .. K-1), the back-dash's animation 21
starts (entry 0, tick 1), the weapon entity is already deleted, so there is no attack box on frame K; the weapon's OAM
entries show on frame K exactly when its entity still existed on K-1 (Aria's OAM shows the frame before) and are gone
from K+1; his speed is 3.75 px a frame away from his facing; he moves 3.75 on K+1, 3.59375 on K+2, then 0.15625 less a
frame, 46.875 px by K+24; animation 21 lasts K .. K+26.

**Crouched** (`ss-crouch`, K 0..31), **in the air** (`ss-air`, Short Sword, K 0..22): no cancel on any frame. **A Whip
Sword swing begun in the air** (`whip-air`, K 0..40): no cancel while in the air (K 0..27); it lands on frame 28 and goes
on as a ground swing (`m8-soma-weapons.md` 14), and L cancels it on 28 .. 39. **The throw** (`throw`, UP+B, the Winged
Skeleton's spear): no cancel during it (the throws that the MP allowed: K 0..6, 9, 13, 17, 21); the presses whose throw
was refused swung the sword instead (m8 45), and those swings were cancelled like any other. **UP+L** during a swing
(`upl`, K 2..8): nothing.

**B and L on the same frame** (K 0 of every run above, from a stand): no cancel and no back-dash animation; the swing
runs its whole length, but his speed on frame 0 is the back-dash's 3.59375 px, sliding to rest by 0.25 a frame under the
swing (27.656 px in all, Short Sword). The back-dash's sound and the swing's both start on frame 0.

**B during a back-dash** (`dash`, L on frame 0, B on frame K, K 0..32): the swing starts on frame K whatever K is, its
animation replacing the back-dash's at once; his speed on K is the back-dash's of that frame (already 0.15625 less), and
from K+1 it slides to rest by 0.25 a frame (the attack state's slide). **UP+B during a back-dash** (`dashup`, K 1..8):
the throw (state 2, animation 22) starts on frame K with the same slide.

**L during a swing begun in a back-dash** (`bdl`: B and L on frame 0, L again on K 2..12; `dbl3`: B on frame 3 of a
back-dash, L on K 5..30; `dbl25`: B on frame 25, L on 27..40): never cancelled. **`dbl26`** (B on frame 26 of the
back-dash, its last, L on 28..40): cancelled on every frame. So Aria keeps something from the back-dash into a swing begun
during it, and that something is gone on the back-dash's frame 26 (the code, 1.3: the player's flag 0x10000000).

**Sound** (`snd-ground`, `snd-dash`; Aria's music players 2-6 read per frame, ids through the image's song table): the
back-dash's song 169 starts on player 4 on the cancel frame; the swing's own sound (201, the Short Sword) goes on through
the cancel. With B and L together both start on frame 0.

**Afterimages** (an OAM dump, `build/soma-combat/bdc-oam/`: his body is a pair of 64 x 32 entries on tiles 0x090/0x098;
an afterimage is another such pair): after a cancel they appear as after an ordinary back-dash; through a swing begun in
a back-dash they go on (one or two copies until the swing's end) and are gone after it.

### 1.3 Aria's code (cvaos, read)

The player's update `sub_0801B0D8` moves him by his speed first (`+0x40 += +0x48 + +0x2C`) and then runs his state's
handler from the jump table at 0x0801BA50 (VERIFIED, read). State 0 (0x0801BA98) is the ordinary ground state, state 1
(0x0801C410) the attack state (a swing; measured: the air swing is state 1 too, with flag 0x2 set), state 2 the throw
(measured). In state 1 (VERIFIED, read, 0x0801C410-0x0801C6CC):

- without flag 0x2 the stored speed slides to rest by 0x4000 (0.25 px) a frame (stage 4's rule);
- the landing that goes on (0x0801C4D4, lane W's section 14);
- if the animation has ended (flag 0x200000), the recovery animation and state 0, and nothing else this frame (so L on
  P+N is lost: measured);
- otherwise (0x0801C618) L newly pressed (the key map at gEwramData + 0x1339C against the new presses at +0x1E), UP not
  held (+0x1C & 0x40), the back-dash's ability soul (`sub_08032AB8(0)`), and none of the flags 0x10008402: then
  animation 0x15 (21), flag 0x10000000 set, +0x0D cleared, speed -0x3C000 or 0x3C000 by his facing (+0x58 bit 0x40),
  the two afterimage entities (`sub_080458E4`), song 0xA9 (169), flags 0x200060 cleared, state 0. Nothing slows the
  speed on that frame (state 0's back-dash start at 0x0801BB9A does the same and then its own back-dash code takes
  0x2800 off at once, which is why the ordinary back-dash's first speed is 3.59375).

The weapon entity (`sub_080221CC`, classes 0, 2, 3; the others alike, INFERRED) deletes itself on its next update once
the player's flag 0x20 is clear, and the cancel clears it: hence no box on the cancel frame (VERIFIED by the box table
read per frame). Of the mask 0x10008402: 0x2 is set in the air (measured, the air swing's flags 00000062), 0x400 when
crouched (the handler picks the crouched recovery by it, read; the crouched swing is not cancelled, measured), 0x10000000
is the back-dash's flag (set at its start, read; measured set through a back-dash's frames 0..25 and through a swing
begun in them, cleared on frame 26 or at that swing's end); 0x8000 was not identified (no measured case set it).

### 1.4 Built (`soma.c`, `combat.c`)

- `combat.c` `sc_bd_cancel()`: the attack state takes L when it is a ground swing (kind 1: not the air swing 2, the
  crouched 3, the throws 4 and 5) on its frames P+1 .. P+N-1 (clock 2 .. N), and ends it. `sc_attacking()`: the attack
  state proper is running (clock 1 .. N).
- `soma.c` `bd_wanted()`: Aria's test (L newly pressed, UP not held, ability 0, Aria's flag clear). `bd_begin(v, next)`:
  a back-dash begins (27 frames, the flag, afterimages, sound). `bd_cancel()`: in the ground-lock branch, L ends the swing
  through `sc_bd_cancel`, clears the swing clock (so `swing_step` has no box and `sw_draw` no blade from that frame) and
  begins a back-dash at 3.75 px (`BD_V_CANCEL` 3840), next 3.59375.
- In the back-dash's own branch, B (UP+B) starts the swing (the throw, or the swing when the throw is refused, as m8 45)
  through `bd_attack()`, keeping the speed of the frame; Aria's flag stays unless the back-dash is ending
  (`S.moveT > 2`: on its frame k `S.moveT` is 28 - k before the count, so frame 26 clears it, measured in Aria).
- In the ordinary branch, B pressed with L: the back-dash's start is kept for its speed and flag, the swing begins
  (`S.move` back to 0).
- Aria's flag (`struct Bdc` +0) is cleared at the back-dash's end, a jump out of it, a hit, a freeze, a room load, a
  hand-over, and at the end of the swing begun with it (with the afterimages, `MV.trail` 1).
- The ordinary back-dash now uses `bd_wanted` too: **UP+L on the ground without the Hippogryph is no longer a
  back-dash**, as in Aria's state 0 (read at 0x0801BBA8; with the Hippogryph UP+L was and is the Hippogryph). Not driven
  by the check from a stand (`up-l-6` drives it during a swing).

Nothing was needed in `soma_gfx.c`: the back-dash's animation is chosen from `S.move` 3 before the attack state, the
swing's from the attack clock, the afterimages from `MV.trail` (VERIFIED by the check: the animation equal frame by
frame).

### 1.5 The check: `soma-bdcancel` (and `-mars-demo`)

`tools/emu_checks/soma_bdcancel.py`, the image of `soma-swing` (front end, hero question, both hero units, hero-probe).
The castle (03-23, Aria's own Soma with the back-dash's soul given) and the station (Sector 1's tube room; the save room
for the air trial, the tube's ceiling being too low for a jump, as `soma-swing` found) run the same 17 key scripts
facing left; per frame from the press: his animation, whether the attack state runs, the weapon's box relative to him,
whether the weapon is drawn (its OAM entries), his travel from the press frame, the frames the back-dash's song 169
starts (Aria's players; the station's `sound.c` count and last id, and its groups' headers for two songs on one frame).
Every frame must be equal in the two worlds (in the air: up to either world's landing, and neither moves sideways);
the castle must show the back-dash's animation from the frames measured in 1.2 and throw or swing where the trial says,
so that the reference is what the check was written for. Trials: `same-frame`; `cancel-1`, `cancel-6`, `cancel-26`
(Short Sword), `lost-27`, `after-28`; `hammer-30`, `lance-12`, `gun-5`; `crouch-6`, `air-6`, `throw-8`, `up-l-6`;
`out-3`, `out-flag-6`, `out-end-26`, `out-throw-3`. A canary over 0x030067C8-0x030067FF must stay intact.

VERIFIED, this session: `soma-bdcancel` PASS (about 20 s), `soma-bdcancel-mars-demo` PASS (about 20 s). Mutations
(`SOMA_BDC_MUTATE`, a build define of the unit; each run with its own `--out`):

| Mutation | What it breaks | Result |
|---|---|---|
| `none` (`SOMA_MUT_BDC_NONE`) | the station as before: L ignored during a swing, B during a back-dash, B with L a back-dash only | FAIL, 25 problems (`build/mut-bdc-none/`) |
| `speed` (`SOMA_MUT_BDC_SPEED`) | the cancel's back-dash at the ordinary first speed, 3.59375 | FAIL, 7 problems: every cancel's travel from its next frame (`build/mut-bdc-speed/`) |
| `flag` (`SOMA_MUT_BDC_FLAG`) | no back-dash flag | FAIL, 3 problems: `out-flag-6` cancelled on frame 6 (`build/mut-bdc-flag/`) |

Also run after the change, each PASS: `soma-moves-mars-demo`, `soma-combat`, `soma-swing`, `soma-faults`, `soma-hippo`,
`soma-sounds`, `soma-mode`, `soma-knock`, `soma-carried`. The whole suite: 1.8.

### 1.6 Resources

- IWRAM 0x030067C0-0x030067C3, `struct Bdc` (+0 Aria's back-dash flag, +1 cancels, +2 swings and throws begun out of a
  back-dash, +3 the attack clock at the last cancel), in lane E's round-3 reserve 0x030067C0-0x030067FF
  (`m8-orchestration.md` 9). 0x030067C4-0x030067FF still free; `soma-bdcancel` keeps a canary on 0x030067C8-0x030067FF
  through 17 trials of both worlds (intact, VERIFIED). Searched first: nothing in `src/` or `tools/emu_checks/` named the
  range.
- No OBJ tiles, palette rows, patch sites or symbols.

### 1.7 Not done, and known differences

- **The landing frame.** Aria cancels a swing that lands and goes on from its landing frame (`whip-air`: 28). The
  station lands a frame earlier from the same speeds (m3-heroes, known) and takes L from the frame after its landing,
  which is Aria's landing frame; not driven by the check (its air trial is a Short Sword, which does not go on).
  INFERRED from the two facts.
- **L on a back-dash's frame 26** (Aria's flag already clear, the station's back-dash still running until frame 27):
  not measured in Aria; the station ignores L there, as before.
- The afterimages through a swing begun in a back-dash are drawn by the station's fitted rule (`m3-heroes.md` 5), not
  compared with Aria's by the check (looked at in Aria's OAM only).
- Aria's flag 0x8000 (in the cancel's mask) was not identified.

### 1.8 The suite

The laptop's disk was full when this lane started (the first `make test` failed with no space left; the main checkout's
`build/` holds about 205 GB, the older worktrees' about 85 GB; none of it touched by this lane). The suite was therefore
run as `make test`'s parts with three checks at a time and each check's images removed once it had run (the runner and
the checks unchanged). Before the change: 187 unit tests OK, 215 emulator checks PASS. With it (VERIFIED, this session,
the tree as committed): 187 unit tests OK, 217 emulator checks PASS (the two new ones), no FAIL, no SKIP.

## 2. His souls at a door (E9, first half)

The lead: "Slime persists in the same place after a door transition". Before this piece the station did nothing to a
thrown soul at a door: `combat.c`'s table of thrown souls was neither cleared nor moved when Fusion loaded the next room,
so a Slime went on bouncing at the same room coordinates in the new room, and through the door's fade every soul was
drawn at its old place against the new room's scroll (VERIFIED: the check below with the old behaviour put back, its
mutation `none`: a Slime in room 21 for the 30 frames looked at, its picture on every frame of the fade, Mandragora alive
in room 21, the spear left at its old room coordinates, 182 px across and 480 px up from its place relative to him).

### 2.1 In short

| | Aria (measured) | The station before | Now |
|---|---|---|---|
| A soul's picture while the room changes | none from the transition's second frame | drawn at its old place | none |
| The Slime, Mandragora | gone at their first update in the new room | go on at the old coordinates | end at the first step in the new room |
| The Slime's trail, Buer's flames, the damage numbers | gone at the transition's start | go on | end at the first step in the new room |
| The Winged Skeleton's spear | goes on, its offset from him kept | goes on at the old coordinates | goes on, its offset from him kept |
| Buer's wheels, the Giant Ghost | go on around him | go on around him (drawn at the old place through the fade) | go on around him |

### 2.2 Aria, measured in the castle

The spike `tools/spikes/soma-mode/soul_door.py` (`MODE=door`; the soma-combat lab's image: New as Soma, a hand-over to
the Dance Hall's transition room 03-23, arrival 0x8001, whose left door 0 to 03-13 is an ordinary Aria door in that
image's links): the soul given and equipped in his player block, MP 400, a walk LEFT to near the door, the soul thrown or
switched on, LEFT through the door; per frame the room pointer, Aria's sub-mode (EwramData +0x64), his place, MP and
every entity slot in use (update pointer, place, +0x59). `POKEREL=20` holds a thrown soul 20 px ahead of him (its x
written while he walks), so that it meets the door with him. Outputs `build/soma-combat/souldoor-<tag>/`. All VERIFIED,
these runs (`door-slime` thrown away from the door; `slime-ahead` thrown at it; `slime-held`, `spear-held`,
`mandragora-held`; `buer`; `ghost`):

- **The transition.** Aria's sub-mode goes from 1 to 3 on the frame he passes x 0; on its third frame the screen place
  of the player and of every entity it keeps jumps by the same +240 px (the player -0.2 to 239.8, the held Slime -22 to
  218, the spear -19 to 221: each kept entity's offset from him exactly kept); the room pointer changes 9 frames later;
  the entities' first update in 03-13 (he moves again) comes 12 frames after the jump, one frame before the sub-mode is
  1 again (the same in all four castle trials of the check, 2.4).
- **Effects** (entity slots 0x49 on): the Slime's trail (slot 73) and Buer's flames (slots 73-76) are gone on the
  transition's second frame. The damage numbers are made in the same range (`sub_08042B8C`: `EntityCreateInRange(0x49,
  0xCF)`, read), so they go the same way (INFERRED: no enemy in 03-23 to make one).
- **Drawn or not.** Every soul entity's +0x59 bit 2 is set while it is drawn and clear from the transition's second frame
  (the Slime 0x7 to 0x3, the spear's 0x16 to 0x12, Mandragora 0x7 to 0x3, Buer's wheels 0x7 to 0x3, the Giant Ghost 0x87
  to 0x83), and set again at the first update in the new room for those that go on.
- **The Slime and Mandragora** are deleted at their first update in 03-13 (both runs, held or not). `SkillSlimeUse` ends
  with the reason (cvaos asm `code_080211F0.s` 0x0802D174, read): the Slime is deleted when `sub_0806D128(e, 6)` says it
  is outside the screen by more than table 0x08118D08's entry 6 (64 px each way, the table read from the image) or when
  its +0x59 bit 2 is clear, that is when it was not drawn. So no Slime ever reaches a new room. Mandragora's entity goes
  the same way (measured; its code not read).
- **The spear** (two entities, slots 2 and 3) goes on in 03-13, shifted with him, drawn again from its first update.
  **Buer** (its entity and both wheels) and **the Giant Ghost** go on around him; Buer's MP upkeep pauses through the
  transition (MP 396 throughout) and goes on after.
- Found on the way (`slime-ahead`): a Slime thrown at the door was deleted when its screen x passed -64 (alive at -63),
  while he was still in 03-23: Aria's Slime ends 64 px off the screen, the station's at the room's edge (section 23 of
  `m8-soma-mode.md`, "gone when it leaves the room"). Not changed here (2.6).

### 2.3 Built (`combat.c`, one call in `soma.c`)

- `struct Door` (IWRAM 0x030067C4-0x030067C7): the area and room Fusion last placed him in (Fusion's `gCurrentArea`,
  `gCurrentRoom`, 0x0300002C and 0x0300002D, the same bytes on MARS: `pickups.c`), two counters.
- `soma.c`'s re-seed (the branch of `soma_update` that runs when Fusion has moved Samus: a room load, a door, an
  elevator, a sprite he stands on) now calls `sc_room_moved(ox, oy)` with his place before. When the room is another,
  `souls_room_change(dx, dy)`: the Slime and Mandragora end (and the Slime's trail with them), a spear in flight or
  stopped is moved by his own move (so its offset from him is kept, as Aria's shift keeps it) and its hit mask is
  cleared (the new room's sprites are new, as Aria's enemies are), the flames and the damage numbers end, the blue souls'
  wait per sprite slot is cleared. Buer's wheels need nothing: they are placed from his position every step.
- `souls_hidden()`: while Fusion is out of play (`gSubGameMode1` not 2: a door's fade-out 3, the load 0, the fade-in 1),
  `sc_draw` (the thrown souls, Buer's wheels and flames, the numbers) and `sc_draw_front` (the Giant Ghost, Flying
  Armor) draw nothing.
- Nothing new runs on an ordinary frame but that one test of the sub-mode. **A first version** tested the room on every
  frame in `sc_souls_step` and `sc_draw` and kept his place there; with it `soma-weapon-gfx-mars-demo` failed (Claimh
  Solais crouched: 4 frames' pictures differ). Measured (the check's station frames with Fusion's frame counter added,
  this version against HEAD's `combat.c`, the same keys): one lag frame (the counter did not advance on the swing's 10th
  frame) with the first version and none with HEAD's. So lane W's heaviest swing on the MARS base runs within a few
  cycles of Fusion's frame (VERIFIED; for lane W and the integration: anything added to every frame can tip it).
  His place before a room change also needed the re-seed's own value: the step's place was a frame old on the frame he
  meets the door's edge (VERIFIED: with it the spear came out 1.5 px off, his last frame's walk).
- Mutation `SOMA_MUT_SOULS_DOOR` (the check's breakage): no room change rule and no hiding, as before.

Fusion's door on the station (VERIFIED by the check's frames, the save room's left hatch into room 21): 39 frames of
fade-out (sub-mode 3), the room byte changes on the 40th, 4 or 5 frames of load (0), 57 of fade-in (1); his update
already runs during the load or the fade-in (`struct Door` held room 21 from the 43rd frame), so the rule is applied
before the new room is shown. Hardware OAM still holds the souls' entries on the fade's first two frames (the drawing of
a frame reaches OAM later) and none from the third, which is Aria's second-frame rule within the display's own lag.

### 2.4 The check: `soma-souldoor` (and `-mars-demo`)

`tools/emu_checks/soma_souldoor.py`, the image of `soma-bdcancel` (front end, hero question, both hero units,
hero-probe). One tracer session: four trials in the castle (03-23's left door) and the same four on the station (Sector
1's save room 19, its left hatch shot open with his swing, LEFT into room 21); the castle is held to the measurement of
2.2, the station to the rule:

- `slime`: castle, the Slime alive on the last frame of play in 03-23, its trail gone from the transition's second frame,
  the Slime not drawn from then, gone on the first frame of play in 03-13. Station (thrown away from the hatch, so that
  it bounces about the save room behind him): out on the last frame of play in room 19; no OBJ tile 0x80-0xBF (the
  souls' and the numbers') in OAM from the fade's third frame to the end; no Slime and no trail in room 21.
- `spear` (held 20 px ahead on the floor, stopped): castle, its entities go on with their offsets kept; station, out on
  both sides and its offset from him, to the 1/1024 px, the same on the last frame of play in room 19 and the first
  frame after the room change (`struct Door` holding room 21).
- `mandragora`: gone in the new room, in both worlds.
- `buer`: castle, Buer and both wheels go on, no flame does; station, Buer still out in room 21 and its wheels drawn on
  at least 20 of the 30 frames after, no number (one kept alive by writing it while he walks to the hatch) and no flame
  but the wheels' new ones (within 48 px of him) on the first frame after the room change.

VERIFIED, this session: `soma-souldoor` PASS (about 11 s), `soma-souldoor-mars-demo` PASS. Mutation (`SOMA_SOULDOOR_MUTATE`,
a build define of the unit, its own `--out`):

| Mutation | What it breaks | Result |
|---|---|---|
| `none` (`SOMA_MUT_SOULS_DOOR`) | the station as before | FAIL, 8 problems: every trial's souls drawn through the fade; the Slime in room 21; the spear's offset; Mandragora alive in room 21; the save room's flames and the number in room 21 (`build/mut-souldoor-none/`) |

### 2.5 Resources

- IWRAM 0x030067C4-0x030067C7, `struct Door` (+0 area, +1 room, +2 room changes seen, +3 souls ended by one), in lane
  E's round-3 reserve. Searched first: nothing in `src/` or `tools/emu_checks/` named the range (`soma-bdcancel`'s
  canary starts at 0x030067C8).
- No OBJ tiles, palette rows, patch sites or symbols.

### 2.6 Not done, and known differences

- **The Slime's end off the screen** (2.2): Aria's ends 64 px outside the screen, the station's at the room's edge. In a
  room wider than the screen a station Slime bounces on out of sight for its 256 frames. A small change in `slime_step`
  (the screen from `gBg1XPosition`), left for the next piece so that this one stays the lead's note.
- **A pause.** Fusion's pause fades through sub-mode 3 as a door does, so the souls are not drawn during the pause's fades
  either; Aria's pause was not measured (its Slime may also end there, by the drawn flag).
- **Bat and Flying Armor** are his body or drawn from it; not measured at a door (the armour's picture is hidden through
  the fade with the ghost's, INFERRED the same as Aria's ghost).
- The damage numbers' end at a door is INFERRED from their slot range (2.2), not measured.

### 2.7 The suite

Run as in 1.8 (the disk still nearly full: about 3 GB free). With this piece (VERIFIED, this session, the tree as
committed): 187 unit tests OK, 219 emulator checks PASS (the two new ones), no FAIL, no SKIP. The first version's run
(2.3) had 218 PASS and `soma-weapon-gfx-mars-demo` FAIL; that check was then run alone four times, twice with the first
version (FAIL both) and twice with HEAD's `combat.c` (PASS both), before the change that made the room test run only at
Fusion's re-seed.

## 3. The Slime hitting again (E9, second half)

The lead: "Slime only seems to deal damage once, it should be able to hit again on a ricochet". Before this piece a Slime
met each sprite once a throw (`combat.c` `spear_hits`: one bit per sprite slot per thrown soul, `m8-soma-mode.md` 23's
"ASSUMED: Aria's rule on a hit was not measured"); a ricochet back through the same enemy did nothing (VERIFIED: the
check below with the old rule, mutation `once`: one hit in 130 frames held on a Hornoad, one in the ricochet trial).

### 3.1 Aria, read (cvaos asm `code_08040A38.s`, `code_080211F0.s`, `src/code_080009A0.c`)

- Every entity that hits or is hit has a part at +0x70: +0x70 its attack kind, +0x72 flags (bit 2: it never receives a
  hit, bit 1: it never gives one), +0x74..+0x76 a list of three attack kinds that have hit it, +0x78..+0x7A their waits,
  +0x7C and +0x80 what to call when it gives or takes a hit. `SkillSlimeUse` sets the Slime's with `sub_0804277C(e, 5, 0,
  0)` (kind 5, the red souls' kind in Aria's damage table `sub_08021530`; no calls) and flags 5 (it gives, never takes).
- `sub_08042088` (a pair of entities): A takes a hit from B when A may take and B may give, B's kind is not in A's list
  and the list has room, and their boxes meet (`sub_08041864`). `sub_08041864` then writes B's kind into A's list with a
  wait of the per-kind byte at EwramData +0x1307C (kind 3), +0x1307D (kind 5), +0x1307E (6), +0x1307F (9), or the
  table 0x080E33F0 for the others, plus one.
- `sub_08000B64` runs every entity's update and right after it `sub_080426B0`, which counts its list's waits down and
  takes a kind out of the list when its wait reaches 0.
- `SkillSlimeUse` sets +0x1307D to 15 when the Slime is thrown (`sub_08042A54(1, 0xF)`, 0x0802D08A). Other calls of
  `sub_08042A54(1, n)` in that file set it to figures from 4 to 60 (read; which soul each belongs to was not traced): the
  last red soul thrown decides.
- So the wait belongs to the enemy and to the kind, not to the Slime: a Slime may hit the same enemy again 16 frames
  after its last hit, whatever it did in between; a bounce (`sub_0802CE20`, which turns its angle and plays its sound)
  changes nothing of it; two Slimes out share it.

### 3.2 Aria, measured in the castle

The spike `tools/spikes/soma-mode/soul_door.py` `MODE=hit` (the lab's image, a room request to 00-03, the Slime given and
equipped, MP 400, the nearest zombie on the screen faced, UP+B; per frame the zombie's HP, its list and waits, the
Slime's place, the damage numbers made, EwramData +0x1307D). VERIFIED, two runs:

- `POKE=1` (the Slime's place written onto the zombie every frame and the zombie's HP held at 999): hits on frames 2, 18,
  34, ... 146, every 16 frames, 60 each, as long as it was held (10 hits); on each hit frame the zombie's list held kind
  5 with wait 15 (inserted at 16 and counted once after its update), down to 1, then empty on the frame before the next
  hit; +0x1307D was 15 throughout.
- `POKE=hp` (the Slime free, the zombie's HP held): one hit as it passed (frame 19), its kind out of the list again on
  frame 34 while the Slime was long past; the Slime went on and ended more than 64 px off the screen (2.6).

### 3.3 Built (`combat.c`)

- A wait per sprite slot for the red souls (`RW`, IWRAM 0x030067C8-0x030067DF), as Aria's enemies keep one per kind:
  the Slime's hit sets it to `SL_REHIT` (16: Aria's 15 + 1) and no Slime meets that sprite again until it has run out.
  It is counted down at the start of the souls' step, before anything meets anything, so a hit on frame f allows the next
  on frame f + 16, as in Aria (VERIFIED by the check). The count runs only while a wait does (`RW_LEFT`, 0x030067E0): an
  ordinary frame costs one test (section 2.3's finding about lane W's heaviest swing).
- `attack_box` takes the wait array (`CD` for the blue souls, as before; `RW` for the Slime) besides the per-throw mask.
- **The flash.** Since stage 4 his attacks have skipped a sprite while its hit flash runs (Fusion's
  `invincibilityStunFlashTimer`, which `ProjecileDealDamage` sets to 5, 9 or 17 frames by the damage, read). Fusion's own
  projectiles do not (`ProjectileCheckHittingSprite` skips only the power-bomb stun, bit 7, read), and with it the Slime
  hit every 17 frames on the station against Aria's 16 (VERIFIED: the mutation `flash`). The Slime now ignores a flash of
  17 frames or less; the power-bomb stun and longer windows (lane B's boss windows of 41 frames, `boss.c`) still hold it
  back. Every other attack is as before.
- A room change clears the waits (section 2: the new room's sprites are new).
- Not changed: the spear and Mandragora meet a sprite once a throw; Zazabi's own rule (`boss_attack`, lane B) still
  takes the Slime once a throw.

### 3.4 The check: `soma-slimehits` (and `-mars-demo`)

`tools/emu_checks/soma_slimehits.py`, the image of `soma-slime` (front end, hero question, both hero units, hero-probe),
one tracer session:

- **A, the castle (the reference):** as the spike's `POKE=1` run, 130 frames: at least 6 hits, every one 16 frames after
  the one before, or the check fails (the reference must be what the check was written for).
- **H, the station, held:** Sector 1's tube room, a Hornoad made beside him and held (place, health 999, its touch kept
  off him), the Slime thrown and its place written onto the Hornoad's middle every frame: as many hits as the castle's
  in the same span from the first, at the castle's gaps.
- **R, the station, a ricochet, nothing written to the Slime:** a wall of solid blocks (clip value 0x10, mf
  `CLIPDATA_SOLID`) put in the tube's clipdata in RAM 7 blocks ahead of him, so that the far hatch (which a Slime opens,
  changing the room for the next throw) is not reached; the flight recorded once with no sprite near (R0, the unit's frame
  counter set before the throw so that its random angle repeats); two of its places at least 20 frames apart within 5 px
  of each other with the Slime 30 px or more away between (it turned back at the wall); the same throw again (R1, the
  same flight, checked) with the Hornoad's middle held between those places: a hit on each pass, none under 16 frames
  apart.

VERIFIED, this session: `soma-slimehits` PASS (castle gaps 16 x 8; H hits on frames 1, 17, ... 129, gaps 16 x 8; R1 hits
on frames 6 and 52, the passes of frames 11 and 57, then 132 and 184 after more bounces), `soma-slimehits-mars-demo`
PASS. Mutations (`SOMA_SLIMEHITS_MUTATE`, a build define of the unit, each with its own `--out`):

| Mutation | What it breaks | Result |
|---|---|---|
| `once` (`SC_MUT_SLIME_ONCE`) | one hit a sprite a throw, as before | FAIL, 2 problems: H one hit; R one hit, on the first pass only (`build/mut-slimehits-once/`) |
| `flash` (`SC_MUT_SLIME_FLASH`) | the hit flash holds the Slime back as it holds his other attacks | FAIL, 1 problem: H hits every 17 frames (`build/mut-slimehits-flash/`) |

### 3.5 Resources

- IWRAM 0x030067C8-0x030067DF (`RW`, a byte per sprite slot), 0x030067E0 (`RW_LEFT`), 0x030067E1 (`RW_HITS`, the Slime's
  hits, diagnostic), in lane E's round-3 reserve; 0x030067E2-0x030067E3 free. `soma-bdcancel`'s canary now covers
  0x030067E4-0x030067FF.
- No OBJ tiles, palette rows, patch sites or symbols.

### 3.6 Not done, and known differences

- The spear's and Mandragora's waits were not measured (their use routines are among the other calls of 3.1, not
  traced), and both keep one hit a sprite a throw. Aria's list is one per enemy for all red souls; the station's `RW`
  serves the Slime only (one red soul is equipped at a time, so a spear and a Slime are not out together).
- Aria's list holds three kinds; a fourth kind cannot hit until one leaves. Not modelled (the station's waits are per
  kind of soul and never full).
- Zazabi (`boss_attack`, lane B) takes a Slime once a throw.
- The Slime's end 64 px off the screen (2.6) shortens its ricochets in Aria; the station's Slime bounces on unseen.

### 3.7 The suite

Run as in 1.8. With this piece (VERIFIED, this session, the tree as committed): 187 unit tests OK, 221 emulator checks
PASS (the two new ones; `soma-bdcancel` with its canary moved), no FAIL, no SKIP.

## 4. Red souls' strength: the spear is one missile (E10)

The lead: "The red soul strength balancing is way too low. Make winged skeleton the strength of a single regular missile
and scale the other red soul strength from there." Before this piece (VERIFIED, read in `combat.c` at a38d5f6, and
measured by the new check with the old rule, mutation `old`) a red soul's hit took Aria's figure for it (`m8-soma-mode.md`
47: the red-soul rule, / 16) divided by the unit's scale, K 10 for an ordinary sprite and `BOSS_DMG_OUT_K` 2 for a boss's:
a new Soma's spear 1.9 a hit (1 from Sector 1 room 21's Zebesian), the Slime 6.1, Mandragora 17.5, where Samus's
normal missile takes 10. Against bosses the spear was already 9.5 (lane B's and E7's reason for K 2).

### 4.1 In short

| A new Soma (STR 10, INT 11), one hit | Aria's figure (sixteenths; / 16) | The station before | Now (measured from the ground Zebesian) |
|---|---|---|---|
| Samus's normal missile | | 10 | 10 (measured, both bases) |
| Winged Skeleton's spear (multiplier 45) | 317; 19 | 1.9 (1 measured) | **10.0** (10) |
| Slime (140) | 982; 61 | 6.1 (7, 6, 6, 6) | **31.0** (30, 31, 31, 31, every 16 frames) |
| Mandragora (400) | 2802; 175 | 17.5 (17) | **88.4** (88) |
| The same against a boss's sprite | | spear 9.5, Slime 30.5, Mandragora 87.5 (K 2) | the same figures to the boss scale's half: spear 10 (measured on the Charge Core-X's eye), Slime 30.5, Mandragora 88 |

So a red soul now takes what its share of Samus's missile is: Aria's own figure for the soul over Aria's figure for a
new Soma's spear, times the missile's 10, from every sprite weak to it, bosses' included. It grows with his STR and INT
as Aria's does (at STR 20, INT 41: the spear 11.7, Mandragora 101.3).

### 4.2 Fusion, read and measured

- **Read** (VERIFIED, `ref/mf`): `ProjectileNormalMissileHitSprite` (`src/projectile.c`) gives a sprite that is neither
  solid for projectiles nor immune and whose weakness has `WEAKNESS_MISSILES` the hit `ProjecileDealDamage(slot, 10)`
  (`NORMAL_MISSILE_DAMAGE` 10, `include/constants/projectile.h`); `ProjecileDealDamage` takes the figure from its health
  with no modifier. The projectile loop calls it for every sprite whose pose is below `SPRITE_POSE_TURNING_INTO_X`. Of
  the decompiled sprites only Zazabi has a missile rule of its own (`zazabi.c`, `ZAZABI_DAMAGE_RECEIVED` 10; no other
  sprite file names `PROJ_TYPE_NORMAL_MISSILE`, grep). So a normal missile takes 10 from any sprite weak to missiles, a
  boss's included (INFERRED for sprites whose code is not decompiled).
- **MARS** (VERIFIED, read: `ref/mars-fusion-asm` `src/nonlinear/missile-stacking.s`, `inc/constants.inc`
  `MissileDamage equ 10`): the normal missile takes 10 there too; the super, ice and diffusion upgrades add 20, 10 and 5.
- **Measured** (the check below, part Y; VERIFIED on both bases): Samus in Sector 1 room 21, her normal missile (type 10,
  `gProjectileData` +0xF) took 10 from the room's ground Zebesian (sprite 0x73: 90 HP, weak to the charge beam, missiles,
  power bombs and the speed booster, mf `sprite_data.c`). On the MARS demo seed she owns every missile upgrade and her
  missile is then a diffusion one (type 13, seen while the check was written), so the check gives her the launcher bit
  alone.

### 4.3 Aria, read and measured

- **Read** (VERIFIED, `ref/cvaos` `src/code/code_080211F0.c` `sub_08021530`): kind 5 (the red souls) is worth
  (STR x m / 10 + INT / 4 + 4m + 2m) / 16, m the soul's record +0xA; x 0.8 under the flag +0xA1 bit 4 (ASSUMED the hard
  mode, as in `m8-soma-mode.md` 47); another branch under +0x4CC bit 6 (not followed, ASSUMED another mode).
- **The multipliers** (VERIFIED, read from the Aria ROM's red soul table, vanilla 0x080E1598, 16 bytes a record): the
  Winged Skeleton (equipped byte 1) 45, the Slime (32) 140, Mandragora (38) 400; lane O's round-3 souls (its branch) the
  Bat (2) 60, the Skeleton (3) 75, the Merman (4) 65.
- **Measured** (VERIFIED, this session: `tools/spikes/soma-mode/soul_door.py` `MODE=hit`, the soma-combat lab's image,
  New as Soma, a room request to 00-03, the nearest zombie's HP held at 999; outputs
  `build/soma-combat/souldoor-e10-hit-{spear,slime,mandragora}/`): the spear took 22 in one hit; the Slime, held on the
  zombie (`POKE=1`), 60 every 16 frames, six hits in 90 frames; Mandragora 174 (999 to 825). `balance.py MODE=hit RED=1`
  gave the spear's 22 again (`build/soma-combat/balance-e10-spear/`); its runs with the Slime and Mandragora met no zombie
  (the script threw before any came near) and are not counted. Through the zombie's own figures (x 1.25 on the spear's
  kind, x 255 / 256, `m8-soma-mode.md` 47's reading of `sub_0806B7D8`) these are the rule's 19, 61 and 175 (INFERRED: the
  zombie's part was read in round 2, not again).
- So in Aria a new Soma's Slime is 3.10 spears and Mandragora 8.84 (before Aria's / 16, which makes them 61 / 19 and
  175 / 19 in the dealt figures); the multipliers' own ratios are 3.11 and 8.89.

### 4.4 Built (`combat.c`, `numbers.h`)

- `red_worth(m)`: Aria's figure in sixteenths (without its / 16, so nothing is lost) x `SOMA_RED_MISSILE` x
  `SOMA_DMG_OUT_K` / the spear's figure at `SOMA_RED_AT_STR`, `SOMA_RED_AT_INT` (317; the spear's multiplier read from the
  image when it is computed). On the common scale (K 10) a new Soma's spear is then exactly 10; the other souls are
  Aria's own proportion to it; his STR and INT (`struct Bal`, Aria's rule with what he wears) raise them as in Aria.
- `attack_box`: every red soul's call (the spear and the Slime in `spear_hits`, Mandragora's scream) passes `ON_MISSILE`
  (0x100) with its weakness. On a boss's sprite (`boss_k` other than `SOMA_DMG_OUT_K`) the worth is first put on that
  scale (x kk / 10), so a red soul takes the same Fusion figure from a boss as from any other sprite, as the missile does,
  and the remainder kept for the slot stays in that slot's own unit (a boss slot's swings carry halves). So against a
  boss the figure is kept to a half (INFERRED from the arithmetic: the Slime 30.5 a hit there, not 31.0; Mandragora 88;
  the spear exactly 10). The weakness test reads `weak`'s low byte.
- `numbers.h`: `SOMA_RED_MISSILE` 10, `SOMA_RED_AT_STR` 10, `SOMA_RED_AT_INT` 11, with the table of what each built red
  soul takes; **PROVISIONAL, for the lead**. `BOSS_DMG_OUT_K`'s note: it is now the scale of his swings and blue souls
  against bosses only.
- Not changed: which sprites a red soul can hurt (the spear and the Slime those weak to missiles; Mandragora those weak to
  power bombs), how often (once a throw; the Slime every 16 frames, section 3), Zazabi's own rule (`boss.c`
  `boss_attack`: any attack of his in its window is one missile, 10), the damage numbers (they show the health taken,
  now 10 for the spear). Build define of the check's breakage: `SOMA_MUT_RED_OLD` (the rule of before).

### 4.5 What it changes (INFERRED from the rule and the figures above)

- Against ordinary enemies his red souls are about five times stronger: a ground Zebesian (90 HP) takes nine spears, as
  it takes nine of Samus's missiles; a Hornoad (4 HP) one. The spear costs 12 MP (Aria's record +6), the Slime 20,
  Mandragora 110.
- Against bosses nothing changes to speak of (9.5 to 10 a spear): lane B's boss scale had already made the spear about
  one missile there. `BOSS_DMG_OUT_K` still scales his swings and blue souls against bosses.
- The souls lane O built in round 3 (its branch: the Bat, the Skeleton, the Merman) take 13.3, 16.6 and 14.4 a hit for a
  new Soma by the same rule, once their calls pass `ON_MISSILE` (4.8).

### 4.6 The checks

**`soma-redsouls` (and `-mars-demo`)**, new: `tools/emu_checks/soma_redsouls.py`, the image of `soma-faults` (front end,
hero question, both hero units, hero-probe), two tracer sessions:

- **Y, the yardstick:** New as SAMUS, the probe's hand-over to Sector 1's save room and the walk into room 21 (as
  `soma-life`'s yardstick); the launcher bit alone and ten missiles; R held, then B; on every frame the Zebesian's hitbox
  middle is written onto her missile's place (`gProjectileData`, vanilla 0x03000960) and its health held at 999: what the
  hit took is the missile's figure, M.
- **S:** New as SOMA, his record from Aria's own new-game block with the Winged Skeleton's soul (his `struct Bal` STR 10,
  INT 11, checked), the same hand-over and walk; the spear thrown and the Zebesian held on its middle: the hit takes M.
- **R:** the Slime (his red soul poked to 32), held 60 frames: every hit is M x Aria's figure for the Slime / the
  spear's (the multipliers read from the image), rounded down or up, their sum within 1 of the count times that, at least
  three hits.
- **D:** Mandragora (38): one hit, M x its figure / the spear's, rounded down or up.

VERIFIED, this session: `soma-redsouls` PASS (Y: type 10, 10; S: 10; R: 30, 31, 31, 31 on frames 1, 17, 33, 49, against
30.98; D: 88 against 88.39), `soma-redsouls-mars-demo` PASS with the same figures. Mutation `SOMA_REDSOULS_MUTATE=old`
(`SOMA_MUT_RED_OLD`, the rule of before): FAIL, 3 problems: S took 1, R 7, 6, 6, 6, D 17 (`build/mut-redsouls-old/`).

**Changed to the new rule:**

- `soma-balance` part M (Mandragora with STR 20, INT 41): the Hornoad's loss is now 10 x 3210 / 317 = 101.26, rounded down
  or up, the figures read from the image and `numbers.h` (measured 101; PASS). Its mutations are unchanged in kind
  (`harmless` still hurts nothing).
- `soma-boss-charge` part eye (lane B's check): the eye's health is set to three spears' 30 and every spear must take
  `SOMA_RED_MISSILE` (measured: 30 in three boss hits, 1,178 frames; PASS). Mutations, run: `SOMA_BOSS_MUTATE=red`
  (`SOMA_MUT_RED_OLD`, added to its table): FAIL, 28 in three spears and the eye outlived the fight
  (`build/mut-boss-red-e10/`); `SOMA_BOSS_MUTATE=k` (bosses on K 10): still FAIL, but only through `boss.c`'s count of
  boss hits (0); the spears took 30 in the same 1,178 frames (`build/mut-boss-k-e10/`). The check's description says so.

### 4.7 Resources

No IWRAM, OBJ tiles, palette rows, patch sites or symbols. The constants are in `numbers.h`.

### 4.8 Not done, readings, and what the other lanes must know

- **Reading, for the lead:** the anchor is a new Soma, so his levels still make his red souls stronger, as in Aria (the
  spear 11.7 at STR 20, INT 41). To keep the spear at exactly one missile whatever his level, the anchor would be his own
  STR and INT instead (one line in `red_worth`).
- **Reading:** "scale the other red soul strength from there" is taken as Aria's own figure for each soul against the
  spear's at his STR and INT: the multipliers' ratio but for Aria's small INT / 4 term (Mandragora 88.4 where 400 / 45 x
  10 would give 88.9).
- **Lane O (its branch, not merged here):** `souls.c`'s red souls call `combat.c` `sc_red_hits`, which repeats
  `spear_hits`' call. At the merge it must pass `WEAK_MISSILE | ON_MISSILE` (and section 3's wait arguments) as
  `spear_hits` does; without `ON_MISSILE` their hits on a boss's sprite would take five times the figure.
- **Lane B (its branch, round 3):** its Serris, Mega-X and Wide Core-X fights are fought with spears; under this rule a
  spear takes 10 from those bosses whether or not they are on `boss.c`'s boss list (its reason for Serris on the list,
  Fusion's stun timer 17 for a hit of more than 3, is met either way), so its `SOMA_MUT_BOSS_R3` can fail only through
  `boss.c`'s count, as `k` does here. Its checks' figures "more than 3 a spear" still hold.
- Not as Aria (unchanged): the x 0.8 flag, the curse, lane O's yellow STR souls (they feed his swing, not `struct Bal`'s
  STR, so not his red souls: round 2's integration note).
- Not followed: Samus's stronger missiles (super 30, ice 40, diffusion 45 in vanilla; MARS adds them up). The lead named
  "a single regular missile".

### 4.9 The suite

Run as in 1.8. With this piece (VERIFIED, this session, the tree as committed): 187 unit tests OK, 223 emulator checks
PASS (the two new ones; `soma-balance` and `soma-boss-charge` on the new rule), no FAIL, no SKIP.

## 5. His holding-up pose (E11)

The lead: "Soma doesn't have his 'holding up' pose". Before this piece the station drew nothing for UP: standing with UP
held he stood (Aria's 0, the stand), and everything else UP touches went on as without it (VERIFIED: the new check with
the mutation `none`, which is the station of before, shows the stand, the walk's stop, the stand-up and the swing's
recovery on every frame where Aria shows the pose; 26 problems, 5.5). **Reading:** the lead's "holding up pose" is the
only thing UP alone shows in Aria: animation 23, in which he turns his back to the screen, his coat swinging (the pictures: `build/soma-mode/ladder/anim-023.png`, drawn by
`tools/spikes/soma-mode/ladder_frames.py`). No other animation of the list is played by UP (VERIFIED: every trial of 5.2).

### 5.1 In short

| | Aria (measured) | The station before | Now |
|---|---|---|---|
| UP held, standing, no direction | the stand for 4 frames, then 23 from the 5th frame, played once and held on its last frame | the stand | as Aria, frame by frame |
| UP held 1 to 4 frames | nothing | nothing | nothing |
| UP let go | the stand at once | | as Aria |
| UP with LEFT or RIGHT | he walks (or turns) as without UP; the pose's count is kept | | as Aria |
| UP alone again after such a walk | the pose at once, his slide to rest going on under it | | as Aria |
| a walk, then UP alone | the walk's stop (25) for 4 frames, then the pose | | as Aria |
| crouched with DOWN and UP | crouched (DOWN wins); UP alone then: the stand-up (10) for 5 frames, then the pose | | as Aria |
| UP+B | the red soul's throw, as ever; the pose after it (at once if it showed before) | the throw | as Aria |
| UP+L | nothing (no back-dash); the pose goes on | nothing | as Aria |
| a jump with UP held, landing with it held | the jump as ever; the pose on the landing frame | the landing (13) | as Aria |
| a landing with UP held, the count not at 4 | the stand (not the landing, 13) for 4 frames, then the pose | the landing | as Aria |
| a back-dash with UP held from its 9th frame | the back-dash, the stand on its frames 27 to 29, the pose from 30 | the back-dash, the stand | as Aria |
| a swing, UP from its 4th frame | the swing, its recovery (5) on frames 27 to 31, the pose from 32 | the recovery | as Aria |

His speed, place, box and keys are as without UP in every case (VERIFIED: travel compared on every frame, 5.5; the box
word Aria sets with the pose is the stand's, 5.3).

### 5.2 Aria, measured in the castle

The spike `tools/spikes/soma-mode/hold_up.py` (the soma-combat lab's image: New as Soma, a hand-over to 03-23, the
back-dash's soul given, as `bdcancel.py`): for every trial he is walked to x 122 (the arrival's 222 less 100; the room is
one screen wide and its right door is the crossing to the station, so the trials walk LEFT) facing left, left calm 60
frames, then the trial's key script; per frame his state, flags, animation, entry, tick, the entry's frame, place, speed
and the camera. Outputs `build/soma-combat/hold-up/hold_up.json` and pictures. All VERIFIED, 24 trials in four runs (the
first run's walks went out by 03-23's left door and were shortened and run again), then all 24 once more in one session,
with the same animations and lengths (frame 0 the trial's first frame):

- **The pose** (`stand`: UP held 90 frames): animation 0 on frames 0 to 3, animation 23 from frame 4 (entry 0, tick 1);
  its entries (Aria's list, read at run time) are frames 58 for 6, 57 for 2, 56 for 2, 20 for 6, 56 for 9 and 57 for 1;
  the entity's entry reaches its last on frame 28 and stays there (tick 0), the animation's end flag (0x200000) is set
  from frame 30, nothing restarts it; let go on frame 90, animation 0 at once (entry 0, tick 1). On the screen (his
  body's tiles in OBJ VRAM named against his sheet, the check's measure, 5.5) 58 shows 6 frames, 57 2, 56 2, 20 6, 56 9,
  then 57 stays: the list's durations exactly. The player's state is 0 throughout and his place does not move.
- **Short presses** (`tap`, `tap4`: UP for 1 and 4 frames): animation 0 throughout.
- **Walking** (`walk`: LEFT 20, UP+LEFT 20, LEFT 10): 26, then 1, the speed 1.5 px a frame throughout: UP neither stops
  nor slows the walk; let go, the stop (25). `upleft` (UP+LEFT from a stand, then UP alone): the walk, then 25 for 4
  frames and the pose. `walkup` (LEFT 20, then UP alone): 25 on frames 20 to 23 (his speed -1.25, -1.0, -0.75, -0.5),
  the pose on frame 24 with -0.25, at rest on 25: the slide to rest goes on under the pose.
- **From the pose** (`upwalk`: UP 30, UP+LEFT 30, UP 30): the pose, the walk (26 from the first frame of UP+LEFT), and
  the pose again on the first frame of UP alone (frame 60, his speed -1.25): the count was kept through the walk.
  `turn` (UP+RIGHT from the pose): the turn (24, 11 frames), the walk (1), the pose at once on UP alone, the turn back
  with UP+LEFT.
- **Jumps.** `jump` (the pose, then UP+A): the jump as ever (50 for 16 frames, then 12; 03-23's ceiling stops his rise on
  its 11th frame), and the pose on the landing frame, with UP+A still held. `air` (A, then UP+A in the air, then UP):
  on the landing frame the stand (0), not the landing (13), for 4 frames, then the pose. `land` and `upa` (UP released
  for the jump, held again in the air) the same. `land0` (no UP): the landing 13 for 38 frames, then 0. `landlate` (UP
  3 frames after the landing): 13 goes on for 4 frames more, the pose on the landing's 7th frame. `airrel` (the pose,
  UP+A, then A alone and nothing in the air, UP again before the landing): the pose on the landing frame: the air keeps
  the count.
- **Crouching** (`crouch`: DOWN 20, DOWN+UP 20, UP): crouched throughout DOWN+UP (9, then 2: DOWN wins); UP alone: the
  stand-up (10) on frames 40 to 44, the pose from 45 (the stand-up alone shows 6 frames, `upcrouch`'s end). `upcrouch`
  (the pose, then UP+DOWN): the crouch at once.
- **The throw** (`upb`: the pose, UP+B): state 2 for 23 frames (animation 22 for 24), the pose again on the frame after
  the state ended; `upb0` (UP+B from a stand, UP held): the throw, then 0 for 3 frames, the pose on the 27th frame from
  the press.
- **UP+L** (`upl`, no Hippogryph): no back-dash; the pose goes on.
- **The swing** (`swingup`: B, UP from frame 4): state 1 on frames 0 to 26, the recovery (5) on frames 27 to 31, the pose
  from 32 (the recovery alone lasts 22 frames: stage 4's measurement, `soma_gfx.c`).
- **The back-dash** (`bd`: L, UP from its frame 9; `bdup`: UP from its frame 23): 21 on frames 0 to 26 (its flag clears
  on 26), 0 on 27 to 29, the pose from 30 in both. `bdafter` (UP after the back-dash): as from a stand.

### 5.3 Aria's code (cvaos, read)

State 0 (0x0801BA98, the player's ground and air state; VERIFIED, read in `asm/code/code_08014548.s`): after the
back-dash's L test (0x0801BB9A), DOWN held (or the flag 0x8000, or the player block's bit 0) takes the crouch path
(0x0801BEE2), which never touches the count. Otherwise (0x0801BF84) LEFT or RIGHT held takes the walk, which never
touches it either. With neither (0x0801C108):

- crouched (flag 0x400: the frame he rises): the count, entity +0x2A, goes to 0;
- UP held: a count of 3 or less goes up by one and nothing else happens on that frame; at 4, unless the global flag
  0x131B8 bit 0x800 is set (it blocks every animation change of his: `sub_08021438`, `sub_08014628`, read) or the
  animation is 23 already, animation 23 is set (`sub_0803F2C8(entity, 0x17, 3, 0)`), his box from 0x080E12F8 (the word
  the stand uses), the pending request +0x20 cleared to 0xFF, the end flag 0x200000 cleared, and his palette index from
  the table 0x080E126C (byte 23 is 0, the stand's: VERIFIED read in the ROM);
- UP not held: the count goes to 0;
- then (0x0801C1A6) the common standing tail: the walk's stop requested when he is still faster than 1 px a frame, the
  stand when nothing is pending (0x0801C1DE), the stand-up requested after a crouch (0x0801C254). With the count below 4
  this tail runs as without UP: hence the stop and the stand-up on the counting frames (measured).

The throw (UP with the attack key newly pressed, 0x0801C298) and the jump (0x1339A's key, after 0x0801C2C8) come after
the count, so they count the frame they start on (measured: `upb0` counts its press frame, `upa`'s jump frame without UP
puts the count back to 0). The other states (1 the swing, 2 the throw, the air path of state 0) do not touch the count.
**INFERRED** from the timings: Aria's back-dash runs its last frame (26, its flag clearing) through this path, and the
frame a landing happens on is already this path (the pose on the landing frame). Why a landing with UP held shows the
stand and not the landing (13) was not read; it is measured, and built as measured.

### 5.4 Built (`soma.c`, `soma_gfx.c`)

- **`soma.c` `struct Up`** (0x030067E2: +0 the count in bits 0-2, bit 6 "he stood with UP held this frame", bit 7 "the
  pose shows this frame"; +1 the low byte of his frame count when +0 was written) and **`up_step(in, rose)`**, Aria's
  rule above. It is called where the station runs Aria's standing path: in the ordinary frame on the ground after the
  crouch's own test (not locked by an attack, `S.move` 0, no direction held; `rose` on the frame he rises from a crouch),
  before the jump and the throw are taken; in a back-dash's last two frames (26 and 27, `S.moveT` 2 or 1 before its
  count, when Aria's flag is already clear), so that the station's frames 26 to 29 count as Aria's do; and on the
  landing frame (the station reads his keys before his fall lands him, so the ordinary frame of the landing ran in the
  air), unless an attack, a knockback or a slide is running or a direction is held.
- **`soma_gfx.c` `choose()`**: animation 23 when bit 7 is set this frame (the stamp matching his frame count), after the
  crouch branch and before the stand-up, the landing, the turn, a swing's recovery, the stop and the stand; and on a
  landing with bit 6 set, the stand instead of the landing. Everything drawn before that branch keeps its place: his
  death, Samus's code carrying him (elevators, pads), the Giant Bat, ladders and ledges, knockbacks, the back-dash, the
  slide, the Hippogryph, the attack state (the throw, the swing and the frame after them), Black Panther's dash and its
  run-out, the air. The animation runs by the unit's ordinary `step()`: the pose's six entries once, then its last frame
  held (a one-shot).
- **What UP does elsewhere is untouched** (VERIFIED by reading the code paths and by the checks named in 5.5): a newly
  pressed UP over an elevator block hands his body to Samus's code before the ordinary frame runs; a ladder or a ledge
  (the climb, the pull-up) runs its own frame and skips the ordinary one; UP+B starts the throw after the count; UP+L is
  the Hippogryph with its soul and nothing without it (round 3, 1.4); in the air UP still catches a ceiling ladder.
- Read only where it is needed: the gfx test reads the two bytes only on frames that reach the standing branches (not
  during an attack: the lag-sensitive `soma-weapon-gfx-mars-demo` swing, 2.7's GOTCHA, passes).

### 5.5 The check: `soma-uppose` (and `-mars-demo`)

`tools/emu_checks/soma_uppose.py`, the image of `soma-bdcancel` (front end, hero question, both hero units, hero-probe).
The castle (03-23, x = the arrival's less 60, Aria's own Soma with the back-dash's soul) and the station (Sector 1's tube
room for the trials on the ground, its save room for the jumps) run the same 15 key scripts facing left. Per frame in
each world: his animation, **the frame of his sheet on the screen** (his body's tiles in OBJ VRAM, at Aria's two 64 x 32
entries in palette row 0 and at the unit's tiles 0x000/0x008, each matched against the 148 frames of his sheet read from
the image: VRAM after frame f holds the drawing of frame f - 1 in both worlds), whether a swing or a throw runs, his
travel. Every frame must be equal in the two worlds (the screen's frame is not compared where both drew the stand the
frame before, whose looping frames run in the phase the time before the trial left them). The jumps are compared in the
air by their animations while both rise alike (03-23's ceiling stops Aria's rise on its 11th frame), and from each
world's own landing frame on in full. The castle must show the pose from the frames measured in 5.2 and the animations
measured on chosen frames, and Aria's animation 23 must hold the frames 58, 57, 56, 20, 56, 57 (read from the image),
so that the reference is what the check was written for. Trials: `stand`, `tap3`, `walk-up`, `up-walk-up`, `turn`,
`crouch`, `throw`, `throw0`, `swing-up`, `bd-up`, `up-l` (ground); `jump-up`, `air-up`, `land`, `land-late` (air). A
canary over 0x030067E4-0x030067FF must stay intact through the ground trials.

VERIFIED, this session: `soma-uppose` PASS (about 12 s), `soma-uppose-mars-demo` PASS: the pose from the same frame in
every trial (stand 4, walk-up 24, up-walk-up 4, turn 4, crouch 45, throw 4, throw0 27, swing-up 32, bd-up 30, up-l 4; from
the landing: jump-up 0, air-up 4, land-late 7; tap3 and land none), and on the screen 58 for 6 frames, 57 for 2, 56 for
2, 20 for 6, 56 for 9, then 57, in both worlds. The landing frames: castle 38 (58 for `jump-up`), station 51 to 74 (the
save room's ceiling lets his jump run its whole height). Mutations (`SOMA_UPPOSE_MUTATE`, a build define of the unit; each
run with its own `--out`):

| Mutation | What it breaks | Result |
|---|---|---|
| `none` (`SOMA_MUT_UP_NONE`) | no pose: the station as before | FAIL, 26 problems: no pose in any trial where Aria shows it (`build/mut-uppose-none/`) |
| `now` (`SOMA_MUT_UP_NOW`) | the pose on UP's first frame, without the count of 4 | FAIL, 27 problems: the pose 4 frames early in every trial, and in `tap3` (`build/mut-uppose-now/`) |

Also run after the change, each PASS: `soma-weapon-gfx-mars-demo`, `soma-bdcancel`, `soma-moves-mars-demo`, `soma-ladder`,
`soma-faults` (UP+B that throws nothing), `soma-hippo` (UP+L), `soma-elevator`. The whole suite: 5.8.

**Found on the way** (VERIFIED by the same VRAM measure): the unit's `struct Anim` +3 holds the entry before its tick
and Aria's entity the entry after it, so the two differ by a frame at every change of entry inside an animation, but the
screen does not: Aria draws a frame from the entry it held before its tick, and both worlds' VRAM show the same frame on
the same frame. A check that compares the two internal frame bytes would see a difference that is not on the screen.

### 5.6 Resources

- IWRAM 0x030067E2-0x030067E3, `struct Up` (+0 the count and this frame's two bits, +1 the stamp), in lane E's round-3
  reserve (`m8-orchestration.md` 9). Searched first: nothing in `src/` or `tools/emu_checks/` named the two bytes
  (`soma-bdcancel`'s canary starts at 0x030067E4). `soma-uppose` keeps a canary on 0x030067E4-0x030067FF (intact,
  VERIFIED). Lane E's round-3 reserve is now full (0x030067C0-0x030067E3 taken, 0x030067E4-0x030067FF the canaries' and
  free).
- No OBJ tiles (animation 23's frames are frames of his own sheet, drawn as every other), palette rows (Aria's palette
  index for 23 is the stand's), patch sites or symbols. Build defines `SOMA_MUT_UP_NONE`, `SOMA_MUT_UP_NOW`.

### 5.7 Not done, and known differences

- **Not measured in Aria, built by the rule** (INFERRED from the code read in 5.3): UP during a knockback, in the Giant
  Bat, on a ladder or a ledge (the station draws those first, as before), during Black Panther's run-out (the station
  draws the run-out's stop until it ends, then the pose: ASSUMED Aria's request for 25 behaves alike), under water, at
  a door (the count is kept through a room change on the station; Aria's entity +0x2A ASSUMED kept too), after a pause.
- **A landing on a sprite** (a save pad, a platform, a frozen enemy: soma.c's `onSprite` path) does not count on its
  landing frame, so there the pose comes a frame later than from a floor (INFERRED from the code; not driven).
- **Aria's 0x131B8 bit 0x800** (no animation change at all while it is set) has no station counterpart (ASSUMED never
  set while he plays freely; not identified further).
- Why a landing with UP held shows the stand rather than 13 was measured, not read (5.3).

### 5.8 The suite

Run as in 1.8. With this piece (VERIFIED, this session, the tree as committed): 187 unit tests OK, 225 emulator checks
PASS (the two new ones), no FAIL, no SKIP.

## 6. A weapon's attack: a byte, as Aria reads it (E12)

`m8-orchestration.md` 9 (from lane O's note in `m8-soma-souls.md`, "Aria's Burtgang (weapon 14) has ATK 306"): `combat.c`
`sc_bal` and `soma.c` `swing_start` read a weapon record's +0xA as a byte, and Aria's was said to be a halfword. **It is
not: Aria reads +0xA and +0xB as two bytes, the weapon's ATK and its DEF, and the station already did the same.** No
change to what the image does; the check now proves it with Burtgang.

### 6.1 Aria, read and measured

- **Read** (cvaos asm `code_08040A38.s`, `sub_0804ACD4`, the sum of what he wears; VERIFIED): for the weapon (record at
  vanilla 0x08505D3C + 28 x index) and for the armour and accessory (0x085063B0 + 20 x index) alike it does `ldrb r3,
  [r1, #0xa]` into the equipment's ATK and `ldrb r3, [r1, #0xb]` into its DEF, then the signed bytes +0xC..+0xF into STR,
  CON, INT and LCK. cvaos's own struct for the weapon record (`include/code/code_080211F0.h`, `struct Unk_08023368`)
  has bytes up to +0x10, no halfword at +0xA. No reader of +0xA as a halfword was found: within 40 lines after each of
  the 45 loads of 0x08505D3C in cvaos's asm, the only loads at +0xA or +0xB from the record's register are
  `sub_0804ACD4`'s two `ldrb` (searched with grep; three other `ldrb [r4, #0xb]` there read another struct).
- **The records** (read from the user's ROM; VERIFIED): weapon 14's +0xA is 50 and its +0xB is 1 (read together as a
  halfword: 306, lane O's figure); it also has CON + 2 at +0xD. Every other weapon's +0xB is 0, so Burtgang is the only
  weapon where the two readings differ.
- **Measured** (`tools/spikes/soma-mode/balance.py`, `MODE=hit WEAPON=14 MENU=1`: a new Soma in the castle with
  Burtgang equipped, Aria's pause menu opened and closed; VERIFIED): the equipment's ATK (EwramData +0x131FC) 50, its
  DEF (+0x131FE) 6 (Burtgang's 1 and Casual Clothes' 5), CON 14, **ATK 60** (STR 10 + 50), **DEF 13** (14 / 2 + 6). So
  Burtgang is a 50-attack sword that also gives 1 DEF and 2 CON, not a 306-attack one.

### 6.2 The station

`sc_bal` (E7, section 47 of `m8-soma-mode.md`) reads `r[0xA]` into his ATK and `r[0xB]` into his DEF for the weapon as for
the rest, and `weapon_worth` puts ATK x Aria's kind-3 multiplier / 16 in WeapState +2 when a swing begins
(`sc_swing_begin`, after `swing_start`'s `rec[10]`, which it overwrites): Aria's rule exactly (VERIFIED by reading, and by
the check below). Lane O's "swings for 50 (306 - 256)" was the right figure for the wrong reason. Changed in the source:
a comment in `sc_bal` and a mutation define, `SOMA_MUT_BAL_HALFWORD` (the weapon's +0xA read with +0xB as a halfword and
its +0xB not counted as DEF: what the brief proposed). The default build's code is unchanged (VERIFIED: `combat.c`
compiled with the unit's flags at the last commit and now, the two `.text` sections have the same SHA-1).

### 6.3 The check: `soma-balance` with Burtgang

`tools/emu_checks/soma_balance.py` part A now equips Burtgang (weapon 14) in place of the Baselard (weapon 1, ATK 19, no
DEF or stat bytes), so that the record's +0xB and +0xD are in play; and it wants Aria's equipment ATK (+0x131FC) to equal
the weapon's +0xA byte read from the image. VERIFIED, this session: `soma-balance` PASS (Aria ATK 70, DEF 32, STR 20, INT
41 with STR 20, CON 30, INT 40, Burtgang, armour 2 and accessory 0x1A; the station's `struct Bal` the same four; the
swing's worth 70 in WeapState +2, the Hornoad's 7), `soma-balance-mars-demo` PASS. Mutation `halfword`
(`SOMA_BALANCE_MUTATE=halfword`): FAIL, 3 problems: the station's ATK 326 and DEF 31 against Aria's 70 and 32, the
swing's worth 255 (capped) and the Hornoad's 25 against 7 (`build/mut-balance-halfword/`). The mutations `const` and
`harmless` are unchanged.

### 6.4 Not done

- The swing's worth is still capped at 255 (WeapState +2 is a byte; `m8-soma-mode.md` 47's list): a weapon's ATK is at
  most 130 (weapon 39, read), so only a high STR with yellow STR souls reaches it (INFERRED).
- `m8-soma-souls.md` (lane O's) still says Burtgang has ATK 306: for the integration to correct.

## 7. The Giant Ghost's and Mandragora's sounds (E13, first part)

`m8-soma-mode.md` 35 and 38 left both silent on the station ("its sound (song 0x8D on its coming out, read)"; "the
ghost's (0x8D) and Mandragora's (0xDF) sounds"). Built as the Giant Bat's (section 38 there): `src/soma/sound.c`
(`SOMA_SND_GHOST`, `SOMA_SND_MANDRAGORA`), one call each in `src/soma/combat.c`.

### 7.1 Aria, read and measured

- **Read** (cvaos asm `code_080211F0.s`; VERIFIED): `Skill_Witch_GiantGhost_Use` (0x0802F96C) calls `PlaySong(0x8D)` once,
  in the branch that sets the Giant Ghost up (its tiles, palette and animation set loaded, its box 0x2830D8E8);
  `SkillMandragoraUse` (0x0802AD78) calls `PlaySong(0xDF)` once, in its state 0 (the set-up, before its white fade).
  Neither routine plays anything else (the only other `PlaySong` in the ghost's routine, 0x97, is the Witch's branch).
- **The songs** (Aria's `gSongTable` at vanilla 0x0827CD38, read from the user's ROM; VERIFIED): 141 (0x8D) and 223
  (0xDF) are one-track songs of music player 2, the player of his swing (priorities 50 and 65), so on the station they
  go through Fusion's track group 3, her weapons' group (sound.c's map, `m4-sound.md`).
- **Measured** (`tools/spikes/soma-mode/sound_probe.py`, the castle room of arrival 0x8001; VERIFIED): with the Giant
  Ghost, R: song 141 on player 2 on the frame after the press; R again (it leaves): nothing. With Mandragora (`RED=38
  MP=200`; the spike now takes a red soul and MP), UP+B: song 223 on player 2 on the frame after the press, nothing
  else. (With 80 MP, below Mandragora's cost of 110, Aria swings instead: the Knife's 201 and a voice, 403.)

### 7.2 Built

- `sound.c`: `SONG_GHOST` 141 and `SONG_MANDRAGORA` 223; events 9 and 10 put the song in the unit's one-frame delay
  (`SND_LATER`, the dash's way, or at once if a voice already waits), because the station makes the ghost and the
  Mandragora on the press frame and Aria's entity plays it in its first update, the frame after. Under the same
  `SOMA_SND_MUT_SOULS` as the bat's and the dash's.
- `combat.c`: `guard_step` asks for event 9 when the Giant Ghost comes on (R with MP); `sc_soul_throw` asks for event 10
  when a Mandragora is thrown (after its MP is taken). Nothing runs on ordinary frames (2.7's GOTCHA).

### 7.3 The check: `soma-sounds` parts G and M

`tools/emu_checks/soma_sounds.py` (both bases), after its B and D: G, the blue soul set to the Giant Ghost (6), R: song
141 started once, on the frame after the press, its Aria header the one copied for group 3, and group 3 playing the
copy; R again: nothing of his. M, the red soul set to Mandragora (38), MP 120, UP+B: song 223 the same way, and MP
below 20 after (it was thrown). VERIFIED, this session: `soma-sounds` PASS and `soma-sounds-mars-demo` PASS. Mutations
(`SOMA_SOUNDS_MUTATE`):

| Mutation | What it breaks | Result |
|---|---|---|
| `none` (`SOMA_SND_MUT_SOULS`) | none of the four souls' sounds | FAIL, 4 problems: B, D, G, M (`build/mut-sounds-none-r3/`) |
| `now` (`SOMA_SND_MUT_NOW`, new) | the ghost's and Mandragora's on the press frame | FAIL, 2 problems: G and M started on frame 0 (`build/mut-sounds-now-r3/`) |

Also run after the change, each PASS: `soma-ghost`, `soma-mandragora-mars-demo`, `soma-weapon-gfx-mars-demo` (the
lag-sensitive swing).

### 7.4 Resources and not done

- No RAM (sound.c's own `SND_LATER`), OBJ tiles, palette rows, patch sites or symbols. Build define `SOMA_SND_MUT_NOW`.
- Not built: Mandragora's white flash, particles and transparency (`m8-soma-mode.md` 36), the armour's particles; a
  sound for the Flying Armor, Buer or the spear and the Slime (not looked for in Aria).

### 7.5 The suite

Run as in 1.8, the tree as committed (VERIFIED, this session): 187 unit tests OK, 225 emulator checks PASS, no FAIL, no
SKIP (no new check names: G and M are parts of `soma-sounds`; section 6's change is in `soma-balance`). This run also
covers section 6's commit, whose image is the same.

## 8. Aria's LEVEL UP sign on the station (E13, second part)

`m8-soma-mode.md` 50 measured the sign and left it unbuilt: lane E had no OBJ tiles left, and the station's stop was
to be designed. Built: `src/soma/combat.c` (`struct Lv`, `lv_free_slot`, `lv_begin`, `sc_lv_frame`, `sc_lv_draw`,
`lv_transfer`; `sc_level_up` begins the sign), `src/soma/soma_gfx.c` (the sign's clock and drawing in `sa_hero_draw`,
his frame kept while the game stands still), `src/soma/sound.c` (`SOMA_SND_LEVELUP`), `src/soma/symbols.txt` (three
symbols); spike `tools/spikes/soma-mode/levelup.py`; check `soma-levelup` (and `-mars-demo`).

### 8.1 Aria, read and measured

- **Read** (cvaos asm `code_08040A38.s`; VERIFIED): `sub_080455BC(0)` makes the sign's entity (Aria's common sheet
  0x081C15F4, the common frame set 0x0820ED60, OBJ row 6, an affine matrix of its own), takes its life from the table
  0x085251F4 (+1: 60) and plays song 0xBC. Its draw routine `sub_08045454` counts +0x0D up each frame; on 2 it calls
  `sub_0800C5A8(0)` and sets EwramData +0xA074 bit 0 (Aria's in-game update then runs only the entities that ask for it:
  everything else stands still; the menu and the select screen are refused); from 3 to 39, on every odd count, it makes
  a sparkle (`sub_08045270(0x49, 6)`); from 3 it draws itself at the player's x and his y less 32 through a matrix whose
  scales open out over its first 16 frames; above 52 only on even counts; past 60 it puts both flags back and goes.
  A sparkle (`sub_08045270`, update `sub_080451F4`): at the player's x and y less 6, velocity 1.5 px a frame at
  `(RandomNumberGenerator() & 0xFF) << 8` (Aria's sine), acceleration minus a 64th of that, and (+0x1A clear) 1/16 px a
  frame more upwards every update; 20 frames of life, drawn while its count is 1 to 21.
- **Measured** (the spike: a new Soma in 00-03 with his experience one short of level 2, swings at a zombie until the
  sign exists, RIGHT held after; VERIFIED, two runs, and every run of the check's part A):
  - frame 0 (the kill's): the entity exists (count 1), song 188 starts on player 2;
  - the world (him, the zombies, the damage number of the killing hit) still runs on frames 0 and 1, stands on 2 to 60
    (his x the same with RIGHT held; the number's count stays at 2), and runs again on 61;
  - in the hardware OAM the word is one affine 32 x 16 entry (tile 0x10C: sheet cells (8, 12..15) and (9, 12..15), row
    6), 16 px right of and 7 px below his body cell's top-left (his x less 16, his feet less 40), on frames 3 to 52 and
    then 54, 56, 58, 60; its matrix (pa, pd; pb = pc = 0) is (16384, 2048), (5957, 2048), (3449, 2048), (2184, 2048),
    (1524, 2048), (1129, 2048), (885, 32767), (704, 16384), (579, 3449), (485, 1524), (414, 885), (362, 579),
    (318, 414), (284, 318) on frames 3 to 16 and the identity from 17 (it opens out sideways, then upwards);
  - the sparkles: 8 x 8 entries of sheet cell (5, 3) in row 6, one more every other frame from frame 4 to 24 (at most
    11), then 10 and 11 by turns, then one fewer every other frame to 1 on frames 59 and 60; each shown from 2 to 22
    frames after it is made, at its entity's place less 4 px (whole pixels); 19 made in all;
  - the colours: OBJ row 6 is Aria's ROM row at 0x08209A40, the tiles are the sheet's cells (compared byte for byte).
  The picture: `build/soma-combat/levelup-right/lv-30.png` (the word over his head, white sparkles round his legs).

### 8.2 Built

- **The stop** is Fusion's own: `gPreventMovementTimer` (mf `in_game.c`: while it is not 0 `SamusUpdatePhysics`, so his
  whole `soma_update`, is not run and the timer counts down; `SpriteUpdate` updates only sprites in pose 0 or always
  active; `ProcessPauseButtonPress` refuses the pause). `sc_lv_frame` sets it to 60 on the sign's count 2 (frame 1,
  after his update) and back to 0 on its frame 60, so his update and the sprites stand on frames 2 to 60 and run on 61,
  as Aria's. His animation is drawn by Fusion's `SamusDraw` every frame: `soma_gfx.c` does not step it while the sign
  holds the game.
- **The clock and the pictures** run from `sa_hero_draw` (which Fusion calls every frame, stopped or not): the count as
  Aria's, the word with the measured matrices in OAM matrix 24 (Fusion's sprites use the matrix of their own slot, 0-23,
  and 28-31 for others: mf `sprite.c`, read), the sparkles by Aria's rule in closed form from their age (he stands still
  while they live, so they all start at his feet less 6 px), drawn before everything of his. The station's random angle
  is its own (a seed from Fusion's frame counter at the kill): the angles are not Aria's, the rule is.
- **The tiles and colours**: the first five tiles of the highest of Fusion's eight sprite graphics slots that no sprite
  of the room's set takes (`lv_free_slot`: the set's ids and slots in Fusion's RAM, each sprite's graphics length from
  mf `sSpritesGraphicsLength`, which a set's sprite fills from its slot on), and that slot's palette row (8 + slot: mf
  `SpriteLoadSpriteset` loads as many rows as slots). Slot 7 holds Fusion's unused debug sprite in every room
  (`SpriteLoadSpriteset`), but 17 of Fusion's 130 sets reach it (4 give it a sprite, 13 a longer graphics; counted from
  mf's tables and the user's ROM; VERIFIED), so it is chosen at the kill. The cells and Aria's row 6 are read from the
  Aria half at run time and written on every frame the sign is drawn (during the frame: the slot is nobody's).
- **The sound**: song 188 through `sound.c`, on the kill's frame (Fusion's group 3, his weapons' group: Aria's player 2).
- **The lag GOTCHA (2.7) again**: the sign's test on every ordinary frame (one byte read in `sa_hero_draw`) made
  `soma-weapon-gfx-mars-demo`'s Claimh Solais crouched swing lag one frame (VERIFIED: the check failed twice with it and
  passed with the test removed). `sc_draw_front` now returns at once when no blue soul is on and the ghost is not
  leaving (what the armour's and the ghost's own tests begin with), which gives the time back: the check passes again
  (VERIFIED, twice). Nothing of the sign runs on an ordinary frame but that test; its drawing and copies run only on
  the frames it holds the game.

### 8.3 The check: `soma-levelup` (and `-mars-demo`)

`tools/emu_checks/soma_levelup.py`, the image of `soma-exp`, one tracer session (about 45 s). A, the castle: the spike's
run, every frame from the sign's first; S, the station: that player block (experience one short of the next level) as
his record, Sector 1's tube room, a Hornoad with 1 health at his chest and another (the witness) 90 px to the right; B
until the first dies and his level rises (frame 0: `struct Lv` +0 is 1), RIGHT held 100 frames. Wanted, against part
A's own measurement (and A against the rule read, so the reference is what it was written for): the word on the same
frames, at the same place against his body cell and with the same matrix on each; as many sparkles on every frame, and
every sparkle (both worlds) at the distance from its start that its age gives once its rise is taken out (a matching of
sparkles to ages, 2 px for the OAM's whole pixels); song 188 on frame 0 in both; on the station his x (RIGHT held) and
the witness's place and animation counters unchanged over frames 2 to 60 and changing after, `gPreventMovementTimer` 0
and the sign gone from frame 60, `struct Lv` +3 = 59; the slot taken is the highest the room's set leaves free (the
check counts it itself from Fusion's RAM and the graphics lengths in the image), its first tiles hold Aria's cells and
its row Aria's row 6, both as the castle's VRAM and palette held them; `struct Lv` all zero before the kill and a canary
on 0x0300648F intact.

VERIFIED, this session: `soma-levelup` PASS and `soma-levelup-mars-demo` PASS (the tube room's set leaves slot 7: tiles
0x3C0-0x3C4, row 15). Mutations (`SOMA_LEVELUP_MUTATE`, each run with its own `--out`):

| Mutation | What it breaks | Result |
|---|---|---|
| `none` (`SOMA_MUT_LV_NONE`) | no sign: the station as before | FAIL, 2 problems: no sign, no stop (`build/mut-levelup-none/`) |
| `nostop` (`SOMA_MUT_LV_NOSTOP`) | the sign's clock runs, nothing stands still | FAIL, 9 problems: he and the witness move during it, no stop; and (the pictures being drawn only while the game stands) no word, sparkles, tiles or colours (`build/mut-levelup-nostop/`) |

Also run after the change, each PASS: `soma-pictures` (the ghost and the armour through the new early return),
`soma-weapon-gfx-mars-demo`. The whole suite: 8.6.

### 8.4 Resources

- IWRAM 0x0300648A-0x0300648E, `struct Lv` (+0 the count, +1 the sparkles' seed, +2 signs begun, +3 frames stood
  still, +4 the slot taken plus one), in lane E's round-2 reserve (0x0300648A-0x0300648F, after lane B's `struct Boss`
  0x03006480-0x03006489; named by nothing else in `src/` or in the other round-3 worktrees: grep). 0x0300648F free, with
  the check's canary.
- OBJ tiles: the first five of a free sprite graphics slot (columns 0-4 of its first row, 0-3 of its second), and that
  slot's OBJ palette row, only while the sign shows (about a second); slot 7 (0x3C0-0x3C4 and 0x3E0-0x3E3, row 15) in
  most rooms. OAM matrix 24. Lane P's canisters (round 3, `soma/r3-p`) take slots 6 and 7 during a canister's sequence;
  the two never meet (no kill while MARS's box holds the game: ASSUMED). Fusion's area banner (`LocationTextLoadGfx`)
  takes slot 7 and row 15 when the room's set does not hold it, while a sector's name shows; a level gained in those
  seconds would draw over it (ASSUMED rare: not run).
- Fusion RAM written: `gPreventMovementTimer` (60 at the sign's count 2, 0 at its end, only when it holds 60 or less).
- Symbols (lane E's round-3 block at the end of `symbols.txt`): `sa_aria_levelup_tile` 0x081C2778,
  `sa_aria_effects_palette` 0x08209A40, `sa_gPreventMovementTimer` 0x03001348, `sa_f_sSpritesGraphicsLength`
  0x082E4A50 (the same place on the MARS base, which changes entry 0x17 in place: VERIFIED by comparing the images).
- No patch sites. Build defines `SOMA_MUT_LV_NONE`, `SOMA_MUT_LV_NOSTOP`.

### 8.5 Not done, and known differences

- During the stop Fusion still runs its particles, the HUD, the room's palette animation counters it does not stop,
  and sprites in pose 0 or marked always active; his own palette (a hit's flash) is set every frame by
  `SamusCallUpdateGraphics` and goes on (Aria's entity, flash included, stands). Aria's other entities that ask to run
  during it (+0x59 bit 4) were not listed.
- The word takes his OBJ priority, as Aria's does (1, his): in a room whose foreground covers him (Sector 1's tube) it
  covers the word too (looked at: `build/test/soma-levelup/S-30.png`).
- The sparkles' angles are the station's own random ones; Aria's come from its own generator.
- More than one level from one kill: one sign (Aria makes one for the call; ASSUMED the same).
- A kill on the frame after another sign began restarts the sign (not measured in Aria).

### 8.6 The suite

Run as in 1.8, the tree as committed (VERIFIED, this session): 187 unit tests OK, 227 emulator checks PASS (the two new
ones), no FAIL, no SKIP. A first run without the early return of 8.2 failed `soma-weapon-gfx-mars-demo` alone (the lag).

## 9. The walk's blockers 3 to 6 of `m8-soma-pickups.md` 13.3, against the present figures (E13, third part)

`m8-orchestration.md` 9 gave lane E the blockers lane P's walk of round 2 found for the engine, to be walked again with
the figures of since (E7's balance, lane W's swings, E10's red souls). **Measured, nothing built**: what is left of
them is a route, a walker's aim or a decision for the lead, not an engine fault. Spike
`tools/spikes/soma-mode/blockers.py` (new); lane P's walk spike (`tools/spikes/soma-pickups/walk.py`, legs `s1c` and
`s2b`) on this branch's playtest image (`make samus-mode` at 6d4c261, SHA-1 d7cb68b70562f0b1ccddbdba1fe0b4bb278af999).

| Blocker (round 2) | Now (how measured) | Owner |
|---|---|---|
| 3. A Missile Geron costs 7 spears and about 12 s of waiting for MP | **3 spears, 34 MP: no wait** (80 MP). VERIFIED: the spike put a Geron (0x43, 30 health, mf stats) on the tube room's floor 7 blocks before him; three standing throws took 10, 10, 10 (E10: the spear is one missile), MP 80 to 46. At 1, 2, 3 and 5 blocks the throws passed over it (the spear's arc), and in leg `s1c` the round-2 walker threw 51 spears at 1/3's Geron without one meeting it (its throws are aimed for the old figures; lane P's round-3 walker alternates standing and jump throws for this, `soma/r3-p`) | the walker (lane P) |
| 4a. Sector 1 room 4's hatch stays shut; its stabilizer parasite takes nothing from his swing | The parasite (0x2B, 21 health) is weak to the charge beam, missiles, power bombs and the Screw Attack, not the plain beam (mf `sprite_data.c`, read): his ordinary swing is the plain beam and takes nothing, as Samus's plain beam takes nothing; the spear (a missile) takes 10 a hit through the same `attack_box` as the Geron's (INFERRED: 3 spears), and a heavy weapon's swing counts as the charged beam (lane W). A parasite put alone in the tube room went away by itself before any hit (not a measurement) | the walker: spear the parasite (lane P) |
| 4b. Sector 1 room 14's gate (0x16) is not opened from the east by his swing or spear | The gate opens when its switch, a secondary sprite with 1 health, dies; the switch is weak to the beam and bombs only (`WEAKNESS_BEAM_BOMBS`), and its box is 29 to 37 px beside the gate on the switch's side and 48 to 64 px over the gate's foot (mf `gate.c` `GateSwitchInit`, `sprite_data.c`, read); the gate itself is solid clipdata. So from the far side nothing reaches it, Samus's beam included, and the spear (a missile) never opens it; his swing (the beam) does once he is on the switch's side and the box reaches 48 px up, a jump's swing (INFERRED: not run) | the route (lane P): reach 1/14 from the switch's side |
| 5. Sector 2 room 0's shot block in the floor row at his feet is missed by every attack | Not changed: no attack of his reaches below his feet but Buer's wheels (8 px below them, `m8-soma-mode.md` 4), and Buer is the Sector 2 data room's soul, past this block. Samus's way is a shot aimed down from a jump (Fusion's diagonal aim) or a bomb; Aria's Soma has neither. Whether his swing's box reaches blocks as Aria's box or as stage 4's is the lead's open question (`m8-orchestration.md` 9, `m8-soma-weapons.md`) | the lead (the swing's reach on blocks), or a room edit |
| 6. At level 1 Sector 2's enemies nearly kill him (2/3: 320 to 4 HP) | **The same**: leg `s2b` (a room load into 2/3), 320 to 4 HP in about 1,000 frames, four touches of its Zoros (0x5A: 45 damage, mf stats) at 2 x 45 - 11 = 79 each (VERIFIED, the leg's HP trace: 320, 241, 162, 83, 4). E7 changed nothing for a new Soma (his DEF 11 is the old constant). Against Samus the touch is 45 of her 99 energy, 79 of his 320 HP: he survives four, she two. The walker walks into them without fighting (lane P's note: "does not fight what is in its way") | the walker (lane P); the figure is the lead's provisional rule (`m4-soma-life.md` 5) |

Not done: blocker 4b and 5 not walked with keys after the reading; 6's rule not changed (no decision). The LEVEL UP sign
(section 8) now stops the game for a second at each level a walk gains; whether the two legs gained one was not
recorded (their logs keep no level), and `soma-walk` passes with it (8.6). Nothing of `src/` changed for this section:
the image is section 8's, so the suite of 8.6 stands for it.
