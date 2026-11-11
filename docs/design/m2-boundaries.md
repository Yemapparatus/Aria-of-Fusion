# M2: all 66 boundary ends, one page

Status 2026-11-11, end of the one-hour push. Owner: the boundary integration task. This page says what works at every
area boundary of both games as a crossing end, and what does not yet. The detail is in four documents:

| Document | Ends |
|----------|------|
| `m2-boundaries-aria.md` | Aria's 16 transition rooms: 32 ends (`bound-SS-RR-left/-right`) |
| `m2-boundaries-fusion.md` | Fusion's 7 sector tubes (14 ends) and 3 one-block passages (6 ends) |
| `m2-boundaries-elevators.md` | Fusion's 7 elevators: 14 ends (`md-SX-elev-md/-SX`) |
| `m2-world-links.md` | The link table between ends, its rules (W1-W6, now W7 below), the generated `crossings/links-world.json` |

An end is one side of one vanilla boundary. Each is an arrival and an exit in `crossings/aria.json` or
`crossings/fusion.json`. Today's staging rule applies: the castle is Soma's and the station is Samus's, so the hero
changes at a crossing (lead directives; the design is "either hero in either world", not built yet).

## 0. Read this first: what changed after this page was written (same hour)

Adversarial testers then went over the boundary work, and two repairs followed. Where the sections below disagree
with this one, this one is right. Everything is emulator-only.

- **The bridged world was not a world.** The first generator linked both doors of every castle transition room, so
  the hero only ever passed through one-screen rooms and never entered the castle, while the tool's graph reported
  every castle area reachable (found by the `world-links` tester). Repaired: new rule **W8**, each transition room
  keeps at least one door to its vanilla neighbour; the graph gives every transition room its own node. Seed 1 is
  regenerated: 20 pairs. All 14 tube ends lead into the castle (one end of each of the 14 usable transition rooms);
  the 12 main elevator ends pair with each other, shuffled, station to station. `m2-world-links.md` has the detail.
- **`world-tour` changed with it** (section 2 below describes the old one). It now makes three round trips over
  Sector 1's west tube and transition room 03-23, six crossings, and after each arrival Soma walks out of the room's
  vanilla door into a real castle room and back. It no longer covers an elevator crossing; `fusion-elevator` and
  `fusion-elevator-mars` do.
- **Aria arrivals wrote the wrong "current room".** All 32 boundary records stored the neighbouring room; a vanilla
  walk into a transition room stores the transition room itself (found by the `aria-bounds` tester, re-measured for
  six ends by the repair). Repaired in `crossings/aria.json`, and `aria-bounds` now compares with the ROM, not with
  the record. The older record `dance-hall-03-23` still carries the old value; its checks rely on it.
- **Open, found by the testers and not repaired:**
  - A passage arrival puts Samus in ball form without the Morph Ball item. Once she stands up she cannot get back
    in, and two such arrivals are dead ends at security level 0 (`md-s6-passage-s6`, and the pit at
    `md-s2-passage-s2` unless she stays a ball). A design question, not a bug in the hook.
  - A link whose direction does not match (walk left out, arrive at a left edge) lets a held key carry the hero
    back out at once, crossing forever. The world rules refuse such a link; a hand-written links file without
    `"rules": "world"` is not checked for it.
  - A top-of-shaft elevator arrival starts Samus at y 0xFFFF for one frame (the door's exit minus three blocks wraps);
    rides and stops are right. Low.
  - In seed 1 every castle link is a tube, and Fusion's tube rooms are late-game places on the station side
    (`port-mars-bounds.md`, `m2-boundary-facts.md`). Which ends a seed should prefer is a matter for the generator
    and the lead.
- The full suite after both repairs, from a clean build on a quiet machine: 160 unit tests and 63 emulator checks,
  all passing.

## 1. What a hero arriving at each end can do

| Ends | Count | Arrival | Then the hero can | Leave by | Evidence |
|------|-------|---------|-------------------|----------|----------|
| Aria transition rooms (09-24, 06-34, 04-15, 00-29, 03-23, 00-34, 00-07, 00-30, 00-32, 00-27, 00-04, 00-28, 01-13, 07-38) | 28 | Soma walks in at the door edge (x 4 or 236, y 111), facing into the room | walk on, through the opposite (ordinary) door into the vanilla neighbour | walking back out through the same door | `aria-bounds`, `aria-bounds-exits`: PASS (VERIFIED, this push) |
| Aria Forbidden Area rooms 02-13, 10-07 | 4 | same | same | same | work in `aria-bounds` and `aria-bounds-exits` (VERIFIED); excluded from the world (architecture 7.2) |
| Fusion sector tubes (S1-S2, S1-S3 west, S2-S4, S3-S5, S4-S5, S4-S6, S5-S6) | 14 | Samus stands at the tube door's arrival point, facing into the room | walk, jump, play the room | walking back into the tube | `fusion-bounds`, `fusion-bounds-mars`, `fusion-f2f-handover`: PASS |
| Fusion one-block passages (MD-S2, MD-S2 b, MD-S6) | 6 | Samus arrives as a **morph ball** (the passage is 16 px high) | roll on (moving the ball is what the checks test; whether she can leave without Morph Ball in her items was not tested here) | rolling back into the passage | `fusion-bounds`, `fusion-f2f-handover`: PASS |
| Fusion elevators MD-S1 ... MD-S6 | 12 | Samus **rides in** (pose 23) from beyond the door and stops on the platform facing the screen | turn, walk off the platform (Main Deck) or along it (sectors), ride again | UP or DOWN on the platform | `fusion-elevator`, `fusion-elevator-mars`, `fusion-f2f-handover`: PASS |
| Fusion Restricted Lab elevator (MD r67 / S1 r31) | 2 | ride-in, as above | as above | as above | mechanically works (`tools/spikes/fusion-elevators/lab.py`, `fusion-f2f-handover` arrivals 35 and 36, VERIFIED); excluded from the world |

Total 28 + 4 + 14 + 6 + 12 + 2 = **66**.

## 2. The whole world walked: `world-tour` (new)

`tools/emu_checks/world_tour.py`. Image: both units, the kernel's screen, `crossings/links-world.json`. One tracer
session from a blank chip: the screen, New on FILE 1, then six real crossings, every frame judged (no title or
file-select screen of either game):

| # | From | To | Kind | Black frames | Hero, room, progress |
|---|------|----|------|-------------:|----------------------|
| c1 | `fusion/s1-west-tube` (LEFT) | `aria/bound-09-24-right` | tube into the castle | 30 | Soma, 09-24; Soma's values set |
| c2 | `aria/bound-09-24-left` (LEFT across the room) | `fusion/md-s2-elev-s2` | castle boundary into an elevator, ride-in | 16 | Samus, 2/29 door 0, rode in; Samus's values found |
| c3 | `fusion/md-s2-elev-s2` (ride UP) | `aria/bound-09-24-left` | elevator into the castle | 29 | Soma, 09-24; Soma's values found |
| c4 | `aria/bound-09-24-right` (RIGHT) | `fusion/s1-west-tube` | castle boundary into a tube | 16 | Samus, 1/49 door 107; values found |
| c5 | `fusion/s1-west-tube` | `aria/bound-09-24-right` | tube into the castle | 29 | Soma; values found |
| c6 | `aria/bound-09-24-left` | `fusion/md-s2-elev-s2` | into an elevator | 16 | Samus, rode in; values found |

Each crossing asserts: the kernel token names the linked arrival; every frame from the first black one to the
arrival's first lit frame is black, within the 60-frame budget; the first lit frame is the right engine in play; the
room (Aria room pointer / Fusion area, room, door); the hero (Soma in the castle, Samus in the station); control.
Progress: values poked into Samus (energy, missiles, power bombs, beams, a map word) and Soma (exp, gold, an item) on
the first visit to each side are read back unchanged on every later visit. Result: **PASS** (VERIFIED, mGBA 0.10.5 HLE
BIOS, `build/bounds-integrate/test/world-tour/summary.json`; I looked at the c2 and c3 screenshots: Samus standing on
the Sector 2 elevator platform, Soma at the left edge of the 09-24 corridor).

Not on the tour: a one-block passage (the generator leaves passages unlinked unless `--allow-passages`), a
station-to-station link (the generator pairs every Fusion end with an Aria end, so `links-world.json` has none), and the
castle-to-castle link `00-34-left <-> 00-29-right` (it exists, but the tour has no route between those rooms; the
link itself is the same mechanism as every Aria-to-Aria hop in `aria-bounds-exits`, which passes).

## 3. Fixes made while joining the four pieces

- `fusion-f2f-handover` (`tools/emu_checks/fusion_crossing.py`) expected every arrival to be a standing walk-in, so it
  failed at the 6 passage ends (morph ball, already accepted by the time I started) and all 14 elevator ends.
  `expected_arrival` now classifies the arrival door from the ROM (`arrival_kind`): an AREA_CONNECTION trigger one
  block high and three wide is an **elevator** (the shape `src/fusion/elevator.c` uses), a 1x1 trigger is a
  **passage**, anything else a **walk-in**. An elevator arrival is judged by `fusion_elevator._arrive` (black until the
  fade-in, riding in pose 23 at the fade-in, stopped facing the screen), plus area, room, door, event and security,
  and holding RIGHT must then move her. A walk-in or passage still has to match pose 0 or 13 exactly, so a wrong kind
  still fails. Result: PASS, 16 walk-ins, 6 passages, 14 elevators (VERIFIED, `build/bounds-integrate/test/`).
- Nothing else in `src/fusion`, `src/aria` or `crossings/` needed changing for the four pieces to work together (see
  section 5 for the full run).

## 4. MARS's shuffle and the exit hook: rule W7

`port-mars-bounds.md` section 5 found that MARS's per-seed patcher rewrites a shuffled door's type: AREA_CONNECTION
(1) when the pair crosses areas, NO_HATCH (2) when it stays inside one area. Our exit hook `fusion_try_exit`
(`src/fusion/crossing.c`) is called at the entry of `ConnectionCheckAreaConnection` and itself only matches
AREA_CONNECTION doors (VERIFIED, read). A NO_HATCH door goes through Fusion's ordinary door transition and never
reaches that function (INFERRED from mf `src/connection.c`; not run). So on such a seed a listed exit silently becomes
an ordinary door to MARS's destination: no crossing, no error.

**What a seed must guarantee (W7):** every Fusion end named as an exit in the links stays an AREA_CONNECTION door in
the Fusion base the image is built from. In practice: MARS's elevator and tube shuffle must leave linked ends alone
(our links own where they go) or only pair them across areas.

**Fix made (small, safe, build-side only):** `python3 tools/world_links.py check [LINKS] --fusion-rom ROM` now also
checks W7 against a given Fusion ROM. On vanilla Fusion `links-world.json` passes; on the shuffled MARS seed
`build/mars-bounds/mars-shuffle.gba` it reports exactly one error, `fusion/md-s6-elev-md` (MD door 72, type 0x52)
(VERIFIED, both run). No run-time change: widening the hook to NO_HATCH doors would need a second hook in the
ordinary door path, which is not small. The build (`tools/build_combined.py`, not owned here) does not yet call W7;
it should when a MARS base is built with world links.

## 5. Full regression run

`python3 tools/test_emu.py --out build/bounds-integrate/all --jobs 10` (every emulator check) and the unit tests.
Result: **all 63 emulator checks PASS**, including `aria-bounds`, `aria-bounds-exits`, `fusion-bounds`,
`fusion-bounds-mars`, `fusion-elevator`, `fusion-elevator-mars`, `fusion-f2f-handover` and `world-tour` (VERIFIED,
`build/bounds-integrate/all/*/summary.json`, 14:21). A first attempt minutes earlier failed every check at build time
because other agents' freshly copied test units still carried duplicate names or were half-written; it passed on
retry with no change of mine. Unit tests: 126 run, 125 pass; the one failure is
`test_lock_is_exclusive_across_processes_and_counted_within_one`, which fails only while other agents' sessions hold
emulator slots; it was not chased.

## 6. Not done

- **Restricted Lab elevator**: works mechanically, excluded from the world until the lead decides whether a crossing
  may land in the Restricted Zone and at which story stage (`m2-boundaries-elevators.md` section 6).
- **Forbidden Area ends** (02-13, 10-07): work, excluded at first (architecture 7.2).
- **Music on arrival**: an arrival plays the arrival room's own music as the engine starts it; nothing has been done
  to carry or choose music across a crossing (separate work: `port-cross-sound.md`).
- **Banners**: no area-name banner or sector number is shown or corrected at a crossing; MARS's redrawn sector
  numbers in tube and elevator rooms will be wrong for linked ends.
- **Either hero at any end**: every arrival above is the staging rule's hero. Samus in a castle transition room and
  Soma at a tube, passage or elevator are the port work (`port-terrain-fit.md`: Soma does not fit a 16-px passage).
- **W7 in the build**, and passages and station-to-station links in a generated world (none to tour today).
