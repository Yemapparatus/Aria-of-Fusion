# M14: the crossings of the combined randomizer (lane X, round R1, 2026-11-21)

The lead (`00-lead-directives.md`, 2026-11-21, question 6): crossing links at Fusion's elevators and sector tubes and
Aria's area transition hallways; options so the player chooses how random they are; the default every Aria
transition, all the numbered tubes that separate sectors and the six main sector elevators. This page is the
inventory of those ends, what was proven for both heroes, the link options (`tools/world_links.py`) and what is left.
Plan: `m14-randomizer.md` (package X). Everything ran in mGBA 0.10.5 with its HLE BIOS; nothing on hardware. Claims
are tagged VERIFIED (how), INFERRED or ASSUMED.

## 1. Inventory: the default set against `crossings/*.json`

| Group (`world_links.py`) | What | Ends | In the default | Records |
|---|---|---|---|---|
| `transition` | Aria's transition rooms outside the Forbidden Area (00-04, 00-07, 00-27, 00-28, 00-29, 00-30, 00-32, 00-34, 01-13, 03-23, 04-15, 06-34, 07-38, 09-24) | 28 | yes | all present (`bound-SS-RR-left/-right`) |
| `forbidden` | Aria's Forbidden Area rooms 02-13 and 10-07 | 4 | yes (**Reading**, question 1) | present |
| `tube` | Fusion's numbered tubes: S1-S2, S1-S3, S2-S4, S3-S5, S4-S6, S5-S6 | 12 | yes | present (`s1-west-tube` is the S1 end of S1-S3) |
| `elevator` | the six main elevators, Main Deck - Sector 1 to 6 | 12 | yes | present (`md-sN-elev-md/-sN`) |
| `side-link` | the AQA-ARC side link, S4 room 23 - S5 room 50 (`s4-s5-tube-*`) | 2 | no | present |
| `passage` | the three one-block passages MD-S2, MD-S2 b, MD-S6 | 6 | no | present |
| `lab-elevator` | the Restricted Lab elevator | 2 | no | present |

So the default is **56 of the 66 ends**, and **none is missing a record** (VERIFIED: `world_links.py ends`, every
default end has an exit and an arrival). Facts behind the table:

- **Every Aria transition is an end.** Aria has 32 inter-sector door records, 16 leaving a transition room and 16
  entering one (VERIFIED: the connector inventory, `aria_connectors.json` `inter_sector_records`); the Chaotic Realm
  has no door link. No sector change happens anywhere but through the 16 rooms of the transition list.
- **"Numbered tubes" are the six tubes whose two rooms are 19x14 tube rooms** (VERIFIED: room sizes in the
  inventory; the classification is in `boundary_table`). The seventh horizontal area connection joins two large rooms
  (4/23 is 64x24 blocks, 5/50 49x24) and has no tube: group `side-link`, outside the default. The same six tubes are
  the ones MARS's sector-shortcut shuffle draws sector numbers into (VERIFIED by reading `mars-patcher-py`
  `mf/connections.py`; nothing copied).
- **One end per transition room in a seed (rule W8).** Each room has two ends but a seed links at most one, so the
  default links one end of each of the 16 rooms (section 5 says what that costs).
- The older records `dance-hall-03-23` (arrival and exit) and `dance-hall-03-23-west` (exit) are the same doors as
  `bound-03-23-right` / `-left`; the old arrival still writes the neighbour's current-room bytes (4,3), not 03-23's
  own (`m2-boundaries-aria.md` 3). **Seeds now name the `bound-*` records** (`World.pref`); the older demo generator
  (`gen --seed`, `links-world.json`) still takes the first record and is left as it was (world-tour uses it).

## 2. Every default end walked both ways by both heroes

New module `tools/emu_checks/x_crossings.py`. Each check builds an image with both hook units and the hero units (no
test unit) and a cold-boot arrival into the first end of a **tour**: a TEST links file (in the check's own
folder) in which every end's exit leads to the next end's arrival through a real kernel hand-over. Every link of a tour
obeys facing (W4) and one end per room (W8), so each arrival is one a seed makes. One tracer session per hero and
tour, under 60 s. At every end the check judges:

- **the crossing:** from the leaving engine's first black frame to the arrival's first lit frame every frame is black,
  the kernel token names the next end, the first lit frame is the right engine in play, at most 60 black frames;
- **the arrival:** the session's hero (Aria: slot 0 runs the Samus unit's update for her and not for him; Fusion: the
  Soma unit's switch set for him, clear for her) in the end's room, Aria at the door edge (x 4 or 236, y 111), camera
  and current sector/room bytes as a vanilla entry leaves them **(the ROM's room key)**, facing into the room; a tube
  end at the position Fusion's own door load gives **(the ROM's door table)**, standing; an elevator end riding in
  (pose 23) at the fade-in and stopped facing the screen (pose 57);
- **the walk:** Aria: across the transition room, through its other, vanilla door **into the castle** (the
  neighbour room of the ROM, no hand-over), back through that door and its wooden door into the transition room;
  tube: along the 32 px corridor at least two blocks (to the hatch) and back; elevator: turn, walk along or off the
  platform, back onto it;
- **the exit:** out through the end itself (UP or DOWN on a platform) starts the crossing to the next end.

| Check | Ends | Sessions | Result (vanilla) |
|---|---|---|---|
| `x-aria-samus`, `x-aria-soma` | all 32 Aria ends, Aria to Aria, two tours (each links one end of every room; the second tour the other ends) | 2 | PASS, 17 of 17 arrivals each tour |
| `x-tubes-samus`, `x-tubes-soma` | the 12 numbered tube ends, each followed by a castle end (14 rooms), so every hop changes engine | 1 | PASS, 27 of 27 |
| `x-elevators-samus`, `x-elevators-soma` | the 12 main elevator ends, each followed by a castle end (12 rooms, the mixed form) | 1 | PASS, 25 of 25 |
| `x-tubes-*-mars-demo`, `x-elevators-*-mars-demo` | the same on the seeded MARS base | 1 | PASS |

VERIFIED (`python3 tools/test_emu.py` into `build/x-dev*`, and the full suite, section 4). Measured: a crossing into
Aria is 27-28 black frames from Aria and 30-31 from Fusion; into a tube room 18-21; into an elevator room 18-22. The
tube and elevator tours together arrive at 26 different castle ends cross-engine, besides all 32 in `x-aria`.

**SP-24 (an elevator arrival after an engine hand-over) is proven** for all 12 main elevator ends, both heroes, on
vanilla and the MARS demo base: each comes straight after a hand-over from Aria (`x-elevators-*`); before, only
Fusion-to-Fusion hand-overs (`fusion-elevator`) and the demo's one end `md-s1-elev-s1` (`heroes`) were covered.
Nothing needed repairing. Not proven: story states other than a new game's (section 6).

Mutations (`X_MUTATE`, each into its own `--out`), every one run and failing as it must (VERIFIED):

| Mutation | Run on | Fails at |
|---|---|---|
| `aria-cur`: every Aria arrival record of the tour writes the next room number as current room (the old 03-23 fault) | `x-aria-samus`, `x-aria-soma` | the first end of each tour: `cur_as_vanilla_entry` |
| `tube-door`: every tube arrival record names another door of its room | `x-tubes-soma`, `x-tubes-samus-mars-demo` | the first end: `door` and `x` against the ROM's door table |
| `elev-noride`: `AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL` (no ride-in) | `x-elevators-samus`, `x-elevators-soma` | the first end: "not riding when the room fades in", "the ride never stopped" |
| `options-facing`: the generator gives a walk-left Fusion end the castle end walked into rightwards | `x-options` | 80 tables (every `default` and `all` seed) refused by W4 |

## 3. The link options

`tools/world_links.py` reads a seed's crossing settings and writes its link table. Lane G imports it (the shared
note `lane-X-R1.md` has the API). Settings, version 1:

```json
{"crossings": {"version": 1, "preset": "default", "groups": ["tube", "elevator", "transition", "forbidden"],
               "pairing": "cross-first", "keep_vanilla": [], "seed": 1}}
```

`preset` fills what is left out; `groups` and `pairing` override it; `keep_vanilla` names ends never linked.

| Preset | Groups | Pairing | Pairs with today's data |
|---|---|---|---|
| `vanilla` (none) | none | - | 0: every door is its game's own |
| `sectors` (the middle option) | elevator, transition, forbidden | `cross-only` | 12: each main elevator end leads into a castle transition; the tubes and the rest of each game stay vanilla |
| `default` (the lead's) | tube, elevator, transition, forbidden | `cross-first` | 19 or 20: as many station-castle pairs as the castle's 16 rooms give, the rest inside Fusion |
| `all` (every end) | every group | `any` | 22 to 25 |

Pairings: `cross-only` (every link joins station and castle; what cannot cross stays vanilla in whole boundaries),
`cross-first`, `any` (any legal pair, inside a game or across, at random).

How a table is made (`gen_options`): the pool from the groups; a Fusion end whose vanilla partner is not in the pool
stays vanilla with it (no orphan); per attempt, each transition room is given the one end it may link so that **every
castle area keeps at least one way in** (`_orient`: linking a room on area A's side takes A's way in through that room;
the Arena has a single room); a random matching under facing (W4), elevators in the mixed form, never two ends of one
Fusion area together, never an end with its own vanilla partner; then the table must be **strongly connected** over
the areas of both games from both starts (Samus's ship on the Main Deck, Soma's start in the Castle Corridor),
ignoring items, or the next attempt is drawn. Deterministic from (settings, seed). The document is the
`links-world.json` format plus `crossings` (the resolved settings: `check` and every build then apply the seed's
groups, so the passages of `all` pass W1), `pairs`, `unlinked` with reasons, `connected` and `one_way_neighbours`.

Checks: `x-options` (no emulator) generates seeds 1-40 of every preset from today's data: each passes the world rules
with its groups, has no orphan, passes W7 on vanilla and the MARS demo base, is strongly connected, resolves in
`crossings.py`; each preset's seed 1 makes the build's tables; the `all` seed builds an image. PASS, at most 4 attempts
a seed (VERIFIED). Unit tests `tools/tests/test_crossing_options.py` (18, synthetic ends, no ROM). Unit-test
mutations, each run in memory and failing (VERIFIED): a Fusion pair inside one area allowed (fails
`test_no_fusion_loop_inside_one_area`), `check` ignoring the groups, the pool keeping a partner-less Fusion end (an
orphan), `keep_vanilla` dropped, `cross-only` treated as `cross-first`.

## 4. Files

- `tools/world_links.py`: `group` per end; `resolve_settings`, `gen_options`, `end_catalog`, `strongly_connected`,
  `one_way_neighbours`, `World.pref`; `check(..., groups)`; `exit_door_types` takes ROM bytes too; CLI `options`, `gen
  --preset|--settings --out`, `ends --json`. The older `gen --seed` is unchanged.
- `tools/crossings.py`: `check_world` applies a links file's own crossing settings.
- `tools/emu_checks/x_crossings.py`, `tools/tests/test_crossing_options.py`.
- No room edit, no patch site, no RAM, no change to `src/`, no record of `crossings/*.json` changed.
- Lane S appends an Aria arrival with a new field `"commit": true` (a second castle start, not a link end). VERIFIED in
  memory on this branch: `world_links.py` lists it as "not a boundary end", and the end catalogue and every preset's
  tables (seeds 1-5) are unchanged. The `x-*` checks find arrivals by name and read field offsets from the build's
  generated layout, so a renumbered tail or a new field does not affect them (INFERRED).

The full suite on this branch (`make test JOBS=6`, last run after the final change to `tools/`): 289 unit tests OK,
381 emulator checks PASS (the 370 of m1 53cb484 and the 11 `x-*`), none skipped (VERIFIED, `build/test-x2/`).

## 5. Open: one-way castle neighbours (rule W8)

A transition room T between areas A (left) and B (right) is one screen with two doors. When a seed links T's left
end to X, A's own door still leads into T, but T's left door now leads to X: walking from A into T and turning
straight back puts the hero in X, and nothing leads from T back into A. **Every linked Aria end leaves its neighbour
on that side a one-way entry** (16 in a default seed; `one_way_neighbours` lists them for lane G's logic). The
generator keeps every castle area enterable and the whole world strongly connected, so a seed is never cut in two;
but walking back through the door one came in by does not return there, which is what the lead's "one integrated
world" asks of an ordinary exit (INFERRED).

**A fix, data only (proposed, not built):** give each transition room a second kind of end at the neighbour's door.
The crossing for A's side is then A's own door into T (an exit record of that door, as the statue loop already uses
ordinary doors as exits) and an arrival in A's room at that door; T stays with B and its A-side door is the existing
`bound-T-left` end. Linking (A's door) with X and (T's left door) with Y gives A <-> X and B <-> Y, both two-way, with
no one-way neighbour and no W8 limit: both sides of all 16 transitions could cross. Cost (ASSUMED): 32 exit and 32
arrival records appended to `crossings/aria.json` (positions measured per neighbour room, which hold wooden doors),
`aria_bounds.py` to derive them, the generator's pairing, and a check like `x-aria` walked by both heroes; about 1 aw.
Question 2 below.

## 6. Not done, limits

- **Story states.** Only a new game's state was run (event 0; MARS's fresh state). Vanilla disables the six main
  elevators between the power outage and the Plasma Beam (`sElevatorDisabledEvents`, `m2-boundaries-elevators.md` 7):
  a linked elevator end cannot be ridden out then, while its arrival still rides in. Monologues tied to elevator rides
  are skipped on linked ends (INFERRED there). The logic (lanes L, G) must model both.
- **W7 on a shuffled MARS seed.** MARS's own elevator and tube shuffle retypes a door inside one area to NO_HATCH, and
  a linked Fusion exit then never fires (`m2-boundaries.md` 4). Seeds must leave MARS's elevator and sector-shortcut
  shuffles off (our links own those doors) or W7 must be checked against the patched ROM (`check --fusion-rom`;
  `exit_door_types` takes the ROM's bytes for lane P).
- **Signs.** Tube rooms' sector numbers and the area banners are not changed for linked ends (MARS redraws numbers in
  tube rooms; ours would show the vanilla neighbour).
- **The passages and the Restricted Lab elevator** are only in `all`: Samus arrives at a passage as a morph ball, Soma
  does not fit a 16 px tunnel (`port-terrain-fit.md`), and the lab elevator is story-bound. Not walked by these checks.
- The `vanilla` preset has no crossing link at all: the two worlds then meet only outside the link table (the ship's
  dialogue, `m14-randomizer.md` 6). Question 4.

## 7. Questions for the lead

1. **The Forbidden Area's two transitions** (02-13, 10-07) were "excluded at first" by the architecture (7.2). The
   default includes them, reading "every Aria transition" literally (a Reading). Keep them in?
2. **One-way castle neighbours** (section 5): accept them (the generator keeps the world connected and the logic knows
   every one-way door), or build the neighbour-door ends so every crossing is two-way and both sides of every
   transition can cross (about 1 aw, data only)?
3. **The middle option**: `sectors` = only the six main elevators cross into the castle, tubes stay vanilla. Is that
   the "middle" wanted, or another (for example tubes only, or a fixed number of crossings)? And should `all` include
   the passages (Soma cannot fit them) and the Restricted Lab elevator (story-bound)?
4. **`vanilla`** (no crossing links): is the ship's "return to the castle" (and its counterpart in the castle) then the
   only way between the worlds?
5. **The default pairing** is `cross-first`: up to 16 station-castle pairs (one per castle room) and the rest (4 or
   more) inside Fusion. `any` would also let station-station and castle-castle pairs come up freely. Which should the
   default be?

**Answered 2026-11-22** (`00-lead-directives.md`): 1, the Forbidden Area's transitions stay in the default; 4, yes,
with `vanilla` the ship and Mina's or Arikado's way back are the only links; 5, `cross-first` stays the default.
Questions 2 and 3 were asked again in plainer words.
