# Feasibility: Samus (real Fusion moveset) playable inside Aria of Sorrow

Study key: `samus-in-aria`. Date: 2026-11-10. Inputs: research reports 00, 01, 03, 06, 08, 10, 12, 13; the lead
directives (`docs/design/00-lead-directives.md`); `metroidret/mf` sources read on GitHub (`src/samus.c`,
`src/projectile.c`, `src/clipdata.c`, `src/in_game.c`, `linker.ld`) and `biosp4rk/mf-zm-info` `sym/mf_u.sym`;
disassembly of the lead's Aria dump; 4 short emulator runs (each under 5 s).

Tags: **VERIFIED** = measured here, or read at the cited source. **INFERRED** = reasoned from verified facts.
**ASSUMED** = not checked. Addresses are GBA bus addresses. "Fusion" addresses are USA (AMTE); "Aria" addresses
are USA (A2CE).

Spike scripts are in `tools/spikes/samus-in-aria/`. Outputs (git-ignored) are in `build/samus-in-aria/`.
Nothing here contains ROM bytes or Fuse data.

---

## Verdict and recommendation

**Verdict: feasible, with major risk.** None of the known risks is a hard wall. The two biggest are collision
geometry and the "player contract" that Aria's code expects from slot 0.

**Recommended approach: (a), compile the decomp's C for Samus with a modern compiler against an adapter layer.**
The C to compile is `samus.c` and `projectile.c`, plus the Samus-facing parts of `particle.c` and `sprite_util.c`.
Every asset comes out of the user's Fusion ROM at patch time, by address: tiles, palettes, OAM and animation
frames, collision-offset tables. Samus runs as **the Aria player entity in slot 0**, under a new character value
`JuliusMode = 2`. Behind it sits a "Soma proxy" adapter. The adapter keeps the slot-0 fields that Aria reads in
sync with Samus. Those are the screen position at +0x40/+0x44, the state, the flags and the hurtbox. That keeps
camera, doors, enemy targeting and contact damage working unchanged.

Findings that shape this:

1. **Aria collision is on an 8x8 px grid, not 32 px.** Each 32x32 block has 16 one-byte cells. This is VERIFIED
   by disassembling `0x08001800`/`0x08001A00` and by a census of all rooms.
   - 34.5% of blocks have detail at 8 px inside them.
   - **42.7% of standable floor cells lie at y = 8 mod 16.**
   - Samus's collision code snaps to a 16 px grid (`BLOCK_POSITION_FLAG`, VERIFIED in `samus.c`).
   - So her roughly 8 ground and wall functions must be re-gridded and given Aria's slope shapes. That is a C
     edit. Patching the same logic into a binary copy would be much harder. This is the main reason for (a)
     over (b).
2. **The graphics fit almost natively.** Both games use **2D OBJ mapping**: Aria's DISPCNT = 0x1F00, measured.
   Aria's 16 OBJ VRAM slots are 16x4-tile rectangles.
   - Slots B (tile 0x380) and F (tile 0x390) together form exactly Fusion's 32x4-tile Samus window, rows 0-3.
   - So Samus's own OAM frames work with a constant tile base of +0x380 and one palette remap. VERIFIED tables;
     the fit itself is INFERRED.
3. **The character seam is good.** Of the 33 loads of `JuliusMode`:
   - 24 test zero/non-zero, so a value of 2 behaves like Julius.
   - 4 test `== 1` (Graham and the ending), so 2 behaves like Soma.
   - 1 indexes the 2-entry create/update tables, which must grow to 3 entries.
   - 2 write it (name entry) and 2 copy it into the save header.
   All VERIFIED by disassembly.
   This fits the lead's requirement that either character can be active at any time. A swap is "delete slot 0,
   set the mode byte, re-create". Samus's state lives in a persistent EWRAM block either way.
4. **There is headroom.** Measured in the first room (the only room measured):
   - The main loop finishes its frame work by scanline 7-42, i.e. at most 36% (idle) or 48% (walking and jumping)
     of the frame.
   - 9 of 128 OAM entries are visible.
   - OBJ palette rows 2, 3, 4, 5 and 15 are empty.
   Busy rooms are not measured.

Legality and hygiene trade-off: under (a), the patch would carry machine code compiled from the MIT decomp. That
is the usual practice for decomp-based hacks, but it is Nintendo-derived code. **(b), patch-time transplant**,
keeps the patch free of Nintendo code. It is the fallback if the lead rejects (a), at the cost of hand-patching
the re-gridded collision functions. This is **decision D1**.

**Effort (INFERRED).**
- Prototype (Samus stands, runs, jumps and shoots in the first corridor, on a provisional 16 px virtual grid):
  about 3-4 agent-weeks, including the toolchain spike.
- "Fully playable" (all abilities in Aria rooms; damage both ways; HUD, pause, pickups, doors, saving; bosses
  and cutscenes audited): about 4-6 agent-months.

---

## 1. Samus's true dependency surface

Source: `samus.c` was read in three chunks (it is 245,788 characters), plus `projectile.c` (first 100k of 162k),
`clipdata.c`, `in_game.c`, `linker.ld` and `mf_u.sym`. All VERIFIED at those URLs unless tagged. Call counts are
approximate, because the reads were summarised.

### 1.1 External functions, grouped by service

| Service | Function (Fusion address) | Called from | ~Sites | What the adapter must provide in Aria |
|---|---|---|---|---|
| Clipdata | `ClipdataProcessForSamus(y,x)` 0x08068B1C | samus.c | ~27 | Collision type + `SOLID_FLAG` at a sub-pixel point (section 4) |
| Clipdata | `ClipdataCheckCurrentAffectingAtPosition(y,x)` 0x08068E70 | samus.c | ~21 | Movement (ladder, elevator) and hazard (water, lava, acid, heat): water from Aria cell bit 3, others "none" |
| Clipdata | `ClipdataGetGroundEffect` 0x08069100 | samus.c | 4 | Wet, dusty or none: return none, or wet over water cells |
| Clipdata | `ClipdataProcess(y,x)` 0x08068BC0 | projectile.c | 2 | Same as `ProcessForSamus`, for projectile/wall tests |
| Blocks | `SamusApplyScrewSpeedboosterDamageToEnvironment` 0x0806B644 (the source calls it `BlockApplySpeedBoosterScrewAttackDamage`) | samus.c | 6 | Aria has no breakable tiles. Breakable walls are objects 0x08/0x09. Return "nothing broken"; walls are handled by entity proxies (section 3.7) |
| Sound | `SoundPlay` 0x0800270C, `SoundStop` 0x08002738, `StopAllMusicAndSounds`, `unk_3b78` (hurt and low-health jingle), `SoundPlayNotAlreadyPlaying` | both | ~90 / 6 / 1 / 2 / 3 | Map a Fusion SFX id to an Aria `PlaySound` 0x080D7910 id (section 3.11) |
| Screen | `ScreenShakeStartVertical/Horizontal`; reads `gScreenShakeX`, `gBg1X/YPosition`, `gDisableScrolling`, `gMonochromeFading` | samus.c | 4 + reads | Camera position from Aria's 0x0200A098/9C; shake is a no-op or Aria's own shake (ASSUMED one exists) |
| Particles | `ParticleSet` 0x080730E4 | projectile.c (~59), samus.c via effects | ~60 | Port `particle.c`, or map to Aria `Particle_Create` 0x08045CEC |
| Sprites | `SpriteDebrisInit` (20), `SpriteUtilCheckObjectsTouching` (4), `SpriteUtilCheckSamusDamagingPose`, `SpriteUtilCheckSamusPseudoScrew`, `SpriteUtilTakeDamageFromSprite` 0x0800FE18, `SpriteUtilSamusAndSpriteCollision` 0x08010220 (0xE38 B) | projectile.c, sprite engine | ~27 | Replaced by the Aria entity bridge (section 3.6). Fusion's `gSpriteData` does not exist in Aria |
| Arm cannon | `SamusCheckUpdateArmCannonOffset` | projectile.c | 1 | Internal to Samus |
| Graphics transfer | `TransferSamusGraphics` 0x0800DF94 (in `in_game.c`, VBlank) | VBlank | 1 | Adapter VBlank or DMA-queue job (section 3.3) |
| Internal helpers outside the pose tables | `unk_a670`, `unk_b3c8`, `SamusCopyData`, `SamusCheckSetNewEnvironmentEffect`, ... | samus.c | - | Come along with `samus.c` |

### 1.2 Globals read or written

| Group | Globals (Fusion IWRAM address where known) | Size | Fate in Aria |
|---|---|---|---|
| Samus core state | `gSamusData` 0x03001244 (0x2C), `gSamusDataCopy`, `gSamusPhysics` 0x03001330, `gSamusCollisionData` 0x03001320, `gSamusAnimationInfo` 0x030012D8, `gSamusGraphicsInfo` 0x0300129C (0x3C), `gSamusEcho`, `gPrevious64Positions` 0x0300134C (0x100), `gPreviousX/YPosition`, `gPreviousPositionCounter`, `gSamusEnvironmentalEffects[2]`, `gSamusUnderwaterFlag`, `gSamusUseYVelocityForX`, `gPreviousSamusField0`, `gSamusOnTopOfBackgrounds`, `gArmCannonX/Y` 0x03000B82 | ~0x260 B | Our persistent EWRAM block |
| Equipment | `gEquipment` 0x03001310 (16 B) | 16 B | Our block, plus the save record (section 3.12) |
| Palette | `gSamusPalette` 0x03004D28, `gSamusPaletteLength`; `gSaXPalette`, `gSaXData` 0x03001458 | 0x40 B (+SA-X) | Our block. The SA-X paths are compiled out |
| Projectiles | `gProjectileData` 0x03000960 (16 x 0x20), `gCurrentProjectile`, `gCurrentPowerBomb` 0x03000110, `gCurrentClipdataAffectingAction`, `gArmCannon*` | ~0x240 B | Our block |
| Particles | `gParticleEffects` 0x030007F8 | ~0x168 B (INFERRED from the next symbol at 0x03000960) | Our block, if `particle.c` is ported |
| Input | `gButtonInput`, `gChangedInput`, `gButtonAssignments` | small | Filled each frame from Aria 0x02000014 (held) and 0x02000016 (pressed) |
| Game flow | `gPoseLock` 0x03001243, `gPreventMovementTimer`, `gSubGameMode1`, `gMainGameMode`, `gPauseScreenFlag`, `gIsLoadingFile`, `gFrameCounter8Bit`, `gDisableScrolling`, `gEffectYPosition`, `gUnk_3004d8c`, `gUnk_300144e/f`, `gUnk_3000be3`, raw `*(u8*)0x0300144E` | small | Adapter globals with Aria-derived values (playing, not paused) |
| Draw | `gOamData` 0x03000DE8, `gNextOamSlot`; `SamusDraw` caps the start slot at 106 | up to 0x400 B staging | Private staging buffer, then emitted into Aria's sprite list or OAM (section 3.3) |
| Sprites | `gSpriteData` (24 x 0x38), `gSpriteDrawOrder`, `gCurrentSprite` | - | Do not exist; replaced by the bridge |
| Io | `gIoRegisters.bg1Cnt` (projectile priority) | - | Constant: the player's OBJ priority (1, measured) |

### 1.3 Sizes

| Item | Value | Basis |
|---|---|---|
| `samus.c` code | 0x08004D60-0x0800C9E0 = **31,872 B** (`SamusDraw` 0x0800C594 is the last function; `DemoMainLoop` 0x0800C9E0 follows) | VERIFIED (sym and report 01) |
| `projectile.c` code | about 0x0808116C-0x08086B00 = **about 23 KB** (`title_screen.o` follows in link order) | Start INFERRED (report 01), end VERIFIED |
| `particle.c` (Samus effects), `power_bomb_explosion.c`, Samus-sprite collision 0xE38 | about 5-10 KB | INFERRED |
| Adapter (clip bridge, entity bridge, draw, HUD, input, save, sound map) | about 8-15 KB | ASSUMED |
| Samus body tiles and frame data (`samus_graphics.o`) | Upper bound 0x0829AC60-0x082DE9B0 ≈ 278 KB, shared with SA-X animation data | INFERRED from sym ordering |
| Arm-cannon tiles | 0x082DE9B0-0x082E481C ≈ 24 KB | VERIFIED (sym) |
| Beam and missile tiles | 0x0858B524-about 0x0858D6C4 ≈ 8.6 KB | VERIFIED start; end INFERRED |
| Pose tables | `sSamusPoseFunctionsPointers` 0x0828FD58, `sSamusPoseGfxFunctionsPointers` 0x0828FE5C, `sSamusCollisionData` 0x0828D794, palettes from 0x0828DD7C | VERIFIED (sym) |
| Per-frame VRAM | 6 strips at tiles 0/20/32/52/64/96 of 2D OBJ VRAM: body ≤ 20 tiles per row, legs ≤ 12, arm cannon ≤ 32. That is ≤ 128 tiles = 4 KiB, DMA'd in VBlank | VERIFIED (`TransferSamusGraphics`); maxima from layout INFERRED |
| Palettes | Samus rows 0-1 (`gSamusPalette` up to 2 rows); beams row 2 (5 colours); Core-X row 12 (not needed) | VERIFIED |
| Beam and missile VRAM | `VRAM_OBJ_ADDR_COORDS(0,4)/(0,5)`: rows 4-5, 20 tiles each; missiles at column 0x1C, rows 4-5, 4 tiles | VERIFIED |
| RAM total | about 2.5 KB of state + 1 KB OAM staging | INFERRED |

The mf link order puts `samus.o` → `demo_input.o`, `projectile.o` → `title_screen.o`, and `clipdata.o` →
`connection.o`. No `.text` object has a fixed address. VERIFIED (`linker.ld`).

---

## 2. Ways to get her into Aria

| Criterion | (a) Compile decomp C (modern gcc) + adapter | (b) Patch-time transplant of original machine code + shipped relocation table | (c) Reimplement from scratch |
|---|---|---|---|
| What ships | Our compiled code: Samus C (MIT, modified) + adapter. Assets are extracted from the user's Fusion ROM at patch time | Adapter + relocation table (offsets and symbols only). Code and assets are copied from the user's Fusion ROM at patch time | Our code. Assets extracted at patch time |
| Legality and hygiene | Repo: MIT C with attribution, no ROM data (data tables are read from the ROM by address, never copied from `src/data/*.c`). Patch: **contains machine code derived from Nintendo's**; the same posture as pret-style hacks | **Cleanest**: no Nintendo code or data in repo or patch | Clean, but "real Fusion behaviour" becomes an imitation |
| Fidelity | High. Unmodified paths are the same C. Risk: modern-gcc versus agbcc differences (undefined behaviour, signedness, `BUGFIX` variants) | Highest on untouched paths: bit-exact code | Low to medium. Weeks of tuning to feel right |
| Required changes (re-grid 16 → 8 px, Aria slopes, IWRAM → EWRAM relocation, drop SA-X, story poses and sprite-coupled poses) | Ordinary C edits | Every change is a function override in our code, hooked by rewriting internal BLs and pose-table entries. The re-grid touches about 8 collision functions (0x0800A054-0x0800B478, about 5 KB) that would be fully rewritten | n/a |
| Relocation | The linker does it | Each literal-pool word and BL in the copied 55 KB must be classified (ROM, IWRAM, EWRAM, IO). This is exact if generated from a matching agbcc build of mf with relocations kept; heuristic otherwise. IWRAM addresses built with `mov/lsl` would be missed silently | n/a |
| Debuggability | Source-level, with a symbol file for mGBA | Asm-level, using the decomp C as a parallel reading | Source-level |
| Tool needs | `arm-none-eabi-gcc` and binutils (**not on this machine**); armips for hooks; Python for extraction | Python + armips (present). A matching mf build (agbcc) is only needed to generate exact relocations | Same as (a) |
| Effort to fully playable | about 4-6 months | about 5-8 months (overrides, relocation QA) | 6-9+ months, lower fidelity |

**Recommendation: (a).** Under (b) the parts that most need changing (ground, wall, slope and ledge logic) would
be written by us anyway. Agents work best with source. The legal difference is the only real argument for (b),
so it goes to the lead (D1).

Mixed fallback:
- Ship (b) for untouched functions, plus (a)-style C overrides for the re-gridded ones. Both are linked into
  one image.
- This keeps the patch free of Nintendo code except for the parts we rewrite ourselves.
- It needs the exact relocation list, so it costs about 1 extra month.

---

## 3. Aria-side integration design

### 3.1 Adding the character: new table entry (recommended) versus taking Julius's slot

The readers of `JuliusMode` 0x02013266 were classified by disassembling every loader (script
`juliusmode-sites.cjs`; output `build/samus-in-aria/juliusmode-sites.txt`). VERIFIED.

| Kind | Sites (loader address) | Behaviour with value 2 |
|---|---|---|
| Index into the create and update tables | 0x080148CE (`Init_Player_Entity` 0x0801487C) | Reads past the 2-entry table at 0x084F10AC/0x084F10B4 (the next word is the weapon-gfx list at 0x084F10BC/C0). **Must repoint both literals to 3-entry tables in free ROM** |
| Write | 0x08008552 (stores 0), 0x0800858C (stores 1), both in `NameEntryUpdate` | New-file creation; add a path that stores 2 |
| Copy into the save or file header | 0x0801295A, 0x080135EC | Copied as-is: the file-select shows the Julius icon unless patched (ASSUMED) |
| `== 1` tests | 0x080A06C6 (FUN_080A0640), 0x080D2482 (`GrahamCreate`), 0x080D2D16 and 0x080D2E3C (Graham defeat sequence FUN_080D2BDC) | Soma path: Graham's dialogue, then the soul-check ending. Samus cannot equip souls, so this needs a flag-based ending (shared with the randomizer study) |
| `!= 0` tests (24) | Name entry 0x080088E2; `GameState_InGame_Update` ×3 (0x0800C058/C14A/C210: pause and menu handling, INFERRED); `Load_Entity` ×3 (0x0800F348/F3D4/F43C: Julius deletes pickups, `bl DeleteEntity`); 0x08013A20, 0x08013C72 (music); 0x0801D066 (Soma update); 0x08021866 (`DamagePlayer`); 0x080236B0; souls ×4 (0x0802D24A/D28E/D2C2/DFFA); `CommonBreakableUpdate` ×2 (0x08045FD4/6016: hearts instead of drops); 0x08053A18; `CreateCutsceneEvent` 0x0805B462; FUN_080D2BDC 0x080D3030; `Create_BossOrb` 0x080D6F18; 0x080D7068; `SpawnSoulForBoss` area 0x080D7336 | Julius behaviour: no pickups, no menu, no souls, Julius cutscene handling |

Design:
- Keep **Julius as 1 and add Samus as 2**. This preserves Julius for the community.
- Patch every one of the 28 test sites to test a bit in a new **character-traits byte**, looked up from the
  mode: `collectsPickups`, `usesSouls`, `hasEquipMenu`, `skipsSomaCutscenes`, `heartsFromCandles`,
  `grahamFightOnly`. That gives Samus "collects pickups, no souls, own menu, skips cutscenes".
- Each site is a 4-6 byte change or a small trampoline, so this is about 2 days of work.
- Also audit the 8 reads of `GameMode` 0x020000A1 (report 10). Not done here.
- Taking over Julius's slot (mode 1) saves only the table relocation (about 1 hour). It loses Julius, and it
  inherits "no pickups", which the randomizer must undo anyway. **Not recommended.**

### 3.2 Entity slot use

| Need | Aria resource | Notes |
|---|---|---|
| Samus herself | Slot 0, update = `SamusAriaUpdate`, draw = `SamusAriaDraw`; pointer stored at 0x02013110 and 0x02013168 by `Init_Player_Entity` (VERIFIED) | Enemies target 0x02013168. Killer Doll and Nemesis rewrite it (report 10) |
| Projectile proxies (hit detection only) | Particle range 0x49-0xCF via `GetEntitySlot`; up to 16 (Fusion's limit) | Invisible entities that carry a hitbox and an attack callback (section 3.6) |
| Soma's weapon and soul slots 0x02-0x11 | Unused while Samus is active | Must be deleted on a swap (`Clear_Blue_Soul_Entities` 0x0802DFF0 runs in `Init_Player_Entity`) |
| Samus state | EWRAM block, proposed at 0x02030000 (size about 0x1000) | Survives a character swap and room changes. "Unused" is INFERRED from static scans (reports 10 and 13); needs a runtime write watch |

The slot-0 contract ("Soma proxy"): each frame after `SamusUpdate` the adapter writes:
- +0x40/+0x44: screen position, 16.16, = room position minus camera;
- +0x48/+0x4C: velocity;
- +0x0A: state (0 when free; 0x0C/0x0D when hurt);
- +0x10..0x13: flag bytes (on-ground, crouch, underwater);
- +0x1E: invulnerability;
- +0x58: h-flip;
- the hurtbox, via `SetHurtbox` 0x080428F0, from the pose's `sSamusCollisionOffsets`.

Which of these Aria actually reads for the player is the first spike (S2). Fields Aria writes to slot 0 are
read back as inputs: forced teleports (`TeleportPlayer` 0x08011F44), cutscene locks (0x020131B8 bits) and
knockback.

Unit mapping:
- Fusion uses u16 quarter-pixels, origin at the feet (report 08).
- Aria room pixels: measured, Soma stands at room y 703 on a floor whose first solid row is 704, so his origin
  is the bottom pixel row.
- So `fusionY = (ariaRoomY + 1) * 4 - 1`, with ±1 sub-pixel to be confirmed in S3, and `fusionX = ariaRoomX * 4`.
- The largest Aria room (15 screens = 3,840 px) fits u16 quarter-pixels (16,383 px). INFERRED.

### 3.3 Drawing: tiles, OAM, palettes

Measured at Soma's first control frame (`aria-probe.mjs`, `oam-detail.mjs`):

| Fact | Value | Tag |
|---|---|---|
| DISPCNT | 0x1F00: mode 0, BG0-3 and OBJ on, **2D OBJ mapping** (bit 6 clear) | VERIFIED |
| BGCNT 0-3 | 0x1C00, 0x1D49, 0x1E4A, 0x1F4B (priorities 0-3) | VERIFIED |
| OBJ slot → tile base (table 0x080E2B04) | 0:0x000 1:0x080 2:0x100 3:0x180 4:0x010 5:0x090 6:0x110 7:0x190 8:0x200 9:0x280 A:0x300 B:0x380 C:0x210 D:0x290 E:0x310 F:0x390 | VERIFIED (ROM) |
| Slot shape | 64 tiles = a 16-wide x 4-tall tile rectangle in the 32x32 2D grid (row = tile/32) | INFERRED from the table + 2D mapping |
| Soma's OAM | 2 entries of 64x32 at tiles 0x390 and 0x398, palette 0, priority 1: a composited 64x64 image in slot F | VERIFIED |
| Visible OAM entries in the first room | 9 of 128 (all 128 are enabled; unused ones are parked at x = -32) | VERIFIED |
| OBJ palette rows with more than one colour | 0, 1, 6-14. Rows 2, 3, 4, 5, 15 hold a single colour (empty) | VERIFIED (this room only) |
| Slot table 0x02012FF0 (16 x 8 B) | Slots A-D free at this moment; F in use | VERIFIED |

Design:
- **Tiles.** Reserve **slots B and F** for Samus: rows 28-31, columns 0-31. That is exactly Fusion's 32x4
  window.
  - `TransferSamusGraphics` DMAs the 6 strips to tile 0x380 + {0, 20, 32, 52, 64, 96}.
  - Each OAM entry Samus writes gets tile += 0x380. That is done in an adapter post-pass over the staging
    buffer; Samus's code is unchanged.
  - Slot E (Soma's weapon) is freed. The net slot count matches Soma with a weapon out.
  - Cost: this breaks the aligned 4-slot run 8-11 that multi-page boss graphics need. Runs 0 and 4 remain;
    12-15 was already blocked by F.
  - Alternative: E+F (rows 24-31, columns 16-31) with patch-time re-tiling of the OAM frame data. Possible only
    if no OAM piece crosses strip column 16. Unverified; spike S5.
- **Beams and missiles.** Fusion rows 4-5 hold 24 used columns, so they also need a 32-wide pair:
  slots A+E (rows 24-27) with tile base 0x300 - 0x80, or patch-time re-tiling into one slot. Effects use Aria
  particles where possible. **Budget: 3-4 of 16 OBJ slots.** Soma with a bullet soul uses 3-4 (F, E, plus soul
  graphics allocated from the top). INFERRED.
- **Palettes.** Samus row 0 → Aria row 0 (Soma's row). Samus row 1 → Aria row 2. Beam row 2 → Aria row 3.
  The adapter remaps `paletteNum` in the post-pass and uploads `gSamusPalette` through Aria's OBJ palette
  buffer 0x020121DC, so fades still apply (ASSUMED), not straight to PALRAM.
- **OAM.** Samus emits body, arm cannon, environment effects and speed echoes: about 10-25 entries.
  Projectiles add 1-4 each. That is well under the 119 idle entries in the measured room.
  - The emission point is open: Aria's per-entity sprite list (IWRAM 0x03000058, 12 B entries, chained by z;
    format not traced) or a hook after `Sprite_Update` 0x0803DF70 that appends to shadow OAM 0x03000C58.
  - The second is simpler. The first keeps z-order with enemies (player z = 0x0E).
- **VRAM upload.** Use Aria's DMA queue (`DmaQueue_Process`; API not traced) or a VBlank hook. 4 KiB per frame
  in VBlank is about 2.1k cycles of DMA3 at 16 bit. INFERRED; fine.

### 3.4 Camera

- Aria entities store **screen-relative** positions; the camera is at 0x0200A098/0x0200A09C (16.16), and
  `Entity_Follow_Camera` 0x08000F60 is INFERRED to apply camera moves to entities.
- If the proxy keeps +0x40/+0x44 consistent, Aria's own player-follow camera should follow Samus. The follow
  code itself is not traced (report 10).
- Samus moves at up to 5 px/f (speed booster) and 6 px/f (shinespark). Soma's rush souls already move at
  6 px/f (report 03), so the camera speed should cope. INFERRED.
- Fusion's `gBg1X/YPosition` are fed from Aria's camera. Fusion's `scroll.c` is not ported.

### 3.5 Room transitions and doors

- Aria doors trigger when the player leaves the room bounds or touches a door tile (`CheckShouldEnterDoor`
  0x08011A44, which reads the player entity). With the proxy in place this needs no change. INFERRED.
- During a transition (MenuState 0x02000064 = 3), `SamusAriaUpdate` must freeze, the way Fusion does when
  `gSubGameMode1` is not playing.
- After `LoadRoom`, Aria rewrites slot 0's position. The adapter then rebuilds the Fusion position from it
  (room position = screen + camera).
- Fusion's door, hatch and elevator code is not ported. Cross-world doors belong to the randomizer core study.

### 3.6 Damage in both directions

**Aria → Samus.** Enemy contact and enemy projectiles go through `CheckCollisions` 0x080421AC against the
player's hurtbox, then the enemy's +0x7C callback, then `DamagePlayer` 0x08021654. `DamagePlayer` already
branches on `JuliusMode` (0x08021866). For mode 2, a hook:
1. converts the Aria damage to Samus energy. The scale is a design value (Aria hits are tens to hundreds;
   Samus has 99 per tank), so use about 0.25 x Aria ATK, then Fusion's suit reduction;
2. sets `gSamusData.invincibilityTimer`;
3. requests `SPOSE_HURT_REQUEST` or knockback, with the direction from the arg block's x.
Samus then performs her own hurt pose. Death: energy 0 → Samus death pose → Aria game-over state 5.

**Samus → Aria enemies: projectile proxies (recommended).**
- Fusion's `ProjectileCheckHittingSprite` 0x08082888 walks `gSpriteData` and is dropped.
- Instead, each live Fusion projectile owns an invisible Aria particle-range entity whose hitbox follows it.
  Aria's own hit pass then resolves the hits: enemy i-frames (+0x70), `DamageEnemy`, death, drops, flash and
  damage numbers.
- On a hit, the proxy's callback runs Fusion's per-type hit reaction: the beam ends, the missile explodes, the
  wave beam passes through.
- Damage: hook `GetPlayerDamage` 0x08021530 (or the proxy's attack value) so a Samus proxy returns the Fusion
  per-projectile damage × a scale. Fusion's damage is 2-50 against Aria HP of 46-1200; the C5 values are in
  report 00.
- Each beam needs an Aria element assignment (design).
- Ice beam freezing: Aria has a petrify and freeze concept (`GlobalFlags` 0x80 freeze is a boss intro; enemy
  stone state ASSUMED). Spike S9.
- Screw attack, speed booster and shinespark contact damage use a body-attack proxy on Samus herself, like
  Soma's slide or Kicker.

### 3.7 Pickups, water, breakable walls

- **Pickups.**
  - Aria pickups are entities (type 4/5/6, flag at var A).
  - Julius mode deletes them at spawn (`Load_Entity` sites above). The traits byte lets Samus keep them.
  - The pickup's collect handler (`PickupItem` 0x080441F8, INFERRED) gives the randomizer item through a hook,
    by item id → Samus inventory or Soma inventory.
- **Water.** The collision byte has bit 3 (18,228 water-only cells plus water slopes in the census).
  `InWater?` 0x08001F3C tests it. The clip bridge returns hazard "water" for
  `ClipdataCheckCurrentAffectingAtPosition`, so Samus gets Fusion's underwater physics without Gravity.
  Fusion's room-wide liquid level (`gEffectYPosition`) stays unused.
- **Breakable walls** are special objects 0x08/0x09 (report 03).
  - They block movement by stamping 16x16 px boxes into the bitmap at EWRAM 0x0200F0C0
    (`CreatecollisionTileBox?` 0x08002200).
  - `FUN_08001A00` returns 3 for those cells. **The clip bridge calls `FUN_08001A00` directly, so walls are
    solid for Samus for free** (VERIFIED by disassembly).
  - They break when hit by a player attack. Projectile proxies should trigger that like Soma's weapon. Which
    attack classes break which walls is design.

### 3.8 HUD

- `CreatePlayerHPDisplay` 0x080430B0 / `HPDisplayUpdate` 0x0804306C. The per-frame pointer literal at
  0x08043104 is the hook diamondsoul already uses.
- For mode 2, swap in a Samus HUD: energy (tanks + 2 digits), missiles, power bombs. Draw it with Aria's HUD
  BG0 (BGCNT0 0x1C00, priority 0) or with OBJ.
- Fusion's `hud.c` is not ported; it is HUD BG code written for Fusion's VRAM. ASSUMED.

### 3.9 Pause and menus

- Julius mode has no equip menu (TASVideos via report 03). The three `GameState_InGame_Update` sites are where
  that branch lives (INFERRED).
- With the traits byte, Samus gets a small custom pause panel: equipment list and beam toggles, which Fusion
  needs for the missile type only, implicitly. The map screen is reused as-is (ASSUMED reachable from pause).
- Character swap "at any time" (lead directive) can be a pause-panel action:
  1. delete slot 0 and the weapon/soul slots;
  2. write the mode;
  3. re-run the `Init_Player_Entity` path;
  4. place the new character at the old feet position, refusing or deferring the swap when Soma's or Samus's
     standing box does not fit.
  The ownership rules are for the gameplay panel.

### 3.10 Bosses, cutscenes and special objects that assume Soma

| Item | Issue | Plan |
|---|---|---|
| Cutscene events (object 0x20; `CreateCutsceneEvent` checks the mode) | Julius-mode handling applies to Samus | Use it (skips Soma's story), then audit each event for scripted Soma states (0x020131B8 restriction bits) |
| Graham (`== 1` sites) | Soma path → three-soul ending check 0x080D4CF0/F6/FC | Replace with a flag check (randomizer core) |
| Chronomage time stop, Galamoth barrier | Soul-gated | Item or flag gates |
| Save statue (object 0x1C), warp (0x1F), Hammer's shop | Read Soma's state and stats | Audit; save and warp likely work with a still player (ASSUMED) |
| Boss doors 0x02/0x04, boss orb `Create_BossOrb` (mode check) | Julius path | Audit |
| Enemies that read player state (Killer Doll decoy, Nemesis, grab attacks) | Expect Soma states | Per-enemy audit; long tail |

### 3.11 Sound

- Samus uses about 29 distinct SFX ids in `samus.c` plus projectile sounds. Aria's driver is stock MP2K; the
  song table is at 0x0827CD38 with 495 entries.
- At patch time, copy Fusion's SFX song headers, voicegroups and samples from the user's ROM, append them to
  the table, and map ids. Fusion's driver extensions may not play identically (report 13).
- Prototype: map to similar Aria SFX ids or stay silent.

### 3.12 Saving

- `JuliusMode` lives in the saved player block 0x0201325C-0x020133EB, so mode 2 persists per file. VERIFIED
  (block bounds, report 10).
- Samus's persistent state (`gEquipment` 16 B, beam and missile selection, about 8 B of flags) goes into the
  combined game's shared save record. A single save covers the whole adventure (lead directive, Reading).
- Interim prototype: unused fields of Aria's player block, or spare map bits, as diamondsoul already does.

---

## 4. Collision bridging

### 4.1 How Aria collision really works (VERIFIED by disassembly of 0x08001800-0x08002270, `build/samus-in-aria/collision-0x08001994.txt`)

| Function | Behaviour |
|---|---|
| `FUN_08001A00(x, y)` | x, y are **room pixels**. `cx = x>>3`, `cy = y>>3` (8 px cells), clamped to the layer: width `W*32` cells, or 30 cells when W = 1; height `H*32`, or 26 when H = 1. Layer metadata = `[0x0200A094]`, which is room layer-list entry 0 (measured). Collision bytes come from EWRAM 0x0200E0D0 (decompressed) when metadata +2 bit 1 is set, else from `[meta+8]`. It reads one byte, applies h-flip to the slope bit, then ORs in **the 16x16 px dynamic box bitmap at 0x0200F0C0** (returns 3) when room flag `[0x0200A074] & 0xC0` |
| `FUN_08001800(meta, cx, cy)` | Block = `(cx>>2, cy>>2)`, so **32 px blocks of 4x4 cells**. Tile u16 from `[meta+0xC]`, row stride `8*W`. Index 0 = empty. Byte offset = `(idx-1)*16 + sx + 4*sy`, where sx/sy = cell & 3, mirrored by tile bits 14/15. Flip bits are kept at 0x03003CBC |
| `GetCollisionData` 0x08001FE8 (ent, dx, dy) | `FUN_08001A00(camX + ent.screenX + dx, camY + ent.screenY + dy)`: returns the **raw byte** (not just 0/1/3) |
| `FUN_08002028(dx, dy)` | Same, at camera + offset |
| `FUN_08001B40(byte, x)` | Slope surface height within an 8 px cell: `base = (byte & 0x30) >> 3`, `shift = (byte >> 6) - 1`, `h = base + ((x & 7) [mirrored if bit 2]) >> shift`. So shape 4 = 1:1 (one cell), 8/A = 1:2 (two cells), C/D/E/F = 1:4 (four cells) |
| `FUN_08001C1C`, `FUN_08001CCC`, `CheckWallCollisionAtPoint?` 0x08001D94 | Ground and ceiling distance probes that walk up to 8 px using these rules. Value 0xFF is a special full 16 px case |
| `InWater?` 0x08001F3C | Bit 3 (and slope-surface-aware) |
| `Create/RemoveCollisionTileBox?` 0x08002200 / 0x08002248 | Set or clear bits in the 16 px box bitmap (x>>4, y>>4; 32 columns per word, 0x200 B per 512 px column band) |

Collision byte (DSVEdit's semantics, consistent with the code above):
- bit 0 = top (one-way unless bit 1);
- bit 1 = solid sides and bottom, or v-flip for slopes;
- bit 2 = effect (damage or conveyor), or h-flip for slopes;
- bit 3 = water;
- bits 4-7 = shape.

### 4.2 Census across all rooms (`collision_census.py`, VERIFIED)

271 room collision layers parsed (1 error, room index 342).

| Measure | Value |
|---|---|
| 32 px blocks with detail at 8 px inside | 17,904 of 51,968 (**34.5%**) |
| Non-air cells by shape | flat 297,015; 1:1 slope 5,071; 1:2 slope 1,094; 1:4 slope 3,852; half or conveyor 557; shapes 1/5/6 772 (unidentified) |
| Low nibble | 3 (solid) 274,229; 1 (one-way top) 4,455; 8 (water-only) 18,228; others small |
| Floor surfaces by y mod 16 | 0: 44.6%, 8: 55.4% |
| **Standable floors (≥ 32 px clearance) by y mod 16** | **0: 57.3%, 8: 42.7%** |
| Left wall faces by x mod 16 | 0: 96.1%, 8: 3.9% |
| Vertical clearance above floor cells | 8 px 35.3%, 16 px 4.5%, 24 px 9.7%, 32 px 5.1%, 40+ px rest |

A first-room ASCII map at 8 px is in `build/samus-in-aria/room0-collision-8px.txt`. It shows 16 px thick walls,
1:1 stair diagonals and a 1:4 ramp.

Contradiction resolved: reports 03, 08 and 10 called collision "1 byte per 32x32 block" or "16 px, unknown".
Report 00 C3 called it "32x32 with sub-shapes". The engine reads **one byte per 8x8 cell, 16 per 32 px block**.
DSVEdit's "16 blank tiles prepended" equals one empty block of 16 cells.

### 4.3 Mapping Fusion's clipdata queries onto Aria

Units: Fusion sub-pixels are 1/4 px, and a Fusion block is 16 px = 64 sub-pixels. Aria cells are 8 px.
`ariaX = fx >> 2`, `ariaY = fy >> 2`.

| Fusion query | Bridge implementation |
|---|---|
| `ClipdataProcessForSamus(y, x)` / `ClipdataProcess` | `b = FUN_08001A00(x>>2, y>>2)`. Then: shape < 4 with bit 1 → `SOLID \| SOLID_FLAG`. Bit 0 only → `PASS_THROUGH_BOTTOM` (the one-way platform maps exactly). Shape ≥ 4 → slope: compute Aria's surface with the `FUN_08001B40` rule and return a Fusion slope type (steep for 1:1, slight for 1:2 and 1:4) with `SOLID_FLAG` only when the point is at or below the surface. Bit 3 alone → `AIR` |
| `ClipdataCheckCurrentAffectingAtPosition` | Hazard water when bit 3; movement none (Aria has no ladders or elevators) |
| `ClipdataGetGroundEffect` | Wet when the cell above the floor is water, else none |

The part that **cannot** be bridged by answering queries:
- Samus's snapping code computes new positions on a 16 px grid. Examples (VERIFIED in `samus.c`):
  - `yPos = (yPosition & BLOCK_POSITION_FLAG) + SUB_PIXEL_POSITION_FLAG - (xPosition & SUB_PIXEL_POSITION_FLAG)`
    for slopes;
  - `nextY + BLOCK_SIZE - ONE_SUB_PIXEL` for landing;
  - `(xPosition & BLOCK_POSITION_FLAG) ... + BLOCK_SIZE` for side correction.
- On 43% of standable Aria floors she would float or sink 8 px.
- Required edit (C), on a "surface query" API from the adapter:
  1. Replace grid snaps in `SamusCheckCollisionAtPosition`, `SamusCheckStandingOnGroundCollision`,
     `SamusCheckLandingCollision`, `SamusCheckWalkingSidesCollision`, `unk_a670`, `unk_b3c8`,
     `SamusCheckCollisionAbove` and the ledge and ladder checks in `SamusCheckCollisions`. The new code calls
     `AriaFloorY(x, y)`, `AriaCeilingY(x, y)` and `AriaWallX(x, y, dir)`. These return exact sub-pixel surfaces,
     built from `FUN_08001A00` and the `FUN_08001B40` rule.
  2. Keep **body-size semantics in Fusion units**. Morph height (15 px), standing height (31 px), ledge-grab
     range (8 px) and unmorph checks stay as they are. Only the grid used for geometry changes.
  3. Treat 1:4 slopes as a new "very slight" class in `SamusChangeVelocityOnSlope` (speed factor between flat
     and slight).
- Prototype shortcut: a virtual 16 px grid, flooring y to 16, works in the first corridor (its main floor is at
  y = 704 = 0 mod 16, measured). It is not acceptable beyond that.

### 4.4 What Samus's moves mean in Aria rooms

| Move | Meaning in Aria | Evidence and tag |
|---|---|---|
| Stand / crouch / morph | Needs clearance of 32 / 24 / 16 px. The census finds 16 px gaps (4.5%) and 24 px gaps (9.7%) above floor cells, which includes Soma's slide gaps | VERIFIED census; reading them as "slide gaps" is INFERRED |
| Jump | Samus's plain jump is 70.75 px (sibling study `feasibility-soma-in-fusion.md`, measured) against Soma's 51.8 px (measured here: apex at 703 → 651.2 with A held, 55 frames airborne, first-frame vy 4.73 px/f, gravity about 0.227 px/f² = 0x3A00). So Samus out-jumps Soma by about 19 px without Hi-Jump | VERIFIED |
| Walk | Soma 1.5 px/f (measured). Samus run cap 3.0 px/f (report 08) | VERIFIED / LIKELY |
| Morph ball, bombs | Morph through 16-24 px gaps. Bombs: damage via proxy, bomb jumps (physics are Samus's own), and breaking walls if the design allows | INFERRED |
| Wall jump | Needs vertical walls touched while spinning. 96% of Aria wall faces are 16-aligned, so they work after the re-grid | VERIFIED census |
| Ledge grab | Fusion grabs a block corner within 8 px. With exact surface queries any Aria ledge works. Before the re-grid, the 43% of ledges at y = 8 mod 16 mis-grab | VERIFIED census / INFERRED |
| Ladders | No Aria ladders. Aria "stairs" are 1:1 slopes (`/###/` in the room 0 map) that Samus simply walks | VERIFIED map |
| Speed booster | Needs long runways (rooms 2+ screens wide). Kills enemies via the contact proxy. No speed blocks | INFERRED |
| Shinespark | Vertical shafts (Clock Tower, Top Floor) become trivial. Stops at solid cells | INFERRED |
| Space jump / screw | Trivialise vertical gates (report 08) | Design |
| One-way platforms (bit 0 only) | `PASS_THROUGH_BOTTOM`: Samus jumps up through them and lands on top, as in Fusion | INFERRED |
| Water | Fusion underwater physics without Gravity. Aria's Undine and Skula gates map to Gravity (report 08) | Design |
| Conveyors / damage tiles (shape 2/3 + bit 2; flat + bit 2) | Conveyor: add Aria's conveyor push to x. Damage tiles: route to the `DamagePlayer` hook | ASSUMED (semantics from DSVEdit) |

---

## 5. Budgets

| Resource | Aria budget available | Samus needs | Tag |
|---|---|---|---|
| ROM | 1,764,888 B free from 0x086511E8 (report 13); more with 32 MiB | Code about 70-90 KB; assets up to about 310 KB (copied from Fusion at patch time); SFX tens of KB | VERIFIED free space; needs INFERRED |
| EWRAM | 0x02025554-0x0203FFFF has no static references (reports 10, 13). diamondsoul uses 0x0203F000-0x0203F7FF; this study's measurement build used 0x0203F800 | About 4 KB block at 0x02030000 | INFERRED free; **runtime watch needed** |
| IWRAM | None reliably free ("do not use", report 10) | 0. All Samus state goes to EWRAM: slower 16-bit bus, acceptable | INFERRED |
| OBJ VRAM | 16 slots of 64 tiles; Soma uses F (+E for the weapon) | 128 tiles body (B+F) + 48 tiles beams and missiles (A+E or 1 re-tiled slot) = 3-4 slots | VERIFIED layout / INFERRED need |
| OBJ palettes | Row 0 (player); rows 2, 3, 4, 5, 15 empty in room 0; rooms use A-D; souls 6-9 | 3 rows (Samus ×2, beams ×1) | VERIFIED room 0 only |
| OAM | 128 entries; 9 visible in room 0 | about 10-25 for Samus + 1-4 per projectile (≤ 16 projectiles) | VERIFIED room 0 / INFERRED |
| CPU | Main loop reaches its VBlank wait by scanline 7-42 in room 0: ≤ 81 lines idle, ≤ 110 walking (of 228). At least 118 lines ≈ 145k cycles spare | Samus + projectiles + adapter: not measured. Estimate 10-30k cycles, i.e. 8-25 lines | VERIFIED room 0 / ASSUMED need |
| VBlank DMA | ~68 lines | 4 KiB tiles + 64 B palette ≈ 2-3k cycles | INFERRED |

---

## 6. Staging

### 6.1 Smallest convincing prototype: "Samus stands, runs, jumps and shoots in Aria's first corridor"

Scope:
- mode 2 and 3-entry tables;
- `SamusAriaUpdate` running the real `SamusUpdatePhysics` + `SamusUpdateCollisionData` + `SamusUpdateGraphics`;
- clip bridge on a virtual 16 px grid; slots B+F; palette rows 0/2;
- OAM post-pass appended after `Sprite_Update`;
- proxy writes of +0x40/+0x44;
- beam projectiles drawn, with no damage;
- sounds silenced; HUD unchanged.

Success: a 60-second scripted run in the headless runner (walk right, jump, spin, morph, shoot) with no watchdog
fault, her feet on the floor within 1 px of y = 703, and a room transition through the right-hand door.

Effort: about 3-4 agent-weeks, including toolchain approval and setup (INFERRED).

### 6.2 Path to fully playable (order = riskiest first)

| Step | Content | Effort (agent-weeks) |
|---|---|---|
| 1 | Toolchain + standalone compile of `samus.c`/`projectile.c` with stubs; size and behaviour check against the original (S1) | 1 |
| 2 | Dummy-player spike: what Aria reads from slot 0 (S2) | 1 |
| 3 | Prototype 6.1 | 2-3 |
| 4 | Re-grid and exact surfaces, all slope classes, one-way, water, conveyors, damage tiles | 2-3 |
| 5 | Damage both ways: projectile proxies, `DamagePlayer` hook, body-attack proxy, ice freeze | 3-4 |
| 6 | Traits byte at 28 sites; pickups → Samus items; HUD; pause panel; save record; character swap | 3-4 |
| 7 | Morph, bombs, PB (screen flash on Aria BGs), speed booster, shinespark, screw tuned in real rooms; OBJ slot pressure in boss rooms | 2-3 |
| 8 | Sound port (Fusion SFX into Aria's song table) | 1-2 |
| 9 | Bosses, cutscenes and special-object audit; enemies that grab or read player state | 3-6 |
| | **Total** | **about 18-27 weeks (4-6 months)** |

---

## Experiments run

| # | What | Command or script | Result |
|---|---|---|---|
| E1 | Classify every `JuliusMode` loader | `node tools/spikes/samus-in-aria/juliusmode-sites.cjs <aria.gba> 9` → `build/samus-in-aria/juliusmode-sites.txt` | 33 loaders: 24 `!=0`, 4 `==1`, 1 index, 2 writes, 2 copies |
| E2 | Disassemble Aria's collision core | `rom-query.mjs dis 0x08001994 0x8D0` and `dis 0x08001800 0x194` → `collision-0x08001994.txt` | 8 px cells, 16 per 32 px block; slope rule; 16 px box bitmap; `GetCollisionData` returns the raw byte |
| E3 | Boot to control, read display, VRAM, OAM, palettes, collision layer, walk and jump trace | `node tools/spikes/samus-in-aria/aria-probe.mjs <aria.gba> build/samus-in-aria` (3.0 s wall, report ok, control at frame 4119) | DISPCNT 0x1F00 (2D); slot table; collision layer = layer-list entry 0 (`0x0811DB1C`), 2x3 screens, 63/384 non-uniform blocks; walk 1.5 px/f; jump apex 51.8 px |
| E4 | OAM detail at the control frame | `node tools/spikes/samus-in-aria/oam-detail.mjs <aria.gba> build/samus-in-aria` | Soma = 2 OBJs 64x32 at tiles 0x390/0x398, palette 0; 9 visible entries; empty palette rows 2, 3, 4, 5, 15 |
| E5 | Collision census over all rooms | `python3 -I tools/spikes/samus-in-aria/collision_census.py <aria.gba>` (1.0 s) → `collision-census.txt` | Table 4.2 |
| E6 | CPU headroom: measurement-only build that histograms `REG_VCOUNT` on entry to `Wait4Blank` 0x080D815C | `tools/spikes/samus-in-aria/vcount-hook.asm` (armips, run in `build/samus-in-aria/cpu`), then `node tools/spikes/samus-in-aria/vcount-probe.mjs build/samus-in-aria/cpu/aria-vcount.gba build/samus-in-aria` | Idle: wait reached at lines 8-13 (≤ 81 lines used); walk and jump: lines 7-42 (≤ 110 lines used). Room 0 only |
| E7 | Source reads (web) | `samus.c`, `projectile.c`, `clipdata.c`, `in_game.c`, `linker.ld` (metroidret/mf main), `sym/mf_u.sym` (biosp4rk/mf-zm-info) | Section 1 tables |

---

## Alternatives considered

| Alternative | Why not (now) |
|---|---|
| (b) Patch-time transplant of the original code | Legally cleanest, but every needed behaviour change (re-grid, slopes, Aria hazards) becomes a binary override. Kept as the D1 fallback, or mixed with (a) |
| (c) Reimplementation | Loses "real Fusion behaviour", which is goal 1's point; more total effort to reach a convincing feel |
| Take over Julius's slot (mode 1) | Saves about 1 hour; loses Julius; still needs the pickup and menu patches |
| Composite Samus into a 64x64 canvas in slot F, like Soma | Saves one OBJ slot. Costs a per-frame software blit, and speed echoes and the arm cannon layering break. Fallback only if slot pressure is proven |
| Virtual 16 px clipdata grid permanently | Mis-places Samus by 8 px on 43% of standable floors |
| Run Samus via a warm switch into the Fusion engine | Contradicts goal 1 (Samus inside Aria's castle with Aria's enemies) |
| Port Fusion's sprite collision (`SpriteUtilSamusAndSpriteCollision`) and build fake Fusion sprites for Aria enemies | Duplicates Aria's hit system and loses Aria's i-frames, damage numbers and drops. Proxies reuse them |

---

## Spikes, in order

| # | Name | Goal | Success criterion | Effort |
|---|---|---|---|---|
| S1 | Samus C builds standalone | With `arm-none-eabi-gcc` (needs lead approval to install), compile mf `samus.c` + `projectile.c` with a stub adapter, `-mthumb -O2`, linked at 0x08700000, RAM at 0x02030000 | Links; size ≤ 60 KB; the list of undefined symbols equals section 1.1 | 2-3 days |
| S2 | Dummy player | Mode 2 + 3-entry tables, with a minimal update that only moves slot 0 by the d-pad and writes +0x40/+0x44 | Camera follows; a door transition works; enemies target and hit it; a list of the slot-0 fields Aria reads (watch on slot 0) | 3-5 days |
| S3 | Unit and origin check | Put the real `SamusUpdatePhysics` on the S2 dummy, with the virtual 16 px grid | Feet at y 703 ± 1 px in room 0; jump apex about 70.75 px | 3-5 days |
| S4 | EWRAM free-range watch | Canary 0x02025554-0x0203EFFF during a long scripted run (several rooms, a boss, save/load) | No vanilla writes to the chosen 4 KB block | 1 day |
| S5 | OBJ slot and palette pressure | Log the slot table 0x02012FF0, palette rows and OAM in 5 busy rooms and 3 boss rooms; test whether Samus OAM pieces cross strip column 16 (for E+F re-tiling) | Peak free slots ≥ 3 with B+F reserved, or a proven re-tiling | 2 days |
| S6 | CPU in busy rooms | Run the E6 build in boss and crowd rooms | Peak lines used + Samus estimate < 200 | 1 day |
| S7 | Exact-surface re-grid | `AriaFloorY/CeilingY/WallX` + edited collision functions | Scripted runs over 1:1, 1:2 and 1:4 slopes and 8-mod-16 ledges: no float or sink above 1 px | 2-3 weeks |
| S8 | Projectile proxy | One beam proxy damages a Zombie via Aria's hit pass | HP falls, damage number shows, i-frames respected | 1 week |
| S9 | Ice and freeze | Can an Aria enemy be frozen and stood on? | Design answer | 3 days |

---

## Decisions needed from the lead

| # | Question | Options | Recommendation |
|---|---|---|---|
| D1 | May the patch carry machine code compiled from the MIT Fusion decomp (Samus's logic)? | (a) yes; (b) no: transplant from the user's ROM; mixed | (a). If no, then mixed (transplant plus our rewritten collision functions) |
| D2 | Install a C toolchain (`arm-none-eabi-gcc` and binutils) for the project? Nothing may be installed today | yes / no | Yes. The adapter needs C regardless of D1 |
| D3 | Samus's character id: new mode 2 (Julius kept) or replace Julius | mode 2 / replace | Mode 2 + traits byte |
| D4 | OBJ VRAM: reserve slots B+F (simple, breaks 4-slot run 8-11) or E+F with re-tiling | B+F / E+F | B+F for the prototype; decide after S5 |
| D5 | Damage scaling in both directions (Aria ATK → energy; beam damage → Aria HP) | Fixed scale / per-enemy table / difficulty setting | Fixed scale first; table later (with the gameplay panel) |
| D6 | Fidelity: keep Samus's real numbers (jump 70.75 px, run 3 px/f) in Aria rooms with logic gates, or tune | Real / tuned | Real, which goal 1 implies |

---

## Not checked

- Modern-gcc compilability and behavioural equivalence of mf `samus.c`/`projectile.c` (no compiler here).
- Whether Fusion sets 2D OBJ mapping in-game. `InitAndLoadGenerics` writes `DCNT_OBJ` without `DCNT_OBJ_1D`
  (VERIFIED). The in-game DISPCNT was not read in an emulator. The `VRAM_OBJ_ADDR_COORDS` usage implies 2D.
- The actual maximum strip lengths and OAM piece layout of Samus frames; the Samus body-tile data size (only an
  upper bound from sym ordering).
- The rest of `projectile.c` past 100k characters (bombs, power bomb, ice and diffusion handlers, hatch hits).
- Aria's sprite-list entry format (IWRAM 0x03000058), the DMA-queue API, the player-follow camera code, the HUD
  internals, and the hurtbox storage in the entity.
- What `GameState_InGame_Update`'s three mode tests, the 8 `GameMode` 0x020000A1 reads, and each cutscene
  actually do.
- OBJ slot, palette, OAM and CPU use outside the first room. All budget figures are a single, light room.
- Runtime EWRAM usage above 0x02025554 (static evidence only). The E6 build wrote 0x0203F800 for measurement
  only.
- Collision shapes 1, 5 and 6 (772 cells) and the 0xFF special value; conveyor and damage semantics.
- Fusion SFX playback on Aria's stock MP2K driver.
- The `fusionY = (ariaY+1)*4 - 1` origin formula (S3).
