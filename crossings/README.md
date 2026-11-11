# Crossing data

The crossing points of the interleaved world, one file per engine plus one file of links. `tools/crossings.py`
validates them and generates the tables the kernel and the hook units use (`make crossings` checks and prints the
ids; every `make combined` regenerates them into `<out>/gen/`).

| File | Owner | Content |
|---|---|---|
| `fusion.json` | Fusion track | Fusion's arrival points and exits, with the record fields the Fusion hooks need |
| `aria.json` | Aria track | Aria's arrival points and exits, with the record fields the Aria hooks need |
| `links.json` | shared (later: the seed generator) | which exit leads to which arrival (every image) |
| `links-demo.json` | integration | the demo's links (`make demo`, `make demo-mars`, `build_combined.py --links`, `make combined LINKS=`): the lead's pair plus a way to a castle save statue |

All addresses in these files are **vanilla** addresses. No ROM bytes.

## Engine file

```json
{
  "engine": "aria",
  "arrival_fields": [ {"name": "room", "type": "rom_ptr", "comment": "room header"},
                      {"name": "x", "type": "s16"} ],
  "exit_fields": [ {"name": "door", "type": "rom_ptr"} ],
  "arrivals": [ {"name": "dance-hall-03-23", "comment": "...", "room": "0x08xxxxxx", "x": 236} ],
  "exits": [ {"name": "dance-hall-03-23", "comment": "...", "door": "0x08xxxxxx"} ]
}
```

* **Field types:** `u8 s8 u16 s16 u32 s32` and `rom_ptr` (a vanilla ROM address of this engine; the generator adds
  `ARIA_DELTA` for Aria). Values may be numbers or `"0x..."` strings and are range-checked.
* Every record gives a value for every declared field, plus `name` (lower-case letters, digits and `-`, unique within
  its list) and an optional `comment`. Unknown keys are refused.
* The engine track owns its field lists and may change them; the tables and C structs are regenerated on every build.

## Arrival ids

An arrival id is 16 bits: **engine << 15 | local index**, engine 0 = Fusion, 1 = Aria. The local index is the
1-based position in the engine's `arrivals` list, so **keep the order stable** once an id is used (append new
arrivals at the end). Local index 0 is not a record: it means "a normal boot of that engine" (`0x0000` Fusion,
`0x8000` Aria). `0xFFFF` is never valid. The kernel only uses the engine bit and checks the local index against the
engine's arrival count.

## Links

```json
{ "links": [ {"exit": "fusion/s1-west-tube", "arrival": "aria/dance-hall-03-23"} ] }
```

An exit appears at most once. An exit with no link gets target `0xFFFF`: the hook should then leave the vanilla
destination alone. An arrival may be the target of several exits.

## What the generator writes (`<out>/gen/`)

| File | Content |
|---|---|
| `crossings.h` | `ARRIVAL_<ENGINE>_<NAME>` ids, `EXIT_<ENGINE>_<NAME>` exit indexes, `struct FusionArrival`, `struct FusionExit`, `struct AriaArrival`, `struct AriaExit`, extern declarations of the tables and counts |
| `crossings.inc` | the same ids plus `<ENGINE>_ARRIVAL_SIZE`, `<ENGINE>_ARRIVAL_<FIELD>` offsets (and the same for exits) for assembly |
| `crossings_fusion.s`, `crossings_aria.s` | `.rodata` tables, linked into that engine's hook unit only: `<engine>_arrivals[]` (each record starts with `u16 id`), `<engine>_arrival_count` (u32), `<engine>_exits[]` (each record starts with `u16 target`), `<engine>_exit_count` (u32) |
| `crossings.json` | the resolved ids, targets and layouts |

Records follow C layout rules (each field aligned to its size, record size a multiple of the largest field), so the
assembled tables and the C structs agree; the header carries a `_Static_assert` on each size.

## Current content

| Id | Arrival | Linked from (links.json / links-demo.json) |
|---|---|---|
| `0x0001` | `fusion/s1-west-tube`: Sector 1 tube room 49, through tube door 1/49/d107 (left edge) | `aria/dance-hall-03-23`; in the demo also `aria/save-room-03-21` |
| `0x0002` | `fusion/md-docking-hall`: Main Deck room 3, through hatch door 0/3/d2 (test point) | nothing |
| `0x0003` | `fusion/s1-save-room`: Sector 1 save room 19, through its left hatch door 1/19/d40 (**test data**: the checks reach a save station through it with the front-probe hand-over or as a cold-boot or start arrival; no station is reachable on foot from the tube room) | nothing |
| `0x8001` | `aria/dance-hall-03-23`: Dance Hall transition room `03-23`, right edge (as through 04-03 door 1) | `fusion/s1-west-tube` |
| `0x8002` | `aria/castle-corridor-00-00`: Castle Corridor `00-00`, right edge (test point) | nothing |
| `0x8003` | `aria/dance-hall-03-20`: Dance Hall `03-20`, right edge (as through 03-21 door 0), beside the save room `03-21` | demo only: `aria/dance-hall-03-23-west` |

Exits: `fusion/s1-west-tube` (the tube door 1/49/d107) → `0x8001`; `aria/dance-hall-03-23` (door record of `03-23`
door 1) → `0x0001`. This pair is the lead's example; the `crossing-*` checks and every image use it
(`docs/design/m1-crossing-prototype.md`). Two more exits are linked **only in `links-demo.json`**:
`aria/dance-hall-03-23-west` (`03-23` door 0, the ordinary door into `03-13` everywhere else) → `0x8003`, and
`aria/save-room-03-21` (the save room's only door) → `0x0001`. Why: from `03-23` a new Soma cannot walk to any save
statue (`03-13` is closed between room x 471 and 552; `docs/design/m1-crossing-prototype.md` A.2), so the demo's
castle is `03-23` → `03-20` → the save room → back to Samus. An exit with no link keeps its vanilla door, so the two
demo exits are ordinary doors in every image built with `links.json`.

## What an arrival record decides, now that progress survives a crossing

An arrival record says **where** the hero arrives: area, room and door (Fusion); room, screen position, camera,
facing and the current sector/room bytes (Aria). It does not say **who** arrives: when the hero left that engine before in the
current adventure, the engine resumes from its live copy on the save chip (everything its own save file holds), and
only the position comes from the record; on the first arrival of an adventure (after New, or after a death before the
first save; on test images with a cold-boot arrival, after every power-on) the engine starts
its new game, and the record's story fields (Fusion's event and hatch security level) apply. On the MARS base
(`--fusion-base mars`) they do not: a fresh Fusion arrival takes MARS's own new-game state, whose security levels are
a bit mask and whose event 0 means "no event" (`docs/design/m1-mars-base.md` section 6). Design and results:
`docs/design/m1-shared-save.md` section 16; checks `crossing-progress` and `crossing-native-save`. A resumed arrival
is a file load for Fusion: an arrival into a room with a save pad finds the pad's platform lowered, as after loading a
save there, and it rises 120 frames after Samus is off it (mf `SavePlatformIdleAfterPrompt`; VERIFIED in the emulator
with arrival 0x0003, `adventure-station`). A crossing never makes a checkpoint (decision L2). A new arrival
record therefore needs no save data, and a link can be changed without touching the save layout.
