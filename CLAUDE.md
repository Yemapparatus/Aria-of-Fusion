# Working guide for AI agent sessions

This project joins Metroid Fusion (USA) and Castlevania: Aria of Sorrow (USA) into one GBA cartridge and one
randomized world. Read `README.md` for what exists, `docs/README.md` for where the design lives.

## How the project is run

- The bootstrap phase (research, studies, reviews, architecture, first build) used multi-agent orchestration. From
  now on the lead intends day-to-day work to be **ordinary single-agent sessions**. Do not start orchestration or
  fan-out work unless the lead asks. If an orchestration mode is still switched on, remind the lead that they asked to
  switch it off once the project was established.
- The lead decides. Ask before choosing anything listed as an open question (architecture section 12, Q1-Q16).

## Authority

1. `docs/design/00-lead-directives.md` outranks everything. Read it in full at the start of any design or planning
   work. When the lead gives a new decision, append it there: a dated heading, the lead's words as a quote, then
   "What this fixes". Mark your own interpretation as **Reading** until the lead confirms it.
2. `docs/design/architecture.md` (version 3) is the design of record below the directives.
3. Reviews (`docs/design/review-*.md`) outrank the studies they review (`feasibility-*.md`). Where they disagree, the
   evidence wins: re-measure rather than pick a side.
4. Research reports (`docs/research/`) are background. Report 00 corrects reports 01-08.

## The design rules you must not break

- **One integrated world.** A crossing is a walk through an ordinary exit with about one second of fade. Never describe
  a crossing to the lead or in documents as a reboot, a reset, "switching games" or "loading the other game". Say
  "crossing" or "engine handoff" (the engine change is invisible plumbing). No title screen, logo, save or load prompt
  or menu may appear at a crossing.
- **Either hero in either world; swap at any moment and place.** The rule for when a mode allows a swap is seed data,
  never hard-coded in the engine.
- **One body.** A swap changes who the single hero is, in place. Do not design, build, reserve save space for or
  schedule a two-body or parked-partner mode.
- **A crossing is not a swap.** A crossing keeps whichever hero walks into it. Images built with the hero units do
  this (both demos); images without them still change hero at crossings (castle Soma, station Samus), which was the
  temporary staging step and remains only for the older checks.
- Room edits to give Fusion more exits are approved as far as they are necessary; prefer data-only changes and report
  what was edited.
- Target is one 32 MiB ROM for emulators and standard flashcarts.

## Legal and hygiene rules

- **Licence: GPL-3.0-or-later** (`LICENSE`; decided by the lead on 2026-11-11). Only add code or data with a
  compatible licence; record every outside source in `THIRD-PARTY.md`.
- **No ROM bytes** in any committed file: no extracted graphics, tables, code or hex dumps. Generated images, dumps and
  screenshots go under `build/` (git-ignored). Read game data from the user's ROMs at build or patch time.
- **fusecv's Aria relink list** is in `third_party/fusecv-relink/`, included with fusecv's permission as relayed by
  the lead (fine to commit, said on 2026-11-11). It is fusecv's work and is not relicensed by this project. Keep the
  file byte-identical (the build checks its SHA-256) and keep the credit to fusecv. `ARIA_RELINK_DATA` can point the
  build at another copy.
- **fusecv's randomizer logic** (Aria of Sorrow Randomizer 2) may be used for the combined randomizer's Aria logic,
  with fusecv's permission as relayed by the lead (2026-11-17, 2026-11-21): credited in `THIRD-PARTY.md`, kept under
  `third_party/`, not relicensed. fusecv's work (the relink list and the logic) may also be published on the
  randomizer's public web page, credited on the page itself ("full permission", the lead, 2026-11-21).
- **Reference only, copy nothing:** Xanthus's Ghidra labels and `aos_patches`, the
  CopperSoul QoL templates, and `ref/mf-zm-info` (no licence). Do not use Xanthus-only labels as identifiers until Q11
  is answered; use DSVEdit names, diamondsoul's own symbols, or a neutral name plus an address.
- **diamondsoul is the lead's separate project, read-only and external.** Read its files and run its prebuilt
  binaries (runner, armips, Node). Never write inside it and never run its npm scripts. Locate it only through
  configuration (`config.local.env` or environment variables, see `config.example.env`); never hard-code its path.
- **No absolute paths** in committed files. The repository will move. Use paths relative to the repository root.
- Do not download or install anything without the lead's approval (Q2 lists what is pending).

## Local compute discipline

This runs on the lead's laptop.
- Emulator sessions may run in parallel: the lead lifted the one-at-a-time rule on 2026-11-11 ("You can run as many
  emulator copies as you want"). The emulator drivers queue for slots; `EMU_SLOTS` in `config.local.env` is how many
  run at once (16 on the lead's laptop, its core count; the shipped default is 1, for any other machine).
  `make test JOBS=10` uses them. No sweeps of long runs all the same.
- Keep each emulator run to about a minute (`tools/emu.py` kills runner sessions after 60 s). Ask the lead before
  anything longer, such as coverage tours.
- Every combined-image run uses the runner with `--no-aos`; AoS mode is only for plain or Aria-only images
  (`tools/emu.py` does this through its `aos` argument).

## Build and test

```sh
make check-env      # tools and paths
make verify-roms    # ROM hashes
make test           # 448 unit tests (1 an expected failure), rebuild, then 456 emulator checks (~25 min with JOBS=10;
                    # EMU_SLOTS must be >= JOBS)
make test-unit      # unit tests only, no ROMs needed
make demo           # build/demo/aria-of-fusion-demo.gba: the title, the new/continue screen, then the chosen hero's start
                    # (Samus rides into Sector 1's elevator room 1/41, Soma stands in the castle's first room 00-00)
make demo-mars      # the same on MARS's base patch plus the demo seed (base mars-demo); BASE=mars is the bare patch
make samus-mode     # the playtest modes: New as Samus starts under her ship, board it, the castle's start, and back
                    # through Mina's or Arikado's "Return to the station?" (docs/design/m7-samus-mode.md); New as Soma
                    # starts at the castle's start and goes to the station the same way (docs/design/m8-soma-mode.md)
make guards         # every patch site's SHA-1 guard against the ROMs
make rando SEED=1   # the combined randomizer's seed 1 image from the release's bundle (make rando-bundle first;
                    # make rando-build SEED=1 builds the same image the build's way; docs/design/m14-patcher.md)
python3 tools/test_emu.py aria-route   # one emulator check; results in build/test/<check>/summary.json
python3 tools/test_emu.py --list       # the checks found in tools/emu_checks/
python3 tools/test_emu.py crossing-progress   # the lead's example end to end, with progress kept (~25 s)
python3 tools/test_emu.py adventure           # front end and checkpoint on the links of before stage 4: screen, new, statue save, death, reset, continue
python3 tools/test_emu.py world-tour          # six crossings in a bridged world (crossings/links-world.json)
python3 tools/test_emu.py heroes heroes-mars  # the demos walked from New by each hero: both worlds and back, saves, deaths, her weapons, his fighting (~30 s)
python3 tools/world_links.py check            # a links file against the world rules; also gen --seed N, graph, ends
make combined SAVE_LAYER=0 OUT=build/x # an image without the save layer, for frame-exact comparison with vanilla
make demo-mars PICKUPS=seeds/samus-pickups.json  # the MARS demo with the Samus playtest mode's pickups (m7-samus-pickups.md)
```

Details of every target and tool: `tools/README.md`. Run `make test` before and after any change to `tools/`,
`src/`, `crossings/` or `layout.json`.

## Patching the games

- Every change to a game's bytes is a **guarded patch** in a unit's `patches.json` (`word`, `asm` or `longjump`):
  the site's vanilla bytes are checked by length and SHA-1 before it is changed. Get a guard with
  `python3 tools/patchspec.py guard aria 0x08002B54 8`. Never write the vanilla bytes themselves anywhere.
- Engine functions and variables a unit uses are listed by vanilla address in its `symbols.txt`; the build translates
  them. New code lives in the kernel region and is reached through a register (`longjump`), never by `bl`.
- Crossings are data: `crossings/fusion.json`, `crossings/aria.json`, `crossings/links.json` (see
  `crossings/README.md`). Arrival ids are positional; keep the order stable.
- When a check must prove something, show that it fails on a broken image (a mutation), then record that.
- A check that only compares the game with our own record proves nothing about the record: compare with what the
  vanilla game does (measured, or read from the ROM). Two defects of 2026-11-11 passed their own checks that way.
- The save chip is shared by rows (`layout.json` "save", `python3 tools/savelayout.py show`): each game may write
  only its own rows and the kernel only its own. Any new code that touches the chip must keep the write trace clean
  (`save-ownership`, `crossing-progress`): reads run from RAM, writes from ROM, bytes only, WAITCNT set first.
- The Fusion half has two bases (`layout.json` "fusion_bases"): `vanilla`, the default, and `mars`, the ROM with
  MARS's base patch applied at build time, checked by SHA-1: the local file named by `MARS_BASE_PATCH`, or the copy
  committed under `third_party/mars/` with MARS's patcher (the lead, 2026-11-21 and 2026-11-23: MARS's files may be
  copied as far as the project needs, credited, each scanned against both ROMs first; no ROM byte in them). A patch whose site differs between bases carries a
  guard per base; `symbols.txt` lines may carry `base=NAME`. The vanilla-based image must stay byte-identical when
  you work on MARS (`make demo` prints its SHA-1). The `mars-*` checks are skipped when the patch file is absent
  and fail when it is the wrong file.
- A third base, `mars-demo`, is the MARS base plus a seed (`seeds/demo-open.json`) written by MARS's own patcher,
  which `tools/mars_seed.py` runs in place from the clone named by `MARS_PATCHER` with the Python packages in
  `.tools/mars-pydeps/` (pinned in `third_party/mars-patcher-pydeps/wheels.json`; `make mars-pydeps` downloads
  them and must only be run with the lead's approval). It is `"like": "mars"`: it uses that base's guards and
  symbols, and `patches.json` and `symbols.txt` never name it. If you change a seed file, record the new ROM hash
  in `layout.json`. MARS's code and data (the patcher, its data, the base patch) may be used and copied as far as
  the project needs, kept under `third_party/mars/` with the MARS Team credited in `THIRD-PARTY.md` and on the web
  page, not relicensed (GPL-3.0; its art CC-BY-SA-4.0) (the lead, 2026-11-21). Scan a file against both ROMs before
  committing it: the no-ROM-bytes rule still holds.
- Save points: a statue or station save is a **commit** (the saving engine wraps its own write in
  `kernel_save_commit_begin` and `kernel_save_commit`); death goes to `kernel_restore_entry`, soft reset and any
  route to a native title or file select to `kernel_reset_entry`. A crossing never commits. See
  `docs/design/m1-front-end.md` for the contract before touching any of it.
- Images come in three boot kinds: the new/continue screen (the default image and both demos), a built-in cold-boot
  arrival (most checks; it bypasses the screen), and the old SELECT selector (`SELECTOR=1`; what check images
  default to). `make demo` uses `crossings/links-demo.json` and its own starts (`layout.json` `front_end`
  `demo_start_arrival_samus`, `demo_start_arrival_soma`); `adventure*`, `mars-open` and `samus-weapons*` use
  `crossings/links-statue-loop.json` (the demo's links of before stage 4); every other image uses
  `crossings/links.json`.
- **Drive anything that passes through the kernel screen, a death or a Continue with the tracer
  (`tools/sram_trace.py`), not the plain runner.** The kernel runs its screen and its chip-read loop from work RAM,
  and the plain runner's watchdog reports code running there as a crash and stops.
- Emulator drivers other than `tools/emu.py` must take the same lock (`emu.heavy_acquire()`); `tools/sram_trace.py`
  does.

## Addresses

- Documents and comments use **vanilla** GBA bus addresses (Fusion USA `AMTE`, Aria USA `A2CE`), never combined-image
  addresses, unless explicitly labelled. An address that is only valid in the MARS-patched Fusion is written
  "MARS address".
- `layout.json` is the single source for the layout. Translate with `python3 tools/layout.py aria 0x08002B54` (vanilla
  to combined), `python3 tools/layout.py which ADDR` (back) and `python3 tools/layout.py show` (regions). Never
  hard-code `ARIA_DELTA` or a base address in code: read it from `layout.json` through `tools/layout.py`.

## Where things live

- `docs/design/`: directives, architecture, `feasibility-<key>.md` studies, `review-<key>.md` reviews,
  `gameplay-loops.md` and `loops/`.
- `docs/research/`: research reports 00-13.
- `tools/spikes/<key>/`: the experiment scripts behind each study and review (`<key>-review/` for reviews). Their
  outputs are in `build/<key>/`. Spikes are evidence, not the build; promote code into `tools/` before relying on it.
  Spike scripts find the lead's diamondsoul checkout through the `DIAMONDSOUL_DIR` environment variable, and documents
  write it as `<diamondsoul>`.
- `src/kernel/`: kernel code shared by both engines (cold boot, hand-over, pending-arrival token, save layer).
- `src/fusion/`, `src/aria/`: one hook unit per engine (arrival and exit hooks, `symbols.txt`, `patches.json`).
- `crossings/`: crossing data (arrivals, exits, links). All 66 boundary ends of both games are there, generated by
  `tools/aria_bounds.py` and `tools/fusion_bounds.py`; `boundary-facts.json` says what each asks of each hero.
- `src/samus/`, `src/soma/`: the hero units (Samus as a hero in Aria; Soma as a hero in Fusion), built into an image
  with `--hero-units`; both demos have them. The kernel decides who is in play (`kernel_hero_active()`), and each
  hero's own state lives in the kernel's hero record, never in the other game's save
  (`docs/design/m3-hero-kernel.md`). Start with `docs/design/m3-heroes.md`.
- `src/kernel/testhooks/`: test-only units, built only into images that ask for them (`--test-hooks NAME`). The
  prototypes the hero units grew from live here (`samus-all`, `soma-all`); their scripts are under
  `tools/spikes/<name>/`.
- `docs/design/m2-*.md` (boundaries) and `docs/design/port-*.md` (the hero ports): indexed in `docs/README.md`.
- `docs/design/m4-*.md`: stage 4 (the demo world both heroes can roam, the heroes' repairs after the lead played,
  their sounds), indexed in `docs/README.md`. `docs/design/m3-heroes.md` is the page to start from: section 5 is
  what does not work, section 6 the map of what the hero units already use. **Before taking RAM, a patch site, OBJ
  tiles or a palette row for a hero unit, read that map and add to it** (stage 4 found two RAM ranges claimed twice).
- `tools/spikes/demo-survey-castle/drive.py` keeps the images it builds and never rebuilds them: remove
  `build/demo-survey-castle/images/` after changing `src/` before trusting its probes.
- `art/`: the title art (`art/title.json`, the lead's picture and its 240 x 160 PNG), made into the screen's data by
  `tools/title_art.py` (`docs/design/m6-title-screen.md`).
- `seeds/`: seed descriptions: the Fusion side's (the MARS demo's) and the demos' Soma start (`soma-demo-100.json`,
  every soul; `build_combined.py --soma-start`, applied by the Aria unit only when New starts as Soma), and the Samus
  playtest mode's pickups (`samus-pickups.json`, `build_combined.py --samus-pickups`, `tools/samus_pickups.py`), and
  the Soma playtest mode's (`soma-pickups.json`, `build_combined.py --soma-pickups`, `tools/soma_pickups.py`; `make
  samus-mode` has both).
- `docs/design/m1-*.md`: M1 as built and measured: the crossing (`m1-crossing-prototype.md`), each engine's side
  (`m1-fusion-track.md`, `m1-aria-track.md`), the shared save (`m1-shared-save.md`), the research behind it
  (`m1-sram-findings.md`), the MARS-based variant (`m1-mars-base.md`) and the new/continue screen with save points
  (`m1-front-end.md`).
- `ref/`: read-only reference clones (git-ignored); commits are recorded in `THIRD-PARTY.md`.

## Claims

- Tag every technical claim in documents **VERIFIED** (measured or read at a cited source in this session, say how),
  **INFERRED** (reasoned from verified facts) or **ASSUMED** (not checked).
- When reporting to the lead, say plainly what you ran and what you did not. "Should work" is not "works".
- Effort figures are in agent-weeks (aw), as in the architecture roadmap.

## Known debt

- `docs/design/architecture.md` sections 3.2, 4.1, 4.2 and 4.5 and AD-07 to AD-09 carry "As built" notes
  (2026-11-11) above the original design text. The notes and the `docs/design/m1-*.md` documents win over the text
  below them. Rewrite those sections properly when M1 is closed.
