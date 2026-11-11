# Tools

Everything here is Python 3 standard library plus the Arm GNU toolchain, driven by the top-level `Makefile`.
Outputs go to `build/` (git-ignored). Nothing in this directory contains ROM bytes or data from fusecv's lists.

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
| `make combined` | Runs `aria-reloc`, assembles `src/kernel/`, and writes `build/combined.gba` (32 MiB) and `build/combined.json`. |
| `make test` | `test-unit`, then `test-emu`. About 10 s on the lead's laptop. |
| `make test-unit` | Unit tests in `tools/tests/` (synthetic data; no ROMs or external tools needed). |
| `make test-emu` | Emulator checks (`tools/test_emu.py`); builds `combined` first. |
| `make clean` | Removes the outputs of these targets only. Spike outputs in `build/` are left alone. |

## The combined image (v0)

Layout from `layout.json`: Fusion at 0x08000000, Aria relocated to 0x08800000 (`ARIA_DELTA` 0x00800000), the kernel at
0x09000000, 0xFF elsewhere, 32 MiB in total. The header is Fusion's with word 0 changed to `b 0x09000000`, so the
cartridge enters the **boot selector** (`src/kernel/boot_selector.s`, ARM). It reads `KEYINPUT` once:

* no key: jump to Fusion's crt0 (0x080000C0);
* **SELECT held at power-on**: jump to Aria's crt0 at its new base (0x088000C0).

SELECT was chosen because Fusion's init only reacts to exactly L+R (its erase-all-saves prompt, mf `src/init_game.c`)
and nothing in either game gives SELECT a boot-time meaning. Measured on vanilla Aria: *any* key held through its
first 30 frames (SELECT and L both tried; 2 frames had no effect) makes the title reach game state 1 on the same frame
(431) but with input already unlocked and a different title animation (unlocked at 431 instead of 791). That is
harmless; the selector only needs the key down at the instant of power-on.

Soft reset: Fusion's A+B+START+SELECT reset is handled inside the game (mf `src/softreset.c`, no SWI), so it never
reaches the selector. Aria's goes through BIOS SoftReset to 0x08000000, i.e. into the selector. Measured in the runner
(`config allow-reset 1`): with the chord still held a few frames, Aria comes back to its title; with SELECT released
within about a frame of the reset, the selector sees no SELECT and **Fusion** boots. Not covered by `make test`
(the runner stops on a SoftReset unless told otherwise).

**Not done in v0:** there is no handover at doors (each game only reaches its own world) and no shared save. Each
game uses SRAM as if it were alone, and Fusion's boot erases most of SRAM that is not in its own format
(`docs/design/review-combined-rom.md`, R-a), so Aria saves do not survive a Fusion boot. Title and game code are
still Fusion's (`METROID4USA`, `AMTE`) pending the lead's decision.

## Tools

| File | Purpose |
|---|---|
| `projconfig.py` | Loads the configuration (environment > `config.local.env` > defaults); `require()` gives clear errors; `under_build()` guards output paths. |
| `layout.py` | Loads `layout.json` (the one committed layout manifest), checks it, and translates addresses. `python3 tools/layout.py aria 0x08002B54` prints the combined-image address; `which ADDR` goes back; `show` prints the regions. Always translate vanilla Aria addresses from research notes with this. |
| `verify_roms.py` | ROM size and SHA-1 check; `verified_rom(game)` is used by the other tools. |
| `check_env.py` | `make check-env`. |
| `reloc_aria.py` | The Aria relocation tool. Reads fusecv's `pointerSites` from `ARIA_RELINK_DATA` (by default the copy in `third_party/fusecv-relink/`) and refuses it unless the SHA-256, site count and block bounds match `layout.json`; refuses the ROM unless its SHA-1 matches; stops if any site does not hold a pointer into vanilla Aria. Rewrites each site's word v to v + `ARIA_DELTA`. Only PC-relative code is left alone, which is correct for a uniform shift. Writes only under `build/` and prints only counts. |
| `build_combined.py` | Assembles and links `src/kernel/*.s` with the configured toolchain (`--defsym` passes the two crt0 addresses and the key mask), places Fusion, relocated Aria and the kernel, patches header word 0, recomputes and checks the complement. |
| `emu.py` | Driver for the headless runner (JSON lines over stdin/stdout). Kills any runner session after 60 s of wall time. `diff_checkpoint()` compares RAM and video memory dumps against a vanilla run, classifying RAM words as identical, correctly moved pointer, stale, divergent or poison. |
| `test_emu.py` | The emulator checks, described below. Run one with `python3 tools/test_emu.py fusion-boot` (or `aria-boot`, `aria-route`). Results go to `build/test/<check>/summary.json` with screenshots and dumps beside them. |
| `tests/` | Unit tests: layout and translation, manifest consistency, ARM branch encoding, header complement, relocation and relink-list rejection, configuration precedence. |
| `romfacts.py`, `spikes/` | Research and study experiments. Not part of the build. |

### Emulator checks (`make test-emu`)

| Check | Pass condition |
|---|---|
| `fusion-boot` | The combined image with no keys, at frame 600 (Fusion's title sequence), matches a vanilla Fusion run byte for byte in EWRAM, IWRAM, VRAM, palette and OAM. A few leftover words at the top of IWRAM (the stacks, `emu.STACK_RESIDUE`) are tolerated and counted: the selector's extra cycles change which instruction an interrupt lands on. START presses must then reach Fusion's file-select/intro game mode (7). |
| `aria-boot` | The combined image with SELECT held for the first 30 frames reaches Aria's title (game state 1, input unlocked) on the same frame as vanilla Aria given the same input, with no divergent RAM words (moved ROM pointers excepted) and identical video memory. |
| `aria-route` | The gate image (Aria relocated, old window **poisoned**) and vanilla Aria follow the feasibility study's scripted route: title, file select, new game, Soma in control, pause menu, room 0 of sectors 1-10. Every step must land on the same frame, all 10 rooms must be entered, and both checkpoints must show 0 divergent words, 0 poison words and identical video memory. The poisoned image is the relocation gate because in the combined image a missed pointer would silently read Fusion bytes. The route covers 11 rooms and no combat, souls, bosses, cutscenes or saves. |

## Rules for these tools

* fusecv's relink list lives in `third_party/fusecv-relink/` by fusecv's permission. Keep it byte-identical and keep
  the credit; tools read it and never rewrite it.
* No ROM bytes in committed files. Generated images, dumps and screenshots stay in `build/`.
* Keep each emulator run under about 60 s and run one at a time.
