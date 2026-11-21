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

**Superseded for Mandragora on 2026-11-21 (section 11):** its throw in a one-tile gap is back; the other red souls
stay as below.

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

- **None taken in round 6 itself.** Its round-5 leftover (0x03006D90-0x03006D9F) is unused and goes back to the pool.
  The playtest batch (15) took 0x03006E80-0x03006E8F of its range 0x03006E80-0x03006E9F. No OBJ tile, palette row, OAM matrix, patch site or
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
   tunnel throw is removed. **And again on 2026-11-21** (11): Mandragora's gap throw is back; the others stay as Aria.
4. **Readings to judge in play:** the songs on Aria's player 1 share his swing's track group (5.2); the Gladiator's
   landing song needs a contact faster than 0.5 px a frame (5.2).
5. **Skull Millione's sound was already playing** (5.1): it is on Aria's player 2; only its check could not see it.

## 9. Round 6's playtest batch: the dive kick's hard landing, and the Giant Bat

The lead (2026-11-21, playing `make samus-mode` 8bab6808): "Dive Kick has the slow hard fall on landing for any
dive-kick. Compare to Aria behavior, there should be no hard fall when dive-kicking from low-height, and using giant bat
should instantly cancel any end-lag from a hard fall." (`00-lead-directives.md`, the two entries of 2026-11-21;
`m8-orchestration.md` 15, lane E's row; branch merged with m1 at 90c1df1 first.)

**Aria, measured** (new spike `tools/spikes/soma-mode/dive_land.py`, castle 00-00 by arrival 0x8002 after a walk of 200
frames left, Malphas and Kicker owned and on; a jump with A held 12 frames, a double jump held 10 from frame 16, DOWN+A
K frames after; VERIFIED, this session):

| Kick frames to the landing | 3 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|
| Speed the frame before (px/f) | 5.43 | 5.76 | 5.92 | 6.09 | 6.25 | 6.41 | 6.58 | 6.74 | 6.91 |
| Landing | 0, 13 | 0, 13 | 0, 13 | 0, 13 | 0, 13 | **4**, 19 | **4** | **4** | **4** |

So the hard landing (state 4: 19 for 28 frames, then 10) comes from a kick of 9 frames or more (begun 46.1 px or more
above the floor), never from 8 or fewer (43.3 px or less); a short kick lands as any landing (state 0, 13) and every key
acts at once. **The Giant Bat** (BAT=1, blue soul 2): R on the frame after the landing frame, or 5 or 15 frames later,
starts the bat on the press frame (state 4 to 8; animation 19 on that frame, the change 29 from the next); R on the
landing frame itself is lost; a low kick's ordinary landing takes R the same way.

**Built** (`souls.c`, `soma.c`): `soma.c` keeps the speed he met the floor with (`struct E6` +0, written at each landing
on the floor, the water's surface or a sprite). `souls_dk_after`: the kick's landing is hard only when that speed is over
`DK_HARD_VY`, 6568 (6.4141 px): the station's kick has Aria's speeds from the press frame and meets the floor on the same
count of frames, its speed then that frame's own (one step past the speed Aria shows the frame before), so 8 frames give
6568 (soft) and 9 give 6736 (hard): Aria's rule exactly. A soft landing is the ordinary one (13, his keys at once).
`soma.c`, at the bat's own test: a bat that begins (R, `combat.c` `guard_step`) during the kick's hard landing (knock
kind 5) ends the landing's count, so the landing no longer ends the bat as a hit does; the bat's change shows from the
frame after R as at any bat start (Aria's 29 from that frame too).

**Check** `soma-souls-dk` (and `-mars-demo`), a fourth session, part L: kicks after a high jump (A 12 frames, a double
jump held 9 from frame 16) pressed 0 to 30 frames later, in Sector 1 room 21: kicks of 11, 10, 9 frames (63, 55, 49 px)
land hard and of 8, 7, 5, 3 (44, 39, 27, 12 px) as any landing, **each exactly as Aria's frame rule**, and by height
outside 41-48 px; the speeds met 7072, 6904, 6736 / 6568, 6400, 6064, 5728. J: the Giant Bat (Guard +1 = 2), a hard
landing, R on the frame after: the count ends and the bat's change (29) shows from the next frame, 19 on the R frame
(Aria's). Part K now kicks from that high jump (its hard landing kept). On the MARS demo base, whose room 21 has more
sprites, trials that met one or stood on one are skipped (the boundary trials ran: 11, 10, 9, 8, 3). VERIFIED, PASS on
both bases. Mutations (`SOMA_DK_MUTATE`): `hard` (`SOULS_MUT_DK_HARD_ALWAYS`, every kick hard, as before) FAIL, 7
problems; `batnone` (`SOMA_MUT_DK_BAT_NONE`, the landing ends the bat) FAIL, J.

## 10. The air slide by context

The lead (2026-11-21): "Air slide is kinda interfering with the Dive-kick/backdash chain movement", then chose
"Context slide": DOWN+A in mid-air slides only when an opening one tile tall is right ahead at his height, its only use;
everywhere else DOWN+A is the dive kick, after a rebound too; no new button.

**Built** (`soma.c` `air_opening`, `souls.c` `souls_dk_try`):
- DOWN+A in mid-air, with the slide's soul: the slide only when `air_opening` finds, in his facing, from the block his
  front edge is in to the one **53.6 px** beyond it (the slide's own travel: 3.125 px on the press frame, 0.09375 less a
  frame, 33 frames; Aria's, m5, and the station's `SLIDE_V`/`SLIDE_DEC`/`SLIDE_T` sum to it), a column whose cell in his
  feet's row is air with solid cells over and under it, before any solid cell in that row. **Reading:** "right ahead" is
  that reach, "at his height" the row his feet are in.
- Otherwise DOWN+A is the dive kick (Kicker on). **Reading (rejected by the lead the same day, 16):** "everywhere else
  DOWN+A is the dive kick, after a rebound too" dropped the double jump the kick waited for: a plain jump's DOWN+A
  kicked. With Kicker off and no opening, DOWN+A in the air is A (the double jump when he has one).
- On the ground DOWN+A is the slide, as ever.

**Checks:** `soma-souls-dk` P (a plain jump's DOWN+A in open air: the kick, no slide), N (Kicker off: no kick and no
slide), C (DOWN+A at a probe jump's top, facing left in room 21: an opening laid 2 blocks ahead: the slide, no kick; 5
blocks ahead, beyond the reach: the kick); K, B and the rebound's kick count one kick more (P's). `soma-mode`'s moves
(the Soma playtest mode's image): DOWN+A in open air does not slide; before an opening laid 2 blocks ahead it does.
VERIFIED, PASS (soma-souls-dk both bases, soma-mode). Mutations: `double` (`SOULS_MUT_DK_DOUBLE_ONLY`, the kick only
after a double jump) FAIL, 5 problems (P, K, B and C: no kick without one); `slideany` (`SOMA_MUT_AIR_SLIDE_ANY`, the slide anywhere) FAIL, 50
problems (N, P, C, K); `soma-mode`'s `noairslide` still fails its slide.

## 11. Mandragora in a one-tile gap, again; UP and DOWN together are no input

The lead (2026-11-21): "I still wasn't able to deploy Mandragora when crouched with Up + B (down was not needed to hold
because this ability is specific to when Soma is stuck in 1 tile tall gaps). UP + Down is impossible, so never consider
that a valid input".

**Built** (as 2.2's first build, `combat.c` `sc_crouch_throw`, `MD_UP_CROUCH`, the crouched variant of
`sc_soul_throw`; `soma.c`): UP+B while a ceiling one tile over the floor keeps him crouched throws Mandragora from the
crouch (its 50 MP, limit and 23 frames; his crouch drawn; the Mandragora 12 px up instead of 26, Readings); any other red
soul there, or Mandragora refused, is Aria's crouched swing (2.4: Aria throws none from a crouch). DOWN is not looked at
there: UP and DOWN together are no input, and `soma-bdcancel`'s `crouch-up-swing` trial (DOWN+UP+B) is gone with the
comments that named that case.

**Check** `soma-mandragora` (and `-mars-demo`) part T as in 2.3: the throw from the crouch for 50 MP, 23 frames,
crouched and drawn crouched, 15.25 px ahead and 12.75 up; with 10 MP and with the spear the crouched swing. VERIFIED,
PASS on both bases. Mutations (`SOMA_MANDRAGORA_MUTATE`): `crouchnone` FAIL (5), `crouchswing`
(`SOMA_MUT_CROUCH_MD_SWING`) FAIL (3), `crouchthrow` (`SOMA_MUT_CROUCH_THROW`, any soul thrown from the crouch) FAIL (3:
the spear thrown, Mandragora drawn as 22 at 26 px).

## 12. Water: Undine on a moving line; the Hippogryph only with Skula

**Undine** (the lead, 2026-11-21: "Soma fell through the surface of the water with Undine equipped"). Fusion's water
line moves: `gEffectYPosition` is the room's line plus `gWaterMovement`'s offset, which steps through
`sWaterLoopCounterArray` in rooms with moving water (mf `ScrollProcessGeneral`, read). Undine's floor (m8 32) needed his
feet's row out of water, so a line that rose under him sank him. **Built** (`soma.c`): a body that stood on the surface
last frame stays on it when the line rises (the rise below lifts him to its new top, 16 px a frame at most); a line
that drops lets him fall onto it. **Check** `soma-water` U: standing on the hall's poked surface, the line raised 4 px,
4 more, then lowered 8: his feet on the row above the line and grounded each time, two lifts counted. VERIFIED, PASS on
both bases. Mutation `sink` (`SOMA_MUT_UNDINE_SINK`) FAIL (he sank to the floor at the first rise). **Not reproduced in
a room of the lead's** (which one is not known): INFERRED to be this.

**The Hippogryph** (the lead, 2026-11-21: "You shouldn't be able to hippogryph underwater without Skula equipped").
**Built** (`soma.c`): L (UP+L on the ground) starts no rise while his lower probe is in a liquid, unless Skula is worn.
**Check** `soma-water` S (new, the none and Skula sessions, in the hall's poked water and in Sector 4 room 23's own):
UP+L begins the Hippogryph only with Skula (struct Moves +3; in room 23 a ceiling over the arrival stops the rise at
once, so its start is what is read). VERIFIED, PASS on both bases. Mutation `hippowet` (`SOMA_MUT_HIPPO_WET`) FAIL.

## 13. The Giant Bat and Buer's hop in water with Skula

The lead (2026-11-21): "Giant Bat doesn't work underwater even with skula equipped - it should", "The Buer bounce
doesn't work underwater with skula? - it should".

- **The bat**: `combat.c` `guard_step` refused R in water and `soma.c` ended a bat in water, Skula or not. **Built**: with
  Skula neither. **Check** `soma-water` S: R gives the bat (struct Bat +0 from the frame after) and it flies on 30
  frames, only with Skula, in the hall's water and room 23's. VERIFIED, both bases. Mutation `batskula`
  (`SOMA_MUT_BAT_WET_SKULA`) FAIL.
- **Buer's hop** already allowed Skula in water (`hop_wanted`, since the lead's third notes of 2026-11-18). **Check**
  `soma-fixes-1118` wet (the Soma mode's image: the hop exists only there, `AOF_SAMUS_MODE`): DOWN, then R with Buer in
  the poked water of Main Deck room 8: no hop without Skula, one (37 px) with it. VERIFIED, PASS. **The lead's case was
  not reproduced** here; one INFERRED cause: R in a crouch with the wheels already out puts them away instead of
  hopping (the lead's rule of 2026-11-19), in water as on land. Nothing changed in the hop's code.

## 14. The location banners

The lead (2026-11-21): "Main Deck banner colors messed up when I killed a zombie with it still on screen", "The
Auxillary Power station banner turned a weird color when I did a Hippogryph bonk while it was on screen".

**Cause** (mf `SpriteUtilInitLocationText`, `LocationTextLoadGfx`, read): the banner of a room's or an area's name is
sprite slot 0 with PSPRITE_AREA_BANNER (0x1D); when the room's sprite set has no banner, Fusion copies its tiles and
colours into graphics slot 7 (tiles 0x3C0-0x3FF, OBJ palette row 15). The set leaves slot 7 free, so `lv_free_slot` gave
it to the element hit effects (the zombie's kill), the LEVEL UP sign and the bonk pieces (the Hippogryph's bonk), which
wrote their colours over the banner's.

**Built** (`combat.c` `sc_slot_banner`, one rule): a slot the banner shows from is not free (`lv_free_slot` skips it, so
everyone who asks there gets another slot or none) and `sc_gfx_slot_held` names its owner (7); the three users that
already hold it stand aside from the frame it shows (the effects end, the bonk pieces are not drawn or coloured, the
sign keeps its song and stop with no picture, as at a canister).

**Checks:** `soma-fixes-1118` banner (new): a warp into Main Deck room 7 through its door 14 (type 0x53: bit 6 shows the
area's name): the "Main Deck" banner shows from graphics slot 7; a ceiling laid over him and UP+L: the bonk takes slot 6
and the banner's colours and tiles stay as they were. VERIFIED, PASS; the screenshot `B-banner-bonk.png` looked at:
white "Main Deck"; with the mutation `banner` (`SOMA_MUT_BANNER_SLOT`) FAIL, the bonk in slot 7, the banner's row
changed from the bonk's second frame, the screenshot showing it green-tinted, as the lead saw. `soma-levelup` (and
`-mars-demo`): its tube room's arrival banner is still in slot 7 at the kill, so the sign now takes 6; the check's
expected slot leaves a showing banner's out (it had expected 7, the banner's: the same fault). VERIFIED, PASS on both
bases.

## 15. The batch's RAM, other checks run, and for the lead

- **IWRAM 0x03006E80-0x03006E8F** (`struct E6`, `m3-heroes.md` 6), from lane E's range in `r6-ram.md`;
  0x03006E90-0x03006E9F unused. No OBJ tile, palette row, matrix, patch site or symbol. New defines (breakage only):
  `SOULS_MUT_DK_HARD_ALWAYS`, `SOULS_MUT_DK_DOUBLE_ONLY` (replacing `SOULS_MUT_DK_ANY_AIR`), `SOMA_MUT_DK_BAT_NONE`,
  `SOMA_MUT_AIR_SLIDE_ANY`, `SOMA_MUT_CROUCH_MD_SWING` (back), `SOMA_MUT_UNDINE_SINK`, `SOMA_MUT_HIPPO_WET`,
  `SOMA_MUT_BAT_WET_SKULA`, `SOMA_MUT_BANNER_SLOT`. Code outside lane E's own: `souls.c` (the kick), `elemfx.c`,
  `bonk.c`; checks `soma-souls-dk`, `soma-water`, `soma-fixes-1118`, `soma-mandragora`, `soma-bdcancel`,
  `soma-mode`/`samus-mode` (`samus_mode.py`), `soma-levelup`. No check added: the count is unchanged.
- **Run** (each PASS, VERIFIED, this session; not the suite, lane I's): `soma-souls-dk`, `soma-water`, `soma-mandragora`,
  `soma-bdcancel`, `soma-levelup` (each both bases), `soma-fixes-1118`, `soma-mode`, `samus-mode`, `soma-moves-mars-demo`,
  `soma-souls-yflags`, `soma-souls-flags`, `soma-fixes-1119f`, `soma-souls-sk`, `soma-hippo`, `soma-elements`,
  `soma-walk`, `soma-souls-witch`, `soma-reds5`, `soma-faults`, `soma-combat`, `soma-carried`, `soma-knock`,
  `soma-ladder`, `soma-sounds`, `soma-souls-blue`, `soma-bat`, `soma-buer`, `soma-pickups-playtest`, `soma-panther`,
  `soma-float`. Every mutation above run once on the final code: each FAIL (`build/mut-e6d-*`, `build/mut-e6c-banner`).
- **For the lead:**
  1. **The kick no longer waits for a double jump** (10): answered the same day (16): rejected; it waits for one again,
     and comes straight after a rebound.
  2. **"Right ahead" is the slide's 53.6 px reach, "at his height" his feet's row** (10): judge in play.
  3. **Buer's hop in water with Skula works here** (13): if it still fails in your play, which room and whether the wheels
     were out would tell.
  4. **Undine's fall** (12): built for the moving water line, the cause found in Fusion's code; your room was not
     driven.

## 16. The second small batch: the kick after a double jump, or straight after a rebound

The lead (2026-11-21, `00-lead-directives.md` "the playtest batch's questions answered", defa4f9): "Dive kick: Only a
double jump after a rebound, no dive kick on a single jump" (the Reading of 10 rejected). **Reading** (the coordinating
session's, relayed): the kick comes after a double jump, and again straight after a rebound; never on a single jump; the
logic keeps Kicker Skeleton with Malphas. Branch merged with lane I's `claude/r6-integration-269128` at 683ab2d first.

**Aria, measured** (`tools/spikes/soma-mode/dive_land.py JUMP=6 DJ=8 DJH=0`, Malphas and Kicker owned and on): DOWN+A
on a single jump, rising or falling, is the double jump (state 0, animation 20, -3.8984 px a frame on the press frame).
VERIFIED. Aria's rebound clears the kick's flag (flags & ~5, read in round 4): there the kick after a rebound needs the
double jump the rebound gives back.

**Built** (`souls.c`): `souls_dk_try` waits for the double jump again (`struct Dk` +0xB, Aria's flag bit 2: set by the
double jump and Zombie Officer's recovery, cleared on landing and at the Hippogryph); the rebound now sets it instead of
clearing it, so the kick comes again straight after a rebound (the Reading above, a change from Aria). On a single jump
DOWN+A is the air slide before a one-tile opening (10), else A: the double jump when he has Malphas, as Aria; without
Malphas nothing.

**Checks** (VERIFIED, this session): `soma-souls-dk` (and `-mars-demo`): P, a plain jump's DOWN+A with no opening ahead:
no slide, no kick, the double jump's speed (-3992 in 1/1024 px, Aria's -3.898); C, the opening 5 blocks ahead: no slide,
no kick, the double jump; BR (new), a kick onto the sprite, then DOWN+LEFT+A on the frame after the rebound: a kick at
once (count + 1, 5224); K, B and the rebound's double-jump kick count as before the batch (1, 2, 3). PASS on both bases.
`soma-mode`'s moves: DOWN+A in open air on a single jump neither slides nor kicks. PASS. Mutations (`SOMA_DK_MUTATE`):
`double` (`SOULS_MUT_DK_DOUBLE_ONLY`, Aria's rebound) FAIL, BR (the double jump instead of the kick); `anyair`
(`SOULS_MUT_DK_ANY_AIR`, a single jump kicks, as in the playtest batch) FAIL, 5 problems (P, K, B).

