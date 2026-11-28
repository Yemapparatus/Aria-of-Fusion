# Stage 5: the castle's slow motion while Samus plays it (cuts in; full speed while she fights rapid beams not reached)

Status (2026-11-15, fourth pass, section 10): **running and firing her full beam at its fastest, 00-03 at 85 % (mean
of three entries; 72 % before the pass) and 00-00 at full speed with her update 8 scanlines cheaper; among 00-06's
skeletons still about 70 % (69 % before), where what is left is the swap and Fusion's own code.** Sections 1 to 6 are
the first pass (the measurement), section 7 the second (four cuts and the check), section 8 the third (a profiler,
eight more cuts), section 9 her drawing loops in IWRAM, section 10 the fourth (the lead's running and firing case).
Section 11 (2026-11-27, R2 lane F): lag frames counted room by room and in Graham's fight against Soma and vanilla
Aria, the swap's windows narrowed to what her update touches, the check `samus-lag-mars-demo`, and the options left.
Section 12 (2026-11-27, R2 batch 17 lane SP): what the `samus-speed` budget of 84 judges (the mean, not the maximum),
the pass that makes the maximum, and both grounded again on batch 16's measurement (at most 78 and 87).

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

## 7. The second pass (2026-11-12): four cuts, a check

The lead's play report ("Noticeable slowdown") and the order of pieces (`00-lead-directives.md`). All figures from the
MARS demo image of this tree, `tools/spikes/samus-speed/speed.py mars 03|05|06` and the check below. VERIFIED unless
marked.

### 7.1 What was cut

| Cut | Where | What it saves (scanlines of 228) |
|---|---|---|
| A cache of Aria's cells for one update: 16 words at EWRAM 0x0203F760, emptied at the start of every update | `samus.c` cell | Aria's lookup costs about 0.6 a call; her update made 28 a frame standing still (10 before the stairs rules of the same day, which had cost standing in 00-03 its full speed: 100 % to 94 %), now 5 to 7. Collision 18.6 to 10 |
| ProjectileCheckHittingSprite (mf, 0x08082888) returns at once inside her swap: a guarded 8-byte longjump to `sm_hitsprite_gate` (`hook.s`), patch `samus-fusion-hitsprite`, same bytes on vanilla, mars and mars-demo | `hook.s`, `patches.json` | it walked Fusion's 24 empty sprite slots for each of 16 draw orders every frame a projectile was alive: Fusion's ProjectileUpdate 22 to 3 for one beam projectile, 26 to 7 for three. Fusion has no sprites in the castle; her hits on Aria's enemies are the unit's own hit pass |
| Her missile and power-bomb counts written straight into Aria's OAM by the draw hook (`sm_hud_counts`), from the figures `sm_hud_draw` writes down (EWRAM 0x0203F7B0) | `life.c`, `samus.c` | 14 a frame (Aria's digit routines: ten divisions, then each digit through the entity sprite path). The entries are the ones Aria's routines make (OAM dumps of the counts 7, 10 and 123: positions, tiles 0x80 + digit, row 7, priority 0), placed after Aria's list instead of after the HP digits |
| The swap does not save Aria's sprite list (0x03000058) and shadow OAM (0x03000C58) on the way in and writes Aria's cleared pattern back on the way out (DMA of zeros, then the 0xFFFF/index words and the attr1 0x1E0 words, unrolled) | `samus.c` swap | 35 to 27: in 17.5 to 12, out 17 to 15. Aria clears both at every frame start (cvaos sub_0803DB6C) and builds them after the entity updates; they held that pattern in 671 of 671 swaps (arrival, the wooden door of 00-05, fighting, jumping, the pause, a room change). A sentinel check falls back to the full copy if not (none seen) |

Found on the way and repaired before it shipped: the first version of the pattern fill took the zero word for its DMA
from a local the compiler stored only after starting the DMA, and left non-zero words in Aria's buffers (a full
comparison found it; the check now runs that comparison on every swap of one phase).

### 7.2 The speed table (MARS demo)

| Scenario | after the stairs rules (start of this pass) | now |
|---|---|---|
| 00-03, standing | 94.2 % | 100 % |
| 00-03, beam every 30 | 50 % | 65 % |
| 00-03, beam every 15 | 50 % | 61 to 70 % |
| 00-03, missiles every 27 | 61.3 % | 76.5 to 99.6 % |
| 00-03, charged shot every 100 | 50 % | 78.7 % |
| 00-05, the pool: missiles every 27 | 53.7 % (first pass) | 69.8 % |
| 00-05, the pool: a power bomb and its blast | 85.7 % | 97.9 % |
| 00-05, beam every 8 | 65.6 % | 100 % |
| 00-06, walking among five skeletons, four passes | 76 to 85 % | 93 to 100 % |

Ranges are runs of the same scenario on the same image: the zombies' places (and what her shots hit) differ.

### 7.3 The check

`samus-speed-mars-demo` (`tools/emu_checks/samus_speed.py`): in 00-03, standing at full speed; beams at least 55 %,
missiles at least 60 %; with projectiles alive Fusion's ProjectileUpdate at most 20; her HUD counts at most 2; the swap
in at most 14; at most 12 cell lookups an update standing; every swap of a 200-frame phase compared in full with Aria's
pattern (test switch CTL+0xF5 bit 0), none differing, none falling back; her count entries the same as Aria's routines
make (test switch CTL+0xBB bit 6). Mutation `SAMUS_SPEED_MUTATE=old` (test switches CTL+0xBB bits 5, 6, 7 and the
build define SM_MUT_NO_CELL_CACHE): 50 % with beams, ProjectileUpdate 36, the counts 13, the swap 18, 28 lookups:
fails.

### 7.4 Left (where the frame still goes while she fights), largest first

- **The draw hook** (12.6 standing, 26 to 32 under fire): her projectiles' entries on Fusion's common sheet are split
  into one 8 x 8 entry per tile and every tile is copied from the ROM to VRAM again every frame (sw_oam, about 10);
  placing her 30-odd entries among Aria's costs about 13 (place_in_soma_order, her_entry per entry). Cuts: keep a tile
  in its cell across frames; with 1D mapping, copy an effect's tiles into consecutive cells and draw it as one entry.
- **Her projectiles in Fusion's code**: about 2 a projectile a frame still (ClipdataProcess and its block action for
  each; not taken apart), the particle step 4 to 9, ProjectileDrawAll_False 4 to 6.
- **The hit pass** (5 more under fire).
- The swap (27) and the stairs rules (2) are smaller now; the rest of her update (physics, graphics, Aria's camera and
  streaming) is about 20 and unchanged.

## 8. The third pass (2026-11-12): a profiler and eight more cuts

The lead: "Keep cutting". MARS demo image of this tree; VERIFIED unless marked.

### 8.1 The profiler

`tools/sram_trace.c` has a new command, `prof N PATH`: N frames run one instruction at a time, the cycles of each step
added to its 16-byte block of code addresses, written busiest first. `tools/spikes/samus-speed/funcmap.py` names the
blocks (Fusion from the decomp's notes and labels, Aria from its labels, the units from their ELF symbols);
`prof.py` takes the profiles below. Cycles spent in DMA are not counted (the steps that start one count only their
own). What it showed while she fires beams every 15 frames (scanlines of 228 a frame):

| Where | Scanlines | What it is |
|---|---|---|
| Aria's sound mixer (m4a SoundMainRAM, IWRAM 0x030028D8; the hot block 0x03002B00) | 17 standing, 29 firing | Aria's own; it mixes up to 8 channels, 5.7 active on average for the music, 7.2 while she fires (6.1 while Soma fights); her Fusion sounds hold one more channel on average. Not cut: limiting her sounds changes what is heard |
| Aria's interrupt handler, frame start, sprite path | 15 to 25 | Aria's own |
| her effects in the draw hook (sw_oam) | 11.6 (14.4 with missiles) | ours: about 40 entries and 41 tiles a frame (her beam's three shots and their ice trails) |
| Fusion's ProjectileDraw, particles | 3.1, about 4 | Fusion's own, drawing her shots and trails |
| Fusion's hatch test and block action for each shot | 1.3 | nothing in the castle (cut, below) |

### 8.2 What was cut

| Cut | Where | Measured |
|---|---|---|
| The swap neither loads nor saves Fusion's sprite table (gSpriteData, 0x03000140-0x0300067F) while the sprite-test gate is on, and does not load her OAM buffer (gOamData, written from slot 0 every frame) and saves only the entries she wrote | `samus.c` swap | her update 57.5 to 52 standing |
| The candle pass returns at once when nothing of hers can break a candle (no shot alive but a laid power bomb, no blast, no contact pose) | `candles.c` | 3.0 to 0.8 a frame |
| The hit pass reads each enemy's box once a frame and the enemy itself only when a shot reaches its box (the same hits) | `weapons.c` sw_hit_pass | 10.3 to 9.8 (most of that segment is Aria's own reaction to the hits) |
| BlockApplyClipdataAction (mf block.c, 0x0806B424) returns 0 at once inside her swap: guarded patch `samus-fusion-blockaction`, `hook.s sm_blockaction_gate`, test switch CTL+0xBB bit 5 as the sprite gate; same bytes on every base | `hook.s`, `patches.json` | ProjectileUpdate 12.4 to 10.5 with fast beams |
| Her entries go from sw_oam to the placement through a buffer on the stack (IWRAM), already on Aria's tiles and rows, without the per-entry calls (her_entry, sw_attr2, pal_of: removed) | `weapons.c` sw_oam, `samus.c` | the placement 13.6 to 10.6 with 34 entries |
| The placement walks Aria's list in three plain loops over words and moves the tail through pointers (the same result) | `samus.c` place_in_soma_order | 7.3 to 4.0 standing, 10.6 to 6.6 with fast beams |
| A common-sheet entry up to 16 tiles wide and 2 tall is copied into the cells as a block of its own shape and drawn as one entry (OBJ VRAM is in 2D layout in both games), one copy a row; the same entry's tiles shared; taller ones split per tile as before, through the same cells | `weapons.c` sw_oam | the hook 18.7 to 17.2 (fast beams), 19.6 to 17.1 (missiles); the cell tags the samus-weapons check reads are kept per cell |

The draw hook in all: 12.3 to 9 standing, 24 to 17 firing.

### 8.3 The speed table now (MARS demo)

| Scenario | start of these passes | after the second pass (7.2) | now |
|---|---|---|---|
| 00-03, standing | 94.2 % | 100 % | 100 % |
| 00-03, beam every 30 | 50 % | 65 % | 92.9 % |
| 00-03, beam every 15 | 50 % | 61 to 70 % | 80 to 83 % |
| 00-03, missiles every 27 | 61.3 % | 76.5 to 99.6 % | 98.8 to 99.6 % |
| 00-03, charged shot every 100 | 50 % | 78.7 % | 96.3 % |
| 00-05, the pool: missiles / power bomb / beam every 8 | 54 / 86 / 66 % (first pass) | 70 / 98 / 100 % | 99.4 / 98.7 / 100 % |
| 00-06, walking among five skeletons | 76 to 85 % | 93 to 100 % | 94 to 100 % |

The check `samus-speed-mars-demo` now wants beams at least 70 %, missiles at least 85 %, ProjectileUpdate at most 16,
the swap in at most 11 and out at most 15, the draw hook at most 11 standing and 21 firing beams; mutation `old` still
fails it (9 problems).

### 8.4 Left

- Her fastest beam (every 15 frames, three shots each with an ice trail) is at 80 to 83 %: about 40 entries a frame
  pass through sw_oam and the placement, each about 200 cycles of code run from the cartridge. A further cut would be
  to run those loops from IWRAM, which needs free IWRAM in Aria (none is known: a study of its own). **Done in section
  9 (2026-11-13): 93.8 %.**
- Fusion's own drawing of her shots and trails (ProjectileDraw, the particle code) and Aria's mixer with her sounds:
  both the games' own code.
- Not measured on the vanilla demo in this pass (her vanilla kit is smaller: fewer projectiles, no ice trail).

## 9. Free IWRAM in Aria, and her drawing loops run from it (2026-11-13)

The lead, after the third pass: "Look for free IWRAM". MARS demo image of this tree; VERIFIED unless marked.

### 9.1 What Aria leaves free

- **The earlier measurements.** `port-samus-ram.md` 5: from control on, through walking, attacks, a menu, the map, damage
  and ten areas, Aria accessed no byte of 0x03005FC1-0x03007C80 (a per-byte read and write map, every CPU and DMA
  access). `port-ram-watch.md`: 0x03006000-0x03007AFF stayed zero in six sessions, among them boss rooms, a statue save
  and a death; the title, file select and opening cutscene write 0x03007B00-0x03007CFF (the deepest stack seen at
  start-up). Its verifier did not recommend the range "until a deeper run" (bosses, cutscenes, saves, Julius mode,
  game over), because report 10 says "no reliable free IWRAM".
- **Why it is free (new, static).** `tools/spikes/aria-iwram/litrefs.py` decodes every pc-relative `ldr` in the first
  MiB of Aria's ROM: the only addresses its code loads in 0x03005FC1-0x03007EFF are 0x03006000 and 0x03006004, both
  in newlib code at 0x080DFBCA-0x080E0306 (the stacks' 0x03007F00 and above are the BIOS's). Read there: 0x03006000 is
  newlib's `errno` (cleared before every `_sbrk`), 0x03006004 is `end`, the first address after Aria's variables,
  where `_sbrk` starts the heap (its pointer at 0x03002828). So 0x03006004 up to the stack is the C library's heap,
  used only if Aria calls malloc. `reach.py` and `blcallers.py` walk the callers back: malloc is reached only from
  inside newlib's printf family (its buffers, and `_dtoa_r` for floating-point conversions), and the game enters that
  family through `sprintf` (0x080DC354: 17 calls, in debug-text routines at 0x08036DC4-0x080391B4) and an assert's
  `vsprintf` (0x080D8538, from 0x080D8674). Their formats use only `%d`, `%x` and `%s` (every format string in those
  routines' literal pools, 25 conversions, and the assert's two strings, read from the ROM), and newlib's string printing allocates nothing for those: no
  float conversion, so no `_dtoa_r` and no malloc. INFERRED (the newlib reading is from the disassembly; the routines
  match newlib's layout). Aria therefore has no heap in practice, and the range is free up to its deepest stack.
- **Not run:** a new play session through bosses, Julius mode or game over. The use below does not depend on it: it
  checks the range before every use and never writes over anything it did not put there (9.2).

### 9.2 What uses it

- **The range** (`src/samus/unit.json` "iwram"): 0x03006400-0x03006FFF, 3 KiB. Above newlib's `end` by 1 KiB, above
  the Soma unit's 0x03006000-0x0300636F (Fusion's IWRAM, but Fusion's code runs inside her swap here) and MARS's
  allocations from 0x03005630 (about 0x170 bytes, `ref/mars-fusion-asm` inc/structs.inc), and 2.75 KiB below the
  deepest stack seen (0x03007B00). Her image there is 2,260 bytes (0x03006400-0x03006CD3).
- **The build** (`tools/units.py`): a unit whose unit.json names an "iwram" range gets an output section `.iwram`
  linked at the range's start and loaded right after its `.text`; the flat binary holds both, the build report names
  the image (`units.samus.iwram`: start, end, load). A unit without the range fails its link if it has IWRAM code.
  Nothing may call out of the image (a BL cannot reach the cartridge from IWRAM): such a call fails the link.
- **The code** (`src/samus/iwram.h`): `sw_oam` (her effects into the common sheet's cells, `weapons.c`) and the
  placement (`samus.c` place_in_soma_order) are each one body, inlined into a Thumb copy in the cartridge and an ARM
  copy in IWRAM. Both are leaves (their DMA writes are inline). The draw hook calls the IWRAM copies through a pointer
  when `sm_iw_ready()` says so.
- **The guard** (`samus.c` sm_iw_ready, every frame before the calls): the image's first and last words are sentinels.
  Both right: run from IWRAM. Both zero and the whole image range zero (as Aria's start-up leaves IWRAM, after every
  boot and crossing): copy the image in (one DMA from the cartridge) and run from it. Anything else (the stack grown
  down onto the tail, anything written into the range): leave it alone and run the cartridge copies. CTL+0x6C bit 0
  (test) forces the cartridge copies; CTL+0x6D this frame's choice, CTL16(0x6E) frames that found the range
  disturbed, CTL32(0x70) copies, CTL32(0x74) frames run from IWRAM.

### 9.3 Measured (`samus-speed-mars-demo`, 00-03, three zombies)

| | third pass (8.3) | IWRAM |
|---|---|---|
| beam every 15 frames | 80 to 83 % | 93.8 % |
| missiles every 27 | 98.8 to 99.6 % | 100 % |
| standing | 100 % | 100 % |
| the draw hook, standing / firing beams | 9 / 17 scanlines | 6.6 / 9.9 |

Every frame of the three speed phases ran the IWRAM copies (603 of 603); the image was copied once, after the
crossing's boot, and never found disturbed in play. Then the check disturbs it as Aria could, 15 frames of walking and
firing each: the tail word overwritten (the cartridge copies run, the range is left as it was), put back (IWRAM again),
the range cleared but for one word in its middle (the cartridge copies, nothing written there), cleared (copied in
again, IWRAM). Aria's frame counter keeps going throughout. Mutations: `rom` (CTL+0x6C bit 0) fails 7 judgments (the
beam at 80.4 %, the hook at 9.3 and 17.5, no frame from IWRAM); `old` (every cut off) fails 15.

A profile of fast beam fire afterwards (`prof`, 3 × 8 frames): what is left of ours runs from the cartridge and calls
into the games: the swap 4.4 scanlines a frame, Aria's cell lookups for her collision 2.8, the hit pass 2.7, the candle
pass 2.4. Moving those needs calls from IWRAM into the cartridge through registers; 812 bytes are left in the range.
Not done.

### 9.4 Not checked

- The vanilla demo (her vanilla kit is smaller); it runs the same code, and the suite's vanilla checks pass.
- A boss room, Julius mode, a game over with Samus in the castle. The guard covers a range taken by anything else, but
  the cost of the cartridge copies would then come back (80 % with fast beams).

## 10. The fourth pass (2026-11-15): running and firing, her full beam at its fastest

The lead, on section 43 of `m5-samus-castle.md` ("decent slowdown at max fire rate of the full beam while running"):
*"Go ahead with the slowdown pass"*. MARS demo image of this tree; VERIFIED unless marked.

### 10.1 Measured first

`speed.py mars 00` (running RIGHT with B every 4 frames, her MARS kit): 00-00 (no enemy) at 100 % with her update at
86.3 scanlines; 00-03 at 74 %, 00-06 at 68 %, her update 91 in both. A single run among enemies follows one chain of
their own behaviour, which any change of timing changes (one probe build gained 9.5 points in 00-03 and lost 5 in
00-06 for the same 6 scanlines); `speed.py mars rr` therefore enters each room three times, waiting 60, 90 and 120
frames before 200 frames of the same fire, and takes the mean: 00-03 71.8 % (66, 77.5, 72), 00-06 68.8 % (74, 58,
74.5). **Soma**, running and attacking in the same six entries: 100 % in all six; the gap is hers.

**The profiler** (`tools/sram_trace.c` `prof`) wrote only the 400 busiest blocks, about a third of a busy frame; it now
sorts once and writes every block that ran. With the whole frame, `funcmap.py`'s `_intr_main` (27.5 scanlines a frame
in 00-06) turned out to hold **Aria's cell lookup** (cvaos sub_08001A00 and sub_08001800, which have no label of their
own in the decomp's assembly): 9.4 scanlines a frame in 00-06, and 8,000 cycles a frame in 00-00, where no enemy calls
it, for her cache's 15 misses: about 550 cycles a call (her cache misses 7 cells a frame standing, 10 to 15 firing).

### 10.2 What was cut

| Cut | Where | Measured (00-00, running and firing) |
|---|---|---|
| **Aria's cells read directly.** A miss of the cell cache no longer calls Aria's routine: the same computation on BG1's metadata (EWRAM 0x0200A094), its metatile map, its collision table and, when bits 6-7 of 0x0200A074 are set (in many rooms: 00-03, 00-05, the save and statue rooms), the bitmap of 16 px blocks at 0x0200F0C0 that makes empty or water cells solid; the flips go to Aria's byte at IWRAM 0x03003CBC as its routine leaves them. A room without a collision table still goes to Aria's routine (it then reads registers it never set). | `samus.c` `aria_cell_fast` | her update 86.3 to 83.7 |
| **The hit pass's and the breakables pass's walks of the 46 entity slots, and the hit pass's box loop, from IWRAM** as ARM code (`iwram.h`: one body, a cartridge copy as the fallback; `sm_iw_ok`, the guard without copying or counting). The same slots in the same order, so the same hits. | `weapons.c` `hit_live`, `hit_reach`; `candles.c` `kinds` | the hit pass 8.7 to 5.2; her update 83.7 to 80.3 |
| **The swap's refill of Aria's sprite list and shadow OAM from IWRAM**, rewriting in her OAM range only the entries she drew this update (that range is not loaded at the swap in and only her draws write it, as Fusion's gNextOamSlot counts) | `samus.c` `pattern_iw` | 80.3 to 79.8 (standing 50 to 49) |

The IWRAM image is now 0x03006400-0x03006F6B (2,924 bytes of the 3 KiB range; 148 left).

### 10.3 The speed now

| Scenario | before | now |
|---|---|---|
| 00-00, running and firing every 4 frames | 100 %, her update 86.3 | 100 %, 78.5 to 79.8 |
| 00-03, the same, mean of three entries | 71.8 % (66, 77.5, 72) | **85.2 %** (75, 91, 89.5) |
| 00-06, the same, mean of three entries | 68.8 % (74, 58, 74.5) | 70.3 % (70.5, 63, 77.5) |
| 00-03, her update while firing (mean of three) | 92.3 | 84.1 |
| 00-06, the same | 93.6 | 85.4 |
| 00-03, standing, beam every 15 (`samus-speed`) | 93.8 % | 95.4 % |

### 10.4 Checks

- **`samus-cells-mars-demo`** (new, `tools/emu_checks/samus_cells.py`): the unit's sweep (test switch EWRAM 0x0203DC60
  bit 1) looks every cell of a room and two around it up both ways, Aria's routine and the reader, and compares the
  byte and the flips. Fourteen rooms in nine areas (00-00, 00-03, 00-05, 00-06, 00-14, 00-36, 01-00, 02-00, 03-21,
  03-23, 04-00, 05-00, 07-00, 08-00), one whole sweep each from its first cell: **no cell differs**, none handed to
  Aria's routine; 6 slope cells with a horizontal flip and 130 bitmap blocks met; her play in 00-04 made 971 lookups
  through the reader. Mutations: `noflip` (6 cells differ, in 04-00), `noblocks` (seven rooms differ), `own` (Aria's
  routine for every lookup: 15 judgments fail).
- **`samus-speed-mars-demo`** now also runs and fires every 4 frames in 00-00 and wants full speed, her update at most
  84 scanlines and the hit pass at most 6.5 (measured 78.5 and 5.3); the pattern compare checks the new refill on
  every swap (108 swaps, none differing). Mutations: `pattern` (`SM_MUT_PATTERN_NO_OAM`, her drawn entries left
  behind: 3,756 halfwords differ), `old` (19 judgments fail, her update 120 running and firing).
- The behaviour checks of her weapons, candles, walls, enemy boxes, ledges, stairs, spikes, water, doors and gears
  pass on this build.
- **`samus-events`** (B, her update firing as the unit is against the hit pass as stage 4 was merged, test switch
  `T_ALLPROJ`) fell under its floor of 10 scanlines saved (9.2): that switch's extra cost was the box loop over all 46
  slots, which now ran from IWRAM in both modes. Under the switch the pass's loops now run from the cartridge, as they
  did when stage 4 was merged; measured 15.6 saved (30.6 when the check was written: the parts both modes share are
  cheaper now).
- **`heroes`** failed once on its way back from the statue: with the new timing a merman knocked her back in 00-05's
  pool and she grabbed the edge of its middle platform from the water (right: she grabs Aria's one-way ledges), where
  the walk kept holding LEFT. The walk (`demo_world.samus_statue_to_0004`) now lets go with DOWN and goes on, up to
  three times, as a player would (`tools/spikes/samus-castle/pool_route.py`, `ROUTE=back`).

### 10.5 What is left, and what it would take

Running and firing among 00-06's skeletons her update is still about 85 scanlines, and the draw hook 9.4: the swap
21 (mostly DMA between EWRAM and IWRAM), Fusion's projectile update and drawing about 22 with up to 16 shots alive,
her collision 11 to 13, Fusion's physics 6.5, Aria's scrolling and streaming for her 8 to 9.6, Fusion's graphics 4.
None of what is left is a cheap cut; each of these needs a decision or a study of its own:

- **More IWRAM.** 148 bytes are left in the range. The cell reader and the cache lookup in IWRAM would save about 2
  scanlines but need about 300 bytes more, that is moving the range's end towards the deepest stack seen (0x03007B00).
- **Narrower swap windows.** 0x03004D00-0x03004DFF and 0x03005300-0x030053FF are exchanged whole, four transfers a
  frame; only some of Fusion's variables in them are used by her update. Narrowing them is a study of which.
- **Fusion's own hazard routine** still costs 1.3 scanlines a frame in the castle (Fusion's effect code asks it and it
  reads the unit's zeroed copy of Fusion's clipdata in full). A clipdata size of 0 would make it return at once, but
  every other Fusion reader of that size would see it too.
- **Fusion's projectile code** (update and draw) is the game's own work for each shot alive.

Not measured: the vanilla demo (her kit there has no full beam), and a boss room.

## 11. R2 batch 16, lane F (2026-11-27): lag frames, Graham's fight, the swap's windows

The lead, playtest notes on release 344b: "Samus still has a decent amount of lag in the castle. The Graham fight was
especially noticable." MARS demo image (the image `make demo-mars` builds); VERIFIED unless marked.

### 11.1 How lag is measured now

- **A lag frame** is an emulated frame in which Aria's main loop did not finish: AgbMain adds one to its frame counter
  (0x02000000) each pass and then waits for the next VBlank, so emulated frames less the counter's rise are the frames
  lost (read: cvaos main.c).
- **A pass's work** (new): the tracer's `watch` now also prints the scanline of each store (`tools/sram_trace.c`), so
  the store AgbMain makes to the counter times each pass: scanlines from the VBlank it woke at to that store, plus
  about five lines to its wait (sub_08000424, sub_0803CDDC; every store 222 lines or less into its frame made the next
  VBlank, of the later ones some did not). Over 228, the pass lost a frame. This shows the margin, which the lag count
  alone does not: Soma's passes in Graham's fight are 139 to 157 lines on average.
- **Spike** `tools/spikes/f-castle-speed/` (`lag.py HERO GROUP`, `flib.py`): Samus or Soma in the image, or vanilla
  Aria's Soma (title, NEW, the opening; the vanilla sector table), Aria's room request, then 240 frames about the
  hero's place (RIGHT 20, LEFT 40, RIGHT 20, B every 8 frames, a jump every 80) in 20 rooms (the corridor's first
  rooms, and the rooms with the most enemies in Aria's room lists), or Graham's fight in 09-04: his scene, then 300
  frames of each phase (his first form; the second with its hands; the core once the hands are down), reached for every
  hero by writing what his hit handlers write on a lethal hit. `table.py` puts runs side by side, `prof_cat.py` sums a
  profile by engine, `longpass.py` lists the long passes beside her counters, `access.py` and `access_sum.py` are
  11.3's study, `check_on.py` runs the check's sessions on any image.

### 11.2 Where her frame goes

In Graham's first phase a pass costs her (the tracer's profile, scanlines a pass, DMA not counted) 36.3 in her unit,
20.3 in Fusion's code and 8.6 in her IWRAM code, against Soma's own update, about 26 in Aria's code and 5.5 in the Aria
unit's HUD; with her DMA (the swap's windows, her tiles) she adds about 60 lines to each pass in every room (00-00:
Soma 87, her 152). Her update's own counter read 110 in Graham's room against 80 in 00-00, but 33 of that is Aria's
VBlank interrupt, held back while her swap has interrupts off and run inside her segment 5 when they come back on
(INFERRED from the segment and the profile): her own cost is the same in both rooms. Aria's own work in Graham's fight
(Soma 139 to 152 a pass) leaves her less room than any other place measured. Two things of hers cost for nothing:

- **The swap's windows** move about 3.8 KiB each way every frame, with pieces her update never touches (11.3).
- **The walk for the repaired objects** (`kinds_scan`, every 16 frames) compared each of the room's 46 entity slots
  with eight update routines, empty ones too: about 9 lines on those frames (her physics segment 7 -> 16), enough to
  push a busy pass over its VBlank.

### 11.3 The swap's windows: what her update touches

`tools/sram_trace.c` has a new command, `access LO HI GATE VALUE` / `access dump PATH`: which bytes of a range are
read and written, and by which code (Fusion's ROM, Aria's, a unit's, IWRAM code, DMA), while a word holds a value
(kept by the store hook); loads of every width and LDM count (a new loadMultiple hook). Gated on CTL+0xBC holding
SALL_MAGIC, it covers exactly the inside of her swap. `access.py` over 0x03000000-0x03005400 in four scenarios (00-03
and 00-00: walking, jumps, the beam, missiles, a charge, the ball, bombs, a power bomb, the Speed Booster, a
shinespark, zombies' hits; 00-05's water; Graham's three phases; her death) found these pieces untouched by anything:
0x03000680-0x030007F7 (Fusion's sprite system), 0x030008D8-0x03000953 (the escape timer's and ammo digits' graphics),
0x03000BE8-0x03000BFF, all of 0x03001458-0x030014FF (gSaXData, gNonGameplayRam), 0x03004D00-0x03004D1B,
0x03004D90-0x03004DDB (gSaXPalette, the display registers' copies), 0x03004DE8-0x03004DFF (the music track,
gHatchData) and all of 0x03005300-0x030053FF (gClipdataCodePointer, unread behind the clipdata gate; the animated
graphics, tanks, scrolls, haze). With `AOF_ACCESS_MAP` set, `tools/sram_trace.py` records the same map in every tracer
session and writes it at close, so the map can be taken over the whole samus-* suite (11.6).

Found on the way (not changed): while a power bomb goes off, Fusion's code inside her update walks gSpriteData, which in
the castle is Aria's sprite list (not loaded while the sprite-test gate is on, section 8.2), takes the words Aria's
frame start fills with 0xFFFF as live sprites' status, and writes a byte into eight of them; the swap's full refill of
Aria's pattern (section 10.2) puts them right. So the refill must stay whole: a cut that refilled only the ranges her
data was loaded into was built, found wrong by this map, and not kept.

### 11.4 What was cut

| Cut | Where | Measured |
|---|---|---|
| The pieces of 11.3 are exchanged only on the swap of her first update of a boot (SamusInit runs there and may touch anything; CTL+0xF4 bit 1 remembers it for the swap out); the windows are a table of pieces with flags | `samus.c` `narrow`, `swap` | swap in + out 21.6 -> 17.6 scanlines a frame |
| The walk skips empty slots | `samus.c` `kinds_scan` | her physics segment's peak 16 to 18 -> 10 to 11 |

Her update is about 4.5 scanlines cheaper in every room (table below). No RAM, no patch, no tile or palette row
(CTL+0xF4 is the swap's own byte). Breakages for the check: `SM_MUT_SWAP_FULL`, `SM_MUT_KINDS_EVERY_SLOT`.

### 11.5 Before and after, room by room

Lag frames in the window (300 frames a phase of Graham's, 240 a room) / a pass's work, mean and 90th percentile
(scanlines of 228) / her update's mean. "before" is m1 at 43eaa87 (image 0ab643ee), "after" this lane. Single runs:
enemies follow their own paths, which any change of timing changes, so a room's figures move by a few frames.

| room | vanilla Aria's Soma | Soma (this image) | Samus before | Samus after |
|---|---|---|---|---|
| Graham 1 | 0 / 139, 157 | 0 / 139, 150 | 6 / 201, 212 / 109 | 5 / 197, 210 / 106 |
| Graham 2 | 0 / 148, 159 | 0 / 152, 162 | 48 / 222, 259 / 111 | 28 / 216, 229 / 106 |
| Graham 3 | 0 / 147, 154 | 0 / 152, 160 | 63 / 224, 274 / 111 | 18 / 212, 226 / 105 |
| 00-00 | 0 / 87, 99 | 0 / 87, 98 | 0 / 152, 162 / 80 | 0 / 148, 158 / 75 |
| 00-01 | 0 / 126, 134 | 0 / 127, 135 | 0 / 192, 200 / 99 | 0 / 187, 195 / 94 |
| 00-03 | 0 / 144, 154 | 0 / 145, 155 | 12 / 209, 222 / 84 | 8 / 208, 222 / 80 |
| 00-06 | 0 / 169, 179 | 1 / 167, 177 | 54 / 234, 307 / 86 | 53 / 229, 301 / 81 |
| 00-10 | 0 / 150, 177 | 0 / 151, 184 | 11 / 186, 197 / 81 | 9 / 180, 193 / 77 |
| 00-16 | 0 / 116, 131 | 0 / 121, 134 | 0 / 172, 186 / 83 | 0 / 167, 182 / 78 |
| 00-18 | 0 / 104, 115 | 0 / 113, 128 | 2 / 173, 187 / 84 | 2 / 168, 181 / 80 |
| 02-03 | 0 / 139, 152 | 0 / 146, 170 | 16 / 185, 223 / 89 | 34 / 186, 266 / 85 |
| 02-10 | 0 / 99, 117 | 0 / 100, 118 | 0 / 169, 185 / 91 | 0 / 165, 180 / 87 |
| 03-06 | 0 / 143, 156 | 0 / 148, 162 | 44 / 191, 274 / 90 | 35 / 216, 268 / 92 |
| 03-19 | 0 / 160, 170 | 1 / 158, 170 | 68 / 240, 443 / 84 | 64 / 232, 440 / 80 |
| 04-01 | - | - | 6 / 184, 203 / 93 | 5 / 179, 199 / 88 |
| 04-08 | 0 / 108, 118 | 0 / 112, 122 | 5 / 156, 203 / 85 | 3 / 168, 192 / 80 |
| 07-14 | 0 / 150, 165 | 0 / 154, 169 | 43 / 202, 275 / 108 | 38 / 198, 280 / 101 |
| 07-18 | 0 / 122, 131 | 0 / 129, 137 | 31 / 160, 232 / 82 | 17 / 154, 223 / 77 |
| 07-20 | 0 / 121, 134 | 0 / 128, 141 | 8 / 144, 206 / 97 | 3 / 157, 195 / 91 |
| 07-29 | 0 / 118, 131 | 0 / 124, 137 | 23 / 188, 228 / 85 | 18 / 185, 224 / 81 |
| 07-55 | 0 / 131, 143 | 0 / 133, 146 | 4 / 153, 202 / 79 | 2 / 150, 195 / 75 |
| 08-11 | 0 / 134, 144 | 0 / 141, 155 | 31 / 200, 269 / 100 | 29 / 183, 273 / 99 |
| 08-19 | 0 / 110, 121 | 0 / 115, 127 | 5 / 152, 200 / 86 | 5 / 150, 196 / 82 |

Vanilla and Soma never lag (one frame each in 00-06 and 03-19 for Soma). The busiest places for her are Graham's
fight, 00-06 and 03-19, where Soma's passes already take 150 to 170 lines. (04-01: the heroes walked out of the room in
the vanilla and Soma runs, so their figures measure another room and are left out.)

### 11.6 The check, and the checks run

**`samus-lag-mars-demo`** (`tools/emu_checks/samus_lag.py`): Graham's three phases as in 11.1 (her energy put back
every 8 frames: a death would restore her to the station), for Samus (S) and Soma (N). Judged: N no lag frame; S at
most 70 lag frames of 900 (measured 49, image a446e483; 82 with the check's own scenario on the image before this lane), her swap at
most 19 (17.6; 21.6 before), her physics segment never above 13 (10 to 11; 16 to 18 before). Mutation
`SAMUS_LAG_MUTATE=old`: 141 lag frames, the swap 25.2 (each piece costs a transfer of its own), the segment 17: fails
all three.

**`samus-speed-mars-demo`** on this tree: passes; running and firing in 00-00 her update 79.1 -> 74.8 scanlines
(budget 84), the beam phase 94.2 -> 98.3 %, the missiles 90.9 -> 98.4 %, the swap in 8.9 -> 7.0 and out 11.7 -> 9.6;
every one of 108 swaps compared with Aria's pattern, none differing. Its mutation `old` still fails (16 judgments).
The test switches that bring back the older swaps (CTL+0xBB bits 5 and 7, set only by that mutation) take the full
windows too.

**Every samus-* check** (84 with the new one, `test_emu.py --jobs 4`), with `AOF_ACCESS_MAP` recording the swap's
windows in each of their 128 tracer sessions: 83 pass. The union of the maps: inside her update nothing read any byte
of the pieces no longer exchanged; the only touches were writes on her first update of a boot, which exchanges the full
windows: gSaXData (0x03001458-0x0300147B) by SamusInit (its only writer outside the SA-X's sprites, read: mf samus.c)
and gClipdataCodePointer (0x03005318) by the unit's own init block.

The one failure, **`samus-chaos2-orbs-mars-demo`** (lane GA, batch 14): her beam hit Chaos's small orbs 0 times
(65 hits on other parts; at least 3 wanted). It is the check's timing, not this change: m1's own Samus code (43eaa87)
with a delay loop added at the end of her update gives 0 orb hits for 50 iterations and 800, 7 for 150, 9 for 400
(m1 as it is: 7); with this lane's swap and walk each undone alone (`SM_MUT_SWAP_FULL`, `SM_MUT_KINDS_EVERY_SLOT`,
which leave her update's behaviour as on m1) it also gives 0. Its homing orbs meet her one diagonal aim or not by the
frame. Tried and not kept: three aims in turn (diagonal, up, forward) pass on all four images but also let its
mutation (`point`) hit an orb four times; five stretches from different places (a step between them) gave the box test
14 to 20 orb hits and the point test 6 to 12.

**Made robust (2026-11-27, the coordinating session's request; lane GA not running).** The check now asks the question
its repair answers, box against box, with the timing taken out: three tries in his second phase, each with a real orb
in reach held, a frame at a time, 24 px ahead of one level missile of hers, its top row two rows above the bottom row
of the missile's box (the missile's own box from +0x16-+0x1C, the orb's from Aria's hitbox entry), so that the boxes
share two rows and the missile's centre never enters the orb's box. Every try must hit (a try with no orb in reach in
900 frames or no missile is not counted; up to six). About 25 s a session. Run on six versions of `src/samus/samus.c`
(`tools/spikes/f-castle-speed/orbs_matrix.sh`):

| `src/samus/samus.c` | box test (the check) | point test (mutation `point`) |
|---|---|---|
| this lane's (8ca9cb5) | 3 of 3 hit: PASS | 0 of 3: FAIL |
| m1 (43eaa87) | 3 of 3: PASS | 0 of 3: FAIL |
| m1 + delay loop, 50 iterations | 3 of 3: PASS | 0 of 3: FAIL |
| m1 + delay loop, 150 | 3 of 3: PASS | 0 of 3: FAIL |
| m1 + delay loop, 400 | 3 of 3: PASS | 0 of 3: FAIL |
| m1 + delay loop, 800 | 3 of 3: PASS | 0 of 3: FAIL |

The orb Aria makes is real (its update, HP, handler and gate run as in the fight); only its place is held. The
lead's case, her beam at homing orbs, is what the box test makes possible; the check no longer counts those chance
meetings, which no fixed keys repeat across timings.

`make test-unit`: 492 tests, OK (one expected failure). Image SHA-1s (this tree): `make demo` b9fab781, `make
demo-mars` a446e483 (the check's), `make samus-mode` 40fc622c (m1: 7c6f724a, 0ab643ee, f803642b). Not run: the full
`make test`, the vanilla demo's checks other than those named samus-*, hardware.

### 11.7 What is left, and what it would take (for the lead)

She still adds about 55 lines to every pass; where Aria's own pass is 150 lines or more (Graham's fight, 00-06, 03-19,
03-06, 07-14) some passes go over. What is left is spread thin (the swap 17.6, Fusion's projectile update and drawing
about 17 while she fires, her collision 8 to 10, the draw hook 9, physics 7.5, the hit pass 7, graphics 4), each the
two games' own work or measured before as bound by the data it reads (m15-playtest-castle.md 4.1, 4.3). Options:

1. **Faster cartridge wait states while she plays the castle** (WAITCNT 0x401B: the cartridge's first access 2 cycles
   instead of 3; both games set 3). Measured by writing it once in 09-04 (`check_on.py`, `WAITCNT=0x401B`): Graham's
   fight 48 -> 5 lag frames, a pass in his second phase 213 -> 203 lines. Whether every flashcart reads the ROM that
   fast is not known (ASSUMED a risk: carts are made for the games' 3 cycles); emulators do.
2. **Draw or update less of her shots in the castle**: no trail particles, or fewer projectiles in flight. Changes what
   is seen; not measured.
3. **Her shots drawn straight into Aria's OAM** instead of Fusion's ProjectileDraw into gOamData, converted and placed
   after (about 4 to 5 lines while she fires, INFERRED from the profile): a rework of her drawing, a study of its own.
4. **Accept** the remaining lag in the heaviest rooms and fights.

### 11.8 Does the narrowed swap change her movement? (2026-11-27, the integration lane's finding)

The integration lane saw `castle-messages` session B (lane C) fail on the merged branch: her 20-frame walk LEFT in
00-05 went -34 px before the item box and -20 after (wanted within 2 px), against -30 and -31 with `SM_MUT_SWAP_FULL`.

- **No byte.** The access map over that check's sessions (`AOF_ACCESS_MAP`) shows nothing inside her update touching
  the pieces, by code or DMA, but SamusInit's writes on the first update. `tools/spikes/f-castle-speed/cm_walks.py`
  traced each walk a frame at a time: narrowed and full windows give the same x, pose and speed pass for pass until
  the full-window run loses one pass to lag; the narrowed one, a pass further, runs off 00-05's ledge at x 180 (Fusion
  pose 4, in the air, then 17, hurt), and every place after differs from there.
- **The check's walk hung on the timing, not on the windows.** m1's own Samus code (full windows, the old walk of
  `kinds_scan`) with a delay loop added to her update: 50 iterations gives -34 / +15 / -20, failing as the narrowed
  image does; 150 gives -30 / +18 / -31, passing. VERIFIED.
- **`castle-messages` repaired** (`tools/emu_checks/castle_messages.py` `take`): for Samus a step RIGHT before the
  walk measured, so that it turns round as the walk after the box does and stays away from the ledge. On the
  narrowed image, with full windows, and on m1's code with the 50 and 150 delays: walks -34 / 34 / -34 (Soma),
  18 / -21 / 18 / -21 (Samus), all PASS. Its mutations `name-box` and `no-stop` still fail.
- **New check `samus-swap-same-mars-demo`** (`tools/emu_checks/samus_lag.py`): her trace over a scripted sequence in
  00-00, one step a pass of Aria's main loop (standing, a walk into a run, a running jump and landing, a stop, the same
  leftwards, Aria's hold byte set with RIGHT pressed, the world stopped with RIGHT pressed, a walk and a jump), on the
  narrowed image and the `SM_MUT_SWAP_FULL` image: her Fusion x, y, speeds and pose and slot 0's room x and y after
  each of 474 passes, identical. Mutation `SAMUS_SWAP_SAME_MUTATE=samusdata` (`SM_MUT_SWAP_DROP_SAMUSDATA`: gSamusData
  left to the first update): differs from the first pass, fails. (gSamusPhysics dropped the same way changed nothing:
  her update writes it whole before reading it.)
- `samus-lag-mars-demo` on the merged branch with this: 50 lag frames of 900 (49 before the merge; 82 on m1), the swap
  17.6, the physics segment at most 11: the gain is all there.

## 12. R2 batch 17, lane SP (2026-11-27): the speed check's budget, its mean and its maximum

The lead (batch 17, `00-lead-directives.md`): `samus-speed-mars-demo` "passes with no margin. Find why the maximum
reached the budget and make the check sound ... not raised to make it pass." The figure in question: batch 16's
"her update mean 74.8 and max 84 lines (budget 84)" (`m14-integration.md` 20.3). The images are the check's own
(`make demo-mars` with its starts, as the check builds them). VERIFIED unless marked.

### 12.1 What the budget judges, and where 84 came from

- **The mean, not the maximum.** The judgment of the running-and-firing phase (00-00, RIGHT with B every 4 frames,
  200 frames; section 10.4) compared the **mean** of her update's cost (CTL+0x08: scanlines from the top of
  `sm_update` to its end) with 84, from b1735b1 (2026-11-15) to this section. The **maximum** (`update_max`) was
  written into the result beside it in the same commit and never judged (read: the check at c5a34f8 and
  `git log -S update_max`). 84 was set on that day's mean of 78.5 against 86.3 before section 10's cuts.
- **The record** (the lanes' and integrations' `result.json` of this check, read in their worktrees): mean / maximum
  84.0 / 93 (2026-11-20 to 22, batches 2 to 14: the "no margin" of `m14-integration.md` 6.4 was the mean's), 80.9 / 90
  (2026-11-24, after lane PA's cuts), 79.1 / 88 (batch 15), 74.8 / 84 (batch 16). The maximum has always stood 8 to 9
  above the mean; batch 16's 84 was the maximum read against the mean's budget. The judged figure had 9.2 scanlines of
  margin.

### 12.2 Stable from run to run

Four runs of the check on this tree (c5a34f8): 74.8 / 84 each, beams 98.3 %, missiles 98.4 %. Three runs on m1 at
7be2e9d (batch 15, its own image): 79.1 / 88 each (94.2 %, 90.9 %). 00-00 has no enemy and the emulator repeats
itself: the figures repeat to the decimal.

### 12.3 The pass that makes the maximum

Spike `tools/spikes/sp-margin/runfire.py`: the check's own session (same keys, same frames) with every pass of the phase
written down (its segments, the shots alive, the sounds asked); `pdiff.py` puts two one-frame profiles side by side.

- Her update runs from about scanline 211 (after Aria's VBlank work) to about 66 of the next frame; on none of the
  200 passes does a VBlank fall inside it, so the figures are her own (not Aria's interrupt held back, as in Graham's
  room, 11.2).
- The cost follows what is alive: 3 projectiles 64.1 (8 passes), 6 70.8 (27), 9 75.9 (165). Every 12th pass a new
  shot of her beam starts (the count back from 6 to 9), and those passes are the 82 to 84.
- **On a firing pass** Fusion asks her beam sound (0xCD) once for each of the shot's three projectiles, so three of
  Aria's MPlayStart run in `sm_snd_frame` after the swap (segment 4); on pass 168, the maximum, a footstep of her run
  (0x65) as well: four starts. A probe build (laps around `swap(0)` and `sm_snd_frame`, not committed): `swap(0)` 9 to 10
  on every pass, `sm_snd_frame` 6 to 7 on the firing passes, 0 to 1 on the others. Pass 168 against 169 in the
  profiler: `sm_snd_frame`'s own code 3.4 scanlines more, the kernel's `__udivsi3` 0.8 (`aria_prio`'s divisions), Aria's
  TrackStop 0.4, `ours_playing` 0.3, `request` 0.4 (inside the swap), Fusion's ProjectileInit and ProjectileCount 1.1
  (the new projectiles).
- Pass 168 in segments: swap in 7, physics 7, collision 10, graphics 4, projectiles 25 (23 on the passes around it),
  her draw 2, swap out with the sounds 16 (10), camera 8, hit pass 4: 84. **INFERRED:** the maximum is the scenario's
  peak by construction (the most projectiles alive and a new shot with its sounds), her own work and Fusion's own sound
  requests; nothing else lands on it.

### 12.4 Batch 16 did not raise the maximum

Batch 15's image and batch 16's pass by pass (the same projectiles alive on all 200 passes): every pass is 3 to 10
scanlines cheaper, 4.3 on average: the swap in 2.0 and the swap out 2.0 (lane F's narrowed windows), physics 0.3 on
average and 6 on the passes of `kinds_scan`'s walk (lane F's skip; 15 and 16 on batch 15's passes 21 and 37). Every
other segment is the same within one scanline: lane C's two-line box hooks, lane S's ship code and the rest of batch
16 cost nothing measurable here. The maximum is the same pass in both, 88 -> 84.

### 12.5 What changed: both figures judged, grounded on batch 16's measurement

The budget of 84 held nothing of the three cuts made since it was set (lane PA's, batch 15's, lane F's): her update
could give back 9 scanlines in this phase and pass, and the figure read, the maximum, had no budget at all. Both are
now judged (`tools/emu_checks/samus_speed.py`), each set as the check's other budgets are: between her cost with the
newest cut and without it.

| | batch 16 (c5a34f8) | lane F's swap undone (`SM_MUT_SWAP_FULL`) | both of lane F's cuts undone | batch 15 (7be2e9d) | budget |
|---|---|---|---|---|---|
| mean | 74.8 | 82.1 | 82.5 | 79.1 | **at most 78** |
| maximum | 84 | 91 | 91 | 88 | **at most 87** |

(`SM_MUT_KINDS_EVERY_SLOT` alone: 75.1 / 84; 00-00 has few objects to walk.) The margins are 3.2 and 3 scanlines: room
for small additions to her update; a lane that needs more asks the lead. The result also names the pass that makes the
maximum (`max_pass`: its index, nine segments, sounds started, projectiles alive): extra reads only, the figures are
unchanged. No change to her code, no RAM, no patch site, no image changed.

Mutations (each its own run): **`swap`** (new, `SM_MUT_SWAP_FULL`): mean 82.1, maximum 91, those two judgments fail,
nothing else (it passed the old budget: 82.1 is under 84). `old`: 18 judgments fail (mean 125.1, maximum 134). `rom`:
6 fail, its own (no frame from IWRAM, the hook's cost; the mean 77.2 and maximum 86 are within the new budgets).
`pattern`: fails (5,295 halfwords differ).

### 12.6 Checks run, and what is left

- `samus-speed-mars-demo` PASS on this tree; `samus-lag-mars-demo` PASS (50 lag frames of 900, image 571013e7);
  `samus-swap-same-mars-demo` PASS. `make test-unit`: 503 tests OK (one expected failure). Not run: the other samus-*
  checks (her code is not changed), the full suite. Image SHA-1s unchanged (no `src/` change), built: `make demo`
  f56435a8, `make demo-mars` 571013e7, `make samus-mode` cd4eba08, as on m1.
- Not built (the lead, 2026-11-27: "nothing more is built for her speed now"): the three requests of her beam sound on
  a firing pass started once (MPlayStart three times on the same header before any sound frame should leave the player
  as one start does, INFERRED from m4a's MPlayStart, not checked against Aria's copy or by ear): about 3 scanlines off
  every 12th pass; `aria_prio`'s division as a table of 128 bytes: 0.8. Both would lower the maximum, not the lag in
  Graham's fight by much.
- For whoever reports the check: "her update mean X (at most 78), max Y (at most 87)".
