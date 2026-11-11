# 02: Existing Metroid Fusion randomizers and open-world patches

Research date: 2026-11-10. Confidence tags: **VERIFIED** means I read it in the cited source during this session. **LIKELY** means indirect evidence or consistent inference. **UNVERIFIED** means from memory or not confirmed. All addresses are for Metroid Fusion (USA) unless stated otherwise. GBA ROM addresses are written as the bus address (`08xxxxxx`), and RAM addresses are `03xxxxxx` (IWRAM) or `02xxxxxx` (EWRAM).

## Bottom line

- **MARS is the current Fusion randomizer base, and it is alive.** The GitHub org `MetroidAdvRandomizerSystem` has 3 public repos: `mars-fusion-asm` (armips assembly, GPL-3.0, 1,077 commits, release 0.14.1 on 2026-10-24), `mars-patcher-py` (Python library, GPL-3.0, PyPI `mars-patcher` 0.18.1 on 2026-10-24), and `mars-mzm-decomp` (a Zero Mission decomp fork, MIT). There are no repos named `mars-patches` or `mars-fusion`. VERIFIED.
- **Two-layer architecture.** The asm repo builds a fixed base ROM, distributed as `m4rs.bps` inside the release zip `Randomizer.Patches.zip`, plus a few optional IPS files. The Python patcher applies that BPS to an unmodified USA ROM. It then writes a seed described by a JSON document (draft-07 schema `schema.json`) into tables at fixed or pointer-indirected ROM addresses. VERIFIED.
- **MARS already makes Fusion fully open.** It replaces the linear event counter with per-location and per-story bitflags (`MiscProgress` at `030006ACh`). Bosses, data rooms and security rooms can be done at any time and in any order. Security levels are split, so L3 does not imply L1/L2. SA-X patrols, the Boiler meltdown and the reactor outage are removed. The goal is N Infant Metroids, then SA-X, then Omega. Warp-to-start replaces sleep mode. VERIFIED (changelog plus asm sources).
- **Location model: 23 major and 103 minor, 126 in total.** Majors are bosses, data rooms, security rooms, and three event consoles (Boiler, Animals, Auxiliary Power). Minors are tank blocks keyed by `(area, room, block_x, block_y)`. Every location stores an upgrade byte, a message byte and a jingle byte; minors also store a sprite byte. VERIFIED.
- **Foreign items are already solved in principle.** Both Randovania and the Archipelago world place other players' items as upgrade `NONE`/`None`, with a custom sprite (`RANDOVANIA`, `ARCHIPELAGO_COLOR`, `ARCHIPELAGO_MONOCHROME` and others) and a custom two-line message. The in-game grant does nothing. An external client (Archipelago BizHawk client) reads location bitflags from RAM and writes received items directly into Samus's RAM inventory. MARS has no in-ROM multiworld mailbox yet: issue #296 is open, a brainstorm only. VERIFIED.
- **Randovania supports Fusion** (STABLE, since Randovania 10.0.0, 2025-08). It has a full logic database in `randovania/games/fusion/logic_database/*.json`, 12 trick categories, and door lock rando since 10.7.0 (2026-05). As far as I could see there is no Fusion multiworld connector. VERIFIED / LIKELY.
- **The Archipelago world is third-party,** not in core AP: `StalledStorm/ArchipelagoMine`, branch `metroidfusion`, `worlds/metroidfusion`, v1.22.5 on 2026-11-09, GPL-3.0. It vendors `mars_patcher` and patches through an `APProcedurePatch` (`.apmetfus`). It talks to BizHawk through the generic BizHawk client (system "GBA"). It supports elevator and sector-tube shuffle, DeathLink and hints. VERIFIED.
- **MFOR** (Kazuto88, about 2021 to 2022) was the earlier closed-source Fusion randomizer: Python 3.8, BPS output, USA ROM with CRC32 `6C75479C`. Only a decompiled-bytecode reconstruction (OpenMFOR) exists. It is obsolete and should not be a base. VERIFIED / LIKELY.
- **Reuse verdict.** Building on MARS is technically and legally feasible, but GPL-3.0 makes the combined patcher and the combined asm GPL-3.0. This is probably acceptable for a romhack randomizer, but the lead must decide it. The MARS asm assumes a 16 MB-or-smaller Fusion ROM layout with free space at `087D0000h` to `087FFFFFh`. It cannot be dropped into an Aria of Sorrow ROM as-is. See "What this means".

---

## 1. MARS (Metroid Advance Randomizer System)

### What exists (VERIFIED, https://github.com/MetroidAdvRandomizerSystem)

| Repo | Language | License | Last activity | Notes |
|---|---|---|---|---|
| `mars-fusion-asm` | Assembly (armips) | GPL-3.0 code; item and door graphics CC-BY-SA-4.0 | 2026-10-24 (release 0.14.1) | 1,077 commits, 21 stars, 12 forks, 41 open issues |
| `mars-patcher-py` | Python ≥3.10 | GPL-3.0 | 2026-11-10 (repo updated); PyPI 0.18.1 on 2026-10-24 | 760 commits; also hosts an in-progress ZM (`zm/`) patcher |
| `mars-mzm-decomp` | C | MIT | 2026-07-13 | Fork of `metroidret/mzm`, branch `rando`; the MARS route for Zero Mission |

Maintainers visible in the commit log: Miepee, cluekitty, biosp4rk (issue comments), zarakava (issues). VERIFIED (commits page, issues #344 and #296).

The task brief's names `mars-patches` and `mars-fusion` do not exist. The repos are `mars-fusion-asm` and `mars-patcher-py`. VERIFIED.

### Architecture

**Assembler and build** (VERIFIED, mars-fusion-asm README):
- armips is required (Windows builds pin `tools/armips-a8d71f0.exe`, so commit a8d71f0), plus FLIPS for patch creation.
- Put the USA ROM at `metroid4.gba` (checked against `metroid4.md5`) and run `make`; the output is `bin/m4rs.gba`. `make dist` additionally produces IPS/BPS patches.
- The repo ships `mf_u.sym` (a symbol file) and `inc/{constants,enums,functions,macros,sprite-ids,structs}.inc`. These are a useful community labelling of Fusion USA RAM and ROM.

**Patch organisation** (VERIFIED, `src/main.s`). The patches are grouped by folder and `.include`d from `src/main.s`:
- `src/optimization/` (always on): `item-check.s`, `power-bomb-explosion.s`.
- `src/qol/` (gated by `QOL`, default 1): fast doors and elevators, skip intro and ending, cross-sector maps, unhidden breakable tiles and pillars, aim-lock fix, `sax-softlock.s` and others.
- `src/a11y/`: accessible hatch, enemy and flash graphics, plus a secondary-weapon toggle.
- `src/nonlinear/` (always on; this is the open-world core): `common.s`, `bosses.s`, `data-rooms.s`, `room-states.s`, `room-edits.s`, `story-flags.s`, `security-unlock.s`, `operations-room.s`, `new-game-init.s`, `null-event.s`, `misc-progress.s`, `music.s`, `messages.s`, `demos.s`, `beam-stacking.s`, `missile-stacking.s`, `split-suits.s`, `main-missiles.s`, `major-completion.s`, `minimap-edits.s`, `hud-edits.s`, `tileset-edits.s`, `bombless-pbs.s`, `unique_speedbooster_weakness.s`. Also `src/physics/bomb-jump.s` and `single-walljump.s`.
- `src/consistency/`: boss RNG controls for `animals.s`, `gadora.s`, `zazabi.s` and `yakuza.s`.
- `src/randomizer/`: `tank-majors.s`, `hints.s`, `start-location.s`, `start-warp.s`, `open-escape.s`, `hatch-fixes.s`, `credits.s`, `title-screen.s`, `menu-edits.s`, `room-name-display.s`, `less-map-info.s`.
- Flags that remain: `DEBUG` (default 1, includes `src/debug.s`), `QOL`, `UNHIDDEN_MAP`, `UNHIDDEN_MAP_DOORS`, `NERF_GERON_WEAKNESS`, and the unused `MISSILES_WITHOUT_MAINS`. Since 0.10.0 the nonlinear and randomizer flags have been removed: "randomizer behavior is always forced".
- Memory map reserved in ROM: `PatcherFreeSpace` = `087D0000h`, `CreditsMusicSpace` = `087F0000h`, `FutureReservedSpace` = `087F14E0h`, and a pointer block `ReservedPatcherAddrs` = `087FF000h`. Free regions are filled with `0FFh`.

**How the patcher consumes a seed** (VERIFIED, `mars-patcher-py`):
- Release assets: `pull-assembly-patches.py` downloads `Randomizer.Patches.zip` from the GitHub release `0.14.1` of `mars-fusion-asm`. It extracts the zip's `bin/` folder into `src/mars_patcher/mf/data/patches/mf_u/asm`.
- `misc_patches.apply_base_patch` applies `m4rs.bps`, with a BPS decoder that checks CRC32s. Optional IPS files are applied the same way: `unhidden_map.ips`, `unhidden_map_doors.ips`, `nerf_geron_weakness.ips`.
- The input is a JSON dict validated by `validate_patch_data_mf()` against `src/mars_patcher/mf/data/schema.json`. `patch_mf()` itself assumes the data is already valid.
- Pipeline order in `mf/patcher.py` `patch_mf`:
  1. Base patch.
  2. Palettes.
  3. `LocationSettings` and `ItemPatcher.write_items()`.
  4. Required Metroid count.
  5. Music.
  6. Starting location, items and tank increments.
  7. `Connections` (`set_elevator_connections`, `set_shortcut_connections`).
  8. Navigation text and nav station hint locks.
  9. Room names and credits.
  10. Miscellaneous flags.
  11. Level edits.
  12. Minimap edits (`base_minimap_edits.json`, then the user's edits).
  13. `set_door_locks`.
  14. Seed hash.
  15. Title text.
  16. Save.
- There is no region or MD5 check in `patch_mf`; the BPS CRC check covers this implicitly.
- Most runtime options are byte writes through pointers stored in the `ReservedPatcherAddrs` block (`ReservedPointersMF.*`). Examples: `MISSILE_LIMIT_ADDR`, `ENVIRONMENTAL_HAZARD_DAMAGE_ADDR`, `REVEAL_HIDDEN_TILES_ADDR`, `INSTANT_MORPH_FLAG_POINTER_ADDR`, `GADORA_BEAMS_TABLE_POINTER`. A few are raw writes: `disable_demos` writes 16 bits at file offset `0x87436`, and `skip_door_transitions` writes at `0x69500` and `0x694E2`.

### Feature list (VERIFIED from schema.json and CHANGELOG.md)

| Feature | Status in MARS | Schema key / file |
|---|---|---|
| Item placement, any item at any location | Yes | `locations.major_locations` (23), `locations.minor_locations` (103) |
| Custom per-location sprite, message and jingle | Yes (sprite on minors only) | `item_sprite`, `item_messages` (`CUSTOM_MESSAGE` in 7 languages, or `MESSAGE_ID` 0–56), `jingle` `MINOR`/`MAJOR` |
| Open-world / non-linear story | Always on | `src/nonlinear/*` |
| Door-lock randomization | Yes | `door_locks[] {area, door 0–255, lock_type ∈ OPEN, LEVEL_0..LEVEL_4, LOCKED}` |
| Starting location | Yes | `starting_location {area, room, block_x, block_y}` |
| Starting items | Yes | `starting_items {energy, missiles, power_bombs, abilities[], security_levels[], downloaded_maps[]}` |
| Tank and data ammo increments | Yes | `tank_increments` |
| Elevator randomization | Yes | `elevator_connections {elevator_tops, elevator_bottoms}` (tops: `OPERATIONS_DECK_TOP`, `MAIN_HUB_TO_SECTOR_1..6`, `MAIN_HUB_TOP`, `HABITATION_DECK_TOP`, `SECTOR_1_TO_RESTRICTED_LAB`) |
| Sector-tube shuffle | Yes | `sector_shortcuts {left_areas[6], right_areas[6]}` |
| Hints | Yes, text supplied by the caller | `navigation_text` (10 terminals plus ship text, per language), `nav_station_locks` (11 stations: `OPEN`/`LOCKED`/`GREY`/`BLUE`/`GREEN`/`YELLOW`/`RED`) |
| Goal | Infant Metroid hunt (0–20 required), then SA-X | `required_metroid_count` |
| Boss RNG / difficulty | Yes | `rng {Gadora[10], Zazabi[4], Yakuza}` (255 = vanilla) |
| Environmental damage | Yes | `environmental_damage {lava, acid, heat, cold, subzero}` |
| Level and minimap edits | Yes, generic | `level_edits` (bg1, bg2 and clipdata per room), `minimap_edits` |
| Cosmetics | Palette rando (tilesets, enemies, Samus, beams; HSV or OKLAB), music shuffle, title and credits text, room names, stereo, HUD layout | `palettes`, `music_replacement`, `title_text`, `credits_text`, `room_names`, … |
| Enemy randomization | Code exists but is not wired in | `mars_patcher/random_enemies.py` `randomize_enemies(rom)` swaps spriteset sprite IDs by `EnemyType` and graphics-row size. No schema key, and `patch_mf` does not call it. |
| Room-to-room entrance (door) rando | Not in MARS schema | Changelog 0.9.0 moves many doors "for Entrance Randomizer"; issue #372 "Move more gerons for sake of Entrance Rando". The asm has a `VariableConnections` door-transition hook in `room-states.s`. LIKELY in progress, not exposed. |
| Multiworld (in-ROM) | No | Issue #296 (open, 2025-07-28) |
| Regions | USA only | README; Randovania says "no current plans" for others |

The `seed_hash` (8 characters, `[0-9A-Z]`) is shown on the file select screen. VERIFIED.

## 2. Randovania integration

VERIFIED unless noted. Sources: https://github.com/randovania/randovania/tree/main/randovania/games/fusion and https://randovania.org/games/fusion.

- **Status:** `game_data.py` declares `DevelopmentState.STABLE`. The game was added in Randovania 10.0.0 (CHANGELOG, about 2025-08-01). Door Lock Randomizer arrived in 10.7.0 ("Door Lock Randomizer is now available", 2026-05). Open-hatch shuffling joined generation in 10.10.0. Random starting location has been available since 10.0.0. Randovania itself is GPL-3.0.
- **Code layout:** `randovania/games/fusion/{assets, exporter, generator, gui, layout, logic_database, pickup_database, presets}`, plus `game_data.py`, `db_integrity.py` and `hash_words.py`. Presets: `open_sector_hub.rdvpreset`, `vanilla_start.rdvpreset`.
- **Logic database:** `logic_database/header.json` plus one JSON file per region: `Main Deck`, `Sector 1 SRX`, `Sector 2 TRO`, `Sector 3 PYR`, `Sector 4 AQA`, `Sector 5 ARC`, `Sector 6 NOC`. Each has a `.txt` human-readable rendering. The format is Randovania's generic region, area, node and dock graph JSON, with `"schema_version": 35` in the header. Requirements are and/or trees over items, events, tricks, damage and misc resources, with numeric thresholds and requirement templates (for example `Can Kill Geron`, `Can Use Power Bombs`, `20 DMG Missiles`). Pickup nodes carry `extra` data. Major nodes have `source` (the MARS source enum); minor nodes have `blockx`/`blocky` and an area/room mapping. Docks carry `door_idx` and lock `type`. Docks types seen: L0–L4 hatch, Open Hatch, Locked Hatch, Elevator, Tunnel, Open Passage and others.
- **Resources (header.json):**
  - Items: `ChargeBeam, WideBeam, PlasmaBeam, WaveBeam, IceBeam, MissileData, Missiles, SuperMissileData, IceMissileData, DiffusionMissileData, MorphBall, MorphBallBombData, PowerBombData, PowerBombs, Hi-Jump, SpaceJump, SpeedBooster, ScrewAttack, VariaSuit, GravitySuit, BothSuits, EnergyTank, LockedMissiles, LockedPowerBombs, Nothing, L0Locks…L4Locks, Infant Metroid 1…20`.
  - Events: about 40, including boss kills, `Stabilizer1..5`, `LowerWaterLevel`, `Animals`, `SA-X`, `VictoryEvent`, and block-breaking events.
  - Misc: `EntranceRando, DoorLockRando, EnemyRando, OpenHatchLockRando, AntiSoftlock, BomblessPBs, GeneratorHack, MenuMod, CanSWJ, NerfGerons`. The presence of `EntranceRando` and `EnemyRando` suggests these are planned or partially modelled. LIKELY.
- **Tricks (12):**
  - `Combat`: fight with less equipment.
  - `Movement`.
  - `ShinesparkTrick`.
  - `Knowledge`: alternate weaknesses, softlock awareness.
  - `DamageRuns`: heat, lava, cold, electric.
  - `WallJump`.
  - `JBJ`: Jump Bombjump.
  - `StandOnFrozenEnemies`.
  - `UnderwaterWallJump`.
  - `MidAirMorph`.
  - `JumpExtends`.
  - `DamageBoosts`.

  Trick difficulty uses Randovania's shared level ladder (Disabled, Beginner, Intermediate, Advanced, Expert, Ludicrous; LIKELY, from Randovania convention). The Fusion database I sampled mostly uses Beginner and Intermediate. VERIFIED for the sampled templates.
- **Configuration** (`layout/fusion_configuration.py`): `instant_transitions`, `energy_per_tank`, per-hazard damage (`acid`, `lava`, `heat`, `cold`, `subzero`), `artifacts` (`required_artifacts` and `placed_artifacts` 0–20, meaning Infant Metroids), `open_save_recharge_hatches`, `unlock_sector_hub`, `short_intro_text`, `instant_morph` and `adjusted_geron_weaknesses`.
- **Exporter** (`exporter/patch_data_factory.py`, `FusionPatchDataFactory.create_game_specific_data`): emits the MARS JSON directly. Keys: `seed_hash`, `starting_location`, `starting_items`, `tank_increments`, `required_metroid_count`, `missile_limit` (fixed at 3), `locations`, `door_locks` (from `patches.all_dock_weaknesses`), `hide_doors_on_minimap`, `navigation_text`, `nav_station_locks`, `credits_text`, `title_text`, `room_names`, `palettes`, `music_replacement`, `rng` and the toggles.
  - Remote-player items are written as `item: "NONE"`, with the sprite from the pickup model and a custom message.
  - The exporter does not emit `elevator_connections` or `sector_shortcuts`, so Randovania Fusion has no elevator rando.
- **Multiworld:** `randovania/game_connection/connector/` has connectors for AM2R, Cave Story, Dread, Echoes, Prime, MSR and others, but none for Fusion. Fusion is therefore single-player only in Randovania. LIKELY (the listing may be truncated).
- **Website:** randomizes all items including Security Keycards, random starting locations, and the Infant Metroid hunt goal. USA ROM only. Patching is via MARS. Warp to Start is on L in the pause menu.

## 3. Archipelago Metroid Fusion world

VERIFIED. Sources: https://github.com/StalledStorm/ArchipelagoMine (branch `metroidfusion`) and its wiki setup guide.

- **Repo:** `StalledStorm/ArchipelagoMine`, a GPL-3.0 fork of `ArchipelagoMW/Archipelago`. The world is at `worlds/metroidfusion/`, with these files:
  - `Client.py`, `Entrance.py`, `Hints.py`, `Items.py`, `Locations.py`, `Logic.py`, `Logic_Test.py`, `MFOptions.py`, `Rom.py`, `StartingLocations.py`, `__init__.py`, `LICENSE`
  - folders `data/`, `docs/`, `mars_patcher/` (a vendored copy)
- **Distribution:** an `.apworld` in GitHub Releases, dropped into `custom_worlds`. It is not in core Archipelago.
- **Status:** latest release v1.22.5 (2026-11-09), which updated mars_patcher to 0.18.1. There were 10 releases between about March and November 2026. The guide calls MARS "beta".
- **Patching:** `Rom.py` defines `MetroidFusionProcedurePatch(APProcedurePatch, APTokenMixin)` with `patch_file_ending = ".apmetfus"` and procedure `[("call_mars", ["patch_file.json"])]`. `call_mars` runs `patcher.validate_patch_data_mf()` and then `patcher.patch(...)`. Afterwards it writes a 20-byte `rom_name` at `0x7FFF00`, a generation version at `0x7FFF90`, and a patcher version at `0x7FFF93` (file offsets, from `data/memory.py`). So it uses MARS, yes.
- **Options:**
  - `GameMode` (Vanilla, Open Sector Hub or Custom).
  - `InfantMetroidsInPool` and `InfantMetroidsRequired` (1–20, default 5), and `InfantMetroidLocations`.
  - `EarlyProgression`, `PointOfNoReturnsInLogic`.
  - `SectorTubeShuffle`, `ElevatorShuffle` (None, Sectors or All).
  - Trick difficulty for wall jumps and shinesparks, and `CombatDifficulty`.
  - Starting location (Docking Bay, Operations Deck, Sector Hub, Concourse Save Station), starting majors (0–22) and starting E-tanks.
  - Palette rando, hints, `NerfGeronWeaknesses`, reveal hidden blocks, fast doors, ammo amounts.
  - DeathLink, `start_inventory_from_pool`.
- **Item pool:** 48 Missile Tanks, 20 Energy Tanks, 36 Power Bomb Tanks, and one of each other major (18 abilities plus Level 1–4 keycards). That is 104 + 22 = 126, which matches 23 majors + 103 minors. LIKELY (arithmetic from verified counts).
- **Remote items:** set to `"None"` (comment: "Remote items shouldn't give anything ingame"). The sprite is taken from a per-game `offworld_sprites` map if one exists, otherwise `APColor` for progression and `APMonochrome` otherwise. The message is "item for player" text. Local Missile and PB tanks have a 1/1024 chance of a "shiny" sprite.
- **Emulator link:**
  - `MetroidFusionClient(BizHawkClient)`, `system = "GBA"`, so BizHawk only, through AP's generic BizHawk Lua connector. mGBA is not supported by this client.
  - Location checks: it reads 16 bytes of minor-location bitflags at EWRAM offset `0x37200` and 4 bytes of major flags at IWRAM offset `0x06B4`, which equals `MiscProgress` `030006ACh` + 8 = `MiscProgress_MajorLocations`, consistent with MARS `structs.inc`.
  - Item receipt: it compares a 16-bit received-items counter stored in cartridge SRAM at bus `0E01FFFE`/`0E01FFFF` with the server's count. It then writes items straight into Samus's inventory:
    - IWRAM `0x3B` beams, `0x3C` missiles and bombs, `0x3D` suits and misc.
    - The "toggled" copies at `0x131A`–`0x131C`.
    - Energy `0x1310`/`0x1312`, missiles `0x1314`/`0x1316`, PBs `0x1318`/`0x1319`.
    - Keycards bits 1–4 at `0x131D`, Infant Metroid count at `0x3E`.
    - It sets `graphics_reload_flag` `0x5671` so new beam graphics load.
  - Writes are guarded by `game_mode` (`0x0BDE`) == 1 (in game). Goal: `game_mode` == `0x0B` (credits).
- **Sending-to-RAM approach:** this is the reference pattern if we want an external-client multiworld. It has a caveat: the RAM inventory layout is MARS-specific (security level bits, split suits, missile data).

## 4. Older Fusion randomizers

- **MFOR, the Metroid Fusion Open Randomizer** (author Kazuto / Kazuto88). VERIFIED via OpenMFOR; the Metroid Construction resource page (id 714) and forum thread (topic 5376) returned HTTP 403 to me.
  - The `MFOR.py` header says copyright 2022, GPL-3.0-or-later, but source was never published.
  - The Metroid Construction thread reportedly began in June 2021, and a Feb 2024 release date was reported. LIKELY (search snippets only).
  - It is a Python 3.8 program (GUI plus CLI) that emits a ROM or a BPS. It only accepts USA/Australia, CRC32 `6C75479C`. Data files: `data/MFOR.bps` (its base open patch), `NodeData.json` (logic graph) and `SeedHash.json`.
  - Options: `-diff 0–5` trick difficulty, `-limit` (major/minor pool), `-missiles` (missile upgrades enable launcher), `-pbs` (PBs without bombs), `-damage-runs`, `-split-security`, `-sector-shuffle`, `-hideitems`, `-race`, `-patch`. Goal: unchanged (defeat SA-X, vanilla ending).
  - Contributions: it proved an "open" Fusion was viable and introduced split security, PBs without bombs and sector shuffle. MARS was written "from scratch" and is "unrelated to other Fusion randomizers" (Randovania page).
- **OpenMFOR:** `git.tilde.town/magical/OpenMFOR`, forked from `git.inabaudonge.reisen/OpenMFOR/OpenMFOR`. It reconstructs MFOR from bytecode (pycdc, uncompyle6). Last commit 2024-02-05, 27 commits. It credits biospark (MAGE editor, Fusion data documentation) and interdpth. VERIFIED.
- **Other related resources:**
  - `metroidret/mf`: Metroid Fusion decompilation, MIT. 3,281 of 3,607 functions (90.96%), US only, "not shiftable", not yet a base. VERIFIED.
  - MAGE (Metroid Advance Game Editor) by biospark: the standard level editor. Not investigated further here.

## 5. Making vanilla Fusion non-linear: what MARS changes

Vanilla Fusion gates everything on a single linear event byte (`CurrEvent`; MARS `enums.inc` lists `Event_*` values from `00h GameStart` to `6Dh GameEnd`). Room states, spritesets, door locks, boss spawns, SA-X encounters, navigation dialogue and security unlocks all compare against it. MARS replaces this as follows. VERIFIED unless noted.

1. **New progress state.** `MiscProgress` at `030006ACh` is "heavily modified from vanilla". Offsets:
   - `+02` atmospheric stabilizers, `+03` to `+05` X-barriers (normal, super, power), `+06` eye-doors.
   - `+08` `MajorLocations`: a 32-bit bitfield, one bit per `MajorLocation_*` `00h`–`17h`.
   - `+0C` `StoryFlags`: halfword bits `MissileHatch, WaterLowered, BoxDefeated, NocDataDestroyed, BoilerCooling, AnimalsFreed, AuxiliaryPower, RestrictedSectorDetached, SaxDefeated, RidleyCrumbled`.

   Minor locations use a separate EWRAM bitfield (`0x02037200`, 16 bytes per the AP client).
2. **`CheckEvent`** (`src/nonlinear/room-states.s`). A 35-entry binary-search table maps each vanilla event ID to a flag test. It returns "active or complete" from the flag combination instead of `CurrEvent >= N`. Only `5Ch` (restricted sector breach) and `67h` (escape) still read `CurrEvent`, and `63h` (Go Mode) compares the Infant Metroid count with `RequiredMetroidCount`. Hooks:
   - Spriteset selection `080648DAh`.
   - BG0 overrides `0806499Ch`.
   - Minimap `08077084h`.
   - Door transitions through `VariableConnections` `08069508h`.
   - Door locks through a `DoorLockEvents` table at `08063D40h` (`LockHatches`). For example, Main Deck room 26h stays locked until Arachnus is absorbed.
3. **Bosses** (`bosses.s`): "fought, killed, and absorbed regardless of the event".
   - Each boss spawn checks its own location bit. Hooks: Arachnus/Zazabi core `08025400h`, Charge Core-X `0802D5E4h`, Nettori `08043D24h`, Serris `08047820h`, X-BOX `08051ABCh`, Varia/Mega Core-X `08057564h`, Ridley `0805B592h`, Yakuza `0805BDB8h`, Nightmare `0805DDD4h`.
   - Core-X absorption calls `ObtainMajorLocation` instead of granting the vanilla ability (`08025C52h`, `0802DDA0h`).
   - BOX's position and AI are adjusted so the fight works from either side.
4. **SA-X:** patrols are removed. `@CheckSaxShouldSpawn` (`0801A916h`) spawns SA-X only in Go Mode, meaning the required Infant Metroids are collected and SA-X is not yet defeated. The final fight is entered through the Operations Room hatch (Level 0, grey). SA-X's weaknesses are changed to Charge Beam and freezing. The Omega Metroid is vulnerable after `Event_SaxAbsorbed`. The escape countdown starts on entering the Docking Bay Hangar, and escape door locking is removed (`open-escape.s`).
5. **Security** (`security-unlock.s`): security rooms unlock regardless of event (`UpdateSecurityLevel` `08074F70h`, which grants the room's major location). Levels are split, so each bit is independent. This required patching `SetEvent` bitmasks at `08074A72h`… and the door check at `0806CB5Eh`. Keycards are items `LEVEL_0`..`LEVEL_4`.
6. **Data rooms and navigation:** data rooms are usable at any time and grant their location item instead of a fixed ability. Navigation terminals become hint terminals, optionally locked behind a security colour. The Adam dialogue is replaced by configurable text.
7. **Story events become items or flags** (`story-flags.s`). The Boiler cooling, Animals freed and Auxiliary Power consoles call `ObtainMajorLocation` (console handler `080395A4h`). Water lowering, the missile hatch and the Blue-X flee become independent flags. The Boiler meltdown and reactor outage events are removed. Sector 5 is no longer wrecked by Nightmare. The Restricted Sector is always detached.
8. **Room edits:** many rooms got permanent "post-event" states and anti-softlock tile changes. Examples: Big Shell 1 uses its post-SA-X state; Subzero Containment was remodelled so Ridley is reachable from the right; door types were changed (Operations Deck to L0, Arctic Containment to L3); a new Dessgeega Dormitory connection was added; Sector 5's Data Room was split. These live in `room-edits.s`, `tileset-edits.s`, `minimap-edits.s` and `base_minimap_edits.json`.
9. **Equipment model changes required for any-order play:**
   - Beams stack (Charge, Wide, Plasma, Wave and Ice are independent).
   - Missiles stack: Main Missile Data enables the launcher; Super, Ice and Diffusion are independent.
   - Varia and Gravity are split, with incremental damage reduction.
   - Optional Power Bombs without Bombs.
   - The status menu can toggle equipment.
10. **Escape hatch for softlocks:** Warp-to-Start replaces sleep mode (`start-warp.s`). It is "never logical" in Randovania.

**Implication for us:** our Fusion side needs essentially all of `src/nonlinear/` plus `src/randomizer/`. Rebuilding this from scratch would repeat roughly four years of community work (MFOR in 2021, then MARS from 2025 onward).

## 6. Item and location inventory as modelled

- **Majors (23 slots, `MajorLocation_*` IDs `00h`–`17h`, 24 enum values):**
  - `MainDeckData, Arachnus, ChargeCoreX, TROSecurity (LEVEL_1), TROData, Zazabi, Serris, PYRSecurity (LEVEL_2), PYRData, MegaCoreX, ARCSecurity (LEVEL_3), ARCData, WideCoreX, ARCData2, Yakuza, Nettori, Nightmare, AQASecurity (LEVEL_4), AQAData, XBox (WAVE_CORE_X), Ridley, BoilerCooling, AnimalsFreed, AuxiliaryPower`.
  - The schema demands exactly 23 entries while the enum has 24. The AP client skips "ARC Data Room 2 -- Unused", so `ARC_DATA_2` is probably the unused slot. LIKELY.
  - The ROM table is `MajorLocationItems`, 4 bytes each: upgrade, message, jingle, pad. It is reached through `rom.read_ptr(MAJOR_LOCS_POINTER_ADDR) + src*4`.
- **Minors (103):** tank blocks. Each entry is 16 bytes: `Area, Room, RoomIndex, XPos, YPos, Upgrade, Sprite, Message, Jingle`, sorted per area and room with a per-room index table for binary search. The patcher also rewrites clipdata (visible tank `0x62/0x63/0x68`, hidden `0x64/0x65/0x69`) and the BG1 tile, so up to 3 tanks per room are supported. Vanilla Fusion has 100 tanks (48 missile, 20 energy, 32 PB; UNVERIFIED from memory). So MARS adds about 3 minor locations; I did not identify which.
- **Upgrade IDs** (`Upgrade_*`, one byte):
  - `0 None, 1 SecurityLevel0, 2 Missiles, 3 MorphBall, 4 ChargeBeam, 5 SecurityLevel1, 6 Bombs, 7 HiJump, 8 Speedbooster, 9 SecurityLevel2, 10 SuperMissiles, 11 VariaSuit, 12 SecurityLevel3, 13 IceMissiles, 14 WideBeam, 15 PowerBombs, 16 SpaceJump, 17 PlasmaBeam, 18 GravitySuit, 19 SecurityLevel4, 20 DiffusionMissiles, 21 WaveBeam, 22 ScrewAttack, 23 IceBeam, 24 MissileTank, 25 EnergyTank, 26 PowerBombTank, 27 IceTrap, 28 InfantMetroid, 0FFh Invalid`.
  - Note: there is no Spring Ball and no Wall-jump item. Wall jump is innate, though "Walljump Boots" exists as a sprite.
- **Granting:** `ObtainMajorLocation(idx)` and `ObtainMinorLocation(idx)` set the location bit, store the jingle to `ItemJingleFlag`, and tail-call `ObtainUpgrade(upgradeId, message)`. `ObtainUpgrade` is a compare-and-branch chain, not a jump table:
  - None or IceTrap first.
  - InfantMetroid increments the counter.
  - IDs up to `Upgrade_IceBeam` set bits through the `MajorUpgradeInfo` table (offset, bitmask, message).
  - Missile and PB tanks call `IncrementMissileCount` / `IncrementPBCount` (caps 999 and 99); energy is capped at 9999.
  - It sets `LastAbility` for the message box.
- **Graphics:** `tank-majors.s` (`LoadTankGfx`) DMAs a 512-byte tile block per sprite from `data/major-tanks.gfx` (CC-BY-SA-4.0). Sprite list: all items plus `EMPTY, ANONYMOUS, SHINY_MISSILE_TANK, SHINY_POWER_BOMB_TANK, SAMUS_HEAD, WALLJUMP_BOOTS, RANDOVANIA, ARCHIPELAGO_COLOR, ARCHIPELAGO_MONOCHROME`. The sprite is independent of the granted item. The header says "Allows tanks to grant any upgrade."
- **Foreign or arbitrary items:** yes, with limits.
  - Any location can display any sprite in the list and show any custom two-line message, while granting `None`. This is the existing cross-game hook.
  - To grant a real foreign effect in-ROM (for example Soma's soul inside Fusion), we would need either a new `Upgrade_*` ID handled in `ObtainUpgrade` plus a new sprite in `major-tanks.gfx` (both easy in asm), or an external client writing to RAM as AP does.
  - Major locations have no sprite field. Bosses and data rooms show the item through the message only.

## 7. Reuse assessment: MARS as our Fusion-side base

**License.**
- `mars-fusion-asm` and `mars-patcher-py` are GPL-3.0, and the item and door graphics are CC-BY-SA-4.0 (attribution and share-alike). Randovania and the AP fork are also GPL-3.0. VERIFIED.
- Forking or linking means our patcher and the Fusion-side asm must be GPL-3.0-compatible and published with source. A combined randomizer under GPL-3.0 is normal in this scene (Randovania, AP). Any MIT code (`metroidret/mf`, `mzm`) can be absorbed into GPL. Patches must still never contain ROM data; BPS/IPS deltas are the norm.
- Lead decision required. LIKELY a non-issue.

**Patch format and integration options:**
1. **Depend (Fusion-side only).** Use `mars-patcher` from PyPI (≥0.18.1) as a library. Generate the MARS JSON from our combined generator, as Randovania and AP do, and get a randomized Fusion ROM. This gives Fusion item rando, door locks, elevators, starting items and hints with zero asm work. It is enough for a two-ROM, linked-client setup (AP-style, two emulator instances or alternating).
2. **Fork mars-fusion-asm.** This is needed if Fusion becomes the host ROM: Soma playable in BSL, which means a new player entity, new item types and new HUD. armips sources with labels, `mf_u.sym` and the `inc/*.inc` RAM map are a strong base. We would add `Upgrade_*` IDs for AoS items, souls and "switch character", new sprites, and new reserved pointers.
3. **Single combined ROM** (both games in one cart). MARS asm hardcodes `.org` addresses in Fusion's ROM space (`08000000h` base, free space `087D0000h`–`087FFFFFh`). AoS (8 MB, UNVERIFIED) and Fusion (8 MB, UNVERIFIED) could share a 32 MB cart only if one is relocated. Fusion code is not shiftable (decomp is "not shiftable", 91% complete). Placing Fusion at `08000000h` and AoS at `09000000h` would require relocating AoS absolute pointers, or the reverse. This is a separate research question, but it affects whether MARS's absolute `.org` addresses survive.

**What we would have to add on the Fusion side regardless:**
- A multiworld/cross-game item channel. Either in-ROM (a mailbox in SRAM or RAM, as in issue #296) or external (a BizHawk or mGBA Lua client, as in AP's `Client.py`). Our dev machine has mGBA 0.10.5, and mGBA has Lua scripting from 0.10. The AP Fusion client is BizHawk-only, so an mGBA connector would be new work (LIKELY).
- Cross-game transitions: MARS can rewire elevators and sector tubes (`elevator_connections`, `sector_shortcuts`) and has a `VariableConnections` door hook. Leaving the game to AoS needs a new mechanism.
- Enemy randomization: `random_enemies.py` exists but is unwired. Cross-game enemy swaps are a much larger problem (graphics, AI).
- Logic: reuse Randovania's Fusion database (GPL-3.0 JSON) or AP's `Logic.py` / `data/` as the Fusion logic source for a combined generator.

---

## What this means for the project

**Reuse:**
- `mars-patcher` as a library: Fusion ROM generation from JSON, with a stable, documented schema.
- `mars-fusion-asm`: the open-world and nonlinear patches, RAM map, symbols, any-item tanks and custom messages.
- Randovania `games/fusion/logic_database`: a complete Fusion logic graph with tricks.
- The AP `worlds/metroidfusion/Client.py` and `data/memory.py`: proven RAM addresses for location detection and item injection on a MARS ROM, plus a working `APProcedurePatch` wrapper around MARS.
- If we go the Archipelago route, the existing Fusion apworld could be one half of a two-game AP seed. The lead's AoS randomizer could become the other half, delivering goal 3 with the least effort, but with two ROMs rather than one.

**Hard problems:**
1. Goal 1 and 2 (characters in the other game) are far beyond anything MARS does. MARS only reshuffles Fusion's own systems.
2. Single-ROM versus two-ROM architecture decides whether MARS's absolute addresses are usable.
3. Foreign items in Fusion: the item byte is one byte with about 29 used IDs, so there is room, but real effects need asm.
4. No in-ROM multiworld exists for Fusion yet.
5. Licensing (GPL-3.0 and CC-BY-SA).
6. USA-only.

**Recommended next steps:**
1. Read `mars-fusion-asm/inc/structs.inc`, `inc/functions.inc` and `mf_u.sym` in full and catalogue Fusion RAM and ROM symbols for the engine-porting agents.
2. Prototype: `pip`-free reading of `schema.json` to design our combined seed format as a superset of the MARS JSON.
3. Ask the MARS team (Discord linked from the mars-patcher README) about forking, the entrance-rando branch, issue #296 multiworld, and `ARC_DATA_2`.
4. Decide one-ROM versus two-ROM early. If two-ROM, evaluate Archipelago plus the existing Fusion apworld plus an AoS apworld.

## Open questions

- Which 3 minor locations MARS adds over vanilla's 100 tanks. Diff `mf/data/locations.json` against a vanilla tank list.
- Whether `ARC_DATA_2` is the unused major slot. Read `mf/locations.py` and `mf/data/locations.json`.
- Where room-level entrance rando stands (issue #372 and changelog 0.9.0). Check open PRs and branches of `mars-fusion-asm`.
- Exact values of the `ReservedPointersMF` constants (`mars_patcher/mf/constants/`), not fetched.
- The Fusion ROM size and how much free space exists beyond `087FFFFFh` in a MARS ROM. Read the Makefile, or check the ROM header.
- Randovania Fusion multiworld: confirm there is no connector by reading the full `connector/` listing and the Randovania Discord.
- The MFOR original-release dates and the Metroid Construction thread, which returned 403 to me. Try the Wayback Machine.
- The mGBA Lua scripting API's adequacy as a replacement for BizHawk in an AP-style client. This belongs to a separate research topic.

## Sources

- https://github.com/MetroidAdvRandomizerSystem: org repo list, licenses, update dates.
- https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm: README (armips, FLIPS, `metroid4.gba` to `bin/m4rs.gba`), licenses, stats.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/main.s: patch organisation, flags, reserved ROM space.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/CHANGELOG.md: full feature history 0.1.0 (2025-02-22) to 0.14.1 (2026-10-24).
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/nonlinear/story-flags.s: story-flag hooks.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/nonlinear/room-states.s: `CheckEvent`, door lock events, spriteset hooks.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/nonlinear/security-unlock.s: split security levels.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/nonlinear/bosses.s: boss spawn and absorption, SA-X changes.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/nonlinear/common.s: `ObtainMajorLocation`, `ObtainUpgrade`.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/randomizer/tank-majors.s: any-item tanks and sprites.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/inc/enums.inc: Upgrade, MajorLocation, StoryFlag, Event and Area enums.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/inc/structs.inc: `MiscProgress` `030006ACh`, location structs.
- https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm/issues: open issues (#296 multiworld, #344 C-decomp, #372 entrance rando).
- https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm/issues/344 and /issues/296: issue details.
- https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm/commits/main: recent activity.
- https://github.com/MetroidAdvRandomizerSystem/mars-patcher-py and its raw README.md: library purpose, users (Randovania, AP).
- https://pypi.org/pypi/mars-patcher/json: version 0.18.1, Python ≥3.10, GPLv3, dependencies.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/mf/data/schema.json: full seed schema.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/mf/patcher.py: pipeline.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/mf/item_patcher.py: location table formats.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/mf/misc_patches.py: `m4rs.bps`, IPS options.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/patching.py: BPS and IPS decoders.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/random_enemies.py: unwired enemy rando.
- https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/pull-assembly-patches.py: release asset consumption.
- https://github.com/randovania/randovania/tree/main/randovania/games/fusion: Randovania Fusion module layout.
- https://raw.githubusercontent.com/randovania/randovania/main/randovania/games/fusion/logic_database/header.json: resources and tricks.
- https://raw.githubusercontent.com/randovania/randovania/main/randovania/games/fusion/layout/fusion_configuration.py: config fields.
- https://raw.githubusercontent.com/randovania/randovania/main/randovania/games/fusion/exporter/patch_data_factory.py: MARS JSON export, remote items.
- https://raw.githubusercontent.com/randovania/randovania/main/randovania/games/fusion/game_data.py: STABLE state.
- https://github.com/randovania/randovania/tree/main/randovania/game_connection/connector: no Fusion connector listed.
- https://raw.githubusercontent.com/randovania/randovania/main/CHANGELOG.md: Fusion added in 10.0.0, door lock rando in 10.7.0.
- https://randovania.org/games/fusion: user-facing feature summary, USA only.
- https://github.com/StalledStorm/ArchipelagoMine and /wiki/Metroid-Fusion-Setup-Guide: AP world, BizHawk, `.apmetfus`.
- https://github.com/StalledStorm/ArchipelagoMine/releases: v1.22.5 (2026-11-09) release history.
- https://raw.githubusercontent.com/StalledStorm/ArchipelagoMine/metroidfusion/worlds/metroidfusion/{Client.py, Rom.py, MFOptions.py, __init__.py, Items.py, Locations.py, data/memory.py}: client, patching, options, RAM addresses.
- https://git.tilde.town/magical/OpenMFOR (README, MFOR.py, data/): MFOR reconstruction and options.
- https://github.com/metroidret/mf: Fusion decomp status (91%, US, not shiftable, MIT).
- https://github.com/MetroidAdvRandomizerSystem/mars-mzm-decomp: MARS ZM decomp fork.
- Unreachable: https://metroidconstruction.com/resource.php?id=714 and https://forum.metroidconstruction.com/index.php/topic,5376.0.html (HTTP 403); https://pypi.org/project/mars-patcher/ (JS page failed; the JSON API worked).
