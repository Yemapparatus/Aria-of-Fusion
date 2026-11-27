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
| 0x097E8000-0x097E9FFF | D | `drops` (lane D's writer `tools/rando/patch/drops.py`: each Aria enemy's drop and each hero's first record at New, written in `--one-pool` images only; `m14-drops.md`) |
| 0x097EA000-0x097EBFFF | GA | `castle_goal` (reserved for lane GA, no writer yet) |
| 0x097EC000-0x097EC0FF | GF | `station_goal` (lane GF's writer `tools/rando/patch/goal_fusion.py`: go mode's condition on the station; `m14-goal-station.md` 2) |
| 0x097EC100-0x097ECFFF | CP | `compass` 0x097EC100-0x097EC2FF (lane CP's writer `tools/rando/patch/compass.py`: the compass's counted locations by area; `m15-compass.md` 2.2) |
| 0x097ED000-0x097EFFFF | free | ask the coordinating session |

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
  Since step 7 `--seedspec` composes the whole randomizer image from the seed (section 7); a test image that wants a
  SeedSpec for the writers only uses `--seed-tables FILE` (section 7, the integration's option).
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

## 2. Seed data out of compiled code (step 2, done)

Commits: **9f8c748** (the interface change, alone, for the lanes that write tables: lane P's five tables in
`layout.json`, `spec["sources"]`, `asmtables.py`, `dataasm.py`) and the step's own commit after it.

### 2.1 What changed

- **The generated tables are no longer assembled into the units.** The build still makes the same texts
  (`crossings.emit_asm` for both engines, `soma_start_asm`, `samus_pickups.asm`, `soma_pickups.asm`; still written to
  `<out>/gen/` for reading) and gives them to the writers as `spec["sources"]`. `tools/rando/patch/asmtables.py`
  assembles each text with `dataasm.py` (pure Python, the generators' data subset: labels, `.global`, `.balign`,
  `.byte`, `.hword`, `.word`, `.space`; anything else is refused) into its table of lane P's range:

  | Table | Range | Labels |
  |---|---|---|
  | `crossings_fusion` | 0x097E0100-0x097E10FF | `fusion_arrival_count`, `fusion_arrivals`, `fusion_exit_count`, `fusion_exits` |
  | `crossings_aria` | 0x097E1100-0x097E20FF | `aria_arrival_count`, `aria_arrivals`, `aria_exit_count`, `aria_exits` |
  | `soma_start` | 0x097E2100-0x097E28FF | `aria_soma_start_count`, `aria_soma_start` |
  | `samus_pickups` | 0x097E2900-0x097E38FF | `sm_pk_*` (images with the castle's table) |
  | `soma_pickups` | 0x097E3900-0x097E48FF | `soma_pk_*` (images with the station's table) |

  Each table: +0x00 version (1), +0x04 the data's length, +0x10 the data. Largest data measured over the 17 variants
  (VERIFIED, `dataasm_vs_gas.py`): 516, 1176, 256, 900 and 1292 bytes.
- **The units link the labels as absolute symbols** (`units.build`'s extra symbols, the way engine addresses are
  given), each unit exactly the tables it assembled before (the engine hook units their engine's crossings, the Aria
  unit Soma's start, the Samus unit the castle's pickups, the Soma unit and, with `--one-pool`, the Aria unit the
  station's). No source in `src/` changed for this: `extern const u32 fusion_arrival_count;` now resolves to
  0x097E0110. `combined.json` `seed.symbols` lists every label's address and `seed.linked` which unit links which
  table. `nm` shows them as `A`; a link map does not, so `soma_stone.py` reads `seed.symbols` too.
- **The swap rule is the header's byte.** `kernel_swap_rule()` (`src/kernel/swap.c`) reads
  `AOF_SEED_HEADER_SWAP_RULE` (0x097E0009); the compiled byte `kernel_swap_rule_byte` and the define `AOF_SWAP_RULE`
  are gone. `combined.json` `swap_rule.address` names the header's byte.
- **Not done: the pickup modes as bytes the code reads.** The header carries them (bits 0 and 1 of +0x0A, written
  from the image's composition), but `SM_PICKUPS` and `SOMA_PICKUPS` still decide at compile time which code and
  which patches are in the image. Section 11, question 1.

### 2.2 Measured

- **dataasm equals GNU as** on every generated table source of the 17 variants (57 files): the same bytes and the same
  label offsets (VERIFIED, `tools/spikes/patcher/dataasm_vs_gas.py build/patcher/variants/step1`).
- **The code reads the same bytes.** `tools/spikes/patcher/tables_moved.py` compares, for every unit of the 17
  variants and every label it links, the bytes at the label in the unit before the move (cc13e67's build, through
  `nm`) with the bytes at its seed-region address after, over the label's whole span, and checks that the unit's
  symbol is the absolute one there: **203 labels, all equal** (VERIFIED, run).
- **Emulator checks run one at a time on step 2's images** (VERIFIED, all pass): `heroes` (step 1), `crossing-progress`,
  `swap-statue`, `swap-statue-never`, `samus-pickups-mars-demo`, `foreign-station`, `foreign-castle`, `soma-pickups`,
  `soma-pickup-pictures`, `soma-stone`, `x-aria-soma`, `fusion-crossing-data`, `ship-landing`, `samus-mode`,
  `soma-mode`, `world-tour`, `heroes-mars`, `soma-pickups-major`. The full suite runs once at the round's last head
  (section 8).
- **The swap rule is read from the header** (VERIFIED, mutation): `AOF_TEST_MUTATE=seed-swap-flip` (new in
  `tools/emu_checks/_common.py`: the header's swap byte flipped after the build) makes `swap-statue-never` fail with
  "not the statue's own prompt under the rule never": the dialogue is offered because the byte says save rooms.

### 2.3 The images' SHA-1s change (the reason: the tables left the units, and the kernel reads the header)

| Image | 5830d00 | step 1 (cc13e67) | step 2 |
|---|---|---|---|
| `make demo` | 736119a5 | 157cdc80 | 9fb954fc |
| `make demo-mars` | 84de7320 | 61c787df | 60bd49dd |
| `make samus-mode` | 7635fffb | 20c9c9ac | 50f40068 |
| `make combined` | 3152d49e | 23cf9830 | e1dba97e |

Step 1 changed only the header's 256 bytes. Step 2 also changes the units: each is shorter by the tables it no longer
holds, its literal pools point into the seed region, the code and data after the tables moved, and the kernel's swap
rule read is a different load. Every variant without the hero units changes too (the kernel).

## 3. One code bundle (step 3)

### 3.1 What it is

- **One function puts the image together.** `tools/rando/patch/image.py` `place(parts, fusion, aria_relocated, aria,
  layout)` writes both ROMs, the units' binaries, the title art and every guarded patch's bytes (each guard checked
  again against the bytes it covers), then the header (the entry word to `kernel_boot`, the complement; the title and
  game code when given). `build_combined.py` now builds the parts (it compiles the units and assembles the patches:
  `patchspec.build_all`) and calls `place()`; the patcher calls the same function with the bundle's parts. Every image
  built without the station's pickup table is byte for byte what step 2 built (16 of the 17 variants; VERIFIED).
- **The bundle** (`tools/rando/patch/bundle.py`; `build_combined.py --bundle`, `<out>/bundle.json`): the parts (base64),
  the addresses the units were linked with for the seed tables' labels (`seed_symbols`), `layout.json`, the release's
  crossing records, the ROMs' and the MARS base patch's hashes, the composition and the defines. It is scanned against
  vanilla Fusion, the Fusion base and Aria before it is written (`romscan.py`: every 32-byte window at a 32-byte step,
  single-value windows skipped) and refused if a window is found.
- **Labels that grow from seed to seed get a fixed capacity** (`asmtables.CAPACITY`: `soma_pk_minor` 0x200 bytes,
  `soma_pk_things` 0x400, `soma_pk_adds` 0x100, `soma_pk_pic` 0x100; the station's minor rows run to the last spot a
  table names), so every label after them lies at the same address for every seed and the bundle's links hold. Every other label's length is fixed by the release; the patcher compares each seed's label addresses with the
  bundle's and refuses a seed that would move one. Images with the station's table changed by the padding (`make
  samus-mode` 58faaf2a); `tables_moved.py` still finds the same bytes at all 203 labels (VERIFIED).
- **`tools/rando/patch/make.py` `make_image(fusion, aria, bundle, relink, base_patch, sources, seedspec, fusion_base)`**
  is the patch path: the ROMs checked by SHA-1 (plain words for another region, a modified ROM or a bad dump), MARS's
  base patch (`tools/bps.py`), the relocation (`tools/reloc_aria.py` `parse_relink`, new: the list's bytes, no file),
  `place()`, the label check, the seed writers. Everything comes in as arguments.

### 3.2 Measured

- **The bundle's image equals the build's** (VERIFIED, `tools/spikes/patcher/bundle_equal.py`): the one-pool Samus
  mode composition built with `--bundle`, then `make_image()` with subprocess blocked from the bundle, the ROMs, the
  relink list, the base patch and the build's own table texts: SHA-1 109718a1 both, in 0.4 s.
- **The scan found one table of ours equal to Fusion's:** the Soma unit's `SIN` (src/soma/combat.c), 130 bytes of
  floor(256 sin(2 pi a / 256)), written as mathematics in stage 4, is Fusion's quarter-sine table at 0x080A4FA8
  (96 bytes in three windows; VERIFIED by reading both). It is exempted by name with that reason
  (`build_combined.py` `BUNDLE_SCAN_EXEMPT`, listed in the bundle's `romscan_exempt`). Section 11, question 2.
- **The randomizer's bundle found a second kind:** 32 bytes of the Fusion unit (`fusion_arrive`'s literal pool: eight
  Fusion RAM addresses, 0x03000025 to 0x03004E38) equal a pool of Fusion's own at 0x08080640 that names the same
  variables in the same order (VERIFIED by reading both). `romscan.py` now skips a window made only of RAM, I/O and
  video addresses (0x02000000-0x07FFFFFF), and the bundle lists each one it skipped (`romscan_address_windows`).
  Section 11, question 2.
- Unit tests (`MakeImageTest`): the whole patch path on a synthetic 256 KiB world (two ROMs, a relink list, a unit, a
  guarded patch, the header's title and code, a seed table) with `subprocess.run`, `Popen`, `os.system` and `open`
  blocked; refusals of another ROM, a guard that does not hold, labels the bundle did not link there, another relink
  list. Mutations (`mutate.py`): `guard-unchecked`, `labels-unchecked`, `relink-unchecked` fail `test_refusals`;
  `capacity-ignored` fails `test_capacity_fixes_what_follows` (VERIFIED, run).

## 4. The image in pure Python (step 4)

The patch path is `tools/rando/patch/compose.py` `patch_seed()`: `mars.seeded_base()` (section 5), `compose.sources()`
and `make.make_image()` (section 3). What it runs, against the brief's list of subprocess callers (VERIFIED by reading
each and by the tests below):

| Caller before R2 | On the patch path now? |
|---|---|
| `units.py` (the compiler) | No: the units come from the bundle, compiled once (`make rando-bundle`) |
| `patchspec.py` (assembles the `asm` and `longjump` kinds) | No: the patches' bytes come from the bundle (`patchspec.build_all` at bundle time); `place()` checks each guard against the player's bytes |
| `mars_seed.py` (MARS's patcher as a child Python) | No child any more: MARS's `patch_mf` runs in the same Python (section 5); `mars_seed.build()` uses the same function |
| `world_links.py` (imports subprocess for its connectors) | Not imported by the patch path (`crossings.resolve` and `emit_asm` only). The generator imports it (lane G's `crossing_ends`; lane X2's file): an import, not a call |

Also on the path, pure: `tools/bps.py` (MARS's base patch), `tools/reloc_aria.py` `relocate` and the new
`parse_relink` (the list's bytes, no file), `tools/crossings.py` `resolve` and `emit_asm`, and lane D's
`samus_pickups.asm` and `soma_pickups.asm` given the ROMs' bytes (they read a ROM by its configured path only when
none is given).

- **Check (c):** `MakeImageTest.test_whole_path_blocked` runs `make_image()` (a synthetic world) with
  `subprocess.run`, `Popen`, `os.system` and `open` blocked; `rando-equal` runs `patch_seed()` on the real ROMs with
  `subprocess.run` and `Popen` blocked (section 8). `PureTest.test_imports`: every module of `tools/rando/patch/`
  imports only the standard library, the pure tools above and `mars_patcher`, and those tools' module-level imports
  are held to the same list.
- **Not pure yet** (for the web page, R3): lane D's two generators still open their seed files when given a path (the
  patch path gives them documents) and `aria_doors.Aria()` reads the configured ROM (the patch path builds the object
  from bytes); MARS's patcher reads its own package's data files (they ship with it).

## 5. MARS's per-seed writes (step 5)

- **Does MARS's patcher need rpds-py on our path? No** (VERIFIED, `tools/spikes/patcher/mars_no_rpds.py`). With
  `jsonschema`, `referencing` and `rpds` blocked from import and subprocess blocked, `mars_patcher.mf.patcher.patch_mf()`
  on the ROM in memory with `seeds/demo-open.json`'s patch data gives the `mars-demo` base that layout.json records
  (1526a62f): the bytes MARS's own `patch()` wrote as a child process, with validation, before R2. Only `frozendict`
  and `typing_extensions` of its packages are imported. rpds-py comes in only through `mars_patcher.patcher.patch()`'s
  schema validation (jsonschema, then referencing, then rpds), which the patch path does not call.
- **So the Fusion half's items are MARS's own writes, not ours.** `tools/rando/patch/mars.py` `patch_data(spec)` makes
  MARS's patch data from SeedSpec:
  - each station location's item by MARS's name, `NONE` where the seed puts one of Soma's things or a castle item
    (the station's table gives those instead);
  - the Metroid count, and Samus's starting security levels and abilities;
  - an 8-character seed hash from the seed code;
  - no elevator or shortcut changes: our exit hook takes every linked end.

  `seeded_base(fusion, base_patch, data)` runs `patch_mf` in process on bytes: `mars_patcher.rom`'s file access is
  handed bytes for its two names, and the base patch is applied by MARS's own `BpsDecoder` from the bytes given. The
  build validates the data against MARS's schema first (`mars_seed.seeded`); the patch path does not.
- **mars_seed.py has no child process any more.** The `mars-demo` base it builds is the same bytes (above), and nothing
  is written beside the clone's sources (`sys.dont_write_bytecode` while it runs; VERIFIED: no `__pycache__` in the
  clone afterwards).
- **Not copied into `third_party/mars/` yet:** the patch path imports MARS's patcher from the configured clone
  (`MARS_PATCHER`). The web page (R3) needs it packed, and each file is then scanned against both ROMs first.
- Unit tests: `SeedComposeTest.test_mars_patch_data` (seed 1: 23 majors, 103 minors, every spot's MARS item as the
  SeedSpec says, `NONE` for the rest) and `test_mars_refuses_a_short_seed`. Mutations `mars-soma-as-tank`,
  `mars-count-unchecked` (VERIFIED, run).

## 6. The header and the command line (step 6)

- **The header:** title `AOF RANDO`, game code `AOFE` (the lead, 2026-11-21), written by `image.place()` from the
  bundle's parts (`build_combined.py` `header=`, set by the randomizer's composition); the complement is recomputed.
  **ASSUMED: `AOFE` is used by no released game.** The directive asks for that check; nothing here can look it up
  without a download. Every image without the randomizer's composition keeps Fusion's title and code.
- **The command line:**

  ```sh
  python3 -m tools.rando patch [--fusion ROM] [--aria ROM] (--code CODE | --seed N [--settings FILE]) [--bundle FILE] [--out DIR]
  ```

  `tools/rando/patch_cli.py` runs the generator, then `compose.patch_seed()`, and writes `Metroidvania - Aria of
  Fusion Randomizer <seed code>.gba`, `spoiler.txt`, `seedspec.json` and `patch-report.json` into `build/rando/<seed>/`.
  The ROMs, the relink list, the base patch and MARS's patcher default to the configuration.
  - `make rando SEED=N` runs it.
  - `make rando-bundle` builds the bundle first (about 2 minutes with its ROM scan).
  - `make rando-build SEED=N` makes the same seed the build's way.
- VERIFIED (run): seed 1 takes about 9 s by the command line, the generator included.

## 7. The randomizer image's composition (step 7)

**The writers-only option** (added by the integration, R2 batch 1, 2026-11-22, on the coordinating session's word):
`build_combined.py --seed-tables FILE` (`build(seed_tables=...)`) hands a SeedSpec only to the seed region's writers
(`TABLES`), as `--seedspec` did before this step. Its swap rule is the image's and every writer fills its tables from
it; the links, Soma's start, both pickup tables and the Fusion base stay the caller's (`--links`, `--soma-start`,
`--samus-pickups`, `--soma-pickups`, `--fusion-base`): no MARS per-seed writes, no `compose.sources()`, no castle
entity writes. It is for test images such as lane D's (`drops-*`, `foreign-*` of `m14-drops.md`, which give the drops
writer a seed's drops beside their own pickup tables). It is refused together with `--seedspec` and with `--rando`.
`combined.json` `seed.seed_tables` names its seed, code and data version (`seed.seedspec` stays null). `--seedspec`
keeps the meaning below. VERIFIED (run at the integration's merged tree): lane D's eight checks pass with it, and
`DROPS_MUTATE=repeat` (`drops-castle`, 7 problems) and `no-first` (`drops-first-records`, 6) still fail them.

- **`build_combined.py` `RANDO_OPTIONS`** (also `--rando` and `rando_build()`):
  - all hook units and both hero units;
  - the one item pool with both pickup tables;
  - the bare MARS base (a seed adds MARS's writes);
  - the ship's departure and the flight after the Omega (`ship_depart`);
  - both sides of the goal (added by the integration, R2 batches 1 and 2): the station's (`station_goal`: lane GF's
    `AOF_GOAL_FUSION` and `AOF_GOAL_SEED`, in the bundle too, which is built without a seed) and the castle's
    (`goal`: lane GA's `AOF_GOAL`, `m14-goal-castle.md`);
  - New as Samus at her ship (`fusion:md-docking-bay-ship`) and as Soma at the castle's start
    (`aria:castle-start-00-00`), with the character select offering both;
  - the header above.

  The swap rule (the header byte), the links, Soma's start, both pickup tables and the castle's entities come from the
  seed. Group `samus-mode` (Mina's and Arikado's way back) is not in it; lane GF is moving it out for this composition.
- **A seed's data** (`compose.sources()` and `castle_writes()`, the same for the build and the patcher):
  - the crossing tables from SeedSpec `links` (`crossings.resolve` on the release's records, which the bundle holds);
  - Soma's start from his start items (Grave Keeper: `soma_pickups.start_writes`);
  - **the castle's table** (`samus_pickups.asm` on a document made from the seed): Samus's item or the infant Metroid
    at a castle pickup, Aria's own elsewhere. Lane D's generator now takes `"gets": null` for Aria's own (noted to the
    coordinating session);
  - **the station's table** (`soma_pickups.asm` on a document): each station spot with one of Soma's things or a castle
    item, with MARS's item there `NONE`. Lane D's generator now takes a document and `all_souls=False`, and draws the
    charged swing at a tank spot with the ability canister's picture;
  - **the castle's own pickups** ("our Aria pickups", `m14-randomizer.md` 3). Each castle room pickup where the seed
    puts one of Soma's things or a book gets that thing in its room entity, as Fuse's randomizer writes it: subtype =
    Fuse's code >> 8, item = its low byte (2 item, 3 weapon, 4 armour, 5-8 the four soul kinds). It is written into
    Aria's data at the entity's address (`image.write_aria`: inside Aria, never on a guarded patch's bytes). **ASSUMED
    that a red soul (subtype 5) at a room pickup works in play:** vanilla has none and Fuse's randomizer places them,
    but none has been played here;
  - drops (lane D), the books' text and Graham's souls (lane GA) and go mode's condition (lane GF) are those lanes'
    tables in the seed region, read from the same SeedSpec.
- **Every location is held** (section 12, since the coordinating session's decision on question 3): the patcher
  refuses a seed that puts an item where the image cannot hold it, and the generator never makes one.

## 8. The checks (the brief's (a), (b) and (c)) and their mutations

| Check | What | Mutation that fails it (VERIFIED, run) |
|---|---|---|
| `rando-equal` (emulator suite; no emulator run, about 85 s) | (a) Seed 1: the bundle built in the randomizer's composition (not scanned there), the seed's image the build's way and the patcher's way (`patch_seed()`, subprocess blocked): equal byte for byte (608fbcb6 both); the header `AOF RANDO` / `AOFE`; the seed region's header names seed 1, its code and its swap rule | `AOF_TEST_MUTATE=check:rando-table-byte` (one byte of `aria_arrivals` changed in the patcher's image): "differs from the build's (first pages 0x097E1000)" |
| `rando-boot` (about 45 s) | (b) The same seed's image. New as Samus is Samus in Main Deck room 0 under her ship (Fusion running, Soma's switch off); New as Soma is Soma in the castle's 00-00 (Aria running, Samus's visitor hook off); every frame judged and every chip store's owner checked (the tracer's session rules). Read from the image's own data: a station spot holding the spoiler's Samus item in MARS's minor table (Energy Tank), a station spot holding the spoiler's Soma thing in the station's table with MARS's `NONE` (Black Cloak), a castle pickup holding the spoiler's Samus item in the castle's table (Missiles), a castle pickup holding the spoiler's Soma thing in its entity (Potion) | `check:rando-entity` (the entity put back to the ROM's bytes) fails at that location; `check:rando-start` (Soma expected at Samus's start) fails |
| `tools/tests/test_patch.py` (unit tests, no ROM) | (c), and the rest of sections 1.5, 3.2, 4 and 5 | `tools/spikes/patcher/mutate.py`: 11 mutations, each fails its test |

Not checked in play: picking any of those items up, a crossing on a seed's links, a swap on the seed's image, the
seed's finale. The spoiler locations are read from the image's tables, not touched in the game.

**The full suite at 38e655c** (VERIFIED, `make test JOBS=10`, 2026-11-22; the first attempt stopped on "No space left
on device" with six lanes running, and was re-run): 368 unit tests OK plus the one expected failure; **395 of 395
emulator checks pass** (R1's 393 and `rando-equal`, `rando-boot`), none skipped.

**The images' SHA-1s at 38e655c** (VERIFIED, run): `make demo` 9fb954fc, `make demo-mars` 60bd49dd, `make
samus-mode` 6b447c4a (the station table's capacities, section 3), `make combined` e1dba97e; seed 1 by the command
line and by the build 608fbcb6.

**Lane D's two notes** (relayed 2026-11-22, `m14-drops.md` 8): (1) the seed's Samus starting items are MARS's
`StartingItems`, written by MARS's per-seed writes (`mars.patch_data` `starting_items`), and every seed writer runs
after them by construction: MARS's writes make the Fusion base, which `place()` puts into the image before
`write_all()` runs the writers, on both paths; (2) Soma's start (`aria_soma_start`) comes from SeedSpec
`starts.soma.items` (`compose.station_doc` `start`, then `soma_pickups.start_writes`: Grave Keeper for seed 1).

## 9. Resources taken

- ROM: region `seed` 0x097E0000-0x097F0000 (from `samus_in_aria`, which now ends at 0x097E0000) and its ranges as
  `R2-ram.md` grants them. In lane P's range, the tables of sections 1.3 and 2.1 (0x097E0000-0x097E48FF);
  0x097E4900-0x097E7FFF is still free in P's range. No RAM, patch site, OBJ tile, palette row or save-chip byte.
- Aria's data: per seed, the castle room pickups' entity records (section 7), never a guarded patch's bytes.

## 10. Not done

- The pickup modes as run-time bytes (question 1).
- MARS's patcher packed for the page (`third_party/mars/`), and lane D's generators reading no file at all (R3).
- ~~The castle's three candles take only the filler (section 12): the patcher writes no candle yet.~~ Done in batch
  14 (2026-11-26): lane D made them room pickups with flags of their own, lane D2 lets any thing stand there
  (`m14-drops.md` section 0).
- Nothing of a seed was played: none of its items, crossings or swaps (section 8).
- The check of the `AOFE` code against the released games (section 6).

## 11. Questions

1. **The pickup modes as run-time bytes** (the brief's step 2; `m14-web.md` W0 (a)). The header holds them. Making
   `SM_PICKUPS` and `SOMA_PICKUPS` switches the code reads at run time means about 45 sites, and the ten patches that
   name the defines would then always be applied and fall through at run time. The sites are `#ifdef` blocks in:
   - `src/samus/`: `pickups*.c`, `sound.c`, `candles.c`, `life.c`, `samus.c`;
   - `src/soma/`: `pickups.c`, `combat.c`, `blues.c`, `sound.c`, `soma_gfx.c`, `soma.c`, `numbers.h`.

   Most are lane D's files, which D is changing now. The randomizer's image always has both tables, so its one code
   bundle is built with both defines on and needs no switch. **Recommendation:** keep the two defines as part of the
   bundle's composition (the header records them, and the patcher refuses a bundle that is not the randomizer's
   composition); revisit only if a setting ever turns either table off.
2. **Bytes of ours equal to a game's** (section 3.2). Two kinds were found:
   - the Soma unit's quarter-sine table (mathematics, equal to Fusion's);
   - a literal pool of the Fusion unit's `fusion_arrive`: eight Fusion RAM variables named in the order a Fusion
     routine's own pool names them (vanilla 0x08080640; 32 bytes of addresses).

   The scan exempts the first by name and skips windows made only of RAM, I/O and video addresses. The bundle records
   both (`romscan_exempt`, `romscan_address_windows`). **Recommendation:** accept both rules (a formula's values, and
   addresses our `symbols.txt` already names, are not the games' data), and have the page's release check (W3) use
   the same rules.
3. ~~Seed locations the image cannot hold yet.~~ Decided by the coordinating session (2026-11-22): support what is
   small, a placement rule and a refusal for the rest. Built: section 12.

## 12. Every location held (the coordinating session, 2026-11-22: "A seed must never lose an item")

After lane I's batch 1 (bf17a0f, merged here), seed 1 (then `AOF1-0keLNtSprtVRMrOwNFSKBQA`) still put 7 items where the
image could not hold them. Each kind, and what was done:

| Kind (seed 1's locations) | Done |
|---|---|
| Soma's things at MARS's security-room spots (`fusion.loc.116`, `117`, `119`: `LEVEL_1`, `LEVEL_2`, `LEVEL_4`) | **Supported.** The Soma unit already gives a seed row's things at any major spot, the security rooms included (`soma_pk_major_obtain`, VERIFIED by reading: every index below 24; the foreign record has 32 major bits). The station's table now has rows for them: `tools/soma_pickups.py` `SECURITY_SPOTS` (MARS's rooms from its location list: Sector 2 room 26, Sector 3 room 4, Sector 5 room 10, Sector 4 room 26), used by `major_table` where `MAJOR_IDS` says None (lane D's file, a small change; `MAJOR_IDS` itself is unchanged, since `soma_logic.py` reads its None entries as the security levels). MARS gives `NONE` there |
| A keycard in the castle (`aria.loc.item_2f`) | **Supported:** only the patcher's write was missing. Lane D's castle table takes "Level 0" to "Level 4" (`m14-drops.md` 4); `compose.castle_doc` now gives keycards to it |
| Castle entities that are not room pickups (`aria.loc.item_73`, `item_74`, `item_75`: the Dance Hall's lower candle, the Eastern Reservoir's Arc Demon candle, the Arena's top candle; entity types 2, 2 and 3) | **A placement rule:** they take only the filler. `tools/rando/gen/data/patcher.json` `unheld` (part of the data version) and `tools/rando/gen/unheld.py`, used by the fill in two places (`fill.py`: no needed copy goes there, and `_rest` gives them the filler). The patcher leaves them as they are (Aria's own candle). **Superseded in batch 14
(2026-11-26):** they are made room pickups (flags 160-162) and hold any thing; `unheld` is empty (`m14-drops.md` 0) |
| The charged swing at a castle pickup (`aria.charged_swing`; on lane I's batch 2 tree seed 1 put it at `aria.loc.item_3c`, and lane I's dd2a49f sent it to the unsupported list) | **Refused, not lost, until lane D's row format arrives** (the coordinating session: it is to be supported; lane D builds the castle runtime and reports the castle table's row for it, and `castle_writes` then writes it). Meanwhile a placement rule, `special_not_at`, keeps "special" things off the castle's pickups, so no seed is refused for it; the patcher refuses it if one ever does (`compose.unheld`). Lane I's `_fuse_code` (None for an id with no Fuse code) is kept |

- **The patcher refuses** (`compose.unheld`, from the SeedSpec alone, then the ROM-based composing): a pool item at an
  unheld location, a special thing at a castle pickup, one of Soma's things at MARS's `ARC_DATA_2` (which MARS never
  gives; no SeedSpec names it today), a kind the station's table does not take; and anything `castle_doc`,
  `castle_writes` or `station_doc` cannot place. `patch-report.json` no longer lists what is lost: there is nothing.
  `kept_aria_own` names the three candles.
- **Seed 1 now** (VERIFIED, run). At bf17a0f with the rule: `AOF1-mZ-LNtSprtVRMjBPS1WKBQA`, image e8c66fa0. On lane
  I's batch 2 tree (ba69404, merged here; GA's landing record changed the data version again):
  **`AOF1-wleLNtSprtVRMktOSVOKBQA`, image dad2f182**, the command line's and the build's alike, beatable from both
  starts, the charged swing at a station spot (`fusion.loc.98`).
- **Unit tests** (`EveryLocationHeldTest`, about 3.5 minutes of `make test-unit`, the generator's 5 s a seed):
  - seeds 1-40 with the default settings: `compose.unheld` finds nothing, and every candle holds the filler;
  - the generator's lists equal the patcher's (`UNHELD`, `SPECIAL_NOT_AT`, `FILLER` against `patcher.json` and
    `pool.json`);
  - a seed with a pool item at a candle is refused ("never lose an item").
- **Mutations** (`mutate.py`, VERIFIED, run): `unheld-rule-off` (the fill may use the candles) fails
  `test_seeds_1_to_40`; `unheld-not-refused` (the patcher's first refusal skipped) fails `test_refused`.
- **With the ROMs** (`tools/spikes/patcher/seeds_held.py`, VERIFIED, run at bf17a0f and again on ba69404): seeds 1-40
  composed on the bare MARS base and vanilla Aria (the castle's entity types and flags, MARS's tables): none refused.
- **Run on the merged tree** (ba69404 + this lane, VERIFIED): `make test-unit` 395 OK plus the one expected failure;
  `rando-equal` and `rando-boot` pass (spoiler locations: a castle pickup's Energy Tank in the castle's table, a castle
  pickup's Armor of Water in its entity, a station spot's Morph Ball in MARS's table, a station spot's Eversing in the
  station's table). The full suite was not run here: lane I runs it for batch 2.

## 13. JonataGuitar's recolour as an option (batch 8, 2026-11-23)

The coordinating session's brief: "Symphony of the Colors" v1.0 by JonataGuitar (`<diamondsoul>/vendor/palettes/
symphony-of-the-colors-v1.0.bps`, 141,702 bytes, SHA-256 03de3b16..., the lead relaying JonataGuitar's permission),
copied under `third_party/` after a scan of its literal bytes against both ROMs, then a cosmetic setting "Castle
palette". m1 4113479 is merged here.

Measured (VERIFIED, `DIAMONDSOUL_DIR=<diamondsoul> python3 tools/spikes/patcher/palette_ranges.py`; the file copied
byte for byte, SHA-256 as above, then removed again: nothing of it is committed):

- **What it changes:** applied to the verified Aria by `tools/bps.py` (all three CRC32s pass), 134,688 bytes in 5,588
  runs of changed bytes (diamondsoul's 181 ranges are those runs joined), 69,801 aligned 16-bit colours,
  0x080E5382-0x0860AD6A, as diamondsoul's `docs/PALETTES.md` says.
- **Our things in its ranges:**
  - no guarded patch site on Aria (every unit's `patches.json`, each guard's length);
  - the Soma unit's `sa_aria_soma_palette` (0x082097D8, read at run time for Soma on the station; the test units
    `soma-all`, `soma-gfx`, `soma-hero` name it too). With the recolour Soma would wear JonataGuitar's colours on
    the station too, the same as in the castle (INFERRED: the unit reads the image's Aria);
  - two 12-byte "entity records" of room 11-00 (0x085236C8, 0x085236D4) that our room walk reads. The recolour changes
    nearly every byte of them, so they are palette data the walk runs into, not entities (INFERRED). No SeedSpec
    location is there, and the patch path reads only the clean Aria's bytes;
  - none of the tables the patch path reads (`soma_pickups` `ICON_TABLES`, `ARIA_OBJ_ROWS`, `COMMON_SHEET`,
    `SOUL_ROWS`).
- **The scan fails.** 44 of its literal 32-byte windows (TargetRead data; 140,055 bytes in 586 runs) occur in the Aria
  ROM, and 51 windows of the file as a whole do (romscan's rule: a window at a 32-byte step found anywhere in the
  ROM, one-value windows skipped). None occur in Fusion. These are colours the recolour sets equal to palettes Aria
  already has elsewhere. By CLAUDE.md's rule (no ROM bytes in any committed file) and the page's (W3: no ROM bytes in
  the release; `make web-pack` refuses them in our own files), the file cannot be committed or packed as it is.
  Section 11, question 4.

**Question 4, answered** (the lead, 2026-11-23: "Yes, re-encode it"). Built:

- **The file:** `third_party/symphony-of-the-colors/symphony-of-the-colors-v1.0-aof.bps` (140,799 bytes, SHA-256
  0a3f74fc...), our re-encoding, made by `tools/palette_reencode.py` from JonataGuitar's original (read from
  `<diamondsoul>` at the maker's run, never committed). Every run of the target equal to the source at the same place
  is a SourceRead, every changed run of 8 bytes or more that the source holds elsewhere a SourceCopy from the player's
  own ROM, the rest literal. The tool checks the original's SHA-256 and target CRC32 (00d0fddf), that the new patch
  gives exactly the original's target, and that no 32-byte window of either ROM is in it (VERIFIED, run: about 6
  minutes). README: "Symphony of the Colors v1.0 by JonataGuitar, re-encoded for this project (the same colours)",
  the readme's thanks (LagoLunatic, sorrow, Pehtronos), the permission as the lead relayed it, not relicensed; a
  THIRD-PARTY.md row.
- **The setting** `castle_palette`: `aria` (Aria's own, the default) or `symphony`. It is cosmetic
  (`settings.COSMETIC`, as the compass): out of the fill's random streams, and the data version does not include it,
  so it changes no placement; the seed code carries it. The page gets it under Display as "Castle palette"
  (`tools/rando/schema.py`), with the help text saying Soma's station colours follow it. The spoiler names it with the
  credit.
- **The patch path:** `tools/rando/patch/palette.py` `recolour()` applies it to the clean Aria (`tools/bps.py`, its
  CRC32s, then the target CRC32 again) and `make.make_image(aria_look=)` relocates the recoloured Aria in place of
  the clean one. Every guard is still checked on the clean bytes; the compose step reads the clean Aria. The callers:
  `compose.patch_seed(palettes=)`, the command line and the page's worker (`palette.read_files`), and the build with a
  SeedSpec (`build_combined.py`, the same recolour before its relocation).
- **The pack:** `tools/web_pack.py` packs the re-encoded file and its README (`DATA`).
- **`make test-unit`** at this head: 443 OK plus the one expected failure.
- **Reading, as recorded:** Soma's colours on the station follow it, since the Soma unit reads his palette from
  Aria's (`sa_aria_soma_palette`, 0x082097D8).

**Checks:**

| Check | What | Mutation (VERIFIED, run) |
|---|---|---|
| `CastlePaletteTest` (unit tests) | The setting is cosmetic and under Display. Seed 1 with the palette on has the same locations, links, goal, starts, swap rule, compass and data version as without, another code, and the credit in its spoiler. The encoder copies what the source holds (a synthetic case). `make_image` with a look differs from the plain image exactly where the look does. With the ROMs: the committed file gives 69,801 changed colours in 0x080E5382-0x0860AD6A, none at a guarded patch site, and no ROM window | `palette-places` (the setting not cosmetic) fails `test_no_placement_changes`; `palette-look-ignored` fails `test_only_the_look_changes_the_image` |
| `tools/spikes/patcher/palette_look.py` (emulator, one look) | Seed 1 built both ways, New as Soma, the castle's 00-00. 114,220 of 115,200 screen bytes differ. The images differ in 134,688 bytes inside Aria's region (0x088E5382-0x08E0AD6A, the recolour moved by ARIA_DELTA), besides the seed's code (the seed region's header and MARS's seed hash at 0x0874xxxx). Screenshots `build/patcher/palette-look/aria-00-00.png` and `symphony-00-00.png`, looked at: the corridor's pale blue-grey stone becomes dark brown and black, with green statues; Soma is drawn in both | |
| `make web-equal` (VERIFIED, run at this head) | The middle seed is now built with the palette on (`tools/web_equal.py` `PALETTE_SETTINGS`: the command line from settings, the worker from the code). Seeds 1-3: the worker's images equal the command line's (bf40d4a6, ecf4a72c with the palette, `AOF1-pzOLNtKpVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRMjM1MFGKBQA`, its spoiler naming the palette and the credit, 22666a5f). `make web-pack`: no ROM window in its 301 blobs, the re-encoded file included | (W2's `--mutate table-byte`) |
