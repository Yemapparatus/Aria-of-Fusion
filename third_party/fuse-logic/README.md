# Fuse's Aria logic (copied with fusecv's permission, as relayed by the lead)

Everything here is the work of **fusecv** (Fuse's Aria of Sorrow Randomizer 2), as the lead's diamondsoul project
decoded it from Fuse's page. It is not relicensed by this project; credit to fusecv. Used on the lead's word of
2026-11-17 ("copying Fuse's requirements is allowed if you can assign equivalents to the samus powers") and
2026-11-21 ("You should be able to get logic via Fuse's randomizer, we have permission").

| File | What | From |
|---|---|---|
| `logic-defs-b.txt` | Fuse's normal ("defs-b") requirement file | diamondsoul `research/fuse-data/logic-defs-b.txt` |
| `items.json` | Fuse's 118 item locations: the room entity record each replaces, Fuse's area, the node of Fuse's graph maps where it is collected, Fuse's label | diamondsoul `docs/re/fuse-logic.md` 4.7 |
| `graph/*.graphml` | Fuse's 13 graph maps (its default logic, AreaTechTiers2), byte-identical, under Fuse's own file names (`arena.graphml` ... `topfloor.graphml`) | diamondsoul `research/fuse-data/m04.graphml` ... `m16.graphml` (webpack modules 4-16 of Fuse's page; the names from Fuse's `XmlMap$`, fuse-logic.md 4.1) |
| `aria-graph.json` | the maps and Fuse's rules around them (the skills, flags, triggers, door pairs and door records of fuse-logic.md 4.4-4.6 and 7.1) in the combined randomizer's graph format | made by `tools/rando/logic/convert_aria.py` |
| `golden-placements.json` | Fuse's own placements for its Normal and Area presets, 20 seeds each (page version 20260913): the test of the converted graph | diamondsoul `docs/re/golden/fuse-presets.json` (Fuse's console log, run by the lead's harness on the user's ROM; no ROM data) |

Readers: `tools/samus_random.py` (defs-b with Samus's equivalents); `tools/rando/logic/` (the graph, the combined
randomizer's Aria logic; `docs/design/m14-logic.md`).
