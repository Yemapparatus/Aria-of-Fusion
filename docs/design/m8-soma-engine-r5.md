# M8 lane E, round 5: the engine pieces (2026-11-19)

Round 5 of the Soma mode (`m8-orchestration.md` 13; the lead, "Start round 5"). Lane E, in its own worktree (branch
`claude/r5-engine-ac1797`, from 2e543ba on `m1/crossing-prototype`): the Samus Eater pits, the Novas' room (his tiles by
DMA, the two bots re-tuned, the heavy weapon's lag measured again), and two things round 3 left unmeasured about his
red souls. Each piece was measured in Fusion or Aria first, then built or checked, with a mutation define that makes
its check fail. Addresses are vanilla unless labelled.

## 1. The Samus Eater pits (`m8-soma-bosses.md` 9.4)

### 1.1 Fusion, read and measured

- **Read** (mf `sprites_AI/nettori.c`, `sprite_util.c`; VERIFIED): a Samus Eater (sprite 0x27) touching her (its
  collision SSC_YAMEBA sets SAMUS_COLLIDING and hurts her once in 15 frames) goes to its eating pose 0x2A; in that pose,
  every frame, it moves `gSamusData.xPosition` one pixel (PIXEL_SIZE, 4 units) towards its middle when she is more than
  a pixel from it, and writes nothing of her velocities (`SamusEaterEatingSamus`). It goes back to idle when she no
  longer touches it and is out of `SpriteUtilCheckSamusNearSpriteLeftRight(160, 128)`'s range (her middle 40 px above
  or below it, or 32 px to a side).
- **Nettori's hall** (Sector 2 room 22, warped in through door 51; spike `tools/spikes/soma-mode/eater.py MODE=map`):
  three pits two blocks deep (rows 20-21, floor at feet y 1407), blocks 2-4, 7-9 and 12-14, each with an eater at its
  middle (x 224, 544, 864, y 1344); between them pillars (blocks 5-6 and 15-16 two blocks high, 10-11 four). The pits
  hold liquid: Samus's acceleration and speed cap are halved there (3 a frame up to 48 against 6 up to 90 on the
  pillar; VERIFIED, the spike's rows).
- **Samus, measured** (`HERO=samus MODE=pit`, from the pillar left of the middle pit: RIGHT 30 frames, nothing 60, then
  out; VERIFIED): she falls in at x 530; the eater eats from frame 55 and pulls her to 542, 4 a frame, her energy -8 every
  15 frames. Walking LEFT against the pull she nets 2 units a frame (her 6 in the liquid less its 4) to the pit's wall
  (482), where a jump is needed: the walls are two and four blocks high. **Her way out is a jump**: LEFT+A from the
  middle rises 47 px (to feet y 1217) while the pull holds her x within 4 of the middle; once her middle is 40 px above
  the eater (frame 27 of the jump) it lets go and she drifts out over the left pillar, on it 42 frames after the press.

### 1.2 Soma before

The same keys (`HERO=soma`; VERIFIED): pulled 4 a frame to 546 as she is; walking LEFT he stayed at x 540-543, and his
jump rose 19 px and floated back down. His unit took every move of the body it had not made as a room load
(`soma.c`, "re-seed when Fusion moved Samus") and re-seeded him at rest each frame: his speed zeroed, so his move (Aria's
order: by the speed of the frame before) was 0 and the next frame's half; his jump's rise zeroed after one frame. Lane
B's probe (`m8-soma-mode.md` 65.5) saw the same.

### 1.3 Built (`soma.c`, before the re-seed)

A move of the body by Fusion of at most a pixel across (`NUDGE_MAX`, 4 units) and none up or down, in the room he was
last placed in (combat.c's `struct Door`), shifts his place by it (his fraction of a sub-pixel kept) and keeps
everything else: his speed, his move (crouch, slide, back-dash), a ladder, afterimages, his souls. Fusion keeps Samus's
velocities through the same pull. Every other move of the body (a room load, a door, an elevator, a sprite he stands
on, a larger push) re-seeds as before. No RAM, tiles or patch sites; one define.

With it (VERIFIED, the spike): his jump from the middle rises 52 px (feet 1199), the pull lets go near its top and he
lands on the left pillar 50 frames after the press (47 on the MARS demo base); Samus 42. **Walking does not get him
out**: in the pit's liquid his walk is half (round 4's water Reading, `m8-soma-engine-r4.md` 7: 3 units a frame), less
than the pull's 4, where Samus's half is 6. He has to jump, as she has to at the wall. The water figure is the lead's
to judge (round 4's Reading).

### 1.4 The check: `soma-eater` (and `-mars-demo`)

`tools/emu_checks/soma_eater.py`, two tracer sessions on the hero checks' image (about 25 s): Samus (the reference,
her suit's extras cleared, since the MARS demo's high jump carries her past the left pillar into the first pit), then
Soma, the same keys from the pillar (400, 1279): RIGHT 30, nothing 60, LEFT+A 30, LEFT 40. Wanted for each: the
middle eater eats (pose 0x2A) and moves the body 4 a frame towards x 544 on the pit's floor (a frame without a move
allowed, seen once); the jump rises 40 px or more above the floor; standing on the left pillar (feet 1279, x under 472)
within 70 frames of the press; the eater idle again at the end.

VERIFIED, this session: `soma-eater` PASS (Samus 47 px, out at 42 frames; Soma 52 px, out at 50), `soma-eater-mars-demo`
PASS (Samus the same; Soma out at 47). Mutation `SOMA_EATER_MUTATE=pin` (`SOMA_MUT_EATER_PIN`, the re-seed at every
pull as before): FAIL, 3 problems: his jump reached only feet y 1336, he never left the pit (last at 540, 1396), the
eater still eating (`build/mut-eater-pin/`).

### 1.5 Not done

- Not run through the walker or the lead's route: the check puts him on the pillar; lane B's `soma-boss-nettori` still
  puts him on the pillar before Nettori (its `WALK=1` hops are lane B's to try again).
- Other sprites that move the body a pixel at a time now keep his state too; none was looked for beyond the eater
  (mf: the save and recharge pads move her by a pixel up or down, which still re-seeds; Omega's push is 2 px, which
  still re-seeds).

## 2. The Novas' room (Sector 3 room 17)

### 2.1 His tiles by DMA: on (`soma_gfx.c`)

Round 4's `SOMA_DMA_TILES` (`m8-soma-engine-r4.md` 8.5) is now the default: `sa_hero_transfer` sends his frame's 2 KiB
of tiles by DMA 3 (immediate, 32-bit, 64 words a row), as Fusion's own `TransferSamusGraphics` moves Samus's. The
CPU's copy is kept only under the mutation define `SOMA_MUT_CPU_TILES`. Measured (VERIFIED, `soma-cost` with
`SOMA_PROF`, which now also records the copy's most scanlines at 0x030067FE): the copy takes at most **3 lines** by DMA
against **14** by the CPU (walking in room 17, where his picture changes most frames), and Fusion's game loop keeps all
60 frames standing and 60 walking there, against 56 and 58 with the CPU's copy (vanilla base).

**For lane S and others (frame time):** about 11 scanlines a frame given back to the V-blank on every frame his picture
changes (`lane-E-r5.md` in the shared notes).

The check: `soma-cost` part T (and `-mars-demo`): his tile copy's most lines while he walks 60 frames in room 17 within
`COPY_LINES` (4). VERIFIED, this session: PASS on both bases (3 lines). Mutation `SOMA_COST_MUTATE=cpu`
(`SOMA_MUT_CPU_TILES`): FAIL, 1 problem: 14 lines (`build/mut-cost-cpu/`). Its older mutation `slow` still FAILs
(`build/mut-cost-slow-r5e/`).

### 2.2 `soma-boss-charge`: a bot that does not hang on frame timing (`soma_boss.py`)

With the DMA on, round 4's `kite` bot (throw on a 12-frame cadence when the eye is 100-260 ahead, back-dash when
nearer) landed two spears in 3,000 frames, not three (round 4's finding, again here: FAIL). Measured in the fight
(scratch driver around `soma_boss.run`, VERIFIED):

- the Charge Core-X follows him at about 4 units a frame (his walk is 6), and comes to sit on him;
- its eye (mf `beam_core_x.c`, read) is shut 100 frames, opens, is open 160 and shooting 30, then shuts; a hit with a
  stun shuts it at once (one hit a cycle at most); shut, it ignores projectiles (status bit 15);
- **where a spear meets it:** with the core on him the eye sinks to 41 units above his feet, under the spear (which
  starts 27 px up): 140 point-blank throws there, none hit. With the core a few blocks off the eye is 73 above his
  feet, and a spear thrown with it 100-360 units ahead meets it in its first 15 frames (hits from 238, 282 and 301
  away). From further (470) none met it.

`range_bot` (new, in `soma_boss.py`): on the room's flat floor (`CHARGE_FLOOR`, x 800-1630: off it the core's height
differs), he faces the core and throws (a fresh press, at most once in 12 frames) while the open eye is 100-360 ahead;
when the core comes nearer than 100 he walks on under it until it is 110 behind, and turns. Every choice is made from
where he and the eye are on that frame. `charge()` walks him onto the flat floor (x 1100) before the fight instead of
back to the pit where the ball broke. `kite` stays for `zazabi()` and the walker.

VERIFIED, this session: `soma-boss-charge` PASS with the DMA (the eye dead in 410 frames, 4 throws, 3 hits) **and with
the CPU's copy** (a local build with the define's default reversed, not committed: 418 frames, 4 throws): the bot no
longer depends on which copy is in. Mutations still fail: `red` (`SOMA_MUT_RED_OLD`) at the eye step itself (4 hits,
38 dealt; `build/mut-boss-red-r5e/`), `corex` at the shell's X (`build/mut-boss-corex-r5e/`).

### 2.3 `soma-x-red`: no walk to the Gadora (`soma_x.py`)

With the DMA on, lane P's walker (`soma_walker.spear_at`) missed its platform jumps in Main Deck room 10 from the
arrival to the Gadora (round 4's finding; again here: FAIL, 13 steps, jumps from block (8, 20) to (13, 17) missed). The
walker is lane P's and lane P works on it this round, so it is not changed here. What R judges is the red X's colours,
not the walk, so R now puts him on the hatch's floor three blocks before the Gadora (`GADORA_SPOT`, x 1760, feet 1215:
row 18, where `spear_at`'s own goals are) and `spear_at` throws from there. A race came to light with it: the X was
found on its first frame and its OAM read two frames later, before Fusion first drew it (no entries); R now reads the
X's entries once they are drawn, within 60 frames (10 here).

VERIFIED, this session: `soma-x-red` PASS with the DMA and with the CPU's copy (the same local build as 2.2). Its
mutation `kept` (`SOMA_X_MUTATE=kept`) still FAILs, 3 problems, row 2's colours (`build/mut-x-kept-r5e/`).

### 2.4 The heavy weapon's lag again

Spike `nova_lag.py` (the MARS playtest image, `PLAYTEST=1 BASE=mars`), recorded this time so that it can be run again:
New as Soma, the save room, room 17 through door 34; `SCRIPT` = `walk:LEFT:60` then 14 times `swing:B:2,swing:none:20`
(308 swing frames); `WEAPON=25` for Claimh Solais, none for the Knife; `DEFS=SOMA_MUT_CPU_TILES` for the CPU's copy.
VERIFIED, these runs:

| Swings near the Novas, 308 frames | His tiles by DMA (now) | By the CPU (before) |
|---|---|---|
| Claimh Solais (heavy) | **64 lag frames** | 74 |
| Knife | **0** | 10 |
| The walk before them, 59 frames | 0 | 0 |

Round 4's 52 of 308 (`m8-soma-mode.md` 65.4) was measured at round 4's integration before lanes B, O, O2, P, M and D
were merged, with a script not recorded; the 74 here is the same build's CPU copy with today's trunk, so the trunk's
added per-frame work since then costs about 20 frames in 308 on this swing (INFERRED: not bisected). With `PROF=1`
(the profile itself adds lag: 71): on the heavy swing's frames **his drawing takes up to 32 scanlines** (mean 15.8; 3.1
walking) and his update up to 15 (12.4; 9.3 walking), the swing step up to 7 of it. **So the heavy weapon still lags
about a fifth of its swing frames there; the remaining cost is its picture's drawing** (`weapons.c`, lane W's turned
parts, `m8-soma-weapons.md` 18), which this lane did not change.

## 3. His red souls: a door, and UP+B at the soul's limit

`m8-soma-mode.md` 53.6 left both unmeasured: what a door does to the red souls lane O built (moved with him since
round 3, ASSUMED as the spear), and whether a second UP+B swings while a soul's drops are out (section 45 INFERRED the
swing; `m8-soma-souls.md` 6 recorded the Merman's as "neither throws nor swings").

### 3.1 A door: the thrower's objects and the Skull Archer end, the rest go on

**Aria, measured** (spike `soul_door.py MODE=door`, which now takes any red soul by its name in Aria; the soma-combat
lab's image, New as Soma, 03-23's left door into 03-13 as in round 3; for each soul the entities made by the throw
that are alive on the last frame of play in 03-23, looked for at the first frame of play in 03-13 and five frames
later; outputs `build/soma-combat/souldoor-r5*`; VERIFIED, these runs). Three ways of meeting the door: thrown at it
from x 60 and walked through (`r5-*`); thrown away from it from x 16 (`TURN=1`, `r5t-*`); a jump-throw at it from x 40
(`r5j-*`) for the short-lived ones.

| Soul (Aria's routine) | Out at the door | In 03-13 |
|---|---|---|
| Skeleton, Zombie Soldier, Waiter Skeleton, Bomber Armor, Giant Skeleton, Rock Armor (the shared thrower) | the object, 14 to 77 px from him | **ended**, every one |
| Skull Archer | the archer (22 px ahead) and its arrow (64) | **ended** |
| Axe Armor | the axe and its two trail copies | the axe goes on, its offset kept (its trail copies keep their old room places for a few frames) |
| Killer Fish | the fish (its bubbles: effects) | the fish goes on, offset kept (the bubbles end) |
| Blue Crow | the crow | goes on, offset kept |
| Siren | its entity | goes on, offset kept |
| Merman | one drop 14 px off (jump-throw) / five drops 52-178 px off (thrown away) | the near drop goes on; the far ones end (more than 32 px off the new screen: their own rule) |
| Bat, Cockatrice, Durga | none (each over before he reaches the door: the Bat thrown at it and in a jump-throw, Cockatrice at it and away, Durga at it) | |

Round 3 measured the rest: the spear goes on, the Slime and Mandragora end (`m8-soma-engine-r3.md` 2). So Aria keeps
every entity with its offset from him through the transition, and each then follows its own update: the thrower's
objects and the Skull Archer end wherever they are (as the Slime, whose update ends it when it was not drawn: the
transition clears the drawn bit, round 3; for these two the reason is INFERRED the same, their code not read), the
others go on.

**The station before:** every red soul but the Slime and Mandragora moved with him (`combat.c` `souls_room_change`).
**Built** (`combat.c` `door_ends`): the Skeleton's bone (souls.c's kind 0x11), the thrower's other variants (reds.c's
0x18) and the Skull Archer (0x15) end at a room change too. The Merman's drops already end 32 px off the screen by the
station's camera (`souls.c`), shifted with him at a door, so they need nothing (INFERRED: the station's door was not
run with the Merman). A kind added later (lane O's round-5 souls) goes on unless named in
`door_ends`: **for lane O, measure each new soul at a door with `soul_door.py SOUL="<name>"`** and add the ones Aria
ends. No RAM, tiles or patch sites.

The check: `soma-souldoor` (and `-mars-demo`), two new trials in both worlds: `bone` (the Skeleton's, thrown at the
door: the castle's thrower entity alive before and gone after; the station's bone out before the hatch and gone on the
first frame his souls are moved into room 21) and `axe` (the castle's axe, held 20 px ahead as the spear is, since
thrown free it flies off the room's edge and ends 48 px off the screen before he gets there; it lives on; the station's
axe out on both sides). VERIFIED, this session: `soma-souldoor` PASS, `soma-souldoor-mars-demo` PASS. Mutation
`SOMA_SOULDOOR_MUTATE=on` (`SOMA_MUT_SOULS_DOOR_ON`, every red soul but the Slime and Mandragora goes on, as before):
FAIL, 1 problem (the station's bone lived on into room 21; `build/mut-souldoor-on/`). The older mutation `none` is
unchanged.

### 3.2 UP+B at the soul's limit: the ordinary swing, as built

**Aria, measured** (spike `tools/spikes/soma-mode/upb_again.py`, new: the soma-combat lab's image, New as Soma, the
soul given and equipped by its name, MP 400, the castle room of arrival 0x8001; UP+B held 3 frames at frames 0, 26, 52,
78 and 104; per frame his state +0x0A, animation, MP and Aria's count of red soul entities, EwramData +0x131BE;
VERIFIED, these runs):

| Soul (most at once) | Entities out at the second press | The second press | A press during that swing |
|---|---|---|---|
| Merman (1) | its 5 drops | the ordinary swing: state 1, animation 4, MP unchanged | nothing |
| Mandragora (1) | 1 | the swing | nothing |
| Skeleton (3) | 1, then 2: thrown; at 3 | the swing | nothing |
| Axe Armor (3) | the axe and its 2 trail entities (a count of 3: 3.3) | the swing | nothing |
| Bat (3; 17 frames) | 0 (each gone first) | thrown every time | |

So at a soul's limit the press is the ordinary attack, as with too little MP or no soul (section 45, measured then).
**`m8-soma-souls.md` 6's "neither throws nor swings" is not what Aria does**: its own spike, run again here
(`red_soul.py Merman --frames 60 --again 30`), shows animation 4 and state 1 from frame 30 and the weapon's entity made.
The station already did this (`sc_soul_throw` returns 2 when as many are out as the record allows, and soma.c swings),
so **nothing was built**; the code now says why, and a check holds it to the castle.

The check: `soma-faults` part F (and `-mars-demo`), one tracer session, three souls (the Merman here; the Axe Armor
and the Bomber Armor for 3.3): the castle first (New's Aria, room 00-03 as `soma-slimehits`, each soul equipped, MP
400): UP+B throws (the Merman: MP 386, five drops), and once his state is 0 again with the soul still out, UP+B is state
1 at once with MP kept; then the station for each (his record with the soul, MP 200, the save room): UP+B throws (kind
4, the Merman's slot 0x12), and once the attack has ended (25 frames) with it still out, UP+B is kind 1 on the press
frame, MP kept, still one out. VERIFIED, this session: PASS on both bases. Mutation `SOMA_FAULTS_MUTATE=full`
(`SOMA_MUT_UPB_FULL_NONE`, UP+B at the limit does nothing, round 3's reading): FAIL, 3 problems (kind 0 at the press,
each soul; `build/mut-faults-full/`).

### 3.3 What counts against a soul's limit: Aria's entities, not throws

Found while measuring 3.2: the Axe Armor's record allows **three at once**, yet Aria swung at the second press with one
axe out. Aria's test (cvaos `sub_08034624`, read) refuses a throw when its count of red soul entities (EwramData
+0x131BE) has reached the record's "most at once", and one throw can make several such entities. **Measured** (spike
`upb_again.py`, `PRESSES=0 FRAMES=100`: one throw, the count each frame; VERIFIED, these runs):

| Soul | Its record: MP, most at once | Aria's count after one throw (frames from the press) | The station before |
|---|---|---|---|
| Winged Skeleton (spear) | 12, 6 | 2 (the spear and its hit entity) to frame 60, 1 on 61 | 1 a throw |
| Axe Armor | 22, 3 | **3** (the axe and its two trail copies), while the axe is out | 1 a throw: three axes |
| Skull Archer | 8, 4 | 1, **2** on frames 53-63 (the arrow loosed, the archer still there), 1 (the arrow) to 86 | 1 |
| Bomber Armor | 80, 2 | 1, then **2 to 4** on frames 4-52, 1 from 53 | 1: two bombs |
| Merman | 14, 1 | 6, 5 from frame 5 (the drops), 0 from 58 | 1 (the same refusal: its limit is 1) |
| Cockatrice | 24, 1 | 2 to frame 31 | 1 (the same refusal) |
| Bat, Skeleton, Killer Fish, Blue Crow, Zombie Soldier, Rock Armor, Waiter Skeleton, Giant Skeleton, Siren, Durga, Slime, Mandragora | (various) | 1 | 1 |

The station kept each throw in one slot and counted slots, so it threw a second and a third axe where Aria swings.
**Built** (`combat.c` `aria_count`, used by `sc_soul_throw`'s test): each slot counts the entities Aria counts for it:
the spear 2 (with its hit entity), the axe 3 (with its two trail copies), the Skull Archer 2 while its arrow is out
with the archer still there (its slot's arrow state and age, `reds.c`'s layout), the Bomber Armor 2 on its frames 4-52
(the thrower's slot, its variant from the record's +0xE; only "2 or more" matters, its limit being 2), every other kind
1. The axe, the bomb and the archer's window change what happens in play; the spear's 2 does not (three spears never
coexist at the throw's pace: each lasts 62 frames). The windows are Aria's frames taken as the slot's age (to a frame,
ASSUMED: the station's age was not lined up against Aria's here).
A kind added later counts 1 unless named in `aria_count` (**for lane O**: one run of `upb_again.py` each).

The check: `soma-faults` part F (3.2) with the Axe Armor and the Bomber Armor as its second and third souls (his MP
on the station 200, so that the bomb's second press is refused by the count, not by MP): the castle swings at the second
press with one axe out (count 3) and with one bomb out (count 3-4, frame 24), and so does the station, one still out.
VERIFIED, this session: PASS on both bases. Mutation `SOMA_FAULTS_MUTATE=count` (`SOMA_MUT_COUNT_THROWS`, a throw counts
one): FAIL, 2 problems: the station threw a second axe and a second bomb (`build/mut-faults-count/`); `full` fails all
three souls. The archer's window is built from the measurement and not run on the station.

## 4. RAM, patch sites, tiles, symbols

None claimed in shipped images. `SOMA_PROF` (test images only) also uses its range's last free byte, +0xE (0x030067FE),
for his tile copy's most scanlines (`m3-heroes.md` 6's row says so). New defines, each a check's breakage only:
`SOMA_MUT_EATER_PIN`, `SOMA_MUT_CPU_TILES`, `SOMA_MUT_UPB_FULL_NONE`, `SOMA_MUT_SOULS_DOOR_ON`, `SOMA_MUT_COUNT_THROWS`.
`SOMA_DMA_TILES` no longer exists (its code is the default).

The lead's notes of 2026-11-20 (sections 7-14) claimed: **IWRAM 0x03006D80-0x03006D8F**, `bonk.c` struct Bonk (lane E's
round-5 range 0x03006D80-0x03006D9F; 0x03006D90-0x03006D9F still free; `m3-heroes.md` 6 has the row); **OBJ tile 5 of
the LEVEL UP sign's slot** (its first tile row's column 5, tile 0x3C5 in slot 7) and that slot's palette row, both
only while a bonk's pieces show and the slot is not held otherwise (`m3-heroes.md` 6's bullet); **one symbol**,
`soma_f_screen_shake_v` (mf `ScreenShakeStartVertical`, 0x0806258C). No patch site. Defines, each a check's breakage
only: `SOMA_MUT_PANTHER_NO_SKULA`, `SOMA_MUT_CATO_GROUND`, `SOMA_MUT_MENU_SND_GROUP2`, `SOMA_MUT_SLIDE_NO_BLOCKS`,
`SOMA_MUT_BONK_NONE`, `SOMA_MUT_NO_SPLASH`, `SOMA_MUT_BDC_THROW_NONE`.

## 5. The suite

**At 273b222: `make test JOBS=10`: 222 unit tests OK, 282 of 282 emulator checks PASS, none failed or skipped**
(VERIFIED, this session, 2026-11-20 just after midnight; load average 16-30). The 282 are round 4's 280 and
`soma-eater`, `soma-eater-mars-demo`. `make demo` SHA-1 dd23692dbd8787068720772cbe6e79478843525d.

The run before it, `make test JOBS=10` on the same code, 2026-11-19 night (the laptop's load average 38-50 on its 16
cores while it ran, with other lanes' suites): **222 unit tests OK**; of the **282 emulator checks** (280 + `soma-eater`
and `-mars-demo`), 150 PASS and 4 FAIL in the run, every failure a runner stopped at its wall-clock limit in a check
that does not touch Soma (`aria-route`, `fusion-bounds-mars`, `save-survival`, `fusion-elevator`), and 128 never ran:
`test_emu.py` runs each job's checks in one process, and a check that dies of anything but a runner error (here
tracers killed under the load: a broken pipe, a JSON reply cut at 16 KiB, a screenshot missing) ends its job's
remaining checks. The 132 were run again with `--jobs 8` (load 10-20): 117 PASS, the four earlier failures among
them, and `fusion-elevator-mars` dying the same way and ending its job; the last 15 then ran (`--jobs 7`, and that check
alone): 15 PASS. **So every one of the 282 checks has passed on this tree, none failed for a reason of its own**; not
in one run. A comment-only edit of `combat.c`, `soma.c` and `soma_gfx.c` came between the first run and the re-runs
(`make demo` SHA-1 dd23692dbd8787068720772cbe6e79478843525d before and after: the same bytes).

**At 3849df3 (the lead's eight notes, sections 7-14): `make test JOBS=10`: 222 unit tests OK; of the 282 emulator
checks, 169 PASS and 6 FAIL in the run**, every failure a runner or tracer stopped at its wall-clock limit in a check
that does not touch Soma (`fusion-bounds`, `fusion-bounds-mars`, `crossing-roundtrip-aria`, `fusion-elevator`,
`fusion-checkpoint-mars`, `crossing-progress`), and 107 never ran (job groups ended by tracers killed under the load:
broken pipes, a screenshot missing; load average 45-58 with two other lanes' suites). The 113 were run again
(`--jobs 8`, load 28-38): **113 PASS. So every one of the 282 checks has passed on this tree**, none failed for a
reason of its own; not in one run (VERIFIED, this session, 2026-11-20 night). `make demo` SHA-1
4a2e9b11cad670bea73b2b69ca59a89c9f716324.

Also run alone during the work (each VERIFIED, PASS, both bases where the check has two): `soma-eater`, `soma-cost`,
`soma-boss-charge`, `soma-x-red`, `soma-faults`, `soma-souldoor`, `soma-reds`, `soma-reds-thrower`, `soma-redsouls`,
`soma-souls-red`; and `soma-boss-charge`, `soma-x-red` with the CPU's tile copy (2.2, 2.3).

## 6. Not done, and for others

- **The heavy weapon's drawing** (2.4): up to 32 scanlines a frame near the Novas; lane W's code. The Soma in the SA-X's
  place (lane S) does not add a second software turn: it turns its heavy weapon's parts by an OAM matrix (hardware) and
  measured 1-3 scanlines a frame for its step and 1-4 for its drawing on MARS, with his CPU tile copy (lane S's word,
  `m12-sax-soma.md` 3.2; not measured here). The SA-X's room is worth measuring again once this branch's DMA copy is
  merged (`tools/spikes/sax-soma/frametime.py`, `OLD=1`).
- **Lane O's round-5 souls** at a door and against the limit: each new kind goes on and counts 1 until measured
  (`door_ends`, `aria_count` in `combat.c`; the two spikes take any soul by its Aria name).
- **Walking out of a Samus Eater's pit** is impossible for him (half walk in liquid, a Reading of round 4); jumping out
  works. If the lead drops the water Reading, walking out works as for Samus.
- The Bat, Cockatrice and Durga were never out at a door in Aria (two tries each for the first two, one for Durga);
  left going on, as before.
- `soma-boss-nettori` still puts him on the pillar before Nettori; walking the pits there (lane B's `WALK=1`) was not
  tried again.

**The lead's playtest notes of 2026-11-20: lane E's eight (sections 7-14).**

The lead played round 4's image and wrote notes (`00-lead-directives.md`, 2026-11-20); the coordinator gave lane E
eight of them, on this branch after c5b3af3. None had been changed by another round-5 branch (VERIFIED: `git log` of
every `claude/r5-*` branch over the files involved, before starting). Each is below with what Fusion or Aria does (read
or measured first), what was built, its check step and its mutation. Every check named was run on both bases where it
has two, and every mutation run once (VERIFIED, this session, `build/r5f/`, `build/mut-*/`).

## 7. With Skula, Black Panther under water

The lead: "Skula allows fast water movement, but Panther is still not allowed. Skula needs to allow underwater Panter
use."

**Before.** The water rule of 2026-11-19 (`combat.c` `guard_step`) refused the panther whenever he was in a liquid
(struct Water +0 not dry), Skula or not; Skula already freed his walk there (VERIFIED, read).

**Built** (`combat.c`, ae392e9): the refusal stands aside when struct Water +0 is `WT_SKULA` (2), the state Skula puts
him in. Not compared with Aria: the lead's rule (Aria's panther under water was not measured).

**Check:** `soma-fixes-1118` step `wet` (Sector 1's room 0/8 with water given, R+RIGHT 20 frames): without Skula the
panther stays off, 2.25 px; with Skula it is on, **73.5 px** (VERIFIED, both bases PASS). Mutation
`SOMA_FIXES_MUTATE=skula` (`SOMA_MUT_PANTHER_NO_SKULA`): FAIL, "with Skula Black Panther did not dash in water",
28.5 px, the panther off.

## 8. Catoblepas in mid-air

The lead: "Allow use of catoblepas in midair".

**Aria** (m8-soma-mode.md 61, measured then): no breath in the air; held R in a jump breathes from the landing.

**Built** (`soma.c` `soma_breath_ok`, 2132472): the ground is no longer a condition. **Reading:** in the air the breath
holds him as on the ground (no key acts, he stops across) while he rises or falls on his own; so a jump's rise is cut
as when A is let go (INFERRED from the figures: he lands at frame 26 breathing, 43 without the breath).

**Check:** `soma-stone` step `air` (a jump, R held from frame 4): breath on every frame 4-25 in the air, MP spent there
(80 to 76), landing at 26 still breathing (VERIFIED, both bases PASS). Mutation `SOMA_STONE_MUTATE=ground`
(`SOMA_MUT_CATO_GROUND`, the old rule): FAIL, no breath in the air (frames 0-42), breath from the landing (43).

## 9. His pause menu's sounds after a pause from his landing

The lead: "If you access the pause menu in Soma's landing pose, the sound doesn't work".

**Cause** (VERIFIED: read and measured): his landing's sound (187) and every sound of his menu went to the same Fusion
track group, 2 (Aria's player 5's map in `sound.c`). Fusion's pause freezes the groups of mask 0x4D (0, 2, 3, 6) that
are playing (mf `music_wrappers.c`, read) and marks them (+0x1E bit 0) so that nothing starts on them until the game
resumes. A pause opened while 187 played left group 2 frozen, and every sound of his menu was refused
(`tools/spikes/soma-mode/land_pause.py MODE=land` before the repair: four presses, each counted by `sound.c` as lost).
**The cause is `sound.c`'s routing, not his menu's code**: the presses reached `sound.c` (its counters), which could
not start them on a frozen group. After the repair the same spike counts five started, none lost. Lane M2 measured the
same parking for his other group-2 sounds (`tools/spikes/soma-menu/menu_audio.py` on its branch; lane M2's word, not
measured here): his jump 185 lasts 14 frames, landing 187 11, hit 179 19, back-dash 169 23, slide 189 41, and a pause
within any of them silenced his menu (the Potion's 0xF8 after a hit among them). The routing below covers them all.

**Built** (`sound.c` `soma_snd_menu`, 17b83b1): his menu's sounds go to group 5, the group Fusion's own pause screen
plays its sounds on (mf `sound_entries.s`, read: the map's cursor 0x11B, 0x202), which the pause never freezes.

**Check:** `soma-fixes-1118` step `pause` (START on the frame he lands, then a cursor press): group 2 frozen holding
187; the cursor's 0xF1 (241) starts on group 5 and plays 4 frames; none lost (VERIFIED, both bases PASS). Mutation
`SOMA_FIXES_MUTATE=menusnd` (`SOMA_MUT_MENU_SND_GROUP2`, group 2 as before): FAIL, started 0, lost 1.

## 10. His slide breaks beam blocks

The lead: "Make slide break beam-breakable blocks".

**Built** (`combat.c` `sc_slide_blocks`, called by `soma.c` on every frame of the slide; eada874): the column a frame's
slide ahead of his front edge, at his low body's two heights (4 px over his feet and 4 px under his slide's top);
a block there whose behaviour is a shot block (mf ClipBehavior 16-21 and 27-31, the set lane O2's dive kick takes,
7d246c3) gets Fusion's `ClipdataProcess` with the beam's action (6), as his swing's blade does, so he slides on
through it. Bomb, missile, Power Bomb, speed, Screw Attack and crumble blocks stay walls to the slide. Lane P was
told (the logic counts it).

**Check:** `soma-fixes-1118` step `slide` (a corridor laid in room 0/8 with the floor's own clip; one single shot block,
the room's clip 0x52, at cell 7 of row 10): the slide breaks it (it reads 0 after) and he slides from x 608 to 393
(Fusion units, 4 to the pixel) past it; a speed block in the same place stays and stops him at 536 (VERIFIED, both
bases PASS). Mutation `SOMA_FIXES_MUTATE=slide` (`SOMA_MUT_SLIDE_NO_BLOCKS`): FAIL, the block stays (0x52), he stops
at 536.

**Per frame:** two clip reads a slide frame (unmeasurable against his update's 8-9 scanlines).

## 11. The Hippogryph's head bonk

The lead: "Hippogryph is missing the head bonk animation and sound".

**Aria** (cvaos `sub_08017CC8`, read; `tools/spikes/soma-mode/hippo_bonk.py`, measured in the castle room of 0x8001):
on the stop's frame Aria plays song 0xB8 (184, player 4), makes five pieces (`sub_080331D8`, each moved by
`sub_080330F4`) and starts a vertical screen shake of 16 frames (a random 0-7 px a frame,
`sub_08011FC0(1, 0x10, 0, 7)`). Piece i (v = i - 2): made at his place + v/2 px + a random +-1/2 across and 16 px
up + a random +-16 px; moving at v/2 px a frame + a random +-1/4 across and -1.5 + a random +-1/4 down; still on the
frame it is made, then its fall speeds up 1/8 px a frame; gone 32 px off the screen. Each is one 8 x 8 entry, the
common sheet's cell at row 6 and column 1, Aria's OBJ row 6, a random horizontal flip, at its place less (4, 4).
(VERIFIED, read and measured.) The stop itself (state 6, animation 37 for 21 frames) was built in round 4
(`m8-soma-mode.md` 42).

**Built** (`bonk.c`, new; fe98497): on the stop's frame the song (`sound.c` event 20), Fusion's own vertical shake for
Aria's 16 frames (`ScreenShakeStartVertical(16, 0x81)` at 0x0806258C, `symbols.txt` `soma_f_screen_shake_v`; lane B
names the same address `sa_ScreenShakeStartVertical`), and the five pieces from a seed: Aria's ranges, the seed's own
random figures, their places in closed form of their age. **Reading:** the shake's amplitude is Fusion's, not Aria's
random 0-7. Their tile goes to column 5 of the first tile row of the LEVEL UP sign's slot (`combat.c` `lv_free_slot`;
the sign takes columns 0-4, the element hit effects 8-31) and Aria's row 6 to that slot's palette row: none drawn while
the slot is held (a broken canister, Shadow Knight: `elemfx.c`'s rule), an element effect of another row is out, or no
slot is free. State: struct Bonk, IWRAM 0x03006D80-0x03006D8F (lane E's round-5 range).

**Check:** `soma-hippo` part B (in trial G: the rise meeting a ceiling poked into the Main Deck's docking hall): the
stop on frame 5; song 184 from that frame; the shake's timer 15, 14, 13 on the frames after; five pieces drawn on
each of the 23 frames judged; their tile the common sheet's cell (6, 1) and their palette row Aria's row 6 (VERIFIED,
both bases PASS). Mutation
`SOMA_HIPPO_MUTATE=bonk` (`SOMA_MUT_BONK_NONE`, the stop alone): FAIL, 5 problems (no song, no shake, no bonk, no
pieces, no tile).

**Per frame:** nothing while no bonk is out; while it is, five entries' places (a multiply each) and, in the V-blank,
16 colours and one 32-byte tile once.

## 12. The splash in water

The lead: "Water has no splash animation". The coordinator: Fusion's splash or Aria's, whichever the station draws for
Samus.

**Read and measured:** the station draws Fusion's own for Samus: environmental effect 5 (jumping in or out of water; 6
walking), started by `SamusUpdateEnvironmentEffect` and drawn by `SamusDraw` (mf `samus.c`, read). For him the update
still runs (his drawing replaces only `SamusDraw`): the effect and its frames ran, and nothing was drawn
(`tools/spikes/soma-mode/splash.py`, `HERO=soma` and `HERO=samus`, VERIFIED). The update also plays the splash's sound;
for him that was never missing (INFERRED: the same function runs; not listened to separately).

**Built** (`soma_gfx.c` `sa_hero_draw`, d1f55cf): effects 5 and 6's OAM frames are copied as `SamusDraw` copies them,
each frame's parts at the effect's place, 2 px lower, at his priority, before his body. Fusion's common tiles and
palette row 3. Only the water's two kinds: her run's dust, her breathing bubbles and her lava are hers.

**Check:** `soma-water` part P (water given to the Main Deck's docking hall, as `soma-water` gives it; Samus then Soma
fall in from 60 px over it): Samus is the reference: his splash's entries equal hers, by world place and tile, on all 28
frames from the effect's start (VERIFIED, both bases PASS). Mutation `SOMA_WATER_MUTATE=splash` (`SOMA_MUT_NO_SPLASH`):
FAIL, his entries absent where hers are.

## 13. Mandragora while crouched: a question, nothing built

The lead: "Soma can't use Mandragora while crouched (he needs to be able to)".

**Aria** (`tools/spikes/soma-mode/upb_again.py` with `PRE=DOWN:10`, measured with Mandragora and the spear): from a
crouch, UP+B with DOWN let go throws (he stands: state 2, animation 22); DOWN+UP+B is the crouched swing (state 1,
animation 6), as is DOWN+B; DOWN alone, nothing. Aria has no crouched use of a red soul. **The station does the same**
(VERIFIED: a change that let UP+B throw from the crouch changed nothing, because it already throws once DOWN is let
go; the change was taken out).

So "use while crouched" needs a button rule: which press, with DOWN held, throws instead of swinging. That is the
lead's choice; the options went to the coordinator (2026-11-20): (1) DOWN+UP+B throws from the crouch (the crouched
swing keeps DOWN+B); (2) DOWN+B throws instead of the crouched swing; (3) another press (R+B or L+B) while crouched;
(4) Aria's rule kept, and the throw allowed where a low ceiling keeps him crouched. And whether for Mandragora alone or
every red soul. Lane O owns Mandragora's other changes tonight; this note touches only the crouch condition.

## 14. A red soul's end lag cancelled by the back-dash

The lead: "Red souls should have their end lag cancelable with backdash". (The directives' entry reads "as in Aria:
measure".)

**Aria, measured** (`tools/spikes/soma-mode/upb_again.py` with `CANCEL=3,41 ABIL=1`: UP+B, then L pressed afresh every
other frame from frame 3; the back-dash's soul owned): **Aria does not cancel a throw.** The spear, Mandragora, the
Merman and the Skeleton's bone each run state 2 on frames 0-22, every L in it does nothing, and the back-dash starts on
frame 26: L on frame 23 (the frame the state ends) is lost and L on 25 starts it (VERIFIED, four souls;
`m8-soma-engine-r3.md` 1 had found the same for the spear). So the lead's rule is a change from Aria, built as
asked: **the lead may want to know Aria does not do it.**

**Built** (`combat.c` `sc_bd_cancel`): **Reading:** the ground throw (kind 4) takes L as Aria's ground swing does, on
the same frames (from the frame after the press to the state's last; on the frame the state ends L is lost), and the
back-dash out of it is the swing cancel's (3.75 px on its first frame). The soul, thrown on the press's frame, flies on.
An air throw is not cancelled (the back-dash is a ground move); one that lands goes on as a ground throw and can be
(INFERRED from the code, `sc_landed`; not run).

**Check:** `soma-bdcancel` trial `throw-8` (the spear thrown, L on frame 8): the castle is held to Aria (no back-dash,
state 2 on frame 8); the station is held to the castle's own throw up to frame 7 and, from frame 8, to the castle's
`cancel-6` from its frame 6 (the back-dash's animation, sound and travel), with no weapon drawn; and its spear is out on
every frame 1-9, its step unchanged by the cancel. Mutation `SOMA_BDC_MUTATE=throw` (`SOMA_MUT_BDC_THROW_NONE`, L
ignored as in Aria): FAIL (VERIFIED), "the station's back-dash animation starts on frame None, the castle's (the lead's
rule) on 8", no back-dash sound, 58 differences.
