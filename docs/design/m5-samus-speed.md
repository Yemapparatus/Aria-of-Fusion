# Stage 5: the castle's slow motion while Samus plays it (measured; NOT repaired)

Status (2026-11-12): **the fault is reproduced and measured, the frame is broken down further than before, and one
small cut is in; the speed bar is not reached.** The piece was stopped early by the lead's usage limit. What follows is
the measurement, where the frame goes, and the cuts that are left, largest first, for the next session.

All runs: mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`, the images `make demo-mars` builds (vanilla
`make demo` before the change only), New as Samus, the real ride and crossing into 00-04, then 00-03 and 00-06 by
Aria's own room-change request (a stand-in for the walk) and 00-05 by the real walk through its wooden door. Script:
`tools/spikes/samus-speed/speed.py KIND SCENARIO` (library `slib.py`, adapted from the stage 4 verifier's scratch
`vlib.py`); outputs in `build/samus-speed/` (git-ignored). Speed is Aria's frame counter 0x02000000 against emulated
frames. Costs are in scanlines of 228 (the unit's own counters).

## 1. The speed table (MARS demo), before and after this piece

| Scenario | before stage 4 (`m4-samus-weapons.md` 11.2) | before (image 80dc0d36...) | after (this tree) |
|---|---|---|---|
| 00-03, standing | 100 % | 100 % | 100 % |
| 00-03, beam every 30 | 96 % | 50 % | 50 % |
| 00-03, beam every 15 | 92 % | 50 % | 50 % |
| 00-03, missile every 27 | 98 % | 58.8 % | 60.5 % |
| 00-03, charged shot every 100 | 98 % | 59.0 % | 58.3 % |
| 00-05, the pool: missiles every 27 (new row) | - | 53.7 % | 53.7 % |
| 00-05, the pool: a power bomb and its blast (new row) | - | 85.7 % | 85.7 % |
| 00-05, beam every 8 | 100 % | 66.4 % | 65.6 % |
| 00-06, walking (five skeletons), four passes | 95 to 99 % | 76 to 86 % | 76 to 85 % |

VERIFIED (the runs named; `base-mars-*` and `after-mars-*` in `build/samus-speed/`). Vanilla demo before the change:
00-03 beam every 30 81 %, every 15 71 %, missiles 51 %, charge 90 %; 00-05 missiles 56 %, power bomb 88 %, beam every 8
99.6 % (`base-vanilla-*`). The vanilla demo was **not** measured after the change.

## 2. Where her frame goes (MARS demo, means per frame)

| Part | at rest | beam every 15 (00-03) | missiles (00-05 pool) | Where it runs |
|---|---|---|---|---|
| the IWRAM swap (in + out) | 34.6 | 35.0 | 34.4 | her update, interrupts off |
| Fusion's `ProjectileUpdate` | 0 | 34.9 | 20.4 | her update |
| Fusion's `ParticleUpdate` | 0 | 4.3 | 9.3 | her update |
| `ProjectileDrawAll_False` / `_True` | 0 | 6.4 / 0.7 | 1.6 / 0.7 | her update |
| physics, collision, graphics, `SamusDraw` | 15 | 15 | 15 | her update |
| Aria's camera, streaming, hurtbox; the hit pass | 8 | 8 + 5.4 | 8 + 4.7 | her update |
| the draw hook (her OAM, palettes, the 8 x 8 split) | 10 to 12 | 24 | 37 | Aria's frame start (VBlank) |
| **her two HUD counts** (missiles 7, power bombs 7) | **14** | 14 | 14 | Aria's entity draw pass |

VERIFIED by the new laps (`src/samus/speed.c`). Fusion's clipdata queries under fire are only 1 to 8 a frame
(`sm_clip` counted), so the projectile cost is not the bridge to Aria's collision map. The HUD lap for the power-bomb
count sometimes holds Aria's VBlank interrupt (the draw straddles scanline 160 in a busy frame: its start was measured
at scanlines 0 to 227); its own cost is the 7 measured at rest, the same as the missile count's.

Three facts found in the sources (VERIFIED by reading cvaos and mf):
- Aria's `sub_0803DB6C` (where the draw hook sits) **clears its sprite list 0x03000058-0x03000C57 and its shadow OAM
  0x03000C58-0x03001457 at the start of every frame**, and `sub_0803DF70` rebuilds the shadow OAM after
  `GameModeUpdate`. Her swap windows 0x03000000-0x03000BFF and 0x03000DE8-0x030014FF save and restore about 4.6 KiB
  of exactly these buffers every frame. If they always hold the cleared pattern when her update runs (INFERRED; to be
  measured with a mismatch counter before relying on it), saving them is unnecessary and restoring them is a fill of
  the cleared pattern: about 9 of the swap's 35 scanlines.
- Her HUD counts cost 7 scanlines each because Aria's digit routines are generic: `sub_08042C78` converts with ten
  `__divsi3` calls from 1e9 down, and `sub_08042E98` draws every digit through the entity sprite path
  (`sub_0803AC40` and the IWRAM sprite-list routine). Writing six OAM entries of her own in the draw hook would cost
  under one.
- Fusion's `ProjectileUpdate` calls `ProjectileCheckHittingSprite` (mf, vanilla 0x08082888, 764 bytes) every frame:
  in the castle Fusion has no sprites, yet the function walks 24 sprite slots for each of 16 draw orders. Its first
  16 bytes are the same on vanilla, mars and mars-demo (guard SHA-1 228d6dfa..., `patchspec.py guard`). A gate like
  the collision gates (return at once inside her swap) is the candidate; its share of the 20 to 35 scanlines was
  **not** measured.

## 3. What this piece changed

- `src/samus/speed.c` (new): cost laps and counters, EWRAM 0x0203F3E0-0x0203F3FF (free in the map of
  `m3-heroes.md` section 6: between the sound block's end 0x0203F3DF and the visitor block 0x0203F400).
- `src/samus/weapons.c` `sw_projectile_update`: four `sp_lap` calls; `sw_oam`: the common-sheet cell search reads its
  tags from a stack array instead of volatile EWRAM (the tags are still written to the weapons block, as the
  `samus-weapons` check reads them). The draw hook under missile effects: 33.0 to 30.6 (00-03), 37.2 to 34.2 (00-05).
- `src/samus/samus.c`: `sm_update` calls `sp_update_begin`/`sp_update_end` and three laps around `SamusDraw` and the
  projectile draws; `sm_clip` counts its calls. No behaviour change.
- `src/samus/life.c` `sm_hud_draw`: two laps and the scanline at which her counts are drawn. No behaviour change.
- No patch, no symbol, no new palette row or tile. Interrupts: unchanged (off from the swap in to the swap out).

## 4. Checks run

`samus-weapons-mars-demo` and `samus-events-mars-demo`: PASS on this tree (`build/test-speed/`). Nothing else was run:
not the vanilla checks, not `samus-native-*`, `soma-native*`, `hero-sound-*`, `heroes*`, not the whole suite, not
`make test-unit` or `make guards` (no patch or tool changed). No screenshots were compared before and after (the only
behaviour change is the stack copy of the tags, which the two checks cover). **The check `samus-speed` was not
written.**

## 5. Left to do, largest first

1. The swap (35 every frame): skip saving Aria's sprite list and shadow OAM and refill the cleared pattern instead
   (first prove with a mismatch counter in every scenario that they hold the pattern at her update); copy out only
   what she changes (her sprite data 0x03000140-0x030007F7 stays zero; her OAM only up to `gNextOamSlot`).
2. Her HUD counts (14 every frame): her own OAM entries in the draw hook with Aria's digit tiles and positions
   (measure them from the HP number's entries; compare screenshots).
3. Fusion's projectile code (20 to 35 under fire): measure `ProjectileCheckHittingSprite`; gate it inside her swap.
4. The draw hook under effects (25 to 37): keep cells across frames (no copy when a tile is already in its cell) and
   lay a common-sheet entry out as one or two entries in the 16 x 2 cell block instead of one per tile.
5. Then the check `samus-speed` (00-03 beam, the 00-05 pool, walking 00-06; on vanilla and mars-demo) with a mutation
   that brings a cost back.

## 6. For the integrator and the shared documents

- `m3-heroes.md` section 6 should list EWRAM 0x0203F3E0-0x0203F3FF (speed counters, `speed.c`).
- `m3-heroes.md` section 5 item 1: still open; the table of section 1 above is the newest measurement.
- Functions touched (no restructuring): `sm_update`, `sm_clip` (samus.c), `sw_projectile_update`, `sw_oam`
  (weapons.c), `sm_hud_draw` (life.c). The samus-castle builder's palette rows, candles, OBJ priority and door work
  touch none of the lines changed here except possibly `sm_hud_draw`'s neighbourhood (two added lines).
