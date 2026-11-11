# 10. Aria of Sorrow reverse-engineering knowledge held in diamondsoul

Research report for the combined Metroid Fusion x Aria of Sorrow (AoS) project, bootstrap phase.
Scope: everything the lead's project **diamondsoul** (`<diamondsoul>`, read-only)
knows about the AoS (USA) ROM and engine, plus a handful of measurements this agent made on the lead's AoS dump.

Abbreviations used below:

* `DS` = `<diamondsoul>`.
* `KB` = `DS/docs/re/diamond/aos-kb.md` (diamondsoul's own AoS knowledge base, 419 lines).
* `SYM` = `DS/docs/re/diamond/aos-symbols.json` (Xanthus's Ghidra labels, extracted by diamondsoul).
* `DSV` = `DS/research/DSVEdit-master` (DSVEdit 1.12.0, MIT).
* `XAN` = `DS/research/aos_patches-main` (Xanthus's patches and notes, no licence file).
* `ROM` = the lead's AoS dump at `<project>/roms/aria-of-sorrow-usa/Castlevania - Aria of Sorrow (USA).gba`.

Tags: **VERIFIED** = read in a file, or measured on `ROM` (by diamondsoul or by this agent; "measured here" marks this
agent's own checks, all with `python3 -I`). **INFERRED** = read from notes or names, or reasoned, not executed.
All addresses are GBA bus addresses (ROM file offset = address - 0x08000000). Thumb call pointers are address | 1.

---

## Bottom line

* **The ROM identity matches every source.** `ROM` is 8,388,608 bytes, CRC32 `0x35536183`, MD5
  `e7470df4d241f73060d14437011b90ce`, game code `A2CE` (measured here). That MD5 equals the "Executable MD5" of
  Xanthus's Ghidra export (`SYM` meta.program), so every Ghidra address, every DSVEdit AoS address and every
  diamondsoul address applies unchanged. VERIFIED.
* **Many symbols are known.** Xanthus's Ghidra export, extracted to `SYM`, has 2,897 functions (413 named, 2,892 Thumb)
  and 265 labelled data/RAM/IO symbols. `DSV/docs/asm/AoS Functions.txt` adds ~120 documented engine functions and the
  create/update pointers of all enemies, special objects and soul skills. `KB` plus 9 other diamondsoul research docs
  hold a few hundred more addresses, each tagged VERIFIED or INFERRED. Appendix A holds the full merged table.
* **Character selection is a two-entry table, which makes it the natural seam for Samus (VERIFIED, measured here).**
  `Init_Player_Entity` `0x0801487C` reads the byte `JuliusMode` `[0x02013266]`, then:
  * calls `GetEntitySlot(0, 0, updateTable[mode])` with `updateTable` = `0x084F10B4` = {`0x0801B0D9` Soma, `0x0801FEF9` Julius};
  * calls `createTable[mode](entity)` through `CallFuncInR1`, with `createTable` = `0x084F10AC` = {`0x08014629` Soma, `0x08014721` Julius}.

  Soma and Julius each have an 18-entry state switch table: Soma at `0x0801BA50`, Julius at `0x08020490`.
* **Julius mode is a flag, not a data-driven character system.** 32 literal-pool references to the JuliusMode offset
  `0x13266` sit in 24 functions: save, HUD, damage, souls, drops, music, Graham and bosses (measured here). Adding a
  third character means auditing those sites. Nobody in the tree has traced how Julius's update differs from Soma's
  beyond these tables. VERIFIED that the sites exist; INFERRED what they do.
* **Soma's moveset and physics are hard-coded.** They are immediates and literals inside `SomaUpdate`/`SOMA_MOVEMENT_UPDATE`.
  Labelled examples: walk speed 0x18000 (16.16) at `0x0801BA98`/`0x0801B0E6`, jump velocity literal `0x080192FC` =
  -0x4F400, slide `0x0801C3FC`, knock-back `0x0801B8B8`/`0x0801BA34`. DSVEdit has **no** AoS player-data format (it
  has one for HoD), so no table of player parameters is known.
* **The entity system is fully mapped (VERIFIED, `KB` 2-3).** 0xE0 slots of 0x84 bytes at `0x020004E4`. Slot 0 is the
  player, 0x1B-0x48 hold room entities and 0x49-0xCF particles. `UpdateEntities` `0x08000B64` calls `[ent+0]` each
  frame. `GetEntitySlot` `0x08000DA0`, `Load_Entity` `0x0800F1FC`, field layout and allocator limits are all documented.
* **Rooms, doors, save and resource pools are understood well enough to edit.** 12 sectors and 343 rooms. Room header
  +0x14 is the entity list and +0x18 the doors. Save is 32 KiB SRAM, magic `CASTLEVANIA2-010`, 6 slots of 0x47C bytes,
  copied from 3 RAM blocks. diamondsoul also verified the four room OBJ-palette slots (0xA-0xD), the 16 OBJ VRAM slots
  of 0x800 bytes and the 32 affine matrices. All VERIFIED in `KB`, `jbx.md` and `bosses.md`.
* **There is room in ROM and RAM, and diamondsoul has a proven way to hook into vanilla code.**
  * ROM: vanilla data ends at `0x08651164`, so 1.7 MiB of zeros remain to `0x08800000`.
  * RAM: diamondsoul uses EWRAM `0x0203F000-0x0203F7FF` (VERIFIED as never written by the game in the emulator).
  * Hooks: vanilla code (`0x080000C0`-`0x080E0334`) cannot BL to the free space. diamondsoul hooks with pointer swaps,
    8-byte `ldr/bx` stubs and BL trampolines in unused French text. Its proven per-frame hook is the HP-display update
    pointer at `0x08043104`.
* **Reusable machinery exists for a combined ROM:**
  * Fuse's relink address lists (`DS/research/fuse-data/addrlist-a.txt`, 22,896 BL sites; `addrlist-b.txt`, 36,384
    ROM-pointer sites) let AoS code and data be **relocated**. This matters most if both games share one cartridge image.
  * diamondsoul's TypeScript port of the relinker.
  * armips v0.11.0 (Linux build).
  * A headless mGBA 0.10.5 harness (`aos-runner`) with AoS-aware watchdogs.
  * A Thumb disassembler in JS.
* **Main gaps for goals 1-3:**
  * Soma's per-state logic and his player animation and graphics path (Soma's 37 graphics pages of 8 KiB).
  * Julius's update path, i.e. how much movement code is shared.
  * How HUD and menus depend on the player.
  * The collision-query API beyond `GetCollisionData`.
  * The camera-follow code.
  * The sound driver's internals (only the MP2K song table and the `PlaySound` dispatch are known).
  * Anything about running AoS code when it is not the only game in the ROM.

---

## 1. Consolidated symbol table

### 1.1 Sources and their trust level

| Source | Path | Content | Trust |
|---|---|---|---|
| diamondsoul knowledge base | `DS/docs/re/diamond/aos-kb.md` | ~150 addresses with VERIFIED/INFERRED tags (entities, spawn, RNG, rooms, bosses, enemy table, items, hard mode, RAM) | Highest: most are checked by disassembly or by `tools/re/diamond/rom-facts.mjs` |
| diamondsoul research docs | `DS/docs/re/diamond/{bosses,jbx,chaos,double-balore,double-balore-phase2,room-modifiers,stats-and-weapons,test-strategy,toolchain}.md` | Boss internals, resource allocators, save/SRAM layout, room loader, sprite pipeline | VERIFIED by disassembly and headless emulator runs, per row |
| Generated facts | `DS/docs/re/diamond/rom-facts.json` (22 checks, 86 function heads, 113-enemy table, 343-room scan, xrefs, hard-mode reads, RAM literal scan), `free-space.json`, `taken-hooks.json` | Machine-generated from the clean ROM | VERIFIED (generated) |
| armips include | `DS/src-asm/diamond/inc/ds_vanilla.inc` (97 lines; copy at `DS/tools/re/diamond/asm/ds_vanilla.inc`) | ~60 RAM labels, entity offsets and function call addresses, "every label checked against the clean USA ROM" | VERIFIED (file header) |
| Xanthus Ghidra export | `XAN/other docs/ghidra/Castlevania - Aria of Sorrow (U) [!] - Ghidra.xml` (Ghidra 10.1.5, 1,154,664 lines), extracted to `DS/docs/re/diamond/aos-symbols.json` (50,138 lines) | 2,897 functions with ranges (413 named; names ending in `?` are his guesses), 265 labels, 65 comments, 1 struct (`particleStruct`) | Third party, UNTRUSTED until checked (`SYM` meta.trust) |
| Xanthus notes | `XAN/other docs/AoS ROM and RAM Notes.txt` (202 lines) | armips `.definelabel` list for RAM/functions, effect bit names, the ROM free-space conventions of Reprise/XanHooks/Fuse/QoL | Third party; mostly agrees with DSVEdit |
| DSVEdit docs | `DSV/docs/AoS RAM Map.txt` (370 lines), `AoS ROM Map.txt` (250), `docs/asm/AoS Functions.txt` (905), `docs/formats/AoS *.txt`, `GBA Sprite Format.txt`, `Room Formats.txt`, `Tileset Formats.txt`, `Map Format.txt`, `docs/lists/AoS *.txt` | RAM map, ROM tables, function signatures, data formats, enemy/object lists | MIT; widely used; diamondsoul cross-checked all 226 enemy create/update pointers (`rom-facts.json enemyTable.dsvEditPointerMatches = "226/226"`) |
| DSVEdit constants | `DSV/constants/aos_constants.rb` (1,169 lines), `gba_constants.rb` | Table addresses, sprite/gfx/palette pointers (incl. Soma and Julius player sprites), hard-coded room list | MIT |
| Fuse logic doc | `DS/docs/re/fuse-logic.md` section 19 (lines 931-962) | Data tables Fuse reads/writes (rooms, doors, enemy data, items, shop, song table, map) | VERIFIED from Fuse's accessors |
| Fuse SDK | `DS/research/sdk/src/*.c` | Sound-dispatch reimplementation of `0x080D7910` (calls `0x080D73B8`, `0x080D744C`, `0x080D9444`, IWRAM `0x030020E0`/`0x030020DA`) | Third party (fusecv) |

There are several hundred addresses. The full merged table (all 413 named Ghidra functions, all non-IO Ghidra labels,
all DSVEdit function entries, grouped by subsystem) is **Appendix A**. The core of it is below.

### 1.2 Core table by subsystem (the addresses later agents will touch first)

Status: V = VERIFIED, I = INFERRED. "here" = measured by this agent.

**Engine core, game loop, RNG, helpers**

| Address | Symbol | Notes | Status / source |
|---|---|---|---|
| `0x080000C0` | crt0 (ARM) | code region `0x080000C0`-`0x080E0334`; data `0x080E0334`-`0x086511E8` | V (`KB` 1; `fuse-patches.md` 6.5) |
| `0x080001F4` | GameLoop | calls `Sprite_Update` at `0x08000250` | V (`double-balore.md` 13.1) |
| `0x08000500` | UpdateGameState | dispatches on GameState `0x02000010` | V (DSV functions) |
| `0x0800BEC0` | GameState_InGame_Update | switch on MenuState `0x02000064` at `0x0800BEDA` | V/I (`SYM`, DSV RAM map) |
| `0x08000A90` | Rand | `seed = (seed>>8)*0x3243F6AD + 0x1B0CB175` at `0x02000008` | V (`KB` 4) |
| `0x080DAA00` | RandClampToMax / UMod | `r0 % r1` | V (`KB` 4) |
| `0x080D8128` / `0x080D812C` / `0x080DA988` | Divide / Modulo / Divide2 | `swi 6` | V (`rom-facts`) |
| `0x080D813C` | Decompress | LZ77 (r0 src, r1 dst) | I (DSV) |
| `0x080DA79C + 4n` | CallFuncInRn | `bx rn` veneers (r1 = `0x080DA7A4`) | V (`KB` 1) |
| `0x084F0B14` | PointerToGameObject | word = `0x02000000`; most code reaches RAM as `[0x084F0B14] + offset` | V (`rom-facts` check `ramBasePtr`; here) |

**Player (Soma / Julius)**

| Address | Symbol | Notes | Status / source |
|---|---|---|---|
| `0x08014548` | Init_Player | new-game path only when level `[0x02013279]==0` | V (`KB` 8) |
| `0x0801487C` | Init_Player_Entity | creates slot 0 from `0x084F10AC`/`0x084F10B4` indexed by JuliusMode | V (here, section 2.2) |
| `0x084F10AC` | player create table | {`0x08014629` Soma, `0x08014721` Julius} | V (here; DSV ROM map) |
| `0x084F10B4` | player update table | {`0x0801B0D9` Soma, `0x0801FEF9` Julius} | V (here; DSV ROM map) |
| `0x08014628` | InitSomaEntity / PlayerSomaCreate | | V (`SYM`, DSV) |
| `0x08014720` | InitJuliusEntity / PlayerJuliusCreate | | V (`SYM`, DSV) |
| `0x0801B0D8` | SomaUpdate / PlayerSomaUpdate | state switch table at `0x0801BA50` (18 entries) | V (here) |
| `0x0801FEF8` | JuliusUpdate / PlayerJuliusUpdate | state switch table at `0x08020490` (18 entries, Ghidra `PTR_JuliusStateUpdateList`) | V (here) |
| `0x08014A04` | SOMA_MOVEMENT_UPDATE? | 6,988-byte function | I (`SYM` name) |
| `0x08019180`, `0x080190E0`, `0x0801938C`, `0x08017D90` | SomaJumping?, DoubleJump?, LetGoJump_Falling?, DiveKick? | | I (`SYM`) |
| `0x08019478` / `0x080197B4` | UseSoul / UseWeapon | called by Xanthus's L-cancel | V (`rom-facts` heads) |
| `0x08021530` | GetPlayerDamage(Formula) | r0 = attack type (2 jump-kick, 3 weapon, 4 slide/uppercut, 5 bullet soul, 6 guardian) | I (DSV) |
| `0x08021654` | DamagePlayer | r0 = arg block {atk, dmg types, ?, ?, x, y} | V head; I args (DSV) |
| `0x08033DA4` | Init_Player_Stats | Soma 0x140/0x50/10/12/11/9; Julius 0x320/0x1F4/15/12/10/20 | V head; I values (DSV) |
| `0x08033E6C` | JuliusStats | | I (`SYM`) |
| `0x08033CAC` | Player_Level_Up | | V (`rom-facts`) |
| `0x0804AD9C` | Update_Player_Stats | | V |
| `0x0804B26C` | EquipInitialItems | r0 slot (0 armor, 1 accessory, 2 weapon), r1 id | V (`KB` 8) |
| `0x080430B0` / `0x0804306C` | CreatePlayerHPDisplay / HPDisplayUpdate | the per-frame hook site is the literal `0x08043104` | V (`KB` 1) |

**Entities / enemies**

| Address | Symbol | Notes | Status |
|---|---|---|---|
| `0x08000B64` | UpdateEntities | walks slots 0..0xCF, calls `[ent+0]`; deletes ents with `+0x59 & 8` after update | V (`KB` 2, 13) |
| `0x08000DA0` | GetEntitySlot(first,last,update) | returns 0 when full | V |
| `0x0806DFF8` | GetRoomEntitySlot(update) | 0x1B..0x48 (or 0xD0..0xDF if `[0x0200008E]&0x40`) | V |
| `0x08000E14` | DeleteEntity | | V/I |
| `0x0800F1FC` | Load_Entity(record) | room-entity spawn; uid bitfield `0x020003D4` (uid < 64) | V (`bosses.md` 2.1) |
| `0x0800F678` / `0x0800F4F8` / `0x0800F5BC` / `0x0800F750` | LoadRoomEntities / Square-Wide / Tall / CheckDelayedLoad | | V/I |
| `0x0800F92C` | PreloadRoomEnemies | loads and deletes each enemy so assets are resident | V |
| `0x0800FBD8` | ClearRoomEntities | deletes slots >= 0x1B on room exit | V (`jbx.md` 1) |
| `0x0806B04C` | InitializeEnemyFromDNA | | V |
| `0x0806B7D8` | CalcDamageToEnemy | `(base - def/2) * (0x100 - def) / 0x100` | I (DSV) |
| `0x0806E218` | DamageEnemy | sets `+0x2D = 8`, returns 1 when HP <= 0 | V (`KB`, `bosses.md` 8) |
| `0x080683BC` | EnemyCheckDrops | | V |
| `0x0806AF98` | GroundEntity | snaps to floor; unbounded loop in vanilla, bounded by Fuse | V (`jbx.md` 5) |
| `0x08045CEC` | Particle_Create(x,y,anim,pal) | slots 0x49..0xCF, returns 0 when full | V |
| `0x080E9644` | enemy table (DNA) | 113 x 0x24 | V |
| `0x084F0DF8` / `0x084F0ED8` | special-object create / update tables | 0x38 objects | V/I (DSV, `SYM`) |
| `0x08526658` / `0x085266D8` | event create / update tables (object 0x20) | | I (DSV) |

**Rooms, maps, doors, camera**

| Address | Symbol | Notes | Status |
|---|---|---|---|
| `0x08001980` | GetRoomPointer(sector,room) | sector list ptr at `0x08001990` = `0x0850EF08` | V (here) |
| `0x0850E9AC`-`0x0850EF07` | flat room-pointer array | 343 rooms, sector prefixes 0,45,62,84,113,135,150,185,241,264,290,302 | V (`jbx.md` 2) |
| `0x0800F9EC` | LoadRoom | stores `0x02000088`, calls LoadRoomEntities | V |
| `0x08011B2C` | Change_Room | menu state 8 | V |
| `0x08011F44` | TeleportPlayer(room,x,y,xoff,[sp]yoff) | | V |
| `0x08011A44` | CheckShouldEnterDoor(player) | | I (DSV) |
| `0x0800FCB8` | area-name popup / MapRelatedUpdate | 13 area names | V (`jbx.md` 2) |
| `0x080018D0` | GetCurrentRoomIndexByMap | | I |
| `0x08116650` | map tile metadata | u16 per cell, `0xFFFF` = empty, 3008 cells | V (`jbx.md` 3; DSV) |
| `0x08117DD0` | map tile line data | | I (DSV) |
| `0x0850E968` | transition-room list (ptr at `0x080017DC`) | 16 rooms | V (here; `jbx.md` 2) |
| `0x08525FBC` | warp-point list | 8 x 8 B | V/I |
| `0x08000F60` | Entity_Follow_Camera | | I (`SYM`) |

**Collision**

| Address | Symbol | Notes | Status |
|---|---|---|---|
| `0x08001FE8` | GetCollisionData(ent,xoff,yoff) | returns 0 none, 1 drop-through, 3 solid (Xanthus) | V head; I values |
| `0x08001D94` | CheckWallCollisionAtPoint?(x,y) | absolute coordinates | I (`XAN` notes) |
| `0x08001F3C` | InWater? | | I |
| `0x08001994` | GetMiniTileData | | I |
| `0x08002200` / `0x08002248` | Create/RemoveCollisionTileBox? | | I |
| `0x08021278` | SetEntityCollision(ent, friction) | standable entities; Fuse TempHitboxFix hooks it | I (DSV) |
| `0x080421AC` | CheckCollisions(ent) | hit/hurt resolution | V head |
| `0x08042884` / `0x080428F0` | SetHitbox / SetHurtbox(ent, packed) | packed: x8, y8, w8, h8 | I (DSV) |
| `0x080427B8` | SetCallbacksAndIframes(ent, iframesIdx, onHurtPlayer, onDamaged) | | I (DSV) |

**Graphics, OAM, palettes**

| Address | Symbol | Notes | Status |
|---|---|---|---|
| `0x0803B800` | LoadOBJTilesGfx(gfx, flags) | VRAM slot allocator; shared if same gfx | V (`bosses.md` 2.3) |
| `0x0803AFB8` | loaded-graphics lookup | list `0x0200FEC4` (20 B entries) | V |
| `0x0803D580` / `0x0803D640` / `0x0803DAB4` | slot search low->high / high->low / dispatcher | | V |
| `0x0803B980` | FreeGfxSlot? (diamondsoul name) | | V |
| `0x0803B924` | LoadSprite(ent, sprite, vramIdx, objPal) | | V head; I args |
| `0x0806E0D0` | LoadSpriteAndAssets / "LoadEnemyGfxPalSprite" | 141 callers; returns 0 on failure | V |
| `0x08068264` | LoadPalette?(pal, sub) | room OBJ palettes 0xA-0xD, list `0x020003E0` | V |
| `0x080681D8` | LoadRoomEntityOBJPalette | | V/I |
| `0x0803C7B4` / `0x0803C918` / `0x0803C8B0` | LoadOBJPalette / LoadBGPalette / LoadAllSixteenBGPalettes | | I (DSV) |
| `0x0803B9D0` / `0x0803AC40` | GenericSpriteDraw / GenericSpriteDraw2 | draw fn at `ent+4` | V |
| `0x0803DF70` | Sprite_Update | sprite list -> shadow OAM `0x03000C58` (IWRAM ARM routine `0x03004F70`) | V (`double-balore.md` 13.1) |
| `0x0803E594` | OAM DMA | `0x03000C58` -> `0x07000000` after VBlank | V |
| `0x0803E654` | AllocAffineSlot(kind) | mask `0x03001A0C` | V |
| `0x0803F17C` / `0x0803F2C8` | SpriteAnimate / EntitySetAnimation | | I |
| `0x0803F8A8` / `0x0803FD9C` / `0x0803FE0C` | LoadBGLayer / LoadBGTilesGfx / 2 | | I (DSV) |
| `0x080E2B04` | VRAM index -> tile offset map | 16 halfwords; F = player, E = player weapon, 0 = common sprite | V values (here); I meaning (DSV) |
| `0x080E1CD0` | soul-type OBJ palette indexes | 7 red, 6 blue, 8 yellow, 9 ability | V (here) |

**Sound**

| Address | Symbol | Notes | Status |
|---|---|---|---|
| `0x080D7910` | PlaySound(id) | id < 0x400 -> `0x080D73B8`; else bit 15 clear -> `0x080D744C`; else `0x080D9444(id&0x3FF)` | V head; I body (`DS/research/sdk/src/sound_play_rotate.c`) |
| `0x08013EEC` / `0x08013CF0` | PlaySong / PlaySong2 | | V/I |
| `0x08013960` | RoomChangeMusic / PlaySongForCurrentRoom | | V/I |
| `0x0827CD38` | MP2K song table | 8 B per entry; `+0` song header ptr | V (`fuse-logic.md` 19) |
| `0x0827DCB0` | silent song header | used by QoL mute | V (`qol-engine.md`) |
| `0x084F106C` | sector -> song list | | I (DSV) |

**Save**

| Address | Symbol | Notes | Status |
|---|---|---|---|
| `0x08012744` | LoadSave(slot*2) | | V |
| `0x080127F0` | SaveGeneric | | I |
| `0x08013620` | SaveData! | writes the three RAM blocks to SRAM | V (`jbx.md` 3) |
| `0x08012688`, `0x080135C0`, `0x080137FC`, `0x08012E30` | Prepare_SaveData, PrepareSaveData2, SaveCurrentGame, Copy_Save | | I (`SYM`) |
| `0x08013404` | new-game RAM clear (map A words + flags) | | V (`jbx.md` 3) |

**Menus, HUD, text**

| Address | Symbol | Notes | Status |
|---|---|---|---|
| `0x08041434` | GetStringByIndex | language `[0x020004D0]` picks EN/FR/DE sections of `0x08506B38` | V |
| `0x08040AB8` | DrawTextCharacterVariableWidth | | I |
| `0x08047520` / `0x08047B44` / `0x08047764` | Pause / Unpause / MenuNavigationUpdate | | I |
| `0x0804AFD4`, `0x08048EA4`, `0x0804B36C` | Equip / Soul menu selection, Use_item | | I |
| `0x0800DA50`, `0x0800DC70`, `0x08042E98` | HUD stat init / player display / draw HP | | I |
| `0x085254A0` | pause-subscreen layer list (8) | | I (DSV) |

**Items, souls**

| Address | Table | Record | Status |
|---|---|---|---|
| `0x08505B3C` | consumables | 32 x 16 B | V (Fuse and DSV agree) |
| `0x08505D3C` | weapons | 59 x 28 B (`+8` attack type, `+0x12..+0x17` gfx/anim, `+0x18` swing sound) | V |
| `0x085063B0` | armor/accessories | 45 x 20 B | V |
| `0x080E1598` | red souls | 0x38 x 16 B (`+0` code ptr, `+4` use anim, `+6` MP, `+8` max at once, `+0xA` dmg mult, `+0xC` effects, `+0xE` var A) | I (DSV; ROM map says `0x080E15A8`, see Open questions) |
| `0x080E192C` | blue souls | 0x19 x 12 B | I |
| `0x080E1B08` | yellow souls | 0x24 x 12 B | I |
| `0x080E1ED8` | Julius skills | 4 x 16 B (red-soul format); code ptrs `0x080347AD`, `0x08034B19`, `0x08034E5D`, `0x08034F49` | V (here) |
| `0x080E13BC` | skill gfx list | 0x22 x 12 B (gfx, pal, sprite) | I |
| `0x084F12C8` | projectile red-soul params | 0x18 B each (vx, vy, gravity, gfx idx, sfx, flags) | I |
| `0x084F10C0` / `0x084F117C` / `0x082098B8` | weapon gfx list (0x2F) / weapon sprites / weapon palettes | | I |
| `0x084F1238` | weapon swing animation index lists | | I |
| `0x0802D284` / `0x0802D244` | GetRedSoulPointer / GetLastUsedRedSoulPointer | returns a Julius skill in Julius mode | I (DSV) |
| `0x0804459C`, `0x08044980`, `0x080D7308`, `0x08044054` | SpawnSoul, SpawnSoulContainer, SpawnSoulForBoss, SpawnItem | | V/I |
| `0x080441F8` | PickupItem | | I |

**Key RAM (EWRAM unless stated)**

| Address | Meaning | Status |
|---|---|---|
| `0x02000000` | frame counter | V |
| `0x02000008` | RNG seed | V |
| `0x02000010` / `0x02000011` | game state (4 = in game) / substate | V/I |
| `0x02000014` / `0x02000016` / `0x02000018` | keys held / pressed / pressed-repeat | V |
| `0x0200001B` | input lock | V |
| `0x0200001C` / `0x0200001E` | "active" keys held / pressed (only while gameplay processes input) | I (Xanthus) |
| `0x02000064` / `0x02000065` | menu/transition state (1 in game, 3 room transition, 6 pause, 8 teleport, 9 shop) / substate | V |
| `0x02000088` | current room header ptr | V |
| `0x0200008C` | map x/y of room | V |
| `0x0200008E` | bitfield (0x40 = alternate entity slot range) | V |
| `0x02000090` | current music | I |
| `0x02000094`-`0x020000B3` | save "file header" block | V (`jbx.md` 3) |
| `0x0200009E` / `0x0200009F` | save sector / room | V |
| `0x020000A1` | GameMode: low nibble 1 = Soma, 0 = Julius; high nibble 1 = hard | V comment (`SYM`), 8 code reads (`rom-facts.hardModeReads`) |
| `0x020000AC` | game time | V |
| `0x020000B4`-`0x02000333` | explored-map A/B bit words (40 rows) | V |
| `0x02000334`-`0x0200033B` | camera / player spawn position from save | V |
| `0x0200033C`-`0x0200035F` | event flags (Fuse code uses `0x02000340`; boss deaths set bits in `0x02000348`) | V/I |
| `0x02000360`-`0x02000377` | pickup flags | V |
| `0x02000378` | warp rooms unlocked | I |
| `0x0200037E` | boss death flags (u16) | V |
| `0x020003D4` / `0x020003DC` / `0x020003E0` | room uid bitfield / room entity list ptr / 4 room OBJ palette ptrs | V |
| `0x020003F8`-`0x02000403` | teleport destination | V |
| `0x0200041C` | current event entity | I |
| `0x0200042C` | GlobalFlags (2 boss fight, 0x200/0x1 event, 0x1000 Grand Cross, 0x80 freeze) | V |
| `0x020004BE` | time-stop frames (Chronomage soul) | I |
| `0x020004D0` | language | V |
| `0x020004E4`-`0x02007863` | entity memory | V |
| `0x0200A078`-`0x0200A0E7` | BG layer list (4 x 0x1C); camera `0x0200A098`/`0x0200A09C` (16.16), `0x0200A09A`/`0x0200A09E` pixels | V |
| `0x0200A0A8` / `0x0200A0AA` | current room width / height | I (`SYM`) |
| `0x0200A100` | decompressed tileset | I |
| `0x0200FEC4` | loaded-graphics list | V |
| `0x02010170` | sprite-info list (`ent+0x64` indexes it) | I |
| `0x020121DC` | OBJ palette buffer | I |
| `0x02012FF0` (+`0x02013070` count) | OBJ VRAM slot table | V |
| `0x02013110` / `0x02013168` | player entity ptr / "where enemies look for the player" | V |
| `0x0201311C` | current weapon entity | V |
| `0x02013124` / `0x02013144` / `0x02013164` | red / blue / yellow soul entity ptrs | I |
| `0x020131B8` | player ability-block bits | I (DSV) |
| `0x020131D6` | player just damaged (1, 2 = big KB) | I |
| `0x020131EE`-`0x02013208` | calculated stats | I |
| `0x02013220` | current boss entity | V (`bosses.md` 2.1) |
| `0x0201325C`-`0x020133EB` | **player save block** (equip, level, HP/MP, stats, XP, gold, inventory, souls, button config) | V |
| `0x02013260` | passive-effect bits (soul effects) | I |
| `0x02013266` | JuliusMode (0 Soma, 1 Julius) | V (32 refs, here) |
| `0x02013398`-`0x0201339F` | button config (attack, jump, ability, guardian) | V |
| `0x020254CC` | song override | I |
| `0x0203E000`-`0x0203E0BF` | Xanthus XanHooks state (third-party convention) | I |
| `0x0203F000`-`0x0203F7FF` | diamondsoul RAM (zeroed before title, never written by the game) | V (emulator, `KB` 13) |
| IWRAM `0x03000058` | sprite list (256 x 12 B) | V |
| IWRAM `0x03000C58` | shadow OAM | V |
| IWRAM `0x03001A0C` | affine-matrix use mask | V |
| IWRAM `0x030020DA`, `0x030020E0` | sound driver state touched by PlaySound | I (SDK source) |
| IWRAM stacks `0x03007F00`/`0x03007FA0` | | I (`free-space.json`) |

---

## 2. Player implementation knowledge (most important)

### 2.1 What is known about Soma

**Entity and RAM.** The player is entity slot 0 at `0x020004E4`. That address is stored in `0x02013110` and `0x02013168`
(VERIFIED here: `Init_Player_Entity` stores the new entity at both). Fields beyond the generic entity layout come from
`KB` 2.2 and `XAN/other docs/AoS ROM and RAM Notes.txt` lines 34-68:

* `+0x0A` state, `+0x0B` substate.
* `+0x10..+0x13` four state-flag bytes:
  * byte 0: 0x02 single jump, 0x04 double jump, 0x08 after dive-kick bounce, 0x10 Hippogryph, 0x20 attack, 0x40 mid-air attack, 0x80 damaged;
  * byte 1: 0x01 red soul, 0x02 panther, 0x04 crouch, 0x10 falling, 0x20/0x40 on right/left stairs;
  * byte 2: 0x01 heavy landing, 0x04 wall contact, 0x10 on ground;
  * byte 3: 0x01 underwater, 0x08 on ground, 0x10 back-dash, 0x20 hit ceiling.
* `+0x14` coyote-jump timer. Ghidra comment at `0x080192B2`.
* `+0x1E` invulnerability timer (`0x02000502`).
* `+0x34` flashing timer (`0x02000518`).
* `+0x42`/`+0x46` screen pixels.
* `+0x48`/`+0x4C` velocity and `+0x54` gravity (16.16).
* `+0x5B` animation type: 0 normal, **1 Julius, 3 Soma**, 2 multi-page bosses (`DSV/docs/formats/AoS Entity Memory Format.txt`).

Status: INFERRED except state/position/velocity, which diamondsoul relies on in emulator-verified mods.

**State machine.** The tables below were measured here. `SomaUpdate` `0x0801B0D8` loads its switch-table pointer from
the literal `0x0801BA4C` and the table at `0x0801BA50` has 18 entries.

| State | Case target | Name (Ghidra label or other source) |
|---|---|---|
| 0 | `0x0801BA98` | SomaState0 (normal: walk, back-dash, start attacks; Ghidra comments `0x0801BA9A` "Soma's Default speed", `0x0801BBFC`/`0x0801BC1E` back-dash speed, `0x0801C306` slide code) |
| 1 | `0x0801C410` | SomaStateAttack (confirmed "attacking state 1" in `aos_r_L_cancel.asm`) |
| 2 | `0x0801C6D8` | SomaStateSoul (red soul use) |
| 3 | `0x0801C7BC` | SomaStateSlide ("player state is 3 if sliding", `aos_r_slippery_mode.asm`) |
| 4 | `0x0801C994` | SomaStateHardLanding |
| 5 | `0x0801CBB4` | SomaStateHippogryph |
| 6 | `0x0801CBC6` | unnamed |
| 7 | `0x0801CBD4` | SomaState7_Divekick |
| 8 | `0x0801CC58` | unnamed |
| 9 | `0x0801CC60` | SomaState9_RushSoul (substate 3 = rush active, `[+0xA] == 0x0309`) |
| 0xA-0xE | `0x0801CC68`, `0x0801CCC0`, `0x0801CBE2`, `0x0801CC40`, `0x0801CC48` | unnamed |
| 0xF | `0x0801CC50` | SomaState0F_Stone |
| 0x10, 0x11 | `0x0801CC88`, `0x0801CCA8` | unnamed (0x11 = teleporting per `KB` 2.2) |

Both literal pools also reference RAM offsets `0x1320C` and `0x13210`, i.e. `0x0201320C`/`0x02013210`, which have no
known meaning. The big `SOMA_MOVEMENT_UPDATE?` `0x08014A04` (6,988 bytes) carries Ghidra comments for Undine, Skula,
hard landing, the head bonk and jumping out of water (`SYM` comments `0x08014AD4`-`0x08018CD2`). How it is split from the
state cases has not been traced.

**Physics constants.** These are code literals and immediates, not a data table. Names come from Ghidra and Xanthus;
values were measured here.

| Item | Location | Value |
|---|---|---|
| Walk speed | `mov r2,#0xC0; lsl r2,#9` at `0x0801BA98` and `mov r0,#0xC0; lsl #9` at `0x0801B0E6` | 0x18000 (1.5 px/frame). Xanthus: "JuliusSpeed: 0x20000" (`XAN/asm source/gameplay patches/aos_r_soma_speed.asm` lines 10-27) |
| Jump initial Y velocity | literal `SomaJumpSpeed` `0x080192FC` | `0xFFFB0C00` (-0x4F400) |
| Slide speed / accel | `0x0801C3FC` / `0x0801C400` | `0xFFFCE000` / `0xFFFFE800` |
| Dive-kick X | `0x08017ED0` | `0xFFFFC000` |
| Knock-back X (left) / Y | `0x0801B8B8` / `0x0801BA34` | `0xFFFE8000` / `0xFFFE0000`; right KB = `mov #0xC0; lsl #9` at `0x0801B9A4` (`aos_r_high_knockback.asm`) |
| Hard-landing threshold | `lsl r0,r0,#0xB` at `0x08016748` | (`aos_r_soma_never_heavy_land.asm`) |
| Double jump gate (Malphas) | `0x08019312` | `aos_r_always_doublejump.asm` |
| Slide gate (Skeleton Blaze) | `0x0801C2D4` | `aos_r_always_slide.asm` |
| Back-dash re-trigger flag bytes | `0x0801BC0F`, `0x0801C68F`, `0x0801C68C` | `aos_r_alucard_backdash.asm` |
| Iron Golem no-knock-back branch | `0x0801B546` | `aos_r_soma_always_iron_golem.asm` |
| Heavy-weapon land cancel | `0x08023450` (in `PlayerLanding` `0x08023424`) | `aos_r_heavy_weapons.asm` |
| Dive-kick hitboxes | `0x080E1314` / `0x080E1318` | packed hitbox words |
| Attack-type damage multipliers | `0x080E1320` u16 x N | [0,0,8,16,15,...]: jump-kick 8 (= STR x 0.5), weapon 16, slide/uppercut 15 (measured here; DSV ROM map says 0x10 = 1.0) |

**Weapons.** `UseWeapon` `0x080197B4` creates the weapon entity in slots 0x02-0x10. Its pointer goes to `0x0201311C`.
The weapon update functions are `Weapon_update?` `0x080221CC` (DSV: WeaponOneHandedUse), `0x080224BC`
(WeaponTwoHandedUse), `GunWeaponUpdate` `0x08022A54` and `ValmanwayWeaponUpdate` `0x08022DEC`.
`GetCurrentWeaponAttackAnimation` `0x080233BC(stance)` reads `0x084F1238`. Each weapon record supplies attack type,
gfx/sprite/animation/palette indices, Soma's swing animation, i-frames and swing sound (`DSV/docs/formats/AoS Item Formats.txt`).
The record format is VERIFIED; the code path is INFERRED.

**Souls.**
* `UseSoul` `0x08019478` runs a red soul, through its record's code pointer in table `0x080E1598`.
* Projectile souls share `ProjectileSoulCreate?` `0x08025784` and `0x08028EC0`, parameterised by `0x084F12C8`.
* Blue souls toggle through `ToggleBlueSoulRelated` `0x0802DF2C`. Yellow souls are applied by `UnequipSoul`
  `0x08031FC4` (re-run by `EquipInitialItems`). Ability souls are a bitfield at `0x02013396` (`CheckAbilitySoulEquipped` `0x08032AB8`).
* Ownership is stored in nibbles at `0x0201331C`-`0x02013394`.
* Passive effects are bits in `0x02013260` (DSV RAM map lists every bit).
* Guardian damage = (INT/2) * (mult/8) + mult, with `mult` at `0x020131C2`.
* DSVEdit lists the entry point of every soul in `DSV/docs/asm/AoS Functions.txt` lines 760-905.

**Hitboxes.** The player's attack and hurt boxes come from per-frame sprite data. Animation keyframe type 3 carries a
hitbox word (r1 to `SetHitbox` `0x08042884`) and a hurtbox word (r1 to `SetHurtbox` `0x080428F0`)
(`DSV/docs/formats/GBA Sprite Format.txt`). Each hitbox is 4 bytes: x, y, w, h (signed bytes). INFERRED for the player:
nobody traced which hitbox path Soma's entity uses.

**Stats.**
* Base stats: `Init_Player_Stats` `0x08033DA4`. Immediates at `0x08033DB8` (HP/2 = 160), `0x08033DC2`, `0x08033DC6`,
  `0x08033DCA`, `0x08033DCE` read 10/12/11/9 (measured here; DSV ROM map). The QoL rewrites this to change starting stats.
* Level-up tables: `0x080E1DCC`/`0x080E1DE0`/`0x080E1DF4`/`0x080E1E08`; +12 HP per level at `0x08033CEA`.
* Player struct `0x0201325C`, fields in `KB` 2.2.

**Graphics.** Soma has a dummy sprite at `0x080E11C4` and palette `0x082097D4` (hard-coded at `0x0801462E`). His
graphics are **37 graphics pages** starting at `0x081604A8` with stride `0x2004` (`DSV/constants/aos_constants.rb`
line 600, `no_sprite: true`). The QoL "play as Shanoa" option overwrites these pages in place:
* 34 x 8 KiB blobs at `0x081604A8` step `0x2004`;
* 46 x 2 KiB blobs at `0x081AA53C` step `0x804`;
* the palette at `0x082097D8`;
* 32 voice song-table entries (Soma's voice ids 400-430);
* 12 BL hooks.

Each blob starts with the header `00 04 10 10`, i.e. uncompressed (`DS/docs/re/qol-engine.md` lines 178, 209-234, 363-375).
So **reskinning the player in place is proven practice** (VERIFIED as a QoL feature, third party). How Soma's animation
picks and uploads a page each frame, through animation type 3 and VRAM index F, is **not traced**.

### 2.2 Julius mode: how the game selects and runs another character

Known (VERIFIED unless noted):

* Two mode bytes. `GameMode` `0x020000A1` (low nibble 1 = Soma, 0 = Julius; Ghidra plate comment) and `JuliusMode`
  `0x02013266` (0 Soma, 1 Julius) (DSV RAM map; `XAN` notes). `0x02013266` lies inside the saved player block
  `0x0201325C`-`0x020133EB`, so it is saved per file. INFERRED from the block bounds in `jbx.md` 3.
* **Spawn dispatch.** Disassembled here at `0x080148C2`-`0x08014904`:

  ```
  bl   0x080235C8                  ; FUN_080235C8 (also reads JuliusMode)
  bl   0x0802DFF0                  ; Clear_Blue_Soul_Entities
  r0 = [0x084F0B14] + 0x13266 ; ldrb r0,[r0] ; lsl #2 ; add 0x084F10B4 ; ldr r2,[r0]   ; update[JuliusMode]
  r0 = 0 ; r1 = 0 ; bl 0x08000DA0  -> r7 = entity                                      ; GetEntitySlot(0,0,update)
  r1 = [0x084F10AC + 4*JuliusMode] ; r0 = r7 ; bl 0x080DA7A4                          ; create(entity) via CallFuncInR1
  str r7 -> 0x02013110, 0x02013168
  ... bl 0x08021E50 (Reset_Player_Statuses), bl 0x08021F18, bl 0x080430B0 (CreatePlayerHPDisplay)
  ```

  Both tables hold exactly two words: `0x084F10AC` = {`0x08014629`, `0x08014721`} and `0x084F10B4` = {`0x0801B0D9`,
  `0x0801FEF9`}. Right after them, `0x084F10BC` starts other data (weapon gfx list at `0x084F10C0`).
* **Julius's update** `0x0801FEF8` has its own 18-case switch at `0x08020490`. Its case targets lie in
  `0x080204D8`-`0x08020F64`. The literal pool has the same `0x1320C`/`0x13210` offsets as Soma's (measured here).
  The Julius code region is about `0x0801FEF8`-`0x08021248`, roughly 4.9 KB, against Soma's update plus the 7 KB movement
  function. This is INFERRED from function ranges in `SYM`.
* **Julius's skills** are 4 records in the red-soul format at `0x080E1ED8`. `GetRedSoulPointer` `0x0802D284` returns
  them in Julius mode (DSV). The cross update is `Julius_Cross_Update` `0x080347AC`.
* **Julius stats.** `Init_Player_Stats` gives 0x320/0x1F4/15/12/10/20 (DSV); `JuliusStats` is at `0x08033E6C`.
* **Julius's player sprite** is `0x08252748`, palette `0x0820C028`, 4 gfx files `0x081F42A4`-`0x081F72B0` step
  `0x1004` (`aos_constants.rb` line 602). The boss Julius uses gfx wrapper `0x08119520` and palette `0x0820C028`
  (`bosses.md` 2.4). The same palette appears in both.
* **Branch sites.** The JuliusMode offset `0x13266` appears as a literal-pool word 32 times in the code region (measured here):
  * NameEntryUpdate `0x080083C8`
  * FUN_08008750
  * GameState_InGame_Update (3)
  * Load_Entity (3: hard-mode/Julius pickups)
  * SaveGeneric, PrepareSaveData2
  * RoomChangeMusic
  * FUN_08013C5C
  * Init_Player_Entity
  * FUN_0801D028
  * DamagePlayer
  * FUN_080235C8
  * GetLastUsedRedSoulPointer, GetCharacterAbilityPointer, FUN_0802D2BC
  * Clear_Blue_Soul_Entities
  * CommonBreakableUpdate (2: hearts instead of other drops in Julius mode, per `aos_r_meat_strip_chance.asm` line 14)
  * FUN_08053968
  * CreateCutsceneEvent
  * FUN_080A0640
  * GrahamCreate (Julius mode goes straight to the fight, `bosses.md` 7)
  * FUN_080D2BDC (3: Graham's defeat sequence)
  * Create_BossOrb (2: boss rush or Julius-mode handling, `room-modifiers.md` line 394)
  * FUN_080D7308 (SpawnSoulForBoss)

  Sites that compute the address differently would be missed. This count is a lower bound.
* **Unknowns.** How the game sets JuliusMode at file creation (the reference in `NameEntryUpdate` suggests the name
  entry: INFERRED). How the HUD, pause menu and soul menus switch for Julius. Whether Julius's update shares
  Soma's movement helpers. Which other systems assume slot 0 is Soma (for example `0x02013168` being swapped to a decoy
  by Killer Doll and set to 0 by Nemesis, per the `XAN` notes).

**Assessment for "Samus as a third character" (INFERRED).** The cleanest seam is to relocate the two 2-entry tables to
3-entry tables and add create/update functions for Samus. A new mode value 2 then needs every one of the 32+ JuliusMode
sites checked, because most probably test `== 0` / `!= 0` and would treat Samus as Julius. Alternatively, Samus can
replace Julius's slot and the game can run in "Julius mode" with Samus's code. That reuses Julius-mode behaviours
(no souls, hearts drops, Julius HUD), which may fit Samus better than Soma's soul HUD does. Not tested by anyone.

### 2.3 Soma in a foreign engine (goal 2): what diamondsoul offers

Nothing in diamondsoul ports Soma out of AoS. What it gives for goal 2:
* the complete list of RAM, tables and functions Soma's code depends on (sections 1.2 and 3);
* the inputs he reads (`0x02000014`/`0x0200001C` keys, button config `0x02013398`);
* his collision queries (`GetCollisionData` and friends, per-tile collision format);
* his damage paths (`DamagePlayer`, `GetPlayerDamage`, `CalcDamageToEnemy`, `DamageEnemy`).

These define the interface layer an AoS-code-in-Fusion design would have to emulate. Equally, the AoS entity and
collision formats show what a re-implemented Soma would need from Fusion's engine.

---

## 3. Entity system, collision, rooms and doors, camera, flags, save, free space, graphics, sound

### 3.1 Entity system (VERIFIED, `KB` 2-3, `bosses.md` 2)

* Memory `0x020004E4`-`0x02007863`, 0xE0 slots x 0x84 bytes. Slot ranges:
  * 0 player;
  * 0x02-0x10 weapon, red/blue souls, Julius skills;
  * 0x11 yellow soul or Julius sub-weapon icon;
  * 0x12 menu;
  * 0x16-0x19 restricted, which survive room changes (HP display);
  * 0x1B-0x48 room entities (46);
  * 0x49-0xCF particles and projectiles (135);
  * 0xD0-0xDF alternate room range.
* Field table `KB` 2.1. Key fields:
  * `+0` update fn (0 = free), `+4` draw fn;
  * `+0x0A/0x0B` state/substate;
  * `+0x2D` white-flash counter;
  * `+0x30/0x32` var A/B;
  * `+0x34` HP (s16), `+0x36` enemy id, `+0x37` room uid, `+0x3C/0x3D` ATK/DEF;
  * `+0x40/0x44` **screen-relative** X/Y (16.16; room px << 16 minus camera);
  * `+0x48/0x4C` velocity, `+0x50/0x54` acceleration/gravity;
  * `+0x58` draw flags (0x20 hide, 0x40 h-flip, 0x80 v-flip), `+0x59` flags (`|=2` spawn, `&8` delete after update);
  * `+0x5A` mosaic/semi-transparent/OBJ palette bits 0x78, `+0x5B` animation type, `+0x5C` z;
  * `+0x64` sprite-info index, `+0x6D/0x6E` animation/keyframe, `+0x70` i-frames index;
  * `+0x7C` on-hurt-player, `+0x80` on-damaged callbacks.
* The first call of `[ent+0]` acts as "create" (state 0). Room enemies get `table.create` called right away by `Load_Entity`.
* Spawning at run time works (diamondsoul does it for swarms and double bosses) only if graphics and palette fit.
  Patterns are in `KB` 3 and `bosses.md` 2.2.

### 3.2 Collision map and tile types

* Room layer list (room `+0x08`): up to 4 x 0x10 entries. **The first layer is the collision layer.**
* Layer metadata: screens wide/tall, visual tileset ptr, **collision tileset ptr**, tile data ptr.
* Layer tile data: u16 per block (bit 15 v-flip, 14 h-flip, 13-0 tile index). A screen is 16x12 blocks.
* Collision tileset entries are 4 bytes; byte 0 holds the collision bits:
  * bit 0: jump-through platform;
  * bit 1: solid modifier or slope floor/ceiling;
  * bit 2: damage (shapes 0-1), conveyor left/right (shapes 2/3) or slope direction;
  * bit 3: water;
  * bits 4-7: shape (full, half top/bottom, 1-, 2- and 4-part slopes).
* Sources: `DSV/docs/formats/Room Formats.txt`, `DSV/docs/formats/Tileset Formats.txt`. INFERRED (DSVEdit), but DSVEdit
  edits rooms with it successfully.
* `GetCollisionData` `0x08001FE8` returns 0 none, 1 drop-through, 3 solid (`XAN` notes). The vanilla tile scan
  `FUN_08001A00` and `0x08001AA4` sit in the tile-collision lookup (`jbx.md` 5, `EMULATOR-TESTS.md` 9d).
* `gba_constants.rb` gives GBA tiles as 32x32 px with 8x8 tiles per 256x256 "screen" for DSVEdit's renderer.
  diamondsoul measured room cells as 256x256 (`KB` 13). The two descriptions (16x12 blocks of 16 px per screen versus
  256x256 cells) are not reconciled here. See Open questions.

### 3.3 Rooms and doors (VERIFIED, `KB` 5, `jbx.md` 2, `fuse-logic.md` 19)

* **Room header**, 0x20+ bytes (DSVEdit calls it "room metadata"; Fuse reads 36 bytes):
  * `+0x08` layer list, `+0x0C` tileset, `+0x10` palette/graphics list (0-terminated, 8 B entries per Fuse);
  * `+0x14` entity list, `+0x18` door list, `+0x1C` u16 door count;
  * `+0x22` u16 map position (x bits 0-6, y bits 7-13);
  * `+2` is 0xFFFF everywhere: no alternate room states.
* **Entity record**, 12 B, terminated by x = 0x7FFF:
  * `+0` x, `+2` y (room px);
  * `+4` uid (unique per room, < 64);
  * `+5` type (1 enemy, 2 special object, 3 candle, 4 pickup, 5 hard-mode pickup, 6 all-souls pickup);
  * `+6` subtype;
  * `+7` byte7: low nibble != 0 loads at room entry regardless of camera;
  * `+8` var A, `+0xA` var B.
* **Door record**, 16 B:
  * `+0` dest room ptr;
  * `+4/+5` trigger screen x/y (s8; -1 = left edge);
  * `+6..+0xD` destination offsets. `+0x0A/+0x0C` is the destination camera (`KB` 13).
  * A door is entered when the player leaves the room bounds or touches a special collision tile (`CheckShouldEnterDoor` `0x08011A44`, DSV).
* **Room list.** 12 sectors with 45/17/22/29/22/15/35/56/23/26/12/41 rooms. One flat 343-pointer array at
  `0x0850E9AC`. The Underground Cemetery (13 rooms in sector 7) is a 13th named area.
* **Room-load pipeline.** `LoadRoom` `0x0800F9EC` (stores `0x02000088` at `0x0800FB90`) calls `LoadRoomEntities`. The
  loaders are `Change_Room` (teleport, warp, game entry) and `FUN_08010350` (doors, menu state 3). Exits run
  `ClearRoomEntities` `0x0800FBD8` and room cleanup `FUN_0806C354`. Full table: `jbx.md` 1.
* **Teleport.** Write room `0x020003F8`, camera x/y `0x020003FC/FE`, player screen x/y `0x02000400/02`, then
  MenuState `0x02000064` = 8 with substate 0. Function form `TeleportPlayer` `0x08011F44` (`KB` 5, 13).
* **New game.**
  * Start sector/room/x/y bytes at `0x084F0D8C`/`0x084F0D8D`/`0x084F0D92`/`0x084F0D94` (VERIFIED values 0, 0, 0x78, 0x8D).
  * `Init_Player` also writes camera (0x110, 0x230) and player (0xD0, 0x6F) save positions.
* **Hard-coded rooms.** 13 (`HARDCODED_ROOM_IDS`, `aos_constants.rb` line 50), for example the bad end `0x085236A4`.

### 3.4 Camera

* BG layer list at `0x0200A078`, 4 x 0x1C bytes. Camera at `0x0200A098`/`0x0200A09C` (subpixel, 16.16) with velocity at
  `0x0200A0A0`/`0x0200A0A4`.
* Entities store screen-relative positions, so a camera move must be applied to every entity. `Entity_Follow_Camera`
  `0x08000F60` (INFERRED name) probably does this.
* The lowest camera y in a room is height*256-208. The Chaos 11:22 room fixes the camera at (0,48) (`KB` 13).
* Layer scroll modes 0x00-0x24 go through `0x0800ED5C`/`0x0800EE54` (DSV).
* **Not traced:** the player-follow camera code, its dead-zone and the room-edge clamp.

### 3.5 Event flags and global flags

* Event flags `0x0200033C`-`0x0200035F` (DSV says start `0x0200033C`; Fuse's generated code uses `0x02000340`).
  `CheckEventFlag` `0x08012078` reads them. Boss deaths set bits in `0x02000348`: Headhunter 0x40000, Julius 0x02000000
  (`bosses.md` 2.5).
* Boss flags at `0x0200037E`: per-boss bits in `KB` 6.1; pre-Graham mask 0x9C72.
* GlobalFlags `0x0200042C`: 2 = boss fight (no suspend), 0x200/0x1 = event running, 0x1000 = Grand Cross,
  0x80 = freeze (boss intros), 0x10 = skip death fade (INFERRED), 0x4000 = good ending (DSV).
* The event objects are special object 0x20, with event create/update tables `0x08526658`/`0x085266D8` indexed by var A.

### 3.6 Save data and SRAM (VERIFIED, `jbx.md` 3)

* SRAM is 32 KiB with no checksum. Magic `CASTLEVANIA2-010` at `0x0E000000`.
* Slot k (0..5) at `0x0E000010 + 0x47C*k`. Each file has a main slot and a sleep/suspend slot.
* Each slot holds three RAM blocks:
  * player block `0x0201325C`-`0x020133EB`;
  * file header `0x02000094`-`0x020000B3`;
  * map bits and flags `0x020000B4`-`0x0200037F`.
* Load: `LoadSave` `0x08012744` copies the whole slot. Save: `SaveData!` `0x08013620` writes the three blocks.
* RAM equalled SRAM byte for byte after a statue save in the emulator.
* diamondsoul stores 43 bytes of its own state (JB-X kill bits) in unused "visited" map bits of empty map cells:
  `0x020001F7 + 8*j` (j 0..38) plus `0x02000315`, `0x02000316`, `0x0200031D`, `0x0200031E`. These survive save/load
  and new game zeroes them. That is a precedent for **persisting new state without touching SRAM layout**.
* The QoL also repurposes `0x020000B0` (boss-rush timer) and `0x0200032D`-`0x02000333` (`free-space.json` ram.qol).

### 3.7 Free space

ROM (VERIFIED, `DS/docs/re/diamond/free-space.json`):

* The last non-zero byte is `0x08651163` (measured here; `rom-facts` says `0x0865115A`). Zero padding runs from
  `0x08651164` to `0x08800000`, 1,765,020 bytes. ROM size is 8 MiB.
* Claimed by the AoS ecosystem:
  * Fuse: `0x08651200`-`0x087ABFFF` (fixed slots plus a `RomAllocator(0x0870F000, 0x9D000)`);
  * QoL: data `0x087AC000`-`0x087AD9EB` and code `0x08113DF0`-`0x08114B1E`, the latter in German bestiary text;
  * diamondsoul: `0x087B0000`-`0x087CFFFF`;
  * Xanthus XanHooks: `0x087D0000`-`0x087D3FFF`;
  * Reprise: `0x087E0000`-`0x087FFFFF`.
* A new project that does not stack Fuse or QoL has the whole tail. Small zero runs inside the code area:
  `0x080E2072` (506 B), `0x080E327F` (371 B), `0x080E34CC`, ... (`rom-facts.json freeSpace.runs`).
* BL-reachable trampoline pool `0x08107000`-`0x081075BF`, in the end of the French string block. This is safe only
  while the language word `0x020004D0` is never 2. INFERRED: the USA build has no language menu.
* **ROM size note.** DSVEdit caps AoS at 8 MiB (`MAX_ALLOWABLE_ROM_SIZE = 0x800000`, `gba_constants.rb`). Fuse's
  relinker emits 8, 16 or 32 MiB images (`fuse-patches.md` 6.5 step 5). An image above 8 MiB is therefore known to run
  for relinked ROMs. INFERRED: the relinker docs say "Relinked ROMs can exceed 8 MiB; the randomizer copies them as is".
  No emulator test above 8 MiB is recorded.

RAM:

* EWRAM `0x0203F000`-`0x0203F7FF` (2 KiB) is used by diamondsoul. VERIFIED in the emulator as zeroed before the title
  and never written by the game (`KB` 13).
* The code literal scan found no reference into `0x02030000`-`0x0203FFFF` (`free-space.json` ram.codeLiteralScan). That
  suggests 64 KiB of EWRAM are unused by vanilla, minus Xanthus's `0x0203E000` convention. INFERRED (static scan only).
* IWRAM: "do not use". It holds the OAM buffers, IWRAM code (`0x03004F70`, `0x03004970`), the sound driver and the stacks.

### 3.8 Graphics loading (how sprite graphics and palettes get into VRAM)

VERIFIED in `bosses.md` 2.3 and `double-balore.md` 13.1. DSVEdit formats are INFERRED.

* **OBJ VRAM** is 16 slots of 0x800 bytes at `0x06010000`. Slot table `0x02012FF0 + 8*slot`, count `0x02013070`.
  * Allocation goes through `LoadOBJTilesGfx` `0x0803B800(gfx, flags)`. Header byte 0 selects the type: 0 raw,
    1 LZ77, 2/3 multi-page. Byte 3 gives the size (4 = 1 slot).
  * Runs of 4 slots must be aligned to 0/4/8/12. Slot 15 is always in use.
  * Enemies fill from the bottom, player attacks from the top.
  * The VRAM index map `0x080E2B04` reserves index F for the player and E for the player's weapon (DSV ROM map).
* **OBJ palettes.**
  * Room entities share 4 slots, 0xA-0xD (`0x020003E0`). They are freed only on room change.
  * Souls use 6/7/8/9 (`0x080E1CD0`). Particles use 6/7.
  * The OBJ palette buffer is at `0x020121DC`. Fades: `Palette_Copy_Fade?` `0x0803BBA4`, `ForegroundPaletteFade`
    `0x0803CDF0`, `BackgroundPaletteFade` `0x0803D18C`.
* **Sprites.**
  * A sprite header holds frame count, animation count, frame list, first animation and animation pointer list.
  * A frame is 16 B: hitbox count, part count, hitbox ptr, part ptr. A part is 12 B: x, y, gfx x/y on page, w, h,
    shape/size, page index, flip, palette flag.
  * Animations use 4 keyframe formats; type 3 carries hitbox and hurtbox words.
  * Source: `DSV/docs/formats/GBA Sprite Format.txt`.
* **Per-frame pipeline.** Each entity's draw fn builds a sprite list in IWRAM `0x03000058` (256 x 12 B, chained by z).
  `Sprite_Update` `0x0803DF70` converts it to the shadow OAM `0x03000C58` in z order. After VBlank the game DMAs it to
  OAM. Soma's z is 0x0E (Room Formats: "0E is what the player renders at").
* **Affine matrices.** 32, mask `0x03001A0C`, allocator `0x0803E654(kind)`.
* **Not traced:** Soma's per-animation graphics streaming (37 raw 8 KiB pages; animation type 3) and the HUD graphics
  (`0x0827B208`, palette `0x0820C428`).

### 3.9 Sound engine calls

* `PlaySound` `0x080D7910(id)` is the single entry point for SFX and songs. Songs come from the MP2K song table at
  `0x0827CD38`, 8 B per entry.
* fusecv's SDK sample reimplements the dispatch (`DS/research/sdk/src/sound_play_rotate.c` lines 84-121):
  * id < 0x400 calls `0x080D73B8`;
  * otherwise bit 15 clear calls `0x080D744C`;
  * otherwise it calls `0x080D9444(id & 0x3FF)` and clears an IWRAM channel table at `0x030020E0`.

  INFERRED (third-party source; diamondsoul did not verify).
* Song ids in use: 0x02 area, 0x10 Death, 0x25 after the Julius kill (`PlaySong2`). SFX ids: 0x1E1, 0x105 (Death's scythe loop), 0x66 (Balore beam).
* Soma's voice clips are song-table entries 400-430 (`qol-engine.md` line 178).
* The driver is MP2K ("Sappy"), per Fuse's `gbautils.mp2k` reader (`fuse-logic.md` 16). Metroid Fusion also uses MP2K,
  so the two may share a driver (INFERRED, not checked).

---

## 4. Third-party resources vendored in diamondsoul

| Resource | Path | Version | Contributes | Licence |
|---|---|---|---|---|
| DSVEdit | `DS/research/DSVEdit-master` | 1.12.0 (`version.rb`) | AoS RAM/ROM maps, function list, data formats, enemy/object lists, `aos_constants.rb`, Ruby library (`dsvlib`: GBA LZ77, sprite, room, tileset, map, free-space manager), 4 AoS armips patches (`asm/aos_room_test.asm`, `aos_starting_stats.asm`, `aos_stronger_levelup.asm`, `aos_enable_cutscene_skip.asm`). The Lua scripts are DS-only. **No AoS player format** (`aos_constants.rb` has no `PLAYER_*`; HoD has `PLAYER_LIST_POINTER 0x080E1FFC`) | **MIT**, (c) 2016-2017 LagoLunatic (`LICENSE.txt`) |
| aos_patches (Xanthus) | `DS/research/aos_patches-main` (113 MB) | git snapshot, undated; Ghidra export timestamp 2025-08-15 | Ghidra XML export (plus a `.rar` copy), ROM/RAM notes, ~33 armips patches (gameplay modes, balance, XanHooks per-frame dispatcher), screenshots | **No licence file** (only `README.md`). diamondsoul treats it as "reading and learning is fine; shipping substantially his code needs credit/permission" (`KB` 11; `vendor/PERMISSIONS.json` component `diamond-xanthus-room-effects`). `DevAnj-LCKFix-license-readme.txt` permits reuse of DevAnj's LCK/INT/MP patches with credit |
| Fuse randomizer bundles | `DS/research/fuse`, `fuse-20260531`, split modules `fuse-modules/m00-m29.js`, prettified `pretty/fuse.js` | page 20260913 (beta) and 20260531 | Randomizer logic, ROM patch knowledge (documented in `docs/re/fuse-*.md`) | No licence stated; diamondsoul records permissions in `vendor/PERMISSIONS.json`. `research/**` is marked `neverPublish` |
| Fuse data | `DS/research/fuse-data` | same | logic DSL (`logic-defs-a/b.txt`), area graphs `m04-m16.graphml`, built-in ELF objects `m17-m23.o`, **relink address lists `addrlist-a.txt` (22,896 BL sites) and `addrlist-b.txt` (36,384 ROM-pointer sites)**, changelog, FAQ, credits | as above |
| Fuse re-link SDK | `DS/research/sdk` | samples versioned 20250815 | readme on C-to-AoS relinking (Arm GCC 14.2, `-mcpu=arm7tdmi -mthumb -O1 --data-sections`), `#ident` commands (code append/insert/replace/delete, hook, list create/add, shared), 6 sample C mods + `.o` + `.tar` | No licence stated (fusecv) |
| CopperSoul QoL | `DS/research/qol` (page), `pretty/qol.js`; extracted templates in `DS/vendor/qol` | last update 2025-09-01 | QoL patch, including the Shanoa player-reskin precedent | No licence; permission recorded per `vendor/PERMISSIONS.json` |
| Community posts | `DS/research/kemono` | Discord dumps (ironsoul channel, coppersoul gdoc, rules) | fusecv's explanations (e.g. OBJ VRAM slot rules, `ironsoul_channel.txt` L4210-4222) | Community content; not redistributable |
| armips | `DS/.tools/armips/v0.11.0/linux-x64/armips` | v0.11.0, commit `156f78f6` | Assembler for all diamondsoul and Xanthus sources | MIT |
| mGBA + aos-runner | `DS/.tools/mgba/0.10.5/linux-x64/{bin/aos-runner-1.1.0, sdk}`, source `DS/tools/emu/aos-runner.c` | mGBA 0.10.5 (commit `26b7884b`), runner 1.1.0 | Headless scripted emulator with RAM read/write, savestates, watchdog (illegal opcode, hang, frozen frame counter, canary) | mGBA MPL-2.0; aos-runner is diamondsoul's own code |
| Node | `DS/.tools/node/bin/node` | v22.23.3 (Linux x86-64) | Runs diamondsoul's tools (not on PATH) | MIT (Node) |
| Palettes, Kaizo Graham | `DS/vendor/palettes`, `DS/vendor/diamond/kaizoGraham` | | Not relevant to engine RE | Per `PERMISSIONS.json` |

diamondsoul itself has no licence file and `"private": true` in `package.json`. It is the lead's own project, so reuse
is the lead's call. The lead offered it ("you're welcome to it").

---

## 5. Gaps, and which existing tools help

### 5.1 Still to reverse-engineer

**Goal 1 (Samus in AoS):**

1. Soma's update split. Which helpers are shared by the 18 states? What do `SOMA_MOVEMENT_UPDATE` `0x08014A04`
   (6,988 B) and the 9 unnamed states (6, 8, 0xA-0xE, 0x10, 0x11) do? Without this, Samus has to be written from
   scratch against the engine API (collision, damage, entities) rather than by reusing Soma's code.
2. Julius's update `0x0801FEF8`: what it shares with Soma. This is the best template for "a second character with
   other rules".
3. All 32+ JuliusMode branch sites, to decide whether "mode 2" or "replace Julius" is safer.
4. The player's graphics/animation path: animation type 3, VRAM index F, the 37 raw pages, and how a frame's tiles get
   uploaded. Needed to draw Samus with Fusion's graphics, which have a different sprite format.
5. The player's hitbox/hurtbox source (sprite keyframes or code), and how enemy contact (`+0x7C`) and player attacks
   (`+0x80` on enemies, `CheckCollisions` `0x080421AC`) find the player and the weapon/soul entities. Samus's beams and
   missiles must land in slots 0x02-0x10 (or particles) with the right damage types.
6. Collision API: the exact return codes of `GetCollisionData` for slopes, water and damage tiles, and the slope height
   function. Fusion's physics expects its own clipdata semantics.
7. Camera follow (dead-zone, room clamp) and HUD (HP/MP display entity, soul HUD) for a non-Soma player.
8. Pause/equip/soul menus: what to show for Samus. All are tied to the Soma inventory at `0x0201325C`.

**Goal 2 (Soma in Fusion):**

9. The minimal set of AoS subsystems Soma's code calls (entities, collision, sprite pipeline, palettes, souls, weapon
   tables, text for soul names). Section 1.2 lists the candidates, but no call-graph closure exists. The Ghidra function
   ranges in `SYM` and the BL list `addrlist-a.txt` make one cheap to compute.
10. Soma's graphics and weapon/soul graphics as standalone assets: 37 pages, the weapon gfx list `0x084F10C0`, the skill
    gfx list `0x080E13BC`.

**Goal 3 (randomizer across games):**

11. Door/room transitions into a foreign game. Known: door records, `TeleportPlayer` and the room-load pipeline.
    Unknown: a clean "exit to the other game" hook, and saving the state of both games (the AoS save is three fixed RAM
    blocks, so it is easy to snapshot).
12. Enemy and item placement. Fully known for AoS (entity records, enemy table, pickups, Fuse's logic and its 118
    item locations, `fuse-logic.md` 4.7).
13. Running AoS code from a different ROM base, if both games share one image. Fuse's ReplaceLink proves AoS can be
    relocated: all vanilla data moved by the code growth works on real ROMs. diamondsoul's port is
    `DS/src/engines/fuse/relink`. AoS also reaches RAM through the single base word `0x084F0B14`, but its many absolute
    EWRAM addresses (`0x0201xxxx` literals) mean the two games' RAM cannot overlap without swapping (INFERRED).
14. The sound driver: whether both games' MP2K drivers and IWRAM code can coexist or must be swapped on a game switch.

### 5.2 Existing tools that help

| Tool | Path | Use for the new project |
|---|---|---|
| Thumb disassembler (ARMv4T, all 19 formats) | `DS/tools/re/thumb-disasm.js` (190 lines) | Disassemble AoS functions without Ghidra |
| ROM query helper | `DS/tools/re/diamond/rom-query.mjs` (`dis`, `fn`, `bl`, `lit`, `ptr`, `imm`, `sym`) | Callers, literal users, labelled disassembly. Needs `--rom` and node (`DS/.tools/node/bin/node`) |
| ROM facts generator | `DS/tools/re/diamond/rom-facts.mjs` | Pattern for asserting addresses against the ROM in CI |
| Ghidra extractor | `DS/tools/re/diamond/ghidra-extract.mjs` | Re-extract Xanthus's labels (the XML is the real source) |
| Free-space audit, hook registry, allocation check | `DS/tools/re/diamond/free-space-audit.mjs`, `hook-registry.mjs`, `ds-alloc-check.mjs` | Same discipline for a combined ROM |
| armips build + template builder | `DS/tools/re/diamond/armips-build.mjs`, `asm-build.mjs` (two-base diff into relocatable templates) | Build injected code; relocatable templates |
| Headless mGBA harness | `DS/tools/emu/aos-runner.c`, `run.mjs`, `scripts/*` (smoke tests, gym, boss bots) | Automated tests: frame stepping, RAM read/write, watchdog. Command reference in `DS/docs/EMULATOR-TESTS.md` |
| mGBA Lua monitors | `DS/tools/re/diamond/emu/ds-*.lua` | Interactive RAM/VRAM watches in mGBA |
| Fuse relinker port | `DS/src/engines/fuse/relink` (+ `docs/RELINK.md`) with `addrlist-a/b` | Relocate AoS code/data into a combined image; link C objects into AoS |
| diamondsoul "gym" | `DS/src-asm/diamond/gym`, `DS/docs/diamond-build-reports/gym.md` | Debug teleport/loadout module: template for a debug menu |
| `ds_vanilla.inc`, `ds_core.inc` | `DS/src-asm/diamond/inc/` | Verified armips label set plus a per-frame dispatcher design (`core/core.asm`) |

---

## What this means for the new project

* **Use the AoS side of diamondsoul as the address authority.** Copy addresses, not text, from
  `ds_vanilla.inc`/`KB`, then check them with the new project's own ROM checks. Treat `SYM` names as hints: about 40 % of
  the named functions carry `?`.
* **Samus-in-AoS plan seam.** Hook `Init_Player_Entity` (`0x0801487C`) or its two tables (`0x084F10AC`/`0x084F10B4`) to
  spawn a Samus entity in slot 0. Keep `0x02013110`/`0x02013168` pointing at it so enemies target her. Use
  `GetCollisionData`, `DamagePlayer`, the weapon slot range 0x02-0x10 and `Particle_Create` for her. The first RE task
  is to read Julius's update against Soma's to learn the player contract.
* **Persistent state.** AoS saves three fixed RAM blocks. diamondsoul's trick of storing bits in unused map-cell words
  works without changing SRAM. A combined game will need its own save design anyway (two games' SRAM formats: AoS uses
  32 KiB SRAM at `0x0E000000`).
* **Code placement.** Vanilla code cannot BL into high ROM, so plan pointer swaps, 8-byte `ldr/bx` stubs (aligned) and
  a BL-reachable trampoline area. A combined ROM can make its own by relinking (Fuse's address lists) instead of using
  French text.
* **Do not assume Fuse/QoL compatibility.** Their fixed regions are listed in `free-space.json`. A new project that is
  its own randomizer can use the whole AoS tail `0x08651164`-`0x087FFFFF`, or relocate it.
* **Testing.** The headless runner plus its watchdogs is the strongest asset for "does it still boot and not hang". Its
  AoS RAM constants live in the C file and would need a Fusion counterpart.

## Open questions

1. Red-soul table base: `aos_constants.rb` `0x080E1598` versus `AoS ROM Map.txt` "List of red souls `080E15A8`" (a
   16-byte entry 0 offset?). Check by reading record 1's code pointer.
2. Event flag base: `0x0200033C` (DSVEdit) or `0x02000340` (Fuse)? Possibly the same array with different first use.
3. Room geometry: DSVEdit's "screen = 16x12 blocks" (`Room Formats.txt`), `gba_constants.rb` (8x8 tiles of 32 px), and
   diamondsoul's "room cells are 256x256" (`KB` 13) need reconciling for collision math.
4. Does `JuliusMode` (`0x02013266`) or `GameMode` low nibble (`0x020000A1`) drive each branch? Two flags exist. Which
   one does file creation set, and do they ever disagree?
5. What are RAM `0x0201320C`/`0x02013210`, referenced by both player update functions?
6. `GetCollisionData` return codes for slopes, water and damage tiles (only 0/1/3 are documented).
7. Do vanilla AoS and its sound driver run correctly from a 16 or 32 MiB image, and with code relocated? Fuse's
   relinker output says yes in principle; not tested in diamondsoul's emulator suite.
8. Is EWRAM `0x02030000`-`0x0203DFFF` really free at run time? The static scan suggests yes; only `0x0203F000`-`0x0203F7FF` was watched.
9. `rom-facts.json` reports the last non-padding byte as `0x0865115A`. This agent measured the last non-zero byte at
   `0x08651163`. The difference is probably a trailing short data word; harmless, but unexplained.

---

## Appendix A. Full symbol table (generated from the sources, grouped by subsystem)

Columns: address, name, kind, source. Sources:
* `GH` = Xanthus Ghidra names via `DS/docs/re/diamond/aos-symbols.json`. These are third-party notes; `?` marks his guesses.
* `DSV` = `DS/research/DSVEdit-master/docs/asm/AoS Functions.txt` (MIT).
* `GH-label` = Ghidra non-function labels.

Function addresses are entry points (add 1 to call). Ghidra size 1 means Ghidra did not resolve the body. Subsystem
grouping is by keyword and approximate. IO registers are omitted (standard GBA). VERIFIED status per address is in
section 1.2 and `KB`; the rows below are as found in the sources.

### Enemies and bosses (create/update/AI) (412 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x0200037E` | BossDeathFlags | label EWRAM | GH-label |
| `0x03004970` | EnemyDrawSkeleton? | fn | DSV |
| `0x0800C8C8` | DeathStateUpdate? | fn thumb, 328 B | GH |
| `0x08024950` | SkillChronomageUse | fn | DSV |
| `0x08025360` | SkillStudentWitchUse | fn | DSV |
| `0x08025784` | SkillGiantSkeletonUse | fn | DSV |
| `0x08025784` | SkillSkeletonUse | fn | DSV |
| `0x08025784` | SkillWaiterSkeletonUse | fn | DSV |
| `0x08025784` | SkillZombieSoldierUse | fn | DSV |
| `0x08026008` | SkillWingedSkeletonUse | fn | DSV |
| `0x080269BC` | RedMinotaurSoul | fn thumb, 574 B | GH |
| `0x080269BC` | SkillRedMinotaurUse | fn | DSV |
| `0x08026F74` | MermanSoul | fn thumb, 408 B | GH |
| `0x08026F74` | SkillMermanUse | fn | DSV |
| `0x08027340` | SkillDiscArmorUse | fn | DSV |
| `0x08027C58` | SkillKillerFishUse | fn | DSV |
| `0x080289B4` | SkillBeamSkeletonUse | fn | DSV |
| `0x08028D68` | SkillSkullArcherUse | fn | DSV |
| `0x080293C4` | SkillFlameDemonUse | fn | DSV |
| `0x08029C68` | SkillTinyDevilUpdate | fn | DSV |
| `0x08029C68` | TinyDevilSoulProjectile | fn thumb, 720 B | GH |
| `0x08029FB0` | SkillTinyDevilUse | fn | DSV |
| `0x0802A8D4` | SkillGhostUse | fn | DSV |
| `0x0802AD78` | SkillMandragoraUse | fn | DSV |
| `0x0802AD78` | SkillMandragoraUse | label ROM | GH-label |
| `0x0802B808` | SkillDurgaUse | fn | DSV |
| `0x0802BD1C` | SkillFlameDemonUpdate | fn | DSV |
| `0x0802C0D4` | SkillLegionUse | fn | DSV |
| `0x0802C2C4` | BalorePunchSoul | fn thumb, 396 B | GH |
| `0x0802C2C4` | SkillBaloreUse | fn | DSV |
| `0x0802C488` | SkillBlueCrowUse | fn | DSV |
| `0x0802E730` | BonePillarSoul | fn thumb, 1 B | GH |
| `0x0802E730` | SkillBonePillarUse | fn | DSV |
| `0x0802EDD4` | SkillDevilManticoreSparksUpdate | fn | DSV |
| `0x0802EFB0` | SkillManticoreUse | fn | DSV |
| `0x0802F1A4` | SkillSkyFishUse | fn | DSV |
| `0x0802F96C` | SkillGiantGhostUse | fn | DSV |
| `0x0802F96C` | SkillWitchUse | fn | DSV |
| `0x0802F96C` | WitchGiantGhostSoulUpdate | fn thumb, 1 B | GH |
| `0x0802FDE4` | BuerFlameUpdate | fn thumb, 1 B | GH |
| `0x0802FF40` | BuerSoulUpdate | fn thumb, 1 B | GH |
| `0x0802FF40` | SkillBuerUse | fn | DSV |
| `0x08030518` | SkillDeathUse | fn | DSV |
| `0x08030A24` | SkillCreakingSkullUse | fn | DSV |
| `0x08030CC8` | MedusaHeadSoul | label ROM | GH-label |
| `0x08030CC8` | SkillMedusaHeadUse | fn | DSV |
| `0x080310AC` | ImpSoul_Use | fn thumb, 658 B | GH |
| `0x080310AC` | SkillImpUse | fn | DSV |
| `0x08031948` | GreatArmorSoul | fn thumb, 352 B | GH |
| `0x08031948` | SkillGreatArmorUse | fn | DSV |
| `0x08031ACC` | BigGolemSoulUpdate | fn thumb, 1 B | GH |
| `0x08031ACC` | SkillBigGolemUse | fn | DSV |
| `0x08032204` | SkillArcDemonUse | fn | DSV |
| `0x08032204` | SkillFleshGolemUse | fn | DSV |
| `0x08032204` | SkillIronGolemUse | fn | DSV |
| `0x08032204` | SkillMimicUse | fn | DSV |
| `0x08032204` | SkillZombieOfficerUse | fn | DSV |
| `0x0803226C` | SkillGhostDancerUse | fn | DSV |
| `0x0803226C` | SkillGolemUse | fn | DSV |
| `0x0803226C` | SkillMinotaurUse | fn | DSV |
| `0x0803226C` | SkillRedCrowUse | fn | DSV |
| `0x0803226C` | SkillSkeletonKnightUse | fn | DSV |
| `0x0803226C` | SkillWhiteDragonUse | fn | DSV |
| `0x080322E8` | SkillWoodenGolemUse | fn | DSV |
| `0x08032310` | SkillZombieUse | fn | DSV |
| `0x08032310` | ZombieSoul | fn thumb, 68 B | GH |
| `0x08032360` | SkillLubicantUse | fn | DSV |
| `0x080323DC` | SkillHeadhunterUse | fn | DSV |
| `0x0803E058` | BuerRotate? | fn thumb, 438 B | GH |
| `0x08053BFC` | Rectangle_Skull_Create | fn thumb, 240 B | GH |
| `0x08053D10` | Rectangle_Skull_Update | fn thumb, 1 B | GH |
| `0x0805B8F5` | Event_1E_whiteChaosRoom | label ROM | GH-label |
| `0x080683BC` | EnemyCheckDrops | fn | DSV |
| `0x080683BC` | EnemyCheckDrops | fn thumb, 678 B | GH |
| `0x0806E218` | DamageEnemy | fn thumb, 74 B | GH |
| `0x0806E714` | EnemyValkyrieCreate | fn | DSV |
| `0x0806ED00` | EnemyValkyrieUpdate | fn | DSV |
| `0x0806EDB8` | EnemyWerewolfUpdate | fn | DSV |
| `0x0806F7A4` | EnemyWerewolfCreate | fn | DSV |
| `0x0806F864` | EnemyKillerFishUpdate | fn | DSV |
| `0x0806F864` | KillerFishUpdate | fn thumb, 262 B | GH |
| `0x0806F988` | EnemyKillerFishCreate | fn | DSV |
| `0x0806F988` | KillerFish_Create | fn thumb, 180 B | GH |
| `0x08070B3C` | EnemyMermanUpdate | fn | DSV |
| `0x08070B3C` | MermanUpdate | fn thumb, 458 B | GH |
| `0x08070D3C` | EnemyMermanCreate | fn | DSV |
| `0x08070D3C` | MermanCreate | fn thumb, 280 B | GH |
| `0x08071904` | EnemyMudmanUpdate | fn | DSV |
| `0x08072670` | EnemyMudmanCreate | fn | DSV |
| `0x08072768` | EnemyManticoreUpdate | fn | DSV |
| `0x08072854` | EnemyManticoreCreate | fn | DSV |
| `0x08072F40` | ManticoreDeath | fn thumb, 210 B | GH |
| `0x08074130` | EnemyUneUpdate | fn | DSV |
| `0x0807427C` | EnemyUneCreate | fn | DSV |
| `0x08074910` | EnemyWingedSkeletonUpdate | fn | DSV |
| `0x08074910` | Winged_Skeleton_Update | fn thumb, 488 B | GH |
| `0x08074B38` | EnemyWingedSkeletonCreate | fn | DSV |
| `0x08074B38` | Winged_Skeleton_Create | fn thumb, 208 B | GH |
| `0x08075660` | EnemyHarpyCreate | fn | DSV |
| `0x0807647C` | EnemyHarpyUpdate | fn | DSV |
| `0x080764F0` | EnemySirenUpdate | fn | DSV |
| `0x080764FC` | EnemySirenCreate | fn | DSV |
| `0x08076508` | EnemyWhiteDragonUpdate | fn | DSV |
| `0x08076508` | WhiteDragonUpdate | fn thumb, 318 B | GH |
| `0x08076664` | EnemyWhiteDragonCreate | fn | DSV |
| `0x08077CBC` | EnemyQuezlcoatlUpdate | fn | DSV |
| `0x08077CBC` | Quetz_Enemy_Update | fn thumb, 1 B | GH |
| `0x08077DF4` | EnemyQuezlcoatlCreate | fn | DSV |
| `0x08077DF4` | Quetz_Create | fn thumb, 1 B | GH |
| `0x08077FC0` | Quetz_bounce | fn thumb, 418 B | GH |
| `0x08078318` | Quetz_Tail | fn thumb, 540 B | GH |
| `0x08078754` | EnemyWerejaguarUpdate | fn | DSV |
| `0x080796F0` | EnemyWerejaguarCreate | fn | DSV |
| `0x0807976C` | EnemyWeretigerUpdate | fn | DSV |
| `0x08079874` | EnemyWeretigerCreate | fn | DSV |
| `0x080798F0` | EnemyArachneUpdate | fn | DSV |
| `0x080799FC` | EnemyArachneCreate | fn | DSV |
| `0x0807A9EC` | EnemyZombieUpdate | fn | DSV |
| `0x0807A9EC` | ZombieUpdate | fn thumb, 1 B | GH |
| `0x0807ABEC` | EnemyZombieCreate | fn | DSV |
| `0x0807ABEC` | Zombie_Create | fn thumb, 284 B | GH |
| `0x0807B47C` | EnemyPersephoneUpdate | fn | DSV |
| `0x0807B5D0` | EnemyPersephoneCreate | fn | DSV |
| `0x0807C0A0` | EnemyAluraUneCreate | fn | DSV |
| `0x0807CF9C` | EnemyAluraUneUpdate | fn | DSV |
| `0x0807D028` | EnemyGiantGhostUpdate | fn | DSV |
| `0x0807D028` | Update_GiantGhost | fn thumb, 242 B | GH |
| `0x0807D12C` | Create_GiantGhost1 | fn thumb, 474 B | GH |
| `0x0807D12C` | EnemyGiantGhostCreate | fn | DSV |
| `0x0807E2CC` | Create_GiantGhost2 | fn thumb, 72 B | GH |
| `0x0807E35C` | EnemyGolemUpdate | fn | DSV |
| `0x0807E35C` | WoodenGolem | fn thumb, 404 B | GH |
| `0x0807E508` | EnemyGolemCreate | fn | DSV |
| `0x08081AC8` | EnemyIronGolemUpdate | fn | DSV |
| `0x08081AD4` | EnemyIronGolemCreate | fn | DSV |
| `0x08081AE0` | EnemyWoodenGolemUpdate | fn | DSV |
| `0x08081AEC` | EnemyWoodenGolemCreate | fn | DSV |
| `0x08081AF8` | EnemyFleshGolemUpdate | fn | DSV |
| `0x08081B04` | EnemyFleshGolemCreate | fn | DSV |
| `0x08081B10` | EnemyHeadhunterUpdate | fn | DSV |
| `0x08081B10` | HeadHunterUpdate | fn thumb, 252 B | GH |
| `0x08081C10` | EnemyHeadhunterCreate | fn | DSV |
| `0x08081C10` | HeadHunterCreate | fn thumb, 1 B | GH |
| `0x080864A0` | EnemyGargoyleCreate | fn | DSV |
| `0x08086990` | EnemyGargoyleUpdate | fn | DSV |
| `0x080869F4` | EnemyTritonUpdate | fn | DSV |
| `0x08086AD4` | EnemyTritonCreate | fn | DSV |
| `0x08087DC0` | EnemyPeepingEyeUpdate | fn | DSV |
| `0x08087F98` | EnemyPeepingEyeCreate | fn | DSV |
| `0x08088D98` | EnemyPeepingEyeCreateEyeball | fn | DSV |
| `0x08088EA4` | EnemyGorgonUpdate | fn | DSV |
| `0x0808904C` | EnemyGorgonCreate | fn | DSV |
| `0x080896D8` | mandragora? | fn thumb, 130 B | GH |
| `0x08089AE0` | EnemyCatoblepasUpdate | fn | DSV |
| `0x08089AEC` | EnemyCatoblepasCreate | fn | DSV |
| `0x08089AF8` | EnemyGhostUpdate | fn | DSV |
| `0x08089D54` | EnemyGhostCreate | fn | DSV |
| `0x0808A224` | EnemyGreatArmorUpdate | fn | DSV |
| `0x0808A224` | GreatArmorUpdate | label ROM | GH-label |
| `0x0808A43C` | EnemyGreatArmorCreate | fn | DSV |
| `0x0808A43C` | GreatArmorCreate | fn thumb, 1116 B | GH |
| `0x0808EC34` | EnemyFinalGuardUpdate | fn | DSV |
| `0x0808EC40` | EnemyFinalGuardCreate | fn | DSV |
| `0x0808EC4C` | EnemyShadowKnightUpdate | fn | DSV |
| `0x0808EC58` | EnemyShadowKnightCreate | fn | DSV |
| `0x0808EC64` | EnemySkeletonKnightCreate | fn | DSV |
| `0x0808F198` | EnemySkeletonKnightUpdate | fn | DSV |
| `0x0808F1F4` | EnemyDeadCrusaderUpdate | fn | DSV |
| `0x0808F2D0` | EnemyDeadCrusaderCreate | fn | DSV |
| `0x0808F964` | ArcDemonUpdate | fn thumb, 204 B | GH |
| `0x0808F964` | EnemyDevilUpdate | fn | DSV |
| `0x0808FA30` | EnemyDevilCreate | fn | DSV |
| `0x0808FA30` | FlameDemonCreate | fn thumb, 904 B | GH |
| `0x08092090` | DamageEnemy3 | fn thumb, 72 B | GH |
| `0x0809212C` | EnemyFlameDemonUpdate | fn | DSV |
| `0x08092138` | EnemyFlameDemonCreate | fn | DSV |
| `0x08092144` | EnemyArcDemonUpdate | fn | DSV |
| `0x08092150` | EnemyArcDemonCreate | fn | DSV |
| `0x0809215C` | EnemyDemonLordUpdate | fn | DSV |
| `0x08092168` | EnemyDemonLordCreate | fn | DSV |
| `0x08092174` | EnemyZombieOfficerUpdate | fn | DSV |
| `0x08092350` | EnemyZombieOfficerCreate | fn | DSV |
| `0x0809252C` | EnemyZombieOfficerTakeDamage | fn | DSV |
| `0x080926F8` | EnemyZombieSoldierUpdate | fn | DSV |
| `0x08092868` | EnemyZombieSoldierCreate | fn | DSV |
| `0x08093178` | EnemyCurlyCreate | fn | DSV |
| `0x080936A0` | DurgaCurly_Update | fn thumb, 92 B | GH |
| `0x080936A0` | EnemyCurlyUpdate | fn | DSV |
| `0x080936FC` | EnemyDurgaUpdate | fn | DSV |
| `0x08093708` | EnemyDurgaCreate | fn | DSV |
| `0x08093714` | EnemyMedusaHeadUpdate | fn | DSV |
| `0x08093714` | MedusaHeadUpdate | fn thumb, 426 B | GH |
| `0x080938E8` | EnemyMedusaHeadCreate | fn | DSV |
| `0x08093C34` | EnemySuccubusUpdate | fn | DSV |
| `0x08093D24` | EnemySuccubusCreate | fn | DSV |
| `0x08094750` | EnemyLilithUpdate | fn | DSV |
| `0x08094818` | EnemyLilithCreate | fn | DSV |
| `0x08095320` | EnemyCreakingSkullUpdate | fn | DSV |
| `0x0809549C` | CreakingSkullCreate | fn thumb, 1 B | GH |
| `0x0809549C` | EnemyCreakingSkullCreate | fn | DSV |
| `0x08098EEC` | EnemyGiantSkeletonUpdate | fn | DSV |
| `0x08098EF8` | EnemyGiantSkeletonCreate | fn | DSV |
| `0x08098F04` | EnemyMimicUpdate | fn | DSV |
| `0x08098FBC` | EnemyMimicCreate | fn | DSV |
| `0x08098FBC` | MimicCreate | fn thumb, 252 B | GH |
| `0x080994E0` | EnemyEctoplasmUpdate | fn | DSV |
| `0x080995B8` | EnemyEctoplasmCreate | fn | DSV |
| `0x080995B8` | ectoplasm_create | label ROM | GH-label |
| `0x080998E8` | DamageEnemy4? | fn thumb, 1 B | GH |
| `0x08099C5C` | EnemyBiphronCreate | fn | DSV |
| `0x0809A450` | EnemyBiphronUpdate | fn | DSV |
| `0x0809A4AC` | EnemyStolasUpdate | fn | DSV |
| `0x0809A6C0` | EnemyStolasCreate | fn | DSV |
| `0x0809C5E8` | EnemyLegionUpdate | fn | DSV |
| `0x0809C6BC` | EnemyLegionCreate | fn | DSV |
| `0x080A00DC` | EnemyKyomaDemonUpdate | fn | DSV |
| `0x080A01B8` | EnemyKyomaDemonCreate | fn | DSV |
| `0x080A07FC` | EnemyGladiatorCreate | fn | DSV |
| `0x080A1D64` | EnemyGladiatorUpdate | fn | DSV |
| `0x080A1E38` | ChaosCreate | label ROM | GH-label |
| `0x080A1E38` | EnemyChaosCreate | fn | DSV |
| `0x080A4340` | ChaosUpdate | fn thumb, 138 B | GH |
| `0x080A4340` | EnemyChaosUpdate | fn | DSV |
| `0x080A4728` | Chaos2_Update_phase0 | fn thumb, 590 B | GH |
| `0x080A49E0` | Chaos2_Update | fn thumb, 510 B | GH |
| `0x080A5270` | Create_Chaos_Orb | fn thumb, 242 B | GH |
| `0x080A537C` | ChaosOrbUpdate | fn thumb, 1 B | GH |
| `0x080A57BC` | BoneDragonCreate | fn thumb, 652 B | GH |
| `0x080A5A7C` | BoneDragonUpdate | fn thumb, 2050 B | GH |
| `0x080A6ED4` | ChaosUpdate2? | fn thumb, 130 B | GH |
| `0x080A6ED4` | EnemyChaos2Update | fn | DSV |
| `0x080A712C` | EnemyChaos2Create | fn | DSV |
| `0x080A71B4` | EnemyErinysUpdate | fn | DSV |
| `0x080A71C0` | EnemyErinysCreate | fn | DSV |
| `0x080A71CC` | EnemyTsuchinokoCreate | fn | DSV |
| `0x080A7B54` | EnemyTsuchinokoUpdate | fn | DSV |
| `0x080A7BD0` | EnemySkyFishUpdate | fn | DSV |
| `0x080A7C80` | EnemySkyFishCreate | fn | DSV |
| `0x080A7C80` | SkyFish_Create | fn thumb, 188 B | GH |
| `0x080A820C` | EnemyGremlinUpdate | fn | DSV |
| `0x080A8218` | EnemyGremlinCreate | fn | DSV |
| `0x080A8224` | EnemyBigGolemUpdate | fn | DSV |
| `0x080A8328` | EnemyBigGolemCreate | fn | DSV |
| `0x080AD2A8` | Bat_create | fn thumb, 164 B | GH |
| `0x080AD2A8` | EnemyBatCreate | fn | DSV |
| `0x080AD364` | Animation_related?1 | fn thumb, 230 B | GH |
| `0x080AD44C` | Animation_Movement_Related?2 | fn thumb, 364 B | GH |
| `0x080AD5B8` | EnemyDeath_Stuff | fn thumb, 140 B | GH |
| `0x080AD644` | EnemyBatUpdate | fn | DSV |
| `0x080AD644` | bat_update? | fn thumb, 102 B | GH |
| `0x080AE360` | EnemyGiantWormCreate | fn | DSV |
| `0x080AE36C` | EnemyGiantWormUpdate | fn | DSV |
| `0x080AE378` | EnemyPoisonWormCreate | fn | DSV |
| `0x080AE378` | Poison_Worm_Create | label ROM | GH-label |
| `0x080AE384` | EnemyPoisonWormUpdate | fn | DSV |
| `0x080AE384` | Poison_Worm_Update? | label ROM | GH-label |
| `0x080AE3CC` | poison_worm? | fn thumb, 46 B | GH |
| `0x080AEAAC` | EnemyDryadCreate | fn | DSV |
| `0x080AEB8C` | EnemyDryadUpdate | fn | DSV |
| `0x080AF574` | EnemyWaiterSkeletonCreate | fn | DSV |
| `0x080AF650` | EnemyWaiterSkeletonUpdate | fn | DSV |
| `0x080AFC7C` | EnemySkullArcherCreate | fn | DSV |
| `0x080AFD94` | EnemySkullArcherUpdate | fn | DSV |
| `0x080AFF98` | MinotaurDeath | fn thumb, 1 B | GH |
| `0x080B0AD4` | MinotaurCreate | fn thumb, 238 B | GH |
| `0x080B0BE8` | MinotaurUpdate | fn thumb, 194 B | GH |
| `0x080B0D2C` | EnemyMinotaurCreate | fn | DSV |
| `0x080B0D38` | EnemyMinotaurUpdate | fn | DSV |
| `0x080B0D44` | EnemyRedMinotaurCreate | fn | DSV |
| `0x080B0D50` | EnemyRedMinotaurUpdate | fn | DSV |
| `0x080B12C4` | EnemyAxeArmorCreate | fn | DSV |
| `0x080B12C4` | Init_Enemy? | fn thumb, 146 B | GH |
| `0x080B13C4` | EnemyAxeArmorUpdate | fn | DSV |
| `0x080B1678` | Disc_entity | fn thumb, 1845 B | GH |
| `0x080B2228` | EnemyDiscArmorCreate | fn | DSV |
| `0x080B22D4` | DiscArmorUpdate | fn thumb, 1 B | GH |
| `0x080B22D4` | EnemyDiscArmorUpdate | fn | DSV |
| `0x080B2DB8` | EnemyBomberArmorCreate | fn | DSV |
| `0x080B2E68` | EnemyRockArmorCreate | fn | DSV |
| `0x080B3040` | EnemyBomberArmorUpdate | fn | DSV |
| `0x080B30A4` | EnemyRockArmorUpdate | fn | DSV |
| `0x080B3BAC` | BonePillarCreate | fn thumb, 494 B | GH |
| `0x080B3DCC` | BonePillarUpdate | fn thumb, 156 B | GH |
| `0x080B3F1C` | EnemyBonePillarCreate | fn | DSV |
| `0x080B3F28` | EnemyBonePillarUpdate | fn | DSV |
| `0x080B3F34` | EnemyFishHeadCreate | fn | DSV |
| `0x080B3F40` | EnemyFishHeadUpdate | fn | DSV |
| `0x080B4850` | BaloreHandRelatedUpdate | fn thumb, 458 B | GH |
| `0x080B4A28` | BaloreHandUpdate | fn thumb, 576 B | GH |
| `0x080B4C7C` | BaloreHandRelatedUpdate2 | fn thumb, 738 B | GH |
| `0x080B5C38` | BaloreCreate | fn thumb, 346 B | GH |
| `0x080B5C38` | EnemyBaloreCreate | fn | DSV |
| `0x080B5DC0` | BaloreUpdate | fn thumb, 180 B | GH |
| `0x080B5DC0` | EnemyBaloreUpdate | fn | DSV |
| `0x080B5F1C` | BaloreLittleBats | fn thumb, 414 B | GH |
| `0x080B60EC` | BaloreGiantBatUpdate | fn thumb, 364 B | GH |
| `0x080B67A8` | BaloreInitRelated | fn thumb, 192 B | GH |
| `0x080B6880` | BaloreCutscene | fn thumb, 498 B | GH |
| `0x080B712C` | EnemyChronomageCreate | fn | DSV |
| `0x080B71F8` | Chronomage_Update | fn thumb, 164 B | GH |
| `0x080B71F8` | EnemyChronomageUpdate | fn | DSV |
| `0x080B7594` | EnemyDeadWarriorCreate | fn | DSV |
| `0x080B7684` | EnemyDeadWarriorUpdate | fn | DSV |
| `0x080B8044` | EnemySkullMillioneCreate | fn | DSV |
| `0x080B8060` | EnemySkullMillioneUpdate | fn | DSV |
| `0x080B806C` | EnemyCagnazzoCreate | fn | DSV |
| `0x080B8088` | EnemyCagnazzoUpdate | fn | DSV |
| `0x080B8092` | LubicantCreate | fn thumb, 28 B | GH |
| `0x080B8094` | EnemyLubicantCreate | fn | DSV |
| `0x080B80B0` | EnemyLubicantUpdate | fn | DSV |
| `0x080B839C` | EnemyNightmareCreate | fn | DSV |
| `0x080B84B4` | EnemyNightmareUpdate | fn | DSV |
| `0x080B8CA0` | EnemyStudentWitchCreate | fn | DSV |
| `0x080B8D50` | EnemyStudentWitchUpdate | fn | DSV |
| `0x080B911C` | Witch_Ability_Update | label ROM | GH-label |
| `0x080B9D90` | EnemyWitchCreate | fn | DSV |
| `0x080B9E2C` | EnemyWitchUpdate | fn | DSV |
| `0x080B9E2C` | WitchUpdate | fn thumb, 164 B | GH |
| `0x080BA37C` | ManEaterTentrilsUpdate? | fn thumb, 1 B | GH |
| `0x080BA788` | ManeaterEyeUpdate | fn thumb, 1 B | GH |
| `0x080BAC3C` | EnemyMan-EaterCreate | fn | DSV |
| `0x080BAD68` | EnemyMan-EaterUpdate | fn | DSV |
| `0x080BAD68` | ManEaterUpdate | fn thumb, 646 B | GH |
| `0x080BB70C` | EnemyKillerMantleCreate | fn | DSV |
| `0x080BB824` | EnemyKillerMantleUpdate | fn | DSV |
| `0x080BC158` | EnemyCockatriceCreate | fn | DSV |
| `0x080BC164` | EnemyCockatriceUpdate | fn | DSV |
| `0x080BC1F8` | EnemyBasiliskCreate | fn | DSV |
| `0x080BC204` | EnemyBasiliskUpdate | fn | DSV |
| `0x080BF2E8` | EnemyDeathCreate | fn | DSV |
| `0x080BF5FC` | EnemyDeathUpdate | fn | DSV |
| `0x080BFE1C` | EnemyEvilButcherCreate | fn | DSV |
| `0x080BFF14` | EnemyEvilButcherUpdate | fn | DSV |
| `0x080C0324` | EnemyKickerSkeletonCreate | fn | DSV |
| `0x080C03D0` | EnemyKickerSkeletonUpdate | fn | DSV |
| `0x080C11C0` | EnemySlimeCreate | fn | DSV |
| `0x080C1348` | EnemySlimeUpdate | fn | DSV |
| `0x080C1490` | EnemyAltairCreate | fn | DSV |
| `0x080C15C8` | EnemyAltairUpdate | fn | DSV |
| `0x080C1E0C` | EnemyFleamanCreate | fn | DSV |
| `0x080C1F1C` | EnemyFleamanUpdate | fn | DSV |
| `0x080C24AC` | EnemyRipperCreate | fn | DSV |
| `0x080C2558` | EnemyRipperUpdate | fn | DSV |
| `0x080C2DF8` | EnemyGhostDancerCreate | fn | DSV |
| `0x080C2F0C` | EnemyGhostDancerUpdate | fn | DSV |
| `0x080C33C8` | EnemySkeletonCreate | fn | DSV |
| `0x080C34F8` | EnemySkeletonUpdate | fn | DSV |
| `0x080C34F8` | Skele_update? | fn thumb, 182 B | GH |
| `0x080C3BD8` | Bone_Update | fn thumb, 492 B | GH |
| `0x080C3E18` | Skeleton_Death | fn thumb, 378 B | GH |
| `0x080C4624` | DamageEnemy | fn | DSV |
| `0x080C4624` | DamageEnemy? | fn thumb, 88 B | GH |
| `0x080C46EC` | EnemyImpCreate | fn | DSV |
| `0x080C46EC` | ImpCreate | fn thumb, 1 B | GH |
| `0x080C47F8` | EnemyImpUpdate | fn | DSV |
| `0x080C52F4` | EnemyTinyDevilCreate | fn | DSV |
| `0x080C5384` | EnemyTinyDevilUpdate | fn | DSV |
| `0x080C5384` | UpdateTinyDevil | fn thumb, 1 B | GH |
| `0x080C56F0` | TinyDevilProjectile | fn thumb, 278 B | GH |
| `0x080C5898` | TinyDevilProjectile_Create | fn thumb, 380 B | GH |
| `0x080C5A44` | TinyDevilProjectile_Update | fn thumb, 212 B | GH |
| `0x080C5BDC` | EnemyUkobackCreate | fn | DSV |
| `0x080C6480` | EnemyUkobackUpdate | fn | DSV |
| `0x080C664C` | EnemyNemesisCreate | fn | DSV |
| `0x080C67CC` | EnemyNemesisUpdate | fn | DSV |
| `0x080C7B9C` | EnemyKillerDollCreate | fn | DSV |
| `0x080C8848` | EnemyKillerDollUpdate | fn | DSV |
| `0x080C89B0` | EnemyLightningDollCreate | fn | DSV |
| `0x080C8A9C` | EnemyLightningDollUpdate | fn | DSV |
| `0x080C9A6C` | CreateBlueCrow | fn thumb, 1 B | GH |
| `0x080C9A6C` | EnemyBlueCrowCreate | fn | DSV |
| `0x080C9FA4` | BlueCrowUpdate | fn thumb, 1 B | GH |
| `0x080C9FA4` | EnemyBlueCrowUpdate | fn | DSV |
| `0x080CA04C` | EnemyRedCrowCreate | fn | DSV |
| `0x080CA544` | EnemyRedCrowUpdate | fn | DSV |
| `0x080CA5EC` | EnemyBeamSkeletonCreate | fn | DSV |
| `0x080CA6E4` | EnemyBeamSkeletonUpdate | fn | DSV |
| `0x080CB518` | EnemyNeedlesCreate | fn | DSV |
| `0x080CB854` | EnemyNeedlesUpdate | fn | DSV |
| `0x080CB94C` | BuerEnemyCreate | fn thumb, 1 B | GH |
| `0x080CB94C` | EnemyBuerCreate | fn | DSV |
| `0x080CC34C` | BuerEnemyUpdate | fn thumb, 124 B | GH |
| `0x080CC34C` | EnemyBuerUpdate | fn | DSV |
| `0x080CC624` | EnemyBaelCreate | fn | DSV |
| `0x080CD2D0` | EnemyBaelUpdate | fn | DSV |
| `0x080CD544` | EnemyAlastorCreate | fn | DSV |
| `0x080CD644` | EnemyAlastorUpdate | fn | DSV |
| `0x080CEF34` | EnemyMandragoraCreate | fn | DSV |
| `0x080CF99C` | EnemyMandragoraUpdate | fn | DSV |
| `0x080CF99C` | Mangragora_EnemUpdate | fn thumb, 1 B | GH |
| `0x080CFAB0` | EnemyBelmontCreate | fn | DSV |
| `0x080CFAB0` | JuliusBelmontCreate | fn thumb, 296 B | GH |
| `0x080CFC04` | CutsceneRelated? | fn thumb, 232 B | GH |
| `0x080CFED0` | EnemyBelmontUpdate | fn | DSV |
| `0x080CFED0` | JuliusBelmontUpdate | fn thumb, 332 B | GH |
| `0x080D1580` | JuliusBelmontGrandCross? | fn thumb, 674 B | GH |
| `0x080D1854` | JuliusBelmont_Update?_containsDeath | fn thumb, 436 B | GH |
| `0x080D2424` | EnemyGrahamCreate | fn | DSV |
| `0x080D2424` | GrahamCreate | fn thumb, 312 B | GH |
| `0x080D32F8` | GrahamPhase3Update | fn thumb, 210 B | GH |
| `0x080D374C` | GrahamHands | fn thumb, 732 B | GH |
| `0x080D52A8` | GrahamSpinningFirebalsCreate | fn thumb, 402 B | GH |
| `0x080D5454` | GrahamSpinningFireballsUpdate | fn thumb, 822 B | GH |
| `0x080D5DF4` | EnemyGrahamUpdate | fn | DSV |
| `0x080D5DF4` | GrahamUpdate | fn thumb, 1 B | GH |
| `0x080D6B0C` | Update_BossOrb | fn thumb, 874 B | GH |
| `0x080D6EF8` | Create_BossOrb | fn thumb, 368 B | GH |
| `0x080D7308` | SpawnSoulForBoss | fn | DSV |
| `0x081F4274` | Gfx_BlueCrow | label ROM | GH-label |
| `0x0820BF10` | Palette_BlueCrow | label ROM | GH-label |
| `0x0824EC04` | Sprite_BlueCrow | label ROM | GH-label |
| `0x08526470` | DAT_Rectangle_Skull_Speed? | label ROM | GH-label |

### Player: Soma, Julius, movement, weapons, stats (153 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x0200001B` | PlayerLockInput | label EWRAM | GH-label |
| `0x0200001C` | PlayerInput | label EWRAM | GH-label |
| `0x0200001E` | PlayerInputJustPressed | label EWRAM | GH-label |
| `0x02000338` | PlayerXSave | label EWRAM | GH-label |
| `0x0200033A` | PlayerYSave | label EWRAM | GH-label |
| `0x02000404` | PlayerHPDisplay | label EWRAM | GH-label |
| `0x02000406` | PlayerMPDisplay | label EWRAM | GH-label |
| `0x02000408` | PlayerHPMaxDisplay | label EWRAM | GH-label |
| `0x0200040A` | PlayerMPMaxDisplay | label EWRAM | GH-label |
| `0x020004EE` | Player_MovState | label EWRAM | GH-label |
| `0x02001068` | PlayerHPDisplayAnother? | label EWRAM | GH-label |
| `0x020115A6` | TextCaretXPosition | label EWRAM | GH-label |
| `0x0201307C` | IFramesTypes | label EWRAM | GH-label |
| `0x02013110` | Player_Entity_Pointer | label EWRAM | GH-label |
| `0x0201311C` | CurrentWeaponEntity | label EWRAM | GH-label |
| `0x02013168` | Player_Entity | label EWRAM | GH-label |
| `0x02013190` | PlayerOnTopOfEntityPTR | label EWRAM | GH-label |
| `0x020131C2` | GuardianDMGMultiplier | label EWRAM | GH-label |
| `0x020131C4` | GuardianEffect | label EWRAM | GH-label |
| `0x020131D4` | Player_KB | label EWRAM | GH-label |
| `0x020131D6` | PlayerTakenDamageFlag | label EWRAM | GH-label |
| `0x020131D8` | LastHitXCoord? | label EWRAM | GH-label |
| `0x020131E0` | Custom_KB_Horizontal | label EWRAM | GH-label |
| `0x020131E4` | Custom_KB_Vertical | label EWRAM | GH-label |
| `0x020131F2` | Player_Curr_Str | label EWRAM | GH-label |
| `0x020131F4` | Player_Curr_Con | label EWRAM | GH-label |
| `0x020131F6` | Player_Curr_Int | label EWRAM | GH-label |
| `0x020131F8` | Player_Curr_Lck | label EWRAM | GH-label |
| `0x020131FA` | Player_Curr_Resistances | label EWRAM | GH-label |
| `0x02013200` | Player_Calc?_STR | label EWRAM | GH-label |
| `0x02013208` | Player_Calc_Resists? | label EWRAM | GH-label |
| `0x02013260` | PlayerPassiveEffect | label EWRAM | GH-label |
| `0x02013266` | JuliusMode | label EWRAM | GH-label |
| `0x02013268` | Player_Curr_Weapon | label EWRAM | GH-label |
| `0x02013269` | Player_Curr_RedSoul | label EWRAM | GH-label |
| `0x0201326A` | Player_Curr_BlueSoul | label EWRAM | GH-label |
| `0x0201326B` | Player_Curr_YellowSoul | label EWRAM | GH-label |
| `0x0201326C` | Player_Curr_Armor | label EWRAM | GH-label |
| `0x0201326D` | Player_Curr_Access | label EWRAM | GH-label |
| `0x02013270` | Player_Status | label EWRAM | GH-label |
| `0x02013272` | Player_Poison_Timer | label EWRAM | GH-label |
| `0x02013279` | Player_level | label EWRAM | GH-label |
| `0x0201327A` | Player_HP | label EWRAM | GH-label |
| `0x0201327C` | Player_MP | label EWRAM | GH-label |
| `0x0201327E` | Player_HPMax | label EWRAM | GH-label |
| `0x02013280` | Player_MPMax | label EWRAM | GH-label |
| `0x02013282` | Player_Base_Str | label EWRAM | GH-label |
| `0x02013284` | Player_Base_Con | label EWRAM | GH-label |
| `0x02013286` | Player_Base_Int | label EWRAM | GH-label |
| `0x02013288` | Player_Base_Lck | label EWRAM | GH-label |
| `0x0201328C` | Player_XP | label EWRAM | GH-label |
| `0x02013290` | CurrentGold | label EWRAM | GH-label |
| `0x020132B4` | Player_WeaponInv | label EWRAM | GH-label |
| `0x020132EF` | Player_ArmorInv | label EWRAM | GH-label |
| `0x02013308` | Player_AccessInv | label EWRAM | GH-label |
| `0x02013398` | PlayerConfigAttack | label EWRAM | GH-label |
| `0x0201339A` | PlayerConfigJump | label EWRAM | GH-label |
| `0x020133F8` | Player_Temp_str? | label EWRAM | GH-label |
| `0x080009A0` | CutsceneMovePlayer? | fn thumb, 62 B | GH |
| `0x08002188` | GetPlayerXRoomPosition? | fn thumb, 22 B | GH |
| `0x080021A8` | GetPlayerYRoomPosition? | fn thumb, 22 B | GH |
| `0x0800DA50` | InitHUDDisplayStats | fn thumb, 226 B | GH |
| `0x0800DC70` | UpdatePlayerDisplay? | fn thumb, 440 B | GH |
| `0x08010FF4` | DrawPlayerMapIndicator | fn thumb, 220 B | GH |
| `0x08011F44` | TeleportPlayer | fn | DSV |
| `0x08011F44` | TeleportPlayer | fn thumb, 50 B | GH |
| `0x08014548` | Init_Player | fn thumb, 180 B | GH |
| `0x08014628` | InitSomaEntity | fn thumb, 202 B | GH |
| `0x08014628` | PlayerSomaCreate | fn | DSV |
| `0x08014720` | InitJuliusEntity | fn thumb, 1 B | GH |
| `0x08014720` | PlayerJuliusCreate | fn | DSV |
| `0x0801487C` | Init_Player_Entity | fn thumb, 310 B | GH |
| `0x08014A04` | SOMA_MOVEMENT_UPDATE? | fn thumb, 6988 B | GH |
| `0x08017D90` | DiveKick? | fn thumb, 436 B | GH |
| `0x08017ED0` | DiveKick_XSpeed | label ROM | GH-label |
| `0x08017F94` | HitDiveKickRelated | fn thumb, 120 B | GH |
| `0x080190E0` | DoubleJump? | fn thumb, 134 B | GH |
| `0x08019180` | SomaJumping? | fn thumb, 438 B | GH |
| `0x080192FC` | SomaJumpSpeed | label ROM | GH-label |
| `0x0801938C` | LetGoJump_Falling? | fn thumb, 196 B | GH |
| `0x080197B4` | UseWeapon | fn thumb, 428 B | GH |
| `0x0801B0D8` | PlayerSomaUpdate | fn | DSV |
| `0x0801B0D8` | SomaUpdate | fn thumb, 2062 B | GH |
| `0x0801BA98` | SomaState0 | fn thumb, 2122 B | GH |
| `0x0801C3FC` | DAT_LeftSlideSpeed | label ROM | GH-label |
| `0x0801C400` | DAT_RightSlideAccel | label ROM | GH-label |
| `0x0801C410` | SomaStateAttack | fn thumb, 624 B | GH |
| `0x0801C6D8` | SomaStateSoul | fn thumb, 204 B | GH |
| `0x0801C7BC` | SomaStateSlide | label ROM | GH-label |
| `0x0801C994` | SomaStateHardLanding | label ROM | GH-label |
| `0x0801CBB4` | SomaStateHippogryph | fn thumb, 18 B | GH |
| `0x0801CBD4` | SomaState7_Divekick | label ROM | GH-label |
| `0x0801CC50` | SomaState0F_Stone | label ROM | GH-label |
| `0x0801CC60` | SomaState9_RushSoul | label ROM | GH-label |
| `0x0801FEF8` | JuliusUpdate | fn thumb, 1 B | GH |
| `0x0801FEF8` | PlayerJuliusUpdate | fn | DSV |
| `0x08020490` | PTR_JuliusStateUpdateList | label ROM | GH-label |
| `0x08021248` | Set_Custom_KB | fn thumb, 36 B | GH |
| `0x080213BC` | Reset_Player_Stats | fn thumb, 40 B | GH |
| `0x08021530` | GetPlayerDamage | fn | DSV |
| `0x08021530` | GetPlayerDamageFormula | fn thumb, 222 B | GH |
| `0x08021654` | DamagePlayer | fn | DSV |
| `0x08021654` | DamagePlayer | fn thumb, 618 B | GH |
| `0x08021994` | Player_Update_status? | fn thumb, 614 B | GH |
| `0x08021C44` | Player_Min_Str_Con | fn thumb, 80 B | GH |
| `0x08021E38` | CheckPassiveEffectFlag | fn thumb, 16 B | GH |
| `0x08021E38` | CheckPlayerPassiveStatus | fn | DSV |
| `0x08021E50` | Reset_Player_Statuses | fn thumb, 86 B | GH |
| `0x08021EB4` | Set_Status | fn thumb, 1 B | GH |
| `0x08021FA4` | CopyPlayerStats | fn | DSV |
| `0x08021FA4` | CopyPlayerStats | fn thumb, 54 B | GH |
| `0x08021FEC` | Heal_Player | fn thumb, 48 B | GH |
| `0x08022028` | AddMP | fn | DSV |
| `0x08022028` | AddMP | fn thumb, 44 B | GH |
| `0x08022060` | Reduce_Player_MP | fn thumb, 30 B | GH |
| `0x080220F8` | DisplayPlayerStatus | fn thumb, 46 B | GH |
| `0x080221CC` | WeaponOneHandedUse | fn | DSV |
| `0x080221CC` | Weapon_update? | fn thumb, 652 B | GH |
| `0x080224BC` | WeaponTwoHandedUse | fn | DSV |
| `0x080224BC` | Weapon_update_overhead? | fn thumb, 1 B | GH |
| `0x08022A54` | GunWeaponUpdate | fn thumb, 814 B | GH |
| `0x08022DEC` | ValmanwayWeaponUpdate | fn thumb, 612 B | GH |
| `0x08023334` | GetCurrentWeaponPointer | fn thumb, 34 B | GH |
| `0x080233BC` | GetCurrentWeaponAttackAnimation | fn | DSV |
| `0x080233BC` | GetCurrentWeaponAttackAnimation | fn thumb, 80 B | GH |
| `0x08023424` | PlayerLanding | fn thumb, 54 B | GH |
| `0x08032B20` | CheckPlayerSoul? | fn thumb, 88 B | GH |
| `0x08032EFC` | SlideEffect | fn thumb, 186 B | GH |
| `0x08033CAC` | PlayerLevelUp | fn | DSV |
| `0x08033CAC` | Player_Level_Up | fn thumb, 232 B | GH |
| `0x08033DA4` | Init_Player_Stats | fn thumb, 78 B | GH |
| `0x08033DA4` | InitializePlayerNewGameStats | fn | DSV |
| `0x08033E6C` | JuliusStats | fn thumb, 42 B | GH |
| `0x080347AC` | Julius_Cross_Update | fn thumb, 606 B | GH |
| `0x0804277C` | SetCallbacksAndIframes2 | fn thumb, 60 B | GH |
| `0x080427B8` | SetCallbacksAndIframes | fn thumb, 60 B | GH |
| `0x080427B8` | SetCallbacksAndIframesIndex | fn | DSV |
| `0x08042A54` | SetDamageTypeIframes | fn thumb, 14 B | GH |
| `0x08042A7C` | DisplayPlayerHPChange | fn thumb, 222 B | GH |
| `0x08042E98` | Draw_PlayerHP? | fn thumb, 158 B | GH |
| `0x080430B0` | CreatePlayerHPDisplay | fn thumb, 82 B | GH |
| `0x08043BB0` | RecoverMP_Heart | fn thumb, 78 B | GH |
| `0x08044F80` | AddGold | fn thumb, 28 B | GH |
| `0x080455BC` | LevelUpDisplay | fn thumb, 130 B | GH |
| `0x080463A8` | DrawPauseHPMP | fn thumb, 710 B | GH |
| `0x080466C8` | DrawPauseStats | fn thumb, 190 B | GH |
| `0x0804AD9C` | Update_Player_Stats? | fn thumb, 144 B | GH |
| `0x08053B9C` | Spike_hit_Player? | fn thumb, 84 B | GH |
| `0x0806E29C` | CheckPlayerClose | fn | DSV |
| `0x0806E29C` | CheckPlayerClose | fn thumb, 102 B | GH |
| `0x080E1314` | Horizontal_Divekick_Hitbox | label ROM | GH-label |
| `0x080E1318` | Vertical_Divekick_Hitbox | label ROM | GH-label |
| `0x080E1320` | DamageMultiplierByTypeTable | label ROM | GH-label |

### Souls and skills (118 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x02013124` | RedSoulEntityPtrsList? | label EWRAM | GH-label |
| `0x02013144` | BlueSoulEntityPtrsList | label EWRAM | GH-label |
| `0x02013164` | Yellow_Soul_entity? | label EWRAM | GH-label |
| `0x020131BE` | ActiveRedSoulCount | label EWRAM | GH-label |
| `0x02013396` | AbilitySoulEquipped | label EWRAM | GH-label |
| `0x0800E540` | NewSoulText | fn thumb, 402 B | GH |
| `0x0800E708` | DisplaySoulPickupTextFunc | fn thumb, 774 B | GH |
| `0x08019478` | UseSoul | fn thumb, 702 B | GH |
| `0x080239E4` | SoulProjectileAfterHit | fn thumb, 124 B | GH |
| `0x08023A70` | SkillEvilButcherUse | fn | DSV |
| `0x08023A70` | SkillRipperUse | fn | DSV |
| `0x08024274` | SkillAxeArmorUse | fn | DSV |
| `0x08024CBC` | SkillValkyrieUse | fn | DSV |
| `0x08024F38` | SkillKillerDollUse | fn | DSV |
| `0x080251F0` | NemesisUpdate | label ROM | GH-label |
| `0x080251F0` | SkillNemesisUse | fn | DSV |
| `0x08025784` | ProjectileSoulCreate? | fn thumb, 1846 B | GH |
| `0x08025784` | SkillBomberArmorUse | fn | DSV |
| `0x08025784` | SkillRockArmorUse | fn | DSV |
| `0x08026368` | SkillSirenUse | fn | DSV |
| `0x080265BE` | Une_Soul_Update | fn thumb, 580 B | GH |
| `0x080265C0` | SkillUneUse | fn | DSV |
| `0x08026C54` | SkillBatUse | fn | DSV |
| `0x08026C54` | SkillBatUse | label ROM | GH-label |
| `0x08027608` | SkillWerejaguarUse | fn | DSV |
| `0x08027608` | SkillWeretigerUse | fn | DSV |
| `0x08027608` | WereTigerSoul | fn thumb, 382 B | GH |
| `0x080277B0` | SkillLightningDollUse | fn | DSV |
| `0x08027A04` | SkillAltairUse | fn | DSV |
| `0x080280B0` | SkillNeedlesUse | fn | DSV |
| `0x080282DC` | SkillDryadUse | fn | DSV |
| `0x080284FC` | SkillWerewolfUse | fn | DSV |
| `0x08028800` | SkillBiphronUse | fn | DSV |
| `0x08028EC0` | ProjectileSoulUpdate | fn thumb, 1 B | GH |
| `0x08028EC0` | SkillArachneUse | fn | DSV |
| `0x08028EC0` | SkillMudmanUse | fn | DSV |
| `0x0802968C` | SkillCockatriceUse | fn | DSV |
| `0x080299A0` | SkillFleamanUse | fn | DSV |
| `0x0802A0DC` | SkillUkobackUse | fn | DSV |
| `0x0802A0DC` | UkobackSoul | fn thumb, 1 B | GH |
| `0x0802A9DC` | SkillNightmareUse | fn | DSV |
| `0x0802B1B8` | SkillSkullMillioneUse | fn | DSV |
| `0x0802B350` | SkillFishHeadUse | fn | DSV |
| `0x0802B4C8` | SkillGladiatorUse | fn | DSV |
| `0x0802B9A8` | SkillKillerMantleUse | fn | DSV |
| `0x0802BB44` | SkillKyomaDemonUse | fn | DSV |
| `0x0802BF68` | SkillDemonLordUse | fn | DSV |
| `0x0802C6EC` | SkillMan-EaterUse | fn | DSV |
| `0x0802CC84` | HarpySoul | fn thumb, 200 B | GH |
| `0x0802CC84` | SkillHarpyUse | fn | DSV |
| `0x0802CFC4` | SkillSlimeUse | fn | DSV |
| `0x0802D244` | GetLastUsedRedSoulPointer | fn | DSV |
| `0x0802D244` | GetLastUsedRedSoulPointer | fn thumb, 44 B | GH |
| `0x0802D284` | GetRedSoulPointer | fn | DSV |
| `0x0802D9BC` | SoulProjectileHit | fn thumb, 78 B | GH |
| `0x0802DF2C` | ToggleBlueSoulRelated | fn thumb, 168 B | GH |
| `0x0802DFF0` | Clear_Blue_Soul_Entities | fn thumb, 176 B | GH |
| `0x0802E23C` | SkillFlyingArmorUse | fn | DSV |
| `0x0802E3DC` | SkillBlackPantherUse | fn | DSV |
| `0x0802E4EC` | SkillCagnazzoUse | fn | DSV |
| `0x0802E960` | SkillAluraUneUse | fn | DSV |
| `0x0802EB84` | SkillGiantBatUse | fn | DSV |
| `0x0802EFB0` | SkillCurlyUse | fn | DSV |
| `0x0802EFB0` | SkillDevilUse | fn | DSV |
| `0x0802F548` | SkillShadowKnightUse | fn | DSV |
| `0x0802F8CC` | BarrierShieldHit | fn thumb, 154 B | GH |
| `0x0802FC5C` | FinalGuardSoul | fn thumb, 338 B | GH |
| `0x0802FC5C` | SkillFinalGuardUse | fn | DSV |
| `0x080300A4` | SkillPersephoneUse | fn | DSV |
| `0x08030E64` | Catoblepas_Soul | fn thumb, 1 B | GH |
| `0x08030E64` | SkillCatoblepasUse | fn | DSV |
| `0x080314AC` | AlastorSoulUpdate | label ROM | GH-label |
| `0x080314AC` | SkillAlastorUse | fn | DSV |
| `0x08031FC4` | UnequipSoul | fn thumb, 226 B | GH |
| `0x080320D8` | GiantWormUse | fn thumb, 1 B | GH |
| `0x080320D8` | SkillGiantWormUse | fn | DSV |
| `0x08032154` | SkillBasiliskUse | fn | DSV |
| `0x080321C4` | Clear_Yellow_Soul_Entity | fn thumb, 48 B | GH |
| `0x08032204` | SkillDeadWarriorUse | fn | DSV |
| `0x08032204` | SkillErinysUse | fn | DSV |
| `0x08032204` | SkillPeepingEyeUse | fn | DSV |
| `0x08032204` | SkillSkulaUse | fn | DSV |
| `0x08032204` | SkillSuccubusUse | fn | DSV |
| `0x08032204` | SkillTsuchinokoUse | fn | DSV |
| `0x08032204` | SkillUndineUse | fn | DSV |
| `0x0803226C` | SkillBaelUse | fn | DSV |
| `0x0803226C` | SkillDeadCrusaderUse | fn | DSV |
| `0x0803226C` | SkillGorgonUse | fn | DSV |
| `0x0803226C` | SkillGremlinUse | fn | DSV |
| `0x0803226C` | SkillLilithUse | fn | DSV |
| `0x0803226C` | SkillQuezlcoatlUse | fn | DSV |
| `0x0803226C` | SkillStolasUse | fn | DSV |
| `0x0803226C` | SkillTritonUse | fn | DSV |
| `0x080322A0` | SkillEctoplasmUse | fn | DSV |
| `0x080322A0` | SkillGargoyleUse | fn | DSV |
| `0x080322A0` | SkillPoisonWormUse | fn | DSV |
| `0x08032588` | PickupSoul_2 | fn thumb, 278 B | GH |
| `0x080326B8` | GetNumOwnedSoul | fn | DSV |
| `0x080326B8` | GetNumSoulOwned | fn thumb, 174 B | GH |
| `0x0803278C` | PickupSoul_1 | fn thumb, 162 B | GH |
| `0x08032AB8` | CheckAbilitySoulEquiped | fn thumb, 26 B | GH |
| `0x08032AB8` | CheckAbilitySoulEquipped | fn | DSV |
| `0x08032ADC` | SetAbilitySoulEquipped | fn | DSV |
| `0x08032B14` | GetPaletteIndexForSoulType | fn | DSV |
| `0x0804459C` | SpawnSoul | fn | DSV |
| `0x0804459C` | SpawnSoul | fn thumb, 270 B | GH |
| `0x080446D4` | SoulOrbUpdate | fn thumb, 350 B | GH |
| `0x08044840` | SoulContainerUpdate | fn thumb, 312 B | GH |
| `0x08044980` | SpawnSoulContainer | fn thumb, 266 B | GH |
| `0x08045164` | SoulPickupAnimationUpdate | fn thumb, 132 B | GH |
| `0x08045654` | SoulPickupEffectUpdate | fn thumb, 212 B | GH |
| `0x08045BC8` | CreateSoulAnimationPickup | fn thumb, 102 B | GH |
| `0x08045C34` | CreateNewSoulAnimationPickup | fn thumb, 88 B | GH |
| `0x08048EA4` | SoulMenuSelection | fn thumb, 642 B | GH |
| `0x0804BA18` | MenuAbilitySoulsCreate | fn | DSV |
| `0x0804BB40` | AbilitySoulMenuSelection | fn thumb, 1 B | GH |
| `0x0804BB40` | MenuAbilitySoulsUpdate | fn | DSV |
| `0x080D4C98` | CheckDraculaSoulsEquipped? | fn | DSV |

### Entities, spawning, pickups, objects (224 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x02000060` | Skip_Events_Flag | label EWRAM | GH-label |
| `0x020003DC` | Room_Entity_List | label EWRAM | GH-label |
| `0x02001260` | BossRushTime? | label EWRAM | GH-label |
| `0x020012D0` | Entities_Start | label EWRAM | GH-label |
| `0x02013160` | Entity? | label EWRAM | GH-label |
| `0x0201316C` | PushableObjectControllerPTR | label EWRAM | GH-label |
| `0x02013194` | ClosestEnemies? | label EWRAM | GH-label |
| `0x08000B64` | UpdateEntities | fn thumb, 170 B | GH |
| `0x08000DA0` | GetEntitySlot | fn | DSV |
| `0x08000DA0` | GetEntitySlot | fn thumb, 96 B | GH |
| `0x08000E14` | DeleteEntity | fn | DSV |
| `0x08000E14` | DeleteEntity | fn thumb, 50 B | GH |
| `0x08000F60` | Entity_Follow_Camera | fn thumb, 80 B | GH |
| `0x0800E0E8` | DisplayPickupText | fn thumb, 548 B | GH |
| `0x0800EF98` | DisplayPickup | fn thumb, 42 B | GH |
| `0x0800F1FC` | LoadRoomEntity | fn | DSV |
| `0x0800F1FC` | Load_Entity | fn thumb, 662 B | GH |
| `0x0800F4F8` | LoadRoomEntitiesSquareOrWideRoom | fn thumb, 182 B | GH |
| `0x0800F4F8` | LoadWideOrSquareRoomEntities | fn | DSV |
| `0x0800F5BC` | LoadRoomEntitiesTallRoom | fn thumb, 176 B | GH |
| `0x0800F5BC` | LoadTallRoomEntities | fn | DSV |
| `0x0800F678` | LoadRoomEntities | fn | DSV |
| `0x0800F678` | LoadRoomEntities | fn thumb, 190 B | GH |
| `0x0800F750` | CheckDelayedLoadRoomEntities | fn | DSV |
| `0x08011A44` | CheckShouldEnterDoor | fn | DSV |
| `0x08012078` | CheckEventFlag | fn thumb, 44 B | GH |
| `0x08021278` | SetEntityCollision | fn | DSV |
| `0x08021278` | SetEntityCollision | fn thumb, 62 B | GH |
| `0x0802D484` | GetClosestEnemy? | fn thumb, 126 B | GH |
| `0x08031EA4` | PlaceEntityOnScreenAtDepth? | fn thumb, 96 B | GH |
| `0x08033254` | Crate_create | fn thumb, 246 B | GH |
| `0x08033370` | Crate_movement_related | fn thumb, 1070 B | GH |
| `0x08033984` | pushing_right_related? | fn thumb, 276 B | GH |
| `0x08033AC0` | Pushing_left_related | fn thumb, 276 B | GH |
| `0x08033C84` | Crate_create? | label ROM | GH-label |
| `0x08033C84` | Object01Create | fn | DSV |
| `0x08033C90` | Crate_Update | label ROM | GH-label |
| `0x08033C90` | Object01Update | fn | DSV |
| `0x0803EC34` | EntitySpriteRelated? | fn thumb, 1 B | GH |
| `0x0803F2C8` | EntityChangeAnimation | fn thumb, 118 B | GH |
| `0x0803F2C8` | EntitySetAnimation | fn | DSV |
| `0x08043C10` | SpawnHeart | fn thumb, 178 B | GH |
| `0x08043CE4` | HeartUpdate | fn thumb, 228 B | GH |
| `0x08043F70` | SpawnMoney | fn thumb, 192 B | GH |
| `0x08044054` | SpawnItem? | fn thumb, 366 B | GH |
| `0x080441F8` | PickupItem | fn | DSV |
| `0x080441F8` | PickupItem | fn thumb, 786 B | GH |
| `0x08044F24` | DetermineTypeFromShopItemID | fn thumb, 42 B | GH |
| `0x080458E4` | AfterImage_Backdash_Omnia | fn thumb, 420 B | GH |
| `0x08045A98` | CreateExplosionParticles | fn thumb, 152 B | GH |
| `0x08045CEC` | Particle_Create | fn thumb, 100 B | GH |
| `0x08045EE0` | CandleUpdate | fn thumb, 186 B | GH |
| `0x08045F9C` | CommonBreakableUpdate | fn thumb, 204 B | GH |
| `0x08046080` | InitCandle | fn thumb, 110 B | GH |
| `0x0804AED4` | UnequipItem | fn thumb, 218 B | GH |
| `0x0804B26C` | EquipInitialItems | fn thumb, 64 B | GH |
| `0x0804B314` | GetEquippedItem | fn | DSV |
| `0x0804B314` | GetEquippedItem | fn thumb, 46 B | GH |
| `0x0804B808` | ItemUseMenuSelection | fn thumb, 1 B | GH |
| `0x0804D9DC` | Object00Create | fn | DSV |
| `0x0804D9DC` | WoodenDoor00Create | fn thumb, 194 B | GH |
| `0x0804DAB4` | Object00Update | fn | DSV |
| `0x0804DAB4` | WoodDoorUpdate | fn thumb, 640 B | GH |
| `0x0804DFAC` | BossDoorCreate | fn thumb, 1 B | GH |
| `0x0804DFAC` | Object02Create | fn | DSV |
| `0x0804E0F8` | BossDoorUpdate | fn thumb, 752 B | GH |
| `0x0804E0F8` | Object02Update | fn | DSV |
| `0x0804E4A0` | Object03Create | fn | DSV |
| `0x0804E52C` | Object03Update | fn | DSV |
| `0x0804E770` | Object04Create | fn | DSV |
| `0x0804E8C4` | Object04Update | fn | DSV |
| `0x0804EC3C` | Object06Create | fn | DSV |
| `0x0804ED30` | Object06Update | fn | DSV |
| `0x0804F00C` | Object05Create | fn | DSV |
| `0x0804F084` | Object05Update | fn | DSV |
| `0x0804F6E4` | Object07Create | fn | DSV |
| `0x0804F770` | Object07Update | fn | DSV |
| `0x0804FFA0` | Object08Create | fn | DSV |
| `0x0805008C` | BreakableWallUpdate | fn thumb, 1 B | GH |
| `0x0805008C` | Object08Update | fn | DSV |
| `0x080501D0` | Object09Create | fn | DSV |
| `0x08050270` | Object09Update | fn | DSV |
| `0x0805045C` | Object0ACreate | fn | DSV |
| `0x080504BC` | Object0AUpdate | fn | DSV |
| `0x080504C0` | Object0BCreate | fn | DSV |
| `0x0805050C` | Object0BUpdate | fn | DSV |
| `0x080505CC` | Object0CUpdate | fn | DSV |
| `0x080506F0` | Object0CCreate | fn | DSV |
| `0x08050710` | Object0DCreate | fn | DSV |
| `0x080507BC` | Object0DUpdate | fn | DSV |
| `0x08050C14` | Destructable_Create | fn thumb, 1 B | GH |
| `0x08050C14` | Object0ECreate | fn | DSV |
| `0x08050CC0` | Object0EUpdate | fn | DSV |
| `0x08050DB4` | Flame_Create | fn thumb, 118 B | GH |
| `0x08050DB4` | Object0FCreate | fn | DSV |
| `0x08050E3C` | Flame_Update | fn thumb, 1 B | GH |
| `0x08050E3C` | Object0FUpdate | fn | DSV |
| `0x080510B0` | BossRushClearCreate | fn thumb, 1 B | GH |
| `0x080510B0` | Object10Create | fn | DSV |
| `0x080511F0` | BossRushClearUpdate | fn thumb, 1 B | GH |
| `0x080511F0` | Object10Update | fn | DSV |
| `0x080512C4` | Object11Create | fn | DSV |
| `0x080512F8` | Object11Update | fn | DSV |
| `0x0805140C` | Object12Create | fn | DSV |
| `0x0805158C` | Object12Update | fn | DSV |
| `0x08051A2C` | Object13Create | fn | DSV |
| `0x08051B0C` | Object13Update | fn | DSV |
| `0x08052870` | Object14Create | fn | DSV |
| `0x080528C4` | Object14Update | fn | DSV |
| `0x0805296C` | Object15Create | fn | DSV |
| `0x08052A34` | Object15Update | fn | DSV |
| `0x08052CE4` | Object16Update | fn | DSV |
| `0x08052F6C` | Object16Create | fn | DSV |
| `0x0805305C` | Object17Create | fn | DSV |
| `0x080532E8` | Object17Update | fn | DSV |
| `0x080538DC` | Object18Create | fn | DSV |
| `0x08053968` | Object18Update | fn | DSV |
| `0x08053BFC` | Object19Create | fn | DSV |
| `0x08053D10` | Object19Update | fn | DSV |
| `0x08053F34` | Object1BCreate | fn | DSV |
| `0x08053FC8` | Object1BUpdate | fn | DSV |
| `0x080540A0` | Object1ACreate | fn | DSV |
| `0x080540A4` | Object1AUpdate | fn | DSV |
| `0x0805464C` | Object1CCreate | fn | DSV |
| `0x0805474C` | Object1CUpdate | fn | DSV |
| `0x0805474C` | SaveObjectUpdate | fn thumb, 1116 B | GH |
| `0x080554F0` | Object1DCreate | fn | DSV |
| `0x08055680` | Object1DUpdate | fn | DSV |
| `0x08055734` | Object1ECreate | fn | DSV |
| `0x08055738` | Object1EUpdate | fn | DSV |
| `0x08055748` | Teleport_Related | label ROM | GH-label |
| `0x08056224` | Object1FUpdate | fn | DSV |
| `0x08056224` | Warp_Teleport_Update | fn thumb, 1 B | GH |
| `0x080564F8` | Object1FCreate | fn | DSV |
| `0x08056550` | Object21Create | fn | DSV |
| `0x08056784` | Object21Update | fn | DSV |
| `0x08056828` | Object22Create | fn | DSV |
| `0x08056F14` | Object22Update | fn | DSV |
| `0x08057080` | Object29Create | fn | DSV |
| `0x08057380` | Object29Update | fn | DSV |
| `0x08057438` | Object2ACreate | fn | DSV |
| `0x08057744` | Object2AUpdate | fn | DSV |
| `0x080577FC` | Object23Update | fn | DSV |
| `0x0805780C` | Object23Create | fn | DSV |
| `0x080578A4` | Object24Create | fn | DSV |
| `0x0805790C` | Object24Update | fn | DSV |
| `0x080579A4` | Object25Update | fn | DSV |
| `0x08057AA0` | Object25Create | fn | DSV |
| `0x08057E04` | Object26Create | fn | DSV |
| `0x08057EE0` | Object26Update | fn | DSV |
| `0x08057FA8` | Object28Create | fn | DSV |
| `0x080581B4` | Object28Update | fn | DSV |
| `0x08058258` | Object27Create | fn | DSV |
| `0x08058464` | Object27Update | fn | DSV |
| `0x08058508` | Object2BCreate | fn | DSV |
| `0x08058544` | Object2BUpdate | fn | DSV |
| `0x080585B0` | Object2CCreate | fn | DSV |
| `0x08058664` | Object2CUpdate | fn | DSV |
| `0x080588EC` | Object2DCreate | fn | DSV |
| `0x08058938` | Object2DUpdate | fn | DSV |
| `0x08058A70` | Object2ECreate | fn | DSV |
| `0x08058AB8` | Object2EUpdate | fn | DSV |
| `0x08058C1C` | Object2FCreate | fn | DSV |
| `0x08058CD8` | Object2FUpdate | fn | DSV |
| `0x08058F88` | Object30Create | fn | DSV |
| `0x08058FD0` | Object30Update | fn | DSV |
| `0x08059090` | Object31Create | fn | DSV |
| `0x080593A8` | Object31Update | fn | DSV |
| `0x08059494` | Create_Crumbling_Platform | fn thumb, 1 B | GH |
| `0x08059494` | Object32Create | fn | DSV |
| `0x080597DC` | Object32Update | fn | DSV |
| `0x080597DC` | Update_Crumbling_Platform | fn thumb, 1 B | GH |
| `0x080598B0` | Object33Create | fn | DSV |
| `0x08059B9C` | Object33Update | fn | DSV |
| `0x08059CE0` | Object34Create | fn | DSV |
| `0x0805A108` | Object34Update | fn | DSV |
| `0x0805A18C` | MetalGateDoorButtonCreate | fn thumb, 356 B | GH |
| `0x0805A18C` | Object35Create | fn | DSV |
| `0x0805A30C` | MetalGateDoorButtonUpdate2? | fn thumb, 406 B | GH |
| `0x0805A590` | MetalGateDoorButtonUpdate | fn thumb, 1 B | GH |
| `0x0805A590` | Object35Update | fn | DSV |
| `0x0805A678` | Object36Update | fn | DSV |
| `0x0805A6C8` | Object36Create | fn | DSV |
| `0x0805A930` | Object37Create | fn | DSV |
| `0x0805AE00` | Object37Update | fn | DSV |
| `0x0805B42C` | CreateCutsceneEvent? | fn thumb, 194 B | GH |
| `0x0805B42C` | Object20Create | fn | DSV |
| `0x0805B510` | Event_Entity_Update | fn thumb, 1 B | GH |
| `0x0805B510` | Object20Update | fn | DSV |
| `0x0805B511` | Event_update | label ROM | GH-label |
| `0x0805BCB5` | Event | label ROM | GH-label |
| `0x0805C08C` | Event_1D | fn thumb, 1 B | GH |
| `0x08060F99` | Event_0F | label ROM | GH-label |
| `0x080616F9` | Event_10 | label ROM | GH-label |
| `0x08062074` | Event_15 | fn thumb, 34 B | GH |
| `0x080623F0` | Event_17 | fn thumb, 1 B | GH |
| `0x080623F1` | Event_17_Epilogue? | label ROM | GH-label |
| `0x08062664` | Event_18_Epilogue? | fn thumb, 1 B | GH |
| `0x080657B4` | Epilogue_Create | fn thumb, 1 B | GH |
| `0x08065CD8` | Hammer_Create | fn thumb, 208 B | GH |
| `0x08065DB8` | Event_1A_Hammer | fn thumb, 1 B | GH |
| `0x080666D4` | Event_1C_Yoko | fn thumb, 242 B | GH |
| `0x080667DC` | YokoSpeechRelated? | fn thumb, 66 B | GH |
| `0x08066828` | EventSpriteRelated? | fn thumb, 100 B | GH |
| `0x08066B70` | ContainsSellingItem? | fn thumb, 730 B | GH |
| `0x08067310` | HammerBuyMenuInit? | fn thumb, 330 B | GH |
| `0x080681D8` | LoadRoomEntityOBJPalette | fn | DSV |
| `0x08068AD4` | CheckEntityCloseToPoint | fn | DSV |
| `0x08068AD4` | CheckEntityCloseToPoint | fn thumb, 62 B | GH |
| `0x0806AE54` | EntityUpdateDamageFlashing | fn | DSV |
| `0x0806AE54` | EntityUpdateDamageFlashing | fn thumb, 86 B | GH |
| `0x0806AEAC` | EntityRandomEdgeOfScreen | fn thumb, 218 B | GH |
| `0x0806AF98` | GroundEntity | fn | DSV |
| `0x0806AF98` | GroundEntity | fn thumb, 170 B | GH |
| `0x0806D128` | EntityCheckOffScreen | fn | DSV |
| `0x0806D128` | EntityCheckOffScreen | fn thumb, 88 B | GH |
| `0x0806DFF8` | GetEntityRelated | fn thumb, 42 B | GH |
| `0x0806DFF8` | GetRoomEntitySlot? | fn | DSV |
| `0x080E1DAC` | crate_PTR_spawn_pos | label ROM | GH-label |
| `0x084F0B14` | PointerToGameObject | fn | DSV |
| `0x084F0ED8` | PTR_Special_Obj_Update | label ROM | GH-label |
| `0x085251F8` | DAT_Explosion_Particle_list | label ROM | GH-label |
| `0x08526658` | PTR_Event_Create | label ROM | GH-label |
| `0x085266D8` | PTR_Event_Update | label ROM | GH-label |

### Rooms, maps, doors, camera, teleport (48 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x02000088` | CurrentRoom_Metadata | label EWRAM | GH-label |
| `0x0200008C` | CurrentMapXY | label EWRAM | GH-label |
| `0x0200009E` | CurrentArea | label EWRAM | GH-label |
| `0x0200009F` | CurrentRoom | label EWRAM | GH-label |
| `0x020000B4` | ExploredMap | label EWRAM | GH-label |
| `0x02000334` | Cam_X_From_Save | label EWRAM | GH-label |
| `0x02000336` | Cam_Y_From_Save | label EWRAM | GH-label |
| `0x020003F8` | TeleportDest_Room | label EWRAM | GH-label |
| `0x020003FC` | TeleportDest_X | label EWRAM | GH-label |
| `0x020003FE` | TeleportDest_Y | label EWRAM | GH-label |
| `0x02000400` | TeleportDest_XOffset | label EWRAM | GH-label |
| `0x02000402` | TeleportDest_YOffset | label EWRAM | GH-label |
| `0x0200A098` | Cam_X_SubPixel | label EWRAM | GH-label |
| `0x0200A09A` | Cam_X | label EWRAM | GH-label |
| `0x0200A09C` | Cam_Y_Subpixel | label EWRAM | GH-label |
| `0x0200A09E` | Cam_Y | label EWRAM | GH-label |
| `0x0200A0A8` | CurrentRoomWidth | label EWRAM | GH-label |
| `0x0200A0AA` | CurrentRoomHeight | label EWRAM | GH-label |
| `0x080018D0` | GetCurrentRoomIndexByMap | fn | DSV |
| `0x080018D0` | GetCurrentRoomIndexByMap | fn thumb, 50 B | GH |
| `0x08001980` | GetRoomPointer | fn | DSV |
| `0x08001994` | GetMiniTileData | fn thumb, 86 B | GH |
| `0x08002200` | CreatecollisionTileBox? | fn thumb, 60 B | GH |
| `0x08002248` | RemoveCollisionTileBox? | fn thumb, 38 B | GH |
| `0x0800ED5C` | RoomLayerGet???ForScrollMode1 | fn | DSV |
| `0x0800EE54` | RoomLayerGet???ForScrollMode2 | fn | DSV |
| `0x0800F92C` | PreloadRoomEnemies | fn | DSV |
| `0x0800F92C` | PreloadRoomEnemies | fn thumb, 170 B | GH |
| `0x0800F9EC` | LoadRoom? | fn thumb, 450 B | GH |
| `0x0800FCB8` | MapRelatedUpdate? | fn thumb, 258 B | GH |
| `0x080109F4` | MapDrawTile | fn | DSV |
| `0x08010D60` | DrawMapRelated | fn thumb, 158 B | GH |
| `0x080110E4` | MapUpdate? | fn thumb, 450 B | GH |
| `0x08011338` | OpenMap | fn thumb, 190 B | GH |
| `0x08011B2C` | ChangeRoom?? | fn | DSV |
| `0x08011B2C` | Change_Room | fn thumb, 356 B | GH |
| `0x08013960` | PlaySongForCurrentRoom | fn | DSV |
| `0x08013960` | RoomChangeMusic? | fn thumb, 430 B | GH |
| `0x08039E90` | LoadOBJTilesGfx2 | fn | DSV |
| `0x0803B800` | LoadOBJTilesGfx | fn | DSV |
| `0x0803B800` | LoadOBJTilesGfx | fn thumb, 62 B | GH |
| `0x0803FD9C` | LoadBGTileGFX | fn thumb, 96 B | GH |
| `0x0803FD9C` | LoadBGTilesGfx | fn | DSV |
| `0x0803FE0C` | LoadBGTilesGfx2 | fn | DSV |
| `0x08046DD4` | CreateBGMap? | fn | DSV |
| `0x08046DD4` | Create_BGMap | fn thumb, 42 B | GH |
| `0x0804F84C` | GetWarpRoomPointer | fn | DSV |
| `0x08116650` | MapTileMetadata | label ROM | GH-label |

### Collision and hit detection (18 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x08001D94` | CheckWallCollisionAtPoint? | fn thumb, 178 B | GH |
| `0x08001F3C` | InWater? | fn thumb, 172 B | GH |
| `0x08001FE8` | GetCollisionData | fn | DSV |
| `0x08001FE8` | GetCollisionData | fn thumb, 56 B | GH |
| `0x08042030` | Collide_Related | fn thumb, 82 B | GH |
| `0x080421AC` | CheckCollisions | fn | DSV |
| `0x080421AC` | CheckCollisions | fn thumb, 932 B | GH |
| `0x08042848` | SetHitbox? | fn thumb, 56 B | GH |
| `0x08042884` | SetHitbox | fn | DSV |
| `0x08042884` | SetHitbox | fn thumb, 42 B | GH |
| `0x080428B4` | SetHurtbox? | fn thumb, 56 B | GH |
| `0x080428F0` | SetHurtbox | fn | DSV |
| `0x080428F0` | SetHurtbox | fn thumb, 42 B | GH |
| `0x0806B658` | GetCollisionPoint? | fn thumb, 382 B | GH |
| `0x0806CAF8` | MoveByVelocity | fn | DSV |
| `0x0806CAF8` | MoveByVelocity | fn thumb, 296 B | GH |
| `0x0806D3CC` | MoveYWithVelocity | fn thumb, 10 B | GH |
| `0x0806E314` | Check_Collisions? | fn thumb, 58 B | GH |

### Graphics, sprites, OAM, palettes, BG (49 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x03002C68` | DrawLayerYOffset? | label IWRAM | GH-label |
| `0x030052D4` | LoadDataRelated | label IWRAM | GH-label |
| `0x080009E4` | Rotation_Related? | fn thumb, 126 B | GH |
| `0x0801232C` | LoadIcon | fn thumb, 162 B | GH |
| `0x080124F4` | LoadIconWithSprite? | fn thumb, 52 B | GH |
| `0x0803AC40` | GenericSpriteDraw2 | fn | DSV |
| `0x0803AC40` | GenericSpriteDraw2 | fn thumb, 150 B | GH |
| `0x0803AFB8` | LoadGFXRelated? | fn thumb, 110 B | GH |
| `0x0803B924` | LoadSprite | fn | DSV |
| `0x0803B924` | LoadSprite | fn thumb, 92 B | GH |
| `0x0803B9B4` | LoadGFXCompressed | fn | DSV |
| `0x0803B9D0` | GenericSpriteDraw | fn | DSV |
| `0x0803B9D0` | GenericSpriteDraw | fn thumb, 10 B | GH |
| `0x0803BBA4` | Palette_Copy_Fade? | fn thumb, 434 B | GH |
| `0x0803BD5C` | Calculate_Palette_Fade? | fn thumb, 156 B | GH |
| `0x0803BF60` | Palette_Flushing? | fn thumb, 104 B | GH |
| `0x0803C7B4` | LoadOBJPalette | fn | DSV |
| `0x0803C8B0` | LoadAllSixteenBGPalettes | fn | DSV |
| `0x0803C8B0` | LoadBGPalettes | fn thumb, 84 B | GH |
| `0x0803C918` | LoadBGPalette | fn | DSV |
| `0x0803C918` | LoadBGPallete | fn thumb, 142 B | GH |
| `0x0803CDDC` | UpdatePalettes | fn thumb, 18 B | GH |
| `0x0803CDF0` | ForegroundPaletteFade | fn thumb, 136 B | GH |
| `0x0803CED4` | ClearFGFade | fn thumb, 72 B | GH |
| `0x0803D18C` | BackgroundPaletteFade | fn thumb, 136 B | GH |
| `0x0803D270` | ClearBGFade | fn thumb, 72 B | GH |
| `0x0803D2D0` | Pallete_Thing? | fn thumb, 120 B | GH |
| `0x0803DB6C` | Sprite_Clearing? | fn thumb, 134 B | GH |
| `0x0803DF70` | Sprite_Update? | fn thumb, 94 B | GH |
| `0x0803E6BC` | ClearSpriteGFX? | fn thumb, 14 B | GH |
| `0x0803EBA8` | AnimationFunc0 | fn | DSV |
| `0x0803EC34` | AnimationFunc1 | fn | DSV |
| `0x0803ECC0` | AnimationFunc2 | fn | DSV |
| `0x0803ED6C` | AnimationFunc3 | fn | DSV |
| `0x0803F17C` | SpriteAnimate | fn | DSV |
| `0x0803F17C` | SpriteAnimate | fn thumb, 154 B | GH |
| `0x0803F8A8` | LoadBGLayer | fn | DSV |
| `0x08040AB8` | DrawTextCharacterVariableWidth | fn | DSV |
| `0x08040AB8` | DrawTextCharacterVariableWidth | fn thumb, 240 B | GH |
| `0x080412F0` | SetTextPaletteColor? | fn thumb, 12 B | GH |
| `0x08041304` | SetTextBGColor? | fn thumb, 12 B | GH |
| `0x08046BC8` | DrawScreenString | fn thumb, 324 B | GH |
| `0x0804728C` | DrawMenuTextRelated | fn thumb, 20 B | GH |
| `0x0804DF3C` | LoadCommonSprite | fn | DSV |
| `0x0805B864` | ???BGLayer | fn | DSV |
| `0x08068264` | LoadPalette? | fn thumb, 140 B | GH |
| `0x0806E0D0` | LoadSpriteAndAssets | fn | DSV |
| `0x080D813C` | Decompress | fn | DSV |
| `0x080D813C` | Decompress | fn thumb, 4 B | GH |

### Sound and music (6 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x02000090` | CurrentMusic | label EWRAM | GH-label |
| `0x08013CF0` | PlaySong2? | fn thumb, 58 B | GH |
| `0x08013EEC` | PlaySong | fn | DSV |
| `0x08013EEC` | PlaySong | fn thumb, 68 B | GH |
| `0x080D7910` | PlaySound | fn | DSV |
| `0x080D7910` | Play_Sound? | fn thumb, 94 B | GH |

### Save (11 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x02000428` | CurrentSaveFile | label EWRAM | GH-label |
| `0x030052D8` | SaveDataRelated | label IWRAM | GH-label |
| `0x08012688` | Prepare_SaveData | fn thumb, 172 B | GH |
| `0x08012744` | LoadSave | fn | DSV |
| `0x08012744` | LoadSave | fn thumb, 146 B | GH |
| `0x080127F0` | SaveGeneric | fn thumb, 448 B | GH |
| `0x08012A08` | Save_related?? | fn thumb, 916 B | GH |
| `0x08012E30` | Copy_Save | fn thumb, 468 B | GH |
| `0x080135C0` | PrepareSaveData2 | fn thumb, 74 B | GH |
| `0x08013620` | SaveData! | fn thumb, 100 B | GH |
| `0x080137FC` | SaveCurrentGame | fn thumb, 78 B | GH |

### Menus, HUD, text, shop (42 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x02000064` | MenuState_TransitionState? | label EWRAM | GH-label |
| `0x02000065` | MenuSubState_TransitionSubState | label EWRAM | GH-label |
| `0x02000417` | CurrentChatCharacter | label EWRAM | GH-label |
| `0x02000422` | TextDisplayTime | label EWRAM | GH-label |
| `0x020138F4` | FollowupTextRelated? | label EWRAM | GH-label |
| `0x020138F8` | FollowupRandomText? | label EWRAM | GH-label |
| `0x02025553` | MenuSelection | label EWRAM | GH-label |
| `0x08005928` | CursorUpdate | fn thumb, 1212 B | GH |
| `0x08006BC0` | CreateCursor? | fn thumb, 244 B | GH |
| `0x080083C8` | NameEntryUpdate | fn thumb, 804 B | GH |
| `0x0800CA40` | UpdateTime_and_HUD | fn thumb, 76 B | GH |
| `0x0800DE4C` | DisplayEnemyText | fn thumb, 550 B | GH |
| `0x0800EFD4` | DisplayHudText | fn thumb, 92 B | GH |
| `0x0801430C` | CreditsUpdate | fn thumb, 436 B | GH |
| `0x0802D284` | GetCharacterAbilityPointer? | fn thumb, 36 B | GH |
| `0x0803D06C` | ChatLoaded? | fn thumb, 12 B | GH |
| `0x0803FEA4` | ???TextCharacter2 | fn | DSV |
| `0x08040048` | ???TextCharacter | fn | DSV |
| `0x0804066C` | SetTextPositionRelated? | fn thumb, 94 B | GH |
| `0x08040748` | SetTextPositionAndStuff? | fn thumb, 172 B | GH |
| `0x08041434` | GetStringByIndex | fn thumb, 56 B | GH |
| `0x08041434` | GetTextPointerByID | fn | DSV |
| `0x08042B8C` | ShowEnemyDmg | fn thumb, 196 B | GH |
| `0x08042C78` | UpdateBytesToDigits? | fn thumb, 204 B | GH |
| `0x0804306C` | HPDisplayUpdate | fn thumb, 58 B | GH |
| `0x08046870` | CalcPauseTime | fn thumb, 398 B | GH |
| `0x08047520` | Pause | fn thumb, 334 B | GH |
| `0x08047684` | LoadMenuGraphics? | fn thumb, 142 B | GH |
| `0x08047764` | MenuNavigationUpdate | fn thumb, 814 B | GH |
| `0x08047B44` | Unpause_Function | fn thumb, 182 B | GH |
| `0x0804AAF0` | EquipMenuSelection | fn thumb, 1 B | GH |
| `0x0804AFD4` | EquipmentSelectionUpdate | fn thumb, 550 B | GH |
| `0x0804B36C` | Use_item | fn thumb, 280 B | GH |
| `0x0804BA18` | AbilitySouMenulText | fn thumb, 276 B | GH |
| `0x0804BD38` | SleepText | fn thumb, 174 B | GH |
| `0x0804BE0C` | SleepRelated | fn thumb, 1 B | GH |
| `0x0806688C` | ShopAbleToSell? | fn thumb, 360 B | GH |
| `0x08067000` | Sell_related? | fn thumb, 264 B | GH |
| `0x080671A4` | ShopAbleToPurchase? | fn thumb, 146 B | GH |
| `0x08067488` | ShopUpdate | fn thumb, 422 B | GH |
| `0x08067934` | LoadChat | fn thumb, 162 B | GH |
| `0x08067A04` | DisplayChat? | fn thumb, 242 B | GH |

### Game state, loop, input, RNG, helpers (76 rows)

| Address | Name | Kind | Src |
|---|---|---|---|
| `0x02000000` | Frame_Counter | label EWRAM | GH-label |
| `0x02000008` | RNG_Seed | label EWRAM | GH-label |
| `0x02000010` | CurrentGameState | label EWRAM | GH-label |
| `0x02000016` | Input1 | label EWRAM | GH-label |
| `0x02000018` | Input2 | label EWRAM | GH-label |
| `0x020000A1` | GameMode | label EWRAM | GH-label |
| `0x020000AC` | GameTime | label EWRAM | GH-label |
| `0x02000344` | MiscFlag | label EWRAM | GH-label |
| `0x0200042C` | GlobalFlags | label EWRAM | GH-label |
| `0x020131B8` | InputIgnore? | label EWRAM | GH-label |
| `0x020131C0` | Current_Used_Weap | label EWRAM | GH-label |
| `0x02013274` | Cursed_Timer | label EWRAM | GH-label |
| `0x02013276` | Stone_Timer | label EWRAM | GH-label |
| `0x080001F4` | GameLoop? | fn thumb, 338 B | GH |
| `0x08000500` | UpdateGameState | fn | DSV |
| `0x08000500` | UpdateGameState | fn thumb, 196 B | GH |
| `0x080008B0` | Input | fn thumb, 132 B | GH |
| `0x08000A90` | Rand | fn | DSV |
| `0x08000A90` | Rand | fn thumb, 20 B | GH |
| `0x08001994` | GetMinitileData | fn | DSV |
| `0x08002990` | GameState_Konami_Update | fn thumb, 356 B | GH |
| `0x08004A48` | GameStartUpdate | fn thumb, 46 B | GH |
| `0x080074C0` | FileSelectUpdate | fn thumb, 838 B | GH |
| `0x0800BEC0` | GameState_InGame_Update | fn thumb, 1480 B | GH |
| `0x0800C7A4` | NormalGameOver | fn thumb, 226 B | GH |
| `0x0800CADC` | Increment_Gametime | fn thumb, 26 B | GH |
| `0x0800D288` | calls_calc_damage? | fn thumb, 1548 B | GH |
| `0x0800EA98` | SetEnemyMessage | fn thumb, 88 B | GH |
| `0x0800F750` | CheckDelayedLoad | fn thumb, 446 B | GH |
| `0x08013FA0` | GameOverState | fn thumb, 644 B | GH |
| `0x08023368` | GetInventorySlot? | fn thumb, 54 B | GH |
| `0x0803D8B4` | GetVRAMOffset | fn | DSV |
| `0x08040C60` | LoadVariableWidthChar? | fn thumb, 364 B | GH |
| `0x08042B8C` | ShowDamageToEnemyNumber | fn | DSV |
| `0x08050CC0` | Desctructable_Update | fn thumb, 1 B | GH |
| `0x0805C629` | FUN_1F_0805c628+1 | label ROM | GH-label |
| `0x0806B04C` | InitializeEnemyFromDNA | fn | DSV |
| `0x0806B04C` | InitializeEnemyFromDNA | fn thumb, 86 B | GH |
| `0x0806B7D8` | CalcDamageToEnemy | fn | DSV |
| `0x0806B7D8` | CalcDamageToEnemy | fn thumb, 714 B | GH |
| `0x080D8128` | Divide | fn | DSV |
| `0x080D8128` | Divide | fn thumb, 4 B | GH |
| `0x080D812C` | Modulo | fn | DSV |
| `0x080D812C` | Modulo | fn thumb, 6 B | GH |
| `0x080D815C` | Wait4Blank | fn thumb, 6 B | GH |
| `0x080D82C8` | WriteData | fn thumb, 60 B | GH |
| `0x080DA79C` | CallFuncInLR | fn | DSV |
| `0x080DA7A0` | CallFuncInR0 | fn | DSV |
| `0x080DA7A4` | CallFuncInR1 | fn | DSV |
| `0x080DA7A4` | CallFuncInR1 | fn thumb, 2 B | GH |
| `0x080DA7A8` | CallFuncInR2 | fn | DSV |
| `0x080DA7AC` | CallFuncInR3 | fn | DSV |
| `0x080DA7AC` | CallFuncInR3 | fn thumb, 2 B | GH |
| `0x080DA7B0` | CallFuncInR4 | fn | DSV |
| `0x080DA7B4` | CallFuncInR5 | fn | DSV |
| `0x080DA7B8` | CallFuncInR6 | fn | DSV |
| `0x080DA7BC` | CallFuncInR7 | fn | DSV |
| `0x080DA7C0` | CallFuncInR8 | fn | DSV |
| `0x080DA7C4` | CallFuncInR9 | fn | DSV |
| `0x080DA7C8` | CallFuncInR10 | fn | DSV |
| `0x080DA7CC` | CallFuncInR11 | fn | DSV |
| `0x080DA7D0` | CallFuncInR12 | fn | DSV |
| `0x080DA7D4` | CallFuncInR13 | fn | DSV |
| `0x080DA7D8` | CallFuncInR14 | fn | DSV |
| `0x080DA7DC` | Calc_Damage? | fn thumb, 146 B | GH |
| `0x080DA988` | Divide2 | fn | DSV |
| `0x080DA988` | Divide2 | fn thumb, 120 B | GH |
| `0x080DAA00` | RandClampToMax | fn | DSV |
| `0x080DAA00` | RandClampToMax | fn thumb, 192 B | GH |
| `0x080E1338` | Default_status_timer_poison | label ROM | GH-label |
| `0x080E1340` | Default_status_timer? | label ROM | GH-label |
| `0x080E1DCC` | levelup_str?_PTR | label ROM | GH-label |
| `0x080E1DE0` | levelup_con?_PTR | label ROM | GH-label |
| `0x080E1DF4` | levelup_int?_PTR | label ROM | GH-label |
| `0x080E1E08` | levelup_mp?_PTR_LAB_08060504+1 | label ROM | GH-label |
| `0x084F0DF8` | PTR_special_object_create | label ROM | GH-label |

Appendix totals: 1157 rows (413 GH named functions, 165 GH labels without IO, 579 DSV function entries).
