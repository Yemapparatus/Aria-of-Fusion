# M2 boundaries: Fusion's elevators as crossing ends

Status, 2026-11-11 (one-hour push). All 14 elevator ends are listed in `crossings/fusion.json` as arrivals and exits.
The six Main Deck to Sector elevators work as crossing ends in both directions, on the vanilla and the MARS base. The
emulator check `fusion-elevator` (and `fusion-elevator-mars`) proves this. The Restricted Lab elevator works the same
way mechanically, but it stays an exclusion until the lead decides (section 6).

Everything below ran in mGBA 0.10.5 with its HLE BIOS (the headless runner). Nothing ran on hardware.

## 1. The ends

| Elevator | Main Deck end (area/room/door) | Sector end | Arrival names (`crossings/fusion.json`) |
|---|---|---|---|
| Main Deck - Sector 1 (SRX) | 0/28/d67, bottom of shaft | 1/41/d0, top | `md-s1-elev-md`, `md-s1-elev-s1` |
| Main Deck - Sector 2 (TRO) | 0/25/d68 | 2/29/d0 | `md-s2-elev-md`, `md-s2-elev-s2` |
| Main Deck - Sector 3 (PYR) | 0/29/d69 | 3/20/d0 | `md-s3-elev-md`, `md-s3-elev-s3` |
| Main Deck - Sector 4 (AQA) | 0/26/d70 | 4/27/d0 | `md-s4-elev-md`, `md-s4-elev-s4` |
| Main Deck - Sector 5 (ARC) | 0/30/d71 | 5/25/d0 | `md-s5-elev-md`, `md-s5-elev-s5` |
| Main Deck - Sector 6 (NOC) | 0/27/d72 | 6/17/d0 | `md-s6-elev-md`, `md-s6-elev-s6` |
| Restricted Lab - Sector 1 | 0/67/d154, top of shaft | 1/31/d65, bottom | `md-lab-elev-md`, `md-lab-elev-s1` (exclusion) |

Each end is an AREA_CONNECTION door whose trigger is 3 blocks wide and 1 high, across the shaft at block y 2 (top) or
21 (bottom) (VERIFIED: `tools/fusion_doors.py`, `build/world-interleave/fusion_connectors.json`). Exits have the same
names. Exit and arrival ids are positional; mine were appended after the tube and passage ends (local ids 23-36 when
written). No links were added to `crossings/links.json`: the generator or the lead pairs ends.

## 2. What happened before this work (question 1)

* **Leaving already worked.** Riding the elevator moves Samus (pose `SPOSE_USING_ELEVATOR`, 23) through the door
  trigger, `BgClipCheckTouchingTransitionOnElevator` calls `ConnectionCheckAreaConnection` (0x0806937C), and the
  existing exit hook (`crossing.c`, `fusion_try_exit`) takes a listed elevator door like a tube. The ride goes on,
  the black fade runs, and the hand-over happens 14 frames after the exit starts, with no Fusion area load
  (VERIFIED: spike `probe.py`, and every ride in the check).
* **Arriving was broken.** An arrival is a game's first room load. Fusion's door placement puts Samus at the door's
  exit, which for an elevator door is inside the trigger, standing in mid-shaft. With `gDisableDoorsAndTanks` 0 the
  exit hook fires at once: Samus crossed again within about 1 second, and kept doing so (an endless loop between the
  linked ends) (VERIFIED: `NOELEV=1 python3 tools/spikes/fusion-elevators/probe.py 23 24 DOWN today-md-s1`, the hook
  switched off with `AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL`: area 1 room 41 reloaded about every 36 frames, token 0x0018
  each time).

## 3. Arriving now (question 3)

New patch `fusion-elevator-arrive`: a longjump at **0x08064F04** in RoomReset's tail (after Samus is placed and the
camera set, before RoomReset's own "pose == 23" test that sets `gDisableDoorsAndTanks = 0x80`). It calls
`fusion_elevator_arrive()` (`src/fusion/elevator.c`). The function acts only when all hold:

* game mode in-game, `gUnk_3000be3 == 0` (a game's first room load: every arrival, fresh or resumed), no pause
  screen, `gIsLoadingFile == 0`;
* the door in `gLastDoorUsed` is an AREA_CONNECTION with a 3x1 trigger (the elevator shape);
* Samus stands exactly at that door's exit position (so a base's own start location is never touched).

Then it does what vanilla's `RoomLoad` does for a rider who arrives through an area load (mf `src/room.c`, "Adjust
spawn position if using an elevator", which vanilla skips on a game's first room load): pose 23, ride direction
down for a top-of-shaft door and up for a bottom one, speed one pixel per frame, and the position moved 3 blocks back
along the ride. Fusion's own `SamusUsingElevator` then stops her on the platform, and her animation ends in the
after-ride pose (57, facing the screen), as after any vanilla ride.

Measured (VERIFIED, `build/fusion-elevators/test/fusion-elevator/summary.json`, all 12 ends):

| | Main Deck ends | Sector ends |
|---|---|---|
| room fades in, frames after kernel entry | 14 (20 at power-on) | 13 |
| in play | 24 | 23 |
| stopped on the platform | 267 | 283 |
| platform y (sub-pixels) | 639 | 1023 |

A vanilla ride, for comparison (`tools/spikes/fusion-elevators/vanilla_ride.py`, unlinked end, Fusion's own area
load): Sector 1 room 41 loaded at frame 606, Samus stopped on the platform at 878, 272 frames later, at the same
place (VERIFIED). The ride-in therefore takes as long as vanilla's: about 4.5 s of riding after a black of about half
a second. Every frame from the hand-over to the fade-in was black, as was the last Fusion frame and the hand-over frame
(VERIFIED, screenshots, the check).

After stopping, a tap of RIGHT turns her. She walks, and can ride again. The Main Deck platforms are flush with the
floor: she walks off and back. The sector platforms are raised: walking off one drops her about 3 blocks (VERIFIED,
spike `upfacing.py`: y 1023 -> 1215 -> 1343). From there UP does nothing until she climbs back. That is vanilla
geometry, not a fault of the crossing.

Rides that are not arrivals are untouched: the function returns unless it is a game's first room load
(`gUnk_3000be3` is 1 for every later room load, mf `src/in_game.c`). An elevator end that is not linked keeps
Fusion's own area load (VERIFIED, `vanilla_ride.py`: no token, Fusion loaded 1/41 and brought Samus in).

## 4. Patches, symbols, RAM

* `src/fusion/patches.json` (appended): `fusion-elevator-arrive`, longjump r3 at 0x08064F04, 8 bytes, guard
  `1bf6d318...` (same bytes in the MARS base: `patchspec.py guard ... --base mars` gives the same hash). Displaced
  `strh r1,[r0] / ldrb r0,[r5,#1] / cmp r0,#23 / bne 0x08064F12`, rewritten as mnemonics in `elevator_hooks.s`.
  No branch in RoomReset targets 0x08064F06-0x08064F0B; r5 = gSamusData from 0x08064EA8 on every path that reaches
  the site (VERIFIED, disassembly of 0x08064AEC-0x08064F33).
* `src/fusion/symbols.txt` (appended): `fusion_roomreset_elev_doors` 0x08064F0C, `fusion_roomreset_epilogue`
  0x08064F12, `fusion_elev_samus` 0x03001244 (gSamusData, both bases), `fusion_elev_prev_y` 0x03001344
  (gPreviousYPosition).
* No new RAM. No change to `crossing.c` or `hooks.s`.
* Test-only define `AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL=1` switches the arrival off (used to show the check fails
  without it: VERIFIED, `tools/spikes/fusion-elevators/without_hook.py` reports "Samus is not riding when the room
  fades in").

## 5. Checks (question 5)

> Later the same hour: `fusion-f2f-handover` was changed by the integration task to judge each arrival by its
> kind (a walk-in, a morph-ball passage arrival, an elevator ride-in), and passes. What this section says about
> that check failing describes the state before that.

`tools/emu_checks/fusion_elevator.py`:

* **fusion-elevator** (about 18 s): one image, one emulator session. A links file written into the check's output
  folder chains all 12 ends: md-s1 -> s1 -> md-s2 -> s2 -> ... -> s6 -> md-s1. So every end is ridden out of once and
  arrived at once, every elevator in both directions, and the Sector 1 elevator in its vanilla pairing (md-s1 -> s1).
  Power-on into md-s1 is a fresh arrival; the 12 others resume from the live copy. Each leg: all-black until the
  fade-in, riding at the fade-in, stopped in pose 57, turn, walk and come back, ride, token names the next end,
  black last frame and hand-over frame. PASS.
* **fusion-elevator-mars**: the same on MARS's base. PASS (about 16 s).

Both were run with `python3 tools/test_emu.py --out build/fusion-elevators/test fusion-elevator fusion-elevator-mars`.
Also run, all PASS: fusion-crossing-data, fusion-arrive-tube, fusion-arrive-md, fusion-unlisted-doors,
fusion-cold-boot, fusion-lead-example, fusion-save-resume, fusion-save-linked, fusion-checkpoint,
fusion-checkpoint-mars, mars-arrival, mars-roundtrip, fusion-boot; 126 unit tests; `patchspec.py check`.

**One existing check now fails: fusion-f2f-handover.** It walks the tube into *every* Fusion arrival and expects a
walk-in arrival (standing at the door's exit, responding within 120 frames). The 14 elevator arrivals ride in by
design, so they fail exactly there (`y is 1599, expected 1407`, `pose is 23, expected 0`, no response in 120
frames); arrivals 1-22 pass (VERIFIED, `build/fusion-elevators/test-f2f/`). `tools/emu_checks/fusion_crossing.py`
is not mine. Its owner should skip the elevator arrivals there, which `fusion-elevator` covers. In
`fusion_f2f_handover`, at the top of the loop:
`if "-elev-" in a["name"]: continue`. With 36 arrivals that check also builds and runs 36 images; limiting it to the
first three plus one of each kind would keep `make test` short.

## 6. The Restricted Lab elevator (question 6)

Mechanically it works like the others (VERIFIED, `tools/spikes/fusion-elevators/lab.py`, event 0: arrive at MD/67
riding down, stop at y 1151, ride up out, arrive at S1/31 riding up, stop at y 575, ride down, arrive again). It is
not in any of `sElevatorDisabledEvents`' disabled sets (VERIFIED, ref/mf `src/data/connection_data.c`). What makes it
event-bound (INFERRED from ref/mf, not run):

* Main Deck room 67 is the Restricted Zone (`location_text.c`), whose spriteset changes at
  `EVENT_RESTRICTED_ZONE_WARNING` (`rooms_data.c`), and the zone's story (warning, laboratory explosion, 60 seconds to
  detachment, escape) runs through it. After the lab is jettisoned, what is reachable through room 67 changes.
* `sMonologueEvents` plays a monologue on this elevator at `EVENT_NAVIGATION_ROOM_AFTER_RESTRICTED_LABORATORY`
  (S1 side), and `SOUND_EVENT_RESTRICTED_LAB_ELEVATOR_ENDED` is tied to it.

So it needs: the lead's decision whether a crossing may land in the Restricted Zone at all (and at which story
states), a measured run at the zone's event counters (warning, explosion, detachment), and a rule in the generator
that keeps it unlinked outside the safe range. Until then: listed (ids stable), never linked.

## 7. Limits and open problems

* **Monologues during elevator rides are skipped on a linked end** (INFERRED, not run). Vanilla's area connection
  calls `EventCheckPlayCutsceneDuringTransition`, which plays an Adam monologue on certain elevators at certain events
  (`sMonologueEvents`, ref/mf `src/event.c`, `src/data/event_data.c`). The exit hook does not call it (by design,
  review R-d). Whether any story progress hangs on one of these monologues is unchecked; it matters for linking
  elevators in a story-order seed.
* The SA-X elevator scene (`EVENT_ENTERED_ELEVATOR_ROOM`, Main Deck room 34) and the power-outage effect on room 43
  are in rooms that are not among these 14 ends (INFERRED from ref/mf `src/room.c`; 43 is a Main Deck internal
  elevator room).
* Story gating: `sElevatorDisabledEvents` disables some sector elevators in event ranges (for example all six Main
  Deck - Sector elevators between `EVENT_POWER_OUTAGE` and `EVENT_PLASMA_BEAM_ABILITY_RECOVERED`; VERIFIED by reading
  ref/mf `src/data/connection_data.c`). A disabled platform cannot start a ride,
  so the exit is unreachable in that range, and an arrival still rides in (the arrival does not ask). Only event 0 was
  run.
* The arrivals' `event` and `security` are 0, like the other boundary ends.
* The ride-in is vanilla's length (about 4.5 s). Making it shorter (for example starting Samus nearer the platform)
  is a one-constant change in `elevator.c` if the lead wants it.
* The mixed form of AD-38 (Fusion elevator to an Aria horizontal buffer end) works in one spike run (VERIFIED,
  `tools/spikes/fusion-elevators/mixed.py`, `--units all`, links in a file under `build/`): ride down from md-s1,
  hand-over to `aria/dance-hall-03-23` (token 0x8001), all black until the Dance Hall room lit 26 frames later, Soma
  controllable in the linked room (0x08D14D70, the expected image room); walking right through its door handed over
  to `md-s1-elev-s1` (token 0x0018), and Samus rode down into Sector 1 and stopped on the platform. Not made a check.

## 8. Reproduce

```sh
python3 tools/test_emu.py --out build/fusion-elevators/test fusion-elevator fusion-elevator-mars
python3 tools/spikes/fusion-elevators/probe.py 23 24 DOWN md-s1           # one ride, state log (ids: crossings/fusion.json)
NOELEV=1 python3 tools/spikes/fusion-elevators/probe.py 23 24 DOWN today  # without the arrival hook: the loop
python3 tools/spikes/fusion-elevators/lab.py                              # Restricted Lab elevator
python3 tools/spikes/fusion-elevators/vanilla_ride.py                     # an unlinked end: Fusion's own load
python3 tools/spikes/fusion-elevators/without_hook.py                     # the check fails without the hook
python3 tools/spikes/fusion-elevators/mixed.py                            # Fusion elevator <-> Aria Dance Hall
```
