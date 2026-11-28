# M14: SeedSpec, the generator's contract to the patcher (round R1, lane G, 2026-11-21)

The combined randomizer ("Metroidvania: Aria of Fusion Randomizer", `m14-randomizer.md`) is split in three: lane L's
**logic** (`tools/rando/logic/`, `m14-logic.md`: both games as one graph, and its sweep), this lane's **generator**
(`tools/rando/gen/` and the CLI `tools/rando/__main__.py`), which turns settings and a seed into **SeedSpec**, a JSON
document saying what the image must hold, and round R2's **patcher**, which turns SeedSpec and the user's two ROMs
into the image. This document defines SeedSpec (its JSON Schema is section 11 and is the generator's own,
`tools/rando/gen/seedspec.py` SCHEMA, checked equal by `tools/tests/test_rando.py`) and describes the generator as
built. The lead's decisions are `00-lead-directives.md`, the 2026-11-21 entries.

```sh
python3 -m tools.rando generate --seed N [--settings FILE] [--out DIR]   # -> DIR/seedspec.json, DIR/spoiler.txt
python3 -m tools.rando generate --code CODE [--out DIR]                # the same from a shared seed code
python3 -m tools.rando code --seed N [--settings FILE]                 # print the seed code
```

`DIR` defaults to `build/rando/<seed>/` (git-ignored). VERIFIED (run): on lane L's world (merged from its branch at
e532561) a seed with the default settings takes about 5 s and is beatable from both starts; one from Soma's start
alone with swaps off about 1.3 s.

## 1. The top level

| Field | What |
|---|---|
| `format`, `version` | `"aof-seedspec"`, `1` |
| `game` | `"Metroidvania: Aria of Fusion Randomizer"` (the lead, 2026-11-21) |
| `header` | `{"title": "AOF RANDO", "game_code": "AOFE"}`: the GBA header's 12-character title and 4-character code (the lead, 2026-11-21). The directive says the code is checked unused by any released game before it is used: that check is R2's (ASSUMED free) |
| `seed`, `seed_code` | the seed and the seed code (section 8.4) |
| `data_version` | a hash of the generator's version, its data files (`tools/rando/gen/data.py`, lane L's documents included) and, since R2 batch 3, the Python source of everything that decides placements (`SOURCE_DIRS`, `SOURCE_FILES`): the output is fixed by (settings, seed, data version) |
| `graph` | which logic made it |
| `settings` | the full settings, defaults included (section 8.3) |
| `swap_rule` | lane S's swap-rule byte, written into the image as is: **0 = never, 1 = save rooms** (the default; the ship counts as one); 2-255 kept for later rules. Named after the byte: lane S's `kernel_swap_rule_byte`, which `build_combined.py --swap-rule never|save-rooms` sets and `combined.json` reports as `swap_rule` (`lane-S-R1.md`) |
| `starts` | `select`: the heroes the character select offers (default both); per hero its `arrival` (`fusion/md-docking-bay-ship`: Samus at her ship; `aria/castle-start-00-00`: Soma at the castle's start; the lead: "Samus will spawn Samus at her ship and Soma will spawn Soma at the castle") and the `items` owned from New (his and the world's) |
| `links` | the link table as a links file of `crossings/README.md`: `{"rules": "world", "links": [{"exit", "arrival"}], "crossings": lane X's resolved settings, "kinds": {"station-castle", "station-station", "castle-castle": n}}` (section 5; R2, lane X2: R1's `one_way_neighbours` are gone, every crossing is two-way, `m14-crossings.md` 8); no links with the vanilla preset |
| `goal` | section 4 |
| `chaos_ring` | whether this seed holds the Chaos Ring (drawn in 1 seed in 32; the lead, 2026-11-21) |
| `left_out` | items the counts force out of the pool, restoratives first (section 2; empty with the defaults) |
| `compass` | (the playtest batch after R2, lane CP, `m15-compass.md`) `{"on": the setting, "locations": [ids]}`: the locations the HUD's compass counts, decided from what they hold (`tools/rando/gen/compass.py`); optional in the schema, always written by the generator |
| `locations` | every location of both worlds, each with its item |

## 2. Locations and items

Each location: `{"id", "world", "label", "ref", "item", "foreign"}`, for all 354 of lane L's locations (with its
setting `drops` on, which the generator always sets): 126 on the station (Randovania's), 118 castle pickups (Fuse's)
and **110 enemies' drops** (one per enemy kind with a soul in Aria's enemy table; the lead, 2026-11-21: "Enemies can
hold any item").

- **`id` and `label`** are lane L's (`fusion.loc.<Randovania pickup index>`, `aria.loc.item_XX`, `aria.drop.0xNN`).
- **`ref` says where the patcher writes** (lane L's, `m14-logic.md`): the station's **as MARS's patcher names them**,
  so R2 hands the native ones straight to MARS's writes: `{"engine": "fusion", "mars": "major", "source":
  "ARACHNUS"}` (23) or `{"engine": "fusion", "mars": "minor", "area": 0, "room": 7, "block_x": 13, "block_y": 14}`
  (103) (VERIFIED, `test_seedspec_schema`); a castle pickup by its room entity record (vanilla address) and Fuse's key,
  `{"engine": "aria", "entity": "0x085109D8", "fuse": "item_00"}`; a drop by the enemy and its vanilla soul,
  `{"engine": "aria", "enemy": "0x00", "soul": "aria.502"}`. A drop gives its item at **Aria's own drop rate for that
  enemy** (never certain; the patcher keeps the rate).
- **`item`** names the item by its owner and the owner's own words, with lane L's id: `{"hero": "samus", "kind":
  "ability", "name": "Hi-Jump", "id": "fusion.Hi-Jump", "mars": "HI_JUMP"}` (Samus's names as `tools/samus_pickups.py`
  UPGRADES spells them, plus MARS's item name), `{"hero": "soma", "kind": "red soul", "name": "Skeleton", "id":
  "aria.503"}` (Aria's own names; the id is Fuse's code, `type << 8 | index`), `{"hero": "world", "kind": "keycard",
  "name": "Level 2", ...}`. **`hero` is the owner** (lane L's `W.owner`): Samus's, Soma's, or **the world's for the
  security levels, the Infant Metroids and the Ancient Books**, which both heroes have whoever picks one up (the lead,
  2026-11-21).
- **`foreign`**: a hero's item in the other hero's world (a world item never is). The owner gets it, whoever picks it
  up (the lead, 2026-11-21); lane F builds that in the game. Samus's kills in the castle give drops too, souls
  included; a soul goes to Soma's inventory (the lead, 2026-11-21; lane L's world and lane F's code).

**The pool** (`tools/rando/gen/data/pool.json`, `tools/rando/gen/items.py`), one for both games: Samus's 18 upgrades
(MARS's 17 and the Ice Beam, which stays: the lead), MARS's four security levels, the MARS base's tanks (20 Energy,
49 Missile, 32 Power Bomb) and `metroids` Infant Metroids (5 by default: the lead); Soma's round-6 pool as
`seeds/soma-pickups.json` gives it (every soul once, Kicker Skeleton included again, the charged swing, the castle's
weapons, armour and items with the Hard Mode and Boss Rush things, Valmanway among them), the Chaos Ring in place of
a Mana Prism when drawn; and **Graham's three rolled souls a second time** (section 4). 334 items with the defaults
(Samus 128, Soma 203, the three second copies) for 354 locations: nothing is left out (`left_out` lists what the counts
force out, restoratives first; empty with the defaults, VERIFIED), and 20 locations get the filler (a Potion).

- **Canisters and drops.** Every copy the logic can need (of an item some requirement of lane L's world names, the
  books and Graham's souls included) is placed in a **canister**: a fixed spot, not an enemy's drop, since a drop is
  by chance (the lead, for souls; the directive's Reading, for every needed item of either game). Lane L's sweep never
  counts what a drop holds (its `chance` locations), so a seed that needed one would be found unbeatable. The other
  items go anywhere, drops included.
- **Only the copies the logic can need are needed** (**Reading**, the coordinating session's, of the lead's "if a soul
  is required for logic, guarantee it gets placed in a canister"): for an item counted by a requirement, the copies
  above the largest count any requirement asks for are surplus and go anywhere, drops included
  (`tools/rando/gen/counts.py`). The largest count is taken over every edge of lane L's world, for each hero (its
  own requirements, its capability table followed in the other game): `{"r": item, "n": N}` asks N; a derived count
  (Missiles = 10 per launcher + 5 per tank once the launcher is held; Power Bombs = 10 + 2 per tank) asks the tanks
  that N needs with the launcher held; damage where Samus's energy counts asks the Energy Tanks that lift her energy
  (99 + 100 per tank) over the edge's largest cost with any of her suits missing (per-edge energy, lane L's default;
  with its "path" energy every tank counts); a branch that needs a trick the settings never meet is skipped. VERIFIED
  (run, default settings, no tricks): **Missile Tank 3 of 49, Energy Tank 8 of 20, Power Bomb Tank 0 of 32** for
  Samus; Soma's tables ask no tank count. With tricks the counts grow (Combat 5: Missile Tank 48, for the missiles-only
  boss fights). With seed 1, 30 of Samus's tanks are at drops.

## 3. Swaps and starts

- A swap happens only where `swap_rule` allows: with 1, in a save room of either game, the ship and the finale's
  save rooms included (the lead, 2026-11-21). The generator's fill and self-test sweep with the seed's own rule.
- **Every seed is beatable from each start the character select offers** (both, by default): the fill checks both.
- **Swap rule 0 (never) from either start:** either hero may win Graham's event (the lead, 2026-11-21: Samus has
  Soma's soul menu), as lane L's world has it since b283e27 (merged at e532561). VERIFIED (`test_swap_only_in_save_rooms`):
  seed 1 with rule 0 is beatable from both starts without a swap.
- Soma's start items: Grave Keeper only (the lead: Kicker Skeleton goes back into the pool).

## 4. The goal

`goal`: `graham` (`souls`: one red, one blue, one yellow, each `{"soul", "location", "drop", "holder"}`; `books`:
Ancient Books 1-3 for red, blue, yellow, each with its `text`), `metroids` (`count`, `required`: equal, "find every
Metroid"; since lane V, 2026-11-27, they count the vampire Metroid too, and `vampire` names its location:
`m14-vampire-metroid.md`), `point_of_no_return` (`"destruct"`), `end` (`"chaos"`).

- **Graham's three souls are rolled per seed** among that colour's souls of the pool (not a start soul) and handed to
  lane L's world (`graham_souls`), whose Graham event asks for them equipped and the books.
- **Each is in the pool twice** (the lead, 2026-11-21): the copy the logic counts in a canister, unhinted
  (`location`), and a second copy as the drop of an enemy (`drop`), at that enemy's rate.
- **The books are the only hints:** each names its soul and the enemy that holds it as its drop, "Gladiator
  (Biphron)" (`holder`: lane L's `enemy_name` of that drop, from DSVEdit's Aria enemy list). No other location is
  named anywhere. The text's length limit is the patcher's to check.
- **The order:** Graham defeated with the books and souls, and every Metroid, in either order; then go mode (the
  mimic), the destruct sequence, the Omega, the ship, the sealed room before Julius, Julius, the Chaotic Realm, Chaos
  (lane L's goal).
- **The point of no return:** after the destruct sequence only lane L's `after_ponr` nodes can be reached. The
  generator places **no needed item behind it** (the castle's three pickups there and the Chaotic Realm's enemies'
  drops), so the finale is reached with what was collected before the destruct sequence (the directive's Reading).
  Lane L's sweep itself would also collect items behind it; the self-test refuses any needed item there.

## 5. The crossings

Settings `crossings` are lane X's options, version 1 (`tools/world_links.py` `resolve_settings` and `gen_options`,
`docs/design/m14-crossings.md`): `{"version": 1, "preset", "groups", "pairing", "keep_vanilla", "seed"}`.

- **Presets offered:** `vanilla` (no link: the worlds meet only at the ship and the castle's start), `sectors` (the
  six main elevators' ends into castle transitions), **`default`** (the lead's set, 2026-11-21: every Aria transition,
  the six numbered tubes, the six main elevators; the Forbidden Area's two rooms included as lane X's Reading) and
  `all` (every group).
- **Pairing** is a setting: `cross-first` (as many station-castle pairs as the castle allows, up to 16, the rest
  inside a game), `cross-only` or `any`. **The default `cross-first` is provisional: an open question for the lead**
  (section 10), `any` being the alternative.
- **The default settings are `{"version": 1, "preset": "default", "pairing": "cross-first"}`.** Without its own
  `seed`, the crossing shuffle's seed is drawn from the seed, so the seed code carries only the crossing settings that
  differ from the defaults (VERIFIED, `test_default_crossings_beatable_from_both_starts`: a code with preset `all`,
  pairing `any` and a `keep_vanilla` decodes to the same settings).
- **No ROM at generation:** lane X's generator needs the ROM-derived connector inventory only to build its end table;
  `tools/rando/gen/make_crossing_ends.py` writes that table and the record refs (build time) to
  `tools/rando/gen/data/crossing-ends.json`, and the generator builds world_links' World from it
  (`gen/crossing_ends.py`). The file holds names and numbers only; scanned against both ROMs before it was committed:
  no chunk in Fusion, three in Aria that are the area name "Underground Reservoir". VERIFIED: the test runs the
  generator with both ROM paths pointing nowhere. world_links imports `subprocess` at its top (for the connectors
  only, never called on this path): for the web page's bundle it should move into `connectors()` (lane X's file).
- A seed whose link table cannot be won even with every item takes the next crossing shuffle (up to 8).
- **SeedSpec's `links`** is a links file of `crossings/README.md` (`rules: "world"`, `links`, and X's resolved
  settings under `crossings`, so a build applies the seed's groups) plus X's `kinds` (how many pairs join station and
  castle, station and station, castle and castle).
- **Two-way castle crossings (round R2, lane X2; `m14-crossings.md` 8):** R1's one-way neighbours (rule W8) are gone.
  Each side of a transition room is one boundary with two ends, the room's door (`bound-SS-RR-side`) and the
  neighbour's door into the room (`nbr-SS-RR-side`); a seed links both or neither. Lane L's world puts the near
  side's neighbour door on a node of its own (`_ends`: the room's Fuse node split, `aria:door/SS-RR-side`), and a
  link cuts its exit's vanilla way (`_link`: a far end's pair edge, a near end's `near` edge). VERIFIED
  (`test_two_way_castle_crossings`): in two seeds every linked castle end's boundary partner is linked, the links are
  coupled, and no linked end keeps its vanilla way out.
- A fixed table is still possible: `{"mode": "links", "links": [...]}` (the CLI also takes `"path"` to a links file).

## 6. The spoiler log

`spoiler.txt`: the seed, its code and settings; the goal (the books' text and where each soul is); the link table;
for each start lane L's spheres (what each round of collection opens), needed items only;
anything left out; then every location with its item, foreign items and the finale's locations marked.
Since batch 16 (lane R, `m14-randomizer.md` 11) in plain names: areas by the games' own names, locations as "area -
place", the crossings by area, each door by its area, room and side (`gen/names.py`); every location line ends with
its id in brackets (`spoiler.location_items` reads them back), and the last section is the link table by end id.

## 7. On lane L's world

The generator calls lane L's `load_world(settings, links, docs)` (the documents come through the generator's one
loader, so a web page passes them in), `sweep(W, placement, start_hero, starting, swap)`, `spheres` (for the spoiler)
and `W.owner`, `W.deps`,
`W.edge_req`, `W.locations`, `W.after_ponr`. It has no search of its own (the coordinating session: one sweep). Its
own setting `logic` passes lane L's options through (`resources`, `energy`, `fusion_damage`, `ammo`, `aria_pairs`,
`ship_to_castle`, `castle_to_ship`). What it would like from L (`lane-G-R1.md`):

- Nothing open (Graham by either hero and the enemies' names are in, lane L e532561).

## 8. The generator as built (VERIFIED by `tools/tests/test_rando.py` unless marked)

### 8.1 The fill

An **assumed fill** on lane L's sweep: the needed items are the pool items some requirement of the world names
(`W.deps` over every edge, both heroes) with Graham's souls and the books, as many copies of each as the logic can
need (section 2). One item at a time (all its needed copies at once), in a random order, they go to random empty
**canisters** that the sweep reaches from **every offered
start** while holding the start items and every needed item not yet placed; never behind the point of no return,
never at a drop. Then Graham's souls' second copies go to random drops before the point of no return, and the rest
of the pool to the other locations. Then the **sweep self-test**: from each start, lane L's sweep with the seed's swap
rule must reach Chaos and collect every needed copy, none may lie behind the point of no return or at a drop, and
the goal must still be reached with every drop ignored; otherwise the generator stops with an error.

### 8.2 Starting items

Randovania's Fusion layouts start with the Level 0 keycard (lane L's test layouts): every seed does. Soma starts with
Grave Keeper (a setting).

### 8.3 Settings (`tools/rando/gen/settings.py`; a settings file gives only what it changes)

| Key | Default | Values |
|---|---|---|
| `crossings` | `{"version": 1, "preset": "default", "pairing": "cross-first"}` | lane X's options (section 5), or a fixed link table |
| `metroids` | 5 (the lead, 2026-11-21) | 0-20 scattered; go mode needs every one and the vampire Metroid behind Graham (lane V, 2026-11-27: 5 chosen, 6 in all; `m14-vampire-metroid.md`) |
| `swap` | `"save_rooms"` | `save_rooms` (byte 1) or `never` (byte 0) |
| `starts` | `["samus", "soma"]` | the heroes the character select offers |
| `start_items` | Soma: Grave Keeper | each hero's items from New |
| `chaos_ring` | `"rare"` (1 in 32) | rare, never, always |
| `logic` | `{}` | lane L's world options, passed through (`drops` is always on) |
| `compass` | `true` (a Reading of the lead's 2026-11-22 answer; lane CP) | the number beside each hero's HP; decides nothing of the fill (`m15-compass.md`) |
| `castle_palette` | `"aria"` (batch 8, lane P) | `"aria"` (Aria's own) or `"symphony"` (JonataGuitar's Symphony of the Colors v1.0, re-encoded); decides nothing of the fill (`m14-patcher.md` 13) |

### 8.4 Determinism, the seed code, the browser

- The output is fixed by (settings, seed, data version; the data version hashes the generator's own version string
  with its data files): every random stream is seeded from a hash of the three, and nothing depends on Python's hash
  order (the test runs the generator under two `PYTHONHASHSEED`s).
- **The data version hashes the placement-deciding code too** (R2 batch 3, the coordinating session's decision,
  2026-11-22; `m14-integration.md` 7.1). Beside `GENERATOR` and the data files it hashes, as bytes in sorted path
  order, every `.py` file directly in `tools/rando/gen` and `tools/rando/logic` and `tools/world_links.py` (which makes
  the seed's links), read from the package's own files (`data.source_texts()`; the web page ships them, since it
  imports them). So any change to the fill, the logic or the link generator changes every seed code, and a code always
  names the same placements within a release. **This replaces bumping `GENERATOR` by hand** (which a fill change of
  batch 3 had missed). Unit test `test_rando.TestOutput.test_data_version_hashes_the_sources`: one changed byte of
  `fill.py`'s text, in memory, changes the data version and the code's tag.
- **The seed code** (`AOF1-...`): base64url of a raw deflate of `[seed, the settings that differ from the defaults,
  the data tag]` with a 16-bit check. With default settings it is 27 characters (seed 1: `AOF1-KRmLNtSprtVRMkw1NlWKBQA`);
  a fixed link table in the settings makes it long (about 600 characters for `links-world.json`); lane X's options
  keep it short, the table being drawn from the seed. A code made with other data warns that the seed may differ.
- **For the web page** (the lead, 2026-11-21, relayed): the core (`tools/rando/gen/core.py` `generate(settings,
  seed, data)`, or `generate_json(settings_json, seed, texts)`) uses Python's standard library and lane L's logic only,
  no subprocess, no file; `tools/rando/gen/data.py` is the one loader (files by logical name; `load_texts` for a page
  that passes the texts).

### 8.5 Tests and their mutations (`make test-unit`, about 58 s of it; `AOF_RANDO_MUTATE=NAME` breaks one thing)

| Test | Proves | Mutation that fails it (VERIFIED, run) |
|---|---|---|
| `test_default_crossings_beatable_from_both_starts` | the default crossings, 6 seeds with 6 different link tables, each beatable from both starts; presets vanilla, sectors and all; SeedSpec's table and X's settings; the seed code | `crossings_ignored` (the fill sees no crossings, the check does): seed 0 fails its sweep |
| `test_two_way_castle_crossings` | every linked castle end's boundary partner linked too, the links coupled, no linked end keeping its vanilla way (two seeds; R2, lane X2) | `neighbour_doors_open` (the linked neighbour doors' vanilla ways put back, R1's one-way neighbours) |
| `test_beatable_from_both_starts` | seeds beatable from both starts: by default, and where the starts differ (no way back from the castle's start to the ship, the worlds joined by `links-world.json`) | `one_start` (the fill checks only Samus's start): seed 1 fails its sweep from Soma's start |
| `test_point_of_no_return` | no needed item in the finale's locations (its pickups and its enemies' drops, L's `after_ponr`) | `ponr_ignored` (the fill may use them): seed 0 has needed items after the point of no return |
| `test_no_logic_item_at_a_drop` | the 110 drops are locations and hold items (not only souls), never a needed one (the books' second copies aside) | `drops_for_logic` (the fill may use drops): seed 0 has 35 needed items at drops and is unbeatable |
| `test_book_souls_at_their_enemy_and_in_a_canister` | each book's soul is at the drop of the enemy it names, the text is "Soul (Enemy)", and a second copy is in a canister that the sweep collects | `book_soul_once` (no second copy): the books name no drop |
| `test_surplus_tanks_at_drops` | the needed copies are fewer than the pool's tanks; some of Samus's tanks sit at drops; the seed is beatable from each start with every drop ignored | `tanks_to_drops` (the needed tanks put at drops): seed 1 has 11 needed items at drops |
| `test_kicker_skeleton_in_the_pool` | Kicker Skeleton placed once; Grave Keeper Soma's from New | `kicker_start` (the old playtest start) |
| `test_foreign_items_go_to_their_owner` | every item written for its owner (L's), wherever it lies; `foreign` exactly for a hero's item in the other world | `route_to_collector` (written for the finding world's hero) |
| `test_swap_only_in_save_rooms` | with rule 0, seeds beatable without a swap: from Soma's start (seeds 0-2), and from both starts (seed 1); the byte | `swap_anywhere` (the fill's sweeps swap anywhere): seed 0 fails its sweep without swaps |
| `test_deterministic` | same inputs, same SeedSpec and spoiler (two hash seeds); another seed differs; the seed code's round trip and check | `nondeterministic` (the fill's stream unseeded) |
| `test_seedspec_schema` | SeedSpec matches section 11's schema (this document's block, compared); header, MARS's 23 + 103, books' text | (a removed field fails the checker) |
| `test_pool_and_placement` | the pool's 331 and the three second copies placed once each, nothing left out, 354 locations; Graham's souls one of each colour | |
| `test_browser_safe` | standard library and lane L's logic only, no subprocess, files opened only by the loader | |

## 9. Not done in R1 (for R2 or later)

- The patcher (R2). Hints other than the books, item messages, placement weighting, spheres in
  the spoiler. Plando. Archipelago.

## 10. The lead's answers (2026-11-21, "the generator's eight questions"), as built

1. **Kicker Skeleton goes back into the pool; Grave Keeper stays Soma's from New.** Built (`test_kicker_skeleton_in_the_pool`).
2. **Enemies can hold any item, at Aria's drop rates; a soul the logic needs is in a canister.** Built on lane L's 110
   drop locations; the Reading for every needed item of either game is built too (`test_no_logic_item_at_a_drop`).
   The drop rate is the patcher's (the enemy's own, `ref`).
3. **Samus's kills in the castle give drops, souls to Soma's inventory.** The logic's part is lane L's (who reaches a
   drop); the game's is lane F's. The generator writes the owner (`test_foreign_items_go_to_their_owner`).
4. **The souls equipped by whichever hero is active; either hero may win Graham.** Built in lane L's world (b283e27);
   rule 0 works from either start (section 3).
5. **The books are the only hints; each Graham soul also in a canister.** Built (`test_book_souls_at_their_enemy_and_in_a_canister`).
6. **The Ice Beam stays.** As built.
7. **Five Metroids by default.** As built.
8. **Keycards, Metroids and books are shared** (owner "world"). As built (lane L's owner).

Notes for the lead (not questions until asked):

- A. Only the copies the logic can need go to canisters (the coordinating session's Reading, section 2): with the
  defaults 3 Missile Tanks, 8 Energy Tanks and no Power Bomb Tank; the rest may be at drops.
- B. The header's code `AOFE` still has to be checked unused (R2).

Open for the lead:

- C. **Crossing pairing:** lane X's `cross-first` (up to 16 station-castle pairs, the rest inside a game) or `any`
  (any legal pair). The generator has it as a setting with `cross-first` as the provisional default (section 5).

## 11. The schema

The JSON Schema (draft 2020-12) of SeedSpec version 1, as `tools/rando/gen/seedspec.py` holds it:

<!-- schema -->
```json
{
 "$schema": "https://json-schema.org/draft/2020-12/schema",
 "title": "AOF SeedSpec",
 "type": "object",
 "required": [
  "format",
  "version",
  "game",
  "header",
  "seed",
  "seed_code",
  "data_version",
  "graph",
  "settings",
  "swap_rule",
  "starts",
  "links",
  "goal",
  "chaos_ring",
  "left_out",
  "locations"
 ],
 "additionalProperties": false,
 "properties": {
  "format": {
   "const": "aof-seedspec"
  },
  "version": {
   "const": 1
  },
  "game": {
   "const": "Metroidvania: Aria of Fusion Randomizer"
  },
  "header": {
   "type": "object",
   "required": [
    "title",
    "game_code"
   ],
   "additionalProperties": false,
   "properties": {
    "title": {
     "type": "string",
     "pattern": "^[A-Z0-9 ]{1,12}$"
    },
    "game_code": {
     "type": "string",
     "pattern": "^[A-Z0-9]{4}$"
    }
   }
  },
  "seed": {
   "type": "integer",
   "minimum": 0
  },
  "seed_code": {
   "type": "string",
   "pattern": "^AOF1-[A-Za-z0-9_-]+$"
  },
  "data_version": {
   "type": "string",
   "pattern": "^[0-9a-f]{16}$"
  },
  "graph": {
   "type": "string"
  },
  "settings": {
   "type": "object"
  },
  "swap_rule": {
   "type": "integer",
   "minimum": 0,
   "maximum": 255
  },
  "starts": {
   "type": "object",
   "required": [
    "select"
   ],
   "additionalProperties": false,
   "properties": {
    "select": {
     "type": "array",
     "items": {
      "enum": [
       "samus",
       "soma"
      ]
     },
     "minItems": 1
    },
    "samus": {
     "$ref": "#/$defs/start"
    },
    "soma": {
     "$ref": "#/$defs/start"
    }
   }
  },
  "links": {
   "type": "object",
   "required": [
    "rules",
    "links"
   ],
   "additionalProperties": false,
   "properties": {
    "rules": {
     "const": "world"
    },
    "crossings": {
     "type": "object"
    },
    "links": {
     "type": "array",
     "items": {
      "type": "object",
      "required": [
       "exit",
       "arrival"
      ],
      "additionalProperties": false,
      "properties": {
       "exit": {
        "type": "string"
       },
       "arrival": {
        "type": "string"
       }
      }
     }
    },
    "kinds": {
     "type": "object",
     "additionalProperties": {
      "type": "integer"
     }
    }
   }
  },
  "goal": {
   "type": "object",
   "required": [
    "graham",
    "metroids",
    "point_of_no_return",
    "end"
   ],
   "additionalProperties": false,
   "properties": {
    "graham": {
     "type": "object",
     "required": [
      "souls",
      "books"
     ],
     "additionalProperties": false,
     "properties": {
      "souls": {
       "type": "object",
       "required": [
        "red",
        "blue",
        "yellow"
       ],
       "additionalProperties": false,
       "properties": {
        "red": {
         "$ref": "#/$defs/goal_soul"
        },
        "blue": {
         "$ref": "#/$defs/goal_soul"
        },
        "yellow": {
         "$ref": "#/$defs/goal_soul"
        }
       }
      },
      "books": {
       "type": "array",
       "minItems": 3,
       "maxItems": 3,
       "items": {
        "type": "object",
        "required": [
         "book",
         "colour",
         "text"
        ],
        "additionalProperties": false,
        "properties": {
         "book": {
          "type": "string"
         },
         "colour": {
          "enum": [
           "red",
           "blue",
           "yellow"
          ]
         },
         "text": {
          "type": "string"
         }
        }
       }
      }
     }
    },
    "metroids": {
     "type": "object",
     "required": [
      "count",
      "required"
     ],
     "additionalProperties": false,
     "properties": {
      "count": {
       "type": "integer",
       "minimum": 0,
       "maximum": 21
      },
      "required": {
       "type": "integer",
       "minimum": 0,
       "maximum": 21
      },
      "vampire": {
       "type": "string"
      }
     }
    },
    "point_of_no_return": {
     "const": "destruct"
    },
    "end": {
     "const": "chaos"
    }
   }
  },
  "chaos_ring": {
   "type": "boolean"
  },
  "left_out": {
   "type": "array",
   "items": {
    "type": "object",
    "required": [
     "hero",
     "kind",
     "name",
     "id"
    ],
    "additionalProperties": false,
    "properties": {
     "hero": {
      "enum": [
       "samus",
       "soma",
       "world"
      ]
     },
     "kind": {
      "type": "string"
     },
     "name": {
      "type": "string"
     },
     "id": {
      "type": "string"
     },
     "mars": {
      "type": "string"
     }
    }
   }
  },
  "compass": {
   "type": "object",
   "required": [
    "on",
    "locations"
   ],
   "additionalProperties": false,
   "properties": {
    "on": {
     "type": "boolean"
    },
    "locations": {
     "type": "array",
     "items": {
      "type": "string"
     }
    }
   }
  },
  "locations": {
   "type": "array",
   "items": {
    "type": "object",
    "required": [
     "id",
     "world",
     "label",
     "ref",
     "item",
     "foreign"
    ],
    "additionalProperties": false,
    "properties": {
     "id": {
      "type": "string"
     },
     "world": {
      "enum": [
       "fusion",
       "aria"
      ]
     },
     "label": {
      "type": "string"
     },
     "ref": {
      "type": "object"
     },
     "item": {
      "type": "object",
      "required": [
       "hero",
       "kind",
       "name",
       "id"
      ],
      "additionalProperties": false,
      "properties": {
       "hero": {
        "enum": [
         "samus",
         "soma",
         "world"
        ]
       },
       "kind": {
        "type": "string"
       },
       "name": {
        "type": "string"
       },
       "id": {
        "type": "string"
       },
       "mars": {
        "type": "string"
       }
      }
     },
     "foreign": {
      "type": "boolean"
     }
    }
   }
  }
 },
 "$defs": {
  "start": {
   "type": "object",
   "required": [
    "arrival",
    "items"
   ],
   "additionalProperties": false,
   "properties": {
    "arrival": {
     "type": "string"
    },
    "items": {
     "type": "array",
     "items": {
      "type": "object",
      "required": [
       "hero",
       "kind",
       "name",
       "id"
      ],
      "additionalProperties": false,
      "properties": {
       "hero": {
        "enum": [
         "samus",
         "soma",
         "world"
        ]
       },
       "kind": {
        "type": "string"
       },
       "name": {
        "type": "string"
       },
       "id": {
        "type": "string"
       },
       "mars": {
        "type": "string"
       }
      }
     }
    }
   }
  },
  "goal_soul": {
   "type": "object",
   "required": [
    "soul",
    "location",
    "drop",
    "holder"
   ],
   "additionalProperties": false,
   "properties": {
    "soul": {
     "type": "string"
    },
    "location": {
     "type": "string"
    },
    "drop": {
     "type": "string"
    },
    "holder": {
     "type": "string"
    }
   }
  }
 }
}
```
