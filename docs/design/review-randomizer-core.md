# Review: feasibility study "randomizer core"

Reviewed: `docs/design/feasibility-randomizer-core.md` (2026-11-10). Reviewer: adversarial review agent, 2026-11-10.
Tags: **VERIFIED** = measured by me in this session, or read by me at the cited source. **INFERRED** = my reasoning
from verified facts. **ASSUMED** = not checked by anyone.
My scripts are in `tools/spikes/randomizer-core-review/`. Their outputs (counts only) are in `build/randomizer-core-review/`.
I did not edit the study. I did not run an emulator. Fuse data was not read: I used only the diamondsoul docs' description
of which Fuse hook sites exist.

---

## Verdict: holds with changes

The core recommendation survives review:
- a data-driven logic graph with a per-character capability layer;
- one global item pool;
- a SeedSpec contract;
- MARS consumed as a pinned dependency on the Fusion side;
- a GPL-3.0 licence.

The study is wrong or overconfident about several things the implementation agents would build on directly:

1. **"Aria pickup subtype 9 is free" is wrong as stated.** Vanilla code sends every subtype of 5 or more into the soul
   path with no upper bound. Subtype 9 therefore spawns a soul of type 4, which reads past a 4-entry table. A foreign
   pickup needs a code patch at the dispatch, not just a data convention. VERIFIED by disassembly.
2. **The listed "pickup-collect candidates" are not collect code.** The Fuse hook sites the study names sit in the
   spawn path (`Load_Entity` `0x0800F1FC`) or are slot-allocator stubs.
3. **The cross-game door pool is about half what the study says.** 7 of Fusion's 17 area connections are vertical
   elevators, which the study's own facing rule bars from pairing with Aria's all-horizontal boundary doors.
   The study's exclusions also remove 2 of Aria's 16 links. So **at most 10 Fusion and 14 Aria** links can cross games,
   not 33.
4. **The study misses a hard coupling with Samus-in-Aria.** Aria spawns type-4 pickups only when the player byte
   `0x02013266` is 0 (Soma). A Samus implemented as another player index (as Julius is) sees no items at all.
   VERIFIED (`0x0800F344-0x0800F350`).
5. **"MARS unmodified" silently fixes the combined-ROM layout.** MARS hard-codes base `0x08000000`, so using it
   unmodified forces Aria to be the game that moves. That reverses report 06's recommendation. It also rests on an Aria
   pointer list the project does not have: romfacts reaches only 98% precision at 86% recall, and Fuse's lists may not
   be used.
6. **The S1 "native characters" milestone breaks a direct lead statement, not just a "Reading".** The directives say,
   unmarked: "A crossing does not force a change of character." The study presents S1 as a compromise against a
   Reading only.
7. **The `sEventBasedConnections` count of 64 is a bug in the spike.** The loop stops at 64 entries.

None of these makes the randomizer infeasible. Items 1, 4 and 5 change the work plan and the cross-study contracts.

---

## Confirmed

| # | Claim | How I confirmed it |
|---|---|---|
| C1 | Aria census: 12 sectors, 343 rooms, 725 doors, 115 type-4 pickups, plus 5 hard-mode pickups and 1 all-souls pickup | Re-ran `aria_census.py` and wrote an independent walk (`aria_pickup_flags.py`): 343 rooms; 121 pickup entities of types 4/5/6 = 115 + 5 + 1. The census caps each room at 65 entities, but the largest room has 27, so the cap never applies. VERIFIED |
| C2 | Type-4 pickup subtype histogram (4,1) 18, (4,2) 36, (4,3) 28, (4,4) 23, (4,6) 3, (4,7) 2, (4,8) 5 | Same histogram from my independent walk. VERIFIED |
| C3 | Pickup collected-flag bitfield at `0x02000360`, indexed by var A | Disassembly of `0x0800F352-0x0800F372`: it takes `[0x084F0B14] + 0x360 + (varA>>5)*4` and tests bit `varA & 31`. Pickups whose bit is set do not spawn. VERIFIED. (The study had only INFERRED it.) |
| C4 | Free pickup flags exist | Vanilla var A values are 1..157, all distinct (121 pickups), so 158..239 are unused **by pickups**, assuming the bitfield runs up to the boss flags at `0x0200037E`. I did not check whether other objects use bits in this range. This replaces the study's use of Fuse's documented "160..191" convention, which counts as Fuse-derived and should not be relied on. VERIFIED (pickups only) |
| C5 | 16 Aria sector-boundary links (32 records), all left/right | Re-ran the script. Every link has one record with `sx = -1` (left edge) and one with `sx` of 1-3 (screen column, consistent with a right edge). I did not check that the positive `sx` equals the room width. Mostly VERIFIED |
| C6 | Fusion door table at `0x0879B894`, 12-byte stride, 34 `AREA_CONNECTION` doors = 34 `sAreaConnections` entries | Re-ran the script. The per-area tables are contiguous at stride 12 with the decomp's per-area counts; for example 0x162C + 91·12 = 0x1A70. VERIFIED. The 898 slot total comes from the decomp's sizes hard-coded in the script, not from a ROM measurement |
| C7 | `patch_mf(rom, output_path, patch_data, status_update)` always runs `apply_base_patch` first | WebFetch of `mars_patcher/mf/patcher.py` and `misc_patches.py`. The base patch is `m4rs.bps`, read from the package data path and applied with a BPS decoder. `patch_mf` does no input-hash check, so our SHA-1 gate (study §5.2 step 1) is required. VERIFIED |
| C8 | The `rpds-py` worry (study's spike 1 risk) | Pyodide's package list (stable docs, Pyodide 314.0.7) includes `rpds-py` 0.30.0 and `jsonschema` 4.26.0. VERIFIED. That risk is retired. See N2 for `frozendict` |
| C9 | The logic spike's capability rules and assumed fill work | Re-ran it and got the same numbers. The study filled only in `native` mode (the world file's default), so I also filled in `free` mode: 200/200 beatable at intermediate, 0/200 at beginner, and the all-items state is consistent in both modes. VERIFIED **for an 8-item, 8-location toy** only |
| C10 | ROM hashes in §5.2 | `sha1sum` matches the prefixes and suffixes. VERIFIED |

## Refuted

| # | Claim in the study | Why it is wrong |
|---|---|---|
| R1 | "Subtypes 9 and up are unused, **so a foreign-item subtype 9 is available**" (§2.1, §2.3, key claim 3) | Dispatch is at `0x0800F374-0x0800F3B2`. `subtype <= 4` calls `0x08044054` (money, consumable, weapon, armour). Anything else calls `0x08044980(x, y, subtype-5, varB-1)`, the soul creator, with no upper bound. That routine calls `0x08032B14`, which reads a byte from table `0x080E1CD0[soulType]`. Subtype 9 gives soul type 4, an out-of-range read. A foreign pickup therefore needs a hook at `0x0800F376` (`cmp r0,#4; bhi`) or inside the soul creator. "Unused in data" is not the same as "available". VERIFIED (disassembly) |
| R2 | Pickup collect routine candidates: `0x0800F238`, `0x0800F346`, `0x0800F36C`, `0x0800F6E0`, `0x080448DA` (§2.1) | Per DS `docs/re/diamond/aos-kb.md` (§`Load_Entity`) and `docs/re/fuse-patches.md` (hook table), `0x0800F238`/`0x0800F346`/`0x0800F36C` are inside `Load_Entity` (the spawn path, which my disassembly confirms). `0x0800F6E0` and `0x080448DA` are allocator stubs of Fuse's slot-reservation patch. None is the collect or grant path. The collect routine is still unlocated, so spike 4 starts from nothing. VERIFIED (DS docs plus disassembly of the spawn path) |
| R3 | "16 + 17 = 33 boundary links available ... every boundary link may cross games" (§3.1) | `fusion_conn_check.py` reads each area-connection door's trigger box. 7 links (MD↔S1 ×2, MD↔S2..S6) have 3×1 triggers with a vertical shape: the elevators. 7 links (S1-S2, S1-S3, S2-S4, S3-S5, S4-S5, S4-S6, S5-S6) have 1×2 or 1×4 triggers: the horizontal tubes. 3 links (MD↔S2 ×2, MD↔S6) have 1×1 triggers. The study's rule (§3.2) lets elevators pair only with each other, and all Aria boundary doors are horizontal. So at most 10 Fusion links and 16 Aria links can cross games, and the study's exclusions remove Study↔Forbidden and Reservoir↔Forbidden, leaving 14 Aria links. A fully interleaved world built only on area boundaries has about 10 cross-game pairs at most. Inner doors would have to join the boundary group to get more. Trigger geometry VERIFIED; "elevator" versus "tube" is INFERRED from shape |
| R4 | `sEventBasedConnections`: "64 entries vs the decomp's 60, unresolved" (E2, Not checked) | `fusion_census.py` stops the loop at `n_ev < 64`, so 64 is the cap. Without the cap, the first `0xFF` comes after 370 four-byte entries, which means `0xFF` is not this table's terminator at that offset. The count is unresolved, and the study's number is a script artifact. VERIFIED |
| R5 | S1 (crossing swaps the character) conflicts only with the lead's "Reading" (§7, §"Verdict" item 7) | `00-lead-directives.md` states, unmarked as a Reading: "A crossing does not force a change of character" and "The engine must not bake one in". S1 may still be a reasonable internal milestone, but the lead must explicitly accept it as a temporary breach of a stated directive. The study's recommended final rule ("persist through doors, switch at save rooms") is also a baked-in rule. The lead asked for options, plus a capability to switch anywhere. VERIFIED (directive text) |
| R6 | "Pyodide ... `rpds-py` ... whether Pyodide ships it is ASSUMED" (§5.1) | It does ship (C8). This correction works in the study's favour |

## Not established

| # | Claim | Why it matters |
|---|---|---|
| N1 | Arrival safety and door pairing can be satisfied with the available pool (§3.2) | No room geometry, hatch-lock state (MARS door locks, security levels) or Aria one-way review was done. With about 10 usable Fusion links (R3), the coupled `boundary` group may be too small to shuffle meaningfully |
| N2 | `mars-patcher` installs in Pyodide | `frozendict` is not among Pyodide's built packages. Its README says the C extension is optional, and older releases ship `py3-none-any` wheels, but I could not confirm a pure wheel for 2.5.1. Spike 1 stands, now narrowed to frozendict, file I/O through `get_data_path`, and runtime |
| N3 | A hook on MARS's `ObtainMinorLocation`/`ObtainMajorLocation` works with no fork, using MARS's shipped symbols (`mf_u.sym`) | Not read. Whether a pinned release ships symbols, and whether the obtain path is the same for `NONE` items, is unchecked |
| N4 | The CGI holds all progression and survives engine switches | The 256-byte size is arithmetic only. Fusion's init wipes EWRAM and nearly all of IWRAM, and Fusion's SRAM is nearly full. The item model depends on a persistence mechanism the study hands to other studies without stating it as a dependency |
| N5 | Randovania's Fusion DB converts losslessly into fxa-logic | fxa-logic has no damage or energy atoms (deferred), no dock-lock types and no template parameters. Randovania uses all three. Fidelity is unknown until spike 2 |
| N6 | cvaos CSVs are usable | This waits on the maintainer. The study's fallback (hand-written Aria logic) has no effort estimate |
| N7 | 118 Aria locations | This is Fuse's model (115 + 3 converted entities). This project's location list has to be defined independently, not copied from Fuse's count and conversions |
| N8 | S0 (an AP two-world play-test) costs "zero code, an evening" | Both apworlds are third-party .apworld files from different AP forks. cvaos needs AP 0.6.6 or later, and the Fusion world's AP version was not checked. BizHawk is not installed (ASSUMED available) |
| N9 | The effort estimates (3-5 weeks core; 3-4 weeks Soma-in-Fusion logic) | No basis was given. See missed risks |

## Missed risks

1. **The Aria item system belongs to Soma (hidden coupling with samus-in-aria).** `0x0800F34C`: if `[0x02013266] != 0`,
   type-4 pickups are never spawned. Samus as player index 1 or 2 gets none of Aria's item locations, so the item
   pool, the CGI, and S3 (Samus in Aria) all break. The other ~32 sites that read the player byte (brief) probably
   include soul-drop and menu code with the same effect (INFERRED). The samus-in-aria study must either keep
   `0x02013266 = 0` while Samus is active or patch these sites. This contract has to be written down in both studies.
2. **Layout lock-in (hidden coupling with combined-rom).** "Consume MARS unmodified" works only if Fusion stays at
   `0x08000000`. That forces Aria to move, which needs a relink list the project does not have. If combined-rom picks
   report 06's layout (Fusion relinked from the decomp), the study's main Fusion decision falls: MARS must be forked or
   re-based, or its per-seed output relocated per seed, in the browser. The study names "fork if Fusion must move" but
   does not flag it as the likely case, or give it an estimate.
3. **MARS owns Fusion's free space per seed.** MARS writes seed-dependent data into `0x0879ECC8-0x087FFFFF`. Our
   Fusion-side layer (hooks, the foreign-item table, and later the Soma port) must live outside Fusion's 8 MiB window,
   and its EXPECT checks must cover only MARS's *base* patch sites, never seed-variable tail contents.
4. **Fusion-side logic is coupled to MARS's own shuffles.** MARS's `elevator_connections`/`sector_shortcuts` (§3.4
   step 2) shuffle the same 34 records our `boundary` group wants to rewrite. Both writers would touch the same door
   bytes. The pipeline order (MARS step 2, then our step 6) needs an explicit ownership rule per door record.
5. **Two implementations of the generator.** A TS generator plus a later Python apworld means two logic interpreters,
   two fill implementations and two patch paths. AP users would need Node for "patch step calls our patcher" (§5.4).
   The study accepts this cost without pricing it.
6. **The effort is underestimated.** In 3-5 weeks the study includes: the schema, two converters (Randovania v35 has
   templates, docks and damage, N5), fill, SeedSpec, a TS patcher, the MARS adapter, boundary-door tagging with room
   review, and the arrival-safety self-test. It excludes hand-writing Aria logic if cvaos is not cleared, and
   relocated-address handling in the Aria patch steps. A more defensible estimate is 6-10 engineer-weeks for S1's
   generator and patcher (INFERRED). Soma-in-Fusion logic for all Fusion rooms, written by hand from metrics, is
   unlikely to fit in 3-4 weeks.
7. **The per-character logic state space.** Under the lead's "swap anywhere", the state becomes (region, set of
   characters available) plus room-local state that persists across a swap (for example blocks one character broke).
   The toy spike does not show cost or correctness at about 1-2 thousand regions.

## Missed or dismissed alternatives

1. **A Python core running in Pyodide.** The study rejects Python because "the web needs Pyodide anyway". But the
   recommended design already loads Pyodide in the browser for MARS. A Python generator is then:
   - the same runtime the browser already loads;
   - directly reusable as the apworld, with no second interpreter and no Node subprocess for AP users;
   - next to the AP Fusion world, which already vendors `mars_patcher`.

   The lead's TS stack can stay in the UI and patch steps 5-7. This deserves an honest comparison, not a one-line
   dismissal.
2. **A foreign pickup as an existing subtype with a marker.** Instead of a new subtype 9, use an unused var B range
   inside an existing item subtype, or a single dispatch patch at `0x0800F376`, which is cheaper to hook than an
   unlocated collect routine. Spike 4 should compare these.
3. **Cross-game links on interior doors.** Given R3, admit selected horizontal inner doors (for example Fusion
   lockable hatches near save rooms) into the `boundary` group. This fits the lead's "interleaved world" better than
   ten tube pairs.

## Required changes

1. Replace "subtype 9 is free" with: "a foreign pickup needs a dispatch patch at `0x0800F374-0x0800F378` (or in
   `0x08044980`); vanilla routes every subtype of 5 or more to the soul creator unbounded." Remove the Fuse hook sites
   from the "collect candidates", and start spike 4 from `Load_Entity` and the pickup update and collect code.
2. Add a cross-study contract with samus-in-aria: item pickups spawn only while `[0x02013266] == 0`. State the chosen
   resolution (keep the byte at 0 for Samus, or patch the readers) before S3 is planned.
3. State the layout dependency explicitly: "MARS-unmodified requires Fusion at `0x08000000`, so Aria must be relocated
   without Fuse data." Price the fork or re-base path for the layout of report 06, and decide jointly with
   combined-rom.
4. Recount the boundary pool with facing applied (about 10 Fusion and 14 Aria horizontal links), and either accept
   fewer cross-game pairs or add interior doors to the group. Define door-record ownership between MARS's
   elevator/shortcut shuffles and our boundary writes.
5. Fix `fusion_census.py` (the 64-entry cap) and resolve the `sEventBasedConnections` length from the decomp's symbol
   size, not a terminator scan.
6. Rewrite the S1 entry as a stated breach of an unmarked directive, needing the lead's explicit sign-off. Recast the
   character-switch recommendation as options, plus an engine and logic capability for switching anywhere.
7. Define this project's Aria location list and free-flag range from its own ROM measurements, not from Fuse's
   118-location model and 160..191 convention. My measurement shows that var A values 158..239 are free of pickups.
8. Re-estimate the effort, including the Python-in-Pyodide core option, the converter fidelity work and Aria logic
   authoring without cvaos.
9. Move the retired `rpds-py` risk out of spike 1. Keep `frozendict` and runtime as the spike's open questions.
