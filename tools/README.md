# Tools

Everything here is Python 3 standard library plus the Arm GNU toolchain, driven by the top-level `Makefile`.
Outputs go to `build/` (git-ignored). Nothing in this directory contains ROM bytes or data from fusecv's lists; patch
guards are SHA-1 hashes of the vanilla bytes they expect.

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
| `ARMIPS`, `NODE` | none | reported by `make check-env`; no target uses them yet |

## Make targets

| Target | What it does |
|---|---|
| `make check-env` | Reports versions of Python, `arm-none-eabi-{as,ld,objcopy,gcc}`, the runner, and whether the relink list exists (plus armips and Node if set). Exits 1 if a required item is missing. |
| `make verify-roms` | Checks both ROMs' size and SHA-1 against `layout.json`. |
| `make aria-reloc` | Moves Aria by `ARIA_DELTA` (writes `build/aria/aria-relocated.bin` and the gate image `build/aria/aria-reloc-gate.gba`). |
| `make combined` | Runs `aria-reloc`, generates the crossing tables, builds the kernel and hook units, applies their guarded patches and writes `<OUT>/combined.gba` (32 MiB) and `<OUT>/combined.json`. Variables: `UNITS=all|none|fusion|aria` (default all), `OUT=build/<variant>` (default `build`), `ARRIVAL=aria:0|fusion:1|aria:<name>|0x8001` (cold-boot arrival), `TESTHOOKS=fusion-to-aria,...`. |
| `make demo` | Builds the lead's demo image `build/demo/aria-of-fusion-demo.gba`: both hook units (`--units all`) and the built-in cold-boot arrival `fusion:s1-west-tube`, so power-on goes straight into Sector 1's west tube room with Samus. How to play it: the top of `docs/design/m1-crossing-prototype.md`. The check `crossing-roundtrip-fusion` builds and tests the byte-identical image. |
| `make crossings` | Validates `crossings/` and prints the arrival ids, links and record layouts. |
| `make guards` | Checks every unit's patch guards against the ROMs. |
| `make test` | `test-unit`, then `test-emu`. About 75 s on the lead's laptop (24 emulator checks). |
| `make test-unit` | Unit tests in `tools/tests/` (synthetic data; no ROMs or external tools needed). |
| `make test-emu` | Emulator checks (`tools/test_emu.py`); builds `combined` first. `CHECKS="a b"` picks checks, `TEST_OUT=build/<x>/test` picks the output folder. |
| `make clean` | Removes the outputs of these targets only (including `build/demo/`). Spike outputs in `build/` are left alone. |

## The combined image

Layout from `layout.json`: Fusion at 0x08000000, Aria relocated to 0x08800000 (`ARIA_DELTA` 0x00800000), then the link
units: the kernel at 0x09000000, test-only units at 0x0900C000, Aria hooks at 0x09010000, Fusion hooks at
0x09800000; 0xFF elsewhere, 32 MiB in total. The header is Fusion's with word 0 changed to `b 0x09000000`, so the
cartridge enters `kernel_boot` (`src/kernel/boot.s`, ARM):

* an arrival built in with `--cold-boot-arrival`: write its token and start its engine;
* a valid pending-arrival token (IWRAM 0x03007FF4): start the engine it names;
* otherwise the v0 selector: no key starts Fusion's crt0 (0x080000C0); **SELECT held at power-on** starts Aria's crt0 at
  its new base (0x088000C0).

The kernel also holds `kernel_handover` (hand the machine to the other engine), the token routines, and Fusion's L+R
gate (a guarded patch that keeps the erase-all-saves prompt out of a crossing). Design, measurements and the contract
for the engine tracks: `docs/design/m1-crossing-prototype.md`.

SELECT was chosen because Fusion's init only reacts to exactly L+R (its erase-all-saves prompt, mf `src/init_game.c`)
and nothing in either game gives SELECT a boot-time meaning. Measured on vanilla Aria: *any* key held through its
first 30 frames (SELECT and L both tried; 2 frames had no effect) makes the title reach game state 1 on the same frame
(431) but with input already unlocked and a different title animation (unlocked at 431 instead of 791). That is
harmless; the selector only needs the key down at the instant of power-on.

Soft reset: Fusion's A+B+START+SELECT reset is handled inside the game (mf `src/softreset.c`, no SWI), so it never
reaches the kernel. Aria's goes through BIOS SoftReset to 0x08000000, i.e. into `kernel_boot`. Measured in the runner
before the hand-over existed (`config allow-reset 1`): with the chord still held a few frames, Aria comes back to its
title; with SELECT released within about a frame of the reset, the selector sees no SELECT and **Fusion** boots. A
pending token would now start the engine it names instead (the real BIOS SoftReset is documented to clear it).
Not covered by `make test` (the runner stops on a SoftReset unless told otherwise).

**Crossings (M1 prototype):** with both hook units (the default `--units all`), Sector 1's west tube leads to the
Dance Hall transition room `03-23`, and that room's door 1 leads back, both ways with only black in between
(`crossing-roundtrip-*`). **Not done yet:** there is no shared save. Every arrival starts the target engine from a fresh
new-game state, each game uses SRAM as if it were alone, and Fusion's boot erases most of SRAM that is not in its own
format (`docs/design/review-combined-rom.md`, R-a), so saves do not survive crossings. Title and game code are
still Fusion's (`METROID4USA`, `AMTE`) pending the lead's decision.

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
| `layout.py` | Loads `layout.json` (the one committed layout manifest), checks it, and translates addresses. `python3 tools/layout.py aria 0x08002B54` prints the combined-image address; `which ADDR` goes back; `show` prints the regions. Always translate vanilla Aria addresses from research notes with this. |
| `verify_roms.py` | ROM size and SHA-1 check; `verified_rom(game)` is used by the other tools. |
| `check_env.py` | `make check-env`. |
| `reloc_aria.py` | The Aria relocation tool. Reads fusecv's `pointerSites` from `ARIA_RELINK_DATA` (by default the copy in `third_party/fusecv-relink/`) and refuses it unless the SHA-256, site count and block bounds match `layout.json`; refuses the ROM unless its SHA-1 matches; stops if any site does not hold a pointer into vanilla Aria. Rewrites each site's word v to v + `ARIA_DELTA`. Only PC-relative code is left alone, which is correct for a uniform shift. Writes only under `build/` and prints only counts. |
| `build_combined.py` | Builds the image: crossing tables, the kernel unit, the chosen hook and test units (each linked at its region), their guarded patches, the header. Options `--units`, `--out-dir`, `--cold-boot-arrival`, `--test-hooks`, `--define`; `build()` is the library entry the emulator checks use. |
| `units.py` | Unit discovery (`unit.json`), `symbols.txt` parsing and translation, compile and link of one unit (typed absolute symbols, so Thumb `bl` to engine code is direct). The link refuses `.data`, `.bss`, PLT/GOT sections and any section the unit linker script does not place (`--orphan-handling=error`), so code put in a custom section is never dropped silently. |
| `patchspec.py` | Patch kinds (`word`, `asm`, `longjump`; add one with `@kind`), SHA-1 guards of vanilla bytes, overlap and length checks. Code is assembled for its real site address, including Thumb sites at 2 mod 4 (a Thumb `longjump` is then 10 bytes), and a patch ends at its last instruction or literal. `python3 tools/patchspec.py guard ENGINE ADDR LEN` prints a guard; `check` checks them all. |
| `crossings.py` | Validates `crossings/` and generates `crossings.h`, `crossings.inc`, `crossings_<engine>.s` and `crossings.json`. `check` / `gen OUT_DIR`. |
| `emu.py` | Driver for the headless runner (JSON lines over stdin/stdout). Kills any runner session after 60 s of wall time. Holds a machine-wide lock (`build/.emu.lock`) while a session lives, so emulator sessions from different processes queue up and never run side by side (`heavy_acquire()` / `heavy_release()` for other emulator drivers). `diff_checkpoint()` compares RAM and video memory dumps against a vanilla run, classifying RAM words as identical, correctly moved pointer, stale, divergent or poison. |
| `test_emu.py` | Runs the emulator checks discovered in `emu_checks/` (`--list`, `--out DIR`, check names). Results go to `<out>/<check>/summary.json` with screenshots and dumps beside them; images the checks build go to `<out>/images/`. |
| `emu_checks/` | One module per area, each with a `CHECKS` dict (`baseline.py`, `aria_route.py`, `handover.py`, `fusion_crossing.py`, `aria_crossing.py`, `crossing_roundtrip.py`); shared helpers in `_common.py`. Add a module to add checks. |
| `fusion_doors.py` | Fusion door tables for crossing records: `room AREA ROOM` prints a room's doors with type, trigger box, destination and where Samus lands entering through each; `check` validates `crossings/fusion.json` against the ROM (exits must be AREA_CONNECTION doors). Prints numbers only. |
| `aria_doors.py` | Aria room and door records for crossing records: `room SS-RR` prints a room header and its doors; `into SS-RR` lists every door leading into a room (record address, trigger cell, destination camera). Vanilla addresses and numbers only. |
| `tests/` | Unit tests: layout and translation, manifest consistency, ARM branch encoding, header complement, relocation and relink-list rejection, configuration precedence, crossings generator, symbol files, patch specs and guards, unit discovery. |
| `romfacts.py`, `spikes/` | Research and study experiments. Not part of the build. |

### Emulator checks (`make test-emu`)

| Check | Module | Pass condition |
|---|---|---|
| `fusion-boot` | `baseline` | The no-hook image (`--units none`) with no keys, at frame 600 (Fusion's title sequence), matches a vanilla Fusion run byte for byte in EWRAM, IWRAM, VRAM, palette and OAM. A few leftover words at the top of IWRAM (the stacks, `emu.STACK_RESIDUE`) are tolerated and counted: the kernel's extra cycles change which instruction an interrupt lands on. START presses must then reach Fusion's file-select/intro game mode (7). |
| `aria-boot` | `baseline` | The no-hook image with SELECT held for the first 30 frames reaches Aria's title (game state 1, input unlocked) on the same frame as vanilla Aria given the same input, with no divergent RAM words (moved ROM pointers excepted) and identical video memory. |
| `aria-route` | `aria_route` | The gate image (Aria relocated, old window **poisoned**) and vanilla Aria follow the feasibility study's scripted route: title, file select, new game, Soma in control, pause menu, room 0 of sectors 1-10. Every step must land on the same frame, all 10 rooms must be entered, and both checkpoints must show 0 divergent words, 0 poison words and identical video memory. The route covers 11 rooms and no combat, souls, bosses, cutscenes or saves. |
| `handover-quiesce` | `handover` | Test variants where the kernel stops right after the hand-over (from Fusion and from Aria while each plays sound): screen all black, sound, DMA, timers and interrupts off, palette/VRAM/OAM zero, token correct, VCOUNT at the sync line; records the routine's duration. |
| `handover-f2a` | `handover` | Fusion hands over to Aria's normal boot after 120 frames: Aria reaches title and unlock exactly as long after the hand-over as after power-on, and its RAM, video memory and registers then equal vanilla Aria's; the token stays unchanged from the hand-over on. |
| `handover-a2f` | `handover` | The reverse, from an image cold-booted into Aria (`--cold-boot-arrival aria:0`), compared with vanilla Fusion; plus L+R held through the hand-over never reaches Fusion's erase prompt (mode 6), while vanilla and the no-hook image cold-booted with L+R do. |
| `handover-roundtrip` | `handover` | Four hand-overs F→A→F→A→F: repeated arrivals in each engine are byte-identical, and match vanilla except the documented sound-mixing phase words. |
| `fusion-*` (7) | `fusion_crossing` | The Fusion track (`--units fusion`): crossing data against the ROM, power-on arrivals into the tube and the Main Deck point, unlisted doors stay vanilla, Fusion-to-Fusion hand-overs, cold boot equals vanilla, and the lead's example both ways (`--units all`). Details: `docs/design/m1-fusion-track.md`. |
| `aria-*` (7) | `aria_crossing` | The Aria track (`--units aria`): power-on arrivals into `03-23` and `00-00`, Aria-to-Aria hand-overs, the exit to Fusion, an unlisted door, and the vanilla new-game path unchanged. Details: `docs/design/m1-aria-track.md`. |
| `crossing-roundtrip-fusion` | `crossing_roundtrip` | The demo image (`--units all`, power-on into the tube). Five cycles in one session: tube → `03-23` → ordinary door into `03-13` and back → door 1 → tube (ten crossings). Every frame from the exit trigger to the arrival's first lit frame is screenshotted: the first lit frame after the black must be the arrival room in game, no front-end or menu mode may run, the hero must respond to the held direction, the readable display and sound registers must equal a power-on arrival's, a Fusion arrival must start music, and cycles 2-5 must match in frame counts and in RAM and video memory (stack residue and Fusion's sound-mixer state tolerated and counted). Records every frame count. |
| `crossing-roundtrip-aria` | `crossing_roundtrip` | The same circuit, starting from a power-on arrival into `03-23`. |
| `crossing-held-keys` | `crossing_roundtrip` | Crossings both ways with L+R held with the direction, and with only L+R held from the exit trigger on: no menu, prompt or front-end mode; with every key released the hero stands still for 30 frames; a fresh press moves him. |

## Rules for these tools

* fusecv's relink list lives in `third_party/fusecv-relink/` by fusecv's permission. Keep it byte-identical and keep
  the credit; tools read it and never rewrite it.
* No ROM bytes in committed files. Generated images, dumps and screenshots stay in `build/`.
* Keep each emulator run under about 60 s and run one at a time.
* Build variants into your own `--out-dir` / `OUT=` and run checks with your own `--out` when someone else may be
  building or testing at the same time.
