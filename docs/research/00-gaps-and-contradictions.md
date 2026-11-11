# 00 - Completeness critique: gaps, contradictions and claims to verify

Research date: 2026-11-10. Role: completeness critic over reports 01-08. I read all eight in full. I also searched reports 09-12 (the lead's diamondsoul project) where they settle a disagreement. I made 17 web lookups for spot checks.

Tags: **VERIFIED** means I read it in a source this session (URL given). **LIKELY** means indirect evidence or my own arithmetic. **UNVERIFIED** means not confirmed.

---

## 1. Headline corrections that later agents must not miss

1. **An Aria of Sorrow decompilation does exist.** Reports 05, 06, 07 and 08 say there is none, and 06 and 07 base their relocation and symbol advice on that. Report 03 is right.
   - `testyourmine/cvaos` exists. It is MIT, targets the USA ROM, and builds `cvaos_us.gba` with SHA-1 `abd71fe0...3776c7`. Its README calls it "a work in progress matching decompilation". VERIFIED (https://github.com/testyourmine/cvaos).
   - Its `linker.ld` still links the player block `asm/code/code_08014548.o` and `code_080211F0.o` as assembly. It also links `code_08039340` through `code_080D0998` (entities, enemies, collision, sprites) as assembly. Boot, rooms, save, souls/levelling (`code_08032444`-`code_08038A38`) and m4a are C. VERIFIED (https://raw.githubusercontent.com/testyourmine/cvaos/main/linker.ld).
   - Consequence: Aria now has a matching build and named globals, but the code Samus has to plug into is still asm. "No decomp" is wrong; "player and entity code not decompiled" is right.
2. **Aria relocation has a much better tool than heuristic pointer scanning, and 06 and 07 missed it.**
   - Report 11 (diamondsoul) documents fusecv's "ReplaceLink" relinker data: 36,384 ROM-pointer sites, 22,896 Thumb BL sites, and the code/data split (code `0x080000C0`-`0x080E0334`, data to `0x086511E8`). The lead already has a byte-identical TypeScript port of it.
   - This changes the 06 recommendation ("keep Aria at 0x08000000, relink Fusion from a decomp that is not shiftable"). Moving Aria with Fuse's site lists may be cheaper than making `metroidret/mf` shiftable.
   - Caveats: Fuse is closed source with no licence, and diamondsoul only records an informal permission. The relinker has never been used to move the base address.
3. **The save budget in 06 is too pessimistic, and the arithmetic is now possible.**
   - Aria's SRAM use is small. Slots start at `SRAM+0x10` with stride `0x47C`, there are 6 slots plus a global slot, and the magic is `CASTLEVANIA2-010` (03 from cvaos `code_08012744.c`; 10 measured RAM equal to SRAM after a save). That is about `0x10 + 7*0x47C = 0x1F74` bytes, roughly 8 KiB. LIKELY (arithmetic).
   - Fusion uses about 32 KiB: a 0x100 header plus 3 x (0x1200 + 0x1200 backup) = 0x6D00 bytes, plus extra regions up to 0x7FFF. The AP Fusion client even keeps a counter at the last SRAM bytes (02).
   - Together that is about 0x8C74 bytes, about 3 KiB over 32 KiB. Dropping one Fusion slot pair (0x2400) leaves about 6 KiB spare for a cross-game block, so 32 KiB SRAM is enough. LIKELY.
4. **The collision granularity of Aria is still unresolved, and three reports disagree.**
   - 03 says 1 byte per 32x32 block. 08 says 16 px or 32 px is unknown. Report 10 quotes "a screen is 16x12 blocks", which is the DS screen size and probably copied from DS docs.
   - DSVEdit's `gba_constants.rb` says `TILE_WIDTH = 32`, `TILE_HEIGHT = 32` and `SCREEN_WIDTH_IN_TILES = 8`. VERIFIED (https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/constants/gba_constants.rb).
   - `dsvlib/tileset.rb` reads GBA collision tilesets as LZ77 with 1 byte per collision tile, prepends 16 blank tiles, and a visual GBA tile is 16 two-byte minitiles (4x4 of 8 px = 32 px). VERIFIED (https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/dsvlib/tileset.rb).
   - So the evidence points to 32x32 collision cells with sub-shapes (half blocks, 2- and 4-part slopes). This must be confirmed in mGBA, because Samus's morph-ball (16 px) and Fusion's 16 px tunnels depend on it.

---

## 2. Contradictions

| # | Issue | Reports | Resolution |
|---|---|---|---|
| C1 | Does an AoS decomp exist? | 03, 04 yes; 05, 06, 07, 08 no | **Yes**: cvaos, MIT, partial; player and entity code are asm. VERIFIED. |
| C2 | Which game to relocate in a combined ROM | 06: keep Aria, relink Fusion via decomp. 07: spike Aria at 0x08800000 via pointer scan. 02: Fusion at 0x08000000, AoS at 0x09000000 | Open design decision. New evidence favours moving Aria with Fuse's relink site lists (report 11), subject to licence/permission. Fusion decomp is VERIFIED "not shiftable". Run both spikes before deciding. |
| C3 | Aria collision cell size | 03: 32x32; 08: unknown; 10: "16x12 blocks per screen" | DSVEdit code says 32 px tiles, 8x8 per 256x256 screen, 1 collision byte per tile. VERIFIED. Confirm in mGBA. |
| C4 | Fusion sound code IWRAM addresses | 01: `gSoundCodeA/B/C` at 0x0300343C-0x03003D5C; 06: `gSoundCodeA` at IWRAM+0x3654 | `linker.ld` says `gSoundCodeA` 0x03003658, `gSoundCodeB` 0x03003CB4, `gSoundCodeC` 0x03003D5C, `gMusicInfo` 0x030019D0. VERIFIED (summarised fetch of https://raw.githubusercontent.com/metroidret/mf/main/linker.ld). Both reports are slightly wrong. |
| C5 | Samus beam damage | 01: normal 2/10, wide 3/15, plasma 3/9, wave 3/9. 08: power 2/6, wide 9/45, Diffusion 45 (TASVideos) | `projectile.c` gives per-projectile damage: normal 2/10, charge 2/10, wide 3/15, plasma 3/9, wave 3/9 (ice-path 6/12), missile 10, super 30, PB 50, diffusion flake 1. VERIFIED. 08's Wide 9/45 is the 3-projectile spread total; its "charged 6" is unsupported. Use the decomp values per projectile. |
| C6 | Fusion sound engine | 01: "MP2K-family, non-standard internals" (LIKELY); 05: AoS maybe Konami's own driver; 06: both MP2K | Both are MP2K. AoS is stock m4a (cvaos `m4a.c`, VERIFIED by 03). Fusion is an extended MP2K-compatible driver (06, loveemu). 05's Konami-driver guess is wrong. |
| C7 | `0x020000A1` vs `0x02013266` polarity | 03 frames it as a source conflict | Not a conflict. These are two variables. `GameMode` 0x020000A1 low nibble is 1 = Soma, 0 = Julius (Ghidra label, report 10). `JuliusMode` 0x02013266 is 0 = Soma, 1 = Julius, with 32 literal-pool refs in 24 functions (10, measured). Every branch site must be checked for which flag it reads. |
| C8 | Fusion tank counts | 08 and 02: vanilla 48/20/32 = 100; 02: MARS has 103 minor locations; AP pool | The AP `Items.py` defaults are Missile 48, Energy 20, **Power Bomb 36**. VERIFIED (https://raw.githubusercontent.com/StalledStorm/ArchipelagoMine/metroidfusion/worlds/metroidfusion/Items.py). The pool exceeds 103 minors, so some tanks go into major slots. The vanilla 32 PB count comes from thonky and was not checked against the decomp. Not architecture-critical. |
| C9 | ROM sizes | 02 and 05 tag 8 MiB as UNVERIFIED/LIKELY | Settled: both are 8,388,608 bytes. Fusion is VERIFIED by the MARS size check (01, 07); Aria by No-Intro (06) and the lead's dump (10). |
| C10 | MARS patcher repo name | 07: `mars-patcher`; 02: `mars-patcher-py` | Org listing shows `mars-patcher-py`, `mars-fusion-asm`, `mars-mzm-decomp`. VERIFIED (https://github.com/MetroidAdvRandomizerSystem). PyPI package is `mars-patcher`. |
| C11 | MFOR dates | 01: "February 2024"; 02: about 2021-2022, Feb 2024 release reported | Unresolved; not load-bearing. MFOR is obsolete either way. |
| C12 | Transition technique | 05: SMZ3-style RAM/VRAM templates in ROM (about 386 KB each); 06: warm reboot through each game's own init plus an SRAM handoff record | Not contradictory but a real design fork. 06's approach is simpler on GBA, because Fusion's `InitializeGame` zero-fills all EWRAM and IWRAM minus 0x200 bytes before `Sram_ReadAll` (VERIFIED, init_game.c), so templates buy little. Templates may still beat a cold boot for speed. Prototype both. |
| C13 | Free EWRAM in Aria | 03: 0x02025554+ "probably unused"; 04: the cvaos apworld comment says untouched; 10: static scan finds no refs to 0x02030000-0x0203FFFF, and diamondsoul uses 0x0203F000-0x0203F7FF | The Steam Advance Collection build uses 0x0202FC00-0x0202FDFF and 0x0202FF40 (04). For the cart ROM, about 64-107 KiB is LIKELY free. Needs a runtime write watch. |
| C14 | agbcc needed? | 07: not needed; 06: relink Fusion decomp (needs agbcc) | Both hold. agbcc is needed only for any decomp build (symbol harvest or relink); new code uses modern gcc. |
| C15 | "Fuse" naming | 04 and 11 use "Fuse" for fusecv's AoS randomizer | Naming trap: "Fuse" never means Metroid Fusion in diamondsoul docs (12). Use "fusecv's AoSR2" in new docs. |

---

## 3. Verify list: load-bearing claims (spot checks done this session)

The ten most important are listed first. Each has a spot check.

1. **`metroidret/mf` is not shiftable.** Spot check: README quoted "This decomp is not shiftable, don't use it as a base to work on anything", with 3281/3607 functions and 85.28% of data out of blobs. VERIFIED. Still needed: how much of the remaining 15% of data blobs holds ROM pointers. Do a shift test after a local build.
2. **An AoS decomp exists, but the player is asm.** VERIFIED (see C1). It matters for the Samus-in-Aria approach: write C against asm-only player conventions, or decompile `code_08014548.s` first.
3. **`metroidret/mzm` is probably shiftable and a fallback Samus code source.** Spot check: README shows 2718/2721 functions and 100% of data, but says **nothing** about shiftability. Still UNVERIFIED. Test with a padding build.
4. **Aria collision is 32 px cells.** Partly VERIFIED (C3). Confirm in mGBA by stepping Soma along a slope and a half-block, and by reading `GetCollisionData 0x08001FE8`.
5. **Fusion OBJ VRAM units for Samus.** Spot check: `include/gba/display.h` defines `VRAM_OBJ_ADDR(tile) (VRAM_OBJ + ((tile) * VRAM_TILE_SIZE))`. VERIFIED that the units are tiles, so Samus's strips start at tiles 0/20/32/52/64/96 of 0x06010000. The mapping mode (1D or 2D) was not found. `DCNT_OBJ_1D (1<<6)` exists, but whether Fusion sets it was not checked. Read `init_game.c` / DISPCNT writes, or use the mGBA tile viewer.
6. **Aria's OBJ budget.** From report 10 (diamondsoul, VERIFIED there): 16 OBJ VRAM slots of 0x800 bytes; index F reserved for the player and E for the weapon; room entity palettes limited to 0xA-0xD; souls on 6-9. That leaves Samus about 2 slots (8 KiB = 256 tiles), which can hold Fusion's ~128-tile Samus strip set plus projectiles only if projectiles fit. Projectile tile needs were not measured. Measure peak use in busy rooms.
7. **Licence of the cvaos apworld.** Spot check: the repo root `LICENSE` is MIT (copyright LLCoolDave and other AP authors), inherited as a fork of ArchipelagoMW/Archipelago. The `worlds/cvaos` folder has no LICENSE of its own. VERIFIED (https://raw.githubusercontent.com/anonymous-heap/Archipelago/main/LICENSE, https://github.com/anonymous-heap/Archipelago/tree/main/worlds/cvaos). LIKELY covered by MIT, but `vendor/` and the Xanthus-derived framework (Xanthus's repo has no licence, per report 10) need separate clearance.
8. **MARS licensing.** Spot check: org page lists `mars-fusion-asm` and `mars-patcher-py` as GPL-3.0, and `mars-mzm-decomp` as MIT. VERIFIED. Forking MARS makes the project GPL-3.0. Its asm reads the base ROM at assemble time (07), so CI cannot build the base patch.
9. **Fusion warm-reboot behaviour.** Spot check: `InitializeGame` runs `DMA3_FILL_32(0, EWRAM_BASE, EWRAM_SIZE)` and `DMA3_FILL_32(0, IWRAM_BASE, IWRAM_SIZE - 0x200)`, installs interrupts, then calls `Sram_ReadAll()`, and sets `REG_IE = VBLANK|DMA2|GAMEPAK`. VERIFIED (https://raw.githubusercontent.com/metroidret/mf/main/src/init_game.c). So SRAM is the only handoff channel that needs no RAM-clear patch. The equivalent cvaos `InitializeGame` RAM clear was described by 03 but not re-checked.
10. **Samus per-projectile damage values.** VERIFIED (C5). Needed for the cross-game damage scaling table.
11. **Fuse relink site lists are complete and correct for moving Aria's base.** Not checked by me (local docs only; report 11 tags the base-relocation use INFERRED). Spot check: none. How to verify: relink Aria to a 0x08800000 base with the lists, then run a full playthrough under an mGBA read trace for any access to the old window. Also obtain explicit permission from fusecv, since there is no licence.
12. **Aria SRAM footprint is about 8 KiB.** LIKELY (arithmetic on VERIFIED slot sizes). Verify by saving all slots in mGBA and diffing the .sav for the last non-0xFF/0x00 byte.
13. **Fusion SRAM layout beyond the slots** (0x6D00-0x7FFF "extra regions"). UNVERIFIED. `struct SaveFile` is still `u8 todo[0x1200]` (VERIFIED, save_file.h). Read `src/sram/*.c` for what sits above 0x6D00 (time attack, sound test, language?).
14. **Thumb BL range is ±4 MiB** (07, LIKELY). Standard ARMv4T fact. Moving each 8 MiB game as a whole keeps internal BLs valid; any cross-game call needs `ldr/bx` or `-mlong-calls`.
15. **mGBA 0.10.5 has no `--script` CLI flag** (07, VERIFIED there). Mostly moot: the lead's own libmgba 0.10.5 C harness `aos-runner` already runs headless and boots Fusion (`--no-aos`) at about 2,600 fps (report 12). Reuse it rather than building mGBA master.
16. **The AoS true-ending check points 0x080D4CF0/F6/FC** (03, 04, 08 via aos_rando). VERIFIED by the source tables. The function `CheckDraculaSoulsEquipped? 0x080D4C98` keeps its question-mark name in DSVEdit, so its semantics need disassembly before Samus can satisfy it through flags.
17. **Fusion free IWRAM 0x03005630-0x030079FF** (MARS). The linker shows no symbol between `gTrackData5` 0x030055F0 and `gInterruptCodePointer` 0x03007FFC. VERIFIED (linker.ld). The IRQ stack (0x03007FA0 down) and user stack (0x03007E60 down) grow into this range, so MARS's end bound at 0x030079FF leaves only about 1 KiB of stack headroom. Check stack depth.
18. **Samus jump apex and Soma metrics** (08). UNVERIFIED and unmeasured. They are needed for logic in both directions. The lead's runner can log them.

---

## 4. Missing topics (what goals 1-4 need that no report covered)

**Goal 1: Samus in Aria**
- **HUD and pause/menus for a foreign character.**
  - Samus needs an energy, missile and PB HUD inside Aria. Aria's HUD reads HP/MP at `0x0201327A+`.
  - Aria's equip and soul menus make no sense for Samus.
  - No report studied either game's HUD code beyond its address.
- **Button mapping conflicts.**
  - Aria: R = guardian soul, L = backdash/Hippogryph, Up+B = bullet soul.
  - Fusion: R = missiles, L = ... (not researched), A+B combos.
  - The input glue is undesigned.
- **Samus in Aria's special objects.** Save statues, warp rooms, Hammer's shop, cutscene triggers (Graham, Mina, Arikado), boss doors and the Chronomage time-stop each expect Soma's states. There is no inventory of which special objects (0x00-0x37) read player state.
- **Asset pipeline for Samus graphics inside Aria.** Graphics must be copied from the user's Fusion ROM at patch time (legal hygiene), but no report designed that extraction step, the palette conversion into Aria's slot map, or the tile footprint of every pose.
- **Projectile and enemy AI interaction.**
  - Samus's beams and bombs as Aria entities, hitting the per-source i-frame system (+0x70).
  - Freezing Aria enemies with Ice Beam.
  - Wave beam through walls.
  - Power-bomb screen effects using Aria's BG layers.

**Goal 2: Soma in Fusion**
- **The scale of the soul system.**
  - About 115 per-soul `Skill*Use` functions, all asm in cvaos.
  - 59 weapons with swing animations.
  - Soma's graphics streamed from about 37 raw 8 KiB pages (report 10), i.e. about 300 KiB of tiles per frame-set.
  - No report sized what subset of souls is realistic in Fusion, or how much Fusion OBJ VRAM is left: rows 0-7 = 512 tiles minus Samus/HUD.
- **Where Soma's state lives in Fusion.** Fusion's EWRAM free space is unknown (01). Soma needs about 0x190 bytes of player block plus graphics buffers.
- **Which Fusion enemies drop which souls** and how a soul drop renders. Fusion enemies drop X parasites.
- **Fusion's level-up/EXP absence.** Soma's stats scale with level. No design for EXP in a world whose enemies grant none.

**Goal 3: Randomizer**
- **Character-dependent logic.** Every room needs logic per character (Samus-in-Fusion, Samus-in-Aria, Soma-in-Aria, Soma-in-Fusion). There is no data model for "requirement depends on the active character", and no rule for when the character can change.
- **Cross-engine enemy randomization feasibility.** Moving an enemy across engines means porting its AI. No report assessed whether this is in scope, or proposed restricting enemy rando to within-game.
- **Map and minimap of the other world.** Fusion's minimap and Aria's 64x40 map grid are separate. There is no design for showing the other world.
- **A unified item model.** What a Missile Tank, E-Tank, Keycard or soul gives each character.
- **Seed and settings UX for the lead's existing web stack.** diamondsoul is a static TypeScript web app, while 07 recommends a Python 3.12 generator. That language split is unaddressed.

**Goal 4: Gameplay loop**
- **When and how the player switches characters** (at portals, at save rooms, freely). Nobody researched precedents for character switching inside one game: Portrait of Ruin partner swap, OoTMM age, Metroid Prime Hunters, Trine.
- **Death, game-over and save semantics across engines.** Both games reload from their own save.
- **Difficulty normalisation** beyond the 10x HP gap: i-frames, knockback and contact damage. Samus's Fusion energy is 99 per tank against Aria damage of tens to hundreds.

**Cross-cutting**
- **CPU budget.** Fusion halts about 10 times per frame (report 12). There is no measurement of idle CPU headroom in either game for hosting a foreign character's per-frame code.
- **Interrupt usage inside a host engine.** Fusion's HBlank/VCount effects (haze, water) against Aria's HBlank DMA double buffer, when foreign code runs in the host.
- **Ownership facts.** Report 12 shows the lead's machine ran a Fusion ROM with CRC32 `0x6C75479C`, title `METROID4USA`, code `AMTE`. That matches the USA ROM accepted by OpenMFOR and MARS. Confirm with the lead that it is a legitimate dump of their own cart, and record its SHA-1 against the decomp's `ca33f434...`.
- **Licence matrix.** No single table covers MIT (mf, mzm, cvaos, DSVEdit, AP, SMZ3, OoTMM), GPL-3.0 (MARS, Randovania, AP Fusion world), CC-BY-SA (MARS graphics), no licence (aos_rando, Xanthus patches, Fuse bundle and relink data), PolyForm Noncommercial (gbarecomp) and CFRU's non-commercial terms.

---

## 5. Top findings that constrain architecture and design

1. **Both games are 8 MiB, both link at 0x08000000, and both fill their 8 MiB.** A single cartridge image needs one game moved to 0x08800000 or higher. The Fusion decomp cannot be relinked yet ("not shiftable", VERIFIED). Aria can probably be moved with fusecv's 36,384-pointer / 22,896-BL relink lists, which the lead already has (report 11), subject to permission.
2. **A two-ROM fallback is cheap and proven.** MARS plus an AP-style client gives a non-linear, item-randomized Fusion today. An AP world for AoS exists (MIT root licence, world unlicensed). A two-ROM design delivers goal 3 without relocation but cannot deliver seamless walk-through transitions.
3. **Game switching should be a warm reboot with an SRAM handoff record.** Fusion's init wipes all EWRAM and almost all IWRAM before reading SRAM (VERIFIED). SMZ3-style RAM templates are an optimisation, not a requirement.
4. **32 KiB SRAM can hold both saves** if Fusion is trimmed to two slots (about 0x4900 + Aria about 0x1F74 + a cross-game block). LIKELY. 64 KiB SRAM is not autodetected by mGBA (VERIFIED by 06), so avoid it.
5. **Samus is a well-isolated C module in `metroidret/mf`.** Her engine interface is 3 clipdata queries, 1 block-break call, a projectile request byte, sound calls, OAM writes and a VBlank DMA of about 128 tiles (VERIFIED, 01). Porting Samus into Aria means writing an adapter for these calls, not reimplementing her.
6. **Aria's player is behind a 2-entry create/update table** (`0x084F10AC`/`0x084F10B4`) selected by `JuliusMode` 0x02013266. Julius is a flag with 32 code references in 24 functions, not a data-driven character system. Either take over the Julius slot (the proven route in DoS hacks) or audit all 32+ sites for a mode value of 2.
7. **Aria's graphics budget is the binding constraint for Samus.** It has 16 OBJ VRAM slots of 2 KiB. Index F is the player and E the weapon. Enemies may use only palettes 0xA-0xD; souls use 6-9.
8. **Soma in Fusion is the larger, less documented half.**
   - Soma's code (player, all souls, weapons) is undecompiled asm, and his physics constants are unmeasured.
   - His graphics are streamed from about 300 KiB of tile pages.
   - Fusion leaves sprites 0x06010000-0x06013FFF and OBJ palette rows 0-7 for the player side, shared with Samus/HUD code that Soma replaces.
   - Expect to ship a subset of souls.
9. **Fusion's openness is solved by MARS (GPL-3.0),** but its asm uses absolute `.org` addresses at a 0x08000000 base and reads the base ROM at assemble time. If Fusion moves, MARS cannot be reused as-is. Keeping Fusion at 0x08000000 and moving Aria preserves MARS.
10. **Collision scales differ.** Fusion uses 16 px blocks with quarter-pixel positions. Aria's evidence points to 32 px collision cells with sub-shapes (VERIFIED in DSVEdit code; still to confirm in-game). Morph tunnels, ladders and ledge grabs have no Aria analogue, and slides/rush/waterfall have no Fusion analogue. Room edits are unavoidable.
11. **Combat differs by about 10x and Fusion's gates are weakness bitflags.**
    - Fusion per-projectile damage is 2-50 (VERIFIED); Aria enemies have 46-1200 HP.
    - Fusion gates enemies and blocks by 7 weakness flags.
    - A per-character attack-class to weakness mapping and HP scaling are required.
12. **The story locks in both games must be flattened.** Fusion's linear event counter (solved by MARS's bitflags) and Aria's Graham three-soul equip check at `0x080D4CF0/F6/FC` (Samus cannot equip souls) both need flag-based replacements.
13. **Each game has its own MP2K variant.** Aria uses stock m4a; Fusion uses an extended MP2K-compatible driver. Foreign SFX means appending sequences and voicegroups to the host's song table. Stop the outgoing driver before a switch.
14. **Testing is already solved locally.** The lead's libmgba 0.10.5 harness boots both ROMs headlessly at about 2,600 fps (report 12). Logic tests can run in public CI. ROM builds that read the base ROM (MARS-style) must run locally.
15. **Design precedent:** every shipped combo randomizer (SMZ3, OoTMM, Z1M1) keeps each character in its own engine. No precedent exists for cross-engine character ports. Findesiecle (several characters in HoD) is the closest and its method is undocumented. Prototype one direction (Samus in Aria, the better-documented side) before committing to both.

---

## Sources used for spot checks
- https://github.com/testyourmine/cvaos and https://raw.githubusercontent.com/testyourmine/cvaos/main/linker.ld
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/constants/gba_constants.rb, https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/dsvlib/tileset.rb, https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/formats/Tileset%20Formats.txt
- https://raw.githubusercontent.com/metroidret/mf/main/README.md, `/linker.ld`, `/src/projectile.c`, `/src/init_game.c`, `/include/structs/save_file.h`, `/include/gba/display.h`, `/include/gba/memory.h`, `/include/macros.h`
- https://raw.githubusercontent.com/metroidret/mzm/main/README.md
- https://github.com/MetroidAdvRandomizerSystem
- https://github.com/anonymous-heap/Archipelago, `/tree/main/worlds/cvaos`, `/main/LICENSE`
- https://raw.githubusercontent.com/StalledStorm/ArchipelagoMine/metroidfusion/worlds/metroidfusion/Items.py
- Local: reports 09-12 in this folder (diamondsoul findings, cited as reports 10-12).

Not reached: a web search for `VRAM_OBJ_ADDR` returned nothing useful; I found the definition by reading the headers directly. The tail of `projectile.c` (ice and diffusion missiles, bombs) was not read.
