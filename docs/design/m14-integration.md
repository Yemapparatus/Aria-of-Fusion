# M14: the integration of rounds R1 and R2 (lane I, 2026-11-21 and 22)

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

## Round R2's integration (lane I, 2026-11-22)

Lane I merges round R2's lanes (`m14-randomizer.md` 8-10; the lanes, owned files and grants are in the coordinating
session's shared notes, `R2-ram.md`) as R1's were: one branch, the heads in the order the coordinating session sends
them, `git merge --no-ff` each, one full suite per batch. The branch is `worktree-agent-ad696af453b9874aa`, from
`m1/crossing-prototype` 0d6160f (R1 merged at 5830d00, then the directives). It is never pushed and never merged into
m1 from here. Claims are tagged as above.

## 5. Batch 1 (2026-11-22): lanes D, P, GF and X2

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | Lane D, drops and foreign items (`worktree-agent-ab4125d36f52451be` c3172cd; `m14-drops.md`), which holds lane P's seed-region skeleton cc13e67 and the shared block v3 | dca94fd | none |
| 2 | Lane P, the patcher (`worktree-agent-ac8c69628d8c7bf1a` 03ed938; `m14-patcher.md`): the interface 9f8c748, then steps 2-7 (seed data out of compiled code, one code bundle, the image in pure Python, MARS's writes in process, the header and `python3 -m tools.rando patch`) | 870ebfd | `docs/README.md`: P's newer `m14-patcher` row, D's `m14-drops` row. `tools/README.md`: D's check rows and P's `rando-*` row, all kept |
| - | The integration's fix: `test_drops`'s layout (5.3) | 1366a0a | - |
| - | The integration's fix: `build_combined.py --seed-tables` (5.3) | 12b82b7 | - |
| 3 | Lane GF, the goal on the station side (`worktree-agent-abe736bcb37f524e1` aad5e94; `m14-goal-station.md`), which holds cc13e67 and its own copy of the block v3 | fa3f8a9 | eight files, 5.1 |
| - | The integration's fix: the goal in every randomizer image (5.3) | 2baa12c | - |
| 4 | `m1/crossing-prototype` ed31f1c (documents only: the directives of 2026-11-22 on drops) | 48f81d5 | none |
| 5 | Lane X2, the crossings (`worktree-agent-a8ea39af334b77c6d` e32c3d8; `m14-crossings.md` 8): the 32 neighbour-door ends, two-way castle crossings, the passages, the Restricted Lab elevator, Soma's slide out of a passage he is stuck in | abec917 | `tools/tests/test_rando.py`'s mutation table: X2's `neighbour_doors_open` (in place of R1's `two_way_neighbours`) and GF's `souls_kept`, `mimic_swap`, all kept |

### 5.1 Where the lanes meet (VERIFIED by reading the merged source unless marked)

- **The shared block v3, kept once.** D's and GF's branches each made `layout.json`'s `one_pool` edit exactly as
  `R2-ram.md` gives it; D's copy is kept, with its `v3_comment`, to which world bit 3 (the mimic beaten, no swap from
  it until the Omega) is added. `tools/savelayout.py` had two models of the same rows; D's (the owner's) is kept. It
  sets `sb_world`, which GF's `world_flags` and `set_world_flags` (kept) read; the unit tests of both are kept and
  joined (`test_save.py`).
- **`src/kernel/save.c`.** D ORs a byte of the drops row through `sb_update` (`SB_OR_BYTE`); GF gave `sb_update` a
  world argument where the world row is (`SB_WORLD_ARG`, `SB_WORLD_PASS`). Both are kept; D's `kernel_drop_take` now
  passes `SB_WORLD_PASS(0)` as the other callers do. `kernel.h` has D's `kernel_drop_taken` / `kernel_drop_take` and
  GF's `KERNEL_WORLD_*`, `kernel_world_flags` / `kernel_world_set`, merged by themselves.
- **`src/fusion/crossing.c`.** D's keycard drain in `fusion_foreign_drain` (SamusUpgrades +0x0D and MARS address
  0x0300001C, `--one-pool` only, which refuses the vanilla base) and GF's goal calls (`fusion_arrive`,
  `fusion_store_live`, the flight in `fusion_mode_depart_frame`, the closed connections in `fusion_try_exit`) are in
  different functions and merged by themselves. X2 adds a test-only define there (`AOF_FUSION_TEST_PASSAGE_STANDING`).
- **P's `build_combined.py` and the others.** P's step 7 gave `--seedspec` its full meaning (the randomizer image
  composed from the seed) and refuses explicit links, Soma's start or pickup tables beside it. D's eight checks and
  GF's six were written against cc13e67, where `--seedspec` only fed the writers, and pass their own tables beside a
  SeedSpec: they no longer built. The integration's `--seed-tables` (5.3) restores that meaning under its own name;
  D's three and GF's one build call use it. GF's `AOF_GOAL_FUSION` / `AOF_GOAL_SEED` key on either option. GF's data
  symbols for patches (`ctx_for`: `AOF_SEED_<TABLE>[_<FIELD>]` addresses in the seed region) merged into P's version by
  itself; P's `AOF_SWAP_RULE` define is gone (the swap rule is the header's byte), so GF's three new defines went in
  without it. `samus_mode.return_arrival` is now `ship.return_arrival` (GF); every reader on the merged tree uses the
  new key (grep of `tools/`, `src/`, `layout.json`, `Makefile`).
- **The one code bundle and GF's goal.** GF put the goal into an image only when it has a SeedSpec; P's release
  bundle is built without one, so `rando-equal` failed after the GF merge (5.3). Fixed by `RANDO_OPTIONS` `goal`.
- **D's writer and P's rules.** `drops` is in `TABLES` after P's `asmtables` and `header`; it owns only its table and
  reads no `sources`, so `write_all`'s rules pass it. MARS's per-seed writes (D's note 1) make the Fusion base before
  `place()` and `write_all()`, on both paths (`m14-patcher.md` 8). With the composition's one pool the seed's drops
  are written into every randomizer image (seed 1's image changed with D's merge, 5.6).
- **`crossings/aria.json`.** X2's 32 neighbour-door arrivals and exits are appended after S2's `aria/ship-landing`
  (arrival 37, 0x8025, as `layout.json` `ship.landing_arrival` names it): X2's are arrivals 38-69 (0x8026-0x8045).
  **They fit P's table:** Aria's crossing table takes 0x8A8 of `crossings_aria`'s 0x1000 bytes (69 arrivals, 67
  exits; 0x758 free), Fusion's 0x214 of 0x1000 (VERIFIED: `asmtables.blob()` on `crossings.emit_asm()` at the merged
  tree, the default links and `links-world.json` alike; the records are fixed-size). No range changed.
- **The logic.** GF's edge field `hero_req` (Soma's climb to the core X after the mimic fight) and X2's split of the
  castle transition rooms' nodes (`_near_doors`) are in different parts of `tools/rando/logic/world.py` and merged by
  themselves; the merged unit tests (`test_rando_logic.py`, `test_rando.py`) pass.

### 5.2 RAM, patch sites, rows (VERIFIED: the branches' diffs read against `R2-ram.md`'s grants, `m3-heroes.md` 6 and `layout.json`)

| Lane | Taken | Granted | Recorded |
|---|---|---|---|
| D | Aria sites 0x08068488 (`drops-kill`), 0x080D7310 (`drops-boss`), 0x080448F0 (`drops-canister`, inside the granted 0x080448E0-0x080448F8), 0x0800EF98 (`soma-box`), 0x0800E708 (`soma-soul-banner`): longjumps, `define AOF_ONE_POOL` | yes | `m3-heroes.md` 6 |
| D | Aria EWRAM 0x0203DCF1-0x0203DCFF (the drops' diagnostics) and 0x0203F2B8-0x0203F2E7 (the composed "Soma: " text) | yes | `m3-heroes.md` 6 |
| D | the block v3's drops row (+0x260, 0x40 B); the foreign record's +0x2D-+0x2F (keycards; D's own `foreign.h`); the seed table `drops` 0x097E8000-0x097E9FFF | yes | `layout.json` |
| P | the seed region 0x097E0000-0x097EFFFF from `samus_in_aria`; its five tables 0x097E0100-0x097E48FF in P's range; no RAM, site or chip byte | yes | `layout.json` `seed` |
| GF | Fusion EWRAM 0x020334F9-0x020334FA; 0x03006370 bit 3; world bits 1-3; the seed table `station_goal` | yes | `m3-heroes.md` 6, `layout.json` |
| GF | MARS-base sites 0x08083DCC (word, `fusion-mars-total-metroids-message`, granted) and **0x080798E0** (longjump through r3, `fusion-goal-item-text`, TextDisplayMessage's entry, for the lead's answer 1): **not in `R2-ram.md`'s grants** (GF's page says so; `R2-ram.md`'s "GF as used" row lists no site but the literal). Neither overlaps any patch site in the `patches.json` files of m1, of the merged tree, or of the heads of SX (c108d3a), GA (e273988), X2 (e32c3d8) and D's rework (bfa32f1) (VERIFIED: every unit's `patches.json` read at each head, each site's span against 0x08083DCC+4 and 0x080798E0+8) | one of two | `m3-heroes.md` 6 |
| X2 | no RAM, site, tile or row: its code reads Soma's record through `hero.c`'s buffer; data only (`crossings/`, `tools/rando/gen/data/`) and two test-only defines (`SOMA_MUT_PASSAGE_STUCK`, `SOMA_MUT_PASSAGE_SLIDE_ANY`) | - | - |

`make guards`: 391 of 391 sites ok on vanilla, mars and mars-demo (VERIFIED, run at fa3f8a9 and again at abec917; X2
adds no site), and every build of the suite passed the build's overlap test.

### 5.3 The integration's three fixes

- **1366a0a, `tools/tests/test_drops.py`.** D's tests used a made-up seed section with only `header` and `drops`;
  P's `write_all` runs every writer of `TABLES`, `asmtables` among them, which looks up P's five tables, so four tests
  errored. The test now moves `layout.json`'s real seed section into its 4 MiB image, as `test_patch.small_layout()`
  does; the drops table's addresses are those it had.
- **12b82b7, `build_combined.py --seed-tables FILE`** (`build(seed_tables=...)`, on the coordinating session's word):
  a SeedSpec handed only to the seed region's writers, for test images. Its swap rule is the image's; the links,
  Soma's start, both pickup tables and the Fusion base stay the caller's; refused with `--seedspec` and with `--rando`
  (both refusals run). `--seedspec` keeps P's meaning. Documented in `tools/README.md` and `m14-patcher.md` 7.
  VERIFIED: D's eight checks pass with it; `DROPS_MUTATE=repeat` still fails `drops-castle` (7 problems) and
  `no-first` `drops-first-records` (6), the counts of D's page.
- **2baa12c, the goal in every randomizer image.** After the GF merge `rando-equal` failed: seed 1 the build's way
  9fcb96d7, the patcher's way b73de78d, eight Fusion pages apart, because the release's bundle (built without a seed)
  lacked GF's goal code. `RANDO_OPTIONS` now sets `build(goal=True)`, which gives both goal defines with or without a
  seed (a MARS base only). After it `rando-equal` gives 9fcb96d7 both ways (the build's way unchanged) and `rando-boot`
  passes (VERIFIED).

### 5.4 The suite (`make test JOBS=10` at abec917)

- **385 unit tests OK (one expected failure, 2.6); 423 of 423 emulator checks PASS** in one run (VERIFIED; 20 min 42
  s). Judged against `python3 tools/test_emu.py --list` at the same tree: 423 names, and the PASS lines name each of
  them once (compared name by name), none failed, skipped or missing. 423 = R1's 393 + 8 of lane D (`drops-castle`,
  `drops-first-records`, `foreign-boxes`, `foreign-canister`, `foreign-keycards`, `foreign-drains`, `foreign-swap`,
  `foreign-pictures`) + 2 of lane P (`rando-equal`, `rando-boot`) + 6 of lane GF (`goal-gomode`, `goal-destruct`,
  `goal-flight`, `goal-mimic`, `goal-way-back`, `goal-metroid-text`) + 14 of lane X2 (`x-nbr-samus`, `x-nbr-soma`,
  `x-back-samus`, `x-back-soma`, `x-lab-*` and `x-passages-*` for each hero on vanilla and the MARS demo,
  `x-passage-stuck` and its `-mars-demo`; `m14-crossings.md` 8). The checks where
  the lanes meet passed in it: D's eight on `--seed-tables`, GF's six, `rando-equal` (seed 1 the build's way and the
  patcher's: **b068950871db0fd5149c9c255e47c7774cabeebf** both), `rando-boot`, `foreign-station`, `foreign-castle`,
  `swap-*`, `ship-*`, `samus-mode`, `soma-mode`, `crossing-progress`, `save-ownership`.
- Before X2 (VERIFIED, early runs, not the batch's suite): at fa3f8a9 (the GF merge) D's eight, GF's six, `rando-*`,
  `foreign-station`, `foreign-castle`, `samus-mode`, `soma-mode`, `crossing-progress` and `save-ownership`: 21 of 22
  passed (3 min 37 s), `rando-equal` failed (5.3); at 2baa12c `rando-equal` and `rando-boot` passed. `make test-unit`
  383 OK (one expected failure) and `make guards` 391 of 391 at fa3f8a9.
- **Frame time** (the suite's run): `soma-cost-mars-demo` standing 8.98, walking 10.17 (budget 9.5 and 10.5);
  `soma-cost` 8.95 and 10.25; 60 of 60 game frames each. R1's last record was 9.00 and 10.15 (4.2). The MARS swing
  budget (65.2's runs) was not measured in this batch.
- About 18 GB of the run's images (`build/test/images-j*`) were deleted after it.
- Count lines (`CLAUDE.md`, `tools/README.md`) at 385 and 423.

### 5.5 The images (VERIFIED, built at abec917 after the suite)

| Target | SHA-1 | Against R1's last (4.3) |
|---|---|---|
| `make samus-mode` | **2d11cdced089886f1ee9c1884899d2166f3afd92** | changed (7635fffb) |
| `make demo` | da7ff46fda384659dea64d2afd02659fc793c616 | changed (736119a5) |
| `make demo-mars` | ce11ee8d79304c9ca46ec84495fc7737ef031638 | changed (84de7320) |

The causes, INFERRED from the lanes' pages and not separated by building each alone: lane P moved every image's
generated tables into the seed region and reads the swap rule from its header (`m14-patcher.md` 2.3: every image
changes); lane GF's `station_goal` table is written into every image's seed region and its goal code is in `make
samus-mode` (`AOF_GOAL_FUSION` with `--samus-mode` on a MARS base); lane X2's 32 Aria ends are in every image's
crossing table and Soma's passage slide in every image with the hero units. Lane D's code is behind `--one-pool`,
which none of the three passes. The lanes' own records (P 6b447c4a / 9fb954fc / 60bd49dd, GF a0d4677a / fa359a15 /
825d55cb, samus-mode / demo / demo-mars) each lack the others' work, so the merged images differ from all of them, as
expected. `make guards`: 391 of 391 sites ok on vanilla, mars and mars-demo at abec917 (VERIFIED).

### 5.6 Seed 1

`python3 -m tools.rando generate --seed 1` at abec917: code **`AOF1-0keLNtSprtVRMrOwNFSKBQA`**, "samus: beatable, soma:
beatable", **`seedspec.json` SHA-1 e2345f7bdea04f231f434c45aa1e5aa9be37c36e** (spoiler.txt
726403b5abe7024a4ded513633fbd1e44995b168). A second run into another directory and `generate --code` give the same
bytes (VERIFIED). Its data version is 68911d3ed26e7e6b (R1's last, b24ecb2d's, was e23973ccdd3b7391): X2's 32 ends in
`crossings/aria.json` and its `crossing-ends.json` change it, as 4.4 says any crossing data edit does, so it replaces
R1's b24ecb2d / `AOF1-0YuLNtSprtVRSjUytlSKBQA` as the recorded seed 1. Its crossings: lane X's `default` preset,
pairing cross-first, 88 links; 354 locations; swap rule 1; five Metroids, all required; Graham's souls Ghost, Sky
Fish and Gremlin.

Its image: **b068950871db0fd5149c9c255e47c7774cabeebf** the build's way and the patcher's way alike (`rando-equal` in the
suite, 5.4); 7 locations of the seed are not held by the image yet (`patch-report.json` `unsupported`, as at lane P's
head: `m14-patcher.md` 7). Lane P's record of seed 1 (608fbcb6) is of the older data version and lacks D's, GF's and
X2's work.

### 5.7 Left for later batches

- Batch 2 (the coordinating session's plan): lane GA, lane D's rework for the lead's new answers (drops by kind, Samus
  breaks station canisters, no "Soma: " prefix, the charged attack's box; m1 ed31f1c), lane SX (c108d3a).
- GF's site 0x080798E0 wants its row in `R2-ram.md` (5.2).
- `m14-patcher.md` 1.1's `castle_goal` row still says "no writer yet" (lane GA's, batch 2); the `drops` and
  `station_goal` rows now name D's and GF's writers, and the `make samus-mode` row of `tools/README.md` names GF's
  `AOF_WAY_BACK` and `AOF_GOAL_FUSION` (the integration, documents only).
- Not run: a seed's image played (none of its items, crossings or swaps; `m14-patcher.md` 8), and a swap on a
  `--one-pool` image beyond D's `foreign-swap`.

## 6. Batch 2 (2026-11-22): lanes GA, SX, P's two follow-ups and D's rework

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | Lane GA, the goal on the castle side (`worktree-agent-a7c9bc6ae8fab750b` a971bf1; `m14-goal-castle.md`): the books' text, Graham's rolled souls, Arikado's message (table `castle_goal`), the seal of 05-05 / 05-07, the landing moved to 05-07, Samus against Julius and Chaos, `--goal` (`AOF_GOAL`) | 123b638 | eleven files, 6.1 |
| - | The integration's fix: an Aria id with no Fuse code (6.3) | dd2a49f | - |
| 2 | Lane SX, the SO-X ending (`worktree-agent-a20eddbba3644e23f` b4195a8; `m14-sox.md`), with `make sox-playtest` | ba69404 | the Makefile's `.PHONY` (P's `rando*` and SX's `sox-playtest`, both); rows in `docs/README.md`, `m3-heroes.md` and `tools/README.md`, both sides kept |
| - | The integration: the castle's side of the goal in `RANDO_OPTIONS` (6.3) | 10022b0 | - |
| 3 | Lane P's follow-up (`worktree-agent-ac8c69628d8c7bf1a` dd2cdf2, on this branch's ba69404; work 853b589): every location held (the MARS security rooms' spots and the castle keycard rows, the candles take only the filler by a placement rule in `tools/rando/gen/unheld.py` and `data/patcher.json`, the patcher refuses any seed that would lose an item) | 9fda06c | none |
| 4 | Lane D's rework (`worktree-agent-ab4125d36f52451be` c282f4d, code 7a79666; `m14-drops.md`), on the lead's answers of 2026-11-22: drops by kind (soul drops only souls, the item drop slots `aria.drop.0xNN.item1` / `.item2` as locations, the `drops` table at version 2, the generator's fill by kind), souls only at the bosses' certain drops, Samus breaks station soul canisters, the "Soma: " castle prefix dropped (sites 0x0800EF98, 0x0800E708 and EWRAM 0x0203F2B8-0x0203F2E7 given back), the Charged Swing at a castle pickup through `struct Dg` +0xF, its box "Works only on the station" | 9448e97 | eight files, 6.1 |
| 5 | Lane P's castle Charged Swing row (c227dea, a fast-forward of dd2cdf2: `compose.py` writes the swing as D's castle table row, `special_not_at` emptied) | 990866e | none |
| - | The integration: a unit test of the swing at a castle pickup (6.3) | f9542a9 | - |

### 6.1 Where the lanes meet (VERIFIED by reading the merged source unless marked)

- **GA's world calls against GF's.** GA built its own `kernel_world_flags` / `kernel_world_set` in `save.c` and
  `kernel.h`; GF's (batch 1) are kept as the one implementation (the `sb_update` world argument where the row is,
  inline answers of 0 in images without the row) and GA's copy dropped. GA's callers (`goal.c`'s `kernel_world_set`,
  the reads in `swap.c` and `mode.c`) compile against it unchanged; the files are byte for byte batch 1's.
  `savelayout.py`, `test_save.py` and `layout.json`'s `one_pool` stay batch 1's single copy.
- **The landing.** GA's new `ship-landing` record (05-07, the room before Julius's 05-06) replaces S2's, and X2's 32
  ends follow it: `ship-landing` stays arrival 37 (0x8025, `layout.json` `ship.landing_arrival`), X2's 38-69. **05-07
  has no statue** (4.1's condition): it is not among Aria's save rooms (`tools/rando/logic/data/aria-saves.json`, lane
  L's list, VERIFIED by reading it). `ship-landing` passed in the suite.
- **Two meanings of `goal`.** GA's `build(goal=...)` / `--goal` is the castle's side (`AOF_GOAL`); the integration's
  batch 1 option that forces the station's side was also called `goal`. GA's keeps the name; the integration's is now
  `station_goal`. GA's goal checks give their SeedSpec with `--seed-tables` (their own pickups and links beside it).
  On the coordinating session's word `RANDO_OPTIONS` sets both, so every randomizer image (the bundle too) has both
  sides of the goal (VERIFIED: the bundle's and the seed build's `combined.json` name `AOF_GOAL`, `AOF_GOAL_FUSION`
  and `AOF_GOAL_SEED`).
- **`TABLES`:** `asmtables`, `header`, `drops`, `castle_goal`, `goal_fusion`.
- **GA and SX in Aria's HUD.** GA calls `aria_goal_frame` from the HP display's hook (`doppel.s`, `.if AOF_GOAL`);
  SX added one block to `doppel.c` `aria_dg_hud` (the castle's lock). Different files, merged by themselves.
- **D's fill against P's rule** (`tools/rando/gen/fill.py` `_rest`): both kept, as lane P's own trial merge also
  resolved it. A location the patcher cannot hold (`rules.unheld`) gets the filler first and is no empty location;
  each placement asks D's `takes()` (a soul drop a soul, an item slot an item) and P's `rules.allowed()`; an empty drop
  then holds its own item (`OWN_DROP`) or no soul (`NO_SOUL`), an empty canister the filler. P's rule in the
  progression placement (`cands`) merged by itself.
- **D's checks and `--seed-tables`.** D's rework sends every build of its checks through one function,
  `drops.py` `seed_build`, which now passes `seed_tables`. D's `test_drops` had made the integration's 1366a0a fix
  itself; D's version is kept.
- **P's swing row and D's.** `compose.castle_doc` gives the castle's table `"gets": "Charged Swing"` and
  `castle_writes` no entity write for it; D's `samus_pickups.SPECIALS` (id 29) makes the table accept it. Without
  SPECIALS the seed is refused (6.3).

### 6.2 RAM, patch sites, rows (VERIFIED: the branches' diffs read against `R2-ram.md`, `m3-heroes.md` 6, `layout.json`)

| Lane | Taken | Granted | Recorded |
|---|---|---|---|
| GA | Aria sites 0x08041462 (`goal-text`, 10 B, guard 14, r0) and 0x080D4CEC (`goal-graham-souls`, 8 B, guard 36, r0), `define AOF_GOAL` | recorded in `R2-ram.md` after the fact (the coordinating session, 2026-11-22) | `m3-heroes.md` 6 |
| GA | the seed table `castle_goal`; world bit 0; no RAM (the seal writes Aria's own block bitmap) | yes | `layout.json`, `m14-goal-castle.md` 7 |
| SX | Fusion words 0x0879A5A4 (`sox-core-x`) and 0x0879A5C0 (`sox-omega-sax`), every base; EWRAM 0x02019E00-0x02019FBF (`struct Sox`), the canary moved to 0x02019FC0-0x02019FFF; Soma's record status +8 bit 1; OBJ tiles and rows in rooms 13 and 63 then and there | yes | `m3-heroes.md` 6, `m14-sox.md` 6 |
| SX | `combat.c` `sc_resolve` (one block, granted) and `src/aria/doppel.c` `aria_dg_hud` (one block; no row in `R2-ram.md`, named in the coordinating session's brief) | - | `m14-sox.md` 6 |
| D | gives back 0x0800EF98, 0x0800E708 and EWRAM 0x0203F2B8-0x0203F2E7; no new site, RAM, tile or row (the castle swing writes `struct Dg` +0xF, lane C's byte for the bit) | - | `m3-heroes.md` 6, `m14-drops.md` 7 |
| P | none (Python and data) | - | - |

None of GA's or SX's sites overlaps a patch site in the `patches.json` files of m1, the merged tree, or the other R2
heads (VERIFIED: every unit's `patches.json` read at each head; GA's spans with their guards, 0x08041462+14 and
0x080D4CEC+36). `make guards` 399 of 399 at ba69404; D's rework removes two (VERIFIED at the suite's tree, 6.4).

### 6.3 The integration's fixes

- **dd2a49f, `compose.castle_writes`.** GA's landing record changed the generator's data version, and seed 1 then
  put the Charged Swing ("aria.charged_swing") at the castle pickup `aria.loc.item_3c`. `castle_writes` read every
  "aria." id as a hex Fuse code and raised, so `rando-equal` raised and the check runner stopped before `rando-boot`
  without a FAIL line (counted against `--list`, as the coordinating session asked). Such an id took the unsupported
  path then; lane P's follow-up then made every location held (9fda06c) and wrote the swing as D's row (990866e).
- **10022b0, `RANDO_OPTIONS` `goal`** (6.1). After it `rando-equal` gave seed 1 cb3e3b1e both ways and `rando-boot`
  passed (VERIFIED).
- **f9542a9, `test_patch.CastleSwingTest`.** None of seeds 1-40 puts the swing at a castle pickup, so the test swaps
  it with a castle room pickup's thing of Soma's in seed 1: `compose.sources` (the ROMs and the bare MARS base)
  composes it, nothing is unsupported or refused, the castle's table holds one `"gets": "Charged Swing"` row, and no
  entity write is made there. Skipped without the ROMs. With `samus_pickups.SPECIALS` emptied it fails ("unknown item
  'Charged Swing'", VERIFIED run). The runtime is D's `foreign-swing`.

### 6.4 The suite (`make test JOBS=10` at f9542a9)

- **398 unit tests OK (one expected failure, 2.6); 436 of 436 emulator checks PASS** in one run (VERIFIED; 22 min 45
  s). Judged against `--list` at the same tree: 436 names, each named once by a PASS line (compared name by name), none
  failed, skipped or missing. 398 = batch 1's 385 + GA's and the others' new unit tests (392 after GA and SX, 395 after
  P's follow-up, 397 after D's rework) + the integration's `CastleSwingTest`. 436 = 423 + 6 of GA
  (`goal-books-mars-demo`, `goal-graham-mars-demo`, `goal-seal-mars-demo`, `goal-julius-mars-demo`,
  `goal-ending-mars-demo`, `goal-finale-statue-mars-demo`) + 5 of SX (`m14-sox.md` 7) + 2 of D (`foreign-canister-break`,
  `foreign-swing`).
- Before the suite (VERIFIED, run at 990866e and f9542a9): `make test-unit` 397 and 398 OK; lane P's
  `tools/spikes/patcher/seeds_held.py 1 40` with the ROMs: **0 of 40 seeds refused** (1 min 36 s); `rando-equal`,
  `rando-boot`, D's drops and foreign checks: 12 of 12 PASS.
- **Frame time** (the suite's run): `samus-speed-mars-demo` her update 84.0 lines (budget 84) and the hit pass 6.5
  (budget 6.5): **no margin** (the check rounds the means to 0.1 before it compares; lane GA measured 83.985 on its
  branch); the same after GA alone and after SX (VERIFIED, run at 123b638 and ba69404). `soma-cost-mars-demo` 8.98
  standing, 10.17 walking (budget 9.5, 10.5); `soma-cost` 8.95 and 10.25; 60 of 60 game frames each.
- `make guards` at f9542a9: 397 of 397 sites ok on vanilla, mars and mars-demo (399 at ba69404, D's two given back).
- About 18 GB of images (`build/test/images-j*`) deleted after the run.
- Count lines (`CLAUDE.md`, `tools/README.md`) at 398 and 436.

### 6.5 The images (VERIFIED, built at f9542a9 after the suite)

| Target | SHA-1 | Against batch 1 (5.5) |
|---|---|---|
| `make samus-mode` | **54a9d8425dead1ebe8b204980135df3de555a2c7** | changed (2d11cdce) |
| `make demo` | 6fff0bdbe3d70d3ee434df3ea524d19d675f41ec | changed (da7ff46f) |
| `make demo-mars` | 3299228c030767c62bbdf855f5076bd435d01ad9 | changed (ce11ee8d) |

INFERRED causes, not separated: GA's landing record (every image's Aria crossing table) and its `castle_goal` table
bytes in the seed region, SX's SO-X code in every image with the hero units, D's station canisters broken by Samus
(the Soma unit), and P's follow-up's table changes. `make sox-playtest` (SX) was not built here.

### 6.6 Seed 1

`python3 -m tools.rando patch --seed 1` at f9542a9, after `make rando-bundle` (VERIFIED, run): code
**`AOF1-Q3qLNtSprtVRMjewNFKKBQA`**, data version 70920092312c29bc, both heroes beatable; **image
00b57066af27702ebdd73d33720ff19f41b6219e** (`build/rando/1/Metroidvania - Aria of Fusion Randomizer
AOF1-Q3qLNtSprtVRMjewNFKKBQA.gba`), the same as `rando-equal`'s image the build's way and the patcher's way, and as lane
P's trial merge of c227dea with D's c282f4d; `seedspec.json` 9db9aec753160ddb314ca8bfbe385f2d16c015f2 (a second
`generate --seed 1` gives the same bytes), `spoiler.txt` fb8d7a795083b5cb40426a83cf879380cbdce6c9. `patch-report.json`:
**unsupported 0**; 88 links, 78 station spots, 72 castle pickups written, the three candles (item_73-75) keep Aria's own
thing by the placement rule. It replaces batch 1's seed 1 (5.6): GA's landing record and D's and P's generator changes
moved the data version. The seed given to the lead between the two (AOF1-wleLNtSprtVRMktOSVOKBQA, 038e63d1, at 9fda06c)
lacked D's rework.

### 6.7 Left for later

- Not run: a seed played (any of its items, crossings, swaps or the finale); `rando-boot` shows only both heroes'
  New. The swing at a castle pickup is run by D's `foreign-swing` on a test image, not in a seed's image (no seed of
  1-40 puts it there).
- `samus-speed-mars-demo` has no margin left (6.4).

## 7. Batch 3 (2026-11-22): m1's documents, lanes GA and D, then SX

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` 59b2fb9 (documents: the lead's twelve answers of 2026-11-22, R2 batch 1 in m1); `00-lead-directives.md` is m1's | ab43522 | none |
| 2 | Lane GA (`worktree-agent-a7c9bc6ae8fab750b` 1c7d616, on this branch's f9542a9): Aria's barrier smoke over 05-05's hole (`src/aria/goal.c`, two symbols), `goal-seal`'s new requirement and its `nosmoke` mutation | 1e44afd | none |
| 3 | Lane D (`worktree-agent-ab4125d36f52451be` 379c8bd, code 6cdda2b, a fast-forward of f9542a9): every enemy's soul drop holds a soul; the station's "Soma: " / "Samus: " prefixes and the castle's "Samus: " gone; Fusion IWRAM 0x03006411-0x03006412 freed (recorded in `R2-ram.md`) | f557526 | none |
| - | The integration: the data version hashes the placement-deciding sources (7.1) | f273e10 | - |
| 4 | Lane SX (`worktree-agent-a20eddbba3644e23f` a48acac, holding this branch's aaa808d): the core X resting low when Soma owns neither Malphas nor Hippogryph (`sox-rest`), the monster's head (sprites outside the room's set count their own graphics slots, `sox-monster-head`), the Omega hurt by every soul once vulnerable (`sox-omega-souls`), `make sox-playtest-mode` | e09f036 | none |
| - | The integration: the mimic's route asks Soma nothing for the climb (7.1) | 99d3853 | - |

**Checked before SX** (VERIFIED, run at f557526; not the batch's suite): `make test-unit` 399 OK (one expected
failure); `make guards` 397 of 397; the goal, drops, foreign and rando checks, **26 of 26 PASS** (3 min 4 s; the names
compared with `--list`'s 26). `--list` has 436 checks. Seed 1's image (`rando-equal`):
89eaf52a4728c38d8c369843bbee31e4452ff0be both ways, unsupported 0.

### 7.1 A seed's code does not name the generator's code

Seed 1's code is **AOF1-Q3qLNtSprtVRMjewNFKKBQA** at f9542a9 and again after D's batch 3, but its placements differ:
`seedspec.json` 9db9aec753160ddb314ca8bfbe385f2d16c015f2 at f9542a9 (6.6), 8b889729c731296c5920256043a06b03ecd485e7 at
f557526 (VERIFIED: `python3 -m tools.rando generate --seed 1` at both trees; D's page records the same 8b889729). The
reason: the data version that the code carries (`tools/rando/gen/data.py`) hashes the generator's version string
(`GENERATOR`, "aof-rando r1.5") and the data files' texts, not the generator's Python files. D's change was to
`tools/rando/gen/fill.py` only (every soul drop a soul), and `GENERATOR` was not bumped, so the code stayed while the
seed moved. Said plainly: **within this repository, between releases, a seed code names the data and the settings,
not the placements; the same code can give a different seed after a change to the generator's code.** The page's
releases are versioned (each release fixes its generator), so a code stays valid against the release that made it.
The mechanism to make code changes change codes is there (`GENERATOR`: "code changes change seeds"); bumping it with
every change to the generator's code is not done here (the lanes' or the coordinating session's call).

**Since f273e10 the data version hashes the placement-deciding code** (the coordinating session's decision,
2026-11-22: "don't rely on people remembering to bump it"). Beside `GENERATOR` and the data files,
`tools/rando/gen/data.py` hashes, as bytes in sorted path order, every `.py` file directly in `tools/rando/gen` and
`tools/rando/logic`, and `tools/world_links.py` (the integration added it to the two directories named: it makes the
seed's links), read from the package's own files (`source_texts()`; the web page ships them, since it imports them;
`Data(texts, sources)` for a caller with its own bytes). Any change to the fill, the logic or the link generator now
changes every seed code, and a code names the same placements within a release. **This replaces the manual
`GENERATOR` bump** (`m14-seedspec.md` 8.4 says so). Unit test `test_rando.TestOutput.test_data_version_hashes_the_sources`
(one changed byte of `fill.py`'s text, in memory, changes the data version and the code's tag; VERIFIED run). The data
version went from 70920092312c29bc (batch 2) to 388a573ca62a2edd at 99d3853, and seed 1's code with it (7.4).

**The climb to the core X (99d3853).** Since SX's batch 3 the core X rests low when Soma owns neither Malphas nor
Hippogryph, so lane GF's `SOMA_CORE_X_CLIMB` requirement on the mimic's route (`hero_req`) was stricter than the game;
on the coordinating session's word it is dropped, and the route keeps its `souls_taken` rule (the way from the mimic
to the Omega needs none of his taken souls). `test_soma_climbs_to_the_core_x` became `test_soma_reaches_the_core_x`:
no `hero_req`, `souls_taken` kept, Soma alone without Malphas and Hippogryph reaches the Flight Controls and the Omega
(not the whole game: the castle's finale still asks more of him elsewhere), Soma with everything and Samus win. Its
breakage `core_x_climb` (the old rule asked again) fails it (VERIFIED run). `m14-goal-station.md` 7 notes it.

### 7.2 The suite (`make test JOBS=10` at 99d3853)

- **400 unit tests OK (one expected failure, 2.6); 439 of 439 emulator checks PASS** in one run (VERIFIED; 22 min 6
  s), judged against `--list` at the same tree: 439 names, each named once by a PASS line (compared name by name), none
  failed, skipped or missing. 439 = 436 + SX's `sox-rest`, `sox-monster-head`, `sox-omega-souls`. 400 = batch 2's 398 +
  D's one + the integration's data-version test.
- After it (VERIFIED, run at 99d3853): lane P's `seeds_held.py 1 40` with the ROMs, **0 of 40 refused**; `make
  guards` 397 of 397.
- **Frame time:** `samus-speed-mars-demo` 84.0 (budget 84) and 6.5 (budget 6.5), still no margin;
  `soma-cost-mars-demo` 8.98 standing, 10.17 walking; `soma-cost` 8.95, 10.25; 60 of 60 game frames each.
- About 18 GB of images deleted after the run. Count lines (`CLAUDE.md`, `tools/README.md`) at 400 and 439.

### 7.3 The images (VERIFIED, built at 99d3853 after the suite)

| Target | SHA-1 | Against batch 2 (6.5) |
|---|---|---|
| `make samus-mode` | **19bcde52c24b317037aa78774fedf3294dc65274** | changed (54a9d842); the same SHA-1 as lane SX's playtest image (`m14-sox.md` 11.1) |
| `make demo` | 86ca91650e59b097d0e2cc4208703d857662912f | changed (6fff0bdb) |
| `make demo-mars` | 7c4f5ffe6a5e00638534d9f287e46f989fb9cc76 | changed (3299228c) |

INFERRED causes, not separated: GA's smoke, D's prefixes and soul drops, SX's three changes. The data version and the
climb change touch only the generator, not the images.

### 7.4 Seed 1

`make rando-bundle`, then `python3 -m tools.rando patch --seed 1` at 99d3853 (VERIFIED, run): code
**`AOF1-8C6LNtSprtVRMrawSFSKBQA`**, data version 388a573ca62a2edd, both heroes beatable; **image
1892b1251e8aadfa8ba03eb6444122bf6a8cfbed** (`build/rando/1/Metroidvania - Aria of Fusion Randomizer
AOF1-8C6LNtSprtVRMrawSFSKBQA.gba`), the same as the suite's `rando-equal` both ways; `seedspec.json`
42b085220d46e832b170718e1cc05989422a3ec1 (a second `generate --seed 1` gives the same bytes), `spoiler.txt`
77ca515eb7f55a85aabb3e7764d6edf21b249201. `patch-report.json`: **unsupported 0**; 88 links, 68 station spots, 73 castle
pickups written, the three candles keep Aria's own thing. The code changed from batch 2's AOF1-Q3qLN... because the data
version now hashes the sources (7.1).

## 8. Batch 4 (2026-11-22): the lead's playtest notes (lanes PC, PA, PB, then SW and CP)

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` 159f680 (R2 batches 1-3 in m1; the lead's directives) | e25467e | none |
| 2 | Lane PC (`worktree-agent-a50182503b2842709` acc9bc6, `m15-playtest-seed.md`): station tank spots name their item's picture (MARS's per-seed writes, `tools/rando/patch/mars.py`), the castle box widths, the elevator ride up moved after the camera is set (one more call in the hook `fusion-resume-sprites`, 0x0800F6B4); checks `seed-station-pictures`, `seed-castle-boxes`, the x-elevators / x-lab / x-back checks judging position and camera (mutation `elev-early`) | b2d721d | none |
| 3 | Lane PA (`worktree-agent-aff513efa0be0b8e3` 5f8c65c, `m15-playtest-castle.md`): the statue dialogue's window and the kept statue's reset (`src/aria/swap.c`), the Soma unit's charge drop on the station only (the castle's Screw Attack freeze), bosses immune to the Screw Attack but the first four, three speed cuts in her collision code, engine symbol `aria_statue_children`; checks `statue-twice-*`, `samus-screw-arc`, `-disc`, `-bosses` | ed5ccbc | `docs/README.md` rows, both kept |
| 4 | Lane PB (`worktree-agent-abd2eb6204be6d267` 059ee06, `m15-playtest-station.md`): `SOMA_OWN_MOVES` (playtest mode or one pool) for the grant, the air slide and the Buer hop; no Winged Skeleton from New on one-pool images; every red soul's box and wall hits break missile blocks; the logic counts 51 red souls for missiles and Missile Gerons; checks `soma-own-moves`, `soma-reds-missile-a`, `-b`, `hatch-turn-mars-demo` | 533752b | `docs/README.md` rows, both kept |

None of the three takes RAM, a patch site, an OBJ tile, a palette row or a save byte (their pages' resource sections;
no `patches.json` or `m3-heroes.md` 6 change in the diff, VERIFIED by reading it). PA reads `REG_IME` once a frame in
`soma_update` while Samus is the hero (the station's main loop runs with it set); PB's code is in the Soma unit's and
the Aria unit's ROM behind existing hooks.

**Checked so far** (VERIFIED, early runs, not the batch's suite):
- At ed5ccbc (PC and PA): `make test-unit` 400 OK; `make guards` 397 of 397; the new and touched checks
  (`seed-station-pictures`, `seed-castle-boxes`, `rando-*`, `samus-screw-*`, `samus-speed-mars-demo`, `soma-walk`,
  `soma-walk-ledge`, `statue-twice-*`, `swap-statue*`, the x-back / x-elevators / x-lab checks of both heroes and
  bases): **25 of 25 PASS** (4 min 14 s at `--jobs 6` under other lanes' load; `soma-walk` passed in it).
  `samus-speed-mars-demo`: her update **80.9** lines (84.0 before PA's cuts; budget 84), the hit pass 6.5.
- At 533752b (PB in): `make test-unit` 401 OK (`test_rando_logic` 33 of 33 with its expected failure); `make guards`
  397 of 397; PB's checks and the ones PA, PB and PC share (`soma-own-moves`, `soma-reds-missile-a`, `-b`,
  `hatch-turn-mars-demo`, `samus-screw-*`, `soma-buer*`, `soma-charge*`, `soma-walk*`, `soma-mode`, `samus-mode`,
  `drops-first-records`, `foreign-swap`, `rando-*`): **21 of 21 PASS**. `--list`: 450 checks.
- **Seed 1 at 533752b:** code **AOF1-prWLNtSprtVRMkxNNlWKBQA** (PB's branch gives the same: PA's and PC's changes are
  outside the hashed sources; PC's MARS writes change the image, not the seed), `seedspec.json`
  576db0a1a8cd88d1d8aa867a6f5eefec6d0c1d94, image (`rando-equal` both ways) 0b1b67e54bbb267981fe3248c585c7dfe4586857,
  unsupported 0.

**Then** (merged after those checks):

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 5 | Lane CP, the compass (`worktree-agent-ad7cb142efc5545d2` 78da23f, `m15-compass.md`): `tools/rando/gen/compass.py` and SeedSpec `compass` (setting on by default), the writer `tools/rando/patch/compass.py` with table `compass` 0x097EC100-0x097EC2FF, the HUD numbers (`src/aria/compass.c` from the doppel-hud hook, `src/soma/hud.c`), check `compass` | 86836f1 | none |
| 6 | Lane PA's page (fd257ed: `m15-playtest-castle.md` 4.1-4.3, its IWRAM follow-ups measured with no clear gain and not committed, both grants given back; and the spike `tools/spikes/pa-castle/iwram_free.py`) | 64fc6e6 | none |
| - | The integration's spike: CP's OBJ tile 0x3F against Samus's frames (8.1) | e5f84b4 | - |
| 7 | Lane SW, swap anywhere (`worktree-agent-a61b940308ff80946` 343ce84, code 579af8e; `m15-swap-anywhere.md`): swap rule 2 "anywhere" as the default; the castle START menu's SWAP (Aria words 0x080477A4, 0x080477A8, 0x080477B8; BG0 tiles 0x1F0-0x1F5, BG1 row 19); Soma's station menu SWAP (one byte of `amenu.c`'s `struct Wk`); Samus's L dialogue Warp / Swap / No (Fusion longjumps 0x08077500, 0x0807ED20); the resume keeping the saved pose and the room-0 fix (`fusion_xing_resume` = 2 in the existing RoomReset hook); the generator's "anywhere"; checks `swap-menu-castle`, `-station`, `-rules`, `-window` | e3b87de | `docs/README.md` rows, both kept |

### 8.1 Where they meet, and the compass's tile 0x3F

- **SW and PA in `src/aria/swap.c`:** SW changes one test (the statue offers the swap unless the rule is "never", so
  under "save rooms" and "anywhere"); PA's window and reset are elsewhere in the file. **SW and PB in
  `src/aria/crossing.c` and `mode.c`**, **SW and CP in `src/soma`** (`amenu.c` and `swapmenu.c` against `hud.c`), and
  **CP and PB in `tools/rando`** merged by themselves (VERIFIED by reading the merged diffs). `TABLES`: asmtables,
  header, drops, castle_goal, goal_fusion, compass.
- **Resources against `R2-ram.md`** (VERIFIED, the diffs read): CP's castle BG0 tiles 0x39-0x3A and cells (6, 3), (7, 3),
  Aria EWRAM 0x0203F2B8-0x0203F2BF (from D's release), station OBJ tiles 0x7B (Soma) and 0x3F (Samus) and one OAM
  entry, seed range 0x097EC100-0x097ECFFF (its table 0x097EC100-0x097EC2FF); SW's three Aria words, two Fusion
  longjumps, the menus' VRAM and the cursor byte: all granted there. SW's five sites overlap no patch of m1, the merged
  tree or the heads of PC, PA, PB and CP (every unit's `patches.json` read at each head). `make guards` 406 of 406
  (397 + SW's 3 Aria words + 2 Fusion longjumps on three bases).
- **OBJ tile 0x3F on the MARS bases** (asked by the coordinating session; CP measured the decomp's frame counts).
  `tools/spikes/integration-r2/compass_tile.py`: New as Samus on the mars image (the compass check's composition, its
  compass entry drawn) and the mars-demo image (`make demo-mars`'s options), then a run of her poses (running both
  ways, standing, running and spin jumps, crouching, the morph ball and out, firing level, up, diagonally with R and L,
  aiming down in the air), and every frame each shown OAM entry's tiles from its shape, size and the 2D mapping
  (DISPCNT bit 6 clear on both). **793 frames on each base: no entry but the compass's own names tile 0x3F**; her
  entries name tiles of 0x00-0x3F up to 0x37 (the legs-bottom row's 0x34-0x37), and the compass entry was drawn on all
  793 frames of the mars run (VERIFIED, run; screenshots looked at for the morph ball and the run). Not covered: wall
  jumps, the Screw Attack, the Space Jump, the Shinespark, hurt and death poses; CP's decomp reading (at most 8 tiles
  from 0x34, so up to 0x3B) covers them, ASSUMED that MARS adds no Samus frame.

### 8.2 The suite (`make test JOBS=10` at e3b87de)

- **409 unit tests OK (one expected failure, 2.6); 455 of 455 emulator checks PASS** in one run (VERIFIED; 23 min 34
  s), judged against `--list` at the same tree: 455 names, each named once by a PASS line (compared name by name), none
  failed, skipped or missing; no tracer timeout. 455 = 439 + PC's 2 + PA's 5 + PB's 4 + CP's 1 + SW's 4.
- After it (VERIFIED, run at e3b87de): `seeds_held.py 1 40` with the ROMs, **0 of 40 refused**.
- **Frame time:** `samus-speed-mars-demo` her update **80.9** lines (budget 84; 84.0 before PA's cuts), the hit pass
  6.5 (budget 6.5); `soma-cost-mars-demo` 9.0 standing (budget 9.5), 10.17 walking; `soma-cost` 8.95, 10.25; 60 of
  60 game frames each.
- About 18 GB of images deleted after the run. Count lines (`CLAUDE.md`, `tools/README.md`) at 409 and 455.

### 8.3 The images (VERIFIED, built at e3b87de after the suite)

| Target | SHA-1 | Against batch 3 (7.3) |
|---|---|---|
| `make samus-mode` | **6cf83e982abe72a18e1b7db0887f9999dcbb0e3e** | changed (19bcde52) |
| `make demo` | f0d209ed2f01847c4f68c298ed75ce94f8cc9939 | changed (86ca9165) |
| `make demo-mars` | 2a3028104d944950121186673afbe2cff3e7ed4e | changed (7c4f5ffe) |

### 8.4 Seed 1

`make rando-bundle`, then `python3 -m tools.rando patch --seed 1` at e3b87de (VERIFIED, run): code
**`AOF1-VX6LNtSprtVRSrVINlGKBQA`**, data version e8c48afd877da176, both heroes beatable, swaps anywhere (rule byte 2);
**image aac8d5c8020a4de98765553d09f9c8b471bc41c1** (`build/rando/1/Metroidvania - Aria of Fusion Randomizer
AOF1-VX6LNtSprtVRSrVINlGKBQA.gba`), the same as the suite's `rando-equal` the build's way and the patcher's way;
`seedspec.json` 99ba97b22b553729b2e56c45955604ae1496422b (a second `generate --seed 1` gives the same bytes),
`spoiler.txt` 4175851d7220c632a86d15991ad3f5ffb030ae75. `patch-report.json`: **unsupported 0**; 88 links, 79 station
spots, 66 castle pickups written, the three candles keep Aria's own thing. The code changed from batch 3's because
PB's, CP's and SW's generator and logic changes are in the hashed sources (7.1).

## 9. Batch 5 (2026-11-22): the follow-ups to the lead's eight answers

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` ba9116e (batch 4 in m1; the lead's eight answers) | 6f7861c | none |
| 2 | Lane PA (`worktree-agent-aff513efa0be0b8e3` 1da52b7; `src/samus/weapons.c`): Aria's bosses immune to the pseudo Screw Attack, the Shinespark and the Speed Booster, and a boss's touch hurts Samus while she screws; `samus-screw-bosses` extended | 56848e2 | none |
| 3 | Lane PB (`worktree-agent-abd2eb6204be6d267` 1ce006f): the Winged Skeleton in the pool (55 red souls; the opening's grant undone only in its own step); the logic's missiles count only the nine red souls that reach a block from every side, the Missile Gerons still all 51 | 05e30cf | none |
| 4 | Lane CP (`worktree-agent-ad7cb142efc5545d2` f6ac1d8): the Underground Cemetery its own compass area (the table's version 2, `src/aria/compass.c`, a step of the `compass` check and its `no-split` mutation) | 4418730 | none |

No `patches.json`, `layout.json` or RAM row changed (VERIFIED, the diff read; `m3-heroes.md` 6 changes only CP's rows
from "proposed" to "granted"). `make guards` 406 of 406.

### 9.1 The suite (`make test JOBS=10` at 4418730)

- **410 unit tests OK (one expected failure, 2.6); 455 of 455 emulator checks PASS** in one run (VERIFIED; 23 min 9 s),
  judged against `--list` at the same tree: 455 names, each named once by a PASS line (compared name by name), none
  failed, skipped or missing. The follow-ups add no check (they extend `samus-screw-bosses` and `compass`).
- After it (VERIFIED, run at 4418730): `seeds_held.py 1 40` with the ROMs, **0 of 40 refused**.
- **Frame time:** `samus-speed-mars-demo` 80.9 (budget 84), hit pass 6.5 (6.5); `soma-cost-mars-demo` 9.05 standing
  (budget 9.5), 10.17 walking; `soma-cost` 8.95, 10.27; 60 of 60 game frames each.
- About 18 GB of images deleted after the run. Count lines (`CLAUDE.md`, `tools/README.md`) at 410 and 455.

### 9.2 The images (VERIFIED, built at 4418730 after the suite)

| Target | SHA-1 | Against batch 4 (8.3) |
|---|---|---|
| `make samus-mode` | **fc0ecc7cfa27c763fba6ea4b3d9948ac1a93440f** | changed (6cf83e98) |
| `make demo` | 24e573d6b5bf9af1df04e5163fddbc17b28ead34 | changed (f0d209ed) |
| `make demo-mars` | 4610a27e2c9e686fa980e22cbe4b4644f7cba066 | changed (2a302810) |

### 9.3 Seed 1

`make rando-bundle`, then `python3 -m tools.rando patch --seed 1` at 4418730 (VERIFIED, run): code
**`AOF1-4K2LNtSprtVRMko1NFaKBQA`** (lane PB's branch gave the same: PA's and CP's follow-ups are outside the hashed
sources), data version 2e13375b40925b09; **image 5cf55388248915fafbb138e1ecb52e114e9aebd2**
(`build/rando/1/Metroidvania - Aria of Fusion Randomizer AOF1-4K2LNtSprtVRMko1NFaKBQA.gba`), the same as the suite's
`rando-equal` both ways; `seedspec.json` a2c23738ce519964f7eb1566857055c9ec154c78 (a second `generate --seed 1` gives the
same bytes), `spoiler.txt` 68b72d6d351d8faba2e115aab72d9e94dbe2097d. `patch-report.json`: **unsupported 0**; 88 links,
71 station spots, 80 castle pickups written, the three candles keep Aria's own thing.

## 10. Batch 6 (2026-11-23): PB's missile rule, R3's W1 and W2

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` 1744ff6 (batch 5 in m1; R3 started lean, W1 and W2) | fe6c940 | none |
| 2 | Lane PB (`worktree-agent-abd2eb6204be6d267` 5d62f2b), the lead's missile rule: the logic's missiles only Bat, Tiny Devil, Disc Armor, Slime and Giant Skeleton; Bomber Armor's bomb acts as a power bomb (reveals missile blocks, breaks none in flight); `soma-reds-missile` tells a revealed block from a broken one (breakage `pbmissile`). The hatch is not reproduced and no fix is in | 5b766ef | none |
| 3 | R3's W1 and W2 (`worktree-agent-a8b37e95efcbd3ba4` 3271ed9, which holds W2's 6170fb3; `m16-web-page.md`, `m16-web-python.md`): `web/` (the page, `about.html` with the credits, the worker `web/worker/rando-worker.js`, `web/py/aof_web.py`), `tools/rando/schema.py` (`python3 -m tools.rando schema`; outside `gen/`, so outside the hashed sources), `tools/web_serve.py`, Pyodide 0.27.8 pinned in `third_party/pyodide/manifest.json` (fetched by `make web-pyodide` into `build/`, not committed), `make web-pack`, `make web-equal`, Makefile targets and `THIRD-PARTY.md` rows | 4c41d63 | none |

No `patches.json`, `layout.json` or RAM row changed (VERIFIED, the diff read). `make guards` 406 of 406.

### 10.1 The suite and the page (VERIFIED, run at 4c41d63)

- **`make test JOBS=10`: 431 unit tests OK (one expected failure, 2.6); 455 of 455 emulator checks PASS** in one run
  (23 min 9 s), judged against `--list` (455 names, each named once by a PASS line, compared name by name; none
  failed, skipped or missing). 431 = 410 + W1's and W2's unit tests. `test_mars_seed`'s pins test, which failed on
  W2's worktree with a linked `.tools/`, passes here, where `.tools` is also a link to the main checkout's (its
  `realpath` comparison resolves both sides alike).
- `seeds_held.py 1 40` with the ROMs: **0 of 40 refused**.
- **`make web-pyodide`:** W2's two downloads (`pyodide-0.27.8.tgz`, `typing_extensions-4.11.0-py3-none-any.whl`) were
  copied from W1/W2's worktree, their SHA-256 equal to the manifest's; `make web-pyodide` then checked the 7 files
  (13,903,999 bytes) and downloaded nothing (0.2 s).
- **`make web-equal`:** **PASS**, seeds 1-3, the worker under Node and the command line give the same images
  (seed 1 c8fcb996, seed 2 5a65d98b, seed 3 761edf5f; seed 2 built from its code); the pack (151 files, zip
  1,054,538 bytes) has no ROM window in its 297 blobs; Python 3.12.7, no native extension; the worker's seed 1 in
  10.9 s (the command line 4.4 s), Node's peak 496 MiB.
- **A trap found:** `make web-pack` (and so `make web-equal`) packed whatever `build/rando/bundle/bundle.json` held;
  it did not rebuild it. The first `make web-equal` here ran on batch 5's bundle and passed with seed 1 11b05a61 on
  both sides, an image of the old code; after `make rando-bundle` it gave c8fcb996, the tree's.
  **Fixed after the batch** (the coordinating session's decision; a Makefile-only commit on 544ffdb): the bundle is a
  file target, `$(RANDO_BUNDLE)` (`build/rando/bundle/bundle.json`), whose prerequisites are its inputs: every file
  of `src`, `tools` (but `tools/spikes`, `tools/tests`, `tools/emu_checks`), `crossings`, `seeds`, `art` and
  `third_party`, `layout.json`, the Makefile and `config.local.env`. Its recipe runs `reloc_aria.py` and the bundle
  build, and removes `bundle.json` if the build fails. `web-pack` and `rando` depend on it, so a bundle is rebuilt only
  when one of its inputs is newer, and never used stale; `rando-bundle` still always rebuilds. VERIFIED (run):
  `make web-equal` rebuilt the bundle once (the Makefile was newer) and PASSED with seed 1 still c8fcb996 (seeds 2 and
  3 5a65d98b, 761edf5f, as before; 1 min 58 s with the rebuild); then `make -n web-pack` lists no rebuild, `make -n -W
  src/kernel/save.c web-pack` lists the rebuild, `make -n -W tools/tests/test_patch.py web-pack` does not, and `make -n
  rando SEED=1` lists none. Not covered: a change outside those inputs (the toolchain, the ROMs, which are checked by
  SHA-1, the MARS base patch, checked by SHA-1) does not rebuild it.
- **Frame time:** `samus-speed-mars-demo` 80.9 (budget 84), hit pass 6.5; `soma-cost-mars-demo` 9.05, 10.17;
  `soma-cost` 8.95, 10.27; 60 of 60 game frames each.
- About 18 GB of images deleted after the run. Count lines (`CLAUDE.md`, `tools/README.md`) at 431 and 455.

### 10.2 The images (VERIFIED, built at 4c41d63 after the suite)

| Target | SHA-1 | Against batch 5 (9.2) |
|---|---|---|
| `make samus-mode` | **41882f825a15d0b5b0d38eaef25849a50befee7f** | changed (fc0ecc7c) |
| `make demo` | eb5f99284e52762d083840b450c0e94d32690bc4 | changed (24e573d6) |
| `make demo-mars` | e1ce13a2629f8488507e86f5c437d620ee441237 | changed (4610a27e) |

### 10.3 Seed 1

`make rando-bundle`, then `python3 -m tools.rando patch --seed 1` at 4c41d63 (VERIFIED, run): code
**`AOF1-4OKLNtSprtVRMk42MFOKBQA`** (lane PB's branch gave the same; W1's and W2's code is outside the hashed sources),
data version 3c06e835a98f8bc6; **image c8fcb99672df7e6e59ed7d6fa0c1cde792e5602d** (`build/rando/1/Metroidvania - Aria
of Fusion Randomizer AOF1-4OKLNtSprtVRMk42MFOKBQA.gba`), the same as the suite's `rando-equal` both ways and as the
worker's under Node (10.1); `seedspec.json` 1c7c6213ad2097825c670d609ff2ff8c96428927 (a second `generate --seed 1`
gives the same bytes), `spoiler.txt` 16cc575d457184fc3a68c3049c22c68cca7c29d9. `patch-report.json`: **unsupported 0**;
88 links, 82 station spots, 68 castle pickups written, the three candles keep Aria's own thing.

## 11. Batch 7 (2026-11-23): the lead's latest playtest and page notes

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` 714599e (batch 6 in m1; the lead's directives) | cd915f6 | none |
| 2 | Lane W1 (`worktree-agent-a8b37e95efcbd3ba4` 7a4bb13): the page's accordions, `heroes.html` (what each hero needs and what works: Killer Mantle, Catoblepas, the air slide, Galamoth and Skula on the station), no mimic or SO-X names, the starting-hero setting hidden; `web/` and tests only | b3df08d | none |
| 3 | Lane D (`worktree-agent-ab4125d36f52451be` aba1b3a): a soul drop left empty gives the enemy's own soul; dropped items get Aria's camera flag, so they no longer follow Samus; `drops-castle` parts H and W, breakage `on-screen` | f070b00 | none |
| 4 | Lane PA (`worktree-agent-aff513efa0be0b8e3` d06650e, `src/samus/weapons.c`): her hits never reach a dying entity or a dying body's part; check `samus-screw-spree` (six rooms), breakages `castle-drop` and `hit-dying` | 67ae705 | none |

No `patches.json`, `layout.json` or RAM row changed (VERIFIED, the diff read). `make guards` 406 of 406.

**The suite** (`make test JOBS=10` at 67ae705, VERIFIED): **438 unit tests OK (one expected failure, 2.6); 456 of 456
emulator checks PASS** in one run (24 min 27 s), judged against `--list` (456 names, each named once by a PASS line,
compared name by name). 456 = 455 + `samus-screw-spree`. `samus-speed-mars-demo` 80.9 (budget 84), hit pass 6.5;
`soma-cost-mars-demo` 9.05, 10.17. About 18 GB of images deleted. Count lines (`CLAUDE.md`, `tools/README.md`) at 438
and 456.

**The page** (VERIFIED): `make web-equal` rebuilt the bundle by itself (its inputs were newer: 10.1's file target) and
PASSED, seeds 1-3 equal under Node and the command line (8956c3f6, a1f9481f, a2775d5b); the pack has no ROM window in
its 298 blobs.

**The images** (VERIFIED, built at 67ae705 after the suite):

| Target | SHA-1 | Against batch 6 (10.2) |
|---|---|---|
| `make samus-mode` | **9a4b4e6575eab07c4f8e2ee27910f51931659f7f** | changed (41882f82) |
| `make demo` | 96569c7aa3878ab1aa7a3fa7e40cf121a2d362ef | changed (eb5f9928) |
| `make demo-mars` | 6ec38b3f0656564c7bc88aed4b7650aa16e0cf3b | changed (e1ce13a2) |

**Seed 1** (`make rando SEED=1` at 67ae705, which used the bundle the page had just rebuilt; VERIFIED): code
**`AOF1-4OKLNtSprtVRMk42MFOKBQA`** and `seedspec.json` 1c7c6213ad2097825c670d609ff2ff8c96428927, both unchanged from
batch 6 (no hashed source changed: D's and PA's changes are the units' and the writer's, W1's the page's); **image
8956c3f6e47145e29abe85a4c133008cf652386e**, the same as `rando-equal` both ways and the worker's; `spoiler.txt`
16cc575d457184fc3a68c3049c22c68cca7c29d9; `patch-report.json` unsupported 0. The image changed with the code (D's drops,
PA's hits), not the placements.

## 12. Batch 8 (2026-11-23): W1's credits, D's pool and suits, P's castle recolour

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` 743d87b (batch 7 in m1; the lead's directives) | 7281043 | none |
| 2 | Lane W1 (`worktree-agent-a8b37e95efcbd3ba4` 743a1e8): the credits section on `index.html` and `heroes.html`, `about.html`'s JonataGuitar entry, the "Read before playing" call-out | a47d811 | none |
| 3 | Lane D (`worktree-agent-ab4125d36f52451be` 7d1fb3d): drop-only items and Aria's own drops in the pool (no "its own drop" left; `_items_first`, `_copies_last`; `aria-drops.json` regenerated); Soma's Varia, heat, cold and Ice-X as Galamoth, Gravity split by room into water (Skula) and lava (Galamoth with Skula), the safe side for 4 rooms; `capabilities.json` regenerated; D's rows of `web/heroes.html`'s station table | 47da9fa | none (`heroes.html` merged by itself: W1's page with D's rows; `test_web` passes on it) |
| 4 | Lane P (`worktree-agent-ac8c69628d8c7bf1a` 6551577): `tools/palette_reencode.py` (needs `DIAMONDSOUL_DIR`, about 6 min, not in the suite), the committed re-encoded `third_party/symphony-of-the-colors/symphony-of-the-colors-v1.0-aof.bps` with its README and a `THIRD-PARTY.md` row, `tools/rando/patch/palette.py` and the cosmetic setting `castle_palette` (carried by the seed code, no placement change), the worker, build and pack wiring, `web_equal.py` building seed 2 with the palette, `CastlePaletteTest` | 236edef | none |

No `patches.json`, `layout.json` or RAM row changed (VERIFIED, the diff read). `make guards` 406 of 406.

**Checked before P** (VERIFIED, at 47da9fa): `make test-unit` 442 OK (one expected failure; `test_web` among them),
the drops, foreign and rando checks 14 of 14, `make web-equal` PASS (seed 1 75a8b341, the code
AOF1-ZpmLNtSprtVRMjAxM1KKBQA, D's).

**The suite** (`make test JOBS=10` at 236edef, VERIFIED): **447 unit tests OK (one expected failure, 2.6); 456 of 456
emulator checks PASS** in one run (25 min), judged against `--list` (456 names, each named once by a PASS line,
compared name by name). `samus-speed-mars-demo` 80.9 (budget 84), hit pass 6.5; `soma-cost-mars-demo` 9.05, 10.17.
About 18 GB of images deleted. Count lines (`CLAUDE.md`, `tools/README.md`) at 447 and 456.

**The page** (VERIFIED): `make web-equal` PASS, seeds 1-3 equal under Node and the command line (329ce5b5; seed 2
80ca7c68 with the palette on, built from its code; seed 3 34bb1158), the pack (154 files) with no ROM window in its
301 blobs.

**The images** (VERIFIED, built at 236edef after the suite): `make samus-mode`
**9a4b4e6575eab07c4f8e2ee27910f51931659f7f**, `make demo` 96569c7aa3878ab1aa7a3fa7e40cf121a2d362ef, `make demo-mars`
6ec38b3f0656564c7bc88aed4b7650aa16e0cf3b: **unchanged from batch 7** (the batch changed the generator, the logic, the
page and a patch-time writer, none of the units' code).

**Seed 1** (VERIFIED, at 236edef; the bundle the page rebuilt):
- Palette off (`make rando SEED=1`): code **`AOF1-qyiLNtSprtVRSjYyM1KKBQA`** (D's and P's generator changes are in the
  hashed sources), image **329ce5b5f89eb446c14d401cf78b27a4350c9b89** (the same as `rando-equal` both ways and the
  worker's), `seedspec.json` ffacac63de42ac1e00a55e361277ec32007184f1, `spoiler.txt`
  9147b5acbbacdcaac7f6f8b2cb1d86ebb61bf41b, unsupported 0.
- Palette on (`python3 -m tools.rando patch --seed 1 --settings` with `{"castle_palette": "symphony"}`): code
  `AOF1-hieLNtSpVkpOLC7JSY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRSjYyM1KKBQA`, image
  **b020245f663b1ed9ce802da3cc379c7f09655c1e** (`build/rando-pal/1/`), `seedspec.json` fb01849b, `spoiler.txt` 327fa424,
  unsupported 0. Its locations and links are the same as the palette-off seed's (VERIFIED, compared): the setting
  places nothing.

## 13. Batch 9 (2026-11-23): W1's wording, D's Hippogryph for struck Speed Booster blocks

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` b808056 (batch 8 in m1; the lead's directives) | 78a6045 | none |
| 2 | Lane W1 (`worktree-agent-a8b37e95efcbd3ba4` 09224cb): the souls-after-the-SA-X note removed, the credit line "and human tested", the Hippogryph line | 79a0ad0 | none |
| 3 | Lane D (`worktree-agent-ab4125d36f52451be` 877ae71): Hippogryph for Speed Booster blocks struck from below (`make_caps.py` `SPEED_ROOMS`, `world.py` `_soma_speed`, `capabilities.json` regenerated); `heroes.html`'s station table with two Speed Booster rows | 4f9d9e1 | `web/heroes.html`'s Hippogryph item: W1's wording with D's "where the station's Speed Booster blocks are above him" and "Black Panther keeps the ones beside him"; D's table rows kept |

**No game code changed:** `git diff --stat` from batch 8 (28cf5b5) to 4f9d9e1 touches no file of `src/` (13 files:
documents, `tools/rando/logic`, tests, `web/`). No full emulator suite (the coordinating session's word).

**Checked at 4f9d9e1** (VERIFIED, run): `make test-unit` **448 OK** (one expected failure; `test_web`'s HeroesPage tests
among them, the station table equal to the logic's); `rando-equal` and `rando-boot` PASS; `make web-equal` PASS
(the bundle rebuilt by its file target; seeds 1-3 fcbf7cae, d25a1c6c with the palette, 1825b636; no ROM window in 301
blobs); `make guards` 406 of 406. The three images are batch 8's (no `src/` change; not rebuilt).

**Seed 1** (`make rando SEED=1` at 4f9d9e1, VERIFIED): code **`AOF1-6GGLNtSprtVRSjFIMVKKBQA`** (lane D's), image
**fcbf7cae5f8f0ee0e8a6a0bf1c064abad46c15ec** (the same as `rando-equal` both ways and the worker's), `seedspec.json`
86c6bf0fa1f138d71f13b681a8aeadad2e1cb6bf, `spoiler.txt` e86e9507cd2ba2b1abbe1d3ef2163e1fdd72c873, unsupported 0.
Count lines (`CLAUDE.md`, `tools/README.md`) at 448 and 456.

## 14. Batch 10 (2026-11-23 and 24): the held work, and the release build

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` d10bd2f (batch 9 in m1; MARS's base patch may be the committed copy) | d732160 | none |
| 2 | Lane X2 (`worktree-agent-a8ea39af334b77c6d` e19952d): W9, no transition-to-transition link (`world_links.py`; `HallwayTest`) | 69533b6 | none |
| 3 | Lane W1 (`worktree-agent-a8b37e95efcbd3ba4` dfd6ead): `web/sw.js`, the page's offline cache, one line in `app.js`; `OfflineUse` | 3590be0 | none |
| 4 | Lane PA (`worktree-agent-aff513efa0be0b8e3` 3873b44): the wrecking ball's 96 px window for her shots (`candles.c`), check `samus-balls-behind-mars-demo`, the logic edge Door_3 to 17 with the Wave Beam | 713e2bf | none |
| 5 | Lane SW (`worktree-agent-a61b940308ff80946` 586e9f9): the swap starts the incoming hero still (`crossing.c` `fusion_resume_swap`); check `swap-menu-moving` | 8cb1e17 | none |
| 6 | Lane D (`worktree-agent-ab4125d36f52451be` b747b9c): station pictures set whoever plays (`pickups.c`); castle canisters show their item, taken by touch (`candles.c` `sm_canister_hit`); `foreign-pictures-swap`, `seed-station-pictures` extended, `foreign-canister` rewritten | 2a7d4b6 | none (`candles.c` with PA's merged by itself) |
| 7 | Lane W2 (`worktree-agent-aaa440554e9e37f48` a491fa4): the release build (`make web-release`, `make web-firefox`), MARS's patcher and base patch committed in `third_party/mars/`, the data version hashing the patcher and the bundle | e415919 | none |
| - | The integration: `foreign-swap` on fixed inputs (14.1) | fdd0cac | - |
| - | The integration: `goal-mimic`'s castle table off the walk (14.1) | 018479f | - |

### 14.1 `foreign-swap` and `goal-mimic`: the cause and the fix

- **The cause is lane D's castle canisters, not batch 9's logic** (VERIFIED, run): `foreign-swap` passes at batch 9's
  4db13c8 and at 8cb1e17 (the merges before D's), and fails from 2a7d4b6 (D's merge) on: Soma's scripted walk from
  00-00 to 00-36 (`demo_world.soma_start_to_statue`) stops in 00-05 at x 215. A run with seed 1's drop locations
  removed from its SeedSpec still failed, so the seed's drops are not it. Since D's change a canister the castle table
  names is its item, taken by touch, and the playtest castle table (`seeds/samus-pickups.json`) puts Missiles in
  00-05's Gravekeeper canister on the walk's lower floor (INFERRED from that and the bisect; the stall itself was not
  traced frame by frame).
- **The fix:** `demo_world.castle_table_off_walk(out)` writes the castle table with every row of the walk's rooms
  (00-00, 00-03, 00-05, 00-36) given back to Aria. `foreign-swap` (`swap_inputs`) uses it and, as asked, **a SeedSpec
  of its own instead of generated seed 1**: no location (every enemy drops Aria's own), the default starts (Level 0;
  Grave Keeper for Soma), swap rule 2, so the first records of New are fixed whatever the generator makes of seed 1.
  VERIFIED: it passes, and `FOREIGN_R2_MUTATE=no-first` fails it (3 problems, as `m14-drops.md` records).
- **`goal-mimic` failed the same way in the suite** (its statue walk, the same table): `goal_station.image` takes a
  castle table, and `goal-mimic` uses the off-walk one. VERIFIED: it passes, `GOAL_MIMIC_MUTATE=statue` still fails
  it at its A1 step after the walk, and all 12 goal checks pass after the change.

### 14.2 The suite and the page (VERIFIED, run)

- **`make test JOBS=10` at fdd0cac: 455 unit tests OK (one expected failure, 2.6); 458 of 459 emulator checks PASS**
  (24 min 7 s), judged against `--list` (459 names, each named once): the one failure was `goal-mimic` (14.1). After
  018479f: `goal-mimic` and `foreign-swap` PASS, and the 12 goal checks PASS (the only checks whose code changed).
  So every one of the 459 has passed on this tree or on fdd0cac with no change to it since. 459 = 456 +
  `samus-balls-behind-mars-demo`, `swap-menu-moving`, `foreign-pictures-swap`. `samus-speed-mars-demo` 80.9 (budget
  84), hit pass 6.5; `soma-cost-mars-demo` 9.05, 10.17. About 18 GB of images deleted. Count lines (`CLAUDE.md`,
  `tools/README.md`) at 455 and 459.
- `make guards` 406 of 406. `make web-equal` PASS (seeds 1-3: 7028d270, d8c591eb with the palette, f5cfa973). **`make
  web-firefox` PASS**: Firefox 160 headless builds seed 1 in 12.7 s, SHA-1 7028d270, the command line's.
- **The release (`make web-release` at 018479f, a clean tree):** folder **`build/web/release/49a8`** (the data tag),
  23 files, **23.6 MB**; zip **`build/web/release/aria-of-fusion-web-49a8.zip`**, 15.1 MB; the largest file
  `pyodide/pyodide.asm.wasm` (10.1 MB); no ROM window in our files (1725 blobs), Pyodide's windows reported.
- **`rando-equal`'s seed code is not the release's**, by W2's design: the data version now hashes the bundle file,
  and the check's own bundle differs from `build/rando/bundle/bundle.json` only in its `romscan` marker ("not scanned
  (a check's bundle: never ship it)"; VERIFIED, the two compared), so the suite's seed 1 is AOF1-BLuLN... (8ec25e19)
  and the release's AOF1-PcmLN... (7028d270). Both are equal across their own two ways.

### 14.3 The images and seed 1 (VERIFIED, built at 018479f)

| Target | SHA-1 | Against batch 8 (12) |
|---|---|---|
| `make samus-mode` | **1f787b887960a84b6560b99c3005fac26ee71512** | changed (9a4b4e65) |
| `make demo` | 7c5cede7f0918b07aa25964c1f97408bb8bf6024 | changed (96569c7a) |
| `make demo-mars` | f648676d772a31771888e9e91835a44eb4f49805 | changed (6ec38b3f) |

Seed 1 (`make rando SEED=1`, on the scanned bundle the release ships): code **`AOF1-PcmLNtSprtVRMrFMtFCKBQA`**, data
version 49a8622bdfdb97d2, image **7028d2705d0102e8f354aff8e3672f1dbd54c76c** (the worker's under Node and Firefox
too), `seedspec.json` c972131fc533dfa81fc5f1009a38605cdc839454, `spoiler.txt` ea00ec802065a681d38abea59c2d0f635d58b242,
unsupported 0.

## 15. Batch 11 (2026-11-24): the lead's notes of 2026-11-24

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` 5e8f972 (batch 10 in m1; the lead's directives) | 1af8ecc | none |
| 2 | Lane PA (`worktree-agent-aff513efa0be0b8e3` 628a77d, `weapons.c`): parts whose body's slot is empty are no longer hit; check `samus-skull-bones` | 27f2c1e | none |
| 3 | Lane PB (`worktree-agent-abd2eb6204be6d267` 278f0ff): Giant Ghost needs Skula under water (`combat.c`; the logic's `_soma_water`, `capabilities.json` regenerated); `soma-fixes-1118`'s wet step | 797bac2 | none |
| 4 | Lane D (`worktree-agent-ab4125d36f52451be` 04b8a91): the Infant Metroid's palette 1 (`samus_pickups.py`), check `foreign-metroid`; the compass writer counting keycards, Metroids and the ten castle canisters. D's branch predates 14.1: the integration's fixed `foreign-swap` and `goal-mimic` are kept (VERIFIED, read after the merge) | fb7e119 | none |
| 5 | Lane SW (`worktree-agent-a61b940308ff80946` 6547287): pad swaps skip the jingle; both heroes healed at statues and recharge pads (`aria_heal_other`; check `swap-heal`; `swap-statue` step E changed); L+R held 60 frames swaps (check `swap-lr`; Fusion EWRAM 0x020334FB; a marked call in `doppel.s`) | bef22ea | none |
| 6 | Lane W1 (`worktree-agent-a8b37e95efcbd3ba4` f7c034f): `heroes.html` explains Samus's ability toggles in the castle | ada384d | none |
| - | The integration: `heroes.html`'s swap rules gain "Or hold L and R together for a second." (`test_web` passes) | 4b5c7a0 | - |

No `patches.json` or `layout.json` change; `make guards` 406 of 406.

**The suite** (`make test JOBS=10` at 4b5c7a0, VERIFIED): **456 unit tests OK (one expected failure, 2.6); 463 of 463
emulator checks PASS** in one run (24 min 45 s), judged against `--list` (463 names, each named once by a PASS line).
463 = 459 + `samus-skull-bones`, `foreign-metroid`, `swap-heal`, `swap-lr`. `samus-speed-mars-demo` 80.9 (budget 84),
hit pass 6.5; `soma-cost-mars-demo` 9.03, 10.18. About 18 GB of images deleted. Count lines (`CLAUDE.md`,
`tools/README.md`) at 456 and 463.

**The page** (VERIFIED): `make web-equal` PASS (seeds 1-3: ab37e455, c5654aeb with the palette, 98860c0d); `make
web-firefox` PASS (Firefox 160 headless, seed 1 in 12.5 s, ab37e455, the command line's). **The release** (`make
web-release` at 4b5c7a0, a clean tree): folder **`build/web/release/7139`**, 23 files, 23.6 MB; zip
**`build/web/release/aria-of-fusion-web-7139.zip`**, 15.1 MB; no ROM window in our files (1728 blobs).

**The images** (VERIFIED, built at 4b5c7a0): `make samus-mode` **7e940a39879238e818b7bf07e5b38a6fb872e95c**, `make
demo` 8d38176c96630987f129c4b563c26a165b7bb676, `make demo-mars` ec7eabfc4db784187a272ad9dea0230e5dc57049 (all changed
from batch 10).

**Seed 1** (`make rando SEED=1` on the release's bundle): code **`AOF1-qZqLNtSprtVRMjc0tlSKBQA`**, data version
7139e93512246d36, image **ab37e45501f4e174792395e3dd7744a97641f70e** (the worker's under Node and Firefox too),
`seedspec.json` 7842b14dcb112d02790ab9e0a0d75c4137861e70, `spoiler.txt` 7c852d6be0dd8832edcfbb3c1771e9b4e1829062,
unsupported 0.

## 16. Batch 12 (2026-11-24): the service worker v2, and a page-only rebuild of release 7139

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` a68dc28 (batch 11 in m1) | 10f8ed8 | none |
| 2 | Lane W1 (`worktree-agent-a8b37e95efcbd3ba4` 3345e2c): `web/sw.js` v2 (the lead's dev site's links all failed: Pages' pretty-URL 308 redirects were cached and served to page loads, which Chromium refuses); `make web-firefox` with a Pages-like server and a link walk (breakage `WEB_FIREFOX_MUTATE=sw-v1`); a unit test | 5ae22bb | none |
| - | The integration: `web_release.py`'s rule for a folder already there (below) | 22ff206 | - |

**No game code and no generator:** `git diff --stat 59bfc10` to 5ae22bb touches only `docs/`, `tools/tests/test_web.py`,
`tools/web_firefox.py` and `web/sw.js` (VERIFIED); no emulator suite (the coordinating session's word).

**The release rule (22ff206).** `make web-release` writes `build/web/release/<data tag>/`; with a release already
there it refused unless the data version and the code bundle were the same. Now `pack_differs()` compares the
release.json already in the folder with the new one by the data version, the code bundle's SHA-256 and the packed
Python (`py/aof-py.zip`, by its SHA-256): when all three are the same the folder is rebuilt and the page's changed
files are printed; otherwise the release is refused as before, naming what differs. Unit test
`test_web.ReleaseRule` (page files only: allowed; each of the three changed: refused).

**Checked** (VERIFIED, run at 22ff206): `make test-unit` **459 OK** (one expected failure); `make web-equal` PASS, data
version 7139e93512246d36 unchanged, seeds 1-3 ab37e455, c5654aeb, 98860c0d as in batch 11; `make web-release` rebuilt
7139 over the release of 4b5c7a0, "the same pack; the page's files changed: py/pack.json, site.js, source.zip, sw.js";
`make web-firefox` PASS on it (the link walk under the Pages-like server with the service worker active: 10 steps,
all followed; seed 1 ab37e455, the command line's).

**The release:** folder `build/web/release/7139` (23 files, 23.6 MB), zip **`build/web/release/aria-of-fusion-web-7139.zip`**,
15,114,446 bytes (15.1 MB). **After uploading:** open `.../7139/`, wait a few seconds and reload once (the new service
worker takes over); if a link still fails, clear the site's data once.

Count lines (`CLAUDE.md`, `tools/README.md`) at 459 and 463.

## 17. Batch 13 (2026-11-24 to 26): PB's height fix

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` b91df0d (batch 12 in m1; the lead's directives) | 2a9655d | none |
| 2 | Lane PB (`worktree-agent-abd2eb6204be6d267` 4683afc): Soma's heights from Randovania's coordinates (`tools/rando/logic/make_heights.py`, build-time, reading `ref/randovania`), `capabilities.json` regenerated, `world.py` `_soma_height` (33 edges Samus-only, 63 needing flight, the elevator rooms' 44 left as they were), Giant Ghost's water rule | 46c0037 | none |
| 3 | `m1/crossing-prototype` 183999e (two directive entries) | 82f67c1 | none |

The first suite of this batch stopped on an expired session token before it ran; this is the re-run. No `src/` file
changed since batch 12 (VERIFIED, `git diff --name-only dd138fc 82f67c1 -- src/` empty).

**Checked at 82f67c1** (VERIFIED, run):
- `make test JOBS=10`: **461 unit tests OK (one expected failure, 2.6); 463 of 463 emulator checks PASS** in one run
  (32 min 28 s, other lanes on the machine), judged against `--list` (463 names, each named once by a PASS line).
  `samus-speed-mars-demo` 80.9 (budget 84), hit pass 6.5; `soma-cost-mars-demo` 9.03, 10.18. About 18 GB of images
  deleted after the run.
- Seeds 1-40 with the default settings: all 40 generated and beatable from every start (the generator's own report).
- `make guards` 406 of 406. `make web-equal` PASS (data version 265e25a3fa1e6795; seeds 1-3 91bedc0a, 86b1dde2 with
  the palette, a1fbf8a2). `make web-firefox` PASS on the new release (the link walk under the Pages-like server: 10
  steps, all followed; seed 1 91bedc0a, the command line's).
- **The images are batch 11's**, unchanged (no `src/` change): `make samus-mode`
  7e940a39879238e818b7bf07e5b38a6fb872e95c, `make demo` 8d38176c96630987f129c4b563c26a165b7bb676, `make demo-mars`
  ec7eabfc4db784187a272ad9dea0230e5dc57049.
- **Seed 1** (`make rando SEED=1` on the release's bundle): code **`AOF1-sKyLNtSprtVRMjIzTVWKBQA`**, image
  **91bedc0a92a81e550f7251099f369b59f369471e**, `seedspec.json` d503de3bd46d29f94483c59d8ae91037088b6118, `spoiler.txt`
  1f2eac8694f435425d9b16e51051194f3cefdb6c, unsupported 0. Lane PB's branch named seed 1 AOF1-eJuLN...: the data version
  hashes the bundle file (W2's design, 14.2), and the bundle differs between the two trees, so the code differs.
- **The release** (`make web-release` at 82f67c1): a new data version, folder `build/web/release/265e` (23 files,
  23.7 MB); zip copied to **`build/playtest/aria-of-fusion-web-265e.zip`**, 15,142,857 bytes (15.1 MB), SHA-1
  777573f7e4102210314d4e4203ebc2b5149fe4b4.

Count lines (`CLAUDE.md`, `tools/README.md`) at 461 and 463.

## 18. Batch 14 (2026-11-26): the lead's notes of 2026-11-26, the warps, the ship and the candles

Lane I merged the batch's lanes (rows 1-14) and ran the suite: 24 emulator checks failed. Lane I2 took over from its
branch, merged the three fixes (rows 16-18), made three check-side fixes of its own (18.1) and ran everything again.

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | Lane PB 8b9f1c7: Soma on the station: Bomber Armor, the Core-X grab (`soma-core-reach`), the bat's gaps (`soma-bat-gap`), hurt in water (`soma-water-hurt`) | 4d366f8 | none |
| 2 | Lane SX 7cb1646: the Mimic Soma (`soma-sax-mimic`), the bosses' sector weaknesses, Ridley's grab (`soma-ridley-wall`); `m14-sox.md` 13, the playtest pair rebuilt | 226eb07 | `tools/emu_checks/soma_boss.py`: PB's `corereach` and SX's `ridleywall` mutations and both checks kept |
| 3 | Lane PA 4a850a1: the ceiling spikes (130729f), the stairs, the stormy towers' sky (0254d12, `soma-stormy-sky`), the frozen golem written up | b3b5473 | none |
| 4 | Lane D 4501877: the fill's weights (EARLY_WEIGHT); the compass counts by what a spot holds | db7d4f6 | none |
| 5 | Lane PC 94f590e: the Charged Swing's canister whole, the Charge Core-X's graphics kept, no half canisters (`seed-canister-slots`) | 5ca2de2 | `docs/README.md`: two index rows edited by both sides; both edits kept |
| 6 | Lane X2 1ca0b3f: the Underground Cemetery an area of its own in the shuffle (`cem-07-13-left`, `cem-07-10-right` appended; `x-cemetery-samus`, `x-cemetery-soma`) | ade2ce1 | none |
| 7 | Lane W1 7368369: How to play explains the compass, the travel between the worlds and the warps | be102ce | none |
| 8 | Lane GA e2d0a1a: the station's books (`goal-books-station-mars-demo`), missiles on Graham's core (`samus-graham-core-mars-demo`), Chaos's orbs (`samus-chaos-orbs-mars-demo`), the statues' locks | 1cbd7e3 | none |
| 9 | Lane SW 526ab29: a swap keeps the room's broken blocks (754438a, 5ed38e5; `swap-blocks`), Samus's warp keeps no motion (20ac12f), the warps to start (`warp-start`; `kernel_warp_entry`, `layout.json` `front_end.local_warp` 0x7FFB) | 307f1f5 | none |
| 10 | Lane W1 b8a087a: How to play says a warp to start loses everything since the last save | 4869033 | none |
| 11 | Lane GA bfc0d0f: Samus's castle hit pass: a shot reaches what its own Fusion box meets (Chaos's phase-2 orbs; `samus-chaos2-orbs-mars-demo`) | 517e15d | none |
| 12 | Lane X2 0ae70ae (b350d7c, the ship in 05-07, and world row bit 4 `KERNEL_WORLD_LANDED`; the `ship-garden-*` checks, eight) | 0f92133 | none |
| 13 | Lane D b4eae1e: the castle's three candles as room pickups, flags 160-162 (`rando-candles`) | bc1e211 | none |
| 14 | Lane D2 6a36b44 (contains b4eae1e): any thing at the candles (`compose.ARIA_ONLY` gone, `samus_pickups.rom_pickups` adds flags 160-162), the Arena candle judged in play; brings `m1` 6d7bbc3 (a directives entry) | 68b2753 | none |
| 15 | Lane I's branch (`worktree-agent-ad696af453b9874aa` 68b2753, rows 1-14) into `m1/crossing-prototype` 2e4a7b3 (four directive entries since) | 3c407e2 | none |
| 16 | Lane PB (`worktree-agent-abd2eb6204be6d267` d85a426): `soma-faults` (both bases) expects Bomber Armor's 50 MP on the station; `soma-boss-wide` waits for the boiler's pad and closes its message first (`boiler_pad`; spike `wide_free.py`). Checks only | 102827e | none (`soma_boss.py` merged by itself) |
| 17 | Lane SW (`worktree-agent-a61b940308ff80946` 79d897b over 7bff04e): `_common.handover_row` takes only the complete hand-over token (the id and its check byte) and records the words caught mid-store; used by `x_crossings` and `aria_bounds`; unit test `test_handover_token.py`. Checks only | 5297512 | none (`x_crossings.py` merged by itself) |
| 18 | Lane D2 (`worktree-agent-a4125840546de4d48` 5dba866 over 6a36b44): `compass.py` `lists()` leaves out a candle whose entity in a `--seed-tables` image is no room pickup (`CompassTableTest.test_candles`, breakage `COMPASS_MUTATE=candles-refused`); `TestWeights` at half a sphere. A new data version | 51fdded | none (`test_rando.py` merged by itself) |
| - | The integration: `CandlesTest` and `TestWeights` on the merged tree (18.1) | c35f9a1 | - |
| - | The integration: `rando-candles` waits for the last room change before the next request (18.1) | 5e5133d | - |

**Where the lanes meet** (lane I, VERIFIED, read against `R2-ram.md` and the diffs):
- SW claims no new patch site, RAM, OBJ tile or palette row; its diff agrees: no `patches.json` changed, `blocks.c`
  uses Fusion's own `gNeverReformBlocks` (EWRAM 0x02036000) and `gDecompBg0Map` (0x02029000) as scratch, called from
  the existing room-load hook in `hooks.s`; the new local index 0x7FFB is taken by nothing else in `layout.json`.
- X2's EWRAM 0x0203F2A8-0x0203F2B7 ends just below CP's compass (0x0203F2B8-0x0203F2BF); no other `src/` or `tools/`
  name falls in 0x0203F2A0-0x0203F2B7. The compass's palette row 13 is a BG row; X2's rows 12-13 are OBJ rows in 05-07.
  World row bit 4 is used by nothing else (`grep` of `KERNEL_WORLD_` and `+0x2A0`).
- D's candle flags 160-162: no other unit or tool names a pickup flag in 160-191; D's `compose.py` refuses a candle flag
  that is a vanilla pickup's.
- GA's `weapons.c` change adds no RAM.
- Rows 16-18 change no `src/` file, no `patches.json` and no `layout.json` (lane I2, VERIFIED, each merge's diff).

### 18.1 Lane I's 24 failures, and three check-side fixes on the merged tree

- **Lane I's 24 failures all PASS** in this run (VERIFIED, matched by name): the 20 that stopped at the build on
  "seed tables: compass: aria.loc.item_75 ... is not a room pickup of the castle" (`drops-castle`,
  `drops-first-records`, `foreign-boxes`, `foreign-canister`, `foreign-canister-break`, `foreign-drains`,
  `foreign-keycards`, `foreign-metroid`, `foreign-pictures`, `foreign-pictures-swap`, `foreign-swing`,
  `goal-destruct`, `goal-flight`, `goal-gomode`, `goal-metroid-text`, `goal-mimic`, `goal-way-back`,
  `samus-screw-spree`, `soma-stormy-sky`, `swap-menu-window`; D2's fix), `soma-faults`, `soma-faults-mars-demo` and
  `soma-boss-wide` (PB's), `x-tubes-samus-mars-demo` (SW's).
- **The data version moved, and three tests hung on seed 1 or on six seeds.** D2's change to
  `tools/rando/patch/compass.py` is a hashed source, so the merged tree's data version (8be8e7d7 without a bundle,
  c6e1090b with the release's) reshuffles every seed against both lane I's tree and D2's (INFERRED from
  `rando/gen/data.py`'s hash; the seeds themselves VERIFIED, run). Seed 1 now holds the Combat Knife, the Cockatrice
  soul and the Charged Swing at the three candles (03-28, 07-25, 08-06).
  - `test_patch.CandlesTest` (2 errors, `StopIteration`): its `spec()` swaps the charged swing onto
    `aria.loc.item_75` from a spot outside the candles, and seed 1 already holds it there. **Fix (c35f9a1):** a
    candle that already holds the wanted kind is left as it is (two lines). `CandlesTest` 4 of 4 OK.
  - `test_rando.TestWeights.test_earlier` (failed): over seeds 1-6 the margin was 0.10 with the weights; with
    `AOF_RANDO_MUTATE=weights_off` it was 0.79, beam 0.83, so the test would have **passed without the weights**.
    Measured at this data version (a scratch script with the test's metric, VERIFIED, run): seeds 1-40 give a margin
    of 1.75 with the weights; every twelve-seed window of 1-40 has 1.08 or more, beam 0.50 or less; seeds 1-12
    without the weights 0.45, beam 1.08. **Fix (c35f9a1; the margin's threshold the coordinating session's):** seeds
    1-12, a margin of 0.75, the beam's threshold (1) as it was. It passes (1.08, beam 0.17); under `weights_off` it
    fails on the beam (1.08) and, with the beam's assertion recorded instead of raised, on the margin itself (2.75
    against 3.20, 0.45). The test takes about 85 s alone.
  - `rando-candles` (failed in the suite and alone): seed 1 now puts a soul canister at 07-25. The check finds a
    canister before its room is entered and does not take it, so it wrote the Arena's request (08-06) while Aria's
    menu was still 8, the 07-25 room change running (VERIFIED, run with each request's state logged): Soma went to
    11-02, then to 08-06 with the camera held at 72, and the Charged Swing never came into view. Lane I's and D2's
    seed 1 held things taken at 07-25 (Burtgang, a Missile Tank), and the take ran frames enough (INFERRED). Not a
    game fault. **Fix (5e5133d):** before each request the check waits (at most 600 frames) while `A_MENU` is 8; it
    took one frame. VERIFIED, run: PASS (the Combat Knife taken at 03-28, the canister at 07-25, the Charged Swing at
    08-06 with the camera at 696, taken); `PATCH_MUTATE=candles-kept` fails (none of the three found);
    `AOF_TEST_MUTATE=check:candles-no-scene` fails at 08-06 only (entered, the camera at 0), the documented cause.
    `rando-equal`, `rando-boot` and `rando-candles` PASS at 5e5133d.

### 18.2 Checked (VERIFIED, run)

- `make test-unit` at 5e5133d: **475 tests OK (one expected failure, 2.6)**. Before c35f9a1: 475 run, 1 failure and
  2 errors (18.1).
- `make test-emu JOBS=10` at 51fdded (the merges; c35f9a1 and 5e5133d change only `tools/tests/` and
  `rando_candles`): **486 of 487 emulator checks PASS** in one run (24 min 14 s), judged against `--list` (487
  names, each named once, no SKIP); the one FAIL `rando-candles`, PASS at 5e5133d (18.1). 487 = 463 + 24:
  `goal-books-station-mars-demo`, `rando-candles`, `samus-chaos-orbs-mars-demo`, `samus-chaos2-orbs-mars-demo`,
  `samus-graham-core-mars-demo`, `seed-canister-slots`, the eight `ship-garden-*`, `soma-bat-gap`, `soma-core-reach`,
  `soma-ridley-wall`, `soma-sax-mimic`, `soma-stormy-sky`, `soma-water-hurt`, `swap-blocks`, `warp-start`,
  `x-cemetery-samus`, `x-cemetery-soma`; none removed. `samus-speed-mars-demo` 79.1 (budget 84), hit pass 4.5;
  `soma-cost-mars-demo` 9.07, 10.22. About 20 GB of images deleted after the run.
- `make guards` 406 of 406.
- `make web-equal` PASS (data version c6e1090bbfa989b1; seeds 1-3 9d41bddf, 8b889b92 from its code, 065b3157).
  `make web-firefox` PASS on the release (the link walk under the Pages-like server with the service worker
  active: 10 steps, all followed; Firefox 160 headless, seed 1 in 12.8 s, 9d41bddf, the command line's).
- Seeds 1-40 with the default settings and the release's bundle: all 40 generated and beatable from both starts
  (the generator's own report).
- **The images** (built at 5e5133d; all changed from batch 13): `make samus-mode`
  **a9e6cbd474046f3972ab840a601873177e393e60**, `make demo` 6d9fd387d63f80af0e8d57a3a10db76cc6e348ee, `make demo-mars`
  86395053c942cbbebf8cb51d426335cdb201b85f. The samus-mode image zipped for playtest:
  `build/playtest/aria-of-fusion-samus-mode-b14.zip`, 9,370,717 bytes, SHA-1
  250ec1ce63819841de4c7bf6746efc714299690e.
- **Seed 1** (`make rando SEED=1` on the release's bundle): code **`AOF1-XV2LNtSprtVRSjZLNVSKBQA`**, image
  **9d41bddfcf15e43d48769bbd095fd2665c76166e** (the worker's under Node and Firefox too), `seedspec.json`
  031cb0aa8eabe821afc28e0f3a868c4f647bc117, `spoiler.txt` a2f0b6cc3bc9c831124a0933de6953912791fc9f, unsupported 0.
- **The release** (`make web-release` at 5e5133d, a clean tree): a new data version, folder
  **`build/web/release/c6e1`** (23 files, 23.9 MB); no ROM window in our files (1780 blobs), Pyodide's windows
  reported; zip copied to **`build/playtest/aria-of-fusion-web-c6e1.zip`**, 15,349,506 bytes (15.3 MB), SHA-1
  0364c86aa5f821913000ba704746afc38f79d510.

Count lines (`CLAUDE.md`, `tools/README.md`) at 475 and 487.

## 19. Batch 15 (2026-11-26): Hammer in the Garden, the canisters' breaks, the bosses' resistances, the bat in passages

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | `m1/crossing-prototype` c6d6363 (batch 14 in m1, e8ab143; the lead's directives since) | f20fc8e | none |
| 2 | Lane HD (`worktree-agent-aad54f5c944cc015e` 9ffe802), with lane X2's 6f0aa2c (and dd0965a, its spike): Hammer in 05-07 with his endgame shop (Aria's special object 0x20, scene 26, made by `ship.c` with flags 0x20 and 0x2E set for that call only; patch `hammer-shop-pool` 0x080673C8 selling pool 2 there; checks `hammer-garden-samus`, `hammer-garden-soma`, `hammer-pool`); his lines the lead's (`text/hammer-garden.txt`, `tools/hammer_text.py`, `src/aria/text.c` through `goal-text`, whose define is now `AOF_ARIA_TEXT`, the goal or the ship; the Makefile's dependency on `text/`; checks `hammer-text-samus`, `-soma`, `-00`, `-books`; `test_hammer_text.py`) | c8a8642 | none |
| 3 | Lane PC (`worktree-agent-a50182503b2842709` 60fea4e over 9663243): the Charged Swing's canister breaks open with no soul; soul canisters break in the rooms with no free slot too, in the message box's two slots (`seed-swing-break`, `seed-soul-break`; `soma-canisters`' expectation) | 7465ac5 | none |
| 4 | Lane SX (`worktree-agent-a20eddbba3644e23f` 9842bff over 0a8a020): the bosses' resistances by sector, Yakuza resisting nothing; Yakuza's fire hit effect drawn in Main Deck room 86 in OBJ tiles 0x148-0x15F and 0x168-0x17F with row 13, written back from `sCommonSpritesGfx` (`soma-yakuza-fx`; the elements checks updated) | 1cf36bd | none (`docs/design/m3-heroes.md`, `tools/README.md` merged by themselves) |
| 5 | Lane PB (`worktree-agent-abd2eb6204be6d267` edb2c68): Mandragora and Bomber Armor end a slide under a one-block ceiling; the bat's small body in one-block passages; wet passages need Skula in the logic (`capabilities.json` regenerated; `soma-mandragora-s2-mars`, `soma-bat-passage-mars`; one test in `test_rando_logic.py`) | 253f5b0 | none (`docs/README.md`, `tools/README.md` merged by themselves) |
| - | The integration: Hammer's line with the lead's punctuation (19.1) | 403fae6 | - |

**No conflict at all.** The `src/soma` files the four lanes share (PC's `pickups.c`, PB's `soma.c` and `combat.c`, SX's
`elemfx.c` and `elements.c`) and the two indexes were merged by git; the merged rows of `docs/README.md`,
`tools/README.md` and `m3-heroes.md` section 6 hold both sides (VERIFIED, read after the merges), and the images build
and pass (19.2).

**Where the lanes meet** (VERIFIED, read in the diffs and `m3-heroes.md` 6, unless marked):
- No lane but HD adds a patch site (`hammer-shop-pool`, 0x080673C8; `make guards` 407 = 406 + 1). No lane claims new
  RAM: HD uses bit 0x10 of X2's `aria_ship_state` +4 and reads and sets Aria's own event flags (gEwramData+0x33C)
  for its one call; the `src/soma` diffs name no new fixed RAM address.
- OBJ graphics: HD's Hammer is Aria's (castle, 05-07: slots 6-7, tiles 0x110-0x11F and 0x190-0x19F, row 11), apart
  from X2's ship (slots 8-9, rows 12-13). SX's Yakuza effect (station, Main Deck room 86: tiles 0x148-0x17F, row 13,
  the common sprites' tiles) and PC's breaks in rooms with no free slot (the message box's two graphics slots and
  their rows) are both Fusion's. A break needs a canister and the effect a live Yakuza; room 86's one pickup is the
  Space Jump spot left by Yakuza's death, so the two do not meet there (INFERRED; Randovania's Fusion graph names that
  one pickup in "Yakuza Arena").

### 19.1 Hammer's line with the lead's punctuation (403fae6)

The lead (relayed by the coordinating session, m1's directive "Hammer's line, punctuation"): a period at the end of
the first box and a capital "No". `text/hammer-garden.txt` now holds "Hey there! / That's a fancy ship / ya got
there." and "No wonder yer so popular / with the ladies!"; `test_hammer_text`'s `LEAD` and `m14-ship-garden.md` 8 and
8.3 follow (the file's header names no directive, so it is unchanged). VERIFIED, run: `python3 tools/hammer_text.py
check` fits (69 and 130 px, as before); `test_hammer_text` 16 OK; `hammer-text-samus`, `-soma` and `-00` PASS, both
pages looked at. The first full run had started on 253f5b0; it was stopped about five minutes in, on the coordinating
session's word, and the run below is the whole run again on 403fae6.

### 19.2 Checked (VERIFIED, run at 403fae6)

- `make test-unit`: **492 tests OK (one expected failure, 2.6)**; 492 = 475 + `test_hammer_text.py`'s 16 + PB's one.
- `make test-emu JOBS=10`: **499 of 499 emulator checks PASS** in one run (23 min 26 s), judged against `--list` (499
  names, each named once by a PASS line, no SKIP). 499 = 487 + `hammer-garden-samus`, `hammer-garden-soma`,
  `hammer-pool`, `hammer-text-00`, `hammer-text-books`, `hammer-text-samus`, `hammer-text-soma`, `seed-soul-break`,
  `seed-swing-break`, `soma-bat-passage-mars`, `soma-mandragora-s2-mars`, `soma-yakuza-fx`; none removed.
  `samus-speed-mars-demo` 79.1 (budget 84), hit pass 4.5; `soma-cost-mars-demo` 9.08, 10.22. About 20 GB of images
  deleted after the run.
- `make guards` 407 of 407.
- `make web-equal` PASS (data version 344bdc01f5aded68; seeds 1-3 71b5d76f, 60a3e18e from its code, 9c35dca9). `make
  web-firefox` PASS on the release (the link walk under the Pages-like server with the service worker active: 10
  steps, all followed; Firefox 160 headless, seed 1 in 12.8 s, 71b5d76f, the command line's).
- Seeds 1-40 with the default settings and the release's bundle: all 40 generated and beatable from both starts
  (the generator's own report).
- **Seed 1** (`make rando SEED=1` on the release's bundle): code **`AOF1-q82LNtSprtVRMjYxSVKKBQA`**, image
  **71b5d76f2bbc819b837e3fd89b8848f5807d8f1a** (the worker's under Node and Firefox too), `seedspec.json`
  47618c2986d227ba428585d541d9723d48c6ce83, `spoiler.txt` dee82ef2db26648ca20d18d080b1343b6eea2bbf, unsupported 0.
- **The release** (`make web-release` at 403fae6, a clean tree): a new data version, folder
  **`build/web/release/344b`** (23 files, 24.0 MB); no ROM window in our files (1794 blobs), Pyodide's windows
  reported; zip copied to **`build/playtest/aria-of-fusion-web-344b.zip`**, 15,425,043 bytes (15.4 MB), SHA-1
  13eea65394e8b02c6c1ab5bbee77dab6be3711d3.

### 19.3 The images, and which merge changed each (VERIFIED, built)

| Built at | `make samus-mode` | `make demo` | `make demo-mars` |
|---|---|---|---|
| f20fc8e (m1; batch 14's) | a9e6cbd4 | 6d9fd387 | 86395053 |
| c8a8642 (HD) | dac59f5a | 6d9fd387 | 86395053 |
| 7465ac5 (PC) | 5ba86a5c | 6d9fd387 | 86395053 |
| 1cf36bd (SX) | d4a8832c | 58200dad | d587b7bc |
| 253f5b0 (PB) | f7f06070 | 7c6f724a | 0ab643ee |
| **403fae6 (the text)** | **f803642b3fd5091b9efa3d3c2333625506fd5878** | **7c6f724af4343cef2d796070f86ee6653a8903b1** | **0ab643ee3ebf3aba8906c9c544d11c58dd6a1a0a** |

The m1 row is batch 14's images (18.2); `make demo` from a `git archive` copy of f20fc8e in a scratch folder gave
6d9fd387 again, so such copies build as the worktree does. The HD, PC, SX and PB rows were built from such copies;
the last row in the worktree.
- **HD** changes only `samus-mode`: Hammer's code and text are under `AOF_SHIP_DEPART` and `AOF_ARIA_TEXT` (the ship
  or the goal), which the demos do not have (HD's own record says the same, `m14-ship-garden.md` 8.2).
- **PC** changes only `samus-mode`: `src/soma/pickups.c` is compiled under `SOMA_PICKUPS` (`--soma-pickups`), which
  the playtest mode has and the demos do not.
- **SX** and **PB** change all three: `elements.c`, `elemfx.c`, `soma.c` and `combat.c` are the Soma hero unit's,
  in every image with the hero units (both demos and the playtest mode).
- **The text edit** changes only `samus-mode` (the ship's image), not the demos.

The samus-mode image zipped for playtest: **`build/playtest/aria-of-fusion-samus-mode-b15.zip`**, 9,373,680 bytes,
SHA-1 88e83b07102b88fc9e44cd1005b26bcf525d4adf.

Count lines (`CLAUDE.md`, `tools/README.md`) at 492 and 499.

## 20. Batch 16 (2026-11-27): the lead's notes on release 344b, lane I3

Lane I3 (`worktree-agent-a5130775e7ec3283b`, from m1 57114cb: 43eaa87, the lanes' base, and the lead's directives
of 2026-11-27 since, documents only) merged the batch's eight lanes (rows 1-8), ran the suite (18 emulator checks
failed, 20.2), made one check-side fix of its own (row 9), merged lane K's two fixes and lane F's (rows 10-12) and ran
everything again (20.3).

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | Lane R (`worktree-agent-a347cd6ecbc858287` a218e0b): every location reachable in every seed (`gen/core.py` `link_table`: a link table that cuts off any location, enemy drops included, from either start holding every item is rolled again; the seed's own items are judged the same way); the spoiler in plain names (`gen/names.py`, `gen/spoiler.py`: the games' area names, crossings by area, room and side, each location line ending with its id, read back by `location_items`; `playtest_seed.py` reads it so); five tests (`TestReach`, `TestSpoilerNames`); `m14-randomizer.md` 11 | ccb252c | none |
| 2 | Lane K (`worktree-agent-ac4c5b27da4e04576` 3eaaec2 over 7f320e2): every heal heals both heroes (a Core-X: `src/soma/life.c` `core_x_full`; a boss's orb: patch `orb-heal-both` 0x080D6DE4, `swap_hooks.s`, `crossing.c`); no swap during an elevator ride (`menu_swap.c`, `swapmenu.c`, the logic's `W.ride`, one test in `test_rando_logic.py`); a never-reform block stays broken (`src/fusion/blocks.c`); checks `heal-both`, `swap-ride`, `blocks-stay`; `m14-swap.md` 11 | 158f963 | none |
| 3 | Lane M (`worktree-agent-ac99aa42cfc89edd3` 6d9cd59 over 7042e3f): the steal's souls in Soma's hurt voice (Aria's 411), Lightning Doll from the SO-X's Core-X (`sox.c`), the Mimic's 200-frame freeze lockout (`mirror.c` `mirror_freeze_ok`, `struct Mh` +0xF; `soma.c`, `combat.c`); check `mimic-freeze`, `sox.py`'s steps; `m14-sox.md` 15 | 1faa2bf | none |
| 4 | Lane G (`worktree-agent-a2dc860a53c5510bc` 9f20b68): the station's pictures (`src/soma/pickups.c`): every canister of a room whole in its one slot, a boss's run-time loads counted only while it lives (Arachnus's arena), the spare BG row shared with MARS's own items of it (Zazabi Speedway's keycard, Crumble City's Metroid); checks `station-pictures-lead`, `station-pictures-sweep`; `m14-foreign-items.md` 15 (13 on the lane's branch) | 7f7036f | none |
| 5 | Lane C (`worktree-agent-a7fe3fc6f13720ad2` 643fcb7 over f5047d7, f416b79, 0d28dc7, bbfb528): the compass and the mark over an affine sky (`compass.c` `aria_hud_tiles`; the Stormy Towers); Soma's take of a Samus item on the station shows MARS's own message; the castle's two-line box of a Samus item's vanilla Fusion message for either hero, the world stopped while it waits for A (`src/aria/fmsg.c`, `src/kernel/include/fmsg.h`, `src/samus/pickups.c`, `doppel.s`); `compass` and `rando-candles` press A at it; checks `castle-messages`, `compass-rooms`, `foreign-messages`; `m14-foreign-items.md` 13-14, `m15-compass.md` 9 | 2d7a9be | `m14-foreign-items.md` (20.1) |
| 6 | Lane F (`worktree-agent-a1a1c3efde64e7e14` 9cdf99f over 8ca9cb5): Samus's lag in the castle (her swap's windows narrowed to what her update touches, the kinds scan skipping empty slots; the tracer's access map and timed watch, `tools/sram_trace.c`); check `samus-lag-mars-demo`; `samus-chaos2-orbs-mars-demo` made timing-proof; `m5-samus-speed.md` 11 | 34e866e | none |
| 7 | Lane S (`worktree-agent-ab784b62e42103c20` b009980): the full-size ship in 05-07 with its tractor beam (Save, Swap and Cancel as in the docking bay; the landing's own question Save and Swap), its flashing underside; Hammer's lines and the ship's questions hold the hero and keep the pause shut (`ship.c`, `swap.c`); checks `hammer-hold-00`, `-samus`, `-soma`, `ship_garden.py` rewritten; `m14-ship-garden.md` 9 | ac7d967 | `m3-heroes.md` 6 (20.1) |
| 8 | Lane V (`worktree-agent-aa980a0146eb27f4b` 2f45bbb over 4378ecf, 3ef188e): the vampire Metroid behind Graham (`aria.loc.item_66`, placed before the fill, never in the pool; go mode needs the chosen number plus it, 0 chosen: it alone), pale with red eyes in an OBJ palette row of its own in 09-00 (`src/samus/pickups.c` `vamp_row`, `tools/samus_pickups.py`); the patcher's tables, the page's total; check `vampire-metroid`; five tests (`TestVampire`, `VampireTableTest`, `test_metroids_in_all`); `m14-vampire-metroid.md` | 73d375b | `tools/rando/gen/spoiler.py`, `tools/tests/test_rando.py` (20.1) |
| 9 | The integration: `station-pictures-lead` writes the lead's Disc Armor as a second copy (20.2) | 702d238 | - |
| 10 | Lane K's first fix (ec3ca41): the cleanup walks each list only to its end | bd53cfc | none |
| 11 | Lane K's second fix (89fa106): an ordinary room load does no list work unless a swap's re-entry loaded a copy that may hold markers (`fusion_nr_pending`, Fusion EWRAM 0x020334FC, the Fusion unit's slice; `src/fusion/symbols.txt`, `crossing.c`, `hooks.s`) | 9b09d4b | none |
| 12 | Lane F's fix (d16e266, over 702d238): `castle-messages` B's walk turns round first; check `samus-swap-same-mars-demo` (her trace identical with narrowed and full windows, 474 passes; mutation `samusdata`, `SM_MUT_SWAP_DROP_SAMUSDATA`) | 09205a3 | none |

**Where the lanes meet** (VERIFIED, read in the diffs and `m3-heroes.md` 6, unless marked):
- One new patch site, lane K's `orb-heal-both` (0x080D6DE4; `make guards` 408 = 407 + 1). New RAM, each byte claimed
  once: K's `fusion_nr_pending` (Fusion EWRAM 0x020334FC, after lane SW's L+R count at 0x020334FB); M's `struct Mh`
  +0xF (IWRAM 0x03006C4F) and `struct Sox` +0x2B (a pad); C's Aria EWRAM 0x0203F200-0x0203F26F (`fmsg.h`) and +2 of
  the compass's 8 bytes (0x0203F2BA); F's Samus control block +0xF4 bit 1; S's `aria_ship_state` +6, +A and +4 bit
  0x20.
- Graphics: S's ship takes OBJ slot 10 (tiles 0x300-0x30F) and shadow OAM entries 98-127 in 05-07, besides X2's
  slots 8-9 and rows 12-13 there; V's vampire Metroid takes OBJ palette row 13 in 09-00 only, while it stands untaken
  and Aria's slot 5 is free. Different rooms, so the two rows 13 never meet (INFERRED). C's box uses the statue's
  glyph area and BG0 map rows 5-8 only while it is up; its compass, BG0 tiles 0x3E0-0x3E2 in the affine-sky rooms. G's
  canisters take four more tiles of their own slot on the station.
- **The pause and the world stop (C and S)**: C's box clears gEwramData+0xA074 bit 1 and sets bit 0 while it is up,
  putting both back as they were at its close; S's holds clear bit 1 and set it again only from the code that cleared
  it (`ship.c` `release` with its own hold flag; `swap.c` `landing_release`). The box opens only with
  `aria_swap_state` +0 and +5 both 0 and no scene bit (`fmsg.c`), and S's beam question sets +5 and its lift holds
  with scene bit 0, so the box waits for them; while the box holds (scene bit 0), the standing ship's beam takes nobody
  (`ship.c`). So the two never hold at once (INFERRED from the code); `castle-messages`, `hammer-hold-*` and
  `ship-garden-*` pass together (VERIFIED, 20.3).
- The vampire Metroid (V, kind 30) keeps Aria's own item box: `fmsg_entry(30)` is 0 (C's table covers kinds 2-26),
  as the lead's "Keycards, the Metroids and the Charged Swing keep their own boxes".
- At the SO-X's Core-X K and M meet: K fills both heroes from `soma.c` `omega_frame`'s (1000, 1000, 0) refill, M's
  return gives his souls and Lightning Doll; `sox-omega` records the first and judges the second; it passes.

### 20.1 The conflicts

- **C into `m14-foreign-items.md`**: lanes G and C each wrote a section 13. C's keep 13 and 14 (its code cites them);
  G's became 15, after them, and its five references follow (three comments in `src/soma/pickups.c`, the docstring of
  `station_pictures.py`, `m3-heroes.md` 6, `docs/README.md`): comments and prose only. G's 15.6, the question the
  lead has since answered, is marked answered ("Keep it whole").
- **S into `m3-heroes.md` 6**: three neighbouring RAM rows; the compass row is C's (its +2), `aria_swap_state`'s and
  `aria_ship_state`'s are S's (neither side had changed the other's rows: compared with 43eaa87's).
- **V into `spoiler.py` and `test_rando.py`**: the settings line keeps R's crossings ("45 crossings, each both ways")
  and takes V's "5 Metroids scattered, 6 needed"; the books are R's lines; V's vampire Metroid line goes under R's
  Graham lines, its place in R's names ("The vampire Metroid: Top Floor - Boss Black Panther (behind Graham), one of
  the 6"). Both mutation lists are kept; V's spoiler assertions follow R's names and layout and read the location back
  through `location_items`. R's `TestReach` sweep holds the placements made before the fill (`cat.fixed`), as the
  generator's own sweep does (`Filler.run`): without them no table was beatable "with every item", the vampire
  Metroid being in no pool. Mutations still failing, VERIFIED: `beatable_only` (`TestReach`), `fuse_names`
  (`TestSpoilerNames`), `vampire_in_pool`, `vampire_uncounted`, `vampire_not_alone` (`TestVampire`).

### 20.2 The first full run (73d375b) and its failures

`make test-emu JOBS=10` (25 min): **495 of 513 PASS, 18 FAIL**, none skipped (VERIFIED).
- **16 a frame late, lane K's `blocks.c`**: `hero-sound-native` (and `-mars`), `samus-native-fusion` (`-mars`,
  `-mars-demo`), `soma-native` (`-mars`), `soma-panel` (`-mars-demo`), `soma-reds5`, `soma-reds5b`, `soma-reds6`,
  `soma-reds-missile-a`, `soma-souls-blue`, `-bp`, `-pe`. With the hero units Fusion's frame counter first ticked at
  frame 20 against 19 from the cold boot, and a ride took a frame more. VERIFIED, run in `git archive` copies: lane
  K's head alone fails `samus-native-fusion` and `soma-native`, lanes M and G alone pass both, batch 15's tree passes
  the first; K's head with every other file of K's put back still fails; the merged tree with batch 15's `blocks.c`
  passes all 16. The cause, K's own account: the cleanup at every ordinary room load filled every area's list to its
  full length (about 4 KB of EWRAM). K's first fix (row 10) left `soma-panel-mars-demo` a frame late (Samus 275,
  Soma 276 frames of the ride; VERIFIED twice, and on K's head alone); after the second (row 11) all 16 pass, with
  `blocks-stay`, `swap-blocks`, `swap-ride` and `heal-both` (VERIFIED, at 9b09d4b).
- **`castle-messages` B, lanes F and C**: Samus walked -20 px after the box against -34 before; it passed at C's merge
  and failed from F's. VERIFIED in a copy of F's merge: with F's breakage `SM_MUT_SWAP_FULL` (full windows) -30 and
  -31, PASS; with `SM_MUT_KINDS_EVERY_SLOT` the same failure. Lane F found no byte: the traces of the two swaps are the
  same pass for pass until one image loses a pass to lag, and a pass further she runs off 00-05's ledge (m1 with a
  50-iteration delay fails the same way); the check's walk now turns round first (row 12). Its mutations `name-box`
  and `no-stop` still FAIL (VERIFIED, at 09205a3).
- **`station-pictures-lead`, stale**: since R and V seed 1 holds Disc Armor (aria.429) only at Curly's item drop 2,
  and `lead_spec` found no fixed spot to move it from. As its docstring says, the item is now written there, a second
  copy (row 9). PASS; its mutations `row`, `one` and `static` each FAIL on their own judgements (VERIFIED).
- No other check needed an A press at C's box: none failed for it.

### 20.3 Checked (VERIFIED, run at 09205a3)

- `make test JOBS=10` (30 min in all): **503 unit tests OK (one expected failure, 2.6)**, 503 = 492 + R's 5 + K's 1
  + V's 5; then **514 of 514 emulator checks PASS** in one run, judged against `--list` (514 names, each named once
  by a PASS line, no SKIP). 514 = 499 + `blocks-stay`, `heal-both`, `swap-ride` (K), `mimic-freeze` (M),
  `station-pictures-lead`, `station-pictures-sweep` (G), `castle-messages`, `compass-rooms`, `foreign-messages` (C),
  `samus-lag-mars-demo`, `samus-swap-same-mars-demo` (F), `hammer-hold-00`, `hammer-hold-samus`, `hammer-hold-soma`
  (S), `vampire-metroid` (V); none removed. `samus-lag-mars-demo` 50 lag frames of 900 in Graham's fight (at most
  70); `samus-speed-mars-demo` running and firing: her update mean 74.8 and max 84 lines (budget 84), the hit pass
  4.6; `soma-cost-mars-demo` 9.08, 10.22. About 22 GB of images deleted after the run.
- `make guards` 408 of 408.
- `make web-equal` PASS (data version a6dff00cd3ee31ea; seeds 1-3 6e805b9a, 5571e2af from its code, 439b4e8a).
  `make web-firefox` PASS on the release (the link walk under the Pages-like server with the service worker active:
  10 steps, all followed; Firefox 160 headless, seed 1 in 13.1 s, 6e805b9a, the command line's).
- Seeds 1-40 with the default settings and the release's bundle: all 40 generated, each beatable and reaching every
  location from both starts (the generator's own report: "All locations are reachable from Samus's start and from
  Soma's start" in every spoiler); `location_items` reads every location of each, and each goal counts 6 with the
  vampire Metroid's line.
- **Seed 1** (`make rando SEED=1` on the release's bundle): code **`AOF1-eQOLNtSprtVRSjRLSVOKBQA`**, image
  **6e805b9ad2b75aec060cda6458bb8eb1d5479deb** (the worker's under Node and Firefox too), `seedspec.json`
  073f59678d22e7db8b65c6f80875ee6ebb186c48, `spoiler.txt` 68375a649d11564cb413f6595ccad20d23c62240 (the
  generator's, run with the bundle, the same), unsupported 0.
- **The release** (`make web-release` at 09205a3, a clean tree): a new data version, folder
  **`build/web/release/a6df`** (23 files, 24.2 MB); no ROM window in our files (1858 blobs), Pyodide's windows
  reported; zip copied to **`build/playtest/aria-of-fusion-web-a6df.zip`**, 15,685,970 bytes (15.7 MB), SHA-1
  f774ea8f656823908fd81667d015fb644c98c389.

### 20.4 The images, and which merge changed each (VERIFIED, built)

| Built at | `make samus-mode` | `make demo` | `make demo-mars` |
|---|---|---|---|
| 57114cb (m1; batch 15's) | f803642b | 7c6f724a | 0ab643ee |
| ccb252c (R) | f803642b | 7c6f724a | 0ab643ee |
| 158f963 (K) | a9e95d69 | 06aa2bc4 | da7227d6 |
| 1faa2bf (M) | 77455329 | bb4a272a | c6a10e9f |
| 7f7036f (G) | 2800eb07 | bb4a272a | c6a10e9f |
| 2d7a9be (C) | 58e4b51e | bf17ce40 | 6d224c84 |
| 34e866e (F) | 35e028d5 | e569cbe9 | a881c263 |
| ac7d967 (S) | dfe35afc | 79340695 | d31c912a |
| 73d375b (V) | dfe35afc | 79340695 | d31c912a |
| bd53cfc (K's first fix) | 9d46b747 | 9a1bb258 | 3a0ac576 |
| 9b09d4b (K's second fix) | cad000f9 | 4e155e52 | ace65735 |
| **09205a3 (F's fix)** | **cad000f95bf42a157c0b219dd4e596611fbfbbb6** | **4e155e52205565d49688f20cc7f217eda2852e73** | **ace657355dccaf7d9de664ccb2f101a7a007d34c** |

Every row but the last was built from a `git archive` copy of its commit in a scratch folder; 57114cb's copy gave
batch 15's three images again (19.3), so such copies build as the worktree does. The last row in the worktree.
- **R** changes none of the three: only `tools/rando`, its tests and documents.
- **K**, **M**, **C**, **F**, **S** and K's fixes change all three: their code is in every image with the hero units
  (INFERRED from where it is compiled).
- **G** changes only `samus-mode`: `src/soma/pickups.c` is compiled under `SOMA_PICKUPS` (`--soma-pickups`).
- **V** changes none of the three: `vamp_row` and kind 30 are the one-pool images' (`--one-pool`, the randomizer's).
- **F's fix** changes none: its `samus.c` lines are its new check's breakage (`SM_MUT_SWAP_DROP_SAMUSDATA`).
- `ace65735` is the image `samus-lag-mars-demo` measured (its `image_sha1`).

### 20.5 The playtest zips (VERIFIED, made at 09205a3)

- The samus-mode image: **`build/playtest/aria-of-fusion-samus-mode-b16.zip`** (`aria-of-fusion-samus-mode-b16.gba`),
  9,388,413 bytes, SHA-1 bc914dd3b1ee96286145cc3bf58c1f03a354b3e2.
- **The endgame save, asked by the lead**: `make sox-playtest-mode` (`m14-sox.md` 11.1): the samus-mode image
  (cad000f9) and `tools/gomode_save.py --souls 46,3,7`'s save, SHA-1 8132ca3c98bbcf76181b6fa53fbb59441110e215 (the
  same bytes as 11.1's of 2026-11-22). The tool's Session C on this pair: Continue brings Soma into Main Deck room 44
  (21 frames from the press to the first lit frame, no title or file frame), his record full (every soul, weapon,
  armour and item; level 30; the gear 39, 20, 36), his souls 46, 3, 7 in the record and live, Malphas's double jump
  on; he walks 44, 81, 13, the SA-X boss waits (pose 0x42) and the mirror takes it 93 frames after the ledge.
  `sox-steal`, `sox-omega` and `mimic-freeze` PASS on this tree (20.3). Zipped with a `README.txt` (how to load the
  pair, the way from the save to the landing, the batch's changes on the way):
  `build/playtest/aria-of-fusion-sox-mode-cad000f9.zip`, 9,390,389 bytes, SHA-1
  0614b9e5f831db8a796f7de76f8351cb6e727e7d. **Replaced by 20.6's** (and deleted): this pair cannot reach Julius.

Count lines (`CLAUDE.md`, `tools/README.md`, `README.md`) at 503 and 514.

### 20.6 The endgame save made on a seed's image (the coordinating session's question, 2026-11-27)

The lead asked to test "the sequence from the SO-X fight through to the end". The samus-mode image is built without
the goal (`--samus-mode`, no `--goal`, no seed tables), so it was driven first.

**The playtest pair stops at Julius's door** (VERIFIED, run: `tools/spikes/i3-endgame/finale.py` on 20.5's pair).
Stage `flight`: Continue into room 44, MARS's SaxDefeated written and the Omega driven as `goal-flight` drives it
(`soma_boss.omega`), the flight (the token 0x8025), the landing in 05-07, Save (the save count 1 to 2). Stage
`castle`, Continue from that save: Aria's boss flags 0000 and event 58 clear (Graham never beaten in that save); LEFT
from the landing with a jump wherever he stood still, 600 frames: he reached x 33 at the barrier's smoke by the door
(Aria's object 0x06, which stands until Graham falls: `m14-goal-castle.md` 4.2) and was pushed back, never into 05-06
(screenshot `build/i3-endgame/mode/castle-stopped.png`, looked at). So on that pair the finale needs a trip back
through the castle (no seal in that image) to beat Graham on Aria's own true path first: not the seeds' sequence, in
which Graham comes before go mode and 05-07 is sealed (INFERRED from `m14-goal-castle.md` 4 and the image's options).

**The save on seed 1's image** (`tools/gomode_save.py --rando`, the new mode, VERIFIED, run). The image is `make rando
SEED=1`'s on the release's bundle (6e805b9a, the page's for that code). One session from a blank chip: New as Soma
(00-00); the same full save, level and gear as the playtest pair's, his souls 46, 3, 7, the charged swing; Graham's
defeat as Aria keeps it (boss flag bit 0, event 58: `goal-julius`'s two writes) and the world flag GRAHAM in the live
block (`goal-gomode`'s `set_world`); out by the seed's link `aria/bound-00-29-right` to `fusion/md-s5-elev-s5` (its
ride into Sector 5 room 25), where go mode's count became the seed's 6 at the entry; MARS's locations and security
levels as taken and 6 Infant Metroids held (the 5 scattered and the vampire one: the seed's `required`); room 44 and
its pad's save. The world flags committed: GRAHAM. `.sav` SHA-1 d078cb16ae0d078b0ee38bb4fff4718379989820. Session C on
it: Continue into room 44 (22 frames from the press to the first lit frame), Soma, the record full (no item missing,
the nine extras in his menu), souls 46, 3, 7 in the record and live, Malphas's double jump, 6 Metroids; he walks 44,
81, 13, the SA-X boss waits (go mode: Graham's flag and the 6) and the mirror takes it 93 frames after the ledge. The
playtest pair's own save, made again with the refactored tool, is the same bytes (8132ca3c), Session C OK.

**Driven on that pair to the staff roll** (VERIFIED, run, `finale.py`, two sessions joined by the game's own save at
the landing; shortened as the checks shorten them):
- `flight`: as above; landed in 05-07 with boss flags 0001 and event 58 set (they came through the station save and
  the flight), world flags 15 live; Save at the landing commits 31.
- `castle`: Continue into 05-07; LEFT into 05-06 after 132 frames (no barrier); Julius's talk; his HP written to 1,
  then Soma walked to him swinging and he fell (frame 1244); A through his defeat (boss flags 0005); LEFT into 05-14,
  its portal into 11-32. Not walked: the Chaotic Realm's rooms (Aria's room request to Chaos's 11-20, as
  `goal-ending`); his first phase's death and his second phase's core put in their lethal states (as `goal-ending`);
  11-22, 11-40, 11-23, then game mode 6, the staff roll ("STAFF / PRODUCER IGA", `castle-end.png`, looked at). After
  11-23 the room bytes read 05-07, where `goal-ending`'s cold-boot session read 00-36: INFERRED, the room the
  ending's scene returns to is the last save's.
- Not run from this save: the Mimic, the steal, the destruct sequence and the walk to the Omega (the checks
  `sox-steal`, `sox-omega`, `mimic-freeze` and the `goal-*` checks run them in their own images); Julius's and Chaos's
  fights in full.

**The zip:** `build/playtest/aria-of-fusion-sox-seed1-6e805b9a.zip` (`aria-of-fusion-sox-seed1.gba`, `.sav` and a
`README.txt` naming the image and the steps to the staff roll), 9,403,656 bytes, SHA-1
c48e36e8f1aa5f23db17c8e9af3185b2e3c63d39. Rebuild: `make rando SEED=1`, the image copied to a name without spaces, then
`python3 tools/gomode_save.py IMAGE --rando build/rando/1/seedspec.json --souls 46,3,7 --out SAV`. The release is not
rebuilt: nothing the page runs changed (`tools/gomode_save.py` and the spike are neither in the generator nor the
bundle, and `web_pack.py` packs `tools/rando/` and the modules its patch path imports, not these; read), so its source
archive stays 09205a3's.

### 20.7 Two saves for the vampire Metroid (the lead: "a save that allows me to check and pickup the vampire metroid")

Made on the same image (seed 1, release a6df, 6e805b9a) by `tools/gomode_save.py IMAGE --rando SEEDSPEC --vampire
before|after` (VERIFIED, run). The Top Floor's only save statue is in 09-22 (x 120; `tools/spikes/i3-endgame/
statues.py`, every room of sector 9 loaded). One session each from a blank chip: New as Soma, the endgame save's full
save, level and gear, the charged swing, Graham's three souls for the seed equipped (`castle_goal.soul_byte`: 41, 13,
14, Giant Skeleton, Shadow Knight and Headhunter, as its books ask), the live foreign record's Infant Metroid count 5
(the scattered ones, as castle takes leave it); for **after** also Graham's defeat as `--rando` sets it; Aria's room
request to the statue, UP (our dialogue), Save. Then Session V (`check_vampire`) on each:
- **A, before Graham** (`.sav` SHA-1 4edd5b531c3785cc7bc6e954692efc8def8bfcb6): Continue into 09-22, boss flags 0000,
  souls 41, 13, 14, 5 Metroids. Aria's room request into 09-04 (the walk 09-22, 09-12, 09-11, 09-01 is read from the
  door records, not walked); his scene; his first form fights with the seed's souls equipped; shortened (its HP 1, Soma
  walked to it and swung; his second form's parts in their lethal states, as `vampire-metroid` does); his true
  ending's scene to event 58; boss flag bit 0 and the world flag GRAHAM set by the game (goal.c's comparison).
- **B, after Graham** (`.sav` SHA-1 78e56fcf63a7a660f531ba240ae0d427a455dedc): Continue into 09-22, boss flags 0001,
  event 58, world flag GRAHAM committed, souls and 5 Metroids as A.
- Then both: from 09-04 LEFT with a jump every 40 frames through its left door (above the top of its stairs) into
  09-00; the item of ours with flag 10 walked to and taken (129 frames); Aria's box with text id 0x7F3E ("Vampire
  Metroid", `build/gomode-save/vampire-after-box.png` looked at); the foreign record's count 5 to 6.

The zip: `build/playtest/aria-of-fusion-vampire-seed1-6e805b9a.zip` (the `.gba`, both `.sav` files named
`...-A-before-graham.sav` and `...-B-after-graham.sav`, and a `README.txt`: copy the one wanted to the `.gba`'s name;
the route), 9,403,607 bytes, SHA-1 ab72f64e988c6b3a2956967f9cd9453cd2321478. Superseded by 20.8's (deleted).

### 20.8 Lanes M and S on the lead's further notes (directive 1f5558e), and everything again

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 13 | Lane M (`worktree-agent-ac99aa42cfc89edd3` c0cd183, over 3e4309e): the steal's groan once, whole, at its end (`sox-steal` step voice, mutation `voiceeach`); Soma turns left and right while the Omega holds him (`sox-omega` step turn, mutation `noturn`); `src/soma/sox.c`, `soma.c`; `m14-sox.md` | ad71d07 | none |
| 14 | Lane S (`worktree-agent-ab784b62e42103c20` c318b1d, over 3e4309e): Hammer's hold kept every frame while his box is up; in a seed's 05-07 after Graham the barrier at Julius's open door had cleared gEwramData+0x42C bit 0 every frame (`src/aria/ship.c`); checks `hammer-hold-door-samus`, `-soma` (mutation `notalkhold`); spike `spikes/ship-full/lead_path.py`; `m14-ship-garden.md` | 114ed4e | none |

Checked (VERIFIED, run at 114ed4e):
- `make test JOBS=10` (29 min in all): **503 unit tests OK** (one expected failure); **516 of 516 emulator checks
  PASS** in one run, judged against `--list` (516 names, each named once by a PASS line, no SKIP; 516 = 514 +
  `hammer-hold-door-samus`, `hammer-hold-door-soma`). `samus-lag-mars-demo` 50 of 900; `samus-speed-mars-demo` her
  update mean 74.8, max 84 (budget 84), the hit pass 4.6; `soma-cost-mars-demo` 9.07, 10.22. About 22 GB of images
  deleted after the run. `make guards` 408 of 408.
- `make web-equal` PASS (data version c519fdbf5638f8fb; seeds 1-3 fd2e93f2, f1a3d7f5 from its code, a3dd9976). `make
  web-firefox` PASS on the release (10 link steps; Firefox 160, seed 1 in 13.3 s, fd2e93f2, the command line's).
- Seeds 1-40 on the release's bundle: all generated, each beatable and reaching every location from both starts,
  `location_items` reading every location, each goal 6 with the vampire Metroid's line.
- **Seed 1** (`make rando SEED=1`): code **`AOF1-qM6LNtSprtVRSjY1tFSKBQA`**, image
  **fd2e93f2e93ee2ecfc5864c93d5e4f9f26885ea1** (the worker's under Node and Firefox too), `seedspec.json`
  9916a6dcc43b80fcfb025a2f206384c27aa33704, `spoiler.txt` 131cf46a346c154c5839622187f0897f63febcd3, unsupported 0.
  Its Graham souls: Werejaguar, Giant Bat, Zombie Officer (equipped bytes 35, 2, 3).
- **The release** (`make web-release` at 114ed4e, a clean tree): **`build/web/release/c519`** (23 files, 24.3 MB), no
  ROM window in our files (1861 blobs); zip **`build/playtest/aria-of-fusion-web-c519.zip`**, 15,712,771 bytes, SHA-1
  bc5379a11032975d511b2ad3df860c940945655e.

The images (VERIFIED, built; ad71d07 from a `git archive` copy, 114ed4e in the worktree):

| Built at | `make samus-mode` | `make demo` | `make demo-mars` |
|---|---|---|---|
| ad71d07 (M's fix) | c51c4567 | f56435a8 | 571013e7 |
| **114ed4e (S's fix)** | **cd4eba08d46c271512c46b7717a4e3be3e138cb9** | **f56435a83e30fc63cbf295c9c8f8397193508c30** | **571013e72858851bf1848bd32e8066b2e4b1e277** |

M's `src/soma` changes all three; S's `ship.c` only `samus-mode` (its ship and Hammer are `AOF_SHIP_DEPART`'s).

The playtest zips, all remade on the new images (VERIFIED, run):
- **Samus mode**: **`build/playtest/aria-of-fusion-samus-mode-b16-cd4eba08.zip`**
  (`aria-of-fusion-samus-mode-b16.gba`), 9,388,438 bytes, SHA-1 a2eb35d153cf23f3b98a2e1cfdc72754860f2c2d.
- **The endgame pair** (`--rando`, 20.6) on seed 1's new image: `.sav` SHA-1
  c75910a331953cc93d6ad12001cca3d1d61b6bbe (out by the seed's link `aria/bound-00-34-left` to `fusion/md-s4-elev-md`;
  go mode's count 6 at the entry; GRAHAM committed). Session C: Continue into room 44 (22 frames), souls 46, 3, 7 and
  Malphas, 6 Metroids, 44, 81, 13, the SA-X boss waiting, the mirror 93 frames after the ledge. `finale.py`: the flight
  to the landing's Save (boss flags 0001, event 58, world 31 committed); then Julius (fell at frame 1244, boss flags
  0005), 05-14, 11-32, Chaos, game mode 6, the staff roll. **Hammer** (S's `lead_path.py` on the landing's save, the
  lead's keys): beside him, UP; for the 99 frames of his talk, with LEFT, RIGHT, B and DOWN+B pressed, Soma stayed at
  (78, 134), gEwramData+0xA074 bit 1 stayed clear (the pause shut) and the hold bit 0 was set but on two frames
  between his boxes; START then opened his shop (in-game state 9), never the pause (6). Zip
  **`build/playtest/aria-of-fusion-sox-seed1-fd2e93f2.zip`** (its README with the new code and SHA-1, Hammer's hold,
  M's two changes), 9,405,552 bytes, SHA-1 47221b53570b91d8bd49f8e77ab59eeec389c9db.
- **The vampire saves** (`--vampire`, 20.7) on the same image, Graham's souls now 35, 2, 3: A `.sav` SHA-1
  995ddfe8edca39864e111366c55efc1786468978 (Continue into 09-22, boss flags 0000, 5 Metroids; his fight with the
  seed's souls equipped, shortened; event 58 and GRAHAM set by the game; 09-00, the box 0x7F3E, 5 to 6), B `.sav`
  SHA-1 f12425e99687078e9b8761320cd76ea18b6a19b6 (Continue into 09-22, boss flags 0001; 09-00, the box, 5 to 6). Zip
  **`build/playtest/aria-of-fusion-vampire-seed1-fd2e93f2.zip`**, 9,405,426 bytes, SHA-1
  f5b50c725507c0be2bef893de738a5cbf53bf935.
- Deleted as superseded: `aria-of-fusion-web-a6df.zip`, `aria-of-fusion-samus-mode-b16.zip`,
  `aria-of-fusion-sox-seed1-6e805b9a.zip`, `aria-of-fusion-vampire-seed1-6e805b9a.zip`.
- `finale.py`'s ending now counts game mode 6 as the staff roll (its first runs, 20.6, asked for 00-36 too and printed
  `staff_roll: false` with mode 6 reached).

Count lines (`CLAUDE.md`, `tools/README.md`, `README.md`) at 503 and 516.

## 21. Batch 17 (2026-11-27): the groan both ways, Hammer's music, the speed check's margin; lane I4

Lane I4 (`worktree-agent-a17c78aa3e55f42e1`, from m1 c5a34f8: batch 16 merged at 3c46725 and the directive of batch
17) merged the batch's three lanes (directive "2026-11-27: batch 17"), each from c5a34f8, with `git merge --no-ff`,
and ran everything once. No merge conflicted, no check failed, nothing was fixed here.

| # | What, at | Merge | Conflicts |
|---|---|---|---|
| 1 | Lane M (`worktree-agent-ac99aa42cfc89edd3` fc76b27): the steal's stutter back, each of its 13 arrivals playing Soma's hurt voice (Aria's 411) again, and the whole voice once more as the steal ends (`src/soma/sox.c`); `sox-steal` step `voice`, mutations `noarrival` (`SOX_MUT_STEAL_NO_ARRIVAL_VOICE`) and `noend` (`SOX_MUT_STEAL_NO_END_GROAN`), `voiceeach` gone; `m14-sox.md` 16 | a4ba3a4 | none |
| 2 | Lane SP (`worktree-agent-ac8b90e925f37dc47` 68e6a9e): `samus-speed-mars-demo` judged its update's mean only (at most 84) and wrote the maximum unjudged; both now judged and grounded again on batch 16's measurement, the mean at most 78 and the maximum at most 87, the pass that makes the maximum named in the result (`max_pass`); mutation `swap` (`SM_MUT_SWAP_FULL`); check-side only, spikes `spikes/sp-margin/`; `m5-samus-speed.md` 12 | 953c8f6 | none |
| 3 | Lane H (`worktree-agent-a9a311e0502c17ab7` e0dde17 over d1e0c7e): Hammer's music in 05-07 (`src/aria/ship.c` `hammer_music`): once his shop's end has started 00-00's wind, it is stopped and the room's music chosen again by Aria's own rule; while his song is the current one, player 1 is made to hold it (Samus's Screw Attack and bomb refused or took it); four symbols in `src/aria/symbols.txt`; checks `hammer-music-00`, `-samus`, `-soma`, mutations `wind` (`ARIA_MUT_HAMMER_MUSIC`), `refused` (`ARIA_MUT_HAMMER_REFUSED`); spikes `spikes/hammer-music/`; `m14-ship-garden.md` 10 | ebfa4e3 | none (`tools/README.md` merged by git: SP's and H's rows differ) |

**Where the lanes meet** (VERIFIED, read in the three diffs, unless marked):
- No new RAM, no new patch site (`make guards` 408, as batch 16), no OBJ tile or palette row. H's four symbols are
  two Aria routines (`aria_room_music` 0x08013960, `aria_room_sound_stop` 0x08013F38) and two ROM tables
  (`aria_mplay_table`, `aria_song_table`); M changes only `sox.c`'s two song calls; SP changes no game code.
- M and H both start sounds, in different engines: M's voice on the station (the steal, through the Soma unit's
  `mirror_song`), H's music players 0 and 1 in Aria's 05-07 only. They never run in the same frame (INFERRED: one
  engine runs at a time).
- SP's budgets were set on batch 16's demo-mars image (571013e7); M changes that image (31cf4217). On it the check
  measures the same figures, 74.8 and 84 (VERIFIED, the suite below): M's code is not in her update.
- Count: 519 emulator checks = 516 + H's three (VERIFIED, `--list`).

### 21.1 Checked (VERIFIED, run at ebfa4e3)

- `make test-unit` after the merges: 503 tests OK (one expected failure). `make guards` 408 of 408.
- `make test JOBS=10` (22:00 to 22:30, 30 min in all): **503 unit tests OK** (one expected failure); then **519 of
  519 emulator checks PASS** in one run, judged against `--list` (519 names, each named once by a PASS line; no FAIL,
  no SKIP). About 21 GB of images (`build/test/images-j*`) deleted after the run.
- `samus-speed-mars-demo`: her update **mean 74.8 (at most 78), max 84 (at most 87)**; the maximum is pass 168 (9
  projectiles alive, 4 sounds started; swap in 7, physics 7, collision 10, graphics 4, projectiles 25, draw 2, swap
  out 16, camera 8, hit 4), as SP measured it; the hit pass 4.6; Aria at 100 % of the frames.
  `samus-lag-mars-demo`: **50 lag frames of 900** in Graham's fight (at most 70; image 31cf4217, the `make demo-mars`
  below). `soma-cost-mars-demo` 9.07, 10.22.
- `sox-steal` step `voice`: 13 starts of 411 while the souls arrive, one more as the steal ends, playing 14 frames and
  stopping by itself, no other start. `hammer-music-00`: his song 0x1E on player 1 one frame after UP, 00-00's wind
  (0x26) again one frame after his shop, both talks; `-samus` and `-soma`: 0x1E on player 1 one frame after his talk
  begins (Samus's first talk two), and the Garden's song 9 on player 0 one frame after his shop closes, on every talk
  (T1, T2, and T3 after the Continue); Samus's R (over her Screw Attack: his song one frame after his talk began in
  the air) and X (his song back on the frames her blast and her landing took the player) pass.
- `make web-equal` PASS (data version 765cd4ea7d9c0ed2; seeds 1-3 2f971461, 1b272a87 from its code, 4bad2345).
  `make web-firefox` PASS on the release (the link walk under the Pages-like server with the service worker active:
  10 steps, all followed; Firefox 160 headless, seed 1 in 12.8 s, 2f971461, the command line's).
- Seeds 1-40 with the default settings and the release's bundle (SHA-256 6700d492...): all 40 generated, each
  beatable and reaching every location from both starts (the spoiler's "All locations are reachable from Samus's
  start and from Soma's start"), `location_items` reading all 450 locations of each, each goal counting 6 with the
  vampire Metroid's line (`aria.loc.item_66`). A scratch script; the same 40 lines on a `git archive` copy's bundle.
- **Seed 1** (`make rando SEED=1` on the release's bundle): code **`AOF1-MOWLNtSprtVRMjczTVaKBQA`**, image
  **2f971461bdb816913bf208d536968f80747a764b** (the worker's under Node and Firefox too, and the release's self-test),
  `seedspec.json` db2f6c1ccf5895d96f3c80df0453d28514b0a4e4, `spoiler.txt` abd3539a35ee5a9ff034d5645559ba1ed958233d,
  unsupported 0. Its Graham souls: Mudman, Big Golem, Iron Golem (equipped bytes 21, 12, 4; the books at Sector 5's
  Crow's Nest and Mini-Fridge and the Castle Corridor above Warp Vajaya). `make rando` rebuilt the bundle (the count
  line of `tools/README.md` had been edited after the release): the same bytes, 6700d492.
- **The release** (`make web-release` at ebfa4e3, a clean tree): **`build/web/release/765c`** (23 files, 24.3 MB),
  no ROM window in our files (1868 blobs), Pyodide's windows reported; zip
  **`build/playtest/aria-of-fusion-web-765c.zip`**, 15,746,317 bytes, SHA-1 c8dad474479e9d31b7e9e64b705f006ce01b8902.

### 21.2 The images, and which merge changed each (VERIFIED, built)

| Built at | `make samus-mode` | `make demo` | `make demo-mars` |
|---|---|---|---|
| c5a34f8 (m1; batch 16's, the directive's check on m1) | cd4eba08 | f56435a8 | 571013e7 |
| a4ba3a4 (M) | 51023ae0 | 8eb325df | 31cf4217 |
| 953c8f6 (SP) | 51023ae0 | 8eb325df | 31cf4217 |
| **ebfa4e3 (H)** | **dc14c88acd19d66e7b4e5bd6da8d8dc97aa8bcfa** | **8eb325df58a44f8d2f5b3736aa5f713673e0246f** | **31cf42178ca716148b5b51c020e6abf578cf80ee** |

a4ba3a4 and 953c8f6 were built from `git archive` copies in a scratch folder (a4ba3a4's three are lane M's own,
`m14-sox.md` 16); ebfa4e3 in the worktree; c5a34f8's row is read from the directive "batch 16 merged" and SP's 12.6.
**M** changes all three (`src/soma` is in every image with the hero units); **SP** none (check-side only); **H** only
`samus-mode` (Hammer and the ship in 05-07 are `AOF_SHIP_DEPART`'s; H's own c5a34f8-based image was 735119d7).

### 21.3 The playtest zips (VERIFIED, made on seed 1's new image and run)

The saves were made again from blank chips, not reused, in a `git archive` copy of ebfa4e3 (its bundle and seed 1
image the same bytes as the release's: 6700d492, 2f971461).
- **Samus mode**: **`build/playtest/aria-of-fusion-samus-mode-b17-dc14c88a.zip`**
  (`aria-of-fusion-samus-mode-b17.gba`), 9,376,267 bytes, SHA-1 e77107e40e8db8b030acb2b64c6633b3c9b5578b.
- **The endgame pair** (`tools/gomode_save.py IMAGE --rando SEEDSPEC --souls 46,3,7`, 20.6): `.sav` SHA-1
  dea423f82ab1bb1b3b74d5343bce3e45b05f1b09 (out by the seed's link `aria/bound-09-24-right` to
  `fusion/md-s4-elev-md`, go mode's count 6 at the entry; GRAHAM committed). Session C: Continue into room 44 (22
  frames from the press to the first lit frame), Soma, the record full (no item missing, the nine extras), souls 46, 3,
  7 in the record and live, Malphas's double jump, 6 Metroids; he walks 44, 81, 13, the SA-X boss waits (pose 0x42)
  and the mirror takes it 93 frames after the ledge.
  - `finale.py flight`: the Omega, the flight (token 0x8025), landed in 05-07 with boss flags 0001, event 58, world
    flags 15 live; Save at the landing (the save count 1 to 2, world 31 committed; landing `.sav` 57b1fa3e). Its one
    "problem", "his record does not wear the weapon given", is `soma_boss.omega`'s expectation of its own check's
    weapon against the full save's Death's Sickle: the same line in each of lane I3's three runs (read in its
    `result-flight.json` files). **Settled 2026-11-28 (the bug desk): the script's, not the game's.** `omega()` uses
    `weapon` only for that expectation and defaults to the checks' Broadsword (18); `finale.py` and
    `spikes/hammer-music/probe.py` now pass the record's own weapon at the Continue. VERIFIED, run on seed 1's image
    (2f971461) and this save made again (dea423f8, the same bytes): his record 39 (Death's Sickle), `problems` empty.
  - `finale.py castle`: Continue into 05-07 (33 frames); LEFT into 05-06 after 132 frames; Julius's talk, his HP
    written to 1, he fell at frame 1244 (boss flags 0005); 05-14, 11-32, then 11-20, 11-22, 11-40, 11-23 as in 20.6;
    game mode 6, the staff roll ("STAFF / PRODUCER IGA", `castle-end.png`, looked at). No problem.
  - **Hammer's hold** (`spikes/ship-full/lead_path.py` on the landing's save): for the 101 frames of his talk, with
    LEFT, RIGHT, B, DOWN+B and START pressed, Soma stayed at (78, 134), gEwramData+0xA074 bit 1 stayed clear, the hold
    bit 0 set but on frames 12-13 (between his boxes) and 100 (START's frame); START opened his shop (state 9), never
    the pause.
  - **Hammer's music** (`spikes/hammer-music/probe.py flight`, the lead's path: Continue from this save, the Omega,
    the flight, the landing's Save, then two talks): before each talk player 0 plays the Floating Garden's song 9
    (currentSong 9); UP at frames 5609 and 6167, **his song 0x1E on player 1 the next frame each time**; player 0
    silent through his lines and shop; his shop closed (his scene waiting again) at 5883 and 6441, and **song 9 again
    on player 0 the next frame**, nothing else there in the 200 frames after, currentSong 9 and no room sound; player
    1 stopped 154 frames after. Levels (RMS of the mixer's output): his lines 2232 and 2230, after him 2953 and 2952
    (the Garden's music). `probe.py garden` (Continue from the landing's save, two talks) the same: +1, +1, 154.
    (`flight-after1.png` looked at: Soma beside Hammer under the ship in 05-07.)
  - Zip **`build/playtest/aria-of-fusion-sox-seed1-2f971461.zip`** (`aria-of-fusion-sox-seed1.gba`, `.sav` and a
    `README.txt` with the new code and SHA-1 and what is new: the grunts, Hammer's music), 9,389,241 bytes, SHA-1
    1716a522149832833ec479d818a95b77979d0c9d.
- **The vampire saves** (`--vampire before|after`, 20.7), Graham's souls 21, 12, 4 (Mudman, Big Golem, Iron Golem):
  - A (`.sav` SHA-1 dcddcb2cfcab20618671805a14db4de7fd495bff): Continue into 09-22 (30 frames), boss flags 0000, the
    souls equipped, 5 Metroids; his fight with them equipped, shortened (form 2 at frame 547, done 748); boss flag
    bit 0, event 58 and GRAHAM set by the game; into 09-00, the item taken 129 frames after, Aria's box 0x7F3E, 5 to 6.
  - B (`.sav` SHA-1 cf153e8a3189f526ac56cd6dcb0495c63cd76749): Continue into 09-22 (30 frames), boss flags 0001,
    event 58, GRAHAM committed; into 09-00, taken after 129 frames, the box 0x7F3E, 5 to 6.
  - Zip **`build/playtest/aria-of-fusion-vampire-seed1-2f971461.zip`** (the `.gba`, both `.sav` files and a
    `README.txt` with the new code, SHA-1 and Graham's souls), 9,389,036 bytes, SHA-1
    9c81112568fed429234e5f3647a5d9c48a175a50.
- Not driven from these saves: the Mimic, the steal and the destruct sequence in play (the endgame save's Session C
  stops at the mirror; `finale.py flight` writes MARS's SaxDefeated, so the steal's grunts were judged by `sox-steal`,
  not on this path); Julius's and Chaos's fights in full; Samus at Hammer on this image (judged by
  `hammer-music-samus`, R and X, on the ship-garden image).

Count lines (`CLAUDE.md`, `tools/README.md`, `README.md`) at 503 and 519.

## 22. Bug desk batch 1 (2026-11-28): the station muffled after the castle; the finale script's weapon line

The bug desk's first batch, on its own branch (`claude/eager-goldstine-109392`, from m1 d1400ef: batch 17 merged).
No merge, no other lane.

| # | What | Commit |
|---|---|---|
| 1 | A beta tester's report, relayed by the lead with a video: "extremely muffled audio when returning to the BSL from the castle. Persists until a hard reset". Cause: the two sound FIFOs' 4-sample latches, which a FIFO reset does not empty; Aria routes FIFO A only, so after the castle Fusion's two mono FIFOs ran 1-3 samples apart (a comb filter) until a power-on. Fix: the hand-over's step 3a (`src/kernel/handover.s` `FIFO_DRAIN`) runs both latches empty on every way out of an engine. Check `fifo-latch` (mutation `nodrain`, `KERNEL_MUT_NO_FIFO_DRAIN`; test-only `AOF_TEST_FIFO_SKEW`); spikes `spikes/bug-muffled/`; `m1-crossing-prototype.md` 11 | 73232b1 |
| 2 | The loose end of 21.3: `finale.py flight`'s "his record does not wear the weapon given" was the script's expectation (the checks' Broadsword) against the endgame save's Death's Sickle; `finale.py` and `spikes/hammer-music/probe.py` pass the save's own weapon | da23edc |
| 3 | The drain moves Fusion's start-up race (its mixer runs from the FIFO B DMA interrupt): a crossing lands one mixing step behind vanilla. `handover-roundtrip` and `save-handover` tolerate exactly the words that moved (`handover.py` `FUSION_SOUND_PHASE`, `sound_code_residue`); `m1-crossing-prototype.md` 11.4 | f507eb0 |

### 22.1 Checked (VERIFIED, run at f507eb0)

- The first `make test JOBS=10` (at da23edc): 503 unit tests OK (one expected failure); 518 of 520 emulator checks,
  `handover-roundtrip` and `save-handover` failing (row 3; both pass on the hand-over without the drain, run).
- `make test JOBS=10` at f507eb0 (about 30 min): **503 unit tests OK** (one expected failure); **520 of 520 emulator
  checks PASS** in one run, judged against `--list` (520 names, each named once by a PASS line, no FAIL, no SKIP).
  520 = 519 + `fifo-latch`. `samus-lag-mars-demo` 50 lag frames of 900. About 2 GB of images deleted after it.
- `make guards` 408 of 408 (no patch site added).
- `make web-equal` PASS (data version bb327535edc24a88; seeds 1-3 5d09faf0, 0705c412 from its code, 8b77a8d3).
  `make web-firefox` PASS on the release (10 link steps under the Pages-like server with the service worker; Firefox
  160 headless, seed 1 in 13.6 s, 5d09faf0, the command line's).
- **Seed 1** (`make rando SEED=1`): code **`AOF1-ngeLNtSprtVRSkoyNlKKBQA`**, image
  **5d09faf0947d0fcdc23bcbb6f3e2bbaaa29c6c0e** (the release's self-test and the worker's too), `seedspec.json`
  74d128aa537c82385493f8ffc3c2d35f86f51b26, `spoiler.txt` ed1e57db30ebf132e3eef0d3e756f1ebf4d6a9ed, unsupported 0.
  Every seed code changes with the data version (the kernel is in the bundle): 765c's codes do not build on bb32.
- **The release** (`make web-release` at f507eb0, a clean tree; Pyodide 0.27.8's pinned files copied from lane I4's
  cache, each checked by SHA-256, nothing downloaded): **`build/web/release/bb32`** (23 files, 24.3 MB), no ROM window
  in our files (1872 blobs), Pyodide's windows reported; zip **`build/playtest/aria-of-fusion-web-bb32.zip`**,
  15,766,271 bytes, SHA-1 9a62c19766af4ba27aec3d2daf5dc7ce1180fb4f.
- The images at f507eb0: `make samus-mode` **01858431fd1ce4fd1044ead55098d2ae47f6c731**, `make demo`
  **3144cfa8b0a30bfbce0270db9b94e04a5952e909**, `make demo-mars` **86755b804c409da4af56d2c059904eac5382026f** (all three
  change: the kernel's hand-over is in every image).
- Not run: real hardware; emulators other than mGBA 0.10.5. The tester's seed code, way back and emulator had not
  arrived; the fix does not depend on them.
