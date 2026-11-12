# M4 The demo world: one boundary both heroes walk, with a save on each side

> **After the integration (2026-11-11, `m3-heroes.md` section 7).** The trap of section 4 item 1 is repaired: Samus's
> slot height in the castle is now Soma's (`src/samus/samus.c` `Y_OFF`; hers was 2 px above his on every floor
> measured), the wooden door opens for her from inside, and `heroes` and `heroes-mars` walk her back from the statue
> into `00-04` and onto the station (the route: `tools/emu_checks/demo_world.py` `samus_statue_to_0004`). Section 4
> item 1, the "one exception" below and the decisions that follow from it describe the tree before that repair. The
> `heroes` checks also gained the stage 4 steps (her arsenal and death in the castle, his fighting and death on the
> station), a statue now fills her energy, and the image hashes quoted in section 1 are older: the merged demos are
> b22e2818... and 088c98c6....
>
> **After the independent verification (2026-11-11, section 10).** Section 4 is corrected by section 10 in four
> places: the navigation pad also seizes Samus when she stands on it, and Fusion's briefing on the vanilla demo does
> end (item 2); the bowl under the platform is not a trap (item 3); the station's one-way place for Soma is the first
> room beyond the recharge room, 1/0, not three rooms on (item 7); and Samus's way back from the statue as the
> integration walked it arrived from one starting pixel only, so the route and the play guide were changed.

Status 2026-11-11, stage 4, the world builder's piece. `make demo` and `make demo-mars` now build a demo whose only
link is at the worlds' own boundaries, in which each hero starts in his or her own world, reaches a save point there,
crosses, reaches a save point in the other world and (with one exception, section 4) comes back. Built against the
heroes as they were at commit 5e3587e: no file under `src/` was changed. The surveys this builds on:
`m4-survey-station.md`, `m4-survey-castle.md`. The play guide is part A of `m1-crossing-prototype.md`.

Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`; nothing on hardware. Claims are tagged
VERIFIED (how), INFERRED or ASSUMED. Addresses are vanilla. Station rooms are `area/room`, castle rooms `SS-RR`.

## 1. The world

`crossings/links-demo.json` (`"rules": "world"`; `python3 tools/world_links.py check crossings/links-demo.json`:
"2 links follow the world rules", one orphan warning, VERIFIED):

| Exit | Arrival |
|---|---|
| `fusion/md-s1-elev-s1`: riding UP on Sector 1's elevator, room 1/41 | `aria/bound-00-04-left`: the castle's transition room 00-04, left edge, walking right towards 00-05 |
| `aria/bound-00-04-left`: 00-04's left door (the Underground Reservoir's side) | `fusion/md-s1-elev-s1`: riding down into 1/41 |

So the top of Sector 1's elevator shaft is the castle. The Reservoir's side of 00-04 is the station; 00-04's right
door keeps its vanilla neighbour 00-05 (rule W8).

Starts (`layout.json` `front_end.demo_start_arrival_samus` / `_soma`, read by the Makefile's demo targets and by the
`heroes` checks; the defaults every other image uses are unchanged):

- **Samus: `fusion:md-s1-elev-s1`.** She rides into Sector 1's elevator room. The save room 1/1 is two doors to the
  right, the recharge room 1/11 one more, and the linked boundary is the platform she stands on.
- **Soma: `aria:castle-corridor-00-00`.** The castle's first room. The statue room 00-36 is three doors on, the linked
  transition room 00-04 one more.

Both demo images build from the same links and starts. VERIFIED: `make demo` SHA-1
`8bde85141f1ab2d04e896c8c73b768f5dde96664`, `make demo-mars` `51df6e95cf6b26ab3a9ae36176e65e76952e4a7f`, each equal
to `image_sha1` of `heroes` and `heroes-mars`.

The demo's links of before this stage are kept as `crossings/links-statue-loop.json` for the checks that are about the
front end, the checkpoint and the MARS seed (`adventure`, `adventure-mars`, `adventure-station`, `mars-open`); those
checks are otherwise unchanged.

## 2. Why this world and not a larger one

- **One boundary, not two.** The surveys proved one end of each world for both heroes (`md-s1-elev-s1`,
  `bound-00-04-left`); every other end was model only. I did not have the time to walk a second pair, and a link
  nobody walked is how the old demo got its dead ends. A second boundary is the first thing to add (section 7).
- **Samus starts in Sector 1, not at the Main Deck hub or the docking hall.** With only the sector end linked, the
  Main Deck end of the same elevator keeps Fusion's own ride down (the orphan the rule check warns of): from the hub
  the way down is open and the way back up is the castle. A start at the hub would begin the adventure with a
  one-way ride. From 1/41 nothing is one-way at the start. The docking hall needs the walk to the hub that the survey
  did not make.
- **Soma starts in 00-00**, as the castle survey recommends. He arrives at the room's door facing left; walking right
  leaves the room. A record facing right would read better; I did not add one (arrival ids are positional and the
  record is used by `aria-arrive-0000` and `aria-loop-0000`).

## 3. What was walked (VERIFIED: `heroes` on `make demo`, `heroes-mars` on `make demo-mars`, real key presses from New)

Frames are from power-on of each session, MARS demo first, vanilla demo in brackets where they differ.

**Samus, session S (4,752 frames [5,132]).**

| Step | Result |
|---|---|
| New, SAMUS | entry 0x0018, 22 black frames, the ride into 1/41 ends on the platform (x 608, y 1023) |
| RIGHT, shots at the hatches | navigation room 1/2 at frame 493 [515], save room 1/1 at 635 [679]; she runs over the navigation pad and is not seized |
| RIGHT until x 604 (the pit beside the pad), A for 12 frames | lands on the pad, pose 0x20; A: "Save complete." by frame 1,133 [1,177]. **A station save reached on foot**: the checkpoint names Samus, her record holds the mark 41, saves 1 |
| LEFT back, a jump onto the platform, UP | the ride (161 frames from UP to the castle's first lit frame [281]), 31 black frames, 00-04 as Samus (visitor word 0x56495331), her castle kit byte for byte her station kit (on MARS with status bytes 31, 63, 127) |
| LEFT out of 00-04's left door | 18 black frames, the ride down into 1/41, Fusion's Samus has the castle's mark 23 |
| Fusion's own death (energy 0) | 17 black frames, Samus on the pad of 1/1 with energy 41, as saved |
| back to the platform, UP, RIGHT into 00-05, the pool, 00-36, the statue, UP, A | a statue save as Samus: the checkpoint names Samus with energy 38 (she lost 3 in the pool), saves 2 |
| energy poked to 9, Aria's soft reset, Continue | Samus at the statue of 00-36 with 38 |
| S2: power cycle, Continue | the same |

**Soma, session M (5,984 frames [6,192]).**

| Step | Result |
|---|---|
| New, SOMA | entry 0x8002, 30 black frames, 00-00, in control at frame 65 |
| RIGHT with jumps: 00-03, 00-05 (down to its lower floor), 00-36, the statue, UP, A | his save: his record with HP 320 in the checkpoint, saves 1 |
| HP set to the mark 100; LEFT: 00-05, its wooden door (it opens for him), 00-04, its left door | 23 black frames, the ride down into 1/41 as Soma (switch byte set), HP 100 |
| RIGHT, a swing at the hatch; in 1/2 RIGHT+A over the pad's middle; 1/1; a hop from the floor's edge onto the pad; A | **a station save as Soma**: the checkpoint names Soma, his record holds 100, saves 2. On both bases |
| HP set to 60; LEFT, the pad jumped again, in 1/41 LEFT+A from the flat floor onto the platform, UP | 30 black frames, 00-04 as Soma, his HP word 60 |
| Aria's own death | 19 black frames, **Soma on the pad of 1/1** with HP 100: the restore crosses to the world of the last save |
| M2: power cycle, Continue | Soma on the pad of 1/1 with HP 100 |

Every frame of every session was judged by `adventure_play`'s rules: no title, logo, file select or GAME OVER of
either game, black only at crossings, deaths, New and Continue, at most 31 frames (budget 60). Every chip store of
every session was owned (97,608 stores in S, 75,878 in M). VERIFIED.

Screenshots I looked at (`build/test-dw/heroes-mars-demo/`, and two of `build/test-dw/heroes/`): `S-1` Samus on the
platform of 1/41, Fusion's HUD with energy 41 and the seed's missile and power-bomb counters; `S-2` "Save complete."
with Samus on the pad; `S-4` 00-04, Aria's HUD, Samus a small figure at the left edge, the HP box mid-count; `S-5`
Samus back on the platform with energy 23; `S-6` "Save Room", Samus on the pad with energy 41 after her death; `S-7`
Samus at the statue of 00-36, the HP box reading 76 (her 38 shown doubled, the fault another builder repairs); `S-9`
the same room after Continue, the box still counting down from Soma's figure; `M-1` Soma at the door of 00-00, HP 320;
`M-4` Soma on the platform of 1/41 with his own HUD (HP 100); `M-5` "Save complete." with Soma on the pad; `M-7` Soma
at the left edge of 00-04, HP box 60; `M-8` "Save Room", Soma on the pad after his death, HP 100. Vanilla demo: `S-2`
and `M-5`, the two station saves. Nothing in them shows a menu, a title or a corrupt screen. Not looked at: the frames
between the screenshots (judged by lit-pixel counts and game modes only).

## 4. What remains wrong: traps the play guide names

1. **Samus cannot walk back out of the castle once she has left 00-04.** The wooden door at the left wall of 00-05
   opens as she comes in and never from inside the room. So her way back is from 00-04 itself (turn round), and a
   Samus who goes on to the statue stays in the castle: death, soft reset and Continue return her to her last save,
   which after a statue save is that statue. VERIFIED blocked: `tools/spikes/demo-world/door_probe2.py`, 300 frames
   against the door (and the castle survey's 770).
   **Cause, VERIFIED by reading the vanilla code and measuring its inputs.** The door object's update (0x0804DAB4),
   while the door is closed, opens it only if a box test (0x08068AD4) passes: the door's screen x within 20 px of the
   hero entity's x, and the door's screen y between the hero entity's y and y + 2. It then also asks that the hero's
   flip bit (entity +0x58 bit 6) differ from the door's and that two flag bits be clear. The door's creation routine
   (0x0804D9DC) uses the same test with a window 40 px tall, which is why the door is open for a hero who enters the
   room through it. Measured in 00-05 (`door_probe2.py`): Soma stands with the door's y 1 px below his own (door 112,
   Soma 111) and the door opens at x 28; Samus stands with the door's y 3 px below hers when still and 3 to 9 px while
   she runs against it (door 115 to 121, Samus 112); her flip bit is the same as his (0x40), and the flag bit of her
   entity word +0x10 is clear as his is. **Her entity's y is 1 px too high for the 2 px window**, and the door's y
   also bobs against hers while she runs. Proof that this is the one input that fails: with the door's y written to
   her y + 1 before each frame (`door_probe2.py ... poke`, a probe, not a repair), the door opened at once, walked
   her through as it walks Soma, and she stood in 00-04 80 frames later. The repair belongs in `src/samus` (her
   entity's +0x46 on a floor should be Soma's, 1 px above the door's origin, and steady); it is not a facing-bit
   fault. INFERRED for the other doors: the same object stands next to every transition room, on both sides (30 of
   the castle's 32 ends), and only 00-05's was measured.
2. **Navigation pads seize Soma** when he walks over their middle (1/2 is on the way to the save). VERIFIED by the
   mutation `walk-over-pad`: he ends in pose 0x36 at x 608 with the game in mode 3. On the MARS demo the hint screen
   lasts about 450 frames (survey); on the vanilla demo Fusion's briefing was not seen to end (survey): a trap there.
   Jumping the middle avoids it on both bases (VERIFIED, four times per run of the checks).
3. **Sector 1's platform is 48 px above the floor.** Soma's jump reaches it from the flat floor right of it (x 836)
   and not from the slope; a miss puts him in the bowl under the platform, and nobody has tried to get him out
   (survey). The check jumps from x 836 (VERIFIED on both bases).
4. **A save pad takes only a hero who lands on its top**; walking past does nothing (survey; the check hops on).
5. **The Main Deck's Sector 1 elevator is one-way down** in this world (the orphan): from 0/28 it rides into 1/41 as
   in Fusion, and from 1/41 UP is the castle. On the MARS demo Samus can reach the hub by the tubes and another
   sector's elevator (INFERRED from the survey's model, not walked). On the vanilla demo nobody can reach the hub.
6. **00-05's pool** costs Samus energy (3 in the check's walk) and she sinks in it; she leaves by the right-hand
   steps (survey).
7. Not surveyed and so not promised: any station room beyond 1/41, 1/2, 1/1 and 1/11; any castle room for Samus but
   00-04, 00-05 and 00-36; for Soma any castle room east of the boss room 00-10.

**The vanilla demo** (`make demo`) differs as follows. Samus has no items: Sector 1's entrance rooms and the castle are
her whole world (the model gives her 19 station rooms from 1/41; not walked beyond the save room). Soma's navigation
pad trap may not end. Everything in section 3 passes on it all the same (VERIFIED, `heroes`).

## 5. Decisions the lead may want to overrule

- One linked boundary, with the Main Deck end of the elevator left as Fusion's own (an orphan).
- Samus starts in 1/41 rather than at the hub or the docking hall; Soma in 00-00 facing left.
- The demo's starts are two new keys in `layout.json` `front_end` read by the Makefile and the checks, so that no
  other image's start changes. `build_combined.py` is unchanged.
- The old links live on as `crossings/links-statue-loop.json`; `adventure*` and `mars-open` test them, not the demo.
- `heroes` walks Samus's way back from 00-04 itself and ends her session in the castle, because of trap 1. When the
  door is repaired the check should walk her back from the statue (one more `door_to_station` after the statue
  save, and her death on the station can then follow the statue save as it did before this stage).
- I did not patch the door on the Aria side to let Samus through. The brief allows a change in `src/aria` where an
  end cannot work for a hero without it; this one can be repaired where the fault is, in her unit, without touching
  what the door does for Soma.

## 6. Checks

| Check | What changed | Mutations (`AOF_HEROES_MUTATE=`), all VERIFIED on both bases, outputs in `build/heroes-mut/` |
|---|---|---|
| `heroes`, `heroes-mars` | Rewritten for the new world: sections 3's two walks plus the two power cycles, with every assertion the old check made (kit and vitals across each crossing, the records in each save, the hero after death and Continue, the HUD palette row now compared in 00-04, frames and chip stores judged) and new ones (a station save by each hero, a restore that crosses worlds). Routes in the new `tools/emu_checks/demo_world.py`. About 27 s each | `old-links` (the image built with the old links): 25 problems, the first "UP on the platform never reached a hand-over (engine fusion, room 28)": Fusion's own elevator took her to the Main Deck. `walk-over-pad` (the check walks Soma over the navigation pad): 9 problems on vanilla, 6 on MARS, the first "the save room 1/1 was not reached (room 2, x 608, pose 0x36, mode 3)". `no-records`: 9 problems (kit into the castle, energy back, both heroes' records in the saves, HP onto the station and back, the restores). `proj-pal-7`: 1 problem, the HUD row |
| `adventure`, `adventure-mars`, `adventure-station`, `mars-open` | Only the links file's name (`adventure_play.DEMO_LINKS` is now `crossings/links-statue-loop.json`) | unchanged |

**The fault reproduced before the change.** On the unchanged tree the demo had no boundary a hero could use both ways
with a save on each side: `m3-heroes.md` section 2 and the surveys measured that (Soma could not leave the tube room;
no station save in reach). The mutation `old-links` is that world under the new walk: it fails at the first crossing.
I did not drive the baseline images in `build/stage4-baseline/` myself.

The comparison a check owes the game, not our own record: the kit and vitals are compared across a crossing between
what one engine holds and what the other engine then holds; the station save is judged by Fusion's own "pose on the
pad" and the checkpoint the kernel wrote; the palette row by Aria's own row with its own hero.

## 7. Not done

- A second boundary. Candidates, by the surveys: `md-s1-elev-md` with a castle end (the hub then leads into the
  castle and the elevator is crossed whole), `bound-00-32-right` (statue room 00-31 three doors in by the model),
  `bound-00-07-left` (drops into the west cluster, one way for Soma). Each needs both heroes walked.
- Samus back out of 00-05 (trap 1), and so "she can come back" from the statue.
- The docking-hall start; a Soma start record facing right.
- Walks beyond the rooms of section 3: the recharge room as Soma, the rest of Sector 1, 00-05's upper floor as
  Samus, the boss room 00-10.
- A visitor killed by an enemy, hits and shots, FILE 2 with the other hero: as before, the units' own checks.
- The baseline images were not driven. Nothing ran on hardware.

## 8. What the shared documents should now say (not edited here)

- `README.md`, `tools/README.md`, `CLAUDE.md`: `make demo` starts Samus in Sector 1's elevator room and Soma in the
  castle's first room; the demo's links are one boundary (Sector 1's elevator and the castle's 00-04); the old links
  are `crossings/links-statue-loop.json`; `layout.json` `front_end.demo_start_arrival_*` hold the demo's starts.
- `m3-heroes.md` sections 1, 2, 4 and 5: the start places, the links table, the `heroes` description and "no station
  save in the demo" are replaced by this page; "he cannot leave the tube room" no longer applies.
- `m1-front-end.md` and `m2-world-links.md`: where they say `links-demo.json` fails W1 or is tested by `adventure`,
  the file meant is now `links-statue-loop.json`; `links-demo.json` follows the world rules.

## 9. Reproduce

```sh
make demo demo-mars
python3 tools/world_links.py check crossings/links-demo.json
python3 tools/test_emu.py heroes heroes-mars --jobs 2
AOF_HEROES_MUTATE=old-links python3 tools/test_emu.py heroes --out build/heroes-mut/old-links   # must fail
python3 tools/spikes/demo-world/door_probe2.py p2-soma soma      # the door's inputs, Soma: it opens
python3 tools/spikes/demo-world/door_probe2.py p2-samus samus    # the same, Samus: it stays shut
```

## 10. Independent verification (2026-11-11)

By a verifier who built none of this, on the merged tree (`stage4/integration`, a4afe8d). Everything below ran in mGBA
0.10.5 with its HLE BIOS through `tools/sram_trace.py`; nothing on hardware, nothing listened to. Probe scripts,
logs, screenshots and chips are in `build/verify-world/` (git-ignored; `vw.py` is the harness, `runs/<name>/` each
session's `walk.json` and pictures). Every session ran every frame through `adventure_play.Play` (the rules of
section 3) and classified every chip store.

### 10.1 What was rebuilt and re-run

- The two demo images, rebuilt in a folder of my own with the Makefile's arguments, are byte for byte the
  integrator's: `make demo` b22e2818688357690d15c26d42fe27b657fe7f7f, `make demo-mars`
  088c98c64ef8e6b521f1a276ddea9abbea227b17. VERIFIED (SHA-1). All probes below ran on those two files.
- `python3 tools/world_links.py check crossings/links-demo.json`: "2 links follow the world rules", one orphan
  warning (the Main Deck end of Sector 1's elevator), as section 1 says. `links.json` passes the same way;
  `links-statue-loop.json` fails W1 twice, as its comment says it must. VERIFIED.
- `heroes`, `heroes-mars`: PASS in my own output folder, `image_sha1` equal to the hashes above. The checks on the
  old links (`adventure`, `adventure-mars`, `adventure-station`, `mars-open`, `samus-weapons`,
  `samus-weapons-mars-demo`): all six PASS. VERIFIED.
- **The faults on the images of before this stage** (`build/stage4-baseline/`, MARS demo unless said). VERIFIED,
  screenshots looked at: Soma on the station moved 43.5 px in the 29 frames after B with a direction held (the
  sliding walk; also on the vanilla baseline); UP+B fired an ice missile of Fusion's, Samus's missiles went 10 to 9
  and his MP 80 to 75; Samus in the castle fired the beam on R+B (missiles 10 to 10), showed nothing for a bomb or a
  power bomb (10 to 10), her HP box read 198 for 99 energy and the pause screen showed SOMA with his portrait. The
  world of that time: Soma starts in `03-20`, one door from a statue, and reaches the station only through that save
  room's door; no station save is in reach. On the new images: 5.25 px of slide and then he stands (section 10.2), a
  spear for 12 MP with Samus's missiles untouched, her missile and power bomb counts 10 to 9, SAMUS on the pause
  screen.

### 10.2 The play guide, walked as written, as each hero, on both images

Sessions `g2-samus-mars`, `g2-samus-vanilla`, `g3-soma-mars`, `g3-soma-vanilla`, with the checks' own key routines
where the guide's words fit them and plain keys where they do not. What held: New and the hero question; the ride
into 1/41; the station save for both heroes; the platform and UP; `00-04` with the hero kept and the figures the
guide names (energy 99, missiles 10; HP 320, MP 80); Aria's pause screen saying SAMUS; the crossing back; the statue
save (her energy 93 to 99); Soma's walk to the statue, the wooden door, the station, his swing (5.25 px of slide),
his spear (MP 80 to 69, missiles 10 before and after), Fusion's map screen on START, his pad save and his way back
into the castle. On the vanilla demo R+B fires nothing for Samus (no missiles in a new game's kit), as the guide
says.

**Where the guide was wrong or unclear, each corrected in `m1-crossing-prototype.md` A.1 (VERIFIED each way):**

1. **Samus's way back from the statue.** "Cross the pool with full jumps; they carry her onto the ledge above the
   wooden door" could not be repeated. Straight after the statue's save the check's own keys (22 frames of A in
   every 30, from the save room's door) left her on the staircase at the pillar (x 295, y 255) on the MARS demo and
   in the pool against its left wall on the vanilla demo, with no hand-over (`g2-*`). From a Continue at the statue
   the same keys arrive on both images (`p1-wayback-*-check`); the two starts differ by 2 px (x 116 after the save,
   114 after a restore). Three other ways a reader might press "full jumps" (A 40 on and 20 off; walking to the wall
   and then jumping; A held throughout) failed on both images (`p1-wayback-*`): a full jump at the low wall lands
   her on the staircase above it, which leads up, not across. **What works, 11 of 11 whole walks on the two images**
   (a hop of 12 frames, jumps out of 20, 30 and 40; `p4-*`, the cases B2 and B4 of 10.4, `f2-*-a`,
   `p13-warpyes-samus-statue`): a short hop over the low wall, LEFT along the pool's floor (3 to 6 energy to a
   Merman), a jump out at its left wall with LEFT held, LEFT down the mound to the door, which opens after about a
   second and a half. Hops of 8 and 16 frames clear the wall the same way and one of 4 does not (`p3-*`). The guide
   now says that, and `demo_world.samus_statue_to_0004` walks it by positions instead of timed keys.
2. **The navigation pad seizes Samus too**, on both images, whenever she stands on its middle (pose 0x36 within 60
   frames; `p7-navpad-*`). She passes only because she runs. **On the vanilla demo Fusion's briefing does end:**
   after 169 presses of A, 2,535 frames (42 s), either hero is free and leaves the room (`p8-navpad-vanilla-*`); the
   event counter stays 0, so it plays again each time. On the MARS demo the hint ends after 540 frames. Section 4
   item 2 and the guide said "not seen to end" and "soft reset if it catches him".
3. **The bowl under the platform of 1/41 is not a trap.** Soma walks down into it (y 1343), up its left slope to a
   flat floor at x 280 and back up its right slope to the floor at x 934, with LEFT or RIGHT alone (`p9-mars-soma-
   bowl`). The guide said nobody had tried and advised a soft reset.
4. **"Keep right and drop to its lower floor"** (Soma, `00-05`): RIGHT alone stops him against a pillar at x 215, y
   255 for as long as it is held (`e4`, `e8`). He drops by walking LEFT off that platform's end, onto the ledge
   above the wooden door (x 40, y 351), and then goes RIGHT through the pool.
5. **The ball and the bombs cannot be seen in `00-04`**, the room where the guide has the lead try them: the hall's
   railing is drawn in front of the hero, as it is in front of Soma's legs. At the left edge, where she arrives,
   nothing of the ball, the bomb or the power bomb shows; at x 100 a sliver of the ball and the top of the burst
   show (`g2-samus-mars`, `p15-ball`: looked at). In `00-05` both are drawn whole. The guide now sends the reader one
   room on.

### 10.3 Off the guide: every exit near the routes

Rooms walked, by hero and image (the union of 121 sessions on the two images, 210,198 frames):

| Hero, image | Station | Castle | Furthest point |
|---|---|---|---|
| Samus, MARS demo | 5 on foot: 1/41, 1/2, 1/1, 1/11, 1/0 (and 0/0 by MARS's warp) | 7: `00-04`, `00-05`, `00-36`, `00-06`, `00-09`, `00-10`, `00-35` | `00-35`, the room beyond the boss room, with the Creaking Skull killed by her beam |
| Samus, vanilla demo | 5: the same | 3: `00-04`, `00-05` (to its right-hand staircase), `00-36` | 1/0's lower floor and back up to its ledge |
| Soma, MARS demo | 5 on foot: the same (and 0/0 by the warp) | 8: `00-00`, `00-03`, `00-05`, `00-36`, `00-04`, `00-06`, `00-09`, `00-10` | the boss room `00-10`, shut in with the Creaking Skull |
| Soma, vanilla demo | 5: the same | 5: `00-00`, `00-03`, `00-05`, `00-36`, `00-04` | 1/0's lower floor |

Exits tried (VERIFIED unless said): 1/41's hatch and platform; 1/2, 1/1, 1/11 both hatches each; 1/0's upper-left
door and its drop; `00-04` both doors; `00-05` all four doors (upper left in from `00-03`, upper right out to
`00-06`, both lower doors both ways); `00-03` back into `00-00`; `00-06` both doors; `00-09`'s two lower doors;
`00-10` both doors (Samus) and its left door shut (Soma); `00-00` to its left end. Not tried: `00-03`'s exit up to
`00-02` and the warp room `00-01` (three jumps at the shaft did not get Soma up; not a proof), `00-09`'s top,
`00-07`, `00-08`, 1/0's three other doors, anything beyond.

**What was found, most serious first:**

1. **Soma cannot leave Sector 1's room 1/0 upwards.** Two doors past his save pad (through the recharge room) the
   floor ends in a ledge; once off it, 2,900 frames of jumping to both sides and from every platform never lifted
   him above y 880 (the ledge is at 575; the step up is 4 blocks, his jump 3.4) (`p11-mars-soma`). From there the
   save room, the elevator and the castle are out of reach until he dies (the room's Hornoads cost 21 HP a touch)
   or the player soft-resets; both return him to his last save. Samus without a kit climbs back with full jumps
   (`p11-vanilla-samus`). Section 4 item 7 and the guide placed the risk "three rooms beyond"; the model that said
   1/0 lets him back is wrong there. INFERRED: 1/20 and 1/3 below are no better. A room edit (one step block, data
   only) or his double jump would close it.
2. **MARS's own "Warp to start?" is live in the MARS demo** (START, L, Yes; the cursor starts on No). It puts the
   hero in play in the Main Deck's docking bay 0/0 beside Samus's ship: Samus with the energy of the station's last
   record (55 became 99), Soma still Soma with the HP he had (155 stayed 155, so "your recent progress will not be
   saved" is not true of him). No front end showed, the chip's stores were owned, and the committed rows of the chip
   were the same bytes as before the session (Fusion's live copy and the directory changed) (`p13-warpyes-*`, five
   cases, looked at). Nobody walked on from 0/0; by the station survey's model the way down
   to the hub is one-way for Soma. It is outside the world this document describes, and the guide now says so.
3. **On the integrator's images a garbled figure stands at `00-05`'s wooden door** for the three seconds (about 190
   frames) that the door and the banner "Castle Corridor" hold Samus on her first walk in from `00-04`: a pale
   figure of Soma's outline with red scraps over it, where she should be (`p17-door-samus`, looked at). It is the
   first thing the lead would see walking RIGHT out of the hall as Samus. Another verifier found the cause and
   repaired it in `src/samus/samus.c` while this was written; on the tree's images of that moment (MARS demo
   80dc0d36...) Samus herself stands there (`p17b-door-samus`, looked at). The pool is drawn as flat blue while the
   banner is up and as water after it; INFERRED Aria's own (the banner takes the blend), not checked against the
   vanilla game.
4. **An enemy at a castle door throws Samus back through it.** She arrives 1 to 3 px inside a door (x 1 of 768 in
   `00-09`, 765 in `00-06`, 511 of 512 in `00-05`), Soma 7 or 8 px inside (x 7, 8, 504 at the same doors). In
   `00-09` the armoured enemy by the left door hit her on her first lit frame (energy 81 to 72) and the push put
   her back in `00-06` 16 frames after she had left it, RIGHT held throughout; three times in one session
   (`p16-bounce-mars-hold`, frame by frame; `x7c`). Soma was hit at the same door and stayed. Not a world fault: her
   unit's arrival place. Reported, not repaired.
5. **Samus without a kit does not walk up `00-05`'s right-hand staircase.** On its lowest landing (x 423, y 354)
   LEFT alone held her still for 150 frames in two sessions; jumps carry her on (`p2-pool-vanilla-a`,
   `x6-samus-up-vanilla`). With the seed's kit she walks it. The older slope fault of her unit, met on the way to
   the rest of the castle.
6. **The boss room `00-10` fires for either hero.** Soma: the Creaking Skull appears, its name plate shows, the door
   behind him stays shut, and he fell from 190 to 13 HP in five seconds of swinging (`x5-soma-boss`, looked at).
   Samus with the seed's kit killed it with the beam in about seven seconds and walked on into `00-35`; a white
   flash and LEVEL UP showed, the level being Soma's (`x7c-samus-boss`, looked at). As the vanilla game builds it;
   a hero who saved long before pays for it with the walk.
7. **`00-03` shows "Castle Corridor"** across the screen for about two seconds while its wooden door holds Soma: the
   castle's own area name, as in Aria. Not a title or a prompt.
8. Nothing else: no arrival inside a wall, no fall out of a room, no locked hatch or door on the routes, no
   cutscene (Mina stands at the left end of `00-00`; UP and A 70 px from her did nothing), no room that hurts by
   itself. LEFT held from `00-04` through the crossing and for 1,200 frames after it left each hero standing at the
   left wall of 1/41 (x 284), no bounce (`p9-*-held`).

### 10.4 Saves, deaths, resets, power cycles, the second file

`m1_matrix.py`, 40 sessions (20 cases on each image), each from a chip made by the guide's walk and so each
beginning with a power cycle and Continue. For each of the four saves (Samus on the pad, Samus at the statue, Soma
at the statue, Soma on the pad): a death in the same world, a death in the other world, the saving world's soft
reset, the other world's soft reset. Four more: a death before any save, each hero in each world. **All 40 ended
where the guide says** (the hero of the file, at the last save or at the start, with the saved figures: energy 99,
HP 320), the screen's file lines named the hero and the place of the save every time, no frame broke a rule, every
store was owned. VERIFIED. Deaths by a real enemy, not a poke: Samus and Soma by a Merman in `00-05`'s pool (cases B1,
C1, D2), Soma on both images and Samus on the MARS demo by a Hornoad in 1/0 (`p14-natdeath-*`: 232 frames from the
last point of life to the restore, his fall drawn alone on black and then on white: looked at). By a poke: her
death on the station and in `00-04`, his on the station where no enemy stands (the cold room).

**The second file** (`f2_files.py`, both images): FILE 1 holding Samus's statue save, FILE 2 begun as Soma, saved at
the statue and again on the station's pad; and FILE 1 holding Soma's pad save, FILE 2 begun as Samus, saved on the
pad and again at the statue. After each of FILE 2's saves FILE 1 continued as its own hero at its own save with
its own figures and kit, FILE 2 the same; ERASE asked first (No is the default) and Yes left FILE 1 whole. VERIFIED.
One thing to know: after a soft reset the cursor is on the file last played, not on FILE 1.

**Black frames** (every run of black in the 121 sessions): 222 runs with a hand-over inside (New, crossings, the
restores after a death, Continue) lasted 14 to 40 frames, the 40 being a death before any save in `00-03`; the
crossings themselves 18 to 31. 336 runs without one (the games' own door and menu fades) lasted at most 17. The
budget is 60. No title, logo, file select, GAME OVER, save prompt of the other game or menu showed at any of them.
The screens that did show and are the games' own, opened by the player: Aria's pause screen, Fusion's map screen
(on the MARS demo with MARS's WARP and STATUS), the pad's and the statue's own "Save?" and the navigation pad's
briefing.

### 10.5 Changed by the verification

| File | Change | Proof |
|---|---|---|
| `tools/emu_checks/demo_world.py` | `samus_statue_to_0004` walks the hop, the pool and the jump out by positions; the old keys are kept behind `ledges=True` | below |
| `tools/emu_checks/heroes_play.py` | Samus walks back into `00-04` a first time straight after the statue's save (x 116), before the soft reset, and again after her death's restore (x 114) as before; new mutation `ledge-route`; the stale "not covered" lines of the header corrected | `heroes` and `heroes-mars` PASS with it. `AOF_HEROES_MUTATE=ledge-route` (the old keys at both places): **`heroes-mars` FAILS**, "S back from the statue (after the save): Samus did not get back into the transition room 00-04" (x 295 at the pillar). `heroes` on the vanilla demo passed the mutation in the tree as it stood then (other verifiers' repairs to `src/samus` were in it), although the same keys had failed on the integrator's vanilla image in `g2-samus-vanilla`: the old route's outcome turns on a pixel, which is the fault |
| `docs/design/m1-crossing-prototype.md` A.1 | the corrections of 10.2 and 10.3 (way back, navigation pad, bowl, Soma's drop in `00-05`, the railing, 1/0, MARS's warp, what was walked) | the sessions named there |
| this document | the note at its top, this section | |

### 10.6 Not done

- Nothing on hardware; nobody listened. No session ran longer than 12 s of wall clock.
- `00-02`, `00-01` (the warp room), `00-07`, `00-08`, the top of `00-09`; the station beyond 1/0's ledge (1/20, 1/3,
  1/39 and on), the tubes, the hub, the walk from the docking bay after MARS's warp. Samus without a kit beyond
  `00-05`'s staircase. Soma against the Creaking Skull to the end.
- The other pages of Aria's pause screen as Samus, and Fusion's status screen as Soma (opened, shows Samus's kit),
  were not worked.
- The probes ran on the integrator's two images. Other verifiers changed `src/samus` and `src/soma` in the same
  tree while this was written. Run again on the tree's images of that later moment (MARS demo 80dc0d36..., vanilla
  demo 27ef48a4...): the guide's two walks for each hero on each image (all steps, her way back from the statue by
  the new wording included), the 40 cases of 10.4, the second file, `heroes`, `heroes-mars` and the mutation. Not
  run again there: the probes of 10.3.
- `m3-heroes.md` section 2 still describes her way back over the ledges; `m4-survey-station.md` section 4 and
  `m4-survey-castle.md` still carry the survey's own wording on the pad, the bowl and the model. Left for the
  integrator.

