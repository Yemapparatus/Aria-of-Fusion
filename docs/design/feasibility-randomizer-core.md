# Feasibility study: randomizer core (generator, logic, items, world connection, pipeline, licences)

Study key: `randomizer-core`. Date: 2026-11-10. Author: bootstrap engineer agent.
Inputs: research reports 00-13 (00 wins on conflicts), `docs/design/00-lead-directives.md` (outranks this study),
the lead's ROM dumps, DSVEdit (MIT) and diamondsoul docs read in place, and three web reads.

Tags: **VERIFIED** = measured this session or read at the cited source. **INFERRED** = my reasoning from verified
facts. **ASSUMED** = a working assumption that nobody has checked. "DS" = `<diamondsoul>`
(read-only). "Fuse" = fusecv's closed-source Aria randomizer ("AoSR2"; see report 00 C15).

---

## Verdict and recommendation

**Verdict: feasible.** The randomizer is the best-understood part of the project. Every piece has a working precedent:
- Fusion item and door randomization: MARS, Randovania, the Archipelago (AP) Fusion world.
- Aria item, area and enemy randomization: Fuse, the AP `cvaos` world, DSVRandom.
- Cross-game item pools and game links: SMZ3, OoTMM.

The risk is not in the randomizer. It is in what the randomizer depends on: a combined ROM, an in-ROM shared inventory,
foreign-item pickups in both engines, and the character ports.

**Recommendation.**
1. **Write one new generator in TypeScript**, in the lead's stack. Its logic lives in language-neutral JSON data files.
   It emits one documented **SeedSpec** JSON. A browser patcher turns (two user ROMs + SeedSpec) into one ROM.
   - Do not fork Fuse. It is closed, unlicensed and single-character.
   - Do not make Python the core.
   - Archipelago compatibility comes from three things: a requirement vocabulary that maps one to one onto AP's rule
     builder (`Has`/`HasAll`/`CanReachRegion`/`And`/`Or`), stable numeric location and item IDs, and SeedSpec as the
     contract. A later Python apworld can then load the same JSON and emit the same SeedSpec.
2. **Logic model: regions and doors per game, plus a capability layer per character.**
   - Edges require capabilities such as `climb_med`, `tunnel_16` or `break_bomb`, never raw items.
   - Each character has its own rule table that derives capabilities from the shared inventory, settings and trick tiers.
   - Reachability runs over (region, character) states.
   - The spike `tools/spikes/randomizer-core/logic_spike.py` shows this works: assumed fill over a two-game example,
     200 of 200 seeds beatable with retries (see Experiments).
3. **Items: one global pool with a cross-game inventory block (CGI)** that both engines read.
   - Each engine gets one new pickup kind, "foreign item", whose handler sets a CGI bit and shows a message.
   - Fusion: MARS's `NONE` item with a custom sprite and message, plus our per-location foreign-item table read by a
     hook on MARS's location-obtain path.
   - Aria: a new pickup subtype 9 next to the existing subtypes 1-8.
4. **Fusion side: consume MARS unmodified as a pinned dependency first.**
   - Run `mars-patcher` on the clean Fusion ROM: in a Pyodide web worker in the browser, and as plain Python in
     development. This is the same pattern as diamondsoul's "original tool behind a thin adapter".
   - Then apply our layer with guarded, EXPECT-checked writes.
   - Fork `mars-fusion-asm` only when Soma-in-Fusion needs changes inside MARS's own code.
5. **Licence: GPL-3.0 for the whole project.** The Fusion half needs MARS (GPL-3.0). That also opens Randovania's Fusion
   database and the AP Fusion world. MIT pieces (mf, mzm, cvaos decomp, DSVEdit, DSVRandom, AP core, SMZ3, OoTMM) fold in
   with attribution. Fuse material (logic data, relink lists) and other unlicensed material stays out of the repo and the
   product, permanently.
6. **World connection.** Cross-game links are ordinary door pairs in a shared "boundary" randomization group. Per the
   lead, they are the normal way to travel, not a handful of portals.
   - Measured candidate pool: Aria has 16 sector-boundary links (32 door records, all left/right edge doors). Fusion
     has 17 area connections (34 `AREA_CONNECTION` door records; elevators and tubes).
   - Rules: coupled two-way by default; "arrival region must reach the arrival door again with no new items"; a
     never-logical warp-to-start in both games as the softlock escape.
7. **First fun milestone (S1): native characters only, one combined ROM, shared item pool, 4-8 fixed cross-game links,
   goal "defeat both finals".** This is SMZ3 on the GBA.
   - A crossing would swap the character. The lead wants the character to persist (directive, "Reading"), so S1 is an
     explicitly temporary compromise.
   - **S0** can be play-tested today with zero code: one AP multiworld seed of the existing Fusion and `cvaos` apworlds,
     to try out the cross-game item loop.

---

## 1. Logic data model

### 1.1 What the model must express

| Need | Source of the need | Model element |
|---|---|---|
| Two games, each with areas, rooms and doors | both ROMs | `games.<g>.regions` (logic nodes, sub-room granularity), `doors` (physical transitions) |
| Requirements that depend on who is present | goals 1 and 2; lead: "the character who walks into the door is the character who comes out" (Reading) | `capabilities.<cap>.<character>` rule tables; state = (region, character) |
| Same item, different meaning per character | e.g. Space Jump for Soma | capability rules reference shared items per character |
| Tricks and difficulty | Randovania (12 trick categories, Beginner..Ludicrous), Fuse (`l_norm/l_hard/l_exp` flags), cvaos (`canonical/standard/advanced/expert`) | `trick:<name>@<tier>` atoms; the setting selects a maximum tier per trick |
| Events and story flags | MARS story flags and boss bits; Aria boss kills, Graham, Forbidden Area button | `events` on regions, `event:` atoms |
| Character switching | lead: open question | `character_rules.mode`: `native` (crossing swaps to that game's native character), `persist` (character keeps going), plus optional `switch_point` regions |
| Settings-dependent edges | Fuse's map flags, MARS's open hub | `setting:<key>=<value>` atoms |
| Damage and resources | Fusion heat/lava/cold, Aria MP | deferred atoms `dmg:<kind>>=n`; v1 treats hazards as capabilities (`heat_protect`) |

### 1.2 Concrete schema (fxa-logic/0.1)

File layout (proposed): `logic/<game>/<area>.json`, `logic/capabilities.json`, `logic/items.json`, `logic/boundary.json`.
A full example lives in `tools/spikes/randomizer-core/example_world.json`.

```text
Requirement := "true" | "item:<Item>[>=n]" | "cap:<Capability>" | "event:<Event>" | "loc:<Location>"
             | "trick:<Trick>@<tier>" | "char:<Character>" | "setting:<k>=<v>"
             | {"all": [Requirement...]} | {"any": [Requirement...]}
Region       := {area, switch_point?, edges: {<RegionId>: Requirement}, pickups: [<LocationId>],
                 events: {<EventId>: Requirement}, doors: [<DoorId>]}
Door         := {region, facing: left|right|up|down, kind: area_transition|area_connection|hatch|elevator,
                 rom: {game-specific record address or (area, door index)}, group: none|own|boundary,
                 arrival_free: bool, two_way: bool}
Capability   := {<character>: Requirement}       # absent character = never
Item         := {id(u16), origin: fusion|aria|shared, class, count?, progression: bool}
Location     := {id(u32), game, kind, rom: {...}, vanilla_item}
```

Rules that keep the model portable to Archipelago:
- `all`/`any`/`item`/`event`/`cap` map to AP rule-builder `And`/`Or`/`Has`/`Has(event item)`/a named sub-rule.
  Reachability-dependent atoms (`loc:`) map to `CanReachRegion` or `CanReachLocation`.
  The rule builder's existence and these primitive names come from report 07, which read AP `docs/rule builder.md`.
  VERIFIED there; not re-checked by me.
- No code in the data. Every rule is a tree, so a Python interpreter of about 300 lines (INFERRED) can evaluate it.
- Capabilities are named sub-rules, so the per-character rules live in one place.
  This is the abstraction Fuse already uses with its "skills": Fuse derives 25 skills from 18 progression tokens and
  difficulty flags, and graph edges require skills. VERIFIED (DS `docs/re/fuse-logic.md` lines 207-238, structure only).
  The idea is reused. The data is not (section 6).

### 1.3 Worked example, Aria (illustrative edges, not measured logic)

| Region | Edge or pickup | Requirement | Soma meets it with | Samus meets it with |
|---|---|---|---|---|
| `aria.corridor.entrance` | to `aria.corridor.upper` | `cap:climb_med` | Malphas, or Giant Bat, or Space Jump (if Soma gets a translated Space Jump; design decision) | Hi-Jump, or Space Jump, or `trick:walljump@intermediate` |
| `aria.corridor.upper` | to `aria.study.hall` | `cap:low_gap_32` | Skeleton Blaze (slide) or Giant Bat | always (crouch 23 px fits a 32 px gap; INFERRED from report 08 hitboxes and the 32 px Aria cell size, which report 00 says still needs confirming in-game) |
| `aria.study.hall` | event `study_switch` | `cap:break_missile` | Flame Demon or Devil soul (placeholder) | Missiles |
| `aria.reservoir.top` | to `aria.reservoir.bottom` | `cap:underwater` | Skula | Gravity Suit, or Hi-Jump with `trick:underwater_hijump@advanced` |

### 1.4 Worked example, Fusion

| Region | Edge or pickup | Requirement | Samus meets it with | Soma meets it with |
|---|---|---|---|---|
| `fusion.md.hub` | to `fusion.s2.entry` | `item:KeycardL1` | the keycard (MARS splits security levels into items, VERIFIED report 02) | the same keycard: keys are character-neutral |
| `fusion.md.hub` | to `fusion.md.vent` | `cap:tunnel_16` | Morph Ball | Giant Bat (a 16 px gap is below any measured Soma pose; slide clearance is unmeasured, report 08) |
| `fusion.s2.entry` | to `fusion.s2.canopy` | `cap:climb_high` and `cap:break_bomb` | (Space Jump, or Hi-Jump with the wall-jump trick) and (Morph Ball with Bombs) | (Giant Bat, or Malphas with the advanced trick) and (Flame Demon, a placeholder for a bomb-class attack mapping) |

The spike evaluates exactly these tables. With inventory {Morph Ball, Malphas}:
- `native` mode reaches 6 (region, character) states.
- `persist`/`free` mode reaches 10 states at the beginner tier and 12 at intermediate, because Samus in Aria uses the
  wall-jump trick to reach `aria.corridor.upper`.

VERIFIED (spike output, Experiments E3).

### 1.5 Seeding the logic from existing sources

| Source | What it gives | Licence | How to use it |
|---|---|---|---|
| Randovania `games/fusion/logic_database/*.json` | Complete Fusion graph: regions, areas, nodes, docks with `door_idx`, 12 trick categories, templates such as `Can Kill Geron`; MARS location IDs on pickup nodes | GPL-3.0 (VERIFIED report 02) | **Primary Fusion seed.** Write a one-time converter from Randovania's schema v35 into fxa-logic. Keep its tricks and tiers. Requires the project to be GPL-3.0 (section 6). Records provenance per file. |
| AP Fusion world (`StalledStorm/ArchipelagoMine`, `worlds/metroidfusion`) | `Logic.py`, `Locations.py`, `Entrance.py` (elevator and tube shuffle), RAM map in `data/memory.py` | GPL-3.0 (VERIFIED report 02) | Cross-check the converted graph. Take its location IDs and RAM addresses as the reference for a later AP client. |
| AP Aria world (`anonymous-heap/Archipelago` `worlds/cvaos`) | Per-door graph CSVs extracted from the USA ROM; `entrance_info.csv`, `room_info.csv`, `pickup_identifiers.csv`; logic tiers canonical..expert | Repo root MIT; the world folder has no LICENSE of its own (VERIFIED report 00 item 7) | **Primary Aria seed, subject to a one-line confirmation from the maintainer (dem1995)** that the world is MIT. Its CSV columns map directly to fxa-logic regions and edges. |
| Fuse's logic (graphml, DSL, skill table) | Best-tested Aria logic (race-proven) | **No licence**; permission is scoped to the DiamondSoul site (VERIFIED report 11) | **Structure only.** We copy the idea (items, then skills, then edges; difficulty flags; per-area door alternatives), never the files or values. If the lead wants its numbers, ask fusecv for explicit permission first. |
| abyssonym `aos_rando` `requirements.txt` | Compact area-level Aria gate statement | No licence (VERIFIED report 04) | Reference only. Facts such as "Giant Bat substitutes for Hippogryph" are game knowledge, not expression. |
| DSVEdit-style extraction from the user's ROM | Rooms, doors, entities, pickups, map positions | DSVEdit is MIT; data comes from the user's ROM at build time | **Implemented as a spike** (`aria_census.py`): 343 rooms, 725 doors, 835 enemy and 115 pickup entities. This is the ground-truth skeleton the hand-written logic attaches to. It is regenerated locally, never committed with ROM bytes. |
| mf decomp and the mf-zm-info data map | Fusion door tables, area connections, room counts | MIT | **Implemented as a spike** (`fusion_census.py`): door pointer table at `0x0879B894`, 898 door slots (7 terminators), 34 area connections. |
| The lead's own Aria knowledge | Tricks, race conventions (Panther first, early shop, about one-hour seeds) | the lead's | Authoritative for Aria tiers and defaults. |

Character-specific logic must be written new for 2 of the 4 combinations: Samus in Aria and Soma in Fusion. No source
exists for them. Plan on writing them per room from measured movement metrics; the spike `measure-metrics` belongs to
the character-port studies. For Samus in Aria the work is mostly trivial: report 08 finds that Samus clears nearly every
Aria movement gate. Soma in Fusion is the hard one: ladders, ledges, 16 px tunnels.

---

## 2. Unified item model

### 2.1 How each ROM represents and grants items today

| | Fusion (with MARS) | Aria (vanilla, as Fuse uses it) |
|---|---|---|
| Location kinds | 23 majors (bosses, data rooms, security rooms, 3 consoles) and 103 minors (tank blocks keyed by area, room, x, y); 126 in total. VERIFIED (report 02) | 118 Fuse locations. In the ROM: 115 type-4 pickup entities and 3 converted from other entity kinds. VERIFIED (my census: 115 type-4 pickups, plus 5 hard-mode and 1 all-souls pickups) |
| Location record | Minor: 16 B `{Area, Room, RoomIndex, X, Y, Upgrade, Sprite, Message, Jingle}`. Major: 4 B `{upgrade, message, jingle, pad}` through `MAJOR_LOCS_POINTER_ADDR` | 12 B room entity: `+4` uid, `+5` type, `+6` subtype, `+8` varA (pickup flag), `+10` varB (index). End marker x = `0x7FFF`. VERIFIED (DSVEdit `entity.rb`; census) |
| Item ID | `Upgrade_*`, one byte: 0..28 used, `0xFF` invalid. **About 226 values free.** VERIFIED (report 02) | Pickup subtype = item type, 1 money .. 8 grey soul, with varB = index. Census histogram (type, subtype): (4,1) 18, (4,2) 36, (4,3) 28, (4,4) 23, (4,6) 3, (4,7) 2, (4,8) 5. VERIFIED. The match to Fuse's `(type<<8)\|index` codes is INFERRED. **Subtypes 9 and up are unused.** |
| Grant path | `ObtainMajorLocation`/`ObtainMinorLocation`: set location bit, jingle, tail call to `ObtainUpgrade` (a compare-and-branch chain). VERIFIED (report 02) | Pickup collect routine **not located**. Candidates are Fuse's hook sites `0x0800F238`, `0x0800F346`, `0x0800F36C`, `0x0800F6E0`, `0x080448DA`. INFERRED (report 11) |
| Collected flags | Majors: `MiscProgress+8` (`0x030006B4`, 32 bit). Minors: EWRAM `0x02037200` (16 B). VERIFIED (report 02) | Pickup bitfield at `0x02000360`, indexed by varA. Fuse uses flags 160..191 for converted entities. INFERRED (reports 04 and 11) |
| Inventory RAM | `gEquipment` `0x03001310` (energy, missiles, PBs, beam/missile/suit bytes `0x0300131A-1C`, keycards `0x0300131D`). VERIFIED (reports 02 and 08) | Souls: red `0x0201331C` (4 bits per soul), blue `0x02013354`, yellow `0x0201336E`, ability `0x02013392`; weapons `0x020132B4+`, armour `0x020132EF+`, gold `0x02013290`. INFERRED (report 11, from Fuse's generated code) |
| Foreign or remote item today | `NONE` upgrade with a custom sprite (`RANDOVANIA`, `ARCHIPELAGO_*`, ...) and a custom two-line message. Majors have no sprite field. VERIFIED (report 02) | cvaos AP world: a Skull Key placeholder pickup `(4, 2, 25)`. VERIFIED (report 04) |
| Sprites | `major-tanks.gfx` (CC-BY-SA-4.0), 512 B per sprite, DMA'd by `LoadTankGfx` | Item icons: 64 per sheet, 16x16 4bpp; sheets via `ITEM_ICONS_GFX_POINTERS` `0x081C5E00/0x081C7E04/0x081C9E08`, palette `0x082099FC`. VERIFIED (DSVEdit `aos_constants.rb`) |

### 2.2 What a pickup is in the combined pool

- One global item table (`logic/items.json`). Each entry has a stable u16 `id` (`0x1xxx` Fusion origin, `0x2xxx` Aria
  origin, `0x3xxx` shared or new), a progression flag, and a **per-character effect**.
- A location holds a global item ID. The patcher turns it into the host game's record:
  - Native item at a native location: write the native record (MARS `Upgrade_*`, or Aria subtype and index).
  - Foreign item at any location: write the host's "foreign item" form with the global ID, a sprite and a message.
- **The CGI block** (cross-game inventory) is the single source of truth for everything a player owns. The lead wants
  one save for the whole adventure (Reading), so the CGI is the canonical save state for progression. It holds:
  - item bits;
  - counts (tanks, MP or HP ups);
  - collected-location bits for both games;
  - events;
  - the receive counter for a later multiworld.

  Size: about 244 location bits (31 B) plus about 200 item bits/counters (64 B) plus events (16 B), well under 256 B.
  INFERRED. Where it lives (SRAM area, and the RAM address each engine mirrors it at) is decided by the combined-ROM and
  save studies. Report 00 estimates about 6 KiB of SRAM to spare if Fusion keeps 2 slots.
- **Projection.** On entering an engine, and after every grant, a small routine projects the CGI onto the host's native
  inventory for the current character:
  - Samus in Fusion: CGI Fusion bits go to `gEquipment`.
  - Soma in Aria: CGI soul bits go to the soul bitfields.
  - A visiting character's state goes into that port's own block.

  Grant handlers therefore only ever write CGI and call "project". There is one code path per engine, and multiworld
  receive is the same call. INFERRED design; SMZ3 and OoTMM work this way (report 05).

### 2.3 What must be added to each ROM

| Addition | Fusion | Aria |
|---|---|---|
| Foreign pickup kind | Reuse MARS `NONE` plus sprite plus custom message. Add our hook on `ObtainMinorLocation`/`ObtainMajorLocation` that reads `ForeignItemByLocation[loc]` (our table) and grants through the CGI. Pinned MARS version; EXPECT-checked hook. No MARS fork needed. INFERRED | New pickup subtype 9, varB = global ID. Hook in the pickup-collect routine (to be located; spike S4). Fuse's pickup-flag convention (varA from a free flag range) avoids flag collisions |
| Sprites for foreign items | Minor locations: add sprite IDs. Majors show the item only in the message, as MARS does today. Soul orb art is drawn from the user's Aria ROM at patch time, re-encoded to the 512 B tank format. INFERRED | Fusion item icons (Missile Tank, Morph Ball, ...) converted from the user's Fusion ROM at patch time into the 16x16 4bpp icon sheet slots, or a generic "Fusion item" icon in the first milestone |
| Messages | MARS `CUSTOM_MESSAGE` (two lines, 7 languages) per location: free | String table `0x08506B38`. Add a "received <item>" box like cvaos's `received_item_box.s` (MIT if the licence is confirmed), or own code |
| Pickup collect animation and jingle | MARS `jingle` byte | Reuse the soul-get or item-get sequence chosen by item class |
| Location bits | Native bits stay. Also mirror into CGI so the other engine and the tracker can read them | Same |

### 2.4 What an item means to each character (proposal for the design panel)

Classes: **N** native effect; **T** translated effect (another character gets an equivalent ability); **S** stat;
**K** key (character-neutral); **I** inert for this character (still counts for the goal or the other character).

| Item | Samus | Soma |
|---|---|---|
| Missile Tank / Missile Data | N | S: +MP max (proposal) |
| Energy Tank | N | S: +HP max |
| Power Bomb Tank / PB Data | N | T: a screen-clear "bomb" bullet, or I |
| Morph Ball | N | I (Soma's tunnel answer is Giant Bat or slide; the logic models it, so no forced translation) |
| Bombs | N | T: `break_bomb` class granted to a down-attack (design) |
| Hi-Jump | N | T: like Malphas (double jump) |
| Space Jump | N | T: like Hippogryph (high jump), or I |
| Speed Booster | N | T: like Black Panther (dash) |
| Screw Attack | N | T: like a rush soul (`break_screw`) |
| Varia / Gravity | N | T: heat/cold resistance; Gravity = like Skula (underwater) |
| Beams, missile upgrades | N | S or I (damage-class mapping, report 08 §4c) |
| Keycard L1-L4 | K | K |
| Malphas / Hippogryph | T: like Hi-Jump or Space Jump, or I | N |
| Skeleton Blaze (slide) | I (crouch or morph already fit) | N |
| Black Panther | T: like Speed Booster, or I | N |
| Giant Bat | I | N |
| Undine / Skula | T: water walk; Skula like Gravity | N |
| Rush souls | T: waterfall push = Speed Booster or Screw (report 08) | N |
| Galamoth (time stop) | K-like: "can pass Chronomage" flag | N |
| Red/blue/yellow combat souls | I (or a few T as weapon variants; defer) | N |
| Weapons / armour / consumables | I (filler); armour could give Samus damage reduction later | N |
| Ancient Books, Dracula souls (Graham check) | K: become flags; Samus cannot equip souls (report 00 finding 12) | N |
| Infant Metroids (MARS goal tokens) | K | K |

The logic does not care which column the panel picks. Only the capability rules change. That is the point of the
capability layer.

---

## 3. World connection

### 3.1 Candidate doors (measured)

| Game | Candidate set | Count | How measured | Notes |
|---|---|---|---|---|
| Aria | Sector-boundary doors (DSVEdit sectors) | **16 physical links = 32 door records**, all left/right edge doors (16 records with `sx = -1`, 16 right-edge). Castle Corridor has 9 of the 16 | `aria_census.py` (E1) | Fuse's area model counts 17 links plus the Chaotic link (DS `fuse-logic.md`, counts only), because it splits the Cemetery from its DSVEdit sector. The Chaotic Realm is entered by an event, not a door |
| Aria | All doors | 725 records: 295 left-edge, 65 top/bottom, 365 other (right-edge or interior) | E1 | Matches Fuse's "725 doors". VERIFIED against the DS doc count |
| Aria | Save rooms / warp rooms | 20 save-point and 8 warp-point special objects | E1 (subtypes `0x1C`/`0x1F` from DSVEdit) | Good anchors for arrival areas |
| Fusion | `AREA_CONNECTION` doors (elevators, sector tubes) | **34 door records = 34 `sAreaConnections` entries** (MD 10, S1 4, S2 5, S3 3, S4 4, S5 4, S6 4) | `fusion_census.py` (E2) | Elevators are vertical; sector tubes are horizontal. MARS shuffles both (`elevator_connections`, `sector_shortcuts`) |
| Fusion | All doors | 898 slots (7 are per-area terminators); 648 `HATCH_CAN_LOCK`, 144 `NO_HATCH`, 65 `OPEN_HATCH`; 33 flagged `LOAD_EVENT_BASED_ROOM` | E2 | Door struct is 11 B stored with a 12 B stride (VERIFIED: 206 x 12 = `0x083C09D8 - 0x083C0030`) |

The lead's example ("a Sector 1 side tube into the Dance Hall") sits in exactly these two sets: a Fusion
`AREA_CONNECTION` tube door and an Aria sector-boundary door. With 16 + 17 = 33 boundary links available, an
"interleaved world" in which every boundary link may cross games is feasible from the logic side. INFERRED.

### 3.2 Pairing rules

| Rule | Default | Why |
|---|---|---|
| Direction | Pair facing-compatible ends (an exit facing right lands at an entrance facing left). Fusion vertical elevators pair only with each other, or with an Aria up/down door if a vertical door survives room review | Players expect to walk out the side they walked in. The engine spawns at the destination door's exit offset, so a mismatched pairing needs `line_up_door`-style geometry edits (DSVRandom precedent, report 04) |
| Coupling | Coupled two-way (A to B implies B to A) | Easier to learn. MARS, Fuse AreaRandom and OoTMM default to coupled. Decoupled is an expert option later |
| Groups | `own` = within-game shuffle only; `boundary` = may cross games; `none` = fixed | The OoTMM `none/ownGame/full` scoping (VERIFIED report 05) |
| Excluded | Rooms with event-based variants (Fusion `LOAD_EVENT_BASED_ROOM`, 33 doors), boss rooms, Fusion Restricted Lab and escape route, Aria Chaotic Realm and Forbidden Area entry doors | Story state and one-way sequences (report 08 §5) |
| Arrival safety | Every boundary door must have `arrival_free`: the arrival region can reach the same door again with **no** items, for **every** character allowed there | Prevents softlocks after the save that a crossing implies (single save, Reading) |
| Character persistence | In `persist` mode, a door is in the pool only if the arriving character has a port for that engine. S1 has none, so S1 uses `native` | Lead directive (Reading); stage plan |

### 3.3 Logic treatment

- A boundary pair is just two edges `doorA.region -> doorB.region` and back, with requirement `true`.
- In `native` mode the edge also switches the character to the target game's native character.
- The game switch costs nothing in logic. In the engine it costs about one second (lead directive), which is the
  combined-ROM study's problem.

### 3.4 Composition with in-game shuffles

Order inside the generator:
1. Choose the boundary pairs, or take them as fixed.
2. Run Aria area rando (Fuse-style area pairing over sector-boundary doors) and Fusion elevator and tube shuffle
   (MARS fields) over the doors left in each game's `own` group.
3. Reject the whole connection set unless the union graph is connected from the start under the empty-inventory sphere
   plus the forced-first-item rule, as Fuse's "init" skill does.
4. Then fill items.

Steps 1-3 can be a single generic ER pass with groups (the AP `entrance_rando` model, VERIFIED report 07) instead of
three bespoke ones. INFERRED.

### 3.5 Softlock avoidance

1. `arrival_free` on all boundary doors (above).
2. No boundary door inside regions that need an item to leave in both directions.
3. A never-logical **warp to start** in both games: MARS has `start-warp.s` (L in pause, VERIFIED report 02); Fuse
   has `telestart` (L+Select, VERIFIED report 04). In a combined world the warp target is the seed's start room in its
   own game, crossing engines if needed.
4. Points of no return are removed or excluded: the Fusion escape, Aria's Graham-to-Chaotic chain, and Fusion's
   "Navigation room closes sectors" (MARS removes most of these).
5. A generator self-test on every seed: a sphere playthrough must collect every progression item, and every reachable
   door must satisfy rule 1 under the inventory of the sphere where it first becomes reachable.

---

## 4. Enemy and other randomization

| Feature | Within Aria | Within Fusion | Across games | Recommendation |
|---|---|---|---|---|
| Enemy placement | Proven (Fuse id-window `RandomPMnn`, no completability check). Hard limits: 4 room-entity OBJ palettes (`0xA-0xD`), OBJ VRAM slots. DSVRandom's per-room asset budget is the model. VERIFIED (report 04) | Spriteset swap by `EnemyType` and graphics-row size exists, unwired, in `mars_patcher/random_enemies.py` (GPL-3.0, VERIFIED report 02) | Needs the enemy AI, graphics and palettes ported into the other engine, plus HP and weakness translation. No precedent | Within-game in S2. **Cross-game enemies deferred indefinitely**, except a later "guest enemy" set of a few ported enemies once a character port has built the engine bridges |
| Enemy stats / elements | Fuse `enemystat`; table `0x080E9644` (36 B x 113) | MARS has none; table `sPrimarySpriteStats` | n/a | S2 for Aria. Fusion stats only for character-port balancing |
| Boss shuffle | Fuse Dead-endShuffle (6 bosses), DSVRandom boss compatibility checks | Hard: scripted bosses (Zazabi, B.O.X., Nightmare, Omega; report 08) | No | Aria in S2; Fusion deferred |
| Soul drops / enemy drops | Fuse shuffles soul bytes (`+23/+24`) | n/a | Fusion enemies dropping souls for Soma | Aria soul-drop shuffle in S2. **Soma-in-Fusion soul drops belong to the S4 port design**, not to S1-S3 |
| Shop | Fuse (Hammer); table `0x085269FC` | n/a | Could sell Fusion items | S2, Aria only |
| Start location | 2 bytes plus x/y at `0x084F0D8C..` (VERIFIED report 04) | MARS `starting_location` | Start in either game | S2 |
| Palettes, music | Fuse, DS palette layer | MARS palettes, `music_replacement` | Cross-game music is MP2K data into MP2K (report 13) | Palettes in S2; cross-game music later (needs a song-table merge) |
| Hints | Ancient Books | MARS navigation text and terminals | Shared hint generator | S2 |

---

## 5. Generator stack and distribution

### 5.1 Stack options

| Option | For | Against | Verdict |
|---|---|---|---|
| **A. TypeScript core + JSON logic + browser patcher; MARS via Pyodide worker** | The lead's stack: Vite, React, Web Workers, golden tests, Cloudflare static hosting (VERIFIED report 09). One language for UI, generator and patcher. ROMs never leave the device. diamondsoul already runs an unmodified third-party tool in a worker | MARS is Python. Running it needs Pyodide (a several-MB download; ASSUMED) and its dependencies `jsonschema`, `frozendict`, `typing-extensions` (VERIFIED, PyPI JSON 0.18.1). `jsonschema` brings `rpds-py`, a compiled extension; whether Pyodide ships it is ASSUMED, not checked | **Recommended** |
| B. Python core (AP-native) | MARS, AP and Randovania are Python | Needs a server or Pyodide for the web anyway. The lead's tooling is TypeScript | No |
| C. TypeScript core, MARS per-seed writers reimplemented in TS | No Python at runtime | Duplicates GPL code (a derivative, so GPL anyway). Diverges from MARS updates | Fallback if the Pyodide spike fails |
| D. Fork Fuse | Race-proven Aria logic | Closed, unlicensed, single RNG stream, no second character, no foreign item type (VERIFIED report 11) | Rejected |

### 5.2 Patch pipeline (two user ROMs to one ROM)

```text
inputs: fusion.gba (SHA-1 ca33f434...dfe87), aria.gba (SHA-1 abd71fe0...776c7)      [VERIFIED hashes, report 13]
settings + seed ──► generator (TS) ──► SeedSpec.json  {versions, settings, boundary pairs, area/elevator pairs,
                                                       placements[loc_id]=item_id, start, hints, cosmetics, hash}
1. verify both ROMs (SHA-1; reject others)
2. Fusion half: mars-patcher.patch_mf(Rom(clean fusion), out, marsJson(SeedSpec))   [Pyodide worker / CPython in dev]
      patch_mf takes a Rom object of an unmodified Fusion ROM and always applies the MARS base patch first
      (VERIFIED, mf/patcher.py); so MARS must run before any of our Fusion writes
3. Aria half: clean ROM ─► (if the layout moves Aria) relocate with OUR pointer list ─► deterministic image
4. combine halves per the layout manifest from the combined-ROM study (e.g. Fusion @0x08000000, Aria moved)
5. apply our base layer: templates (code + data with relocation holes) written by a guarded writer that
      checks EXPECT bytes at every vanilla or MARS site and refuses writes outside the allocation map [diamondsoul pattern]
6. apply per-seed tables: Aria pickup entities, Aria door records, foreign-item tables (both games),
      boundary-door table, CGI initial state, seed hash on both title and file screens
7. header complement fix ─► output .gba + spoiler.json (+ share link)
```

Why not one BPS for the base: the Fusion half differs per seed after MARS (step 2), so a CRC-locked delta against a
fixed source cannot apply. Use BPS only for content that is the same in every seed (for example the relocated Aria half
plus our asm), and guarded template writes everywhere else. INFERRED from the MARS pipeline order.

Build side: the base layer is assembled locally on the lead's machine. It reads the base ROMs at assemble time, as MARS
does (report 07), so public CI cannot build it. Public CI runs only the generator and logic tests. That follows
diamondsoul's rules.

### 5.3 Consuming MARS

| Mode | When | Cost | Licence effect |
|---|---|---|---|
| **Dependency (pinned `mars-patcher` 0.18.1 + its `m4rs.bps` release)** | S1-S3 | A hook on MARS's obtain path, EXPECT-checked against the pinned release; a JSON translator SeedSpec to MARS schema | Our Fusion layer and the distributed whole are GPL-3.0 |
| Fork `mars-fusion-asm` (and the patcher's base-patch step) | When Soma-in-Fusion (S4) needs changes inside `ObtainUpgrade`, HUD or menu code; or if Fusion must move off `0x08000000` (MARS uses absolute `.org` addresses) | Rebase on every MARS release; our base patch then contains MARS | Same |
| Reimplement | Never as a goal | Repeats about four years of community work (report 02) | Still a derivative if translated |

Ask the MARS maintainers early (their Discord is linked in the README): about forking, the unexposed entrance-rando
work (issue #372), and in-ROM multiworld (issue #296).

### 5.4 Staying compatible with Archipelago

1. **SeedSpec is the contract.** An apworld generates placements with AP's fill, writes the same SeedSpec into its
   `APProcedurePatch` container, and the patch step calls our patcher. Our patcher can run headless in Node from a
   Python subprocess, or a Python port of steps 5-7 can be written later.
2. **Stable numeric IDs** for locations and items from day one. AP needs ints; Fusion IDs can follow the AP Fusion world's
   numbering where it exists.
3. **The requirement vocabulary maps onto the AP rule builder** (section 1.2), so the apworld loads our JSON with a small
   interpreter instead of a second hand-written logic.
4. **Reserve an in-ROM receive mailbox now:** a received-items counter plus a queue in the CGI. Both AP GBA worlds poll RAM
   through the BizHawk connector (VERIFIED reports 02 and 04), and the lead's emulator harness can test it.
5. AP's two-source problem: SMZ3 in AP feeds a combined buffer as the patch source (report 07). The same works here.

---

## 6. Licence matrix

| Piece | Licence | Status | What using it forces |
|---|---|---|---|
| `mars-fusion-asm` | GPL-3.0; item and door graphics CC-BY-SA-4.0 | VERIFIED (report 02) | Distributed patch and patcher under GPL-3.0 with source; CC-BY-SA attribution and share-alike on any art derived from `major-tanks.gfx` |
| `mars-patcher` (PyPI) | GPL-3.0 | VERIFIED (PyPI JSON) | Same |
| Randovania (incl. the Fusion logic DB) | GPL-3.0 | VERIFIED (report 02) | Converted logic files are GPL-3.0 derivatives |
| AP Fusion world (`StalledStorm/ArchipelagoMine`) | GPL-3.0 | VERIFIED (report 02) | Same, if code or data is reused |
| Archipelago core | MIT | VERIFIED (report 05) | Attribution |
| AP `cvaos` world | Repo MIT; no LICENSE in the world folder; its `xanthus_framework` is ported "with permission" from Xanthus (no licence) | VERIFIED (reports 00 and 04) | CSVs and code usable as MIT **after** the maintainer confirms. The Xanthus-derived hook framework: do not copy; write our own frame hook |
| `metroidret/mf`, `metroidret/mzm`, `testyourmine/cvaos` decomps | MIT | VERIFIED (reports 00 and 05) | Attribution; compatible with GPL-3.0 |
| DSVEdit, DSVRandom | MIT | VERIFIED (DS `research/DSVEdit-master/LICENSE.txt` per report 09; report 04) | Attribution. Formats used by our census scripts |
| SMZ3 (both repos), OoTMM | MIT | VERIFIED (report 05) | Attribution if code is ported; design reuse is free |
| armips | MIT | VERIFIED (report 09) | Build tool only |
| mGBA (aos-runner build) | MPL-2.0 | VERIFIED (report 09) | Dev tool only; not distributed |
| FLIPS | GPL-3.0 | ASSUMED (from memory) | Build tool only; not shipped |
| Pyodide | MPL-2.0 | ASSUMED (from memory) | File-level copyleft on Pyodide files only; compatible with GPL-3.0 distribution |
| Fuse bundle, its logic data, its relink lists | none (closed); permission scoped to the DiamondSoul site | VERIFIED (report 11) | **Do not use.** Relink lists only as a local measurement oracle, never copied (lead rule). Logic: structure only |
| abyssonym `aos_rando`, Xanthus `aos_patches`, Kaizo Graham, CopperSoul QoL | none | VERIFIED (reports 04 and 09) | Reference only; reimplement any behaviour from scratch |
| diamondsoul's own code | no LICENSE; the lead's | VERIFIED (report 09) | The lead may relicense parts to GPL-3.0 for this project (decision) |
| The two games | Nintendo / Konami proprietary | n/a | Never ship ROM bytes or extracted assets. Extract art at patch time from the user's ROMs; deltas and templates hold only our bytes |

**Net effect:** choose GPL-3.0-or-later for the project. If the lead wants MIT instead, the Fusion half must drop MARS
and Randovania, and non-linear Fusion has to be rebuilt from the MIT decomp and our own work. That adds months.
INFERRED.

---

## 7. Staged plan

| Stage | Content | Depends on | Fun test |
|---|---|---|---|
| **S0: AP two-world prototype (no code)** | One AP multiworld seed with the existing Fusion apworld and `cvaos` apworld, solo, two emulator windows | BizHawk on the lead's machine (not installed; ASSUMED available) | Does the cross-game item loop feel good? How long is a seed? Feeds the gameplay-loop panel now |
| **S1: Combined ROM, native characters** | One ROM; Samus only in Fusion, Soma only in Aria; 4-8 fixed boundary links (thematic, near save rooms); shared pool (244 locations: 126 Fusion + 118 Aria); foreign pickups in both games; CGI; goal "defeat both finals" (SMZ3 default); MARS open Fusion; Aria Graham check as flags; seed hash | Combined-ROM layout and engine switch; foreign-pickup hooks (spikes S3/S4) | First real milestone. Crossing swaps the character (a compromise against the lead's Reading) |
| S2: Shuffles | Boundary-link shuffle (coupled); Aria area rando and Fusion elevator/tube shuffle in the same ER pass; within-game enemy rando; Aria boss shuffle; start location; hints; palettes; presets and share links | S1 | Race-ready, about 2-3 h seeds (INFERRED from report 08 run lengths) |
| S3: Samus in Aria | `persist` mode for Samus on Aria boundary doors; Samus-in-Aria logic tables; character switching rule (lead decision) | Samus port | The "Samus in the castle" pitch |
| S4: Soma in Fusion | Soma-in-Fusion logic tables, a subset of souls, soul drops in Fusion | Soma port; probably a MARS fork | Both directions; full interleaved world |
| S5: Multiworld / AP | apworld wrapper over the JSON logic and SeedSpec; BizHawk client using the CGI mailbox | Stable IDs, mailbox | Community reach |

The generator and logic can be built in parallel with the engine work from day one: S1 logic needs only native
characters, and both native graphs have seed sources.

---

## Experiments run

| # | What | Command / script | Result |
|---|---|---|---|
| E1 | Aria world census from the user's ROM with DSVEdit formats (no Fuse data read) | `python3 -I tools/spikes/randomizer-core/aria_census.py "roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba" --out build/randomizer-core/aria_census.json` (under 1 s) | Area list at `0x0850EF08` (via `0x08001990`); 12 sectors; **343 unique rooms; 725 door records; 835 enemy, 115 pickup, 5 hard-mode pickup, 1 all-souls pickup, 359 candle, 1,021 special entities; 20 save points, 8 warp points; 0 dangling doors; 32 inter-sector door records = 16 links, all left/right edge.** Cross-check against DS doc counts: doors 725 = 725; pickups 115 = 115; enemy entities 835 vs Fuse's 833 BFS-reachable; rooms 343 vs 339 BFS-reachable (the difference is unreached rooms, INFERRED). VERIFIED |
| E2 | Fusion door and connection census from the user's ROM | `python3 -I tools/spikes/randomizer-core/fusion_census.py "roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba"` | `sAreaDoorPointers` at `0x0879B894` (areas 0-9; not in address order). **Door struct stride 12** (`206*12 = 0x9A8 = 0x083C09D8-0x083C0030`). 898 slots, one terminator per area. **34 `AREA_CONNECTION` doors = 34 `sAreaConnections` entries.** 648 lockable hatches. `sEventBasedConnections`: 64 four-byte entries before the first `0xFF`. Report 01 says 60 entries, so my terminator scan probably overran or the table differs; not resolved. VERIFIED except that last count |
| E3 | Two-game, two-character logic schema + assumed fill | `python3 -I tools/spikes/randomizer-core/logic_spike.py tools/spikes/randomizer-core/example_world.json --seeds 200 [--retries 20] [--tier beginner]` (about 0.35 s) | The same inventory gives 6 states in `native` mode and 12 in `free` mode (intermediate tier). Assumed fill: with 1 attempt, 72/200 seeds placed and all 72 beatable; 128 got stuck because the toy has 8 items for 8 locations with zero filler. With 20 retries: 200/200 beatable. At the `beginner` tier: 0/200, which is correct, because the goal needs the intermediate wall-jump trick. Shows that capability rules per character and trick tiers evaluate as designed. VERIFIED |
| E4 | MARS patcher API | WebFetch of `mars-patcher-py/main/src/mars_patcher/mf/patcher.py` | `patch_mf(rom: Rom, output_path, patch_data: MarsSchemaMF, status_update)`; `apply_base_patch(rom)` always runs first, cannot be skipped; full step order recorded in §5.2. VERIFIED |
| E5 | `mars-patcher` runtime dependencies | WebFetch of `https://pypi.org/pypi/mars-patcher/json` | 0.18.1, Python >= 3.10, GPL-3.0; runtime dependencies `jsonschema`, `frozendict`, `typing-extensions`. VERIFIED |

No emulator was run. No measurement needed one: the item-grant and door-hook questions are queued as spikes S3-S4.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Build on Fuse (run it, then post-process, as diamondsoul does) | No foreign item type, no second character, one RNG stream, closed and unlicensed; permission limited to DiamondSoul's site (report 11) |
| Two ROMs plus an AP-style client as the product | Contradicts the lead's "one integrated world, no visible game switch". Kept only as S0 for play-testing |
| Python generator (AP-first) | Splits from the lead's TypeScript stack. Needs a server or Pyodide for the web anyway. AP compatibility is achievable via SeedSpec and the JSON vocabulary |
| Randovania as the generator host | Its model is one game per world. A two-game, two-character hybrid fights its schema (report 07). Its Fusion data is still the seed |
| Per-character duplicated graphs (one Aria graph for Soma, one for Samus) | Doubles maintenance. The capability layer keeps one graph per game |
| Items that grant raw native effects only (no CGI) | Breaks once a character visits the other engine; cross-engine state has to live in one place anyway |
| One BPS base patch over the combined image | Fails because the MARS output differs per seed (E4) |
| Cross-game enemy mixing in early stages | Needs AI ports; no precedent; the 4-palette Aria limit (report 04) |

## Spikes, in order

1. **Pyodide + mars-patcher in a Web Worker** (1-2 days). Run `patch_mf` on the lead's Fusion ROM in Node-hosted Pyodide
   with a sample MARS JSON. Success: output byte-identical to CPython `mars-patcher` 0.18.1 for 3 seeds. On failure
   (for example `rpds-py`), fall back to option C for the subset of writers S1 needs.
2. **Logic seed converters** (3-4 days). Randovania Fusion DB to fxa-logic, and cvaos CSVs to fxa-logic after the
   licence confirmation. Success: all 126 Fusion and 118 Aria locations reachable with all items; generic AP-style tests
   (all-state reaches all, empty-state reaches something) pass; 1,000 native-mode seeds fill in under 60 s total.
3. **MARS obtain-path hook for foreign items** (2 days). Locate `ObtainMinorLocation`/`ObtainMajorLocation` in the pinned
   MARS output (MARS ships symbols, `mf_u.sym`), hook it to read `ForeignItemByLocation`, and set a CGI bit.
   Success: in aos-runner `--no-aos`, a MARS seed with one `NONE` minor grants the CGI bit and shows the custom message.
4. **Aria pickup-collect routine and subtype 9** (2-3 days). Find the collect path from Fuse's candidate hook sites
   (addresses only) with rom-query and disassembly; add subtype 9. Success: in aos-runner, a pickup with subtype 9 sets
   the CGI bit and its flag `0x02000360` bit, with no crash or duplicate pickup on room re-entry.
5. **Boundary-door table and arrival-safety check** (1-2 days, generator only). Tag the 32 Aria and 34 Fusion boundary
   records with `facing`, `arrival_free` and exclusions. Success: the generator's self-test rejects a deliberately
   unsafe pairing and accepts 1,000 shuffled seeds.
6. **SeedSpec v0 and patcher skeleton** (2 days). TypeScript patcher steps 1, 2 (stub), 5 and 6 on separate halves,
   before a combined layout exists. Success: a native-mode SeedSpec yields two playable patched halves whose placements
   match the spoiler (emulator spot-check, one run each).

## Decisions needed from the lead

| Question | Options | Recommendation |
|---|---|---|
| Project licence | GPL-3.0-or-later; MIT (no MARS or Randovania) | GPL-3.0-or-later |
| Fusion base | MARS as a pinned dependency; fork now; own non-linear Fusion | Dependency now, fork when S4 needs it |
| Aria logic seed | cvaos CSVs (after confirmation); hand-write from the lead's knowledge; ask fusecv for Fuse's logic | cvaos plus the lead's review; ask fusecv only if the lead wants Fuse parity |
| Generator language | TypeScript (browser-first); Python (AP-first) | TypeScript with a JSON logic and SeedSpec contract |
| Is the S1 compromise acceptable (a crossing swaps the character until ports exist)? | yes; no (wait for S3) | Yes, as a temporary milestone; it makes the loop testable early |
| Character switching rule once both ports exist | persist through doors and switch at save rooms; free switch; the character is chosen per seed | Persist through doors and switch at save rooms (to be checked with the loop panel) |
| Meaning of foreign items per character (table §2.4) | translated / inert / stat per item | Hand to the gameplay-loop panel; the logic supports any choice |
| Ask the `cvaos` and MARS maintainers about licence and collaboration | yes / no | Yes, before spike 2 |
| Should S0 (AP two-world play-test) be run by the lead? | yes / no | Yes: it costs an evening and informs every loop decision |

## Not checked

- Aria's pickup-collect routine, the Aria door-transition routine and the meaning of pickup subtypes beyond the
  histogram. The subtype = Fuse item type mapping is INFERRED.
- Whether the Aria collected-pickup bitfield is at `0x02000360` and how many free flag indices exist (Fuse's 160..191
  pool is from docs).
- Fusion `sEventBasedConnections` length: my scan says 64 entries before `0xFF`, the decomp says 60 (E2).
- Fusion tank-block locations: not read from the ROM; 103 minors comes from MARS (report 02).
- Which Fusion doors are sector tubes and which are elevators; their facing; whether any Aria vertical door could join
  the boundary set. No room geometry was reviewed.
- Pyodide's support for `rpds-py` and `frozendict`, and Pyodide's download size and licence (ASSUMED MPL-2.0).
- The licence status of the `cvaos` world folder beyond the repo-root MIT; the FLIPS licence (ASSUMED GPL-3.0).
- Whether the AP rule-builder API is still current (report 07 read it; I did not).
- Every movement number behind the example capability rules (slide clearance, Soma jump heights, Samus in 32 px Aria
  cells): the example edges are placeholders.
- CGI size and placement against the real save budget. That belongs to the save and combined-ROM studies.
- No emulator run this session.

Spike scripts: `tools/spikes/randomizer-core/{aria_census.py, fusion_census.py, logic_spike.py, example_world.json}`.
Output: `build/randomizer-core/aria_census.json` (counts and addresses only, no ROM bytes).
