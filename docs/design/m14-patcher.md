# M14: the patcher (round R2, lane P, 2026-11-22)

The patcher turns a seed's SeedSpec (`m14-seedspec.md`) and the player's two ROMs into the image. It is shaped for
the web page (`m14-web.md` 3 and 4, package W0): every seed's data is written into fixed tables at patch time, the
code is built once per release, and the patch path is pure Python. The plan's row is `m14-randomizer.md` 3 (P); the
lanes and the shared resources of round R2 are in the coordinating session's notes (`R2-ram.md`).

Order of the work (the coordinating session's brief): 1 the seed region's skeleton, 2 seed data out of compiled code,
3 one code bundle, 4 the image in pure Python, 5 MARS's per-seed writes, 6 the header and the CLI, 7 the randomizer
image's composition. This page records each step as it lands.

## 1. The seed region (step 1, done)

### 1.1 What it is

`layout.json` region **`seed`, 0x097E0000-0x097F0000** (64 KiB), taken from the end of `samus_in_aria`, which no tool
or unit names (VERIFIED: `grep` over `src/` and `tools/` at 5830d00; and every image of section 1.3 has only the fill
byte there before this change). `layout.json` `"seed"` lists who may put tables where (`ranges`, as `R2-ram.md`
grants them) and the tables themselves (`tables`):

| Range | Owner | Tables now |
|---|---|---|
| 0x097E0000-0x097E7FFF | P | `header` 0x097E0000-0x097E00FF; step 2 adds the crossing tables, Soma's start and both pickup tables |
| 0x097E8000-0x097E9FFF | D | `drops` (reserved for lane D, no writer yet) |
| 0x097EA000-0x097EBFFF | GA | `castle_goal` (reserved for lane GA, no writer yet) |
| 0x097EC000-0x097EC0FF | GF | `station_goal` (reserved for lane GF, no writer yet) |
| 0x097EC100-0x097EFFFF | free | ask the coordinating session |

`tools/layout.py` checks it at every load: ranges and tables inside the region, no overlaps, each table inside a range
of its own owner, names unique, no two defines alike (unit tests `SeedLayoutTest`).

### 1.2 The interface (for lanes D, GA and GF)

- **Code never names a table's address.** Every unit gets, as build defines (`-D` for C and `.S`, `--defsym` for `.s`,
  as `AOF_FRONT_ART` is passed): `AOF_SEED_REGION`, `AOF_SEED_REGION_SIZE`, and for each table `AOF_SEED_<TABLE>`
  (its address) and `AOF_SEED_<TABLE>_SIZE`; for each field a writer lists in `FIELDS`, `AOF_SEED_<TABLE>_<FIELD>`
  (that field's address); and the constants a writer lists in `DEFINES`. `combined.json` `defines` shows them all.
- **A writer** is a module of `tools/rando/patch/`, listed in `TABLES` in `tools/rando/patch/__init__.py` (one line
  each), with `OWNS` (the tables it fills), `write(image, spec, layout)` and optionally `FIELDS` and `DEFINES`.
  `image` is the assembled 32 MiB image (a `bytearray`, written in place), `spec` the SeedSpec's keys plus `"image"`,
  `layout` the parsed `layout.json`. Helpers: `table(layout, name)` (its bus addresses), `offset(layout, addr)`,
  `put(image, layout, name, data, at=0)`. Pure Python, standard library only, no subprocess, no file read beyond the
  arguments, no ROM byte in the source.
- **`spec["image"]`**, in every image: `swap_rule` (0 never, 1 save rooms; the SeedSpec's when the image has one),
  `samus_pickups`, `soma_pickups` (the castle's and the station's pickup tables are in the image), `one_pool`,
  `hero_units`. **An image built without a seed** has no other key: its writers write what such an image needs, or
  nothing (the table keeps the fill byte).
- **`spec["sources"]`** (added in step 2, commit named in section 2): `{table: data assembly text}` for the tables
  whose content the composer (the build, or the patcher from a SeedSpec) prepared as the generators' text. Lane P's
  `asmtables.py` owns them; `write_all` refuses a source for a table no writer owns. Other lanes need not use it.
- **A table starts with a version byte.** The header's byte 0 is its version, then its magic.
- **The build runs every writer after the image is assembled** (units, guarded patches, the GBA header), in `TABLES`
  order, and **refuses a writer that writes outside its own tables**: inside the seed region by comparing the bytes,
  outside it by hashing everything else before and after each writer (`write_all`). The build's `--seedspec FILE`
  (`build(seedspec=...)`) gives the writers a SeedSpec; its swap rule becomes the image's (a different `--swap-rule` is
  refused). `combined.json` `seed` names the SeedSpec's seed, code and data version (or null), `image` and the writers.
- **Merging:** each lane edits its own entry in `layout.json` `seed.tables` and its own line in `TABLES` in place,
  and adds further entries right after its own; the entries are kept apart by blank and comment lines so the merges
  stay apart.

### 1.3 The header table (0x097E0000, 256 bytes; `tools/rando/patch/header.py`)

| Offset | Size | What |
|---|---|---|
| +0x00 | 1 | version (1) |
| +0x01 | 7 | magic `AOFSEED` |
| +0x08 | 1 | the SeedSpec version the image was made from (0: no seed) |
| +0x09 | 1 | the swap rule (`AOF_SEED_HEADER_SWAP_RULE`; 0 never, 1 save rooms) |
| +0x0A | 1 | the pickup tables in the image: bit 0 the castle's (`AOF_SEED_PICKUPS_SAMUS`), bit 1 the station's (`AOF_SEED_PICKUPS_SOMA`) |
| +0x0B | 1 | the one item pool (1) |
| +0x0C | 4 | spare settings bytes (0) |
| +0x10 | 16 | the generator's data version (ASCII hex) |
| +0x20 | 8 | the seed (little-endian) |
| +0x28 | 2 | the seed code's length (0 none; 0xFFFF longer than the field: see the spoiler) |
| +0x30 | 208 | the seed code (ASCII) |

No code reads the header yet: the kernel's swap rule is still its compiled byte, and the pickup modes still compile-time
defines. Step 2 makes them the bytes the code reads.

### 1.4 Measured: no image changes outside the region

VERIFIED (run, 2026-11-22): `tools/spikes/patcher/variants.py` builds 17 variants with a tree's own
`tools/build_combined.py`: the Makefile's images (`combined`, `demo`, `demo-mars`, `demo-mars` with both pickup
tables, `samus-mode`, `samus-mode` with `--one-pool`) and the options the emulator checks use (no save layer, the
selector, cold-boot arrivals into each engine with a test hook, each hook unit alone and none, the bare MARS base with
an arrival, the hero units with swap rule `never`, the ship's departure, the statue-loop links). Built at 5830d00 (the
tree from `git archive`, its SHA-1s equal the Makefile's: `combined` 3152d49e, `demo` 736119a5, `demo-mars` 84de7320,
`samus-mode` 7635fffb) and at this step, then compared: **all 17 equal outside the seed region; at 5830d00 the region
is all fill in every one; at this step the only bytes written are the header's 256.** So the new defines change no
compiled byte (they are named by no code yet), and the image's SHA-1s change only by the header. An image built with
seed 1's SeedSpec (`--seedspec build/rando/1/seedspec.json`) equals the image without it outside the region, and its
header reads back seed 1, `AOF1-0YuLNtSprtVRSjUytlSKBQA`, data version `e23973ccdd3b7391` (VERIFIED, run).

New SHA-1s at this step (VERIFIED, run): `make demo` 157cdc80, `demo-mars` 61c787df, `samus-mode` 20c9c9ac,
`combined` 23cf9830. They differ from 5830d00's by the 256 header bytes alone (above).

### 1.5 The checks and their mutations

`tools/tests/test_patch.py` (unit tests, no ROMs; in `make test-unit`). `tools/spikes/patcher/mutate.py` breaks the code
one way at a time and runs them (VERIFIED, run):

| Mutation | Fails |
|---|---|
| `header-swap-rule-misplaced` (the swap rule written at +0x0C) | `test_seed` |
| `confine-region-off` (no compare inside the region) | `test_other_table_in_region_refused` |
| `confine-outside-off` (no hash outside the region) | `test_outside_region_refused` |
| `writer-imports-subprocess` | `test_imports` |
| `writer-reads-a-file` (`open` in the header's `write`) | `test_runs_with_subprocess_and_files_blocked` (`subprocess.run`, `Popen`, `os.system` and `open` blocked while `write_all` runs on a 32 MiB image with the real layout) |

The layout's own refusals (a table outside its owner's range, overlapping tables, a range outside the region, a name
twice, a define made twice) are tests in `SeedLayoutTest` that build a broken layout and expect the refusal.

## 2. Resources taken

- ROM: region `seed` 0x097E0000-0x097F0000 (from `samus_in_aria`, which now ends at 0x097E0000); its ranges as
  `R2-ram.md` grants them. No RAM, patch site, OBJ tile, palette row or save-chip byte.

## 3. Not done yet

Steps 2-7 (this page's opening list).

## 4. Questions for the lead

None yet.
