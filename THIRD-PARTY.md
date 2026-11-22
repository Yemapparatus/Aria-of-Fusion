# Third-party sources and credits

This project is GPL-3.0-or-later (`LICENSE`). It contains no ROM data from either game. As of 2026-11-11, the only
third-party material committed in this repository is **fusecv's Aria relink lists** (`third_party/fusecv-relink/`,
included with fusecv's permission and not relicensed) and **Fuse's item logic** (`third_party/fuse-logic/`, copied on the
lead's word of 2026-11-17 and not relicensed). Everything else below is either used at build time from outside
the repository, kept as a git-ignored local copy, or was only read for understanding.

Status words: **in repo** = committed here; **local, not committed** = used from a git-ignored folder or an outside
path; **reference only** = read for understanding, nothing copied, and nothing may be copied.

## Games

| Source | Owner | Use | In repo |
|---|---|---|---|
| Metroid Fusion (USA, Australia), SHA-1 `ca33f4348c2c05dd330d37b97e2c5a69531dfe87` | Nintendo | The user's own dump, read at build time. | No (`roms/` is git-ignored). |
| Castlevania: Aria of Sorrow (USA), SHA-1 `abd71fe01ebb201bcc133074db1dd8c5253776c7` | Konami | The user's own dump, read at build time. | No (`roms/` is git-ignored). |

## Used by the build or planned for it

| Source | Licence | What we use it for | In repo | Credit |
|---|---|---|---|---|
| **fusecv's Aria relink pointer lists** (`relink-data.json`, part of fusecv's Aria of Sorrow Randomizer 2, as vendored in the lead's diamondsoul project) | No published licence. Use by this project approved by fusecv, as relayed by the lead on 2026-11-10 (no written record on file). | `tools/reloc_aria.py` reads only the `pointerSites` field (from `third_party/fusecv-relink/relink-data.json` by default) to relocate Aria inside the combined image. | **In repo:** `third_party/fusecv-relink/relink-data.json`, a byte-identical copy of the file in the lead's diamondsoul project, committed after the lead said on 2026-11-11 that it is fine to commit. `layout.json` records its SHA-256, site count and block bounds as an identity check. Not relicensed by this project. | fusecv (spelling confirmed by the lead on 2026-11-11). |
| **Fuse's item logic** (`third_party/fuse-logic/logic-defs-b.txt`, the normal requirement file of fusecv's Aria of Sorrow Randomizer 2, and `items.json`, its locations' room entities, both as found in the lead's diamondsoul notes) | fusecv's; no licence stated | `tools/samus_random.py` reads it, with a Samus equivalent for each Aria ability token, to keep a randomized Samus mode seed beatable | Yes: copied, not relicensed | The lead, 2026-11-17: "copying Fuse's requirements is allowed if you can assign equivalents to the samus powers". Credit to fusecv. |
| **MARS** (Metroid Advance Randomizer System): `mars-fusion-asm` @ 32a9896 (= release 0.14.1), `mars-patcher-py` @ 3a250c8, release patch `m4rs.bps` 0.14.1 | GPL-3.0 (its README says "GPLv3"; whether "-only" or "-or-later" is not stated there); MARS item and door graphics CC-BY-SA-4.0 | The Fusion base for the open-world variant: `make demo-mars` and `make combined BASE=mars` apply the release base patch `m4rs.bps` 0.14.1 to the user's Fusion ROM at build time with our own `tools/bps.py`, from a local file named by `MARS_BASE_PATCH`; its SHA-1 and the patched ROM's SHA-1 are recorded in `layout.json`. Our code calls one MARS routine by address (`SetSamusExitPos`, MARS address 0x0808E6D4) and copies no MARS source lines. MARS's source was read to re-point our hooks, and its connection and item model studied for the randomizer. The per-seed patcher (`mars-patcher-py` @ 3a250c8) is run in place by `tools/mars_seed.py` for the seeded base `mars-demo` (`make demo-mars`): our seed files are our own, the patcher's location list is read at build time, and nothing of the patcher or its data is copied or committed. The Samus playtest mode's pickups (`--samus-pickups`, `docs/design/m7-samus-pickups.md`) draw MARS's item graphics (CC-BY-SA-4.0) where the patched ROM in the image holds them, their colours mapped at build time from MARS's two item palettes to the nearest colours of Fusion's own common sprite rows (a derived rendering, so the attribution above applies); they read MARS's tank figures through its `TankIncrementsPointer`; only addresses are in our files. | No; local, not committed (`ref/`). Our `LICENSE` file is a byte-identical copy of `ref/mars-patcher-py/LICENSE`, the standard GPL-3.0 text. | The MARS Team. Derived MARS art must keep CC-BY-SA-4.0 attribution. |
| **MARS's Fusion location list** (`third_party/mars/mf-locations.json`, byte-identical to `mars-patcher-py` @ 3a250c8 `src/mars_patcher/mf/data/locations.json`) | GPL-3.0, as MARS above | The combined randomizer (`tools/rando/gen/`): its stub graph's station locations, and SeedSpec's naming of the Fusion half's locations (MARS's major `source` names and minor area/room/block), so R2's patcher hands them to MARS's writes. Copied under the lead's rule of 2026-11-21 (MARS's code and data may be used and copied as far as the project needs, credited, not relicensed); scanned against both ROMs before committing (`third_party/mars/README.md`). | Yes (`third_party/mars/`). | The MARS Team. |
| **Randovania's Fusion logic database** | GPL-3.0 (per research report 02; not re-checked) | Planned source for Fusion logic through a converter. Not downloaded or used yet; needs the lead's approval (Q2). | No. | Randovania contributors, if used. |
| **Python packages MARS's patcher needs**: jsonschema 4.26.0, attrs 26.1.0, referencing 0.37.0, rpds-py 2026.9.1, jsonschema-specifications 2025.9.1, frozendict 2.5.1 | MIT (the first five); LGPL-3.0-only (frozendict) | Imported by MARS's patcher when `tools/mars_seed.py` runs it. Downloaded from PyPI as pinned wheels (`third_party/mars-patcher-pydeps/wheels.json`: file, size, SHA-256) by `make mars-pydeps`, approved by the lead on 2026-11-11. Build-time tools only: nothing of them is in any image. | No; local, not committed (`.tools/mars-pydeps/`). Only the pin file is committed. | Their authors: Julian Berman (jsonschema, referencing, rpds-py, jsonschema-specifications), Hynek Schlawack (attrs), Marco Sulla (frozendict). |
| **Arm GNU Toolchain** 14.3.rel1 (`arm-none-eabi-gcc`, binutils `as`/`ld`/`objcopy`) | GCC and binutils under the GNU GPL; runtime libraries under the GCC Runtime Library Exception; newlib under BSD-style licences (see `license.txt` in the archive) | Compiles, assembles and links the kernel and the hook units (`src/kernel/`, `src/fusion/`, `src/aria/`). The link line offers `libgcc` (GPL-3.0-or-later with the GCC Runtime Library Exception); as of 2026-11-11 no unit pulls a `libgcc` member into the image (checked in the link maps). | No; local, not committed (`.tools/`). | Arm and the GNU projects. |
| **mGBA** 0.10.5, through the lead's headless runner `aos-runner` 1.1.0 | MPL-2.0 (mGBA) | The emulator for every automated check (`tools/emu.py`, `make test`). Executed in place from the lead's diamondsoul tree. The save-chip tracer (`tools/sram_trace.c`, our own code, used by several emulator checks; an earlier copy is in `tools/spikes/sram/`) is compiled locally against the static libmgba SDK in the same tree, through the public libmgba API; the resulting binary stays under `build/` and is not distributed. | No. | endrift (Vicki Pfau) and the mGBA contributors. |
| **armips** v0.11.0 | MIT | Planned patch assembler (MARS is armips-based). Configurable as `ARMIPS` and reported by `make check-env`; no target uses it yet. Executed in place from diamondsoul. | No. | Kingcom and contributors. |
| **Node.js** v22 | MIT | Some study spike scripts (`tools/spikes/**/*.mjs`, `*.cjs`); configurable as `NODE`; no make target uses it. Executed in place from diamondsoul. | No. | The Node.js project. |
| **The title art** (`art/title-source.webp`, and `art/title-240x160.png` scaled from it) | The lead's own work, given to the project on 2026-11-15 ("I made this for you"); recorded as part of the project under its licence (Reading, `docs/design/00-lead-directives.md`) | The kernel's title screen and the backdrop of its files (`tools/title_art.py`, `docs/design/m6-title-screen.md`). | **In repo.** | The project lead. |
| **diamondsoul** (the lead's own Aria of Sorrow project) | The lead's own work (no licence file in its tree) | Its prebuilt runner, armips and Node are executed in place; its documents and symbol files were read for the research reports (09-12). It is read-only and located only through configuration. | No. | The project lead. |

## Learned from, attribution only

| Source | Licence | What we learned | In repo | Credit |
|---|---|---|---|---|
| **metroidret/mf**, Metroid Fusion decompilation, @ b1e9f25 | MIT | Fusion engine structure, names and addresses (save code, soft reset, game modes, Samus, rooms and connections). Option (d) for Samus ships no code from it; shipping compiled decomp code is open (Q6). | No; local, not committed (`ref/mf`). | YohannDR and the metroidret contributors. |
| **testyourmine/cvaos**, Aria of Sorrow decompilation, @ bc23d84 | MIT | Aria engine structure, save and soft-reset paths. Never commit its asm or extracted Konami code. | No; local, not committed (`ref/cvaos`). | testyourmine and contributors. |
| **DSVEdit** (DSVania Editor) 1.12.0 | MIT | Aria room, door, map and entity formats and names; the preferred source of Aria identifiers. Read inside the lead's diamondsoul tree. | No. | LagoLunatic. |
| **DSVRandom** | MIT | Door-rewiring precedent for the DS Castlevanias (it does not support Aria). | No. | LagoLunatic. |
| **SMZ3** (tewtal/alttp_sm_combo_randomizer_rom, SMZ3Randomizer) | MIT | The precedent for two engines in one ROM with a handoff at portal doors. | No. | Thomas Backmark (tewtal) and contributors. |
| **OoTMM** | MIT | Combo randomizer precedent. | No. | Maxime Bacoux ("Nax") and contributors. |
| **Archipelago** worlds for Fusion and `cvaos` | Per their repositories (not re-checked) | Precedents for item and area randomization; possible later integration (M7). | No. | Their authors. |

## Reference only: unlicensed, nothing may be copied

| Source | Status | Rule |
|---|---|---|
| **fusecv's randomizer data and logic** beyond the approved relink lists (Aria of Sorrow Randomizer 2, closed source) | No licence | Read for understanding only. |
| **Xanthus's Ghidra labels and `aos_patches`** (read inside diamondsoul) | No licence file | Read for understanding only. Do not use Xanthus-only labels as identifiers until the lead answers Q11. |
| **CopperSoul QoL patcher templates** (dacoyaqi; re-implemented inside diamondsoul) | No licence | Read for understanding only. |
| **biosp4rk/mf-zm-info** @ 2a0bc87 | No licence | Reference only (`ref/mf-zm-info`, git-ignored). Copy nothing from it. |

Commits and versions above are those of the local copies used in the bootstrap phase. Licences marked "not
re-checked" were taken from the research reports and not opened again for this file.
