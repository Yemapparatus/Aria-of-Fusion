# Samus as the player in the castle (test unit samus-hero)

One-hour push, 2026-11-11. Samus is the one hero in Aria: no Soma beside her. Everything here ran in mGBA 0.10.5 with
its HLE BIOS through the tracer (`tools/sram_trace.py`), never on hardware. Addresses are vanilla (Aria USA `A2CE`,
Fusion USA `AMTE`).

## What was built

| Piece | Where |
|---|---|
| Test unit (built only with `--test-hooks samus-hero`) | `src/kernel/testhooks/samus-hero/` |
| Driver: builds the image, runs one tracer session, samples, screenshots | `tools/spikes/samus-hero/run_hero.py` |
| Results and screenshots (git-ignored) | `build/samus-hero/<arrival>-<script>/` |

The unit is a copy of `samus-proto` (Fusion's own Samus code, narrowed IWRAM swap, clipdata answered from Aria's
collision map) joined with the table mechanism of `samus-dummy` and the drawing of `samus-proto` rung 5:

- **Hero byte.** The player-init literals at `0x080149D0` (update table) and `0x080149D8` (create table) point to
  three-entry tables. Entry 0 of the create table sets the hero byte `0x02013266` to 2, installs Samus's update and runs
  Soma's create only for slot 0's default fields (sprite, hitbox, flags). Every create in this image therefore makes
  Samus; there is no flag to switch it off (test image only).
- **Her update is slot 0's update** (`shero_update`). Each frame, in play (Aria state byte `0x02000064` = 1): if the
  engine moved slot 0 since the unit's last write (door, room load), Samus is put there; Fusion's IWRAM ranges are
  swapped in, Aria's keys fed, `SamusUpdatePhysics` and `SamusUpdateCollisionData` run, the IWRAM is swapped back;
  slot 0's screen position and velocity are written from hers; then, as `samus-dummy` does, the camera is scrolled to
  her (`0x0803FBBC`), entities moved by the scroll (`0x08000F60`), room tiles streamed (`0x0800D288`), Aria's animation
  step run (`0x0803F17C`) and the hurtbox at IWRAM `0x03001A50` published (`0x08042584`). A second swap runs
  `SamusCallUpdateGraphics` and `SamusDraw` against the camera after the scroll. Soma's sprite is hidden
  (slot 0 +0x58 bit 0x20).
- **Coordinates.** Her x is Aria's room x + 64 (4 Fusion blocks), her y is Aria's y + 2. Without the x offset Fusion's
  code kept her 7 px from the left edge of save room 03-21 and she could not reach its left door (measured).
- **Drawing.** Aria's SoftResetCheck (`0x08000950`, as front-probe) copies her tiles to OBJ tile 0x380, her palette to
  OBJ row 6 and her OAM entries into the last OAM entries, only on frames where her update ran.
- **Damage (HP-word proxy).** Her energy is Aria's HP word `0x0201327A`. When it has dropped since her last update, the
  unit calls Fusion's `SamusSetPose(0xFA)` (SPOSE_HURT_REQUEST, mf `src/samus.c`), which gives her Fusion's hurt pose,
  knockback and invincibility timer.
- **Two fixes found on the way** (both VERIFIED by the run that failed before and passed after):
  - The unit's buffers in EWRAM (`0x02035800` her IWRAM copy, `0x0203B000` control block) must be cleared in play,
    not at create: a cold-boot arrival creates the player before the room load.
  - A `static const` zero used as DMA fill source read back as `0xFFFF` words: her state was all `0xFF`, pose 255, and
    `SamusUpdatePhysics` never returned (the game froze at Aria frame 22). The fill source is now a word in the
    control block. Other test units that fill from a `static const` may have the same fault (INFERRED, not checked).

## The ladder: which rungs hold

| Rung | Result | Evidence |
|---|---|---|
| 1. Hero byte selects Samus; Soma's update and drawing never run; her update moves slot 0 | **Holds** | VERIFIED: hero byte 2, slot 0's update pointer is the unit's routine (`p_update` constant), update count = frames in play, slot 0 follows her position frame by frame; screenshots show her and no Soma (`dance-hall-03-20-idle/9-end.png`, `bound-03-23-left-cross/2-in.png`) |
| 2. Ordinary door into the next room and back; camera, room load, position | **Holds** | VERIFIED (`dance-hall-03-20-full`): right door of 03-20 into save room 03-21 (room pointer `0x08514BF8` to `0x08514C70`, sector/room bytes 3/20 to 3/21, she appears at x 8 on the left), across to the statue, then left with jumps over the step and through the left door back into 03-20 (room pointer back, she appears at x 223). Camera: in castle corridor 00-03 the camera x ran 12 to 775 while slot 0 stayed at screen x 120 (`castle-corridor-00-00-door`) |
| 3. Enemy hits: Aria's damage to her energy, Fusion knockback and invincibility, death at zero | **Partly** | VERIFIED: in 00-03 zombie contact lowered HP 320 to 313 to 306 to 299; each drop gave Fusion's hurt pose (pose 17), she was thrown up and back (y 191 to 170), Fusion's invincibility timer read 48. NOT holding: at HP 0 (written by the tracer, then hit) nothing happened, Aria's death did not run (run `castle-corridor-00-00-door-hp1`). INFERRED: Aria's death starts in Soma's update, which never runs. Fusion's invincibility timer does not gate Aria's damage (not checked which of the two limits hits) |
| 4. Pause and unpause; statue save that does not crash | **Fails / partly** | VERIFIED: START does nothing (state byte stays 1, her update keeps running, no menu in `3b-paused-nosave.png`). INFERRED: Aria opens the pause menu from Soma's update. The statue offers "Save the game?" on UP (`3-save-prompt.png`); after A presses the game does not crash (frames and her update keep running, she moves and goes through the door), but every sprite stays invisible from then on (statue glow and Samus, `4-after-save.png`, `5-paused.png`). Whether the save was written was not checked |
| 5. Crossing with her: arrive through a boundary end as Samus, leave through its exit | **Holds** | VERIFIED (`bound-03-23-left-cross`, image `--units all --links crossings/links-world.json --cold-boot-arrival aria:bound-03-23-left`): she arrived in 03-23 as Samus, walked in, walked left through the left exit, and Fusion took over in the elevator room the link table names for that exit (screenshot: the Main Deck elevator to sector 1); Fusion's Samus then moved (x 608 to 920) under RIGHT (`5-after-walk.png`). Her state does not carry over (Fusion's own Samus, energy 99) |

## Known faults and limits

- **Her sprite is lost in busy rooms.** In castle corridor 00-03 her OAM entries read hidden (`x = 0x1E0`) and she is not
  on screen, though her update runs and her OAM count is 8. Aria's OAM builder rewrites the whole shadow OAM after the
  SoftResetCheck draw (INFERRED from the OAM read; in 03-20 and 03-21, with few sprites, she shows). The fix is to
  write her entries after Aria's OAM build, or to let Aria's own sprite code draw slot 0 with her frames. Not done.
- **Fusion's sound is stubbed** (`SoundPlay` 0x0800270C and `SoundStop` 0x08002738 return at once, as in samus-proto).
  In the crossing image Fusion therefore runs silent. A real build must swap Fusion's sound state or route her sounds
  to Aria's player.
- **Cost.** One update costs 61 scanlines when idle and up to 154 (two narrowed swaps, physics, graphics), measured
  with VCOUNT. Fits a frame in these rooms; not measured with many enemies.
- The cold-boot arrival is the only way in; the hero byte is set by every create in this image.
- Slopes: rough, as in samus-proto (not tested here).

## How to rerun

```sh
python3 tools/spikes/samus-hero/run_hero.py --script full --apresses 0          # rungs 1, 2, 4 (03-20 / 03-21)
python3 tools/spikes/samus-hero/run_hero.py --script door --arrival castle-corridor-00-00 --right 600 --left 60   # 3
python3 tools/spikes/samus-hero/run_hero.py --script door --arrival castle-corridor-00-00 --right 420 --left 30 --hp 1
python3 tools/spikes/samus-hero/run_hero.py --script cross --arrival bound-03-23-left --units all \
        --links crossings/links-world.json                                     # rung 5
```

Each is one tracer session under 60 s.

## Next steps

1. Draw her after Aria's OAM build (find the builder's end; or give slot 0 her frames through Aria's sprite code).
2. Find where Soma's update opens the pause menu, starts death at HP 0 and finishes the statue sequence, and call those
   pieces from her update (or set the flags they set).
3. Carry her state across a crossing (energy from Aria's HP word into Fusion's `gEquipment`, and back), with the hero
   records work (port-hero-state.md).
4. Sound: her Fusion sounds through the cross-sound work.
