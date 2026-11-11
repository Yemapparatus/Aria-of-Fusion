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
- The first playable may change hero at crossings (castle Soma-only, station Samus-only). That is a temporary staging
  step, not the design.
- Target is one 32 MiB ROM for emulators and standard flashcarts.

## Legal and hygiene rules

- **Licence: GPL-3.0-or-later** (`LICENSE`; decided by the lead on 2026-11-11). Only add code or data with a
  compatible licence; record every outside source in `THIRD-PARTY.md`.
- **No ROM bytes** in any committed file: no extracted graphics, tables, code or hex dumps. Generated images, dumps and
  screenshots go under `build/` (git-ignored). Read game data from the user's ROMs at build or patch time.
- **fusecv's Aria relink list** is used by permission relayed by the lead. On 2026-11-11 the lead said the list and
  data derived from it are fine to commit. The build still reads it in place through the `ARIA_RELINK_DATA` setting;
  bringing a copy into the repository, with credit, is a pending task. Confirm the credit spelling with the lead first
  (the lead wrote "Fusevc"; these documents spell the handle "fusecv").
- **Reference only, copy nothing:** fusecv's randomizer data and logic other than the relink lists, Xanthus's Ghidra labels and `aos_patches`, the
  CopperSoul QoL templates, and `ref/mf-zm-info` (no licence). Do not use Xanthus-only labels as identifiers until Q11
  is answered; use DSVEdit names, diamondsoul's own symbols, or a neutral name plus an address.
- **diamondsoul is the lead's separate project, read-only and external.** Read its files and run its prebuilt
  binaries (runner, armips, Node). Never write inside it and never run its npm scripts. Locate it only through
  configuration (`config.local.env` or environment variables, see `config.example.env`); never hard-code its path.
- **No absolute paths** in committed files. The repository will move. Use paths relative to the repository root.
- Do not download or install anything without the lead's approval (Q2 lists what is pending).

## Local compute discipline

This runs on the lead's laptop.
- One heavy job at a time: one build or one emulator run, never in parallel, no sweeps.
- Keep each emulator run to about a minute (`tools/emu.py` kills runner sessions after 60 s). Ask the lead before
  anything longer, such as coverage tours.
- Every combined-image run uses the runner with `--no-aos`; AoS mode is only for plain or Aria-only images
  (`tools/emu.py` does this through its `aos` argument).

## Build and test

```sh
make check-env      # tools and paths
make verify-roms    # ROM hashes
make test           # 34 unit tests, rebuild, then emulator checks fusion-boot, aria-boot, aria-route (~10 s)
make test-unit      # unit tests only, no ROMs needed
python3 tools/test_emu.py aria-route   # one emulator check; results in build/test/<check>/summary.json
```

Details of every target and tool: `tools/README.md`. Run `make test` before and after any change to `tools/`,
`src/` or `layout.json`.

## Addresses

- Documents and comments use **vanilla** GBA bus addresses (Fusion USA `AMTE`, Aria USA `A2CE`), never combined-image
  addresses, unless explicitly labelled.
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
- `src/kernel/`: kernel code shared by both engines (today only the boot selector).
- `ref/`: read-only reference clones (git-ignored); commits are recorded in `THIRD-PARTY.md`.

## Claims

- Tag every technical claim in documents **VERIFIED** (measured or read at a cited source in this session, say how),
  **INFERRED** (reasoned from verified facts) or **ASSUMED** (not checked).
- When reporting to the lead, say plainly what you ran and what you did not. "Should work" is not "works".
- Effort figures are in agent-weeks (aw), as in the architecture roadmap.

## Known debt before the first commit

- Some passages written before 2026-11-11 (architecture sections 5 and 8, `tools/README.md`, `config.example.env`,
  comments in `tools/`) still say fusecv's list must never be copied or committed, and treat list-derived data in
  report 13 and `feasibility-combined-rom.md` as something to clean up. The lead's decision of 2026-11-11 supersedes
  them; correct each passage when you next touch it.
