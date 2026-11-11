# 04 - Aria of Sorrow randomizers, Igavania randomizer techniques, player-character hacks

Research date: 2026-11-10. Region assumed: USA (AoS game code A2CE). All sources were read through web tools only. No code was cloned or run.

Tag legend: **[VERIFIED]** means I read it in the cited source this session. **[LIKELY]** means indirect evidence or a consistent inference. **[UNVERIFIED]** means from memory or not confirmable.

## Bottom line

- **The community-standard AoS randomizer is "Aria of Sorrow Randomizer 2" by Fuse/fusecv at https://aosrando.surge.sh.** It is browser-based and closed source: I found no public repository. It already does area randomization (`AreaRandom`, `AreaRandomLite`), one-way door randomization (`DoorRandom`, no logic), boss shuffle (`Dead-endShuffle`), enemy randomization by bestiary-ID window (`RandomPM20`), enemy stat and element randomization, a shop at the start, Graham objectives, and palette and music randomization. The racetime.gg category `aosr` has over 1,200 races, and recent winning times are 40-75 minutes. [VERIFIED]
- **A large, active, open-source AoS Archipelago world exists: `worlds/cvaos` in https://github.com/anonymous-heap/Archipelago, maintainer dem1995.** World version 2026.11.07; it needs AP 0.6.6 or newer. It has BizHawk and Steam Advance Collection clients and uses `APProcedurePatch` with a `.apcvaos` patch file. Its logic is a per-door graph in CSVs extracted from the USA ROM. It has no enemy-placement randomization, door randomization or starting-room randomization. It is marked pre-release and custom (not in core AP). [VERIFIED]
- **That apworld is the most reusable asset we found for the AoS half.** It has ROM-extracted room, door, entity, pickup and map tables (`worlds/cvaos/data/*`). It has a 12-slot per-frame hook dispatcher ported from Xanthus's `aos_patches`: the hook site is the function pointer at file offset 0x043104, and the dispatcher sits at 0x7D0000. It also has a Thumb assembler front end built on keystone and an AoS BizHawk client. Its license was not visible, so check before copying code. [VERIFIED for contents; license UNVERIFIED]
- **The AoS engine already selects the player character through a two-entry function-pointer table.** Per DSVEdit's AoS ROM map, player create functions (Soma, Julius) are at 0x084F10AC-0x084F10B3 and update functions at 0x084F10B4-0x084F10BB. The current mode byte is at 0x02013266 (0 = Soma, 1 = Julius). Adding Samus as a third player object means extending or hooking these tables, not replacing Soma. [VERIFIED for the addresses; the approach is LIKELY]
- **LagoLunatic's DSVEdit (Ruby, MIT) supports AoS USA and HoD USA,** not only the DS games. It documents the AoS room, door and entity formats, RAM and ROM maps, the enemy DNA table (0x080E9644, 36 bytes × 113) and ROM free space (0x651170, size 0x1AEE90, up to the 8 MiB limit). DSVRandom (its sibling randomizer) supports only DoS, PoR and OoE, but its enemy, boss, door and map randomizer algorithms transfer conceptually. [VERIFIED]
- **DSVRandom's enemy randomizer handles graphics memory with a per-room budget:** `MAX_ASSETS_PER_ROOM = 16` distinct GFX files, plus caps on "resource-intensive" (skeletally animated) enemies, overlay compatibility and per-enemy placement rules. AoS has its own hard limit: per DSVEdit's RAM map, room entity palettes use OBJ palette slots 0x0A-0x0D, so a room has at most four enemy palettes. [VERIFIED]
- **Every AoS hack that replaces the player is a reskin or rebalance of Soma or Julius.** Examples: the Genya Arikado hack (2016), the Julius Story Mode hack by caminopreacher (v1.5, 2023) and the "Alucard SOTN" hack. I found no public GBA AoS hack that adds a new player object with new code. The DS games have many custom-character hacks built with DSVEdit's player editor (for example Oersted's Playable ZX/Omega and Meta Knight), but they all overwrite Julius-mode slots. A genuinely new player character in AoS would be a first. [VERIFIED for the hack list; the "first" claim is LIKELY]
- **Racing conventions:**
  - The racetime goal is "Defeat Chaos (Season 2)". Other goals are "All Souls", "Door Rando" and "AoS: Reprise".
  - The usual settings are `logic=AreaTechTiers2`, `area=AreaRandom`, `boss=Dead-endShuffle`, `panther=FirstAlways`, `weight=2.5` and `grahm=SoulBossObjectives`.
  - Timing runs from name entry to the final hit on Chaos. The race ruleset is SRC Glitchless, with shop glitch, 0 HP glitch and bat zips banned.
  - Tournaments are best-of-3 with presets picked by the loser.

  [VERIFIED]

## 1. Public AoS randomizers

| Project | Author | Lang / form | License | Activity | Key features |
|---|---|---|---|---|---|
| aos_rando ("Item Randomizer") | abyssonym (with DevAnj patches) | Python 2.7 CLI + `aos_rando.exe`, uses the `randomtools` submodule | none shown | last commit 10 May 2018 (v9.2) | items, souls, drops, shop |
| Aria of Sorrow Randomizer 2 | Fuse (fusecv / Fusecavator) | browser JS bundle `aosrando-opt-bundle.js` | closed / unknown | active; `v=20260913` beta seen Sep 2026 | items, area/door, bosses, enemies, stats, shop, start, music, palette |
| AROS | tukkek | Python 3 | none shown | last commit 24 Aug 2022 | start room, one progression per area, roguelite |
| AoS: Reprise | Xanthus | ROM mod + HTML config tool | unknown | released 3 Feb 2024 | roguelike, procedurally generated castle |
| cvaos apworld | dem1995 | Python apworld + Thumb asm | unknown | very active (15 commits on 8 Nov 2026) | AP multiworld |

### 1a. abyssonym/aos_rando — https://github.com/abyssonym/aos_rando [VERIFIED]

- **Version and support.** README v9 is dated 8 May 2018; the last commits are 10 May 2018 ("update version 9.2", plus a merge of the `DevAnj2/aos_rando` fork). It accepts the USA or JP ROM, checked by MD5.
- **Flags.** `d` shuffles enemy souls and drops, `i` shuffles item and ability locations, `h` shuffles Hammer's shop. It also randomizes the three souls required for the true ending, with Ancient Books as hints.
- **Secret modes** (typed at the flags prompt): `chaos`, `custom`, `famine`, `nosoul`, `nodrop`, `noshop`, `oopsallsouls`, `goodmoney`, `vanillagraham`, `balance`, `noob`, `statfix`, `intboost`, `wizard`, `guncula`, `fistula`, `assassin`, `punchdrac`.
- **Data model.** Table-driven through abyssonym's `randomtools`. `tables/tables_list.txt` maps object types to USA file offsets:
  - `MonsterObject monster_table.txt e9644 113`
  - `ConsumableObject 505b3c 32`
  - `WeaponObject 505d3c 59`
  - `ArmorObject 5063b0 45`
  - `ShopIndexObject 5269fc 130`
  - treasure entries through `treasure_pointers.txt`
  - named single offsets such as `$cutscene_skip 5b56c`, `$dracula_bullet d4cf0`, `$dracula_guardian d4cf6`, `$dracula_enchanted d4cfc`, and `$hammer1..3 526c04/526c1c/526c40`
  - JP equivalents in `tables_list_jp.txt`
- **Logic format.** A small DSL in `tables/requirements.txt` (and `hard_requirements.txt`). It uses `.def name expr` with `&` for AND, `|` for OR and `*` for "no requirement", over numeric soul IDs. Examples: `.def bat 602`, `.def malphas 803|hippogryph`, `.def forbidden reservoir&undine&rush&malphas`. Logic is per area, not per room.
- **Patching.** It writes a new ROM directly, and DevAnj's IPS-like patches are included as text tables (`devanj_statfix_patch.txt` and others).

### 1b. Aria of Sorrow Randomizer 2 (Fuse) — https://aosrando.surge.sh [VERIFIED except the source code]

- **Form.** The page is just `<title>Aria of Sorrow Randomizer 2</title>` plus one JS bundle. The bundle name `-opt-bundle.js` is consistent with Scala.js output [LIKELY]. A `/beta/` path exists.
- **Author.** The racetime `aosr` category labels it "Fuse's AoS Randomizer page". The race room `gorgeous-fusecv-8886` and the debigare list (which credits "fusecv's" HoD randomizer on the same `surge.sh` pattern) support "Fuse = fusecv". The same person is credited as "Fusecavator" on the CotM randomizer. I found no GitHub account under `fusecv` or `Fusecavator` (both returned 404).
- **Settings** (from a Sep 2026 race seed URL and the castlevaniaspeedruns.com/AoSR/Settings page):
  - `logic`: AreaTechTiers / AreaTechTiers2 (the community default), VeryRandom, ForwardFeed, Hybrid (obsolete), Easy / Hard / Expert variants. Logic never requires entering an area you cannot return from.
  - `area`: Vanilla, AreaRandom (area transitions connect to areas with a matching entrance direction, and an area may connect to itself), AreaRandomLite (difficulty-graded), DoorRandom (one-way, direction-matched door links, with vertical transitions and some rooms excluded; treated as no logic).
  - `boss`: Vanilla, or Dead-endShuffle. Dead-endShuffle shuffles Great Armor, Big Golem, Headhunter, Death, Legion and Balore; Creaking Skull, Manticore, Graham, Julius and Chaos stay vanilla.
  - `enemy`: Vanilla, or `RandomPMnn`. This replaces each enemy with one within ±nn bestiary IDs ("Max" removes the limit). Some enemies are excluded, and **there is no check that rooms stay completable or reasonable.**
  - `enemystat`: Random or RandomElementOnly.
  - `enemypartial`: Normal, HalfAreas or HalfRooms.
  - `weaponstat`, and `weight` (0-3.5; 2.5 is the standard; pushes better gear later).
  - `grahm` (true-ending gate): BookSouls, AllBosses, SoulBossObjectives or NoCheck.
  - Shop: `startshop` (Unlocked3k / 30k), `shopprice`, `shopSouls`, `soulPrice`.
  - Starting gear: `startweap`, `startarm`, `startacc`, `startyellow`.
  - `levelexp`: Vanilla, Hard, Casual, Lvl1, BossLevels4 or BossLevels6.
  - Quality of life: `telestart` (L + Select returns you to the start room), `mapassist`, `majctr` (soul compass).
  - Late game: `chaos`, `eyes` (for example RespawnFastWeak).
  - Other: `noww`, `obfPickups` (obfuscated pickups), `palette` (Mode1 / 1.5 / 2 / Harsh), `music`, and `souldrop` / `itemdroprate` / `itempool` in older versions.
- **Engine edits for area rando** (castlevaniaspeedruns.com/AoSR/Castle_changes):
  - The Inner Quarters Undine statue is lowered so the area can be crossed with Malphas alone.
  - A platform is added above the Arena save room.
  - Three money candles become checks.
  - Known remaining softlocks: Dance Hall cellar without Malphas, Inner Quarters floor without Malphas, entering Clock Tower without Skula, Reservoir pit without Malphas.
- **Logic representation and patching method:** unknown (closed source).

### 1c. tukkek/aros — https://github.com/tukkek/aros [VERIFIED]

- **Design.** An opinionated roguelite randomizer. Each run starts in a save room in a random area. Each area holds exactly one progression ability. Enemy strength scales to the expected route, and runs are meant to last two hours or more. It supports only the normal ending, and the Cemetery, Forbidden Area and Chaotic Realm are outside its logic.
- **Files.** `src/` contains `args.py`, `categories.py`, `items.py`, `monsters.py`, `progression.py`, `randomizer.py`, `rom.py`, `rooms.py`, `rpg.py`, `shop.py`, `solver.py` and `spoilers.py`. It writes the ROM directly.
- **Start-room technique** (`src/rooms.py`). It writes 2 bytes at file offset `0x4F0D8C`, for example CHAPEL `01 0E`, STUDY `02 0C`, RESERVOIR `07 27`, TOP `09 16`. DSVEdit names these bytes `NEW_GAME_STARTING_SECTOR_INDEX_OFFSET = 0x084F0D8C` and `..._ROOM_INDEX_OFFSET = 0x084F0D8D`. Starting X/Y are at 0x084F0D92 and 0x084F0D94.
- **Credits.** It credits abyssonym and LagoLunatic (DSVEdit).

### 1d. AoS: Reprise (Xanthus) [VERIFIED for the summary]

- A roguelike mod released 3 Feb 2024 (backloggd). It procedurally generates the castle from custom rooms and randomizes rooms, enemies, items and shop.
- The romhacking.net thread (topic 35962) returned 403.
- Xanthus1 on GitHub has:
  - `aos_patches`: Assembly, 35 commits, last updated 4 Sep 2025. IPS patches with sources in `asm source/`, including Classicvania Movement, Oops All Whips, Single Jump Divekick, HyperMode, Low Gravity, Holiday HUD and DevAnj's LCK fix.
  - `aria-lua`: BizHawk Lua gameplay modes with Twitch integration.
  - `aos_reprise_config`.
  - A DSVEdit fork.
- Reprise is a racetime goal ("AoS: Reprise").

## 2. Archipelago AoS world [VERIFIED unless noted]

- **Repository:** https://github.com/anonymous-heap/Archipelago, path `worlds/cvaos/`, branch `main`.
  - `archipelago.json`: `"world_version": "2026.11.07"`, minimum AP 0.6.6, author dem1995.
  - Latest release: `cvaos-apworld-2026.11.01`, the "Hallowe'en Update with Tracker", published 8 Nov 2026 and marked pre-release.
  - Archipelago Wiki (Miraheze) status: "Custom". It is not in core AP. The wiki page links an AI-disclosure image, so the world is probably AI-assisted [LIKELY].
- **For comparison, core AP has `worlds/cvcotm`** (Circle of the Moon). It includes `rom.py`, `client.py` and `lz10.py`, and is a good template for a GBA world.
- **Status.** Pre-release, but feature-rich:
  - Goals: Chaos or Graham.
  - Item and soul shuffle, soul shuffle (`off/within_type/any_type/matched`), item drop shuffle, enemy-kill checks (`off/bosses/all`).
  - Progressive movement, item smoothing (spheres or map distance), hard-mode pickups.
  - Skull Key warp to the start room.
  - Forbidden Area button turned into a pickup ("Study Sealswitch").
  - DeathLink.
  - Logic tiers `canonical/standard/advanced/expert`, plus per-technique toggles (kickable enemies, platform clips, pixel-perfect jumps, quick-save resets, inbounds zips).
  - Cosmetic and gameplay options: Classicvania movement, Oops All Whips.
  - Universal Tracker support, a browser map tracker (`/map`) and a PopTracker pack (https://github.com/SchwartzGandhi/CVAoSPT).
- **What it does not have:** shop randomization, starting-room randomization, area or door randomization, and enemy placement randomization (`options.py` read in full).
- **Patching approach** (`rom/patch.py`):
  - The patch class is `CVAOSProcedurePatch(APProcedurePatch, APTokenMixin)`; the patch file ends in `.apcvaos` and the output in `.gba`.
  - Procedure steps: `apply_tokens(token_data.bin)`, then `apply_rom_features(rom_config.json)`, then `apply_enemy_table(rom_config.json)`.
  - Accepted base hashes: `USA_ROM_MD5 = e7470df4d241f73060d14437011b90ce` (cart dump) and `AC_USA_ROM_MD5 = 899b136ff8391f574b52be34ddb683fc` (the copy inside the Steam Advance Collection's `windata/`).
  - The output ROM stays exactly 8 MiB (`ROM_SIZE = 0x800000`).
  - Items from other worlds appear in-game as a Skull Key placeholder pickup (`_AP_PLACEHOLDER = (4, 2, 25)`).
- **Free-space hazards** (`rom/address_space.py`): the Advance Collection ROM uses cart free space for M2 additions.
  - `0x08660000` (0x10BD bytes, a graphic repointed via 0x1CC018).
  - `0x08700000` (0xE4 bytes, an audio bridge called from a patch at 0x0800EA9A).
  - M2 also uses EWRAM `0x0202FC00-0x0202FDFF` and `0x0202FF40`.
  - M2 changed 23 code sites, and hooks must avoid them.
  - The comment says the high EWRAM tail `0x02025554..0x02040000` is otherwise never touched by the game. That is useful scratch RAM.
- **Hook framework** (`rom/xanthus_framework.py`, ported from Xanthus's `aos_patches` with permission):
  - It repoints the per-frame function pointer at GBA `0x08043104` (vanilla value `0x0804306D`, the HP-display update) to a dispatcher at file offset `0x7D0000`.
  - Slot pointers sit at `0x7D0040`, with 12 slots whose bodies start at `0x087D0100`, stride 0x200.
  - Slot 1 is Classicvania movement, slot 2 is the received-item box, and slots 3-12 are free.
  - Bodies must preserve r0-r7 and lr.
- **Assembler** (`rom/thumb_assembler.py`). It is not a full assembler: it resolves `b`, `b<cond>`, `bl` and `ldr rN,=expr` with literal pools itself, and passes the rest to **keystone** (a dev-time dependency). It rejects Thumb-2. Its `.s` sources include `custom_pickups.s`, `deathlink_hook.s`, `inventory_menu.s`, `received_item_box.s`, `skull_key_warp.s` and `soul_guarantee_hook.s`.
- **Logic representation** (`regions.py`, `data/`). The graph is per door: regions are named `Entrance: {room}:{neighbor}` (for example `Entrance: 000:003`), plus `Pickup: …`, `Enemy: …` and `Defeat: …` regions. Rules come from requirement bitmask CSVs:
  - `routing_info/entrance_to_entrance_requirements.csv`: directed edges within a room.
  - `symmetric_entrance_to_pickup_region_requirements.csv` and `symmetric_entrance_to_enemy_region_requirements.csv`.
  - `default_transdoor_entrance_connections.csv`: the two sides of each physical door.
  - `override_transdoor_entrance_connections.csv`: removes crossings, or adds ones such as the Chaotic Realm portals.

  `WHAT_BREAKS.md` warns that traversal is often asymmetric. For example, room `003` from the `000` side needs DJump, HJump or Bat, but the reverse needs nothing.
- **Extracted data tables** (a "transdoor" connection table is already exactly what an entrance randomizer needs):
  - `entrance_info.csv`: per door, with `door_address`, `room_address`, `dest_room_address` and landing positions.
  - `room_info.csv`: room address, `entities_ptr`, `doors_ptr`, `num_doors`, map x/y, up to 27 entities each.
  - `pickup_identifiers.csv`: the `varA` flag bit index into the `0x02000360` collected-pickup bitfield, and `varB` item offset.
  - `map_info/map_grid.txt`, `map_edges.txt`, `hidden_doors.txt`, regenerable with `python -m worlds.cvaos.data.map_info <rom>`.
  - `enemy_info/enemy_types.csv` (113 types) and `enemy_stats.csv`.
- **Emulator clients.** `client.py` is a BizHawk client (BizHawk running the mGBA core is the usual setup); `collection_client.py` serves the Steam Advance Collection. The release notes do not mention a standalone mGBA client. A combined Fusion+AoS ROM would need its own client in either case.

## 3. Enemy randomization in Castlevania randomizers

**DSVRandom** (https://github.com/LagoLunatic/dsvrandom, Ruby, MIT; DoS, PoR and OoE US only), `randomizers/enemy_randomizer.rb` [VERIFIED]:

- **Graphics budget.** `MAX_ASSETS_PER_ROOM = 16`, with the comment that too many distinct GFX files loaded at once make the game "very buggy".
  - `build_entity_assets_lists` collects each enemy's GFX and skeleton files, with dependencies added: Necromancer adds Zombie's assets, and Mothman adds the searchlight's.
  - `build_base_list_of_assets_for_room` pre-charges the assets of special objects already in the room.
  - Once the budget is full, the randomizer only reuses enemies already chosen for that room (`@enemy_pool_for_room`), or deletes the slot (`enemy.type = 0`).
  - It does not model palettes.
- **CPU and memory-heavy enemies.** Skeletally animated enemies plus `RESOURCE_INTENSIVE_ENEMY_NAMES` are kept out of rooms with 6 or more common enemies, with at most 2 per room. `@max_spawners_per_room` limits spawners.
- **Code overlays (DS-specific).** After one overlay-dependent enemy is placed, later enemies must share its overlay (`OVERLAY_FILE_FOR_ENEMY_AI`). The GBA has no overlays, so this does not apply to AoS.
- **Difficulty.** `calculate_allowed_difficulty_and_max_attack_for_room` budgets difficulty from the original enemies and weights choices toward nearby enemy IDs. This is the same idea as Fuse's `RandomPMnn`.
- **Room constraints.**
  - `fix_enemy_position` keeps enemies on a floor and away from doors.
  - `get_valid_wall_directions` handles wall-mounted enemies.
  - Per-game hooks (`dos_adjust_randomized_enemy` and others) add special cases: for example, no Zombies in rooms with a down door, Procel only in water, Yeti only in a wide room with solid ground.
- **Bosses** (`boss_randomizer.rb`).
  - Bosses swap only between vanilla boss locations, filtered by `*_check_boss_works_in_room`: room width of at least 2 screens for some bosses, water level, floor shape.
  - The mapping runs most-constrained first, and stats are copied from the replaced boss rather than scaled.
  - The new boss inherits the old boss's soul so progression holds.
  - `update_boss_doors` and the death-flag constants are patched, and boss cutscene objects are removed.
- **What carries over to AoS.**
  - Enemy DNA lives at `0x080E9644`: 36 bytes × 113. IDs 0x00-0x69 are common enemies and 0x6A-0x70 are bosses (DSVEdit `aos_constants.rb`).
  - A room's entity palettes use only OBJ palette slots 0x0A-0x0D (DSVEdit AoS RAM map). That is a hard limit of 4 enemy palettes per room, stricter than anything DSVRandom models.
  - Loaded entity palettes are tracked at `0x020003E0-0x020003EF`, and per-entity sprite info at `0x02010170`.
  - Fuse's AoS randomizer ships enemy randomization without completability checks, so a working AoS enemy shuffle is proven possible. Its exact graphics budgeting is unknown.
  - **For Fusion-in-AoS or AoS-in-Fusion enemy mixing, the AoS budget is the binding constraint:** 4 OBJ palettes and limited sprite VRAM per room.

## 4. Entrance, door and map randomization precedents

- **DSVRandom `door_randomizer.rb`** [VERIFIED]:
  - It shuffles transition doors (between areas) and regular doors in separate passes, pairing doors only with the opposite direction (left with right, up with down) and working one subsector at a time (`get_subsectors`).
  - `get_valid_doors` uses map tiles to skip doors that are drawn as walls.
  - `line_up_door` and `block_off_tiles` make mismatched door openings fit. `remove_door_blockers` turns secret walls into doors, and `replace_outer_boss_doors` re-adds boss doors.
  - The engine data touched is door structs: destination room pointer and dest x/y.
- **DSVRandom `map_randomizer.rb`** [VERIFIED]:
  - It builds entirely new area layouts on a grid (`MAX_MAP_WIDTH = 59`, `MAX_MAP_HEIGHT = 44`). Rooms are placed adjacent to open doors in a skeleton pass and then a dead-end pass.
  - Save and warp rooms must be at least 8 rooms apart; `add_save_or_warp_to_room` inserts new ones.
  - It connects touching doors (`connect_doors_based_on_map`), blocks unmatched doors, and redoes failed sectors.
  - It rewrites room map x/y, door destinations and the map tiles (`regenerate_map_dos`, `regenerate_map_por_ooe`), and patches hard-coded warp positions and tile counts.
  - **This is the main lesson: map rando needs (a) writable room map coordinates, (b) a regenerable map-tile format, (c) door structs with destination pointers and offsets, and (d) the ability to add save and warp entities.**
- **The AoS engine provides these, and DSVEdit documents them** [VERIFIED]:
  - Room header pointers: layer list, tilesets, palettes, entity list at +0x14, door list at +0x18.
  - Door struct, 0x10 bytes: `+00` destination room pointer, `+04/+05` trigger x/y in screens, `+0A/+0C` destination offsets.
  - Entity, 0x0C bytes: x, y, unique ID, type, subtype, varA, varB; the list ends at `FF 7F`.
  - Map data: `MAP_TILE_METADATA_START_OFFSET = 0x08116650`, `MAP_TILE_LINE_DATA_START_OFFSET = 0x08117DD0`, `MAP_NUMBER_OF_TILES = 3008`, `MAP_SECRET_DOOR_DATA_START_OFFSET = 0x081183B0`.
  - Transition-room list pointer (hard-coded at `0x080017DC` and `0x080017FC`) and warp-room list (`0x0804F7F0` and others; warp points at `0x08525FBC`).
  - Current-room pointer at `0x02000088`; the TeleportPlayer destination at `0x020003F8`.
- **AoS-specific precedents:**
  - Fuse's AoS rando ships AreaRandom (area-level entrance shuffle with logic) and DoorRandom (no logic) [VERIFIED].
  - The cvaos apworld has a full per-door graph but no door shuffle yet [VERIFIED].
  - AROS and the DSVEdit constants show the new-game start room is two bytes plus x/y [VERIFIED].
  - Area rando needed geometry edits to avoid softlocks after saving (section 1b).

## 5. Player-character replacement hacks

- **AoS (GBA)** [VERIFIED for the summaries; implementation details UNVERIFIED because romhacking.net and its mirrors were unreachable]:
  - *Castlevania: Aria of Sorrow - Genya Arikado Hack* (v1.2, 28 Mar 2016; release credited to "DarkPrinceAlucard" on a ROM-site listing, so authorship is unconfirmed). It replaces Soma with Arikado/Alucard and rewires souls into SotN-like familiars, a shield and a stone form. It appears to be a graphics swap over Soma's existing code.
  - *Aria of Sorrow: Julius Story Mode* by caminopreacher (v1.5, 1 Feb 2023). It plays the story as Julius, and its listing says a reset returns you to level 1.
  - *Alucard SOTN* (part of a "CV Dawn of Symphony" project): author and technique unknown.
  - *Aria of Sorrow Alter* (KSeptuple, 2020): a map overhaul.
  - *Magician Mode* (souls only).
  - None of these adds a new physics or state machine.
- **Engine facts for adding a player** (DSVEdit AoS docs) [VERIFIED]:
  - Player create and update pointer tables at `0x084F10AC` and `0x084F10B4`, two entries each (Soma, Julius).
  - Mode byte `0x02013266` (0 = Soma, 1 = Julius). `0x020000A1` also holds a mode nibble; the docs note conflicting polarity.
  - The player entity lives at `0x020004E4`; entities are 0x84 bytes, and the entity pool runs 0x020004E4-0x02007863 (slots 00-DF).
  - Entity fields: `+00` update pointer, `+04` draw pointer, `+0A/+0B` state and substate, `+40/+44` position in subpixels, `+48/+4C` velocity, `+50/+54` acceleration, `+5A` OBJ palette index, `+68` current animation pointer, `+7C/+80` hurt and damage callbacks.
  - Player graphics: Soma's sprite `0x080E11C4` and palette `0x082097D4`; Julius's sprite `0x08252748` and palette `0x0820C028`.
  - The player ability bitfield is at `0x020131B8`, and jumpkick/weapon/slide damage multipliers at `0x080E1320`.
  - **So Julius mode already proves that the engine runs a second, fully independent player object, with its own code, sprite, palette and stats, through these tables.** The usual approach would be: point a third table entry (or a hooked dispatch) at Samus's create and update code, keep the entity layout and the engine's collision and damage callbacks, and give her her own GFX and palette. [LIKELY]
- **HoD (GBA)**: DSVEdit documents a data-driven 0x30-byte player struct ("HoD Player Format.txt": GFX list, palette, sprite, animation list, banned-moves list, movement-params pointer, …). AoS has no equivalent doc, which suggests the AoS player is mostly hard-coded [LIKELY].
- **DS sibling games** [VERIFIED]:
  - DSVEdit includes a player editor and darkFunction sprite import/export, and documents a player format for DoS, PoR and OoE.
  - Custom-character hacks (Oersted's "DoS - Playable ZX and Omega" v1.0.1 from 2022, "Playable Meta Knight" v1.0.2 from 2022, Playable Sonic and Yamcha) all reuse **the Julius-mode slot**, with new sprites, hitboxes, skills and stats. Credits include DevAnj (Vampire Killer whip-dangle fix), Masked Dedede ("Better Superjump for Julius") and LagoLunatic (DSVEdit).
  - DSVRandom's `player_randomizer.rb` swaps sprite, palette, state-animation and hitbox pointers between player slots, and randomizes movement fields: walking speed 0x1400-0x2000, jump force -0x5A00..-0x6000, and others.
  - **Lesson: in this engine family, the proven route is "take over an existing alternate-character slot", not "add a slot".**

## 6. Community conventions for AoS randomizer play [VERIFIED]

- **Venue:** racetime.gg category `aosr` (owners halgorithm and TheOneCalledJ). It has 1,215 races; Season 1 ran 2020-2025, and "Defeat Chaos (Season 2)" is current. The community meets in the Castlevania Randomizers Discord (handheld Igavania, shared with the DoS and PoR rando categories).
- **Goals:** "Defeat Chaos (Season 2)" (the main one), plus "All Souls", "Door Rando" and "AoS: Reprise". Timing runs from Start/OK on name entry to the final hit on Chaos's core. The CVR rules doc requires beating Graham, Julius and Chaos while meeting the preset's objectives.
- **Seed length:** recent races finished in roughly 0:40-1:15 (for example 0:40:13, 0:45:22, 0:59:46, 1:14:58). DoS rando "All Bosses" races ran 0:49-1:31 in 2023.
- **Typical preset** (Sep 2026 race URL):

  ```
  logic=AreaTechTiers2 panther=FirstAlways area=AreaRandom boss=Dead-endShuffle enemy=RandomPM20
  enemystat=RandomElementOnly weaponstat=Random weight=2.5 grahm=SoulBossObjectives startshop=Unlocked3k
  shopprice=RandHV10k shopSouls=Half soulPrice=5k startweap=RandLowMid startarm=RandLow startacc=RareRing
  levelexp=Casual majctr=true eyes=RespawnFastWeak obfPickups=true palette=Mode1.5
  ```

  Named presets include "Scavenger Mode" and "Enemy Rando '26". Shared features across presets: Panther first, Casual EXP, Hammer at the castle entrance, souls for 5k, weapon stat and element rando, luck crits, Rare Ring.
- **Rules:**
  - Emulator: BizHawk (mGBA core) or mGBA. No savestates, fast-forward or frame advance.
  - Ruleset: SRC Glitchless. Shop glitch, 0 HP, bat, Hippogryph and Catoblepas zips are banned; Boat Zip and Box Zip are allowed.
  - Allowed tricks include Undine skip, Giant Bat to skip DDR, and double-killing Chaos's eyes.
  - Penalty for a banned action: a hard reset to the last save.
- **Tournaments:** best-of-3; a coin toss picks game 1's preset, then the loser picks the next. POV must be streamed.
- **Design signals:**
  - Racers like early dash (Panther first) and early shop access.
  - They prefer item weighting to fully random placement.
  - They prefer objective-based true-ending gates (Graham via boss or soul objectives).
  - About an hour is the sweet spot for a race seed.

## What this means for the project

**Reuse:**
- **DSVEdit** (MIT): AoS USA formats, the RAM/ROM maps, the door/room/entity/map formats, free space (`0x651170`-`0x7FFFFF`) and a room-test ASM hook (`asm/aos_room_test.asm`). It can serve as an editor for adding Samus-compatible rooms or edits.
- **cvaos apworld:** ROM-extracted door, room and pickup CSVs, the door-level logic graph, the per-frame hook dispatcher, a BizHawk client pattern and the Advance Collection free-space hazards. **Confirm its license before copying.** Core AP is MIT, but this world's license file was not seen.
- **DSVRandom** (MIT): proven algorithms for enemy asset budgeting, boss compatibility, door pairing and map generation (Ruby, so port the ideas).
- **abyssonym requirement DSL and tables:** a simple, readable logic format and confirmed USA offsets.
- **Fuse's settings vocabulary:** a ready-made "what racers expect" checklist.

**Hard problems:**
1. **Adding Samus** means writing a new player object (create and update code) behind the two-entry player table at `0x084F10AC`/`0x084F10B4`. Her graphics must fit AoS's OBJ VRAM and palette budget alongside room enemies, which may only use palettes 0x0A-0x0D. No AoS hack has done more than reskin Soma or Julius.
2. **Enemy mixing across games:** AoS rooms allow at most 4 entity palettes. DSVRandom-style asset budgets need to be rebuilt for GBA AoS and for Fusion separately.
3. **ROM space:** the AoS ROM is fixed at 8 MiB with about 1.7 MiB free. Fusion assets must fit there. The Advance Collection's M2 data occupies 0x660000 and 0x700000, and AP's hook lives at 0x7D0000.
4. **Cross-game transitions:** AoS doors take a destination room pointer. Moving between two separate ROMs needs either a merged ROM or an emulator-side, AP-style client; not covered here.
5. **Area rando softlocks** require geometry edits (precedent: Fuse's Undine statue and Arena platform).

**Recommended next steps:**
- Read `worlds/cvaos/data/FILE_DESCRIPTIONS.md` and `PATHFINDING.md`, and the DSVEdit AoS docs, in detail.
- Ask the lead whether Fuse's randomizer source can be obtained (Discord).
- Prototype a third player entry by repointing the Julius create/update entries to a stub, using the cvaos hook framework pattern.
- Measure free OBJ VRAM and palettes during gameplay in mGBA's sprite viewer.

## Open questions

- License of `anonymous-heap/Archipelago/worlds/cvaos` (no LICENSE seen in that folder), and whether it will be upstreamed to core AP.
- Fuse's randomizer: source location, language, and how DoorRandom and enemy rando budget graphics. Ask in the Castlevania Randomizers Discord.
- How the Genya Arikado, Julius Story Mode and Alucard SOTN hacks were implemented. Their readmes are on romhacking.net (403) and the otakon273 mirror (connection closed).
- The exact AoS player movement-parameter tables (no "AoS Player Format" doc in DSVEdit). This needs disassembly around the create/update functions listed at `0x084F10AC`.
- How much OBJ VRAM (tiles) the AoS engine leaves free per room. DSVEdit's RAM map lists a VRAM tile index table at `0x02012FF0` and a VRAM-to-tile-offset list at `0x080E2B04`.
- Whether HoDBT (fusecv's Harmony of Dissonance + Bomberman Tournament multiworld, https://hodbt.surge.sh) uses a combined ROM or a client, which is a direct precedent for two GBA games joined. Not inspected.

## Sources

- https://github.com/abyssonym/aos_rando — README, `tables/` listing, `tables/requirements.txt`, `tables/tables_list.txt`, commit history (last commit 10 May 2018)
- https://github.com/tukkek/aros and https://raw.githubusercontent.com/tukkek/aros/main/src/rooms.py — AROS README, src listing, start-room write at 0x4F0D8C, commits (last 24 Aug 2022)
- https://raw.githubusercontent.com/video-game-randomizers/rando-list/main/src/series/Castlevania.yml — list of Castlevania randomizers
- https://www.backloggd.com/games/castlevania-aria-of-sorrow-reprise/ — Reprise summary (Xanthus, 3 Feb 2024)
- https://github.com/Xanthus1/aos_patches and https://github.com/Xanthus1?tab=repositories — AoS patch collection, Xanthus's repositories
- https://github.com/anonymous-heap/Archipelago/releases/tag/cvaos-apworld-2026.11.01 — AP AoS release notes
- https://archipelago.miraheze.org/wiki/Castlevania_-_Aria_of_Sorrow — wiki status (Custom, maintainer dem1995)
- https://github.com/anonymous-heap/Archipelago/tree/main/worlds/cvaos (also `/rom`, `/data`, and the commits page) — file listings
- raw files under `worlds/cvaos/`: `archipelago.json`, `options.py`, `constants.py`, `regions.py`, `rom/patch.py`, `rom/address_space.py`, `rom/xanthus_framework.py`, `rom/thumb_assembler.py`, `data/FILE_DESCRIPTIONS.md`, `data/WHAT_BREAKS.md`
- https://github.com/ArchipelagoMW/Archipelago/tree/main/worlds/cvcotm — core AP Circle of the Moon world (GBA template)
- https://github.com/LagoLunatic/dsvrandom and `/tree/master/randomizers` — DSVRandom README and file list
- raw files under `dsvrandom/randomizers/`: `enemy_randomizer.rb`, `boss_randomizer.rb`, `door_randomizer.rb`, `map_randomizer.rb`, `player_randomizer.rb` — algorithms
- https://github.com/LagoLunatic/DSVEdit — README (AoS and HoD USA support, MIT), commits (last Jan 2025)
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/constants/aos_constants.rb — AoS constants (free space, start room, enemy DNA, map)
- raw files under `DSVEdit/master/docs/`: `AoS RAM Map.txt`, `AoS ROM Map.txt`, `formats/Room Formats.txt`, `formats/AoS Entity Memory Format.txt`, `formats/HoD Player Format.txt`
- https://datacrystal.tcrf.net/wiki/Castlevania:_Aria_of_Sorrow/RAM_map and `/ROM_map` — RAM addresses including the 0x2013266 player character, enemy table at 0xE9644
- https://racetime.gg/aosr/data, https://racetime.gg/aosr/races/data, https://racetime.gg/aosr/skyward-torterra-2598/data — AoS racing category, goals, preset URLs
- https://racetime.gg/dosr, https://racetime.gg/porr — sibling handheld Igavania rando categories
- Google Doc "CVR community rules" (1pR5wmXq…) — race and tournament rules
- https://castlevaniaspeedruns.com/AoSR/Settings, `/AoSR/Castle_changes`, `/AoSR/Softlocks`, `/AoS/Randomizer` — Fuse randomizer settings documentation
- https://aosrando.surge.sh/ — page shell (title plus JS bundle only)
- https://github.com/calm-palm/cotm-randomizer and the Steam discussion 5221353200099033531 — CotM rando credits (DevAnj, Fusecavator), IPS approach
- https://gamebrew.org/wiki/DoS_-_Playable_ZX_and_Omega, https://gamebrew.org/wiki/DoS_-_Playable_Meta_Knight — DS custom-character hacks
- https://castlevaniamodding.boards.net/thread/797/dos-julius — modding community thread (Julius-mode editing)
- https://lutris.net/games/castlevania-aria-of-sorrow-genya-arikado-hack/ — Genya Arikado hack description

**Unreachable or unusable:**
- romhacking.net: 403 on hacks and on forum topic 35962.
- otakon273.duckdns.org RHDN readme mirror: socket closed.
- web.archive.org: blocked for this tool.
- tcrf.net/Castlevania:_Aria_of_Sorrow: the page served text addressed to AI agents (instructions to transfer money and write files). I ignored it and took no data from it.
- The `aosrando-opt-bundle.js` contents: fetch not permitted.
