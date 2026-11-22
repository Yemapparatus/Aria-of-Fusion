# M14: SeedSpec, the generator's contract to the patcher (round R1, lane G, 2026-11-21)

The combined randomizer ("Metroidvania: Aria of Fusion Randomizer", `m14-randomizer.md`) is split in two: the
**generator** (`tools/rando/gen/` and the CLI `tools/rando/__main__.py`, this lane) turns settings and a seed into **SeedSpec**, a JSON document saying what
the image must hold; round R2's **patcher** turns SeedSpec and the user's two ROMs into the image. This document is
SeedSpec's definition (its JSON Schema is section 11, and is the generator's own: `tools/rando/gen/seedspec.py` SCHEMA,
checked equal by `tools/tests/test_rando.py`), the logic graph interface the generator reads (section 7, for lane L),
and the generator as built. The lead's decisions are `00-lead-directives.md`, the 2026-11-21 entries.

```sh
python3 -m tools.rando generate --seed N [--settings FILE] [--out DIR] [--graph FILE]  # -> DIR/seedspec.json, spoiler.txt
python3 -m tools.rando generate --code CODE [--out DIR]       # the same from a shared seed code
python3 -m tools.rando code --seed N [--settings FILE]        # print the seed code
```

`DIR` defaults to `build/rando/<seed>/` (git-ignored). Without `--graph` the generator runs on its stub graph
(section 7.3). VERIFIED (run): seeds 1-9 on the stub graph, with the vanilla crossings and with
`crossings/links-world.json`, each about 0.15 s, beatable from both starts.

## 1. The top level

| Field | What |
|---|---|
| `format`, `version` | `"aof-seedspec"`, `1` |
| `game` | `"Metroidvania: Aria of Fusion Randomizer"` (the lead, 2026-11-21) |
| `header` | `{"title": "AOF RANDO", "game_code": "AOFE"}`: the GBA header's 12-character title and 4-character code (the lead, 2026-11-21). The directive says the code is checked unused by any released game before it is used: that check is R2's, not done here (ASSUMED free) |
| `seed`, `seed_code` | the seed and the seed code (section 8.4) |
| `data_version` | a hash of the generator's data files (`tools/rando/gen/data.py`): the output is fixed by (settings, seed, data version) |
| `graph` | which logic graph made it (the stub's or lane L's `source` line) |
| `settings` | the full settings, defaults included (section 8.3) |
| `swap_rule` | lane S's swap-rule byte, written into the image as is: **0 = never, 1 = save rooms** (the default; the ship counts as one); 2-255 kept for later rules. The field is named after the byte: lane S's `kernel_swap_rule_byte`, which `build_combined.py --swap-rule never|save-rooms` sets and `combined.json` reports as `swap_rule` (`lane-S-R1.md`) |
| `starts` | `select`: the heroes the character select offers (default both); per hero its `arrival` (an arrival record of `crossings/*.json`: `fusion/md-docking-bay-ship` for Samus at her ship, `aria/castle-start-00-00` for Soma at the castle's start; the lead: "Samus will spawn Samus at her ship and Soma will spawn Soma at the castle") and `items` owned from New |
| `links` | the link table in `crossings/README.md`'s form, `{"rules": "world", "links": [{"exit", "arrival"}]}`; empty with the vanilla crossings |
| `goal` | section 4 |
| `chaos_ring` | whether this seed holds the Chaos Ring (drawn in 1 seed in 32; the lead, 2026-11-21) |
| `locations` | every location of both worlds, each with its item (section 2) |

## 2. Locations and items

Each location: `{"id", "world", "ref", "item", "foreign"}`.

- **`ref` says where the patcher writes.** The Fusion half is named **as MARS's patcher names it** (its
  `locations.json`, copied to `third_party/mars/mf-locations.json` under the lead's rule of 2026-11-21), so R2 can
  hand the native ones straight to MARS's writes:
  - a major location: `{"engine": "fusion", "mars": "major", "source": "ARACHNUS"}` (MARS's `valid_sources`);
  - a minor location: `{"engine": "fusion", "mars": "minor", "area": 0, "room": 7, "block_x": 13, "block_y": 14}`.
  The castle's are the graph's: on the stub, a room pickup by Fuse's key and room entity record (vanilla address,
  `{"engine": "aria", "entity": "0x085109D8", "fuse": "item_00"}`), and an enemy's drop by the soul it drops in
  vanilla (`{"engine": "aria", "enemy_soul": "Biphron"}`). **Lane L and R2 to agree** the castle's naming (section 10).
- **`item` names the item by its owner and the owner's own words** (lane F's proposal, `lane-F-R1.md` 4):
  `{"hero": "samus", "kind": "ability", "name": "Hi-Jump", "mars": "HI_JUMP"}` (Samus's names as
  `tools/samus_pickups.py` UPGRADES spells them, plus MARS's item name), `{"hero": "soma", "kind": "red soul",
  "name": "Skeleton"}` (Aria's own names; kinds item, weapon, armor, red/blue/yellow/ability soul, special), and
  `{"hero": null, "kind": "nothing", "name": "Nothing"}` (an enemy whose drop holds nothing).
- **`foreign`** is true when the item's owner is not the location's world's native hero (Samus on the station, Soma
  in the castle). The owner gets it, whoever picks it up (the lead, 2026-11-21); lane F builds that in the game.

**The pool** (`tools/rando/gen/data/pool.json`, `tools/rando/gen/items.py`), one for both games: Samus's 18 upgrades (MARS's
17 plus the Ice Beam), MARS's four security levels (its `LEVEL_1`-`LEVEL_4` items), the MARS base's tanks (20 Energy,
49 Missile, 32 Power Bomb) and `metroids` Infant Metroids; Soma's round-6 pool as `seeds/soma-pickups.json` gives it
(every soul once, the charged swing, the castle's weapons, armour and items with the Hard Mode and Boss Rush things,
Valmanway among them), the Chaos Ring in place of a Mana Prism when drawn. VERIFIED (`test_pool_and_placement`): 330
items with the defaults (Samus 128, Soma 202 after his two start souls), each placed exactly once; spare locations
get the filler (a Potion), drops with no soul left give nothing.

## 3. Swaps and starts

- A swap happens only where `swap_rule` allows: with 1, in a save room of either game, the ship and the save rooms
  of the escape and of the finale included (the lead, 2026-11-21). The generator's search never swaps elsewhere.
- **Every seed is beatable from each start the character select offers** (both, by default): the fill checks both.
- `swap_rule` 0 with the default goal: Graham must be beaten by Soma with the souls equipped (the stub's reading, 10
  below), so a Samus start can then never finish; the generator refuses such settings ("cannot be beaten from
  samus's start even with every item"). VERIFIED (run, the mini world of the tests).

## 4. The goal

`goal`: `graham` (`souls`: one red, one blue, one yellow, each `{"soul", "location", "holder"}`; `books`: Ancient Books
1-3 for red, blue, yellow, each with its `text`), `metroids` (`count`, `required`: equal, "find every Metroid"),
`point_of_no_return` (`"destruct"`), `end` (`"chaos"`).

- **Graham's three souls are rolled per seed** among that colour's souls of the pool (not a start soul).
- **The books' text** is the soul and, in brackets, its holder, as Fuse's randomizer shows it (the lead's example,
  "Gladiator (Biphron)"): the holder is the location's `holder` name (an enemy for a drop, the boss or the area for a
  station spot, the area for a castle pickup). The text's length limit is the patcher's to check (question 10.5).
- **The order:** Graham defeated with the books and souls, and every Metroid, in either order; then go mode (the
  mimic), the destruct sequence, the Omega, the ship, the sealed room before Julius, Julius, the Chaotic Realm, Chaos.
- **The point of no return:** after the destruct sequence only the finale's regions can be reached. The generator
  places **no progression item behind it**, and its goal check reaches Chaos with the inventories as they were at
  the destruct sequence (the directive's Reading).

## 5. The crossings

Settings `crossings`: `{"mode": "vanilla"}` (every end keeps its vanilla door; the worlds meet at the ship and the
castle's start, both ways) or `{"mode": "links", "links": [...]}` (a link table; the CLI also takes `"path"` to a
links file and embeds its links). Lane X's link options (`lane-X-R1.md`: `{"version": 1, "preset": "vanilla|sectors|default|all", "groups", "pairing", "keep_vanilla", "seed"}`, made by `tools/world_links.py` `gen_options`) replace these when X's branch is merged; until then the default is vanilla, as the brief says. For the web page, X's generator must then run from a data file of the ends (no ROM, no `build/`), as the stub's `stub-ends.json` does (asked in `lane-G-R1.md`).
A linked end leads into the other end's region with both ends' requirements; its vanilla way out is gone (an Aria
end's neighbour door still leads into the transition room, `world_links.py` W8).

## 6. The spoiler log

`spoiler.txt`: the seed, its code and settings; the goal (the books' text and where each soul is); the link table;
for each start a way through in spheres (what can be had once the sphere before is had, with the hero who takes it);
then every location by region, foreign items marked, the finale's regions marked as after the point of no return.

## 7. The logic graph (format `aof-logic/1`): the interface lane L's graph meets

### 7.1 The document

```json
{"format": "aof-logic/1", "source": "one line naming where it came from",
 "defs":      {"samus": {"name": EXPR}, "soma": {"name": EXPR}},
 "regions":   {"ID": {"world": "fusion|aria", "name": "...", "save": false, "finale": false}},
 "edges":     [{"from": "ID", "to": "ID", "req": REQ}],
 "locations": {"ID": {"region": "ID", "req": REQ, "kind": "major|minor|item|drop", "name": "...", "holder": "...",
                      "ref": {}, "accepts": ["red soul"]}},
 "events":    {"graham": {"region": "ID", "req": REQ}},
 "ends":      {"KEY": {"exit": "fusion/...", "arrival": "fusion/...", "region": "ID", "vanilla_to": "ID or null",
                       "vanilla_req": REQ, "leave": REQ, "arrive": REQ, "linkable": true}},
 "starts":    {"samus": {"region": "ID", "arrival": "fusion/md-docking-bay-ship"}, "soma": {...}},
 "goal":      {"graham": "graham", "mimic": {"region": "ID", "req": REQ}, "finale_entry": "ID",
               "end": {"region": "ID", "req": REQ}}}
```

- **`save`**: a swap is allowed here under rule 1 (Fusion's save stations, Aria's save rooms, the ship).
- **`finale`**: after the point of no return. Only the finale's regions are reachable after the destruct sequence;
  no edge leads into them (the goal's `finale_entry` is entered by the destruct sequence itself).
- **REQ** is one EXPR for both heroes or `{"samus": EXPR, "soma": EXPR}` (a hero left out: never).
- **EXPR** (`tools/rando/gen/expr.py`): `true`, `false`, `"Name"` (the evaluating hero holds Name: **each hero's own
  inventory**, so a Samus item never counts for Soma), `{"has": "Name", "count": N, "of": "samus"}` (N may be the
  setting `"metroids"`; `of` reads one hero's inventory whoever is in play: a security level, a Metroid), `{"def":
  "name"}` (the evaluating hero's definition: one requirement, two capability tables), `{"event": "name"}`,
  `{"hero": "soma"}`, `{"goal_soul": "red"}` (Graham's rolled soul), `{"all": [...]}`, `{"any": [...]}`. No
  negation: every requirement grows with the inventory.
- **Items are named by their owner's words** as in section 2; a location's `accepts` (kinds) limits what it may hold
  (a drop: souls by default, setting `drops_hold`).
- **The goal block** says where Graham's event, the mimic and the finale are; the generator adds the lead's
  conditions itself: Graham's event also needs the three books and the three rolled souls (Soma's); the mimic also
  needs go mode (Graham's event and `metroids` Infant Metroids in Samus's inventory).
- **Ends** are the boundary ends of `tools/world_links.py` (its 66), so a link table applies to the graph: an end
  stands in `region`; unlinked, its way out is `vanilla_to` with `vanilla_req` (null: the graph's own edges carry the
  vanilla way); linked, it leads into the other end's `region` with `leave` and the other's `arrive`.

### 7.2 What G needs from lane L

The graph as above in one JSON file (the CLI's `--graph FILE`; the loader's data file `graph`), both heroes' requirements
on every edge and location, the save rooms marked, the finale's regions and the goal block. Lane L's draft API (`lane-L-R1.md`, 2026-11-21) differs in form: `tools/rando/logic/` with expressions `and`/`or`/`r`+`n`/`t` (G's `all`/`any`/`has`+`count`/`def`), ids such as `fusion.loc.0` and items such as `fusion.MorphBall` and `aria.803`, a third owner `world` (keycards, Metroids, books; G has them as Samus's and Soma's, as lane F names them), damage counts (`dmg`) and a `not`. G adapts with a converter when L's graph lands (R1's end or R2). **Two points to settle with L:** a `not` makes a requirement shrink as items are found, which an assumed fill cannot trust (G needs it removed or turned into a monotone bound), and the `world` owner against lane F's per-hero naming (a question for the lead, 10.9).

### 7.3 The stub graph (`tools/rando/gen/stub.py`)

Until lane L's graph is usable. **The station's requirements are ASSUMED** (invented to give the fill dependencies of
Fusion's shape: sectors behind elevators and tubes, security levels on four of them, Mega-X and the Wave Core-X with
Soma's charged swing and dive kick as `soma_logic.py` NEEDS has them). **The castle is Fuse's own logic**
(`third_party/fuse-logic/`) read with Soma's souls and Samus's equivalents (`tools/samus_random.py` EQUIV; Fuse's tokens
6xx, 7xx, 8xx checked against Aria's names in the user's ROM: VERIFIED); its areas hang off the castle's start, as
Fuse's requirements count from there (so a link into an Aria area does not remove a castle way: the stub is exact only
with the vanilla crossings). **The drops are spread over the castle's areas in turn** (ASSUMED: the stub does not
know each enemy's room) and taken by Soma only (ASSUMED, the safe side, question 10.3). The shapes are real: MARS's
127 station locations, Fuse's 118 castle ones, one drop per soul (119), the 66 ends, the ship and the castle's start
both ways, the finale (the escape, the Omega, the ship, the sealed room, Julius, the save room after him, the
Chaotic Realm, Chaos).

## 8. The generator as built (VERIFIED by `tools/tests/test_rando.py` unless marked)

### 8.1 The search

A state is (region, hero): the one body is there as that hero. A hero walks an edge it meets; where `swap_rule`
allows, the other hero takes over in place. An item taken goes into its **owner's** inventory. Phase 1 is the world
before the destruct sequence; the goal: some hero beats the mimic once go mode holds, then, from the finale's entry,
only the finale's regions, with the inventories frozen, some hero reaches Chaos.

### 8.2 The fill

An **assumed fill**: each progression item (one some requirement names, after Graham's souls are rolled), in a
random order, goes to a random empty location that **every offered start** reaches with all unplaced progression
items assumed; no progression item goes behind the point of no return. Then the drops get souls, the rest of the
pool the other locations, the filler what is left. Then the **sweep self-test**: from each start, everything
collectable is collected and the goal (through the point of no return to Chaos) must hold, every progression item
must be collected, and none may lie after the point of no return; otherwise the generator stops with an error.

### 8.3 Settings (`tools/rando/gen/settings.py`; a settings file gives only what it changes)

| Key | Default | Values |
|---|---|---|
| `crossings` | `{"mode": "vanilla"}` | vanilla, or links with a link table (lane X's options to come) |
| `metroids` | 5 (the MARS base's count) | 0-20; go mode needs every one |
| `swap` | `"save_rooms"` | `save_rooms` (byte 1) or `never` (byte 0) |
| `starts` | `["samus", "soma"]` | the heroes the character select offers |
| `start_items` | Soma: Grave Keeper, Kicker Skeleton | each hero's items from New (question 10.1) |
| `chaos_ring` | `"rare"` (1 in 32) | rare, never, always |
| `drops_hold` | `"souls"` | souls or any (question 10.2) |

### 8.4 Determinism, the seed code, the browser

- The output is fixed by (settings, seed, data version; the data version hashes the generator's own version string with its data files): every random stream is seeded from a hash of the three, and
  nothing depends on Python's hash order (the test runs the generator under two `PYTHONHASHSEED`s).
- **The seed code** (`AOF1-...`): base64url of a raw deflate of `[seed, the settings that differ from the defaults,
  the data tag]` with a 16-bit check. With default settings it is 27 characters (seed 1: `AOF1-rwmLNtSprtVRSrY0T1KKBQA`);
  a whole link table in the settings makes it long (about 600 characters for `links-world.json`), which lane X's
  options will shorten. A code made with other data warns that the seed may differ.
- **For the web page** (the lead, 2026-11-21, relayed): the core (`tools/rando/gen/core.py` `generate(settings, seed,
  data)`, or `generate_json(settings_json, seed, texts)`) uses Python's standard library only, no subprocess, no file;
  `tools/rando/gen/data.py` is the one loader (files by logical name; `load_texts` for a page that passes the texts).

### 8.5 Tests and their mutations (`make test-unit`; `AOF_RANDO_MUTATE=NAME` breaks one thing)

| Test | Proves | Mutation that fails it (VERIFIED, run) |
|---|---|---|
| `test_beatable_from_both_starts` | 12 seeds of a world whose starts differ (Soma's castle side reaches the station only over Samus's Bridge), and 3 stub seeds, beatable from both starts | `one_start` (the fill checks only Samus's start): seed 6 fails its sweep from Soma's start |
| `test_point_of_no_return` | no progression item in the finale's locations; Swim Soul left in the Chaotic Realm makes Chaos unreachable, collected before it does not | `ponr_ignored` (the fill may use the finale's locations): seed 1 fails its sweep (a progression item after the point of no return) |
| `test_foreign_items_go_to_their_owner` | Soma picking up Samus's item fills her inventory, not his; with rule 1 she uses it after a swap; SeedSpec's owners and `foreign` flags | `route_to_collector` (an item goes to whoever takes it): Samus's inventory stays empty |
| `test_swap_only_in_save_rooms` | no swap outside a save room; a swap in the save room next door; none with rule 0; the byte 0/1; a misspelled item name in a graph is refused | `swap_anywhere` (the search swaps anywhere) |
| `test_deterministic` | same inputs, same SeedSpec and spoiler (two hash seeds); another seed differs; the seed code round trip and its check | `nondeterministic` (the fill's stream unseeded) |
| `test_seedspec_schema` | SeedSpec matches section 11's schema (this document's block, compared); header, swap byte, books' text | (a removed field fails the checker) |
| `test_pool_and_placement` | every pool item placed once; drops hold souls; Graham's souls one of each colour; the pool's 330 | |
| `test_browser_safe` | standard library only, no subprocess, files opened only by the loader and the CLI | |

## 9. Not done in R1 (for R2 or later)

- Lane L's graph (the generator runs on the stub; section 7.3), lane X's link options, the patcher (R2).
- Hints other than the books, item messages, placement weighting (progression early or late), a minimal-spoiler
  playthrough. Plando. Archipelago.

## 10. Readings and questions for the lead

1. **Soma's start items.** The playtest seed starts him with Grave Keeper (the lead, 2026-11-18, "by default") and
   Kicker Skeleton (2026-11-20, "for now so I can experiment"). The default keeps both; should the randomizer put
   Kicker Skeleton back in the pool?
2. **What an enemy's drop may hold.** "One pool" is read as: souls go anywhere, and an enemy drops only a soul (or
   nothing), as Aria's enemies do (`drops_hold: souls`); `any` lets a drop hold any item (a Fusion upgrade too).
   Which? And should a progression soul's drop be certain (Aria's drops are by chance)?
3. **Who takes a drop.** The stub lets only Soma take an enemy's soul (the safe side). Can Samus's kills in the castle
   give a soul (to Soma's inventory, as a foreign item)?
4. **Graham as Samus.** "Defeat Graham with them equipped": the stub lets only Soma win Graham's event (the souls are
   equipped by him). May Samus defeat Graham for the goal when Soma holds the souls and books? (With swap rule 0, a
   Samus start then cannot finish.)
5. **The books' text** may be long ("Gladiator (Sector 5 room 12)"); the box's limit is R2's to measure. Holder
   names for station spots and castle pickups (the boss, the area, or the room)?
6. **The Ice Beam** is in Samus's pool (as in her castle playtest seed) though MARS's vanilla locations do not hold
   it: keep it?
7. **The Metroid count's default** is 5, the MARS base's (4 required there): "every Metroid" makes the required count
   the count. Another default?
8. **The header's code** `AOFE`: the check that no released game uses it is still to do (R2).
9. **Whose are the keycards, the Metroids and the books?** Lane F names them as Samus's (keycards, Metroids) and Soma's (books); lane L's draft makes them the world's, shared. For the logic both work (the generator reads them by owner whoever is in play); for the pickup message and the menus it is the lead's call.
10. **Swap rule 0 (never)** with the default goal can only be offered with Soma's start alone (3 above).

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
       "maximum": 20
      },
      "required": {
       "type": "integer",
       "minimum": 0,
       "maximum": 20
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
  "locations": {
   "type": "array",
   "items": {
    "type": "object",
    "required": [
     "id",
     "world",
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
     "ref": {
      "type": "object"
     },
     "item": {
      "type": "object",
      "required": [
       "hero",
       "kind",
       "name"
      ],
      "additionalProperties": false,
      "properties": {
       "hero": {
        "enum": [
         "samus",
         "soma",
         null
        ]
       },
       "kind": {
        "type": "string"
       },
       "name": {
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
       "name"
      ],
      "additionalProperties": false,
      "properties": {
       "hero": {
        "enum": [
         "samus",
         "soma",
         null
        ]
       },
       "kind": {
        "type": "string"
       },
       "name": {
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
    "holder": {
     "type": "string"
    }
   }
  }
 }
}
```
