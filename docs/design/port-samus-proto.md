# Samus in Aria: first prototype (option d)

Date: 2026-11-11 (one-hour push). Key `samus-proto`. Architecture AD-12 option (d): run Fusion's own Samus code, which
is already in the combined image at its vanilla address, inside the Aria engine. Read with
`feasibility-samus-in-aria.md`, `review-samus-in-aria.md` (the review wins) and architecture 3.3.

Tags: **VERIFIED** = measured here in mGBA 0.10.5 (HLE BIOS) through the tracer (`tools/sram_trace.py`), or read at
the cited source. **INFERRED** = reasoned from verified facts. **ASSUMED** = not checked. Nothing ran on hardware.

## Result: which rungs hold

| Rung | What | Status |
|---|---|---|
| 1 | Per-frame hook in Aria, `SamusInit` once, then her update every frame with Fusion's IWRAM swapped in and out, 600 frames, Aria still running | **Holds.** VERIFIED: 600 frames idle, then about 220 frames of input, no crash; Aria's frame counter advances every frame; Aria stays in play (`0x02000064` = 1) |
| 2 | Input: keys reach her globals; pose and position change | **Holds.** VERIFIED: stand (pose 0), run right and left (pose 3, x velocity ramps to her cap 96), jump (pose 4, y velocity +146, rises about 69 px on a flat floor), landing (pose 6) then standing (0) |
| 3a | Collision stubbed to a flat floor | **Holds.** VERIFIED: she stands at y = floor - 1 sub-pixel and lands back on it after a jump |
| 3b | Collision from Aria's own map | **Holds, roughly.** VERIFIED: in 03-23 she stands on Aria's floor at Soma's feet height, and a jump stops at the room's ceiling; in 00-00 she walks onto the stairs. Slopes are treated as solid blocks (prototype), so on stairs she jitters and falls in steps |
| 4 | Aria's player entity tied to her so the camera follows | **Holds.** VERIFIED in castle corridor 00-00: running left, Aria's camera x goes 272 -> 245 and Soma's entity stays at screen x 120 (Aria's camera centring); during a jump camera y goes 560 -> 494 and back |
| 5 | Anything drawn | **Holds.** VERIFIED by screenshot: her animated sprite (standing, running, jumping) appears at her position in Aria's room, from her own tiles, OAM and palette. Soma is still drawn as well (not hidden yet) |

Screenshots (git-ignored): `build/samus-proto/idle-ariaclip-draw-narrow.png` (standing in 03-23),
`build/samus-proto/end-castle-corridor-00-00-ariaclip-atsoma-follow-draw-narrow.png` (on the stairs of 00-00, camera
scrolled). Results: `build/samus-proto/result-*.json`.

Also VERIFIED: the same prototype on the **MARS** base (`--fusion-base mars`, which changes 408 bytes of Samus code in
0x4D60-0xC6A0) gives the same stand, run, jump and land numbers. Only these basic moves were tried.

## How it works

Test unit `src/kernel/testhooks/samus-proto/` (built only with `--test-hooks samus-proto`; cannot be combined with
front-probe, which uses the same site):

- **Hook:** Aria's `SoftResetCheck` (vanilla 0x08000950, once per frame from AgbMain, the front-probe site). Four
  displaced instructions are re-done; `sproto_aria_step()` runs first.
- **Per frame:** IME = 0; save Aria's IWRAM at Fusion's global addresses to a buffer; load Samus's; set
  `gButtonInput`/`gChangedInput`; call `SamusUpdatePhysics` (0x08004E68) and `SamusUpdateCollisionData` (0x08004FEC),
  as Fusion's in-game loop does (mf `src/in_game.c`); with drawing on, also `SamusCallUpdateGraphics` (0x080050A4) and
  `SamusDraw` (0x0800C594); save her IWRAM; restore Aria's; IME back.
- **Once:** `SamusInit` (0x0800C450), then pose standing, facing right, position from Soma or from the test.
- **Collision:** no Fusion code is patched for it. Her collision code calls the clipdata routine through the IWRAM
  pointer `gClipdataCodePointer` (0x03005318). That pointer is part of her swapped-in RAM, so it points at
  `sproto_clip()` in the test unit. `gBackgroundsData` is set to an empty 64 x 64 block room in EWRAM, so Fusion's
  lookups read zeros and every answer comes from `sproto_clip()`. That routine gives either a flat floor at a block
  row, or Aria's collision byte from Aria's own lookup, cvaos `sub_08001A00(x px, y px)` at vanilla 0x08001A00. It
  is solid when bits 0-1 are set, the rule in `tools/spikes/samus-in-aria/collision_census.py`. Fusion sub-pixels
  are /4 for Aria pixels.
- **Camera (rung 4):** after her update, Soma's entity screen position (entity +0x42/+0x46) = her position / 4 -
  camera. Aria's own camera code then follows the entity.
- **Drawing (rung 5):**
  - Tiles: the unit does what Fusion's `TransferSamusGraphics` would. The six tile blocks named in
    `gSamusGraphicsInfo` (0x0300129C) are DMA'd from ROM to Aria OBJ tiles 0x380 + Fusion's tile number (rows 28-31,
    Aria slots B and F; review C4).
  - Palette: `gSamusPalette` (0x03004D28) goes to OBJ palette row 6, in Aria's palette buffer 0x020121DC and in
    PALRAM.
  - Sprites: her `gOamData` entries (tile + 0x380, palette 6) go to Aria shadow OAM and OAM from entry 96.
  - Both sprite placements are ASSUMED free. Entries 96+ rendered in both rooms tried.
- **Sound:** test-only patches make Fusion's `SoundPlay` (0x0800270C) and `SoundStop` (0x08002738) return at once
  (guarded, `kind: asm`, `bx lr`). Those are the only Fusion code patches. The image never runs Fusion as an engine,
  so the stubs are unconditional.

### RAM swapped, and why

| Fusion IWRAM (offset from 0x03000000) | Holds (mf linker.ld) | Why |
|---|---|---|
| 0x0000-0x00FF | misc globals, `gBackgroundsData` (0x84) | room size and clip pointer for her collision |
| 0x0960-0x0BFF | `gProjectileData`, `gArmCannonY`, pause and loading flags, `gSubGameMode1` (0x0BE0) | read by her pose and projectile code; game mode set to "playing" |
| 0x0DE8-0x14FF | `gOamData`, `gButtonInput`/`gChangedInput`, `gNextOamSlot`, BG positions, `gPoseLock`, `gSamusData` 0x1244, gfx/anim info, `gEquipment` 0x1310, collision data, physics, `gButtonAssignments` 0x1450 | her whole state |
| 0x4D00-0x4DFF | `gSamusPalette` 0x4D28, `gNotPressingUp`, `gTilemapAndClipPointers` 0x4DDC | palette; clip table pointers |
| 0x5300-0x53FF | `gClipdataCodePointer` 0x5318 | redirected to the unit's collision routine |

- **Narrowed and whole window agree.** The narrowed list (`narrow[]`, CTL+0x1E = 1, about 3 KiB) gives the same
  positions, frame for frame, as swapping the whole window 0x0000-0x562F. VERIFIED on the flat-floor run.
- **How the list was chosen.** `tools/spikes/samus-proto/window_census.py` ran her for about 300 frames on a
  zeroed window. It found only 638 non-zero bytes, all inside these ranges (VERIFIED). Zero-valued globals that she
  only reads outside these ranges would now read Aria's bytes. None showed up in the moves tried. That the list is
  complete is INFERRED, not proven.
- **Buffers in EWRAM, all ASSUMED free.** The architecture proposes 0x02030000-0x0203DFFF for Samus in Aria. The
  buffers read zero before each run here (VERIFIED in 03-23 and 00-00). No canary was run over a door, the map or a
  save.

| Buffer | EWRAM |
|---|---|
| Aria's save | 0x02030000 |
| Samus's buffer | 0x02035800 |
| control block | 0x0203B000 |
| empty clip room | 0x0203B100-0x0203D0FF |
| zero table | 0x0203D200 |

- **Interrupts.** IME is 0 during the swap because Aria's IRQ handler (0x03003CD0) and its IWRAM data are inside the
  whole window. With the narrowed list the handler is no longer swapped (INFERRED), but IME stays 0: Aria's IRQ code
  may read the swapped ranges (ASSUMED).

## Frame cost

VERIFIED, as a VCOUNT difference around the whole hook. One scanline is 1232 cycles; a frame is 228 lines.

| Setup | Cost | Lag frames |
|---|---|---|
| Whole window (22 KiB, four DMAs) | 131 lines; 141 with drawing | none in 03-23; about 20 in 280 frames in 00-00 |
| Narrowed list | 26 lines without drawing; 35-37 with drawing | none |

- **Where the narrowed cost goes (INFERRED from DMA timing).** Roughly 17 lines are the four copies between
  IWRAM and EWRAM. About 9 lines are her code. About 10 lines are the tile DMAs from ROM.
- **Next saving.** Keep the swap buffers in IWRAM, or swap fewer bytes: the review says free IWRAM is "none
  reliable".

## What went wrong, and why

1. **Apparent crash after a few frames of running.** It was not a crash. The tracer's RIGHT key also reached Soma.
   He walked through the room's right door, a crossing, and the hand-over reset Aria's RAM (frame counter 0).
   Fixed by feeding Samus keys from the control block (flags bit 4), so the emulator's keys stay up.
2. **Sound.** Her `SoundPlay` calls would run `InitTrack` on Fusion track data, which is all zero in her buffer.
   This was not isolated: the stubs went in during the investigation of item 1. A crash from that path is INFERRED,
   not observed. Stubbed for now. The real answer is a sound-id map to Aria's sound calls.
3. **Stairs and room edges.** Aria's slope cells count as solid blocks, so on stairs she falls in small steps and
   gets pushed out. Outside the room, Aria's lookup clamps to the edge cell. Following her into a door also makes
   Soma's entity take the door. The prototype does not handle doors.
4. **Aria's lookup writes IWRAM 0x03003CBC.** This is cvaos `sub_08001800`, `gUnk_03002CB0.unk_100C`. With the
   whole window the byte lands in her buffer; with the narrowed list it lands in Aria's own RAM, which is its normal
   place. No ill effect seen.

## Not done, not checked

- Soma is still updated and drawn: no hiding, and no traits switch (JuliusMode or similar). Damage, enemies,
  projectiles (her beam spawns into Fusion's projectile array and is not drawn) and doors are not handled.
- Only stand, run, jump and land were tried. Not tried: spin jump, morph, crouch, ledge grab, wall jump, shooting.
  The 16 px-versus-8 px regrid question (review R2) is untouched: Fusion's 16 px block logic runs on top of an 8 px
  map sampled at points.
- No emulator check under `tools/emu_checks/`; this is a spike. Each run is one tracer session of about 15-25 s.

## How to run

```sh
python3 tools/spikes/samus-proto/run_proto.py                    # rung 1-3a: flat floor, 03-23
python3 tools/spikes/samus-proto/run_proto.py --narrow --draw --aria-clip --x 6 --floor 9      # 3b + 5
python3 tools/spikes/samus-proto/run_proto.py --arrival castle-corridor-00-00 --aria-clip --at-soma --draw \
        --follow --right-frames 160 --run-left --narrow                                        # rung 4
python3 tools/spikes/samus-proto/run_proto.py --fusion-base mars --narrow --draw --aria-clip --x 6 --floor 9
python3 tools/spikes/samus-proto/window_census.py                # which of her IWRAM bytes are used
python3 tools/spikes/samus-proto/step_crash.py RIGHT 40          # frame-by-frame look after a key
```

## For the design of record (not edited here)

- **Architecture 3.3.** The option (d) swap buffer can be about 3 KiB per side, not 4 KiB, and the swap is
  per-range. The measured cost is 26-37 lines a frame (11-16 %). The Samus code itself is about 9 lines (INFERRED).
- **AD-12.** Option (d) is shown to run in place, MARS base included, with no copy of Fusion code. The adapter
  surface is small: collision redirects through `gClipdataCodePointer` with no Fusion patch. Only sound needed Fusion
  patches. The 16 px-on-8 px fidelity and the slope mapping are the open work.
