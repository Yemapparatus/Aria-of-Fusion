# 03 — Castlevania: Aria of Sorrow internals and reverse-engineering resources

Research date: 2026-11-10. All addresses are for **Aria of Sorrow (USA), game code A2CE** unless stated. GBA bus addresses are used throughout: ROM `0x08xxxxxx`, EWRAM `0x02xxxxxx`, IWRAM `0x03xxxxxx`. A file offset is the bus address minus `0x08000000`.

Tags: **[V]** VERIFIED (read in a source this session, URL given), **[L]** LIKELY, **[U]** UNVERIFIED.

---

## Bottom line

- **A matching decompilation exists: `testyourmine/cvaos`** (MIT, USA only, built with agbcc and arm-none-eabi binutils). It is partial. The engine core, saving, sound (m4a) and some systems are in C. The **player code (`0x08014548`–`0x08032444`) and most entity, enemy and graphics code (`0x08039340`–`0x080D73B8`) are still assembly**, with only work-in-progress C. Last commit was 2026-08-02. [V]
- **DSVania Editor (DSVEdit, LagoLunatic, MIT) fully supports AoS USA.** It edits rooms, layers, tilesets, collision, entities, doors, warps, enemies, items, souls, text, sprites, shops and menus. Its repo also holds the best documentation for the game: `constants/aos_constants.rb`, `docs/AoS RAM Map.txt`, `docs/AoS ROM Map.txt`, `docs/asm/AoS Functions.txt` (around 300 named function addresses) and `docs/formats/*`. Its patches are written for **armips** (`.gba` mode). It has no AoS player-format editor. [V]
- **The playable character is selected by a byte, `currentCharacter` at `0x02013266` (0 = Soma, nonzero = Julius).** Create and update function pointers come from 2-entry tables at `0x084F10AC` (create: Soma `0x08014628`, Julius `0x08014720`) and `0x084F10B4` (update: Soma `0x0801B0D8`, Julius `0x0801FEF8`). **This is the natural hook for a third character such as Samus:** extend or redirect these tables and add a new update routine. [V] However, Julius checks are also scattered through other code, for example `GetRedSoulPointer` returns Julius skills in Julius mode and flames change drops in Julius mode. [V]
- **Entities are 0x84-byte structs** in a single array of 0xE0 slots at `0x020004E4`–`0x02007863`. Slot 0 is the player, slots 0x02–0x10 are weapons and souls, 0x1B–0x48 are room entities, and 0x49–0xCF are particles and projectiles. Each struct holds update and draw function pointers at +0x00/+0x04, a state at +0x0A, 16.16 fixed-point position at +0x40/+0x44, velocity at +0x48/+0x4C, and hurt/damage callbacks at +0x7C/+0x80. [V]
- **The world is one "area" with 13 sectors** (Castle Corridor … Chaotic Realm, plus a hard-coded-rooms sector). Rooms are 36-byte (0x24) headers with up to 3 layers, an entity list (12-byte entries, terminated by `0x7FFF`) and a door list (16-byte entries holding a destination room pointer and offsets). Collision is one byte per 32×32 block: one-way, solid, damage, water, and slope shapes. [V]
- **ROM is 8 MiB** (CRC32 USA `35536183`, SHA-1 `abd71fe01ebb201bcc133074db1dd8c5253776c7`, MD5 `e7470df4d241f73060d14437011b90ce`). DSVEdit treats **`0x08651170`–`0x087FFFFF` (0x1AEE90 bytes, about 1.68 MiB) as free space**. The ROM can also be expanded past 8 MiB, up to 32 MiB on GBA, but DSVEdit caps it at 8 MiB. [V]
- **Save type is SRAM** (Nintendo AGB SRAM library, `agb_sram.c`, in the decomp). The save holds 6 slots (3 files + 3 quicksaves) of 0x47C bytes each, starting at SRAM+0x10. Global data (language) is in slot 6. The game's SRAM is 32 KB according to a secondary source. [V]/[L]
- **The sound engine is Nintendo's MusicPlayer2000 ("m4a", Sappy)**: the decomp has `m4a.c`, `m4a0.s` and `gMPlayInfo_0..7`. [V] **Metroid Fusion also uses m4a** [L, not verified here], which helps merge the two games' audio.
- **Engine lineage:** AoS evolved from Harmony of Dissonance (same team, KCET), and DSVEdit handles both with shared GBA code. Circle of the Moon is a different engine. Dawn of Sorrow (DS) inherited AoS's design. There is **no HoD, CotM or DoS decomp**. The only sibling work is Order of Ecclesia (LagoLunatic/ooe, about 0.8 % done) and static *recomps* of CotM, HoD and AoS (Zaxaerith, sergiomanzur). [V]/[L]

---

## 1. Decompilation / disassembly

### 1.1 testyourmine/cvaos: the AoS decomp [V]
- URL: https://github.com/testyourmine/cvaos. License: MIT (added 2026-07-03). Repo created 2025-08-15 (decomps.net). 121 commits, 30 stars, 5 forks. Last commit 2026-08-02 ("Fix typo in CONTRIBUTING.md"). The last substantive code work was 2026-04-12 ("Decompile remaining 39340 code").
- README: "work in progress matching decompilation" of the USA version. It builds `cvaos_us.gba`, SHA-1 `abd71fe01ebb201bcc133074db1dd8c5253776c7`. **USA only.**
- Toolchain (INSTALL.md): **agbcc** (pret's GCC 2.95-era compiler), `binutils-arm-none-eabi`, python3, g++, make. Build with `tools/preproc`, then `make extract` (data extractor), then `make -j`. The base ROM is named `cvaos_us_baserom.gba`. Linux or WSL only.
- Layout: `asm/` (`crt0.s`, `rom_header.s`, `m4a0.s`, `sound_data.s`, `asm/code/*.s`, `asm/non_matching/`), `src/` (C), `include/` (`structs/ewram.h`, `structs/main.h`, `structs/agb_sram.h`, `constants/`), `sound/`, `tools/`, `database.json`, `charmap.txt`, `linker.ld`.
- **How far it has got** (from `linker.ld` link order):
  - Linked from C: `main.c`, `code_080009A0` … `code_08013960` (boot, game-mode dispatch, rooms and entity loading, map, save), `code_08032444` … `code_08038A38` (souls inventory, level-up `code_08033CAC`, various), `code_080D73B8`, plus the SDK pieces (`agb_sram.c`, `agb_print.c`, `agb_multi_sio_sync.c`, `m4a.c`).
  - Still assembly: `asm/code/code_08014548.s` and `code_080211F0.s` (**the whole player: Soma and Julius create/update, weapons, all bullet/guardian/enchant soul code**), and `code_08039340.s` … `code_080D0998.s` (sprites, text, collision, enemies, bosses, special objects), and `code_080E032C.s`.
  - `src/code/code_08014548.c`, `code_080211F0.c`, `code_08039340.c` exist as **unlinked WIP C**. For example `sub_08014628` and `sub_08014720` (= Soma and Julius create) are decompiled but have "TODO: investigate" notes, and `sub_08014A04` is commented out.
  - By bytes, I estimate **roughly 15–20 % is C**. [L: my estimate from address ranges; there is no official progress figure]
- Useful names it gives: `struct EwramData` (size 0x25554, base 0x02000000, via `gEwramData`), `InputData`, `EwramData_EntityData` (0x84), `HBlankEffect`, `bgInfo[4]`, `EwramData_unk1325C` (the player/save block), `GameModeUpdate()`, `SetGameMode()`, `SaveData_SaveSlotToSram`, `SaveData_LoadSlotFromSram`, `EntityDeleteAll()`, `DmaQueue_Process()`, `BgCmdBuffer_TransferToVram()`.

### 1.2 Recompilations built on cvaos [V]
- **sergiomanzur/ariaOfSorrow-recomp** ("AriaRecomp"): AI-driven static recompilation to native PC. It claims 12,736 functions and 47 jump tables, and says the Soma campaign, Julius mode, Boss Rush and endings are verified. It vendors cvaos in `third_party/cvaos/` and has its own `symbols/` (memory-layout symbols). It links gbarecomp, which is **PolyForm Noncommercial 1.0.0**. https://github.com/sergiomanzur/ariaOfSorrow-recomp
- **Zaxaerith/CastlevaniaAriaOfSorrowRecomp**, plus matching **CastlevaniaCircleOfTheMoonRecomp** and **CastlevaniaHarmonyOfDissonanceRecomp**, all on gbarecomp and all WIP. These are not decomps, but their symbol and function lists could help (unchecked).
- The "12,736 functions" figure tells us the size of the code base. [V, claim from README]

### 1.3 Sibling games [V unless noted]
- **Harmony of Dissonance:** no decomp found. DSVEdit supports it (`hod_constants.rb`, `HoD RAM Map.txt`, `HoD ROM Map.txt`, `HoD Functions.txt`, `HoD Player Format.txt`). Its sprite header is 0x0C bytes, against AoS's 0x10 (AoS added an animation pointer list), and its room format has an "alternate room state" that AoS keeps (`state_swap_event_flag`) but DSVEdit does not load. This is direct evidence that the engines are related.
- **Circle of the Moon:** no decomp, only the Zaxaerith recomp. Different developer (KCE Kobe vs KCE Tokyo), so a different engine. [L]
- **Dawn of Sorrow / Portrait of Ruin / Order of Ecclesia (DS):** no DoS or PoR decomp found. **LagoLunatic/ooe** (CC0-1.0) is about 0.8 % matched. DSVEdit documents all three, with player formats and functions. DS code is a successor design (same soul, entity and room concepts) but not reusable as binary.
- decomps.net lists exactly one AoS project (cvaos). decomp.dev was not checked directly.

---

## 2. DSVania Editor (DSVEdit)

- Repo: https://github.com/LagoLunatic/DSVEdit. **MIT**. About 2,150 commits. Last commit 2025-01-09 (PoR fix). The last AoS-specific commit was 2024-03-21 ("AoS: Allow manually editing scroll mode C/D layer pixel widths/heights in Tiled"). Written in Ruby with a Qt UI. [V]
- **Supported:** DoS, PoR, OoE (US + JP) and **AoS and HoD (US only)**. [V]
- **Features that apply to AoS:** room editing (tiles, entities, doors; add and resize rooms), layers, tilesets and collision, Tiled (TMX) round trip, enemies (Enemy DNA), items, souls, text, maps, GFX, palettes, sprites (via the darkFunction exporter/importer, which covers all AoS sprites since 1.8.0), songs per sector, warp points (1.9.0), shop pools, menu editor, colour-effects editor (1.10.0), glitch doors (1.11.0), and "test room" launching. It has **no AoS player-format editor**: `docs/formats` has Player Format files only for DoS, HoD, OoE and PoR. [V]
- **ASM patches:** **armips** (`.gba`, `.open "ftc/rom.gba", 08000000h`, `.org`). AoS patches: `aos_enable_cutscene_skip.asm`, `aos_room_test.asm` (hooks the boot-logo state at `0x08002B54` to load save 0 and jump into a chosen sector and room), `aos_starting_stats.asm` (writes into `0x08033DB8`–`0x08033DCE`), `aos_stronger_levelup.asm`. [V]

### 2.1 Key constants from `constants/aos_constants.rb` [V]
| Constant | Value |
|---|---|
| Area list (hard-coded code) | `0x08001990` (single area "Dracula's Castle") |
| Sectors | 0 Castle Corridor, 1 Chapel, 2 Study, 3 Dance Hall, 4 Inner Quarters, 5 Floating Garden, 6 Clock Tower, 7 Underground Reservoir, 8 The Arena, 9 Top Floor, 10 Forbidden Area, 11 Chaotic Realm, 12 hard-coded rooms |
| Hard-coded rooms | `0x085236A4` (bad end), `0x085247B4`…`0x08524E5C` |
| Enemy DNA | `0x080E9644`, 36 bytes × 113 (IDs 0x00–0x70; bosses 0x6A–0x70) |
| Special objects | IDs 0x00–0x37; create list `0x084F0DF8`, update list `0x084F0ED8` |
| Items | Consumables `0x08505B3C` ×0x20 (16 B); Weapons `0x08505D3C` ×0x3B (28 B); Armor `0x085063B0` ×0x2D (20 B) |
| Souls | Red `0x080E1598` ×0x38 (16 B); Blue `0x080E192C` ×0x19 (12 B); Yellow `0x080E1B08` ×0x24 (12 B); Julius skills `0x080E1ED8` ×4 (red-soul format) |
| Pickup global IDs | items 0x00–0x87, skills (souls) 0x88–0xFA |
| Text | list `0x08506B38`, IDs 0–0xB4E; string DB `0x080EA72C`–`0x0811664E`; font `0x0850A136` |
| New game start | sector `0x084F0D8C`, room `0x084F0D8D`, X `0x084F0D92`, Y `0x084F0D94` |
| Transition room list pointer refs | `0x080017DC`, `0x080017FC` |
| Warp room list refs | `0x0804F7F0`, `0x0804F858`, `0x0804F86C`; last-index refs `0x08011598`, `0x0801154C` |
| Map | tile metadata `0x08116650`, line data `0x08117DD0`, 3008 tiles, secret doors `0x081183B0` |
| Sector music | `0x084F106C` |
| Shop | pools `0x08526C6C` ×3; allowable list `0x085269FC` ×0x82; event-flag gates `0x080673D2`, `0x080673E4` |
| Free space | `ROM_FREE_SPACE_START = 0x651170`, size `0x1AEE90` |
| Player sprites | Soma: sprite `0x080E11C4` (dummy), palette `0x082097D4`; Julius: sprite `0x08252748`, palette `0x0820C028`; Julius GFX list `0x080E12C8` |
| Weapon GFX | list `0x084F10C0` ×0x2F, sprites `0x084F117C`, palettes `0x082098B8` |
| Entity subtypes | wooden door 0x00, boss door 0x02, save point 0x1C, warp point 0x1F |

### 2.2 Data formats (from `docs/formats` and `dsvlib/*.rb`) [V]
- **Room header (36 bytes):** `+00 u16 lcd_control`, `+02 u16 state_swap_event_flag`, `+04 alt-state ptr`, `+08 layer list ptr`, `+0C gfx page list ptr`, `+10 palette wrapper ptr`, `+14 entity list ptr`, `+18 door list ptr`, `+1C` (door count in bits 0–15, colour effects in bits 16–31), `+20` (map X bits 16–22, map Y bits 23–29).
- **Layer list entry (12 bytes, 3 per room):** `z_index u8`, `scroll_mode u8`, `bg_control u16` (bit 7 = 256-colour), `width_px u16`, `height_px u16`, `layer metadata ptr`. **Layer metadata (16 bytes):** width and height in screens (max 15), `tileset_type u16`, tileset ptr, collision tileset ptr, tile-data ptr. Tile data is uncompressed u16: bits 0–13 = block index, 14 = H-flip, 15 = V-flip.
- In DSVEdit's GBA model a **block is 32×32 px** (16 minitiles), and a "screen" is 8×8 blocks = 256×256 px. A visual tileset is LZ77 when `tileset_type & 2`, and raw (0x1000 bytes) when type is 1. Minitile u16: bits 0–7 index, 8–9 page, 10 H-flip, 11 V-flip, 12–15 palette.
- **Collision tileset:** LZ77-compressed, **1 byte per block**: bit0 = top (one-way), bit1 = solid sides/bottom (or V-flip for slopes), bit2 = effect (damage on shape 0–1, conveyor L/R on shape 2/3) or H-flip for slopes, bit3 = water, bits4–7 = shape (0 full, 2/3 half-height, 4 slope, 8/A two-part slope, C–F four-part slope).
- **GFX page list:** 8-byte entries `{gfx ptr, load offset, first chunk, num chunks, ?}`, terminated by a null pointer.
- **Door (16 bytes):** `+00 dest room ptr`, `+04 x screen (0xFF = left)`, `+05 y screen (0xFF = up)`, `+06/+08` extra dest offsets, `+0A dest X`, `+0C dest Y`, `+0E unused`.
- **Entity placement (12 bytes):** `x s16`, `y s16`, `unique id u8`, `type u8`, `subtype u8`, `byte7`, `var A u16`, `var B u16`. The list ends at `0x7FFF`. Entities are sorted by X (or by Y in tall rooms) because the game streams them in as the camera moves.
- **Entity types:** 0 none, 1 enemy (subtype = enemy ID), 2 special object, 3 candle, 4 pickup (subtype 1 money, 2 consumable, 3 weapon, 4 armor, 5/6/7 red/blue/yellow soul, 8 ability soul 1–6), 5 hard-mode pickup, 6 all-souls pickup. Var A of a pickup is its **pickup flag** (bitfield at `0x02000360`, 20 bytes).
- **Enemy DNA (36 bytes):** create ptr, update ptr, item1, item2, HP, MP, EXP, soul rarity, ATK, DEF, item rarities, soul type, soul, ?, weaknesses u16, resistances u16 (bits: slash, flame, water, thunder, dark, holy, poison, curse, stone; time-stop resist = bit 10).
- **Sprite:** header `{frames u16, anims u16, frame list ptr, first anim ptr, anim ptr list}`. Frame = 16 bytes (hitbox count, part count, ptrs). Part = 12 bytes (x, y, gfx-page src x/y/w/h, OBJ shape/size, page, flips, palette flag). Hitbox = 4 bytes. Animations use keyframe types 0–3, and type 3 carries hit/hurt boxes that are passed to `SetHitbox 0x08042884` and `SetHurtbox 0x080428F0`. Animation handlers are selected through `0x080E2B34`.

---

## 3. Player implementation

### 3.1 Character selection and Julius mode [V unless noted]
- `0x02013266 currentCharacter` (u8): 0 = Soma, ≥1 = Julius (cvaos `ewram.h`, Data Crystal, DSVEdit agree).
- `0x020000A1` packs mode (low nibble) and difficulty (high nibble, 1 = hard). The DSVEdit RAM map reads the low nibble as "0 = Julius, 1 = Soma", which contradicts the convention at `0x02013266`. **Needs checking in the emulator.**
- Create and update dispatch: ROM tables `0x084F10AC` (create ×2) and `0x084F10B4` (update ×2), indexed by `currentCharacter` (cvaos `sub_0801487C` "initializes the current character's entity"; DSVEdit ROM map).
- Functions: `PlayerSomaCreate 0x08014628`, `PlayerJuliusCreate 0x08014720`, `PlayerSomaUpdate 0x0801B0D8`, `PlayerJuliusUpdate 0x0801FEF8`.
- Separate graphics: Julius has a normal sprite (`0x08252748`, palette `0x0820C028`, GFX list `0x080E12C8`), so his frames are pre-built sprite data. Soma's "sprite" `0x080E11C4` is a **dummy combining two VRAM halves**, so Soma's tiles are streamed into VRAM per frame. The entity's animation-type byte at `+0x5B` is 0 normal, **1 Julius**, 2 multi-page bosses, **3 Soma**, so the animation and VRAM path depends on the character.
- Julius uses 4 "skills" (axe, cross, holy water, Grand Cross; [L] for the names) in **red-soul format** at `0x080E1ED8`. `GetRedSoulPointer 0x0802D284` returns a Julius skill when in Julius mode. In Julius mode flame candles (object 0x0F) reset their drop type to 0 (DSVEdit special object list).
- In gameplay, Julius cannot collect items or souls, levels up only from boss orbs, heals only at save rooms and boss orbs, and has no menu (TASVideos). The mode is unlocked after beating the game; the commonly cited method is the name **"JULIUS"** on a new file, after the good ending according to stricter sources ([L], conflicting fan sources).
- **Consequence:** adding a character means (a) a new entry in, or a hook on, the create/update tables, (b) new animation-type handling or a reuse of type 1 (pre-built sprite), (c) auditing every `currentCharacter` check (menus, pickups, souls, flames, HUD, save summary `sub_080135C0` stores `currentCharacter`). [L]

### 3.2 State machine and physics
- Player entity is slot 0 at `0x020004E4`. Its state is `+0x0A` (`0x020004EE`) and its sub-state is `+0x0B` (`0x020004EF`). [V] State values (Data Crystal): 00 normal movement, 01 weapon attack, 02 sub-weapon, 03 slide kick, 04 crouched recovery, 05 high jump, 06 high-jump bonk, 07 dive kick, 08 bat form, 09 rush-soul forms, 0A special (Grand Cross, Final Guard, breath), 0C hurt on ground, 0D hurt in air, 0E flung, 0F petrified, 10 dead, 11 immobilised. [V]
- Position is 16.16 fixed point: X at `0x02000524` (pixels at `0x02000526`), Y at `0x02000528`/`0x0200052A`, velocity at `0x0200052C`/`0x02000530`, invulnerability at `0x0200055C`. [V] Animation bytes are at `0x02000551`–`0x02000553`. [V]
- `0x020131B8` is the **action-restriction bitfield**: 001 no level collision, 004 no mid-air anims, 008 no hard-landing, 010 no gravity, 020 no horizontal movement, 080 weapons off, 100 red souls off, 200 blue off, 400 yellow off, 800 freeze animation. It is useful for cutscene-style control of any character. [V]
- `0x02013260` is the **passive-effect bitfield** set by blue and yellow souls: 0x100 Flying Armor, 0x200 Giant Bat, 0x400 Black Panther, 0x1000 Devil/Manticore/Curly, 0x4000 Undine (walk on water), 0x8000 Skula (walk underwater), 0x10000 Succubus, …, 0x2000000 Erinys. [V]
- Measured speeds (TASVideos): walk 1.5 px/frame (1:80), Black Panther and Kicker Skeleton 4 px/frame, rush souls up to 6 px/frame, wall ejection 8 px/frame up, backdash limited to once per 26 frames. [V] There is no published jump or gravity table. Those constants would have to be read from `code_08014548.s` and `code_080211F0.s`. [U]
- Movement helpers: `MoveByVelocity 0x0806CAF8`, `GetCollisionData 0x08001FE8 (entity, dx, dy)`, `SetEntityCollision 0x08021278` (platform carry), `GroundEntity 0x0806AF98`. [V]

### 3.3 Weapons [V]
- Weapon record (28 bytes): attack type at +08 (00 slash, 01 overhead, 02 spear/Positron Rifle, 03 punch, 04 gun, 05 Valmanway), ATK/DEF/STR/CON/INT/LCK at +0A–+0F, damage-type bitfield at +10 (bit 11 Killer Mantle, bit 12 half damage, bit 13 no interrupt on landing), weapon GFX/sprite/anim/palette at +12–+15, **Soma swing animation index** at +16, i-frames at +17, swing sound at +18.
- Code: `WeaponOneHandedUse 0x080221CC`, `WeaponTwoHandedUse 0x080224BC`, `GetCurrentWeaponAttackAnimation 0x080233BC (state 0 stand/1 crouch/2 air)`, `GetEquippedItem 0x0804B314`. The swing-anim table by player state is at `0x084F1238`. The weapon entity lives in slots 0x02–0x10 and takes its hitboxes from type-3 keyframes.
- Per-source hit cooldown: the enemy's i-frame index is at entity +0x70, with independent cooldowns for weapon, bullet, guardian and Kicker. Mystletain has 11 frames and Ronginus 31 (TASVideos).

### 3.4 Souls [V]
- Counts: red (bullet) 56, blue (guardian) 25 entries (one unused), yellow (enchant) 36, ability 6 (Grave Keeper = backdash, Skeleton Blaze = slide, Malphas = double jump, Kicker Skeleton = dive kick, Hippogryph = high jump, Galamoth = time-stop immunity).
- Red soul (16 B): code ptr, Soma anim index (00 normal, 01 uppercut, 02 straight punch, 03 power punch; table `0x080E1918`), MP cost, DMG multiplier, damage types, var. Projectile souls share code at `0x08025785` and use the projectile table `0x084F12C8` (24-byte entries).
- Blue soul (12 B): code ptr, MP cost, activation type (1 = hold R, 2 = toggle R), var (often a passive-effect bitmask). Yellow soul (12 B): code ptr, stat (0 STR, 1 CON, 2 INT, 3 LCK), amount or effect bits. Shared yellow handlers: `0x08032205` set effect, `0x0803226D` stat, `0x080322A1` immunity.
- Around 115 per-soul `Skill*Use` addresses are listed in `AoS Functions.txt` (e.g. `SkillFlyingArmorUse 0x0802E23C`, `SkillGiantBatUse 0x0802EB84`, `SkillChronomageUse 0x08024950`).
- Inventory: red souls `0x0201331C` (28 bytes = 4 bits per soul), blue `0x02013354`, yellow `0x0201336E`, ability `0x02013392` (3 bytes, nibble each), equipped ability bitfield `0x02013396`. Equipped weapon/red/blue/yellow/armor/accessory are at `0x02013268`–`0x0201326D`. Total souls is at `0x02013264`.
- Helpers: `GetNumOwnedSoul 0x080326B8`, `CheckAbilitySoulEquipped 0x08032AB8`, `SetAbilitySoulEquipped 0x08032ADC`, `SpawnSoul 0x0804459C`, `SpawnSoulForBoss 0x080D7308`, `EnemyCheckDrops 0x080683BC`.
- **Conflict:** the item inventory at `0x02013294`. Data Crystal says 4 bits per item, max 9. The cvaos sizes (items 0x20 bytes for 0x20 items, weapons 0x3B for 0x3B) imply 1 byte per item. [needs check]

### 3.5 Stats, levelling, damage [V unless noted]
- Player block `0x020131EE`… holds the current ATK, DEF, STR, CON, INT, LCK and resistances. Base stats are at `0x02013282`. HP/MP/max values are at `0x0201327A`–`0x02013280`, level at `0x02013279`, EXP at `0x0201328C`, gold at `0x02013290`, status at `0x02013270` (1 poison, 2 curse, 4 stone).
- New-game stats: `InitializePlayerNewGameStats 0x08033DA4`. Immediates: HP base `0x08033DB8` (160, doubled to 320), MP `0x08033DBE` (80), STR `0x08033DC2` (10), CON `0x08033DC6` (12), INT `0x08033DCA` (11), LCK `0x08033DCE` (9).
- Level-up: `PlayerLevelUp 0x08033CAC`. Per-level gain tables: STR `0x080E1DCC`, CON `0x080E1DE0`, INT `0x080E1DF4`, MP `0x080E1E08` (20 bytes each). Fixed HP gain at `0x08033CEA`, INT every 3rd level at `0x08033D5E`, LCK at `0x08033D64`.
- Damage: `GetPlayerDamage 0x08021530` (attack type 0–6), multipliers at `0x080E1320` (jumpkick `0x080E1324`, weapon `0x080E1326`, slide/uppercut `0x080E1328`; 0x10 = 1.0), `CalcDamageToEnemy 0x0806B7D8`, `DamageEnemy 0x080C4624`, `DamagePlayer 0x08021654`, `ShowDamageToEnemyNumber 0x08042B8C`. **There is no documented closed-form formula.** A community formula (min(ATK,DEF)/3 + excess ATK) is unverified. [U]
- Drop-rate quirk: AriaRecomp notes a division-underflow in the drop formula where LCK hurts drops, and TASVideos also says LCK is nearly useless. [V, claims]

---

## 4. Engine systems [V unless noted]
- **Main loop** (cvaos `main.c`): `AgbMain` → `InitializeGame` (WAITCNT, DMA-clear RAM, IRQ vector to `gIntrMainBuffer` in IWRAM, `InitializeAudio`, `SetSramFastFunc`, SRAM init, RNG seed `0x1E86EF`). Per frame it runs `UpdateInput`, then `GameModeUpdate()` (a switch on `gEwramData->gameMode`), then DMA queue, BG command buffer, OAM, and DISPCNT. VBlank IRQ → `m4aSoundVSync`. HBlank DMA effects run on a double buffer.
- **Game modes** (`0x02000010`): 00 Konami logo, 01 title, 02 main menu, 04 in-game, 05 game over, 06 credits, 07 intro, 08 boss rush menu, 0A soul trade, 0B sound test, 0C licensed-by-Nintendo, 0D reset, 0E debug, 10–14 debug sub-options (`GameModeDebug1967Update` etc.). DSVEdit's labels for 0x10 and 0x13 differ slightly.
- **Entity system:** one array of 0xE0 × 0x84 bytes. `GetEntitySlot 0x08000DA0 (min, max, updateFn)`, `DeleteEntity 0x08000E14`, `InitializeEnemyFromDNA 0x0806B04C`, `SetCallbacksAndIframesIndex 0x080427B8`, `CheckCollisions 0x080421AC`, `EntityCheckOffScreen 0x0806D128`, `SpriteAnimate 0x0803F17C`, `EntitySetAnimation 0x0803F2C8`, `LoadSprite 0x0803B924`, `LoadSpriteAndAssets 0x0806E0D0`, `GetVRAMOffset 0x0803D8B4`, `LoadOBJPalette 0x0803C7B4`, `LoadRoomEntityOBJPalette 0x080681D8`. OBJ VRAM is managed in 16 chunks. Per-enemy create/update addresses for all 113 enemies are in `AoS Functions.txt`. Room entities stream in by column or row (`LoadRoomEntities 0x0800F678`, `LoadWideOrSquareRoomEntities 0x0800F4F8`, `LoadTallRoomEntities 0x0800F5BC`, `CheckDelayedLoadRoomEntities 0x0800F750`).
- **Collision:** see §2.2 for block format. `GetCollisionData 0x08001FE8`, `GetMinitileData 0x08001994`. Breakable walls are **special objects** (0x08 and 0x09, appearance 0–0x12, var B = persistent flag), not tile types. Waterfalls (0x0C), conveyors (tile effect plus object 0x1B reverser), and moving, vertical and crumbling platforms are also objects.
- **Doors and transitions:** `CheckShouldEnterDoor 0x08011A44`, `ChangeRoom 0x08011B2C`, `TeleportPlayer 0x08011F44 (room, x, y, xoff, [yoff])` with destination staging in `0x020003F8`–`0x02000402`, `GetRoomPointer 0x08001980 (sector, room)`, `GetCurrentRoomIndexByMap 0x080018D0`. Current room ptr `0x02000088`, map pos `0x0200008C`. Inter-sector **transition rooms** list at `0x0850E968` (null-terminated). Door objects: wooden 0x00, boss 0x02/0x04 (var B = boss index), boss-rush 0x03, arena 0x05, darkness 0x06.
- **Camera / BG:** `bgInfo[4]` at `0x0200A078` (0x1C each: metadata ptr, x/y, vx/vy). The camera's top-left is at `0x0200A098`/`0x0200A09C` (pixels at `…9A`/`…9E`). Scroll modes 0x00–0x24 (`RoomLayerGet…ForScrollMode 0x0800ED5C/0x0800EE54`).
- **Flags:** event flags at `0x0200033C`, misc at `0x02000344`, pickup flags at `0x02000360` (20 B), warps unlocked at `0x02000378` (u32), area names seen at `0x0200037C`, **boss death flags `0x0200037E` (u16)**: 0x1 Graham, 0x2 Death, 0x4 Julius, 0x10 Headhunter, 0x20 Legion, 0x40 Balore, 0x80 Chaos, 0x100 Minotaur, 0x400 Manticore, 0x800 Creaking Skull, 0x1000 Big Golem, 0x8000 Great Armor. Global flags at `0x0200042C` (0x2 in boss fight, 0x4000 good ending). Story events per Data Crystal at `0x02000340`. Defeated-enemy and drop bitfields are at `0x020133A0`/`B0`/`C0`.
- **Save/warp rooms:** save point object 0x1C (needs 0x1D walls), warp point object 0x1F, warp list at `0x08525FBC` (8-byte entries), `GetWarpRoomPointer 0x0804F84C`.
- **Events:** object 0x20 (var A = event ID). Event-object create/update lists are at `0x08526658`/`0x085266D8`. Spawners are 0x0A (on boss flag) and 0x0B (on event flag).
- **Shop:** Hammer has 3 pools (`0x08526C04`, `0x08526C1C`, `0x08526C40`) chosen by `0x02000430` and gated by event flags (code `0x080673D2`, `0x080673E4`).
- **HUD/menus:** HUD gfx wrapper `0x0827B208`, palette `0x0820C428`. Pause sub-screens are listed at `0x085254A0`… The menu cursor is at `0x02000E40`–`0x02000E42`. `MenuAbilitySoulsCreate 0x0804BA18`.
- **Boss rush:** objects 0x10, 0x11, reward thresholds at `0x08526390`.

## 5. World structure [V unless noted]
- One area, 13 sectors (see §2.1). The map grid is 64×40 cells (`0x020000B4` explored bits). Rooms carry their map X and Y in the header. The map has 3008 drawable tiles.
- Connectivity is **directed door records per room** (each door points at a destination room header and offsets) plus dedicated transition rooms between sectors. No global graph table exists. A randomizer rewires the door destination pointers, as DSVRandom does for the DS games. Each door's partner is recovered by matching coordinates.
- **Vanilla progression** (abyssonym `aos_rando/tables/requirements.txt`): the main gates are Malphas (double jump), Hippogryph (high jump), Skeleton Blaze (slide), Undine (walk on water), Skula (underwater), Black Panther (dash), Galamoth (time-stop immunity), Bat (flight), "rush" souls, Kicker, plus breakable-block souls. Examples: Reservoir = Skula & Malphas; Dance Hall = long jump (Malphas+float | Hippogryph); Floating Garden = Undine & Malphas | Hippogryph; Forbidden Area = Reservoir & Undine & rush & Malphas; Chaos = Dracula souls & Skula.
- **Endings:** beating Graham without the three souls gives the bad ending. Beating Graham with **Flame Demon (red), Giant Bat (blue), Succubus (yellow)** equipped opens the Chaotic Realm (checked by `CheckDraculaSoulsEquipped? 0x080D4C98`; rando patch points `0x080D4CF0`/`F6`/`FC`). Losing to Chaos gives the "acceptable" ending, and beating Chaos gives the best ending (a variant if all souls are collected). [V: vgmuseum and aos_rando] Mina's Talisman's role is [U].

## 6. Memory and ROM facts
| Fact | Value | Tag |
|---|---|---|
| Internal title | `CASTLEVANIA2` | V (Data Crystal) |
| Game codes | A2CJ (JP "Akatsuki no Minuet"), A2CE (US), A2CP (EU) | V |
| ROM size | 8 MiB; CRC32 JP 284E3092, US 35536183, EU D0C91F74 | V |
| US hashes | SHA-1 abd71fe0…3776c7; MD5 e7470df4d241f73060d14437011b90ce | V |
| Save | SRAM, AGB SRAM lib, slots at SRAM+0x10, stride 0x47C (0x190 player block `0x0201325C` + 0x20 + 0x2CC map/flags `0x020000B4`), slots 0–5, global data in slot 6, no checksum seen | V (cvaos); size 32 KB = L |
| EWRAM | `struct EwramData` occupies `0x02000000`–`0x02025553`. Above `0x02025554` probably unused (about 107 KB) | V / L |
| IWRAM | m4a buffers (`SoundMainRAM_Buffer 0x030028D8`, `gMPlayInfo_0..7 0x03005320`…, `gSoundInfo 0x030054F0`, `gCgbChans 0x03005F00`), `gDisplayRegisters 0x03002C60`, `gIntrMainBuffer 0x03003CD0`, OAM shadow `0x03000058` and copy `0x03000C58`, IWRAM code e.g. `0x03004970` | V |
| Free ROM | `0x08651170`–`0x087FFFFF` (0x1AEE90) | V (DSVEdit) |
| Sound | m4a / MP2000 | V |
| Compression | GBA BIOS-style LZ77 (`Decompress 0x080D813C`, DSVEdit `gba_lz77.rb`) | V |
| RNG | `Rand 0x08000A90`, state `0x02000008` | V |

## 7. Existing documentation and hacks
- **RAM maps:** DSVEdit `docs/AoS RAM Map.txt` (most complete); Data Crystal `/RAM_map` (states, inventory, flags; last edited 2024); TASVideos GameResources (positions, speeds, RNG, glitches). Data Crystal `/ROM_map` covers only Enemy DNA. [V]
- **TAS / speedrun:** TASVideos has a BizHawk RAM watch file in its user files and RNG and drop scripts by gocha and rhebus. Warp glitches come from death-warp and wall-ejection out-of-bounds. These show that room transitions can be triggered from out-of-bounds positions, which matters for robustness. [V]
- **Randomizers:** abyssonym `aos_rando` (Python 2.7, v9 2018, US+JP, tables with addresses and logic, no licence seen); tukkek `aros` (WIP roguelite rando, requires the US MD5 above); "Aria of Sorrow Reprise" (roguelike hack, source not found); DSVRandom does **not** support AoS. The lead's own randomizer is not covered here. [V]
- **Mechanics hacks:** "Magician Mode" (soul-only play), and "Aria of Sorrow Reprise". No AoS hack that adds a *new playable character* was found. By contrast, Dawn of Sorrow has many character hacks (Oersted's playable Meta Knight, Sonic, ZX…) built on DoS's Julius-mode slot, which shows the pattern in the sibling engine. romhacking.net returned 403 to the fetcher. [V]/[L]

---

## What this means for the project

**Reusable now**
1. **DSVEdit** as the editor and documentation for all AoS data. Its MIT Ruby code (`dsvlib/room.rb`, `layer.rb`, `door.rb`, `tileset.rb`, `gba_lz77.rb`, `sprite.rb`) is a correct reference implementation for parsing rooms, doors, entities and collision in our own Python tooling.
2. **cvaos** symbols, structs (`ewram.h`) and its build system. Even without a full decomp it gives named globals, a linker map and a path to rebuild a matching ROM. With a matching build we could add C code in a linked-from-source style, which beats binary patching for a third character. Caveat: the player code is still assembly.
3. **armips** is the de facto assembler for this scene (DSVEdit patches). arm-none-eabi binutils plus agbcc are needed for cvaos.
4. Free ROM of about 1.68 MiB, plus expansion to 16 or 32 MiB if Fusion data must live in the same image (see report 06).

**Hard problems**
- **Samus in AoS:** the player is a monolithic asm block, and Soma's sprite streaming is special-cased (anim type 3). Samus needs her own create and update routines, physics constants, collision usage (32×32 blocks with slopes, against Fusion's 16×16 clipdata), a VRAM streaming path, a palette slot, and a beam/missile projectile system mapped onto AoS entities and the damage callbacks (+0x7C/+0x80, `DamageEnemy`). Every `currentCharacter` branch must be audited.
- **Room-scale mismatch:** AoS uses 32×32 collision blocks and "screens" of 256×256 in DSVEdit's model. Fusion uses 16×16 tiles. Physics tuned for one will not fit the other's geometry.
- **Progression mapping:** AoS gates are souls (double jump, high jump, slide, water walk, underwater, time-stop immunity, block breaking). Each needs a Samus equivalent and the reverse. Several gates are object-based (breakable walls with flags, the Galamoth time-stop barrier, Undine water).
- **Data conflicts** to resolve in an emulator: the `0x020000A1` nibble meaning, and the item inventory nibble vs byte.

**Recommended next steps**
1. Hash-check the lead's ROM against SHA-1 `abd71fe0…` (US v1.0). cvaos, DSVEdit and the recomp all assume it.
2. Build cvaos locally (agbcc + binutils) to confirm a matching build. That gives a linker map and lets us add new `.c`/`.s` files in free space.
3. In mGBA, set breakpoints on `0x084F10AC`/`0x084F10B4` table reads and `0x0801B0D8` to map Soma's state handlers. Write a symbol file (mGBA and armips formats) from DSVEdit `AoS Functions.txt` plus cvaos names.
4. Prototype: set `currentCharacter = 2` with patched table entries pointing at a stub create/update that reuses Julius's update. This measures how many code paths break on an unknown character ID.
5. Port DSVEdit's room, door and entity parsers to Python for the randomizer's door rewiring.

## Open questions
- Exact Soma physics constants (gravity, jump velocity, double/high-jump values). Read `asm/code/code_08014548.s`/`code_080211F0.s` or trace in mGBA.
- Every place `currentCharacter` (`0x02013266`) is read. Grep the cvaos asm for `0x1325C`/`0x13266` offsets.
- Whether EWRAM above `0x02025554` is really unused (watch writes in mGBA during a full playthrough).
- Exact SRAM size used (32 KB vs 64 KB) and the unused SRAM tail available for our own save data. Check the AGB SRAM lib usage in `agb_sram.c` and the slot bounds.
- JP/EU differences: cvaos and DSVEdit are US only. abyssonym supports JP via `tables_list_jp.txt`.
- The good-ending role of Mina's Talisman. Unverified; the lead likely knows.
- The current file count in cvaos `asm/code` vs `src` (GitHub listings were truncated). Clone or browse "View all files" to get exact progress.

## Sources
- https://github.com/LagoLunatic/DSVEdit — README, supported games, armips, MIT; releases and commit history.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/constants/aos_constants.rb — all AoS ROM constants.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/constants/gba_constants.rb — GBA block/screen sizes, 8 MiB cap.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/AoS%20RAM%20Map.txt — RAM map with enums and bitfields.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/AoS%20ROM%20Map.txt — ROM tables (stats, level-up, player create/update tables, warps, shop).
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/asm/AoS%20Functions.txt — about 300 named function addresses.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/formats/AoS%20Entity%20Memory%20Format.txt — 0x84 entity struct.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/formats/AoS%20Item%20Formats.txt — weapon, soul and item record formats.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/formats/Room%20Formats.txt, Tileset%20Formats.txt, GBA%20Sprite%20Format.txt — room, collision and sprite formats.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/dsvlib/room.rb, layer.rb, door.rb, tileset.rb — authoritative GBA parsing code.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/docs/lists/AoS%20Special%20Object%20List.txt, AoS%20Entity%20Types.txt — object IDs and pickup encoding.
- https://raw.githubusercontent.com/LagoLunatic/DSVEdit/master/asm/aos_starting_stats.asm, aos_room_test.asm — armips patch examples.
- https://github.com/testyourmine/cvaos — AoS matching decomp (README, commits, tree).
- https://raw.githubusercontent.com/testyourmine/cvaos/main/INSTALL.md — agbcc toolchain.
- https://raw.githubusercontent.com/testyourmine/cvaos/main/linker.ld — memory map and C/asm split.
- https://raw.githubusercontent.com/testyourmine/cvaos/main/include/structs/ewram.h — EwramData struct.
- https://raw.githubusercontent.com/testyourmine/cvaos/main/src/main.c — boot and main loop.
- https://raw.githubusercontent.com/testyourmine/cvaos/main/src/code_08012744.c — SRAM save layout.
- https://raw.githubusercontent.com/testyourmine/cvaos/main/src/code/code_08014548.c — WIP player create code.
- https://decomps.net/games, https://decomps.net/game/castlevania-aria-of-sorrow-MPaEDgW3yu, https://decomps.net/game/castlevania-order-of-ecclesia-Dgj4fSdCHZ — decomp directory.
- https://github.com/sergiomanzur/ariaOfSorrow-recomp — AoS static recomp using cvaos.
- https://github.com/Zaxaerith/CastlevaniaAriaOfSorrowRecomp (and CotM/HoD siblings) — gbarecomp recomps.
- https://datacrystal.tcrf.net/wiki/Castlevania:_Aria_of_Sorrow — codes, CRCs, internal name.
- https://datacrystal.tcrf.net/wiki/Castlevania:_Aria_of_Sorrow/RAM_map — states, inventories, flags.
- https://datacrystal.tcrf.net/wiki/Castlevania:_Aria_of_Sorrow/ROM_map — enemy table only.
- https://tasvideos.org/GameResources/GBA/CastlevaniaAriaOfSorrow — positions, speeds, RNG, glitches, Julius.
- https://github.com/abyssonym/aos_rando — item rando; tables/requirements.txt (logic), tables/tables_list.txt (addresses).
- https://github.com/tukkek/aros — WIP roguelite rando; US MD5.
- https://github.com/LagoLunatic/DSVRandom — DS-only randomizer.
- https://vgmuseum.com/mrp/NewCV/end-aos2.htm, end-aos3.htm — ending requirements.
- https://gbarompatchercom.pages.dev/blog/gba-save-types-explained — secondary: AoS SRAM 32 KB.

**Unreachable:** tcrf.net (HTTP 526) and new.tcrf.net (DNS); romhacking.net forum thread 15727 (403); an otakon273 mirror of an rhdn readme (socket closed).
