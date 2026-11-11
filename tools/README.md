# Tools

Everything here is Python 3 standard library plus the Arm GNU toolchain, driven by the top-level `Makefile`.
Outputs go to `build/` (git-ignored). Nothing in this directory contains ROM bytes or data from fusecv's lists; patch
guards are SHA-1 hashes of the bytes they expect (vanilla's, or a Fusion base's such as MARS's).

## Setup

1. Put the clean ROMs under `roms/` (default paths below) or point `FUSION_ROM` / `ARIA_ROM` at them.
2. Copy `config.example.env` to `config.local.env` (git-ignored) and set at least `GBA_RUNNER` and
   `ARIA_RELINK_DATA`. Any key can also be set in the environment, which wins over the file.
   Relative paths resolve against the repository root.
3. `make check-env && make verify-roms`, then `make test`.

| Key | Default | Used by |
|---|---|---|
| `FUSION_ROM` | `roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba` | everything |
| `ARIA_ROM` | `roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba` | everything |
| `ARM_TOOLCHAIN_BIN` | `.tools/arm-gnu-toolchain-14.3.rel1/bin` | `make combined` |
| `GBA_RUNNER` | none | `make test` (headless mGBA, aos-runner 1.1.0) |
| `ARIA_RELINK_DATA` | `third_party/fusecv-relink/relink-data.json` | `make aria-reloc` / `make combined` (fusecv's relink list, included with permission) |
| `MARS_BASE_PATCH` | `ref/mars-release-0.14.1/extracted/bin/m4rs.bps` | optional: the Fusion base `mars` (`make demo-mars`, `BASE=mars`, the `mars-*` checks). A local download, never committed; checked by the SHA-1s in `layout.json` "fusion_bases" |
| `MARS_PATCHER` | `ref/mars-patcher-py` | optional: a clone of MARS's per-seed patcher, run in place by `tools/mars_seed.py` for the seeded Fusion base `mars-demo` (`make demo-mars`, `adventure-mars`, `mars-open`). It also needs the Python packages of `make mars-pydeps`. Never committed. |
| `EMU_SLOTS` | `1` | how many emulator sessions may run at once on this machine. `tools/emu.py` and `tools/sram_trace.py` queue for a slot (lock files `build/.emu.lock*`). Raise it only when the lead allows heavy use of the machine; `tools/test_emu.py --jobs N` and `make test-emu JOBS=N` need at least N. |
| `ARMIPS`, `NODE` | none | reported by `make check-env`; no target uses them yet |

## Make targets

| Target | What it does |
|---|---|
| `make check-env` | Reports versions of Python, `arm-none-eabi-{as,ld,objcopy,gcc}`, the runner, and whether the relink list exists (plus the optional MARS base patch, armips and Node). Exits 1 if a required item is missing. |
| `make verify-roms` | Checks both ROMs' size and SHA-1 against `layout.json`. |
| `make aria-reloc` | Moves Aria by `ARIA_DELTA` (writes `build/aria/aria-relocated.bin` and the gate image `build/aria/aria-reloc-gate.gba`). |
| `make combined` | Runs `aria-reloc`, generates the crossing tables, builds the kernel and hook units, applies their guarded patches and writes `<OUT>/combined.gba` (32 MiB) and `<OUT>/combined.json`. Variables: `UNITS=all|none|fusion|aria` (default all), `OUT=build/<variant>` (default `build`), `ARRIVAL=aria:0|fusion:1|aria:<name>|0x8001` (cold-boot arrival), `TESTHOOKS=fusion-to-aria,...`, `SAVE_LAYER=0` (leave the kernel's save layer out; default 1), `BASE=vanilla|mars` (the Fusion base, default vanilla; `docs/design/m1-mars-base.md`), `START=fusion:s1-west-tube` (where New begins; default `layout.json` front_end.start_arrival), `SELECTOR=1` (no screen: the v0 selector at power-on, for tests), `LINKS=crossings/links-demo.json` (another links file; default `crossings/links.json`). Without `ARRIVAL` and `SELECTOR` the image powers on to the kernel's new/continue screen (`docs/design/m1-front-end.md`). |
| `make demo` | Builds the lead's demo image `build/demo/aria-of-fusion-demo.gba`: both hook units (`--units all`), no cold-boot arrival, so power-on shows the kernel's new/continue screen (`docs/design/m1-front-end.md`); New begins with Samus in Sector 1's west tube room (the start arrival `fusion:s1-west-tube`); the demo's links (`crossings/links-demo.json`) add the way from `03-23` to the Dance Hall save statue and back to Samus. How to play it: part A of `docs/design/m1-crossing-prototype.md`. It prints the image's SHA-1; `adventure` builds and tests the byte-identical image (its summary records `image_sha1`). `frontend-screen` tests the same build with the default links; the crossing checks (`crossing-progress`, `crossing-native-save`, `crossing-roundtrip-fusion`, `crossing-held-keys`) test it with the default links and the cold-boot arrival `fusion:s1-west-tube` instead of the screen. |
| `make demo-mars` | The same demo built on MARS's 0.14.1 base patch plus the demo seed `seeds/demo-open.json` (Fusion base `mars-demo`, `DEMO_MARS_BASE`): `build/demo/aria-of-fusion-demo-mars.gba` (via `build/demo-mars/`), with the demo's links, byte-identical to the image `adventure-mars` tests; prints its SHA-1. `frontend-screen-mars` tests the same build with the default links, the `mars-*` checks with the default links and the cold-boot arrival. Needs `MARS_BASE_PATCH`; stops with a message naming it otherwise. How to play it and what you will find: `docs/design/m1-mars-base.md` section 10. |
| `make fusion-bases` | Lists the Fusion bases and whether each can be built here (`tools/fusion_base.py list`). |
| `make mars-pydeps` | Downloads the six pinned Python packages MARS's patcher needs into `.tools/mars-pydeps/` (`tools/pydeps.py install`). Run it only with the lead's approval; nothing else in the build downloads anything. |
| `make crossings` | Validates `crossings/` and prints the arrival ids, links and record layouts (`python3 tools/crossings.py check crossings/links-demo.json` for the demo's links). |
| `make guards` | Checks every unit's patch guards against the ROMs, for every Fusion base available here (each patch against each base it applies to, with that base's guard). |
| `make test` | `test-unit`, then `test-emu`. About 5 minutes on the lead's laptop (160 unit tests, 63 emulator checks; about a minute and a half with `JOBS=10`; 5 min 4 s measured from `make clean` on 2026-11-11). The MARS checks (`mars-*`, `frontend-screen-mars`, `save-checkpoint-mars`, `fusion-checkpoint-mars`, `aria-checkpoint-linked-mars`, `adventure-mars`) print SKIP and do not fail the run without the local MARS patch. |
| `make test-unit` | Unit tests in `tools/tests/` (synthetic data; no ROMs or external tools needed). |
| `make test-emu` | Emulator checks (`tools/test_emu.py`); builds `combined` first. `CHECKS="a b"` picks checks, `TEST_OUT=build/<x>/test` picks the output folder. |
| `make clean` | Removes the outputs of these targets only (including `build/demo/` and `build/demo-mars/`). Spike outputs in `build/` are left alone. |

## The combined image

Layout from `layout.json`: Fusion at 0x08000000, Aria relocated to 0x08800000 (`ARIA_DELTA` 0x00800000), then the link
units: the kernel at 0x09000000, test-only units at 0x0900C000, Aria hooks at 0x09010000, Fusion hooks at
0x09800000; 0xFF elsewhere, 32 MiB in total. The header is Fusion's with word 0 changed to `b 0x09000000`, so the
cartridge enters `kernel_boot` (`src/kernel/boot.s`, ARM):

* an arrival built in with `--cold-boot-arrival` (tests): the cold-boot save rule (below), then write its token and
  start its engine;
* a valid pending-arrival token (IWRAM 0x03007FF4): start the engine it names (the save chip is not touched);
* a front-end image (the default: save layer on, no cold-boot arrival, no `--boot-selector`): the kernel's
  new/continue screen (`docs/design/m1-front-end.md`): two adventure files, New, Continue, Erase; New hands over to
  the start arrival;
* otherwise (`--boot-selector`, or `--no-save-layer`; tests) the cold-boot save rule, then the v0 selector: no key
  starts Fusion's crt0 (0x080000C0); **SELECT held at power-on** starts Aria's crt0 at its new base (0x088000C0).

The kernel also holds `kernel_handover` (hand the machine to the other engine), the token routines, and Fusion's L+R
gate (a guarded patch that keeps the erase-all-saves prompt out of a crossing). Design, measurements and the contract
for the engine tracks: `docs/design/m1-crossing-prototype.md`.

**The save layer** (`docs/design/m1-shared-save.md`, on by default, `--no-save-layer` / `SAVE_LAYER=0` leaves it out):
one 32 KiB save chip shared by both engines in the layout of `layout.json` "save" (`python3 tools/savelayout.py
show`). Seven guarded kernel patches (group "save" in `src/kernel/patches.json`) confine Fusion to its rows (a write
firewall) and shift Aria's view of the chip into its window. The kernel keeps a directory (active adventure file, a
"live copy valid" flag per file and engine) at chip offsets 0x0100 and 0x6D00, and its API (`kernel.h`) lets the
engine units read and set it. Since the front end the directory also records each file's checkpoint (record
format 2, layout version 2): the kernel's commit at a save point, restore at a death or Continue, the reset entry and
the restore entry (`kernel.h`; `docs/design/m1-front-end.md`). The cold-boot save rule of test images (cold-boot
arrival or selector): a power-on or a BIOS soft reset through `kernel_boot` starts a new adventure in file 0 (no
checkpoint, every live copy invalid); the games' own slots are not touched. A front-end image writes nothing at
power-on unless a commit was cut short by a power cut.

SELECT was chosen because Fusion's init only reacts to exactly L+R (its erase-all-saves prompt, mf `src/init_game.c`)
and nothing in either game gives SELECT a boot-time meaning. Measured on vanilla Aria: *any* key held through its
first 30 frames (SELECT and L both tried; 2 frames had no effect) makes the title reach game state 1 on the same frame
(431) but with input already unlocked and a different title animation (unlocked at 431 instead of 791). That is
harmless; the selector only needs the key down at the instant of power-on.

Soft reset (front-end images, since 2026-11-11): Fusion's chord is routed by the Fusion unit to `kernel_reset_entry`
and Aria's BIOS soft reset reaches `kernel_boot`; both show the kernel's screen (`adventure`). What follows describes
test images. Fusion's A+B+START+SELECT reset is handled inside the game (mf `src/softreset.c`, no SWI), so on a test
image it never reaches the kernel. Aria's goes through BIOS SoftReset to 0x08000000, i.e. into `kernel_boot`. Measured in the runner
before the hand-over existed (`config allow-reset 1`): with the chord still held a few frames, Aria comes back to its
title; with SELECT released within about a frame of the reset, the selector sees no SELECT and **Fusion** boots. A
pending token would now start the engine it names instead (the real BIOS SoftReset is documented to clear it).
Not covered by `make test` (the runner stops on a SoftReset unless told otherwise).

**Crossings (M1 prototype):** with both hook units (the default `--units all`), Sector 1's west tube leads to the
Dance Hall transition room `03-23`, and that room's door 1 leads back, both ways with only black in between
(`crossing-roundtrip-*`). **Progress survives a crossing:** when the hero leaves an engine, its unit writes the
engine's complete save state to that engine's live copy and the kernel directory flags it; an arrival resumes from a
flagged live copy (position from the arrival record), otherwise starts a new game (`crossing-progress`;
`docs/design/m1-shared-save.md` section 16, `m1-fusion-track.md` section 14, `m1-aria-track.md` section 11). Both
games' own saves survive crossings (`save-survival`). **Save points** (since the front end, 2026-11-11): a castle
statue or station save is the adventure's one checkpoint and records both heroes; a death in either game returns to
it (black only, no game over), a soft reset in either game reaches the kernel's screen, Continue returns to it, also
after a power cycle; a crossing never saves (`adventure`, `fusion-checkpoint`, `aria-checkpoint*`,
`save-checkpoint`; `docs/design/m1-front-end.md` section 17). In the demo (`crossings/links-demo.json`) `03-23`'s left
door leads to `03-20` beside the Dance Hall save room `03-21`, whose door leads back to Samus.
Title and game code are still Fusion's (`METROID4USA`, `AMTE`) pending the lead's decision.

### Link units

| Unit | Folder | Region | Applied |
|---|---|---|---|
| kernel | `src/kernel/` | `kernel` 0x09000000 | always |
| fusion | `src/fusion/` | `fusion_hooks` 0x09800000 | `--units all` or `fusion` |
| aria | `src/aria/` | `aria_hooks` 0x09010000 | `--units all` or `aria` |
| test units | `src/kernel/testhooks/<name>/` | `test_hooks` 0x0900C000, one after another | `--test-hooks <name>` |

Each folder has `unit.json` (name, engine, region), `symbols.txt` (engine addresses by vanilla address and kind) and
`patches.json` (guarded patch sites). Every `.c`, `.s` and `.S` file in it is built; see `tools/units.py` and the
contract in `docs/design/m1-crossing-prototype.md`.

## Tools

| File | Purpose |
|---|---|
| `projconfig.py` | Loads the configuration (environment > `config.local.env` > defaults); `require()` gives clear errors; `under_build()` guards output paths. |
| `layout.py` | Loads `layout.json` (the one committed layout manifest; its "fusion_bases" table is read by `fusion_base.py`), checks it, and translates addresses. `python3 tools/layout.py aria 0x08002B54` prints the combined-image address; `which ADDR` goes back; `show` prints the regions. Always translate vanilla Aria addresses from research notes with this. |
| `verify_roms.py` | ROM size and SHA-1 check; `verified_rom(game)` is used by the other tools. |
| `check_env.py` | `make check-env`. |
| `reloc_aria.py` | The Aria relocation tool. Reads fusecv's `pointerSites` from `ARIA_RELINK_DATA` (by default the copy in `third_party/fusecv-relink/`) and refuses it unless the SHA-256, site count and block bounds match `layout.json`; refuses the ROM unless its SHA-1 matches; stops if any site does not hold a pointer into vanilla Aria. Rewrites each site's word v to v + `ARIA_DELTA`. Only PC-relative code is left alone, which is correct for a uniform shift. Writes only under `build/` and prints only counts. |
| `build_combined.py` | Builds the image: crossing tables, the save-layout headers (`<out>/gen/aof_save_layout.h`, `.inc`), the kernel unit, the chosen hook and test units (each linked at its region), their guarded patches, the header. Options `--units`, `--out-dir`, `--cold-boot-arrival`, `--test-hooks`, `--define`, `--no-save-layer`, `--fusion-base`, `--start-arrival`, `--boot-selector`, `--links FILE` (another links file, e.g. the demo's `crossings/links-demo.json`); `build()` is the library entry the emulator checks use (`save_layer=False`, `front_end=False`, `links=`). `combined.json` records `boot` ("front-end", "arrival", "selector"), `start_arrival` and `links`; every unit gets `AOF_FRONT_END`, `AOF_START_ARRIVAL`, `AOF_LOCAL_CONTINUE`. |
| `mars_seed.py` | Builds a seeded Fusion ROM with MARS's own per-seed patcher (`show SEED`, `build SEED OUT`): turns a seed file of ours (`seeds/*.json`) into the patcher's patch data, using the patcher's own location list read at build time, and runs the patcher in a child Python (`-I -B`) from the clone named by `MARS_PATCHER`, with the packages of `.tools/mars-pydeps/` and the local `m4rs.bps`. Used by the Fusion base `mars-demo`. |
| `pydeps.py` | The pinned Python packages MARS's patcher needs (`status`, `install`; `third_party/mars-patcher-pydeps/wheels.json`): downloads exactly the pinned wheels from PyPI, checks size and SHA-256, unpacks them into `.tools/mars-pydeps/`. No dependency resolution. `make mars-pydeps`; only with the lead's approval. |
| `bps.py` | Applies a BPS patch with the standard library and checks all three of its CRC32s (`info PATCH`, `apply PATCH SOURCE OUT`, output inside `build/` only). Used by `fusion_base.py` for MARS's Fusion base patch. |
| `aria_bounds.py` | Aria's 16 transition rooms as 32 boundary ends (`list`, `update`): derives each end's arrival and exit record from the ROM's transition list and door records and maintains them in `crossings/aria.json` without moving ids. |
| `fusion_bounds.py` | Fusion's horizontal boundary ends (7 tubes, 3 one-block passages) from `sAreaConnections` and the door tables; maintains their records in `crossings/fusion.json`. Reads the vanilla connection table: on a MARS seed that shuffles connections use `mars_seed.connection_table()`. |
| `world_links.py` | The world link rules (`check [--fusion-rom ROM]`), the bridged-world generator (`gen --seed N`), the list of ends (`ends`) and the reachability graph of areas, sectors and transition rooms (`graph`). A links file with `"rules": "world"` is checked by every build. `docs/design/m2-world-links.md`. |
| `boundary_facts.py` | Loads, validates and prints `crossings/boundary-facts.json`: what each of the 66 boundary ends asks of each hero, with its evidence; checks that every end in `crossings/*.json` has a row. |
| `world_page.py` | The shared world page: turns a links file into the page's ROM form (tiles drawn by our own code, palette, tilemap, link records) and renders it on the host to a PNG. Not used by any image yet. |
| `fusion_base.py` | The Fusion bases (`layout.json` "fusion_bases"): `rom(base)` gives the Fusion ROM the image is built on: the verified ROM for `vanilla`, or that ROM with the base's patch applied (the patch file from its config key must have the recorded SHA-1, and so must the result). Each base has a family and build defines (`AOF_FUSION_MARS=1` for `mars`). `list`, `check [BASE]`, `write BASE OUT`. A later MARS release is a new entry plus its guards and symbols: `docs/design/m1-mars-base.md` section 2. |
| `savelayout.py` | The save-chip layout (`layout.json` "save"): rows and owners, the Aria window, each game's committed and live slots, the directory record (format 2: pack, unpack, choose the newer valid copy), a model of the kernel's slot copies and power-on recovery (`copy_slot`, `recover`, `checkpoint`: what a power-on would find), and the generated headers. `show` prints the rows; `dir FILE.sav` decodes a chip image's directory. |
| `sram_trace.py`, `sram_trace.c` | The save-chip tracer, promoted from `spikes/sram/`: a libmgba driver (built with the host gcc against the SDK beside `GBA_RUNNER` into `build/bin/sram_trace`) that records every store to the save chip with its PC, plus the Python client (takes the emulator lock, 60 s limit) and `classify()`, which attributes each store to its writer by PC (the five store instructions of `src/kernel/save_core.s`, named in `combined.json`; "kernel-copy", the checkpoint copies, may store only into the games' slots) and checks it against the owner rows; `Tracer.mem()` reads bus bytes, `Tracer.pixels()` a frame's pixels, `Tracer.frames(n, watch, stop)` runs up to n frames in one round trip and returns for each frame its number of non-black and white pixels and the watched RAM words (how the `adventure` checks judge every frame); given the session's load profile (`Tracer.reads()`), it also fails any load of the chip from a PC outside RAM. A trace whose event buffer overflowed raises instead of returning a partial trace. |
| `units.py` | Unit discovery (`unit.json`), `symbols.txt` parsing and translation (a line ending in `base=NAME[,NAME]` exists only on those Fusion bases), compile and link of one unit (typed absolute symbols, so Thumb `bl` to engine code is direct). The link refuses `.data`, `.bss`, PLT/GOT sections and any section the unit linker script does not place (`--orphan-handling=error`), so code put in a custom section is never dropped silently; debug sections (of libgcc helpers) are discarded. |
| `patchspec.py` | Patch kinds (`word`, `asm`, `longjump`; add one with `@kind`), SHA-1 guards of vanilla bytes (per Fusion base: a patch may name its `"bases"` and carry `"guards": {"mars": ...}` for bytes a base changed; `guard ... --base mars` prints one), overlap and length checks. Code is assembled for its real site address, including Thumb sites at 2 mod 4 (a Thumb `longjump` is then 10 bytes), and a patch ends at its last instruction or literal. `python3 tools/patchspec.py guard ENGINE ADDR LEN` prints a guard; `check` checks them all. |
| `crossings.py` | Validates `crossings/` and generates `crossings.h`, `crossings.inc`, `crossings_<engine>.s` and `crossings.json`. `check [LINKS_FILE]` / `gen OUT_DIR`; `load(links=)`/`generate(links=)` take another links file. |
| `emu.py` | Driver for the headless runner (JSON lines over stdin/stdout). Kills any runner session after 60 s of wall time. Holds a machine-wide lock (`build/.emu.lock`) while a session lives, so emulator sessions from different processes queue up and never run side by side (`heavy_acquire()` / `heavy_release()` for other emulator drivers). `diff_checkpoint()` compares RAM and video memory dumps against a vanilla run, classifying RAM words as identical, correctly moved pointer, stale, divergent or poison. |
| `test_emu.py` | Runs the emulator checks discovered in `emu_checks/` (`--list`, `--out DIR`, `--jobs N` to run N at once, check names). Results go to `<out>/<check>/summary.json` with screenshots and dumps beside them; images the checks build go to `<out>/images/`. |
| `emu_checks/` | One module per area, each with a `CHECKS` dict (`baseline.py`, `aria_route.py`, `handover.py`, `fusion_crossing.py`, `fusion_save.py`, `aria_crossing.py`, `aria_save.py`, `crossing_roundtrip.py`, `crossing_progress.py`, `frontend_screen.py`, `frontend_menu.py`, `save_baseline.py`, `save_checkpoint.py`, `save_directory.py`, `save_ownership.py`, `save_survival.py`, `mars_base.py`, `fusion_frontend.py`, `aria_checkpoint.py`, `adventure_play.py`); shared helpers in `_common.py` and, for the screen and checkpoints, `frontend_common.py` (no checks). Add a module to add checks. `_common.build_variant()` builds with the save layer unless told `save_layer=False`, and **without the screen** unless told `front_end=True` (an image without a cold-boot arrival then powers on to the v0 selector, so the older checks still reach the games' own titles); `AOF_TEST_SAVE_LAYER=0` in the environment turns the default off for a whole run (variants then get a `-nosave` suffix), which is how crossings are measured with and without it. `base_suffix()`/`base_opts()` build a check's images on another Fusion base (`-mars` variants). `AOF_TEST_MUTATE=name[,name]` breaks every image a run builds (in the image file under `build/`) or asks a check for its own breakage (`check:<name>`), to watch checks fail: the list is in `_common.MUTATIONS`, `docs/design/m1-mars-base.md` section 8 and `docs/design/m1-front-end.md` section 9.3 (the `k-*` kernel mutations). A check may return `None`: `test_emu.py` prints SKIP with the reason (the `mars-*` checks without the MARS patch). |
| `fusion_doors.py` | Fusion door tables for crossing records: `room AREA ROOM` prints a room's doors with type, trigger box, destination and where Samus lands entering through each; `check` validates `crossings/fusion.json` against the ROM (exits must be AREA_CONNECTION doors). Prints numbers only. |
| `aria_doors.py` | Aria room and door records for crossing records: `room SS-RR` prints a room header and its doors; `into SS-RR` lists every door leading into a room (record address, trigger cell, destination camera). Vanilla addresses and numbers only. |
| `tests/` | Unit tests: layout and translation, manifest consistency, ARM branch encoding, header complement, relocation and relink-list rejection, configuration precedence, crossings generator, symbol files, patch specs and guards, unit discovery, the save layout, the directory format and the tracer's attribution (`test_save.py`). |
| `romfacts.py`, `spikes/` | Research and study experiments. Not part of the build. |

### Emulator checks (`make test-emu`)

| Check | Module | Pass condition |
|---|---|---|
| `fusion-boot` | `baseline` | The no-hook image (`--units none`, **without the save layer**) with no keys, at frame 600 (Fusion's title sequence), matches a vanilla Fusion run byte for byte in EWRAM, IWRAM, VRAM, palette and OAM. A few leftover words at the top of IWRAM (the stacks, `emu.STACK_RESIDUE`) are tolerated and counted: the kernel's extra cycles change which instruction an interrupt lands on. START presses must then reach Fusion's file-select/intro game mode (7). |
| `aria-boot` | `baseline` | The no-hook image (without the save layer) with SELECT held for the first 30 frames reaches Aria's title (game state 1, input unlocked) on the same frame as vanilla Aria given the same input, with no divergent RAM words (moved ROM pointers excepted) and identical video memory. |
| `aria-route` | `aria_route` | The gate image (Aria relocated, old window **poisoned**) and vanilla Aria follow the feasibility study's scripted route: title, file select, new game, Soma in control, pause menu, room 0 of sectors 1-10. Every step must land on the same frame, all 10 rooms must be entered, and both checkpoints must show 0 divergent words, 0 poison words and identical video memory. The route covers 11 rooms and no combat, souls, bosses, cutscenes or saves. |
| `handover-*` (all four) | `handover` | All built **without the save layer**, so the hand-over keeps its frame-for-frame proof against vanilla; `save-handover` covers it with the save layer. |
| `handover-quiesce` | `handover` | Test variants where the kernel stops right after the hand-over (from Fusion and from Aria while each plays sound): screen all black, sound, DMA, timers and interrupts off, palette/VRAM/OAM zero, token correct, VCOUNT at the sync line; records the routine's duration. |
| `handover-f2a` | `handover` | Fusion hands over to Aria's normal boot after 120 frames: Aria reaches title and unlock exactly as long after the hand-over as after power-on, and its RAM, video memory and registers then equal vanilla Aria's; the token stays unchanged from the hand-over on. |
| `handover-a2f` | `handover` | The reverse, from an image cold-booted into Aria (`--cold-boot-arrival aria:0`), compared with vanilla Fusion; plus L+R held through the hand-over never reaches Fusion's erase prompt (mode 6), while vanilla and the no-hook image cold-booted with L+R do. |
| `handover-roundtrip` | `handover` | Four hand-overs F→A→F→A→F: repeated arrivals in each engine are byte-identical, and match vanilla except the documented sound-mixing phase words. |
| `fusion-*` (7) | `fusion_crossing` | The Fusion track (`--units fusion`): crossing data against the ROM, power-on arrivals into the tube and the Main Deck point, unlisted doors stay vanilla, Fusion-to-Fusion hand-overs, cold boot equals vanilla, and the lead's example both ways (`--units all`). Details: `docs/design/m1-fusion-track.md`. |
| `aria-*` (7) | `aria_crossing` | The Aria track (`--units aria`): power-on arrivals into `03-23` and `00-00`, Aria-to-Aria hand-overs, the exit to Fusion, an unlisted door, and the vanilla new-game path unchanged. Details: `docs/design/m1-aria-track.md`. |
| `crossing-roundtrip-fusion` | `crossing_roundtrip` | The demo image (`--units all`, power-on into the tube). Five cycles in one session: tube → `03-23` → ordinary door into `03-13` and back → door 1 → tube (ten crossings). Every frame from the exit trigger to the arrival's first lit frame is screenshotted: the first lit frame after the black must be the arrival room in game, no front-end or menu mode may run, the hero must respond to the held direction, the readable display and sound registers must equal a power-on arrival's, a Fusion arrival must start music, and cycles 2-5 must match in frame counts and in RAM and video memory (stack residue, Fusion's sound-mixer state and, with the save layer, Fusion's mirror of its most-recent-file write counter tolerated and counted). Records every frame count. |
| `crossing-roundtrip-aria` | `crossing_roundtrip` | The same circuit, starting from a power-on arrival into `03-23`. Since the live copies, both round trips also tolerate the in-game time of both engines (which must rise every cycle) and Fusion's EWRAM mirror of the live-copy rows. |
| `fusion-save-resume`, `fusion-save-linked` | `fusion_save` | The Fusion track's live copy (tracer): Samus's whole save state survives Fusion → Fusion and Fusion → Aria → Fusion crossings, a damaged copy gives a fresh game, a power cycle forgets the copy (D3), Fusion's own file index is carried (D5), Fusion's file select clears the file's flags. Details: `docs/design/m1-fusion-track.md` section 14. |
| `aria-save-resume`, `aria-save-linked` | `aria_save` | The Aria track's live copy (tracer): Soma's whole slot state survives a crossing, the position comes from the arrival, D3 and D5, damaged copies give a fresh game, a power cut at any store never resumes a torn copy, Aria's own boot clears unflagged copies. Details: `docs/design/m1-aria-track.md` section 11. |
| `crossing-progress` | `crossing_progress` | The lead's example with progress kept, end to end (tracer, six sessions, about 25 s): committed saves of both games made by their own new games and a statue save; then the demo image, five round trips with Samus's and Soma's state changed every cycle by play and by pokes (L+R held in two cycles) and one more crossing: after every return the engine's whole save-relevant state equals its state at the exit, the hero stands at the arrival, time rises; every crossing black only, within 60 frames, no front-end mode, the hero responds; over the session every store owned, every load from RAM, kernel rows exactly the kernel's writes, both games' committed copies byte-identical. Then a power cycle on the same chip: a new adventure (D3), rows untouched; the games' own file selects still load their committed saves. |
| `crossing-native-save` | `crossing_progress` | Pins the behaviour of a statue save on a cold-boot-arrival test image: since the Aria track's hook A5 the statue save writes Aria file 1's committed slot and makes the checkpoint (castle, both committed, 1 save); the next crossing writes the live copy and the return resumes from it; after a power cycle (D3) both heroes are new and Aria's own file select (plain image) loads the statue save. Fails on purpose when that behaviour changes. |
| `save-baseline` | `save_baseline` | The no-hook image WITH the save layer against vanilla: Fusion's start-up ends no later than vanilla's (measured 4 frames earlier) and at the same frame-counter value its RAM and video memory equal vanilla's except Fusion's EWRAM mirror of non-Fusion chip rows; Aria's title and unlock come no later (measured 6 frames earlier) and its RAM equals vanilla's except the two library cells, which must name the kernel's read and verify wrappers. |
| `save-handover` | `save_baseline` | Five hand-overs through the test hooks with the save layer: arrivals that find the same chip are byte-identical (Fusion #4 = #2, Aria #5 = #3); start-up lengths recorded with and without the save layer (measured 7 / 11 frames against 14 / 18). |
| `save-directory` | `save_directory` | The `save-probe` test unit calls the save API from both engines: a foreign chip comes up as a valid empty directory with no other row touched, active file and live flags set in one engine read back in the other across hand-overs, a refused file index, a corrupted primary copy read through the backup and repaired by the next write, a power cycle resetting the directory (D3), no store of the session that leaves both directory copies invalid (the stores replayed one at a time: a power cut anywhere keeps a valid copy), every store owned and every chip load from RAM. |
| `save-ownership` | `save_ownership` | The tracer on the demo image over chips of 0x00, 0xFF and a pattern (cold boot, six crossings each) and on the test-hook image (four hand-overs into normal boots): every store comes from a save-layer store instruction, is a byte, and lands in its writer's rows; kernel rows hold exactly the kernel's last writes; no byte changes untraced; Fusion's EWRAM mirror of file C equals the chip (F3); every word of Fusion's own rows equals Fusion's EWRAM mirror (F1 drops nothing Fusion means to store); every chip load runs from RAM. |
| `frontend-screen` (`-mars`) | `frontend_screen` | The demo image (`make demo`, byte-identical; `-mars`: `make demo-mars`) powered on over five chips (0x00, 0xFF, a pattern, yesterday's version-1 directory, a format-2 directory with a castle checkpoint) and with keys held: black from the first cartridge instruction (mGBA shows white rows above scanline 127 of frame 1 before it) until the screen, then an unchanging screen, black with text in its four colours only; the text says what the directory says; the cursor; no store to the chip at power-on; held keys ignored. New on file 1: black only until Samus's tube room, entry 0x0001, the record, ownership. About 2 s. |
| `frontend-menu` | `frontend_menu` | The front-end image with the `front-probe` test unit: every path through the screen (moving, B, New on each file, death before a save and Continue without one restart at the start arrival, soft reset with A held, the New and Erase questions with NO first, d-pad repeat, Erase), the record after each, black only from a soft reset to the screen, ownership. About 2 s. |
| `save-checkpoint` (`-mars`) | `save_checkpoint` | The front-end image with `front-probe` playing the engine hooks: commits in both engines (with backup and roll-forward, Aria's backup through its lock byte), deaths, a resume, Continue from the screen, then the second file (New, commits in both engines, a death) with the first file's checkpoint unchanged throughout, an open commit rolled back by the crossing exit, and Aria's own soft reset reaching the screen; exact bytes (commit then restore brings back the committed copies), both games accept the copied slots with their own code, every store of nine windows replayed (the checkpoint a power-on finds is always the old or the new one, the other file's never changes), four real power cuts recovered exactly as the model says, ownership with exact kernel-copy targets. About 6 s. |
| `save-survival` | `save_survival` | A Fusion file made by a new game and an Aria file made by a statue save survive the other's start-up and six crossings byte for byte, and each still loads from its own file select (Fusion in the saved area and room, file A shown valid; Soma in the save room). Five tracer sessions, about 16 s; every store owned and every chip load from RAM. |
| `fusion-checkpoint` (`-mars`) | `fusion_frontend` | The Fusion track's save point, death, soft reset and Continue on the front-end image with `front-probe` (its hand-over reaches the test save room, arrival 0x0003). Details: `docs/design/m1-fusion-track.md` section 15. |
| `aria-checkpoint`, `aria-checkpoint-linked` (`-mars`) | `aria_checkpoint` | The Aria track's statue save, death, soft reset, Continue, SLEEP refusal and title backstop (Aria-only front-end image), and the same with both units. Details: `docs/design/m1-aria-track.md` section 12. |
| `adventure` | `adventure_play` | **The whole adventure on the demo image** (`make demo`, byte-identical; three tracer sessions plus four short power-ons, about 10 s): the screen, New, both heroes changed, the walk to the statue and a save, a death, a soft reset, Continue, a second save, a power cycle, FILE 2 played and erased, FILE 1 untouched; every emulated frame judged (no front end of either game ever shown, game over black, black only and within 60 frames at every crossing, death, Continue and New); both heroes compared with the save after each return; every window replayed store by store; ownership with exact kernel-copy targets; power cuts at four chosen stores powered on and compared with the model. Details: `docs/design/m1-front-end.md` section 17. |
| `adventure-mars` | `adventure_play` | The same (without the power cuts) on the MARS demo (`make demo-mars`, byte-identical; Fusion base `mars-demo`). SKIP without the MARS patch, the patcher or its packages. |
| `mars-open` | `mars_open` | The station is open on the MARS demo image: the screen, New, the seed's starting kit read from RAM, then the walk from the tube room through room 20's Screw Attack blocks and morph tunnel, up the cave with Space Jump and through door 42 into Sector 1's main hall (`docs/design/m1-mars-base.md` section 19). Breakage `check:mars-open-no-screw` makes it FAIL. SKIP without the MARS patch, the patcher or its packages. |
| `aria-bounds`, `aria-bounds-exits` | `aria_bounds` | Every one of Aria's 32 boundary ends: arrive through it (position, camera, facing, the current-room bytes compared with what a vanilla entry leaves), walk out through the opposite door; and walk through every exit along a chain of links. One session each. |
| `fusion-bounds` (`-mars`) | `fusion_bounds` | Fusion's 20 tube and passage ends chained through real hand-overs: room, door, position, facing, pose (a morph ball at a one-block passage), black before the fade-in, control, and an exit that hands over. |
| `fusion-elevator` (`-mars`) | `fusion_elevator` | The six Main Deck to Sector elevators as crossing ends, each end ridden out of once and arrived at once (the arrival rides in and stops on the platform). |
| `world-tour` | `world_tour` | An image with the bridged world's links (`crossings/links-world.json`) and the kernel's screen: New, then six crossings over a tube and a castle transition room, walking from the room into the castle each time; token, black-frame budget, hero, room, and progress carried. |
| `adventure-station` | `adventure_play` | The mirror with the save at a Fusion station (test data: arrival 0x0003 through the `front-probe` hand-over, because no station is reachable in the demo): save, death as Samus, Soma as of the save, Aria's soft reset, Continue, a power cycle. |
| `crossing-held-keys` | `crossing_roundtrip` | Crossings both ways with L+R held with the direction, and with only L+R held from the exit trigger on: no menu, prompt or front-end mode; with every key released the hero stands still for 30 frames; a fresh press moves him. |
| `mars-*` (7) | `mars_base` | The combined image built on MARS's base patch (`--fusion-base mars`): `mars-build` (the image is the MARS base plus the reported sites; the right site set; crossing data valid on MARS's doors), `mars-arrival` (power-on into the tube: black only, placed at the door, MARS's fresh state, no movement lock, the exit hands over), `mars-roundtrip`, `mars-held-keys`, `mars-progress`, `mars-ownership` (the four checks above with a base parameter, plus MARS's own progress kept), `mars-station` (pins what is open from the tube room with the base patch's defaults: room 20 and back). SKIP when the `MARS_BASE_PATCH` file is absent; FAIL when a file is there but is not the recorded patch. Details and mutation results: `docs/design/m1-mars-base.md`. |

## Rules for these tools

* fusecv's relink list lives in `third_party/fusecv-relink/` by fusecv's permission. Keep it byte-identical and keep
  the credit; tools read it and never rewrite it.
* No ROM bytes in committed files. Generated images, dumps and screenshots stay in `build/`.
* Keep each emulator run under about 60 s and run one at a time.
* Build variants into your own `--out-dir` / `OUT=` and run checks with your own `--out` when someone else may be
  building or testing at the same time.
* No byte of the MARS patch is committed either: it is read from `MARS_BASE_PATCH` at build time; guards of MARS
  bytes are hashes like any other.
