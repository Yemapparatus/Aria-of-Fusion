# Review: feasibility study "Soma in Fusion"

Reviewed document: `docs/design/feasibility-soma-in-fusion.md` (not edited). Date: 2026-11-10. Reviewer role: adversarial.
Tags: **VERIFIED** = re-measured or read at the cited source in this review; **INFERRED**; **ASSUMED**.
Review scripts: `tools/spikes/soma-in-fusion-review/` (`blcallers.py`, `samus_jump_profile.py`, `ewram_literals.py`,
`soul_tables.py`). All runs were under 2 s and were made one at a time. No ROM bytes were written to the repository.
The study's own scripts were re-run unchanged against its savestates.

---

## Verdict

**Holds, with changes.** The core recommendation survives: (b), new code against Fusion's engine, delivered first as (c),
with Soma as a "Samus proxy". The physics numbers it rests on reproduce exactly. A static check of Fusion's call graph
supports the proxy idea, because door, transition and sprite-contact checks run outside Samus's update. Three things are
weaker than the study says:

1. **Soul archetypes.** The 114 souls resolve to **77** distinct code functions, not 46. Of 55 red souls, 47 have their
   own code. The "about 50 archetype souls" plan and its cost rest on sharing that does not exist for red souls.
2. **Free EWRAM.** One of the three hole candidates is not free. Fusion code uses `0x02024000`-`0x020253FF` as a
   DMA0 (HBlank-effect) source buffer. The 12 KiB hole sits right after a buffer base (`0x02010000`) that cutscene
   code uses with unknown length.
3. **Lead directives and sibling studies.** The study does not address the lead's "swap at any time" directive. It
   also does not address how Soma's state survives Fusion's RAM wipe on an engine switch, or the fact that room edits
   for Soma also change Samus's rooms. It recommends forking MARS outright, which conflicts with the randomizer-core
   study's "fork only when needed".

Its effort figures are also internally inconsistent: "+4-6" against "5-8" agent-months for "fully playable".

---

## Confirmed

| # | Claim | How confirmed |
|---|---|---|
| C1 | Soma's full-hold jump peaks at 51.77 px at frame 23. The first sampled vy is −4.727 px/f and gravity is 0.2266 px/f² | Re-ran `phys_aria.py` (1.6 s) with identical output. The literal at `0x080192FC` reads −0x4F400 (−4.953 px/f), and a discrete simulation with gravity 0x3A00 gives a 51.68 px apex. VERIFIED |
| C2 | Double jump (bit 2) 86.7 px. Slide (bit 1) 53.62 px at 3.125 px/f. Hurt boxes 12x28 standing, 12x14 crouched, 16x12 sliding, with slide attack box {4,−12,22,12}. Walk 1.5 px/f | Same re-run, reading IWRAM `0x03001A58 + 8*[ent+0x73]`. VERIFIED (values). The x, y, w, h order is still INFERRED, though the numbers are self-consistent |
| C3 | Samus plain jump 70.75 px and Hi-Jump 104 px | Re-ran `phys_samus.py` with identical output. My `samus_jump_profile.py` shows both arcs are smooth: 4 px/f hold phases of 7 and 15 frames, then a constant decrement down to 0. **Neither apex was capped by a ceiling.** Report 08's 75/126 px estimates are superseded. VERIFIED |
| C4 | The 4-block-ledge consequence: a jump-only Soma (51.8 px < 64 px) cannot climb a ledge that a plain-jump Samus (70.75 px) can | Arithmetic on C1 and C3. VERIFIED. How many such ledges exist on Fusion's critical paths is not established (see N5) |
| C5 | Aria's EWRAM base word at `0x084F0B14` is `0x02000000` | ROM read. VERIFIED |
| C6 | Doors, transitions and tanks are checked **outside** Samus's update | BL scan: the only caller of `BgClipCheckTouchingTransitionOrTank` (`0x0806C138`) is `0x0806BFF4`, inside the wrapper at `0x0806BFC4`. That wrapper is called from `0x08065CF4` (room code), not from `samus.c` (`0x08004D60`-`0x0800C9E0`). `SpriteUtilSamusAndSpriteCollision` is called once, from `0x0800E806` (main-loop area). VERIFIED. **Caveat:** the wrapper at `0x0806BFC4` first compares `gSamusData.pose` with 0x17 and takes a different path when they match, so the proxy's choice of pose matters (see M5) |
| C7 | Replacing the callee `SpriteUtilTakeDamageFromSprite` (`0x0800FE18`) covers the normal contact paths | 16 BL call sites: 15 in `0x0801074A`-`0x08010F32`, plus `0x080835BE`. VERIFIED. Damage that bypasses this function is not checked (N4) |
| C8 | Hazard damage is lost with `SamusUpdate` | `SamusHazardDamage` (`0x08006290`) has exactly one caller, `0x080063FA`, the first instruction after `SamusUpdate`'s push. `SamusUpdate` itself has no BL callers and is reached through a pointer at `0x0828FD00`. VERIFIED. The study already plans its own hazard drain |
| C9 | Soul tables: entry 0 is null in all three. Entries 1..n are 55 red, 24 blue and 35 yellow Thumb code pointers | `soul_tables.py`. VERIFIED |
| C10 | The canary result reproduces: 103 KiB of zero runs, 86 KiB untouched, the same hole list, IWRAM `0x03005630`-`0x03007BFF` intact. The trail did pass two doors (room 0 → 6 → 3) | Re-ran `ram_fusion.py`. VERIFIED, as a measurement of that one session only |
| C11 | Rejecting (a), the guest runtime, is right on RAM grounds | Even ignoring the doubtful upper offsets (R4), Soma's code touches the entity array (`+0x4E4`) and the player globals (`+0x13110`-`+0x133F2`). A base-redirect sandbox therefore needs at least about 76 KiB, against holes of at most 12 KiB. INFERRED from VERIFIED offsets |
| C12 | `metroidret/mf`'s linker script names no EWRAM symbol below `0x0201C000` (`gSpriteGfxBackup`). biosp4rk's `mf_u.sym` lists `0x02000000`-`0x0201B780` and `0x02024000`/`0x02024A00` only as unnamed (commented) placeholders | Read at github.com/metroidret/mf `linker.ld` and github.com/biosp4rk/mf-zm-info `sym/mf_u.sym` and `yaml/mf/ram/ewram.yml`. VERIFIED. In other words, nobody has documented this region; that is not evidence that it is free |

---

## Refuted

| # | Study claim | Why it does not hold |
|---|---|---|
| R1 | "The 114 named red, blue and yellow souls resolve to only 46 distinct code functions, which supports a data-driven soul archetype engine" (VERIFIED in the study) | `soul_tables.py`, reading the same tables at the same strides: **red 47 distinct of 55, blue 21 of 24, yellow 9 of 35, 77 distinct in all.** Yellow souls share (stat souls), but red and blue mostly have their own code. The archetype engine is still a sensible design for new code, but the ROM gives no evidence that red souls fall into few behaviours. The "about 50 archetype souls" scope and its 4-6 (or 5-8) agent-month cost lose their main support. VERIFIED |
| R2 | EWRAM `0x02024000`-`0x02025FFF` (8 KiB) is a "candidate" free hole | Literal scan (`ewram_literals.py`): `0x02024000` is loaded at `0x0800E238` (pool of `VBlankCodeInGameLoad`, `0x0800E11C`, per `mf_u.sym`) and at `0x0806EE80`. The routine at `0x0806EE24` writes DMA0 (`0x040000B0`) with source `0x02024000` and a flag struct at `0x03000068`. `0x02024A00` appears in 17 literal pools between `0x0806EF00` and about `0x0806F7xx`. It is an HBlank/DMA0 effect buffer, very likely double-buffered (2 x 0xA00), that a session in the Main Deck never triggered. VERIFIED that code uses it; the purpose is INFERRED. **Not free.** |
| R3 | "Fusion free RAM: (b) and (c) fit comfortably" rests on the 12 KiB hole `0x02017FE0`-`0x0201AFFF` | No literal points into that range. However, `0x02010000` is a buffer base used by intro-cutscene code (`0x08087BFC`, `0x0808843C`, `0x08093B50`) and by code at `0x08076D34`/`0x0807757C`. Something wrote `0x02010800`-`0x02017FDF` before the snapshot, and the hole begins where that write stopped. A larger decompression from the same base, in a later cutscene, the ending or a boss, would run into the hole. Downgrade to **unknown**. The IWRAM range is the one MARS declares as its free pool, so it is not "ours" either (N2). INFERRED |
| R4 | The ~150 KiB sandbox is "VERIFIED": "offsets from 0x14 to 0x254CE" | `closure2.py` counts **every** literal in 0x100-0x40000 as an EWRAM offset. That band also catches fixed-point constants: gravity 0x3A00, 1.0 = 0x10000, speeds and masks. So the span, and the "song 0x254CC" label, are INFERRED, not VERIFIED. The conclusion still holds (C11), but the figure should not be quoted |
| R5 | Hippogryph "total apex 240.5-240.7 px", "≈220-227 px gained", in places "about 225-240 px" | My re-run of `phys_aria.py` gives `air-L-bit4` apex **252.77 px with `end_dy` −133**: Soma ended 133 px above his start, so he landed on something. Room geometry contaminates the first-room measurement, and the study quotes three different numbers. Treat Hippogryph height as **not measured** until it is taken in an open shaft |
| R6 | Approach (b) is "Clean: original code in the repository" | S1, S3 and S6 deliberately trace Aria's disassembly and require frame-exact parity with Konami's code. The result is a reimplementation informed by disassembly, not clean-room code. That is the normal romhack posture and probably acceptable, but the study should say so rather than label it clean. The doc also repeats function labels that DS treats as private third-party data (Xanthus's `docs/re/diamond/aos-symbols.json`, listed in DS `privatePaths` and needing permission; DS `docs/DIAMONDSOUL-DESIGN.md` line 914). `closure.py` reads that file. The same names already appear in report 10, so this is a project-wide hygiene question for the lead, not this study's alone |
| R7 | Effort | The verdict says "about 5-8 agent-months" for fully playable; section 5 and the summary say "+4-6 agent-months". The verdict tags it INFERRED, the summary ASSUMED. Given R1, both are low (see M10) |

---

## Not established (load-bearing, neither confirmed nor refuted)

- **N1. The proxy works end to end (spike S2).** Static evidence is good (C6, C8), but nothing has run. Specifically
  unknown: what pose 0x17 gates in `0x0806BFC4`; which sprite AIs branch on `gSamusData.pose` (morph, screw,
  speed, hanging); and whether Samus's scripted pose handlers accept a Soma-written state. Elevators are detected
  **inside** Samus's pose handler `SamusStanding` (`ClipdataCheckCurrentAffectingAtPosition` with
  `CLIPDATA_MOVEMENT_ELEVATOR_*`, metroidret/mf `src/samus.c`), so Soma code must detect elevator tiles itself before it
  can delegate.
- **N2. Any RAM budget for Soma.** No EWRAM hole survives scrutiny for the whole game (R2, R3). The IWRAM range
  `0x03005630`-`0x030079FF` is MARS's declared free pool, and MARS's own use of it is unaudited. 3-6 KiB is
  probably findable, but no specific region is established.
- **N3. Soma's terrain box**, and so whether he fits 16 px tunnels and 32 px corridors (S1). This is critical for logic,
  which today falls back to Giant Bat.
- **N4. Damage paths that bypass `SpriteUtilTakeDamageFromSprite`:** writes to `gEquipment.currentEnergy` from boss
  and special code (SA-X beam, Omega, Yakuza grab, Nightmare), and the X-absorption energy path. Not audited.
- **N5. How many 4-block ledges, ladders and timed sequences lie on Fusion's required paths.** The ladder inventory (S7)
  has not been done, so the room-edit budget is unknown.
- **N6. Rendering.** Aria's animation type 3 page and frame path, the peak OBJ tile and palette needs of weapons and
  souls, and whether Fusion's OBJ palette 1 and the rows used for beams and missiles are actually free when Soma uses
  them.
- **N7. CPU headroom** in Fusion for Soma plus soul projectiles. Not measured.
- **N8. The bit-to-soul map** for ability bits 0, 3 and 5. Bit 0 enabling backdash is measured; Kicker (bit 3)
  produced no dive kick in the study's test schedule, and Galamoth (bit 5) is not observable here.
- **N9. The Aria-asset addresses Soma would read "in place".** They depend on where the combined-ROM study puts
  Aria. If Aria is moved off `0x08000000`, every internal pointer in the weapon, sprite and soul tables must be
  relocated correctly. The project's pointer finder is 92-98% precise, and the Fuse oracle cannot be used. One
  missed pointer inside a Soma table breaks Soma in Fusion, even though Soma's code is new.

---

## Missed risks

- **M1. The lead directive "either character, either world, swap at any time"** (`00-lead-directives.md`). The study
  never designs an in-place swap inside Fusion. That needs: both characters' state alive at once; converting
  Samus's pose to Soma's state and back, for example mid-air or on a ladder; reloading OBJ rows 0-3 and palette 0;
  handling live Samus projectiles or soul entities; and refusing a swap where the incoming character's terrain box
  does not fit (the "Reading" in the directive). It also needs a `gCharacter` that both engines agree on.
- **M2. Soma's state across engine switches.** Fusion's init wipes EWRAM and nearly all IWRAM. Soma's HP, MP, souls,
  level and EXP must survive every Fusion↔Aria switch in a "one-second door" design. That needs a handoff region (SRAM
  or a RAM window neither init touches) owned by the combined-ROM and save designs. The study treats only the save
  file (D8), and it proposes a 0x200 B block in Fusion's slot, although Fusion's 32 KiB SRAM is nearly full.
- **M3. Room edits are not per-character.** Platforms beside ladders and tunnels (D3) change the room for Samus too,
  because swaps can happen anywhere. Every edit becomes a logic change for both characters in randomizer-core.
  Per-character clipdata overlays are the alternative and are unpriced.
- **M4. Speed-dependent content.** Soma walks at 1.5 px/f against Samus's 3.0 px/f ground cap (report 08). Fusion has
  timed sequences: escape timers, SA-X chase and ambush sequences, and closing gates. These may be impossible at half
  speed without Black Panther. Not inventoried.
- **M5. Clipdata side effects and slopes.** The study calls Soma's collision "a down-sampling problem, which is easy".
  Fusion's `ClipdataProcessForSamus` and `SamusCheckCollisions` also run block-touch side effects: crumble and
  never-reform blocks, pass-through blocks, ladder and elevator movement types. Slopes are a separate translation
  between Fusion's slope types and Aria's 16 px periods, and the study does not mention them. The proxy's pose also
  decides how sprites treat Soma; a "morph-like" pose for slide could unlock morph-only sprite interactions.
- **M6. Toolchain dependency.** (b) is written as "new C (modern gcc)". This machine has no ARM C compiler and the
  bootstrap rules forbid installs, so spikes S2-S4 cannot start until the lead installs `gcc-arm-none-eabi`
  (report 07). The alternative is writing thousands of lines in armips, which would multiply the effort.
- **M7. MARS coupling.** D7 forks `mars-fusion-asm` as the base and adds `src/soma/`. Randomizer-core forks MARS
  "only when Soma-in-Fusion needs changes inside MARS's own code", and notes that MARS's absolute `.org` addresses
  break if Fusion moves off `0x08000000`. The Soma hooks (`SamusUpdate` pointer, graphics, draw, damage) lie in
  Fusion code MARS does not patch, so they could be a layer on top of unforked MARS. Also, MARS's own IWRAM use
  competes with Soma's state (N2).
- **M8. Laptop compute discipline versus the spike plan.** S2 ("5 minutes of scripted input") is cheap at about 2,600
  fps. S5 ("whole-game EWRAM watch") and S6 (parity traces) need playthrough savestates at many points of the game,
  which nobody has, and producing them needs long emulation or human play. Budget the lead's time, or a CI machine.
- **M9. Soma's sound in Fusion's modified MP2K driver.** Listed as unchecked, but sized as a "data port". The
  driver is modified, so voice-group compatibility is a risk, not a formality.
- **M10. The effort is likely low.** R1 (red souls mostly unique), M1 (swap), M3/M5 (clipdata), the HUD with 4
  digits, a pause subscreen, and bosses each add weeks. A realistic range for "fully playable" is closer to 6-10
  agent-months beyond first playable. ASSUMED, like the study's own figures.

## Missed alternatives

- **A1. Soma skin on Samus's movement ("cosmetic proxy").** Keep Samus's pose handlers and physics, swap the graphics
  for Soma frames, and add weapon swings and souls as projectile types. It solves ladders, ledges, slopes, elevators,
  pads and tunnels for free, and it gives the cheapest working cross-world character for the S1-S3 milestones. It
  falls short of the "real Soma moveset" goal, so it is a staging fallback, not the target. The lead should see it
  costed.
- **A2. Unforked MARS plus a separate Soma patch layer** (see M7).
- **A3. Per-character clipdata overlays** instead of permanent room edits (see M3): an alternate clip map consulted
  only by Soma's probes. This keeps Samus's rooms vanilla.
- **A4. A swap-safe-zone rule.** Let logic and the swap rule refuse a swap where the target character's terrain box
  cannot exit the room region. This reduces the need for room edits and plays to the lead's flexible-swap directive.

## Required changes

1. Replace "46 distinct code functions" with the measured 77 (red 47, blue 21, yellow 9). Re-scope D4 and the
   effort as, for example, all 6 ability souls plus about 15-20 red, 10 blue and 10 yellow, or re-cost 50 souls as
   mostly bespoke.
2. Remove `0x02024000`-`0x02025FFF` from the free-RAM candidates; it is a DMA0/HBlank effect buffer. Mark
   `0x02017FE0`-`0x0201AFFF` as unknown until S5 watches cutscenes, bosses and the ending. Make S5 a gate before
   any RAM is committed, and have it audit MARS's IWRAM pool.
3. Re-tag the 150 KiB sandbox figure as INFERRED (constants are in the offset set). Fix the Hippogryph figure to "not
   measured" and re-measure it in an open shaft.
4. Add an in-place character-swap design (M1) and a cross-engine handoff of Soma's state (M2), coordinated with the
   combined-ROM and save studies.
5. Add proxy-pose design work to S2: the pose-0x17 gate, sprite pose checks, elevator tile detection, and clipdata
   touch side effects and slopes (M5).
6. Make room edits per-character, or price their effect on Samus's logic (M3, A3). Add a timed-sequence and SA-X
   chase inventory to S7 (M4).
7. Align D7 with randomizer-core: layer the Soma hooks on unforked MARS unless a MARS-internal change is
   unavoidable (M7).
8. State the toolchain prerequisite (install `gcc-arm-none-eabi`) as a blocker for S2-S4 (M6).
9. Describe (b) honestly as "reimplementation informed by disassembly", and raise the Xanthus-label hygiene question
   with the lead (R6).
10. Reconcile the effort figures (R7) and cost alternative A1 as a fallback.
