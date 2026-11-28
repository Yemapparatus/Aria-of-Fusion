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
done, and the core of milestone M1 exists: **one adventure across both games, with one save**, played by either hero
in a small demo world. Most of the game is still design.

What works today (all verified by running `make test` on the lead's machine, about three minutes with `JOBS=10`,
mGBA only):

- `make combined` builds `build/combined.gba`, a 32 MiB image: Fusion at 0x08000000, Aria relocated by 0x00800000 to
  0x08800000 using fusecv's relink pointer list (included in `third_party/fusecv-relink/` with fusecv's permission),
  a kernel at 0x09000000 and one small hook unit per engine.
- **The new/continue screen.** Power-on shows the kernel's own screen (working title "ARIA OF FUSION"): two
  adventure files, each with New, Continue and Erase. Neither game's own title, logo, file select, erase menu or
  game-over menu can be reached any more.
- **A crossing is a walk through an ordinary exit.** Between the rooms the screen shows only black, 17 to 31 frames in
  the demo (the budget is 60, about one second).
- **Progress survives a crossing.** When the hero leaves a game, that game writes its whole save state to a "live
  copy"; when the hero returns, the game resumes from it.
- **One save point for the whole adventure.** A save at a castle statue or a station save point records both heroes
  and both worlds together. Dying, a soft reset and Continue all return to that save, also after power-off; play
  since then is lost. A crossing never saves. A power cut during a save leaves the previous save or the new one,
  never a mixture.
- **Both games share the 32 KiB save chip safely.** Each game is confined to its own rows; a write trace over whole
  sessions shows every store landing in its writer's rows.
- **Every sector and area boundary can carry a crossing.** Fusion's 17 boundaries (7 elevators, 7 sector tubes,
  3 one-block passages; 34 ends) and Aria's 16 transition rooms (32 ends) all work as arrivals and exits, generated
  from the games' own door tables. A seed's link table can join any end to any other under checked rules, and
  `tools/world_links.py` generates a bridged world from a seed number. Start with `docs/design/m2-boundaries.md`.
- **Either hero in either world.** New asks SAMUS or SOMA, and that hero plays both worlds: Samus walks into the
  castle and is still Samus (Fusion's own Samus code runs inside the Aria engine); Soma walks onto the station and is
  still Soma (new code in place of Samus's update, drawn from the Aria half of the image). The hero's own state
  crosses with the hero through a record the kernel keeps on the save chip. The hero is chosen at New. **In the
  castle, a save statue now offers "Save, or swap characters?"** (round R1, `docs/design/m14-swap.md`): Swap makes the
  other hero the one standing there, facing the same way, with his or her own figures, and saves nothing. **Fusion's
  save stations ask the same** (Save / Swap / Cancel), and the ship, after its refill, Save / Swap / To castle (round
  R1 batch 3, `m14-swap.md` 10); from the destruct sequence until the Omega is defeated the ship offers nothing. After
  the Omega the ship's flight lands in the castle, which asks "Swap characters?" and saves there with the hero chosen,
  so a death in the finale returns there. Built with `--hero-units` (`src/samus`, `src/soma`).
- **A demo world both heroes can roam** (stage 4). `make demo` and `make demo-mars` build it: Sector 1's elevator,
  ridden up, is the castle's hall `00-04`, and that hall's left door rides down into Sector 1. Each side has a save
  point two rooms from the boundary (a station pad, a castle statue). Samus starts on the station, Soma in the
  castle's first room; each can walk to the other world, save on either side, and walk back. `make demo-mars` is the
  one the lead plays: MARS's 0.14.1 base patch plus a demo seed that gives Samus every ability (the base patch and
  MARS's patcher are local, never committed, checked by hash; `docs/design/m1-mars-base.md`). How to play it: the top
  of `docs/design/m1-crossing-prototype.md`.
- **The visiting heroes fight, live and sound as themselves** (stage 4, after the lead played the demo). Samus in the
  castle fires missiles, bombs, power bombs and the charged shot, and the Screw Attack hurts what it touches; she dies
  Fusion's own death; the HUD and the pause screen show her figures; what she collects stays Soma's. Soma on the
  station is held by his swing as in the castle, throws his red soul (the Winged Skeleton's spear) for his own MP,
  which comes back as in the castle, flinches and dies with Aria's own frames, and is refilled by X parasites and
  recharge pads. Each makes his or her own sounds through the other game's sound driver (read from the drivers' RAM;
  nobody has listened). Start with `docs/design/m3-heroes.md`; it lists each fault the lead reported with its state,
  and a long list of what still does not work. **The worst open fault: the castle runs at about half speed while
  Samus fires among enemies** (found by the verification of stage 4; `m3-heroes.md` section 5).
- 504 unit tests and 520 emulator checks (2026-11-28, the web page's source link), the important ones proven by mutation to fail on
  a broken image, and a "poisoned" Aria-only gate image that follows an 11-room scripted route frame for frame like
  vanilla Aria.

What does **not** exist yet:

- **The demo world is one boundary.** Sector 1's own elevator still rides down from the Main Deck into the same room,
  but from there UP is the castle. On unmodified Fusion (`make demo`) Samus has a new game's kit, so Sector 1's
  entrance and the castle are all she reaches. Nothing was walked beyond the routes of the play guide.
- **A save file of the original Aria of Sorrow is destroyed** by the combined image (its place on the chip belongs
  to Fusion now), and the screen does not warn about it. An original Fusion save keeps files A and B. Do not use a
  save file you care about.
- Crossings exist only at sector and area boundaries (the lead's direction); ordinary doors inside a sector or an
  area are not exits. Most Fusion boundaries are not open to a hero with nothing: the tubes need late-game items on
  the station side, four of the six main elevators sit behind a security hatch, and a passage arrival can trap a
  Samus who has no Morph Ball (`docs/design/m2-boundary-facts.md`).
- Images without the hero units still change hero at a crossing (castle Soma, station Samus), the temporary step the
  lead approved; the older checks use them. Room state is not kept across a crossing (enemies respawn), as after
  loading a save.
- The endings of both games are untouched and untested. On the MARS variant, MARS's own "warp to start" is not
  tied to the save point.
- **Both visiting heroes are still unfinished** (`docs/design/m3-heroes.md` section 5). Samus in the castle: only
  some of her weapons were run (no Speed Booster, no ice, wave or wide shots one by one), the power bomb's blast is a
  brightened screen, her damage figures are provisional, no real pickup or level-up was collected in a test, the
  pause screen has no portrait of her, some slopes make her float. Soma on the station: one red soul only, blades
  drawn only for the Knife, navigation pads seize him if he walks over them, no real tank, recharge room or heated
  room was met in a test, his colours ignore Fusion's fades. No swap, no randomizer or generator.
- The relocation is checked only along the 11-room route (no combat, souls, bosses, cutscenes, saves or endings).
- Nothing has been run on real hardware, a real BIOS or a flashcart, and **nobody has listened to the sound**, across
  a crossing or anywhere else. The emulator-only assumptions are listed in the `docs/design/m1-*.md` documents.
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
| `make demo` | Writes `build/demo/aria-of-fusion-demo.gba`: the combined image with both hero units and the demo's links (`crossings/links-demo.json`: Sector 1's elevator and the castle's `00-04`); it powers on to the new/continue screen, New asks SAMUS or SOMA, and Samus starts in Sector 1's elevator room, Soma in the castle's first room. |
| `make demo-mars` | The same on MARS's base patch plus the demo seed: `build/demo/aria-of-fusion-demo-mars.gba`. Needs the local MARS patch (`MARS_BASE_PATCH`), the patcher clone (`MARS_PATCHER`) and its Python packages. `make combined BASE=mars` (bare base patch) or `BASE=mars-demo` builds any variant. |
| `make mars-pydeps` | Downloads the six pinned Python packages MARS's patcher needs into `.tools/mars-pydeps/` (`third_party/mars-patcher-pydeps/wheels.json`). Run it only with the lead's approval. |
| `make crossings` | Validates `crossings/` and prints the arrival ids and links. |
| `make guards` | Checks every patch site's SHA-1 guard against the ROMs. |
| `make test` | `test-unit`, then `test-emu`. |
| `make test-unit` | 504 unit tests on synthetic data; needs no ROMs (one test uses the Arm toolchain and is skipped without it). |
| `make test-emu` | Rebuilds `combined`, then runs the 520 emulator checks found in `tools/emu_checks/` (the checks on a MARS base are skipped if the MARS patch, the patcher or its packages are absent). `JOBS=N` runs N checks at once when the local configuration allows that many emulator sessions (`EMU_SLOTS`, default 1) (`CHECKS="name ..."` runs some). |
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
| `seeds/` | Seed descriptions, in this project's own short form: the Fusion side's (`tools/mars_seed.py` turns one into the data MARS's patcher takes), the demos' Soma start, and the Samus playtest mode's pickups (`samus-pickups.json`, `tools/samus_pickups.py`). |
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
