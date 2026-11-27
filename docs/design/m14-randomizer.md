# M14: the combined randomizer, planned (2026-11-21)

The lead's decisions are in `00-lead-directives.md`, "2026-11-21: the combined randomizer: scope, sources, pool,
crossings and name" (0cc2108). This document turns them into work, in rounds of parallel lanes as rounds 4 to 6 were
run (`m8-orchestration.md`). It replaces the M3/M7 ordering of `architecture.md` 10.3 for this phase; the
architecture's pipeline (section 6) still describes the target.

## 1. What the lead decided

1. **The full version:** both heroes everywhere; **a swap only in a save room**, in either game (a rule kept as seed
   data, its default "save rooms only").
2. **Fusion's logic from Randovania's Fusion database** (MARS's own source), through a converter; its download is
   approved (Reading, recorded).
3. **Aria's logic from Fuse's randomizer** (fusecv's permission, relayed by the lead).
4. **Python** for the generator (the coordinating session's choice, AD-23).
5. **One item pool** with every item of both games; a foreign item picked up goes to the other hero's inventory.
6. **Crossings** at Fusion's elevators and sector tubes and Aria's area transition hallways; options for how random;
   the default: every Aria area transition, all the numbered tubes between sectors, the six main sector elevators.
7. **The name: "Metroidvania: Aria of Fusion Randomizer".**

## 2. What exists (VERIFIED from the repository at 0cc2108 unless marked)

- **One image, two engines,** crossings with about one second of fade; all 66 boundary ends of both games in
  `crossings/` (`aria_bounds.py`, `fusion_bounds.py`), `boundary-facts.json` saying what each asks of each hero;
  `tools/world_links.py` checks a links file against the world rules and generates a bridged world from a seed.
- **Both heroes in both worlds** (the hero units; rounds 1-6 for Soma on the station; M5 for Samus in the castle); a
  crossing keeps the hero who walks in. **No in-place swap exists yet** (README: "No swap").
- **Saves, death, Continue** through the kernel's save layer; each hero's own state in the kernel's hero record.
- **Pickups:** Soma's on the station (`tools/soma_pickups.py`, `pickups.c`) and Samus's in the castle
  (`tools/samus_pickups.py`), each placing **its own hero's** things in the other world; **no foreign item** (one hero
  picking up the other's) is built.
- **Logic, partial:** `tools/soma_logic.py` models Soma on the station (blocks, Powamps, Gerons, bosses' rooms; one
  seed's reachability); `tools/samus_random.py` randomizes Samus's castle pickups and checks them with Fuse's item logic
  (`third_party/fuse-logic/`). The Fusion side's items are MARS's (`tools/mars_seed.py`, MARS's own patcher; MARS's logic
  itself is not public).
- **Tools for checking a seed in play:** the emulator checks (370), the walker, `tools/gomode_save.py`.

## 3. The work

| Package | What | Notes |
|---|---|---|
| **L1 Fusion logic** | Download Randovania's Fusion database at a pinned commit (git-ignored under `ref/`, recorded in `THIRD-PARTY.md`); a converter to our graph format; a Samus capability table (native) and a Soma one (what of his does each requirement: the gate souls, the dive kick, the charged swing, the Powamps and Gerons already modelled) | Round R1 |
| **L2 Aria logic** | Fuse's randomizer logic (`third_party/fuse-logic/` plus what more fusecv's randomizer gives) into the same graph format; a Soma table (native) and a Samus one (`samus_random.py`'s equivalents) | R1 |
| **G Generator (Python)** | One pool of every item of both games; a world graph of both games joined by the crossing links; two heroes whose inventories are separate, a swap allowed only in a save room (the rule from settings); an assumed fill that keeps every seed beatable by a player who swaps where the rule allows; the goal (question 1 below); a spoiler; SeedSpec (the contract to the patcher); a self-test | R1 core, R2 complete |
| **X Crossings** | Every default end walkable both ways by both heroes: every Aria area transition, the numbered sector tubes, the six main elevators (an elevator arrival after a hand-over is still unproven, SP-24); the link options (default, every end, sector-only, none) in `world_links.py` | R1 |
| **S Swap** | The in-place swap in both engines (architecture 4.3, one body), at a save room only (the seed's rule); its input and what it shows; the kernel's hero record handing over the other hero's state; checks in every save room kind | R1 measure and design, R2 build |
| **F Foreign items** | A Samus item picked up by Soma goes into Samus's record, and the other way round, in both worlds; the pickup's message says whose it is | R1 |
| **P Patcher** | SeedSpec plus the two user ROMs to one image, in pure Python so the web page runs it (`m14-web.md` W0): MARS's patcher for the Fusion half's items from SeedSpec, our Aria pickups, the link table, the swap rule, the start, the header (name and code, question 3); CLI `aof-rando` with settings | R2 |
| **W The web page** | The randomizer as a static page on Cloudflare Pages: the player's own ROMs checked and patched in the browser (Python by Pyodide), settings, the seed code to share, no ROM byte in the page; its plan is `m14-web.md` | W0 in R2 (inside P), W1-W4 in R3 |
| **I Integration** | Merges, the suite, the image; the first seed played end to end by the bots | every round |

Estimates are ASSUMED (judgement): R1 about 6-10 aw across the lanes, R2 about 6-10 aw, then playtest rounds.

## 4. Round R1 (proposed): lanes

| Lane | Piece |
|---|---|
| L | L1 and L2: both logic sources into one graph format, with unit tests that reproduce Randovania's and Fuse's own answers on their own seeds |
| G | The generator's core on L's graph: the pool, two heroes, the save-room swap rule, the fill, the spoiler, SeedSpec; first with the vanilla crossings, then the default links |
| X | The default crossing ends walkable for both heroes; the elevator arrival (SP-24); the link options |
| S | The swap: measure what each engine needs (OBJ, palettes, sounds, the hero record), design the save-room swap, and build the first engine's |
| F | Foreign items in both worlds |
| I | Integration |

## 5. Questions for the lead before R1 starts (answered 2026-11-21: the goal in 6; the start is the character select; the swap is a save-room dialogue; the header `AOF RANDO` / `AOFE`; R1 as lanes)

1. **The goal:** what ends a seed? Both final bosses (Fusion's escape and Aria's Chaos), either one, or chosen in the
   settings?
2. **The start:** which hero and where (a setting: Samus at the ship, Soma at the castle's start, or random)?
3. **The header:** the GBA header holds a 12-character title and a 4-character game code. Proposed: title
   `AOF RANDO`, game code `AOFE` (to confirm it is unused by any released game; ASSUMED free).
4. **The swap's input** in a save room: a choice on the save menu (Save / Swap) or a button held while standing on the
   save point?
5. **Run R1 as parallel lanes** with the usage limit set aside, as rounds 4 to 6?

## 6. The default goal (the lead, 2026-11-21; `00-lead-directives.md`)

```text
 find the 3 books + Graham's 3 rolled souls (red, blue, yellow; shown on the books: "Gladiator (Biphron)")
 defeat Graham with them equipped ──► "another evil..." message      ┐  in any order,
 find every Metroid                                                   ┘  or intermixed
            both done ──► go mode: the mimic (SA-X, or SO-X as Soma)
            ──► destruct sequence  [point of no return: castle, Garden, station closed]
            ──► the Omega ──► the ship (recharge; save / swap / return to castle)
            ──► the sealed room before Julius ──► Julius ──► the Chaotic Realm ──► Chaos (end)
 no save or swap from the destruct sequence until the Omega is defeated; boarding the ship after the Omega offers a
 swap and is a save; the castle's save rooms usable through the finale; death returns to the most recent save
```

New work it adds to section 3:

- **Graham's rolled souls and the books' text** (Aria side; Fuse's randomizer is the model) and the message after Graham.
- **Go mode's condition** (Fusion side): Graham defeated and every Metroid, replacing MARS's Metroid count alone.
- **The ship as a recharge room with its dialogue** (save, swap, return to the castle), and its flight to the room
  before Julius after the destruct sequence; that room sealed until then (a room edit, data only if possible).
- **The point of no return:** the castle and station closed after the destruct sequence; the generator's fill treats
  it as a one-way gate.
- **The ship after the Omega:** a swap offered and a save committed at boarding (the lead, 2026-11-21); no saving on
  the station from the destruct sequence until then (Fusion's own rule, kept).
- **Both heroes able to fight Julius and Chaos** (Samus's castle bosses: to check).

## 7. Round R1 as started (2026-11-21)

The lead: "Go for it". Lanes from `m1/crossing-prototype`, each in its own worktree: **I** (integration), **L** (both
logic sources into one graph), **G** (the generator's core), **X** (the default crossings walkable by both heroes),
**S** (the save-room dialogue and the in-place swap) and **F** (foreign items), all six as background agents of the
coordinating session (the app does not start sessions while the lead works by Remote Control); their branches are
`worktree-agent-<id>`. RAM: the shared notes' `R1-ram.md`. The goal's own runtime pieces
(section 6: the books' text, Arikado's message, go mode's condition, the ship's flight, the sealed room, the point of no
return, saving during the escape, both heroes against Julius and Chaos) and the patcher are round R2's.

## 8. Round R2, gathered so far (2026-11-21)

Each item is planned from the lead's words in `00-lead-directives.md` (2026-11-21 entries).

- **P, the patcher**, in pure Python for the web page (`m14-web.md` W0): seed tables, one code bundle, MARS's
  per-seed writes, the header.
- **The goal's runtime** (section 6):
  - the books' text, each naming its soul and the enemy that holds it;
  - Arikado's message after Graham;
  - go mode on Graham plus every Metroid;
  - the ship's flight and the sealed room before Julius;
  - the point of no return;
  - both heroes able to fight Julius and Chaos.
- **Graham's condition:** the three souls equipped by whichever hero is active. Samus has Soma's soul menu.
- **Enemy drops from the seed:** Aria's enemies drop the seed's item at Aria's own rate, any item of either game. A
  soul or a Fusion item dropped by a castle enemy goes to its owner's inventory (lane F's route). Every item the logic
  needs is in a canister, never only at an enemy.
- **The SO-X ending** (the lead's "larger idea"). It is designed from measurements first, as usual:
  1. At the end of the mimic fight, the blue core X stuns Soma when he comes near. It takes all his souls with the
     animation Chaos's first phase uses, then leaves.
  2. He has no soul use from then until the Omega fight.
  3. At the Omega, the SO-X runs in where the SA-X would, attacks the Omega with Lightning Doll, and is swiped.
  4. The SO-X bursts into all of Soma's souls, which fly back into Soma, and the Omega becomes vulnerable.

  Lane S's round 5 work (`m12-sax-soma.md`, the Soma in the SA-X's place) is the base. Chaos's soul-steal is to be
  measured in Aria.
- **Whatever R1 leaves of the swap's Fusion side** (`m14-swap.md` 5) and of the crossings (`m14-crossings.md`).

## 9. Round R1 done (2026-11-22)

Every lane reported, and lane I merged them in three batches on its branch (`worktree-agent-a299fb598703f784f`, head
50a8910, the tested tree bad5984). Its record is `m14-integration.md`.

- **Tests:** 338 unit tests OK, plus one expected failure (lane L's high-lava layout, `m14-logic.md` 9). 393 of 393
  emulator checks pass.
- **Images:** `make samus-mode` 7635fffb, sent to the lead.
- **Seed 1:** seedspec b24ecb2d.
- **Merging:** the batches go into m1 on the lead's word.

What R1 built:

- **L:** both games' logic in one graph (`tools/rando/logic/`, `m14-logic.md`): Randovania v12.0.0 for Fusion, Fuse's
  graph for Aria, the capability tables, the goal and the enemy drops.
- **G:** the generator (`tools/rando/gen/`, `m14-seedspec.md`):
  - one pool, two heroes, an assumed fill from both starts, the point of no return;
  - the lead's eight answers;
  - the surplus tanks at drops;
  - the crossings wired in;
  - SeedSpec, the spoiler and the seed code. It runs browser-safe.
- **X:** all 56 ends of the default set walked both ways by both heroes, SP-24 proven, and the link presets
  (`m14-crossings.md`).
- **F:** foreign items in both worlds behind `--one-pool` (`m14-foreign-items.md`).
- **S and S2:** the swap (`m14-swap.md`):
  - at Aria's statues, Fusion's save stations and the ship;
  - the facing kept, the heal, the statue after a save;
  - the MARS first arrival;
  - the no-save window from the destruct sequence to the Omega;
  - the flight after the Omega to a landing that asks and then commits.
- **PT:** the lead's five playtest notes (`m8-soma-souls.md` 43).

Carried to R2, besides section 8:

- **Each hero's first record at New:** his or her starting items in that hero's own record, whoever starts (the lead,
  2026-11-22).
- **Samus's items in enemy drop slots,** the "Soma:" box for Aria's pickups taken by Samus, castle keycards, and Aria's
  pictures at station spots for Samus (lane F's list).
- **Mina's and Arikado's way back and the ship's release outside group samus-mode.** The landing's room in R2 must
  hold no statue.
- **A swap on a `--one-pool` image,** never run yet.
- **The crossings' one-way castle neighbours** (16 a default seed), if the lead wants them two-way (asked again
  2026-11-22).
- **The station falling in the flight after the Omega** (the lead, 2026-11-22).
- **A Samus item in an enemy drop is taken once** (a bit per drop slot); Aria's own drops repeat (the lead, 2026-11-22).
- **Seed stability:** the generator's data version hashes every file it reads, so any edit to `crossings/*.json`
  changes every seed. Releases are versioned (`m14-web.md` 2), so that is acceptable; hashing only what the logic
  reads is an option.

## 10. Round R2 as started (2026-11-22)

The lead: "start R2 now". Lanes from m1 at 5830d00, each a background agent in its own worktree, as in R1:

| Lane | Piece | Page |
|---|---|---|
| P | The patcher (`m14-web.md` W0): the seed region and its writers, seed data out of compiled code, one code bundle, the image in pure Python, MARS's per-seed writes, the header, the CLI | `m14-patcher.md` |
| D | The enemy drops from the seed, a Samus item at a drop taken once, each hero's first record at New, the rest of lane F's list | `m14-drops.md` |
| GA | The goal, castle side: the books' text, Graham's rolled souls, Arikado's message, the sealed room before Julius and the landing there, the castle's point of no return, Samus against Julius and Chaos | `m14-goal-castle.md` |
| GF | The goal, station side: go mode on Graham plus every Metroid, the station's point of no return, the station falling in the flight, the way back and the ship's release outside group `samus-mode` | `m14-goal-station.md` |
| X2 | Two-way castle crossings, the middle preset, "everything" with the passages, the lab elevator and the side link | `m14-crossings.md` |
| SX | The SO-X ending, measured and designed first | `m14-sox.md` |
| I | Integration, from the first heads | `m14-integration.md` |

New shared resources: a 64 KiB **seed region** at 0x097E0000-0x097F0000 (taken from the end of `samus_in_aria`),
where every per-seed table lives with a pure-Python writer; and the shared block's version 3 on `--one-pool` images
(used 0x2C0: drops taken once, and world flags for Graham's defeat, the destruct sequence and the ship's flight). The
ledger is the coordinating session's shared notes, `R2-ram.md`.

**Batch 1 merged into m1 (2026-11-22, e8dfbc9; the lead: "Merge now").** Lanes D, P, GF and X2 as lane I's batch 1
(`m14-integration.md` 5): 385 unit tests and 423 of 423 emulator checks at the tested code abec917. m1's merged tree
differs from it only in `00-lead-directives.md`; on m1 `make test-unit` passes (385, one expected failure) and the
images rebuild identical: `make samus-mode` 2d11cdce, `make demo` da7ff46f, `make demo-mars` ce11ee8d (VERIFIED).
Batch 2 (GA, SX, D's drops by kind, P's follow-ups) is on lane I's branch; batch 3 holds the lead's latest answers.

**Batch 2 merged into m1 (2026-11-22, 552148d; the lead: "3: Yes").** Lanes GA, SX, D's drops by kind and P's
follow-ups as lane I's batch 2 (`m14-integration.md` 6): 398 unit tests and 436 of 436 emulator checks at the tested
tree f9542a9. m1's merged tree differs from it only in documents; on m1 `make test-unit` passes (398, one expected
failure) and the images rebuild identical: `make samus-mode` 54a9d842, `make demo` 6fff0bdb, `make demo-mars`
3299228c (VERIFIED). Seed 1 at that tree: AOF1-Q3qLNtSprtVRMjewNFKKBQA, image 00b57066, every location held.

**Batch 3 merged into m1 (2026-11-22, 8ee230b; the lead: "Merge now").** Lane D's every-enemy soul and the prefixes
gone, lane GA's barrier smoke and the room check, lane SX's fixes (the core's low rest, the monster's head, the Omega
hurt by every soul), and the data version over the generator's code, as lane I's batch 3 (tested 99d3853): 400 unit
tests and 439 of 439 emulator checks. m1's merged tree differs from it only in documents; on m1 `make test-unit`
passes (400, one expected failure) and the images rebuild identical: `make samus-mode` 19bcde52, `make demo` 86ca9165,
`make demo-mars` 7c4f5ffe (VERIFIED). Seed 1: AOF1-8C6LNtSprtVRMrawSFSKBQA, image 1892b125. The playtest batch
(lanes PA, PB, PC, SW, CP; the lead's notes of 2026-11-22) runs on top of it.

**The playtest batch merged into m1 (2026-11-22, 5fe7640; the lead: "Merge now").** The lead's notes on seed 1
(`00-lead-directives.md`, "three answers, the R2 seed's playtest notes, swap anywhere" and after), as lane I's batch 4
(tested e3b87de; pages `m15-playtest-castle.md`, `m15-playtest-station.md`, `m15-playtest-seed.md`,
`m15-swap-anywhere.md`, `m15-compass.md`): 409 unit tests and 455 of 455 emulator checks. m1's merged tree differs from
it only in `00-lead-directives.md`; on m1 `make test-unit` passes (409, one expected failure) and the images rebuild
identical: `make samus-mode` 6cf83e98, `make demo` f0d209ed, `make demo-mars` 2a302810 (VERIFIED). Seed 1:
AOF1-VX6LNtSprtVRSrVINlGKBQA, image aac8d5c8, swap anywhere. The lead's eight answers on it go to lanes PA, PB and CP.

**Batch 5 merged into m1 (2026-11-23, 0f6c32e; the lead: "Merge it now").** Lanes PA's, PB's and CP's follow-ups to
the lead's eight answers (bosses immune to every contact attack and their touch hurting her while she screws; the
Winged Skeleton in the pool and the every-side missile souls; the Cemetery as its own compass area), as lane I's
batch 5 (tested 4418730): 410 unit tests and 455 of 455 emulator checks. m1's merged tree differs from it only in
`00-lead-directives.md`; on m1 `make test-unit` passes (410, one expected failure) and the images rebuild identical:
`make samus-mode` fc0ecc7c, `make demo` 24e573d6, `make demo-mars` 4610a27e (VERIFIED). Seed 1:
AOF1-4K2LNtSprtVRMko1NFaKBQA, image 5cf55388. Still open: the hatch softlock (lane PB) and the lead's missile and
power-bomb rule of 2026-11-23 (lane PB).

**Batches 6 and 7 merged into m1 (2026-11-23, 9aab24d and 4113479; the lead: "Merge M6 now", "Merge batch 7").** Batch 6:
lane PB's missile rule and R3's page and browser builder; batch 7: the page's notes, lane D's drop fixes, lane PA's
dying-enemy rule (`m14-integration.md` 10, 11). After each merge m1's tree differed from the tested one only in
documents; on m1 `make test-unit` passes (431, then 438; one expected failure) and the images rebuild identical:
after batch 7 `make samus-mode` 9a4b4e65, `make demo` 96569c7a, `make demo-mars` 6ec38b3f (VERIFIED). Seed 1 after
batch 7: AOF1-4OKLNtSprtVRMk42MFOKBQA, image 8956c3f6. Batch 8 (the lead's 2026-11-23 answers: drop-only items and
Aria's drops in the pool, Soma's heat, cold, Ice-X and lava as the game does, the page's credits, JonataGuitar's
palette option) is being built.

**Batch 8 merged into m1 (2026-11-23, 037b65c; the lead: "Merge batch 7 with these fixes").** Lane D's pool (drop-only
items and Aria's own drops shuffled in) and Soma's suits as the game does them (Galamoth for heat, cold and the Ice-X;
Skula under water; Galamoth with Skula in lava), lane W1's credits section and "Read before playing", lane P's castle
palette (JonataGuitar's Symphony of the Colors v1.0, re-encoded), as lane I's batch 8 (tested 236edef): 447 unit tests
and 456 of 456 emulator checks, `make web-equal` with the palette on for one seed. m1's tree equals the tested one;
on m1 `make test-unit` passes (447, one expected failure) and the images rebuild identical (`make samus-mode`
9a4b4e65, `make demo` 96569c7a, `make demo-mars` 6ec38b3f: batch 8 changed no game code) (VERIFIED). Seed 1:
AOF1-qyiLNtSprtVRSjYyM1KKBQA, image 329ce5b5. Waiting for the weekly reset (2026-11-25): R3's W3 and W4, the hallway
rule for crossings; open: the lead's Screw Attack crash (not reproduced).

**Batch 9 merged into m1 (2026-11-23, 4c98521; the lead: "Merge now").** Lane D's Hippogryph for Speed Booster blocks
struck from below and lane W1's wording, as lane I's batch 9 (tested 4f9d9e1): 448 unit tests, `rando-equal`,
`rando-boot`, `make web-equal`; no file under `src/` changed since batch 8, so its images stand. On m1 `make test-unit`
passes (448, one expected failure) (VERIFIED). Seed 1: AOF1-6GGLNtSprtVRSjFIMVKKBQA, image fcbf7cae.

**Batch 10 merged into m1 (2026-11-24, 692732a; the lead: "Merge now").** The hallway rule, offline use, the wrecking
ball from behind, the swap's still start, castle canisters showing their item and station pictures after a swap, and
the release build with MARS's files under `third_party/mars/` (lane I's batch 10, code 018479f): 455 unit tests and
459 of 459 emulator checks, `make web-equal`, `make web-firefox`; release candidate 49a8 (23 files, 23.6 MB). m1's
tree differs from the tested one only in `00-lead-directives.md`; on m1 `make test-unit` passes (455, one expected
failure) and the images rebuild identical: `make samus-mode` 1f787b88, `make demo` 7c5cede7, `make demo-mars` f648676d
(VERIFIED). Seed 1 on the release's
bundle: AOF1-PcmLNtSprtVRMrFMtFCKBQA, image 7028d270.

**Batch 11 merged into m1 (2026-11-24, bfc837a; the lead: "Merge now").** The lead's 2026-11-24 notes (lane I's batch
11, tested 4b5c7a0): 456 unit tests and 463 of 463 emulator checks, `make web-equal`, `make web-firefox`; release
candidate 7139 (23 files, 23.6 MB). m1's tree differs from the tested one only in `00-lead-directives.md`; on m1
`make test-unit` passes and the images rebuild identical: `make samus-mode` 7e940a39, `make demo` 8d38176c,
`make demo-mars` ec7eabfc (VERIFIED). Seed 1: AOF1-qZqLNtSprtVRMjc0tlSKBQA, image ab37e455. Open: the boss door after a
castle swap, the hatch softlock and Sector 2's canister picture (none reproduced; each waits for the lead's next
sighting).

**Batch 12 merged into m1 (2026-11-24, 808f081; the lead: "Merge now").** Service worker v2 (the dev site's links
failed on Cloudflare Pages: redirected answers cached by v1) and the release rule allowing a page-only rebuild (lane
I's batch 12, code 22ff206): 459 unit tests, `make web-equal`, `make web-firefox` with a Pages-like link walk; release
7139 rebuilt in place, seeds and images unchanged. No file under `src/` or `tools/rando` changed; on m1
`make test-unit` passes (459, one expected failure) (VERIFIED). Not tried: real Cloudflare Pages and a Chromium-based
browser (none on this machine).

## 11. Every location reachable, the spoiler in plain names (lane R, batch 16, 2026-11-27)

The lead's notes on release 344b (`00-lead-directives.md`, 2026-11-27): "All areas should be reachable in every seed",
and "Change the spoiler log to have more comprehensible area names".

### 11.1 Why the lead's seed cut four areas off

- **The ring (VERIFIED, run: the seed rebuilt from its code with release 344b's bundle, data 344bdc01, and lane L's
  sweep holding every item, from each start).** The table left 27 locations and 18 enemy drops unreached from both
  starts. Every door out of the Chapel, the Dance Hall, the Underground Cemetery, the Forbidden Area's 10-00 side and
  hallways 00-28, 07-38 and 03-23 led to another of them, so they formed a closed ring. The ring's only way in was the
  Forbidden Area, entered at 10-01 from the Main Deck's elevator to Sector 4.
- **The one-way area (VERIFIED, `third_party/fuse-logic/aria-graph.json`).** In Fuse's graph the 10-01 door
  (`Forbidden/Door_1`) leads in only with `aria.event.forb_button`. That button is node `Forbidden/3`, reached only
  from the 10-00 side. So the Forbidden Area entered at 10-01 leads nowhere.
- **Why the generator kept the table (INFERRED from the code).** Lane X's `world_links.strongly_connected` judges
  an area graph in which each area is one place, joined to all its doors both ways. The Forbidden Area is not, so the
  graph saw a way into the ring that the game does not have. The generator then asked only that the seed be
  beatable with every item, and it was.
- **The rate before the fix (VERIFIED, run, the first table of each seed, data ab09f1bf without a bundle).** Tables
  that left a location unreached with every item: default 20 of 500 (4 %), sectors 18 of 300, all 33 of 300. Every
  default failure involves the Forbidden Area. In "all", the Main Deck's Restricted Zone (the lab elevator and the
  Sector 6 passage) is also cut off, for the same reason.
- **The world without crossings (VERIFIED, run).** With the default settings it reaches every location from both
  starts. No location is out of reach in every table. With swaps "never", Soma alone leaves ten station locations
  unreached (they need Samus's own moves), with or without crossings.

### 11.2 The rule (`gen/core.py` `link_table`)

- A link table is kept only when its world, holding every item (the pool's and the drops' own), meets both conditions:
  - it is beatable from every start;
  - from every start it reaches each location, enemy drops included, that the same settings' world without crossings
    reaches.
- Otherwise the next table is rolled, up to `CROSSING_ATTEMPTS` (8). A fixed table (mode "links", or a crossing seed)
  is tried once. When no table passes, the generator raises; before, it went on with the last table.
- The self-test after the fill asks the same of the seed's own placement. Its report and spoiler gain "unreached".
- **Reading:** the ten locations of "never" for Soma's start are excused because the world without crossings excuses
  them. With the default settings nothing is excused.
- **Tables tried after the fix (VERIFIED, run, at this lane's code):**

  | Settings | Seeds | Tables tried per seed | Errors |
  |---|---|---|---|
  | default | 500 | 489 seeds 1 table, 11 seeds 2 | 0 |
  | sectors | 300 | 283 seeds 1, 17 seeds 2 | 0 |
  | all | 300 | 261 seeds 1, 34 seeds 2, 5 seeds 3 | 0 |
  | swaps never, Soma alone | 40 | 30 seeds 1, 7 seeds 2, 2 seeds 3, 1 seed 4 | 0 |

  A table costs about 0.1 s on the command line, so the default seed's cost is unchanged.
- Rolling again is enough, so `world_links`' area graph is left as it is. A connected generator would need each
  area's inner joins taken from the logic (the Forbidden Area's button, the Restricted Zone); that remains an option
  if a preset ever needs many tables.

### 11.3 The spoiler in plain names (`gen/names.py`, `gen/spoiler.py`)

- **Areas (VERIFIED in the user's ROMs, offsets only).**
  - The castle: Aria (USA)'s string table holds the thirteen area names in the castle's own order from 0x080F8FCE.
    They run from Castle Corridor to Chaotic Realm, then Underground Cemetery as area 12.
  - The station: Fusion (USA)'s text, in MARS's character map, holds "Main Deck" at 0x086B5AFE and "Sector 1 (SRX)"
    to "Sector 6 (NOC)" from 0x086B5B14. These are Randovania's region names.
- **Fuse's areas map one to one onto the castle's (VERIFIED, run).** Each castle pickup's Fuse area is the area of the
  room its entity lies in (convert_aria's `Castle` on the user's ROM). Every enemy place lies at a node of its room's
  area, with the Cemetery's thirteen rooms of `m15-compass.md` 2.3 (the unit test re-checks this on aria-drops.json).
- **Locations** read "area - place": "Castle Corridor - Short Sword" (Fuse's place, which names the vanilla item),
  "Underground Reservoir (east) - Top Right Book" (Fuse's eastern part), "Main Deck - Operations Deck Data Room,
  Pickup (Missile Launcher)" (Randovania's room and pickup). Drops name their enemy and its areas, the Cemetery
  included.
- **Crossings** are listed by area, both ways. Each door is named by its area, room and side, for example "Chapel,
  room 01-00, right door (into hallway 01-13)  ->  Dance Hall, hallway 03-23, left door". A hallway is one of the
  castle's transition rooms; a station door reads "Sector 3 (PYR), the tube to Sector 5 (ARC)". All 100 ends of the
  table have distinct descriptions (unit test).
- **The ids stay for tools.** Every "Every location" line ends with its id in brackets, and `spoiler.location_items`
  reads those lines back. The last section is the link table by end id, as SeedSpec "links" has it.
- **The one reader of the log:** the emulator check `seed-station-pictures` (`tools/emu_checks/playtest_seed.py`). It
  used to match lines by the SeedSpec label and now reads them through `location_items`. That check was not run here
  (lane I runs `make test`). The web page and `web_equal.py` pass the text through unchanged.
- SeedSpec is unchanged: its labels, which `playtest_seed.py`'s `LEAD_SPOTS` uses, stay Fuse's and Randovania's.

### 11.4 Tests

`test_rando.py`:

- `TestReach.test_every_location_reached`:
  - the lead's 344b table, as a fixed table, is refused;
  - the table kept for 40 default seeds and 20 "all" seeds reaches every location from both starts with every item,
    checked by the test's own sweep;
  - seeds 0 and 1 reach every location from both starts with their own placements;
  - with the default settings nothing is excused.
- `test_settings_that_excuse_locations`: with swaps "never" and Soma alone, the ten are named.
- `TestSpoilerNames`: three tests on areas, locations and crossings in words. Each checks a cross-check against the
  logic, and that the log's location lines read back as SeedSpec has them.
- **Mutations (VERIFIED, run):**
  - `beatable_only` (the rule before batch 16) fails `test_every_location_reached`. The lead's table is accepted again
    ("FillError not raised"). Separately, at this lane's code 6 of the 60 tables lose locations again (default seed
    18; "all" seeds 4, 14, 15, 17 and 18); without the mutation none does. Which tables fail moves with every data
    version; the lead's table does not.
  - `fuse_names` (the old labels and end ids) fails `test_areas_and_locations` and `test_crossings_in_words`.

### 11.5 Seeds at this lane's code (VERIFIED, run)

- The data version is ed1c74e6edad9994 with release 344b's bundle; `make rando SEED=1` rebuilt the bundle
  byte-identical to it.
- Seed 1 under `make rando SEED=1`: code `AOF1-vR6LNtSprtVRSk0xTFaKBQA`, image SHA-1 d2a26159; every location is held
  and every location is reached from both starts.
- The lead's seed 4819032776194513, same settings: code
  `AOF1-2nmLNrEwtDQwNjI3NzO0NDE1NNapVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRSk0xTFaKBQA`. Its spoiler is under
  `build/lane-r/` and says every location is reachable from both starts.
- `make test-unit`: 497 tests pass, with 1 expected failure (492 before, plus five). `make web-equal` passes (seeds 1-3,
  the worker's images and spoilers equal the command line's).
- Not run: the full `make test` and the emulator check `seed-station-pictures`. Its spoiler reader was run alone on
  seed 1 and read all 450 locations as SeedSpec has them.
