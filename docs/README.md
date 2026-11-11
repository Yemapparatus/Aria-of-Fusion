# Documentation index

The studies, reviews and research below were written in the bootstrap phase (2026-11-10); the `m1-*` documents
record what was built and measured on 2026-11-11. Order of authority:
`design/00-lead-directives.md` first, then `design/architecture.md`, then the reviews, then the studies, then research.
Where a review contradicts the study it reviews, the review's evidence wins.

## Suggested reading order

1. `design/00-lead-directives.md`: what the lead asked for, in the lead's words. Read it in full.
2. `design/architecture.md` sections 1-2 (the architecture on one page; where each directive is satisfied), then
   section 10 (roadmap), 11 (risks) and 12 (open questions for the lead).
3. `../tools/README.md`: what the build and tests do today.
4. `design/gameplay-loops.md`: how the combined game is meant to play.
5. The study and review pair for whatever you are working on (table below). Read the review alongside the study.
6. Research reports as needed, starting with `research/00-gaps-and-contradictions.md`, which corrects reports 01-08.

## Design (`design/`)

| Document | One line |
|---|---|
| `00-lead-directives.md` | The lead's decisions with dates and quotes: one integrated world, either hero anywhere, swap at any time, one body, GPL-3.0, fusecv's list approved, first-playable concession, 32 MiB target. Outranks everything. |
| `architecture.md` | Version 3, the design of record: memory maps, crossing, SRAM sharing, swap, front end, character ports, randomizer pipeline, interleaved world, licence, decision records AD-01 to AD-45, roadmap M0-M7, risks, open questions. |
| `feasibility-combined-rom.md` | One 32 MiB image holding both games, Aria relocation by a pointer list, and how the engines hand over. Holds tables derived from fusecv's list (allowed since 2026-11-11). |
| `review-combined-rom.md` | Adversarial review of the combined-rom study: holds with changes (SRAM erasure by Fusion's boot, relocation gate, hygiene). |
| `feasibility-samus-in-aria.md` | Samus with her real Fusion moveset as Aria's player; main risks are collision geometry and Aria's slot-0 player contract. |
| `review-samus-in-aria.md` | Review of the Samus-in-Aria study: holds with changes. |
| `feasibility-soma-in-fusion.md` | Soma as new code against Fusion's engine behind a "Samus proxy", physics measured from both games. |
| `review-soma-in-fusion.md` | Review of the Soma-in-Fusion study: holds with changes. |
| `feasibility-character-swap.md` | Changing the active hero in place at any moment; measured with an in-place Soma/Julius swap spike in Aria. |
| `review-character-swap.md` | Review of the character-swap study: holds with changes. |
| `feasibility-randomizer-core.md` | Generator, logic, item model, world connection, patch pipeline and licences. |
| `review-randomizer-core.md` | Review of the randomizer-core study: holds with changes. |
| `feasibility-world-interleave.md` | Making the two maps one world through boundary rooms; the lead's Sector 1 tube to Dance Hall example as a data-only pairing. |
| `review-world-interleave.md` | Review of the world-interleave study: holds with changes (its supply figures replace the study's). |
| `m1-crossing-prototype.md` | The first real crossing as built: the kernel hand-over, the token, the patch framework, the Sector 1 tube to Dance Hall link, measured black time, and the emulator-only assumptions. Starts with how to play the demo. |
| `m1-fusion-track.md` | Fusion's side of a crossing: arriving in a room with no title or menu, leaving through a listed area-connection door. |
| `m1-aria-track.md` | Aria's side of a crossing: arriving through a room's door record, leaving through a listed door. |
| `m1-shared-save.md` | The shared save as built: the chip layout by rows, the seven kernel patches, the directory of live copies, the save API, how each game saves on leaving and resumes on arriving, the write-ownership proofs, and what native saves, deaths and soft resets do today. |
| `m1-front-end.md` | The kernel's new/continue screen and one save point for both worlds, as built: the checkpoint model, the directory format, how an engine is entered (arrival, continue, new), what each game's save, death and reset hooks do, the power-cut proofs, and the demo's walk to a statue. |
| `m1-mars-base.md` | The combined image on MARS's base patch (open-world Fusion) as a variant: how the base is chosen and guarded, what changed at each Fusion site and symbol, the checks on the MARS image, how to play the MARS demo, why the station is not open without per-seed data, and (section 19) the seeded demo base built with MARS's own patcher, what the tube room's surroundings really need (Screw Attack, Morph Ball, Space Jump) and why that route looks one-way. |
| `m1-sram-findings.md` | Every save-chip access in both games, traced; why nothing survives a crossing today; a proposed two-file shared layout with ten choke-point patches. The research behind `m1-shared-save.md`, which built seven of them. Corrects architecture section 3.2 in three places. |
| `gameplay-loops.md` | The design panel's conclusion on how the game plays, by stage S1-S3. Written before the lead chose one body: its two-body and parked-partner material is not wanted. |
| `loops/adventure.md` | Proposal "Twin Eclipse": adventure-first, long save-and-return exploration. |
| `loops/duo.md` | Proposal "Duo Relay": two-heroes mechanics (two-body parts are superseded by the one-body directive). |
| `loops/race.md` | Proposal "Crossfade": race-first seeds of 60-100 minutes. |
| `loops/staged.md` | Proposal "Two Hearts": fun at every delivery stage; the basis of the first playable seed. |
| `loops/wildcard.md` | Proposal "DOMINION": a shared boss board across both worlds with a draft. |

## Research (`research/`)

| Report | One line |
|---|---|
| `00-gaps-and-contradictions.md` | Critique of reports 01-08: corrections (for example, an Aria decomp does exist) and claims still to verify. |
| `01-fusion-engine.md` | Metroid Fusion engine internals and reverse-engineering resources, including the `mf` decomp. |
| `02-fusion-randomizers.md` | Existing Fusion randomizers and open-world patches, chiefly MARS. |
| `03-aos-engine.md` | Aria of Sorrow engine internals and resources, including the `cvaos` decomp and DSVEdit. |
| `04-aos-randomizers.md` | Aria randomizers (fusecv's AoSR2 and others), Igavania randomizer techniques, player-character hacks. |
| `05-combo-precedents.md` | Combo randomizers and crossover hacks (SMZ3, OoTMM) and character-port precedents. |
| `06-gba-combined-rom.md` | GBA platform limits for one ROM holding two games: ROM space, switching, save and RAM handoff, OBJ and sound budgets. |
| `07-toolchain-build-test.md` | Toolchain, build pipeline, patch distribution and automated testing. |
| `08-content-and-mechanics.md` | Content inventory and movement and combat compatibility between the two games. |
| `09-diamondsoul-overview.md` | The lead's diamondsoul project: what it is, how it is built, what it learned. |
| `10-diamondsoul-aos-re-knowledge.md` | Aria reverse-engineering knowledge held in diamondsoul (still uses some Xanthus labels, pending Q11). |
| `11-diamondsoul-fuse-randomizer.md` | fusecv's randomizer and the engines diamondsoul wraps; what can and cannot be reused. |
| `12-diamondsoul-tooling-and-tests.md` | diamondsoul's toolchain, headless emulator runner and test infrastructure. |
| `13-rom-ground-truth.md` | Facts measured directly from both ROMs with `tools/romfacts.py`. Names a few addresses derived from fusecv's list (allowed since 2026-11-11). |

## Elsewhere

- `../README.md`: project overview, status, setup.
- `../CLAUDE.md`: working rules for AI agent sessions.
- `../tools/README.md`: build configuration, make targets, tools and emulator checks.
- `../THIRD-PARTY.md`: outside sources, licences and credits.
