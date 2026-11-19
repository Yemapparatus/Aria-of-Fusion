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
