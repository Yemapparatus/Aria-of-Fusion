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

The project has finished its bootstrap phase: research, feasibility studies with adversarial reviews, an
architecture (version 3) and a first build. **Almost all of the game is still design.**

What works today (all verified by running `make test` on the lead's machine, about 10 s, mGBA only):

- `make combined` builds `build/combined.gba`, a 32 MiB image: Fusion at 0x08000000, Aria relocated by 0x00800000 to
  0x08800000 using fusecv's relink pointer list (read in place, never copied), and a 36-byte **boot selector** at
  0x09000000.
- Power on with no keys and Fusion starts, matching a vanilla Fusion run at frame 600 apart from 4 leftover stack
  words. Hold **SELECT** at power-on and Aria starts, reaching its title on the same frame as vanilla Aria.
- A "poisoned" Aria-only gate image (the old Aria window filled with poison) follows an 11-room scripted route
  frame for frame like vanilla Aria, with no poison and no divergent words in RAM, and identical video memory, at both
  checkpoints.

What does **not** exist yet:

- No crossing between the games. Each game only reaches its own world, and the SELECT key is a developer boot switch,
  not the design.
- No shared save. Each game uses SRAM as if it were alone, and Fusion's boot erases Aria's save data.
- No Samus in Aria, no Soma in Fusion, no swap, no kernel front end, no randomizer or generator. MARS is not applied.
- The relocation is checked only along the 11-room route (no combat, souls, bosses, cutscenes, saves or endings).
- Nothing has been run on real hardware or a flashcart.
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
- **fusecv's Aria relink list** (`relink-data.json`, from the lead's diamondsoul project) for `make combined`. Its use
  was approved by fusecv, as relayed by the lead, and the lead has since said it may be committed here. Today it is
  still read in place from outside the repository.

The last two currently live outside this repository. Builds therefore run on the lead's machine; other machines need
their own copies (open question Q2, architecture section 12).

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
| `make combined` (default) | `aria-reloc`, then assembles `src/kernel/` and writes `build/combined.gba` and `build/combined.json`. |
| `make test` | `test-unit`, then `test-emu`. |
| `make test-unit` | 34 unit tests on synthetic data; needs no ROMs or external tools. |
| `make test-emu` | Rebuilds `combined`, then runs the emulator checks `fusion-boot`, `aria-boot` and `aria-route`. |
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
| `src/kernel/` | Shared kernel code. Today only `boot_selector.s` and its linker script `kernel.ld`. |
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
