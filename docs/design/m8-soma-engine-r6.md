# M8 lane E, round 6: the engine pieces (2026-11-20)

Round 6 of the Soma mode (`m8-orchestration.md` 14.3, lane E's row; the lead's answers of 2026-11-20,
`00-lead-directives.md` "round 6's questions answered"). Lane E, in its own worktree (branch
`worktree-agent-af3558a46e2db4a53`, from `m1/crossing-prototype` at de4fd15 with lane I's round-6 integration
`claude/r6-integration-269128` at 0c72e10 and lane O2's `claude/r6-blue-souls-905f04` at 0042bc9 merged in). Each piece
was measured in Aria first, then built, with a check step and a mutation define that makes it fail. Addresses are
vanilla unless labelled.

## 1. The back-dash, as in Aria

The lead (2026-11-20): "In Aria, red souls can't be backdash cancelled, however, if a red soul is used in-mid air, the
player can cancel the landing lag by backdashing upon landing. Implement this as in Aria".

### 1.1 Aria, measured

`tools/spikes/soma-mode/air_throw_land.py` (new): the soma-combat lab's image, New as Soma, every ability soul given, the
soul given and equipped, a hand-over to the castle room 03-23; a jump, UP+B on a frame of the jump, then one key on a
frame counted from the landing. Per frame his state (+0x0A), substate, counter, flags (+0x10), animation, place.
VERIFIED, this session:

- **On the ground a throw takes no L** (round 5's measurement, `m8-soma-engine-r5.md` 14: the spear, Mandragora, the
  Merman and the Skeleton's bone each run state 2 on frames 0-22 and every L in it is lost).
- **An air throw is state 2 with animation 49** (not 22) for its 23 frames, as long as he is in the air (thrown on jump
  frame 10 of a full jump: state 2 on frames 10-32, then 12).
- **The landing ends it on the landing frame**, whatever is left of it: thrown 2, 18, 20 frames before the landing,
  state 2 runs to the frame before and the landing frame is state 0 with the landing animation 13 (the same 13 for 38
  frames as a landing without a throw), flags 0x08100000 in both. With UP held through the landing it shows the stand
  (0), as any landing with UP held does (`m8-soma-engine-r3.md` 5).
- **The landing takes every key on its own frame**: L there starts the back-dash on that frame (animation 21, flag
  0x10000000: Aria's ordinary back-dash of state 0); B the ground swing (state 1, animation 4); A a jump; a direction a
  walk (the turn, 24). L on the frame before the landing (still in the throw, in the air) does nothing (no back-dash; the
  Hippogryph neither, though owned). The same with the spear (Winged Skeleton), the Skeleton's bone and Mandragora; a
  double jump's higher landing the same (no hard landing at that height). Lane O5 found the same for Balore
  (`m8-soma-souls.md` 40.31).
- So in Aria there is **no landing lag after an air throw**: the landing cuts the throw short, and the back-dash (or any
  other move) can start on the landing frame. The lag the lead met on the station was the station's own: its air throw
  went on after the landing as a ground throw for the rest of its 23 frames (`combat.c` `sc_landed`, ASSUMED there since
  stage 4, never measured), holding him on the ground; round 5 had let L cancel that (the ground throw, kind 4).

Aria's code (cvaos, read): state 2's handler (0x0801C6D8) has no landing test of its own (its end is the animation's,
flag 0x200000); the landing comes from the player's collision after it. Not decoded further: the measurement is what
the station follows.

### 1.2 Built (`combat.c`, `soma.c`)

- `sc_bd_cancel()`: a throw takes no L again (kind 1 only, as round 3 built it). Round 5's rule (kind 4 on the swing's
  frames) is only under the mutation define `SOMA_MUT_BDC_THROW_ON`.
- `sc_landed()`: a throw (kind 4 or 5) that is running when he lands ends there (clock 0, kind 0), unless a body soul's
  pose holds him (lane O5's own landing rule in `soma.c` runs first; struct Body +0). It returns 1 then. The soul thrown
  flies on. Before: kind 5 became kind 4 and ran on (now only under `SOMA_MUT_THROW_LAND_ON`).
- `soma.c`, the landing: when `sc_landed` ended a throw, the landing frame is his standing path as an ordinary landing's
  is (`up_step`), so UP held through it shows the stand, not 13.
- From the next frame the attack state is over, so his keys are taken as on any frame on the ground: L is the ordinary
  back-dash (`bd_wanted`, 3.59375 px), B a swing, A a jump, a direction a walk.

**The landing frame.** The station lands a frame earlier than Aria from the same speeds and reads his keys before his
fall lands him (stage 4, `m4-soma-combat.md` 2.3; `m8-soma-engine-r3.md` 1.7). So the frame on which L starts the
back-dash is Aria's own landing frame in both worlds (VERIFIED, `air-throw-l`), and on the station's landing frame (one
before) he already shows the landing with no throw. INFERRED: a jump whose landing falls on the same frame in both
worlds would lose an L on that frame on the station; none was seen.

### 1.3 The check: `soma-bdcancel` (and `-mars-demo`)

`throw-8` is held to Aria's again: the station's ground throw takes no L on frame 8 (round 5's `STATION_RULE` is gone).
Five new trials, run in the castle (03-23) and in the station's save room, a short jump (A held 6 frames: 03-23's
ceiling stops a full one at 38.5 px) with the spear thrown on frame 10:

| Trial | Keys after the throw | Castle (held to the measurement) | Station |
|---|---|---|---|
| `air-throw` | none | 49 and state 2 on 10-29, landing 30: state 0, 13 | lands 29 with 13 and no throw; equal from 30 |
| `air-throw-l` | L on 30 | the back-dash from 30 | the back-dash from 30: animation, sound, travel |
| `air-throw-l29` | L on 29 | nothing | nothing |
| `air-throw-b` | B on 30 | the swing (state 1) from 30 | the swing from 30: animation, box |
| `air-throw-up` | thrown on 27, UP held to 30 | the stand (0) on 30 | the stand on 29 and after |

Every frame is compared (animation, attack state, weapon box, blade, travel, the back-dash's sound) but the station's
own landing frame when it is the castle's frame before, on which the station must show the landing (or the stand) with
its throw over. VERIFIED, this session: `soma-bdcancel` PASS and `soma-bdcancel-mars-demo` PASS (about 25 s each).

Mutations (`SOMA_BDC_MUTATE`), each FAIL (VERIFIED, `build/mut-e6-<name>/`):

| Mutation | Define | What it breaks | Result |
|---|---|---|---|
| `throw` | `SOMA_MUT_BDC_THROW_ON` | round 5's rule: L cancels a ground throw | FAIL, 3 problems: `throw-8` back-dashes on 8, its sound, 58 differences |
| `land` | `SOMA_MUT_THROW_LAND_ON` | the air throw runs on after the landing | FAIL, 10 problems: on the landing frame the throw goes on (kind 4, clock 20, 49), no back-dash from 30 |
| `pose` | `SOMA_MUT_THROW_AIR_22` | the air throw shows 22 | FAIL, 4 problems: 19 differences in each air trial from frame 10 |

Also run after the change, each PASS (vanilla base): `soma-mode`, `soma-carried`, `soma-charge`, `soma-combat`,
`soma-faults`, `soma-hippo`, `soma-knock`, `soma-ladder`, `soma-mandragora`, `soma-reds`, `soma-reds5`, `soma-reds5b` to
`soma-reds5f`, `soma-reds6`, `soma-reds-thrower`, `soma-redsouls`, `soma-slime`, `soma-slimehits`, `soma-souldoor`,
`soma-souls-dk`, `soma-souls-flags`, `soma-souls-red`, `soma-souls-yflags`, `soma-sounds`, `soma-swing`, `soma-uppose`.

## 2. Mandragora from a crouch, as in Aria (the lead's option 4)

The lead (2026-11-20, `m8-orchestration.md` 14.1 4b): "For the crouched mandragora, go with 4, as in Aria": UP+B from a
crouch stands him and throws in one press, as Aria; also in a one-block tunnel where he cannot stand. **Changed the same
evening** (2.4, the lead: "Only the red souls that Aria allows to throw from a crouch (not sure if any)"): Aria allows
none, so the tunnel throw built in 2.2 is removed; UP+B in a tunnel is Aria's crouched swing.

### 2.1 Aria

- Measured in round 5 (`m8-soma-engine-r5.md` 13, `upb_again.py PRE=DOWN:10`): crouched, UP+B with DOWN let go stands
  him and throws on that frame (state 2, 22); DOWN+B is the crouched swing; DOWN+UP+B (a keyboard) the crouched swing,
  no throw. Measured again here by the check (2.3): VERIFIED.
- Read (cvaos, state 0, 0x0801C254-0x0801C2C8): the stand-up from a crouch (flag 0x400 cleared, animation 10) needs DOWN
  let go and gEwramData+0x1325C bit 0 clear (INFERRED: a ceiling over him sets it); the throw test after it needs UP
  held, the attack key new and none of the flags 0x540, the crouch flag 0x400 among them. So **where he cannot stand,
  Aria's UP+B is no throw**; its B is then the attack with the crouch flag set, the crouched swing (INFERRED from the
  read and from DOWN+UP+B measured; no castle tunnel was driven). The station did nothing there, and nothing for
  DOWN+UP+B either.

### 2.2 Built first (`soma.c`, `combat.c`; the tunnel throw removed by 2.4)

- `soma.c`, the ordinary frame: UP+B while he is still crouched after the crouch branch (DOWN held too, or a ceiling
  over him) is Aria's crouched swing, except that **under a ceiling with Mandragora equipped it throws Mandragora from
  the crouch** (`combat.c` `sc_crouch_throw`). Refused there (too little MP, one already out), it is the crouched swing,
  as Aria's refused throw is the ordinary attack.
- `combat.c` `sc_crouch_throw()`: Mandragora only (the soul the lead named; any other red soul keeps Aria's crouched
  swing there: a question for the lead, 8). It is `sc_soul_throw(2)`: the ordinary ground throw (Mandragora's 50 MP,
  its limit, 23 frames, a ground lock), with two **Readings**: his crouch (Aria's 2) is drawn for the throw's frames, as
  Aria has no crouched throw; and the Mandragora is made 12 px above his feet instead of 26 (`MD_UP_CROUCH`, lowered by
  his crouch, 28 to 14 px), so that its picture stays in the tunnel's opening. Its box (128 x 128 px about it) and its
  blast are as ever.
- UP+B from a crouch with room to stand (DOWN let go) is unchanged: he stands and throws on that frame, as Aria.

### 2.3 Checks

- `soma-bdcancel` (and `-mars-demo`), two trials against the castle frame by frame: `crouch-throw` (DOWN 30 frames,
  then UP+B with DOWN let go: state 2 and 22 on frame 0 in both worlds, every frame equal) and `crouch-up-swing`
  (DOWN+UP+B: the crouched swing, 6, state 1, in both). VERIFIED, PASS on both bases. Mutation `crouch`
  (`SOMA_MUT_CROUCH_UPB_NONE`, UP+B while he stays crouched does nothing, as before): FAIL, `crouch-up-swing` 94
  differences (VERIFIED).
- `soma-mandragora` (and `-mars-demo`), part T, the station only (the tunnel is the lead's rule, not Aria's): after the
  blast, crouched in Sector 1's west tube room, a one-block tunnel's ceiling laid in the room's clipdata over him (the
  floor's clip value, one block above his feet's row, in the air cells of the seven blocks about him); DOWN let go, he
  stays crouched; UP+B throws Mandragora for 50 MP, a ground throw from the press for 23 frames, crouched and drawn
  crouched throughout, the Mandragora 15.25 px ahead and 12.75 px up (16 and 12 within a pixel); with 10 MP, and with
  the spear's soul poked in, UP+B is the crouched swing (kind 3) with nothing thrown. VERIFIED, PASS on both bases;
  the screenshot `T-md-12.png` looked at (he crouched, the Mandragora before him at his height). Mutations
  (`SOMA_MANDRAGORA_MUTATE`): `crouchnone` (`SOMA_MUT_CROUCH_UPB_NONE`) FAIL, 5 problems (nothing thrown, nothing
  swung); `crouchswing` (`SOMA_MUT_CROUCH_MD_SWING`, Mandragora swings as any soul there) FAIL, 3 problems (no throw,
  no 23-frame ground throw, no Mandragora) (VERIFIED).
- Also PASS after it: `soma-faults`, `soma-combat`.

### 2.4 Only the red souls Aria throws from a crouch: none (the lead, 2026-11-20, `00-lead-directives.md` 5c35179)

The lead, answering 8.3 below: "Only the red souls that Aria allows to throw from a crouch (not sure if any)".

**Aria, per soul.**
- Read (cvaos): a red soul is used only through `sub_08019478` (its use routine, which then picks the soul's own),
  called from three places: state 0 at 0x0801C298 (UP held, the attack key new, none of the flags 0x540), the attack
  state at 0x0801C494 (Dead Warrior's throw out of a swing: the same flag test) and the Giant Bat's state 8 at 0x0801A00E
  (in flight, never crouched). The crouch flag is 0x400, one of 0x540, so no path uses a red soul while it is set,
  whatever the soul. VERIFIED, read.
- Measured, every soul (new spike `tools/spikes/soma-mode/crouch_throw_all.py`, the soma-combat lab image in 03-23,
  souls 1-55 by Aria's equipped byte, MP 400, nothing of a red soul out before each press): crouched (DOWN 14 frames,
  then DOWN+UP+B; flags 0x08100400, the crouch flag set) **each of the 55 is the crouched swing** (state 1, animation 6),
  MP unchanged; standing (the control, UP+B) each of the 55 is thrown. VERIFIED, two sessions (souls 1-28, 29-55).
- So **Aria allows no red soul to be thrown from a crouch.** In a one-block tunnel Aria keeps the crouch flag (INFERRED:
  he stays drawn crouched there and its stand-up needs the flag cleared; no castle tunnel was driven), so UP+B there is
  the same crouched swing.

**Built.** `combat.c` `sc_crouch_throw`, `MD_UP_CROUCH` and the crouched variant of `sc_soul_throw` are removed (its
`grounded` is 0 or 1 again). `soma.c`: UP+B while he stays crouched (DOWN held too, or under a ceiling) is the crouched
swing, for every soul. UP+B from a crouch with room to stand still stands him and throws, as Aria (2.1).

**Checks** (VERIFIED, this session; only these, the suite is lane I's):
- `soma-mandragora` (and `-mars-demo`) part T: in the tunnel, UP+B with Mandragora (MP 200) and with the spear's soul:
  each the crouched swing (kind 3, its animation 6 drawn from the press), nothing thrown, no MP spent, he crouched
  throughout. PASS on both bases. Mutations: `crouchnone` (`SOMA_MUT_CROUCH_UPB_NONE`, nothing, as before round 6) FAIL,
  4 problems (no swing, the crouch still drawn); `crouchthrow` (`SOMA_MUT_CROUCH_THROW`, the soul thrown from the
  crouch) FAIL, Mandragora thrown for 50 MP (and the spear refused while its blast is out).
- `soma-bdcancel` (and `-mars-demo`): `crouch-throw` and `crouch-up-swing` unchanged, PASS on both bases. Mutations
  `crouch` FAIL (94 differences) and the new `crouchthrow` FAIL (`crouch-up-swing`: 71 differences, the station throws
  with 22 where the castle swings with 6).
- `crouchswing` (`SOMA_MUT_CROUCH_MD_SWING`) is gone with the code it broke.

## 3. A throw's pose, as in Aria

Lane O5's finding (`m8-soma-souls.md` 40.31 and 40.34): Aria ends any throw's pose on a landing and shows 49 for the
ordinary throw in the air; the station's ordinary air throw went on as a ground throw after a landing and showed 22 in
the air.

- **The landing:** section 1 (one change serves both).
- **49 in the air:** `combat.c` `sc_soul_throw` takes Aria's animation by stance for the ordinary throw too: 22 on the
  ground, 49 in the air (`AN_THROW_AIR`; Aria's table `soma_a_soul_pose` 0x080E1918 by use type and stance gives 22 and
  49 for use type 0, read; 49 measured in the castle, 1.1). Its length is the animation's own (`anim_len`): 23 frames,
  as Aria's state 2 in the air (VERIFIED by `air-throw`: the station's clock 1-19 on frames 10-28 with 49, equal to the
  castle's frame by frame). A throw from a ladder or a ledge is an air throw (`lad_attack`), so it shows 49 now
  (INFERRED; Aria has no ladder; `soma-ladder` passes).
- **Checks that expected the old behaviour:** only `soma-bdcancel`'s `throw-8` (round 5's rule, section 1). No other
  check asserted the station's 22 in the air or the throw running on after a landing: the 31 throw and movement checks
  above pass unchanged, `soma-reds5f` (Balore thrown in a jump) among them. Its mutation `bodylandon`
  (`REDS_MUT_BODY_LAND_ON`) still breaks it (VERIFIED, FAIL in part B): `sc_landed` leaves a body soul's pose to lane
  O5's rule.
- Check and mutation: `soma-bdcancel`'s air trials, mutation `pose` (1.3).

## 4. The pose hook: lane O2's, adopted

Lane E's brief for round 6 had "a `soma_gfx.c` hook to draw an Aria player animation by id" (for lane O2's Devil
family). Lane O2 needed it before this lane started and built the smallest form itself, marked "lane E to adopt"
(`m8-soma-souls.md` 50.5, the shared note `lane-O2-r6.md`). **Adopted as built; no second hook.**

**What it is.** `soma_gfx.c` `choose()`: while `SOUL_POSE` (IWRAM 0x03006EE0, a byte of lane O2's round-6 range,
`m3-heroes.md` 6 has the row) is not 0, he is drawn in Aria's player animation `SOUL_POSE - 1`: `play()` starts it from
its first entry when the number changes and `step()` runs it as any of his animations (so a looped animation loops and
a one-shot holds its last frame, by Aria's own data). Writers: `blues.c` (Sky Fish 25, 9, 52, 10; the Devil's kind 25,
32-35, 42-44, 75-77); `souls.c` clears it at a hit and when the soul's mode ends; `blues_off` when another blue soul is
worn.

**Reviewed** (read, and the points below run):

- Its place in `choose()`: after the death and the ride (which must win), before the bat, ladder, kick, knockback, hurt,
  back-dash, slide and the attack state. Right for its writers: a soul that sets it holds him (struct Dk +4 = 4: no
  control, so no attack, move or ladder can start meanwhile), and a hit clears it in his update before the drawing, so
  the knockback is drawn from the hit's frame. A future writer that does not hold him would hide his other animations
  while it is set: the rule is "set it only while you hold him", now in the comment.
- Cost: one byte test a frame when 0 (lane O2's figure; `soma-boss-charge` and `soma-cost` pass in the suite, 7).
- **Left set across a hand-over:** not drawn after it. IWRAM 0x03006EE0 is the Samus unit's code in Aria, so the byte
  must be 0 when Fusion starts again. VERIFIED: `soma-bdcancel` now writes 0x5A there just before its station-to-
  station hand-over (to the save room) and reads 0 on arrival (the hero-probe hand-over runs Fusion's start, as a
  crossing does: INFERRED for a crossing from the castle, not driven).
- Kept as built: lane O2's checks drive it on both bases with their mutation.

**Changed here** (no behaviour): the byte is named `SOUL_POSE` in `soma_gfx.c` and the comment says who writes it, the
rule above and that lane E adopted it.

**Checks** (VERIFIED, this session): `soma-souls-sf`, `soma-souls-sf-mars-demo`, `soma-souls-dv`,
`soma-souls-dv-mars-demo` PASS (each compares the drawn animation, struct Anim +0, with `SOUL_POSE - 1` every frame of
the pose); mutation `SOMA_SF_MUTATE=nopose` (`SOMA_GFX_MUT_NO_SOUL_POSE`): FAIL, 2 problems ("drew 100 other
animations", the next frame's pose 10 not drawn). `soma-bdcancel` (and `-mars-demo`) PASS with the hand-over step.

## 5. The songs on Aria's music player 1

`sound.c` maps each song to a Fusion track group by its Aria music player (`group_of_player`); players 0 (Aria's music)
and 1 had none, so every song of his on them was refused (`SND_REFUSED`). Round 5 had worked round two of them in
`blues.c` (Alura Une's 0x140 and Great Armor's 0x94 sent to player 2's group by `soma_snd_as`, a Reading of lane O2's).

### 5.1 The survey

`tools/spikes/soma-mode/player1_survey.py` (new): every song id the unit names in `src/soma/*.c` (the `SND_*`, `SONG_*`
and `*_SONG` defines, the arrays of ids, the literal ids passed to `soma_snd_*`, `song()`, `blues_song()`, `th_song()`,
`cb_song()`), and from the user's Aria ROM every weapon's swing sound (record +0x18), the hit songs
(`sa_aria_hit_songs`), the thrower's variant songs the red soul records name (record +0xE, variant +0x10) and the
Siren's two; each id's player read from Aria's song table (`gSongTable` +4). VERIFIED, this session: 114 ids; by
player 1: 3, 2: 51, 3: 10, 4: 16, 5: 13, 6: 20, 7: 1; none on player 0. **On player 1:**

| Id | Whose | Called through | Before round 6 |
|---|---|---|---|
| 0x15F | the Gladiator's wheel: its landing and a wall's bounce (`reds.c`) | `soma_snd_soul` | refused, never heard |
| 0x94 | Great Armor's guard (`blues.c`) | `blues.c` `song()` | heard (round 5's `soma_snd_as(id, 2)`) |
| 0x140 | Alura Une's heal (`souls.c` `blues_song`) | `blues.c` `song()` | heard (the same) |

**Skull Millione's 0xC9 is on player 2, not player 1**, and it was started all along: its check (`soma-reds5e` S) read
only `sound.c`'s last id, and on the frame after the press a skull's hit starts the plain hit song 0xA4 after it (two
songs started on that frame by `sound.c`'s count: 0xA4 on group 4, and on group 3 the header group 3 already held, 0xC9's,
which his Knife's swing sound also is). VERIFIED with the check's new reading (5.3).

### 5.2 Built (`sound.c`, `blues.c`, `reds.c`)

- `sound.c`: **Aria's player 1 takes player 2's group, Fusion's group 3** (`group_of_player[1] = 3`). **Reading**
  (lane O2's of round 5 for its two, now `sound.c`'s for every song on player 1): Aria's player 1 has no counterpart
  of its own on the station; group 3 is the one the other souls' songs use (his swing's; Samus's weapons'). Not group 1
  (Fusion's second music group) nor group 5 (238 of Fusion's 745 sounds, its sprites' and its pause screen's: the menu
  group of round 5, which lost Medusa Head's song on the MARS demo base). Player 0 stays refused (music). So the three
  play through `soma_snd_soul` and `soma_snd_song`, never `soma_snd_menu`.
- `blues.c` `song()`: the two special cases are gone; every blue soul's song goes through `soma_snd_song`.
  `soma_snd_as` is kept (nothing calls it now).
- `reds.c` `glad_step` (lane O4's Gladiator): **its landing song played at every floor contact while it rolls**, unheard
  while player 1 was refused: rolling, the wheel's fall starts again from 0 each frame and its sub-pixels meet the floor
  every 2-4 frames, each a "landing" by the old test (`before > 0`): 28 starts of 0x15F in a 140-frame roll once routed
  (VERIFIED, the `gladroll` mutation below). Aria plays it once as it lands (measured: `tools/spikes/soma-mode/
  sound_probe.py FROM=1 RED=42` in 03-23, 0x15F on player 1 from frame 43, idle from frame 70 to the end of a 150-frame
  roll; `sound_probe.py` gained `FROM`, the first player it watches). Now a landing is a floor contact faster than
  `GLAD_LAND_V` (0.5 px a frame; the roll's contacts are at most 3/8): **a Reading of Aria's floor rule** (its room move,
  `sub_0806CAF8`, was not read for it), its places unchanged (G's arithmetic check passes).

### 5.3 Checks

- `soma-reds5e` (and `-mars-demo`): the shared `throw()` rows (`soma_reds5.py`) also keep `sound.c`'s count started and
  its groups' headers each frame; `songs_started()` gives every song started on a frame (several on one frame, unlike
  the last id). S: group 3's header record cleared before the press; 0xC9 started the frame after it (frame 1: 0xC9 and
  0xA4). G: 0x15F started once, on the landing frame (43, Aria's too), and in the wall trial once more as the wall sends
  it back (59; the bounce seen on 60), nothing while it rolls. VERIFIED, PASS on both bases.
- `soma-souls-blue` (and `-mars-demo`): unchanged; its GA and AU parts still see 0x94 every 32nd frame and 0x140 at each
  heal through the new path. VERIFIED, PASS (vanilla base; the MARS demo base in the suite, 7).
- Mutations, each FAIL (VERIFIED, `build/mut-e6-<name>/`): `SOMA_REDS5E_MUTATE=p1none` (`SOMA_SND_MUT_PLAYER1_NONE`,
  player 1 refused again): G, 0x15F never started; `SOMA_REDS5E_MUTATE=gladroll` (`SOMA_SND_MUT_GLAD_ROLL`, the old
  floor test): G, 0x15F on frames 43, 45, 49, 52 ... 136; `SOMA_REDS5E_MUTATE=redsilent` (`SOMA_SND_MUT_REDS`, round 5's
  own define): S, no 0xC9, and every other song of the check; `SOMA_BLUE_MUTATE=p1none`: GA's 0x94 and AU's 0x140 not
  started.

### 5.4 Not done

- Aria's player 1 is its own player beside player 2; on the station they share group 3 (two tracks), so a song of
  player 1 and his swing's sound can cut each other by Fusion's priority rule (INFERRED; not met in the checks: the
  Gladiator's 0x15F and its 0xC5 are 42 frames apart).
- Songs the unit chooses from Aria's data at run time beyond those surveyed (a weapon's, the thrower's, the Siren's)
  would not be in the survey; none is known.

## 6. RAM, tiles, patch sites, symbols, defines

- **None taken.** Lane E's round-6 IWRAM (0x03006E80-0x03006E9F, the shared notes' `r6-ram.md`) and its round-5 leftover
  (0x03006D90-0x03006D9F) are both unused and go back to the pool. No OBJ tile, palette row, OAM matrix, patch site or
  symbol. `m3-heroes.md` 6: lane O2's row for 0x03006EE0 notes the adoption (4).
- Defines, each a check's breakage only: `SOMA_MUT_BDC_THROW_ON` (it replaces round 5's `SOMA_MUT_BDC_THROW_NONE`, whose
  behaviour is now the default), `SOMA_MUT_THROW_LAND_ON`, `SOMA_MUT_THROW_AIR_22`, `SOMA_MUT_CROUCH_UPB_NONE`,
  `SOMA_MUT_CROUCH_THROW` (2.4; `SOMA_MUT_CROUCH_MD_SWING` went with the tunnel throw), `SOMA_SND_MUT_PLAYER1_NONE`,
  `SOMA_SND_MUT_GLAD_ROLL`.
- Code outside lane E's files, each marked "round 6, lane E": `reds.c` `glad_step` (lane O4's Gladiator, 5.2), `blues.c`
  `song()` (lane O2's, 5.2), `soma_gfx.c`'s hook comment (4). Checks outside lane E's: `soma-mandragora` part T (lane O's
  check), `soma_reds5.py`'s shared `throw()` rows and `songs_started()`, `soma-reds5e` S and G (lane O4's),
  `soma-souls-blue`'s mutation list (lane O2's). No new check: the emulator count is unchanged.
- Per frame: nothing measurable added (a landing tests two kinds more; UP+B while crouched tests one more cell; the
  routing is a table entry). The shared `throw()` reads 34 bytes more a frame in the checks.

## 7. The suite

**At ae89dcd (the four pieces' commits; only documents after it): `make test JOBS=6`: 243 unit tests OK and all 351
emulator checks PASS in one run, none failed, skipped or timed out, no re-run needed** (VERIFIED, this session,
2026-11-20 14:30-14:59, about 29 minutes beside other lanes' sessions). The 351 are lane I's 347 after lane O and lane
O2's four (`soma-souls-sf`, `soma-souls-dv`, each also `-mars-demo`); this lane adds none. `soma-boss-charge`,
`soma-cost` and `soma-swing` among them on both bases. Mutation results in `build/mut-e6-<name>/` (not committed); the
test images removed.

## 8. For the lead

1. **The back-dash after an air throw, as Aria** (1): Aria has no landing lag after a red soul used in mid-air: the
   landing ends the throw on its own frame, and from that frame every key acts, the back-dash among them (measured with
   the spear, the bone and Mandragora). Built so: he can back-dash on the landing frame, and also swing, jump or walk
   there, as in Aria. Answered the same evening (5c35179): "No, as in Aria is correct": it stays as built.
2. **Round 5's ground-throw cancel is gone** (1): as you said, a red soul thrown on the ground takes no back-dash, as
   Aria.
3. **Mandragora in a one-block tunnel** (2): answered the same evening ("Only the red souls that Aria allows to throw
   from a crouch"): Aria allows none (all 55 measured, 2.4), so UP+B in a tunnel is Aria's crouched swing and the
   tunnel throw is removed.
4. **Readings to judge in play:** DOWN+UP+B while crouched (a keyboard) is now Aria's crouched swing (it did nothing
   before, 2.1); the songs on Aria's player 1 share his swing's track group (5.2); the Gladiator's landing song needs a
   contact faster than 0.5 px a frame (5.2).
5. **Skull Millione's sound was already playing** (5.1): it is on Aria's player 2; only its check could not see it.
