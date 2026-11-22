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
e12e606) a seed with the default settings takes about 6 s and is beatable from both starts; one from Soma's start
alone with swaps off about 1.3 s.

## 1. The top level

| Field | What |
|---|---|
| `format`, `version` | `"aof-seedspec"`, `1` |
| `game` | `"Metroidvania: Aria of Fusion Randomizer"` (the lead, 2026-11-21) |
| `header` | `{"title": "AOF RANDO", "game_code": "AOFE"}`: the GBA header's 12-character title and 4-character code (the lead, 2026-11-21). The directive says the code is checked unused by any released game before it is used: that check is R2's (ASSUMED free) |
| `seed`, `seed_code` | the seed and the seed code (section 8.4) |
| `data_version` | a hash of the generator's version and its data files (`tools/rando/gen/data.py`, lane L's documents included): the output is fixed by (settings, seed, data version) |
| `graph` | which logic made it |
| `settings` | the full settings, defaults included (section 8.3) |
| `swap_rule` | lane S's swap-rule byte, written into the image as is: **0 = never, 1 = save rooms** (the default; the ship counts as one); 2-255 kept for later rules. Named after the byte: lane S's `kernel_swap_rule_byte`, which `build_combined.py --swap-rule never|save-rooms` sets and `combined.json` reports as `swap_rule` (`lane-S-R1.md`) |
| `starts` | `select`: the heroes the character select offers (default both); per hero its `arrival` (`fusion/md-docking-bay-ship`: Samus at her ship; `aria/castle-start-00-00`: Soma at the castle's start; the lead: "Samus will spawn Samus at her ship and Soma will spawn Soma at the castle") and the `items` owned from New (his and the world's) |
| `links` | the link table in `crossings/README.md`'s form, `{"rules": "world", "links": [{"exit", "arrival"}]}`; empty with the vanilla crossings |
| `goal` | section 4 |
| `chaos_ring` | whether this seed holds the Chaos Ring (drawn in 1 seed in 32; the lead, 2026-11-21) |
| `souls_at_enemies` | the souls no requirement names, left with their own enemies (section 2) |
| `left_out` | restoratives left out because the pool outnumbers the locations (section 2) |
| `locations` | every location of both worlds, each with its item |

## 2. Locations and items

Each location: `{"id", "world", "label", "ref", "item", "foreign"}`, for all 244 of lane L's locations (126 on the
station, Randovania's; 118 in the castle, Fuse's).

- **`id` and `label`** are lane L's (`fusion.loc.<Randovania pickup index>`, `aria.loc.item_XX`).
- **`ref` says where the patcher writes** (lane L's, `m14-logic.md`): the station's **as MARS's patcher names them**,
  so R2 hands the native ones straight to MARS's writes: `{"engine": "fusion", "mars": "major", "source":
  "ARACHNUS"}` (23) or `{"engine": "fusion", "mars": "minor", "area": 0, "room": 7, "block_x": 13, "block_y": 14}`
  (103) (VERIFIED, `test_seedspec_schema`); the castle's by its room entity record (vanilla address) and Fuse's key,
  `{"engine": "aria", "entity": "0x085109D8", "fuse": "item_00"}`.
- **`item`** names the item by its owner and the owner's own words, with lane L's id: `{"hero": "samus", "kind":
  "ability", "name": "Hi-Jump", "id": "fusion.Hi-Jump", "mars": "HI_JUMP"}` (Samus's names as `tools/samus_pickups.py`
  UPGRADES spells them, plus MARS's item name), `{"hero": "soma", "kind": "red soul", "name": "Skeleton", "id":
  "aria.502"}` (Aria's own names; the id is Fuse's code, `type << 8 | index`), `{"hero": "world", "kind": "keycard",
  "name": "Level 2", ...}`. **`hero` is lane L's owner**: Samus's, Soma's, or the world's for the security levels, the
  Infant Metroids and the Ancient Books (L's Reading, question 10.9; lane F's proposal named them Samus's and Soma's).
- **`foreign`**: a hero's item in the other hero's world (a world item never is). The owner gets it, whoever picks it
  up (the lead, 2026-11-21); lane F builds that in the game.

**The pool** (`tools/rando/gen/data/pool.json`, `tools/rando/gen/items.py`), one for both games: Samus's 18 upgrades
(MARS's 17 and the Ice Beam), MARS's four security levels, the MARS base's tanks (20 Energy, 49 Missile, 32 Power
Bomb) and `metroids` Infant Metroids; Soma's round-6 pool as `seeds/soma-pickups.json` gives it (every soul once,
the charged swing, the castle's weapons, armour and items with the Hard Mode and Boss Rush things, Valmanway among
them), the Chaos Ring in place of a Mana Prism when drawn: 330 items with the defaults (Samus 128, Soma 202 after his
two start souls) for 244 locations. So:

- **Souls no requirement of the world names stay with their own enemies** (`souls_at_enemies`, 74 with seed 1): lane
  L's world has no enemy-drop locations, and a soul the logic never asks for needs no place. Every soul the logic
  names (and Graham's three) is placed. **Reading**, question 10.2.
- **Restoratives are left out** when the rest still outnumbers the locations (`left_out`, 12 with seed 1).
- Spare locations, if any, get the filler (a Potion). VERIFIED (`test_pool_and_placement`): every pool item is
  placed once, at its enemy, or left out.

## 3. Swaps and starts

- A swap happens only where `swap_rule` allows: with 1, in a save room of either game, the ship and the finale's
  save rooms included (the lead, 2026-11-21). The generator's fill and self-test sweep with the seed's own rule.
- **Every seed is beatable from each start the character select offers** (both, by default): the fill checks both.
- With `swap_rule` 0, Samus alone cannot win (Graham is Soma's in lane L's world), so rule 0 needs `starts:
  ["soma"]`; the generator refuses otherwise ("cannot be beaten from samus's start even with every item"). Soma alone
  can win (VERIFIED: seeds 0-4).

## 4. The goal

`goal`: `graham` (`souls`: one red, one blue, one yellow, each `{"soul", "location", "holder"}`; `books`: Ancient Books
1-3 for red, blue, yellow, each with its `text`), `metroids` (`count`, `required`: equal, "find every Metroid"),
`point_of_no_return` (`"destruct"`), `end` (`"chaos"`).

- **Graham's three souls are rolled per seed** among that colour's souls of the pool (not a start soul) and handed to
  lane L's world (`graham_souls`), whose Graham event asks for them and the books.
- **The books' text** is the soul and, in brackets, its holder, as Fuse's randomizer shows it (the lead's example,
  "Gladiator (Biphron)"): the holder is the location's boss (`boss_hint_name`) or its room (the label before " - ").
  Its length limit is the patcher's to check (question 10.5).
- **The order:** Graham defeated with the books and souls, and every Metroid, in either order; then go mode (the
  mimic), the destruct sequence, the Omega, the ship, the sealed room before Julius, Julius, the Chaotic Realm, Chaos
  (lane L's goal).
- **The point of no return:** after the destruct sequence only lane L's `after_ponr` nodes can be reached. The
  generator places **no progression item behind it** (the castle's three: `aria.loc.item_70`, `_71`, `_72`), so the
  finale is reached with what was collected before the destruct sequence (the directive's Reading). Lane L's sweep
  itself would also collect items behind it; the self-test refuses any progression item there.

## 5. The crossings

Settings `crossings`: `{"mode": "vanilla"}` (every end keeps its vanilla door; the worlds meet at the ship and the
castle's start, both ways) or `{"mode": "links", "links": [...]}` (a link table, handed to lane L's world; the CLI also
takes `"path"` to a links file and embeds its links). Lane X's link options (`lane-X-R1.md`: `{"version": 1, "preset":
"vanilla|sectors|default|all", "groups", "pairing", "keep_vanilla", "seed"}`, made by `tools/world_links.py`
`gen_options`) replace these when X's branch is merged; until then the default is vanilla, as the brief says. For the
web page, X's generator must then run from a data file of the ends (no ROM, no `build/`) (asked in `lane-G-R1.md`).

## 6. The spoiler log

`spoiler.txt`: the seed, its code and settings; the goal (the books' text and where each soul is); the link table;
for each start the progression items in the order lane L's sweep collects them; the souls left with their enemies and
the restoratives left out; then every location with its item, foreign items and the finale's locations marked.

## 7. On lane L's world

The generator calls lane L's `load_world(settings, links, docs)` (the documents come through the generator's one
loader, so a web page passes them in), `sweep(W, placement, start_hero, starting, swap)` and `W.owner`, `W.deps`,
`W.edge_req`, `W.locations`, `W.after_ponr`. It has no search of its own (the coordinating session: one sweep). Its
own setting `logic` passes lane L's options through (`resources`, `energy`, `fusion_damage`, `ammo`, `aria_pairs`,
`ship_to_castle`, `castle_to_ship`). What it would like from L (`lane-G-R1.md`):

- `W.owner` gives None for an Aria code its tables do not name (a weapon, most souls); the generator reads that as
  Soma's, as `m14-logic.md` says.
- Enemy-drop locations, if the lead wants every soul placed (question 10.2).
- A way to ask the sweep for spheres (what each round of collection adds), for a better spoiler.

## 8. The generator as built (VERIFIED by `tools/tests/test_rando.py` unless marked)

### 8.1 The fill

An **assumed fill** on lane L's sweep: the progression items are the pool items some requirement of the world names
(`W.deps` over every edge, both heroes) with Graham's souls and the books. One item at a time (all copies of a tank
at once), in a random order, they go to random empty locations that the sweep reaches from **every offered start**
while holding the start items and every progression item not yet placed; never behind the point of no return. Then
the rest of the pool goes to the other locations. Then the **sweep self-test**: from each start, lane L's sweep with
the seed's swap rule must reach Chaos and collect every progression item, and none may lie behind the point of no
return; otherwise the generator stops with an error.

### 8.2 Starting items

Randovania's Fusion layouts start with the Level 0 keycard (lane L's test layouts): every seed does. Soma's start
souls are a setting (question 10.1).

### 8.3 Settings (`tools/rando/gen/settings.py`; a settings file gives only what it changes)

| Key | Default | Values |
|---|---|---|
| `crossings` | `{"mode": "vanilla"}` | vanilla, or links with a link table (lane X's options to come) |
| `metroids` | 5 (the MARS base's and Randovania's count) | 0-20; go mode needs every one |
| `swap` | `"save_rooms"` | `save_rooms` (byte 1) or `never` (byte 0) |
| `starts` | `["samus", "soma"]` | the heroes the character select offers |
| `start_items` | Soma: Grave Keeper, Kicker Skeleton | each hero's items from New (question 10.1) |
| `chaos_ring` | `"rare"` (1 in 32) | rare, never, always |
| `logic` | `{}` | lane L's world options, passed through |

### 8.4 Determinism, the seed code, the browser

- The output is fixed by (settings, seed, data version; the data version hashes the generator's own version string
  with its data files): every random stream is seeded from a hash of the three, and nothing depends on Python's hash
  order (the test runs the generator under two `PYTHONHASHSEED`s).
- **The seed code** (`AOF1-...`): base64url of a raw deflate of `[seed, the settings that differ from the defaults,
  the data tag]` with a 16-bit check. With default settings it is 27 characters (seed 1: `AOF1-ef2LNtSprtVRskw1NVaKBQA`);
  a whole link table in the settings makes it long (about 600 characters for `links-world.json`), which lane X's
  options will shorten. A code made with other data warns that the seed may differ.
- **For the web page** (the lead, 2026-11-21, relayed): the core (`tools/rando/gen/core.py` `generate(settings,
  seed, data)`, or `generate_json(settings_json, seed, texts)`) uses Python's standard library and lane L's logic only,
  no subprocess, no file; `tools/rando/gen/data.py` is the one loader (files by logical name; `load_texts` for a page
  that passes the texts).

### 8.5 Tests and their mutations (`make test-unit`, about 37 s of its 70; `AOF_RANDO_MUTATE=NAME` breaks one thing)

| Test | Proves | Mutation that fails it (VERIFIED, run) |
|---|---|---|
| `test_beatable_from_both_starts` | seeds beatable from both starts: by default, and where the starts differ (no way back from the castle's start to the ship, the worlds joined by `links-world.json`) | `one_start` (the fill checks only Samus's start): seed 0 fails its sweep from Soma's start |
| `test_point_of_no_return` | no progression item in the finale's three locations; they are exactly L's `after_ponr` ones | `ponr_ignored` (the fill may use them): seed 0 has progression items after the point of no return (2 on the final tree) |
| `test_foreign_items_go_to_their_owner` | every item written for its owner (L's), wherever it lies; `foreign` exactly for a hero's item in the other world | `route_to_collector` (written for the finding world's hero) |
| `test_swap_only_in_save_rooms` | with rule 0, seeds from Soma's start beatable by him alone; Samus alone cannot win, so the rule matters; the byte | `swap_anywhere` (the fill's sweeps swap anywhere): seed 0 fails its sweep without swaps |
| `test_deterministic` | same inputs, same SeedSpec and spoiler (two hash seeds); another seed differs; the seed code's round trip and check | `nondeterministic` (the fill's stream unseeded) |
| `test_seedspec_schema` | SeedSpec matches section 11's schema (this document's block, compared); header, MARS's 23 + 103, books' text | (a removed field fails the checker) |
| `test_pool_and_placement` | every pool item placed once, at its enemy or left out; the pool's 330; Graham's souls one of each colour | |
| `test_browser_safe` | standard library and lane L's logic only, no subprocess, files opened only by the loader | |

## 9. Not done in R1 (for R2 or later)

- Lane X's link options, the patcher (R2). Hints other than the books, item messages, placement weighting, spheres in
  the spoiler. Plando. Archipelago.

## 10. Readings and questions for the lead

1. **Soma's start items.** The playtest seed starts him with Grave Keeper (the lead, 2026-11-18, "by default") and
   Kicker Skeleton (2026-11-20, "for now so I can experiment"). The default keeps both; should the randomizer put
   Kicker Skeleton back in the pool?
2. **Souls at their enemies.** Lane L's world has no enemy-drop locations, so the 74 or so souls no requirement names
   stay with their own enemies (Aria's drops, by chance as in Aria), and the souls the logic needs are placed at item
   locations. Or should every soul be in the shuffle (then drops must become locations: lane L), and may a drop hold
   any item?
3. **Restoratives left out:** the pool outnumbers the 244 locations by about 12 even so; restoratives are dropped
   first. Acceptable, or should the castle's enemies' item drops become locations too?
4. **Graham as Samus.** "Defeat Graham with them equipped": only Soma wins Graham's event (lane L's world). May Samus
   defeat Graham when Soma holds the souls and books? (With swap rule 0, a Samus start then cannot finish.)
5. **The books' text** may be long ("Gladiator (Main Elevator Cache)"); the box's limit is R2's to measure. Holder
   names: the boss's name, else the room's (as now), or the area's?
6. **The Ice Beam** is in Samus's pool (as in her castle playtest seed) though MARS's vanilla locations do not hold
   it: keep it?
7. **The Metroid count's default** is 5 (MARS's base and Randovania's): "every Metroid" makes the required count the
   count. Another default?
8. **The header's code** `AOFE`: the check that no released game uses it is still to do (R2).
9. **Whose are the keycards, the Metroids and the books?** Lane L's Reading: the world's (either hero's pickup counts
   for both); lane F's proposal: Samus's and Soma's. SeedSpec writes L's owner. The lead's call.
10. **Swap rule 0 (never)** with the default goal can only be offered with Soma's start alone (section 3).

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
  "souls_at_enemies",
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
  "souls_at_enemies": {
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
