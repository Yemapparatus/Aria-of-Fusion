# M2: Fusion boundaries in a MARS seed

Status: working tool, one real seed built and checked. 2026-11-11. Builds on `port-mars-bounds.md` (sections 5 and
7: MARS's elevator and shortcut shuffle is pure data; a crossing exit fires only while its door is AREA_CONNECTION).

## 1. What a seed says now

A seed file (`seeds/*.json`, read by `tools/mars_seed.py`) may carry one new key:

```
"fusion_bounds": {"links": "<links file>", "elevators": "vanilla" | "shuffle",
                  "shortcuts": "vanilla" | "shuffle", "rng": <int>}
```

- Every Fusion end the links file uses (as exit or arrival) is a **crossing end**. Its elevator or tube keeps its
  vanilla pairing, so its door stays AREA_CONNECTION and our exit hook (`fusion_try_exit`, `src/fusion/crossing.c`)
  sees it.
- Every other end of MARS's lists is **Fusion-internal**. With "shuffle" they are paired among themselves by a
  seeded shuffle (`rng`); with "vanilla" MARS's field is not written at all.
- `tools/mars_seed.py` writes MARS's `elevator_connections` and `sector_shortcuts` from this. A seed that has
  `fusion_bounds` and also sets either field under `"mars"` is refused. So a boundary is described once.
- Without `fusion_bounds`, both fields still pass through under `"mars"` as before. VERIFIED by reading
  `patch_data`: `"mars"` is copied into the patch data unchanged.

**The patcher's shapes** (read at build time from its `mf/data/schema.json` and `mf/connections.py`; VERIFIED by
reading):

- `elevator_connections = {elevator_tops: {TOP: BOTTOM}, elevator_bottoms: {BOTTOM: TOP}}`. There are 10 named tops
  and 10 named bottoms. The schema demands at least 10 properties in each map, so a seed must give all of them. The
  two maps are applied separately. `tools/mars_seed.py` always writes them as inverses.
- `sector_shortcuts = {left_areas: [6 sectors], right_areas: [6 sectors]}`.
- The second number in the patcher's `ELEVATOR_TOPS` and `ELEVATOR_BOTTOMS` tuples is a **door** index, not a room as
  its comment says. VERIFIED: `MAIN_HUB_TO_SECTOR_1` = (0, 0x43) = Main Deck door 67, which is the
  `md-s1-elev-md` end in `crossings/fusion.json`.

**Rules the helper enforces** (`bounds_patch_data`):

1. A boundary is crossed whole (rule 1 of `port-mars-bounds.md`). If one end of an elevator or a shuffled tube
   crosses, its vanilla partner must cross too, or the seed is refused. The vanilla elevator partner comes from the
   patcher's names: a top `A_TO_B` pairs with the bottom `B_TO_A`, and `X_TOP` with `X_BOTTOM`. Vanilla tube pairing
   is read from the vanilla ROM: each left tube door's destination door. That gives left_areas [3,1,5,2,6,4]. VERIFIED
   by the `show` output, which agrees with the table in `port-mars-bounds.md` section 2.
2. Crossed ends keep their vanilla pair (rule 2). An end that is not an area connection in vanilla (the Operations
   Deck, Main Hub and Habitation Deck elevators) cannot be a crossing end.
3. Free ends are shuffled only among free ends. So no Fusion-internal door is pointed into a crossing room.
   Shortcut shuffles never send a sector's tube to the same sector.

## 2. The checker

`python3 tools/mars_seed.py check ROM LINKS [SEED]`, also callable as `mars_seed.check()` or `check_rom()`. It
prints addresses and counts only, and exits 1 on any failure. It reads the area-connection table through the
literal at 0x0806945C, and reads at most the patcher's 34 + 8 entries, because a moved table has no terminator.
Door lists come from 0x0879B894, an address MARS does not move.

For each Fusion **exit** in the links file it checks that:

- the door exists;
- its type is AREA_CONNECTION;
- its source room is the record's room;
- no earlier AREA_CONNECTION door of the same room overlaps its box. The hook takes the first match, so an
  overlapping earlier door would take over.

It also reports the door's entry in the table.

For each Fusion **arrival** it checks that the door exists and that its source room is the record's room.

Two more checks:

- No other door in the ROM still leads into a crossing exit's door: the one-way partner of `port-mars-bounds.md`
  section 5.
- With SEED, every elevator door carries the destination door and type that the generated `elevator_connections`
  imply. This proves that MARS wrote our data.

## 3. The real run

The seed is `seeds/mars-elev-shuffle.json`. It has the items and starting kit of `demo-open.json`. Its
`fusion_bounds` uses `seeds/links-mars-elev2.json`: the 8 links of `crossings/links-world.json` that touch the two
ends of the Main Deck - Sector 1 elevator and of the Main Deck - Sector 2 elevator. That file was written by
`tools/spikes/mars-seed-bounds/subset_links.py`. Elevators are set to "shuffle" with rng 1, and tubes to "vanilla".

```
python3 tools/mars_seed.py build seeds/mars-elev-shuffle.json build/mars-seed-bounds/mars-elev-shuffle.gba
python3 tools/mars_seed.py check build/mars-seed-bounds/mars-elev-shuffle.gba seeds/links-mars-elev2.json seeds/mars-elev-shuffle.json
```

Results:

- **The seed builds.** MARS's patcher accepted the generated data. VERIFIED: an 8 MiB ROM was written, with SHA-1
  19ada0bf...
- **The check passes.** VERIFIED, output in `build/mars-seed-bounds/check-elev2.txt`:
  - The table was moved to 0x0849F014, and 42 entries were read.
  - The ROM has 34 AREA_CONNECTION doors.
  - All 4 exits are AREA_CONNECTION in the right rooms. Their table entries are 0, 10, 1 and 14.
  - All 4 arrivals are good.
  - No ordinary door leads into a crossing end.
  - All 20 elevator doors match the generated data.
- **The 8 Fusion-internal elevator tops and 8 bottoms really are shuffled.** VERIFIED from the `show` output, for
  example `MAIN_HUB_TO_SECTOR_3 -> MAIN_HUB_BOTTOM` and `OPERATIONS_DECK_TOP -> SECTOR_3_TO_MAIN_HUB`.
- **Negative control 1: the same ROM against all of `crossings/links-world.json` fails.** Two exits fail,
  `md-s3-elev-md` and `md-s6-elev-md`, with "type 2, not AREA_CONNECTION". Those two elevators were shuffled into
  Main Deck bottoms, which is exactly the failure that section 5 of `port-mars-bounds.md` predicts. VERIFIED, output
  in `build/mars-seed-bounds/check-world.txt`.
- **Negative control 2: MARS's earlier test seed fails.** `build/mars-bounds/mars-shuffle.gba` checked against
  `links-world.json` fails on `md-s6-elev-md` (door 72), the door named in `port-mars-bounds.md`. VERIFIED.
- **Negative control 3: a half-crossed boundary fails.** The vanilla ROM with a links file that crosses only
  `md-s1-elev-md` fails with "door 0 of area 1 still leads into crossing end area 0 door 67". VERIFIED.
- **The vanilla ROM passes.** It passes against `links-world.json` and against `links-mars-elev2.json`. VERIFIED.
- **The seeded ROM boots into play.** `tools/spikes/mars-seed-bounds/boot.py` pressed through the title and reached
  MARS's opening navigation screen, with gCurrentArea 0 and room 0. VERIFIED by looking at
  `build/mars-seed-bounds/boot/boot.png`.

The unit tests are in `tools/tests/test_mars_seed.py`, on synthetic lists and a synthetic 8 MiB image. All 22 tests
in that file pass. VERIFIED by running them. In the full `make test-unit` run there was 1 failure, outside this
file: `test_framework` EmulatorLockTest saw the machine-wide emulator lock held, because other agents were running
emulators at the time.

## 4. Not done, and open points

- **The combined image was not built or run.** This needs a Fusion base entry in `layout.json`, which I was not
  allowed to add. So no crossing was walked through on this seed. INFERRED that the hook fires: the checker proves
  that the door match `fusion_try_exit` needs holds in the ROM.
- **Our shuffle does not check whether the seed can be beaten.** It pairs free ends at random. MARS's own randomizer
  front end applies a logic check that is not reproduced here. Decision for the lead: either accept MARS's pairing
  from MARS's randomizer and only validate it with `check`, or add logic.
- **A shuffle can create new Fusion-internal boundaries** (rng 1 appends Operations Deck top, Main Hub top and
  Operations Deck bottom). `tools/fusion_bounds.py` and `crossings/fusion.json` do not list them. That is harmless
  while they stay internal. But `fusion_bounds.py` reads the vanilla table at 0x083C8B90, so it is wrong for a
  shuffled seed (`port-mars-bounds.md` rule 5). `mars_seed.connection_table()` is the reader to use.
- **The sector-number graphics** of crossed ends are unchanged. MARS redraws the hub numbers for its own pairing, and
  the sign of a crossing still shows a sector (open question in `port-mars-bounds.md` rule 4).
- The tube shuffle was tested on synthetic data only. No real tube-shuffle seed was built.
