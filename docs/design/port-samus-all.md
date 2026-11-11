# samus-all: Samus as the player in Aria (test unit)

Test unit `src/kernel/testhooks/samus-all/` (TEST ONLY, built only with `--test-hooks samus-all`), scripts
`tools/spikes/samus-all/`, outputs `build/samus-fix/` (this round) and `build/samus-all/` (the first merge). Rewritten
2026-11-11 in the hero-ports build, stage 1 (Samus). Every run below is one mGBA 0.10.5 tracer session (HLE BIOS),
under 60 s, one at a time. Nothing here was run on hardware.

## What the unit does now

Samus is the only player in Aria. Fusion's own Samus code (at its vanilla address in the image; on the MARS bases it
is MARS's code at the same addresses) runs once a frame from slot 0's update with a few KiB of IWRAM swapped around
the call.

- **Who is the player (decision H3).** The hero byte 0x02013266 (Aria's JuliusMode) stays **0**. The player-init
  routine's create-table literal (vanilla 0x080149D8) points to a two-entry copy whose entry 0 asks a selector: Samus
  gets her update and create, Soma gets the original entry 0. The selector is CTL+0xBA here (0 = Samus, so a cleared
  block means Samus; 1 = Soma); the kernel's active-hero byte (decision H1) replaces it. The update-table patch of
  the first merge is gone. Every reader of the hero byte now takes Soma's branch; in particular START opens Aria's
  menu (cvaos `GameModeInGameUpdate` opens it only when JuliusMode is 0).
- **One swap a frame.** Physics, collision, graphics, projectiles and `SamusDraw` all run inside one swap. Her OAM is
  built against the camera as it is before Aria's scroll; the draw moves every entry by the scroll that followed
  (CTL+0x58/+0x5A hold the camera drawn against). The first merge swapped twice.
- **Projectiles only when needed.** `ProjectileUpdate` and both projectile draw passes are skipped while no
  projectile is alive, none is requested (`gSamusData.newProjectile`) and no charge is building. Not covered: the
  charged-missile particle and power bombs (neither is reachable: the unit gives no such equipment).
- **Drawing as Soma would be drawn.** Soma's own OAM entries are no longer hidden. Aria's sprite pass emits them
  (two 64x32 entries, tiles in slot F); at the draw hook her entries take their place in the OAM order and their
  priority, his are dropped, and every other Aria entry keeps its order (attr0-2 move, attr3 stays). Measured: the
  player's priority is 1 in castle corridor 00-00 and in 03-21, 2 in dance hall 03-20, at OAM index 3 to 5. The
  first merge put her in the last entries with Fusion's priority 2, so the wall in corridor 00-00 covered her and
  every enemy of equal priority was drawn over her.
- **Her tiles** go to OBJ tiles 0x380+ (2D mapping: rows 28-31, slots B and F; F is Soma's own slot), copied every
  frame in VBlank from the ROM addresses Fusion's animation gives, by 16-bit DMA as Fusion does it (verifier repair:
  the sources are only halfword aligned, see "Verifier's round"). Slot B is claimed in Aria's slot table when free.
- **Shots kill.** A shot that overlaps an enemy calls that enemy's own "hit by the player" handler (entity +0x80,
  installed with the contact handler +0x7C by cvaos `sub_0804277C`). For a zombie that handler calls Aria's
  `DamageEnemy` (vanilla 0x0806E218) and, at HP 0, the enemy's own death. Damage per hit is still 1 (see below).
- **Fusion's sound.** `SoundPlay` (0x0800270C) and `SoundStop` (0x08002738) are no longer stubbed unconditionally.
  Each jumps to a gate in `hook.s` that returns at once only while her swap is in (the unit writes a magic word to
  CTL+0xBC after swapping in and clears it before swapping out); otherwise the gate re-does the displaced
  instructions and resumes the function, so Fusion running as its own engine keeps its sound. The guards cover the
  whole of both functions with their literal pools; the bytes are the same on vanilla and MARS (checked).
- Kept from the first merge: the collision bridge (`SamusCheckCollisionAtPosition`, `ClipdataProcessForSamus`
  answered from Aria's cells), `gSamusUseYVelocityForX` (0x03004810) in the swap, slot 0 following her, the camera,
  room streaming and the hurtbox published from slot 0, the HP-word proxy for her energy.
- Soma's animation step (`sall_animate`, vanilla 0x0803F17C) is no longer called (CTL+0x41 bit4 brings it back).
- **Aria's invulnerability counter** of the player (slot 0 +0x1E) is counted down by her update as Soma's update does
  it (verifier repair). Without that the 1 the arrival leaves there never ran out and no enemy could touch her.

## What it costs per frame

Measured with VCOUNT around each part (CTL+0x60.. last, CTL+0x98.. maximum), `run_all.py`, scanlines:

| Part | First merge | Now |
|---|---|---|
| Swap in + swap out (once now, twice before) | about 66 | 33-34 |
| Physics | 2-5 | 2-5 |
| Collision bridge | 4-18 (max 32) | 4-18 (max 31) |
| Graphics (`SamusCallUpdateGraphics`) | 3-4 | 3-4 (max 14) |
| Projectiles (update + draw-false) | 20 every frame | 0-1 with none alive, 20-27 with shots alive |
| `SamusDraw` + draw-true | 1-2 | 1-2 |
| Aria part (camera, streaming, hurtbox) | 7-8 | 7-8 (max 24) |
| Hit pass | 0-2 | 0-2 (max 20) |
| **Whole update** | **107-119, max 197** | **54-72 walking, 82-105 with shots alive** |
| Her OAM placement in VBlank (not in the above) | - | 2-8 |

The maximum of the whole update (144-161) is the first frame, which clears her buffers and runs `SamusInit`.
VERIFIED: Aria's frame counter advances one per frame through every tour below (for example 297 -> 862 in 565 tracer
frames in corridor 00-00). Sources: `build/samus-fix/*/result.json`, samples `cost`, `seg`, `seg_max`, `place_cost`.

What is still expensive: the swap (33 scanlines: 5.4 KiB saved, loaded, saved and restored by DMA3 between IWRAM and
EWRAM, about 7.7 cycles a word) and live projectiles (20-27; not split further: `ProjectileCheckHittingSprite`, the
per-projectile process and `ProjectileDraw` are the candidates). The swap window 0x0000-0x0C00 is taken whole; a
narrower list of the Fusion variables her code really uses would cut it, not done.

**Interrupts** are off (IME 0) for the whole swap: about 40-45 scanlines a frame while walking, 65-75 with shots
alive. That is worse than the first prototype's 39-43 lines (which had fewer parts inside the swap) and better than
the first merge (two windows). Not fixed: it needs either Aria's interrupt handler and the data it touches proven to
be outside the swapped ranges, or a smaller window.

## Results of this round

| Item | Result | How known |
|---|---|---|
| (1) Cost | 107-119 -> 54-61 scanlines walking; Aria keeps its frame | VERIFIED: table above; frame counters |
| (2) H3 hero byte 0 | holds | VERIFIED: hero byte read 0 in every sample of `pause_die.py`; slot 0's update is hers |
| (2) Pause | **works**: START opens Aria's menu, B closes it, her update resumes | VERIFIED: `pause_die.py`, state byte 0x02000064 1 -> 6 -> 1, her update count 60 -> 122; `build/samus-fix/vanilla-pause-die/1-pause.png` shows Aria's menu (Soma's status page, as expected with the byte at 0). Same sequence on a plain Soma image gives the same states |
| (2) Death at energy 0 | **does not work** (verifier) | `pause_die.py`: a zombie takes her from HP 1 to 0 and play goes on: state byte stays 1, she walks at HP 0 (`build/samus-fix-verify/vanilla-pause-die/`). Aria's death (slot 0 state 0x10, then game over) is run by Soma's update, which is not in slot 0. Test switch CTL+0xBB bit2 (`pause_die.py --handoff`) hands slot 0 to Soma's update at HP 0: game over, then the kernel's restore puts her back as the player with HP 320 and clean tiles; the death drawn is Soma's (`.../vanilla-pause-die-handoff/3b-dying.png`). Off by default |
| (3) Priority and OAM order | works | VERIFIED: in corridor 00-00 she is in front of the wall (`vanilla-castle-corridor-00-00-tour-hit/9-end.png`); with CTL+0x41 bit5 (old placement) the same spot hides her behind it (`...-s0x41_0x20/9-end.png`). Placement record CTL+0xB4..: priority 1, index 3-5, 2 Soma entries replaced |
| (3) Tile slot | partly | Her tiles use slots B and F (slot table 0x02012FF0: B base 0x380, F base 0x390; F is Soma's, his OAM uses tiles 0x390 / 0x398: measured with `soma_oam.py`). Slot B is claimed only when free and never released. Not done: allocating through Aria's own allocator (`LoadOBJTilesGfx`, vanilla 0x0803B800). Her shot tiles 0x340-0x37F overlap slots A and E and are **not** claimed: an enemy loaded there would be garbled. Not measured over rooms |
| (4) A shot kills | works (with 1 damage a hit) | VERIFIED: `run_all.py --hit --weak` sets the room's enemies to 1 HP after her first hit; her next hit leaves the zombie at HP 0 in state 1, and the screenshot `5c-kill-30.png` shows Aria's black dissolve. With CTL+0x41 bit7 (DamageEnemy alone, as before) the zombie stands at HP 0 (`...-s0x41_0x80/5c-kill-30.png`). Same on mars-demo |
| (4) Scaled damage (H4) | **not done** | Still `GetPlayerDamage` of attack type 0 with Soma's stats: 1 HP a hit on a zombie (18 HP) |
| (5) Statue save | works | VERIFIED: `statue.py` (sector 0 room 14): Aria's rows and the kernel's commit written at frames 731-732, write trace clean (`classify`: 0 violations, kernel 1408 and Aria 5788 stores, all byte stores from known writers); she is drawn after the save and walks and shoots (`vanilla-statue/1-after-save.png`, `2-walk-shoot.png`). The statue's glow is gone after the save; it is gone with Soma too (`plain-statue/1-after-save.png`) |
| (5) Restore after death / soft reset with her | partly (verifier) | Restore after death: only through the CTL+0xBB bit2 hand-over (above). Soft reset (A+B+SELECT then START): she is the player again, but a cold-boot-arrival image goes back to its arrival room, not to the statue; the plain Soma image does the same, so Continue to a statue save cannot be checked in these images |
| (6) Fusion's sound gated, not stubbed | works inside Aria | VERIFIED: tours run with the gate; with CTL+0x41 bit6 (gate left open) Aria's frame counter stops at 455 (InitTrack on her empty sound state). Fusion as its own engine with this unit: **not run** (the unit is only built with `--units aria`); the gate's resume path is checked only by reading and by the whole-function guards |
| (6) Her sounds through Aria's driver | **not done** | She is silent in the castle |
| (7) 1:1 slopes | **not done** | |
| (H5) mars-demo | works | VERIFIED: `--fusion-base mars-demo`: guards pass, corridor tour (walk, door, hits, kill) as on vanilla, cost 57-105 |

Dance hall tour (`run_all.py --hit`): door 03-20 -> 03-21 and back, walk, jump, morph and roll, two beam shots
visible (`vanilla-dance-hall-03-20-tour-hit/4-shoot.png`).

## Verifier's round (2026-11-11)

Independent verifier, outputs `build/samus-fix-verify/`. Every command of the author's list re-run there (mGBA 0.10.5,
HLE BIOS, tracer, one session at a time). Two faults found and repaired, one measured:

- **Her upper body was garbled** in every screenshot of the round (head, shoulders and arm cannon: stray red, green
  and blue pixels). Cause, VERIFIED by reading the sources her animation gave: Fusion's body-top and body-bottom
  graphics are only halfword aligned (0x082B75B6 and 0x082B7636 standing) and the unit copied them with a 32-bit DMA,
  which rounds the source down to a word, so those strips were shifted by 2 bytes. Fusion's own VBlank copy is 16-bit
  (mf src/in_game.c). Repaired: `gfx_part` uses 16-bit DMA. Check: `run_all.py` now writes `tiles_bad_samples` (the
  samples whose strips in VRAM differ from their ROM source): 0 with the repair on vanilla, mars and mars-demo; 16 of
  28 with CTL+0xBB bit0 (the old 32-bit copy, test). Enlarged screenshots compared by eye.
- **No enemy could hurt her.** Slot 0 +0x1E (Aria's player invulnerability counter, u8) stayed at 1 for good: Soma's
  update counts it down (cvaos `sub_0801B0D8`, 0x0801CCC0-0x0801CD00) and hers did not. Measured: 1500 frames among
  the corridor's zombies at HP 1, no hit, on the author's build. Repaired: her update does what Soma's does (down by
  one, clear +0x74..+0x76 and +0x78..+0x7A at 0, hold at 2 while EWRAM 0x0200042C bit0). With it a zombie hits her
  at frame 1359; with CTL+0xBB bit1 (test) and the counter set to 1 none does. The mars and mars-demo tours now show
  enemy hits on her (HP 320 -> 313 and -> 306).
- **She cannot die** (measured, above). Not repaired by default; the CTL+0xBB bit2 hand-over is evidence for the next
  stage, not a design.
- The author's statue claim held. `statue.py` now computes the ownership check itself (`classify`: ok, 0 violations,
  kernel 1344 and Aria 5788 stores) instead of quoting it.
- Still true from the author's list: pause, H3 (hero byte 0), placement and priority (the old-placement switch hides
  her behind the wall), the kill through the enemy's handler (and DamageEnemy alone leaves the zombie at HP 0), the
  sound gate (open: Aria's frame counter stops at 455), mars-demo, and now also the mars base.
- The first frame of the update costs 144-161 lines (her buffers cleared and `SamusInit`, IME off for most of it).
- In dance hall 03-21 she stops at the right wall (x 200) when walking right; not investigated.
- New test switches, CTL+0xBB: bit0 old 32-bit tile copy, bit1 no invulnerability countdown, bit2 death hand-over to
  Soma's update; CTL+0xC0 u32 counts hand-overs.

## Still wrong or missing

- Damage scale both ways (H4): her beam does 1 HP; enemy hits on her come off Aria's HP word unscaled.
- Death at energy 0: she does not die (play goes on at HP 0). Only the CTL+0xBB bit2 test hand-over reaches game over
  and the restore, with Soma's death drawn. Continue to a statue save with her not checked (see above).
- Her sounds; Fusion's own sound with this unit in a two-engine image not run.
- 1:1 slopes (she floats up to 7.5 px; the CTL+0x41 bit0 option exists, untested here).
- IME off for 40-75 scanlines a frame.
- Shot tiles over slots A and E without claiming them; slot B claimed only when free, never released.
- Pages of Aria's menu act on Soma (equip, souls, status). Her energy is Aria's HP word.
- The selector is a unit byte, not the kernel's active-hero byte.
- In corridor 00-00 the first 270 frames show the area banner; entity updates (hers included) pause under it, as for
  Soma.
- EWRAM used by the unit (0x02035800-0x0203DC60: her buffer, Aria's swap save, the control block, zero clip, the
  shot-graphics save) is ASSUMED free, as in the first merge.

## How to reproduce

```sh
python3 tools/spikes/samus-all/run_all.py --hit                                        # dance hall 03-20 / 03-21
python3 tools/spikes/samus-all/run_all.py --hit --arrival castle-corridor-00-00        # corridor, scrolling
python3 tools/spikes/samus-all/run_all.py --hit --weak --arrival castle-corridor-00-00 # a shot kills
python3 tools/spikes/samus-all/run_all.py --hit --arrival castle-corridor-00-00 --set 0x41=0x20  # old placement
python3 tools/spikes/samus-all/run_all.py --hit --arrival castle-corridor-00-00 --fusion-base mars-demo
python3 tools/spikes/samus-all/pause_die.py [--soma] [--handoff]                      # pause; death (and hand-over)
python3 tools/spikes/samus-all/statue.py [--plain]                                     # statue save + classify, after a corridor build
python3 tools/spikes/samus-all/soma_oam.py --arrival dance-hall-03-20                  # Soma's OAM in a plain image
python3 tools/spikes/samus-all/crop.py IN.png OUT.png X0 Y0 X1 Y1 [SCALE]              # enlarge a screenshot
```

`run_all.py`, `pause_die.py` and `statue.py` take `--out build/<folder>` (default `build/samus-fix`). `--set OFF=VAL` writes a CTL byte once in play (the boot and the room load clear the block: a value written on the
first frame is lost, so the first merge's `--old-swap` runs ran without their switch). Test switches in CTL+0x41:
bit0 slope height under her centre, bit1 leave 0x03004810 out of the swap, bit2 copy her tiles only on change, bit3
run the projectile code every frame, bit4 run Soma's animation step, bit5 old OAM placement, bit6 leave the sound
gates open, bit7 DamageEnemy without the enemy's handler.

## What other documents should now say (not edited here)

- `docs/design/architecture.md` (AD-13): the selector-not-hero-byte option is confirmed for Samus: with the byte at 0,
  START opens the menu and the statue save works with her update in slot 0.
- `README.md`: samus-all's fault list is now the "Still wrong or missing" list above.
