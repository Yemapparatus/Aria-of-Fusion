# Review: feasibility study "Samus (real Fusion moveset) playable inside Aria of Sorrow"

Reviewed: `docs/design/feasibility-samus-in-aria.md` (study key `samus-in-aria`). Reviewer key: `samus-in-aria-review`.
Date: 2026-11-10. Read in full: the study, the lead directives, the sibling `feasibility-combined-rom.md` (sections 1 and
5) and the MARS sections of research report 02.

Tags: **VERIFIED** = measured here or read at the cited source. **INFERRED** = reasoned from verified facts.
**ASSUMED** = not checked.

- Review scripts: `tools/spikes/samus-in-aria-review/`.
- Outputs (git-ignored): `build/samus-in-aria-review/`.
- No ROM bytes, Fuse data or Fuse-derived data are in this document or in the scripts.

---

## Verdict

**Holds, with changes.** Samus can run as Aria's slot-0 player behind an adapter. The core technical findings hold up
when checked:

- the 8 px collision grid;
- the 2-entry player tables;
- 2D OBJ mapping in both games;
- the measured CPU headroom in room 0.

The recommended route and the plan around it need changes in four places:

1. **The study ignores the sibling layout decision.** `feasibility-combined-rom.md` puts vanilla Fusion (with MARS)
   at 0x08000000 in the **same** 32 MiB image, with Aria at 0x08800000 and new code at 0x09010000+.
   - This removes the study's asset-extraction pipeline. Fusion's Samus graphics, OAM and animation tables are
     already in the image at their native addresses.
   - It makes in-place execution of Fusion's own Samus code a serious option the study never considered (option d,
     below).
   - It invalidates the study's addresses: S1 links at 0x08700000, which is Fusion code in the combined image. Every
     Aria address shifts by +0x800000.
   - Direct Thumb BL between the new code at 0x0901xxxx and Aria at 0x088xxxxx is out of range (BL reaches ±4 MiB).
2. **MARS parity is missing.** Fusion's own Samus will run MARS-patched code: beam stacking, missile stacking, split
   suits, main missiles, bombless PBs, bomb-jump and single-walljump physics (report 02, VERIFIED).
   - Compiling vanilla `mf` C gives a second, different Samus in Aria.
   - Re-implementing MARS behaviour in our C carries GPL-3.0 derivation questions.
3. **The JuliusMode census is incomplete.** It is a census of literal loads only. I found 2 more reader sites
   reached through the player-block base, so "28 test sites" is a lower bound.
4. **The re-grid scope is underestimated.** Grid constants occur in far more than "about 8" Samus functions, so the
   2-3 week re-grid estimate and the 4-6 month total are optimistic.

---

## Confirmed

| # | Study claim | How I checked | Result |
|---|---|---|---|
| C1 | Aria collision is one byte per 8x8 cell, 16 per 32 px block | Disassembled 0x08001800 and 0x08001A00 myself with DS `thumb-disasm.js` | VERIFIED. `asrs r5,r4,#3` / `asrs r6,r2,#3` give the cell. The clamp is `W<<5` cells, or 30/26 when W/H = 1. In 0x08001800, `lsrs #18` on the <<16 value is cx>>2, and the row is (cy>>2)*8*W |
| C2 | Census: 34.5% of blocks have 8 px detail; standable floors are 57.3% at 0 mod 16 and 42.7% at 8 mod 16; walls are 96.1% 16-aligned | Re-ran `collision_census.py` (output `build/samus-in-aria-review/census-rerun.txt`) | VERIFIED: output identical to the study's. Caveat: the counts are per 8 px cell, not per platform. The conclusion (16 px snapping is wrong on a large share of floors) stands |
| C3 | Create/update tables at 0x084F10AC/B4 hold 2 entries | Read the ROM words; searched the whole ROM for the two addresses as literal words | VERIFIED: {0x08014629, 0x08014721, 0x0801B0D9, 0x0801FEF9}, then unrelated data. Each address appears as a literal exactly once (0x080149D8, 0x080149D0) |
| C4 | OBJ slot → tile table at 0x080E2B04; slots B (0x380) and F (0x390) make one 32x4-tile region | Read the 16 u16 entries | VERIFIED. Rows 28-31 = B (columns 0-15) + F (columns 16-31) |
| C5 | Fusion uses 2D OBJ mapping in game (the study left this unchecked) | `fusion-objmode.mjs` on the soma-in-fusion in-game savestate, vanilla Fusion | **VERIFIED: DISPCNT = 0x5F00**, bit 6 clear, in 6 samples (idle, run, jump, shoot, crouch) |
| C6 | Samus's OAM uses tiles inside the 32x4 window with palettes 0/1 | Same run | VERIFIED for those 6 samples: tiles 0-4, 20-23, 64-68 (and 80-87 on palette 3, purpose not identified). No OAM piece crossed column 16, which is weak positive evidence for the E+F re-tiling alternative (D4). Not a proof: only 6 poses |
| C7 | 33 literal loads of JuliusMode | An independent literal scan (`jm_indirect.py`) | VERIFIED: 33 loads of literal 0x13266; no absolute 0x02013266 literal |
| C8 | Room-0 CPU headroom | Read `vcount-hook.asm`, `vcount-probe.mjs` and the raw output | VERIFIED as measured. 300 waits in 300 frames means no lag frame was hidden by the mod-228 reading. Room 0 only, as the study says |
| C9 | mf is MIT, needs a baserom, extracts data from it, "not shiftable" | GitHub repo page, README, Makefile | VERIFIED. The README also says: "don't use it as a base to work on anything" |
| C10 | EWRAM above 0x02025554 looks free | `ewram-canary.mjs`: from the control savestate, read 0x02025554-0x0203FFFF, filled 0x02025560-0x0203FFFF with 0xA5, then about 1,700 frames of walking, jumping, Start, Select and B, plus damage taken | Supports the claim: 0 non-zero bytes at control and **0 bytes overwritten**. Limits: room 0 only (no room change happened), and I did not confirm that the pause or map screen actually opened. Not a substitute for S4 |

---

## Refuted

| # | Claim | Why |
|---|---|---|
| R1 | "Of 33 loads of JuliusMode ... 24 test zero/non-zero ..." used as the complete list of mode readers, hence "patch every one of the 28 test sites" | **Incomplete.** At least two more readers reach JuliusMode as `[0x084F0B14] + 0x1325C` (the player-block base) plus `ldrb [rX,#0xA]`. Both are VERIFIED by disassembly (`build/samus-in-aria-review/jm_indirect_disasm.txt`). **0x08033DB2**: when the mode is 0 it sets player-block +0x22 = 0x140 and +0x24 = 0x50. Those are 320 and 80, which match maxHp 320 and maxMp 80 in the runner status, so this is the starting-stats setup. **0x08033E76**: when the mode is not 0 it adds +25/+20/+18 to the +0x26/+0x28/+0x2A halfwords (Julius stat growth, INFERRED). With mode 2, Samus would silently take Julius's stats. The study's script searches only the literal 0x13266. Other base-plus-offset forms, register-offset loads and spilled bases are not covered, so even my 35 is a lower bound |
| R2 | "Her roughly 8 ground and wall functions must be re-gridded"; "re-grid ... about 8 collision functions (0x0800A054-0x0800B478, about 5 KB)" | Reading `samus.c` at metroidret/mf (web, summarised reads, so treat the names as LIKELY) finds 16 px grid constants (`BLOCK_POSITION_FLAG`, `BLOCK_SIZE`, `HALF/QUARTER/EIGHTH_BLOCK_SIZE`, `SUB_PIXEL_POSITION_FLAG`) in about 20+ functions. Outside the study's list they include `SamusStanding`, `SamusCrouching`, `SamusTurningAroundAndCrouching`, `SamusSpinning`, `SamusMorphBall`, `SamusHangingOnLedge`, `SamusPullingForwardFromHangingGfx`, `SamusPullingIntoMorphFromHangingGfx`, `SamusCheckCarryFromCopy`, `SamusCheckJumpingCollision`, `SamusCheckStandingOnDropThroughClipdata`, `SamusCheckSetNewEnvironmentEffect` and `SamusChangeVelocityOnSlope`. Some of these are body-size offsets rather than snaps, but each needs review. `projectile.c`'s grid use was not counted (the study read only 100k of its 162k characters) |
| R3 | "Samus's code is unchanged" in the draw path (constant tile base +0x380 applied in a post-pass) | `SamusUpdateGraphics` DMAs dying-animation tiles to raw VRAM addresses 0x06010900 and 0x06010D00, and writes `*(u8*)0x0300144E` (LIKELY, from the summarised read). Those VRAM targets are Aria OBJ tiles 0x48 and 0x68, inside Aria slots 0 and 4. That would corrupt whatever the room has allocated there. The hard-coded IWRAM byte breaks the study's plan to move all state to EWRAM. Both need source edits |
| R4 | Code placement and reach: S1 "linked at 0x08700000"; ROM budget "1,764,888 B free from 0x086511E8" | Under the sibling combined-rom layout (Fusion at 0x08000000, Aria at 0x08800000), 0x08700000 is Fusion code. Aria's tail is 0x08E511E8, and Samus code is planned at 0x09010000+. From there, every call into Aria and every Aria hook into Samus is out of BL range. That needs `-mlong-calls` or veneers on about 200 call sites (≈90 `SoundPlay` alone), with a cycle cost the CPU budget ignores. The study is internally consistent but is built on a different memory map from the agreed one |

---

## Not established

These claims are load-bearing, but I could not confirm or refute them. The study should not rely on them until the
named spike has run.

1. **Modern-gcc compilability and behavioural fidelity of `samus.c`/`projectile.c`.**
   - mf's Makefile hard-codes `CC = agbcc` and has no modern or non-matching target (VERIFIED).
   - No inline asm or fakematch registers were seen in `samus.c`.
   - The headers, `projectile.c` and agbcc-only idioms are unchecked.
   - Equivalence under gcc (signed shifts, u8/u16 wrap, uninitialised locals that agbcc happens to zero) is untested.
   - S1 as written cannot settle behaviour, only linking.
2. **The "Soma proxy" contract.**
   - Which slot-0 fields Aria reads and writes for the camera, doors, targeting, knockback and cutscenes is not
     traced.
   - The whole Aria → Samus damage path depends on it. That is S2, so not established.
3. **Projectile proxies through Aria's hit pass.**
   - `CheckCollisions`, `GetPlayerDamage` and the attack callback semantics are not traced (S8).
4. **Free EWRAM block 0x02030000.**
   - My canary supports it for room 0 only.
   - Boss graphics, cutscenes, the map screen, the save statue and area loads are not covered.
5. **CPU need of Samus.**
   - The 10-30k cycles are ASSUMED.
   - The cost of EWRAM-resident state (16-bit, wait-stated bus, where Fusion used IWRAM) is not measured.
   - Long-call veneers (R4) add more.
   - Busy rooms are not measured.
6. **Animation-data extraction "by address".**
   - Samus's animation entries hold pointers (`pTopGfx`, `pBottomGfx`, `pOam`, `pOffset`), as do the arm-cannon
     pointer tables (LIKELY, from the summarised read of `SamusUpdateGraphics`).
   - Copying them into Aria space needs a pointer-relocation pass over every struct type.
   - Neither the study nor its effort estimate accounts for this.
7. **The palette budget.** It holds for room 0 only (VERIFIED there). Rows 6-9 (soul palettes) should be free while
   Samus is active; that is ASSUMED.
8. **Origin and unit formula.** `fusionY = (ariaY+1)*4 - 1` is untested (S3).
9. **Boss, cutscene and enemy audit size (3-6 weeks).**
   - No item was audited.
   - Several bosses and gates assume soul abilities. The long tail is unknown.

---

## Missed risks

1. **Two different Samuses (MARS parity).**
   - Samus in Fusion runs MARS-patched code with an item model built for any-order play:
     - missiles stack (Main Missile Data enables the launcher; Super, Ice and Diffusion are independent);
     - split suits;
     - beam stacking;
     - bombless PBs;
     - bomb-jump and single-walljump physics changes;
     - Speed Booster weakness changes.
   - Vanilla `mf` C in Aria would give the same character different rules on either side of a door. That breaks
     randomizer logic and the shared `gEquipment` layout (report 02 notes the RAM inventory layout is MARS-specific).
   - Porting MARS's GPL-3.0 asm logic into our C may make that code a GPL derivative.
2. **Licence posture is weaker than stated.** The patch would ship compiled Nintendo-derived code (under option a).
   The combined layout offers a route with no shipped Nintendo code and no copy at all (option d, below). The D1
   question to the lead should be framed with that option on the table.
3. **State persistence conflicts with the combined-rom design.** The study keeps Samus's state in a "persistent EWRAM
   block", the Aria player block, or a "shared save record". The combined-rom study instead says:
   - a world crossing runs `RegisterRamReset`, so EWRAM does not survive;
   - Samus's state lives in her home Fusion struct.
   The adapter must read and write the Fusion struct's live copy, in MARS's layout.
4. **OBJ VRAM writes outside the reserved slots** (R3). Fusion code writes OBJ VRAM and IWRAM addresses directly.
   A grep of all included sources for `0x0601`, `0x0600`, `0x0300` and `0x0200` literals is needed before the tile
   post-pass can be called sufficient.
5. **The traits table still needs a runtime census.** Static scans cannot see indirect readers (R1). Without a read
   watch, a mode-2 Samus can get Julius behaviour in places nobody listed. The runner has only per-frame value
   watches, not read watchpoints (VERIFIED in `DS/docs/EMULATOR-TESTS.md`), so this needs a runner extension or an
   instrumented build.
6. **Randomizer logic for Samus in Aria rooms is unbudgeted** (coupling with `randomizer-core`).
   - Samus's reach in every Aria room has to be encoded, along with her 8 px-sensitive behaviours: morph gaps of 16
     or 24 px, a 70.75 px jump, wall jumps and shinespark.
   - That is a full Aria logic database per character, and nothing in either study budgets it.
7. **Shared adapter work with `soma-in-fusion` is not coordinated.** Both studies need the same things: a traits
   mechanism, damage scaling, a foreign HUD, foreign pickups and a swap protocol. They should share one design.
   Otherwise the two sides get different rules for damage, death and swapping.
8. **Emulator-only evidence.** Every measurement is mGBA.
   - The headroom figures and the 4 KiB per frame VBlank DMA are plausible on hardware, but untested there.
   - The 32 MiB image the study now depends on (through combined-rom) is unconfirmed on the lead's hardware.

---

## Missed alternatives

| # | Alternative | Why it matters | Tag |
|---|---|---|---|
| A1 | **(d) Execute Fusion's own (MARS-patched) Samus code in place.** Fusion is already at 0x08000000 in the combined image. Run its Samus and projectile code directly, with an IWRAM overlay swap: before and after each Samus update, exchange the Fusion IWRAM ranges Samus uses (about 3-4 KB) with Aria's bytes there. Add entry hooks with a world check on the roughly 10 callees (clipdata, sound, particles, sprite utilities, the block-damage call, `TransferSamusGraphics`) and on the 20+ grid-dependent Samus functions, which divert to our C only when in Aria | No Nintendo code shipped. Bit-exact behaviour **including MARS**. No asset copying or pointer relocation. The cost: IRQs during the swap window must not touch the overlapped IWRAM (Aria's shadow OAM 0x03000C58 and sprite list 0x03000058 lie in Fusion's Samus global range). Needs a spike: map Aria's IWRAM use against Fusion's Samus globals | INFERRED; not prototyped |
| A2 | **Link compiled C against Fusion's data in place.** Even under option (a), define the animation, OAM, graphics and palette symbols as absolute addresses taken from `mf_u.sym` in the combined image | Removes the whole patch-time extraction and relocation pipeline (not-established item 6), and keeps MARS palette changes | INFERRED |
| A3 | **Compile with agbcc, mf's own compiler, rather than modern gcc** | Unmodified functions then get the codegen they were matched with, which removes the gcc undefined-behaviour and fidelity risk the study flags. The lead must approve a toolchain either way (D2) | INFERRED |
| A4 | **Re-grid by redefining the grid macros.** Set `BLOCK_SIZE`/`BLOCK_POSITION_FLAG` to 8 px and split out separate body-size constants, instead of hand-editing each snap | Possibly cheaper than about 20 hand edits, since the code uses the macros consistently. Fusion's 16 px assumptions in slope types and ledge logic still need review | ASSUMED; worth a 2-day spike |
| A5 | **Character-traits test from the mode byte, plus a runtime read census.** Instrument a build that logs the PC of every load from 0x02013266 (a hook on the ldrb idioms, or a forked runner with a read watch) | Turns R1 from "lower bound" into an exact list | Needs runner work |

---

## Required changes

1. **Re-base the study on the combined-rom memory map.**
   - Aria at 0x08800000.
   - Samus code and data at 0x09010000+.
   - Fusion data at native addresses.
   - Long calls or veneers for every cross-region call, with their CPU cost counted.
   - Drop 0x08700000. Keep a fallback section for combined-rom's Plan B (two separate ROMs), where extraction and
     relocation would be needed again.
2. **Add option (d), in-place execution with an IWRAM overlay (A1), and compare it with (a).** Add a spike: map
   Aria's IWRAM use against Fusion's Samus/projectile/particle globals, and measure overlay swap cost and IRQ safety.
   - If (d) holds, it becomes the recommendation: licence-clean, bit-exact and MARS-identical.
   - (a) remains for the re-gridded functions only.
3. **Make MARS parity an explicit requirement.**
   - List every MARS patch that touches Samus, projectile or equipment code.
   - Under (a), decide how each is reproduced, and get a licence ruling on porting GPL logic.
   - Use MARS's `gEquipment` layout as the single source of truth.
4. **Replace the JuliusMode list with a complete census.**
   - Add 0x08033DB2 and 0x08033E76.
   - Add a runtime read census (A5) before the traits byte is designed.
   - Add starting stats and level-up growth to the traits.
5. **Re-scope the re-grid.**
   - Enumerate every function in `samus.c` and `projectile.c` that uses the grid constants (about 20+ in `samus.c`).
   - Evaluate the macro approach (A4).
   - Re-estimate S7 at about 4-6 weeks rather than 2-3. INFERRED.
6. **Fix the draw-path assumption (R3).** Grep the included sources for hard-coded VRAM, IWRAM and EWRAM addresses,
   and remap each one.
7. **Align state persistence with combined-rom.** Samus's state lives in the Fusion struct (MARS layout) and is read
   and written through the handoff's live copy. The EWRAM block is a per-session cache only.
8. **Re-estimate effort.**
   - Prototype: about 4-6 agent-weeks. Reasons: toolchain from scratch (mf has no modern build), veneers, the
     hard-coded addresses.
   - Fully playable: about 6-9 agent-months, plus MARS parity and the randomizer logic for Samus in Aria rooms, which
     belongs to `randomizer-core` but should be cross-referenced.
   - All INFERRED.
9. **Coordinate with `soma-in-fusion` on one shared foreign-player adapter design:** traits, damage scale, HUD,
   pickups, death and swap.
10. **Keep S2 (the slot-0 contract) and S4 (the EWRAM watch over a boss, a cutscene, the map, a save and an area
    load) as blocking gates** before any Samus C work beyond S1.

---

## Experiments run (review)

| What | Command | Result |
|---|---|---|
| Indirect JuliusMode readers | `python3 -I tools/spikes/samus-in-aria-review/jm_indirect.py <aria.gba>` → `build/samus-in-aria-review/jm_indirect.txt`, then manual disassembly → `jm_indirect_disasm.txt` | 7 candidates. 2 are real (0x08033DB2, 0x08033E76). The other 5 use an entity argument register, not the player-block base |
| Player tables and OBJ slot table | inline `python3 -I` read of the ROM | As in C3/C4 |
| Collision core | `thumb-disasm.js` on 0x08001800 and 0x08001A00 | As in C1 |
| Collision census re-run | `python3 -I tools/spikes/samus-in-aria/collision_census.py` → `census-rerun.txt` | Identical to the study's |
| EWRAM canary | `node tools/spikes/samus-in-aria-review/ewram-canary.mjs <aria.gba> build/samus-in-aria build/samus-in-aria-review` (<10 s) → `ewram-canary.json` | 0 bytes written in 0x02025560-0x0203FFFF in room 0 |
| Fusion OBJ mapping and Samus OAM | `node tools/spikes/samus-in-aria-review/fusion-objmode.mjs <fusion.gba> build/soma-in-fusion/fusion-try.state build/samus-in-aria-review` (<5 s) → `fusion-objmode.json` | DISPCNT 0x5F00 (2D). Samus tiles are inside the 32x4 window; no piece crosses column 16 in 6 samples |
| Source reads | metroidret/mf Makefile, README, repo page, `src/samus.c` (all 245k characters, through summarised reads) | As in C9, R2 and R3 |

Not checked by this review:
- `projectile.c`;
- Aria's hit pass;
- the slot-0 contract;
- busy-room CPU, OAM and palettes;
- whether pause or map actually opened during the canary run;
- Soma's OAM layout (not re-measured);
- the 0x080D815C call count per frame beyond the 300/300 evidence.
