# Samus in the castle: HUD, pickups, damage scale, menu and rewards

Research note for architecture milestone M5 ("traits; pickups; HUD and quick-menu"). Written 2026-11-11 during the
one-hour push. It changes no game code. It covers everything around Samus in Aria that is not her movement.

- Scripts: `tools/spikes/samus-hud-items/` (`hud_probe.py`, `enemy_scale.py`).
- Outputs (git-ignored): `build/samus-hud-items/` (`hud_probe.json`, `enemy_scale.json`, screenshots).
- No ROM bytes here or in the scripts: addresses, counts, register values, tile indices and summary statistics only.
- Addresses are vanilla bus addresses (Aria USA `A2CE`, Fusion USA `AMTE`). In the combined image add Aria's delta
  from `layout.json` (`python3 tools/layout.py aria ADDR`).
- Tags: **VERIFIED** (measured or read this session, method given), **INFERRED**, **ASSUMED**.
- `JuliusMode` below is the byte at 0x02013266 (cvaos calls it `currentCharacter`; 0 = Soma).

## Summary

1. **HUD.** Aria's HUD is a 13x5-cell frame on BG0 plus three 8x8 OBJ digits. Samus's HUD fits in the same frame
   with no new layer, no new palette and about 6-8 new BG tiles. The energy digits reuse Aria's digit glyphs, and the
   HP-bar row shows energy tanks. Missile and power-bomb counts take about 5 more OAM entries that use the same digit
   tiles. (Verifier: measured in an ordinary room only. The SELECT map and the START menu take BG0 over and draw no
   HUD at all; boss rooms and dialogue were not measured. See "Independent verification".)
2. **Energy model.** While Samus is the hero in the castle, keep her energy in Aria's own HP words (current at
   0x0201327A, max at 0x0201327E). Copy it to and from Fusion's `gEquipment` at swaps and crossings. Aria's HUD, damage,
   death and healing paths then work for her with almost no code, but level-up, the save and several souls also write
   or read these words (see section 2, verifier's list), so the proxy needs guards. Missiles and power bombs need their own counters,
   because Aria's MP regenerates.
3. **Damage both ways.** Use one convert hook in each direction, with seed-tunable factors.
   - Enemy hits on Samus: energy = Aria damage at DEF 0 × k. A good default is k = 0.5; the medians give 0.3-0.73.
   - Samus's weapons on enemies: Fusion damage × s fed into Aria's own formula, so DEF and weaknesses still apply.
     The default is s = 17. (Verifier: a single s is not sane late in the game. At s = 17 Aria's DEF step floors
     Samus's uncharged beams at 1 damage against Julius, Graham and Chaos, and Chaos takes 173 missiles. See 3.4.)
4. **Pickups.** Keep `JuliusMode` at 0 so every pickup spawns (AD-13 option c). Under AD-20, everything collected goes
   into the shared item pool (CGI), and the inventory of the hero that owns the item type receives it. Fusion items
   placed in the castle need a new pickup kind (9). That kind needs one jump-table extension in the collect handler and
   one create path.
5. **Menu.** Vanilla Aria opens the pause menu only when `JuliusMode == 0`, so the menu does not depend on the hero.
   The smallest menu that works is Aria's own START menu with the Soma-only pages blocked or read-only, plus one Samus
   status page (AD-35). SELECT's map works for any hero.
6. **Rewards.** Samus's kills still grant Aria experience, and that experience goes to the one shared level. Drops and
   souls still fall and go to the pool. Optionally, Fusion-style energy and missile refills drop as well.

## 1. HUD: where and how

### 1.1 What Aria draws (VERIFIED)

`hud_probe.py` loads the samus-in-aria study's in-game state (`build/samus-in-aria/control.state`, vanilla Aria,
level 1, HP 320/320, MP 80/80). It runs 30 frames and reads the registers, the HUD entity, OAM and the BG0 map.

| Item | Value | How |
|---|---|---|
| DISPCNT | 0x1F00: mode 0, BG0-3 and OBJ on, 2D OBJ mapping | IO read |
| BG0CNT | 0x1C00: priority 0, char block 0, screen block 28 (0x0600E000), 4 bpp, 256x256 | IO read |
| HUD entity | one, in restricted slot 0x16; update 0x0804306D, draw 0x08042E99 | entity slots 0x16-0x19 read |
| HUD frame and bars | BG0, columns 0-12, rows 0-4: 40 non-empty cells, tiles 520-588, all palette 13 | BG0 map read |
| HP number | 3 OBJ entries of 8x8 at (6,6), (11,6), (16,6); OBJ palette 7; priority 0 | OAM read |
| Digit glyphs | OBJ tile = 128 + digit. HP 320 gave tiles 131, 130, 128 | OAM read |
| Bars | When HP was set to 100 and MP to 20, 11 BG0 cells changed: row 1 columns 7-11 (HP bar) and row 2 columns 6-11 (MP bar). The OBJ digits changed tiles. No other cell changed | write, run 90 frames, re-read |
| Readout | The digits roll toward a new value over many frames. After 90 frames, HP 100 showed "144" and HP 1234 showed "316" | screenshots `hud-hp100-mp20.png`, `hud-hp1234.png` |

So the HP and MP bars are BG0 map cells that the HUD update rewrites. The HP number is OBJ. There is no MP number.
- Hiding BG0 or OBJ through DISPCNT did not work in this probe: the game rewrites DISPCNT every frame (VERIFIED: it
  read back 0x1F00), so the hide screenshots show nothing new. The cell and OAM data above are the evidence.
- The readout does show 4 digits (VERIFIED by the verifier, `verify_hud.py`: HP and max HP set to 1234, after 400
  frames OAM held 4 HUD digits at x 4, 9, 14, 19, screenshot `build/verify-samus-hud-items/v-hp1234.png` reads "1118",
  still rolling). The fourth digit spills slightly past the circle. Samus's 2099 fits.
- The HUD is absent on the SELECT map and the START menu (VERIFIED by the verifier, same script): on the map DISPCNT is
  0x4100 and BG0 holds 159 map cells (tiles 1-817, palette 0); in the menu DISPCNT is 0x1300 and BG0 holds menu cells
  (tiles 768-816, palettes 3-4); neither has OBJ in the HUD corner. A Samus HUD must therefore be redrawn when the
  game returns from either screen, as the vanilla one is. Boss rooms and rooms with dialogue were **not** measured.

### 1.2 What Samus needs (VERIFIED from `ref/mf` `include/constants/samus.h`)

- Energy: 99 to start, +100 per tank, at most 20 tanks (2099). Fusion's own HUD shows the energy in the current tank
  (2 digits) and one square per tank.
- Missiles: +5 per tank, at most 255. Power bombs: +2 per tank, at most 254. Each needs a 3-digit count and an icon.
- MARS can change these amounts. Read them from MARS's `gEquipment` layout, not from mf constants (review-samus-in-aria
  change 3).

### 1.3 Proposal: one frame, two layouts

The layouts below keep Aria's frame, layer and palettes.

| Element | Soma (vanilla) | Samus |
|---|---|---|
| Circle digits (3 OBJ, tiles 128+d) | HP | Energy in the current tank, 2 digits. The third digit is blank or shows the tank count when there are more than 9 tanks |
| HP-bar row (BG0 row 1, 5-6 cells) | HP bar | Energy-tank squares, 2 per 8x8 cell. That is 10-12 tanks in one row; use row 2 for tanks 13-20 |
| MP-bar row (BG0 row 2) | MP bar | Second tank row, or empty |
| New OBJ to the right of the frame | none | Missile icon + 3 digits; power-bomb icon + 2-3 digits: 7-8 OAM entries |

**Mechanism.** Do not repoint the shared literal at 0x08043104. Diamondsoul and Xanthus already use it as a frame
hook, and review-character-swap M4 warns against building on it.
- The swap service already deletes and re-creates the HUD entity (feasibility-character-swap step e). For Samus it
  creates the HUD with `GetEntitySlot(0x16, 0x19, samus_hud_update)` in place of `CreatePlayerHPDisplay` 0x080430B0.
- `samus_hud_update` reads Samus's energy and ammo and writes the BG0 cells of rows 1-2. It places the OBJ digits
  through Aria's sprite list. INFERRED.
- The vanilla HUD's own rolling counter and bar code can stay as they are when energy sits in Aria's HP words (section
  2). In that case Samus's HUD changes only what the bar rows mean.

**Tile and palette budget.** INFERRED from the table above. The free space next to tiles 520-588 is not measured.
- BG tiles: 2 tank tiles (empty, full; a half-full tile pair if 2 per cell) and 2-4 icon tiles if the icons sit on BG0.
  That is about 6-8 tiles of 32 bytes, about 256 B.
- If no free BG tiles are found, overwrite the MP-bar fill tiles' graphics while Samus is active and restore them at
  a swap. The MP bar means nothing to her.
- OBJ tiles: none new for the digits, since they reuse tiles 128-137. 2 tiles for the missile and power-bomb icons,
  unless they are on BG0.
- Palettes: none new if the tank and icon art is drawn in BG palette 13 and OBJ palette 7 colours (ASSUMED that those
  colours read well).
- OAM: about 8 more entries. Headroom is **not established**: the probe counted all 128 entries as "not disabled",
  but Aria may park unused entries off screen instead.

## 2. Energy and ammo: where the numbers live

**Proposal (INFERRED): an HP-word proxy.** While Samus is active in the castle, Aria's current and max HP words hold
her energy.
- Aria's `DamagePlayer` 0x08021654 already subtracts from current HP, and at HP <= 0 sets the death flag and starts
  game over (cvaos `src/code/code_080211F0.c`, VERIFIED by reading). So death, the damage number pop-up, healing
  items, save-statue refills and the HUD all work with no new code.
- Copy energy from `gEquipment` into these words when she becomes active (swap or crossing), and back when she
  leaves. Do the same with Soma's HP and max HP in his hero record.
- Missiles and power bombs: do **not** use MP. Aria refills MP over time, and Soma's MP rules would leak to her. Keep
  them in her own record (the MARS `gEquipment` copy), drawn by the Samus HUD.
- Fusion's per-room energy and ammo cap rules stay hers.
- Risk: Aria code that reads max HP for Soma's formulas (hard-mode damage uses `maxHP >> 4`; growth) would read her
  energy. Hard mode is off by default, so this is acceptable for a prototype.
- **Verifier: other readers and writers of the HP words.** The claim "with no new code" is too strong. Read in cvaos
  this session (VERIFIED by reading; the asm list is the literal references to 0x1327A and 0x1327E only, so it is a
  lower bound):
  - **Save.** The Aria save writes and reads 0x190 bytes from 0x0201325C (`src/code_08012744.c`, `WriteAndVerifySramFast`
    and `gReadSramFast`), which covers both HP words. Saving while Samus is active stores her energy as Soma's HP and
    max HP unless the swap-back runs first or the save is hooked.
  - **Level-up.** `sub_08033CAC` (`src/code_08033CAC.c`) adds 12 to max HP per level. A level gained from a Samus
    kill would raise her max energy by 12, and Soma would miss it. Section 6's "level-ups raise Soma's stats only"
    needs a guard here.
  - **DamagePlayer itself** (`src/code/code_080211F0.c`, lines about 380-470) still runs Soma's rules around the
    subtraction: armour 0x17 negates 4 hits in 16, flag 0x2000 negates all hits, a hit above max HP / 4 sets the heavy
    hit flag (with 99 energy, any hit over 24), flags 0x40000 and 0x80000 call soul effects with the damage, and the
    status-ailment code (curse, petrify, poison bits) runs when `JuliusMode == 0`, which the proxy keeps at 0. So
    Samus would be cursed and petrified, and Soma's equipment and souls would protect her, unless the hook skips them.
  - **Healing and souls.** `sub_08021FEC` adds HP and clamps to max HP (potions). The asm also references the words
    in `SkillAluraUneUse`, `SkillGiantWormUse`, `SkillLubicantUse` (Soma's soul skills), the player update
    `sub_0801B0D8`, `sub_0801FEF8`, `sub_080213BC`, `Init_Player` `sub_08014548` (new-game HP = max) and some object
    code near `Object21Create`-`Object28Create` and `sub_08053B9C`/`sub_080B76E4` whose purpose was not read.
  - **Game over.** `DamagePlayer` at HP <= 0 sets HP to 0, sets a flag in the player state, and calls
    `sub_08021E50(7)` and `sub_0800C5A8(0)`. `sub_08011A44` (`src/code_080109F4.c`) also tests HP != 0. INFERRED
    that these are the death path; the game-over screen was not reached in an emulator session.

## 3. Damage both ways (script: `enemy_scale.py`)

### 3.1 The formulas (VERIFIED by reading cvaos)

- **Enemy → player**, `DamagePlayer` 0x08021654, normal mode: `max(1, (ATK*4 − DEF*2) >> 1)`, that is 2·ATK − DEF.
  A hit whose element word overlaps the player's resist mask (EWRAM +0x131FA, 0x020131FA) gives `>> 2` instead of
  `>> 1`. Curse doubles the result. Hard mode uses another formula.
- **Player → enemy**, `DamageEnemy` 0x0806E218.
  - raw = `GetPlayerDamage` 0x08021530 (stat × weapon factor / 16).
  - Then 0x0806B7D8 applies the enemy's weakness and resistance masks (enemy table +0x1A, +0x1C). A weak hit is ×2, or
    ×1.25 when the hit's element mask is exactly 1. A hit resisted in every one of its elements is halved.
  - Final = `max(1, (raw − DEF/2) × (256 − DEF) >> 8)`, with DEF at entity +0x3D. Bit 0x100 of a matched weakness
    gives 0, and bits 0x40, 0x80 and 0x800 have special effects (0x80 adds HP/4; 0x40 zeroes DEF). The meaning of
    those bits is INFERRED from the code paths.

### 3.2 The numbers (VERIFIED by script, vanilla ROMs)

Aria enemy table 0x080E9644, 113 records. "Boss set" = ids 0x0F, 0x21, 0x36, 0x3C, 0x45 and 0x6A-0x70. (Verifier:
0x0F is not a boss in the lead's knowledge base or in the boss list of fusecv's randomizer (read for reference; not reproduced here); it is the
one boss-set member with very low HP and gives the "min 50". The boss rows below therefore mix in one regular enemy.
Treat them as approximate.) Fusion =
`sPrimarySpriteStats` in `ref/mf` (124 sprites with both HP and contact damage above 0).

| Quantity | min | median | p90 | max |
|---|---|---|---|---|
| Aria regular HP (101) | 1 | 170 | 700 | 9999 |
| Aria boss-set HP (12) | 50 | 2600 | 6000 | 9999 |
| Aria regular ATK | 6 | 33 | 58 | 85 |
| Aria boss-set ATK | 22 | 52.5 | 100 | 110 |
| Aria regular DEF | 0 | 20 | 42 | 255 (one enemy) |
| Aria regular EXP | 1 | 90 | 550 | 3000 |
| Aria hit on Soma at DEF 5 | 7 | 61 | 111 | 165 |
| Fusion contact damage | 1 | 48 | 96 | 500 |
| Fusion spawn HP | 1 | 10 | 350 | 64000 |

- Soma starts with 320 HP (cvaos `sub_08033DA4`, VERIFIED), so a median regular hit costs him about 19%.
- Samus starts with 99 energy.

### 3.3 Proposal: enemy hits on Samus

- energy loss = `max(1, round((2·ATK − DEF_samus) × k))`, with DEF_samus = 0. Apply suits as factors, as Fusion does
  (`sSuitDamageReductionPercent`: Varia 0.3-0.9, Gravity 0.1-0.8 by enemy class). The default proposal is the SDRT_60_30
  row: Varia ×0.6, Gravity ×0.3.
- **As built (2026-11-13): the suits are a defence stat in Aria's own formula** (base 11, Varia +20 and Gravity
  +20, independent of each other and adding up),
  which gives Fusion's 60 / 30 reduction with no table of ours, and k = 1/2 stays until energy tanks are in the
  pool (`m4-samus-life.md` 5.1). The proposal below is what the study said before that.
- k = 0.727 makes the median Aria regular hit equal the median Fusion contact hit (48 energy; regular hits then run
  9-124, p90 84). k ≈ 0.3 keeps Soma's 19%-per-hit feel against 99 energy.
- **Default k = 0.5** as a seed setting. INFERRED, untested in play.
- Hook: one branch in `DamagePlayer` before the subtraction. (Verifier: the `JuliusMode` read at 0x08021866 is the
  status-ailment test *after* the subtraction, VERIFIED by disassembly and the cvaos C; it is not a ready-made hook
  site before it.) It already branches on `JuliusMode` at 0x08021866
  (feasibility-samus-in-aria 3.6).

### 3.4 Proposal: Samus's weapons on enemies

- Feed `round(fusion_damage × s)` as the raw value through a Samus attack type in `GetPlayerDamage` 0x08021530, and
  let 0x0806B7D8 apply DEF, weakness and resistance.
- Median shots to kill (DEF < 255):

| s | normal beam (2), regular | missile (10), regular | super (30), regular | missile, boss set | super, boss set |
|---|---|---|---|---|---|
| 6 | 90 | 4 | 1.5 | 61 | 18.5 |
| 8 | 26.5 | 3 | 1 | 44 | 13.5 |
| 12 | 11 | 2 | 1 | 28 | 9 |
| 17 | 7 | 2 | 1 | 19.5 | 6.5 |

- Below s ≈ 12, Aria's DEF subtraction floors the weak beams at 1 damage. That is why s matters more for the
  uncharged beam than for missiles.
- **As built (2026-11-13): s = 3, set by the lead**, chosen by damage per second against Soma's rather than by
  median HP (`m5-samus-castle.md` 7 and `00-lead-directives.md`, which outrank this study). Her growth is her own
  pickups and never Aria's levels, and each projectile of a shot is its own hit. The proposal below is what the
  study said before that.
- **Default s = 17** (the median-HP ratio; Fusion's medians are inflated by tiny X parasites). Optionally keep the
  uncharged beam at s ≥ 12 by itself.
- **Verifier: real enemies through s.** `verify_scale.py` (build/verify-samus-hud-items/verify_scale.json) puts
  named enemies through the same formula. Shots to kill at s = 17, vanilla stats:

| Enemy | beam 2 | ice 6 | charged ice 12 | missile 10 | super 30 |
|---|---|---|---|---|---|
| Ghost, Winged Skeleton (early) | 1 | 1 | 1 | 1 | 1 |
| Creaking Skull (first boss) | 9 | 3 | 2 | 2 | 1 |
| Manticore (early boss) | 24 | 6 | 3 | 4 | 1 |
| three highest-ATK regulars (ids 0x5A, 0x66, 0x69) | 134-334 | 19-47 | 8-20 | 10-25 | 3-8 |
| Julius | 6000 | 143 | 54 | 68 | 19 |
| Graham | 5000 | 120 | 45 | 57 | 16 |
| Chaos | 9999 | 455 | 132 | 173 | 42 |

  Early fights are fine (if anything too short). Late fights are not: against DEF 60-120 the subtraction `raw − DEF/2`
  eats most of a 34-200 raw hit, the uncharged beam does 1 damage, and Chaos needs more missiles than the 255 cap with
  no refills. The median table above hides this because the median regular enemy is early-game. A fix needs either a
  raw value that grows with Samus's upgrades much faster than ×17 (for example a bigger s for charged and upgraded
  beams), or Samus's hits skipping Aria's DEF step (Fusion has no DEF). Not decided; INFERRED from the numbers.
- **Verifier: enemy hits on Samus at k = 0.5.** Ghost 12 and Winged Skeleton 14 energy per hit (8-9 hits from 99);
  Creaking Skull 35 and Manticore 40 (3 hits from 99); top-ATK regulars 78-85 and Julius, Graham, Chaos 95-110
  (about 20-27 hits from 2099, 1-2 from 99). That is in line with Soma's own scale and looks sane, INFERRED, untested.
- MARS beam stacking sums the beams' damage first (ASSUMED until MARS parity is listed).
- **Elements.** The low 6 bits of an enemy's weakness and resistance masks are the elemental classes; the hit sound is
  chosen by the highest set bit.
  - Counts over 113 enemies: weak bits 0-11 = 41, 13, 2, 5, 2, 37, 20, 22, 17, 0, 0, 21; resist bits 0-11 = 6, 7, 6,
    4, 45, 6, 5, 5, 5, 5, 26, 5.
  - The names of the bits are **not established** here. Confirm them against DSVEdit before assigning Samus's weapons.
  - Proposal once named: give the uncharged beams the "strike" class, ice the ice or water class, plasma the fire
    class, wave the lightning class; give missiles a physical class and power bombs none (they hit everything, ×1).
- Freezing: Aria enemies have no generic freeze state (feasibility S9). Treat ice as damage only until that spike.

## 4. Pickups for Samus

### 4.1 What Aria does (VERIFIED by reading cvaos `src/code_0800F1FC.c` and asm `code_08040A38.s`)

- **Load_Entity, record type 4.** If `JuliusMode != 0` the pickup is deleted. If the var A flag bit is set in the
  bitfield at 0x02000360, nothing spawns.
  - Subtype < 5 → `sub_08044054` (item pickup, kind = subtype, var B = item).
  - Subtype ≥ 5 → `sub_08044980` (soul pickup, subtype − 5).
  - Type 5 is the same but only in hard mode. Type 6 appears only when the soul total is 1000.
- **Collect**, `PickupItem` 0x080441F8. It switches on entity +0x36 with `ldrb r0,[r0]` at 0x0804421E, `cmp r0,#8` at 0x08044220 and `bls` at 0x08044222 (verifier: corrected by
  disassembling the vanilla ROM; the first version put the compare 2 bytes early). Kinds
  above 8 fall to the common exit at 0x08044508.
  - Kind 0: `sub_08043BB0` and sound 0xB4 (hearts or HP; INFERRED).
  - Kind 1: money. It adds a table amount to gold at 0x02013290 and caps it at 999999.
  - Kinds 2-4: consumables, weapons and armour, through tables 0x08505B3C, 0x08505D3C and 0x085063B0, with the name
    message `sub_0800EF98`.
  - Kinds 5-8: souls.
- Candles (`CommonBreakableUpdate`) choose hearts or drops by reading `JuliusMode` live (feasibility-character-swap).

### 4.2 What each pickup means for Samus (proposal under AD-20, one global pool)

| Aria pickup | Samus active |
|---|---|
| Money | Shared gold, the same as for Soma. Hammer's shop could later sell refills |
| Hearts (kind 0) and candles | Keep `JuliusMode` 0, so candles drop Soma-style |
| HP and MP refills (potions on pickup) | HP refills energy through the proxy (section 2); MP refills nothing, or missiles in a variant |
| HP Max Up / MP Max Up | Go to Soma's record (pool item). Samus grows only by her own tanks |
| Weapons, armour, accessories | Into the pool and Soma's bag; the message still shows. She cannot equip them |
| Souls | Into the pool and Soma's soul list (one body, so they are the player's). No soul effect on her |

- Rule: **a pickup always grants its pool item. The item takes effect for the hero who owns its type.**
- This keeps the randomizer's logic independent of who walked over it.
- Pickups decided at spawn stay correct across a swap only if collect-time code reads the traits (character-swap
  table). With `JuliusMode` held at 0 nothing is deleted at spawn, so this holds.

### 4.3 Fusion items in the castle

What a Fusion item placed in the castle needs:

- **Record.** Type 4, with **kind 9** (subtype) and var B = the global item id.
  - Var A must be a free flag bit; 158-239 are unused (AD-19, VERIFIED there).
  - Subtype ≥ 5 currently routes to the soul creator. So Load_Entity needs a dispatch patch at 0x0800F374-0x0800F378
    (AD-19).
  - Alternative: keep the subtype below 5 and use an Aria "item" kind whose var B is a sentinel range. That is less
    code but collides with Aria's item tables.
- **Create.** A copy of `sub_08044054` that loads the Fusion item's graphics. Those are already in the image at native
  Fusion addresses (combined layout), so it takes an Aria OBJ allocation (`LoadOBJTilesGfx` 0x0803B800) and one OBJ
  palette row.
- **Collect.** Extend the 9-entry jump table: the bound check (`cmp r0,#8` at 0x08044220) sends kind 9 to a hook. The hook sets
  the CGI bit and the var A flag, applies the item to Samus's record (or queues it if Soma is active), and shows a name
  message through `sub_0800EF98`. That needs new string ids (Aria's string table is reached by id, `0x08506734`).
- **Cost:** about 1 aw, which is SP-11's Aria half. INFERRED.

## 5. Pause menu

- VERIFIED (cvaos `src/code_0800B700.c`, `GameModeInGameUpdate` case 1): **SELECT** opens the map for every hero.
  **START** opens the menu (`sub_080473F4`) only when `JuliusMode == 0`.
- With `JuliusMode` held at 0 (AD-13 option c), START already opens Aria's menu for Samus.
- Pages:
  - Still valid for her: the map, Config and button settings, the bestiary or enemy data (shared), and quit.
  - Pages that act on Soma (equip, soul set, item use, status) must be read-only or blocked while Samus is active.
    Item use could stay if HP potions refill energy through the proxy.
- **Smallest menu that works.** Aria's own menu, with the Soma pages blocked when the hero is Samus, plus one new
  **Samus status page**: energy, tanks, missiles, power bombs, beams, suits and abilities (AD-35's quick-menu).
  - Draw it as text and icons in the menu's existing BG layer.
  - No loadout toggling in the first version. MARS-style beam toggling can come later.
- The "Swap" entry (AD-34 fallback) belongs on the same page.

## 6. Experience, levels and drops

Proposals for the lead. Nothing here is decided.

- **Experience.** Samus's kills still grant Aria experience, and it goes to the **one shared level**. Under one body
  there is one player. If her kills earned nothing, a long Samus stretch would leave Soma under-levelled.
  - Level-ups raise Soma's stats only. Under the HP-word proxy this needs a hook: vanilla level-up adds 12 to the max
    HP word, which then holds Samus's max energy (section 2, verifier's list).
  - A variant: each level-up also gives Samus a small energy refill.
  - Aria's regular EXP runs 1-3000 (median 90), so no rescaling is needed.
- **Drops.** Keep Aria's `EnemyCheckDrops` (0x080684AE) for her kills. Items and souls go to the pool.
- **Refills.** Add Fusion-style refills: when Samus kills an Aria enemy, roll for a small energy or missile pickup, like
  Fusion's Health/Missile/Red X probabilities in `sPrimarySpriteStats`. Without refills she has no way to recover ammo in
  the castle except save statues.
- **Save statues.** Refill Soma's HP and MP; with the proxy they refill her energy. Add a missile and power-bomb refill
  in the same hook (ASSUMED location: the save-statue object 0x1C).
- **Death.** Through the proxy, energy 0 takes Aria's game-over path (VERIFIED by reading: the HP <= 0 branch in
  `DamagePlayer`; that it reaches the game-over screen is INFERRED, not run).
  Whether to show Samus's death pose first is a polish item.

## What was run and what was not

- Run:
  - `enemy_scale.py` on the vanilla Aria ROM and `ref/mf` source.
  - `hud_probe.py`: four emulator sessions of about 5 s each on vanilla Aria from an existing state, in AoS mode.
- Read: cvaos C and asm for `DamagePlayer`, `GetPlayerDamage`, `DamageEnemy` and 0x0806B7D8, `Load_Entity` pickup cases,
  `PickupItem` and `GameModeInGameUpdate`.
- Not run:
  - no combined-image run;
  - no code that draws a Samus HUD;
  - no measurement of free BG tiles or OAM headroom;
  - no element-bit names;
  - no gameplay check of k or s.

## What to build first

1. **HP-word proxy.** In the Samus-in-Aria prototype, copy her energy into 0x0201327A and 0x0201327E on create, and
   back on swap or crossing. Check that a hit lowers it, that the vanilla HUD rolls to it, and that 0 starts game over.
   Guard the save (swap back or hook before `WriteAndVerifySramFast`), level-up (+12 max HP) and the Soma-only parts
   of `DamagePlayer` (armour, souls, ailments) while she is active.
2. **Damage conversion hook** in `DamagePlayer` (0x08021654, before the subtraction) with k and suit factors as seed
   bytes. Test with a Zombie and a Manticore hit.
3. **Samus attack type** in `GetPlayerDamage` (0x08021530) returning `fusion_damage × s` for her projectile proxies.
   Measure shots to kill on three enemies against the table in 3.4.
4. **HUD tile census.** Extend `hud_probe.py` to find free BG tiles near 520-588 and to count unused OAM entries in 3
   rooms (including a busy one).
5. **Samus HUD entity** created by the swap service in slot 0x16-0x19: tank squares on BG0 rows 1-2, missile and
   power-bomb counters as OBJ digits (tiles 128+d). No change to 0x08043104.
6. **Foreign pickup kind 9:** Load_Entity dispatch, a create path with Fusion item graphics, and the `PickupItem` bound
   check extended to a CGI grant hook (SP-11 Aria half).
7. **Menu gate:** block the Soma-only pages when the hero is Samus. Add the Samus status page with the Swap entry.
8. **Element names:** confirm Aria's weakness and resistance bit names (DSVEdit), then fix the beam-to-element table.
9. **Lead questions:** shared level and experience for Samus's kills (section 6); Fusion-style refill drops; default k
   and s.

## Independent verification

Done 2026-11-11 by a separate agent in the same push. Scripts `tools/spikes/samus-hud-items/verify_hud.py` and
`verify_scale.py`; outputs in `build/verify-samus-hud-items/`.

Re-measured:
- `enemy_scale.py` re-run on the vanilla Aria ROM: output identical to `build/samus-hud-items/enemy_scale.json`.
- HUD, own emulator session (vanilla Aria, AoS mode, the same starting state, about 1000 frames): normal-room HUD
  matches 1.1 (DISPCNT 0x1F00, BG0CNT 0x1C00, 40 BG0 cells, tiles 520-588, palette 13, 3 OBJ digits 128+d, palette 7).
  New: 4 digits work; the SELECT map and the START menu draw no HUD and reuse BG0 (1.1).
- Aria enemy fields by my own script: sample enemies' stats agree with the lead's knowledge base table.
- Fusion constants (99, +100, 20 tanks; +5 to 255; +2 to 254) re-read in `ref/mf` `include/constants/samus.h`.
- `PickupItem` bound check and the `JuliusMode` read in `DamagePlayer`: disassembled from the vanilla ROM.
- START opens the menu only when `currentCharacter == 0`: re-read in cvaos `src/code_0800B700.c` (line ~963), and the
  menu opened in the session with `JuliusMode` 0.
- The level-1 HP of 320 and +12 max HP per level: re-read in cvaos `src/code_08033CAC.c`.
- 0x0806B7D8: partly re-read in cvaos asm (weak ×1.25 for mask 1 else ×2; entity flag 0x40 zeroes DEF; 0x80 adds
  entity +0x34 / 4). The final `(raw − DEF/2) × (256 − DEF) >> 8` step was not re-read; taken from the first author.

Changed:
- Collect bound-check addresses corrected (0x08044220 / 0x08044222, not 0x0804421E / 0x08044220).
- The hook site at 0x08021866 is after the subtraction, not before (3.3 note).
- 4-digit readout established; HUD absence on map and menu added.
- Boss set includes the non-boss id 0x0F; boss statistics flagged as approximate.
- s = 17: shown to fail late fights (3.4 table). k = 0.5 checked on named enemies; looks sane.
- HP-word proxy: "no new code" downgraded; save, level-up, Soma-only damage rules and soul skills listed (section 2).
- Game-over through the proxy: reading only, not run.

Still unproven:
- HUD in a boss room (boss HP bar?) and in a room with dialogue: no state was available and no warp was attempted.
- Game over reached at HP 0; the save written while Samus is active; what the object code near
  `Object21Create`-`Object28Create`, `sub_08053B9C` and `sub_080B76E4` does with max HP.
- Free BG tiles and OAM headroom (as the author said); element-bit names; any gameplay test of k or s.
