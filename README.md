# Fusion x Aria combined randomizer

A Game Boy Advance romhack that joins **Metroid Fusion (USA)** and **Castlevania: Aria of Sorrow (USA)** into one
cartridge image and one world, then randomizes it.

What the project is for, in the lead's terms (`docs/design/00-lead-directives.md`):

- **One integrated world.** You walk from a Fusion sector through an ordinary exit (a tube, a door, an elevator) into
  an Aria area, for example from a Sector 1 side tube into the Dance Hall. A crossing may take about one second of fade,
  like any door. It never shows a title screen, logo, save or load prompt, or menu. Two engines hand over underneath;
  the player never sees it.
- **Either hero, either world.** Samus can be in the castle and Soma can be on the station.
- **Swap at any time.** The player can change character at any moment and place. There is one body: a swap changes who
  the hero is, where they stand. When a given mode allows a swap is a rule for seed data, not something baked into the
  engine.
- **Randomized.** Cross-world connections, abilities, progression, enemies and more.
- **One 32 MiB ROM** for emulators and standard flashcarts. The Fusion side builds on MARS.

## Status (2026-11-11)

The bootstrap phase (research, feasibility studies with adversarial reviews, architecture version 3, first build) is
done, and the first piece of milestone M1 exists: **a real crossing between the two games.** Most of the game is
still design.

What works today (all verified by running `make test` on the lead's machine, about 66 s, mGBA only):

- `make combined` builds `build/combined.gba`, a 32 MiB image: Fusion at 0x08000000, Aria relocated by 0x00800000 to
  0x08800000 using fusecv's relink pointer list (included in `third_party/fusecv-relink/` with fusecv's permission),
  a kernel at 0x09000000 and one small hook unit per engine.
- **The lead's example crossing.** Walking left out of Sector 1's west tube room puts Soma at the edge of the Dance
  Hall (castle room 03-23), and walking right through that room's door puts Samus back in the tube room. Between the
  rooms the screen shows only black: 35 frames going to the castle and 25 coming back (the budget is 60, about one
  second). No logo, title, file select, prompt or menu appears, with or without keys held. Ten crossings in a row
  give identical frame counts. `make demo` builds `build/demo/aria-of-fusion-demo.gba`, which powers on in the tube
  room.
- Outside the demo, power-on with no keys starts Fusion and holding **SELECT** starts Aria (a developer boot switch,
  not the design).
- The kernel's hand-over routine, a pending-arrival token, guarded patch specs (each patch site is checked by SHA-1
  before it is changed), crossing data in `crossings/`, and 24 emulator checks, several of them proven by mutation
  to fail on a broken image.
- A "poisoned" Aria-only gate image (the old Aria window filled with poison) follows an 11-room scripted route
  frame for frame like vanilla Aria.
- A measured map of every save-chip access in both games and a proposed shared layout
  (`docs/design/m1-sram-findings.md`). It is research: nothing of it is built.

What does **not** exist yet:

- **No persistence.** Every arrival starts the arriving engine from a fresh new game: items, health and progress are
  not carried across, and a crossing destroys both games' saves. Do not use a save file you care about.
- Only the one linked pair of exits exists. In Fusion only area-connection doors (tubes and passages) can be exits.
- The crossing changes hero (castle Soma, station Samus), the temporary step the lead approved.
- No Samus in Aria, no Soma in Fusion, no swap, no kernel front end (death, game over and soft reset still reach
  each game's own title), no randomizer or generator. MARS is not applied; the prototype runs on unmodified Fusion.
- The relocation is checked only along the 11-room route (no combat, souls, bosses, cutscenes, saves or endings).
- Nothing has been run on real hardware, a real BIOS or a flashcart, and nobody has listened to the sound across a
  crossing. The emulator-only assumptions are listed in `docs/design/m1-crossing-prototype.md`.
- The header still carries Fusion's title and game code (`METROID4USA`, `AMTE`) pending the lead's decision.

The roadmap (architecture section 10) runs from M0 (foundations) through M1 (one cart, two engines: crossing, shared
SRAM, front end), M2 (the lead's Sector 1 tube to Dance Hall walk), M3 (first playable seed, natives only: Soma in the
castle, Samus on the station) and on to Samus in the castle, Soma on the station and free swap everywhere (M4-M7).

## What you need

- **Your own two ROM dumps.** No game data is in this repository.

  | Game | Default path | Size | SHA-1 |
  |---|---|---|---|
  | Metroid Fusion (USA, Australia) | `roms/metroid-fusion-usa/Metroid Fusion (USA, Australia).gba` | 8 MiB | `ca33f4348c2c05dd330d37b97e2c5a69531dfe87` |
  | Castlevania: Aria of Sorrow (USA) | `roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba` | 8 MiB | `abd71fe01ebb201bcc133074db1dd8c5253776c7` |

- **Python 3** (standard library only; 3.12 is what has been run).
- **The Arm GNU toolchain** (`arm-none-eabi-*`), by default in `.tools/arm-gnu-toolchain-14.3.rel1/bin` (14.3.rel1 is
  what has been run).
- **A headless mGBA runner** (`aos-runner` 1.1.0, from the lead's diamondsoul project) for `make test`.

fusecv's Aria relink list, which `make combined` needs, is included in `third_party/fusecv-relink/` with fusecv's
permission, so nothing extra is required for it.

The runner currently lives outside this repository. `make combined` works anywhere with the ROMs and the toolchain;
`make test` runs on the lead's machine, and other machines need their own runner (open question Q2, architecture
section 12).

## Setup

```sh
cp config.example.env config.local.env   # then set GBA_RUNNER and ARIA_RELINK_DATA (git-ignored file)
make check-env                           # reports every tool; non-zero exit if a required one is missing
make verify-roms                         # checks both ROMs' size and SHA-1
make test                                # unit tests, then build, then emulator checks
```

Any key in `config.local.env` can also be set as an environment variable, which wins. Relative paths resolve against
the repository root. Details: `tools/README.md`.

## Make targets

| Target | What it does |
|---|---|
| `make check-env` | Reports Python, `arm-none-eabi-{as,ld,objcopy,gcc}`, the runner and the relink list (plus armips and Node if set). |
| `make verify-roms` | Checks both ROMs by size and SHA-1 against `layout.json`. |
| `make aria-reloc` | Relocates Aria by `ARIA_DELTA`; writes `build/aria/aria-relocated.bin` and the poisoned gate image `build/aria/aria-reloc-gate.gba`. |
| `make combined` (default) | `aria-reloc`, then builds the kernel and the hook units, applies their guarded patches and writes `build/combined.gba` and `build/combined.json`. Variables `UNITS`, `OUT`, `ARRIVAL` and `TESTHOOKS` build variants (see the `Makefile`). |
| `make demo` | Writes `build/demo/aria-of-fusion-demo.gba`: the combined image that powers on in Sector 1's west tube room. |
| `make crossings` | Validates `crossings/` and prints the arrival ids and links. |
| `make guards` | Checks every patch site's SHA-1 guard against the ROMs. |
| `make test` | `test-unit`, then `test-emu`. |
| `make test-unit` | 56 unit tests on synthetic data; needs no ROMs (one test uses the Arm toolchain and is skipped without it). |
| `make test-emu` | Rebuilds `combined`, then runs the 24 emulator checks found in `tools/emu_checks/` (`CHECKS="name ..."` runs some). |
| `make clean` | Removes the outputs of these targets only. |

Address helper: `python3 tools/layout.py aria 0x08002B54` translates a vanilla Aria address into the combined image;
`which ADDR` goes back; `show` prints the region table.

## Repository map

| Path | What it is |
|---|---|
| `README.md`, `CLAUDE.md`, `LICENSE`, `THIRD-PARTY.md` | This file, the guide for AI agent sessions, the GPL-3.0 text, outside sources and credits. |
| `Makefile` | Thin wrapper over the Python tools. |
| `layout.json` | The one layout manifest: image size, game bases, `ARIA_DELTA`, regions, ROM hashes, relink-list fingerprint. |
| `config.example.env` | Template for `config.local.env` (machine-specific paths). |
| `src/kernel/` | Kernel code shared by both engines: cold boot, the hand-over, the pending-arrival token. |
| `src/fusion/`, `src/aria/` | One hook unit per engine: arriving in a room and leaving through a listed exit. Each has `symbols.txt` (engine names by vanilla address) and `patches.json` (guarded patch sites). |
| `crossings/` | Crossing data: each engine's arrivals and exits, and the links between them. |
| `tools/` | Build, layout, ROM check, relocation and emulator-test tools (see `tools/README.md`). |
| `tools/tests/` | Unit tests. |
| `tools/romfacts.py`, `tools/spikes/` | Experiment scripts from the research and feasibility studies. Not part of the build. |
| `docs/` | Lead directives, architecture, studies, reviews, research (index: `docs/README.md`). |
| `roms/`, `build/`, `.tools/`, `ref/` | Git-ignored: your ROMs, generated outputs, the local toolchain, read-only reference clones. |

## Design

Start with `docs/README.md`. The order of authority is: `docs/design/00-lead-directives.md` (the lead's own words,
outranks everything), then `docs/design/architecture.md`, then the reviews, then the feasibility studies and research
reports.

## Licence and credits

This project is licensed under the **GNU General Public License, version 3 or (at your option) any later version**
(GPL-3.0-or-later; the text is in `LICENSE`).

It builds on MARS (GPL-3.0) for Fusion and on fusecv's Aria relink pointer lists, used with fusecv's permission as
relayed by the lead. It learned from the metroidret `mf` and testyourmine `cvaos` decompilations, DSVEdit, and the
lead's diamondsoul project, and it runs mGBA, armips and the Arm GNU toolchain. Every outside source, its licence and
what we use it for is listed in `THIRD-PARTY.md`.

Metroid Fusion is a trademark of Nintendo. Castlevania: Aria of Sorrow is a trademark of Konami. This is an unofficial
fan project; it contains no game data, and you need your own legally obtained copies of both games.
