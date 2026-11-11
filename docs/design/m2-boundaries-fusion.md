# M2: Fusion's horizontal sector boundaries as crossing ends

Written 2026-11-11 during the one-hour push. Covers the 7 sector tubes (14 ends) and the 3 one-block passages
between the Main Deck and a sector (6 ends). The 7 elevators are a separate piece. Everything below ran in mGBA
0.10.5 with its HLE BIOS (headless runner); nothing ran on hardware.

## 1. What exists now

- **`tools/fusion_bounds.py`** derives the 20 ends from the ROM: it walks `sAreaConnections` (vanilla 0x083C8B90,
  3-byte records: source area, door, destination area, ending at 0xFF), takes each source door from the area's door
  list (`tools/fusion_doors.py`) and its partner from the door's `dstDoor`. An end is horizontal when its trigger box
  is one block wide: a tube when it is two or more blocks high, a passage when it is one block high (elevators are
  three wide, one high). The side comes from the sign of the door's `xExit`. VERIFIED: it finds exactly 20 ends, the
  same doors as `build/world-interleave/fusion_connectors.json`.
  - `list` prints them, `append` adds the missing records to `crossings/fusion.json` (only at the end of the lists,
    spliced into the text so nothing already there is reformatted), `links PATH` writes a test links file that chains
    the ends (exit k goes to arrival k+1).
- **`crossings/fusion.json`**: 19 arrivals and 19 exits appended (the 20th end, Sector 1 room 49 door 107, was already
  there as `s1-west-tube`; its systematic name would be `s1-s3-tube-s1`). Arrivals use event 0 and security 0, like
  `s1-west-tube`. None is linked in `crossings/links.json`, so each exit keeps its vanilla destination until a seed
  or a link names it. `tools/fusion_doors.py check` passes. VERIFIED.
- **Names** are `<lo>-<hi>-<kind>-<side>`: the two areas in id order (md, s1-s6), `tube` or `passage`, then the area
  the end lies in. The two Main Deck - Sector 2 passages are `md-s2-passage` and `md-s2-passage-b`.

| End | area/room/door | edge | partner |
|---|---|---|---|
| md-s2-passage-md | 0/55/127 | left | 2/24/55 |
| md-s2-passage-s2 | 2/24/55 | right | 0/55/127 |
| md-s2-passage-b-md | 0/68/156 | left | 2/36/83 |
| md-s2-passage-b-s2 | 2/36/83 | right | 0/68/156 |
| md-s6-passage-md | 0/62/143 | right | 6/22/45 |
| md-s6-passage-s6 | 6/22/45 | left | 0/62/143 |
| s1-s2-tube-s1 | 1/48/104 | right | 2/52/127 |
| s1-s2-tube-s2 | 2/52/127 | left | 1/48/104 |
| s1-s3-tube-s1 (= s1-west-tube) | 1/49/107 | left | 3/38/86 |
| s1-s3-tube-s3 | 3/38/86 | right | 1/49/107 |
| s2-s4-tube-s2 | 2/53/130 | right | 4/44/108 |
| s2-s4-tube-s4 | 4/44/108 | left | 2/53/130 |
| s3-s5-tube-s3 | 3/37/89 | left | 5/37/83 |
| s3-s5-tube-s5 | 5/37/83 | right | 3/37/89 |
| s4-s5-tube-s4 | 4/23/77 | left | 5/50/123 |
| s4-s5-tube-s5 | 5/50/123 | right | 4/23/77 |
| s4-s6-tube-s4 | 4/43/106 | right | 6/36/81 |
| s4-s6-tube-s6 | 6/36/81 | left | 4/43/106 |
| s5-s6-tube-s5 | 5/31/2 | left | 6/37/84 |
| s5-s6-tube-s6 | 6/37/84 | right | 5/31/2 |

The two Main Deck - Sector 2 passages sit at the same map position: rooms 0/55 and 0/68 (and 2/24 and 2/36) are two
versions of the same place. At event 0, vanilla's area connection from 2/24 led to 0/68, not to 0/55 (VERIFIED in the
first, failing run below: the event-based connection table overrides the door's own `dstDoor`). A seed that links
these ends should pick the version that matches the story state. ASSUMED which event switches them; not checked.

## 2. The check: `fusion-bounds` (and `fusion-bounds-mars`)

`tools/emu_checks/fusion_bounds.py`, run by `make test`. One image (`--units fusion`) built with a test links file
that chains the 20 ends. The session cold-boots into the first end; for each end it asserts (with
`fusion_crossing.observe_arrival` and `walk_to_exit`):

- Samus is in the end's room, entered through its door, at the position Fusion's door load gives (from the ROM),
  facing into the room, in the expected pose; every frame before the fade-in is black; the key that walks into the
  room moves her that way;
- walking back into the same door, the exit hook starts the fade and the kernel token names the next end's arrival;
  the last Fusion frame and the hand-over frame are black; the kernel then hands over to Fusion again (the next end).

If an end fails, a new session cold-boots into the next end, so one failure does not hide the others. Last, with the
game's own links (none of these ends linked), one end (`s2-s4-tube-s2`) used as an exit must run Fusion's vanilla
area connection to its partner room with no token. The lockable-hatch case of "unlisted doors keep working" is already
covered by `fusion-unlisted-doors`.

Results, VERIFIED (`python3 tools/test_emu.py --out build/fusion-horizontal/test fusion-bounds fusion-bounds-mars`):

- **vanilla base: all 20 ends pass in one session, about 13 s.** Arrival to first lit frame 16-25 frames after the
  hand-over, to control 24-33 frames. The unlinked tube runs vanilla to Sector 4 room 44.
- **MARS base (`--fusion-base mars`): all 20 pass, about 15 s**, with MARS's own fresh state (event 0, security mask
  0x01). No difference from vanilla in what the check sees. `fusion-bounds-mars` SKIPs when MARS's patch is absent.

## 3. What did not work, and the fix

**One-block passages.** On the first run all 6 passage ends failed. The unit placed a fresh Samus *standing* at the
door's exit position, inside a tunnel 16 pixels high. The game pushed her out sideways, back into the door, during
the fade-in (x 224 to 161, VERIFIED from RAM). Because the exit hook acts only in `SUB_GAME_MODE_PLAYING`, Fusion's
vanilla area connection took her through the door (for example 2/24 to 0/68) without a crossing. VERIFIED.

Fix, in `src/fusion/crossing.c`: a new `arrival_pose_at(door)` returns `SPOSE_MORPH_BALL` (13) when the door's
trigger box is one block by one block, `SPOSE_STANDING` otherwise. It is used by all three places that set the
arrival pose: the fresh arrival (`fusion_arrival_pose`), the resumed arrival (`fusion_resume_place`) and MARS's
exit-position hook (`fusion_mars_exit_pos`). After the fix, Samus arrives as a ball and can roll both ways. Pressing
UP outside the tunnel unmorphs her (pose 13 to 0, VERIFIED). Rolling and unmorphing work in a fresh game, which
(ASSUMED, as in a vanilla new game) has no Morph Ball item. All 6 ends pass. VERIFIED. **So a passage end needs the morph-ball form, which the unit now gives on arrival.** A hero
arriving any other way (for example the Soma port) would need a 16-pixel-high form too.

`tools/emu_checks/fusion_crossing.py` (not this task's file) had to change in two lines: `expected_arrival` now
expects that pose, from the same door shape. Without it, `fusion-f2f-handover` failed on arrivals 4-9.

Remaining risk, INFERRED: any arrival that places Samus where the game pushes her into a door during the fade-in will
leave by vanilla, because the exit hook does not act in the door-transition sub-mode. No end does this now.

## 4. What a fresh Samus can do from each end

Spike `tools/spikes/fusion-horizontal/walk_on.py`: a cold-boot arrival with the game's links, then 600 frames holding
the key that walks into the room, jumping (A) and shooting (B, opens blue hatches) on a fixed rhythm. At a passage,
it then presses UP to unmorph and walks on for 300 more frames. Output: `build/fusion-horizontal/walk*/`.
"Walks on" means she left the tube room into the next room. Rooms are VERIFIED from RAM. "Blocked by" is INFERRED
from the final screenshot. It is not a full route analysis: a 600-frame scripted walk does not try every way.

| End | Result |
|---|---|
| s1-s2-tube-s1 | walks on to 1/39 |
| s1-s2-tube-s2 | walks on to 2/33 |
| s1-s3-tube-s1 (s1-west-tube) | walks on to 1/20; stops at x 417 (block 6), just left of the Screw Attack blocks at blocks 7-8 (m1-mars-base.md 19.3). Blocked. |
| s1-s3-tube-s3 | walks on to 3/9 |
| s2-s4-tube-s2 | walks on to 2/5 |
| s2-s4-tube-s4 | walks on to 4/35 |
| s3-s5-tube-s3 | walks on to 3/28 |
| s3-s5-tube-s5 | walks on to 5/36 |
| s4-s5-tube-s4 | stays in 4/23 (a large room); gets to x 2340 (block 36) and does not leave in 600 frames. Not judged. |
| s4-s5-tube-s5 | stays in 5/50; stops at x 1310 (block 20) against a wall in a flooded corridor. Blocked; by what is not identified. |
| s4-s6-tube-s4 | walks on to 4/45 |
| s4-s6-tube-s6 | walks on to 6/0 |
| s5-s6-tube-s5 | walks on to 5/30 |
| s5-s6-tube-s6 | walks on to 6/5 (energy 99 to 30 on the way: enemies) |
| md-s2-passage-md | stuck inside the tunnel at x 225. Blocks fill the tunnel just right of the ball (vines and blocks in the screenshot). Needs at least bombs. ASSUMED: they are bomb blocks. |
| md-s2-passage-s2 | rolls out, unmorphs, stops at x 862 in a pit of vines in 2/24. A ledge too high for a fresh jump. Blocked. |
| md-s2-passage-b-md | rolls out, unmorphs, walks on through 0/59 to 0/58 |
| md-s2-passage-b-s2 | rolls out, unmorphs, walks on to 2/60 and dies there (energy 0). |
| md-s6-passage-md | rolls out, unmorphs, stops at a hatch at x 286 that her shots do not open. A locked or higher-level hatch. Blocked. |
| md-s6-passage-s6 | rolls out, unmorphs, stops at x 737 at a pillar she does not jump over. Blocked. |

On the MARS base the same spike gave the same rooms and stopping points for all 20 ends. VERIFIED, `walk_on.json`
compared by script with the vanilla run (`build/fusion-horizontal/walk-mars/`). The MARS run starts with MARS's own
fresh-game items. ASSUMED: they include no Morph Ball either; not checked.

## 5. What other files should now say

- `docs/design/architecture.md` 7.1: the 20 horizontal ends are arrival and exit records in `crossings/fusion.json`
  and have a check (`fusion-bounds`). A passage end arrives in morph-ball form.
- `README.md` / `tools/README.md`: add `tools/fusion_bounds.py` and the checks `fusion-bounds` and
  `fusion-bounds-mars` (about 13 s and 15 s).
- `docs/design/m1-fusion-track.md`: the arrival pose is no longer always standing (`arrival_pose_at`).

## 6. Not done

- No end is linked in `crossings/links.json`; linking is for seeds.
- The resumed-arrival path for a passage (`fusion_resume_place` with the morph pose) was not run: only fresh
  arrivals and hand-overs were.
- "What blocks her" in section 4 is from screenshots, not from clip data.
- `make test-unit` failed one test here, `EmulatorLockTest`: other agents' emulators held the lock during the run.
  Not related to this change, but not re-run on a quiet machine.
