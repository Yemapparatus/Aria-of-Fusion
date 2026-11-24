# M14: the combined randomizer's logic, one graph for both games (lane L, round R1, 2026-11-21)

`m14-randomizer.md` packages L1 and L2. The code is `tools/rando/logic/`; the generator (lane G) reads it. Claims are
tagged VERIFIED (run or read in this session, said how), INFERRED or ASSUMED.

## 1. What there is

| Piece | File | Kind |
|---|---|---|
| Fusion's logic: Randovania's database, converted | `third_party/randovania-fusion/fusion-graph.json` (GPL-3.0, Randovania's contributors) | vendored JSON |
| Randovania's own Fusion test layouts, converted | `third_party/randovania-fusion/test-layouts.json` | vendored JSON |
| Aria's logic: Fuse's graph maps and rules, converted | `third_party/fuse-logic/aria-graph.json` (fusecv's, not relicensed) | vendored JSON |
| Fuse's maps and its own placements for 40 seeds | `third_party/fuse-logic/graph/*.graphml`, `golden-placements.json` | copies |
| The capability tables (section 6) | `tools/rando/logic/data/capabilities.json` | ours, made by `make_caps.py` |
| Aria's save rooms on Fuse's nodes (section 5.4) | `tools/rando/logic/data/aria-saves.json` | ours, made by `convert_aria.py` |
| `samus_random.py`'s seeds 1-12 and its answers | `tools/rando/logic/data/samus-random-seeds.json` | ours (test data) |
| Runtime: expressions, the joined world, the sweep | `expr.py`, `world.py`, `reach.py` | pure standard library |
| Build-time converters | `convert_fusion.py`, `convert_aria.py`, `make_caps.py` | tools |
| Tests | `tools/tests/test_rando_logic.py` (in `make test-unit`) | |

**Vendored, not regenerated at build time.** The coordinating session asked for it (the generator runs in the browser
under Pyodide and loads plain JSON), and it keeps `make test-unit` free of `ref/` and the ROMs. A test checks that the
committed JSON is what the converters make (the Fusion one when `ref/randovania` is fetched). VERIFIED (the test runs).

## 2. Ids

| What | Form | Example |
|---|---|---|
| node | `fusion:<region>/<area>/<node>` (Randovania's names), `aria:<area>/<node>` (Fuse's area and node text), `aria:save/<SS-RR>`, `goal:<name>` | `fusion:Main Deck/Docking Bay Hangar/Ship`, `aria:InnerCorridor/Door_1` |
| location | `fusion.loc.<Randovania pickup index>`, `aria.loc.item_XX` (Fuse's key) | `fusion.loc.100`, `aria.loc.item_23` |
| item | `fusion.<Randovania item>` (and `fusion.MissileTank`, `fusion.PowerBombTank`), `aria.<Fuse item code, hex>`, `aria.charged_swing` | `fusion.Hi-Jump`, `aria.803` (Malphas) |
| event | `fusion.event.<Randovania event>`, `aria.event.<Fuse trigger>`, `goal.<name>` | `fusion.event.SA-X`, `aria.event.grahm_beat` |
| template | `fusion.tpl.<Randovania template>`, `aria.skill.<Fuse skill>`, `aria.tpl.graham_souls`, `goal.<name>` | `aria.skill.swim` |
| setting | `fusion.trick.*`, `fusion.misc.*`, `fusion.setting.*`, `aria.flag.*`, `aria.setting.*` | `fusion.trick.WallJump` |
| crossing end | as `tools/world_links.py`: `fusion/<name>`, `aria/<name>` | `aria/bound-00-04-left` |

Fuse's item code is `type << 8 | index` (fuse-logic.md 3.3): red souls 0x501 + Aria's red index, blue 0x600 + index,
yellow 0x701 + index, ability 0x801 + index, weapons 0x300 + index (VERIFIED against Fuse's table: Giant Bat 602,
Malphas 803, Undine 701, Devil 612; and the names read from the user's ROM by `soma_pickups.names`).

Every item has an **owner**: `samus`, `soma` or `world`. The keycards, the Infant Metroids and the three Ancient
Books are the world's (either hero's pickup counts for both; the lead, 2026-11-21, confirming the Reading of this
document's first draft); everything else is its hero's, and a foreign pickup goes to the other hero (the lead,
2026-11-21).

## 3. The format

A graph document (`format: "aof-logic-graph"`, `version: 1`) has `nodes`, `edges`, `locations`, `items`, `derived`
(counts made of others: Missiles = 10 per launcher + 5 per tank once the launcher is held), `templates`, `settings`
(default values of the setting resources), `events` (event -> nodes), `start`, `victory`, `source`, and for Fusion
`saves`, `doors` (`"<area>/<door index>"` -> dock node) and `damage`.

An **edge** is `{"from", "to", "req"}`, one way; `kind` marks `dock` (Randovania's), `pair` (Fuse's door pairs),
`save`, `goal`, `ship`, `crossing`; `ponr: true` marks the point of no return. A **requirement** is JSON:

```text
true | false | {"and": [..]} | {"or": [..]}
{"r": ID, "n": N}             the count of ID is at least N (n: 1); "not": true for below N
{"dmg": ID, "n": N}           N damage of kind ID taken (Randovania's damage requirements)
{"t": TEMPLATE}               a named sub-expression
```

A node may carry `event` (set when reached), `locations` (through `W.locations[...]["node"]`), `save`, `heal`.

**Monotone.** Randovania's `negate` appears only on settings (misc resources: entrance and door-lock rando, Gerons'
balance, enemy rando) and Fuse's only on flags (`seq_br`, the level-1 option). A world decides every setting when it is
loaded (`expr.fold`), so what the sweep and a fill evaluate names only items, events, tricks and damage, and has no
`not`: a requirement never stops holding when something is found. VERIFIED (a test scans every expression).

**Locations for the patcher.** Each location has `kind` (Fusion: Randovania's `major`/`minor`; castle: `item`) and
`ref`: Fusion `{"engine": "fusion", "mars": "major", "source"}` or `{"engine": "fusion", "mars": "minor", "area",
"room", "block_x", "block_y"}`, matched by the converter against MARS's own `locations.json` (MARS_PATCHER: 23 of its 24
majors, all 103 minors, each once; VERIFIED). Two of Randovania's minors needed the area's room list: Zozoro Wine Cellar
(no room in its extra: room 15) and Animorphs Cache (Randovania 51, MARS 52). MARS's `ARC_DATA_2` has no Randovania
node. Castle `{"engine": "aria", "entity", "fuse"}` (the room entity record and Fuse's key).

**Enemy drops** (the lead, 2026-11-21: every enemy's drop is a location, always; a drop may hold any item of either game,
at Aria's own drop rate for that enemy; either hero's kill gives it): one location `aria.drop.0xNN` per enemy kind whose
record names a soul (110: Aria's enemy table at 0x080E9644, DSVEdit's fields, soul type and soul at +0x17/+0x18, its
rate at +0x12; VERIFIED read: no soul twice), `kind: "drop"`, **`chance: true`**, with the enemy id, its areas and rooms
(the room entity lists, type 1), its name (`enemy_name`: DSVEdit's list, MIT, `data/aria-enemy-names.json`; `W.enemy_names`
has all 113), the soul it drops (`vanilla`), `drop_rate` (that byte; what Aria makes of it is the
patcher's to keep) and `ref` `{"engine": "aria", "enemy", "soul"}`. Its node is reached, one way, from the Fuse node of
every room that places the enemy, attached as the save rooms are (5.4, INFERRED); defeating an ordinary enemy asks
nothing more (ASSUMED: Fuse's maps hold no enemy); a boss's room is its trigger node, whose own edges carry the fight's
skill. **Chance:** the sweep records what a drop holds (`res.chance`) but never counts it, and `spheres` does not hold it,
so the generator must put nothing the logic needs there (and a seed that did would be found unbeatable). Every one of the
110 is reached with everything (VERIFIED, test). Data: `tools/rando/logic/data/aria-drops.json`, made by
`convert_aria.py`; the setting `drops: false` leaves them out (tests only).

**Owners.** `W.owner(id)` is `soma` for any `aria.<hex code>` the tables do not name otherwise (weapons, armour, every
soul), so the generator's pool needs no list of them here.

## 4. Fusion: Randovania's database (L1)

Pinned at release **v12.0.0**, commit `f6634c913f5783e42a696d7a47acf79ef7994404` (2026-11-01), a blobless sparse clone
of `randovania/games/fusion/` and the Fusion tests in `ref/randovania/` (VERIFIED: `git log -1` there). The release
rather than main's head (019e875, 2026-11-20): main had 24 logic commits since, still moving.

`convert_fusion.py` turns every region file into nodes (1,078) and edges (2,286: every connection, and every dock to
its default connection with its weakness's requirement or the dock's override), 126 locations, 28 templates, 34 save
nodes (every "Save Station" and the ship). VERIFIED (the converter's count). Its choices:

- **Defaults are Randovania's default preset** ("Open Sector Hub", `game_data.py` presets[0]): every trick at 0, damage
  strictness 1.5, 100 energy a tank, the sector hub's hatches open (`fusion.setting.unlock_sector_hub`), the save and
  recharge hatches not (`open_save_recharge_hatches`), and the misc resources Fusion's bootstrap enables (BomblessPBs,
  GeneratorHack; the others 0). VERIFIED (read in the preset and `generator/bootstrap.py`). The four hatches every
  preset forces open (`base_patches_factory.py`) are open.
- **Damage** as Randovania's resolver counts it: an amount times the strictness times the lowest applicable reduction
  times the suits' base (0.9 one suit, 0.8 two), rounded up, must stay below her energy (99 + 100 a tank). VERIFIED
  (read in `resource_database.py`, `resource_requirement.py`, `energy_tank_damage_state.py`, Fusion's bootstrap). Two
  ways to apply it (setting `energy`): `per_edge` (default: each edge against her full energy; optimistic) and `path`
  (the energy left carried along, refilled at a `heal` node, where she takes a tank, after a crossing or a swap).
- Old layouts' area names are mapped as Randovania's own migration v40 does (5 names). VERIFIED (read).

## 5. Aria: Fuse's graph logic (L2)

### 5.1 Which of Fuse's logics

Fuse has two (diamondsoul `docs/re/fuse-logic.md` 1): the `.def` requirement file (defs-b, which `samus_random.py`
reads) and a **graph** of 13 maps (295 nodes, door nodes `Door_N`), the logic of its default `AreaTechTiers2` and of
its area rando. The graph is converted: it is Fuse's default, it is room-level, its door nodes are Fuse's area doors
(numbered as defs-b's door keys, with their door records in fuse-logic.md 7.1), so the castle's crossing ends land on
them (5.3), and it supports re-paired doors (Fuse's area rando), which is what the crossings do to the castle.

### 5.2 The conversion

`convert_aria.py` reads the maps (`third_party/fuse-logic/graph/`, byte-identical copies of diamondsoul's m04-m16) and
transcribes, with their sections, the rules around them: the 25 skills from progression (4.4, as templates
`aria.skill.*`), the flags (4.5: Fuse's default `l_norm`, the vanilla map, Graham's book souls `g_bs`/`g_no_ab`, vanilla
enemies, `br_allow`, `loc_clc`), the triggers (4.6, as events), the 17 vanilla door pairs and the Chaotic Realm's, the
door records (7.1), and the 118 locations at their nodes (`items.json`, now with Fuse's node and label). 295 nodes, 533
edges (Fuse's 499 directed paths less its two cross-area ones, plus the 36 pair edges). VERIFIED (counts).

- **`init` is true** (ASSUMED harmless): Fuse's skill "a progression item has been placed" steers its fill (the first
  item into the start area on area rando); it is not a rule of the game. With it true, `map_v` and `map_a` give the
  same graph.
- **Graham's souls**: Fuse's `grahm_sreq` needs the books and its three rolled souls; here they are
  `aria.tpl.graham_souls`, the three item ids of the setting `graham_souls` (default Aria's own: Flame Demon 0x52C,
  Giant Bat 0x602, Succubus 0x707), each counted in **Soma's inventory whoever fights** (`{"r": id, "of": "soma"}`):
  Samus equips them from his soul menu (the lead, 2026-11-21), so either hero beats Graham.

### 5.3 Crossing ends on Fuse's doors

Each of the 16 transition rooms' two ends sits on one Fuse door node: its left exit's door record is that door's own
record (`far`: leaving through it goes to the partner area), the right one leads into the area (`near`). VERIFIED (all
32 `bound-*` exits of `crossings/aria.json` matched by record; table in the converter). Linking an end (section 7)
cuts, for `far`, the door's pair edge out (the partner area's door still leads in: the orphan of rule W8), and for
`near`, the door's edges into its own area (the area's way into the transition room stays).

### 5.4 Save rooms

Aria's 20 save rooms (diamondsoul `rom-facts.json` saveRooms) are not in Fuse's graph. Each is attached to the Fuse
node of the nearest room that holds one (an item location, a door of the table, a boss trigger or the start), by the
castle's door records read from the user's ROM, both ways with no requirement: **INFERRED**, 1 to 10 doors away
(`aria-saves.json` lists the room and distance; the Chaotic Realm's are 3 to 10 away). It is a table to correct in play.

## 6. Capability tables

A hero in its own world uses the requirement's own item. In the other world (`capabilities.json`, made by
`make_caps.py` from the sources below), a requirement on a world item is that item; one on the other hero's item goes
through the table, and is false if the table does not name it; tricks are 0 for the foreign hero; damage is not counted
for him or her (ASSUMED). A table may also replace a template, and (`events`) a boss fight's whole requirement.

| Hero in world | Source | Rows |
|---|---|---|
| Samus on the station | native | Randovania's requirements as they are |
| Soma in the castle | native | Fuse's as they are |
| Soma on the station | `tools/soma_logic.py`: GATE_SOULS (blocks), the twelve Wave Beam souls, SUPER_SOULS and Shadow Knight (Gerons), Malphas's double jump, the charged swing; the lead's rules in the directives | 33 rows, 14 boss fights |
| Samus in the castle | `tools/samus_random.py` EQUIV | 14 rows |

Soma on the station, row by row: Morph Ball = the slide (Skeleton Blaze, the Giant Bat); bombs = Buer, Mandragora,
Bomber Armor (no slide first: the templates replaced); Power Bombs = Mandragora, Bomber Armor; missiles = Slime;
Super Missiles = the super souls, Shadow Knight; Ice Beam and Ice Missiles = Catoblepas, Cockatrice; Charge Beam = the
charged swing; Wave Beam = the twelve; Hi-Jump = Malphas or flight; Space Jump = the Giant Bat, Hippogryph; Speed Booster
= Black Panther; Screw Attack = the Giant Ghost; the Geron templates by lane R's rule (a Missile Geron any red soul; a
purple one the super souls, Shadow Knight, a Power Bomb or the Giant Ghost; a Power Bomb Geron the last two). Bosses:
Mega-X (Randovania's Varia Core-X) the charged swing, B.O.X. and X-B.O.X. the dive kick (Kicker Skeleton and Malphas);
the others nothing (soma_logic's model). INFERRED from those sources; the rows marked ASSUMED in `make_caps.py` have
none: Wide and Plasma Beam and the "tough enemy" templates true (his weapons), Varia true (heat and cold not counted),
Gravity Suit = Skula, Diffusion Missiles = Slime, the spring ball false. *2026-11-23 (the lead, "Match the game";
`m14-drops.md` section 0, batch 8): the Varia Suit and heat, cold and Ice-X damage are Galamoth; the Gravity Suit is
Galamoth with Skula, Skula alone in rooms of water. The Speed Booster is Hippogryph in rooms whose Speed Booster
blocks are struck from below, both souls in rooms of both kinds (`m14-drops.md` section 0).*

Not carried over: soma_logic's block-level walk (the side he meets a block from, the dive kick under his feet, his
swing's reach, the Powamps' positions). Randovania's graph is item-level; those stay the walker's and `soma_logic.py`'s.

## 7. The joined world

`load_world(settings, links)`: both graphs, the tables, Aria's save rooms, the crossing ends of `crossings/*.json`
(Fusion's by door index on Randovania's dock nodes, Aria's as 5.3, the castle's start, the 03-21 save room), and per
link `{"exit", "arrival"}` an edge from the exit's node to the arrival's with the exit's vanilla way cut (a Fusion
dock's own edge; 5.3 for Aria). Every end named by `links-world.json`, `links.json` and `links-demo.json` resolves
(VERIFIED, test); `links-statue-loop.json`'s `dance-hall-03-20` does not (a test point, no Fuse node).

The ship (the lead, 2026-11-21: save, swap, return to the castle): an edge from the ship to the castle's start, and back
(Mina's or Arikado's "Return to the station?", as the playtest modes: setting `castle_to_ship`, **Reading**).

## 8. The goal and the sweep

The default goal (`goal: "combined"`, `m14-randomizer.md` 6), as edits of the two graphs:

```text
 aria.event.grahm_beat (Fuse: books + Graham's souls) ┐
 fusion.Infant Metroid 1..N (setting metroids, 5)      ┘ goal.go_mode ──► the SA-X's fight (both heroes: SA-X or SO-X)
 ──► Flight Controls  [ponr: castle, Garden and station closed]  ──► goal:escape ──► goal:omega (Randovania's Omega
 fight) ──► goal:ship (save room) ──► goal:before-julius ──► goal:julius ──► the Chaotic Realm (Fuse) ──► goal.chaos
```

`W.goal_nodes` names Graham's node, the mimic's fight, the destruct sequence, the finale's entry and Chaos;
`W.after_ponr` the nodes behind the point of no return. Graham's books and souls and go mode's Metroids are in the
graph already, set by the settings `graham_souls` and `metroids`.

Randovania's own Omega and Victory nodes are cut out of the Docking Bay, the way from Flight Controls back too; the
Floating Garden's door to the Chaotic Realm is cut (the sealed room). The go-mode gate stays on the SA-X's fight when
Soma's boss row replaces the fight's own requirement.

`sweep(W, placement, start_hero, starting)` walks from the start hero's start; a reached location's item goes to its
owner, a reached event is set for both; where the swap rule allows (setting `swap`: `save_rooms` default, `anywhere`,
`never`) the other hero walks on from any save room either has reached. Only when nothing more is reached is the point
of no return crossed; behind it only `W.after_ponr` nodes are walked, the swap at the finale's save rooms. Edges are
retested only when a resource they depend on changes. A whole-world sweep takes 0.01-0.15 s (VERIFIED, the lead's
laptop). Not modelled: one-way drops beyond what the graphs say (a reached place is assumed left again), and the order of
a single walk (Randovania's resolver walks one state; section 9).

`spheres(W, placement, ...)` gives the spoiler's spheres: sphere 0 what is reachable with what is held from New, sphere
k + 1 what spheres 0..k's items open besides (one fixed-inventory sweep each), and whether the seed is beatable.
`sweep`'s `collected` is the order of one walk, where an item may open more in the same round.

## 9. Tests (`tools/tests/test_rando_logic.py`, 29, in `make test-unit`)

| Check | Source's answer reproduced | Mutation that makes it fail |
|---|---|---|
| Randovania's 7 Fusion layouts | its resolver test: 6 beatable (both energy models agree) | "Can Use Bombs" false: a layout fails |
| `high_lava_dmg` | Randovania: not beatable. **Not reproduced** (an expected failure): both models take Hi-Jump in the lava lake within her energy (its edge costs 372 of her 699 with Varia and the DamageRuns trick; VERIFIED) and go on. A tried stricter rule (a gain counts only if she can reach a recharge after it) made it unbeatable but broke the six. INFERRED: Randovania's resolver walks one state in order, which a sweep does not | |
| Fuse's own placements, Normal and Area presets, 20 seeds each | every progression placement reachable when Fuse made it, every seed completable: **40 of 40** | Fuse's `dj` skill false: seeds fail |
| `samus_random.py` seeds 1-12, Samus in the castle | its answers (all six collected, Graham reached): **11 of 12**; seed 5 differs: the graph asks Fuse's `boss` skill (a double jump: Samus's Hi-Jump) at the Study's boss, defs-b does not. A difference between Fuse's two logics | Skula's row (Gravity Suit) false: a seed differs |
| The combined world | with every item beatable from either start, not without a Metroid, a book or one of Graham's souls, not with a Metroid behind the point of no return, beatable by Samus alone too when Soma's inventory holds the souls (not without one), only with swaps when she holds nothing and he everything; a needed item on a drop does not count, Mega-X needs the charged swing, B.O.X. the dive kick; the crossing links join the worlds | Soma's Morph Ball row false: he reaches fewer station locations |
| For the generator | an owner for any Aria code; the 110 drops, chance, named, one soul each, all reached with everything; a needed item on one does not count; Samus alone with swap rule 0 reaches Chaos | a drop moved to Graham's node is not reached without his souls |
| The spheres | a Randovania layout's spheres: each location once, the same set as the sweep's, sphere 0 = reachable from New | |
| The data | the committed JSON is the converters' output; the runtime imports only the standard library; no `not` once settings are decided; every location's ref, Fusion's matching MARS's list once each | |

All VERIFIED by running them (section 10).

## 10. Run

`python3 -m unittest tools/tests/test_rando_logic.py`: 29 tests, OK, 1 expected failure, 6-15 s (VERIFIED).
`make test`: see the lane's report.

## 11. Questions for the lead

Answered on 2026-11-21 (00-lead-directives.md): the keycards, Metroids and books are shared (as built); Graham needs the
three souls in Soma's inventory and the books, with either hero fighting (built); every enemy's drop is a location, a
chance one (built); the Ice Beam stays in Samus's pool and Kicker Skeleton is back in the pool (the pool is lane G's;
the logic already has both: Soma's freeze row for the Ice Beam, Kicker for B.O.X.).

Open:

1. **The charged swing:** a Soma item of its own in the pool (as built, `aria.charged_swing`), or does Soma get it from
   the Charge Beam (which, being Samus's, goes to her)?
2. **The castle's way back to the ship** (Mina's or Arikado's dialogue, as the playtest modes): kept in the randomizer
   (as built), or only the ship's "return to the castle"?
3. **How many Metroids?** Built as a setting, default 5 (Randovania's); the lead's goal says "every Metroid".
