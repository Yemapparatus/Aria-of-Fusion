# M1 crossing prototype

Status (2026-11-11, after the hero ports' integration): the demo is **one adventure across both worlds with one save,
played by the hero you choose**. Power-on shows the kernel's new/continue screen; New asks SAMUS or SOMA, and that
hero plays both the station and the castle (`m3-heroes.md`). Since stage 4 (`m4-demo-world.md`) the two worlds meet
at one of their own boundaries, Sector 1's elevator and the castle's hall `00-04`, and each side has a save point
two rooms from it: a station pad and a castle statue. A save at either records both worlds and both heroes; dying, a soft reset and Continue bring everything back as it was
at that save, also after a power cycle; two adventure files. Part A is the play guide (A.1-A.2) and the record of
what was measured. The same demo also builds on MARS's base patch (`make demo-mars`, the one the lead plays; what
differs: `m1-mars-base.md` section 10). Part B is the stage-1 record of the kernel hand-over and the contract for the
engine tracks; its section numbers (1-10) are unchanged and other documents cite them. The engine tracks are
documented in `m1-fusion-track.md` and `m1-aria-track.md`, the shared save in `m1-shared-save.md`, the front end and
the integration of save points in `m1-front-end.md` sections 13-17, the heroes in `m3-heroes.md`.

All addresses are **vanilla** GBA bus addresses unless marked "image". Claims are tagged **VERIFIED** (measured in
this session; the method is named), **INFERRED** or **ASSUMED**. Everything here ran in mGBA 0.10.5 with its HLE BIOS
only (the headless runner or the save-chip tracer, which is the same emulator core). **Nothing has run on hardware.**

# Part A. The prototype

## A.1 Play it

```sh
make demo-mars   # the lead's game: build/demo/aria-of-fusion-demo-mars.gba (MARS base plus the demo seed)
make demo        # the same on unmodified Fusion: build/demo/aria-of-fusion-demo.gba
```

Open the image in an emulator (mGBA was used for every test). Start with **no save file or a fresh one**. A save file
of the original Fusion or Aria of Sorrow, or of an image built before today, shows two EMPTY files; do not use a save
you care about (A.2).

1. **Power on.** After about 0.1 s of black the screen reads ARIA OF FUSION, FILE 1 and FILE 2, each EMPTY. D-pad to
   move, A to choose, B to go back. No sound.
2. **New, and the hero.** On FILE 1 press A, then A on NEW. The screen asks which hero: UP for SAMUS, DOWN for SOMA,
   then A. That hero is yours for the whole adventure, in both worlds (no swap yet).

**The world of the demo** (stage 4, `m4-demo-world.md`): one boundary joins the two worlds. **Sector 1's elevator,
ridden UP, is the castle's hall `00-04`; the left door of `00-04` rides down into Sector 1.** Each side has a save
point two rooms from the boundary. What follows is the MARS demo (`make demo-mars`); the vanilla demo is the same walk
with the differences noted at the end.

**As Samus** (she starts on the station):

3. About a third of a second of black, then Fusion's elevator carries her down into Sector 1's elevator room and she
   stands on its platform (about five seconds). She has the seed's kit (every beam, missile and suit).
4. **The station's save.** Tap RIGHT once (after a ride she stands facing you and ignores UP and DOWN until you turn
   her), walk RIGHT and shoot the hatch. Next is the navigation room: **run through without stopping** (the pad in
   its middle seizes a hero who stands on it: "The navigation pad" below). Shoot the next hatch: the save room. The
   pad is in the middle and only takes a hero who **lands on its top**: walk down the steps until she stands in
   front of it and jump straight up. "Save data?", A, "Save complete.", A. One door further right is the recharge
   room.
5. **Into the castle.** Back LEFT to the elevator room, jump onto the platform, stand in its middle, UP. The elevator
   rises (about two and a half seconds), half a second of black, and **Samus** stands at the left edge of the castle's
   hall `00-04` with the kit and energy she had. The number at the top left is her energy, the lower bar her
   missiles, and the two small numbers under the bars her missiles and power bombs. START opens Aria's pause screen:
   it says SAMUS, with her energy, missiles and power bombs (Soma's level and stats are still listed under her name,
   and its other pages are Soma's things); B closes it.
6. **Her weapons in the castle** are Fusion's, on Fusion's buttons: B fires the beam (hold it to charge), R held and
   B a missile, DOWN twice the ball, B in the ball a bomb, R held and B in the ball a power bomb (the screen
   brightens for two seconds; Fusion's growing ring is not drawn), a running jump the Screw Attack; L is set to aim
   diagonally (tried in the verification: she aims diagonally up and her shot leaves that way). Each of the others
   hurt zombies in the checks. SELECT and START stay Aria's. **Try the ball and the bombs one room further on
   (`00-05`), not in this hall:** the hall's railing is drawn in front of her as it is in front of Soma, and it hides
   the ball and a bomb almost wholly (at the left edge, where she arrives, wholly; looked at in the verification).
7. **Back to the station.** Turn and walk LEFT out of the door beside her: black, and the elevator carries her down
   into Sector 1 with the energy the castle left her.
8. **Further into the castle, and back.** RIGHT out of `00-04` is `00-05`: its wooden door opens for her as she comes
   in and closes behind her. Beyond it: a pool (she sinks; enemies in it cost a few points of energy; leave it by the
   steps on the right), and on the right the save room `00-36`, where the statue saves her and fills her energy,
   missiles and power bombs (stand in front of it, UP, A). **The way back** (new since the integration of stage 4;
   before it the wooden door never opened for her from inside and she was shut in; rewritten by the independent
   verification, which could not repeat the earlier wording): LEFT out of the save room. At the top of the steps a
   low wall stops her: clear it with a **short hop** (hold A for about a fifth of a second; a tap does not clear it,
   and a full jump lands her on the staircase above, which leads up into the room and not across). She drops into
   the pool: walk LEFT along its floor to its left wall (a Merman costs about 3 energy on the way), **jump out with
   A and LEFT held**, walk LEFT down the mound to the wooden door and stand against it: after about a second it
   opens and walks her through into `00-04`. LEFT again and she is on the station.

**As Soma** (he starts in the castle):

3. About half a second of black, then Soma stands at the door of the castle's first room `00-00`, facing into it, with
   a new game's state (level 1, 320 HP, 80 MP).
4. **The statue.** Walk RIGHT out of the door: a long corridor (`00-03`; its wooden door holds him about two seconds
   under the area's name, and its enemies cost a new Soma about 20 HP), then `00-05`, a tall room. Its stairs lead
   down to a platform against a pillar, and RIGHT goes no further: **turn round there and walk LEFT off the
   platform's end.** He drops onto the ledge above the wooden door. Then RIGHT: off the ledge, over the mound,
   through the pool (he swims) and with a jump over the low wall on its far side; the door at the bottom right is the
   save room `00-36`. At the statue UP, then A.
5. **Onto the station.** From the save room walk LEFT across the lower floor of `00-05` (over the pool) to the wooden
   door in the left wall. Stand against it: after about a second it opens and walks him through into the hall
   `00-04`. Keep LEFT, out of its left door: half a second of black, and Fusion's elevator carries **Soma** down into
   Sector 1's elevator room, in his white coat, with his own HP and MP at top left. He walks, jumps, has his
   back-dash and slide, and fights as in the castle: B swings the weapon he has equipped and holds him where he
   stands until the swing is over; UP and B throws his red soul (a new Soma has the Winged Skeleton's spear, 12 MP;
   any other red soul does nothing yet); his MP comes back by itself, 1 about every second. X parasites and recharge
   pads refill him. A hit costs him far more than it costs Samus (in the checks one touch of the large sprite of
   Sector 1's room 21 took 177 of his 320 HP; the figure is provisional).
6. **The station's save, as Soma.** Tap RIGHT, walk RIGHT, open the hatch with a swing (B). In the navigation room
   **jump over the middle of the pad** (standing or walking on it seizes him and opens MARS's hint screen: about
   nine seconds of pressing A, "The navigation pad" below). Swing at the next hatch: the save room. From the edge of
   the floor hop onto the pad's top: "Save data?", A, "Save complete.", A. This is his save like any other: dying
   anywhere afterwards brings him back to this pad.
7. **Back to the castle.** LEFT again, the pad jumped again. In the elevator room the platform is higher than he can
   step: jump onto it **from the flat floor to its right, not from the slope** (a miss drops him into the bowl under
   the platform; he walks out of it on either side, so walk RIGHT up to the flat floor and jump again). Stand in the
   middle, UP: the ride, black, and Soma is at the left edge of `00-04` with the HP and MP the station left him.
8. **Where else he can go.** In the castle the eleven rooms west of the first boss (`00-00` to `00-09`, the save room,
   the warp room) and the boss room `00-10` itself. Walked in the independent verification beyond the route above:
   back up from `00-05`'s lower floor (from the top of the low wall a jump onto the small ledge to its right, a jump
   LEFT onto the staircase, up to the pillar, a jump RIGHT onto the upper staircase), `00-06`, the foot of `00-09`
   and the boss room `00-10`, where the Creaking Skull fights as in Aria and the door stays shut behind him; and
   from `00-03` back into `00-00`, where Mina stands. Not walked: `00-02`, the warp room `00-01`, `00-07`, `00-08`.
   On the station the recharge room one door beyond the save room refills him ("Weapons and energy fully
   restored."). **Do not step off the ledge of the room beyond it (1/0).** It is a drop he cannot climb back: about
   50 seconds of jumping in the verification never brought him higher than the platform below the ledge, so the save
   room, the elevator and the castle are out of reach from there until he dies or you soft-reset (either returns him
   to his last save; the room's Hornoads cost him 21 HP a touch). Samus climbs back with full jumps on both demos.
   Save first.

**On the vanilla demo** (`make demo`) the same walks work for both heroes, both saves included, with these
differences: Samus has a new game's kit and nothing else, so Sector 1's entrance and the castle are all she reaches;
the elevator ride up takes about four and a half seconds; and the navigation pad opens Fusion's own opening
briefing instead of MARS's hint (next paragraph).

**The navigation pad** (the room between the elevator and the save room). A hero who stands on the pad's middle is
seized by it, on both demos and whoever the hero is: Soma whenever he walks over it, Samus when she stops on it (she
passes if she keeps running). On the MARS demo it opens MARS's hint screen, and about nine seconds of pressing A
free the hero. On the vanilla demo it opens Fusion's own first briefing (the text about the samples from SR388 and
"The cause of the explosion is as yet unclear. Investigate."): it does end, after about 42 seconds of pressing A
(169 presses in the verification's run), and the hero walks on; nothing is changed by it, so it plays again every
time. Jumping the pad (Soma) or running across it (Samus) avoids it.

**One oddity of this world:** the Main Deck's own Sector 1 elevator still rides down into the same elevator room, but
from there UP is the castle, not the Main Deck. On the MARS demo Samus can go round by the tubes and another sector's
elevator (by the survey's model; not walked).

**A way back to the start, on the MARS demo only.** START on the station opens MARS's map screen, and L there
asks "Warp to start?" (the cursor begins on No). Yes puts whichever hero is in play on the elevator platform of
Sector 1's room 1/41, where Samus's demo starts: Samus with the energy of the station's last record, Soma still
Soma with the HP he had. From there RIGHT leads to the save room and UP rides into the castle. This is the way out
of room 1/0 for a Soma without the double jump. The vanilla demo has no warp.

**For either hero:**

9. **Dying.** Each hero dies his or her own death in either world: Samus, Fusion's (the screen goes black round
   her, then white); Soma, Aria's fall, on the station against Fusion's black and white. Then black, and you are back
   at the last save, both worlds and both heroes as they were there. Before the first save, dying starts the
   adventure again. No GAME OVER, no title, no menu.
10. **Soft reset** (in Fusion's world: A+B+START+SELECT; in Aria's: hold A+B+SELECT, then START) goes to the screen.
   The file line names the hero and where the last save was. A, then CONTINUE: back at the last save.
11. **Power off and on**, at any moment: the screen shows the file as of its last save; CONTINUE goes there.
12. **FILE 2** is a second, separate adventure, with either hero. Neither file ever changes the other. ERASE asks first.

What to look for: black only between rooms at every crossing (the longest about half a second), at a death after the
game's own death animation, at Continue and at New; never a title, logo, file select, save prompt of the other game,
GAME OVER screen or menu of either game; the hero who walks into a crossing is the hero who walks out, with the same
energy or HP and MP.

How sure this is: every numbered step above for Samus (3 to 8, the way back from the statue included, twice: from
where the statue's save leaves her and from where a restore puts her) and for Soma (3 to 7) was walked with real key
presses from New by the `heroes` and `heroes-mars` checks on exactly these images (VERIFIED, mGBA 0.10.5 with its
HLE BIOS). An independent verifier then walked the guide again on both images with keys of its own, left the routes,
and corrected this guide where it could not repeat it (`m4-demo-world.md` section 10: the way back from the statue,
the navigation pad, the bowl, the drop in 1/0, the railing of `00-04`, MARS's warp). Also walked by the checks: Samus's missile, bomb, power bomb and Screw Attack in the
castle's save room; Soma's swing while walking and his red soul in Sector 1's elevator room; Samus dying on the
station and in the castle and Soma dying in the castle and on the station (the station death by making the room cold
with a poke: no enemy stands on the route), each coming back at the last save; Aria's soft reset and Continue at the
statue as Samus; a power cycle and Continue for each hero. Her weapons against enemies, his fighting frame by frame
against Aria's, and both heroes' sounds are proved by their own checks on other images of the same code
(`m3-heroes.md` section 4). FILE 2 with the other hero, a visitor killed by an enemy of the other world, a save in
each world as each hero followed by a death in each world, each game's soft reset and a power cycle were run by the
verifier on these images (40 cases, all as the guide says). Nobody has listened to anything, and nothing has run on a GBA or a flashcart. The sections below (A.2
to A.8) are the record of the demo as it was before stage 4: where they speak of the tube room, `03-23`, `03-20` and
the save room `03-21`, those links are now `crossings/links-statue-loop.json`, kept for the older checks.

**What is wrong or missing with a visiting hero** (`m3-heroes.md` section 5 has the full list):
- **Samus in the castle, the worst one: the castle slows to about half speed while she fires among enemies** (three
  zombies in `00-03`: about 50 %; `00-05` on this route: 63 to 97 % depending on the weapon; a room of five skeletons
  slows under her feet without a shot). Soma is not affected. Measured by the verification of stage 4, not repaired.
- Samus in the castle, also new from the verification: Merman splashes and Aria's LEVEL UP text are drawn in her
  suit's colours (dark red, a black bar), and the ring of an absorbed soul black; she cannot break candles; an enemy
  beside a door can knock her back through it.
- Samus in the castle: her shots and hits are scaled by provisional figures (shot damage x 17, hits on her half of
  Aria's); the Speed Booster, ice, wave and wide shots were not tried one by one; ice does not freeze; her sprites
  can hide behind Aria's foreground; the pause screen has no portrait of her and its other pages are Soma's; some
  slopes make her float; she sinks in water.
- Soma on the station: only one red soul is built; a blade is drawn only for the Knife and the Baselard (other
  weapons swing and hit without one); his colours ignore Fusion's fades; no double jump; Fusion's pause status
  screen shows Samus; navigation pads seize him if he walks over their middle; heat and cold hurt him whatever suit
  Samus has.
- **What crosses and what does not:** Samus's whole kit (energy, missiles, power bombs, weapons, suits, the upgrades
  MARS counts) crosses both ways. Soma's HP and MP cross both ways, and the station reads his equipped weapon and
  red soul from his record; the rest of him never changes on the station. What Samus collects in the castle (gold,
  items, souls, experience) is Soma's; a tank Soma touches on the station is Samus's.

## A.2 What is kept, what is lost, and what will surprise you (read before playing)

**One checkpoint for the whole adventure.** A statue save (or, in images where one is reachable, a station save)
records both games: the saving game's own save, and the other game's state as the hero left it at the last crossing
(its live copy). Continue, death and soft reset all return to exactly that; play since then is lost, as in both
original games. A crossing never saves. VERIFIED (`adventure`, `adventure-mars`, `adventure-station`; `m1-front-end.md`
section 17).

**Kept across a crossing** (unchanged, VERIFIED by `crossing-progress` and `adventure`): everything each game's own
save holds; each hero comes back as he or she left. **Not kept**, because the games' saves do not hold it either: the
state of the room you left (enemies respawn, a hatch you opened closes again) and the hero's momentary state (Samus
arrives standing; Soma's MP regenerates a little during a fade-in).

**What the save brings back.** Soma at the statue (healed by it, as in Aria), with everything he had when he saved.
Samus with everything she had when she last walked into the tube before that save (her position is the tube room's
mouth, where she will next arrive). A death of either hero restores both. VERIFIED (`adventure` P1: Soma's whole slot
state compared with the save, Samus's whole save state compared with her state when she left before the save).

**What will surprise you:**
- **The castle in this demo is small and joined by data, not by walking.** `03-23`'s left door does not lead into the
  Dance Hall's big room `03-13` any more, but to `03-20` beside the save room (a hand-over inside the castle, half a
  second of black), and the save room's door leads back to Samus. The reason: from `03-23` no castle statue can be
  reached on foot by a new Soma. `03-13` is closed for walking between room x 471 and 552 (Soma stops there from
  either side; jumping and attacking do not pass; VERIFIED in the emulator), so `03-23` and the east end of `03-13` are
  an island that, in vanilla, only Inner Quarters `04-03` reaches (which is the crossing's door); and `03-13`'s enemies
  took a level-1 Soma's HP from 164 to 11 in about 13 seconds of trying to pass (VERIFIED once, scratch run, not a check). This applies only to the demo
  (`crossings/links-demo.json`); every other image and check keeps `03-23`'s left door as the ordinary door into
  `03-13`.
- **From `03-20` you can also walk left and down** into the west part of the Dance Hall (`03-18`, `03-25`, the west end of
  `03-13`, enemies). The only way back to Samus from there is through the save room. Not explored beyond that.
- **Holding LEFT through the tube** carries Soma straight across `03-23` (one screen) into its left door: you land in
  `03-20` without stopping. Let go of LEFT in `03-23` to stay.
- **Arriving at the save room's door walking left takes you out of the castle**: the save room's only door is the
  crossing to Samus.
- **The station side has no save point you can reach.** No Fusion save station is reachable on foot from the tube room
  on either base (room 20's way on is a ledge; on MARS the station is closed by items with the base patch's defaults).
  The station save, Samus's death and Continue on the station side work (VERIFIED with test data, `adventure-station`
  and `fusion-checkpoint`), but in the demo you only save in the castle, so a Continue or a death always puts you at the
  statue as Soma, and Samus waits at the tube's mouth.
- **After a Fusion death or a Continue at a station** Samus plays Fusion's own "loading a save" animation, about 5 s,
  before she can move. Fusion's death ends on its own white screen, then cuts to black.
- **After a statue save** Aria's own SLEEP ("Pause the game?") is refused in the pause menu: it would write the castle's
  live copy behind the adventure's back.
- **Two adventures, one save chip.** Fusion's file C and Aria's file 3 do not exist. A save file from the original
  games shows two EMPTY files and nothing warns you; after NEW, **an original Aria save is destroyed** (Fusion's
  start-up rewrites rows the original Aria uses) and an original Fusion save is overwritten as soon as the adventure
  saves (`m1-shared-save.md` 17.4, `m1-front-end.md` 7). Use a fresh save file.
- **Power cuts.** A power cut during a statue save leaves the save before it (or, if the cut comes after the save's
  record, the new one); never a mixture (VERIFIED, `adventure` P3 and `save-checkpoint`; what is left: `m1-front-end.md`
  section 10). A cut in the middle of a death's or Continue's restore loses nothing.
- **Endings** are unchanged and were not run: the credits of either game end at the kernel's screen (INFERRED), and
  each game's own ending save writes that game's committed copy outside a kernel commit (`m1-fusion-track.md` 15.2,
  `m1-aria-track.md` 12.10).
- **Still as before:** the Fusion story starts at event 0 with hatch security 0 (no briefing, an empty Sector 1 map);
  the tube's sign still names Sector 3; `03-23` plays no music (as in vanilla). Nothing has run on a GBA or a
  flashcart (A.7).

**Images without the screen.** Test images built with a cold-boot arrival (`make combined ARRIVAL=...`) power on
straight into that arrival and keep rule D3: every power-on starts a new adventure in file 1 there. The demo is not
such an image.

## A.3 What exists

| Piece | Where | State |
|---|---|---|
| The lead's linked pair | `crossings/links.json`: exit `fusion/s1-west-tube` → arrival `aria/dance-hall-03-23` (0x8001); exit `aria/dance-hall-03-23` → arrival `fusion/s1-west-tube` (0x0001) | unchanged; every image |
| The demo's links | `crossings/links-demo.json` (`build_combined.py --links`, `make ... LINKS=`): the pair, plus exit `aria/dance-hall-03-23-west` (`03-23` door 0) → arrival `aria/dance-hall-03-20` (0x8003), and exit `aria/save-room-03-21` (`03-21` door 0) → `fusion/s1-west-tube` | demo images only (front end integration, 2026-11-11) |
| Default build | `make combined`: kernel, Fusion and Aria units, the screen at power-on, the default links | VERIFIED, `make test` |
| Demo image | `make demo` → `build/demo/aria-of-fusion-demo.gba`: the default build with the demo's links; `make demo-mars` the same on MARS | VERIFIED byte-identical to the images `adventure` and `adventure-mars` test (`cmp`; SHA-1 in their summaries as `image_sha1`) |
| Integration checks | `tools/emu_checks/adventure_play.py`: `adventure`, `adventure-mars`, `adventure-station`; `crossing_roundtrip.py`: `crossing-roundtrip-fusion`, `crossing-roundtrip-aria`, `crossing-held-keys`; `crossing_progress.py`: `crossing-progress`, `crossing-native-save` | all PASS in `make test` |

The figures in A.4 are the crossing stage's record (the lead's pair, cold-boot arrival images); they still hold and
are re-measured by the crossing checks. The adventure's own figures are in `m1-front-end.md` section 17.

## A.4 Results (VERIFIED, emulator; `make test` from `make clean`, summaries in `build/test/crossing-*/summary.json`)

### A.4.0 Current figures (integration of the shared save, 2026-11-11)

A.4.1-A.4.5 below are the stage-3 record, measured before the shared save. The crossings have since become shorter
(the save layer stopped each engine re-initialising the chip) and carry progress. Measured at integration, `make
test` from `make clean` (frames at 59.73 fps):

| Frames | stage 3 (no save) | save layer only | **now** (progress kept) |
|---|---|---|---|
| Fusion → Aria, black | 35 | 28 (29 first) | **29** (30 on the first crossing over a blank chip) |
| Fusion → Aria, trigger to hero responding | 56 | 49 | **50** (51) |
| Aria → Fusion, black | 25 | 18 (21 first) | **16** (21 on the first Fusion start-up after an Aria power-on, blank chip) |
| Aria → Fusion, trigger to hero responding | 37 | 30 | **28** (33) |

The same with L+R held through the crossing, and in all eleven crossings of `crossing-progress` where both heroes are
resumed from their live copies. Details, and where the frames went: `m1-shared-save.md` section 16.3. All within the
60-frame budget. VERIFIED (`crossing-progress`, `crossing-roundtrip-*`, `crossing-held-keys` summaries).

### A.4.1 The round trips

`crossing-roundtrip-fusion` powers the demo image on into the tube room and, in **one emulator session**, runs five
cycles of: Samus walks LEFT into the tube → crossing → Soma in `03-23` (LEFT still held) → LEFT through the ordinary
door 0 into `03-13` → RIGHT back into `03-23` → RIGHT through door 1 → crossing → Samus in the tube room (RIGHT still
held). That is ten crossings and ten ordinary-door transitions. `crossing-roundtrip-aria` runs the same circuit from a
power-on arrival into `03-23`. Both pass.

What each crossing asserts:
- **Black only.** Every frame from the exit trigger to the arrival's first lit frame is screenshotted (100 % of
  frames). "Black" means all 38,400 pixels are #000000. After the outgoing screen first goes fully black, the next
  non-black frame must come after the hand-over and must already be the arrival room in game (Fusion: game mode 1 in
  area 1 room 49; Aria: game mode 4 in room `03-23` with its main loop running). This fails if any logo, title, file
  select, white frame or stray picture is shown in between.
- **No front end or menu.** The target engine's game mode is sampled every frame after the hand-over. Fusion only ever
  shows mode 1 (in game). Aria only shows mode 4 with menu state 0 (loading, fading in) or 1 (play).
- **The hero responds** to the direction held through the crossing (position changes the right way).
- **Within the lead's budget.** The black may last at most `BLACK_BUDGET` = 60 frames (added in the final
  verification, A.8; before, a slower crossing passed as long as every cycle was equally slow).
- **Nothing left over from the outgoing engine.** At the response frame, 25 readable I/O registers (DISPCNT, the BG,
  window and blend controls, SOUNDCNT_L/H/X, SOUNDBIAS, the four DMA and timer controls, KEYCNT, IE, WAITCNT, IME)
  equal those of a power-on arrival into the same room, recorded in a separate reference session. Every crossing
  matched. The kernel's hand-over state itself (all sound, DMA, timers off; palette, VRAM, OAM zero) is covered by
  stage 1's `handover-quiesce`.
- **No divergence.** Frame counts are identical in all five cycles (both checks). At each response frame EWRAM,
  IWRAM, VRAM, palette and OAM are dumped; cycles 2-5 must equal cycle 2. They do, word for word, in both engines,
  except the stack residue (`emu.STACK_RESIDUE`) and Fusion's sound-mixer state `gMusicInfo` from +0x10 to its end
  (0x030019E0-0x0300343B): 0 to 629 words there differ between cycles. INFERRED: this is stage 1's finding 5.2, the
  mixer running one PCM mixing step earlier or later; the mixer's frame counter (0x030019E1) takes the values 0x2B,
  0x2C or 0x2D, and with music now playing the track state and mixed samples shift with it. Game state, video memory
  and Aria's RAM are identical. Cycle 1 also matches, except for the same mixer words.
- **Ordinary doors still work.** `03-23` → `03-13` takes 15 frames in the door state, `03-13` → `03-23` 11 frames
  (vanilla 11-15), every cycle.
- **Fusion music starts** on arrival (track 3, the tube room's track).

### A.4.2 Measurements per crossing (frames at 59.73 fps; identical in all 10 crossings of each kind, both checks)

| Measure | Fusion → Aria | Aria → Fusion |
|---|---|---|
| Exit trigger to the first fully black frame (the outgoing fade) | 10 | 1 |
| **Black frames shown** (last lit outgoing frame + 1 ... first lit arrival frame - 1) | **35** (0.59 s) | **25** (0.42 s) |
| Last lit frame of the outgoing room to the first lit frame of the arrival | 36 | 26 |
| Trigger to hand-over | 13 | 2 |
| Hand-over to the target's entry hook (its start-up) | 13 | 17 |
| Hand-over to first lit frame | 32 | 24 |
| First lit frame to the hero responding to the held key | 11 | 11 |
| **Trigger to the hero responding** (the whole crossing as the player feels it) | **56** (0.94 s) | **37** (0.62 s) |
| Hand-over to Soma controllable (state, not movement) | 41 | - |

"Trigger" is the frame the exit fires: Fusion's unit sets its exit flag when Samus touches the tube door; Aria enters
its door-transition state. "Hand-over" is the frame at whose end the kernel's token is first seen (the kernel ran
during it). "Responding" is the first frame the hero's position changes under the held direction.

**Against the lead's budget of about one second (60 frames):** the black lasts 35 and 25 frames, and the whole
crossing from trigger to a moving hero 56 and 37 frames. Both directions are inside the budget, Fusion → Aria with
only 4 frames to spare when counted from the trigger.

Power-on arrivals, for comparison: the tube room is lit at frame 25 and Samus responds at 36; `03-23` is lit at 33 and
Soma responds at 44 (Aria's run includes 14 white power-on frames, the hardware's reset value, before its first
main-loop pass; no crossing has them).

### A.4.3 Where the time goes (Fusion → Aria, the longer one)

| Frames | Phase | Reducible? |
|---|---|---|
| 0-10 | Fusion's own black fade (COLOR_FADING_BLACK), music fade | it is the "door" feel; could be shortened |
| 10-13 | fade completes, InGameHandler's case 0 frame calls `kernel_handover` | no |
| 13 (part) | kernel: silence, reset, sync to scanline 126 (about 0.26 frame plus the wait) | no |
| 13-26 | Aria's start-up to its first main-loop pass: 13 frames, of which **7** are Aria re-initialising its SRAM because Fusion's start-up overwrote Aria's marker (INFERRED by the Aria track: 6 frames when SRAM is intact) | yes, with the shared save |
| 26-45 | game mode 4 loads `03-23` and fades it in; about 9 of these frames fade a still-black screen (Aria track, INFERRED) | yes, about 9 frames, by entering mode 4 past its fade-out sub-state |
| 45-56 | fade-in completes, Soma's state opens to input, first step | no |

Aria → Fusion is shorter because Aria's exit is a cut to black (1 frame) and its hook hands over 2 frames after the
trigger. Fusion's start-up takes 17 frames to its entry hook after Aria (13 when SRAM holds Fusion's own data; the
Fusion track attributes the extra frames to `Sram_ReadAll`'s initialise path, INFERRED).

Nothing was cut tonight: both directions are within budget, and the largest saving (the SRAM re-initialisation) belongs
to the shared-save design, which will replace that start-up path anyway.

### A.4.4 Held keys (`crossing-held-keys`, demo image, one session)

| Crossing | Keys | Result |
|---|---|---|
| Fusion → Aria | LEFT+L+R throughout | no mode outside 4/0 and 4/1; same frame counts as without L+R; Soma walks |
| Aria → Fusion | RIGHT+L+R throughout | Fusion only in mode 1; same frame counts; Samus walks |
| Fusion → Aria | LEFT+L+R to the trigger, then **only L+R** | as above; ready in `03-23` |
| Aria → Fusion | RIGHT+L+R to the trigger, then **only L+R** (the exact chord of Fusion's erase-all-saves prompt) | Fusion only in mode 1, no prompt; ready in the tube room |

After each arrival all keys are released: the hero stands still for 30 frames (no stuck input) and a fresh press of
the direction moves him within 2-3 frames. The direction-only case is every crossing of the round trips. VERIFIED.

Mutation finding: with the kernel's L+R gate removed from the image, this check still passes. Fusion's entry hook
sets the game mode to "in game" after the L+R test for every arrival record, so an arrival is protected twice. The gate
still matters for a crossing to Fusion's local 0 (a normal boot), which no link uses (VERIFIED by `handover-a2f` in
stage 1).

### A.4.5 Do the checks fail when the image is wrong? (VERIFIED, scratch mutations of the built image)

| Mutation | `crossing-roundtrip-fusion` |
|---|---|
| Aria unit not applied (`--units fusion`) | FAIL: Aria's normal boot shows its logo; the first lit frame is not the arrival |
| Fusion's DISPCNT fix removed (vanilla bytes at 0x080007A0) | FAIL: white frames entering Fusion |
| Aria's blank hook removed (vanilla bytes at 0x080006CC) | FAIL: a lit (white) frame before `03-23` |
| Kernel L+R gate removed (0x08000824) | `crossing-held-keys` PASS, explained in A.4.4 |
| Final verification (A.8): the two music calls in `fusion_arrive` replaced by `nop` | FAIL: no music track started |
| Final verification: Aria exit record's target 0x0001 changed to 0x0002 | FAIL: hand-over named 0x0002 |
| Final verification: Fusion's DISPCNT hook always writes forced blank | FAIL: first lit frame is not the arrival |
| Final verification: Fusion's keep-door flag test never matches | FAIL: the power-on reference arrival never responds |
| Final verification: Aria's blank hook darkens to BLDY 8 instead of 16 | FAIL: first lit frame is not the arrival |
| Final verification: `BLACK_BUDGET` lowered to 30 | FAIL: 35 black frames, over the budget |

## A.5 Changes made in this stage

- **New:** `tools/emu_checks/crossing_roundtrip.py` (the three checks), `make demo` (Makefile; `make clean` also
  removes `build/demo/`), this Part A, `tools/README.md` (the demo target, the door tools, every crossing check),
  `crossings/README.md` (current content).
- **Fix in the Fusion unit, revealed by integration (`src/fusion/crossing.c`, `src/fusion/symbols.txt`):** a Fusion
  arrival was **silent**. The first room load of a game starts music only when loading a save file
  (`CheckUpdateMusicDuringRoomLoad`, mf `src/sound_event.c`), and the arrival is a new game, so gMusicInfo's track
  stayed 0 for at least 360 frames (VERIFIED, RAM reads; the PCM buffers 0x030025F4+ stayed all zero). `fusion_arrive()`
  now does what a vanilla area connection does for its destination (`ConnectionCheckAreaConnection`, mf
  `src/connection.c`): `PlayRoomMusicTrack(area, room)` (0x080715AC) queues the room's track and runs its music sound
  events. Vanilla starts a queued track when a door fade-in ends (`ColorFadingProcess`, mf `src/color_fading.c`); the
  arrival's fade is not a door fade, so the unit then calls `CheckPlayNewMusicTrack` (0x080034F4) itself, during the
  black. Both addresses VERIFIED by disassembly (prologue, literal pool: 0x03004DE8 gCurrentMusicTrack, 0x030019D0
  gMusicInfo, the `bl` to CheckSetNewMusicTrack 0x08003498). Result (VERIFIED): track 3 plays in the tube room, PCM
  buffers non-zero from about frame 60; all seven Fusion-track checks still pass. The unit grew from 1,060 to 1,084
  bytes. Whether track 3 is what vanilla plays in that room after a vanilla tube ride was not compared.
- Nothing else in `src/` was changed. No patch site was added or moved.

## A.6 Recommended next steps

1. **Shared save:** done the same night (`m1-shared-save.md`; progress now survives a crossing). The front end and
   the commit hooks followed on 2026-11-11 (`m1-front-end.md`; the adventure as checks: section 17).
2. **Shorten Fusion → Aria if a margin is wanted:** start Aria's mode 4 past the fade of a still-black screen (about 9
   frames, Aria track's proposal), and consider a shorter Fusion exit fade. Both are measurable with the checks here.
3. **Exit kinds:** Fusion hatch doors and elevators as exits (the Fusion unit intercepts only AREA_CONNECTION doors);
   a generator for Aria arrival records (screen y and facing are measured by hand today).
4. **Front-end routing** (architecture 4.5): done on 2026-11-11 (deaths, game over, soft resets and the routes to
   either title reach the kernel; `m1-front-end.md` section 17).
5. **Kernel cold boot:** write DISPCNT = 0 before entering an engine, removing the 14 white power-on frames of an Aria
   cold-boot arrival (the Aria track's note; not a crossing issue).
6. **Hardware run** of the demo image on a flashcart: the black-only claim, the Halt sync, the BLDY darkening with
   DISPCNT = 0 and writing video memory while DISPCNT = 0 are all emulator-only (A.7).
7. **Room edit for the tube sign** (cosmetic, approved budget) once crossings are seeded.

## A.7 Real hardware: what this stage proves and does not

Everything above ran in mGBA 0.10.5 with its HLE BIOS. ASSUMED for hardware, carried over from the stages before: the
BIOS Halt wake-up with IME = 0 and what the real BIOS writes on its stacks; that SOUNDCNT_X = 0 resets the PSG; that
writing video memory while DISPCNT = 0 is harmless; that BLDCNT/BLDY darkening with DISPCNT = 0 shows black (Aria's
blank hook). The music start added tonight runs in Fusion's `InitializeGame` epilogue after Fusion's own audio set-up:
VERIFIED by reading mf `src/init_game.c` (`InitializeAudio()` runs, with IME on, before the input read and the L+R
test, so before the epilogue hook). Vanilla calls `CheckPlayNewMusicTrack` from main-loop code with the VBlank
interrupt enabled too, so the context is the same. The full list of emulator-only assumptions is in A.8.4.

## A.8 Final verification (independent verifier, 2026-11-11)

### A.8.1 Reproduced

- `make clean && make test`: 55 unit tests OK, 24/24 emulator checks PASS, 66 s wall. VERIFIED.
- `make demo`: `build/demo/aria-of-fusion-demo.gba`, SHA-1 `f1a7078d1233...`, equal to `image_sha1` in
  `crossing-roundtrip-fusion`'s summary. `make guards`: all 12 ok (10 release patches, 2 test-only). VERIFIED.
- Every number in A.4.2 matches the fresh summaries. VERIFIED.
- **Black time re-measured independently** (own scratch script, own PNG decoder that undoes every PNG filter and counts
  non-#000000 pixels; demo image, one session; LEFT into the tube, then RIGHT through `03-23` door 1): Fusion → Aria,
  last lit frame 102, black 103-137 (**35** frames), first lit 138; Aria → Fusion, last lit 418 (the door trigger
  frame), black 419-443 (**25** frames), first lit 444. The first lit frames are darkened pictures of the arrival
  rooms. Same as the checks. VERIFIED.
- **Screenshots looked at** (frames 94, 146, 230, 330, 418, 444, 455): the tube room before the exit; `03-23` with
  Soma at the right edge, drawn and standing on the floor, then walking left along it; the tube room after the return
  with Samus standing at the tube mouth and the HUD (ENERGY 99) drawn. Nothing but black between the rooms.
- **Disassembly of the demo image** at all ten patched sites and of the three units: each long jump is
  `ldr rX,[pc]; bx rX` with a word-aligned literal (two pad bytes plus literal at the 2-mod-4 site 0x0800088A), the
  table words at 0x0800DD4C and 0x08000558 are even (Thumb `mov pc` dispatch), 0x084F10AC is odd (called through
  `bx`), and the entry word is `b 0x09000000`. The new music calls in `fusion_arrive` go through the unit's `bx r3`
  stub with `r0 = area`, `r1 = room` loaded as bytes. Stack use balances on every path of the four Thumb hooks.

### A.8.2 Playing after an arrival (demo image, scratch scripts; emulator only)

- **Aria:** after a crossing from the tube, Soma walked through `03-23` door 0 into the Dance Hall `03-13` and was hit
  by its enemies: HP 320 → 47 over about 900 frames, still in play and controllable, and walked back. VERIFIED.
- **Fusion:** after a crossing back from Aria, Samus shot hatch d105 and walked into Sector 1 room 20 (a hatch door,
  vanilla code). The way on in room 20 is a ledge that walking and jumping did not clear; no enemy was reached, so
  **taking damage in Fusion was not tested**.
- **Fusion soft reset** (A+B+START+SELECT in room 20): game mode 2, then 0; Fusion's title screen is shown. VERIFIED.
  It is Fusion's own front end (architecture 4.5 is not built) and does nothing a crossing does not already do to SRAM
  (`Sram_ReadAll`).
- **Aria soft reset** (A+B+SELECT held, then START, in `03-13`): the runner reports SWI 0 at image 0x088D814C and, one
  frame later, the token holds the demo's 0x0001 and Fusion's start-up is running; the runner stops there. VERIFIED up
  to that point; INFERRED that the demo then arrives in the tube room as at power-on. In the default build see A.2.

### A.8.3 Repairs

- `tools/emu_checks/crossing_roundtrip.py`: new `BLACK_BUDGET` = 60. A crossing whose black exceeds it fails. Before,
  nothing bounded the crossing time: a slower crossing passed as long as every cycle was equally slow. Proven to bite
  (A.4.5).
- `docs/design/m1-fusion-track.md`: the unit size (1,084 bytes) and the music bullet (it said the arrival plays the
  room's track through the first-load path; it did not until stage 3); the Fusion soft-reset observation.
- `docs/design/m1-aria-track.md`: the end-to-end example is now covered by committed checks; the Aria soft reset as
  observed, and that in the default build SELECT (part of the chord) makes the kernel start Aria's own boot.
- This document: A.2 soft reset, A.4.1 budget, A.4.5 mutations, A.7 music context, this section.

### A.8.4 What holds in this emulator and might not on hardware or another emulator

All ASSUMED unless marked; none was checked on a GBA, a flashcart or a real BIOS.
1. BIOS Halt (SWI 2) returns when IE AND IF is non-zero although IME = 0 and CPSR.I = 1 (the kernel's scanline sync).
   An emulator that only wakes Halt for an IRQ it can take would hang at every crossing.
2. The scanline-126 sync reproduces a cold boot's timing: 126 is where mGBA's HLE BIOS enters the cartridge. The real
   BIOS's boot takes a different time, so the "same as power-on" equalities are mGBA facts.
3. Frame counts (35/25 black, 56/37 to response) depend on mGBA's ROM wait-state and prefetch timing. A flashcart
   with slower ROM access, or WAITCNT behaving differently, can move them by frames (all are well inside the 60-frame
   budget except Fusion → Aria trigger-to-response, 4 frames of margin).
4. The real BIOS clears IWRAM 0x03007E00-0x03007FFF at power-on and on SoftReset, so no stale token survives. A
   flashcart loader that jumps to the game without the BIOS can leave anything there; a stale 3-byte token passes its
   check byte with probability 1/256 and then boots an arrival (or, with an out-of-range local, a normal boot of the
   other engine). Not destructive, but surprising.
5. Writing palette, VRAM and OAM during active display with DISPCNT = 0 (kernel and Fusion's `ClearGfxRam`) is
   harmless and shows only the black backdrop.
6. DISPCNT = 0 shows the backdrop (palette colour 0); forced blank shows white. mGBA shows white rows on the first
   power-on frames.
7. BLDCNT = 0xFF with BLDY = 16 darkens the backdrop to black when no layer is enabled (Aria's blank hook).
8. SOUNDCNT_X = 0 resets the PSG registers; resetting the FIFOs and clearing the DMA enables mid-transfer leaves no
   stray sound DMA.
9. The HLE BIOS's SoftReset behaves like the real one (stacks, IWRAM top, return to 0x08000000 in ARM state).
10. The PNG screenshots equal the LCD picture: what is judged "black" is mGBA's framebuffer, not a real screen's
    response (a real LCD's slow pixels can smear the last lit frame into the first black one; cosmetic).
11. The Fusion mixer state that differs between cycles (0-629 words of 0x030019E0-0x0300343B) is inaudible:
    INFERRED, not listened to.

# Part B. Stage 1: kernel hand-over and unit framework

The sections below are the stage-1 record (section numbers unchanged). Where Part A reports a later result, Part A is
current: entry and exit hooks now exist, the white frames entering Fusion are fixed (Fusion track), and crossings land
in rooms.

Status: stage 1 of 4 of the M1 crossing prototype (2026-11-11, overnight). This stage builds the engine hand-over, the
pending-arrival token, the three-unit build framework, the crossing data format and the emulator checks. The two
engine tracks (Fusion entry/exit hooks, Aria entry/exit hooks) build on it next; their contract is the last section.

(Stage 1 note.) All addresses are **vanilla** GBA bus addresses unless marked "image". Claims are tagged **VERIFIED** (measured in
this session; the method is named), **INFERRED** or **ASSUMED**. Everything measured here was measured in the
headless runner only (mGBA 0.10.5 with its HLE BIOS). Nothing has run on hardware.

## 1. What exists now, in one paragraph

A crossing can now hand the machine from either engine to the other. The outgoing engine calls `kernel_handover(id)`.
The kernel silences and resets the hardware, leaves a 3-byte token naming the arrival in the BIOS-reserved top of
IWRAM, waits for a fixed scanline, and enters the other engine's own start-up code. The token survives that start-up,
and an entry hook fetches it with `kernel_take_arrival(engine)`. Without any hook, the target simply boots normally.
The emulator shows the target booting exactly as it does from power-on, frame for frame. No engine has an entry or
exit hook yet, so no crossing yet lands in a room. Until the shared save exists, every arrival is a fresh new-game
state of the target engine.

## 2. Design and why

### 2.1 The pending-arrival token (IWRAM 0x03007FF4-0x03007FF6)

| Byte | Content |
|---|---|
| 0x03007FF4 | check = ((lo + hi) XOR 0x5A) AND 0xFF, written last, cleared first |
| 0x03007FF5 | arrival id, low byte |
| 0x03007FF6 | arrival id, high byte |

The arrival id is `engine << 15 | local index` (Fusion 0, Aria 1). Local 0 means "normal boot of that engine"; 1..N
index the engine's arrival table (`crossings/`). The kernel rejects a token whose check byte is wrong or whose local
index exceeds the engine's arrival count. All-zero and all-0xFF bytes are invalid by construction. The address, salt
and sync line live in `layout.json` (`handover`).

Why here: SRAM sharing is not solved yet (`review-combined-rom.md` R-a), and this channel needs no SRAM. The top
0x200 bytes of IWRAM lie outside both engines' RAM clears: Fusion's `InitializeGame` DMA-fills IWRAM up to
0x03007E00 (mf `src/init_game.c`), and so does Aria's (cvaos `src/main.c`, `InitializeGame`). Both stacks start below
0x03007FA0. Both crt0s write only 0x03007FFC, the IRQ vector (mf `asm/crt0.s`, cvaos `asm/crt0.s`). INFERRED from the
sources.

**Proof (VERIFIED, emulator):**
- `handover-f2a` and `handover-a2f` sample the token word after every frame with the runner's trace. It changes once,
  at the hand-over, and then holds the same value through the target's whole start-up. Aria is followed 911 frames,
  to its title plus 120 frames. Fusion is followed 600 frames, past its title. Both runs pass the points where an
  entry hook would read the token. Aria's is the boot-logo state (vanilla 0x08002B54, architecture 4.1 step 9b), at
  game mode 0, which Aria runs through on the way to its title. Fusion's is `AgbMain` after `InitializeGame`
  (AD-08 a), i.e. its first main-loop pass, 18 frames after the hand-over. Sampling is per frame, so a write and
  restore inside one frame would not show. The source reading and the ROM scan below cover that case.
- A ROM scan finds no code literal naming 0x03007FF1-0x03007FF7 in either game. Code names only 0x03007FFC (both),
  0x03007FF8 (Aria, BIOS IntrCheck) and 0x03007FF0 (Aria, 15 times in its m4a sound code: the BIOS sound-area
  pointer). Fusion has a few words in that range in data, and Aria has two words at 0x03007FF5 and 0x03007FF7, all
  outside the code range and mostly at unaligned offsets. VERIFIED by scanning the ROMs. INFERRED that they are data.
- `--cold-boot-arrival aria:0` writes the token at power-on, and it is still valid after Aria's first frame
  (`handover-a2f`, `cold_boot_token`).

**Not proven / hardware:** that the real BIOS leaves 0x03007FF4-0x03007FF6 alone between a hand-over and the target's
read is ASSUMED. The hand-over makes no BIOS call except Halt, which writes only its own stack frames (below
0x03007FE0 and below 0x03007F00; measured in mGBA's HLE BIOS, which runs a real ARM stub). The BIOS `SoftReset` is
documented to clear the top 0x200 bytes (GBATEK; ASSUMED, not run). A soft reset therefore drops a pending token on
hardware; mGBA's behaviour was not checked. A cold power-on is ASSUMED to leave these bytes zeroed or random. Random
contents would be accepted with a chance of about 1/256 times the share of valid ids, and would only start the named
engine instead of the default.

### 2.2 The kernel (`src/kernel/`, image 0x09000000)

| Routine | State | What it does |
|---|---|---|
| `kernel_boot` | ARM, at the region base; the cartridge entry branch targets it | 1. With a build-time cold-boot arrival: write that token and enter its engine. 2. A valid pending token: enter the engine it names (token left for the hook). 3. Otherwise the v0 selector: SELECT held starts Aria, else Fusion |
| `kernel_handover(id)` | ARM, never returns | The hand-over, section 3 |
| `kernel_take_arrival(engine)` | ARM | For an entry hook: pending arrival for `engine`? Clear it and return the local index (0 = normal boot). Otherwise return 0xFFFF and leave the token |
| `kernel_peek_arrival()` | ARM | The pending id or 0xFFFF; does not clear |
| `kernel_clear_arrival()` | ARM | Clears the token |
| `kgate_fusion_lr` | Thumb | Fusion's L+R gate, section 3.3 |

The three token routines touch only r0-r3 and r12 and use no stack. They are ARM code, so Thumb callers go through
a register: gcc does this for C, and `kernel.inc` shows the assembly idiom.

### 2.3 Units, patches, crossings

- **Three link units plus test units.** Kernel (`src/kernel`, region `kernel` at 0x09000000), Fusion hooks
  (`src/fusion`, region `fusion_hooks` at 0x09800000), Aria hooks (`src/aria`, region `aria_hooks` at 0x09010000), and
  test-only units (`src/kernel/testhooks/*`, region `test_hooks` at 0x0900C000). The regions are new in `layout.json`.
  `aria_hooks` and `fusion_hooks` are the first 64 KiB of the Aria-side and Fusion-side code ranges of architecture
  3.1, and `test_hooks` is the last 16 KiB of the old 64 KiB kernel region.
- **Symbols by vanilla address.** Each unit's `symbols.txt` names engine code and RAM with a kind (thumb, arm, data).
  The build translates Aria's ROM addresses and emits them as typed absolute symbols, so a Thumb `bl` to engine code
  is a direct `bl`. An untyped linker-script symbol would be treated as ARM code and get an interworking stub (VERIFIED
  with the toolchain).
- **Guarded patch specs** (`patches.json`). Each site is a vanilla address with a SHA-1 guard over the expected
  vanilla bytes. Kinds are `word`, `asm` (mnemonics assembled at the site, so `bl` and literals resolve there) and
  `longjump` (`ldr reg, =target; bx reg`). The build stops on a guard mismatch, an overlap, or a patch longer than its
  guard. A new kind is one decorated function in `tools/patchspec.py`.
- **Crossing data** (`crossings/`): one file per engine with track-defined record fields, one links file, and a
  generator that writes C and assembly tables (`crossings/README.md`). The kernel only uses the per-engine arrival
  counts.

## 3. The hand-over

### 3.1 Sequence (`src/kernel/handover.s`)

| # | Step | Why |
|---|---|---|
| 1 | System mode, IRQ and FIQ masked; IME = 0, IE = 0, all IF bits acknowledged, DISPSTAT = 0 | Nothing may interrupt; no stale request survives into the target, which enables its IRQs during start-up |
| 2 | DMA1 and DMA2 (sound FIFOs) stopped first, then DMA0 (HBlank effects) and DMA3 | Stop the FIFO refills before the FIFOs are reset; an HBlank DMA would keep writing video registers |
| 3 | FIFO A and B reset, SOUNDCNT_H/L = 0, SOUNDCNT_X = 0 (master off) | Silence. Master off also resets the PSG registers on hardware (GBATEK; ASSUMED). SOUNDBIAS is left alone: both engines run with 0x4200 (VERIFIED, register reads) |
| 4 | Timers 0-3 stopped, reload values and counts set to 0 | Timers 0/1 clock the sound FIFOs; a stopped timer keeps its count and reload |
| 5 | Backdrop colour black, DISPCNT = 0 (no layers, **not** forced blank), other display registers zeroed (0x04E, unused, is not written), BG2/BG3 affine set to identity, KEYCNT = 0 | Forced blank shows **white** on hardware (and in mGBA, VERIFIED by screenshot). DISPCNT = 0 shows the backdrop, which is black |
| 6 | Palette, VRAM, OAM and IWRAM 0x03007E00-0x03007FF3 zeroed; BIOS IntrCheck (0x03007FF8) and soft-reset flag (0x03007FFA) zeroed | Nothing of the outgoing engine stays where the target does not clear. EWRAM and IWRAM below 0x03007E00 are not cleared: both engines DMA-fill them first thing, before reading them (INFERRED from the sources, VERIFIED by the RAM comparisons below) |
| 7 | Token written | Check byte last |
| 8 | WAITCNT = 0 | Power-on value, so the target's start-up runs with cold-boot wait states |
| 9 | Stacks set to their BIOS power-on values, then BIOS Halt until scanline 126, woken by the VCount-match request (IE = VCount, IME = 0, CPSR.I = 1, so it is never taken as an interrupt) | Every crossing starts the target at the same cycle of the frame. Line 126 is where mGBA's power-on enters the cartridge (VERIFIED: VCOUNT reads 126 before the first frame). A polling loop was tried first: its ~40-cycle jitter flipped a race in Fusion's start-up and shifted its sound mixer (measured) |
| 10 | Jump to the target's crt0 (Fusion 0x080000C0, Aria vanilla 0x080000C0 = image 0x088000C0), ARM state | crt0 sets the CPU mode, both stacks and the IRQ vector from scratch |

**RegisterRamReset is not used** (architecture 4.1 step 6 proposed it). The RAM it would clear is cleared by the
engines themselves. Its timing and side effects on hardware cannot be checked with the HLE BIOS. Clearing EWRAM again
would cost about 1.4 frames on hardware (INFERRED: 64 Ki words at about 6 cycles each). The only BIOS call left is
Halt.

### 3.2 Real hardware: what is covered, what is only emulated

- Covered by design: FIFO DMA stopped before the FIFOs are reset; pending IRQs acknowledged with IME and IE off; the
  BIOS IRQ vector is rewritten by the target's crt0 before IRQs are enabled again; the soft-reset flag is cleared so a
  later BIOS SoftReset restarts from ROM; no uninitialised register is relied on (crt0 needs none); the routine works
  from System or IRQ mode (it sets System mode itself); the SVC and System stacks are set before the one BIOS call.
- Only emulated (ASSUMED on hardware): the BIOS Halt wake-up with IME = 0 (GBATEK says Halt ignores IME and CPSR; mGBA
  agrees); the cycle timing of the reset work; that SOUNDCNT_X = 0 resets the PSG; what the real BIOS writes on its
  stacks during Halt.
- Keys held through the hand-over: see 3.3 and finding 5.4.

### 3.3 L+R and Fusion's erase-all-saves prompt

Fusion's `InitializeGame` opens its erase-all-saves prompt when the newly pressed keys are exactly L+R. Keys held
through a hand-over count as newly pressed. The kernel unit owns a guarded patch (`src/kernel/patches.json`,
`fusion-lr-gate`). It replaces the 8-byte test at vanilla 0x08000824 with a long jump to `kgate_fusion_lr`, which
re-does the test and takes the normal path whenever an arrival into Fusion is pending. With no arrival pending, a cold
boot behaves as before.

Ordering constraint (INFERRED from the gate's code, found in the stage-1 verification, section 10): the gate only sees
an arrival that is still **pending** when `InitializeGame` reaches 0x08000824. If a Fusion entry hook calls
`kernel_take_arrival` earlier (for example right after `InitializeGame`'s RAM clear at 0x080007A8-0x080007DB), the
token is gone by then and a player holding L+R through that crossing gets the erase-all-saves prompt. The Fusion entry
hook must therefore take the arrival after 0x0800082C (AD-08 a's "AgbMain after InitializeGame" satisfies this), or
the Fusion track must replace this gate with its own handling in the same change.

VERIFIED (emulator, `handover-a2f`): with L+R held from 10 frames before to 40 frames after a hand-over into Fusion,
Fusion never enters mode 6. Vanilla Fusion and the no-hook image cold-booted with L+R both do enter mode 6, so the
check would see the prompt if it appeared.

## 4. Measurements (emulator, mGBA 0.10.5 HLE; `make test`, summaries in `build/test/<check>/summary.json`)

| What | Value | How |
|---|---|---|
| Reset work (steps 1-8) | 58-59 scanlines = 4.3 ms = 0.26 frame | VCOUNT at entry and after step 8, test-only stop mode (`handover-quiesce`), both directions |
| Sync wait (step 9) | 0-1 frame by design; 111 and 132 scanlines in the two runs | same |
| State right after the hand-over | screen all black (38,400 pixels #000000); SOUNDCNT_X/L/H, DMA0-3, TM0-3, IE, IME, DISPCNT, BLDCNT all 0; palette, VRAM, OAM all zero; IWRAM top zero except the token, the IRQ vector and the BIOS's Halt stack frames | `handover-quiesce`, which leaves Fusion and Aria while each plays its boot sound (master on, DMA1 running, timer 0 running) |
| Target start-up after a hand-over vs after power-on | identical: Aria reaches its title 431 frames and input unlock 791 frames after the hand-over, as after power-on; Fusion reaches frame counter 578 after 600 frames, as after power-on. **Cost of the hand-over beyond the target's own start-up: 0 whole frames** (plus the 0-1 frame sync) | `handover-f2a`, `handover-a2f` |
| Target's own start-up, hand-over to first main-loop pass | Aria 14 frames, Fusion 18 frames | same; this is the floor the entry hooks add to |
| Nothing of the first engine left | at the comparison point: EWRAM, IWRAM, VRAM, palette, OAM and 26 readable I/O registers equal a vanilla power-on run (Aria: 0 divergent words, moved ROM pointers aside; Fusion: 0), apart from the token word and the stack-residue words `emu.STACK_RESIDUE` already tolerates | `handover-f2a`, `handover-a2f` |
| Repeated crossings | F→A→F→A→F (four hand-overs, 134-142 frames apart). The 2nd and 4th arrivals in Fusion are byte-identical to each other (RAM, video memory, registers), as are the 1st and 3rd in Aria | `handover-roundtrip` |

**Estimated crossing budget once hooks exist** (INFERRED, not measured end to end): exit fade (about 15 frames,
world study E2/E3) + hand-over (under 1.3 frames) + target start-up (14 or 18 frames) + room load (Aria 10-15 frames)
is about 40-50 frames, under the 60-frame budget. Any save loading the shared-save work adds is not included.

## 5. Findings the engine tracks must act on

1. **White screen entering Fusion (must fix for "a second of black").** Fusion's `InitializeGame` starts with
   `DISPCNT = DCNT_BLANK` (vanilla 0x080007A0-0x080007A7, mf `src/init_game.c`), so the screen is forced blank, which
   shows white, until its main loop runs. After a hand-over that lasts 17 frames (VERIFIED: DISPCNT bit 7 at 17 frame
   ends; screenshots at 1, 6 and 17 frames after are all #ffffff, and the first frame with DISPCNT = 0 is black).
   Entering Aria shows no white frame (VERIFIED: 0 frames). Aria never sets forced blank during start-up, and the
   hand-over leaves DISPCNT = 0. Its 13 white frames at power-on come from the hardware reset value. The fix belongs in
   the Fusion track's start-up hook. One option is to write 0 instead of 0x80 there, which leaves a black backdrop
   during the clears. Before doing that, check whether Fusion's graphics-RAM clears (`ClearGfxRam`) are safe with the
   display on (OAM access during drawing); this was not checked.
2. **Sound phase after a crossing.** A target started by a crossing runs its PCM mixer at a fixed phase that differs
   from power-on by one mixing step. Fusion: the counter at `gMusicInfo`+0x10 (0x030019E0) and its PCM buffers
   0x030025F4-0x03003177; the samples are the same, shifted 16 bytes. Aria: two unidentified IWRAM words,
   0x03004524-0x0300452B. Repeated crossings are identical to each other (VERIFIED), and RAM, SRAM, the entry scanline
   and every readable register are equal (VERIFIED), so the difference is carried by state software cannot read.
   INFERRED: the sound FIFO's internal latch and its DMA request timing. Inaudible (INFERRED). `handover-roundtrip`
   tolerates exactly these words when comparing with vanilla. (2026-11-28: one state of that kind is now known, the
   FIFOs' sample latches; the hand-over runs both empty since then, section 11.)
3. **The token stays pending without a hook.** A normal boot through a crossing (local 0) or an arrival into an engine
   without an entry hook leaves the token in place. The kernel's cold boot then starts that engine again after a BIOS
   soft reset, if the BIOS kept the bytes (the real BIOS clears them, ASSUMED). Entry hooks must call
   `kernel_take_arrival` exactly once.
4. **No persistence.** The hand-over does not touch SRAM. Each engine boots from its own fresh state and runs its own
   boot-time SRAM code (Fusion erases most of SRAM, Aria re-initialises it when its magic is missing,
   `review-combined-rom.md` R-a), so a chain of crossings wipes both engines' saves. Carrying progress needs the
   shared-save work.
5. **Soft-reset chords held through a crossing.** Fusion's `SoftresetCheck` (vanilla 0x080008B4) tests held keys, so
   A+B+START+SELECT held into Fusion resets it to its own title (INFERRED from mf `src/softreset.c`). The Fusion entry
   hook should latch input (architecture 4.1 step 10). Aria's `SoftResetCheck` (vanilla 0x08000950) refuses a chord
   that arrives all at once as new presses, so a held chord does not reset Aria (INFERRED from cvaos `src/main.c`).
6. **MARS later.** Guards are checked against the vanilla ROMs, which is what the image holds today. When the MARS
   base patch is applied in place, a Fusion site MARS changed needs its guard checked against the MARS-patched bytes.
   That means a `"base": "mars"` option in `patchspec.py`. Site addresses do not move. *(Built 2026-11-11 as
   `"bases"`/`"guards"` per patch and `--fusion-base mars`: `m1-mars-base.md` section 2.)*

## 6. Where this departs from architecture 4.1 (for the lead)

| Architecture 4.1 | Here | Reason |
|---|---|---|
| "SRAM is the only channel that survives both engines' RAM clears" (section 1, item 1) | The IWRAM top 0x03007FF4-0x03007FF6 also survives both engines' start-ups (VERIFIED in the emulator; the real BIOS is ASSUMED to leave it) | SRAM sharing is not solved; the token only names the arrival. The SRAM handoff record remains the plan for carrying state |
| Step 5: forced blank | DISPCNT = 0 with a black backdrop | Forced blank is white |
| Step 6: RegisterRamReset | Not used; the kernel clears video memory and the IWRAM top itself | The engines clear the rest; avoids a BIOS dependency the HLE cannot check |
| — | New step: Halt to scanline 126 before entering the target | Reproducible crossings |

These are recorded here only; `architecture.md` is unchanged.

## 7. Not done in this stage

- No entry or exit hook in either engine (stages 2-3). No crossing lands in a room yet.
- No input latch, banner forcing or room arrival (architecture 4.1 steps 9-10); no white-frame fix for Fusion.
- No shared save, no hero records, no CGI.
- Nothing has run on hardware or on a real BIOS.
- Real `kernel_handover` callers exist only as test hooks (`src/kernel/testhooks/`), and these replace each engine's
  per-frame soft-reset check.

## 8. Contract for the engine tracks

This section is the stable interface. Names and formats here will not change without a note in this document.

### 8.1 What you call

```c
#include "kernel.h"      /* src/kernel/include; assembly: .include "kernel.inc" */
#include "crossings.h"   /* generated into <out>/gen/ */

void     kernel_handover(unsigned arrival);     /* never returns; e.g. kernel_handover(ARRIVAL_ARIA_DANCE_HALL_03_23) */
unsigned kernel_take_arrival(unsigned engine);  /* KERNEL_ENGINE_FUSION / KERNEL_ENGINE_ARIA */
unsigned kernel_peek_arrival(void);
void     kernel_clear_arrival(void);
```

- **Exit hook (leaving an engine):** fade to black the engine's own way, then call
  `kernel_handover(<engine>_exits[i].target)` when the target is not `CROSSING_NO_ARRIVAL` (0xFFFF). Call it from
  System or IRQ mode. The routine does everything else (section 3) and never returns. Save nothing yet.
- **Entry hook (arriving):** once your engine's start-up has cleared its RAM, call `kernel_take_arrival(<engine>)`
  exactly once.
  - `KERNEL_NO_ARRIVAL` (0xFFFF): a cold boot; keep the vanilla behaviour.
  - `0`: a normal boot through a crossing (the test hooks do this); also keep vanilla behaviour.
  - `1..<engine>_arrival_count`: use `<engine>_arrivals[local - 1]`.

  Aria's entry point per the architecture is the boot-logo state (vanilla 0x08002B54). Fusion's is `AgbMain` after
  `InitializeGame` (AD-08 a). **Fusion: take the arrival only after `InitializeGame`'s L+R test (vanilla
  0x08000824-0x0800082B)**, or the kernel's L+R gate no longer sees the crossing (section 3.3).
- `kernel_handover(0xFFFF)` is not "no crossing": 0xFFFF has the engine bit set and a local index above any count, so
  it degrades to Aria's normal boot (0x8000). Test the exit's target against `CROSSING_NO_ARRIVAL` before calling.
- Register use: the take, peek and clear routines clobber r0-r3 and r12 only, and use no stack. All four routines
  are ARM: C calls them through a register automatically (units build with `-mlong-calls`, and the declarations
  carry `long_call`). In assembly, use `ldr r3, =kernel_take_arrival` then `bl 1f` ... `1: bx r3`. For
  `kernel_handover`, `ldr r3, =kernel_handover; bx r3` is enough.
- The token format (2.1) is fixed. Do not read the bytes directly.

### 8.2 Your unit

| Item | Rule |
|---|---|
| Sources | every `.c`, `.s`, `.S` under `src/<engine>/` (sub-folders included, except one holding its own `unit.json`). C: Thumb, `-mcpu=arm7tdmi -mthumb-interwork -mlong-calls -Os -ffreestanding -std=gnu11 -Wall -Wextra`. `.s`: `as -mcpu=arm7tdmi` (say `.thumb` yourself). `.S`: C preprocessor first. Include path: `src/kernel/include` and the generated folder |
| Placement | linked at your region base (`fusion_hooks` 0x09800000, `aria_hooks` 0x09010000, 64 KiB each); the build fails on overflow |
| RAM | no `.data` and no `.bss` (the link fails). Any section the unit linker script does not place (for example `__attribute__((section(".iwram")))`) also fails the link instead of being dropped: nothing copies or clears RAM for a unit. Name the RAM you use by address in `symbols.txt` (kernel RAM areas: architecture 3.3 and 3.4, still provisional) |
| Engine symbols | `src/<engine>/symbols.txt`, one per line: `name  vanilla-address  thumb|arm|data  [# comment]`. Code addresses even; `thumb` sets bit 0. Aria ROM addresses are translated by the build. **Never write a raw Aria ROM address in code or patches**: it is not translated. The kernel's global symbols are visible too; do not redefine them |
| Crossing tables | `crossings_<engine>.s` is linked into your unit automatically: `<engine>_arrivals`, `<engine>_arrival_count`, `<engine>_exits`, `<engine>_exit_count` |
| Build defines | every unit gets `AOF_TOKEN`, `AOF_TOKEN_SALT`, `AOF_ARRIVALS_FUSION`, `AOF_ARRIVALS_ARIA`, `AOF_COLD_BOOT_ARRIVAL` (0xFFFF = none), `AOF_BOOT_KEY_MASK`, `AOF_HANDOVER_SYNC_LINE`, plus any `--define NAME=VALUE` (`-D` for C and `.S`, `--defsym` for `.s`) |

### 8.3 Patches (`src/<engine>/patches.json`)

```json
{"patches": [
  {"name": "entry-hook", "at": "0x08002B54", "kind": "longjump", "reg": "r3", "to": "my_entry",
   "guard": {"len": 8, "sha1": "<python3 tools/patchspec.py guard aria 0x08002B54 8>"},
   "why": "one line on what and why"}
]}
```

- `at` is a vanilla address. `engine` defaults to the unit's engine. The guard covers at least the bytes you replace.
  Get it with `python3 tools/patchspec.py guard ENGINE ADDRESS LENGTH`, which prints a hash, never bytes. Check all
  guards with `make guards`.
- Kinds:
  - `word`: `value` (raw, never translated) or `symbol` (+ optional `add`).
  - `asm`: `code` lines and `mode` thumb|arm, assembled at the site. Literal pools from `ldr rX, =...` count toward
    the length, and a `bl` the linker had to extend is caught as too long.
  - `longjump`: `to`, `reg`, `mode`. 8 bytes at a Thumb site that is 4-aligned, 10 bytes at one that is 2 mod 4
    (a halfword of padding before the literal), 12 bytes in ARM (4-aligned sites only). It is a jump: lr is untouched. Either replace the whole function (return to its
    caller) or re-do the displaced instructions as mnemonics in your source and jump back to the next vanilla
    instruction, named in `symbols.txt`.
- Worked examples: `src/kernel/fusion_lr_gate.s` (re-does a test and resumes on one of two paths),
  `src/kernel/testhooks/aria-to-fusion/hook.s` (displaced instructions, an Aria literal re-written as a translated
  symbol, resume), `src/kernel/testhooks/fusion-to-aria/hook.c` (replaces a whole function, in C).
- New kind: add `@kind("name") def kind_name(patch, ctx, site) -> bytes` to `tools/patchspec.py`. `ctx.resolve()`
  and `ctx.assemble()` are available. Add a unit test in `tools/tests/test_framework.py`.
- Sites already taken: Fusion 0x08000824-0x0800082B (kernel L+R gate, every image), and in test images only Fusion
  0x080008B4-0x080008BB and Aria 0x08000950-0x08000957. Overlaps fail the build.

### 8.4 Crossings

Add fields and records in `crossings/<engine>.json`; see `crossings/README.md`. Keep the arrival order stable. The two
example arrivals, `fusion/s1-west-tube` = 0x0001 and `aria/dance-hall-03-23` = 0x8001, and their two links exist
already. Each track defines its own fields for them.

### 8.5 Building your own variant (never the shared default while someone else may test)

```sh
make combined UNITS=fusion OUT=build/fusion-track                   # -> build/fusion-track/combined.gba
make combined UNITS=aria OUT=build/aria-track ARRIVAL=aria:dance-hall-03-23   # power-on goes straight to the arrival
python3 tools/build_combined.py --units aria --out-dir build/aria-track --cold-boot-arrival 0x8001 --define FOO=1
```

`UNITS` is `all` (default), `none`, `fusion` or `aria`. With `none` the image behaves as v0. `ARRIVAL` /
`--cold-boot-arrival` takes `engine:local`, `engine:name` or a number. `--test-hooks` adds the test units.
`<out>/combined.json` lists unit bases and sizes, applied patches, kernel symbols and arrival ids.

### 8.6 Emulator checks

Add `tools/emu_checks/<track>.py` with `CHECKS = {"name": function}`. A function returns `(ok, result_dict)`. Use
`_common.build_variant("my-variant", units="aria", cold_boot_arrival="aria:1")` to build into
`<test out>/images/my-variant/` and `_common.out_dir("name")` for outputs. Run one check with
`python3 tools/test_emu.py --out build/aria-track/test NAME`. Use your own `--out` when another agent may be testing.
List checks with `--list`. `make test` runs every discovered check. Keep each runner session under 60 s.

## 9. Reproduce

```sh
make test                                          # 55 unit tests + 7 emulator checks, about 16 s
python3 tools/test_emu.py handover-quiesce         # one check; build/test/handover-quiesce/summary.json
make combined UNITS=none OUT=build/base            # the no-hook image
```

## 10. Independent verification of stage 1 (2026-11-11)

A second agent re-ran the stage from `make clean`, read the kernel, the tools and the checks, disassembled the built
image, and broke images on purpose. Everything below ran in the headless runner (mGBA 0.10.5, HLE BIOS) or the
toolchain only.

### 10.1 Reproduced (VERIFIED)

- `make clean && make test`: all unit tests and the 7 emulator checks pass, 16 s wall. `make guards`, `make crossings`,
  `test_emu.py --list`, `patchspec.py guard`, and `make combined UNITS=fusion OUT=... ARRIVAL=aria:dance-hall-03-23`
  (cold-boot arrival 0x8001) behave as reported.
- Every measurement in section 4 was re-read from the fresh summaries: reset work 58 and 59 scanlines, sync ending at
  line 126 in both directions; Aria title +431 and unlock +791 frames after the hand-over; Fusion counter reached 600
  frames after it; 0 frames of cost; first main-loop pass after 14 (Aria) and 18 (Fusion) frames; 17 forced-blank
  frames entering Fusion, 0 entering Aria; L+R through a crossing never reaches mode 6; 134-142 frames between chained
  hand-overs.
- Disassembly of the image: header word 0 is `b 0x09000000`; Fusion 0x08000824 holds `ldr r0, [pc, #0]; bx r0` and a
  literal pointing at the Thumb gate (bit 0 set). The gate re-does the three displaced instructions exactly; the
  vanilla code after both resume points (0x0800082C, 0x08000870) reads only r0, r1, r4-r7, and `InitializeGame` pushed
  lr in its prologue (0x08000798), so the gate's use of r1-r3, r12 and lr is safe. The kernel routines are ARM, entered
  with `bx`, return with `bx lr`, and use no stack. Both crt0 entries are reached in ARM state with bit 0 clear.

### 10.2 Do the checks fail when the image is wrong? (VERIFIED, mutated images under build/)

| Mutation (applied to the built image) | Check | Result |
|---|---|---|
| VRAM clear stops at 0x06010000 instead of 0x06018000 | handover-quiesce | FAIL (as it should); handover-f2a still passes, because Aria clears VRAM itself |
| DMA1 (sound FIFO A) left running | handover-quiesce | FAIL |
| Wrong salt in the token writer | handover-f2a | FAIL |
| L+R gate removed (vanilla bytes put back at 0x08000824) | handover-a2f | FAIL (mode 6 seen) |
| Halt sync removed (the `swi` replaced by a no-op) | handover-a2f, handover-roundtrip | **both PASS** |

The last row is a coverage gap, not a defect: no check shows that the Halt sync is needed. With no sync at all, these
runs still match vanilla and repeat byte for byte. The claim that a polling loop flipped a start-up race was not
re-measured. The Halt stays, because it is harmless and documented (GBATEK: Halt resumes on IE AND IF regardless of
IME), but its necessity is unproven.

### 10.3 Defects found and repaired

1. **Misaligned u32 counts in the generated crossing tables (would have broken the engine tracks).**
   `crossings_<engine>.s` put `<engine>_exit_count` straight after the 2-byte arrival records, at image 0x09800006
   (Fusion) and 0x09010006 (Aria). An `ldr` from a halfword address on the ARM7TDMI returns a rotated word, here
   0x00010001 instead of 1 (mGBA does the same). Repaired in `tools/crossings.py` (`.balign 4` before every count);
   unit test `test_u32_counts_and_tables_are_word_aligned`. Only the two hook-region tables changed in the image.
2. **Wrong code for asm and longjump patches at Thumb sites that are 2 mod 4.** `patchspec.Context.assemble` linked
   the patch section at the site address, but a section holding a literal pool is 4-aligned, so ld moved it 2 bytes
   up and every PC-relative load was assembled for the wrong address (a longjump at 0x08000826 came out as the 8 bytes
   meant for 0x08000828, loading its target from the wrong halfwords). No committed patch was affected (all three
   sites are 4-aligned). Repaired: the section is placed at the aligned address below the site with leading padding
   that is stripped, the result ends at an end label (no trailing alignment fill), and ARM code at a non-4-aligned
   site is refused. Unit test `test_thumb_literals_at_halfword_sites` (it needs the toolchain and skips without it).
3. **Sections silently dropped from units.** A unit section that the linker script does not name (for example a
   function in `section(".iwram")`) was placed outside `.text` and then dropped by `objcopy -j .text`, leaving calls
   into nothing. Repaired in `tools/units.py`: link with `--orphan-handling=error`; the linker's own PLT/GOT sections
   are collected and asserted empty. The kernel and every unit link unchanged.

### 10.4 Still open (not repaired here)

- **The lead's direction is not met yet at a crossing**, by design of the staging: with no entry or exit hooks, a
  crossing into Fusion shows 17 white frames and then Fusion's own title sequence, and a crossing into Aria shows its
  logos and title. The white frames are Fusion's `InitializeGame` forced blank (vanilla 0x080007A0-0x080007A7), a site
  left to the Fusion track (finding 5.1) to avoid a patch overlap with work running in parallel.
- **A crossing destroys saves** (finding 5.4): each engine's boot-time SRAM code runs on every arrival. Nobody should
  test crossings with a save they want to keep until the shared-save work lands.
- **Ordering constraint for the Fusion entry hook** (section 3.3): take the arrival after 0x0800082C.
- **Real hardware:** nothing has run on it. Halt with IME = 0, the BIOS stack writes during the Halt call, the reset
  timing, the claim that the real BIOS clears the IWRAM top at power-on and on SoftReset (which makes a stale token
  impossible), and the mixer-phase explanation all remain ASSUMED or INFERRED.
- The sound-phase tolerance in `handover-roundtrip` ignores 722 IWRAM words when comparing with vanilla Fusion
  (Fusion's PCM buffers). Repeatability between crossings is still compared byte for byte.

## 11. The FIFOs' sample latches: the station muffled after the castle (bug desk, 2026-11-28)

**The report** (a beta tester, relayed by the lead with a 24-second video): "extremely muffled audio when returning to
the BSL from the castle. Persists until a hard reset". The video shows Samus in the docking bay after the return, the
ship's Save / Swap / To castle prompt included. The tester's seed code, way back and emulator were asked for and had
not arrived when this was written; nothing below depends on them.

### 11.1 Measured (VERIFIED, run; scripts in `tools/spikes/bug-muffled/`)

Every run: New as Samus under her ship, then "To castle", the castle's start, Mina's "Return to the station?", Yes,
and the ship's release again: the same room and the same arrival twice (A after New, B after the return). Images:
seed 1 of release 765c (`make rando SEED=1`, 2f971461) and the Samus mode's composition (`make samus-mode`'s options).

- **The output is low-passed after the return.** `probe.py` (the emulator's output, 240 frames still and 240 frames
  with B pressed): the same passage of the docking bay's music, 2.9-4.0 s into the second window, is in B quieter than
  in A by 4.3 dB at 900-1800 Hz, 9.0 dB at 1800-3600 Hz, 8.2 dB at 3600-7000 Hz and 6.9 dB at 7-14 kHz, and by only
  0.7-1.1 dB below 900 Hz (band levels by ffmpeg). The sound registers (SOUNDCNT_L/H/X, SOUNDBIAS 0x4200, TM0, DMA1
  and DMA2) and Fusion's `gMusicInfo` header (mixer rate 10512 Hz, 6 channels, volume 15, reverb 0, no volume-down
  flag) read the same in A and B.
- **Not the mixer and not the tone channels.** `frames.py` (every frame of 480): Fusion's mixed samples (its PCM
  ring, `gMusicInfo.soundRawData` 0x030025F4) have the same RMS and first-difference RMS in A and B in every 120-frame
  window; the PSG note records (`gPsgSounds`) and SOUND1CNT_H are the same, one frame later in B.
- **The two FIFOs are out of step.** `split.py` sends FIFO A to the left output only and FIFO B to the right only
  (SOUNDCNT_H rewritten every frame, both still routed) and finds the lag that lines the two up. Fusion mixes in mono
  (`DoSoundAction` DISABLE_STEREO: the same signal into both FIFOs, both to both sides). A: lag 0, correlation 1.0.
  B: lag 16 output samples at 65536 Hz (correlation 0.948) in one run, 6 (0.996) in another whose first window was
  120 frames long: one to three FIFO samples (one is about 6.2 output samples). Heard together, two copies a few
  samples apart are a comb filter whose first notch lies near 2 kHz for the first run: the measured dulling.
- **Why** (VERIFIED by reading mGBA's source, `src/gba/audio.c` and `timer.c`, 0.11; the runner is 0.10.5): a FIFO
  plays each 32-bit word through an internal latch of 4 samples (`internalRemaining`). A FIFO reset (SOUNDCNT_H bits
  11 and 15) empties the queue but not the latch; only a timer overflow moves the latch, and only for a FIFO routed
  to an output while the master enable is on; a power-on (emulator reset) zeroes it. **Aria routes FIFO A only**
  (SOUNDCNT_H 0x030E in the castle, read), so in the castle FIFO A's latch keeps turning and FIFO B's stands where
  Fusion left it. Back on the station both FIFOs restart from their latches' leftovers, some samples apart, and stay
  so: every later hand-over resets the queues and stops the timers, which moves neither latch. Hence "until a hard
  reset". Which offset a trip leaves depends on where in its word FIFO A stood at the exit, so some trips come back
  clean (the check's first trip did).
- The video alone does not show it against our recording: the docking bay's hum in its quiet seconds has the same
  band profile as mGBA's A within 1.5 dB (it is mostly below 900 Hz). The tester heard it in play.

INFERRED: any entry into Fusion after Aria's or the kernel screen's sound has run (a crossing, a swap's re-entry, a
Continue, a death, a warp to start) could start with the FIFOs apart, since Aria's driver also plays the screen's
Aria theme on FIFO A alone. Aria itself is never affected: it uses FIFO A only.

### 11.2 The fix: step 3a of the hand-over (`src/kernel/handover.s` `FIFO_DRAIN`)

In `QUIESCE`, after the DMAs stop and before the sound is switched off: SOUNDCNT_L = 0, the master on, both FIFOs
reset and routed to both outputs on timer 0, and timer 0 run from 0xFFC0 until timer 1 (count-up) has counted 8
overflows (about 512 cycles; at most 0x400 polls, so a timer that never counts cannot hang the hand-over). With their
queues empty each latch plays out its leftovers and then stays empty, as at power-on. The rest of step 3 and step 4
then clear the routing, the master enable and both timers as before. `QUIESCE` is the one path out of every engine
(`kernel_handover`, `kernel_front_entry` for the screen, a reset, a death and a warp), so every entry starts with both
latches empty. No game byte, RAM, patch site or seed table is used: kernel code only.

- With the fix (VERIFIED, run): `probe.py` gives B the same output as A (the B-pressed window's RMS 821.3 and
  first-difference ratio 0.3024 in both; the still window 0.2085 and 0.2086), and `split.py` lag 0 with correlation 1.0
  after the return, with 120- and 240-frame first windows.
- The added time (about 600 cycles, under half a scanline) is inside the hand-over's black, before its scanline sync.
- ASSUMED: real hardware's FIFO has the same latch (mGBA's model follows hardware tests, not checked here); on hardware
  without one the drain is a no-op of 512 cycles. Other emulators were not tried.

### 11.3 The check: `fifo-latch` (`tools/emu_checks/fifo_latch.py`)

Two tracer sessions on the Samus mode's composition. (S) the same image built with the test-only `AOF_TEST_FIFO_SKEW`
(`FIFO_SKEW`: every hand-over first leaves FIFO A's latch 1-3 samples ahead of FIFO B's, the castle's state): New as
Samus, the FIFOs' lag measured as in `split.py` for 120 frames. (A, B, C) the plain image: after New, after Mina's way
back, and after a second trip and Arikado's. Each must be lag 0 with correlation at least 0.99 and sound on both sides.

| Run | S | A | B | C |
|---|---|---|---|---|
| The fix (VERIFIED) | 0, 1.0 | 0, 1.0 | 0, 1.0 | 0, 1.0 |
| `FIFO_LATCH_MUTATE=nodrain` (`KERNEL_MUT_NO_FIFO_DRAIN`, step 3a left out; VERIFIED FAIL) | -13, 0.689 (0.364 at 0) | 0, 1.0 | 0, 1.0 | 0, 0.69 |

S fails for certain without step 3a; C fails as this build's timing has it, B came back in step by chance.

### 11.4 What the drain moved: Fusion's start-up race (VERIFIED, run)

The first full suite with step 3a (`make test JOBS=10` at da23edc) passed 503 unit tests and 518 of 520 emulator
checks; `handover-roundtrip` and `save-handover` failed, and both pass on the hand-over without step 3a (run). The
cause is the start-up race of finding 2 (section 6): Fusion mixes from its FIFO B DMA interrupt (DMA2CNT_H 0xF640,
IE's DMA2 bit), so the FIFOs' latches at its start move those interrupts against its first main-loop pass. With both
latches empty a crossing into Fusion now lands **one mixing step behind** vanilla's power-on at the same frame counter:
- `handover-roundtrip`, Fusion after crossing 4 against vanilla: the step counter (`gMusicInfo`+0x10) 0x1F against
  0x20; 32 words of `musicRawData` from 0x03001F74, exactly the start of the second of its two 0x580-byte work halves
  (176 samples a step); and +0x18 of each playing sound channel (`gMusicInfo.soundChannels`, 0x34 apart from
  0x030031F4), its playback position, a step's advance short (0x08AFB480 against 0x08ADD140). Everything else equal:
  all of EWRAM, the rest of IWRAM, VRAM, palette, OAM. Crossings 2 and 4 equal each other.
- `save-handover`, Fusion crossing 4 against 2 (byte-identical before): their sound state is equal (the counter, both
  buffers), and two stale stack words differ, 0x03007DA8 and 0x03007F70, each holding an address in Fusion's IWRAM
  sound code (0x03003CC4 and 0x03003CC6 against 0x03003CB0 and 0x03003CC4): the mixing interrupt met that code on
  another instruction.

This is the class those checks already tolerate as "the sound-mixing phase", so the tolerance was widened to exactly
these words (`tools/emu_checks/handover.py`): `FUSION_SOUND_PHASE` gains `musicRawData`'s two work halves
(0x030019F4-0x030024F4) and the 11 channels' +0x18; `save-handover`'s #4 = #2 also ignores stack words that differ only
by which address of the sound code (0x03003654-0x03003E10) they hold (`sound_code_residue`, listed in the result).
Both checks then pass, with `handover-f2a`, `handover-a2f`, `handover-quiesce` and `fifo-latch`. INFERRED from the
audio measures of 11.2: one mixing step (a frame) of offset in when the music starts is not audible; the output after
a crossing equals the output after New.
