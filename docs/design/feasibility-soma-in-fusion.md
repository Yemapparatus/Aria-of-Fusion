# Feasibility: Soma (weapons + souls) playable inside Metroid Fusion

Study key: `soma-in-fusion`. Date: 2026-11-10. Inputs: research reports 00, 01, 02, 08, 10, 12, 13; the lead's ROM dumps;
DS (read-only); targeted disassembly; 7 short emulator runs (all < 10 s). Tags: **VERIFIED** = measured here or read
at the cited source; **INFERRED** = reasoned from verified facts; **ASSUMED** = not checked. Addresses are GBA bus
addresses. Spike scripts: `tools/spikes/soma-in-fusion/`; outputs: `build/soma-in-fusion/` (git-ignored).

---

## Verdict and recommendation

**Verdict: feasible, with major risk.** Recommended approach: **(b) new code for Soma, built against Fusion's
engine, scoped as (c) first**. Soma's movement uses physics constants measured here. His art and data come from the
user's Aria ROM: sprite frames, hitboxes, palettes, and the weapon and soul tables. In a combined cartridge the
Fusion-side code can read those bytes in place from the Aria half, so the repository never holds them. Fusion keeps
running as Fusion. Soma drives a **"Samus proxy"**: each frame he writes his position and a neutral pose into
`gSamusData` (0x03001244), so Fusion's camera, doors, tanks and sprite AI keep working unchanged. He replaces only
Samus's update, graphics and draw calls, and the two damage paths. Scripted poses (elevator, save pad, navigation
pad, recharge, security pad, data download) are handed back to Samus's own pose code, drawn with a Soma frame.

Why not (a), the "guest runtime" that copies Aria's own code:
- **RAM.** Soma's code (about 100 KB) reaches EWRAM as `[0x084F0B14] + offset`, with offsets from 0x14 to 0x254CE.
  It reaches IWRAM as `0x03002CB0 + offset` (71 of 77 absolute RAM literals). VERIFIED (static closure).
  Redirecting the base word needs a sandbox of about 150 KiB, laid out like Aria's RAM. Fusion has no hole of that
  size: the largest hole a canary run left untouched is 12 KiB (VERIFIED, below).
- **Too much else would come along.** The copied code also needs Aria's entity loop, sprite pipeline, VRAM
  allocator, hit system and sound. It makes 90 distinct calls into those engine services. VERIFIED.
- So (a) turns into binary translation of asm that is not decompiled.

Physics is the main design risk:
- Soma's real jump peaks at **51.8 px (3.2 Fusion blocks)**. Samus's plain jump peaks at **70.75 px (4.4 blocks)**.
  VERIFIED, both measured here. Fusion rooms built for plain-jump Samus therefore gate a jump-only Soma.
- Malphas double jump reaches 87 px (5.5 blocks) and Hippogryph about 225-240 px (14-15 blocks). Wall jumps,
  ladders, ledge grabs and morph tunnels have no direct Soma equivalent.
- The lead must choose between real numbers with logic gates plus room edits (recommended) and buffed numbers.

Effort:
- First playable Soma (spikes S1-S6, then stage 2): about 6-9 agent-weeks.
- "Fully playable" with roughly 45 of 114 souls: about 5-8 agent-months. INFERRED.

---

## 1. What "Soma" is in Aria's ROM

### 1.1 Entry points and state machine (VERIFIED unless tagged)

| Item | Address | Notes |
|---|---|---|
| Player create / update tables | `0x084F10AC` / `0x084F10B4` | {Soma, Julius}, indexed by JuliusMode `0x02013266` (report 10) |
| Soma create | `0x08014628` | |
| Soma update | `0x0801B0D8` | 18-case switch at `0x0801BA50`. States: 0 normal, 1 attack, 2 red soul, 3 slide, 4 hard landing, 5 Hippogryph, 7 dive kick, 9 rush, 0xF stone, 0x11 teleport (names from report 10) |
| Movement helper | `0x08014A04` | 6,988 B (Ghidra size) |
| UseWeapon / UseSoul | `0x080197B4` / `0x08019478` | |
| Weapon update functions | `0x080221CC` 1H, `0x080224BC` 2H, `0x08022A54` gun, `0x08022DEC` Valmanway | |
| Red-soul table | `0x080E1598`, 0x38 x 16 B, entry 0 null | Measured: entry 1 = {`0x08026009`, ...}. This settles report 10 open question 1: DSVEdit's `0x080E15A8` is entry 1 |
| Blue-soul table | `0x080E192C`, 0x19 x 12 B, `+0` code ptr, entry 0 null | measured |
| Yellow-soul table | `0x080E1B08`, 0x24 x 12 B, `+0` code ptr (many share `0x08032205`), `+8` effect bits | measured |
| Ability souls | owned nibbles `0x02013392`-`0x02013394`, equipped bits `0x02013396` | Bits measured here (section 4): bit 0 enables the ground backdash, bit 1 slide, bit 2 double jump, bit 4 Hippogryph. Bit-to-soul names (Grave Keeper, Skeleton Blaze, Malphas, Kicker, Hippogryph, Galamoth for bits 0-5) INFERRED from the DSVEdit candle subtype order |
| Hit/hurt boxes | IWRAM `0x03001A58 + 8*[ent+0x73]`: `+0` attack box, `+4` hurt box, signed bytes x, y, w, h | `SetHitbox` 0x08042884 and `SetHurtbox` 0x080428F0 store there (disassembled here). Byte order x, y, w, h is from the DSVEdit format, INFERRED |
| Player OBJ VRAM | slot F = tile `0x390`, weapon slot E = tile `0x310` (`0x080E2B04` map) | In 2D mapping these are two 16x4-tile blocks of 64 tiles each. Measured OAM: Soma uses tiles `0x390`/`0x398` with **palette 0**, weapon tile `0x352` with **palette 1** |
| Soma graphics | 34 x 8 KiB raw pages from `0x081604A8` (stride 0x2004) + 46 x 2 KiB from `0x081AA53C` (stride 0x804), palette `0x082097D4` | Report 10. Page header `00 04 10 10` measured here at `0x081604A8` |

### 1.2 Code size: static closure (VERIFIED, `closure2.py` / `closure.py`)

Roots: Soma create and update, Init_Player_Entity, the 4 weapon update functions, every red, blue and yellow soul
code pointer (46 distinct functions), and the 4 Julius skills. Method: recursive descent with `tools/romfacts.py`
`Descent`, stopping at engine-service address bands.

| Measure | Value |
|---|---|
| Soma-owned code reached | 228 functions, **90,498 B code + 11,292 B literal pools ≈ 100 KB** |
| by band | player + weapons (`0x08014548`-`0x08023FFF`) 44.1 KB; soul skills (`0x08024000`-`0x08032443`) 53.7 KB; souls/levelling 3.9 KB |
| Engine-service entry points called | **90 distinct**. Pages: core/entity `0x08000xxx` (Rand, GetEntitySlot, DeleteEntity), collision `0x08001A00`-`0x080021A8` (13), rooms/save `0x080130xx`, gfx/sprite/palette `0x0803Axxx`-`0x0803Fxxx` (18: LoadOBJTilesGfx, LoadSprite, GenericSpriteDraw, SpriteAnimate, EntityChangeAnimation, AllocAffineSlot, fades), hit system `0x08042xxx` (8), HUD/particles `0x08043xxx`-`0x0804Axxx` (9: CreatePlayerHPDisplay, Particle_Create, LevelUpDisplay, AddGold, Update_Player_Stats), enemy utilities `0x08068xxx`-`0x0806Exxx` (MoveByVelocity, EntityCheckOffScreen, ...), sound/veneers `0x080D7910`, `0x080DA7Ax`, Divide |
| Transitive closure including services (Ghidra-listed functions only) | 278 functions, 50.8 KB. This is a **lower bound**: Ghidra misses most pointer-only soul functions (its soul band holds 13.8 KB of 58.4 KB) |
| Absolute RAM literals in Soma code | EWRAM 5, IWRAM 72 (71 of them are `0x03002CB0`); 136 distinct small offsets used with the EWRAM base. The offsets span `0x14`-`0x254CE`: globals, entities `0x4E4`+, camera `0xA074`-`0xA09E`, sprite lists `0x1017C`, VRAM slots `0x12FE4`, player `0x13110`-`0x133F2`, song `0x254CC` |
| Collision API Soma uses | `0x08001C1C` x18, `0x08001E58` x19, `0x08002188`/`0x080021A8` (room x/y = screen + camera) x55, `0x08001F3C` (in water) x13, `0x08002058`, `0x0800207C`. He never calls `GetCollisionData` 0x08001FE8 directly |

**Collision granularity (VERIFIED by disassembly, interpretation INFERRED).** The tile lookup `0x08001A00` indexes the
room collision map with `x>>3` and `y>>3`, clamped to screens*32. The floor helper `0x08001C1C` computes
`16 - (y & 0xF)`. So Aria's runtime collision is addressed in 8 px cells with 16 px slope periods, not 32 px. That
is finer than Fusion's 16 px blocks, so answering Soma's probes from Fusion clipdata is a down-sampling problem,
which is easy. This corrects the "32 px" reading in reports 00 and 03 for runtime use.

### 1.3 Data and assets Soma needs (INFERRED sizes)

| Asset | Size |
|---|---|
| Soma player pages | 34 x 8 KiB + 46 x 2 KiB = 364 KiB (uncompressed, so they can be DMA'd straight from ROM) |
| Weapon gfx/sprites/palettes (`0x084F10C0` 0x2F lists, `0x084F117C`, `0x082098B8`), swing lists `0x084F1238` | not measured; ASSUMED 100-300 KiB |
| Soul skill gfx list `0x080E13BC` (0x22 x 12 B) and projectile params `0x084F12C8` | not measured |
| Item tables: weapons `0x08505D3C` (59 x 28 B), armor `0x085063B0`, consumables `0x08505B3C` | < 3 KiB |
| Soma SFX and voices: song-table ids 400-430, plus SFX via `PlaySound` 0x080D7910 | MP2K data. Moving it into Fusion's song table `0x080A8D3C` is a data port (report 13) |

In a combined cartridge the Aria half already contains all of these. Fusion-side code should **reference them in
place** at Aria's (possibly relocated) addresses, not copy them. That costs no ROM and keeps the repository free of
ROM bytes.

### 1.4 RAM Soma touches (VERIFIED addresses, from report 10 and the closure)

- Player entity: slot 0 `0x020004E4` (0x84 B).
- Weapon, red and blue soul entities: slots 0x02-0x10. Yellow soul: slot 0x11.
- Soul projectiles: particle slots 0x49-0xCF.
- Player save block `0x0201325C`-`0x020133EB` (0x190 B). Globals `0x02013110`-`0x02013258`.
- Ability bits `0x02013396`. Passive bits `0x02013260`. Button config `0x02013398`.
- IWRAM block `0x03002CB0`+, the sprite list `0x03000058` and shadow OAM `0x03000C58` (reached through services).

---

## 2. Approaches compared

| | (a) Guest runtime: relocated copy of Aria's code | (b) New code against Fusion's engine | (c) Reduced Soma |
|---|---|---|---|
| What runs | Aria's own player, weapon and soul asm (about 100 KB), relocated at patch time, plus copies or adapters for 90 service entry points | New C (modern gcc, `-mthumb`) or asm: a Soma state machine with the measured constants, using Fusion's clipdata, sprite and projectile systems | (b) limited to core movement, about 3 weapon classes and 5-15 souls |
| Fidelity | Highest in principle: frame-exact moves and every soul | High for movement, given a differential test harness (S6). Souls are reimplemented as archetypes, so their behaviour drifts | Same as (b) for what ships |
| RAM need | **About 150 KiB contiguous** if only the base word is redirected (offsets `0x14`-`0x254CE`). About 35-45 KiB if every offset literal is remapped by cluster, with all entity slots plus the IWRAM block `0x03002CB0`+ (offsets up to `0x1122`) | **About 3-6 KiB** (estimate): player state 0.5 KiB, weapon and soul instances 1-2 KiB, soul projectile pool 1-2 KiB. Tiles are DMA'd from ROM, with no buffer | 2-4 KiB |
| Fits Fusion? | **No** without remapping. With remapping it is still more than the measured holes (largest 12 KiB) | Yes (below) | Yes |
| Legality / hygiene | Konami code would be extracted from the user's ROM at patch time and nothing ships, so hygiene is OK. cvaos's asm (MIT, symbolic, still with raw ROM-data addresses) is a reference only; committing it would put ROM-derived code in the repository | Clean: original code in the repository, Aria assets read from the user's ROM | Clean |
| Risk | Very high: every RAM access pattern, IWRAM collision with Fusion's own IWRAM, the entity loop, sound, sprite pipeline and interrupt timing | Medium: a large surface, but each piece is ordinary game code | Low-medium |
| Effort | Larger than (b) once adapters are counted, with an open-ended tail | Large (section 5) | Medium |

**Fusion free RAM (VERIFIED, `ram_fusion.py`, vanilla Fusion).** Snapshot after power-on, title, file select, intro,
the Navigation briefing and the map screen. EWRAM still zero: 103 KiB in runs of at least 256 B. I then filled every
zero run with a canary and played through two door transitions, jumping, shooting and the pause/map screen. 86 KiB
was untouched. The untouched runs of at least 2 KiB:

| Run | Size | Assessment |
|---|---|---|
| `0x02017FE0`-`0x0201AFFF` | 12 KiB | best candidate. INFERRED free; needs a whole-game watch |
| `0x02024000`-`0x02025FFF` | 8 KiB | candidate |
| `0x02033000`-`0x02033FFF` | 4 KiB | after the BG3 map (`0x02032000`, 0x1000 B). Candidate |
| `0x02008125` (3.7 KiB), `0x02010800` (2 KiB), `0x0201B800` (2 KiB) | | small |
| tails `0x02026688`, `0x02029688`, `0x0202C688`, `0x0202F688` (10 KiB each) | | **not free**: these are the clipdata and BG0-BG2 map buffers, and bigger rooms use them |

- IWRAM: the canary over `0x03005630`-`0x03007BFF` (9.7 KiB) stayed intact, so the stack did not dip below
  `0x03007C00` in this short session. VERIFIED.
- MARS also uses part of that IWRAM (for example `graphics_reload_flag` `0x03005671`, report 02) and EWRAM
  `0x02037200`. ASSUMED that its total use is small; not audited.
- Conclusion: (b) and (c) fit comfortably. (a) does not.

**Recommendation: (b), delivered as (c) first.** Keep (a)'s one good idea as a test oracle. Run vanilla Aria in the
headless runner and compare Soma's per-frame trace against the Fusion-hosted Soma for the same inputs (spike S6).

---

## 3. Fusion-side integration design

The anchor addresses are from report 01 (metroidret/mf, VERIFIED there). "MARS" means mars-fusion-asm (GPL-3.0),
which we would build on.

| Concern | Design | Notes |
|---|---|---|
| Replace Samus's update | Hook `SamusUpdatePhysics` (0x08004E68) / `SamusUpdate` (0x080063F8) and `SamusUpdateCollisionData` (0x08004FEC). When `gCharacter == SOMA`, run `SomaUpdate`. It writes `gSamusData.xPosition/yPosition` (+0x16/+0x18, quarter px), `direction`, `x/yVelocity`, a neutral `pose` (standing, mid-air, crouched or morph-like for slide) and `drawDistance*` (+0x24..+0x2A) from Soma's hurt box | **Samus proxy.** Camera `ScrollProcessGeneral` 0x08069ED0, `BgClipCheckTouchingTransitionOrTank` 0x0806C138 (doors, tanks) and sprite AI all read `gSamusData`, so they keep working. INFERRED; spike S2 |
| Drawing | Replace `SamusCallUpdateGraphics`, `TransferSamusGraphics` 0x0800DF94 and `SamusDraw` 0x0800C594. A VBlank DMA copies Soma's current frame tiles from Aria's pages straight to OBJ tiles 0x00-0x7F (Samus's rows 0-3) and the palette to OBJ palette 0. OAM goes into `gOamData` 0x03000DE8 | Measured: **both games use 2D OBJ mapping** (DISPCNT `0x5F00` Fusion, `0x1F00` Aria, bit 6 clear), and both put the player on palette 0. Soma's 2 x 64-tile blocks (player + weapon) equal Samus's 128-tile area. Soul effects use Fusion's beam/missile tile and palette areas. How Aria picks a page and a frame per animation (animation type 3) is **not traced** (S3) |
| Sprite hits Soma | Patch `SpriteUtilTakeDamageFromSprite` 0x0800FE18 (called from `SpriteUtilSamusAndSpriteCollision` 0x08010220). In Soma mode: `dmg = scale(spriteStats.damage) - DEF/2` against Soma HP. Set Soma's hurt state, knockback (−1.5/−2.0 px/f) and i-frames. Do not touch `currentEnergy` | Fusion contact damage is 15-99 and Soma's HP starts at 320. Recommended multiplier is about 1.0-1.5 (decision D5). Special grabs (Zazabi, Yakuza, Omega, SA-X beam) need per-case handling |
| Soma hits sprites | A new hit pass after `ProjectileUpdate`. For each live attack box (the weapon frame's hitbox from Aria data, or a soul projectile), AABB-test `gSpriteData[24]` (0x03000140), gate on `ProjectileGetSpriteWeakness`, deal damage through the `ProjecileDealDamage` (0x080835F8) path and set the sprite's i-frames. Respect `SP_IMMUNE_TO_PROJECTILES` | Using Fusion's own weakness gate keeps Fusion's enemy gates working |
| Attack class to weakness flag | Melee weapon → `BEAM_BOMBS` 0x02. Heavy weapon or charged → also `CHARGE_BEAM` 0x01. Bullet soul → `MISSILES` 0x08. High-MP bullet → `SUPER_MISSILES` 0x04. Screen or AoE soul → `POWER_BOMB` 0x10. Black Panther or rush → `SPEEDBOOSTER_SCREW_ATTACK` 0x20. Ice element → `CAN_BE_FROZEN` 0x40 (freezes) | Per-soul data table, randomizer-editable |
| Damage rescale | Fusion enemy HP is 4-135 for normal enemies (bosses up to 4500). Samus deals 2-50 per projectile. `fusionDmg = clamp(round(ariaDmg / K), 1, 255)`, with K ≈ 8-12 (so a level-1 short sword does about 2-3 and a strong late weapon about 20-30). Optionally scale by a Soma level curve | Decision D5. ASSUMED magnitudes; tune in play-tests |
| Blocks | Call `BlockCheckClipdataAction` (0x0806ACBC) with the matching `CAA_*` action from the attack box: weapon → beam/shot; bullet soul → missile; AoE soul → power bomb; Black Panther dash at ≥ 4 px/f → speed booster; rush souls and Kicker dive kick → screw attack; a "bomb" red soul (designated) → bomb, including chains | Fusion `sBlockWeaknesses` decides. These become logic tokens |
| Hatches | `BgClipCheckProjectileHitHatch` 0x0806CB44 opens any hatch hit by any projectile when `lockType <= securityHatchLevel`. Call it with Soma's attack boxes | Keycards stay character-agnostic items (MARS `LEVEL_0..4`) |
| Ladders (vertical and horizontal) | **No Soma equivalent.** Option 1 (recommended): patch-time room edits that add platforms beside ladders and tunnels (MARS `level_edits` pattern). Option 2: a new Soma climb state (non-canon, about 1-2 agent-weeks) | Inventory ladder rooms (spike S7) |
| Ledge grab, wall jump | None for Soma. Logic treats 4-5 block ledges as needing double jump, and Hi-Jump or wall-jump heights as needing Hippogryph or Giant Bat | Section 4 |
| Morph tunnels (16 px) | Slide (hurt box 12 px tall, measured), **if** Soma's terrain head-check during a slide is ≤ 16 px (not measured: S1). Otherwise Giant Bat form | aos_rando already treats bat as a slide substitute |
| Elevators, save, navigation, recharge, security and data pads | **Delegate:** when Soma touches the pad or elevator trigger, hand control to Samus's pose code (`SPOSE_ON_SAVE_PAD`, elevator poses, ...) and draw a fixed Soma frame. Return to Soma on exit | Avoids re-implementing scripted sequences. Save and recharge must also refill Soma's HP/MP and serialise his state |
| Water | Fusion water clip behaviour → Soma's underwater flag (state byte 3, bit 0x01) and Aria's underwater physics. Skula: normal movement underwater. Undine: walk on the surface (stand on the water top) | |
| Heat, cold, lava, acid | `SamusHazardDamage` 0x08006290 drains 1 energy per tick. In Soma mode drain Soma HP instead. Protection from armor/soul resist bits (`0x02013400` element resistances), or a shared "Varia/Gravity" item | Randomizer decides |
| HUD | First version: reuse Fusion's HUD. Energy digits show Soma HP (up to 4 digits, tanks hidden). The missile counter shows MP. A small red-soul icon goes in the PB slot | `HudDraw` internals not studied; S8 |
| Menus | First version: SELECT cycles the equipped red soul, L+SELECT the blue. Full version: a new soul/equip subscreen inside Fusion's pause (large) | |
| X parasites | Yellow X → HP, green (missile) X → MP, red X → full HP + MP. Kills grant EXP from a per-sprite table (randomizer-generated, about 0.5 x Fusion spawn HP x K). Soul drop: per-sprite-ID soul table and drop chance, using a new pickup sprite. MARS's `ObtainUpgrade` gains new `Upgrade_*` ids for souls (report 02, section 6) | |
| Death | Soma HP ≤ 0 → Fusion's death sequence (Samus death pose code), drawing Soma's death frame. Game over and continue reload Fusion's save | |
| Saving | Fusion slot (0x1200 B) plus a Soma block of about 0x200 B: Aria player block 0x190 plus level/EXP and soul ownership | SRAM budget is shared with the save-design study. Fusion uses about the full 32 KiB (report 13) |
| Inputs | Aria defaults (measured `0x02013398`): attack B, jump A, ability/backdash L, guardian R. Up+B fires the bullet soul | No clash with Fusion's in-game mapping once Samus code is bypassed |
| What MARS already changes | Non-linear `CheckEvent` flags, open security, data rooms and bosses grant location items, `ObtainUpgrade` takes any id, tank-majors sprites, Warp-to-Start, room edits, start location | Fork mars-fusion-asm. Soma hooks are added as a new `src/soma/` group (decision D7 on GPL) |

---

## 4. Physics: measured numbers against Fusion geometry

Measured on vanilla Aria, first room, flat floor (`phys_aria.py`, `phys_aria2.py`). Room position is screen
`+0x40/+0x44` plus camera `0x0200A098/9C` (16.16). Fusion blocks are 16 px. VERIFIED unless tagged.

| Metric (Soma) | Value | In Fusion blocks |
|---|---|---|
| Walk / air horizontal | 1.5 px/f (both) | |
| Jump initial vy | −4.953 px/f (`0x080192FC` = −0x4F400, consistent with the measured −4.727 after one gravity step) | |
| Gravity (normal) | 0.2266 px/f² (0x3A00) | |
| Jump apex, A held | **51.8 px** at frame 23 | 3.2 |
| Jump apex, 1-frame tap / 6-frame hold | 4.75 px / 25.0 px (variable height; release cuts vy) | |
| Running jump distance | 1.5 px/f horizontally the whole time. 103.5 px covered in 70 frames | |
| Double jump (bit 2) | second vy0 ≈ −4.1 px/f. Apex 77.3 px (second press at frame 13), **87.3 px** (second press at the apex) | 4.8-5.5 |
| Hippogryph (bit 4, L in mid-air) | vy0 ≈ −10.0 px/f, gravity 0.68 px/f² in state 5. Total apex **240.5-240.7 px** when started 13-21 px up (≈ 220-227 px gained) | ≈ 14-15 |
| Terminal fall speed | 8.164 px/f (Samus 6.875) | |
| Long fall | hard-landing state 4 | |
| Slide (bit 1, Down+A) | 3.125 px/f, decelerating; **53.6 px** in about 16 frames | 3.4 |
| Backdash (L; **needs bit 0**: no backdash without it in this test) | peak 3.59 px/f, **43.1 px** in about 22 frames | 2.7 |
| Hurt box standing | x −6..+6, y −32..−4 (12 x 28) | 2 blocks tall |
| Hurt box crouched | x −5..+7, y −16..−2 (12 x 14) | < 1 |
| Hurt box sliding | x −8..+8, y −12..0 (16 x 12); attack box x +4..+26, y −12..0 | < 1 |
| Terrain (head) box | **not measured** (S1) | |

Samus reference, measured here in the vanilla Docking Bay (`phys_samus.py`): plain jump apex **70.75 px** (4.4
blocks), Hi-Jump **104 px** (6.5 blocks). Report 08 derived 75 px and 126 px; the measured values supersede those.

| Fusion geometry | Samus answer | Soma answer | Consequence |
|---|---|---|---|
| 3-block step | jump | jump (51.8 px) | OK |
| 4-block ledge (plain-jump Samus) | jump (70.75 px) or ledge grab | **double jump needed** | Early Fusion rooms gate a jump-only Soma. Malphas must be early in logic, or the rooms edited |
| 5-6 block ledge | Hi-Jump (104 px), wall jump | double jump reaches 5.5 blocks; Hippogryph beyond | Hi-Jump-gated places need Hippogryph |
| Shafts (Space Jump, shinespark, wall-jump chimneys) | Space Jump, wall jump | Hippogryph (one ~15-block boost per airtime), Giant Bat | Per-room logic |
| Morph tunnel 1 block (16 px) | morph | slide (hurt box 12 px; terrain box unknown) or bat | S1 decides |
| 2-block corridor (32 px) | standing (31 px) | standing hurt box top at −32 | **Tight**: if the terrain head-check is above 32 px, Soma must crouch-walk or slide. S1 |
| Speed-booster runways | 5 px/f boost | Black Panther 4 px/f (report 08, not measured) | Map Panther to the speed-break logic token |

---

## 5. Scope options and effort

Effort is in agent-weeks (aw) of implementation, assuming the lead reviews. INFERRED from the size of the surface
above. It excludes the cross-game transition, saves and HUD design owned by other studies.

| Tier | Contents | Effort |
|---|---|---|
| **S: spikes S1-S6** | Section "Spikes, in order" | 3-4 aw |
| **First playable Soma (stage 2)** | Proxy hook. Walk, jump, double jump, Hippogryph, slide, backdash. 1H, 2H and spear weapon classes (Aria weapon records, frame hitboxes). Contact damage both ways with the weakness mapping. Shot/missile/bomb/speed/screw blocks and hatches. HP/MP on the reused HUD. 5 red souls (projectile archetype: e.g. Skeleton bone, Axe Armor axe, Killer Fish, Merman). 2 blue (Flying Armor float, Giant Bat). 3 yellow (Skula, Undine, a resist soul). X-parasite → HP/MP. Pads delegated to Samus code. Death. Ladder rooms edited | 3-5 aw on top of the spikes (about 6-9 aw total) |
| **Fully playable** | All weapon classes (fists, axes, guns, Valmanway, Excalibur's effects, about 59 weapons). Souls as data-driven archetypes covering about 30 red, 10 blue and 10 yellow souls plus all 6 ability souls. EXP and levels. Soul drops from Fusion enemies. An equip/soul subscreen. Underwater physics. Element resists vs Fusion hazards. Boss interactions (Zazabi/Yakuza grabs, Nightmare gravity, SA-X, Omega). Save integration. Differential parity tests | +4-6 agent-months |
| **Cut or defer** | Chronomage time stop (needs every Fusion sprite to honour a freeze; Fusion has a freeze timer per sprite, which may make it possible later). Soul trade, Doppelganger set swap. Summon familiars with AI (Fairy, Imp, Devil, etc.). Screen-effect souls (Graham-type, Death scythe). Julius mode. Hard mode. Valmanway's projectile storm (CPU). Most passive "stat-only" yellows can be cheap stat tables | defer to post-1.0 |

Soul counts: 55 red, 24 blue and 35 yellow named souls (114, report 08). Table code pointers resolve to 46
distinct functions (VERIFIED here), so many souls share archetypes. That is the basis for the data-driven plan.

---

## 6. Staging, riskiest unknowns first

1. **S2 proxy hook (risk: can Fusion run with Samus's update replaced?).** Hook `SamusUpdate`. A box character
   moves with measured Soma constants on Fusion clipdata and writes `gSamusData`. Check that the camera, doors,
   tanks, sprite contact and room transitions all still work.
2. **S1 terrain box.** Soma's head and foot probe offsets, standing, crouched and sliding. This decides morph
   tunnels and 2-block corridors.
3. **S3 sprite path.** Trace Aria's animation type 3: page selection, frame parts, keyframe hitboxes. Render Soma's
   idle, walk, jump and slide in Fusion rows 0-3 with palette 0.
4. **S4 combat.** Weapon attack boxes against `gSpriteData` with the weakness gate. Contact damage to Soma HP.
5. **S5 RAM and MARS coexistence.** A whole-game EWRAM watch (several shorter sessions over saves, a boss, an
   elevator, a cutscene). Audit MARS's IWRAM and EWRAM use.
6. **S6 parity harness.** Feed the same inputs to vanilla Aria and to the Fusion-hosted Soma, and diff the
   per-frame (x, y, vx, vy, state).
7. Stage 2 build (first playable). Then the soul archetype engine. Then menus, EXP and drops. Then bosses.

---

## Experiments run

All runs were under 10 s of wall time, one at a time, using DS's prebuilt `aos-runner-1.1.0` through a Python driver
(`tools/spikes/soma-in-fusion/emu.py`, standard library only, `python3 -I`). Nothing was written inside DS.

| What | Command | Result |
|---|---|---|
| Boot Aria to control | `python3 -I tools/spikes/soma-in-fusion/boot_aria.py` | Control at frame 4119, room `0x0850EF9C` (sector 0, room 0). Buttons B/A/L/R. HP/MP 320/80. Standing hurt box {−6, −32, 12, 28}. State `build/soma-in-fusion/aria-control.state` |
| Soma physics, pass 1 | `python3 -I tools/spikes/soma-in-fusion/phys_aria.py` | Walk, jump, tap, hold, crouch, slide and Hippogryph numbers (section 4). Ability bits 1, 2 and 4 identified. 1.6 s |
| Soma physics, pass 2 | `python3 -I tools/spikes/soma-in-fusion/phys_aria2.py` | Double jump, Hippogryph and slide traces. Backdash needs bit 0. Terminal speed 8.164 px/f |
| Fusion boot to control | `python3 -I tools/spikes/soma-in-fusion/boot_fusion.py "<key list>"` with `SAVE=fusion-try.state` (key list: START, then A every 60 frames for 260 presses) | In game (`0x03000BDE` = 1) at about frame 20,900, Docking Bay. State `build/soma-in-fusion/fusion-try.state` |
| Samus reference jump | `python3 -I tools/spikes/soma-in-fusion/phys_samus.py` | Plain 70.75 px, Hi-Jump 104 px |
| Fusion free RAM | `python3 -I tools/spikes/soma-in-fusion/ram_fusion.py build/soma-in-fusion/fusion-try.state` | EWRAM zero runs 103 KiB, 86 KiB untouched after play. Holes listed in section 2. IWRAM `0x03005630`-`0x03007BFF` untouched |
| OBJ mapping, VRAM, palettes | `python3 -I tools/spikes/soma-in-fusion/vram_probe.py` | Both games use 2D mapping. Soma: tiles `0x390`/`0x398`, palette 0. Weapon: tile `0x352`, palette 1. Aria VRAM map `0x080E2B04` slot F = `0x390` |
| Static closure (Ghidra list) | `python3 -I tools/spikes/soma-in-fusion/closure.py --detail` | 109 functions / 28 KB stopping at services (lower bound); 72 service entry points |
| Static closure (recursive descent) | `python3 -I tools/spikes/soma-in-fusion/closure2.py` | 228 functions, 90.5 KB code + 11.3 KB literals. 90 service targets. RAM literal profile (section 1.2) |
| Disassembly | `DS/.tools/node/bin/node DS/tools/re/thumb-disasm.js <aria rom> <off> <len> <base>` at `0x08042884`, `0x0801C7BC`, `0x08001A00`, `0x08001C1C`, `0x08002188`, `0x08032AB8` | Hit-box table, ability-bit test, collision cell addressing |

---

## Alternatives considered

| Alternative | Why not (now) |
|---|---|
| (a) Guest runtime of Aria's code | About 150 KiB RAM sandbox (or about 40 KiB with literal remapping) against at most 12 KiB measured holes. 90 service adapters. IWRAM block `0x03002CB0` collides with Fusion's IWRAM. Undecompiled asm. Kept only as a test oracle (S6) |
| Run Soma by switching to the Aria engine with Fusion rooms converted | That is "Fusion rooms in Aria", a different project. Room, enemy and AI conversion is far bigger than porting a player |
| Decompile Aria's player (cvaos `code_08014548.s`) to C, then port it | A good long-term reference and the code is symbolic, but it is the same RAM-coupling problem as (a) unless rewritten anyway. It also produces Konami-derived C that should not be committed |
| Buff Soma's jump to Samus's 70.75 px | Possible as a randomizer option. It breaks Aria-side fidelity and the lead community's expectations; offer it as a setting, not the default |
| Reduced Soma only (c) forever | Fine as v1. "Fully playable" is the stated goal, so (c) is a stage, not the end |

---

## Spikes, in order

| # | Name | Goal | Success criterion | Effort |
|---|---|---|---|---|
| S2 | Proxy hook | Replace Samus's update, collision, graphics and draw with a stub character in a MARS build | The box character walks and jumps with Soma's numbers, passes 3 doors and an elevator (delegated), takes sprite contact, and the camera follows. No watchdog failures over 5 minutes of scripted input | 4-5 days |
| S1 | Soma terrain box | Find the head/foot/side probe offsets (calls to `0x08001C1C`, `0x08001E58`, `0x0800207C` in `0x08014A04`) for standing, crouched and sliding. Confirm in-game with a 16 px and a 32 px gap (collision edit or a found room) | A table of probe offsets; yes or no for "slide fits a 16 px tunnel" and "stand fits 32 px" | 1-2 days |
| S3 | Soma rendering | Trace the animation type 3 page/frame path (`SpriteAnimate` 0x0803F17C, `EntityChangeAnimation` 0x0803F2C8, VRAM index F). Render 4 animations in Fusion | Pixel match against Aria screenshots for 4 animations | 4-5 days |
| S4 | Combat both ways | Weapon attack box against Fusion sprites with the weakness gate and damage scale. Sprite contact into Soma HP | Kill a Hornoad, fail on a Geron with a melee weapon, break a shot block, open an L0 hatch, take damage with i-frames | 3-4 days |
| S5 | RAM and MARS audit | A whole-game EWRAM canary watch in short runs (≤ 60 s each) across save, boss, elevator and cutscene. List of MARS RAM symbols | A confirmed ≥ 8 KiB EWRAM block, or an IWRAM budget, for Soma | 2 days |
| S6 | Parity harness | Same inputs into Aria and into Fusion-Soma, diff the traces | Walk, jump, double jump, slide and backdash traces equal to ±1 px over 120 frames | 2-3 days |
| S7 | Ladder and tunnel inventory | Count Fusion rooms with ladders, monkey bars and morph tunnels, using the Fusion data (clip behaviours) | Per-room list sized for room edits | 1-2 days |
| S8 | HUD hijack | Show Soma HP/MP in Fusion's HUD | Numbers update with damage and MP use | 2 days |

---

## Decisions needed from the lead

| # | Question | Options | Recommendation |
|---|---|---|---|
| D1 | Implementation approach | (a) guest runtime / (b) new code / (c) reduced first | (b), delivered as (c) first; (a) only as a test oracle |
| D2 | Soma's physics in Fusion | real Aria numbers / buffed to Samus heights / setting | Real numbers by default, with logic gates and room edits; buffed jump as an optional setting |
| D3 | Ladders and monkey bars | room edits / a new Soma climb move | Room edits (non-canon moves would surprise the Aria community) |
| D4 | Soul scope for 1.0 | about 10 souls / about 50 souls as archetypes / all 114 | About 50 archetype souls plus all ability souls. Defer time stop, familiars, soul trade |
| D5 | Damage model | divide Aria damage by K / rescale Fusion enemy HP / level-scaled | Divide by K ≈ 8-12, plus a Soma-mode contact damage multiplier; tune in play-tests |
| D6 | EXP and levels inside Fusion | on (EXP per kill) / off (fixed stats per item) | On, with a per-sprite EXP table generated by the randomizer |
| D7 | Build on MARS (GPL-3.0) for the Fusion half | yes / re-derive from the MIT decomp | Yes. The whole randomizer then ships under GPL-3.0 |
| D8 | Where Soma's state is saved | Fusion SRAM slot extension / shared cross-game block | Shared cross-game block (coordinate with the save study) |

---

## Not checked

- Soma's terrain collision box and its probe offsets (S1). The hurt boxes above are not terrain boxes.
- The animation and graphics streaming path (animation type 3). Exact tile footprint of the largest Soma frames,
  weapon swings and soul effects. How many OBJ tiles and palettes souls need at peak.
- Which Aria ability soul maps to each bit (backdash on bit 0 measured; names inferred). Black Panther, rush, bat and
  Kicker speeds, and underwater physics: not measured.
- Fusion free EWRAM over the whole game. Only a short session was watched; cutscenes, bosses, the SA-X, saving and
  the ending were not. IWRAM stack depth in heavy scenes. MARS's own RAM use.
- CPU headroom in Fusion for Soma plus soul projectiles (Fusion halts about 10 times per frame, per report 12; idle
  budget not measured).
- Fusion `HudDraw` internals, the pause/status screen code, and the death and game-over pose path.
- Whether Samus's scripted pose handlers (pads, elevators) run correctly when Soma's state is substituted (S2).
- The sound port: Aria SFX/voice ids into Fusion's MP2K-derived driver.
- The Ghidra function list is third-party (Xanthus). Soul bands were sized by recursive descent, which can still
  miss functions reached only through RAM tables. The code-size figures are therefore ±20%.
- The effort estimates are judgement, not measured.
