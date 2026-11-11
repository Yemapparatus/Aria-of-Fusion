# soma-all: Soma in Fusion, all prototype pieces in one unit (TEST ONLY)

Unit `src/kernel/testhooks/soma-all/`, spike scripts `tools/spikes/soma-all/` (`run.py` the per-frame driver,
`fix.py` the soma-fix measurements, `aria_hurt.py` an Aria measurement), outputs `build/soma-fix/` (earlier runs:
`build/soma-all/`). Not part of any normal build; built only with `--test-hooks soma-all`.

History: built 2026-11-11 in a one-hour push (soma-moves + soma-weapons + soma-hero + soma-hud merged); repaired the
same day by the soma-fix stage (this rewrite), working down the testers' list. Everything measured here ran in
**mGBA 0.10.5 with its HLE BIOS** (the save-chip tracer `tools/sram_trace.py`). **Nothing has run on hardware.**
Addresses are vanilla Fusion (USA) unless marked **MARS address**. Claims are tagged VERIFIED (how), INFERRED or
ASSUMED.

## 1. What the unit does now, on each base

| | vanilla | mars | mars-demo |
|---|---|---|---|
| Builds, all nine patches applied | yes | yes | yes |
| Tour (walk, jump, slide, back-dash, three weapon classes, soul, walk out through the left exit) | same log | same log | same log |
| Flag clear: Samus drawn and HUD'd as Samus | yes | yes | yes |
| Door fade reaches him | yes | yes | not run |
| Hurt: HP from the hit, Aria's hurt animation, Fusion's flash rhythm in his palette | yes | flash yes | not run |
| Death: drawn as himself, Fusion's death state (game mode 8), the kernel's restore | yes | yes | not run |
| Save pad: landing request, save, walk off | yes | yes | not run |
| HUD: HP and MP labels, no missile highlight, Fusion's labels back when the flag clears | yes | yes | yes |
| Save-chip ownership trace (death, save pad) | clean | clean | not run |

VERIFIED: every "yes" is a tracer run under `build/soma-fix/` (file names in section 4) and, where it is about
pictures, screenshots I looked at. The tour logs of the three bases agree in every logged field (rooms 3 then 6, end
x 344, souls 1, MP 115, HP 320, classes 0 1 2, the same animation set). `make guards` passes for every patch of the
unit on all three bases; `make test-unit` passes (164 tests). `make test` was **not** run (rules of this stage: no
runs into the default folders).

## 2. What changed, item by item (the stage's list, in order)

### 2.1 MARS (item 1): done

- **Tester finding (a) was half right.** The five words of Samus's function-pointer table are **the same** under
  MARS (VERIFIED: read in the mars and mars-demo ROMs written by `tools/fusion_base.py write`; MARS does not touch the
  table at 0x0828FD00). They were dropped on MARS only because their patches said `"bases": ["vanilla"]`. That line
  is gone; the one guard now covers every base. HudDraw (0x08072768) **does** differ: MARS replaces its first call
  (0x0807276A) with its own energy routine (`hud-edits.s`, **MARS address 0x08083E82**) for four-digit energy.
  The patch now has a MARS guard (`"guards": {"mars": ...}`, a hash), and `sa_HudDrawEnergy` is a per-base symbol
  (`base=vanilla` 0x08071C4C, `base=mars` 0x08083E82), so with the flag clear the HUD is MARS's own.
- Every routine the unit calls or replaces was compared byte for byte over its whole extent (`ref/mars-fusion-asm`
  `mf_u.sym` extents; VERIFIED): DrawSamus, UpdateSamusAndSaxGfx (TransferSamusGraphics), SamusUpdateVelocityPosition,
  SamusCheckCollisions, SamusUpdateDrawDistance..., ClipdataProcessForSamus, DrawHudMissiles, DrawHudPowerBombs,
  UpdateHudGfx are unchanged. Changed but still the right call: SamusUpdate (MARS's beam stacking at 0x08006412 and
  its single-walljump end at 0x0800657C), CheckProjectileHitHatch (MARS's security bit mask, 0x0806CB5E-0x0806CBC7),
  DrawHudOam (two sites), SamusUpdateGraphics (one byte, split suits at 0x0800BDB6).
- IWRAM: MARS calls 0x03005630-0x030079FF its free pool but allocates about 0x170 bytes from its start
  (`inc/structs.inc`). The unit's 0x03006000-0x0300611F is outside that: INFERRED free on MARS; the runs read
  0x03006000-0x0300603F as zero before the flag is set on all three bases (0x03006070-0x0300607F is the unit's own
  drawing state, written even with the flag clear).
- On MARS the Sector 1 save room's next room (21) has its left hatch open, so `hatchback` walks on into room 51;
  vanilla stops at the closed hatch. INFERRED: MARS's door changes, not the unit.

### 2.2 Elevator fall and dropped request poses (item 2): done, one part not reproduced

- **Fall (finding b): not reproduced in this unit, guarded anyway.** I set the flag during elevator arrivals
  `md-s1-elev-md` (riding up) at 1, 60, 200 and 260 frames after the room starts, and `md-s1-elev-s1` (riding down,
  Samus above the room at y 0xFFFF) at 1 and 100: in every run `soma_update` hands the ride to Samus's code (ride 2)
  and he arrives on the platform. The tester's log (`build/test-soma-proto/misc-elevator-*.json`) is from soma-proto,
  which had no take-over guard. The cause the tester named is real, though: Fusion's ClipdataProcessForSamus reads
  every row below the room as air. `solid()` now treats rows below the room's bottom edge (gBackgroundsData
  clipdataHeight, 0x030000A2) as solid and rows above the top as air (Fusion's own reading), and a position above the
  room is seeded as negative. VERIFIED by `fix.py fall` (Soma written 2 blocks below room 28's bottom): held inside the
  room; the same run on the mutant `SA_MUTATE=3` (old rule) falls to y 4238 in 120 frames with no limit.
  In the fixed run he then rises to y 639 within 20 frames. Corrected by the verifier (soma-fix-verify): this is not
  the platform sprite. Every row below the edge is solid now, so the landing step in `soma_update` ("rise to the
  surface", up to 64 sub-pixels a frame) lifts him 16 px a frame through solid rows until it finds air, which in room
  28 is the shaft floor at y 639 (measured: 1567 -> 639 at about 62 sub-pixels a frame, VERIFIED on mars). It only
  matters for a body placed inside solid ground, as the test does.
- **Request poses (finding c).** `soma_set_pose` now handles: landing request 0xFD (land at once, standing pose, so
  a save pad sees him standing; VERIFIED in `savepad` on vanilla and mars: request 253 seen, then pad pose 0x20,
  saving 0x35, back to Soma); mid-air request 0xFE (leave the sprite; not provoked in a run); freeze request 0xFB
  (HP taken as for a hit, 80 frames frozen: no input, gravity only, Fusion's frozen poses 0x30/0x31 written for
  readers, an ice tint). The freeze **request** path was not exercised (no freezing enemy in reach); `fix.py freeze`
  pokes his frozen counter instead and shows pose 0x30, no movement with LEFT held for 79 frames, the tint, then
  walking. 0xF7, 0xF8 (the suit-recovery scene) and 0xFC are recorded (`SomaState +0x3A/+0x3B`) and dropped.
  Loading-save 0x3D and dying 0x3E now hand the body to Samus's code like the other scripted poses.

### 2.3 Death (item 3): done

The killing hit no longer clears his flag. `soma_set_pose` sets Fusion's energy to 0, marks him dying, hands the
body to Samus's code and asks Fusion's hurt request, so Fusion's own sequence runs: dying pose 0x3E, the move to the
screen centre, the sounds, and the counter in SamusUpdateGraphics that sets game mode 8. He stays drawn as himself:
standing, alone at slot 0 with priority 0 (Fusion's own rule in SamusDraw for the dying pose), on the black screen,
his palette fading to white with Fusion's counter. VERIFIED `fix.py death` on vanilla and mars: pose 62 from the hit,
game mode 8 at frame 228, the kernel's restore puts the game back in room 19 with energy 99 at frame 240-260; the
save-chip trace is clean (0 violations; kernel and Fusion stores only). Screenshots `fix-death-*-060.png` (him
alone on black), `-200.png` (white, him faded), `-260.png` (room 19, Samus). The restore clears the unit's IWRAM,
so the hero after a death is Samus again: making him come back as Soma is the kernel's hero record (H1), not this
unit. Wrong: a small stray piece shows at his feet in the standing frame (it is in Aria's page for that frame as the
unit draws it: two fixed 64x32 parts; soma-hero's renderer, not new).

### 2.4 Hurt and borrowed animations (item 4): hurt done, the rest only surveyed

- **Hurt: Aria animation 14.** VERIFIED in Aria (`aria_hurt.py`, castle corridor 00-00, walking into enemies): his
  HP drops by 7 and the player entity's animation becomes list index 14 the next frame, for 27 frames, four times.
  The unit plays 14 while knocked back and lets it run to its end. VERIFIED in Fusion (`run.py hit`): animation 14
  from the hit for 26 frames, HP 320 to 226. Also VERIFIED there: Aria's starting HP is 320 (the unit's assumed
  figure).
- **Slide, back-dash, death collapse: not measured.** In Aria neither L nor R started a back-dash from the corridor
  start in my runs, and no slide ability is owned there. A survey (`fix.py survey`, sheets
  `build/soma-fix/fix-survey-md-docking-hall-sheet-000.png` and `-032.png`: animations 0-63 drawn by the unit) shows,
  **by eye only**: 6 a low lunge (slide?), 11 leaning back with the coat flying (back-dash?), 31 lying on the ground
  (death collapse?). Not applied: the stand-ins stay (slide draws crouch, back-dash walk-stop, heavy and thrust the
  sword swing).

### 2.5 Palette (item 5): done

His palette is no longer written every VBlank. A sixth table word (SamusUpdateGraphics, +0x10) runs Fusion's own
routine and then, with the flag set, puts his colours (row 0) and the sword's (row 1) into Fusion's own Samus palette
buffer (0x03004D28, length 64), with Fusion's effects re-stated for him: the invincibility flash on frames where
`(gFrameCounter8Bit & 3) <= 1` (mf's rule), the frozen tint, the dying fade. TransferSamusGraphics then copies that
buffer only when Fusion asks (in-game VBlank), and the room-load copy uses the same buffer. So Fusion's door fade
fades him with the room. VERIFIED `fix.py fade` (vanilla and mars): OBJ row 0 brightness 832 -> 428 -> 0 in step with
the background (752 -> 388 -> 0) and back after the fade-in; the mutant `SA_MUTATE=1` (old behaviour) stays at 832
while the background is 0. `fix.py flash`: row 0 alternates 832 / 1167 two frames each while invincible. The blink is
gone. The effect colours are mine (ASSUMED look). Not handled: Fusion's save-pad palette pulse (his colours replace
it while saving).

### 2.6 Tile copy and OAM (item 6): done

- His 2 KiB frame is copied only when the frame changes, or when the first word of any of its 8 rows no longer
  matches (a room load rewrites OBJ VRAM). VERIFIED `fix.py copies`: 47 copies in 272 frames with 46 frame changes
  (vanilla and mars); the mutant `SA_MUTATE=2` copies 272 times.
- **Found on the way: the sword sheet overlapped the HUD.** soma-hero put the sheet's rows 2-3 at OBJ tiles 0x58 and
  0x78, which are the missile counter's icon and digits; the HUD and the blade overwrote each other (with the copy
  now on change only, the MP digits vanished). Rows 2-3 now live at 0x10 and 0x30 (Samus's leg tiles, unused while
  he is the hero; INFERRED free, nothing else seen there). VERIFIED by the HUD screenshots after the move.
- OAM: Fusion's rules re-stated from SamusDraw: dying draws at slot 0, priority 0; the slot is clamped to 106; nothing
  is written past entry 127.
- **Flag clear now means Samus.** Before, SamusDraw and TransferSamusGraphics were replaced whole, so Samus with the
  flag clear was drawn with Soma's tiles. `orig.s` re-does the 8 displaced bytes of each (mnemonics from the vanilla
  disassembly; the same bytes on MARS) and continues in Fusion's routine. VERIFIED: `run.py samus` screenshots on
  vanilla and mars show Samus.

### 2.7 HUD (item 7): done

"HP" replaces ENERGY (tiles 0x50-0x52) and "MP" replaces the missile icon (0x58-0x59), drawn after HudUpdateGfx every
frame in the label's own two colours (read from Fusion's tile at run time; the 5x7 glyphs are drawn for this project).
Fusion's five tiles are kept in IWRAM 0x03006080-0x0300611F and put back when the flag clears; `soma_update` now
clears the HUD mailbox flag when the flag is clear. VERIFIED `fix.py hud` on all three bases: labels replaced; the
tiles do not change when Fusion's weapon highlight byte (gSamusData +8) is set to missiles; after the flag clears,
the ENERGY tiles equal Samus's from before (compared with the mutant `SA_MUTATE=4`, which draws no labels and shows
the highlight on the MP icon, finding g). Corrected by the verifier: the missile icon (0x58-0x59) after the flag clears
is **not** byte-equal to Samus's from before in this check (2 pixels differ, on vanilla, mars and mars-demo). The check
pokes the highlight byte to missiles while Soma is the hero; without that poke the five tiles come back exactly
(VERIFIED, mars). INFERRED cause: Fusion's HudUpdateGfx redraws the icon when the highlight goes back to 0. No run
showed what Fusion itself draws in that sequence (with Samus the poke does not stick: her own update rewrites the byte).
Screenshots `fix-hud-*-highlight.png`, `-back.png`.

## 3. Still wrong or not done

- Slide, back-dash, heavy and thrust swings and the death collapse borrow animations (2.4).
- A stray piece at his feet in the standing frame (2.3).
- The freeze request and the mid-air request were not provoked by a real sprite (2.2).
- The elevator fall was not reproduced (2.2); the floor rule is untested against a room whose bottom edge is meant
  to be fallen through (none known in Fusion; ASSUMED none).
- Damage is Fusion's figure taken from his HP, unscaled (H4 not applied); HP and MP never refill except after a
  death (a stand-in for the hero record); MP has no regeneration; a soul costs 5 MP (ASSUMED).
- `melee` (moves the Zebesian onto him and swings) records 0 hits in this session; the weapon code was not touched by
  this stage and I did not find out why.
- No save-pad palette pulse for him; Fusion's sounds for his actions are Samus's.
- Not run by the author: mars-demo for fade, hurt, death and save pad; `make test`. The verifier ran fade, death,
  save pad, copies, HUD and stalebox on mars-demo (all pass; section 6), not hurt.

## 4. How to reproduce

```sh
python3 tools/spikes/soma-all/run.py build                         # SOMA_BASE=vanilla|mars|mars-demo, SOMA_ARRIVAL=...
python3 tools/spikes/soma-all/run.py tour                          # build/soma-fix/tour-<base>-<arrival>*.{json,png}
python3 tools/spikes/soma-all/run.py samus                         # flag never set: Samus drawn as Samus
python3 tools/spikes/soma-all/fix.py fade | copies | hud | stalebox | freeze | survey   # "pass" and exit status 1 on a fail
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/run.py build s1-save-room
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/fix.py death | flash | savepad   # each with a save-chip verdict
SOMA_ARRIVAL=s1-save-room python3 tools/spikes/soma-all/run.py hit                         # hurt animation 14
SOMA_ARRIVAL=md-s1-elev-md python3 tools/spikes/soma-all/fix.py fall
SA_MUTATE=N python3 tools/spikes/soma-all/run.py build             # the mutants: 1 palette, 2 copies, 3 fall, 4 labels
python3 tools/build_combined.py --out-dir build/soma-fix/img-aria-corridor --cold-boot-arrival aria:castle-corridor-00-00
python3 tools/spikes/soma-all/aria_hurt.py build/soma-fix/img-aria-corridor/combined.gba build/soma-fix/aria-hurt
```

## 5. RAM the unit uses

IWRAM `0x03006000-0x0300603F` Soma's state (soma-fix added +0x38 frozen, +0x39 dying, +0x3A/+0x3B dropped requests,
+0x3C a test-only animation override, +0x3D hud.c's "Fusion's labels are saved" marker), `0x03006040-0x0300606A` weapon state, `0x03006070-0x0300607F` drawing state
(+0x0C copied frame, +0x0D sheet loaded, +0x0E copies), `0x03006080-0x0300611F` Fusion's saved label tiles,
`0x03007FE0-0x03007FE6` HUD mailbox (byte 6 the label colours). The mailbox lies in the BIOS's reserved scratch
above the SVC stack (src/kernel/handover.s zeroes 0x03007FE0-0x03007FEF at every handover) and outside Fusion's own
IWRAM clear, so it survives a Fusion-level soft reset; hud.c therefore draws Soma's HUD only while the switch at
0x03006000 is also set, and restores labels only on the +0x3D marker (section 6). ASSUMED free in vanilla on the soma-in-fusion
canary; INFERRED free on MARS (2.1). The kernel's hero record (H1) should replace the HP and MP kept here.

## 6. Independent verification (soma-fix-verify, 2026-11-11)

An adversarial verifier rebuilt the unit on vanilla, mars and mars-demo into `build/soma-fix-verify/` and re-ran the
author's commands. Everything ran in mGBA 0.10.5 with its HLE BIOS; nothing on hardware.

**Confirmed (VERIFIED by re-running and looking at the screenshots).** All nine patches apply on every base (`make
guards`); 164 unit tests pass. Built image read back: the six table words point at Thumb entries in the unit; the three
longjumps are `ldr r3, [pc, #0]; bx r3` with a word-aligned literal; orig.s's resume literals carry the Thumb bit
(0x0800C59D, 0x0800DF9D) and re-do the displaced instructions as the MARS base has them (disassembled from the MARS
base ROM at build time: SamusDraw and TransferSamusGraphics are the same there; HudDraw's first call is MARS's energy
routine, which the unit calls through `sa_HudDrawEnergy` = MARS address 0x08083E83 with the Thumb bit). Calls into
Fusion are long calls (literal + `bx`). Stack: the VBlank-time `sa_hero_transfer` uses 32 bytes; the main-loop HUD
path about 420 bytes (put_glyph's 292-byte frame) on the user stack. Tour on mars (rooms 3 then 6, souls 1, MP 115,
HP 320, classes 0/1/2, all four move states); hit on mars (animation 14 for 26 frames, HP 320 -> 226); Aria's own
hurt log (animation 14, 7 HP a hit); fade, copies, fall, death and save pad with their mutants where they exist (the
mutants 1, 2, 3, 4 each fail); death and save pad on vanilla, mars and mars-demo with 0 save-chip violations. Also
tried and fine: Soma taken over mid-air with keys held; swinging and throwing souls (4) through the Docking Hall door
on mars-demo; pause and unpause as Soma on mars (MARS's map opens; he is redrawn after); flag set then cleared (OBJ
palette and gSamusPalette byte-equal to Samus's before, she is drawn as Samus); a ride started by Soma on mars
(rooms 28 -> 41, control back).

**Found and repaired.** A Fusion-level soft reset (A+B+START+SELECT in these cold-boot test images, which have no
kernel front end) clears Fusion's IWRAM, so the switch and the saved label tiles read 0, but the mailbox at
0x03007FE0 survives (measured after the reset: `01 01 40 01 78 00 2E`). On the next HUD frame hud.c "restored" the
zeroed tiles over Fusion's ENERGY label and missile icon: all five tiles blank (VERIFIED with the new check
`fix.py stalebox` on the unrepaired mars-demo image: fail). Repair: Soma's HUD needs both the mailbox flag and the
switch; whether labels are saved is a marker at SomaState +0x3D, inside the range Fusion clears. After the repair
`stalebox` passes on vanilla, mars and mars-demo and `hud` still passes on all three (its mutant still fails).

**Checks made into assertions.** `fix.py` fade, copies, hud, death, fall, savepad and stalebox now end with a
`pass` verdict (and exit 1 on a fail), each also requiring a clean save-chip trace. The rules compare with what
Fusion does, not with our own record: fade (OBJ row 0 black on every frame the background is black), copies (no more
copies than frame changes + 2), hud (ENERGY tiles byte-equal to Samus's own before), death (game mode 8, then game
mode 1 with the switch clear), fall (inside the room after 120 frames), save pad (saving pose 0x35 after the landing
request). flash, freeze and survey stay measurements.

**Still wrong (found, not repaired).** The missile icon note in 2.7. `run.py`'s "state untouched before the flag"
list now always shows 0x0300607C: `sa_hero_transfer` writes its copied-frame byte every VBlank while Samus is the
hero (inside the unit's range; harmless, but the flag-clear path is not write-free). Damage is capped by Fusion's
energy: the unit measures a hit as the drop in Samus's energy, which Fusion clamps at 0, so a hit stronger than her
current energy (99 at the start) costs Soma only that much (INFERRED from soma_set_pose; not provoked). The stray
piece at his feet is part of his standing frame's second 64 x 32 part (OAM entry 1 covers it; the VRAM tiles equal
Aria's page byte for byte), as large as about 24 x 16 px, not small. Hazard damage (heat, acid) was not tried.

**The melee "0 hits" explained (VERIFIED, vanilla and mars).** In the Docking Hall arrival there is no live sprite
(census empty), so `melee` swings at nothing. In `s1-save-room` the swing does reach sprite slot 1 (id 115, hit mask
bit 1 set) and is refused by the weakness rule: its weakness mask is 0xB9, without the beam bit (2) a sword swing
needs, so `blocked` counts up and no damage is dealt. The weapon code behaves as designed; the script needs a
beam-weak enemy to show a hit.
