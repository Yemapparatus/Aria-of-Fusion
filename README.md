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
done, and the core of milestone M1 exists: **one adventure across both games, with one save.** Most of the game is
still design.

What works today (all verified by running `make test` on the lead's machine, about five minutes or a minute and a
half with `JOBS=10`, mGBA only):

- `make combined` builds `build/combined.gba`, a 32 MiB image: Fusion at 0x08000000, Aria relocated by 0x00800000 to
  0x08800000 using fusecv's relink pointer list (included in `third_party/fusecv-relink/` with fusecv's permission),
  a kernel at 0x09000000 and one small hook unit per engine.
- **The new/continue screen.** Power-on shows the kernel's own screen (working title "ARIA OF FUSION"): two
  adventure files, each with New, Continue and Erase. Neither game's own title, logo, file select, erase menu or
  game-over menu can be reached any more.
- **The lead's example crossing.** New starts Samus in Sector 1's west tube room. Walking left through the tube puts
  Soma at the edge of the Dance Hall (castle room 03-23), and that room's door leads back. Between the rooms the
  screen shows only black: about 30 frames going to the castle and 16 coming back (the budget is 60, about one
  second).
- **Progress survives a crossing.** When the hero leaves a game, that game writes its whole save state to a "live
  copy"; when the hero returns, the game resumes from it.
- **One save point for the whole adventure.** A save at a castle statue or a station save point records both heroes
  and both worlds together. Dying, a soft reset and Continue all return to that save, also after power-off; play
  since then is lost. A crossing never saves. A power cut during a save leaves the previous save or the new one,
  never a mixture.
- **Both games share the 32 KiB save chip safely.** Each game is confined to its own rows; a write trace over whole
  sessions shows every store landing in its writer's rows.
- `make demo` builds `build/demo/aria-of-fusion-demo.gba`. In the demo, room 03-23's left door leads beside the
  Dance Hall save room, so a statue is a few steps away (`crossings/links-demo.json`). How to play it and what to
  expect: the top of `docs/design/m1-crossing-prototype.md`.
- **A variant on open-world Fusion (MARS), with the station open.** `make demo-mars` builds the same image on
  MARS's 0.14.1 base patch plus a demo seed (`seeds/demo-open.json`) written by MARS's own per-seed patcher: every
  item where the original game has it, and Samus starting with every ability, so she can walk from the tube room
  into Sector 1's main hall. The base patch and the patcher are local, never committed, and checked by hash. See
  `docs/design/m1-mars-base.md`.
- **Every sector and area boundary can carry a crossing.** Fusion's 17 boundaries (7 elevators, 7 sector tubes,
  3 one-block passages; 34 ends) and Aria's 16 transition rooms (32 ends) all work as arrivals and exits, generated
  from the games' own door tables. A seed's link table can join any end to any other under checked rules, and
  `tools/world_links.py` generates a bridged world from a seed number. Start with `docs/design/m2-boundaries.md`.
- **Either hero in either world.** New asks SAMUS or SOMA, and that hero plays both worlds: Samus walks from the
  station into the castle and is still Samus (Fusion's own Samus code runs inside the Aria engine); Soma walks onto
  the station and is still Soma (new code in place of Samus's update, drawn from the Aria half of the image). The
  hero's own state crosses with the hero through a record the kernel keeps on the save chip: her energy, ammo and
  abilities; his HP and MP. Saves, death, soft reset and Continue work for whichever hero is in play. Both demos are
  built this way (`--hero-units`: `src/samus`, `src/soma`). There is no swap yet: the hero is chosen at New and
  kept. Start with `docs/design/m3-heroes.md`; it has a long list of what does not work.
- 86 emulator checks, the important ones proven by mutation to fail on a broken image, and a "poisoned" Aria-only
  gate image that follows an 11-room scripted route frame for frame like vanilla Aria.

What does **not** exist yet:

- **The tube is a one-way, late-game place on the Fusion side.** The original game puts its sector shortcuts
  behind Screw Attack blocks, a morph-ball tunnel and a drop into a cave. The MARS demo's kit gets Samus through
  into the station, but no way back up into the tunnel was found, so a Samus who has gone in cannot walk back to
  the castle (dying or Continue still returns to the last save). On unmodified Fusion (`make demo`) the station
  stays locked by the story. No Fusion save station has been walked to; in practice every save in the demos is a
  castle statue save. Making a tube an ordinary two-way door needs room edits that are not designed yet.
- **A save file of the original Aria of Sorrow is destroyed** by the combined image (its place on the chip belongs
  to Fusion now), and the screen does not warn about it. An original Fusion save keeps files A and B. Do not use a
  save file you care about.
- The demos still use their own few links, not a bridged world. Crossings exist only at sector and area boundaries
  (the lead's direction); ordinary doors inside a sector or an area are not exits.
- Most Fusion boundaries are not open to a hero with nothing: the tubes need late-game items on the station side,
  four of the six main elevators sit behind a security hatch, and a passage arrival can trap a Samus who has no
  Morph Ball (`docs/design/m2-boundary-facts.md`).
- The crossing changes hero (castle Soma, station Samus), the temporary step the lead approved. Room state is not
  kept across a crossing (enemies respawn), as after loading a save.
- The endings of both games are untouched and untested. On the MARS variant, MARS's own "warp to start" is not
  tied to the save point.
- **Both visiting heroes are rough.** Samus in the castle: her death is drawn as Soma's, she is silent, Aria's
  pause menu shows Soma's data, pickups and experience she collects are lost, the damage scales are first guesses,
  1:1 slopes float. Soma on the station: his death draws garbage, several moves borrow animations, a pickup he touches
  goes to Samus, and with only his own moves he cannot leave the tube room. No swap, no randomizer or generator.
- The relocation is checked only along the 11-room route (no combat, souls, bosses, cutscenes, saves or endings).
- Nothing has been run on real hardware, a real BIOS or a flashcart, and nobody has listened to the sound across a
  crossing. The emulator-only assumptions are listed in the `docs/design/m1-*.md` documents.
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
- **Optionally, for the open-world Fusion variant:** MARS's 0.14.1 base patch (`m4rs.bps`, from the MARS release
  archive; `MARS_BASE_PATCH`), a clone of MARS's patcher (`MARS_PATCHER`) and its Python packages
  (`make mars-pydeps`). Everything else works without them.
- **A headless mGBA runner** (`aos-runner` 1.1.0, from the lead's diamondsoul project) for `make test`.
- **A host C compiler and the libmgba SDK beside the runner** for the save-chip tracer that some checks use
  (`tools/sram_trace.c`, built into `build/` on first use).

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
| `make demo` | Writes `build/demo/aria-of-fusion-demo.gba`: the combined image with the demo's links (`crossings/links-demo.json`); it powers on to the new/continue screen, and New starts in Sector 1's west tube room. |
| `make demo-mars` | The same on MARS's base patch plus the demo seed: `build/demo/aria-of-fusion-demo-mars.gba`. Needs the local MARS patch (`MARS_BASE_PATCH`), the patcher clone (`MARS_PATCHER`) and its Python packages. `make combined BASE=mars` (bare base patch) or `BASE=mars-demo` builds any variant. |
| `make mars-pydeps` | Downloads the six pinned Python packages MARS's patcher needs into `.tools/mars-pydeps/` (`third_party/mars-patcher-pydeps/wheels.json`). Run it only with the lead's approval. |
| `make crossings` | Validates `crossings/` and prints the arrival ids and links. |
| `make guards` | Checks every patch site's SHA-1 guard against the ROMs. |
| `make test` | `test-unit`, then `test-emu`. |
| `make test-unit` | 164 unit tests on synthetic data; needs no ROMs (one test uses the Arm toolchain and is skipped without it). |
| `make test-emu` | Rebuilds `combined`, then runs the 86 emulator checks found in `tools/emu_checks/` (the checks on a MARS base are skipped if the MARS patch, the patcher or its packages are absent). `JOBS=N` runs N checks at once when the local configuration allows that many emulator sessions (`EMU_SLOTS`, default 1) (`CHECKS="name ..."` runs some). |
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
| `src/kernel/` | Kernel code shared by both engines: cold boot, the new/continue screen with its own font, the hand-over, the pending-arrival token, the save layer (save-chip sharing, the directory, save points). `src/kernel/testhooks/` holds test-only units, among them the hero-port prototypes (`samus-all`, `soma-all` and the pieces they were merged from). |
| `src/fusion/`, `src/aria/` | One hook unit per engine: arriving in a room and leaving through a listed exit. Each has `symbols.txt` (engine names by vanilla address) and `patches.json` (guarded patch sites). |
| `src/samus/`, `src/soma/` | The hero units: Samus as a hero in Aria (Fusion's own Samus code behind a RAM swap and a collision bridge) and Soma as a hero in Fusion (new code). Built into an image with `--hero-units`; both demos have them. |
| `crossings/` | Crossing data: each engine's arrivals and exits, and the links between them. |
| `seeds/` | Seed descriptions for the Fusion side, in this project's own short form; `tools/mars_seed.py` turns one into the data MARS's patcher takes. Today only the demo's. |
| `third_party/` | fusecv's relink list (included by permission) and the pins of the Python packages MARS's patcher needs (the packages themselves are not included). |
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
