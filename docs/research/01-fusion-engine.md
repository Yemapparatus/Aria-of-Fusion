# 01 - Metroid Fusion engine internals and RE resources

Research date: 2026-11-10. Target: Metroid Fusion (USA), game code `AMTE`, header title `METROID4USA`.
Tags: **VERIFIED** = read in a primary source this session (URL given), **LIKELY** = indirect evidence or consistent recollection, **UNVERIFIED** = from memory, not confirmed.

Address convention: the biosp4rk `mf-zm-info` data maps and the MARS patcher give ROM **file offsets** (for example `0x3C0030`). Add `0x08000000` for the bus address. The two match each other: MARS's `StartingItems` is `0x0828D2AC`, and the data map lists `sEquipment_Empty` at file offset `0x28D2AC`.

---

## Bottom line

- **The Fusion decomp exists and is active, but it is not a modding base yet.** `github.com/metroidret/mf` is MIT-licensed. It reports 3281/3607 functions decompiled (90.96%) and 85.28% of data out of blobs. It builds a matching **USA-only** ROM with agbcc. Commits were landing daily up to 2026-11-10. Its README says, quoted directly, "This decomp is not shiftable, don't use it as a base to work on anything." (VERIFIED)
- **The Zero Mission decomp is effectively complete.** `github.com/metroidret/mzm` is MIT-licensed, at 2718/2721 functions and 100% data, and builds US/EU/JP and beta ROMs. Its source tree mirrors Fusion's file for file (`samus.c`, `clipdata.c`, `projectile.c`, `sprite_util.c` and so on). The MARS randomizer team forked it as `mars-mzm-decomp`, so it is being used as a modding base. (VERIFIED)
- **Samus is a clean, table-driven module.** `src/samus.c` holds roughly 135 functions (ROM 0x08004D60 to about 0x0800C9E0). Two function-pointer tables indexed by `gSamusData.pose` (about 70 `SPOSE_*` poses) drive her logic and graphics. Her state lives in a few IWRAM structs at 0x03001244 to 0x0300134C. Her links to the rest of the engine are narrow: clipdata queries, the hazard query, the block-break call, a "new projectile" request byte, sound calls, DMA of her tiles in VBlank, and her OAM writes. (VERIFIED)
- **The sprite engine owns Samus-versus-enemy collision**, not Samus. `SpriteUtilSamusAndSpriteCollision` (0x08010220) reads Samus's draw-distance box and switches on each sprite's `samusCollision` (`SSC_*`, 30 values). Damage goes through `SpriteUtilTakeDamageFromSprite`, which subtracts from `gEquipment.currentEnergy` and requests `SPOSE_HURT_REQUEST`. Enemies take damage in `projectile.c` through 7 weakness flags. (VERIFIED)
- **World data tables have known ROM offsets** (from biosp4rk's data map). Door tables start at 0x3C0030, room entries at 0x3C2C4C, `sNavigationRoomHatchLockEvents` at 0x3C88F8, `sHatchLockEvents` at 0x3C8A5C, `sAreaConnections` at 0x3C8B90, `sElevatorRoomPairs` at 0x3C8BFC and `sEventBasedConnections` at 0x3C8C68. Story progress is a single **event counter** byte (`gEventCounter`, 0x03000B87, values 0 to 110). (VERIFIED)
- **Basic ROM and RAM facts:** 8 MiB ROM; the decomp pads it to 0x08800000. Save is 32 KiB SRAM using Nintendo's SRAM routines (`SRAM_V112`), with 3 slots of 0x1200 bytes plus backups, buffered in EWRAM at 0x02038000. 24 sprite slots, 16 projectile slots. MARS treats 0x0879ECC8 to the end of the 8 MiB ROM as free, plus 0x080F9A28 (+0x20318) after removing an unused audio sample, plus IWRAM 0x03005630 to 0x030079FF (0x23D0 bytes). (VERIFIED)
- **A mature Fusion randomizer stack already exists:** MARS. `mars-fusion-asm` is armips, GPLv3, about 1077 commits. `mars-patcher-py` is Python, GPLv3, on PyPI. Randovania lists Metroid Fusion as a supported game. It solves Fusion's linearity problems (event and story locks, security hatches, navigation locks, item/ability decoupling). It is the best reference for what has to be broken to make Fusion non-linear. (VERIFIED)
- **Editors and documentation:** MAGE 1.4.0 (C#/WinForms, MIT, US only, unmaintained) is the level editor. `biosp4rk/mf-zm-info` (YAML/JSON symbols extracted from both decomps, plus no$gba `.sym` files) feeds labk.org/maps. Data Crystal has an older but useful RAM map. (VERIFIED)

---

## 1. Decompilation and disassembly

### metroidret/mf (Metroid Fusion)
- URL: https://github.com/metroidret/mf. License: **MIT**. About 632 commits, 82 stars, 19 forks. (VERIFIED)
- Progress as stated in the README: functions **3281/3607 (90.96%)**; data not in blobs **0x5F3030/0x6F9D24 (85.28%)**. (VERIFIED)
- Activity: the latest commits are 2026-11-10 ("Ending cutscene functions part 1", "Update readme"). Earlier ones are 2026-10-31 (ARC SA-X bug documentation), 2026-10-28/29 (title intro), and 2026-10-25 (pause screen). The maintainers are biosp4rk, who merges PRs, and SpineSh4rk, who wrote many PRs. (VERIFIED, https://github.com/metroidret/mf/commits/main)
- Regions: only `us` builds (target `mf_us.gba`, `GAME_CODE = AMTE`, `GAME_TITLE = METROID4USA`). eu, jp, cn and eu_beta appear in the Makefile but are commented out. The README says debug builds are not supported yet. (VERIFIED, Makefile)
- Toolchain: **agbcc** (`CFLAGS = -Werror -O2 -mthumb-interwork -fhex-asm`; `src/dma.c` and `src/sram/*.c` use `-O1`), arm-none-eabi binutils (`as -mcpu=arm7tdmi`, `ld`, `objcopy`), Python 3 (`tools/extractor.py -r <region>` pulls data from a baserom named `mf_us_baserom.gba`), g++ for host tools, and gbafix. The ROM is produced by `objcopy -O binary --gap-fill 0xff --pad-to 0x08800000`, and `make check` compares it against `mf_us.sha1`. (VERIFIED, Makefile)
- Remaining asm: `asm/disasm_0x08056140.s`, `_0x08079afc`, `_0x0807e678`, `_0x080930C0`, `_0x08095e24` and `_0x0809deb4`, plus the startup and sound files (`crt0.s`, `intr_main.s`, `sound_code.s`, `audio_internal.s`, `syscalls.s`, `romheader.s`). The first disasm file holds 20 functions of the ending gunship sprite AI (`GunshipEnd*`). The other disasm files sit in the address range of menus, cutscenes and ending code, judging from the recent commit topics. That suggests the gameplay core (Samus, projectiles, clipdata, blocks, sprites util, scroll, connection) is already C. (VERIFIED for the first file and for the C status of those gameplay files; LIKELY for the rest)
- Shiftability: **not shiftable** per the README (VERIFIED). The linker script also pins many EWRAM and IWRAM symbols at fixed offsets (VERIFIED, linker.ld). With about 15% of data still in blobs, internal pointers inside those blobs would break if anything moved. (LIKELY)
- Bug-fix switch: the source carries `#ifdef BUGFIX` alternatives, for example in `ClipdataConvertToCollision`, `BlockUpdateMakeSolidBlock` and `SamusUpdateGraphics`. (VERIFIED)
- Directory layout: `asm/ docs/ include/{audio,constants,data,gba,menus,sprites_AI,sram,structs} sound/ src/{data,menus,sprites_AI,sram} tools/`. Also `database.json`, `linker.ld` and `charmap.txt`. `docs/` contains only `bugs_and_glitches.md` and `debug.md`. (VERIFIED)
- Forks to ignore: `CharlesAverill/mf` and `H-A-M-G-E-R/mf` are older snapshots or forks (one search snippet showed 42%). (LIKELY)

### metroidret/mzm (Zero Mission)
- URL: https://github.com/metroidret/mzm. **MIT**. About 1856 commits, 164 stars. Last commits 2026-11-10 ("asm-cleanup") and 2026-10-26. (VERIFIED)
- Functions 2718/2721 (99.89%); 3 are non-matching, listed in `docs/non_matching_functions.md`. Data 0x76B014/0x76B014 (100%). Builds us, eu, jp, us_beta and eu_beta; cn is not supported. There is a `DEBUG=1` build. (VERIFIED)
- The README does not mention shiftability either way (VERIFIED). With 100% of data symbolized it should be close to shiftable. The MARS team maintains a fork (`MetroidAdvRandomizerSystem/mars-mzm-decomp`) and the patcher's ZM support is "a work in progress", which suggests they build modified ROMs from it. (LIKELY)
- Shares the Fusion file layout, and the same struct and function names in most systems. It adds ZM-only files such as `complex_oam.c`, `transparency.c`, `time_attack.c` and `chozodia_escape.c`. (VERIFIED, tree listing)

---

## 2. Samus's implementation (Fusion)

**Files:** `src/samus.c` (about 246 KB of source), `include/samus.h`, `include/structs/samus.h`, `include/constants/samus.h`, data in `src/data/samus/*` and `src/data/samus_data.c`. (VERIFIED)

### State (IWRAM, U)
`include/structs/samus.h` (VERIFIED):
- `struct SamusData` (0x2C bytes) holds: `pose` (+0x01), `turning`, `forcedMovement`, `walljumpTimer`, `invincibilityTimer`, `speedboostingCounter`, `armCannonDirection`, `weaponHighlighted`, `newProjectile` (+0x09), `cooldownTimer`, `chargeBeamCounter`, `diagonalAim`, `direction` (u16, KEY_LEFT/KEY_RIGHT), `xPosition` and `yPosition` (u16 at +0x16 and +0x18, in sub-pixels), `xVelocity` and `yVelocity` (s16), `slopeType`, `standingStatus`, animation counters, `shooting`, and the `drawDistanceLeft/Top/Right/Bottom` hitbox (s16 at +0x24 to +0x2A).
- `gSamusData` is at **0x03001244**. Data Crystal places pose at 0x3001245, X at 0x300125A and Y at 0x300125C, which is consistent. (VERIFIED by cross-checking https://datacrystal.tcrf.net/wiki/Metroid_Fusion/RAM_map)
- `struct Equipment` (16 bytes) is at **0x03001310**. Fields: `currentEnergy`, `maxEnergy`, `currentMissiles`, `maxMissiles` (u16 each), `currentPowerBombs`, `maxPowerBombs`, `beamStatus`, `weaponsStatus`, `suitMiscStatus`, `securityHatchLevel`, `downloadedMaps`, `lowHealth` (u8 each). (VERIFIED)
- `struct SamusPhysics` holds acceleration and velocity caps (ground, mid-air, morphed) plus `slowed`. (VERIFIED)
- `struct SamusGraphicsInfo` holds the OAM frame pointer, body/legs/arm-cannon top and bottom graphics pointers plus lengths, arm cannon offsets, and the `unk_26` draw-order flags. (VERIFIED)
- Other globals Samus uses: `gSamusDataCopy`, `gSamusAnimationInfo`, `gSamusCollisionData`, `gSamusEnvironmentalEffects[]`, `gSamusPalette`, `gSamusPaletteLength`, `gPoseLock` (0x03001243), `gPreventMovementTimer`, `gPreviousXPosition/YPosition`, `gPrevious64Positions` (speed-booster echoes), `gButtonInput`, `gChangedInput`, `gButtonAssignments`, `gSubGameMode1`, `gArmCannonX/Y`, `gSaXData`/`gSaXPalette`, `gScreenShakeX`, `gEffectYPosition`, `gBg1X/YPosition`, `gDisableScrolling`. (VERIFIED)

**Ability flags** (`include/constants/samus.h`, VERIFIED):
- `beamStatus`: `BF_CHARGE_BEAM` 0x01, `BF_WIDE_BEAM` 0x02, `BF_PLASMA_BEAM` 0x04, `BF_WAVE_BEAM` 0x08, `BF_ICE_BEAM` 0x10.
- `weaponsStatus`: `MBF_MISSILES` 0x01, `MBF_SUPER_MISSILES` 0x02, `MBF_ICE_MISSILES` 0x04, `MBF_DIFFUSION_MISSILES` 0x08, `MBF_BOMBS` 0x10, `MBF_POWER_BOMBS` 0x20.
- `suitMiscStatus`: `SMF_HIGH_JUMP` 0x01, `SMF_SPEED_BOOSTER` 0x02, `SMF_SPACE_JUMP` 0x04, `SMF_SCREW_ATTACK` 0x08, `SMF_VARIA_SUIT` 0x10, `SMF_GRAVITY_SUIT` 0x20, `SMF_MORPH_BALL` 0x40, `SMF_SA_X_SUIT` 0x80.
- Starting values: energy 99, missiles 10, power bombs 10. Tank increments: +100 energy, +5 missiles, +2 power bombs. Caps: 2099 energy, 255 missiles, 254 power bombs. `ABILITY_COUNT_*` (in `constants/event.h`) lists the 18 abilities in story order.

### Per-frame flow
In `InGameHandler` (0x0800DD24, `src/in_game.c`), during `SUB_GAME_MODE_PLAYING` (VERIFIED):
1. `SamusUpdatePhysics()` (0x4E68) selects the physics constants and runs `SamusUpdate()`.
2. `SamusUpdateCollisionData()` (0x4FEC) runs.
3. Then, in order: `RoomUpdateAnimatedGraphicsAndPalette`, `SpriteUpdate`, `ScrollProcessGeneral`, `SamusCallUpdateGraphics`, `ProjectileUpdate`, `HudDraw`, `ParticleUpdate`, `ProjectileDrawAll_False`, `SpriteDrawAll`, `SamusDraw`, `ProjectileDrawAll_True`, `ResetFreeOam`, `RoomUpdate`, `SamusCallCheckPlayLowHealthSound`.

### Pose state machine
`SamusUpdate` (0x63F8) calls `sSamusPoseFunctionsPointers[gSamusData.pose]()` while `gPoseLock == 0`. The handler returns a new pose or `SPOSE_NONE`. If it returns `SPOSE_NONE`, `sSamusPoseGfxFunctionsPointers[pose]()` runs the animation. A new pose is applied through `SAMUS_SET_POSE` → `SamusSetPose` (0x8FA0), which hands off to `SamusSetMidAirPose`, `SamusSetLandingPose`, `SamusSetHurtPose`, `SamusSetKnockbackPose` and `SamusSetFrozenPose`. (VERIFIED)
- Poses include ledge grab and pull-up, wall jump, shinespark (`SPOSE_DELAY_BEFORE_SHINESPARKING`/`SHINESPARKING`/`DELAY_AFTER`), vertical and horizontal ladders, frozen, morph ball, and many story or cutscene poses (`SPOSE_ON_SAVE_PAD`, `SPOSE_ON_NAVIGATION_PAD`, `SPOSE_DOWNLOADING_ABILITY`, `SPOSE_BEING_RECHARGED`, `SPOSE_UNLOCKING_SECURITY`, `SPOSE_GRABBED_BY_ZAZABI/YAKUZA`, `SPOSE_HIT_BY_OMEGA_METROID`). (VERIFIED)
- Physics: `SamusApplyXAcceleration`, `SamusUpdateVelocityPosition` (0x9D78, terminal velocity and slopes), `SamusChangeVelocityOnSlope`. Positions are in sub-pixels. Data Crystal describes them as quarter pixels, so `SUB_PIXEL_RATIO` is 4 and a 16 px block is 64 units. (VERIFIED that positions are in quarter pixels; LIKELY for the macro values)

### Collision with the environment
Functions: `SamusCheckCollisions` (0xA054, the main resolver that picks a new pose), `SamusCheckCollisionAtPosition` (0xA4E0), `SamusCheckCollisionAbove` (0xA7B8), `SamusCheckWalkingSidesCollision` (0xA9FC), `SamusCheckStandingOnGroundCollision` (0xADCC), `SamusCheckLandingCollision` (0xAFA8), `SamusCheckJumpingCollision` (0xB224). They rely only on these engine calls (VERIFIED):
- `ClipdataProcessForSamus(y, x)` (0x08068B1C) returns a `CLIPDATA_TYPE_*` value, OR'd with `CLIPDATA_TYPE_SOLID_FLAG` when solid. It resolves slopes at sub-block precision.
- `ClipdataCheckCurrentAffectingAtPosition(y, x)` (0x08068E70) returns the movement behavior (ladder, elevator) and the hazard type.
- `ClipdataGetGroundEffect` (dust, water splashes).
- `BlockApplySpeedBoosterScrewAttackDamage` (0x0806B644), called from `SamusCheckScrewSpeedboosterAffectingEnvironment` (0x9F60).
- Hitbox offsets per pose come from `sSamusCollisionData` (file 0x28D794, 0x41 entries) and `sSamusCollisionOffsets` (0x28FCCC). (VERIFIED)

### Hazards
`SamusHazardDamage` (0x6290) drains 1 energy per tick (VERIFIED). The interval depends on suit:

| Suit | Acid | Lava | Heat / cold |
|---|---|---|---|
| None | every frame | every 1/30 s | every 0.15 s |
| Varia | every 1/60 s | every 1/15 s | immune |
| Gravity or SA-X | every 0.05 s | immune | immune |

Cold-knockback rooms add a knockback every 1.45 s. The hazard type itself comes from clipdata: water is a clip behavior, while heat, cold, lava and acid come from the room's `damagingEffect` and `gEffectYPosition`.

### Projectiles
Samus does not create projectiles herself. `SamusCheckNewProjectile` (0x5D44) writes the request into `gSamusData.newProjectile`, and `ProjectileUpdate` (`src/projectile.c`, around 0x0808116C onward) spawns it through `ProjectileInit` / `ProjectileInitSecondary`. Beams, missiles, bombs and power bombs are all entries in `gProjectileData[]`, which has **16 slots of 0x20 bytes at 0x03000960**. Per-type limits are `BEAM_LIMIT`, `MISSILE_LIMIT`, `BOMB_LIMIT` and `POWER_BOMB_LIMIT`. Graphics are loaded per owned beam and missile type by `ProjectileLoadBeamGraphics` and `ProjectileLoadMissileGraphics`. Projectiles break blocks through `ClipdataProcess` with a clipdata-affecting action (`gCurrentClipdataAffectingAction`, `CAA_*`). (VERIFIED: source plus the Data Crystal slot count)

### Graphics pipeline
- `SamusUpdateGraphics` (0xB478) runs once per frame. It picks body, legs and arm cannon animation frames by pose, aim and facing, then fills `gSamusGraphicsInfo` with pointers to uncompressed 4bpp tile strips and their lengths (`sSamusGfx_*`, for example 0x2B5058). It also builds the palette in `gSamusPalette`, in this priority order: death, invincibility flash, X absorption, environment, frozen, screw, saving, charge or speed boost, then suit (Fusion, Varia, Gravity, or SA-X). (VERIFIED)
- `TransferSamusGraphics(updatePalette)` (0x0800DF94) runs in VBlank and DMA3-copies six strips to fixed OBJ VRAM positions: `VRAM_OBJ_ADDR(0)`, `(20)`, `(32)`, `(52)`, `(64)` and `(96)`. That is the body top and bottom, the legs top and bottom, and the arm cannon top and bottom. It copies `gSamusPalette` to OBJ palette offset 0. SA-X uses `VRAM_OBJ_ADDR(512)` and `(544)` and OBJ palette +0x100. (VERIFIED)
- I infer the units are tiles, so this would be the first 4 rows of a 32-tile-wide 2D OBJ layout, about 128 tiles (4 KiB) of OBJ VRAM. (LIKELY)
- `SamusDraw` (0x0800C594) writes OAM into the `gOamData` shadow buffer (0x03000DE8). It writes environment effects, the arm cannon (behind or in front), body and legs, then up to 64 speed-booster echoes, and caps `gNextOamSlot` at 106. VBlank DMA-copies `gOamData` to OAM. (VERIFIED)

### How self-contained is Samus?
The core logic touches the outside world only through these points (VERIFIED from the include list and external calls):
- **Input:** `gButtonInput`, `gChangedInput`.
- **Clipdata:** 3 functions. They depend on `gBackgroundsData.pClipDecomp`, the clip tables, `gClipdataCodePointer` (a routine copied to RAM), hatch states, and room `damagingEffect`.
- **Block breaking:** 1 call.
- **Sound:** `SoundPlay`, `SoundStop`, `unk_3b78`.
- **Projectile request:** the `newProjectile` byte.
- **Draw:** writes to `gOamData`, plus the VBlank DMA from `gSamusGraphicsInfo`.
- **Game-mode flags:** `gSubGameMode1`, `gPoseLock`, `gDisableScrolling`, `gSaXData`.

Pickups, doors and transitions are checked outside `samus.c`. `BgClipCheckTouchingTransitionOrTank` (0x0806C138) checks transitions and tanks, then calls `ConnectionCheckEnterDoor` (0x08069184). The camera reads `gSamusData` position, direction and pose. Hurting Samus is driven by the sprite system: it writes `gEquipment.currentEnergy` and calls `SAMUS_SET_POSE(SPOSE_HURT_REQUEST/KNOCKBACK_REQUEST)`.

So transplanting Samus means bringing along `samus.c`, `projectile.c` (plus the power bomb and particle code), her data (`src/data/samus/*`, projectile data), and an adapter layer. The adapter must provide the 3 clipdata queries, the block-break call, a sound shim, a sprite-collision pass, and the VBlank tile DMA. (Assessment)

---

## 3. Engine systems a foreign character must interact with

### Sprites (enemies)
- `gSpriteData[24]`: 24 slots of 0x38 bytes at 0x03000140. `struct SpriteData` fields: `status` (u16 `SPRITE_STATUS_*`), `yPosition`, `xPosition`, `hitboxTop/Bottom/Left/Right`, `health`, `pOam`, `spriteId`, `roomSlot`, `pose`, `samusCollision`, `ignoreSamusCollisionTimer`, `freezeTimer`, `properties` (`SP_*`, where `SP_SECONDARY_SPRITE` is 0x80 and `SP_IMMUNE_TO_PROJECTILES` 0x40), `invincibilityStunFlashTimer` and `work0..4`. (VERIFIED)
- There are 207 primary and 130 secondary sprite IDs. AI code lives in `src/sprites_AI/*.c`, about 100 files including `save_pad.c`, `recharge_pad.c`, `navigation_pad.c`, `security_pad.c`, `data_pad.c`, `elevator_pad.c`, `core_x.c`, `x_parasite.c` and `sa_x*.c`. (VERIFIED)
- Stats tables:
  - `sPrimarySpriteStats[207][7]` at file 0x2E4D4C. Columns: spawn health, damage, suit reduction type (`SDRT_*`), weaknesses, health-X probability, missile-X probability, red-X probability. Example: Hornoad = {4, 15, SDRT_80_10|debris, beam/missile/PB/speed-screw/freeze, 823, 200, 1}.
  - `sSecondarySpriteStats[130][4]` at 0x2E589E.
  - `sSuitDamageReductionPercent` at 0x2E493C, with Power/Varia/Gravity tenths per SDRT.
  - Enemies drop X parasites rather than pickups.
  (VERIFIED)
- Weakness flags: `WEAKNESS_CHARGE_BEAM` 0x01, `BEAM_BOMBS` 0x02, `SUPER_MISSILES` 0x04, `MISSILES` 0x08, `POWER_BOMB` 0x10, `SPEEDBOOSTER_SCREW_ATTACK` 0x20, `CAN_BE_FROZEN` 0x40. (VERIFIED)
- Enemy damage path: `ProjectileCheckHittingSprite` (0x08082888) builds a draw-order list and AABB-tests every live projectile. It then dispatches on projectile type to `Projectile*HitSprite`, which checks `ProjectileGetSpriteWeakness` and calls `ProjecileDealDamage` (spelled that way in the source, 0x080835F8), or an ice/freeze variant. Damage values include normal beam 2, charged 10, wide 3/15, plasma 3/9, wave 3/9, missile 10, super 30, power bomb 50. Screw attack kills instantly. The same function handles Samus contact damage (`ProjectileContactDamageHitSprite`) for screw attack, speed booster and pseudo-screw. (VERIFIED)
- Samus-versus-sprite: `SpriteUtilSamusAndSpriteCollision` (0x08010220, 0xE38 bytes) is described in Bottom line. Frozen sprites act as platforms. Damage flows through `SpriteUtilTakeDamageFromSprite` (0x0800FE18), with special handlers for the SA-X beam, Zazabi, Yakuza and Omega Metroid. (VERIFIED)

### Rooms, tilemaps, clipdata
- `struct RoomEntryRom` holds: tileset, bg0..bg3 properties, pointers to BG0/BG1/BG2/clip/BG3 data, transparency, three sprite-data pointers with spritesets and the events that switch them (`firstSpritesetEvent`, `secondSpritesetEvent`), map X/Y, `effect`, `effectY` and `musicTrack`. (VERIFIED, `include/structs/room.h`)
- Decompressed maps sit at fixed EWRAM addresses: clipdata at 0x02026000, BG0 at 0x02029000, BG1 at 0x0202C000, BG2 at 0x0202F000, BG3 at 0x02032000. (VERIFIED, linker.ld)
- Clipdata lookup: each block has a u16 clip value. If `CLIPDATA_TILEMAP_FLAG` is set, the value indexes the common tilemap tables. Otherwise it is mapped through per-tileset tables to a **collision type** and a **behavior**. (VERIFIED, `src/clipdata.c`)
  - Collision types: SOLID, AIR, PASS_THROUGH_BOTTOM, 6 slope kinds, ENEMY_ONLY, STOP_ENEMY, TANK, DOOR.
  - Behaviors: water, wet/dusty/bubbly ground, wall and ceiling ladders, elevator up/down, shot/bomb/missile/power-bomb/speed-booster/screw/crumble blocks, and doors in five colors × 6 slots.
  - Tables: `sClipdataCollisionTypes` at 0x3F0834, `sClipdataBehaviorTypes` at 0x3F11E8, tilemap-type tables at 0x3BE3A0 and 0x3BF5C0. (VERIFIED, data map)
- Blocks (`src/block.c`): `BlockCheckClipdataAction` (0x0806ACBC) uses `sBlockBehaviors` and `sBlockWeaknesses` (file 0x3C9374) to decide destruction. Blocks have three life types: reform, no-reform and bomb-chain. Destroyed never-reform blocks are saved per area in `gNeverReformBlocks` (room, x, y). Crumble blocks are handled in `bg_clip.c`. (VERIFIED)
- Hatches: `gHatchData[6]` bitfields hold `exists`, `facingRight`, `lockType`, `state`, `locked`, x and y. `BgClipCheckProjectileHitHatch` (0x0806CB44) opens a closed, unlocked hatch hit by **any** projectile when `lockType <= gEquipment.securityHatchLevel`. Lock types are `HATCH_LOCK_GRAY` 0, `LEVEL_1..4` 1-4, `CAN_LOCK` 5 and `OPEN` 6. Fusion hatches are security-level based rather than weapon-colour based. Door collision resolves to air when the hatch state is OPENED. (VERIFIED)
- Tanks: these are clipdata blocks. `BgClipCheckTouchingTransitionOrTank` applies them (the tile must also be visited on the minimap). Collected tanks are stored per area in `gCollectedTanks`. Major abilities come from data rooms (`data_pad.c`) and Core-X bosses (`SSC_CORE_X_ABILITY`), not from blocks. (VERIFIED)

### Camera
`src/scroll.c`: `ScrollProcessGeneral` (0x08069ED0) uses per-room scroll rectangles from `sAreaScrollPointers[area]`. Each record is a room ID, a count, then block bounds; up to 2 can be active at once. The camera follows `gSamusData` position, uses `direction` for look-ahead and pose for elevators and ladders, and moves `gBg1X/YPosition` at no more than 0.75 block per frame. (VERIFIED)

### HUD
`src/hud.c` and `hud_generic.c`, with `HudDraw()` called each frame. It reads `gEquipment`. (VERIFIED that the files and the call exist; HUD internals were not studied.)

### Save, recharge and navigation rooms
These are sprites (`save_pad.c`, `recharge_pad.c`, `navigation_pad.c`, `security_pad.c`) that put Samus into dedicated poses (`SPOSE_ON_SAVE_PAD`, `SPOSE_BEING_RECHARGED`, `SPOSE_UNLOCKING_SECURITY` and so on). The pads assume Samus's pose set. (VERIFIED for file and pose names; the coupling is an inference)

---

## 4. World structure and story gating

- Areas: `AREA_MAIN_DECK` 0, then `AREA_SECTOR_1`..`6` (1-6), and test areas 7-9. Data Crystal's naming: 1 SRX, 2 TRO, 3 PYR, 4 AQA, 5 ARC, 6 NOC. (VERIFIED, `include/constants/connection.h` and Data Crystal)
- Room counts (`s*RoomEntries` sizes): Main Deck 87, S1 54, S2 61, S3 39, S4 48, S5 52, S6 41. That is **382 rooms** plus test rooms. Door counts: MD 206, S1 116, S2 147, S3 91, S4 119, S5 125, S6 94. (VERIFIED, data.yml)
- `struct Door` (11 bytes): `type`, `srcRoom`, `xStart`, `xEnd`, `yStart`, `yEnd`, `dstDoor`, then `xExit` and `yExit` (s8). (VERIFIED)
  - The low nibble of `type` is `DOOR_TYPE_AREA_CONNECTION` 1, `NO_HATCH` 2, `OPEN_HATCH` 3 or `HATCH_CAN_LOCK` 4.
  - Flags: `DOOR_TYPE_NORMAL` 0x10, `LOAD_EVENT_BASED_ROOM` 0x20, `DISPLAY_LOCATION_NAME` 0x40.
  - Doors link door to door within an area (`sAreaDoorPointers[area]`).
- Cross-area moves (elevators):
  - `sAreaConnections[36][3]` = {srcArea, srcDoor, dstArea}, at 0x3C8B90 and terminated by 0xFF.
  - `sEventBasedConnections[60][4]` = {area, srcDoor, event, dstDoor}, at 0x3C8C68. It is scanned backwards, and the first entry with `gEventCounter >= event` wins.
  - `sElevatorRoomPairs[11]` at 0x3C8BFC.
  - `sElevatorDisabledEvents[4]` at 0x3C8C28 (event windows during which elevators are off).
  (VERIFIED)
- Story gating:
  - The event counter `gEventCounter` (0x03000B87) runs linearly from 0 to 110 (`EVENT_END`). Examples: 10 morph ball recovered, 19 security level 1 unlocked, 70 power outage, 102 SA-X defeated, 109 escaped on ship. (VERIFIED, `include/constants/event.h`)
  - Navigation rooms advance it.
  - `sNavigationRoomHatchLockEvents[89]` (0x3C88F8) has one bit per left/right hatch of each of 11 navigation rooms, per event.
  - `sHatchLockEvents[75]` (0x3C8A5C) = {event, area, room, hatch0..5 bits}.
  - Room spritesets also switch on events.
  - The MARS patcher rewrites hatch lock events and changes the count from 0x4B to 0xF. (VERIFIED)
- Security: `gEquipment.securityHatchLevel` is raised by security pads (events 19, 35, 55, 83). The value 0xFF is used during the power outage, which is why the source returns early when `> 4`. (VERIFIED: the `>4` check and events. LIKELY: the meaning of 0xFF)
- Map coordinates per room (`mapX`, `mapY`) feed the minimap. Downloaded maps are a bitfield in `gEquipment.downloadedMaps`. (VERIFIED)

---

## 5. Memory and ROM facts

| Item | Value | Status |
|---|---|---|
| ROM size | 8 MiB (MARS rejects anything other than 0x800000; the decomp pads to 0x08800000) | VERIFIED |
| Header | title `METROID4USA`, code `AMTE`, maker `01`, revision 00 | VERIFIED |
| Entry | `_start` at 0x080000C0 (crt0.s): IRQ stack 0x03007FA0, user stack 0x03007E60, stores `InterruptCode` in `gInterruptCodePointer` (0x03007FFC), calls `AgbMain` | VERIFIED |
| Main loop | `AgbMain` (0x08000230): `InitializeGame()`, then per frame `UpdateAudio`, `UpdateInput`, `SoftresetCheck`, frame counters, `switch(gMainGameMode)` (title, file select, in-game, map screen, cutscene, SA-X close-up, game over, ending, credits, demo, ...), then `SYSCALL(2)` VBlankIntrWait until `gVBlankRequestFlag` | VERIFIED |
| Interrupts | VBlank, HBlank and VCount callbacks (`CallbackSetVBlank/HBlank/VCount`, 0x08000B88 and nearby). In-game VBlank = `VBlankCodeInGame` (OAM DMA, Samus graphics, haze, BG scroll) | VERIFIED |
| Sound engine | MP2K-family sequencer (VOICE/TEMPO/... command set, 8 music players, DirectSound plus PSG, code buffers `gSoundCodeA/B/C` in IWRAM 0x0300343C-0x03003D5C), with renamed or non-standard internals rather than the stock `m4a*` library | LIKELY |
| Save | 32 KiB SRAM (Nintendo `SramWrite`/`SramWriteChecked`, version string `SRAM_V112`). 3 slots of 0x1200 bytes, each with a backup copy, plus header 0x80×2 and extra regions. EWRAM mirror at 0x02038000-0x0203FFFF. `struct SaveFile` is still `u8 todo[0x1200]` in the decomp, so the field layout is **not documented** | VERIFIED |
| IWRAM | Fixed layout 0x03000000-0x030055F0: flags, I/O shadows, sprite data, OAM buffer, Samus, sound, tracks. MARS uses **0x03005630-0x030079FF (0x23D0 bytes) as free IWRAM** | VERIFIED |
| EWRAM | Sprite gfx backups 0x0201C000/0x02020000, decompressed maps 0x02026000-0x02033FFF, palettes 0x02035400/0x02035600, never-reform and explored-map buffers 0x02036000-0x02037FFF, SRAM mirror 0x02038000+. The region below 0x0201C000 is only partly documented (Data Crystal lists BG2 data at 0x02010000), so free EWRAM is **unknown** | VERIFIED (map), unknown (free space) |
| Free ROM | Vanilla data ends at 0x0879ECC8, so about 388 KiB is free up to 0x08800000. MARS also reclaims 0x080F9A28-0x08119D40 (an unused audio sample, 0x20318 bytes). MARS reserves 0x087D0000-0x087F0000 for the patcher, credits music at 0x087F0000, and a pointer table at 0x087FF000 | VERIFIED |
| Expansion | The GBA allows up to 32 MiB, and the decomp's linker declares `rom` LENGTH 32M. Expanding Fusion past 8 MiB with a ROM hack is not documented here | LIKELY |
| Key IWRAM vars | `gCurrentArea` 0x0300002C, `gCurrentRoom` 0x0300002D, last door 0x0300002E, `gEventCounter` 0x03000B87, `gEquipment` 0x03001310, `gSamusData` 0x03001244, sprites 0x03000140, projectiles 0x03000960, game mode 0x03000BDE | VERIFIED (Data Crystal) |

---

## 6. Editors, documentation, existing hacks

- **MAGE** (Metroid Advance Game Editor, by biospark): C#/.NET WinForms, **US versions only**.
  - Edits rooms, tilesets, tile tables, palettes, animations, sprites and spritesets, area/event connections, hatch lock events, scrolls, minimap, text, weapons, physics, demos, and has a "test room" option.
  - Last binary is 1.4.0. Source: https://github.com/biosp4rk/mage-old (MIT). The author says no new features will be added; a WPF rewrite was mentioned but was not found.
  - A forum post says biospark no longer maintains it.
  (VERIFIED: gamebrew, the GitHub README, and a metroidconstruction thread seen as a search snippet)
- **biosp4rk/mf-zm-info**: https://github.com/biosp4rk/mf-zm-info, about 430 commits, updated 2026-10.
  - YAML (`yaml/mf/{code,data,enums,ram,structs,typedefs,unions,refs}`) extracted from both decomps, with addresses keyed by region (U/E/J/C) and source location.
  - Also JSON, no$gba `.sym` files, and tools (`region_find.py`, `compress.py`, dumpers).
  - It feeds **labk.org/maps**; that app's source is https://github.com/biosp4rk/maps (BSD-3).
  - Note: `ram/ewram.yml` is sparse.
  - License was not visible. (VERIFIED)
- **Data Crystal**: https://datacrystal.tcrf.net/wiki/Metroid_Fusion/RAM_map (RAM map; also has a ROM map page and text table). (VERIFIED)
- **MARS (Metroid Advance Randomizer System)**: the org at https://github.com/MetroidAdvRandomizerSystem.
  - `mars-fusion-asm` uses armips plus FLIPS; input is `metroid4.gba`, output `bin/m4rs.gba`.
  - Its patch groups are `src/{a11y,consistency,nonlinear,optimization,physics,qol,randomizer}`. Examples: `nonlinear/story-flags.s`, `security-unlock.s`, `room-states.s`, `split-suits.s`, `beam-stacking.s`, `major-completion.s`, `randomizer/start-location.s`, `hatch-fixes.s`, `open-escape.s`.
  - `mars-patcher-py` (on PyPI as `mars-patcher`) has modules `mf/connections.py`, `door_locks.py`, `item_patcher.py`, `locations.py`, `starting.py`, `random_enemies.py` and `random_palettes.py`.
  - Licenses: GPLv3 code, CC-BY-SA-4.0 graphics. Randovania lists Metroid Fusion among its games.
  (VERIFIED)
- **MFOR** (Metroid Fusion Open Randomizer, Kazuto, February 2024, Windows CLI; community decompilation at git.tilde.town/magical/OpenMFOR) is an older Fusion randomizer. (VERIFIED from search snippets only)
- Assembler of choice in this scene: **armips** (https://github.com/Kingcom/armips). ZMHT (https://github.com/Ckosmick/ZMHT) is a modular armips base, but for ZM. (VERIFIED from search snippets)

---

## What this means for the project

**What we can reuse**
1. The **mf decomp as a reference spec** for every system: names, structs, constants and addresses. It is MIT, so code and knowledge can be copied with attribution. For Samus-in-Aria we can compile `samus.c`, `projectile.c` and the related files ourselves with agbcc or modern gcc into a blob placed in Aria's free space. That works even though mf is not shiftable, because we would extract the C, not relink the Fusion ROM.
2. **mzm as a fallback source of Samus code.** It is 100% decompiled and probably close to shiftable. ZM Samus is not "Fusion Samus", but its physics and pose code are near-identical in structure, and it could fill gaps where mf still has asm. That case is unlikely for Samus, since `samus.c` is fully C.
3. **mf-zm-info YAML** for machine-readable addresses (offsets for the US ROM) to drive our patcher and linker scripts for the "Soma in Fusion" side.
4. **MARS** (GPLv3) for Fusion de-linearization. Its asm and the patcher data show exactly which story locks, event checks and hatch locks must be neutralized, and where they reserve space (0x087D0000 and later, 0x087FF000 pointer table). Choose deliberately whether we build on MARS (GPL obligations) or re-derive from the decomp.

**Hard problems**
- **Transplanting Samus into Aria** needs these shims:
  - Clipdata emulation: answer `ClipdataProcessForSamus` and `ClipdataCheckCurrentAffectingAtPosition` from Aria's collision data, including slopes and the four slope geometries.
  - Block breaking.
  - Damage in both directions: Aria enemies must hit Samus through `currentEnergy` and the hurt pose; Samus projectiles must hit Aria enemies, so `ProjectileCheckHittingSprite` must be rewritten against Aria's entity list.
  - OBJ VRAM and palette space: Samus needs about 128 tiles at fixed positions plus OBJ palette row 0 (likely more rows for beams and effects), which conflicts with Aria's OAM and VRAM allocation.
  - IWRAM: Samus and projectile state live at fixed IWRAM addresses.
  - The sound engine differs; Fusion's MP2K variant will not match Aria's.
  - The camera: Aria's camera must follow her position.
- **Coordinate units:** Fusion uses quarter-pixel (64 per block) u16 positions, so the room size limit is about 1024 blocks. Aria's units must be bridged.
- **Fusion's world is event-locked:** linear `gEventCounter`, navigation hatch locks, event-based connections, elevator disable windows, and spriteset switches by event. Randomizing Fusion needs MARS-style patches, or our own equivalent.
- **Item model mismatch:** Fusion abilities come from bosses and data rooms (events), not from blocks, and only tanks are block items. MARS already converted majors into tank-like pickups (`tank-majors.s`, `major-tanks.gfx`).
- **The save format is not documented** in the decomp (`todo[0x1200]`). Any new persistent state (cross-game inventory) needs reverse-engineering, or our own SRAM region. Free SRAM space is unknown.
- **The mf decomp is not shiftable today.** Adding Soma code to Fusion means either patching the vanilla ROM (armips into free space, the MARS approach) or waiting or helping until mf reaches 100% data.

**Recommended next steps**
1. A tooling agent should install arm-none-eabi binutils, agbcc and armips. Build `metroidret/mf` and `metroidret/mzm` against the lead's ROMs, after confirming the lead owns a USA Fusion dump, and verify the SHA1s. This gives symbols and a `.map` file.
2. Spike: compile `samus.c` plus dependencies standalone with stub shims (clipdata, sound, OAM), running in a minimal GBA test harness under mGBA, to measure code and data size and the RAM footprint.
3. Measure free EWRAM, IWRAM and SRAM empirically in mGBA (memory watch over a full playthrough save) instead of trusting the incomplete maps.
4. Study MARS's `nonlinear/` patches and `mars-patcher-py/mf/{connections,door_locks}.py` before designing the Fusion side of the randomizer.

---

## Open questions
- Exact OBJ mapping mode (1D or 2D) and the units of `VRAM_OBJ_ADDR`. Check `include/gba.h` / `macros.h` and `init_game.c` (DISPCNT).
- Full list and purpose of the functions still in asm (5 disasm files besides the gunship one). Read them or `database.json`.
- `SaveFile` field layout, and whether any of the 32 KiB SRAM is unused. Approach: diff saves in mGBA, read `sram_misc.c`, and read MZM's `save_file.c` by analogy.
- Free EWRAM ranges. Approach: run-time watch, or the decomp's `.map` once built.
- Whether the sound engine is close enough to stock MP2K for existing tools (Sappy-style rippers, agbplay). Read `asm/sound_code.s` and compare with known m4a.
- Whether mzm is actually shiftable, meaning whether it builds with code inserted. Test by building with a dummy function added and running the ROM.
- Mid-2026 status of MAGE's WPF rewrite; none was found.
- The license of mf-zm-info, which was not visible.

## Sources
- https://github.com/metroidret/mf : README (progress, not-shiftable warning, toolchain), tree, commits list (activity to 2026-11-10).
- https://raw.githubusercontent.com/metroidret/mf/main/Makefile : agbcc flags, region `us`, AMTE, pad to 0x08800000, sha1 check.
- https://raw.githubusercontent.com/metroidret/mf/main/linker.ld : memory regions, fixed EWRAM/IWRAM symbols, remaining disasm objects.
- https://github.com/metroidret/mf/tree/main/asm and https://raw.githubusercontent.com/metroidret/mf/main/asm/disasm_0x08056140.s : remaining asm; the gunship ending AI.
- https://raw.githubusercontent.com/metroidret/mf/main/asm/crt0.s : entry point and stacks.
- https://raw.githubusercontent.com/metroidret/mf/main/src/agbmain.c : main loop and game modes.
- https://raw.githubusercontent.com/metroidret/mf/main/src/callbacks.c : interrupt callbacks.
- https://raw.githubusercontent.com/metroidret/mf/main/src/in_game.c : per-frame order, VBlank, `TransferSamusGraphics`.
- https://raw.githubusercontent.com/metroidret/mf/main/src/samus.c : the Samus pose machine, collision, hazards, graphics, draw.
- https://raw.githubusercontent.com/metroidret/mf/main/include/structs/samus.h : Samus structs.
- https://raw.githubusercontent.com/metroidret/mf/main/include/constants/samus.h : ability flags and limits.
- https://raw.githubusercontent.com/metroidret/mf/main/src/projectile.c : projectile system, weakness checks, damage values.
- https://raw.githubusercontent.com/metroidret/mf/main/src/sprite_util.c : Samus-sprite collision and damage to Samus.
- https://raw.githubusercontent.com/metroidret/mf/main/include/structs/sprite.h and https://raw.githubusercontent.com/metroidret/mf/main/include/constants/sprite.h : sprite struct, `SSC_*`, weakness flags.
- https://raw.githubusercontent.com/metroidret/mf/main/src/data/sprite_data.c : sprite stats columns and suit reduction.
- https://raw.githubusercontent.com/metroidret/mf/main/src/clipdata.c : clipdata lookup, collision and behavior types, hazards.
- https://raw.githubusercontent.com/metroidret/mf/main/src/block.c : breakable blocks.
- https://raw.githubusercontent.com/metroidret/mf/main/src/bg_clip.c : hatches, tanks, transitions.
- https://raw.githubusercontent.com/metroidret/mf/main/src/connection.c and https://raw.githubusercontent.com/metroidret/mf/main/include/structs/connection.h and https://raw.githubusercontent.com/metroidret/mf/main/include/constants/connection.h : doors, area connections, hatch lock structs, area, door type and lock enums.
- https://raw.githubusercontent.com/metroidret/mf/main/src/data/connection_data.c : connection tables in C.
- https://raw.githubusercontent.com/metroidret/mf/main/src/data/rooms_data.c : door tables and data style (C plus INCBIN).
- https://raw.githubusercontent.com/metroidret/mf/main/include/constants/event.h : full event list (0-110), navigation conversations, ability order.
- https://raw.githubusercontent.com/metroidret/mf/main/include/structs/room.h : RoomEntry and RoomEntryRom.
- https://raw.githubusercontent.com/metroidret/mf/main/src/scroll.c : camera.
- https://raw.githubusercontent.com/metroidret/mf/main/src/audio.c : sound engine style.
- https://raw.githubusercontent.com/metroidret/mf/main/src/sram/sram.c and https://raw.githubusercontent.com/metroidret/mf/main/include/structs/save_file.h : SRAM routines; `SaveFile` is not decoded.
- https://github.com/metroidret/mzm , https://raw.githubusercontent.com/metroidret/mzm/main/README.md , https://github.com/metroidret/mzm/commits/main : ZM decomp status.
- https://github.com/MetroidAdvRandomizerSystem/mars-mzm-decomp : MARS fork of mzm.
- https://datacrystal.tcrf.net/wiki/Metroid_Fusion/RAM_map : RAM addresses, SRAM mirror layout, slot counts.
- https://github.com/biosp4rk?tab=repositories : the biosp4rk repo list.
- https://github.com/biosp4rk/mf-zm-info , https://raw.githubusercontent.com/biosp4rk/mf-zm-info/main/yaml/mf/data/data.yml , https://raw.githubusercontent.com/biosp4rk/mf-zm-info/main/yaml/mf/ram/ewram.yml : machine-readable symbols and the ROM offsets used above.
- https://github.com/biosp4rk/maps : source of the labk.org/maps viewer.
- https://github.com/biosp4rk/mage-old : MAGE 1.4.0 source (MIT).
- https://gamebrew.org/wiki/Metroid_Advance_Game_Editor_-_MAGE_GBA : MAGE features and version history.
- https://github.com/MetroidAdvRandomizerSystem/mars-fusion-asm and https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-fusion-asm/main/src/main.s : MARS Fusion asm, free-space map.
- https://github.com/MetroidAdvRandomizerSystem/mars-patcher-py , https://raw.githubusercontent.com/MetroidAdvRandomizerSystem/mars-patcher-py/main/src/mars_patcher/rom.py , `.../mf/constants/game_data.py` , `.../mf/constants/reserved_space.py` : patcher ROM checks, addresses, reserved space.
- https://randovania.org/games : Randovania lists Metroid Fusion.
- https://metroidconstruction.com/resource.php?id=714 (search snippet) : MFOR.

Unreachable: https://metroidconstruction.com/resource.php?id=90 (HTTP 403). The labk.org/maps app itself was not read; its data was read from mf-zm-info instead.
