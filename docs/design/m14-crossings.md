# M14: the crossings of the combined randomizer (lane X, round R1, 2026-11-21; round R2, lane X2, 2026-11-22: section 8)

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

**Round R2 replaces this section's presets, pairings and table counts: section 8.2.** (W8 and `one_way_neighbours` are
gone; the middle preset is the default's doors with a random mix of links; every castle boundary has two ends.)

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

**Built in round R2 (the lead, 2026-11-22: "Build the fix"): section 8.1.** What follows is R1's analysis.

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

**Answered again 2026-11-22:** 2, "Build the fix" (section 8.1); 3, the middle option is the sector tubes and the main
elevators (and, in the lead's later message, a random mix of links: section 8.2), and "everything" includes every end,
the passages passable for Soma with his slide or the Giant Bat (section 8.3).

## 8. Round R2 (lane X2, 2026-11-22): two-way castle crossings, the middle option, everything

Branch `worktree-agent-a8ea39af334b77c6d` from m1 5830d00. The lead's entries of 2026-11-22 ("two-way castle
crossings, the middle option, every end in everything"; "the middle option's links are a random mix", relayed by the
coordinating session). Everything ran in mGBA 0.10.5 with its HLE BIOS; nothing on hardware.

### 8.1 Two-way castle crossings

**The ends.** Each side of a transition room is now one boundary with two ends, as a Fusion tube's two ends are:

| End | Exit (the door left through) | Arrival |
|---|---|---|
| `bound-SS-RR-side` (R1) | the transition room's door on that side | in the transition room at that edge, walking into it |
| `nbr-SS-RR-side` (new) | the neighbour room's door into the transition room | in the neighbour room at that door, walking away from the transition room |

A seed links both ends of a boundary or neither: linking `nbr-T-left` with X and `bound-T-left` with Y joins the left
neighbour with X and the transition room (and through it the right side) with Y, both two-way. Walking through any
crossing and turning straight back returns the hero to the door he left by. Rule W8 (one end per room) is gone: both
sides of every transition can cross, and no castle door is one-way.

**Records** (`tools/aria_bounds.py`, `append`: appended, nothing moved): 32 arrivals (Aria local 38-69, ids
0x8026-0x8045) and 32 exits (35-66) in `crossings/aria.json`, derived from the ROM: the room is the transition room's
door record's destination, the camera that record's camera, the current sector/room bytes the neighbour's own room
key, the facing away from the transition room, x 236 (walking left) or 4 (walking right), y 111. The exit is the
neighbour's one door back into the transition room (exactly one per side, VERIFIED). Their 32 rows in
`crossings/boundary-facts.json` (kind `neighbour door`) copy the needs of the room end whose arrival walks into the
same neighbour (`tools/spikes/x2-neighbour-ends/facts.py`).

**What a vanilla walk out of a transition room leaves** (VERIFIED, all 32 sides, Soma,
`tools/spikes/x2-neighbour-ends/measure.py` into `build/x2-measure/soma.json`; `probe_vanilla.py` frame by frame for
00-04's left side):
the door load puts him at screen x 239 (walking left) or 1 (walking right), at the y he left with (111 in all 32), the
camera the door record names (+48 in y, as for every entry), facing the way he walks; the current sector/room bytes
become the neighbour's own room key; the fade walks him about 5 px in and he has control.

**What a crossing arrival there does** (VERIFIED, `x-nbr-*`, `probe_arrival.py`): placed at x 236 or 4, y 111, the same
camera, bytes and facing. Then, where the neighbour room has a wooden door at that edge, Aria walks him through it
(the door opens and closes behind him, input held, about one second) and he has control about 32 px into the room:
29 of the 32 rooms for Soma (not 02-14, 10-01, 05-10), 14 for Samus (her unit's own handling; 0-4 px in the others). A
vanilla walk from the transition room finds that door already open and skips this. It reads as walking in through the
door, so I left it (question 2 below).

**Generator** (`tools/world_links.py`): the neighbour-door ends are the room ends' partners (`boundary_table`,
`match_records`: their door records come from the ROM through `aria_bounds.ends()`, which the connector inventory does
not hold; arrivals are matched by room, facing and camera); `gen_options` works on boundaries (an end whose partner
stays vanilla stays too, so a table never has an orphan, and `gen_options` refuses its own table if one appears); the
area graph has both ends per side (`graph`); `check` lost W8 and warns of an orphan on either game's ends;
`one_way_neighbours` is gone and each table says its `kinds`. The older demo generator (`gen --seed`,
`links-world.json`) links room doors only, as before (its file is unchanged: VERIFIED by regenerating it). The demo
links files (`links-demo.json`, `links-world.json`) still link room doors alone: one orphan warning per Aria link.

**Logic** (lane L's `tools/rando/logic/world.py`, lane G's `tools/rando/gen/`): Fuse's graph gives each transition room
one door node, whose pair edge is the room's far door (in all 16 rooms its left door) and whose other edges are the
way through its near door into the area. The far side's neighbour door is Fuse's partner node already. For the near
side, `_ends` splits the room's node: a new node `aria:door/SS-RR-side` takes every non-pair edge, joined to the
room's node by a `near` edge each way (vanilla reachability unchanged). A link cuts exactly its exit's vanilla edge
(a far end's pair edge, a near end's `near` edge). SeedSpec's `links` lost `one_way_neighbours` and gained `kinds`
(schema and `m14-seedspec.md` updated; no version bumped); the generator's crossing-ends data regenerated (98 ends,
scanned against both ROMs in 32-byte windows: no match). Unit tests: `test_two_way_castle_crossings` (every linked
castle end's partner linked, the links coupled, no linked end keeping its vanilla way; mutation `neighbour_doors_open`,
R1's one-way neighbours, fails it, VERIFIED), `test_crossing_options.py` (19) and `test_links.py` updated.

### 8.2 The presets and the mix of links

The lead: "All three options should be valid, and the degree to which the Station and the Castle are linked to each
other or themselves should be randomized"; the default stays station-to-castle first.

| Preset | Doors (groups) | Pairing | Pairs a seed |
|---|---|---|---|
| `vanilla` | none | - | 0 |
| `sectors` (the middle option) | the sector tubes, the six main elevators, every castle transition, the Forbidden Area's too (as the default) | `any` | 44 |
| `default` | the same | `cross-first` | 44 |
| `all` (everything) | every end: also the passages (of the Main Deck - Sector 2 passage's two versions only the one the station loads at the start, 8.8), the Restricted Lab elevator, the AQA-ARC side link | `any` | 48 |

`any` draws, once per seed, how many station-castle links the table has: uniformly one of every even number from 2
(the worlds joined at all) to the smaller side's end count (24 for `sectors`, 32 for `all`); the rest of each game pairs
inside it, facing-correct, never an end with its own partner or its own transition room, never two ends of one Fusion
area. `cross-first` crosses every station end (the castle has 64 ends to the station's 24) and pairs the castle's
other 40 inside the castle. Every table is strongly connected from both starts (the area graph, ignoring items).

**How often each kind comes up, seeds 1-40** (VERIFIED, `x-options`, `build/test/x-options/result.json`):

| Preset | station-castle | station-station | castle-castle | station-castle links per seed |
|---|---|---|---|---|
| `sectors` | 544 (31 %) | 208 (12 %) | 1008 (57 %) | every even count 2-24 came up |
| `default` | 960 (55 %) | 0 | 800 (45 %) | always 24 |
| `all` | 662 (34 %) | 309 (16 %) | 949 (49 %) | every even count 2-32 came up |

(The `all` row since 8.8 left the passage's later version out; before, 49 pairs a seed: 678, 341, 941, counts 2-34.)

So against the default, the middle option uses the same doors but crosses between 2 and 24 times instead of always
24, and links the station to itself (up to 11 pairs a seed) where the default never does. The castle now has 64 ends
to the station's 24 (R1: 16 usable), which is why the default's castle links itself 20 times a seed. The lead
(2026-11-22, question 4 below): "Yes, let's try that to start": the even draw from 2 to 24 stays as built, and the lead
may change it after playing.

Seed 1 of the generator's defaults: since 8.10 (the Cemetery) see there. Before it (`python3 -m tools.rando generate
--seed 1` on this branch, after 8.9, m1 merged at 24f22e1): code **`AOF1-miiLNtSprtVRMjNLM1CKBQA`**, both starts beatable, **`seedspec.json` SHA-1
f8c097c0d5d8cd186cd353077441a9db92b7bbee** (spoiler b1d54dc17904c50b2951c196e7c08be20c5e3bd9): 44 pairs, 24
station-castle, 20 castle-castle. (After 8.8: `AOF1-0keLNtSprtVRMrOwNFSKBQA`.) Every data file the generator reads is
in its data version, so other lanes' data changes change it again.

### 8.3 Everything: the passages, the Restricted Lab elevator, the side link

**Passages.** The logic asks exactly what the lead said: a crossing edge leaving through or arriving in a one-block
passage (`md-s2-passage*`, `md-s6-passage*`) requires `fusion.MorphBall`, which Soma's capability table translates to
Skeleton Blaze or the Giant Bat (`world.py` `_link`). A Fusion exit's crossing edge also keeps its dock's own
requirement now (the hatch; the MD-S6 passage's Morph Ball sits on Randovania's dock), where R1 put no requirement.
Arrival poses (VERIFIED, `x-passages-*`): Samus arrives in the morph-ball pose (13) at Fusion's door position, Soma
crouched (his unit's move 1) at the same position; both get out through the door again (Samus rolling, Soma turning
crouched and sliding). Without the item (VERIFIED, `tools/spikes/x2-neighbour-ends/passage_no_slide.py`, the playtest
mode's image on the MARS demo base, `md-s6-passage-s6`): Samus rolls out (the arrival gives her the ball without the
Morph Ball); **Soma without Skeleton Blaze stayed crouched and could not move at all** (the playtest mode grants the
back-dash only, the lead's "no free slide"): stuck until a reset (question 1). Since 8.8 he slides out.

The two Main Deck - Sector 2 passages are two versions of one place (rooms 0/55 and 0/68, 2/24 and 2/36).
VERIFIED on both bases (`passage_version.py`): each version's door leads to its own counterpart (55-24, 68-36), not
2/24 to 0/68 as `m2-boundaries-fusion.md` 1 recorded. Randovania's graph merges each pair into one node, so the logic
treats both versions' ends as reachable together. Which version the station loads, and when: measured in 8.8 (it
changes at Nettori).

**The Restricted Lab elevator** (`md-lab-elev-md` 0/67, `md-lab-elev-s1` 1/31). What its story asks, read in ref/mf
(INFERRED from the source, not run): the Restricted Zone warning (event at Sector 6 room 23), the lab's explosion
(Main Deck room 79), 60 seconds to detachment (escape timer), escaped on entering room 77 (the airlock, not the
elevator), the debrief in room 66; the elevator is in no `sElevatorDisabledEvents` set; its monologue (cutscene 6, at
`EVENT_NAVIGATION_ROOM_AFTER_RESTRICTED_LABORATORY`) is skipped on a linked end and advances nothing (only cutscene 9
advances the event counter, `EventCheckPlayCutsceneDuringTransition`). **On MARS, the randomizer's base, the lab is
detached from the start** (VERIFIED by reading `ref/mars-fusion-asm/src/nonlinear/room-states.s`, case 5F "restricted
sector detached": always true), and Randovania's graph has no node in rooms 78-80 (VERIFIED, the converted graph):
the elevator is an ordinary one there (no requirement either way). Walked both ways by both heroes on vanilla and the
MARS demo base (`x-lab-*`). Nothing in the vanilla story states was run.

**The AQA-ARC side link** (`s4-s5-tube-*`): walked both ways by both heroes on both bases (`x-lab-*`, three blocks in
and back: the rooms are 64 and 49 blocks wide, and on MARS Samus's longer walk, 46 blocks, did not come back).

### 8.4 Checks (module `tools/emu_checks/x_crossings.py`)

| Check | What | Sessions | Result |
|---|---|---|---|
| `x-nbr-samus`, `x-nbr-soma` | the 32 neighbour-door ends in one tour (left and right neighbours by turns, W4), each by a real hand-over: crossing black (27-33 frames), placed at the record's x and y 111, camera and bytes from the ROM, facing away, settled at most 48 px in; a few steps in, back through the door into the crossing | 1 | PASS, 33 of 33 |
| `x-back-samus`, `x-back-soma` | turning straight back, on coupled links: 00-04's left door to the Arena's door into 07-38 and back to 00-04's left edge; its right door to the Sector 1 elevator (mixed form) and back; 02-06's door into 01-13 to a tube and back, twice | 2 | PASS, 5 of 5 and 4 of 4 |
| `x-passages-samus`, `x-passages-soma` (and `-mars-demo`) | the passage ends a seed may link, each bridged by neighbour-door ends (every hop changes engine): four since 8.8 (six before: 17 of 17) | 1 | PASS, 11 of 11 |
| `x-passage-stuck` (and `-mars-demo`) | 8.8: Soma in the playtest mode's image, without the slide or either soul, in each of the four passage ends a seed may link, by a real hand-over from a castle neighbour door: stuck, slides out, cannot slide back in | 4 | PASS, 4 of 4 ends |
| `x-lab-samus`, `x-lab-soma` (and `-mars-demo`) | the lab elevator's two ends (riding in, stopped, walked, ridden out) and the side link's two | 1 | PASS, 10 of 10 |
| `x-options` | 40 seeds of every preset: world rules, no orphan, every boundary whole, coupled, W7 on both bases, strongly connected, `crossings.py`, the tables build, the `all` image builds; the kinds counted | 0 | PASS |

The R1 checks (`x-aria-*`, `x-tubes-*`, `x-elevators-*`) pass unchanged on this branch. Mutations (`X_MUTATE`, each into
its own `--out`), every one run and failing (VERIFIED):

| Mutation | Run on | Fails at |
|---|---|---|
| `nbr-cam`: the tour's neighbour-door arrival records 256 px lower in the camera | `x-nbr-soma` | the first end: `camera` against the ROM's door record |
| `nbr-exit`: the tour's neighbour-door exit records name no door | `x-nbr-samus` | the second end: no hand-over (the door was vanilla) |
| `back-oneway`: the first pair's way back leads to another end | `x-back-soma` | the return: no hand-over to the end left by |
| `passage-stand`: `AOF_FUSION_TEST_PASSAGE_STANDING` and `SOMA_MUT_ARRIVE_STANDING` (test-only, `src/fusion/crossing.c`, `src/soma/soma.c`) | `x-passages-samus`, `x-passages-soma` | the first end: `ball_pose`, `crouched_or_sliding` |
| `elev-noride` | `x-lab-soma` | the lab elevator: not riding in |
| `tube-door` | `x-lab-samus` | the side link: `door` and `x` against the ROM's door table |
| `options-facing`: the matching ignores facing | `x-options` | all 120 non-vanilla tables refused (W4) |
| `options-oneway`: the pool without the neighbours' doors (R1) | `x-options` | all 120 non-vanilla tables refused (orphans) |
| `stuck-noslide`: `SOMA_MUT_PASSAGE_STUCK` (test-only, `src/soma/soma.c`), no slide out (as before 8.8) | `x-passage-stuck` (and `-mars-demo`) | every end: the slide out (still crouched at the arrival after 16 presses) |
| `stuck-anywhere`: `SOMA_MUT_PASSAGE_SLIDE_ANY`, the free slide wherever he crouches without the souls | `x-passage-stuck` (and `-mars-demo`) | `md-s6-passage-s6`'s re-entry: from the mouth he slides 208 sub-pixels (52 px) back in |

The full suite at this branch's head: see 8.6.

### 8.5 Resources, files

No RAM, no patch site, no OBJ tile, palette row, save-chip byte or seed-region range (nothing for `m3-heroes.md` 6 or
`layout.json`); 8.8's slide out keeps no state either (it is decided each frame). Four test-only defines (above).
8.8 added `src/soma/soma.c` (`passage_stuck`), `src/soma/hero.c` (`soma_hero_passage_soul`) and the spike
`passage_version_event.py`. Files: `crossings/aria.json` (appended), `crossings/boundary-facts.json`
(32 rows), `crossings/README.md`, `tools/aria_bounds.py`, `tools/boundary_facts.py` (kind `neighbour door`),
`tools/world_links.py`, `tools/rando/logic/world.py`, `tools/rando/gen/{core,seedspec}.py`,
`tools/rando/gen/data/crossing-ends.json`, `tools/emu_checks/x_crossings.py`, the tests named above,
`docs/design/m14-seedspec.md`, spikes in `tools/spikes/x2-neighbour-ends/`. For integration: the arrival ids are
positional; anything another lane appends to `crossings/aria.json` in R2 goes after these 32 (or these after it); every
tool and check here finds records by name.

### 8.6 Not done, limits

- The neighbour-door arrival's walk-through of a closed wooden door (8.1) differs from a vanilla walk from the
  transition room (the door already open).
- Story states: only a fresh game (and MARS's fresh state) was run, as in R1; 8.8's measurement of the passage's
  versions sets Nettori's bit (or the event counter) by hand, nothing more of the story.
- After Nettori the station's doors lead into the passage's unlinked version (8.8, question 5).
- Signs and banners unchanged; MARS's own elevator and tube shuffles must stay off (rule W7), as in R1.
- Full suite (`make test JOBS=10`) at commit 78135cd: **PASS** (VERIFIED, 2026-11-22): 340 unit tests OK (one
  expected failure), the rebuild, and 405 of 405 emulator checks, none skipped (the run stopped after 362 checks when
  the shared disk filled; the 43 it had not reached were re-run on the same tree and passed).
- Full suite (`make test JOBS=10`) at commit d56ac98 (8.8; only documents changed since): **PASS** (VERIFIED,
  2026-11-22): 340 unit tests OK (one expected failure), the rebuild, and 407 of 407 emulator checks, none skipped.

### 8.7 Questions for the lead (round R2)

1. **Soma in a passage without his slide or the Giant Bat** cannot move (the playtest mode gives no free slide), so a
   crossing into one strands him until a reset. Samus without the Morph Ball rolls out. **Recommendation:** let him
   slide while crouched under a one-block ceiling, whatever his souls (as Samus rolls without the item); the logic still
   asks for Skeleton Blaze or the Giant Bat to pass a passage. **Answered** (the lead, 2026-11-22): "Yes, allow him to
   slide out if he gets stuck like that, but not otherwise". Built in 8.8.
2. **The wooden door at a neighbour-door arrival:** the hero is walked through it (about a second, the door opening and
   closing), where a vanilla walk from the transition room finds it open. **Recommendation:** keep it; it reads as
   walking in through the door. **Answered:** "That's fine". Kept.
3. **The Main Deck - Sector 2 passage's two versions in "everything":** the logic treats both as reachable together.
   **Recommendation:** measure which version the Main Deck's doors load on MARS and leave the other version's two ends
   vanilla in "everything" (a data change in `world_links.py`). **Answered:** "Correct". Measured and built in 8.8:
   the version changes at Nettori, which question 5 asks about.
4. **The middle option's mix:** the number of station-castle links is drawn evenly from 2 to 24 per seed (a Reading of
   "randomized"). **Recommendation:** keep it; a weighting (for example towards the default's 24) is one line.
   **Answered:** "Yes, let's try that to start". Kept as built; the lead may change it after playing.
5. **(New, 8.8) The Main Deck - Sector 2 passage after Nettori.** The station leads into the passage's 0/55 - 2/24
   version until Nettori is absorbed and into 0/68 - 2/36 after (both bases; on MARS by its own CheckEvent). As built
   now, "everything" links the first version only, so after Nettori the station's doors lead into the unlinked version
   (its vanilla passage joins the Main Deck and Sector 2 directly), and the linked version's two crossings can be
   taken only from their castle partners, one way, while the logic keeps the crossing in place of that passage all
   game: a seed that needs the station side of that crossing after Nettori would not be beatable in play. Options:
   (a) keep it as built; (b) make the crossing follow the version: each side's two version ends become one end (the
   exit of either version leaves into the link; the arrival puts the hero in the version the story state loads, chosen
   by the Fusion unit from Nettori's flag: MARS's MiscProgress bit, vanilla's event counter), new code in the Fusion
   unit and a joined end in the data; (c) leave the Main Deck - Sector 2 passage vanilla in "everything" (data only;
   one passage fewer). **Recommendation:** (b), the only one where play matches the logic all game; (c) until (b) is
   built if seeds of "everything" are to be played before then.

### 8.8 The lead's answers (2026-11-22) and what they changed

The lead's words are in `00-lead-directives.md` ("the crossings lane's first three answers", and question 4 after it).

**Soma stuck in a passage** ("Yes, allow him to slide out if he gets stuck like that, but not otherwise"). Built in
`src/soma/soma.c` (`passage_stuck`, used by the crouch's DOWN+A) and `src/soma/hero.c` (`soma_hero_passage_soul`).
He is stuck when he is crouched on the ground under a ceiling he cannot stand up into (the stand-up test's own cell
row), has no slide (his abilities, bit 1), and owns neither Skeleton Blaze (ability soul 1) nor the Giant Bat (blue
byte 2, in either soul group) in his record. Then DOWN+A slides him as the soul's slide does. A slide that ends still
under the ceiling leaves him crouched and stuck, so he slides on until he is out and stands. Nothing is kept between
frames. "Not otherwise" holds by the geometry: crouched he does not walk, and standing he stops at the wall over a
mouth, so without a slide he never gets under a passage's ceiling from outside (the mid-air slide still needs his own
slide). **Readings:** owning Skeleton Blaze switched off counts as having it (it is one menu away); a vanilla door that
loads him inside a passage counts as stuck too (0/55's tunnel runs on into 0/49: on MARS, which moves that door a block
back, he arrives in 0/49 still crouched and slides on). The logic is unchanged: a passage still asks for Skeleton Blaze
or the Giant Bat.

VERIFIED by `x-passage-stuck` and `x-passage-stuck-mars-demo` (the playtest mode's image, his record a fresh New's: no
ability soul, no blue soul; each end reached by a real hand-over from a castle neighbour door). At all four ends a seed
may link: holding the way in moves him 0 (crouched), and DOWN+A slides him out. `md-s2-passage-md`: 4 slides in 0/55,
then on vanilla he stands at 0/49's door, on MARS 4 more slides in 0/49. `md-s2-passage-s2`: 4 slides, then he drops
three blocks to the floor. `md-s6-passage-md`: 1 slide, then off the mouth's ledge. `md-s6-passage-s6`: 1 slide, and he
stands at the mouth. Only that last mouth has floor in front of it; there, walked back to it, DOWN+A four times leaves
him outside (0 px in). The other three open above a drop, where a ground slide cannot reach them (recorded, not judged).
The mutations `stuck-noslide` and `stuck-anywhere` (8.4) fail where they should.

**The wooden-door arrival** ("That's fine"): kept.

**The Main Deck - Sector 2 passage's versions** ("Correct": link only the version MARS loads, measured). It is not one
version. The Main Deck's doors into the Central Reactor Core (doors 111, 114, 119 and 133 in rooms 48, 50, 52 and 58)
carry Fusion's event-based flag (door type bit 0x20; `ConnectionFindEventBasedDoor` is called for them), and the
event-based connection table sends them to the room's other version 0/59 from event 78 (mf's
`EVENT_PLASMA_BEAM_ABILITY_RECOVERED`, Nettori's) and to 0/49 before it. 0/49 leads into 0/55 (door 125), and 0/59 into
0/68 (door 135). Sector 2 is switched the same way: 2/57 (into 2/56, then 2/24) before, and 2/58 (into 2/60, then
2/36) after, by event-78 rows for Sector 2 doors 49, 52, 70, 116, 119 and 140 (and on MARS 25) (VERIFIED by reading
both ROMs' door and event tables, numbers only). MARS keeps the table and replaces its test at 0x08069508 with its `CheckEvent`, whose case
0x4E (Nettori absorbed) reads bit 15 of MiscProgress +8, commented in MARS's own source "room states: S0-31 => S0-3B"
(VERIFIED by reading `ref/mars-fusion-asm` `src/nonlinear/room-states.s` and `inc/`). Measured (VERIFIED,
`tools/spikes/x2-neighbour-ends/passage_version_event.py`, both bases): Samus put on door 114's trigger box loads 0/49
at the start, and 0/59 once Nettori's bit is set (MARS address 0x030006B4) or vanilla's event counter (0x03000B87) is
78.

Built: "everything" links the version the station loads at the start, 0/55 - 2/24 (`md-s2-passage-md`, `-s2`). The
other version's two ends (`md-s2-passage-b-md`, `-b-s2`) are group `passage-late`, which no preset names, so they stay
vanilla (`tools/world_links.py` `PASSAGE_LATE`; `crossing-ends.json` regenerated, two group names changed and scanned
against both ROMs). "Everything" now pairs 48 ends a seed (8.2). After Nettori the station's doors lead into the
unlinked version: question 5.

**The middle option's mix** ("Yes, let's try that to start"): kept as built; the lead may change it after playing.

### 8.9 No hallway into another (the lead's playtest, 2026-11-23)

The lead (`00-lead-directives.md`, "playtest notes from a seed of the page"): "The Sector 2 right tunnel to Arena exit in
the test seed had 3 Aria hallway transition rooms in a row". **Reading** (the coordinating session's): a link may not
lead from a castle transition room straight into another. Rule W9, in every preset: no link joins two transition rooms'
own doors (`bound-*`, class `transition`). A transition room is then entered only from a neighbour's door or the
station, and left only into a neighbour room or the station, so no two hallways come one after another.
`tools/world_links.py` `hallways`, used by `_compatible` (the one pairing rule of `gen_options`, which the generator
calls) and by `check` for a seed's table (error W9).

Measured (VERIFIED, `x-options`, seeds 1-40 of every preset): every table is still strongly connected and passes the
world rules, and **the station-castle counts are unchanged** (`sectors` 544 / 208 / 1008, every even count 2-24;
`default` always 24, 960 / 0 / 800; `all` 662 / 309 / 949, every even count 2-32). The count is drawn once per seed
before the matching, and W9 constrains only castle-castle pairs (each now takes at least one neighbour's door). More
attempts a seed at most: `sectors` 8 (5 before), `all` 33 (31), `default` 2. Unit test `HallwayTest` in
`tools/tests/test_crossing_options.py`: no transition-to-transition link in seeds 1-40 of every preset (from the
generator's own data, no ROM), and `check` refuses one. Its mutation (`world_links.hallways` made always false, run in
memory) fails at `sectors` seed 1 (VERIFIED). Seed 1's new code: 8.2.

### 8.10 The Cemetery an area of its own (the lead's playtest, 2026-11-26)

The lead: "Cemetery should count as an area and be shuffled". The Underground Cemetery is room 07-13 and every room
whose every way to the castle's start passes through it, the compass's own rule (`tools/rando/patch/compass.py`): 07-13,
16, 22, 34-37, 41 and 51-55. Those 13 rooms have one door out: 07-13's door 0 at its left edge into 07-10, paired with
07-10's door 3 at its right edge (VERIFIED, `tools/aria_bounds.py` `cemetery_gate` reads it from the ROM's door lists
and refuses anything else).

That door pair is one boundary with two ends, like a side of a transition room. `cem-07-13-left` is the Cemetery's
own door: its exit leaves 07-13 walking left, and its arrival enters 07-13 walking right. `cem-07-10-right` is the
Underground Reservoir's door into the Cemetery. Both are appended to `crossings/aria.json` (arrivals 70-71, exits
68-69: no earlier id moves). Each arrival is where a vanilla walk through the other door puts the hero (VERIFIED,
`tools/spikes/x2-neighbour-ends/cemetery_measure.py`, Soma): control at x 4 or 236, y 111; the door record's camera
(+48); the room's own sector/room bytes (7/13 and 7/10).

- **`tools/world_links.py`:** class `area door`, group `cemetery`, in the `default`, `sectors` and `all` presets. Area
  `aria:Underground Cemetery` is split off `aria:Underground Reservoir`. The area graph leads an unlinked end into the
  other area.
- **The logic:** Fuse's graph already has the Cemetery as an area, with door nodes `Cemetary/Door_1` (07-13's door 0)
  and `Reservoir/Door_4` (07-10's door 3) joined by a pair edge. Each end is placed on its door's node by its exit
  record (`world.py` `_ends`), and a link cuts that pair edge, as for every castle door. Each hero's requirements are
  Fuse's own edges, translated as for every castle door. Neither door asks anything (Door_1 -> Cemetary/2 and
  Reservoir/47 <-> Door_4 are true).
- **Boundary facts:** two rows, kind `area door`, nothing needed by either hero either way (emulator, `x-cemetery-*`).
- **Checks:** `x-cemetery-samus` and `x-cemetery-soma` PASS, 7 of 7 ends each (crossing black 29-32 frames). Mutation
  `cem-x` (each arrival at the other edge) fails at the first Cemetery end, on "placed" and "settled_x" (VERIFIED). A
  camera 256 px off, as `nbr-cam`, did not fail: Aria clamps the camera to both rooms (measured), so that mutation was
  replaced.
- **`x-options`** PASS (seeds 1-40 of every preset, VERIFIED): the station-castle counts are unchanged (`sectors`
  2-24, `default` 24, `all` 2-32), and each seed has one castle-castle pair more (`sectors` 1048, `default` 840, `all`
  989 over the 40 seeds); at most 6, 3 and 29 attempts a seed.
- **Seeds:** `tools/world_links.py check` passes seeds 1-3 of `default`, `sectors` and `all`. The `default` and
  `sectors` presets now have 45 pairs (21 castle-castle), and `all` 49. **Seed 1 changes:** code
  `AOF1-mpSLNtSprtVRMjJNNlGKBQA`, both starts beatable, 24 station-castle and 21 castle-castle. The Cemetery's door is
  linked with 04-15's right side, and 07-10's door with 00-28's left side. `seedspec.json` SHA-1
  aa01ef3cd9eee289ddac4d481258229cefba1735 (spoiler 716d57b32983a9cb2ddfdacb286f10bf0475a8bb).
