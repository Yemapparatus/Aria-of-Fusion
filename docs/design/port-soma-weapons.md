# Port: Soma's weapons on the station (test unit soma-weapons)

Date: 2026-11-11. Test unit `src/kernel/testhooks/soma-weapons/` (a copy of `soma-proto`, which is unchanged).
Scripts: `tools/spikes/soma-weapons/` (`run.py`, `blocks.py`, `show.py`). Outputs: `build/soma-weapons/` (git-ignored).
Everything ran in mGBA 0.10.5 (HLE BIOS) through `tools/sram_trace.py`, one session at a time, each under 60 s.
Tags: **VERIFIED** (measured in this session, method given), **INFERRED**, **ASSUMED**. Addresses are vanilla.

## Summary: what works

| # | Asked | Result |
|---|---|---|
| 1 | Three weapon classes with start-up, active and recovery frames, a moving hitbox, chosen by a RAM byte, numbers from Aria's weapon table at run time | **Works, with one limit.** Class and ATK are read from Aria's weapon record in the ROM at run time (VERIFIED: Short Sword read class 0 ATK 8, Broadsword class 1 ATK 20, Spear class 2 ATK 17, matching `aria_weapons.py`). The timing and box shape per class are **not** in the record: they are the emulator-measured figures from `port-soma-combat.md` 2.2, written in the source as per-class constants (measured behaviour, not ROM bytes) |
| 2 | Damage type per class | **Works.** Sword and thrust count as an uncharged beam, heavy as a charged beam, the soul as a missile. Tested on three weakness kinds (below). **Deviation from the task text:** the task asked that the heavy weapon hurt a missile-only sprite. The mapping in `port-soma-combat.md` 3 does not propose that (heavy = charged beam), and I built the mapping: a missile-only sprite is hurt by the soul only |
| 3 | One thrown soul as a real Fusion projectile | **Works.** UP+B spawns Fusion's own normal missile (`ProjectileInit`, type 10). Fusion's code moves it, draws it, explodes it on the wall and the missile handler damages sprites at range (VERIFIED, screenshots and health) |
| 4 | Shot block, missile block, hatch | **Works** on blocks poked into live clipdata: a sword swing breaks a shot block; sword and heavy do nothing to a missile block; the soul breaks it. A sword swing opens the hatch in Sector 1 room 19 |
| 5 | Damage numbers, ATK / 10 with a remainder byte | **Works.** Per-sprite remainder byte. Hits to kill for three sprites below; one kill measured |

## How it is built

- Flag and movement are soma-proto's (byte `0x03006000`). New state `struct WeapState` at IWRAM `0x03006040`
  (`0x03006040-0x0300606F`; ASSUMED free on the same evidence soma-proto used for `0x03006000`: the soma-in-fusion
  canary over `0x03005630-0x03007BFF` stayed intact). `+0` is the **weapon selector** (Aria weapon index 0-58).
- B starts a swing: `swing_start` reads the record at Aria `0x08505D3C + 28 * index` (symbol `sw_aria_weapons`,
  engine `aria`, so the build moves it to the combined image) for class (`+8`) and ATK (`+0xA`). Fist, gun and whip
  borrow the sword profile.
- Per-class profiles (pixels from Soma's feet, forward positive; frames from the press):

| Class | Active frames | Total | Box through the swing (three key frames, interpolated) | Source row (port-soma-combat 2.2) |
|---|---|---|---|---|
| sword | 5-29 | 30 | forward 4..20 then 11..39 then 4..24; 18-36 px up | Short Sword |
| heavy | 3-23 | 34 | from behind the head (-14..8, 34-57 up) to the ground in front (10..35, 5-28 up) | Broadsword |
| thrust | 9-36 | 36 | forward 8..24 then 8..48 then 8..20; 12-26 px up | Spear |

  "Active" starts at the first frame the measured box was the weapon's own; that is a proxy for Aria's first damaging
  frame (port-soma-combat 2.2), not a measured one. Recovery = total minus the last active frame.
- Each active frame: every live sprite whose hitbox meets the box and that this swing has not hit yet is tested.
  Fusion's `ProjectileGetSpriteWeakness` (vanilla `0x08083044`) gives the mask. Sword and thrust need bit 1 (beam),
  heavy needs bit 0 or 1 (charged beam), as `ProjectileNormalBeamHitSprite` and `ProjectileChargedNormalBeamHitSprite`
  test. Properties bit 3 (solid for projectiles) or bit 6 (immune) refuse the hit. A hit calls Fusion's
  `ProjecileDealDamage(slot, n)`, so flash, death and the X parasite are Fusion's own.
- Damage: `n = (ATK + frac[slot]) / 10`, `frac[slot] = remainder` (one byte per sprite slot), as
  `port-soma-hud-menu.md` 3 proposes. ATK stands in for Aria's damage (no STR, no enemy DEF): ASSUMED, as in that study.
  A swing whose result is 0 deals nothing and keeps the remainder.
- Blocks and hatches: each active frame the swing sets `gCurrentClipdataAffectingAction` (`0x03000053`) to
  `CAA_BEAM` and calls Fusion's `ClipdataProcess(y, x)` (`0x08068BC0`) at three points down the box's leading edge,
  then sets it back to `CAA_NONE`. That is what a beam's collision test does, so Fusion's block and hatch rules apply.
- The soul: UP+B (binding ASSUMED; Aria's bullet-soul input) sets `armCannonDirection` to forward and calls
  `ProjectileInit(10, y - 20 px, x +/- 12 px, 0)`. No MP or missile ammunition is spent (not built).

## Tests and results (all VERIFIED in the emulator)

Image: `build_combined.py --test-hooks soma-weapons --cold-boot-arrival fusion:s1-save-room --out-dir
build/soma-weapons/img-s1-save-room`. Arrival `s1-save-room` (Sector 1 room 19). Soma opens the left hatch with a
swing, walks into room 21, where a ground Zebesian (id 115) lives in sprite slot 1. As in soma-proto, the test moves
the sprite next to Soma (`spr 1 -140`: 35 px in front) for each swing and away again after it, and refills energy
and sets 200 invincibility frames (`en`) so contact damage does not end the run.

**Three weakness kinds.** The Zebesian is the real sprite. The other two kinds were made by **poking slot 1's
`spriteId` byte** (`+0x1D`) to Hornoad (18) and to Geron (missile) (65), so Fusion's weakness lookup reads their rows.
The sprite's AI then runs as that id on the Zebesian's state; it did not crash in these runs, but it is a test trick,
not a placed Hornoad or Geron. Masks read back by the unit: Zebesian 57 (charge, missile, PB, screw), Hornoad 122
(beam, missile, PB, screw, freeze), Geron 56 (missile, PB, screw). Run `x-kinds` and `x-zeb`:

| Sprite (weakness) | Short Sword (sword, ATK 8) | Broadsword (heavy, ATK 20) | Spear (thrust, ATK 17) | Soul (missile) |
|---|---|---|---|---|
| Zebesian, ground (charge only among beams) | refused | **2 per swing** (90→88→86) | refused (2 of 2) | **10** (76→66) |
| Hornoad (beam) | 0, then 1, 1 (remainder 8, 6, 4) | 2 (remainder carried: 24 → 2) | not run | not run |
| Geron missile (missile only) | refused | refused | not run | **10** (86→76) |

**Kill (run `x-kill`):** Hornoad id, health set to its spawn value 4, Short Sword: health 4→3→2→1→0 on swings 2 to
5 (the first gives 0 with remainder 8). Fusion's death ran and an X parasite (id 56) took the slot.

**Thrown soul (run `x-soul`):** frame 5 after the throw shows Fusion's missile sprite flying left from Soma's chest
(`build/soma-weapons/x-soul-s1-save-room-12.png`); 8 frames later its explosion is at the left wall by the hatch
(`-13.png`). In `x-kinds` it hit the slot-1 sprite placed 150 px away. (Seen in the screenshots: the body drawn is
Samus's sprite, because this image does not include soma-gfx, and her palette flashes from the test's invincibility
frames.)

**Blocks (`blocks.py`):** the script reads the room's behaviour table pointer (`gTilemapAndClipPointers` +8) at run
time, finds the clip value whose behaviour is shot block (0x10) or missile block (0x16), and writes it into the live
clipdata one block in front of Soma at chest height (room 21, column 11, row 37). Only clipdata is poked, so the block
is invisible on screen; the test reads the clip value back.

| Block | after sword | after heavy | after soul | control (no attack, 150 frames) |
|---|---|---|---|---|
| shot block (clip 82) | **broken** (0) | — | — | stays 82 |
| missile block (clip 84) | stays 84 | stays 84 | **broken** (0) | not run |

**Hatch:** from the room 19 arrival, LEFT 3 frames, B, then LEFT 160 frames: Soma reaches room 21. Without the B
press (control) he stays in room 19 at x 280. So the swing's `CAA_BEAM` opens the hatch through Fusion's own code.

## Hits to kill (ATK / 10 with remainder; spawn health from `build/soma-combat/fusion_damage.json`)

| Sprite (spawn HP) | Knife ATK 5 | Short Sword ATK 8 | Broadsword ATK 20 | Claymore ATK 32 | Soul (missile, 10) |
|---|---|---|---|---|---|
| Hornoad (4) | 8 | **5 (measured)** | 2 | 2 | 1 |
| Zebesian, ground (90) | cannot | cannot | 45 | 29 | 9 |
| Geron missile (30) | cannot | cannot | cannot | cannot | 3 |

Only the Short Sword on Hornoad was run to a kill; the rest is INFERRED arithmetic from the measured rule. 45 heavy
swings for a Zebesian is far too many: K = 10 with raw ATK and no STR makes heavy weapons weak against Fusion's 90-HP
enemies. This needs the lead's tuning (a larger ATK stand-in that includes STR, or a smaller K for heavy hits).

## Not done, not verified

- A placed Hornoad or Geron (the two were spriteId pokes). A placed shot block or missile block from a real room
  (both were clipdata pokes). The block test does not show graphics.
- Left-facing boxes are mirrored (INFERRED from the code); only left-facing swings were tested. Aerial and crouching
  swings, upward thrusts: not built.
- Soma's own sprite and swing animation (soma-gfx is a separate unit); the swing is invisible in these images.
- Soul MP cost, Bomber Armor (power bomb), dive kick (bomb CAA): not built.
- `fusion-*` checks and `make test` were not run (shared folders; the unit is test-only and is built only into images
  that ask for it). The unit built cleanly on the vanilla base; MARS base not tried (patches are vanilla-only, as
  soma-proto's).

## Reproduce

```sh
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-weapons/run.py build s1-save-room
S1="en;spr 1 -140;B 2;none 30;spr 1 -700;none 20"; SOUL="en;spr 1 -600;UP+B 2;none 70"
SOMA_ARRIVAL=s1-save-room SW_PLAN="none 40;LEFT 3;none 10;B 4;none 60;LEFT 120;none 10;LEFT 2;id 1 18;w 3;$S1;$S1;$S1;w 18;$S1;id 1 65;w 3;$S1;w 18;$S1;$SOUL;id 1 115;$SOUL;cen" \
    python3 tools/spikes/soma-weapons/run.py x-kinds
python3 tools/spikes/soma-weapons/show.py build/soma-weapons/x-kinds-s1-save-room.json
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-weapons/blocks.py shot      # also: missile, shotctl
```

`SW_PLAN` steps: `KEYS N` holds keys N frames; `w N` selects weapon N; `id S V` pokes slot S's spriteId; `hp S V`
sets health; `spr S DX` moves slot S to the hero + DX sub-pixels; `en` refills energy and sets invincibility;
`cen` records a sprite census.
