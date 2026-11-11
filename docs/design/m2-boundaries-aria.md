# M2: every Aria area boundary is a crossing end

Status 2026-11-11 (one-hour push). Owner: the Aria boundary task. Builds on `m1-aria-track.md` (how an arrival record
places Soma, how an exit is listed).

## 1. Result in one paragraph

All 32 ends of Aria's 16 transition rooms are now in `crossings/aria.json` as an arrival and an exit each, named
`bound-SS-RR-left` and `bound-SS-RR-right`, appended after the three existing records (no id moved: the new arrivals
are local 4-35, ids 0x8004-0x8023; the new exits are local 4-35). `tools/aria_bounds.py` derives every record from the
ROM. Two new emulator checks visit all 32 ends in one session each and PASS: `aria-bounds` (arrive, then walk out
through the ordinary opposite door) and `aria-bounds-exits` (walk through each exit, which hands over to its linked
arrival). Every end works. One fix in `src/aria/crossing.c` was needed. VERIFIED (emulator runs below).

## 2. What an end is

A transition room is one screen with door 0 on its left edge and door 1 on its right edge (VERIFIED for all 16 by
`tools/aria_bounds.py`, which refuses any other shape). One end is one side of one room:

- **arrival `bound-R-left`**: Soma enters R at its left door edge (x 4, y 111), facing right, camera as the left
  neighbour's door record into R gives it (0,0 for all 16, so 0,48 on screen after the engine's +48), current
  sector/room bytes = R's own sector and room (what a vanilla door entry leaves; see below).
- **exit `bound-R-left`**: Soma leaves R through door 0.
- `-right` mirrors it (x 236, facing left, door 1).

So linking `X -> aria/bound-R-left` and `aria/bound-R-left -> Y` puts the other world on the left of R. Each record's
comment names the two areas the room joins.

## 3. The ends (all VERIFIED working in both checks)

| Room | Left neighbour | Right neighbour | Areas joined |
|---|---|---|---|
| 09-24 | 09-18 | 06-00 | Top Floor / Clock Tower |
| 06-34 | 06-11 | 05-10 | Clock Tower / Floating Garden |
| 04-15 | 04-19 | 09-10 | Inner Quarters / Top Floor |
| 00-29 | 09-10 | 00-21 | Top Floor / Castle Corridor |
| 03-23 | 03-13 | 04-03 | Dance Hall / Inner Quarters |
| 00-34 | 00-33 | 04-16 | Castle Corridor / Inner Quarters |
| 00-07 | 03-14 | 00-08 | Dance Hall / Castle Corridor |
| 00-30 | 00-23 | 06-33 | Castle Corridor / Clock Tower |
| 00-32 | 00-26 | 01-04 | Castle Corridor / Chapel |
| 00-27 | 00-19 | 05-01 | Castle Corridor / Floating Garden |
| 00-04 | 07-00 | 00-05 | Underground Reservoir / Castle Corridor |
| 00-28 | 00-16 | 07-17 | Castle Corridor / Underground Reservoir |
| 01-13 | 01-00 | 02-06 | Chapel / Study |
| 02-13 | 10-01 | 02-14 | Forbidden Area / Study |
| 10-07 | 07-27 | 10-00 | Underground Reservoir / Forbidden Area |
| 07-38 | 08-20 | 07-04 | The Arena / Underground Reservoir |

Per end, measured (VERIFIED, `build/aria-bounds/test/aria-bounds*/summary.json`):

- Hand-over to first lit frame 25 frames, to control 34, for every one of the 32 ends, both through the probe's
  hand-over and through a real exit (cold boot into the first end: 26/35 after the power-on white).
- Every frame from the hand-over to the fade-in entirely black; the first lit frame is in game mode 4.
- At control: the right room, screen (4,111) or (236,111), camera (0,48), the right facing, current sector/room
  bytes equal to the transition room's own sector/room (the check compares them with the ROM's room key, not only
  with the record, so a wrong record fails: VERIFIED by a run with `bound-02-13-left` set to (2,14),
  `build/fix-aria-room-bytes/mut/aria-bounds/summary.json`, which failed on that end only).
- Exit: the hand-over comes 2 frames after the door trigger (menu state 3), the frames between are black, and the
  token names the linked arrival.
- Walking out the opposite (unlinked) door: an ordinary door into the vanilla neighbour, no hand-over, for all 32.

Things that looked odd, or might:

- **No vertical offsets.** All 16 rooms stand Soma at y 111 (VERIFIED, read at control). All entry cameras are (0,0).
- **Forbidden Area** (02-13 left side into 10-01, 10-07 right side into 10-00): both arrive and walk out normally,
  into the vanilla Forbidden Area rooms (VERIFIED). Nothing was checked inside those rooms (the check stops 2 frames
  after the door); whether a fresh Soma may be there is a logic question for the randomizer, not a crossing problem.
- **Enemies at the door.** Transition rooms have none (`aria_connectors.json`, 0 enemies each). The check does not
  stay in the neighbour rooms, so enemies there were not exercised. ASSUMED harmless: the arrival is in the
  transition room, never in the neighbour.
- **Current sector/room bytes (corrected 2026-11-11).** The first records wrote the neighbour's numbers (4,3 for
  03-23 right); that was wrong. A vanilla door entry into a transition room leaves the room's own numbers (3,23 for
  03-23 from either side), set at the door fade and kept for the whole stay (VERIFIED for six ends, 09-24 left,
  03-23 right, 00-34 left and right, 00-04 left, 07-38 right: per-frame emulator timelines,
  `build/fix-aria-room-bytes/measure1.log`; an independent tester's probe agrees for all 32,
  `build/test-aria-bounds/probe/`). `tools/aria_bounds.py` now derives them from the room key and the 32 records
  were rewritten in place (`aria_bounds.py update`). The older record `dance-hall-03-23` still carries (4,3): wrong
  by the same measure, left unchanged for now because other checks and the save design rely on it.
- **Music**: as m1-aria-track section 3, a transition room starts no song; silent until the next room. Not changed.
- The first prototype's records `dance-hall-03-23` (arrival and exit) and `dance-hall-03-23-west` (exit) are the same
  ends as `bound-03-23-right` and `bound-03-23-left`. They stay (ids are positional, and links.json and
  links-demo.json use them). New links should use the `bound-*` names.

## 4. The fix in src/aria

`aria_exit_target` (`src/aria/crossing.c`) returned the first exit record whose door matched, linked or not. With two
records on one door (`dance-hall-03-23` and `bound-03-23-right`), linking the second did nothing: the first,
unlinked, said "no crossing". Now the first **linked** record wins. VERIFIED by mutation: with the old loop,
`aria-bounds-exits` fails at exactly `bound-03-23-right` (hop 10); with the fix it passes. If two records on one door
are both linked, the earlier one wins silently; `tools/crossings.py check` could refuse that (not my file).

## 5. Checks (`tools/emu_checks/aria_bounds.py`, run by `make test`, about 7 s each)

| Check | Image | What it asserts |
|---|---|---|
| `aria-bounds` | `--units aria --test-hooks front-probe`, a links file with no links, cold boot into the first end | for each end: the probe's hand-over (mailbox command 5), the asserts of section 3, then holding the facing direction walks Soma through the opposite door into the vanilla neighbour with no hand-over |
| `aria-bounds-exits` | `--units aria`, a generated chain of links (exit R-right -> arrival R-right, exit R-left -> arrival next-R-left), cold boot into the first end | 33 hops: every exit hands over to its linked arrival, token right, black from trigger to fade-in, arrival asserts |

The links files are written into the check's output folder, not into `crossings/`. Both checks use the tracer
(`tools/sram_trace.py`). Keys are released at the door trigger (holding them through the arrival walked Soma out
again: found and fixed while writing the check).

Also run, all PASS after the change (into `build/aria-bounds/test`): aria-checkpoint, aria-checkpoint-linked,
aria-arrive-0323/0000, aria-loop-0323/0000, aria-exit-fusion, aria-unlisted-door, aria-vanilla-path, aria-route,
aria-save-resume, aria-save-linked, aria-boot, crossing-roundtrip-aria, crossing-progress, adventure. The full
`make test` was not run (shared tree, sixteen agents). `make test-unit`: 125 of 126 pass; the failure is the
emulator-lock test, which saw the lock held by another agent's emulator session.

## 6. Tool

```sh
python3 tools/aria_bounds.py list      # the 32 ends, door records, neighbours, entry cameras
python3 tools/aria_bounds.py records   # the records as JSON
python3 tools/aria_bounds.py append    # append missing bound-* records to crossings/aria.json (text insert, append only)
python3 tools/test_emu.py --out build/aria-bounds/test aria-bounds aria-bounds-exits
```

The transition list is the zero-terminated pointer list at the literal 0x080017DC. `MEASURED` in the tool holds
per-end overrides for values the ROM cannot give; it is empty because every guess was confirmed.

## 7. What other documents should now say (not this task's files)

- `architecture.md` 7.1: Aria's 32 boundary ends exist as `aria/bound-SS-RR-{left,right}` and are tested.
- `crossings/links.json` / the randomizer: link the `bound-*` names; the old `dance-hall-03-23*` names are aliases.
- `tools/crossings.py check`: consider refusing two linked exits on one door record.
