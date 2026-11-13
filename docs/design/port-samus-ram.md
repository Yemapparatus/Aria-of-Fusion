# Samus in Aria: the RAM map (spike SP-05, static and measured part)

Status: research, 2026-11-11, one-hour push. Answers review-samus-in-aria.md A1 / recommendation 2 ("map Aria's
IWRAM use against Fusion's Samus globals, and measure overlay swap cost and IRQ safety") for the RAM half. Nothing
here is built into any image. Everything ran in mGBA 0.10.5 with its HLE BIOS; nothing ran on hardware.

## 1. Method

- **Tracer.** `tools/spikes/samus-ram/mkdriver.py` splices `ram_map.inc` into a copy of `tools/sram_trace.c` and builds
  `build/samus-ram/bin/ram_trace`. It wraps the CPU memory table (load/store 8/16/32, LDM, STM, so DMA too) and keeps
  one flag word per byte of EWRAM and IWRAM: read/written, and by whom. VERIFIED (built and run).
- **Attribution.** An access counts as "Samus" when it is not DMA, not inside an interrupt (CPU in IRQ mode, or the
  banked IRQ stack pointer below 0x03007FA0: both games' handlers switch to system mode after the BIOS has pushed
  onto that stack), and the PC, LR or any word on the live system stack (SP up to 0x03007E60, Fusion's stack top
  from ref/mf asm/crt0.s) lies in samus.c (0x08004D60-0x0800C9E0), projectile.c (0x0808116C-0x08084D74) or hud.c
  (0x080719F8-0x08072788). Ranges are the first and last `@brief` address in each ref/mf file and the next file in
  ref/mf linker.ld. So callees (clipdata, sound, particles, sprite utilities, power bomb effects, BIOS calls) are
  counted. Interrupt and DMA accesses are recorded separately. Instruction fetches do not pass the memory table:
  code running from RAM is marked by the PC of its RAM accesses (flag bit 26) and merged into spans.
- **Names.** Fusion IWRAM/EWRAM symbols from ref/mf linker.ld and the `EWRAM_BASE + x` defines in ref/mf include/
  (`tools/spikes/samus-ram/analyse.py`). Sizes are "up to the next symbol".
- **Sessions** (`run.py`, all under 11 s of wall time):
  1. `fusion`: the demo image (build/demo/aria-of-fusion-demo.gba; Fusion unmodified at 0x08000000, so PCs are
     vanilla). New on FILE 1, Samus in the tube room; RAM pokes give missiles, bombs, power bombs, morph ball, high
     jump and all beam bits (gEquipment 0x03001310). Then standing, running, jumping, beam, charge beam, missile,
     upward shot, morph, bomb, power bomb, unmorph, running left, low energy (energy poked to 20 for 60 frames), and
     the tube room's left exit (Fusion's door transition up to the hand-over). Screenshots build/samus-ram/fusion-a/b
     show the HUD going from 50/10 to 49/9: the missile and the power bomb fired. **Not covered: taking damage**
     (no enemy in that room), water, Speed Booster, Screw Attack, Shinespark, wall jump, ladders, SA-X, saving.
  2. `aria-vanilla`: the lead's vanilla Aria ROM, no kernel. New game to control (frame 4119), then mapped from
     control on for 2,779 frames: walking, jumping, attacks, a bullet soul, back dash, the pause menu and SOULSET, the
     map, walking right into the first enemies (HP 320 -> 306, so damage was taken), and the aria-route teleport
     through 10 areas (all 10 entered). Power-on to control is kept apart (`aria-vanilla-boot.map`): Aria's start-up
     DMA-clears all of EWRAM and IWRAM, so a whole-session map says nothing about free RAM.
  3. `aria`: the demo image after the tube crossing into 03-23 and through its west door, with menus. Kept for
     comparison; the kernel's hand-over copies show as DMA everywhere, so section 4 uses session 2.
- Verifier scripts (section 9): `tools/spikes/samus-ram/verify.py` and `verify_proto.py narrow|whole`, outputs in
  build/verify-samus-ram/ (verify_proto.py needs build/samus-proto/img-dance-hall-03-23/combined.gba copied there
  as proto.gba).
- Reproduce: `python3 tools/spikes/samus-ram/mkdriver.py`, then `run.py fusion`, `run.py aria-vanilla`, `run.py aria`,
  `analyse.py` (all groups) and `analyse.py --overlay`, from the repository root. Outputs in build/samus-ram/: the
  maps fusion.map (play and door), fusion-play.map (play only), aria-vanilla.map, aria-vanilla-boot.map, aria.map,
  report.json, overlay.json, screenshots.

## 2. What Samus's code touches (VERIFIED, session 1)

2,343 data bytes (1,709 IWRAM, 634 EWRAM) plus 252 bytes of stack (0x03007D54-0x03007E4F, i.e. at most 268 bytes
below Fusion's stack top including the main loop's own frames). Grouped:

**A. Samus-private state (must travel with Samus): 1,604 bytes in 9 spans**

| Span (half-open) | Bytes | Fusion symbols | Samus touched | Aria (session 2) |
|---|---|---|---|---|
| 0x03000110-0x03000124 | 20 | gCurrentPowerBomb | 19 | all written |
| 0x030007A7-0x030007C0 | 25 | gSaXVision (projectile code writes it) | 24 | all written |
| 0x030007F8-0x030008B8 | 192 | gParticleEffects | 176 | all written |
| 0x030008C4-0x03000954 | 144 | HUD: highlight flags, gEnergyDigits, gMaxEnergyDigits, gMissileDigits, gPowerBombDigits, gAmmoDigitsGfx | 81 | all written |
| 0x03000960-0x03000B84 | 548 | gProjectileData (512), gCurrentProjectile, gArmCannonY/X | 176 | all written |
| 0x03001243-0x03001458 | 533 | gPoseLock, gSamusData, gSamusDataCopy, gSamusGraphicsInfo, gSamusAnimationInfo, gSamusEcho, gSamusEnvironmentalEffects, gEquipment, gSamusCollisionData, gSamusPhysics, previous position/field, gPreventMovementTimer, gDisableDrawingSamusAndScrollingFlag, gPrevious64Positions (256), counters, gUnk_300144e/f (the hard-coded byte of review R3), gButtonAssignments | 479 | all written |
| 0x03001458-0x0300147C | 36 | gSaXData | 2 | all written |
| 0x03004810-0x03004812 | 2 | gSamusUseYVelocityForX | 1 | 1 read, never written |
| 0x03004D28-0x03004D90 | 104 | gSamusPalette (96), gSamusPaletteLength, gUnk_3004d8c | 67 | 34 read, never written |

**B. Engine inputs Samus reads (Fusion-format values must be put there for the update): about 60 bytes.**
gMainGameMode 0x03000BDE, gSubGameMode1 0x03000BE0, gFrameCounter8Bit 0x03000BE5, gButtonInput 0x030011E8,
gChangedInput 0x030011EC, gBg1XPosition/gBg1YPosition 0x03001228 (the camera), gEffectYPosition 0x03000044 (liquid
level), gSamusOnTopOfBackgrounds 0x0300001A, gCurrentRoomEntry 0x030000A5, gIoRegisters (4 of 20 bytes),
gAnimatedPaletteAndTileset 0x03004FC8, gCurrentSprite (12 bytes, read by samus.c).

**C. Callee subsystems that act on Fusion's world (divert, do not swap).** Measured through the callees listed by a
BL scan of the three files (ROM read at run time):
- Collision: ClipdataProcessForSamus (27 call sites), ClipdataCheckCurrentAffectingAtPosition (21),
  ClipdataGetGroundEffect (4), ClipdataProcess (2, projectile), BlockApplySpeedBoosterScrewAttackDamage (8). RAM:
  gDecompClipdataMap (EWRAM 0x02026000, 152 bytes read), gBackgroundsData, gTilemapAndClipPointers 0x03004DDC,
  gClipdataCodePointer 0x03005318, gCurrentAffectingClipdata 0x030000C0, gCurrentClipdataAffectingAction
  0x03000053, gHatchData 0x03004DEC (9 bytes written), and **Fusion code in IWRAM** at 0x03001484-0x03001499 (inside
  gNonGameplayRam, reached through gClipdataCodePointer). In Aria that IWRAM code is not there: a call through the
  pointer would run Aria bytes. VERIFIED (exec marks).
- Enemies: gSpriteData 0x03000140 (73 bytes, written too; projectile.c walks the table itself, PC 0x080828F6, so a
  call hook alone does not divert it), SpriteUtilCheckObjectsTouching (4), SpriteUtilTakeDamageFromSprite,
  SpriteUtilCheckSamusDamagingPose, SpriteUtilCheckSamusPseudoScrew, SpriteDebrisInit (20).
- Drawing: gOamData 0x03000DE8 (222 bytes written, slots 0x03000DE8-0x03000F0E) and gNextOamSlot 0x030011EE. Aria's
  shadow OAM is reported at 0x03000C58 (review R3), so these writes land inside Aria's OAM buffer.
- Screen effects (power bomb, screen shake): gWrittenToDispcnt, WININ/WINOUT, BLDCNT shadows, gBackdropColor,
  gWrittenToWin1H/V, gHazeInfo, gHazeProcessCodePointer (written), gCurrentHazeValue, gScreenShakeX(Offset),
  gColorFading, and EWRAM palettes gBackgroundPalette1 (480 bytes written) and 2. ScreenShakeStartVertical/Horizontal.
- Particles: ParticleSet-like call at 0x080730E4 (58 sites from projectile.c) writes gParticleEffects (kept in A).
- Sound: section 6.

**D. Interrupt-time reads of Samus state in Fusion (VERIFIED, session 1, IRQ context).** Fusion's VBlank reads
gSamusGraphicsInfo (36 bytes: TransferSamusGraphics, ref/mf src/in_game.c), gSamusPaletteLength, gDisableDrawing
SamusAndScrollingFlag and one byte of gSaXData. Everything else Fusion's IRQ touches is its own display shadows and
gMusicInfo. In Aria, Fusion's VBlank does not run: the Samus tile and palette DMA must be done by an Aria-side VBlank
hook that reads gSamusGraphicsInfo **from the stash** (the IWRAM copy belongs to Aria by then). INFERRED.

## 3. What Aria has at those addresses (VERIFIED, session 2)

Aria uses the whole of IWRAM. Every byte of the seven big private spans (1,498 bytes) is written by Aria in play,
both by the CPU and by main-loop DMA. Only 0x03004810-0x03004812 and 0x03004D28-0x03004D90 are never written by
Aria in play (read only, 35 bytes). So nothing can live at Fusion's addresses while Aria runs: an **overlay
exchange** is needed. The engine-input bytes (B) are all Aria data too.

## 4. The overlay

**What interrupts touch during the swap (VERIFIED, session 2).**
- Aria's interrupt handlers (CPU) touch **none** of the 1,604 private bytes. They read and write 4,110 bytes in 116
  runs, mostly 0x03002260-0x030027A4 and 0x030052FC-0x03005640 (sound channels and tracks, INFERRED from the shape),
  plus 0x030020E0, 0x03002C04, 0x03003DC4 and 0x02007864.
- Aria DMA that runs inside an interrupt writes **no** RAM; it only reads 0x020158DA-0x020173F8 (display buffers)
  and 0x03005840-0x03005DE0 in 32-byte steps (sound buffer). None of it is in the private spans.
- Main-loop DMA does write all private spans, but that is Aria's own code, which does not run during a Samus update.
- Consequence: the exchange can run with interrupts enabled, provided (1) Aria's IRQ never runs Samus code, and (2)
  the bytes exchanged are not read by Aria's IRQ. VERIFIED for the inputs (B) and Samus's OAM slots
  0x03000DE8-0x03000F10: Aria's interrupt code and interrupt-time DMA touched none of those bytes in session 2 (Aria's
  main loop does use all of them). Aria's interrupt-time DMA reads its display data from EWRAM 0x020158DA-0x020173F8,
  not from IWRAM.
- Aria's own IWRAM code (exec marks): 0x030028D8-0x03002C01, 0x03003CD8-0x03003DB1 (the IRQ handler; the vector
  0x03003CD0), 0x0300456C-0x03004879, 0x03004974-0x03004E45, 0x03004F6C-0x030050D9, and at boot 0x03002140-0x03002213.
  None overlaps the seven big private spans. Two small ones do: gSamusPalette's span (0x03004D28) sits inside Aria
  code 0x03004974-0x03004E45, and **gSamusUseYVelocityForX (0x03004810) sits inside Aria code 0x0300456C-0x03004879**
  (Aria holds the ARM instruction `ldrb r1, [r5, #11]` there, its low byte being the offset 11; VERIFIED by the verifier, section 9). That
  is why Aria reads them and never writes them. The exchange must include both (26 words and 1 word) or both must be
  re-pointed (16 literal words, 11 in samus.c; and 3 literal words, all in samus.c; VERIFIED by a word scan of the
  vanilla ROM). SamusUpdatePhysics clears gSamusUseYVelocityForX on every call (ref/mf src/samus.c, the first lines of
  SamusUpdatePhysics), so leaving it out of a swap rewrites Aria code every frame (section 9).

**Exchange set.** The 9 private spans word-aligned: 403 words (1,612 bytes). Adding the engine inputs (B, about 15
words) and Samus's OAM slots (0x03000DE8-0x03000F10, 74 words, if drawing is not hooked) gives about 490 words.
gSpriteData (336 words) is better diverted by hooking the projectile/sprite collision functions than exchanged.

**Copy cost (INFERRED from GBATEK timings, not measured).** One exchange of N words between IWRAM and an IWRAM
stash, in LDMIA/STMIA blocks of 4: about 5.5 cycles per word (IWRAM is 1 cycle per 32-bit access). Two exchanges per
frame (before and after the update): 403 words -> about 4,400 cycles, 3.6 scanlines (1,232 cycles each), 1.6% of a
frame; about 5,800 cycles with the loop running from ROM. 490 words -> about 5,400-7,000 cycles, under 6 scanlines.
With the stash in EWRAM (6 cycles per 32-bit access): about 14 cycles per word, 403 words -> about 11,300 cycles,
9.2 scanlines, 4%. A measured figure needs a test unit (next step 1).

**Re-pointing instead of exchanging (measured counts, ROM read at run time).** Literal-pool words in the whole Fusion
ROM that point into the spans: 1,750 (697 inside the three files, 1,053 elsewhere: sprite AI, SA-X, cutscenes).
Re-pointing changes Fusion's own world too, so the new home must be free in both engines. There is one:
**0x03006000-0x03007C80 (7,296 bytes) is touched by neither engine in play** (section 5): Fusion's CPU never
accessed it in session 1's play window (map `fusion-play.map`, saved before the door), ref/mf linker.ld names no
IWRAM symbol between gTrackData5 (0x030055F0) and gInterruptCodePointer (0x03007FFC), and Fusion's stack top is
0x03007E60. So a second design exists: re-point the private spans to 0x03006000+ in the ROM (a build-time list of
literal words, each guarded) and drop the exchange. Its costs: about 1,750 patched words (the count includes any data
word that merely equals such an address, so each needs checking), every address formed some other way (base plus
offset in a register) must be found, the MARS base needs its own list, and Samus's state then sits in Aria's
stack headroom (deepest Aria stack seen 0x03007C80). It also lies inside the IWRAM pool the MARS patches declare free
for their own use, FreeIWRam 0x03005630-0x030079FF (ref/mars-fusion-asm src/main.s; VERIFIED by reading; whether a
given MARS seed puts code there is not checked), so "free in both engines" holds for vanilla Fusion only. The
exchange touches no Fusion code. Recommended start: exchange
the spans, and re-point only the palette span if its exchange proves unsafe (next paragraph).

**The palette span sits in Aria code.** 0x03004D28-0x03004D90 lies inside Aria's IWRAM code 0x03004974-0x03004E45.
Aria reads 34 bytes of it (literal pools, INFERRED) and never writes it; all 34 reads were main-loop reads, none in an
interrupt. Exchanging it is safe only if no interrupt runs that code while Samus's palette is there (ASSUMED, since
instruction fetches are not seen). Re-pointing it costs 16 literal words (11 in samus.c) and is the safer choice.

## 5. A home for Samus's block while Aria runs

From control on (session 2), never written by Aria and not code:
- **IWRAM 0x03005FC1-0x03007C80 (7,359 bytes), never accessed.** Aria's system stack reached down to 0x03007C80 and no
  lower (deepest access), and no code runs there. Aria's start-up writes 387 bytes there before control (boot map),
  so it is not untouched for life. Candidate stash: **0x03006000-0x03006800** (2 KiB: the 1,612-byte private set
  plus inputs), leaving about 5.2 KiB between the stash and the deepest stack seen. The stash also makes the exchange
  cheap (section 4). VERIFIED for the sessions run; ASSUMED for bosses, cutscenes, saves, Julius mode, game over.
  **Not agreed with port-ram-watch.md**, which saw the same region stay zero (0x03006000-0x03007AFF, zero-watched
  only) but explicitly does not recommend it: report 10's "no reliable free IWRAM" stands until a deeper run, and its
  boss, save and death sessions were not run with this tracer. Until such a run, the agreed home is EWRAM (next
  bullet); the IWRAM stash is an optimisation to measure, not a decision. (Verifier, section 9.)
  **2026-11-13:** `m5-samus-speed.md` 9 reads why the range is free (it is newlib's heap, from 0x03006004, and the
  game never allocates) and puts her drawing loops at 0x03006400-0x03006FFF behind sentinel words.
- **EWRAM 0x02025554-0x0203FFFF (109,228 bytes) and 0x020193F8-0x02025463 (49,260 bytes), never written** by Aria
  after control. This matches the review's canary (C10: 0 bytes overwritten above 0x02025554 in room 0) and extends it
  to ten areas, a menu, the map and damage. Aria reads a few 32-byte rows there (160 and 320 bytes), so it is not
  entirely untouched; never written is the property that matters for a stash. VERIFIED for the sessions run.
  The upper range agrees with port-ram-watch.md (0x02025500-0x0203FFFF never written in 6 sessions including boss
  rooms, a statue save and a death), which recommends **0x02030000-0x02031FFF** for the Samus block; the samus-proto
  test unit already keeps its buffers at 0x02030000-0x0203D400. The lower range 0x020193F8-0x02025463 is **not** a
  home: port-ram-watch.md finds it among statically referenced Aria buffers ("do not use").
- Other IWRAM never accessed in play and not code: 0x03001CD4-0x030020DA (1,030), 0x03002D7E-0x030034B8 (1,850),
  0x03003DC8-0x03004560 (1,944). Smaller and between Aria structures; second choice.
- Free in **both** engines in play (Aria session 2 from control, Fusion session 1 before the door, CPU accesses):
  IWRAM 0x03006000-0x03007C80 (7,296; vanilla Fusion only, it is inside MARS's declared FreeIWRam, section 4); EWRAM
  never written by either: 0x020193F8-0x02024A00 (46,600),
  0x02026150-0x0202C0DC (24,460), 0x0202C150-0x02032000 (24,240), 0x02038200-0x02040000 (32,008) and smaller runs.
  The door window of session 1 (Fusion's exit up to Aria's arrival) DMA-writes about 291,000 bytes, nearly all RAM:
  the kernel's hand-over (INFERRED); so Fusion's own door transition between two Fusion rooms was not observed.
- **Neither home survives a crossing or a power cycle.** RAM is rebuilt at every hand-over (the live copies are in the
  save chip). Samus's block must be written into Fusion's live copy when Aria hands over, and Samus's state is
  therefore part of the shared save design (port-hero-state.md), not of this RAM home. INFERRED.

## 6. Sound

Every sound call in the three files goes straight into Fusion's sound engine and writes Fusion's sound RAM
(session 1 measured Samus-context writes to gMusicInfo 0x030019D0, gTrack1-5Variables and gTrackData1-5), which in
Aria is Aria's own IWRAM (Aria uses all of it; its IRQ reads 0x030052FC-0x03005640). Entry points to stub or
redirect, with BL call sites (VERIFIED, BL scan of the vanilla ROM; addresses from ref/mf src/audio_wrappers.c and
music_wrappers.c):

| Function | Address | Calls from samus.c | projectile.c | hud.c |
|---|---|---|---|---|
| SoundPlay | 0x0800270C | 72 | 3 | 0 |
| SoundStop | 0x08002738 | 5 | 0 | 0 |
| StopAllMusicAndSounds | 0x08002774 | 1 | 0 | 0 |
| SoundPlayNotAlreadyPlaying | 0x08002854 | 0 | 3 | 0 |
| unk_3b78 (hurt and low-health sounds) | 0x08003B78 | 3 | 0 | 0 |

projectile.c's source shows 28 SoundPlay calls but only 3 direct BLs: the rest are reached through shared helpers in
the file (INFERRED). Patching the five entries (an engine check at each, redirecting to an Aria sound call through a
Fusion-ID-to-Aria-ID table, or to nothing) covers every path, because all sound from these files funnels through
them. No other Samus callee touched sound RAM in session 1.

## 7. Limits

- One short Samus session without damage, water, advanced moves or SA-X; one Aria session without bosses, cutscenes,
  saving, Julius mode or game over. More coverage is cheap (each run takes seconds) but was not done.
- "Samus context" by stack scan can over-attribute when an unrelated ROM word in those ranges sits on the stack; the
  BIOS PC 0x000001BC appears as a Samus reader of gMainGameMode and gEquipment (a BIOS call made from Samus code).
- Instruction fetches are invisible; code in RAM is seen only through its own RAM accesses.
- Cycle costs are computed, not measured.

## 8. Next steps

1. A test unit (src/kernel/testhooks/samus-overlay/) that exchanges the 403 words with 0x03006000 around a dummy call
   inside Aria's frame, measured with the tracer's frame timing (cycles and scanlines), and run over the aria-route
   tour to show Aria still plays.
2. Re-run session 1 with damage, water, and the advanced moves (a later save or RAM pokes), and session 2 over a boss
   and a save, to confirm the spans and the stash.
3. Decide drawing (hook SamusDraw/ProjectileDraw/HudDraw, or exchange gOamData slots) and enemy collision (hook the
   projectile/sprite collision functions) together with the swap design.
4. Fix the samus-proto narrowed list (in a copy of the unit, section 9): add 0x03004810-0x03004814, and the spans
   firing, power bombs and the HUD need (0x03000110-0x03000124, 0x030007A4-0x03000954) before those moves are tried.

## 9. Independent verification (verifier pass, 2026-11-11)

What was re-measured, and how:
- **The numbers of section 2.** `analyse.py` re-run on the saved maps reproduces 2,343 bytes (1,709 IWRAM, 634
  EWRAM), 252 stack bytes and every per-symbol count in the tables. The span sums (1,604 bytes; 403 word-aligned
  words; HUD 81) re-add correctly. VERIFIED. Session 1 itself (the Fusion emulator run) was **not** re-run, so the
  maps are the author's; only the arithmetic and attribution from them is re-checked.
- **Sound call sites (section 6).** An own Thumb BL scan of the vanilla Fusion ROM gives exactly the table's counts
  (samus.c 72/5/1/0/3, projectile.c 3/0/0/3/0, hud.c none). VERIFIED. Literal words: 16 into the palette span (11 in
  samus.c), as stated; 3 into gSamusUseYVelocityForX, all in samus.c. VERIFIED.
- **Aria at 0x03006000-0x03007C80 and 0x03004810** (own script `tools/spikes/samus-ram/verify.py`, vanilla Aria,
  value diff of all IWRAM from control at frame 4119 to frame 5100 over walking, attacks, pause and map; outputs in
  build/verify-samus-ram/): no byte of 0x03006000-0x03007C80 changed (161 non-zero bytes there are start-up
  leftovers). Aria's word at 0x03004810 is the same at control and at the end (`ldrb r1, [r5, #11]`); disassembled, the surrounding bytes
  are ARM code (a call through a pointer, then OAM attribute arithmetic and `strh`). VERIFIED. This is a weaker
  method than the author's (a value diff misses writes of the same value) but independent of the attribution code.

**Prototype against this document.** samus-proto (src/kernel/testhooks/samus-proto/samus_proto.c) swaps either the
whole window 0x03000000-0x0300562F (22 KiB) or, with CTL+0x1E = 1, the narrowed list 0x03000000-0x03000100,
0x03000960-0x03000C00, 0x03000DE8-0x03001500, 0x03004D00-0x03004E00, 0x03005300-0x03005400
(3,256 bytes, the "about 3 KiB"). Its buffers are in EWRAM (Aria's bytes at 0x02030000, Samus's at 0x02035800).
- **In this document's private set but not in the narrowed list:** gCurrentPowerBomb 0x03000110 (power bombs),
  gSaXVision 0x030007A7 (written by projectile.c), gParticleEffects 0x030007F8 (particles from shots and missiles),
  the HUD block 0x030008C4-0x03000954 (hud.c, which the prototype never calls), and **gSamusUseYVelocityForX
  0x03004810**. The first four are touched only by code the prototype does not call yet (firing, power bombs, HUD),
  so standing, running and jumping do not need them (INFERRED from the session-1 attribution: only projectile.c and
  hud.c touched them). The fifth is needed by every frame.
- **Defect found (VERIFIED, `tools/spikes/samus-ram/verify_proto.py`, a copy of the samus-proto image for 03-23,
  Samus idle on a flat floor for 120 frames with drawing):** in narrowed mode Aria's IWRAM word at 0x03004810 goes
  its low byte goes to 0, so Aria's instruction `ldrb r1, [r5, #11]` becomes `ldrb r1, [r5, #0]`; in
  whole-window mode it is unchanged. The cause is SamusUpdatePhysics clearing gSamusUseYVelocityForX, which the
  narrowed list does not swap. The two screenshots (build/verify-samus-ram/proto-narrow.png and proto-whole.png)
  look the same at that frame: Soma, Samus beside him and an enemy on the right; so the visible effect is not known.
  From the surrounding code it most likely changes a palette or priority field of sprites Aria builds (INFERRED).
  The prototype document's "narrowed and whole window agree" holds for Samus's positions, not for Aria's RAM.
  Fix: add 0x03004810-0x03004814 to the list (in a copy of the unit; this verifier did not edit it).
- **In the narrowed list but not in this document's private set:** the engine inputs and diverted state that
  section 2 lists under B and C (display shadows and gBackgroundsData in 0x03000000-0x03000100; gMainGameMode,
  gSubGameMode1, frame counter in 0x03000B84-0x03000C00; all of gOamData, inputs and gBg1 positions in
  0x03000DE8-0x03001243; the start of gNonGameplayRam 0x0300147C-0x03001500, which holds Fusion's clipdata code in
  Fusion but is unused here because the prototype replaces gClipdataCodePointer; gTilemapAndClipPointers and part of
  gHatchData in 0x03004D00-0x03004E00; gClipdataCodePointer and gHazeProcessCodePointer in 0x03005300-0x03005400).
  No contradiction: the document says those must be fed or diverted, the prototype does it by swapping them.
  The prototype's 0x03004D00-0x03004E00 range also swaps out 256 bytes of Aria's IWRAM code while IME is 0; it works
  in the runs made, but it relies on nothing Aria-side (the collision lookup it calls inside the window) running
  that code (ASSUMED).
- **Sound.** The prototype stubs SoundPlay and SoundStop only. StopAllMusicAndSounds, SoundPlayNotAlreadyPlaying and
  unk_3b78 (hurt and low-health sounds) are still live; damage or low energy in the prototype would reach Fusion's
  sound engine on Aria's sound RAM (INFERRED, not run).
- **Copy cost.** The prototype measured about 17 scanlines for its four EWRAM copies of 3,256 bytes; this
  document's EWRAM estimate (about 14 cycles per word for one exchange) predicts about 18. Consistent (INFERRED).

**Home for her block.** The EWRAM conclusion agrees with port-ram-watch.md and the prototype (0x02030000 upwards).
The IWRAM stash 0x03006000 does not: downgraded in section 5 from "recommended" to a candidate. The lower EWRAM run
0x020193F8-0x02025463 is marked unusable, and the "free in both engines" IWRAM run is marked vanilla-only (MARS pool).

**Still unproven:** session 1 was not re-run; damage, water, advanced moves and SA-X remain unmapped; the visible
effect of the 0x03004810 corruption; whether any IRQ path runs Aria code inside a swapped range; Aria IWRAM above
0x03006000 under bosses, cutscenes, saves and Julius mode.
