# M4 Soma's fighting on the station: the swing, the red soul, his MP

> **After the integration (2026-11-11, `m3-heroes.md` section 7).** Merged with soma-life and sound: a hit is now
> Aria's flinch in place and a death ends a swing in progress (no blade is drawn through it; `soma-life` kills him in
> the middle of a swing and has the mutation `death-blade`); `Anim.pad` is this piece's alone again (soma-life's
> dying counter moved to `life.c`); his swing, jump, landing and hit make Aria's sounds. On the demo images
> themselves his swing while walking and his red soul are in `heroes` and `heroes-mars`. Checks of other pieces that
> walked him a fixed number of frames were shortened by two (his walk now ends with the slide).

Stage 4 of the hero ports, the piece "Soma's fighting on the station" (unit `src/soma`). The lead played the demo and
reported: "Soma has no end lag when swiping the knife while walking, he continues walking in a funky kinda moonwalk.
Trying to fire a red soul in the station fired a missile instead, and his MP count still corresponded to missiles."
(`00-lead-directives.md`, newest section).

Everything here ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`. **Nothing ran on hardware.** Claims
are tagged VERIFIED (how), INFERRED or ASSUMED. Addresses are vanilla. Frames are counted from the press: **P** is the
frame on which B (or UP+B) goes down. Scripts: `tools/spikes/soma-combat/` (`lab.py`, `aria_oam.py`, `spear.py`,
`probe_soul.py`, `headroom.py`); their outputs are under `build/soma-combat/` (git-ignored).

## 1. Result in one page

| The lead saw | Before (measured on the unchanged tree, 718e785) | Now |
|---|---|---|
| He keeps walking through a swing | With the direction held he moved 1.5 px on every one of the swing's 30 frames and on through the recovery animation, which played while he walked (the "moonwalk"): 61.5 px where Aria's Soma moves 5.25 px and stands. VERIFIED (`lab.py`, per-frame log; screenshot looked at) | Frame for frame Aria's: the walk slides to rest (1.5, 1.5, 1.25, 1.0, 0.75, 0.5, 0.25 px), he stands until P+28, walks again on P+29. VERIFIED by the check `soma-combat` against Aria's own Soma, three weapons |
| UP+B fired a missile | Fusion's normal missile (projectile type 10 in slot 0), 5 MP, **and one of Samus's missiles was spent** (10 to 9 in her `gEquipment`), on vanilla and mars-demo. VERIFIED (`probe_soul.py`) | The red soul equipped in his record. A new Soma has the Winged Skeleton (section 3.1): Aria's spear, drawn from Aria's graphics, 12 MP (Aria's cost), flying and turning as in Aria. No soul, or a soul not built: nothing, no MP. Nothing of Fusion's is fired; Samus's kit is untouched. VERIFIED (`soma-combat` B, D, E) |
| His MP "corresponded to missiles" | The MP number sits in Fusion's missile counter cell, went down 5 per missile, never came back. No other counter of hers was found on screen (section 4) | The number is his MP: Aria's cost per throw, 1 MP back every 64 frames up to his maximum (Aria's rate), and it does not move when her missile count does. VERIFIED (`soma-combat` C, D) |

Also changed, because the comparison with Aria showed them: letting go of the direction slides to rest as in Aria (on
the ground and in the air); a walk starts one frame later than the key, as in Aria; B swings crouched and in the air
with Aria's animations; the jump and landing animations are Aria's (50 or 11 rising, 12 falling, 13 landing).

Not done: section 7. The largest: only one red soul is built; blades are drawn only for the Knife's graphics; a
heavy or thrust swing that lands mid-air does not change to the ground animation as Aria does; guardian and passive
souls do nothing.

## 2. The swing

### 2.1 What Aria does (measured, room 03-23, Soma native on the same image)

`lab.py`, `aria_oam.py` and then the check itself, with the weapon a new game gives him (Knife, weapon 0) and one
weapon of each of the three classes the unit knows, put in his hands by writing Aria's equipped-weapon byte
(0x02013268): Short Sword 3 (class 0), Broadsword 18 (class 1), Spear 43 (class 2). Read per frame from Aria's player
entity (0x020004E4: position +0x40, velocity +0x48, state +0x0A, animation number +0x6D, entry +0x6E), OAM and OBJ
VRAM. All VERIFIED by those reads.

- **The attack state lasts exactly as long as the animation Aria plays for it**: N = the sum of that animation's own
  durations. State byte 1 on P .. P+N-1. On P+N the recovery animation's first frame shows and there is still no
  control. Control is back on P+N+1: a B press 26 or 27 frames after a Knife swing does nothing, one 28 frames after
  starts the next swing.

| Class (weapon measured) | Ground: animation, N | Air | Crouched | Recovery (standing / crouched) |
|---|---|---|---|---|
| 0 sword (Knife, Short Sword) | 4, 27 | 8, 27 | 6, 27 | 5 / 7 |
| 1 heavy (Broadsword) | 45, 31 | 47, 31 | 48, 29 | 5 / 7 |
| 2 thrust (Spear) | 66, 33 | 67, 33 | 68, 33 | 72 / 7 |

- **A walk.** Aria moves by the velocity stored the frame before (the first frame of a walk stores -1.5 px/frame and
  moves nothing). The press frame keeps the velocity; from P+1 it falls by 0.25 px/frame. Displacement: P 1.5, P+1
  1.5, then 1.25, 1.0, 0.75, 0.5, 0.25, then nothing. With the direction held throughout he starts walking again on
  P+N+1 (velocity stored, walk-start animation 26) and moves from P+N+2. The opposite direction held does not turn
  him until then (turn animation 24 on P+N+1).
- Letting go of the direction outside a swing is the same slide (1.5, 1.25, ... 0.25), on the ground and in the air.
- **A jump.** A pressed during a ground swing does nothing. A swing started in the air keeps his motion (1.5 px/frame
  with the direction held, the fall unchanged) and ends in the air after N frames (the falling animation 12 follows,
  no recovery). A sword-class swing that lands is over at once (landing animation, no weapon); a heavy or thrust
  swing that lands goes on with the ground animation part-way through (heavy: entry 4 seen once; rule not measured).
- **A crouch.** DOWN+B swings crouched; he stays crouched to P+N whether DOWN is held or not; then the crouch
  recovery 7 plays (19 frames) or, with DOWN let go, he stands up from P+N+1.
- **Frames drawn.** The body frame follows the animation entries; the recovery animations, the turn (24), crouching
  down (9), standing up (10) and the landing (13) each show one frame longer than their durations sum to; the walk
  start (26) does not.
- **The blade (Knife), facing left, relative to his body's first OAM part:** nothing on P; from P+1 a 16x16 at
  (42, 11); from P+4 a 32x8 at (28, 17); from P+6 at (-10, 15); from P+9 at (-15, 17); from P+15 a 16x8 at (11, 20);
  from P+20 at (33, 20); gone on P+27. The same in the air; crouched 13 px lower. (The table the unit had was counted
  from 3 frames after the press and then stretched over 30 frames: the blade and the body were out of step.)

### 2.2 What the unit did, and does now

Before: B (only standing or in the air, never crouched) started a 30, 34 or 36 frame swing by class; movement input
was read as if nothing were happening; the weapon was always Aria's weapon 0 (the selector byte was only ever written
by tests); every class drew animation 4 and the Knife's blade.

Now (`src/soma/combat.c`, new; edits inside `soma_update`, `swing_start`, `swing_step`, `swing_box` in `soma.c`,
`choose`, `step`, `sa_hero_draw` and others in `soma_gfx.c`):

- The attack state of 2.1: N read from Aria's own animation data at run time (`sa_aria_anim_list`), the animation
  chosen by the weapon's class and his stance, control back on P+N+1, the slide instead of the walk, no turn, jump or
  crouch change on the ground, his motion kept in the air, a sword-class air swing ended by landing, crouched swings.
- **The weapon is the one equipped in his record** (Aria's player block +0x0C, cvaos `ewram.h`), read once per
  start-up by `sc_resolve()` (one call added to `hero.c`'s `soma_resolve`). Class and ATK come from Aria's weapon
  table as before. VERIFIED: with the Broadsword or the Spear in the record the station plays animations 45 and 66
  with Aria's N, frame for frame (`soma-combat` B). Without a valid record he has the Knife.
- Movement follows Aria's order: each frame moves by the velocity the frame before stored, and letting go slides.
  This applies to every horizontal move (walk, slide, back-dash, knockback are each one frame later than before; their
  distances are unchanged, INFERRED from the code; the slide to rest is applied after ordinary and attack frames only).
- The hit window keeps the old per-class start and end frames, cut at N; the box is 13 px lower when crouched.

### 2.3 Not matched

- **Blades.** The unit holds one weapon sheet, Aria's weapon graphics 4 (Knife, Baselard). The blade is drawn only
  for a sword-class weapon with those graphics. Every other weapon swings with his body's right animation and timing
  and **no blade drawn** (it still hits): their sheets and per-frame offsets are not in the unit.
- **Heavy and thrust swings that land** keep playing the air animation (Aria changes to the ground one).
- **The fall is not Aria's.** Aria's fall starts slowly (downward speed 0.16, 0.16, 0.16, 0.19, 0.23, 0.28, 0.35
  px/frame ... measured after a ceiling hit) where the unit applies a constant 0.227 px/frame^2. Found while
  comparing air swings; not repaired (the jump arc is outside this piece). The check therefore compares air blocks
  only up to the frame before either world lands.
- Back-dash or slide pressed during a swing: Aria not measured; the unit ignores both until the state ends.
- Classes 3 to 5 (fist, gun, whip) still borrow the sword class.

## 3. The red soul

### 3.1 A new Soma has a soul

The brief for this piece assumed a new Soma has no red soul. **Measured otherwise:** after New with SOMA on this
image Aria's equipped-red-soul byte (0x02013269) is 1, the Winged Skeleton, and UP+B in the castle throws its spear
for 12 MP (80 to 68). VERIFIED (`lab.py`: state byte 2, animation 22, two new entities, MP; screenshot looked at). So
the lead did have a red soul on the station, and the missile stood in for this spear.

### 3.2 Aria's spear (measured)

`spear.py`, `aria_oam.py`, VERIFIED by reads of the entity, OAM and VRAM:

- Cost 12 MP, at most 6 out at once, multiplier 45: Aria's red soul record 1 (table 0x080E1598, 16 bytes each: +6
  cost, +8 most at once, +0xA multiplier; DSVEdit's field names).
- Soma: state 2 and animation 22 for 23 frames (P .. P+22), no movement; P+23 still no control; then free.
- The projectile entity appears on P at 12 px in front of his whole-pixel x and 27 px above his feet, 4 px/frame,
  vertical speed -1 px/frame growing by 0.125 px/frame each frame. It stops where its centre comes within 5 px of
  the ground (28 frames in 03-23), stays 34 frames (drawn 2 frames, then every other frame) and is gone.
- Drawing: one **rotated** 32x32 OAM entry (OBJ palette row 2), first shown on P+1 centred on the entity's place of
  the frame before. Its matrix turns one unit of 1/256 turn per frame, from 7 units above level on P+1 through level
  on P+8, and is mirrored for a throw to the left (the drawing points right). The values are floor(256 x sin) and
  floor(256 x cos) of that angle.
- Graphics: the cell at column 12 of a 16 x 4 tile sheet found uncompressed in the ROM at 0x081CC0C8 (by matching
  Aria's VRAM tiles; rows 0 and 3 of the cell are empty), colours at 0x0820B048.

### 3.3 On the station now

UP+B, standing or in the air, not crouched, outside an attack state:

- The soul is the one in his record (+0x0D). 0, or any soul but the Winged Skeleton: nothing happens, no MP.
- Winged Skeleton: cost and limit read from Aria's table; refused without the MP. Attack state of 23 frames with
  animation 22 as above. The spear flies as measured, stops at Fusion's solid ground or wall by the same 5 px rule,
  blinks 34 frames. Drawn from Aria's sheet (8 tiles copied to OBJ tiles 0x80-0x83 and 0xA0-0xA3 while a spear is
  out), Aria's colours in OBJ row 2 through Fusion's Samus palette buffer (so Fusion's fades reach it), as a rotated
  double-sized 32x16 entry (the cell's two middle rows; the same pixels on screen) with Aria's matrix.
- Against Fusion's world it counts as a missile, as the old thrown soul did (`port-soma-weapons.md`): sprites need
  the missile weakness bit; one hit per sprite per spear and it flies on; blocks and hatches get `CAA_MISSILE` at
  its point each frame. **Strength: Aria's multiplier for the soul (45) through the unit's scale** (`numbers.h`
  K = 10, remainder kept per sprite slot with the swings'): 4.5 Fusion health per hit, where the old missile did 10.
  ASSUMED stand-in: Aria's real red-soul damage rule (with INT and the enemy's DEF) was not measured, exactly as the
  swing uses bare ATK. **Not run against a Fusion enemy or a missile block** (the code path is the swing's; the tube
  room and save room have neither in reach). INFERRED working, not VERIFIED.

**A fault of mine found by looking.** The first version drew the spear with a flip bit, and the first version of the
check compared flip bits: it passed while the screenshot showed the spear flying butt first. Aria's entry is a
rotated sprite, whose flip bits are part of the matrix number. The check now compares the matrix of every frame, and
the mutation `spear-back` (the mirrored matrix) fails it.

### 3.4 Souls done and not done

| | Status |
|---|---|
| Red soul 1, Winged Skeleton | built (above) |
| Red souls 2 to 55 | not built: UP+B does nothing and costs nothing. The next the player meets are Bat (2), Skeleton (3), Zombie Soldier (9), Axe Armor (5), by Aria's table order and early areas (ASSUMED order of meeting) |
| Blue (guardian) souls, R | nothing happens on the station, before and now: R is not read by the unit (VERIFIED: 30 frames of R, and R+B, change nothing but start a swing on B) |
| Yellow (passive) souls | not applied: his stats on the station are the unit's fixed numbers |
| Ability souls | double jump is still not granted (the record's soul bits are not read) |

## 4. His MP

What was looked at on mars-demo and vanilla on the unchanged tree (`probe_soul.py`: its per-frame log on both bases,
and the HUD strips of seven of its mars-demo screenshots):
with R held, R+B, SELECT, DOWN in the air, L, UP+B: the HUD shows "HP 320" and "MP nn" in the missile counter's cell
and nothing else of Samus's; no power-bomb counter, no highlight; her weapon-highlight byte stays 0 and no Fusion
projectile appears except the UP+B missile. VERIFIED. So what the lead saw was the number itself behaving as a
missile count: in the missile cell, 5 less per missile, never refilling; and behind it her own missile count dropping
with each throw.

Now: Aria's cost per throw; 1 MP back every 64 frames while below his maximum (the record's max MP; measured in Aria:
68 to 80 in 12 x 64 frames, the tick period measured again by the check in each run); never past the maximum. The HUD
cell changes exactly when his MP does and not when her missile count is changed behind his back. VERIFIED
(`soma-combat` C, D, both bases).

Not looked at: the HUD after a refill and in a recharge room (another builder's piece), after a room change (the
`soma-visitor` screenshots of the next room were not re-read by me), during a ride (covered for the label and HP tiles
by `soma-elevator`, which passes; its MP cell is not compared there).

Buttons, on vanilla and mars-demo, after the change (`soma-combat` D): R 30 frames, R+B, SELECT, DOWN in the air,
R+DOWN, L, UP+B, with her missiles and power bombs set to marks (37/50, 3/9): her `gEquipment` byte for byte
unchanged, no Fusion projectile slot ever in use, her highlight byte 0, no power-bomb counter entry in OAM. While
Samus's own code carries his body (elevator, pads, the loading pose) her input handling runs; whether B or R does
anything there was **not tested**.

## 5. The check, and its mutations

`tools/emu_checks/soma_combat.py`: `soma-combat` (vanilla) and `soma-combat-mars-demo`. One tracer session each
(under a minute, 140,750 chip stores, 0 violations). The reference is never our own record: Aria's Soma is measured first
in the same session (the Knife's full script of 14 blocks, the Broadsword's and the Spear's of 3), then the same
presses run on the station with that weapon and soul in his record, and every frame is compared: displacement, the 64
tiles of his body in OBJ VRAM, the blade's OAM entry and pixels, the soul's entry, matrix, pixels and colours, the MP
spent, the MP tick period. Blocks and what else it asserts: the module's docstring.

| Mutation (`SOMA_COMBAT_MUTATE`, a build define of the unit) | Result |
|---|---|
| `walk-on`: the attack state does not hold him (the old fault) | FAIL, 5 problems: displacement differs on 27 of 86 frames of the Knife's walk block (31 and 33 for the other two weapons), and the turn block. VERIFIED |
| `missile`: UP+B is Fusion's missile for 5 MP again | FAIL, 14 problems: no soul drawn, cost 5 against 12, a Fusion projectile slot in use on 33 frame-slots, **Samus's missiles 37 to 36**, the no-soul cases fire. VERIFIED |
| `no-regen`: no MP comes back | FAIL, 1 problem (no tick on the station, 64 frames in the castle). VERIFIED |
| `spear-back`: the spear's matrix mirrored | FAIL, 2 problems (the matrix of every flight frame, both throws). VERIFIED |

What the check does not compare, and why: the first frame of each block's body tiles (it shows the idle animation,
whose phase the wait before left differently); air blocks after the first landing in either world (2.3); the body in
the `air-let-go` block (the two rooms' ceilings differ: Aria's 03-23 stops a jump at 38 px, the station's save room
does not); the soul after the two rooms stop it at different places, beyond "the same blinking for the same 34
frames"; the heavy and thrust blades (not built). The station's swings run in Sector 1's tube room, the air blocks in
its save room (a whole jump fits there; in the tube room he hits the ceiling after 4 px).

`tools/emu_checks/soma_visitor.py` changed in four assertions: it wrote MP 45 and 33 into his record and expected
those exact numbers hundreds of frames later; MP now comes back, so D, E, F and G compare with the MP he had when
saved or when he left, inside a bound.

## 6. Screenshots looked at

All under `build/` (git-ignored; the check writes its own again on every run as `A-aria-*.png`, `B-fusion-*.png`,
`D-after-controls.png`).

- Unchanged tree, vanilla, walk into a swing (`build/soma-combat/m-w0/fusion-walk-hold-08.png`): Soma mid-swing in the
  tube room, already well right of where the swing began. The castle at the same frame
  (`aria-walk-hold-08.png`): Soma mid-swing, still where he pressed.
- Unchanged tree, mars-demo, HUD strips (`probe-base-md/hud-montage.png`, seven moments): "HP 320", "MP 80" then
  "MP 75" in the missile cell, MARS's minimap; nothing else. `hud-soul-rest-12.png`: Soma at the left, Fusion's blue
  missile rings bursting on the hatch.
- After: the walk block at frames 19, 24, 30, 44, 52, castle over station (`walk-montage.png`, from the check's
  shots): in both worlds he walks, winds up, has the blade out, recovers, and stands in the same place from 24 to 44.
- After: the spear. First version (`zoom3.png`, crop of the check's station shot): white head on the left while flying
  right: backwards. Repaired version, save room (`dbg-spear.png`, `zoom6.png`): the spear ahead of him, head first,
  tilted down as it falls, in Aria's colours; Aria's own at the same phase (`A-aria-soul-08.png` crop): the same
  spear, mirrored.
- After, mars-demo (`chk/soma-combat-mars-demo/D-after-controls.png`): "HP 320  MP 69", no missile or power-bomb
  counter, after R, R+B, SELECT, DOWN in the air, L and a throw.

- After, the final check run (`build/test-all/soma-combat/`, montage `final1.png`, castle over station): the crouched
  swing with the blade low in both worlds; the swing in the air (the station's in the save room); the throw at 8 and
  24 frames, the spear leaving level and then tilted down, in both worlds. Seen at montage size only.

Not looked at: the stopped spear blinking; a heavy or thrust swing; any of it on mars-demo beyond the one shot above.

## 7. Not done, not verified

- Red souls other than the Winged Skeleton; guardian, passive and ability souls (3.4).
- The spear against a real Fusion enemy, a missile block or a hatch (3.3). Its hit box is ASSUMED from the drawing.
- Blades for any weapon but the Knife's graphics; the landing change of heavy and thrust swings; Aria's fall (2.3).
- Item 4 of the brief (moves that borrow the nearest animation): the jump and landing animations were corrected on
  the way; **slide still draws the crouch and back-dash the walk stop**; Aria's own animations for them were not
  measured.
- Cancels (back-dash, slide, a hit) during a swing in Aria: not measured. A hit ends the unit's attack state.
- UP+B crouched, and a throw in the air that lands, in Aria: not measured (the unit refuses the first and carries on
  the second as a ground throw).
- `SOMA_FRESH_MP` is 120 in `numbers.h`; a new Soma's MP in Aria is 80 (VERIFIED). Left alone: it only matters for a
  visit with no record, and `soma-visitor` asserts the 120. For the owner of `numbers.h`.
- The mars base alone (`mars`, without the demo seed) was run only through the existing `soma-*-mars` checks.
- OBJ tiles 0x80-0x83 and 0xA0-0xA3 hold Samus's beam graphics; they are overwritten while a spear is out and not put
  back. Harmless while a start-up of Fusion reloads them before Samus plays (every crossing today); **a swap in
  place would have to reload them**. OBJ palette row 2 likewise.
- OAM matrices 26 to 31 are used for spears (ASSUMED free: no Fusion sprite was seen using a matrix that high).
- IWRAM 0x03006200-0x030062BF is ASSUMED free on the unit's existing evidence; not re-measured with a canary.
- Speed: one more 64-word copy per VBlank while a spear is out and a few dozen instructions per frame; not measured.
- Hardware: nothing.

## 8. Decisions made here, for the lead to overrule

1. **A walk now starts one frame after the key and stops with Aria's slide**, everywhere on the station, because
   that is what Aria does and the swing's slide is the same rule. Against: it changes the feel of all his movement,
   not only the swing.
2. **UP+B with no soul, or a soul not built, does nothing** (the brief's rule). Aria itself was not measured with
   no soul equipped (it may swing).
3. **The spear's strength is Aria's multiplier 45 over K = 10** (4.5 per hit against the old missile's 10), and it
   **counts as a missile** for weaknesses, blocks and hatches, as the old soul did. A real damage rule needs the lead.
4. **No blade is drawn for weapons whose graphics the unit lacks**, rather than the Knife's blade on every weapon.
5. **MP regenerates on the station at Aria's base rate.** If the lead wants MP scarce on the station, the rate is one
   line (`sc_mp_regen`).
6. **The check's reference room is 03-23**, reached by the test unit's hand-over; the station's are the tube room and
   the save room.
7. `soma_visitor.py` was edited (section 5) rather than its MP figures kept by switching regeneration off in tests.

## 9. For the merge

- Files: `src/soma/combat.c` (new), `soma.c`, `soma_gfx.c`, `hero.c` (two lines: an extern and one call at the end of
  `soma_resolve`'s Soma branch), `symbols.txt` (one block of three Aria symbols at the end),
  `tools/emu_checks/soma_combat.py` (new), `tools/emu_checks/soma_visitor.py` (four assertions),
  `tools/spikes/soma-combat/` (five new scripts), this page. **No patch site added or changed** (`patches.json`
  untouched), no kernel or Fusion-unit change.
- RAM: IWRAM 0x03006200-0x030062BF (`struct Cmb`). The unit's older state is unchanged in layout; `W.t` (0x03006043)
  and `S.attack` (0x0300601A) now count 1 on the press frame (they were 2), `A.pad` (0x0300607B) is now the
  "one frame after the last entry" mark.
- `soma.c` edits that another builder of the same file may meet: in `soma_update` the lines after `x = S.x; y = S.y;`
  (`pv`, `locked`), the knock branch (two calls added), the frozen block (two lines), a new branch before the slide
  branch, the whole ordinary branch (rewritten in place), the horizontal move block (moves by `pv`), the landing
  lines of the vertical block (a call on landing). `soul_throw` is gone (its Fusion missile survives only under the
  mutation define). `soma_set_pose` is untouched.
- `soma_gfx.c`: `play`, `anim_done`, `step`, `choose` (attack, air, landing and recovery branches; `moving` now means
  walking speed or more), the `SWING` table and the blade block of `sa_hero_draw`, one call each in
  `sa_hero_transfer` and `soma_update_graphics` (palette row 2 while a spear is out, length 96).
- Whoever repairs his hurt animation or death should know: a hit calls `sc_cancel()`; the dying path sets `W.t = 0`
  but does not clear the attack state (it runs out by itself in at most 34 frames while Samus's code has the body).
- What the shared documents should say: `m3-heroes.md` section 5, Soma on the station: his swing, crouched and air
  swings, the Winged Skeleton's spear and his MP are Aria's (this page); the weapon and red soul come from his
  record; other souls do nothing. `m3-soma-in-fusion.md` section 4: "thrown soul (5 MP)" is now the record's red
  soul; MP regenerates; `numbers.h` `SOMA_SOUL_MP` is unused. `CLAUDE.md` and `README.md`: two more emulator checks
  (`soma-combat`, `soma-combat-mars-demo`). `docs/README.md`: index this page.

## 10. Independent verification (2026-11-11)

By a verifier who built none of it, on the branch `stage4/integration` at a4afe8d, against the lead's own words.
Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`; **nothing ran on hardware and nobody
listened**. The demo images were rebuilt from the tree first and had the integrator's SHA-1s (`make demo`
b22e2818..., `make demo-mars` 088c98c6...). VERIFIED. Probe scripts, logs and pictures are scratch under
`build/verify-soma/` (git-ignored, not part of the repository); each sentence below that says "looked at" means a
screenshot or a sheet of frames was read by eye. Two other verifiers changed `src/samus` in the same tree while this
ran, so the image hashes after this section's repairs are not stable figures and are not given.

### 10.1 The lead's three faults

Reproduced first on the images of before stage 4 (`build/stage4-baseline/`, both bases, New as SOMA, the castle's
save room, LEFT out into the tube room, real keys), then looked for on the rebuilt demo images. All VERIFIED.

| The lead's words | Before stage 4, both bases | Now, both demo images |
|---|---|---|
| "no end lag ... a funky kinda moonwalk" | RIGHT held, B: 1.5 px on every one of the 30 frames of the swing and on, blade out (45 px in 30 frames; sheet looked at) | LEFT held, B in 1/41: 1.5, 1.5, 1.25, 1.0, 0.75, 0.5, 0.25 px, then he stands until the swing's 28th frame and walks again from the 30th (sheet looked at). `soma-combat` and `soma-combat-mars-demo` pass; their mutation `walk-on` fails |
| "fired a missile instead" | UP+B: Fusion projectile type 10, **Samus's missiles 10 to 9** | The Winged Skeleton's spear (looked at beside Aria's own), no projectile slot of Fusion's in use, Samus's `gEquipment` unchanged over every probe. Standing, in the air, out of a walk; a throw with 6 MP left is refused. Mutation `missile` fails |
| "his MP count still corresponded to missiles" | 80 to 75 a throw, still 75 after 400 idle frames | 12 MP a throw, 1 back every 64 frames; unchanged by R, SELECT, L, R+B and by anything of Samus's. Mutation `no-regen` fails |

### 10.2 Faults found by playing him on the demo, and repaired

Each was on both demo images, none was known to a check, and each is something the lead would see within a minute of
Soma's arrival, because in the new demo world he always arrives by Sector 1's elevator. The new check
`soma-carried` / `soma-carried-mars-demo` (`tools/emu_checks/soma_carried.py`, on exactly the demo images, real
keys from New) asserts all four and fails without each repair (its three mutations, run on both bases).

| What was seen (looked at) | Cause | Repair | Proof |
|---|---|---|---|
| **He hung in his falling pose through the whole ride into Sector 1** (about 265 frames) **and on the platform until a direction was pressed**; the same on the save pad after a Continue | While Samus's code carries his body `soma_update` does not run; the drawing read his own state, which is zero after a start-up of Fusion, and zero reads as "in the air" | `soma_gfx.c` `choose`: carried (`S.ride`) or not yet seeded, he plays the standing animation | `soma-carried` A: on each of the 295 frames of the ride and 40 of the facing pose his body's 64 tiles are one of the three pictures Aria's own Soma showed standing in 00-00 in the same session. Mutation `ride-air`: 295 of 295 frames fail |
| **A pad that took him in mid-swing kept the blade out, the swing frozen, for as long as it had him** (a navigation briefing and the facing pose after it); in mid-walk he walked on the spot | The same hand-over: the attack state and the walk were frozen at the frame the pad took him | `soma.c` `carried_begin` (at an elevator's start and at a pad's request): the attack state ends, spears in flight go (`combat.c` `sc_souls_clear`); and the standing animation above | `soma-carried` D: the navigation pad of 1/2 takes him 20 frames into a swing; on the next 60 frames no blade entry and a standing picture. Mutation `ride-air`: blade on 59 frames |
| **UP+B on the elevator platform fired Samus's beam** (three of her shots on mars-demo, one on vanilla) as the ride began. UP+B is the red soul's keys | On the frame a ride starts her standing handler runs with the frame's input and reads B as her fire button | `soma.c` `carried_update`: her update is called without B, R and SELECT whenever she carries him; the input words are put back after the call | `soma-carried` B: no projectile slot of Fusion's in use on the 40 frames after UP+B, and the ride starts. Mutation `ride-keys`: a projectile on 17 (vanilla) and 24 (mars-demo) of 40 frames |
| **At every door he walked on the spot through the transition** (79 frames on mars-demo, 101 on vanilla: 17 or 18 different frames of the walk, no movement) | His animation was stepped by the drawing routine, which Fusion also calls during a door transition | `soma_gfx.c` `sa_hero_draw`: the animation is chosen and stepped only in play (`gSubGameMode1` 2, a new line in `symbols.txt`) or in the dying pose | `soma-carried` C against the game itself: Fusion's own Samus, on the same image through the same door, stays on one animation frame (session S); he may show no more. Mutation `door-walk`: 18 frames |

Before the repairs the 22 checks touching this area passed (the Soma unit's 17, `heroes`, `heroes-mars`,
`samus-native-fusion` on three bases) and 14 of their mutations failed as they must (`soma-combat` walk-on, missile,
no-regen, spear-back; `soma-life` suit-damage, death-stage0, death-stand, no-refill, no-kit-record, death-blade;
`hero-sound-soma` soma-mute and soma-wrong; `soma-elevator` hud-late; `soma-native` switch-on). After the repairs:
the same 22 and the two new ones pass, `make test-unit` 164 OK, `python3 tools/patchspec.py check` exit 0, and the
whole suite run into a folder of its own (`python3 tools/test_emu.py --out build/verify-soma/test-all --jobs 4`)
gave 106 of 106 PASS on the tree as it then was, the other verifiers' changes included. VERIFIED. With Samus as the hero none of the four runs (every changed line
is behind the unit's switch or in a routine only Soma's branch calls). INFERRED from the code, and see 10.5.

### 10.3 Looked at and found right (demo images, real keys unless said)

- **A real recharge room** (1/11, one door past the save room; the builders had found none): the pad takes him, HP
  100 to 320 and MP 14 to 80 in under 30 frames, Samus's `gEquipment` unchanged, "Weapons and energy fully restored"
  (looked at). Both bases. VERIFIED.
- **Real enemies** (the zombies of 1/0, two doors further): a touch is the sprite's own figure 16 on both bases (what
  it costs an unsuited Samus on the vanilla demo, measured in the same room: 16; a suited Samus on mars-demo loses
  1) and costs him 21 HP; he flinches in place and flashes (sheet looked at); the zombie hits again every 60
  frames while he stands in it. Four swings of the Knife kill one (0.5 a swing against health 2).
- **A real X parasite** (yellow, from that zombie): +30 HP, Samus's kit unchanged. The yellow striped block seen at
  his feet as it is absorbed is Fusion's own picture (the same frames with Samus as the hero, looked at side by
  side); Samus's absorbing flash is not shown on him.
- **His death by a zombie** (HP 5): Aria's frames, only him on black, then white, about 229 frames to game mode 8, back on
  the pad with the saved HP (sheet of every sixth frame looked at). **In mid-air** (the room made cold by a poke, as
  `heroes` does it): he stays at the height he died at; on the black screen it reads as lying (looked at).
- **A real tank** (the power bomb tank of 1/39; the room is out of his reach on foot, so his position was written
  twice to get there; the touch, the message and the save are real): Samus's power bombs 10/10 to 12/12 four frames
  after the touch, his HP and MP unchanged, MARS's message shown; after a station save the chip holds a valid Samus
  record with 12/12 (writer 0xF0). mars-demo only. VERIFIED. This is the Reading "a station tank goes to Samus's
  kit, whoever touched it".
- **MP and HP across things**: a station save holds them (111 / 40), a power cycle and Continue gives them back, a
  ride to the castle carries them (49 there 50), a castle figure (21) comes back down. The HUD shows his number
  throughout (mailbox read at each step; screenshots looked at).
- **The other buttons**: in the facing pose after a ride B, R, R+B, SELECT, A, L, UP, DOWN do nothing and nothing of
  Samus's appears; during a ride the same; a swing on the platform is an ordinary swing. START opens MARS's map
  screen; its STATUS page shows Samus (known).
- **His sounds**, by the unit's counters on the demo image: the weapon's sound at each swing, a voice at swings 1
  and 7, the jump, the landing, hit and voice 407 at his death; none refused or lost.
- **Samus as the hero** on the same route (ride in, three rooms, the recharge pad, 1/0, shots, a missile, a bomb,
  the map screen; 3,275 frames a run), an image with the hero units against one without, same keys: her block, her
  equipment, the sprites, the projectiles, OAM, the palettes and OBJ VRAM are equal at every one of 110 checkpoints
  (mars-demo; on vanilla at every checkpoint up to her death at frame 2,400, which comes on the same frame). One
  difference: **each start-up of Fusion takes one frame longer with the hero units**, so effects that blink by
  Fusion's free-running frame counter (the minimap's marker, hatch lights) are a frame out of phase on 40 of 3,254
  pictures (4 to 8 pixels each; three of them looked at). VERIFIED.

### 10.4 Faults found and not repaired

1. **UP+B with no red soul.** Measured in Aria (soul byte 0 in the statue room): he swings his weapon. On the station
   it does nothing. `soma-combat` E asserts "nothing", which is the brief's rule, not the game's. With an unbuilt
   soul (the Bat was put in his record in the castle: 4 MP a throw there) UP+B is dead on the station, as section 3.4
   says.
2. **MARS's "Warp to start"** (map screen, L, YES) puts either hero in the Main Deck's docking bay (0/0) beside
   Samus's ship: outside the demo's world, with no crossing and nothing of the kernel involved. Soma stays Soma.
   Looked at. Not this unit's; for whoever owns the world.
3. On the elevator platform UP+B rides and throws nothing (UP is taken as the ride). A design question.
4. Fusion's sprites flash Samus when she absorbs an X; he does not flash (his palette takes none of Fusion's
   effects but the invincibility blink).
5. He is hit again every 60 frames by an enemy he stands in, for as long as he stands there: the flinch does not
   move him out (decision 1 of `m4-soma-life.md`), where Fusion throws Samus clear.
6. A spear or a swing in progress at the very frame of a door transition was not staged (INFERRED: it stands still
   through the transition and goes on in the next room).

### 10.5 Not checked

A death by a projectile, and one while a pad or an elevator has him; green and red X, a Core-X; a real heated or
cold room; any boss; the save pad and the recharge pad are not in `soma-carried` (the same hand-over as the
navigation pad; looked at only); the bare `mars` base beyond the unit checks; MARS's hint screen and Fusion's
briefing with Soma were not followed to their end (the vanilla briefing is the known open fault); `soma-carried`
proves the four repairs with Soma as the hero only: that they leave Samus's play alone is the comparison of 10.3,
which was run after them on mars-demo and vanilla, once.
