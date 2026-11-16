# M4 Samus's whole arsenal in the castle

> **After the integration (2026-11-11, `m3-heroes.md` section 7).** Merged with samus-life and sound: her death ends a
> blast, effects and a waiting power bomb (`weapons.c` `sw_dying`), and the dead hurt nothing; the draw hook runs the
> blast's display before her death's screen; her sounds are no longer silent (the particle step's requests are
> played: the bomb's explosion sound was measured in the castle). The check builds on
> `crossings/links-statue-loop.json` (the demo's links of that time; the demo itself now crosses at Sector 1's
> elevator) and watches the missile's explosion for 48 frames. Her arsenal on the demo images themselves is in
> `heroes` and `heroes-mars`. The body-palette and slot A conflicts of section 8 are still open.

Stage 4 of the hero ports, piece "samus-weapons" (2026-11-11). The lead played `make demo-mars` and reported:

> Samus's weapons don't function in the castle except for the Beam. Screw attack appeared but with funky graphics,
> but didn't seem to deal damage. Bombs were corrupted and non effective, power bombs and missiles seemed unfireable

This page says what was measured, what caused each fault, what was repaired, how it is checked and what is still not
right. Unit `src/samus` (new file `weapons.c`, small hooks in `samus.c` marked "m4:"), check
`tools/emu_checks/samus_weapons.py`, scratch scripts `tools/spikes/samus-weapons/`, outputs under
`build/samus-weapons/` (git-ignored).

Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`. **Nothing ran on hardware.** Tags:
**VERIFIED** (measured or read in this session, the way is said), **INFERRED**, **ASSUMED**. Addresses are vanilla
(Fusion `AMTE`, Aria `A2CE`). "The station" is Fusion's world, "the castle" Aria's.

## 1. Result in one table

Base `mars-demo` (the seed gives her everything) unless said. "As on the station" means: the same keys, the same
image, the same session, Samus first on the station and then in castle room 03-23.

| Weapon | Before (the demo of 2026-11-11) | Now | How it is known |
|---|---|---|---|
| Missiles | R did nothing: B fired the beam, the count never moved | R arms, B fires: the missile appears on the same frame after B as on the station, same type (13, diffusion; 10, normal, on the vanilla base), same distance each frame (48, 8, 8, 8, 8, 12, 12 sub-pixels), count 9 to 8; trail and explosion drawn from Fusion's tiles in Fusion's colours; a missile hurt a zombie on the first try | VERIFIED: `samus-weapons-mars-demo`, `samus-weapons`; screenshots `castle-missile.png`, `hit-missile.png` |
| Bombs | laid, but drawn from Aria's own tiles in the beam's colours (seen as a few stray pixels); no explosion drawn; an enemy touching the laid bomb took the hit at once and removed it | the bomb's own four tiles and Fusion's palette row; stages on the station's frames (laid 0, fast spin 50, goes off 80); the green explosion drawn; a bomb jump of 42 px; the explosion (and only it) hurts enemies within 16 px | VERIFIED: the checks; `castle-bomb.png`, `castle-bomb-explosion.png`, `hit-bomb.png` |
| Power bombs | could not be laid (R): a plain bomb came out | laid with R held and B in the ball, count 9 to 8, its own three tiles; the blast starts 140 frames after it is laid, as Fusion's, lasts 125 frames (Fusion's: 127), hurts every enemy in Fusion's box once (three zombies in the run), and brightens the whole picture while it lasts | VERIFIED: the checks; `castle-pb-laid.png`, `castle-pb-blast.png`, `hit-power-bomb.png` |
| Screw Attack | the pose was reached; its effect and her arm cannon were drawn from stale tiles in the beam's colours; contact did nothing to the enemy | the arm cannon strips in VRAM are the ones Fusion's own graphics record names, on every frame of the pose, and her second palette row is Fusion's; contact hurt a zombie (4 contacts in one jump) and she took no hit during the pose | VERIFIED: the checks; `castle-screw.png`, `hit-screw.png`. The "she is not hurt" half rests on few events: section 8 |
| Charge beam | the charged shot flew; no glow; the flare was invisible and its loader wrote into an Aria enemy slot's tiles | the charging glow, the charged shot (type 8) and its flare (type 15) as on the station; Aria's tiles are put back | VERIFIED for the types and the tiles: the checks; `castle-charged.png`; glow looked at in `build/samus-weapons/repaired/m-castle.png` |
| The beam itself | worked | unchanged; its colours 5-15 are now Fusion's (they were Aria's row 2); a shot hurt a zombie (type 3 on `mars-demo`, type 0 on vanilla) | VERIFIED (tiles and row equal to the station's; the checks) |
| Speed Booster, shinespark | not tried | the same contact rule applies by Fusion's own test (pose 36, or the boost counter running) | INFERRED from the code; **not run**; whether a castle room is long enough to boost was not measured |
| Wide, wave, ice shots one by one; super and ice missiles; the charged diffusion missile | not tried | same code path as the types that were run | INFERRED; **not run**. The seed's beam shows as type 3 with its three parts; the vanilla run uses the plain beam (type 0) |
| Ice (beam or missile) | | damage only, no freezing | as the brief allows |

The native heroes are untouched: section 7.

## 2. The faults reproduced (the image as it was)

Image: `build/stage4-baseline/aria-of-fusion-demo-mars.gba` (SHA-1 8ce5122b...). Script
`tools/spikes/samus-weapons/repro.py --tag baseline`: New as Samus, each weapon on the station, LEFT through the tube,
each weapon in 03-23. VERIFIED, all of it:

- Fusion's `gButtonAssignments` (0x03001450): `0100 0200 0400 0800` on the station (R arms, L aims), **all zero**
  in her swap buffer in the castle.
- "Missile" (R, then R+B): the station fires type 13 and the count goes 10 to 9; the castle fires type 3 (the beam),
  highlighted weapon 0, count unchanged.
- "Power bomb" (R+B in the ball): the station lays type 17, count 10 to 9, `gCurrentPowerBomb` runs; the castle lays
  type 16 (a plain bomb), count unchanged, no blast.
- Bomb: both worlds lay type 16 with the same stages, and she is thrown up in both.
- Screw Attack: pose 30 in both.
- Screenshots looked at (`build/samus-weapons/baseline/m-station.png`, `m-castle.png`, montages of the single
  shots): the station shows the missile, the glow, the charged shot with its crescent flare, the bomb, its green
  explosion, the power bomb, Fusion's blast and the Screw Attack; the castle shows beam shots where the missile should
  be, no glow, no flare, nothing recognisable where the bomb is, nothing at its explosion, nothing for the power
  bomb, and for the Screw Attack a pink and yellow blob. Her standing arm cannon is a green smear.

## 3. Causes

1. **The keys.** `SamusInit` does not set `gButtonAssignments`; Fusion sets them elsewhere, and her buffer starts
   zeroed. Without `armMissiles` no missile and no power bomb can be armed (mf `SamusUpdateHighlightedWeaponsAndCharge`).
   VERIFIED (measured; the mutation `no-buttons` brings the fault back). `port-samus-moves.md` had found this in the
   prototype ("the unit should set them itself"); the unit never did.
2. **Tiles and colours of everything that is not a beam or a missile.** Bombs, power bombs and every effect are on
   Fusion's common sprite sheet (OBJ tiles 0x40-0x1FF, `sCommonSpritesGfx`, ROM 0x083E419C) in Fusion's OBJ rows 3
   and 4 (`sCommonSpritesPal`, ROM 0x083E40DC). The unit mapped any tile above 0x7F as `tile - 0x80 + 0x340` modulo
   0x400, so a bomb (Fusion tile 0x14E) landed on Aria tile 0x00E, and any palette row but 0 became her beam row.
   VERIFIED (read in `samus.c`; tiles measured with `oam_census.py` on the station).
3. **No particle step.** Explosions, trails, hit sparks and the charging glow are Fusion particles. The projectile code
   created them in her table; nothing ran `ParticleUpdate`, so none was ever drawn. VERIFIED (the mutation
   `no-particles`).
4. **The arm cannon strips.** The draw hook read them at `gSamusGraphicsInfo` +0x30/+0x34 and +0x38/+0x3C. The
   fields are +0x2C/+0x30 and +0x34/+0x38 (mf `struct SamusGraphicsInfo`): what was read was a length and the next
   pointer, so the strips were never copied. The Screw Attack's effect is an arm cannon strip. And Fusion's OBJ row 1
   (arm cannon, Screw Attack, Speed Booster colours) was never loaded. VERIFIED (the strips in VRAM now equal the
   bytes at the pointers of Fusion's record on every compared frame, on the station as a control and in the castle;
   the mutation `old-cannon` breaks it).
5. **The hit step** treated every projectile alike: point against an assumed box, then remove. So a laid bomb hit and
   vanished, nothing reached further than a point, and there was no rule for a blast or for contact. VERIFIED (read;
   the mutation `old-hits`).
6. **Fusion's own blast would have run inside Aria** once a power bomb could be laid: `PowerBombExplosionBegin`
   copies 1 KiB of palette RAM to EWRAM 0x02035400, installs the haze code and takes the blend registers.
   INFERRED from mf `power_bomb_explosion.c`; never let run.
7. **The flare.** `ProjectileFlareLoadGraphics` DMAs 16 tiles to OBJ tiles 0x94-0x9B and 0xB4-0xBB on five of the
   flare's ten frames. In Aria those are tiles of slot 5 (an enemy slot in most rooms: section 5). VERIFIED (the
   window tiles traced frame by frame with `dbg_flare.py`); the damage to an enemy's picture was not looked for.

## 4. The repair

All in `src/samus/weapons.c`; `samus.c` only calls it. No new patch of either game's bytes.

**Keys.** `sw_init` (after `SamusInit` and her record): `armMissiles` = R, `diagonalAim` = L. SELECT and START are
not given to Fusion: Aria owns them.

**Tiles.** Unchanged: her body, Fusion tiles 0x00-0x7F, at Aria 0x380+; Fusion 0x80-0xBF (beam, flare, missile) at
0x340+. New: an OAM entry on the common sheet (Fusion 0xC0-0x1FF) is split into one 8x8 entry per tile, and each
tile is copied from the ROM's sheet (read at run time) into one of **32 cells: Aria tiles 0x3D0-0x3DF and
0x3F0-0x3FF**. Those are inside her own window: they stand where Fusion keeps its HUD (Fusion tiles 0x50-0x5F,
0x70-0x7F), which her body and arm cannon strips never write (the strips end at 0x4F and 0x6F: mf lengths, at most
0x200 bytes each). So bombs and effects take **no new Aria tile**. The cells are assigned afresh and copied every
frame she is drawn. At most 48 of her entries reach Aria's OAM; more are dropped and counted (W+0x2E; 0 on every
frame of the 03-23 probes: the check asserts it).

**Palette rows.** Fusion row 0 to Aria row 6 (as before, not this piece's), **row 1 to 5** (from her own
`gSamusPalette`), row 2 to 15 (as before; its colours 5-15 now come from Fusion's sheet palette instead of Aria's
row 2), **row 3 to 2 and row 4 to 3** (from the ROM). Section 5 says why rows 2, 3 and 5.

**The projectile step** (`sw_projectile_update`, inside her swap, in Fusion's order): Fusion's `ProjectileUpdate`,
then Fusion's `ParticleUpdate` (0x08073000, found by its call of `EscapeUpdate` and read in disassembly). What that
reaches was read in mf: the handlers call `SoundPlay` and `SoundStop` (both gated by the unit already), the screen
shake start (its four variables are inside her swap window) and `EscapeUpdate` (returns at once on her zeroed event
counter). One handler, the charged diffusion missile's explosion, calls a music routine (`SoundPlay_3b1c`) whose
state is outside her window: that effect (12) is turned into the plain diffusion explosion (11) before the step.
Around `ProjectileUpdate`, while a flare is alive, Aria's 16 tiles are saved, the loaded ones copied to her window,
Aria's put back. The step is skipped as before while nothing of hers is alive; "alive" now counts particles, the
missile charge and a blast.

**The power bomb.** On the frame Fusion would start its explosion (type 17, fast spin, timer 1) the unit ends the
projectile and starts its own blast, with Fusion's timing as measured on the station (`pb_timeline.py`): the axis
grows by 3 a frame from 4 to 159, holds 4 frames, shrinks by 3 a frame, then 18 frames of ending;
`gCurrentPowerBomb.animationState` is held at 3 meanwhile, which is Fusion's own "one at a time" test. The blast's
box is Fusion's (measured: axis x 7.6 sub-pixels each way across, x 3.8 up and down); every enemy in it is hit once
per blast.

**What of Fusion's blast is shown, exactly.** Fusion darkens the backgrounds and opens a growing ellipse of normal
picture with a yellow tint, through window registers rewritten every scanline by its haze code, and shakes the
screen. In the castle: **the four backgrounds and the backdrop are brightened** through BLDCNT (0x00AF) and BLDY,
rising with the blast to 12/16 and falling as it shrinks; sprites keep their colours. **Not shown: the ellipse, its
edge, the tint, the shake.** Aria's BLDCNT is read when the blast takes the registers and written back when the blast
ends or when her update stops under it (a menu, a door, her death); BLDY cannot be read and goes back to 0. A room
that blends layers in play loses that for the two seconds of a blast: not sampled.

**The hit step** (`sw_hit_pass`, after the swap), per projectile type, through the enemy's own handler and the
weapon scale (17 when this was written; the lead set it to 3 on 2026-11-13, `m5-samus-castle.md` 7):

| What | Rule | Fusion's figure (mf `constants/projectile.h`) |
|---|---|---|
| Beam shots (0-4), charged (5-9) | point against the enemy's box; the shot ends, except plasma (3, 8), which goes through; Fusion's hit spark is put in her particle table | 2, 2, 3, 3, 3; 10, 10, 15, 9, 9; with the ice beam the wave shot is 6, charged 12 |
| Flare (15) | a 16 px box while it lives | 6 normal, 9 wide, 12 plasma, 15 wave |
| Missiles (10-14) | point against the box; the missile ends in Fusion's explosion for its type | 10, 30, 40, 45, 45 |
| Diffusion flake (18) | Fusion's flake rule since 2026-11-15 (`m7-samus-freeze.md`): only an unfrozen enemy that can be frozen, never ended by a hit | 1 (mf `ProjectileDiffusionFlakeDealDamage`, read, VERIFIED; it was 10, the earlier unit's figure, ASSUMED) |
| Bomb (16) | only on the frame it goes off (Fusion's own flag), every enemy within 16 px | 8 |
| Power bomb (17) | nothing; the blast above | 50 |
| Contact in a damaging pose | mf `SpriteUtilCheckSamusDamagingPose`: pose 30 (Screw Attack), 36 (shinespark), or the Speed Booster counter; the enemy is hit and Aria's invulnerability counter of the player (slot 0 +0x1E) is held at 2 | Fusion kills outright; here 50 (section 6) |

An enemy is skipped while its flash counter runs (8 frames), as before. Its box is still the unit's ASSUMED one (16 px
wide, 32 px up). On the MARS bases the figures are vanilla Fusion's: MARS rewrites much of the projectile code
(4,599 bytes of 16 KiB differ) and its own damage rules were **not read**.

RAM: the weapons block, EWRAM 0x0203DD00-0x0203DFFF (counters, the blast, the 32 cell tags, her split OAM list of
48 entries), above the unit's other buffers (which end at 0x0203DC60); ASSUMED free like them. The flare's 512 bytes
use the unit's existing save area 0x0203D400, idle after her graphics are loaded.

## 5. What is taken from Aria's sprite space, and what Aria uses

Survey `tools/spikes/samus-weapons/aria_obj_survey.py`: an Aria-only image, **Soma** playing (so: what the castle
itself needs), 15 rooms of sectors 0 to 10 reached by Aria's room-change request, sampled walking, attacking and
under the pause menu. VERIFIED for these rooms; every other room ASSUMED.

| | Measured |
|---|---|
| OBJ palette rows holding colours | 0, 1, 6, 7, 8-12 everywhere; 13 in seven rooms and under the menu; 14 everywhere |
| Rows Aria's OAM uses | 0 (Soma), 1 (his weapon), 7 (HUD), 10, 11, 12 often; **6 in five rooms** (00-05, 01-02, 05-03, 07-03, 08-02); 4 in two (a one-colour row); 8, 9 in one; 13 in one and under the menu |
| Rows never holding more than one colour and never used | **2, 3, 5, 15** |
| Tile slots in use (16 slots of 64 tiles, table 0x02012FF0) | 0-7 nearly everywhere; 8, 9 in four rooms; **10 and 11 (A, B) in 08-02**; **14 (E) and 15 (F) whenever Soma attacks: E is his weapon's slot**, F his body's |

What this piece takes: rows 2, 3 and 5 (free in all 15 rooms and under the menu), no tile outside her window.

What the unit took before and still takes, **for the integrator and the lead**:

- **Row 6 is not free.** Her body's palette goes there (`DRAW_PAL`, not this piece's), and Aria draws something with
  row 6 in five of the fifteen rooms. Whatever it is takes her colours there. The same class of fault as the HP
  digits of row 7. Not changed here: her body is another builder's, and no fourth free row is left (2, 3, 5, 15 are
  now all hers). Rows 0 and 1 are Soma's own and idle while she plays: the natural home for her rows 0 and 1, if
  the pause screen (which uses row 0) is settled with them.
- **Her shot window 0x340-0x37F** is the lower half of slots A and E. E is Soma's weapon slot, idle while she plays.
  A is a room slot: in 08-02 the room uses it, and her shots and that enemy share tiles there. Slot B (her body) is
  claimed "when free"; in 08-02 it is not free. Unchanged.

## 6. Choices the lead may want to overrule

1. **Contact damage 50** (x 17 = 850 a contact, at most one per 8 frames an enemy). Fusion's Screw Attack kills
   anything weak to it outright and does nothing to bosses; Aria has no such list. 50 is Fusion's largest single
   figure (the power bomb's). It kills ordinary enemies at once and would also grind down a boss.
2. **The power bomb's picture**: a brightened screen, not Fusion's ellipse (section 4).
3. **L and R are hers in the castle** (aim, arm). Aria's own uses of L and R belong to Soma's update, which does not
   run while she plays.
4. **Her sprites take Soma's priority**, all of them, as before. So Aria's foreground hides them where it would hide
   him: in 03-23 the railing covers the lowest beam part and half a bomb (seen in the screenshots). Fusion draws its
   effects in front of everything.
5. **The charged diffusion missile's explosion is the plain one** (its sound call cannot run in the castle).
6. The scale and the enemy box were the unit's earlier provisional ones, untouched here; the lead set the scale to
   3 on 2026-11-13 (`m5-samus-castle.md` 7), so the figures above, taken at 17, are that many times too large. On a
   MARS base the per-projectile damages in the table below are not used either: MARS's own routines give them
   (`m5-samus-castle.md` 8).

## 7. Checks

`python3 tools/test_emu.py samus-weapons samus-weapons-mars-demo` (about 15 s each; one tracer session each).

| Check | What it compares with what |
|---|---|
| `samus-weapons-mars-demo` | the image `make demo-mars` builds. The same keys on the station and in 03-23: missile (frames to appear, type, distance per frame, count, highlighted weapon), charged shot (types), bomb (the frame of each stage; the jump), power bomb (frame laid, count, frames to the blast, its length within 4 frames, the picture brighter during it and back after), Screw Attack (pose; arm cannon strips against Fusion's own record, in both worlds; row 1). Every tile of every sprite of hers that is not her body, read from hardware OAM and VRAM in the castle as it is drawn, against the bytes of the same Fusion tile in the station's VRAM and the colours of the station's row; the bomb's and power bomb's own tiles must be among them. Then corridor 00-00's zombies: a missile, a bomb, a blast and a Screw Attack contact must each go through the hit step, the missile's explosion must draw the station's explosion tiles, and no hit may land on her in the pose. Ownership of every chip store |
| `samus-weapons` | the same on the vanilla base, with the kit written into Fusion's equipment on the station (New gives nothing there). The station's missile tiles are not compared (Fusion loads them at a room load, which a written kit does not get), and there is no charge beam, so that probe is a plain shot in both worlds |

Results (2026-11-11, `build/samus-weapons/test/`): both PASS. Drawn tiles castle/station: missile 16/30 in 03-23
(the station's missile bursts on the hatch beside her; in 03-23 it flies out of sight, so its 14 explosion tiles are
compared among the zombies instead), charge 55/53, bomb 18/18, power bomb 3/3. Speed: through the 936 frames of
the 03-23 probes Aria's frame counter advanced 936 (asserted). Her update's largest cost: 112 scanlines in 03-23
and 120 among the zombies on `mars-demo` (89 and 115 on vanilla); the draw hook's OAM placement at most 16
(recorded in the summary, not asserted). 228 scanlines are a frame.

Mutations, `AOF_WEAPONS_MUTATE=<name>` on `samus-weapons-mars-demo` (`build/samus-weapons/mut-<name>/`), each
VERIFIED to fail:

| Mutation | What it breaks | Assertions that fail |
|---|---|---|
| `no-buttons` | her button assignments zeroed in the castle: the lead's fault | 10: no missile, count and highlight wrong, no power bomb, no blast, no brightening, power bomb tiles absent, no missile or blast hit, no explosion |
| `no-split` | common-sheet tiles not brought to Aria | 7: bomb and power bomb not drawn at all, 18 charge tiles and the explosion missing |
| `no-particles` | Fusion's particle step not run | 3: the glow, the bomb's explosion, the missile's explosion missing |
| `no-blast` | bombs and blasts do not hit | 2 |
| `no-contact` | no contact hit, no protection | 2: no contact hurt an enemy in 30 jumps; she was hurt in the pose (once in 903 frames of it: section 8) |
| `old-cannon` | the arm cannon strips from the old fields | 1: the strips are not Fusion's |
| `old-hits` | the hit step as it was | 7: no beam, missile, bomb, blast or contact counted, she was hurt in the pose (twice in 937 frames), no explosion at the hit |

### 7.1 Screenshots looked at

All with the Read tool, as montages made by `tools/spikes/samus-weapons/montage.py`:

- `build/samus-weapons/baseline/m-station.png`, `m-castle.png` (the demo as it was): section 2.
- `build/samus-weapons/repaired/m-castle.png` and `m-dbg.png` (the tree as it is, 03-23, beside the station at the
  same moment of a charged shot): her arm cannon is drawn; the missile with its trail; the glow at the cannon while
  charging; the charged shot's three bars with the blue flare in front of her (smaller than the station's at that
  instant: the castle's picture is one frame behind); the bomb beside the ball; the whole picture whitened in the
  blast; the Screw Attack's pink and yellow figure with its cyan sparks. The lowest bar of every beam and half the
  bomb are behind 03-23's railing (section 6, item 4): on the first look this passed for garbage.
- `build/samus-weapons/test/samus-weapons-mars-demo/m-castle.png`, `m-station.png` (the check's own shots): the
  same in the castle; the bomb's green ring under the thrown ball, as the station's; Fusion's blast on the station
  (a dark picture with a lit ellipse) against the castle's brightened picture; in corridor 00-00 a diffusion
  explosion (a ring of blue dots) on a zombie in front of her, and a bomb's green ring among two zombies, one
  bleeding, with Aria's enemy name box reading "Zombie". Aria's HP box reads 198 (her 99 energy doubled) and 320
  there: the HUD is another builder's.

- `m-hits.png` there (`hit-power-bomb.png`, `hit-screw.png`): the ball beside two zombies struck by the blast, one
  falling apart, the name box "Zombie"; and her Screw Attack figure in the air over zombies burning in Aria's own
  death flames, a bat at the right.

After the change: `make test-unit` 164 OK; `make guards` every guard ok on every base; the whole emulator suite:
section 9. The whole suite was **not** run before the change in this copy (the tree was the integration commit,
whose suite passed when it was made).

## 8. Not done, not verified, still wrong

- **Not run**: Speed Booster and shinespark contact; wide, wave and ice shots one by one; super and ice missiles; the
  charged diffusion missile; bosses and enemies of several parts (only zombies were hit); anything on the bare
  `mars` base (only `vanilla` and `mars-demo`; `mars-demo` is "like" `mars`).
- **"She is not hurt in the Screw Attack" rests on few events.** With the protection off she spun through the
  zombies for about 900 frames of the pose and was hit in it once (`no-contact`) or twice (`old-hits`); in an
  earlier run of the same mutation, with other timing, not at all. So Aria's zombies seldom hit her in mid-spin
  even unprotected (why was not found), and the assertion "no hit in the pose" passes on 33 frames of the pose in
  the unmutated run. The protection is the unit's use of Aria's own invulnerability counter; that it holds against
  every enemy and every enemy shot is INFERRED.
- **Frame cost**: her update now costs up to 112-120 scanlines of 228 in the runs (it was 84 while shooting), with
  interrupts off for most of it; 03-23 held full speed through the probes. Busy rooms were not measured. The cell
  copies (32 bytes each, at most 32) and six palette copies are added in VBlank; the draw hook's time in VBlank was
  not measured, only its OAM placement (at most 16 scanlines).
- The flare: Aria's 16 tiles are overwritten and put back inside one update, five times per charged shot. An Aria
  sprite drawn from them on the scanlines in between would flicker for one frame: not seen, not looked for.
- A blast goes on at its room coordinates if she walks through a door during it (her projectiles do the same).
- Ice does not freeze. The wave beam passing walls is Fusion's own code and was not checked in the castle.
- Fusion's screen shake (missile explosions, the blast) is not shown.
- The enemy box is ASSUMED; the scale and the MARS damage rules as in section 4.
- Her sounds: untouched (another builder's); every Fusion sound call this piece can reach is one of the two gated
  wrappers.
- Her tile and palette conflicts with Aria that this piece did not create: section 5.

## 9. The earlier checks

`python3 tools/test_emu.py --jobs 3 --out build/test-all` on the final source of `src/samus` (2026-11-11): **88 of
88 PASS**, none skipped (the 86 earlier checks and the two new ones). VERIFIED. Among them the comparison checks
that prove the native heroes untouched (`samus-native-soma`, `samus-native-fusion`, `-mars`, `-mars-demo`,
`soma-native`, `soma-native-mars`) and the unit's own (`samus-in-aria*`, `samus-in-aria-edges*`, `samus-soma-flag`,
`heroes`, `heroes-mars`). The check file was extended after that run (the beam hit, the speed and room assertions);
only the two new checks and the seven mutations were run again after it.

## 10. For the merge, and what other documents should say

- Files: new `src/samus/weapons.c`, `tools/emu_checks/samus_weapons.py`, `tools/spikes/samus-weapons/`, this page.
  Edited: `src/samus/samus.c` (ten small places, each marked "m4:": the declarations before `PROJ_SAVE`,
  `load_proj_gfx`, the init block after `her_fresh`, the "alive" test, the call of `ProjectileUpdate`, the call of
  the hit step, `her_entry`'s two mapping lines, the top of `sm_aria_draw`, its two arm cannon `gfx_part` calls, and
  its palette and OAM lines), `src/samus/symbols.txt` (one block of three Fusion lines at the end). No change to
  `patches.json`, `hook.s`, `src/aria`, `src/fusion`, the kernel, the Makefile or `layout.json`.
- `her_entry` no longer chooses tiles and rows itself: `sw_attr2` does. A builder who changed `DRAW_PAL`, `PROJ_PAL`
  or the tile bases in `samus.c` must change `PAL_BODY`, `SAMUS_PROJ_PAL`, `DRAW_TILE` and `PROJ_TILE` in `weapons.c`
  too. `SAMUS_PROJ_PAL` is still honoured (the `heroes` mutation `proj-pal-7`).
- `sm_aria_draw` now returns in two steps (unit enabled; she is the player and was updated), with
  `sw_blast_display` between them. A builder who changed that first test must keep the call.
- OBJ palette rows 2, 3 and 5 and Aria tiles 0x3D0-0x3DF, 0x3F0-0x3FF are now hers; EWRAM 0x0203DD00-0x0203DFFF is
  the weapons block. The HUD builder must not take those.
- Test switches added: CTL+0x40 bit5 (old arm cannon fields), bit6 (old hit step); W+0x2F bits 0-3.
- `README.md`, `m3-heroes.md` 5, `m3-samus-in-aria.md` 4 and 7: her missiles, bombs, power bombs, Screw Attack and
  charged shot now work in the castle, with the limits of section 8; "pickups, HUD, death, sound" are other pieces.
- `CLAUDE.md`, `tools/README.md`: two more emulator checks (`samus-weapons`, `samus-weapons-mars-demo`).
- `docs/README.md`: index this page.
- `port-samus-moves.md` "Tiles 0x340-0x37F and palette row 7 are ASSUMED free": section 5 here is the measurement.

## 11. Independent verification (2026-11-11, after the integration)

A verifier who built none of this played Samus on the images `make demo-mars` and `make demo` build (rebuilt in its
own folder: SHA-1 088c98c6... and b22e2818..., the integration's), from New through the real crossing into the
castle, with real keys, and looked at the screen. Where a room had to be reached quickly it was reached by Aria's own
room-change request after the real crossing (a stand-in for the walk; said where used). Everything ran in mGBA 0.10.5
with its HLE BIOS through `tools/sram_trace.py`. **Nothing on hardware, nothing listened to.** Probe scripts and
outputs: `build/verify-samus/` (git-ignored; `vlib.py` and `p01`..`p21`). "Judged by Aria's own RAM" means the enemy's
HP word, the entity gone and Soma's EXP word, not the unit's counters (the unit's own hit counters are what
`samus-weapons` judges by: section 7).

### 11.1 The lead's faults, measured again

| The lead's words | On the image of before stage 4 | On the integration's image |
|---|---|---|
| "missiles seemed unfireable" | R+B fires the beam (type 3), count 9 to 9, button assignments all zero. VERIFIED (`p01_baseline.py`; picture looked at) | R+B fires a diffusion missile, 10 to 9, the HUD's count follows; in 00-03 seven zombies killed with 12 missiles (EXP 0 to 7). VERIFIED (`p02`, `p06`; judged by Aria's own RAM) |
| "power bombs ... unfireable" | a plain bomb (type 16) comes out, count 10 to 10 | laid, 10 to 9, the blast brightens the picture and gives it back; one blast killed the zombies in reach (EXP 0 to 2; 0 to 4 on the vanilla base). VERIFIED |
| "Bombs were corrupted and non effective" | a round blob in the beam's colours, no explosion drawn, no zombie HP lost in 8 bombs | the station's bomb and green ring, the bomb jump; 2 zombies killed by bombs in 600 frames. VERIFIED |
| "Screw attack ... funky graphics ... didn't seem to deal damage" | a pink and yellow blob | the same frames as on the station side by side (`build/verify-samus/arsenal-mars/z-3.png`, looked at); a zombie burning under it, mermen killed by contact on the demo's own route through 00-05 (EXP 0 to 12 while crossing the pool with spin jumps). VERIFIED |
| the Beam | worked | works; six zombies killed in 600 frames (the seed's beam); seven with the plain beam on the vanilla base. VERIFIED |

Also VERIFIED on the integration's image, each by its own session (script named):
- **Drawn as on the station**, side by side at the same moments in 1/41 and 00-04: stand, beam, missile, charging,
  charged shot, diagonal and upward shots, crouch, ball, bomb, its explosion, the blast, the spin jump, a shot
  downwards in the air (`p02_arsenal_look.py`, 23 pairs looked at). Differences seen: the castle's foreground hides
  what it would hide of Soma (in 00-04 the railing covers the ball, the bombs and the lowest beam part; the upper wall
  swallows shots fired upwards), and the blast is the brightened picture of section 4.
- **Her death** by a zombie's hit in the scrolling room 00-03, in mid-air, under water in 00-05's pool, right after a
  door, and during a blast: each time only her on black (359 lit pixels), then unsuited on white, slot 0 hers, the
  restore at the statue with the save's 99, 10 and 10, lit again 257 frames after the death began, no rule of
  `adventure_play` broken (`p15_deaths.py`; six frames looked at).
- **Statue**: energy 50 to 99, missiles 3 to 10, power bombs 2 to 10, the record on the chip the same; Soma's kept
  HP and MP 320 and 80 untouched; gold in his block kept (`p14_life.py`).
- **Pause screen**: the status page and SOUL SET, EQUIP, ITEM USE, ABILITY and the SLEEP message opened and closed
  (looked at: SAMUS, HP 99/99, MP 10/10, PB 10/10, no portrait; the other pages are Soma's things, clean). Nothing of
  his block or her kit changes. **A Potion used from ITEM USE** (the potion poked into his bag) took her energy from
  40 to 99 and the count from 2 to 1. Opened during a blast the pause screen is not brightened and the blast goes on
  afterwards (`p16_edges.py`).
- **What she collects**: every kill's EXP goes to Soma's block. **A real level-up** (his EXP poked to 83, then a real
  kill): level 2, his kept maxima 320 to 332 and 80 to 85, her energy and missile maxima unchanged
  (`p20_candle_level.py`). Not collected by anyone still: a heart, gold, an item, a soul (see 11.3, item 4).
- **Doors and crossings**: a missile and a blast through a door (the blast finishes in the next room and killed a bat
  there); a blast and a missile in 00-04, then out of its left door: the station's picture is normal, her counts 9
  and 9 are there, Fusion's own power bomb state is clean, and back up the castle is as it was (`p17`).
- **Soma as the castle's hero is not changed by the repairs below**: 1,635 frames of keys (walk, swing, jump, red
  soul, the pause screen and a page of it), Aria's EWRAM 0x02000000-0x02013FFF, OAM and palette RAM hashed every ten
  frames: all 163 samples equal between the integration's image and the repaired one, on both bases (`p19`). That he
  plays as in an image without the hero units is `samus-native-soma`, `soma-native*` and `hero-sound-native*`
  (re-run: pass).

### 11.2 Two faults found and repaired

**1. A garbled figure at the first door after the crossing (repaired).** Walking from 00-04 into 00-05 (the demo's
own route), Aria holds its hero while the wooden door opens: flags word 0x0200042C = 0x181, slot 0's update is not
called, for 188 frames. Aria's sprite pass goes on emitting Soma's own entries for slot 0, and the unit replaced them
only on frames her update ran. So for three seconds a 64 x 64 figure in Soma's colours, drawn from HER tiles, stood at
the door (`build/verify-samus/banner-mars-samus/zoom.png` beside `banner-mars-soma/zoom.png`, where Soma stands
there; both looked at). The same happens at any hold of Aria's (seen again arriving in 00-02 from below), and for one
frame at the first lit frame after every door. It is older than stage 4 (the image of before shows it too); the new
demo world put it on the route. VERIFIED (`p04_banner.py`, `p05_doorwait.py`, `p10_freeze.py`).
Repair, `src/samus/samus.c` `sm_aria_draw`: when her update did not run, Soma's entries are looked for in Aria's OAM
shadow; while Aria is in play in the room her list was built in (and she is alive) her last list takes their place
again, as on a frame of hers (the vanilla game draws its hero standing through the hold); otherwise they are not
shown. New RAM: CTL+0xC4 (the room her list was built in), CTL+0xC8 (frames drawn this way); test switch CTL+0xBB
bit 3. After it she stands at the door through the hold (`build/verify-samus/doorwait-mars/z.png`, looked at).

**2. The castle at half speed under her fire (reduced, NOT repaired).** Measured as Aria's own frame counter against
emulated frames, with the same keys (`p07_speed.py`, `p08_cost_series.py`), three zombies in 00-03:

| | before stage 4 | as stage 4 was merged | with the repair |
|---|---|---|---|
| standing, walking | 100 % | 100 % | 100 % |
| beam every 30 frames | 96 % | 51 % | 53 % |
| beam every 15 frames | 92 % | 50 % | 50 % |
| "missile" every 27 frames (before stage 4 a beam shot) | 98 % | 51 % | 54 % |
| a charged shot every 100 frames | 98 % | 52 % | 50 % |
| in 00-05 (bats, mermen; the demo's route): beam every 15 / every 8 / missiles / charge | 100 / 100 / 100 / 100 % | 52 / 50 / 65 / 84 % | 97 / 78 / 63 / 91 % |
| walking through 00-06 (five skeletons), no shot | 95 to 99 % | 70 to 85 % | 70 to 85 % |

Soma in the same rooms: 100 %. So whenever a shot or one of its effects is alive among a few enemies the castle
runs in slow motion, and a room of five skeletons slows down under her feet. VERIFIED. Where the frame goes, in
scanlines of 228, as merged (the unit's own counters, and one added to the draw hook, CTL+0xCC/0xCD): her update 60
at rest, 100 with three beam parts alive, 157 with nine and their effects (the hit pass 45: it walked all 46 entity
slots again for every projectile; Fusion's ProjectileUpdate about 30 to 50, and it was run for as long as any effect
lived); the draw hook 11 at rest and **34 while a common-sheet effect is drawn** (each such entry is split into 8 x 8
entries: about 40 entries of hers instead of 8); and the HUD's two counts, which by themselves take the walk
through 00-06 from 170 to 180 frames in 180 down to 147 to 153 (measured by taking the counts away with a poke:
`p18_walk06.py`; making their digits only when a count changes did not help, so the cost is in drawing them).
Repair, `src/samus/weapons.c` (and two lines of `samus.c`): the hit pass gathers the room's live enemies once a frame
and only when something of hers can hit; Fusion's ProjectileUpdate and its two draw calls run only while a projectile
is alive, asked for or charging (the unit's rule before stage 4), the particle step and the blast alone otherwise.
Her update with nine parts alive: 157 to 118 scanlines; with only effects left: 88 to 68. Test switch: weapons block
+0x2F bit 4 (both as merged). **This is not enough**: the table's last column. What is left is the draw hook's 34
scanlines under effects, the two HUD counts, and Fusion's own projectile code; it needs a pass of its own (the
split into 8 x 8 entries, where the counts are drawn, what is swapped every frame: 35 scanlines go to the swap alone).

Check for both: `samus-events`, `samus-events-mars-demo` (`tools/emu_checks/samus_events.py`), on the demo images,
walked from New. A: no entry of Soma's on any lit frame from the crossing to the end of the hold, and she is drawn on
every frame of the hold (at least 60 frames of hold must be met). B: her update's mean cost firing the beam every 8
frames, as the unit is against the test switch, must differ by 10 scanlines or more with the seed's beam (measured
30.6); the speed is recorded and not judged. VERIFIED: both pass on the repaired tree; on the image as stage 4 was
merged (`AOF_EVENTS_IMAGE`) A fails (Soma's entries on 190 of 318 lit frames, she missing on 188 of the hold's 189)
and B fails (0.8 saved); `AOF_EVENTS_MUTATE=old-hold` fails A on both bases; `slow-fire` fails B on mars-demo.

After the repairs, on the final source: 164 unit tests OK; 275 guards ok; the 24 checks of her area and the two new
ones pass (`samus-weapons*`, `samus-life*`, `samus-in-aria*`, `samus-in-aria-edges*`, `samus-soma-flag`,
`samus-native-*`, `hero-sound-samus*`, `hero-sound-native*`, `heroes`, `heroes-mars`, `soma-native*`); the seven
mutations of section 7 and `samus-life`'s `old-death`, `no-hud`, `no-scale`, `no-statue`, `no-menu` and
`hero-sound-samus` `samus-mute` each fail as they must. The whole emulator suite, run once with five jobs on the
tree as it then stood (these repairs and another verifier's changes under `src/soma`): 106 of 106 pass, none skipped
(`build/verify-samus/test-all.log`). The demo images change with the repairs (b22e2818... and 088c98c6... no
longer).

### 11.3 Faults found and not repaired (what the lead would see)

1. **Slow motion in fights** (11.2, item 2): about half speed whenever she fires among enemies in most rooms tried,
   and in busy rooms without firing. The largest fault found.
2. **Aria's effects in her suit's colours.** Her body's palette is OBJ row 6, and Aria draws its own effects with row
   6 (measured with Soma: tiles of slot 0 and 2 in row 6). With her: **the LEVEL UP text is a black bar and its
   sparkles dark red squares** (`build/verify-samus/candle-mars/zoom-levelup.png`, looked at; a new Soma's level 2 is
   84 EXP away), and **every splash of 00-05's pool is dark red** where Soma's is blue and white
   (`row6-mars-00-05/samus-m.png` beside `soma-m.png`, looked at; on the demo's route). Section 5 named row 6 as not
   free; this is what it looks like. With Soma's entries no longer shown while she plays (11.2, item 1), his rows 0
   and 1 are the natural home for her body, as section 5 says; not tried.
3. **Her shots and bombs pass behind Aria's foreground** (section 6, item 4): in 00-04, the room every crossing
   arrives in, the ball, a laid bomb and most of its explosion are behind the railing, and shots fired upwards
   vanish behind the upper wall. Looked at.
4. **She cannot break a candle**, so she can never take a heart or gold: the hit step wants an entity with HP above
   0, and a candle has 0 and no hit handler (measured in 00-03: six diagonal shots, six shots straight up, a missile
   and a blast under the candle at 256,128; it stands). The provisional rule "hearts refill the hero in play" has no
   way to happen for her; a statue is her only refill in the castle. The 16 x 32 px box is still assumed for every
   enemy; only zombies, mermen and a bat were killed.
5. **A blast brightens the HUD's frame** with the picture, and shows nothing of Fusion's ellipse (section 4).
6. Not looked for: wide, wave, ice and plasma shots one by one, super and ice missiles, the Speed Booster and
   shinespark (the seed's beam is all of them at once: type 3 with three parts); bosses; any hold other than the
   wooden door's; her sounds by ear (`hero-sound-samus*` re-run: pass); the bare `mars` base.

## 12. The diffusion missile's charge showed nothing (2026-11-13)

The lead, after playing the demo: *"Diffusion missile charge does not function"*.

**What Fusion does.** While missiles are armed (R) and she owns the Diffusion Missile, Fusion counts the charge up
by one a frame in `gSamusEnvironmentalEffects[1].externalTimer`, and its projectile step creates the charging
effect on the single frame that counter **equals 16** (`CHARGE_MISSILE_START_THRESHOLD`, mf `projectile.c`); at
128 (`CHARGE_MISSILE_THRESHOLD`) the next missile fired is the charged diffusion one. **VERIFIED** (mf source and
measured on the station in the same image).

**What was wrong.** `externalTimer` is byte **+3** of that struct (`effect` 0, `animationDurationCounter` 1,
`currentAnimationFrame` 2, `externalTimer` 3; mf `struct SamusEnvironmentalEffect`). The unit read **+7**, which
is the struct's padding and is always zero. Nothing of the charge itself was lost, because Fusion's own code
counts it and fires the charged missile; but the unit runs Fusion's projectile step only while something of hers
is alive, asked for or charging (section 4: the step costs about 20 scanlines of 228), and "charging" was that
zero byte. So on the one frame the counter reached 16 the step was not running, and the charging glow and its
sound never appeared: a charge with nothing to show for it. The same byte was read by the "anything alive" test
and cleared at her death.

**The repair** (`src/samus/weapons.c`, `F_MISSILE_CHARGE`): the three readers use +3. **Measured** on the built
image: in castle room 00-04 the counter rises 1, 2, 3 ... and `PE_CHARGING_MISSILE` (69) is live from the frame
the counter reaches 16, as it is for the same Samus on the station; firing after a full charge makes Fusion's
charged diffusion missile (projectile type 14) in both places.

**Checked**: `samus-diffusion-mars-demo`, one session, the same script of keys on the station (where Fusion itself
is the engine, and is the yardstick) and in the castle: the counter's first forty frames, the frame the charging
effect first appears, the counter at the end of the hold and the type fired must match between the two places.
Breakage `SAMUS_DIFFUSION_MUTATE=padding` (`SM_MUT_CHARGE_AT_7`) reads the padding byte again and fails with the
lead's symptom: the castle shows no charging effect while the station does.

Still true of the charged diffusion missile: its explosion is drawn as the plain diffusion explosion, because
Fusion's own handler for the charged one calls a music routine whose state is not swapped in (section 4).
