# samus-all: the four Samus-in-Aria prototypes in one unit

Test unit `src/kernel/testhooks/samus-all/` (TEST ONLY), driver `tools/spikes/samus-all/run_all.py`, outputs
`build/samus-all/`. Written 2026-11-11 in the last stretch of the one-hour push; everything below was run in that
stretch, one tracer session at a time, each under 60 s.

## What the unit is

A merge, made by copying (no other unit was edited):

- **samus-hero** is the base: Samus is the only player (hero byte 0x02013266 = 2 through three-entry copies of the
  player create and update tables), slot 0 follows her, the camera and room streaming follow slot 0, Aria's HP word
  drives Fusion's hurt pose, her OAM is copied into Aria's OAM from the SoftResetCheck hook (vanilla 0x08000950).
- **samus-moves**: her projectiles. Fusion's `ProjectileUpdate`, `ProjectileDrawAll_False` / `_True` run inside the
  second swap in Fusion's order; the beam and missile tile loaders run once (Aria's VRAM saved and restored around
  them) into Aria OBJ tiles 0x340-0x37F and OBJ palette row 7. The swap window takes 0x0000-0x0C00 whole. The
  optional hit pass calls Aria's DamageEnemy (vanilla 0x0806E218) for a shot overlapping an enemy. Its control bytes
  moved from CTL+0x1F.. to CTL+0x40.. (samus-hero already used +0x20..+0x3C); the shot x is corrected by X_OFF.
- **samus-slopes**: the exact-ground bridge. `SamusCheckCollisionAtPosition` (Fusion 0x0800A4E0) and
  `ClipdataProcessForSamus` (Fusion 0x08068B1C) are replaced through the same guarded trampolines; the unit's clipdata
  code pointer also goes through the bridge. The bridge reads Aria's cells through Aria's 0x08001A00 after removing
  samus-hero's X_OFF shift (her x = Aria room x + 64). The slopes log and its counters were left out (their EWRAM
  and CTL offsets collided with the projectile code); the "slope height under her centre" option is CTL+0x41 bit0.
- **The 0x03004810 fix**: the swap list now carries `{0x4810, 0x4814}` (gSamusUseYVelocityForX), so Fusion's physics
  writes it in her buffer, not over Aria's IWRAM code. CTL+0x41 bit1 is a test switch that leaves it out again.

Control block: samus-hero's map (docs/design/port-samus-hero.md) plus CTL+0x40 projectile flags (bit0 update and
draw, bit1 load graphics once, bit2 hit pass; the create sets 3), +0x41 options, +0x42 u16 hits, +0x44 s16 enemy HP
after the last hit, +0x46 last DamageEnemy return, +0x47 last enemy slot, +0x48 attack type, +0x50 hit record.

## Results

Build: `build_combined.py` with `--units aria --test-hooks samus-all` and a cold-boot arrival builds with no errors
(VERIFIED: the build ran, patches guarded and applied). `make test` was not run (the task forbids the default folders).

Tour 1, arrival `dance-hall-03-20` (she arrives at its right edge and walks straight through the door into the save
room 03-21), `run_all.py --hit`; samples in `build/samus-all/dance-hall-03-20-tour-hit/result.json`:

| Thing | Result | How known |
|---|---|---|
| She is the player, update runs every frame in play | works | VERIFIED: CTL update count rises with Aria's frame counter; cost 107-119 scanlines a frame, maximum 197 |
| Door 03-20 -> 03-21 | works | VERIFIED: room pointer changed 0x08D14BF8 -> 0x08D14C70 (combined-image addresses), she was resynced and kept walking |
| Door 03-21 -> 03-20 (back, walking left) | works | VERIFIED: room pointer back, resync count 3. Then the "Dance Hall" area banner shows and her update pauses while it is up (screenshot 9-end; INFERRED: Aria pauses entity updates under the banner, as for Soma) |
| Walk, jump | works | VERIFIED: x and y in the samples; pose 4 (mid-air) during the jump, back on the floor at the same y |
| Morph, roll, un-morph | works (with morph ball given) | VERIFIED: pose 13 (morph ball), 14 (rolling, x 8 -> 41), 0 after two UP presses; screenshot 5-roll shows the ball. The driver writes the morph-ball flag into her gEquipment, as the samus-moves driver did |
| Shots | work | VERIFIED: two projectile slots active after three B presses; screenshot 4-shoot shows two beam shots |
| 0x03004810 | unchanged | VERIFIED: the word read 0xE5D5100B from first play to the end, in every run. But see the A/B below |

Tour 2, arrival `castle-corridor-00-00`, `run_all.py --arrival castle-corridor-00-00 --hit` (shooting while walking
right): samples in `build/samus-all/castle-corridor-00-00-tour-hit/`.

| Thing | Result | How known |
|---|---|---|
| Her shots damage zombies through Aria's DamageEnemy | works, no freeze | VERIFIED: 8 hits in about 400 frames, enemy HP 18 -> 17 -> 16 -> 15 on one zombie (slot 0x20), Aria's "Zombie" name box appears (screenshots 6-door, 9-end), Aria's frame counter kept rising to the end of the run |
| A shot kills a zombie | does not work yet | VERIFIED: each hit takes 1 HP; no zombie reached 0 in the run. Death handling (the follow-up in Aria's own hit pass) is still not done, as in samus-moves |
| Enemy hit on her | works | VERIFIED: HP word 320 -> 313, hurt count 1, pose 17 (getting hurt), knockback in x and y, then back to running |
| Her sprite in this busy room | not seen | Screenshots 2-walk, 6-door, 9-end: I cannot pick her out at her position; the samus-hero finding (Aria's OAM build rewrites the shadow OAM after our draw) is not fixed here |
| Background | unclear | The screenshots show large pink and purple areas and, in 2-walk, a horizontal band (the area-name banner arriving). I could not tell in the time whether the pink areas are Aria's own sky layer or corruption. Not checked |

### Why samus-moves froze and this does not (open)

I ran the same corridor script with CTL+0x41 bit1 set (0x03004810 left out of the swap again, `--old-swap`):
also 7 hits, no freeze, and the word at 0x03004810 still read 0xE5D5100B at the sample points. So **the
0x03004810 fix is not shown to be what removed the freeze**, and in these runs I did not see the old defect write that
word at all (INFERRED: Fusion clears the variable only on some physics paths, or the write lands between my
samples). The freeze in samus-moves came with its own driver (Soma's update kept alive, `--follow`, CTL+0x01 flags
that this unit does not use); in this unit Soma's update never runs. ASSUMED, not checked: the freeze needed Soma's
entity running its update while DamageEnemy used it as the attacker.

## Not done

- (2) Her sprite hidden in busy rooms: not investigated beyond the screenshots.
- (3) Killing an enemy: hits work without a freeze, death does not run.
- (4) Pause: not tried in this unit (samus-hero: the pause menu does not open).
- Not re-checked here: statue save, a crossing with her, Aria's death at HP 0, slopes measurements (the slopes
  bridge is in, but no slope room was toured; samus-slopes' log is not in this unit).

## How to reproduce

```sh
python3 tools/spikes/samus-all/run_all.py                                   # 03-20 / 03-21 tour
python3 tools/spikes/samus-all/run_all.py --hit                             # same with the hit pass on
python3 tools/spikes/samus-all/run_all.py --arrival castle-corridor-00-00 --hit
python3 tools/spikes/samus-all/run_all.py --arrival castle-corridor-00-00 --hit --old-swap --nobuild
```

Each builds (unless `--nobuild`) under `build/samus-all/img-<arrival>/` and runs one tracer session under 60 s.
