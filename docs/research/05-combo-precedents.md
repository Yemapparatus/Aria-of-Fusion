# 05: Combo randomizers, crossover hacks and character-port precedents

Research date: 2026-11-10. Tags: **VERIFIED** means I read it in a source during this session (URL given). **LIKELY** means consistent recollection or indirect evidence. **UNVERIFIED** means from memory and not confirmed.

## Bottom line

- **Both mature combo randomizers keep each game in its own engine and swap the whole machine.** SMZ3 (SNES) and OoTMM (N64) put both games in one ROM. At a transition they quiesce the hardware, load the other game's state, and jump into its main loop. Neither runs one game's character inside the other game's engine. VERIFIED (sources in sections 1 and 2).
- **SMZ3's transition technique fits the GBA well.** It stores pre-captured WRAM/VRAM "template snapshots" of each game in ROM. At a portal door it saves SRAM, kills audio, DMA-copies the other game's snapshot into WRAM/VRAM, restores progress from SRAM, and jumps into the target game's door-loading or overworld-loading routine. One global SRAM flag (`!SRAM_CURRENT_GAME`) routes NMI/IRQ to the right game. VERIFIED from `src/sm/transition.asm`, `src/z3/transition.asm` and `src/common.asm` in tewtal/alttp_sm_combo_randomizer_rom (MIT).
- **Cross-game items are writes into the other game's save data.** When SMZ3 runs SM, the ALttP inventory sits in SRAM buffers (`!SRAM_ALTTP_ITEM_BUF` and others), and SM's pickup code writes ALttP items there. OoTMM holds both saves in RAM (`gOotSave`, `gMmSave`) and writes both back on every save. VERIFIED.
- **Our goals 1 and 2 have no combo-randomizer precedent.** "Samus inside AoS's castle" and "Soma inside the BSL station" are cross-engine character ports. The nearest precedents are much smaller: Stealth's *Knuckles in Sonic 1* (2005) ported the Knuckles object between two closely related engines, and Sorrow's *Revenge of the Findesiecle Deluxe+* puts Julius (AoS), Mega Man, Mario and Simon variants into GBA *Harmony of Dissonance*. VERIFIED that both exist. How their movesets were implemented: UNVERIFIED. Treat goals 1 and 2 as the project's hardest and most novel problem.
- **Two framings exist for goals 1 and 2.** (a) A "character port": run Samus's physics, weapons and animation code inside the AoS engine. (b) A "level port": convert AoS rooms into Fusion's room format and play them in the Fusion engine (and the reverse). Precedents (Knuckles in Sonic 1, Findesiecle) are all character ports within the same engine family. A Fusion decompilation (metroidret/mf, 90.96% of functions, MIT, "not shiftable") makes Samus's code legible. VERIFIED.
- **Design consensus from SMZ3, OoTMM and Z1M1: fixed portals, shared item pool, and a goal of "beat both final bosses".** SMZ3 has 4 fixed portal pairs, and its goal options are "Defeat Ganon and Mother Brain", "Fast Ganon and Defeat Mother Brain" and "All Dungeons and Defeat Mother Brain". It has crystal and boss thresholds for Ganon's Tower, Ganon and Tourian. OoTMM has a single fixed link (Happy Mask Shop and Clock Tower) by default, plus optional cross-game entrance randomization, many "shared item" toggles, and Triforce hunts. VERIFIED.
- **Known failure modes.** These include long early stuck stretches (SMZ3 added "Sword: Early/Uncle" and "Morph: Early/Original" options), mental load ("very draining", needs a tracker), one game's systems fighting the other (OoTMM had to make MM's 3-day-cycle resets permanent), and too few natural crossover points. VERIFIED, with sources per item in section 5.
- **Archipelago is the software-only alternative.** It is MIT-licensed. A Python server shuttles items between independently patched games, and GBA games connect through BizHawk plus a Lua connector (`worlds/_bizhawk`). Core has a Circle of the Moon world (`cvcotm`). There is a community Zero Mission world (lilDavid/Archipelago-Metroid-Zero-Mission). I found no Fusion or AoS world in core. VERIFIED. Archipelago cannot do goals 1 and 2, but it could deliver goal 3's "two worlds" cheaply, or serve as an optional multiworld layer later.

---

## 1. SMZ3 (Super Metroid + A Link to the Past)

### Repositories and licenses
| Repo | What | License | Notes |
|---|---|---|---|
| https://github.com/tewtal/SMZ3Randomizer | C#/.NET generator, web randomizer (samus.link), CLI, `WebGameService` (multiworld), wasm client | MIT, (c) 2020 Thomas Backmark | 718 commits. Submodules `alttp_sm_combo_randomizer_rom` and `sm_randomizer_rom`. VERIFIED |
| https://github.com/tewtal/alttp_sm_combo_randomizer_rom | 65816 assembly patch that builds the combined ROM. `src/{sm,z3,multiworld,data}`, `banks.txt`, `Keysanity.md` | MIT (c) 2020 Thomas Backmark | 249 commits. Last-commit date not shown on the page. VERIFIED |
| https://github.com/Vivelin/SMZ3Randomizer | "SMZ3 Cas' Randomizer" fork: integrated voice/auto tracker, casual/advanced logic, MSU-1, multiworld | MIT | 2,881 commits, C#/WPF. VERIFIED |
| Archipelago `worlds/smz3` | SMZ3 as an Archipelago world | MIT | VERIFIED that the directory exists |

Creator: Thomas "Total" Backmark. It launched publicly on 2018-05-15 as the "Link to the Past + Super Metroid Crossover Randomizer". It started as a joke in a shared Discord. It extended the ALttP randomizer's fill algorithm. VERIFIED (Kotaku, 2018-05-15).

### ROM layout (VERIFIED, `src/main.asm` and `banks.txt`)
- The mapping is **ExHiROM**: `main.asm` starts with `exhirom`, and `sm/hirom.asm` and `z3/hirom.asm` re-map each game. The header reads `"ALTTP+SM RANDOMIZER"` at `$00FFC0` and `$C0FFC0`.
- Bank map:
  - `00-1F`: ALttP code.
  - `40-5F`: ALttP randomizer tables, RNG, custom SM sprites, ALttP extra graphics.
  - `80-BF`: SM code and the SM randomizer patches.
  - `C0-DF`: mostly unused SM banks.
  - `E0-F1`: save-state templates.
  - `F2-F3`: teleport code and tables, plus the SM item table for ALttP items.
  - `F4-F8`: common routines, SPC code, multiworld.
  - `F9-FC`: free space.
  - `FD-FF`: shared credits.
- SRAM: bank `a0` holds the ALttP main save. `a1:6000-732F` holds the SM main save. `a1:7330-7FD0` holds randomizer save data.
- The two games occupied different SNES address segments, which is why both fit at all. VERIFIED (Kotaku).

### How the code coexists (VERIFIED, `src/common.asm`)
- All native and emulation vectors point to stubs.
- `nmi` reads `!SRAM_CURRENT_GAME`:
  - `0` jumps to ALttP's NMI at `jml $0080c9`.
  - Bit 7 set jumps to SM's NMI at `jml $809583`.
  - Other values go to the credits NMI.
- `irq_fastrom` (`$80FC00`) dispatches the same way.
- `reset` always boots into SM (`!SRAM_CURRENT_GAME = $00ff`, then `jml $80841c`). It inits multiworld if configured.
- `copy_to_wram` DMA-copies four 32 KB ROM banks into `$7E0000-$7FFFFF`, using DMA via `$2180`. `copy_to_vram` copies two 32 KB banks into VRAM.

### How a transition works (VERIFIED)

**Trigger, SM side (`src/sm/teleport.asm`).**
- A hook at `$C2E2FA` calls `sm_check_teleport` (`$F24000`), which compares SM's current door ID at `$078D` against `sm_teleport_table`.
- Each entry is 56 bytes: SM door ID, ALttP cave/exit ID, dark-world flag, then 50 bytes of overworld position/scroll data destined for `$7EC140`.
- On a match, `sm_do_teleport` does the following: write the exit and dark-world flag to SRAM, copy the overworld buffer, save the map and SRAM, zero `$A16166/$A16168` (so a death respawns Samus at the ship), fix the SM checksum, then `transition_to_zelda`.

**Trigger, ALttP side (`src/z3/teleport.asm`).**
- A hook at `$02D70F` calls `zelda_check_teleport` (`$F20000`). It matches the cave ID in `$a0` against `zelda_teleport_table` (6-byte entries: cave ID, SM door ID, SM exit ID).
- `zelda_do_teleport` writes `!SRAM_SM_EXIT`, autosaves, saves randomizer RAM, then calls `transition_to_sm`.

**`transition_to_zelda` (`$eaf800`, in `src/z3/transition.asm`).**
1. `sei`. Disable NMI and autojoy (`$4200`) and HDMA (`$420c`). Force blank (`$2100=$8f`).
2. `zelda_spc_reset`: put the N-SPC in upload mode and kill MSU-1. The comment says this must happen "before switching RAM contents".
3. Wait for a fresh vblank.
4. Load the ALttP VRAM template from banks `$e4-$e5` and the WRAM template from banks `$e0-$e3`. Set SP=`$01ec` and `!SRAM_CURRENT_GAME=0`.
5. Copy ALttP SRAM into `$7EF000+`. Fix the checksum. Copy the SM item SRAM into `!SRAM_SM_ITEM_BUF`.
6. Restore state:
   - Blank CGRAM and restore the DMA registers.
   - Set the exit ID in `$a0` and the dark-world flag in `$7ef3ca`.
   - Restore equipment. Redraw the HUD (`$0dfa78`). Load graphics (`$00e310`, `$09c499`). Rebuild dialog pointers.
   - Restore PPU registers from ALttP's mirrors.
7. Re-enable NMI and IRQ. Copy the overworld buffer into `$7ec140`. `jml $02b6fb` (the pre-overworld module).

**`transition_to_sm` (`$eafd00`, in `src/sm/transition.asm`).** The same pattern in the other direction:
- Choose between two SM templates: `sm_wram`/`sm_vram` (`$e6-$e9`, `$ee-$ef`) or a `_right` variant (`$ea-$ed`, `$f0-$f1`), by the door's direction bits.
- Fix the SM checksum (`$a16000/$a16008` plus mirrors). Call SM's own load-SRAM routine `$818085`. Redraw the HUD (`$809a79`). Upload the SM SPC engine.
- Set door `$078d`. Call `sm_setup_door`. Set game mode `$0998=$0b` (loading door). Jump into the main loop at `$82897a`.

**Interpretation.** The game is not resumed from an arbitrary save state. It is booted into a known, frozen moment (a template snapshot taken just before a door load), then patched with the real progress from SRAM and handed to the engine's own door/area loader. This avoids storing a full RAM image of the "other" game at runtime. LIKELY reading of the code above, consistent with the Kotaku quote about "creative use of save states".

### RAM/SRAM handling and cross-game items (VERIFIED)
- SM's save, load and death behaviour must not clobber ALttP progress. `sm_load_hook` snapshots ALttP SRAM ranges into buffers: `$300-$3FF` (items) to `!SRAM_ALTTP_ITEM_BUF`, `$420-$467` to the stats buffer, and `$4E0-$4EF` to the small-key buffer. `sm_save_hook` writes them back. The comment says this prevents ALttP progress being lost when Samus dies.
- ALttP mirrors this with `zelda_copy_sm_items`/`zelda_save_sm_items`, which copy `$80` bytes of SM item SRAM to and from `!SRAM_SM_ITEM_BUF`.
- **Granting an ALttP item while in SM** (`src/sm/items.asm`):
  - Randomizer item IDs below `$B0` are ALttP items and map to local index `$40+`. IDs `$B0` and above are SM items.
  - SM's PLM item blocks (`plm_items` at `$84efe0`: visible, chozo and hidden variants) call `i_pickup`. That routes to `receive_sm_item` or `alttp_item_pickup`.
  - `alttp_item_pickup` reads `alttp_item_table` (8 bytes per entry: SRAM offset, value, type, message ID). It writes into `!SRAM_ALTTP_ITEM_BUF` with per-type logic (progressive items, bottles, heart pieces, boots/flippers bits, dungeon keys), then calls `zelda_fix_checksum`.
  - Custom item graphics are loaded from `data/newitems.bin` at `$898000`. Message boxes are added through `$858080`.
- Multiworld pickups set `$7ffafe` and show a "sent/received" box with player names.

### Design (VERIFIED unless noted)

**Portals: four fixed pairs**, from `sm/teleport.asm` plus the community doc:

| ALttP side | SM side |
|---|---|
| Lake Hylia Fortune Teller | Crateria Map Room |
| Death Mountain (back of Old Man cave) | Norfair Map Room |
| Dark World Ice Rod cave (right) | Maridia Missile Refill |
| Misery Mire right shed | Lower Norfair (former Golden Torizo energy refill) |

- The SM side uses blue doors, so no missiles or power bombs are needed to use a portal.
- The portals create new logic shortcuts. Examples: Lower Norfair is reachable without Gravity or Hi-Jump, Death Mountain is reachable from Upper Norfair without Gloves, Lamp or Flute, and Wrecked Ship is reachable without Power Bombs.
- One reset rule: `sm_do_teleport` zeroes the SM save-station pointer so that dying in SM after a portal respawns Samus at the ship.

**Goal and options** (`Randomizer.SMZ3/Config.cs`):
- `Goal`: DefeatBoth ("Defeat Ganon and Mother Brain") / FastGanonDefeatMotherBrain / AllDungeonsDefeatMotherBrain.
- `OpenTower` and `GanonVulnerable`: 0-7 crystals, or random.
- `OpenTourian`: 0-4 bosses, or random.
- `KeyShuffle`: None or Keysanity.
- `SwordLocation`: Randomized / Early / Uncle assured.
- `MorphLocation`: Randomized / Early / Original.
- `Z3Logic`: Normal / NMG / OWG.
- `SMLogic`: Normal / Hard.
- `GameMode`: Single player / Multiworld.

**Item pool.**
- Both games' items share one pool and can land in either world.
- In Archipelago, other-world items show as a Power Star (ALttP) or an arrow-badged sprite (SM). Keysanity puts dungeon maps, compasses and keys plus SM keycards into the pool (the `Keycard*` options in Archipelago).
- The community doc notes that keys can lock themselves in some dungeons under normal key rules.

**Seed length.**
- Racetime.gg SMZ3 "Beat the games" category: 1,400 races. Leaderboard best times run from 1:04:01 (fastest) to about 3:07 among the top 30 personal bests. VERIFIED.
- Casual completions are much longer, perhaps 3 to 6 hours. UNVERIFIED.

**What players say.**
- Praise: "a lot of fun". Complaint: "definitely very draining", because it needs much more planning (Andy Laso, Kotaku 2018).
- A tracker is "virtually requisite" (TV Tropes).
- Reddit complaints, seen only as search snippets because the page itself was unreachable: seeds with all four swords locked in SM, Morph locked deep in an ALttP dungeon, and needing low-resource early-game ALttP play "since you often lack resources until you reach Super Metroid". LIKELY.

---

## 2. OoTMM (Ocarina of Time + Majora's Mask)

**Repository.** https://github.com/OoTMM/OoTMM. MIT, author Maxime Bacoux "Nax". 7,513 commits, 85 open issues; activity in 2026 is plausible but not dated on the page.
- It is a pnpm/Nx monorepo with these packages: `core`, `data`, `desktop`, `generator`, `gui`, `logic`, `tools`, `web-components`, `web`.
- The native code is in `packages/generator/src/{common,oot,mm}`, built with CMake, Ninja and n64-ultra. The TypeScript generator and web UI are at ootmm.com.
- Inputs: OoT U/J 1.0 and MM U, big-endian. VERIFIED.
- Related projects: ComboShip (https://github.com/Varuuna/ComboShip) runs OoTMM seeds on the Ship of Harkinian / 2 Ship 2 Harkinian PC ports, with online multiplayer. Decryptu/ootmm-decrypted is an Archipelago world for OoTMM. VERIFIED from search snippets.

### Architecture (VERIFIED: Nax's blog part 02 plus source)

**ROM.**
- Both 32 MiB games are concatenated: OoT in the low half and MM in the high half. OoT boots unchanged.
- MM is patched so every cartridge address is offset by 32 MiB. The build script patches MM's DMA table at `0x7430` and several hard-coded, mostly audio, offsets.
- `doc/ROM.txt` defines VROM bases: native `0x00000000`, foreign `0x04000000`, custom `0x08000000`. Object-ID bases are native `0x0000`, foreign `0x1000` and custom `0x2000`. The "foreign" object range implies OoTMM can load the other game's objects inside a game. LIKELY.

**Game switch** (`packages/generator/src/common/switch.c` and `switch.S`).
1. `comboGameSwitch(play, entrance)` stores the destination entrance and save index in `gComboCtx`, then calls `Save_DoSave(play, SF_OWL)`.
2. It disables interrupts. `waitSubsystems()` halts the RSP, waits for the DPC, AI, PI and SI to go idle, and turns off the VI.
3. `comboGameSwitch2` moves the stack to `0xa0800000` and jumps to the uncached alias of `comboGameSwitch3`.
4. `comboGameSwitch3` DMA-loads the other game's boot segment from cart (`FOREIGN_OFF`) into `FOREIGN_DRAM` and resets the PI. `Context_Export()` publishes `gComboCtx`.
5. `comboGameSwitch4` invalidates the I-cache and D-cache and `jr`s to the new entry point.

So this is essentially a warm reboot into the other game, with a context block passed in RAM. The original prototype triggered in OoT's `Play_Init` on entrance `0x1d1` (Happy Mask Shop).

**Save** (`doc/SaveLayout.txt`, `common/save.c`).
- Flash layout:

  | Offset | Contents |
  |---|---|
  | `0x00000` | OoT saves (32 KB) |
  | `0x08000` | MM slot 1 plus backup |
  | `0x10000` | MM slot 2 plus backup |
  | `0x18000` | Custom/shared slot 1 |
  | `0x1C000` | Custom/shared slot 2 |

- Each build compiles the foreign game's save struct: an OoT build contains `gMmSave`, and an MM build contains `gOotSave`. `Save_ReadForeign` loads it, together with `gSharedCustomSave`.
- `Save_Write` always writes both games' saves after `comboSyncItems()`.
- Cross-game items are therefore granted by mutating the foreign save struct in RAM, which is flushed on save. The struct is VERIFIED. That grants go exactly this way is LIKELY.

**Fixed link.** The Happy Mask Shop door in OoT and the Clock Tower door in MM, chosen for their thematic connection.
- To make the link work, MM's 3-day cycle is paused while you are in OoT.
- Chest and door state survives Song of Time resets, because those chests can contain OoT items.
- The masks and the Deku Mask go into the item pool, and a random song replaces Song of Healing on the first entry to MM.

VERIFIED (nax.io part 01).

### Design options (VERIFIED, `packages/core/src/settings/data.ts`)
- **`games`**: `ootmm` / `oot` / `mm`. The combo tool also works as a single-game randomizer, which is worth copying.
- **Goal** (`goal`):
  - `any` (Ganon or Majora), `ganon`, `majora`, or `both` (any order).
  - `triforce`, with `triforceGoal` (default 20) and `triforcePieces` (default 30, max 999).
  - `triforce3` (Power, Courage and Wisdom parts, with hints).
  - `triforceSharedMulti` (pieces shared across a multiworld).
- **Shared items**: about 70 boolean `shared*` toggles. Each makes one item count in both games, for example `sharedBows`, `sharedBombBags`, `sharedHookshot` (which becomes progressive), `sharedOcarina`, `sharedHealth` (combined into 44 Heart Pieces + 6 Containers + Double Defense), `sharedMasks*`, `sharedSong*` and `sharedSouls*`.
- **Cross-game entrance randomization**: most `er*` pools take `none` / `ownGame` / `full`, where `full` mixes the two games. The pools are:
  - `erBoss`, `erDungeons`, `erGrottos`, `erIndoors`, `erRegions`, `erOverworld`, `erMixed`, `erWallmasters` and `erOneWays`.
  - `erWarps`, which also takes `ootOnly`/`mmOnly`.
  - `erIndoorsGameLinks`, which shuffles the Mask Shop/Clock Tower game links themselves.
  - Flags `erDecoupled`, `erNoPolarity` and `erSelfLoops`.
- **Cross-game age**: `crossAge` (adult Link entering MM stays adult) and `adultMaskMm`. These are examples of porting a mechanic across the game boundary.
- **Ported mechanics behind settings**: for example MM's Ice Arrow platforms made available in OoT (nax.io part 01). This is the closest thing in the combo-rando world to our "character moveset in the other world", but it is item-level, not character-level.

---

## 3. Other combo/crossover randomizers and Archipelago

**Z1M1 (NES Zelda 1 + Metroid 1)**
- By METALMACHINE. Released 2018-05-31 per Kotaku's game page; the site says "(c) 2018-2020". https://z1m1.info/. VERIFIED.
- Special portals are added to each game. Equipment and items from both games are shuffled across both worlds; the examples given are Triforce pieces in Norfair, Morph Ball in a dungeon, and the wooden sword on a Chozo statue.
- **Win condition**: all 8 Triforce pieces, plus defeat or find the totems of Kraid and Ridley, plus Mother Brain, plus Ganon. VERIFIED.
- Technical details are not documented anywhere I could reach: how two NES games share one ROM or mapper, and how portals swap state. UNVERIFIED. A search snippet claims an earlier work by the same developer was emulator-only because of heavy Lua scripting; unverified.
- Gameplay loop: the same as SMZ3, with forced back-and-forth driven by gating items.

**Sonic 3 & Knuckles lock-on** (official, 1994). This is the original "two games joined" precedent: S&K plus S3 forms one continuous game, and S&K plus Sonic 2 makes Knuckles playable in Sonic 2. LIKELY; well known, but I did not read a primary source this session.

**ComboShip.** OoTMM on PC ports. Both games run in one application, with online multiplayer. VERIFIED from a search snippet.

**Searches with no result.** I found no SMW+SM combo, no Mario, Kirby, Mega Man or DK crossover randomizer, and no GBA combo randomizer of any kind. A search snippet mentioned a planned four-game Z1/M1/SM/ALttP project; unverified and probably stale.

**Archipelago** (https://github.com/ArchipelagoMW/Archipelago, MIT). VERIFIED.
- **Architecture**: a Python generator builds a multiworld from per-game "worlds" (`.apworld`). A server routes items. Per-game clients patch the ROM and poll emulator memory.
- **GBA clients**: these use `worlds/_bizhawk` (`BizHawkClient`). Python talks over a socket to `connector_bizhawk_generic.lua` running in BizHawk. It offers `read`/`write`, `guarded_write` (write only if the guard bytes still match), and `lock`/`unlock` (discouraged, causes stutter). A world implements `validate_rom` and `game_watcher`. SNES games use SNIClient.
- **Relevant worlds in core** (folder listing, possibly truncated): `cvcotm` (Castlevania: Circle of the Moon, GBA), `mmbn3`, `pokemon_emerald`, `sm`, `alttp`, `smz3`, `tloz`.
- **No `mzm`, Fusion or AoS world in core.** A community Zero Mission world exists at https://github.com/lilDavid/Archipelago-Metroid-Zero-Mission (MIT, 428 commits; base patch source in `lilDavid/MZM-Archipelago`).
- **What it gives us**: goal 3 ("two worlds joined, items shuffled across") without a combined ROM. Two patched ROMs run in two emulator windows (or one player each), with item sends over the network.
- **What it cannot do**: goals 1 and 2 (characters crossing engines) and seamless area transitions. The player switches emulator windows instead of walking through a door. Our combined ROM could still expose an Archipelago-compatible client later, as SMZ3 does (`worlds/smz3`).

---

## 4. Character-port precedents (real moveset, not a sprite swap)

| Precedent | Platform | What was ported | How / effort | Status |
|---|---|---|---|---|
| **Knuckles in Sonic 1** (Stealth, Sept 2005) | Genesis | Knuckles (glide, climb, spindash) into Sonic 1 | Ported the Knuckles object from *Knuckles in Sonic 2* (lock-on), keeping S2's behavioural quirks. Knuckles' sprites were forced into Sonic 1's palette. Sega itself did not do this, partly because of palette conflicts (shared blue palette lines across S1 objects and art) and level design built around Sonic. Called the "Holy Grail" of Sonic hacking. A 2023 update by Gavin Graham fixed the colours. | VERIFIED (Sonic Retro and s3unlocked blog via search, s3unlocked fetched) |
| **Castlevania HoD: Revenge of the Findesiecle Deluxe+** (Sorrow; base by PUNKEMNX & TonyJih 2007, Deluxe+ 2021, "Simons Update" v2.2.47 Feb 2023) | **GBA** | 14 characters selectable by name code in *Harmony of Dissonance*: Julius (from **AoS**, with theme, menu, level-up, sub-weapons, items), Mega Man, Mario, several Simon variants (SCIV, Haunted Castle, NES), John Morris, Eric Lecarde, Maxim, Axe Armor | Implementation not described anywhere I could reach. It is probably a reimplementation inside HoD's player code using HoD's own systems. Multi-year, single-hacker effort. **This is the closest GBA precedent to "Belmont-family character in another GBA Castlevania engine", and the only one with a non-Castlevania character (Mega Man) in an IGA-vania engine.** | Existence VERIFIED (timeextension.com). Method UNVERIFIED |
| AoS character hacks by caminopreacher ("Persephone", "Castlevania: Call of Chaos" with Dracula) | GBA | New player character in AoS | A reviewer said Call of Chaos feels more like a palette swap than a new mode | VERIFIED via search snippet only |
| DoS "Playable Yamcha" | DS | Fully custom Julius-mode character in Dawn of Sorrow, with skills, voice lines and animations | Unknown | VERIFIED via search snippet only |
| **Super Mario Bros. Crossover** (Jay Pavlina / Exploding Rabbit, 2010-04-27; v2.0 2012-02-09) | Flash fan game | Mega Man, Samus (morph ball, bombs), Simon (whip, sub-weapons), Link, Bill Rizer, Ryu Hayabusa, Bass, Sophia III in SMB1 levels | A full reimplementation, not a ROM hack. Power-ups were remapped per character (a Fire Flower gives Simon a fire whip). It is the best *design* precedent for "foreign character with their own moveset in another game's levels", including how to remap pickups per character. | VERIFIED |
| Zero Mission and Fusion engine-sharing hacks | GBA | Fusion elements injected into ZM | Reddit says there are "a lot of romhacks that inject elements of fusion into zero mission, but virtually no fusion reworks". MAGE (biospark) edits both games and has a physics editor. | VERIFIED via search snippet |
| SM64 decomp character mods, Smash mods (Project M, Dread-Samus for SSBU) | N64/PC | Samus kits | Fighting-game movesets, not platformer ports | Not relevant beyond inspiration |

**Takeaways for Fusion and AoS.**
1. Every successful ROM-hack character port I found moves a character between engines of the same family (S2 to S1; AoS, NES and SCIV characters reimplemented inside HoD's player system). None moves a character into an unrelated engine.
2. Fusion and AoS are unrelated engines (Nintendo R&D1 vs Konami KCET). Samus in AoS will therefore almost certainly be a reimplementation of her state machine against AoS's entity, collision, sprite and palette systems, not a code transplant. Fusion's decomp (https://github.com/metroidret/mf: 3,281/3,607 functions, 90.96%; US only; agbcc; MIT; README says "not shiftable", don't base work on it yet) and ZM's decomp (`metroidret/mzm`) make her logic readable as C. VERIFIED.
3. The Knuckles case shows palette and level-design compatibility are first-class problems. Samus's arm-cannon shots, morph-ball tunnels, wall-jumps and shinesparks need geometry AoS rooms don't have. Soma needs vertical space and breakable walls that BSL rooms may not provide.

I found no hack that puts Samus into a Castlevania, or Soma or any Belmont into Fusion or Zero Mission (search across romhacking listings, Metroid Construction and general web). VERIFIED absence in what I could search; it may exist unindexed.

---

## 5. Game-design lessons

**What makes combos fun (VERIFIED where cited)**
- **Interleaving.** Shuffled gating items force multiple trips: "you'll move between them several times" (Kotaku on Z1M1). Each game unlocks the other.
- **Portal-created shortcuts as a design asset.** SMZ3's portals open new logical routes, such as Lower Norfair without Gravity and Death Mountain without Gloves (community doc). Portal placement is level design.
- **Thematic crossover points.** OoTMM's Mask Shop and Clock Tower (Nax).
- **Shared mechanics where the games overlap.** OoTMM's `shared*` items. A bow found once works in both, which cuts redundant pickups.

**Failure modes (VERIFIED unless noted)**
- **Early stuck stretches.** SMZ3 had to add Early and Uncle sword options and Early and Original Morph options. Reddit reports of "all 4 swords in SM" and low-resource ALttP early game appear in search snippets only. LIKELY.
- **Cognitive load and length.** "Definitely very draining… requires much more planning" (Kotaku). A tracker is close to mandatory (TV Tropes). The Cas' fork built an auto-tracker with voice for exactly this reason.
- **One game's rules fighting the combined progression.** MM's 3-day reset relocking chests and doors had to be made permanent (Nax). For us, AoS's soul drops are RNG-based enemy drops and Fusion's progression is scripted (Navigation rooms, Data Rooms, mandatory events). Both will need flattening into "checks". AoS soul drop mechanics: LIKELY.
- **Too few crossover points.** OoTMM had far fewer spare doors than SMZ3 (Nax). Solved by optional cross-game entrance shuffle.
- **Death and save semantics across the boundary.** SMZ3 resets Samus's respawn to the ship after a portal, and guards ALttP progress against SM death reloads with buffers. For us: decide what a death in the "other" world reloads.
- **Transition tedium.** SMZ3 transitions are a door plus a full reload. I found no direct complaints, which suggests the cost is tolerable at about 4 links. A GBA swap of about 400 KB of RAM templates should be fast. UNVERIFIED.

**Win conditions seen**
- Beat both final bosses (SMZ3 default, Z1M1, OoTMM `both`).
- Beat either one (OoTMM `any`).
- Threshold gates on the final areas (SMZ3 crystals for the Tower and Ganon, bosses for Tourian).
- "All dungeons" (SMZ3).
- Collect-a-thon hunts (OoTMM Triforce `triforceGoal`/`triforcePieces`, `triforce3`).

**Co-op and multiworld**
- SMZ3 has in-ROM multiworld: `src/multiworld`, `mw_init`, a "sent/received" message box with player names, and `WebGameService` in the generator repo. It is also an Archipelago world.
- OoTMM has `triforceSharedMulti` and an AP world. ComboShip adds online play.
- For a GBA project, Archipelago via BizHawk is the realistic multiworld path. mGBA has scripting (Lua since 0.10), but Archipelago's GBA tooling targets BizHawk. LIKELY.

---

## What this means for the project

**What we can reuse**
- **SMZ3's transition recipe, almost line for line, as a design pattern.** The code is SNES-specific; the pattern is:
  1. Hook each game's door-transition routine.
  2. Look up the door in a portal table.
  3. Save progress.
  4. Silence audio.
  5. Disable interrupts and blank the display.
  6. Load a pre-captured RAM/VRAM template of the target game from ROM.
  7. Set a "current game" flag that IRQ handlers read.
  8. Restore progress from SRAM or shared buffers.
  9. Hand the target door/room to the engine's own room loader.

  On the GBA this maps to: EWRAM 256 KB, IWRAM 32 KB, VRAM 96 KB, palette and OAM templates (about 386 KB per template); a shared IRQ vector at `0x03007FFC` set per game; and the Sound/DMA channels stopped first. GBA memory sizes: LIKELY (standard hardware facts). Both Fusion and AoS USA are believed to be 8 MB ROMs, which gives about 16 MB of 32 MB used. LIKELY; verify against the lead's ROM headers.
- **Config surface to copy.** SMZ3's Goal enum and thresholds (OpenTower, GanonVulnerable, OpenTourian), Sword and Morph location guarantees, and Keysanity. OoTMM's `games` single/combo switch, `shared*` items, `er*` none/ownGame/full scoping, and Triforce-hunt goal.
- **Licenses.** SMZ3 (both repos), OoTMM, Archipelago, the mf/mzm decomps and lilDavid's MZM AP world are all MIT, so we may reuse code with attribution.
- **Archipelago `_bizhawk` client model** as a later multiworld add-on.

**The hard problems**
1. **Cross-engine character ports (goals 1 and 2).** No precedent at this scale. The project must choose between:
   - (a) Reimplementing Samus as a player mode inside AoS's player code, Findesiecle-style. This needs AoS player and entity internals plus OBJ VRAM and palette budget for Samus's sprites. AoS's player graphics streaming is unknown to me.
   - (b) Porting AoS room data into Fusion's engine, and BSL rooms into AoS's engine. This is a level port; the character stays native. It may be easier for physics fidelity but harder for enemies and events.
   - (c) A hybrid.

   Prototype one direction before committing.
2. **Mechanic mismatches.** Samus has no MP or souls; Soma has no missiles or energy tanks. Each needs mappings: which pickups mean what for each character, as in SMB Crossover's per-character power-up remapping. Rooms need checks for the visiting character's traversal (morph tunnels and shinespark blocks vs. bat form, double jump, Malphas). This is logic work on top of engine work.
3. **Two save formats and save-RAM coexistence.** Each game has its own SRAM/flash save type and size; the AoS and Fusion save types are UNVERIFIED here. SMZ3's checksum fixing and cross-buffers are the model.
4. **Fusion's scripted progression** (Navigation and Data rooms, story locks, and probably the SA-X events) will need the same flattening OoTMM did to MM's time cycle.
5. **Audio engines.** Both games use their own sound drivers on the GBA's DirectSound plus PSG. The swap must stop one driver cleanly before the other starts, as SMZ3's SPC reset does. UNVERIFIED which drivers (possibly MP2K/"Sappy" for Fusion; Konami's own for AoS).

**Recommended next steps**
1. Read the full `src/sm/transition.asm`, `src/z3/transition.asm`, `src/common.asm`, `src/sram.asm` and `src/sm/teleport.asm` in tewtal/alttp_sm_combo_randomizer_rom as the reference implementation for the transition layer.
2. Build a "portal spike" first: one Fusion door that warm-reboots into one AoS room and back, using captured templates, with no item shuffle. This validates RAM, IRQ and audio coexistence before any character-port work.
3. In parallel, run a feasibility study on Samus-in-AoS (option a vs b) using the mf decomp's Samus code (`src/samus*` presumably; UNVERIFIED path) and AoS player RAM knowledge from the lead's randomizer.
4. Start with fixed, thematic portal pairs (SMZ3 has 4), then add cross-game entrance shuffle as an OoTMM-style `none/ownGame/full` option.
5. Default the goal to "defeat both finals" with configurable thresholds. Add a hunt goal and Early-mobility guarantees from day one.

## Open questions
- **How Z1M1 fits both NES games and switches between them.** Answer by reading z1m1.info download notes or METALMACHINE's GitHub, or by asking the lead.
- **How Findesiecle Deluxe+ implemented Mega Man and Mario movesets in HoD.** Answer via the hack's readme on romhacking.net (not fetched) or the author's posts.
- **Whether a Metroid Fusion or Aria of Sorrow Archipelago world exists outside core.** Answer via the Archipelago Discord or the community apworld index.
- **Whether a public AoS decompilation or disassembly exists.** None was found.
- **Typical casual SMZ3 and OoTMM seed length, and player sentiment.** Reddit was unreachable (mirror refused the connection). Racetime medians could be computed from race pages.
- **The exact SRAM sizes, save types and sound drivers of Fusion USA and AoS USA.** Other research topics should cover these.
- **Whether OoTMM grants foreign items by direct writes to `gMmSave`/`gOotSave` or via a queue.** Answer by reading `common/item/*.c` and `comboSyncItems`.

## Sources
- https://github.com/tewtal/SMZ3Randomizer : SMZ3 generator repo, MIT, submodules, tree.
- https://github.com/tewtal/alttp_sm_combo_randomizer_rom : SMZ3 ROM patch repo, MIT.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/banks.txt : bank and SRAM map.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/src/main.asm : ExHiROM, include list.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/src/common.asm : vectors, `!SRAM_CURRENT_GAME` dispatch, `copy_to_wram`/`copy_to_vram`.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/src/sm/transition.asm : `transition_to_sm`, SM templates, SRAM buffers.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/src/z3/transition.asm : `transition_to_zelda`.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/src/sm/teleport.asm : SM portal table and hook.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/src/z3/teleport.asm : ALttP portal table and hook.
- https://raw.githubusercontent.com/tewtal/alttp_sm_combo_randomizer_rom/master/src/sm/items.asm : cross-game item pickup.
- https://raw.githubusercontent.com/tewtal/SMZ3Randomizer/master/Randomizer.SMZ3/Config.cs : SMZ3 option enums.
- https://github.com/Vivelin/SMZ3Randomizer : Cas' fork, MIT.
- https://docs.google.com/document/d/1fP-DRbuROuQ-zifwKftuV-Paoh0_GGYErLGv3VVAg7Y/mobilebasic : community crossover guide (portals, logic).
- https://archipelago.gg/games/SMZ3/info/en and https://archipelago.gg/games/SMZ3/player-options : AP SMZ3 info and options.
- https://racetime.gg/smz3/leaderboards : SMZ3 race best times.
- https://kotaku.com/inside-the-wild-new-mash-up-of-link-to-the-past-and-sup-1826049172 : SMZ3 origin, technique, reactions (2018-05-15).
- https://github.com/OoTMM/OoTMM : OoTMM repo, MIT.
- https://raw.githubusercontent.com/OoTMM/OoTMM/master/doc/ROM.txt , .../doc/SaveLayout.txt , .../doc/OoT-MMap.txt : layouts.
- https://raw.githubusercontent.com/OoTMM/OoTMM/master/packages/generator/src/common/switch.c and switch.S : game switch.
- https://raw.githubusercontent.com/OoTMM/OoTMM/master/packages/generator/src/common/save.c : foreign save handling.
- https://raw.githubusercontent.com/OoTMM/OoTMM/master/packages/core/src/settings/data.ts : goal, shared and ER settings.
- https://nax.io/ootmm-part-01 : OoTMM design write-up. https://nax.io/ootmm-part-02 : OoTMM technical write-up (part 03 returns 404).
- https://z1m1.info/ , https://sites.google.com/site/gamerandomizers/multi/zelda-1-metroid-1-crossover , https://kotaku.com/games/zelda-1-slash-metroid-1-combo-randomizer : Z1M1.
- https://github.com/ArchipelagoMW/Archipelago (LICENSE, `worlds/`, `worlds/_bizhawk`) : Archipelago.
- https://github.com/lilDavid/Archipelago-Metroid-Zero-Mission : community MZM AP world.
- https://github.com/metroidret and https://github.com/metroidret/mf : Fusion and ZM decomps.
- https://timeextension.com/news/2023/02/popular-castlevania-harmony-of-dissonance-hack-gets-impressive-new-update : Findesiecle Deluxe+ characters.
- https://s3unlocked.blogspot.com/2017/10/why-no-knuckles-in-sonic-1.html : Knuckles palette and level-design constraints, Stealth's port.
- https://info.sonicretro.org/Knuckles_in_Sonic_1 (seen via search snippet) : Knuckles in Sonic 1.
- Super Mario Bros. Crossover: https://kotaku.com/play-super-mario-bros-as-mega-man-link-samus-and-mo-5526401 and the TCRF page (search snippets).

**Unreachable:**
- samus.link/information (empty shell).
- Reddit mirrors (connection refused).
- zeldadungeon.net OoTMM article (403).
- nax.io/ootmm-part-03 (404).
- romhacking.net readme for Findesiecle (only reachable through a third-party mirror, deliberately not used).
