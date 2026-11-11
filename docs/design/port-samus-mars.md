# Samus under MARS: census of what MARS changes about her

Status (2026-11-11, one-hour push): static census done; independently verified the same day (section 8: two facts
corrected, one Samus patch file added, the samus-proto MARS run repeated in the emulator). This answers architecture AD-12
"MARS parity" and review-samus-in-aria required change 3: list every MARS patch that touches Samus, say what RAM it
uses beyond vanilla, and fix MARS's equipment layout as the single source of truth for her equipment.

Source read: `ref/mars-fusion-asm` at commit 32a9896 (the source of the 0.14.1 release base patch we build on), with
the release flags. Vanilla: `ref/mf` (decomp names, `linker.ld` RAM map) and MARS's own `mf_u.sym`. Addresses are
vanilla Fusion (USA) bus addresses. Addresses inside MARS's free space exist only in the MARS-patched ROM and are
marked **MARS address**. Tags: **VERIFIED** (read or measured here, method named), **INFERRED**, **ASSUMED**.

Evidence: `tools/spikes/samus-mars/census.py` (README beside it). Output in `build/samus-mars/` (`census.json`,
`census.txt`, `samus-sites.md`, the per-file site list this document summarises).

## 1. Answer in short

- MARS touches Samus, or the RAM her pickups write, in **29 source files** (28 assembled in the release;
  `nerf-geron-weakness.s` is optional and off; `qol/fast-elevators.s` was missed by the first census and added by
  the verification, section 3.2). Most are hooks of a few bytes into vanilla Samus, projectile, HUD, pause
  and save code that branch to new routines in MARS's free space. Four are large rewrites in place: beam
  initialisation and beam/missile hit code (`beam-stacking.s`, `missile-stacking.s`), hazard damage
  (`split-suits.s`), and the pause status screen turned into an item on/off menu (`item-select.s`).
- **Her equipment has two copies under MARS.** `gEquipment` (0x03001310, 16 bytes, vanilla layout, unchanged) holds
  what is *enabled*; MARS's `PermanentUpgrades` (0x0300003B, 4 bytes) holds what she *owns*. Pickups set both; the
  status screen toggles the gEquipment bits within what PermanentUpgrades allows. Both must travel with her.
- **MARS's new IWRAM is small**: 4 bytes plus a 0x60-byte HUD buffer for her (0x03005730-0x03005793), plus the
  repurposed 0x0300003B (4 bytes) and 0x03000001 (1 byte). The rest of MARS's state that matters to her is in
  vanilla locations it repacks: `MiscProgress` 0x030006AC (16 bytes) and the collected-item bit array at 0x02037200.
- **Pickups are the part that cannot run in Aria as is.** MARS's `ObtainUpgrade` ends by setting `LastAbility` for
  Fusion's message banner, and tank pickups run through Fusion's room, minimap, music and time-stop code. Weapon,
  movement and damage code is self-contained apart from Fusion clipdata, sound, particle and sprite calls, which
  option (d) of the Samus port already has to divert.
- **Seed-gated abilities**: instant morph, the R-button weapon toggle, the missile limit, hazard damage per second and
  the forced excess-health display read bytes the per-seed patcher writes (reserved pointers at 0x087FF000-0x087FF04F,
  MARS addresses). They must be read from the Fusion ROM, not copied.

## 2. Census method and totals

VERIFIED by running `census.py --samus` (prints addresses and counts only):

| Measure | Value |
|---|---|
| `.org` lines in the included source | 960; 834 resolved ROM sites assembled with the release flags; 80 unresolved (room data, `readptr` forms; in Samus files only 3 pause OAM entries in `menu-edits.s`) |
| Bytes that differ, vanilla to MARS base ROM | 356,855 in 1,384 runs (runs closer than 8 bytes merged) |
| inside resolved `.org` sites | 71,195 |
| inside MARS's free regions (DataFreeSpace 0x080F9A28+0x20318, end-of-file space 0x0879ECC8-0x087CFFFF, credits music, reserved pointers) | 137,912 (130,439 in DataFreeSpace) |
| inside vanilla space MARS frees with `.defineregion` and reuses for autoregions | 44,185 (`skip-intro.s` 23,547; `menu-edits.s` 13,325; `beam-stacking.s` 4,076; `room-edits.s` 3,237) |
| after a site that has no `.area` (heuristic attribution) | 1,331 |
| unexplained | 102,232 in 196 runs: all but 8 runs are graphics, tile maps and room data (`CommonBGGfx`, `BGMap_*`, tilesets) written by `.incbin`/data files the parser does not size |

The release is the **non-debug** build (VERIFIED: none of `debug.s`'s 14 sites differ from vanilla; `item-select.s`,
which is assembled only when DEBUG is 0, differs at all its sites).

Unexplained runs inside code (below 0x080F9A28): 8 runs, 761 bytes. Seven sit just past a site in the same function
(`bosses.s` at 0x08025C52, 0x08045474, 0x080635DA; `tank-majors.s` 0x0806C3CE; `less-map-info.s` 0x08075F40;
debug-menu sites of `security-unlock.s`) and are the parser's sizing limit (INFERRED). One is not in the source:
**0x08005733, one byte in `SamusUpdateEnvironmentEffects`**, which turns the store of an incremented byte at
0x030012F4 (vanilla `gSamusEnvironmentalEffects`, MARS `SamusTimers`, +4) into a register move (VERIFIED by
disassembling both ROMs; no `.org` in the source covers it, grep). The release patch may contain a change not at
commit 32a9896. Any port must take it from the ROM, not the source.
Its effect (INFERRED, verification: disassembly of both ROMs read against `ref/mf/src/samus.c`
`SamusUpdateEnvironmentEffect`): vanilla `strb r0, [r1, #4]` becomes `movs r0, r1`, so
`gSamusEnvironmentalEffects[0].timer1` no longer counts up while her head is in water; the count must pass 0xDB
(about 220 frames) before `ENV_REQUEST_BREATHING_BUBBLES` is made, so **under MARS she never makes breathing bubbles
under water**. Cosmetic. Not seen in an emulator.

## 3. The patches that touch Samus

"Sites" are vanilla address ranges (start of each `.org`, length from `.area`; full list with function names in
`build/samus-mars/samus-sites.md`). "New RAM" lists only RAM vanilla does not use this way. All VERIFIED by reading
the source file and the census, unless tagged.

### 3.1 Weapons

| File | Vanilla sites | Behaviour change | New RAM |
|---|---|---|---|
| `nonlinear/beam-stacking.s` | `LoadBeamGfx` 0x08081E5C (0x1B4, rewritten); `UpdateArmCannonAndWeapons` 0x08081404 (0x1B4), 0x08081740 (0x1A4); `InitChargedPlasmaBeam` 0x080860C4, `InitPlasmaBeam` 0x08086210, `InitChargedWaveBeam` 0x08086350, `InitWaveBeam` 0x080864D4 (all rewritten); `MoveWaveBeamParts` 0x0808252C; `CheckWeaponHitSprite` 0x08082CE6-0x08082E30 (8 table hooks); `PseudoScrewAttackHitSprite` 0x080836FC; `LowerSpriteHealth_IceBeam` 0x08083A54; `FlareHitSprite` 0x08084596; `SamusUpdate` 0x08006412; `ParticleAbsorbingSuit` 0x0807453C; `SetSamusGravityBasedVelocityAndSaxSuitColors` 0x08004F40; projectile pointer table 0x0879C284-0x0879C2A3; boss/pillar hit checks 0x0804A9BC, 0x080508B0, 0x08059888, 0x08012B54; beam palette data 0x0858B3CC; new routines in free space | Any subset of Wide/Plasma/Wave/Ice works on its own and stacks (vanilla assumes the fixed order: Plasma, Wave, Ice fire three shots without Wide). Damage, graphics, bounding box per combination; Omega fight overrides the box. Also 0x08004F40: owning the Ice beam no longer sets the Omega (SA-X) suit bit each frame (added by the verification, disassembly) | none (reads `gEquipment`, `CurrEvent` 0x03000B87) |
| `nonlinear/missile-stacking.s` | `UpdateArmCannonAndWeapons` 0x080815B8 (0x128); `LoadMissileGfx` 0x08082010 (0xDC); `NormalMissileHitSprite` 0x080846C4 (0x49C); `ProcessNormalMissile` 0x08085104 (0x3AC); `CheckWeaponHitSprite` 0x08082CA4; missile graphics 0x0858D324-0x0858D823; projectile table 0x0879C2A4 | Super/Ice/Diffusion add damage, cooldown and effects to one missile type instead of replacing each other (damage 10/+20/+10/+5, cooldown 9/+4/+2/+1); missile count on screen limited by `MissileLimit` (seed byte, default 3) | none |
| `nonlinear/main-missiles.s` | 0x080060FC, `RefillSamus` 0x080123EA, `HealSamusOfOneTank` 0x08012458, 0x080124AE, 0x080124D6, `RechargePadRetracting` 0x0802C2A8, `DrawHudOam` 0x08071AAE (one immediate each) | Refilling missiles (refill, one-tank heal, recharge pad) and the HUD missile icon need the Missiles bit itself, not any missile bit (`MISSILES_WITHOUT_MAINS` is 0 in the release). Firing is unchanged: the site 0x080060FC assembles to `movs r0, #1`, the same instruction as vanilla (VERIFIED by disassembly, verification); vanilla `RefillSamus` 0x080123EA tests `#15` (any missile), MARS `#1` | none |
| `nonlinear/bombless-pbs.s` | `SamusPoseHandler_BeamCharging_Bombs_PBs` 0x08005EBE (0x1A) | Power bombs usable without Bombs | none |
| `optimization/power-bomb-explosion.s` | `PowerBombExplosion` 0x08068126 (0x34) | Same result, fixed-point instead of float (performance) | none |
| `a11y/secondary-weapon-toggle.s` | `SamusPoseHandler_DiffusionCharging_Missiles_WeaponIcons` 0x080060A0, 0x080060E0, 0x080060E8; reserved pointer | Optional: R toggles missiles/power bombs instead of hold (seed byte `SecondaryWeaponSelectMode`, default off) | none (reads `ButtonAssignments` 0x03001450, `ToggleInput`) |
| `nonlinear/unique_speedbooster_weakness.s` | `ProjectileContactDamageHitSprite` 0x080834C0 (8 bytes); enemy weakness data | Speed booster and screw attack weaknesses separated | none |
| `nonlinear/nerf-geron-weakness.s` | not in the release (`NERF_GERON_WEAKNESS` 0) | — | — |
| `qol/ice-beam-volume.s` | sound data entries (55 small edits) | Quieter ice beam | none |

### 3.2 Movement and abilities

| File | Vanilla sites | Behaviour change | New RAM |
|---|---|---|---|
| `physics/instant-morph.s` | one `bl` hook each in `SamusStanding` 0x080065E4, `SamusRunning` 0x08006882, `SamusMidAir` 0x08006A52, `SamusCrouching` 0x08006E84, `SamusMorphing` 0x080073FE, `SamusMorphBall` 0x080074C4, `SamusRolling` 0x080075E0, `SamusUnmorphing` 0x0800765A, `SamusMorphBallMidAir` 0x080076DA | Optional: Select morphs/unmorphs at once (seed byte `InstantMorphFlag`, default 0) | none |
| `physics/single-walljump.s` | `SamusSetSpinningPose` 0x080061D0, `SamusUpdate` end 0x0800657C, `SamusSpinning` 0x080072D4 and 0x0800733C (6) | After a wall jump into screw attack, no change of direction until she falls | `ScrewAttackWJFlag` 0x03000001 (1 byte, repurposed: next to vanilla `gDebugFlag`; vanilla has 12 word-aligned pool words equal to 0x03000001, so the byte may not be idle in vanilla: ASSUMED unused, not checked) |
| `physics/bomb-jump.s` | `ProjectileCheckSamusBombBounce` 0x080856AA (8) | Bomb jump works during invincibility frames | none |
| `qol/aim-lock.s` | `SamusCheckCarryFromCopy` 0x08009B64 (0x44) | Diagonal aim not kept without holding the aim button | none (reads `ButtonAssignments`, `SamusStateBackup` 0x03001270) |
| `qol/screw-unbonk.s` | one data byte at 0x082C4934 | Spin-jump start one frame shorter (no head bonk on breakable blocks) | none |
| `qol/fast-elevators.s` (added by the verification) | `SamusCheckCarryFromCopy` 0x08009BFC (one immediate) and its literal 0x08009C0C | Elevator ride twice as fast: up speed `movs r0, #4` becomes `#8`, down speed -4 becomes -8 (VERIFIED by disassembly of both ROMs against the source). Matters for the Fusion elevator ends, where an arrival rides in | none |

### 3.3 Suits and damage

| File | Vanilla sites | Behaviour change | New RAM |
|---|---|---|---|
| `nonlinear/split-suits.s` | `SamusHazardDamage` 0x08006290 (0x168, rewritten); `SamusUpdateGfx` 0x0800BDB6 (2); `TakeDamageFromSprite` 0x0800FE72 (0x1A + 0x2C); reserved pointer | Varia alone stops heat and cold and cuts lava/acid to 40%; Varia+Gravity stops lava; Gravity alone protects from nothing; damage per second per hazard is a seed table (`EnvironmentalHazardDps`, default 20/60/6/15/6); sprite damage reduction counts suits (0, 1, 2) instead of Gravity-over-Varia | uses `SamusTimers` 0x030012F0 +0x14, +0x15, +0x17 (vanilla fields given a new use: +0x17 becomes a visual-effect countdown) |
| `qol/sax-softlock.s` | `Sax_Boss_AI` 0x0801B250, `SA_XMonsterCheckScreaming` 0x08050938 | SA-X cannot become invincible | none |

### 3.4 HUD, pause screen, file select

| File | Vanilla sites | Behaviour change | New RAM |
|---|---|---|---|
| `nonlinear/hud-edits.s` | `InitAndLoadRoomData` 0x0800E456 (4), `DrawHudEnergy` 0x08071D48 and 0x08071D76, `DrawHud` 0x0807276A (4); reserved pointer | Energy above 2099 drawn correctly (separate max-energy digit graphics) | `ExcessEnergyFlag` 0x03005732 (1), `MaxEnergyDigitsGfxWRAM` 0x03005734 (0x60) |
| `nonlinear/item-select.s` | `PauseScreenCallCurrSubroutine` 0x08077160, 0x08077488, status screen 0x0807E64C-0x0807ED1F (rewritten), status screen graphics 0x0856A254 (0x2614), 0x085748AC, palettes 0x08565888-0x08565941, 0x08582195-0x085821E1 | Status screen becomes an on/off menu for owned upgrades | `UpgradeLookup` 0x03001800 (24 bytes; inside vanilla's non-gameplay RAM, pause only); reads/writes `PermanentUpgrades`, `gEquipment`, `MenuSprites` 0x030014B0 |
| `randomizer/menu-edits.s` | pause OAM 0x080786AC-0x08078A5C (8 pointer loads), `PauseScreenInit` 0x08076B10, `FileSelectDrawFileInfo` 0x080A07A2-0x080A0839 | Pause OAM list repointed and extended; file select shows energy above 2099 | none |
| `randomizer/room-name-display.s`, `qol/completion-seconds.s` | not Samus | — | — |

### 3.5 Item pickup and progression

| File | Vanilla sites | Behaviour change | New RAM |
|---|---|---|---|
| `nonlinear/common.s` | `InGameSubroutine` 0x0800DF38 (4: calls `CheckReloadWeaponGfx` each frame); `DisplayMessage` 0x080798F8 (0x48); `StartingItems` 0x0828D2AC (0xF, gEquipment layout); event upgrade table 0x08576044; reserved pointers; new routines `ObtainMajorLocation`, `ObtainMinorLocation`, `ObtainUpgrade`, `IncrementMissileCount`, `IncrementPBCount`, `CheckTrueGoMode` (MARS addresses) | Every pickup (major, minor, tank) goes through `ObtainUpgrade`: sets the bit in gEquipment **and** PermanentUpgrades, adds ammo or energy (capped at 9999), counts infant metroids, handles ice traps (freezes Samus), sets `ReloadWeaponGfxFlag`, and writes the message id to `LastAbility` 0x0300001B for the banner | `ItemJingleFlag` 0x03005730 (1), `ReloadWeaponGfxFlag` 0x03005731 (1), `PermanentUpgrades` 0x0300003B (4), `MiscProgress` +8 (major locations, 32 bits) |
| `randomizer/tank-majors.s` | `CheckTouchingTransitionOrTank` 0x0806C3CE and 0x0806C4E2, `FinishCollectingTank`, `UpdateTankAnimations`, tank graphics/palettes | A tank may give any upgrade; pickup plays the jingle, stops time, shows the banner | `LastTankCollected` 0x03004FA4 and `RoomTanks` 0x030053DC are vanilla RAM (`gLastTankCollected`, `gTankAnimations`) |
| `optimization/item-check.s` | `SetTankAsCollected` 0x0806CCF8, `RemoveCollectedTanks` 0x0806CE40, `MinimapSetCollectedItems` 0x08075884, `MapScreenCountTanks` 0x08075D28, save/load of the table 0x0807FF1A and 0x08080002, `Sram_InitSaveFile` 0x08080416, 0x0807F1BA, demo data 0x083E40C8 | Collected items become a bit array indexed by location (room and position in ROM tables) | `TanksCollected` 0x02037200 (vanilla `gCollectedTanks`, new format, saved whole) |
| `nonlinear/security-unlock.s` | `CheckOrUnlockSecurityLevel` 0x08074F70, `SetEvent` 0x08074A72-0x08074AF8, hatch code 0x08065B74-0x08065C28, 0x0806CB5E, map OAM 0x08077E96-0x08077F56 | Security levels are separate bits, unlocked by the room, not the event | `SecurityLevelFlash` 0x0300001C (vanilla `gSecurityHatchLevel`; MARS's use not compared with vanilla's); `MiscProgress` |
| `nonlinear/new-game-init.s` | `Sram_InitSaveFile`/new-game init 0x080803E4 (0x14C), 0x08080926, 0x080A059A | New file takes `StartingItems` (gEquipment layout) and the seed's start location; clears MARS's arrays | writes `PermanentUpgrades`, 0x03000033-0x0300003A (vanilla `gNumberOfNeverReformBlocks`) |
| `nonlinear/major-completion.s`, `nonlinear/misc-progress.s`, `nonlinear/demos.s`, `nonlinear/messages.s` | credits %, boss/X-barrier/stabilizer counters packed into `MiscProgress`, demo RAM, message banner text and layout | not Samus code, but they define the RAM her pickups write | `MiscProgress` 0x030006AC-0x030006BB (repacked) |

## 4. MARS RAM that is not vanilla's

VERIFIED: addresses from `inc/structs.inc`; the free-pool offsets follow its `.skip` sizes and are confirmed by
counting word-aligned literal-pool references in both ROMs (`census.py`: 0 in vanilla, 2-6 each in MARS).

| Address | Size | Name (MARS) | Vanilla use | Samus? |
|---|---|---|---|---|
| 0x03000001 | 1 | `ScrewAttackWJFlag` | none named in the decomp (between `gDebugFlag` and the frame counter) | yes (walljump) |
| 0x0300001B | 1 | `LastAbility` (message id of the last pickup, for the banner) | `gAbilityCount` (vanilla story ability counter, read by sound events and room load; `ref/mf/linker.ld`, `src/sound_event.c`). Added by the verification; how MARS keeps vanilla's readers sane was not checked | via pickups |
| 0x0300003B | 4 | `PermanentUpgrades`: +0 beams, +1 explosives, +2 suit/misc, +3 infant metroids | first 4 bytes of `gNumberOfCollectedTanks[8]`, which MARS no longer needs | **yes: owned items** |
| 0x030000E0 | ? | `OriginalHatchTypes` | inside vanilla hatch area | no |
| 0x030006AC | 16 | `MiscProgress` (+2 stabilizers, +3/+4/+5 X barriers, +6 eye doors, +8 major locations u32, +0xC story flags) | vanilla boss/progress counters at the same place, repacked | via pickups |
| 0x03001800 | 24 | `UpgradeLookup` | inside non-gameplay RAM | pause only |
| 0x03005630 | 0x100 | `StoredRevealedTiles` | free | no |
| 0x03005730 | 1 | `ItemJingleFlag` | free | pickups |
| 0x03005731 | 1 | `ReloadWeaponGfxFlag` | free | **yes** |
| 0x03005732 | 1 | `ExcessEnergyFlag` | free | **yes (HUD)** |
| 0x03005734 | 0x60 | `MaxEnergyDigitsGfxWRAM` | free | **yes (HUD)** |
| 0x02037200 | 0x900 cleared | `TanksCollected` bit array | `gCollectedTanks` | pickups |

`RevealedTilesCode` is not allocated in the release (no references to 0x03005794; INFERRED it fits in non-gameplay
RAM). The rest of MARS's declared pool, 0x03005794-0x030079FF, is unused by MARS's data but the stacks grow into it
(architecture 3.1 table).

## 5. Her equipment under MARS (single source of truth)

`gEquipment` 0x03001310, 16 bytes, same layout as vanilla `struct Equipment` (VERIFIED: `ref/mf/include/structs/samus.h`
and MARS's `SamusUpgrades_*` offsets agree):

| Offset | Size | Field | Bits (MARS `enums.inc`) |
|---|---|---|---|
| 0x0 | u16 | current energy | MARS allows up to 9999 |
| 0x2 | u16 | max energy | |
| 0x4 | u16 | current missiles | |
| 0x6 | u16 | max missiles | |
| 0x8 | u8 | current power bombs | |
| 0x9 | u8 | max power bombs | |
| 0xA | u8 | beams (enabled) | 0 Charge, 1 Wide, 2 Plasma, 3 Wave, 4 Ice |
| 0xB | u8 | explosives (enabled) | 0 Missiles, 1 Super, 2 Ice, 3 Diffusion, 4 Bombs, 5 Power Bombs |
| 0xC | u8 | suit/misc (enabled) | 0 Hi-Jump, 1 Speed, 2 Space Jump, 3 Screw, 4 Varia, 5 Gravity, 6 Morph, 7 Omega |
| 0xD | u8 | security levels | bits 0-4 = levels 0-4, each independent under MARS |
| 0xE | u8 | maps downloaded | bit per area |
| 0xF | u8 | low-health flag | |

`PermanentUpgrades` 0x0300003B: +0, +1, +2 use the same bit layouts as 0xA, 0xB, 0xC (owned); +3 counts infant
metroids. Rule (VERIFIED, `common.s` `ObtainUpgrade`; `item-select.s`): a pickup ORs the bit into both; the status
menu may clear and set gEquipment bits only where PermanentUpgrades has them. Security level bits live only in
gEquipment (plus the flash byte 0x0300001C).

**For the port:** a Samus in Aria reads and writes these two structures and nothing else for her kit. Any equipment
record the kernel keeps for her (swap, crossing, shared save) is these 20 bytes plus the infant count, in MARS's
layout; on the vanilla base PermanentUpgrades does not exist and gEquipment alone is the record (INFERRED).

## 6. What this means for running her code in Aria

### 6.1 RAM that must travel with her (option (d): her code runs in place with an IWRAM overlay)

INFERRED from sections 3-5. Beyond the vanilla Samus set the Samus-in-Aria study already lists (0x03001270-0x0300134F
region: `gSamusData`, copy, graphics, animation, timers, `gEquipment`), MARS adds:

- `PermanentUpgrades` 0x0300003B-0x0300003E and `ScrewAttackWJFlag` 0x03000001: both inside the low IWRAM that Aria
  also uses; they must be in the overlay swap set.
- `ReloadWeaponGfxFlag`, `ExcessEnergyFlag`, `MaxEnergyDigitsGfxWRAM` 0x03005731-0x03005793 (0x63 bytes): in MARS's
  pool. **Aria very likely uses this range too**: the Aria ROM holds word-aligned literals 0x0300573C, 0x03005740,
  0x03005778 and 10 more between 0x03005700 and 0x030057FF (29 distinct between 0x03005600 and 0x030057FF), counted
  by a one-off scan of the Aria ROM in this session (VERIFIED count; that they are Aria RAM pointers and not data is
  INFERRED). So this slice belongs in the overlay swap set, or the Fusion unit relocates it.
- Aria's ROM also holds 61 word literals 0x03000000-0x03000003 (VERIFIED count), so 0x03000001 is probably Aria
  RAM too (INFERRED); for 0x0300003B-0x0300003E the scan found no direct literal (Aria may reach it by base plus
  offset; not checked).
- `ItemJingleFlag` 0x03005730 and `MiscProgress` 0x030006AC (16 bytes) only if Fusion pickups run in Aria (they
  should not; 6.2).
- `TanksCollected` (EWRAM) stays with Fusion's world state, not with her.

### 6.2 MARS code that calls into Fusion parts not alive in Aria

| Path | Fusion part it needs | Consequence |
|---|---|---|
| `ObtainUpgrade` (every pickup) | `LastAbility` → `DisplayMessage`/message banner (rewritten by `messages.s`), `Sfx_PlayIfNotPlaying`, `SpawnParticleEffect`, `Samus_SetPose` (ice trap) | Item grants in Aria must not call it as is: write gEquipment + PermanentUpgrades directly (or call it and then clear `LastAbility` and show Aria's own banner) |
| `tank-majors.s` pickup | room tank animation, BG1 tile and clipdata writes, `TimeStopTimer` 0x03001348, `Music_Play` jingle, `GameMode`, `CheckEvent` | Fusion-only; Aria items are Aria pickups |
| `item-check.s` | minimap data 0x02034000, `LevelLayers`, location tables in ROM | Fusion-only |
| `CheckReloadWeaponGfx` | called from Fusion's `InGameSubroutine` each frame; reloads `LoadBeamGfx`/`LoadMissileGfx` into Fusion's OBJ VRAM | In Aria nobody services `ReloadWeaponGfxFlag`; the adapter must call it, or reload graphics after a grant or toggle |
| `item-select.s` | Fusion's pause screen | Toggling equipment in Aria needs our own menu (or Aria's) that respects PermanentUpgrades |
| `hud-edits.s` | Fusion's HUD, `DrawHudEnergy` | Aria draws its own HUD; 2099+ energy display is a Fusion-side feature |
| `security-unlock.s` | Fusion events, hatches, map | Fusion-only |
| `beam-stacking.s` | `CurrEvent` (Omega fight check) | Harmless in Aria if `CurrEvent` reads a non-Omega value (the overlay must give it one; ASSUMED) |
| `split-suits.s` | `ClipdataCheckCurrentAffectingAtPosition` (Fusion clipdata) | Already in option (d)'s divert list (clipdata) |
| beam/missile hit code | `Sprite_GetWeakness`, `Sprite_StartOnHitTimer`, `Sprite_CreateDebris`, `SpriteList` 0x03000140 | Hits on Aria enemies need the adapter's sprite divert, same as vanilla |

### 6.3 Abilities and rules MARS gates by its own data

Read by MARS code at run time from the MARS ROM (pointers at 0x087FF000-0x087FF04F, MARS addresses, written by the
per-seed patcher): `InstantMorphFlag`, `SecondaryWeaponSelectMode`, `MissileLimit`, `EnvironmentalHazardDps`,
`ForceExcessHealthDisplay`, `TankIncrements` (ammo/energy per tank), `MetroidCount` (required/total infants),
`StartingItems`. Gates in code: missiles need the Missiles bit (`main-missiles.s`), power bombs do not need Bombs,
security levels are independent bits, Omega suit bit 7 comes from the event upgrade table. A port that runs her code
in place gets all of this for free; a port that re-implements her must read the same bytes (INFERRED).

## 7. Not done, and what the owners of shared files should know

- Not run by the census: the literal-pool counts and the diff are static. The only emulator evidence is the
  samus-proto run on the MARS base, repeated in section 8.
- Not established: whether the effect of the release-only byte at 0x08005733 (no breathing bubbles, section 2) is
  intended; whether 0x03000001 is idle in vanilla;
  which Aria routines use IWRAM 0x03005700-0x030057FF (literals found, owners not identified).
- Not sized by the parser: data `.incbin`s (graphics, tile maps); 102 KiB of graphics/room runs stay "unexplained".
- Architecture 5.1 row "MARS parity" could now say: listed in `port-samus-mars.md`; MARS adds 0x0300003B (4),
  0x03000001 (1) and 0x03005730-0x03005793 to her RAM; pickups must bypass `ObtainUpgrade`'s banner.
- Architecture 3.1's IWRAM row (0x03005630-0x030079FF "use unaudited") could now say: MARS uses
  0x03005630-0x03005793 (VERIFIED, `census.py`).

## 8. Independent verification

Done on 2026-11-11 by a second agent who did not write sections 1-7. Outputs in `build/verify-samus-mars/`.

### 8.1 What was re-measured

- **The MARS image.** Rebuilt with `python3 tools/fusion_base.py write mars build/verify-samus-mars/mars.gba`: same
  SHA-256 as the author's `build/samus-mars/mars.gba` (VERIFIED, `sha256sum`). `ref/mars-fusion-asm` is at 32a9896
  (VERIFIED, `git log -1`).
- **The census.** `census.py --samus` re-run: every number in the section 2 table came out the same (960 / 834 / 80
  sites; 356,855 bytes in 1,384 runs; 71,195 / 137,912 / 44,185 / 1,331 / 102,232 in 196 runs; 8 code runs, 761 bytes)
  (VERIFIED, `build/verify-samus-mars/census-rerun.txt`). The literal-pool counts of section 4 also match.
- **The 408 bytes of Samus code** that the samus-proto document says MARS changes in 0x08004D60-0x0800C6A0: recounted
  by a separate byte compare of the two ROMs: 408 bytes in 24 runs (VERIFIED). All 24 runs belong to files in
  section 3, `fast-elevators.s` included.
- **Seven patch sites disassembled** in both ROMs (objdump, Thumb) and read against the source line:

| Site | File | Vanilla | MARS | Matches the source? |
|---|---|---|---|---|
| 0x08005EBE (0x1A) | `bombless-pbs.s` | Bombs-bit test before the power-bomb test | `lsrs`/`bcs` tests: power bombs checked first, Bombs no longer required | yes |
| 0x080065E4 (4) | `instant-morph.s` | two literal loads | `bl` into a MARS routine | yes |
| 0x080061D0 (4) | `single-walljump.s` | `movs r0, #30; strb r0, [r3, #1]` | `bl` into a MARS routine | yes |
| 0x080060FC (2) | `main-missiles.s` | `movs r0, #1` | `movs r0, #1` (**unchanged**) | yes, but the doc's behaviour column was wrong (fixed) |
| 0x080123EA (2) | `main-missiles.s` | `movs r0, #15` | `movs r0, #1` | yes |
| 0x0800BDB6 (2) | `split-suits.s` | `ldrb r0, [r3, #20]` | `ldrb r0, [r3, #23]` | yes |
| 0x080856AA (8) | `bomb-jump.s` | invincibility test and branch | `b 0x080856B2`, rest zero-filled | yes |
| 0x08004F40 (0x1A) | `beam-stacking.s` | Ice-beam bit test that sets the Omega (SA-X) suit bit | `b 0x08004F5A` | yes; the effect ("Ice no longer grants the Omega suit bit") was not in the 3.1 row |

- **The samus-proto MARS run.** Copied the driver to `tools/spikes/samus-mars/rerun_proto.py` (only the output folder
  changed) and ran `--narrow --draw --aria-clip --x 6 --floor 9` once with `--fusion-base vanilla` and once with
  `mars`, one session each, under 60 s. In all 27 samples pose, x, y, both velocities, standing status, direction,
  camera, Soma's position and OAM count are identical (VERIFIED, JSON compare of the two result files). Only the
  per-frame `cost` field differs: MARS is one higher in 15 of 27 samples (VERIFIED; its unit was not checked). I looked
  at `end-ariaclip-draw-narrow-mars.png`: Samus is drawn standing on the dance-hall floor, Soma to her right.
- **Aria literals in MARS's IWRAM pool (section 6.1).** Re-counted by my own scan of the Aria ROM: 13 distinct
  word-aligned literals in 0x03005700-0x030057FF, 29 in 0x03005600-0x030057FF, 61 for 0x03000000-0x03000003, none
  for 0x0300003B-0x0300003E (VERIFIED, same as the author). Caution: 6 of the 13 are odd addresses (0x03005703,
  0x03005749, 0x03005789, ...), and `ref/cvaos` names nothing in this range, so that Aria uses 0x03005731-0x03005793
  stays INFERRED and weaker than "very likely".

### 8.2 What was changed in this document

- `main-missiles.s`: firing missiles is not changed by MARS (the firing site assembles to the vanilla instruction);
  the change is that refill, one-tank heal, recharge pad and the HUD icon test the Missiles bit only.
- `qol/fast-elevators.s` added (section 3.2) and to `census.py`'s Samus list; file count 28 -> 29.
- The release-only byte 0x08005733 now has an effect named: no breathing bubbles under water (INFERRED).
- 0x0300001B added to section 4: MARS's `LastAbility` is vanilla `gAbilityCount`, not new RAM.

### 8.3 What the identical MARS numbers do and do not prove

The prototype calls `SamusUpdatePhysics` (which calls `SamusUpdate`, and through it `SamusHazardDamage`, the weapon
and charge handlers, `SamusSetSpinningPose` and the pose handler) and `SamusCallUpdateGraphics` (which calls
`SamusUpdateEnvironmentEffect`) (INFERRED from `ref/mf/src/samus.c`). So these MARS edits **ran** every frame in
that test and did not crash or disturb plain movement: the `SamusUpdate` hook 0x08006412, the rewritten
`SamusHazardDamage`, the instant-morph hooks in standing, running and mid-air, the 0x08004F40 branch and the
0x08005733 byte (INFERRED; the higher `cost` fits extra code running). The instant-morph hooks read a seed byte
through the reserved pointers at 0x087FF000, so those reads worked in the combined image (INFERRED).

What did not show: every MARS change is conditional on equipment, a button, a hazard or an event, and the prototype
ran with `SamusInit`'s empty equipment (`run_proto.py` defines the gEquipment address but never writes it), no
hazard, only Left/Right/A. The patches that would only show under other moves:

| Move or situation | MARS patches that change the outcome |
|---|---|
| Fire a beam (any beam bit), charge shot | `beam-stacking.s` (arm cannon, beam init, wave parts, beam graphics, `CheckReloadWeaponGfx`) |
| A shot or contact hits a sprite | `beam-stacking.s` hit table, ice-beam damage, flare; `missile-stacking.s` hit; `unique_speedbooster_weakness.s` (speed booster, screw attack) |
| Fire missiles; hold or press R | `missile-stacking.s` (damage, cooldown, `MissileLimit`), `secondary-weapon-toggle.s` (seed byte) |
| Refill station, recharge pad, tank heal | `main-missiles.s` |
| Lay a bomb or power bomb in morph ball | `bombless-pbs.s`, `power-bomb-explosion.s` (fixed point: same result claimed, not compared) |
| Bomb jump after being hit (invincible) | `bomb-jump.s` |
| Select while able to morph | `instant-morph.s` (only if the seed byte is set) |
| Spin jump; wall jump into screw attack | `screw-unbonk.s` (first spin frame); `single-walljump.s` |
| Diagonal aim carried through a hurt, freeze or knockback pose or the other request poses (0xF7, 0xF8, 0xFC) that run `SamusCheckCarryFromCopy` | `aim-lock.s` (in `SamusCheckCarryFromCopy`) |
| Ride an elevator | `fast-elevators.s` (twice the speed) |
| Stand in water, lava, acid, heat or cold | `split-suits.s` hazard rewrite and seed `EnvironmentalHazardDps`; 0x08005733 (no bubbles with the head in water) |
| Hit by an enemy while owning Varia or Gravity | `split-suits.s` `TakeDamageFromSprite` |
| Own the Ice beam | `beam-stacking.s` 0x08004F40 (no Omega suit bit from Ice) |
| Energy above 2099 | `hud-edits.s` (Fusion HUD only) |
| Pick up an item; pause | `common.s`, `tank-majors.s`, `item-check.s`, `item-select.s`, `menu-edits.s` |

Space jump, hi-jump, speed boosting and shinespark movement themselves: no MARS edit found in the census
(INFERRED: only weakness tables touch speed booster and screw attack).

### 8.4 Still unproven

- None of the conditional effects in the table above has been seen in an emulator, on either base.
- That `power-bomb-explosion.s` gives the same explosion as vanilla.
- How Aria's terrain will answer Fusion's hazard query (`ClipdataCheckCurrentAffectingAtPosition`) inside the
  rewritten `SamusHazardDamage`; a wrong answer in Aria water would hurt her every frame.
- Whether MARS's reuse of `gAbilityCount` (0x0300001B) upsets vanilla's sound-event and room readers.
- The meaning of the `cost` field in the prototype results.
