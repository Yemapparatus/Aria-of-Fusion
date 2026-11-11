# Samus in Aria: the rest of her moves, her shots, a first hit on an Aria enemy

Date: 2026-11-11 (one-hour push). Key `samus-moves`. Builds on `port-samus-proto.md` (read that first). Test unit
`src/kernel/testhooks/samus-moves/` (a copy of `samus-proto`, built only with `--test-hooks samus-moves`), driver
`tools/spikes/samus-moves/run_moves.py`, outputs in `build/samus-moves/` (git-ignored).

Tags: **VERIFIED** = measured here in mGBA 0.10.5 (HLE BIOS) through the tracer (`tools/sram_trace.py`), or read at
the cited source. **INFERRED** = reasoned from verified facts. **ASSUMED** = not checked. Nothing ran on hardware.
Positions are Fusion sub-pixels (4 per Aria pixel) in the Aria room unless marked "px".

## Result in one table

Room: Dance Hall 03-23 (cold-boot arrival `dance-hall-03-23`), collision from Aria's map, narrowed swap, drawing on,
no camera follow (follow makes Soma walk into doors; see "What went wrong"). Equipment poked into her buffer:
morph ball (`gEquipment.suitMiscStatus` = 0x40), missiles 10/10, normal beam. Button assignments poked: arm missiles
R, diagonal aim L.

| Move | Works? | What was seen (VERIFIED, `result-moves-dance-hall-03-23.json`) |
|---|---|---|
| Crouch | yes | DOWN: pose 7 (CROUCHING), y stays 639 |
| Morph | yes | DOWN again while crouched: pose 12 (MORPHING) then 13 (MORPH_BALL) within 8 frames |
| Roll | yes | RIGHT in the ball: pose 14 (ROLLING), x 944 -> 1124 in 24 frames, x speed up to 96 |
| Un-morph | yes | UP: pose 13 -> 7 (crouch); UP again: 7 -> 0 (standing) |
| Turning | yes | LEFT while facing right: pose 1 (TURNING_AROUND) for 3+ frames, then direction 0x20 |
| Run | yes | pose 3, x speed ramps 24 -> 84 -> 96 |
| Spin jump | yes | A while running: pose 11 (SPINNING), y velocity 146, rises 639 -> 542 (24 px), lands back on y 639; also at the left wall (pose 11, y 559 -> 482) |
| Aim up | yes | UP standing: arm cannon direction 4 (UP) |
| Aim diagonal | yes | L+UP: diagonal aim 1, cannon 2; L+DOWN: diagonal aim 2, cannon 3. R+UP only aims up (R arms missiles) |
| Aim down in mid-air | yes | DOWN while falling: cannon 5 (DOWN) |
| Mid-air morph | not a Fusion move | DOWN twice in mid-air only aims down and she lands standing (pose 6 then 0). Fusion has no mid-air morph by DOWN (INFERRED from the pose table and this run) |
| Wall jump | not reached | she spins into the room's left wall (x stops at 94) but my key timing (RIGHT, then RIGHT+A) gave no pose 21/22; the move is not proven either way |
| Beam | yes, flies and draws | B: pose 2 (SHOOTING), a type-0 projectile spawns at the arm cannon (1012, 556), moves 24 per frame (6 px), drawn (screenshot `shots-burst.png`, a yellow shot left of her) |
| Beam stops at a wall | yes, at the ceiling | fired up: the shot spawns at y 460, moves to 444, then is removed (it hit Aria's ceiling, about 105-111 px; the same height stops her spin jump). Fired left at arm height across 03-23 it ran out to x 12 (3 px) and was removed at the room's left edge: the left end at that height is the door opening (ASSUMED) |
| Missile | yes | R then R+B: a type-10 projectile, accelerating (x 1012 -> 1064 -> 1462 over 34 frames), missile count goes down (not printed in the log, INFERRED from Fusion's `ProjectileMissileInit`) |
| Several shots at once | yes | four beams fired while running left: up to 3 alive at once, oam entries 11 |
| Hit an Aria enemy | partly | see step 3: one hit took an enemy from HP 18 to 17 and set its flash; in the run where Aria's entities were updating, Aria then froze |

Poses are the ref/mf `SPOSE_*` numbers (include/constants/samus.h).

Screenshots: Samus is only on screen in some of them, because without the follow the camera stays put and she runs
off the right edge. Looked at: `shots-burst.png` (her standing sprite mid-screen and one yellow beam shot left of her:
**the beam is drawn**), `shots-beam-11.png` (she is at the
right edge; the shot is already off-screen at 281 px). `moves-roll.png` and `moves-spin.png`: she is off-screen (x
281 and 297 px), so **the ball and the spin are seen only as pose numbers, not as pictures**.

## How the shots work

Changes against `samus-proto` (all in `samus_moves.c`; control block as in samus-proto, plus CTL+0x1F..0x2F):

- **Wider swap.** The narrowed window now swaps 0x0000-0x0BFF whole instead of 0x0000-0x00FF and 0x0960-0x0BFF.
  Her projectile code walks `gSpriteData` (0x03000140) itself, and `ParticleSet` writes `gParticleEffects`
  (0x030007F8). Both must be her own (empty) tables, not Aria's bytes. Ranges now: 0x0000-0x0C00, 0x0DE8-0x1500,
  0x4D00-0x4E00, 0x5300-0x5400.
- **Per frame (CTL+0x1F bit 0)**, inside the same swap and in Fusion's order (mf `src/in_game.c`):
  `SamusCallUpdateGraphics`, `ProjectileUpdate` (0x080812F0), `ProjectileDrawAll_False` (0x080819A0), `SamusDraw`,
  `ProjectileDrawAll_True` (0x080819EC). `gBg1X/YPosition` are set from Aria's camera before these calls.
  `ProjectileUpdate`'s address is VERIFIED by the `push {r4-r7, lr}` at the gap after `ProjectileInitSecondary`.
- **Wall stops.** No new collision code. The shot handlers call `ClipdataProcess`, which calls through
  `gClipdataCodePointer`, which is already the unit's routine that answers from Aria's map. VERIFIED: one more
  collision query per frame per live shot (`clip_queries` 6 -> 7), and the shot fired up is removed at the ceiling.
- **Graphics (CTL+0x1F bit 1, once).** Fusion's own loaders `ProjectileLoadBeamGraphics` (0x08081E5C) and
  `ProjectileLoadMissileGraphics` (0x08082010; both found as the two BLs in
  `ProjectileCallLoadGraphicsAndClearProjectiles` 0x080820EC) write OBJ tiles 0x80-0xBF and OBJ palette row 2, which
  are Aria's. The unit saves those 2 KiB and 32 bytes to EWRAM, runs the loaders, copies the result to Aria OBJ tiles
  **0x340-0x37F** and to a palette copy, and restores Aria's bytes. Each frame the beam palette goes to OBJ palette
  row **7** (Aria's buffer and PALRAM). In the OAM copy, Fusion tiles 0-0x7F go to 0x380+ (as before) and 0x80-0xBF
  to 0x340+, and a non-zero Fusion palette goes to row 7. Tiles 0x340-0x37F and palette row 7 are **ASSUMED free**
  in Aria; nothing was seen to overwrite them in these rooms.
- **No ROM bytes in the unit.** The tiles are copied from ROM at run time by Fusion's own code.

## Step 3: a shot hurting an Aria enemy

- **What the code does (CTL+0x1F bit 2).** After the swap, each live projectile of hers is tested against Aria's
  room entities (slots 0x1B-0x48 from 0x020004E4, stride 0x84; diamondsoul `aos-kb.md` section 2) that have an
  update pointer and HP (+0x34) > 0. The box is **ASSUMED**: 16 px wide around the entity's x and 32 px up from its y.
  On overlap, and when the entity's flash counter (+0x2D) is 0, the unit calls Aria's own `DamageEnemy` (vanilla
  0x0806E218, cvaos `sub_0806E218`; called `DamageEnemy` in `port-samus-hud-items.md`) with r0 = the enemy, r1 =
  Soma's entity, r2 = a hit record {elements 0, 0, attack type 0}. Read in cvaos: it calls `GetPlayerDamage`
  (0x08021530) with the attack type at record +4, applies weakness and resistance (0x0806B7D8), sets flash 8,
  subtracts HP, spawns the damage-number entity (`sub_08042B8C`) and returns 1 when HP <= 0. The shot is removed.
- **What happened (VERIFIED).** No room arrival has an enemy near the start (03-20, 03-23 and 00-00 have none at
  frame 110). So the driver walked Soma (follow on, RIGHT) out of 00-00 through its right door into the next room.
  That room has one enemy, slot 30, id 1, HP 18, at about (128, 191) px. The driver then put Samus 64 px left of it.
  - Run 1 (fired while the area name banner was up, Aria menu byte 3): **one hit, HP 18 -> 17, flash 7 -> 5**,
    return 0 (alive). The later shots did not count because the flash counter stayed 5: entities were not updating
    while the banner was up.
  - Run 2 (waited 160 frames for the banner to go, Aria menu byte back to 1): **one hit, HP 18 -> 17**. Then **Aria
    froze**: its frame counter stopped (290), the unit's frame count stopped (239), the menu byte went to 3, the
    entity list was empty and the screen was black (`enemy-after.png`).
  - Control run, same script with the hit test off (`--no-hit`): no freeze, the enemy stays at HP 18. So the freeze
    follows the `DamageEnemy` call. **Cause not found.** Candidates (ASSUMED): calling it from `SoftResetCheck`
    instead of from Aria's hit pass, the attacker pointer (Soma's entity) or the hand-made hit record, or the
    damage-number entity. Next step: call it from the place Aria's hit pass calls its enemy hit callbacks, or read
    what Aria's own hit pass passes in r1/r2.
  - Also seen in the control run: a beam shot stopped moving at x 604 and stayed alive for at least 26 frames. Not
    explained.
- **Records.** `result-enemy-castle-corridor-00-00.json` holds the control run (it overwrote the two hit runs, whose
  numbers above come from the driver's console log of this session); `enemy-after.png` is from the control run too
  (no hit). The driver now names files with `-nohit`, so a rerun keeps both.
- **So:** a Fusion shot can reach Aria's damage routine and take HP off an Aria enemy (VERIFIED once, twice in two
  runs), but the integration is not safe yet (the freeze), the hitbox is a guess, and death handling is not done.

## Frame cost (VERIFIED, VCOUNT delta around the whole hook, 228 lines a frame)

| Setup | Cost |
|---|---|
| samus-proto, narrowed list, drawing (port-samus-proto.md) | 35-37 lines |
| samus-moves, wider swap, drawing, projectile update on, no shot alive | 66-69 lines |
| crouching or ball, no shot | 66-71 lines |
| one beam alive | 70-72 lines |
| missile alive | 70-71 lines |
| three beams alive (burst) | 74-76 lines; max seen 77 (79 and 84 in the enemy runs, 84 on the frame of the hit) |

- 77 lines is about 34 % of a frame. No lag frames were seen in these runs: Aria's frame counter advanced with the
  emulator (INFERRED from `aria_frame` against `frame`; not measured as a lag count).
- **Where the extra cost comes from (INFERRED).** The wider swap moves about 2.8 KiB more each way (0x0100-0x095F),
  four DMAs of it per frame, roughly 30 lines. Projectile code with shots alive adds 2-8 lines. Cheaper: swap only
  the projectile and particle tables, and point her projectile code at an empty sprite table instead of carrying the
  whole 0x0140-0x07F7 range (the 0x0100-0x0960 range is mostly `gSpriteData`).

## What went wrong, and why

1. **Equipment offsets.** My first run poked `beamStatus` instead of `suitMiscStatus` (struct Equipment: suit is at
   +0xC, not +0xA), so morph did not happen. Fixed; morph works.
2. **Button assignments are zero after `SamusInit`.** `gButtonAssignments` (0x03001450) reads all zero in her
   buffer, so L, R and SELECT do nothing. The driver pokes R/L/SELECT/START. The unit should set them itself.
3. **Doors.** With the follow on, Soma's entity takes the doors Samus runs to. In 00-00 that gave a room change (her
   position is not moved into the new room) and later a black screen. In 03-23 Soma took the east crossing and the
   hand-over reset Aria (frame counter 0, `result-moves-dance-hall-03-23-follow.json`). The move runs were therefore
   done without the follow. `result-moves-castle-corridor-00-00.json` is that broken first run (wrong equipment, follow
   on), kept for the record.
4. **The build.** Another agent's half-made test folder (`src/kernel/testhooks/soma-hero/`, no `unit.json` yet) was
   being compiled into the kernel unit and broke every build. `run_moves.py` skips test folders without `unit.json`
   in its own builds (a patch of `units.Unit.sources` inside the script only; `tools/units.py` is not edited).

## Not done, not checked

- Wall jump not shown. Ledge grab, Speed Booster, Screw Attack, Shinespark, ladders, water: not tried.
- Charge beam, other beams, super/ice/diffusion missiles, bombs and power bombs: not tried. Bombs and power bombs
  will touch `gCurrentPowerBomb` and Fusion's BG effects (port-samus-ram.md), which are not adapted.
- Particle effects (muzzle flash, hit puffs) are created in her `gParticleEffects` but **not drawn**: Fusion's
  particle update and drawing are not called.
- Sound is stubbed (as in samus-proto).
- Enemy death, drops, experience, the enemy's own reaction, and enemies hurting Samus: not done.
- Off-screen shots: shots despawn by Fusion's on-screen test against her camera values; not checked against Aria's
  room edges in general.
- Only the vanilla Fusion base was built; MARS not tried.

## How to run

```sh
python3 tools/spikes/samus-moves/run_moves.py --part moves                 # moves in 03-23 (about 40 s)
python3 tools/spikes/samus-moves/run_moves.py --part shots                 # beam, missile, burst, cost
python3 tools/spikes/samus-moves/run_moves.py --part up                    # beam fired up into the ceiling
python3 tools/spikes/samus-moves/run_moves.py --part enemy --arrival castle-corridor-00-00 --follow \
        --scan 300 --scan-key 0x10 --shots 8                               # step 3 (ends in the freeze)
python3 tools/spikes/samus-moves/run_moves.py --part enemy --arrival castle-corridor-00-00 --follow \
        --scan 300 --scan-key 0x10 --shots 3 --no-hit                      # control run
```

Each run builds its own image under `build/samus-moves/img-<arrival>/` and uses one tracer session under 60 s.
