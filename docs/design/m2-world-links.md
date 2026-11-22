# M2: the world link table

What a link is for a seed, the rules a seed's links must keep, the demo generator, capacity, and the area graph.
Written in the one-hour push of 2026-11-11. Tools: `tools/world_links.py`, `tools/crossings.py`. Data:
`crossings/links-world.json`. Spike: `tools/spikes/world-links/world_cross.py`. Tests: `tools/tests/test_links.py`.

## 1. What a link is

- A **boundary end** is one side of one vanilla boundary link: a Fusion area-connection door (tube, elevator,
  one-block passage, the AQA-ARC side link) or one side (left or right door) of an Aria transition room. Fusion has
  34 ends, Aria 32 (architecture 7.1).
- Each end appears twice in the engine files: as an **exit** (the hero leaves through it) and as an **arrival** (the
  hero comes in through it). `world_links.py` joins the two records into one end by the door they name (Fusion area,
  room, door; Aria door-record address or arrival room plus facing), not by their names.
- A **link** is one-way: `{"exit": "<engine>/<exit>", "arrival": "<engine>/<arrival>"}`. The format is the one of
  `links.json`; a seed's file adds `"rules": "world"`, which switches on the world rules below.
- A **pair** is two coupled links: exit X to arrival Y and exit Y to arrival X. A seed is a set of pairs. An end in no
  pair keeps its vanilla door.
- Any end may pair with any other end, in either world: Fusion-Aria, Fusion-Fusion, Aria-Aria. Both engines hand
  over to themselves (VERIFIED: existing check `aria-loop-0323` passed in this session; spike run D below crossed
  Aria to Aria through a world link; run B' crossed Fusion to Fusion through a world link; the `fusion-f2f-handover` check is section 7).

## 2. The rules (`world_links.py check`, and `crossings.py check` on a file with `"rules": "world"`)

| Rule | What it refuses |
|---|---|
| W1 | a link to something that is not a boundary end (a test point such as `aria/dance-hall-03-20`), or to an excluded end |
| W2 | an exit linked twice; an arrival that is the target of two exits (**each end used at most once**). `crossings.py` checks this one itself, without ROM data |
| W3 | a one-way link: X to Y without Y to X |
| W4 | facing: the hero walks out of X in the direction he walks into Y (left with left). Elevator to elevator: down out pairs with down in. An elevator end pairs only with another elevator or, in the mixed form (AD-38), with an Aria transition end of either side; never with a Fusion horizontal end |
| W5 | an end linked to itself |
| W6 | (corrected 2026-11-11) an Aria exit record linked while an earlier record of the same door is also linked: `aria_exit_target` (src/aria/crossing.c) returns the first **linked** record of a door, so an unlinked earlier record does not hide a later link, but of two linked records only the first fires (VERIFIED by reading the loop). A later Aria record linked alone is accepted. For a Fusion end the rule stays "link only the first exit record of a door" (ASSUMED: Fusion's exit search was not re-read in this repair) |
| W8 | **Gone since round R2 (2026-11-22, `m14-crossings.md` 8): each side of a transition room is now one boundary with two ends, the room's door and the neighbour's door, linked together, so both sides may cross; the older demo generator below still keeps one end per room.** (new 2026-11-11) a transition room with **both** of its ends linked. Each transition room keeps at least one vanilla door: a link on one end replaces that side's neighbour with the other world, and the hero arriving there walks out of the room's other, vanilla door into the castle. With both ends linked the hero only ever passes through the one-screen room and never enters the castle. Counts every end the links touch, as exit or arrival, including Aria-to-Aria links |
| warning | an **orphan**: a linked Fusion end whose vanilla partner is not linked. The partner still leads into the linked end's room, one way |

Exclusions applied (architecture 7.2): the Restricted Lab elevator MD/67/154 and S1/31/65; the Forbidden Area
transition rooms `02-13` and `10-07`; and the six one-block passage ends (16 px tall, character-gated; `gen
--allow-passages` lets them in). Not modelled yet: `arrival_free` (AD-39), hatch lock state (AD-42), event-variant
doors (none is a boundary end, architecture 7.1), the depth tiers (AD-41).

`links.json` passes the world rules with one orphan warning (the PYR tube 3/38/d86 still leads into the Sector 1 tube
room). `links-demo.json` as it was then (today `links-statue-loop.json`; since stage 4 the demo's own links follow the
world rules, `m4-demo-world.md`) fails W1 (its castle shortcut uses two non-boundary doors), which is why both stay
`"rules": "basic"` (the default). VERIFIED by running `world_links.py check` on both.

## 3. The generator (`world_links.py gen --seed N`)

Deterministic from the seed (Python `random.Random(seed)`, shuffles only). Steps:
1. Drop excluded ends, ends missing an exit or an arrival record, and Fusion ends whose vanilla partner was dropped
   (so no orphan is made).
2. Fusion horizontal ends into the castle, facing-correct: Fusion walk-left ends with Aria right-side ends, Fusion
   walk-right ends with Aria left-side ends.
3. Fusion elevators into the castle (mixed form), from whichever Aria side has more ends left.
   Before steps 2-4, rule W8: each transition room offers only one of its two ends, the side the Fusion pools still
   need (rooms in seeded order); the other end stays vanilla and is listed "kept vanilla ... (W8)".
3. Fusion elevators into the castle (mixed form), both ends of a vanilla elevator together or neither (no orphan),
   while at least two castle ends are left.
4. What is left pairs inside its own game, facing-correct, never within one transition room or with its own vanilla
   partner. A Fusion end left over with its vanilla partner is listed "kept as a vanilla pair"; anything else without
   a partner is listed with the reason.

Result with today's data after W8 (VERIFIED, `gen --seed 1`, also seeds 2, 3, 7, 13 into `build/fix-world-links/`,
none with an orphan warning): **20 pairs, 40 links**. 14 transition rooms are usable (16 minus the two Forbidden Area
rooms), so **14 castle ends are linked, one per room**, and the other 14 doors of those rooms stay vanilla into the
castle. All **14 Fusion tube ends lead into the castle** (7 walk-left with right-side ends, 7 walk-right with
left-side ends). The **12 elevator ends** find no castle end left and pair **Fusion to Fusion** as 6 shuffled
elevator-elevator pairs (Main Deck down with a sector's up). Vanilla: 6 passages, the 2 Restricted Lab elevator ends,
the 4 Forbidden Area ends. No castle-to-castle pair is left. `crossings/links-world.json` is seed 1.

The earlier 27-pair world (before W8) linked both doors of every transition room: a hero arriving there could only
walk on into the other world, so no seed-1 crossing ever led into the castle itself (found by the independent
world-links test, `tools/spikes/test-world-links/`).

Known limit (LOW, not fixed): the generator is still greedy within each step; it does not search for a maximum
matching, so a seed can leave a pairable end unlinked when the pools are unbalanced.

## 4. Capacity (about 70 arrivals and 70 exits per engine)

| Limit | Value | Source |
|---|---|---|
| Arrival id | 15-bit local index, maximum 0x7FFD (0x7FFE is the continue marker, 0xFFFF none) | crossings.py `MAX_LOCAL`, layout.json `local_continue`; VERIFIED by reading |
| Token | 3 bytes, carries the full 16-bit id | src/kernel/token.s; VERIFIED by reading, and by ids 0x0011, 0x0017, 0x8005 crossing in the spike |
| Kernel count check | compares the local index with `AOF_ARRIVALS_<ENGINE>` loaded by `ldr =` (any 32-bit value) | src/kernel/handover.s; VERIFIED by reading |
| Table size | Fusion arrival 8 B, exit 6 B; Aria arrival 20 B, exit 8 B. 70+70 records: about 1 KiB (Fusion) and 2 KiB (Aria) in 64 KiB hook regions (units today 2.8 and 2.4 KiB) | `gen/crossings.json` and `combined.json` of the build below; VERIFIED |
| Fusion exit search | runs only when Samus touches a transition block and an area-connection door matched (mf `bg_clip.c`), then a linear scan of the exits: about 34 x 10 instructions | src/fusion/crossing.c `fusion_try_exit`; INFERRED, not timed |
| Aria exit search | once per door use, a linear scan by door address | src/aria/crossing.c `aria_exit_target`; INFERRED, not timed |

Nothing in the kernel or layout.json had to grow. A build with `crossings/links-world.json` (36 Fusion arrivals, 34
exits; 35 Aria arrivals, 35 exits, 54 links) succeeds in about 1 s (VERIFIED: `build_combined.py --links
crossings/links-world.json --out-dir build/world-links/img`).

## 5. Real crossings through the world table (VERIFIED, mGBA 0.10.5, `world_cross.py`)

Each run builds an image with `crossings/links-world.json` and a cold-boot arrival, holds a direction, waits for the
pending-arrival token to name the linked arrival, then compares the engine's own state with the arrival record.

| Run | Exit | Linked arrival | Token at frame | Engine state matches the record |
|---|---|---|---|---|
| A | `aria/dance-hall-03-23` (walk right) | `fusion/s4-s5-tube-s4` 0x0011 | 48 | area 4 room 23 at frame 68 |
| B | `fusion/s1-west-tube` (walk left) | `aria/bound-09-24-right` 0x8005 | 87 | room header, sector 6, room 0 at frame 107 |
| C | `aria/dance-hall-03-23-west` (walk left) | `fusion/md-s1-elev-md` 0x0017 (elevator, mixed form) | 202 | area 0 room 28 at frame 222; screenshot shows Samus in the Main Deck elevator room with the "Main Deck" banner |
| D | `aria/bound-00-34-left` (walk left) | `aria/bound-00-29-right` 0x800B (Aria to Aria) | 202 | room header, sector 0, room 21 at frame 222 |

| B' | `fusion/s1-west-tube` (walk left), with a two-link file `build/world-links/links-f2f.json` | `fusion/s1-s2-tube-s1` 0x000A (Fusion to Fusion) | 87 | area 1 room 48 at frame 97 |

No runner failure in any run. Not checked: that the hero can walk on from each arrival, the fade length, the save
state across these crossings, and every other link of the seed.

## 6. The area graph (`world_links.py graph [LINKS_FILE]`, also printed by `gen`)

Nodes are the 7 Fusion areas, the 11 castle sectors that have transition rooms, and (corrected 2026-11-11) one node
per transition room. A Fusion end gives an edge from its area to its vanilla far side or, when linked, to where the
linked arrival puts the hero. An Aria end gives an edge from its castle neighbour into the transition room (that door
always leads in) and an edge from the room out through the end: to the neighbour when the end is vanilla, to the
linked arrival when it is linked. Arriving through an Aria end puts the hero in the transition room, not behind its
other door, so a castle area is reached only through a door of the room that still leads to its neighbour. The
earlier graph sent an arrival straight to the area behind the other door even when that door was linked away, and so
reported every castle area reachable in a world where none was. Items, locks, hero and in-area connectivity are
ignored. For `links-world.json` seed 1 (after W8): 18 of 18 areas reachable from the Main Deck, none without a way
back (VERIFIED, `world_links.py gen --seed 1`). Unit test: with both doors of a room linked the castle areas behind
it are not reached.

## 7. Problems found

- **`fusion-f2f-handover` fails** with today's `crossings/fusion.json` (run in this session into
  `build/world-links/test/`): the check walks into every Fusion arrival and expects standing pose 0 and the y of a
  hatch arrival; the new tube and elevator arrivals (to-4 to to-36) report pose 13 (tube) or 23 (elevator) and other heights. The
  hand-overs themselves happen. The check's expectations need updating for tube and elevator arrivals (Fusion
  boundary tasks' file, not changed here).
- End metadata (direction, area, partner) comes from the world study's connector inventory
  (`build/world-interleave/*_connectors.json`, a spike output); `world_links.py` regenerates it from the ROMs into
  `build/world-links/connectors/` when missing. Promoting that reader into `tools/` is debt.
- An Aria end's vanilla neighbour door keeps leading into the transition room, so linking one side of a transition
  room leaves the neighbour sector on that side entering it one way. The graph models it; no rule refuses it.
- Section 5's runs B to D used the pre-W8 world (09-24, 00-34 and 00-29 links). They are history, not seed 1 today.
- world-tour (corrected 2026-11-11) now walks `fusion/s1-west-tube` -> `aria/dance-hall-03-23` (03-23 right door),
  on LEFT out of 03-23's vanilla left door into the castle room at image 0x08D147D0 (vanilla 0x085147D0, INFERRED to
  be 03-13 from 03-23's left neighbour; not read back), then RIGHT back into 03-23 and through its linked door to
  `fusion/s1-west-tube`; three round trips, 6 crossings, 3 castle rooms entered (VERIFIED, PASS into
  `build/fix-world-links/test/world-tour/`). Elevators are no longer on this walk (seed 1 pairs them station to
  station).

## 8. What other files should now say

- `architecture.md` 7.2: add rule W6 (for Aria the first linked record of a door wins) and W8 (one vanilla door per
  transition room), and that links files carry
  `"rules": "world"`; 7.5: the demo generator links 14 Fusion ends into the castle with today's data (the 14 tubes;
  the 12 elevator ends pair station to station, since W8 allows 14 castle ends).
- `Makefile`: a target `world-links` running `python3 tools/world_links.py gen` and `check` would help; a
  `make demo-world` image with `LINKS=crossings/links-world.json` builds today.
- `README.md` / `docs/README.md`: index this document.
