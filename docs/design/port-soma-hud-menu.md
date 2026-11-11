# Port study: Soma's HUD, menu, numbers and rewards on the station

Date: 2026-11-11. Research only: nothing here changes the build. Scripts: `tools/spikes/soma-hud-menu/`
(`stats.py`, `callers.py`, `hud_vram.py`, `soma_live.py`). Outputs: `build/soma-hud-menu/` (git-ignored). The scripts
read the user's ROMs at run time and print numbers, names and addresses only; no ROM bytes are in any committed file.
Tags: **VERIFIED** (measured or read this session, method given), **INFERRED**, **ASSUMED**. Emulator runs used mGBA
0.10.5 through `tools/emu.py` (two sessions of under 1 s each); nothing ran on hardware. Addresses are vanilla
(Fusion USA `AMTE`, Aria USA `A2CE`).

Scope: everything around Soma on the station that is not his movement or his attack shapes. Movement is the
Soma-in-Fusion port (architecture 5.2); which attack counts as which Fusion weapon class is `port-soma-combat.md`;
where Soma's numbers are stored is `port-hero-state.md` (Soma's record is Aria's 0x190-byte player block
0x0201325C-0x020133EB). This study reads Soma's numbers from that record, wherever the Soma port keeps its live copy
on the station, and never from Fusion's `gEquipment`, which stays Samus's.

## Summary

1. **HUD:** Fusion's HUD is four to six OBJ entries (OAM slots 0 upward; four only while Samus owns neither
   missiles nor power bombs), not a BG layer. Show Soma's HP inside the existing energy box and his MP
   inside the existing missile counter. Same OAM entries, same palette row 3, the game's own digit glyphs; about
   4 new 8x8 tiles of our own art for the "HP" and "MP" labels. One hook, on `HudDraw` 0x08072768.
2. **Pickups:** every station pickup is a world item recorded once (AD-20). Samus's items go to Samus's record even
   when Soma takes them. Soma's own gains come from levels, his equipment and souls, plus one lead decision:
   whether energy and missile tanks also raise his max HP and MP. Security levels and maps are world facts and need
   nothing. Recharge pads, save pads and X parasites refill Soma through four small hooks.
3. **Scale:** Fusion's enemy health is an order of magnitude below Aria's (median 9 against 175); its contact damage
   is close to Aria's ATK (median 42 against 33). Damage in: read Fusion's damage as an Aria ATK and apply Aria's own
   rule, 2 x ATK − DEF (read in the decomp). Damage out: Soma's Aria damage divided by about 10, with a carried
   fraction per sprite. Both factors should be seed-tunable. Verifier's note: with Aria's real stat rules c = 1.0
   gives sane fights at levels 1 and 20; at level 40 with good armour most regular station enemies do 1 damage
   (see "Independent verification").
4. **Menu:** Aria's pause menu cannot run on the station (it uses Aria's own RAM, VRAM layout and main loop, and
   Fusion's live data sits at the same addresses). Replace Fusion's status screen, when Soma is the hero, with a
   one-page loadout screen: six slots (weapon, armour, accessory, red, blue, yellow soul) plus LV, HP, MP, EXP.
5. **EXP:** Fusion has no experience. Give EXP per kill as health x 5 for regular enemies (one kill of every placed
   regular enemy then reaches about level 31) and a fixed table for bosses.

## 1. Where and how Soma's HP and MP are shown

### What Fusion draws (VERIFIED)

- `HudDraw` (0x08072768) calls `HudDrawEnergy`, `HudDrawMissiles`, `HudDrawPowerBombs`, `HudUpdateGfx` and
  `HudDrawOam`. It has 2 BL callers: 0x0800DF14 (in-game) and 0x0806E63A. `HudDrawEnergy` and `HudDrawOam` each have
  one caller, inside `HudDraw`. VERIFIED (`callers.py`, Thumb BL scan; the same scan finds the 16 known callers of
  `SpriteUtilTakeDamageFromSprite`, as the review did).
- The HUD is OBJ only. `HudDrawOam` (0x080719F8) writes OAM slots from 0 upward with a running counter: energy box
  (2), missile counter (1, only if any missile is owned), power-bomb counter (1, only if owned), minimap blink (1),
  minimap (1), so 4 to 6 slots, then sets `gNextOamSlot` (ref/mf `src/hud.c`). Corrected by the verifier: the
  original text said "slots 0-3", which holds only for a Samus with no missiles and no power bombs; with both owned
  the HUD is slots 0-5 (VERIFIED, `verify_oam.py`, see "Independent verification"). In a Main Deck savestate with
  99 energy and no missiles the screen shows 30 visible OBJs; slots 0-1 are the energy box (two 32x16 at x 0 and 32, y 2, tiles 0x050
  and 0x054, palette 3), slot 2 the minimap blink (8x8, tile 0x0C5, palette 6), slot 3 the minimap (32x32 at
  x 214, y -6, tile 0x0DC, palette 6). DISPCNT 0x5F00: **2D OBJ mapping** (32-tile rows). VERIFIED (`hud_vram.py`,
  OAM dump and screenshot `build/soma-hud-menu/hud_vram.png`).
- Missile and power-bomb counters are 16x16 OBJs at x 68 and x 84 (tiles 0x058 and 0x05A, palette 3), drawn only
  when the weapon is owned. VERIFIED (source `HudDrawOam`).
- Tile use, from the source: the energy box covers tiles 0x50-0x57 (top row: "ENERGY" label and tank squares) and
  0x70-0x77 (bottom row: two digit cells at 0x71-0x72, written from `sEnergyDigitsGfx` 0x083E7F1C, one 8x8 tile per
  digit; tank squares at 0x73-0x77). Energy shows only tens and ones as digits; hundreds are tank squares.
  The ammo counters build three digits into two cells from `sAmmoDigitsGfx` 0x083E7A9C. VERIFIED (source,
  `HudDrawEnergy`/`HudDrawMissiles` VRAM offsets 0xE20, 0xE40, 0xA60, 0xE60, 0xF00, 0xF40).
- Samus's body uses tile rows 0-1 and her arm cannon rows 2-3 from column 0 (`in_game.c`, `VRAM_OBJ_ADDR(32*2)`),
  beam graphics rows 0x18-0x19, palette rows 0 (Samus), 2-7 (common sprites, loaded at `PALRAM_OBJ + 0x40`), 12
  (beams). VERIFIED (source). The HUD cells 0x50-0x5B and 0x70-0x7B sit inside rows 2-3. **Soma's frames must avoid
  those 24 tiles** (the port plans OBJ tiles 0x00-0x7F); INFERRED.

### Proposal

- **HP in the energy box.** Top row: an "HP" label (2 cells, our own art) then 4 digits; bottom row free for a thin
  HP bar or left as is. 4 digits cover Soma's range: max HP is 320 at level 1 and +12 per level (VERIFIED, ref/cvaos
  `sub_08033DA4`, `sub_08033CAC`), 1,496 at level 99 before HP Max Up items and gear. Digits come from
  `sEnergyDigitsGfx` at run time (Fusion's own glyphs, already in the image).
- **MP in the missile counter.** Same OBJ (x 68), the missile icon cell replaced by an "MP" icon (our own art, 2
  cells), three digits through the ammo-digit path. Soma's max MP is 80 at level 1 (VERIFIED, same source and the
  emulator read below) and grows 5-20 per level, so three digits suffice for normal play; clamp the display at 999.
- **Power-bomb counter** hidden for Soma. No hearts: Aria has none. No level on the HUD (ASSUMED: Aria's in-game HUD
  shows none either); it goes on the status screen.
- **Budget:** 0 new OAM entries beyond what Samus with missiles uses (Soma's HUD: energy box, MP counter, blink,
  minimap = slots 0-4), 0 new palette rows (palette 3 is the HUD's), 4 new tiles of art held in the kernel
  region and copied over cells 0x50-0x51 and 0x58-0x59 when Soma becomes the hero. INFERRED from the facts above.
- **Mechanism:** hook `HudDraw` (one function, two call sites). When the hero byte says Soma, run `SomaHudDraw`
  (digits from Soma's record, compare-and-DMA like the original, then the same `HudDrawOam` with the missile slot
  forced on and the PB slot off). On swap or crossing, force a full redraw by clearing the cached digit values, as
  Fusion does on room load. Also set `gEquipment.lowHealth` only from Samus's energy; Soma's own low-HP alarm (if
  wanted) is a separate flag, so a swap back never leaves Samus's alarm wrong. INFERRED.
- Live check (VERIFIED, `soma_live.py` on `build/soma-in-fusion/aria-control.state`): Soma at a new game has level 1,
  HP 320/320, MP 80/80, base STR 10, CON 12, INT 11, LCK 9, calculated ATK 15, DEF 11, EXP 0, red soul 1.

## 2. What the station's pickups and stations give Soma

| Station thing | Fusion behaviour (VERIFIED, ref/mf source) | For Soma (proposal) |
|---|---|---|
| Energy tank | `bg_clip.c`: max +100, current = max, banner | World item; goes to Samus's record (Samus +100). **Lead decision D1**: also give Soma +N max HP (an "HP Max Up"), or nothing. Soma gets a full HP refill on touch either way, as Samus does |
| Missile tank | max +5, current +5 | Samus's item. **D1** also covers +N max MP for Soma |
| Power-bomb tank | max +2 | Samus's item only |
| Ability items (beams, missiles, suits, morph, jumps; from data pads and Core-X) | set bits in `gEquipment`; data pad via `EventCheckDownloadedDataItem` 0x08074F30 | Samus's items: recorded, banner names them, Soma gains nothing. Logic must know the item is not his. Data pads grab Samus's pose: the Soma port must supply a fixed pose there (architecture 5.2, scripted pads) |
| Security levels | security pad, `EventCheckUnlockSecurityLevel` 0x08074F70; stored as world state (`port-hero-state.md`) | World: works unchanged for either hero. Same pose caveat as data pads |
| Maps (navigation rooms) | `downloadedMaps`, world | World: unchanged |
| Recharge pads | `SpriteUtilRefillEnergy` 0x08012340, `...Missiles` 0x0801236C, `...PowerBombs` 0x08012398: +10 per call until full | Hook all three: energy refills HP by maxHP/30 per call (pace ASSUMED, to tune by eye), missiles refill MP, power bombs return "full" |
| Save pad, gunship | gunship calls the same three refills (BL at 0x0801FE88/90/98) | Same hooks; saving itself is the kernel's job. Aria's save rooms also heal fully (ASSUMED), so Soma loses nothing |
| X parasites (enemy drops) | `SamusAbsorbX` 0x080615B8 → `SpriteUtilRefillSamus` 0x080123C4: yellow +10 energy, green +2 missiles, red +500/+100/+10 | Hook `SpriteUtilRefillSamus` (3 callers: 0x08025CEE, 0x0802DDFC, 0x08061654, covering X absorption and the two Core-X refills of 400/50/10): HP += energy x 3.2, MP += missiles x 2, capped. Red X then is about a full HP and MP refill, as for Samus |
| Ice-beam ability refill | `SpriteUtilHealSamusOfOneTank` 0x0801242C (one caller) | Same conversion as above |

Notes:
- Every placed regular enemy's three X-type probabilities sum to exactly 1024 (VERIFIED, `stats.py`), so an infected
  enemy that dies always leaves an X of some colour (INFERRED; events and uninfected sprites aside). For Soma that is
  the station's version of Aria's item drops, and it is generous; no extra drop table is needed.
- Fusion's banners: `TextDrawMessageBanner` 0x080797D0 (one caller, in the banner sprite). For a Samus item taken
  by Soma, the banner should name the owner ("Samus: Missile Tank"). Aria items placed on the station need new
  banner texts; MARS already writes custom item messages (INFERRED from `ref/mars-fusion-asm`, not read in detail).
- `SpriteUtilRefillSamus` only refills missiles and power bombs when Samus owns them (`weaponsStatus` check); the
  Soma path must not read those bits. VERIFIED (source) / INFERRED (consequence).

## 3. The scale of damage, both ways

Read by `stats.py` from both ROMs (VERIFIED; Fusion values cross-checked against the decomp's
`src/data/sprite_data.c` for Hornoad: health 4, damage 15). "Regular" = placed, health > 0, damage > 0, not a boss:
74 Fusion sprite types; Aria ids below 0x6A with HP and ATK: 106 (this Aria set still holds the earlier bosses,
such as Creaking Skull and Manticore, so its upper end is high).

| Number | Fusion | Aria |
|---|---|---|
| Regular enemy health / HP | min 1, median 9, p90 90, max 135 | min 1, median 175, p90 700, max 9999 |
| Regular contact damage / ATK | min 1, median 42, p90 86, max 120 (raw, before suit) | min 6, median 33, p90 55, max 85 |
| Aria DEF | none (Fusion has suits: damage x 10/10 power, x 3-9/10 varia, x 1-8/10 gravity) | median 20 |
| Hero at start | Samus 99 energy, max 2099 | Soma 320 HP, DEF 11, ATK 15 |
| Hero weapons | normal beam 2, charged 10, missile 10, super 30, diffusion 45 (ref/mf `projectile.h`) | weapon ATK median 34, max 130 |
| Bosses (health) | Serris 50, Arachnus 150, Yakuza 1000, Nightmare and Omega 1200, Nettori 2000, Ridley 4500, SA-X fights 350/600 | 700 to 9999 (Headhunter to Chaos) |

**Damage to Soma.** Aria's own rule, read in the decomp (ref/cvaos `src/code/code_080211F0.c`, `sub_08021654`,
which is `DamagePlayer` 0x08021654): in normal mode **damage = (4 x ATK − 2 x DEF) >> 1 = 2 x ATK − DEF**, halved
again when Soma resists the attack's element, doubled while he is stoned, at least 1. VERIFIED (source read; not
run). Proposal: Soma's patch of `SpriteUtilTakeDamageFromSprite` reads the sprite's Fusion damage as an Aria ATK
(x c) and applies that rule; Fusion's suit tiers do not apply to him, his armour is his DEF. Median hits for a
regular Fusion enemy to kill him (`stats.py`; DEF 40 at level 20 and 70 at level 40 are ASSUMED values with armour;
the verifier's recomputation with Aria's real stat rules is in "Independent verification" and agrees at levels 1
and 20 with ordinary armour; at level 40 it depends heavily on gear):

| c | Level 1 (DEF 11, 320 HP) | Level 20 (DEF 40, 548 HP) | Level 40 (DEF 70, 788 HP) |
|---|---|---|---|
| 0.786 (median-matched) | 6 | 22 | half the enemies do 1 damage |
| 1.0 | 5 | 13 | 57 |

A fresh Samus dies in a median of 3 hits (99 energy, power suit). Start at **c = 1.0**: it keeps Soma's armour
meaningful the way Aria does, and late-game Fusion enemies stay a threat. Bosses' damage (Ridley 30, Nightmare 70,
SA-X 500) goes through the same rule; the SA-X's 500 stays lethal, which matches its role. Tune by play (ASSUMED).

**Damage from Soma.** Compute Soma's hit in Aria units (weapon ATK and STR as Aria does), then convert:
**Fusion health removed = Aria damage / K**, keeping the remainder in a per-sprite 8-bit fraction so small hits still
add up. With K = 10: a level-1 Soma (ATK 15) needs a median of 6.5 hits on a regular enemy; Samus's uncharged beam
needs 4.5. At ATK 50 he needs 2. (VERIFIED arithmetic in `stats.py` over the 74 types; Aria's damage-to-enemy rule
(`sub_08021530` base, `CalcDamageToEnemy` 0x0806B7D8 weakness and DEF) was not modelled here: ATK stands in for it, ASSUMED.
The verifier read `sub_08021530`: for attack kinds other than 3, 5 and 6 it returns STR x a per-kind table value / 16,
not ATK, and it is the soul/sub-weapon path, so the stand-in is unproven in both directions; Aria enemies also have
DEF (median 20) that Fusion sprites lack, which this conversion ignores.) Bosses need their own K: with K = 10 Ridley becomes 45,000 Aria HP, 4.5 times Chaos.
Start bosses at K = 3-5 and tune by play. Whether a hit counts at all is decided by the weakness mapping in
`port-soma-combat.md`; this factor only decides how much.

## 4. Soma's menu on the station

**Aria's pause menu cannot run here:** it is Aria-engine code that reads and writes Aria's RAM (the player block at
0x0201325C, menu state near 0x02000000), sets up Aria's VRAM and BG layout and runs from Aria's main loop, while on
the station Fusion's live data occupies those same EWRAM addresses (the review's C11: a sandbox would need about
76 KiB against free holes of at most 12 KiB). The same goes for `Update_Player_Stats` 0x0804AD9C: the Soma port needs
its own stat recompute.

**Fusion's status screen (VERIFIED, ref/mf `src/status_screen.c`, `src/menus/pause_screen.c`):** a pause sub-screen
(the STATUS button sits at the top right of the map screen; how it is entered was not traced: INFERRED). `PauseScreenInit` decompresses `sStatusScreenTilemap` into a BG at
VRAM 0xC800; `StatusScreenDrawEverything` (0x0807E6AC, one caller at 0x08076E70) fills sections (beam, missile,
suit, bomb, misc, energy and ammo numbers); `StatusScreenHandler` (0x0807E678, one caller at 0x08077160) only closes
on B, L or R.

**Smallest screen that works:** when Soma is the hero,
1. load our own tilemap instead of `sStatusScreenTilemap` (same tile set, our own layout);
2. replace `StatusScreenDrawEverything` with `SomaStatusDraw`: LV, HP cur/max, MP cur/max, EXP and NEXT
   (L(L+1)(3L+8), from `sub_08033CAC`), ATK, DEF, and six rows: weapon, armour, accessory, red, blue, yellow soul;
3. replace `StatusScreenHandler` with `SomaStatusHandler`: up/down picks a row, left/right steps through owned items
   of that kind (counts in Soma's record), B/L/R closes and then recomputes his stats; an empty slot is allowed for
   souls and accessory, as in Aria.
4. Names: a name table in Fusion's character set built by the patcher from the user's Aria ROM at patch time (Aria's
   string table and encoding not read here: ASSUMED convertible). Draw them with the status screen's existing text
   tiles, 10-12 characters per name.
5. Ability souls (the on/off ones) can come later; Aria lists them on a separate page too.
This is the AD-35 "quick-menu", priced there at 2-3 aw per engine; nothing here changes that estimate (INFERRED).

## 5. Experience and levels

Fusion has no experience (no EXP field in its sprite stats; VERIFIED, `sPrimarySpriteStats` has 7 fields: health,
damage, suit-reduction type, weakness, three X probabilities). Aria's rule (VERIFIED, ref/cvaos `sub_08033CAC`):
level L needs L(L+1)(3L+8) EXP in total (level 2: 84; 10: 4,180; 20: 28,560; 30: 91,140; 40: 209,920; 99:
3,019,500); each level adds 12 max HP, 5-20 max MP and 1-3 to each base stat.

Proposal: **EXP on kill = Fusion health x 5** for regular enemies (Hornoad 20). One kill of every placed regular
enemy then gives 102,450 EXP, level 31 from level 1; at x 10.8 (median-matched to Aria) it gives 221,965, level 40
(VERIFIED arithmetic, `stats.py`, using placement counts from `build/soma-combat/fusion_damage.json`). Fusion enemies
respawn on room re-entry (INFERRED, not measured), so grinding works as in Aria. Bosses: a fixed table in Aria's range (3,000-16,000; Aria boss EXP read by
`stats.py`), not health x rate (Ridley would give 22,500-48,600). The X absorbed after a kill refills; it does not give
EXP. The level-up banner can reuse Fusion's message banner.

## Decisions for the lead

- **D1.** Do Fusion's energy and missile tanks also raise Soma's max HP and MP (shared growth), or only Samus's?
- **D2.** Do the conversion factors (c for damage in, K for damage out, the EXP rate) become seed settings?

## What to build first

1. `SomaHudDraw` behind a hook on `HudDraw` 0x08072768: HP 4 digits in the energy box, MP 3 digits in the missile
   counter, from a fixed test record; check in the emulator with an OAM dump like `hud_vram.py`.
2. The 4 label tiles ("HP", "MP"), our own art, and a redraw on every hero change.
3. Hooks on the three recharge functions (0x08012340, 0x0801236C, 0x08012398) and on `SpriteUtilRefillSamus`
   0x080123C4 that route to Soma's HP and MP when he is the hero; test on a recharge pad and a yellow X.
4. Soma's damage-in rule inside the planned `SpriteUtilTakeDamageFromSprite` patch: 2 x (c x Fusion damage) − DEF,
   at least 1, c = 1.0, with Aria's resist and stone cases; test against a Hornoad (15 → 19 at level 1).
5. Damage-out conversion with K and a per-sprite fraction byte, in the planned hit pass.
6. EXP on kill (health x 5, a boss table) and level-up through a port of `sub_08033CAC`.
7. `SomaStatusDraw` and `SomaStatusHandler` replacing Fusion's status screen when Soma is the hero, first read-only
   (stats), then with the six equipment rows.

## Independent verification

Done on 2026-11-11 by a second agent who did not write the study. Scripts added: `tools/spikes/soma-hud-menu/
verify_damage.py` and `verify_oam.py`; outputs in `build/verify-soma-hud-menu/`. `stats.py` was re-run and
reproduced its output. One emulator session (about 1 s of emulation, mGBA 0.10.5 runner, `--no-aos`).

**HUD slots: corrected.** `verify_oam.py` loads `fusion-try.state`, sets `gEquipment.weaponsStatus` (0x0300131B)
to include missiles and power bombs and dumps OAM after 60 frames: slots 0-1 energy box (tiles 0x50, 0x54), 2
missiles (x 68, tile 0x58), 3 power bombs (x 84, tile 0x5A), 4 minimap blink (tile 0xC5), 5 minimap (tile 0xDC);
Samus starts at slot 6. VERIFIED. So "slots 0-3" was true only of the missile-less start state; the text above is
fixed. Busy rooms and bosses: `in_game.c` calls `HudDraw` before `SpriteDrawAll`, `ProjectileDrawAll*` and
`SamusDraw` in every ordinary in-game frame, and those continue from `gNextOamSlot`, so the HUD keeps the lowest
slots whatever the sprite count (INFERRED from source; not measured in a crowded room or a boss fight, no such
savestate existed). Exceptions read in source: in the dying and SA-X-elevator sub-modes `HudDraw` is not called,
and `SamusDraw` resets `gNextOamSlot` to 0 when Samus's pose is dying, drawing over the HUD slots. A Soma death or
cutscene path must not assume the HUD slots are intact.

**Status-screen callers: confirmed.** My own scan of the whole Fusion ROM (Thumb BL decode plus 32-bit literal
search for the address and address|1): `StatusScreenDrawEverything` 0x0807E6AC one BL at 0x08076E70,
`StatusScreenHandler` 0x0807E678 one BL at 0x08077160, no pointer words; `HudDraw` two BLs (0x0800DF14,
0x0806E63A), no pointer words. The decomp agrees: one call each, in `src/menus/pause_screen.c`, both in the
non-debug branch (the debug menu replaces them when `enableDebug` is set). VERIFIED.

**Damage in, with Aria's real stats: the constants hold at levels 1 and 20, not reliably at 40.** Rules read in
ref/cvaos: level-up growth `sub_08033CAC` (STR +1-3, CON +1-3, INT +1-3 or +1 every fourth level, LCK +1, HP +12,
MP +5-20, by level/5 tables), `Update_Player_Stats` 0x0804AD9C sums equipment ATK and DEF (weapon table 0x08505D3C,
armour/accessory table 0x085063B0, read from the ROM), then ATK = STR + equipment ATK and DEF = CON / 2 +
equipment DEF (`sub_08021F64`, `sub_08021F84`). These rules reproduce the study's live read exactly (STR 10, short
sword ATK 5 → ATK 15; CON 12, starting armour DEF 5 → DEF 11). VERIFIED (source plus ROM tables plus the live read).
Recomputed Soma: level 20 STR 39, CON 36, HP 548; level 40 STR 89, CON 81, HP 788. Armour/accessory DEF values in
the table run 0-49. Median hits from a regular Fusion enemy to kill him, c = 1.0 (`verify_damage.py`, 74 types):

| Level | DEF, starting armour only (5) | DEF, one median item (22) | DEF, best two items (49 + 45) |
|---|---|---|---|
| 1 | DEF 11: 5 hits | DEF 28: 6 | DEF 100: 320 (50 of 74 do 1) |
| 20 | DEF 23: 9 | DEF 40: 13 | DEF 112: 548 |
| 40 | DEF 45: 21 | DEF 62: 36 | DEF 134: 788 |

("Median item" is the median of the distinct non-zero DEF values in the table, unweighted; "best two items" is an
upper bound and may not be an equippable pair, because armour and accessory share the table.) The study's
level-20 figure (DEF 40, 13 hits) is confirmed as a realistic DEF. Its level-40 DEF 70 is plausible but the
spread is the real finding: because Aria's rule subtracts DEF linearly from 2 x ATK, and Fusion's regular contact
damage tops out at 120 with a median of 42, a level-40 Soma in good gear takes 1 damage from most regular station
enemies (18 of 74 already do 1 with starting armour at level 40, 28 of 74 with a median item). Fusion's danger then
rests on its bosses and the SA-X. Whether that is acceptable is a design question: it is how Aria itself treats
early enemies, but Fusion has no late-game regular enemies scaled for a level-40 hero. A seed setting for c, or a
c that rises with sector or event, would answer it; this is an open point, not a fix. INFERRED from the numbers.

**What remains unproven.** Damage out (Soma's hit as plain ATK, no enemy DEF); boss damage and the SA-X numbers
(not re-read); the EXP-rate totals (depend on `build/soma-combat/fusion_damage.json` placement counts, not re-checked);
the recharge/refill caller lists (not re-scanned); the hard-mode damage branch of `sub_08021654` (uses ATK x 5 plus
DEF-derived terms; not modelled). Nothing was tested with Soma actually on the station.
