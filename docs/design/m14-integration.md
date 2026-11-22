# M14: round R1's integration (lane I, 2026-11-21)

Lane I merges round R1's lanes (`m14-randomizer.md` 4 and 7) on one branch, in the order the coordinating session
sends their heads, runs one full suite per batch, and records here what was merged, how the conflicts were resolved,
where the lanes meet and what the merged tree measures. The branch is `worktree-agent-a299fb598703f784f`, from
`m1/crossing-prototype` 53cb484. It is never pushed and is never merged into m1 from here. Every merge is
`git merge --no-ff`. Claims are tagged **VERIFIED** (run or read here, with how), **INFERRED** or **ASSUMED**.

## 1. The base (53cb484)

- `make test JOBS=10`: **271 unit tests OK, 370 of 370 emulator checks PASS** in one run, none skipped (VERIFIED;
  15 min 25 s with other lanes' suites on the slots).
- `make samus-mode` **4e5c1c2c40aeb49c7294481eed57c613c209ccc2** (round 6's image, as expected: only documents are
  newer); `make demo` a808aacff5f2ec5e1fe5a070872167e2fb0384c6 (round 6's record) (VERIFIED, built after the suite).
- **The MARS budget** (`tools/spikes/soma-weapon-timing/timing.py mars-demo`, `m8-soma-mode.md` 65.2's runs,
  VERIFIED): the heaviest swing frame (Claimh Solais standing, frame 8 from the press) leaves the heavy draw at line
  148, crouched 139 (147 and 138 at round 6's last record, 69.11; the batches after it were not re-measured there);
  `SW_BURN` 4500 no lag, 5500 lags (11 frames of Claimh Solais standing off Aria's): about 45-55 scanlines spare.

## 2. Batch 1 (2026-11-21 and 22): m1's documents, lanes F, S, G with L

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` 6ec2aa7 (documents only: `m14-web.md`, the directives, CLAUDE.md's MARS and fusecv rules, the R2 list) | 26a33a1 | none |
| 2 | Lane F, foreign items (`worktree-agent-a9f95f8df61bd2b91` a0385a6; `m14-foreign-items.md`) | 7f86ff8 | `docs/README.md`: rows, both kept |
| 3 | Lane S, the save statue's dialogue and the swap in Aria (`worktree-agent-a655748a7fe02f7d9` 889822d; `m14-swap.md`) | 4af7d7b | `tools/build_combined.py`: F's `one_pool` and S's `swap_rule` added on the same lines of `build()`, the CLI and its call; both kept. `docs/README.md`: rows, both kept |
| 4 | Lane G, the generator (`worktree-agent-abb94180cf21f19df` 8eb95be), which holds lane L, the logic (`worktree-agent-ae5d84ba46b56c65c` e532561), merged into G with `--no-ff` (`m14-seedspec.md`, `m14-logic.md`) | 72e9112 | `THIRD-PARTY.md`: lane L's "Fuse's Aria logic" and "Randovania's Fusion logic database" (v12.0.0, pinned) rows taken, m1's MARS row (the lead's 2026-11-21 copy rule) kept. `docs/README.md`: rows, both kept |

`src/aria/crossing.c`, `src/kernel/include/kernel.h`, `docs/design/m3-heroes.md` and `tools/README.md` merged without
a conflict and were read after the merge (2.1, 2.2).

### 2.1 Where the lanes meet (read after the merges, VERIFIED by reading the merged source)

- **S's swap and F's record sync, `src/aria/crossing.c`.** `aria_swap_leave` (S) keeps `aria_leave`'s order:
  `VISITOR_HOST`, the live slot, `VISITOR_RECORD`, `soma_native_store`. In `--one-pool` images F's `soma_native_store`
  writes Soma's record from Aria's block also while Samus is the hero (keeping the record's 16 status bytes), so a swap
  out of Samus hands Soma what she took for him in the castle; a swap out of Soma writes his record as an exit does.
  S's resume marks the re-entry as an arrival (`aria_resume_suspend`: `ARRIVAL_MARK`, local 0), so the incoming hero
  goes through F's `--one-pool` branch of `aria_player_init`: `soma_native_apply` (the whole block from his record),
  `aria_foreign_drain`, `aria_dg_boot`. No change was needed. Not run on a `--one-pool` image with a swap (INFERRED):
  `swap-statue` runs on the demo images, `foreign-*` on a `--one-pool` image without the statue's dialogue in its path.
- **The kernel's hero record.** S calls `kernel_hero_set_active` with Samus or Soma only; F's id 2 (the foreign
  record) is refused by `set_active`. S adds no field to the block and leaves the hero-state row's reserved bytes
  0x23-0x3F free, as F asked.
- **The swap rule.** S's ROM byte (`kernel_swap_rule_byte`: 0 never, 1 save rooms) and G's SeedSpec `swap_rule` use
  the same encoding; seed 1 carries `"swap_rule": 1` (VERIFIED, 2.5).
- **L's graph is G's input:** G's branch already holds L's e532561 and its tests run on L's world.
- **G's crossings wait for X:** G's settings default to `{"mode": "vanilla"}` (seed 1: `"links": []`) until lane X's
  link options are merged (`m14-seedspec.md` 5).
- **S's dialogue and the commit contract** (`m1-front-end.md` 13): Save is the statue's own save through
  `aria_native_save` (begin, Aria's write, commit or abort); Swap writes only the live copy and the records, commits
  nothing, and a failed live write goes to `kernel_restore_entry`; `swap-statue` C to H check the checkpoint around
  each swap and death.

### 2.2 RAM, patch sites and save-chip rows (VERIFIED: the branches' diffs read against `R1-ram.md`'s grants, `m3-heroes.md` 6 and `layout.json`)

| Lane | Taken | Granted | Recorded |
|---|---|---|---|
| F | the shared block's version 2, used 0x260, the foreign record 0x40 B at block offset 0x220 (valid bit: hero-state flags bit 2), `--one-pool` images only | yes | `layout.json` `save.shared_block.one_pool`; `tools/savelayout.py` |
| F | Fusion IWRAM 0x03006410-0x0300641F (`struct Fg` in `struct Pk` +0x10; `text` shrunk to 48 u16) | yes | `m3-heroes.md` 6, both rows |
| F | Aria EWRAM 0x0203DCE8-0x0203DCFF (the Samus pickups block +0x28-+0x3F) | yes | `m3-heroes.md` 6, the row split |
| F | no patch site | - | - |
| S | Aria sites 0x08054280 (longjump), 0x0805477C and 0x08054780 (words), `define AOF_HERO_UNITS` | yes | `m3-heroes.md` 6 |
| S | Aria EWRAM 0x0203F2E8-0x0203F2EF (`aria_swap_state`) | yes | `m3-heroes.md` 6 |
| S | the kernel's ROM byte `kernel_swap_rule_byte` | yes | `combined.json` `swap_rule` |
| L, G | none (pure Python, `tools/rando/`, `third_party/` data) | - | - |

S's later grants (the Fusion station's site 0x0801F68C, Aria 0x08054904, `KERNEL_LOCAL_RESUME_LEFT`, Fusion IWRAM
0x03006FDC-0x03006FDF) are not in 889822d; they come with S's next head. After the merges `make guards` gives 372 of
372 sites ok on vanilla, mars and mars-demo, S's three among them, and every build of the suite passed the build's
overlap test (VERIFIED, run at 72e9112).

### 2.3 The suite (`make test JOBS=10` at 72e9112)

- **314 unit tests OK (one expected failure, 2.6); 375 of 375 emulator checks PASS** in one run, none failed or skipped
  (VERIFIED; 43 min 46 s, with lanes L's and X's suites on the same slots). 375 = 370 + `foreign-station`,
  `foreign-castle` (F) + `swap-statue`, `swap-statue-never`, `swap-statue-mars` (S). The checks where the lanes meet
  passed in that run: `foreign-station`, `foreign-castle`, `swap-statue`, `swap-statue-never`, `swap-statue-mars`,
  `crossing-progress`, `save-ownership`, and `samus-mode` and `soma-mode` on the changed playtest image.
- The count lines of `CLAUDE.md` and `tools/README.md` are updated to 314 and 375; `tools/README.md` gets the
  `swap-statue` checks' row and `build_combined.py`'s `--swap-rule`, which lane S's branch did not add.

### 2.4 The images (VERIFIED, built at the merged tree after the suite)

| Target | SHA-1 | Against the base |
|---|---|---|
| `make samus-mode` | **3c24954c2050b66c1a24d5835f728b5ac55656b0** | changed (4e5c1c2c): lane S's statue dialogue is in every hero-unit image |
| `make demo` | a46f51c16b52cdd678d0615eb464276ebe586986 | changed (a808aacf), the same cause |
| `make demo-mars` | f558dd9d886fdeb7f04f729241afdc86c2f890df | changed (0979ad03, lane F's record of the base), the same cause |

Lane F's code is all behind `--one-pool`, which no Makefile target passes; lane F measured the three images unchanged
on its own branch. That the changes are lane S's alone is INFERRED from that and from S's note, not built
separately here.

**The MARS budget** (65.2's runs at 72e9112, VERIFIED): unchanged from the base, line 148 (crouched 139); `SW_BURN`
4500 no lag, 5500 lags (11 frames). Lane F's per-frame code (the Samus unit's `sm_pk_drain` call in `sm_update`, the
"Samus: " box in `soma_pk_render`) is only in `--one-pool` images and lane S's is Aria's statue object only, so
neither is in the measured image (INFERRED, the source read); a `--one-pool` image's budget is not measured.

### 2.5 The first recorded seed

`python3 -m tools.rando generate --seed 1` on the merged tree (5 s): seed code `AOF1-rKeLNtSprtVRMjRMM1eKBQA`,
"samus: beatable, soma: beatable"; **`build/rando/1/seedspec.json` SHA-1 faea24fe29fb514714c21f10cc7ba1f0375240e0**
(spoiler.txt f35bdb70e01ba89469fc72c3d7447e4551aa8da1). A second run into another directory and
`generate --code AOF1-rKeLNtSprtVRMjRMM1eKBQA` give the same bytes (VERIFIED). Its header is `AOF RANDO` / `AOFE`,
`swap_rule` 1, 354 locations, crossings vanilla (no link table until lane X), five Metroids, the character select
offering both heroes, Soma starting with Grave Keeper.

### 2.6 Unit tests: the expected failure

314 unit tests: 271 + 2 of lane F (`tests/test_save.py`, the version 2 block) + 29 of lane L
(`tests/test_rando_logic.py`) + 12 of lane G (`tests/test_rando.py`). **One is an expected failure, lane L's
`test_high_lava_damage_not_beatable`** (`m14-logic.md` 9): Randovania's own resolver says its test layout
`high_lava_dmg` is not beatable; our sweep, with either energy model, takes Hi-Jump in the lava lake within her energy
(the edge costs 372 of her 699 with Varia and the DamageRuns trick) and goes on. A stricter rule (a gain counts only if
a recharge can be reached after it) made that layout unbeatable but broke the six beatable ones. INFERRED (lane L):
Randovania's resolver walks one state in order, which a sweep does not. It is marked `@unittest.expectedFailure`, so
the run says `OK (expected failures=1)`; if it ever passes, the run fails and the difference is gone.

### 2.7 Known gaps of batch 1

- **A fresh Fusion arrival on a MARS base does not apply Samus's record outside `--one-pool` images** (found by lane
  F, `lane-F-R1.md`; reachable since this batch). `fusion_mars_exit_pos` calls `native_apply` (and the drain) on a
  fresh arrival only `#if AOF_ONE_POOL`; neither `fusion_arrival_pose` nor `fusion_resume_place` runs there. Before
  lane S no shipped image could reach it: Samus was never in play in the castle without having left the station. S
  puts the swap into every hero-unit image, so in `make samus-mode` and `make demo-mars` New as Soma, a swap to Samus
  at a statue and a first station arrival would leave her record (her castle pickups) unapplied on the station.
  INFERRED from the code, **not run**. The coordinating session gave it to lane S for batch 2, with a check and a
  mutation (S's Fusion work touches the same arrival code). **Closed in batch 2** (3.1: `swap-first-station-mars`,
  lane S reproduced the fault on the old code).
- Not run: a swap on a `--one-pool` image (2.1).

## 3. Batch 2 (2026-11-22): lanes G with X, S with F's record, PT

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | Lane G at 242e498, which holds lane X (the crossings, `worktree-agent-a4d9672d97fb10b65` be454ee: the default ends walked by both heroes, `tools/world_links.py`'s link options, the `x-*` checks; `m14-crossings.md`; no `src/` change) merged into G with `--no-ff`, and G's `crossings` setting on X's options | 6899673 | `docs/README.md`: X's `m14-crossings` row beside the others |
| 2 | Lane S at 5fc2319, which holds lane F a0385a6: the station swap, the statue kept after a save, the facing (`KERNEL_LOCAL_RESUME_LEFT` 0x7FFC), the incoming hero healed, Samus's record on a fresh MARS arrival (`m14-swap.md` 9) | 4696835 | `docs/README.md`: the m14 rows; S's `m14-swap` and `m14-foreign-items` rows were equal to the integration's, kept once. `tools/build_combined.py` merged by itself (`one_pool` and `swap_rule` once each) |
| 3 | Lane PT, the five playtest fixes on Soma (`worktree-agent-a1b0949d35779178f` aa89e35, from m1 713f48c; code de799d8 and 75a5704, the Giant Ghost's late step trimmed; `m8-soma-souls.md` 43): Chronomage freezes the pirates and their lasers, Red Minotaur leaves Ridley's graphics alone, Hippogryph with Giant Ghost kills two pirates without a hit traded, Giant Ghost repels projectiles, a Power Bomb opens no wave gate; checks `soma-pt-a`, `soma-pt-b`; `soma-swingscale`'s ghostkill step changed (the ghost now repels Nettori's plasma) | 9889cd2 | none: `src/soma` (`blues.c`, `boss.c`, `combat.c`, `reds.c`, `sight.c`, `soma.c`), `m3-heroes.md` 6 and `tools/README.md` merged by themselves (S and F changed `src/soma` only in `hero.c` and `pickups.c`) |
| - | The integration's own fix (lane G's flag): `tools/world_links.py` imports `subprocess` only inside `connectors()`, its one user, so the generator's import chain stays browser-safe | 0860a38 | - |

### 3.1 Where the lanes meet (VERIFIED by reading the merged source unless marked)

- **G's crossings are X's options.** `tools/rando/gen/crossing_ends.py` builds `world_links`' World from
  `tools/rando/gen/data/crossing-ends.json` (no ROM at generation; `make_crossing_ends.py` regenerates it from the
  ROMs at build time), and `gen_options` makes the link table. After 0860a38 one process running
  `python3 -m tools.rando generate --seed 1` loads `world_links` and not `subprocess` (VERIFIED: `sys.modules` after the
  run). `world_links` still imports our `projconfig` at the top (noted, not flagged by any lane).
- **Batch 1's known gap is closed by lane S** (`m14-swap.md` 9.4): Samus's record is applied on every fresh MARS arrival
  when she is the hero; whether she is is asked once at the start-up (`fusion_arrive`, IWRAM 0x03006FDF) so Soma's
  arrival costs no kernel read in the room load, and the question is compiled out with the native record
  (`AOF_NO_NATIVE_RECORD`), which keeps the four native MARS checks' frames. Check `swap-first-station-mars`, its
  breakage `no-first-apply` failing it (lane S, VERIFIED there). One-pool images keep lane F's unconditional call.
- **The station swap and the hero record.** `fusion_leave` sets the other hero active after `fusion_store_live`, only
  when the target is the resume entry (never a crossing); the resume loads the live copy and applies Samus's record.
  The three-answer prompt is not built, so a player cannot choose Swap at a station yet; test images write the answer
  (`FUSION_TEST_STATION_ANSWER`).
- **The commit contract:** a station Swap is a No to Fusion's own banner (Fusion saves on Yes before the platform reads
  the answer), so a swap writes only the live copy and the records and commits nothing (`swap-station`: each death
  after a swap returns to the last save before it).

### 3.2 RAM, patch sites, rows (VERIFIED: the diffs read against `R1-ram.md`, `m3-heroes.md` 6, `layout.json`)

| Lane | Taken | Granted | Recorded |
|---|---|---|---|
| S | Fusion site 0x0801F68C (`swap-station-answer`, longjump through r1, group save, every base) | yes | `m3-heroes.md` 6 |
| S | Aria site 0x08054904 (`swap-statue-case99`, word) | yes | `m3-heroes.md` 6 (the Aria row) |
| S | kernel entry id 0x7FFC (`KERNEL_LOCAL_RESUME_LEFT`; `token.s`, `handover.s`) | yes | `layout.json` `front_end.local_resume_left` |
| S | Fusion IWRAM 0x03006FDC-0x03006FDF (`swap.c` STATE +0 the fade, +1 the test answer, +2 swaps begun; +3, spare in the grant, now "Samus is the hero of this start-up", `crossing.c`) | yes (+3 used for a second purpose inside the grant) | `m3-heroes.md` 6, inside the 0x03006FC0 row |
| S | `aria_swap_state` +4 (the facing parked across the re-entry), inside its batch 1 grant | yes | `m14-swap.md` 9.3 |
| PT | Fusion IWRAM 0x03006E48-0x03006E4B (`struct Gr`, the Giant Ghost's repel) and 0x030067A8-0x030067BF (its two bolts, lane W's old reserve); it reads Buer's 0x030061C4 (combat.c's own row); no patch site, OBJ tile or palette row | yes | `m3-heroes.md` 6, both rows |
| G, X | none (`tools/`, data, docs) | - | - |

### 3.3 Before PT: the checks where the lanes meet (an early run, not the batch's suite)

`python3 tools/test_emu.py --out build/test-b2pre --jobs 6` at 0860a38: `hero-sound-native-mars`,
`samus-native-fusion-mars`, `samus-native-fusion-mars-demo`, `soma-native-mars` and `soma-panel-mars-demo` (the five
lane S's first full run had failed and then fixed), `swap-station`, `swap-station-mars`, `swap-first-station-mars`,
`swap-statue`, `swap-statue-mars`, `swap-statue-never`, `foreign-station`, `foreign-castle`: **13 of 13 PASS**
(VERIFIED, 1 min 41 s). `make test-unit`: 334 OK, one expected failure (the same as 2.6). `--list`: 389 emulator checks
(375 + 11 of lane X + `swap-station`, `swap-station-mars`, `swap-first-station-mars`).

### 3.4 The suite (`make test JOBS=10` at 9889cd2, every batch 2 head in)

- **334 unit tests OK (one expected failure, 2.6); 391 of 391 emulator checks PASS** in one run, none failed or
  skipped (VERIFIED; 17 min 10 s). 334 = 314 + 18 of lane X (`tests/test_crossing_options.py`) + 2 more of lane G
  (`tests/test_rando.py`, 14). 391 = 375 + 11 of lane X (`x-options`, `x-aria-samus`, `x-aria-soma`,
  `x-tubes-samus`, `x-tubes-soma`, `x-elevators-samus`, `x-elevators-soma`, the last four each also `-mars-demo`) + 3
  of lane S (`swap-station`, `swap-station-mars`, `swap-first-station-mars`) + 2 of lane PT (`soma-pt-a`,
  `soma-pt-b`). The five checks lane S's first full run had failed (`hero-sound-native-mars`,
  `samus-native-fusion-mars`, `samus-native-fusion-mars-demo`, `soma-native-mars`, `soma-panel-mars-demo`) passed, and
  so did `soma-swingscale` (both bases, with PT's ghostkill step), `crossing-progress` and `save-ownership`.
- Count lines (`CLAUDE.md`, `tools/README.md`) at 334 and 391; `tools/README.md` gets rows for `swap-station` and
  `swap-first-station-mars`, which lane S's branch did not add.
- **`soma-cost-mars-demo` passes with no margin:** Soma standing costs **9.00** lines a frame against its budget of
  9.0 (`soma_cost.py`, judged `<=`), walking 10.15 against 10.5; `soma-cost` (vanilla) 8.93 and 10.25. Two re-runs gave
  the same figures (VERIFIED, deterministic). The tree before PT (0860a38, checked out and run here) gives 8.98 and
  10.12; PT's own branch 8.95 and 10.27, its base 713f48c 8.93 and 10.25 (`m8-soma-souls.md` 43.4). So the code merged
  before PT adds about 0.05 line standing and PT about 0.02 (INFERRED from those runs, not bisected further; of the
  code before PT only lane S's reaches the MARS demo image: F's is behind `--one-pool`, G and X change no `src/`).
  With 9.0 any more per-frame work for him while standing on MARS would have failed the check.
- **The standing budget raised from 9.0 to 9.5** (the coordinating session's word, 2026-11-22, as round 6 raised the
  walking one to 10.5; `tools/emu_checks/soma_cost.py` `BUDGET`, with the measurement beside it). The reason: the
  frame's real headroom is the swing budget's, measured on the same tree (3.5): his heaviest swing frame leaves the
  heavy draw at line 148, and `SW_BURN` 4500 (about 45 lines more) still gives no lag while 5500 lags, so about 45-55
  lines are spare; half a line of standing cost is well inside that. Lane S's 0.05 line is left as it is; lane S2 (batch
  3) is to keep its prompt's per-frame work off the standing path. After the change (VERIFIED, run at 570b03e plus the
  budget): `soma-cost-mars-demo` PASS, 9.00 standing, 10.15 walking, 60 of 60 game frames each; `soma-cost` PASS,
  8.93 and 10.25; the check's breakage `SOMA_COST_MUTATE=slow` still fails `soma-cost-mars-demo` (11.68 standing,
  14.10 walking, both over budget). No full suite for a budget change (the coordinating session's word).

### 3.5 The images (VERIFIED, built at the merged tree after the suite)

| Target | SHA-1 | Against batch 1 |
|---|---|---|
| `make samus-mode` | **64d2f47140022cfd7c3dee1f9dcd896c1adc9fb8** | changed (3c24954c): lane S's batch 2 (the station swap, the statue kept, the facing, the heal, the MARS first arrival) and lane PT's fixes |
| `make demo` | e6636b695d75568783b0194b3979f331260ee160 | changed (a46f51c1) |
| `make demo-mars` | c404dc6f05d31a81b0338f82296e9bfa27df5dc1 | changed (f558dd9d) |

Lane S recorded samus-mode b2925e7d and demo-mars 5193be2f on its own branch (without PT); the merged images add PT, so
they differ, as expected. `make guards`: 376 of 376 sites ok on vanilla, mars and mars-demo (VERIFIED).

**The MARS swing budget** (65.2's runs at 9889cd2, VERIFIED): unchanged, line 148 (crouched 139); `SW_BURN` 4500 no
lag, 5500 lags (11 frames). PT's per-frame work costs his heaviest swing frame nothing measurable; its cost shows in
the standing frame of `soma-cost` (3.4).

### 3.6 Seed 1 with the default crossings

`python3 -m tools.rando generate --seed 1` at 9889cd2: code `AOF1-KRmLNtSprtVRMkw1NlWKBQA`, "samus: beatable, soma:
beatable", **`seedspec.json` SHA-1 3cb19e4db00cf50cf5686d1a4717e29816331177** (spoiler.txt
056ea3c4258785a9f02fd51d0e5404082e5d4acd). Its crossings: lane X's `default` preset (groups tube, elevator,
transition, forbidden; pairing cross-first), 40 links (both directions of each pair), 16 one-way neighbours; 354
locations. A second run into another directory and `generate --code` give the same bytes (VERIFIED). It replaces batch
1's faea24fe (vanilla crossings) as the recorded seed 1; the code changed with the settings.

### 3.7 Known gaps carried

- A Soma who has never been in the castle has no record, so a station save names him as the hero but keeps no figure of
  his until his first castle exit or save; a swap to him before he has met the castle makes this reachable early
  (`m14-swap.md` 9.2; not lane S's rule).
- Not built: Fusion's three-answer prompt and the ship's (designed, `m14-swap.md` 9.5; sites asked). Built in batch 3 (4).
- Not run: a swap on a `--one-pool` image.

## 4. Batch 3 (2026-11-22): lane S2, the prompt, the ship and the landing

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | Lane S2 (`worktree-agent-ab221d47d10cd5794` fe15ab6, which holds lane S's 5fc2319 and lane F, both already here; `m14-swap.md` 10): Fusion's three-answer station prompt "Save, or swap characters?" (sites 0x080797D0, 0x0802ACEC); the ship's Save / Swap / "To castle" before the destruct sequence (0x0801FEC0), nothing from event 0x67 until the Omega; after the Omega the flight to the appended arrival `aria/ship-landing` (0x8025, `"commit": 1`), where "Swap characters?" is asked and Stay commits; the `commit` field in `tools/crossings.py` (defaults, no link to an arrival that commits, the build's check); `AOF_SHIP_DEPART` / `--ship-depart` (`--samus-mode` implies it); `layout.json` `ship` (with `samus_mode.depart_arrival` moved there); `fusion-mode-gunship-refill` (0x0801FE78) removed | bad5984 | `docs/README.md` rows: S2's `m14-swap` row taken, the other m14 rows kept. `tools/README.md` rows: S2's `swap-station` row (the prompt) and its new `ship-prompt` / `ship-landing` row taken, `swap-first-station-mars` kept once. `layout.json`, `tools/build_combined.py` (`one_pool`, `swap_rule`, `ship_depart` together in `build()`, the CLI and its call; it parses), `crossings/README.md`, `tools/crossings.py` and `m3-heroes.md` 6 merged by themselves; `tools/emu_checks/soma_cost.py` keeps the 9.5 standing budget (3.4) |

### 4.1 Resources (VERIFIED: the diff read against `R1-ram.md`'s S2 rows, `m3-heroes.md` 6, `layout.json`)

| Taken | Granted | Recorded |
|---|---|---|
| Fusion sites 0x080797D0 (`swap-prompt-text`), 0x0802ACEC (`swap-prompt-cursor`), 0x0801FEC0 (`swap-ship-prompt`): longjumps, `define AOF_HERO_UNITS`, group save; 0x0801FE78 released | yes | `m3-heroes.md` 6; `make guards` 382 of 382 ok on every base, the build's overlap test passed in every build of the suite |
| Fusion IWRAM 0x03006FDC +1: now the kind of "Save data?" prompt shown (it was lane S's test answer, gone) | inside lane S's grant | `m3-heroes.md` 6 (the 0x03006FC0 row) |
| Aria EWRAM `aria_swap_state` +5..+7 (the landing question: state, cursor, the frame taken) | inside lane S's 0x0203F2E8-0x0203F2EF | `src/aria/swap.c` |
| Fusion IWRAM 0x03006370 bit 2 (the flight after the Omega), the departure's byte | inside the Fusion unit's row | `m3-heroes.md` 6 |
| the arrival `aria/ship-landing` 0x8025, appended (arrival ids are positional) | yes | `crossings/aria.json`, `layout.json` `ship.landing_arrival` |

**`aria_swap_state` +2, shared** by the statue's darkening (`FADE`) and the landing question's frame counts (VERIFIED by
reading `src/aria/swap.c`): the statue sets it to 0 when its dialogue opens and to 1 when its darkening starts, and
reads it only while its phase is 2 (the darkening); the landing sets it to 0 when it opens and to 1 when its darkening
starts, and uses it only while its own state is not 0 (pending, up or darkening). So they could meet only if a statue's
dialogue were opened while a landing is pending or up. The landing holds the hero from its opening to its answer, and
it is pending only for its first 30 frames in play after the landing's arrival, a boot, which zeroes all eight bytes.
The landing's room today is 00-00 (the castle's start, the departure's values), which is not one of Aria's save rooms
(`tools/rando/logic/data/aria-saves.json`, lane L's list from the ROM facts). So the two cannot be up together now
(INFERRED from the code and that list; not run as a test). **When round R2 moves the landing to the room before
Julius's fight, that room must also have no statue** (checked then against the same list).

### 4.2 The suite (`make test JOBS=10` at bad5984)

- **338 unit tests OK (one expected failure, 2.6); 393 of 393 emulator checks PASS** in one run, none failed or
  skipped (VERIFIED; 17 min 18 s). 338 = 334 + 4 of lane S2 (`tests/test_links.py`: the arrivals that commit).
  393 = 391 + `ship-prompt`, `ship-landing`. The reworked `swap-station` and `swap-station-mars` (real keys at the
  prompt), the updated `samus-mode` and `soma-mode`, `swap-statue*`, `swap-first-station-mars`, `foreign-*`,
  `crossing-progress` and `save-ownership` passed in it.
- Count lines (`CLAUDE.md`, `tools/README.md`) at 338 and 393.
- **Frame time:** `soma-cost-mars-demo` standing 9.00, walking 10.15 (budget 9.5 and 10.5); `soma-cost` 8.93, 10.25;
  60 of 60 game frames each (VERIFIED, the suite's run): unchanged by S2. (S2's own branch measured 8.98 on the MARS
  demo, as this branch did before PT.) **The swing budget** (65.2's runs at bad5984, VERIFIED): unchanged, line 148
  (crouched 139); `SW_BURN` 4500 no lag, 5500 lags.

### 4.3 The images (VERIFIED, built at bad5984 after the suite)

| Target | SHA-1 | Against batch 2 |
|---|---|---|
| `make samus-mode` | **7635fffbf1b62055238cbc47d693638d0e58109f** | changed (64d2f471): lane S2 |
| `make demo` | 736119a5abf4aad2b2e70646a9dda723ea773c30 | changed (e6636b69) |
| `make demo-mars` | 84de732058fbdb0937dc898077dbd3b53e18a587 | changed (c404dc6f) |

S2's own branch recorded samus-mode 175ae906, demo-mars 345b08db and demo 0e698f26; it lacks lanes G, X and PT, so the
merged images differ, as expected.

### 4.4 Seed 1

`python3 -m tools.rando generate --seed 1` at bad5984: code **`AOF1-0YuLNtSprtVRSjUytlSKBQA`**, both heroes beatable,
**`seedspec.json` SHA-1 b24ecb2d4a6bfcd69965743c83bb5c236f2c3172** (spoiler.txt 9305a9546c49bff6d4200951071feef48490ba73).
**It is not batch 2's 3cb19e4d**, although S2 changed no generator code. The reason (VERIFIED): the generator's data
version (`tools/rando/gen/data.py`) is a hash of every data file it reads, `crossings/aria.json` among them, and it
seeds the crossing shuffle and the fill. S2 appended `aria/ship-landing` and its `commit` field to that file, so the
data version went from 1e3569f093a6caed to e23973ccdd3b7391, the seed code's tag with it, and every placement moved
(336 of 354 locations differ, the crossing seed too). Generating seed 1 on this tree with batch 2's
`crossings/aria.json` put back gives 3cb19e4d and `AOF1-KRmLNtSprtVRMkw1NlWKBQA` again, byte for byte (VERIFIED). The new
arrival appears nowhere in the seed. So any edit to `crossings/aria.json` or `crossings/fusion.json`, a comment
included, changes every seed: by lane G's design (the seed code names the data it was made with), noted here because
crossing data is edited by lanes that never touch the generator.

### 4.5 Known gaps carried

- A Soma who has never been in the castle has no record (`m14-swap.md` 9.2); whether each hero's starting items go into
  that hero's first record at New (`m14-swap.md` 10.5, open for the lead).
- The wording "To castle" (not "Return to castle", which does not fit the banner) is a Reading for the lead
  (`m14-swap.md` 10.2).
- Mina's and Arikado's way back to the station and the ship's release stay in group `samus-mode`; a randomizer image
  that wants them needs them taken out of that group (R2, the patcher's images; `m14-swap.md` 10.3).
- The landing's room moves in R2 (4.1: it must have no statue).
- Not run: a swap on a `--one-pool` image.
