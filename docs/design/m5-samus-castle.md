# M5 Samus in the castle: her body's palette row (repair pass, 2026-11-12)

Piece of the repair pass ordered by the lead on 2026-11-12 (`00-lead-directives.md`). Only item 1 of the brief (Aria's
effects in her suit's colours) was done: the coordinator stopped the pass early because the lead's usage ran out.
Items 2 to 5 (candles, the railing of `00-04`, the door push-back, the blast over the HUD, slot A in `08-02`) were
**not done**; what was found on the way is in section 4.

Everything ran in mGBA 0.10.5 (HLE BIOS) through the save-chip tracer, on cold-boot images built by
`tools/spikes/samus-castle/lib.py` (units `aria`, hero units in, `aria:castle-corridor-00-00`, either hero), vanilla
base. Outputs: `build/samus-castle/` (git-ignored).

## 1. What Aria draws with which OBJ palette row (measured with Soma, then with her)

Script `tools/spikes/samus-castle/p1_scenes.py HERO SCENE`: every frame of a scene, the palette row and tile of every
OAM entry the hardware shows that is not the hero's own. VERIFIED, these scenes only:

| Scene | Rows of Aria's own entries (Soma playing) | Of note |
|---|---|---|
| HUD in `00-00` | 7 | row 0: only Aria's empty entries (tile 0, x 480) |
| Fight in `00-00` (zombies: hit sparks, deaths, blood) and a level-up (EXP poked to 83, then a real kill) | 4, 6, 7, 8, 10, 11, 12; LEVEL UP and its sparkles: 6 | row 1: Soma's weapon only (tiles 0x310-0x370) |
| Fight in `00-06` (skeletons) | 0, 4, 6, 7, 8, 10, 11 | **row 0 is also Aria's**: an effect on tiles 0x81, 0x83 (0x89 with her) |
| Pool of `00-05` (Merman splashes) | 6 (splash, tiles 0x0-0x8), 7, 8, 9, 10 | |
| Candle at 256,128 in `00-03`, broken by Soma's weapon | 7, 11, 12, 1 (his weapon) | candles are drawn with row 7 (entity +0x5A, read in `00-03`, `00-05`) |
| Pause screen | 7, 13 | |
| Rooms `00-02`, `00-03`, `00-04`, `00-06`, `00-09`, `03-23` with her | 0, 7, 10, 11, 12, 13 | row 13: the area-name banner |

Never used by an Aria entry in any of these: 2, 3, 5, 14, 15. Row 1 was used by Soma's weapon and by nothing else; it
is not used at all while she plays. Row 6 is Aria's common-effect row (splashes, hit sparks, LEVEL UP), which is why
those took her suit's colours: her body was row 6.

## 2. The repair

Her body (Fusion OBJ row 0) moves from Aria row 6 to **row 1**, Soma's weapon row. Her other rows are unchanged (5 her
second row, 15 her beam, 2 and 3 the common sheet; row 7 stays Aria's). Row 0 was not taken: Aria draws an effect with
it among skeletons (above), and it is how the unit and the checks tell Soma's own entries from hers
(`sm_aria_draw`'s hold, `samus-events` A).

- `src/samus/samus.c`: `DRAW_PAL` is now `SAMUS_BODY_PAL`, default 1 (the block above `gfx_part`; a define, so a
  check can build the old row with `SAMUS_BODY_PAL=6`).
- `src/samus/weapons.c`: `PAL_BODY` is `SAMUS_BODY_PAL` (the define block near the top; one header comment line).
- Checks that named row 6 as hers now name `BODY_ROW = 1`: `samus_life.py` (her two rows, her entries' rows),
  `samus_events.py` (her entries in the hold), `samus_weapons.py` (`ARIA_ROW_OF`).

## 3. How it was checked

- **Screenshots, looked at** (`build/samus-castle/scenes/m-pre-pool.png`, `m-pre-levelup.png` before;
  `m-r1-pairs.png` after, Soma left, her right). Before: with her, LEVEL UP was a black bar with dark red squares
  where Soma's sparkles are blue and white. After: in `00-05` the splash under a Merman is blue and white with her as
  with Soma; the level-up in `00-00` shows LEVEL UP in white with blue and white sparkles, as Soma's; she is drawn in
  her own colours in the pool and in the corridor. VERIFIED by eye.
- With her after the change, Aria's rows in the same scenes are the same as with Soma (row 1 never appears for an
  Aria entry). VERIFIED (`build/samus-castle/scenes/r1-*`).
- `samus-weapons-mars-demo`, `samus-life-mars-demo`, `samus-events-mars-demo`: section 5.
- **Not done:** a new check `tools/emu_checks/samus_castle.py` with a `body-row-6` mutation; the whole suite; the
  vanilla and bare `mars` variants of the three checks; the `heroes` checks.

## 4. Found and not repaired (for the next session)

- **The ring of an absorbed soul**: which row it uses was **not found** (no soul dropped in five fights with the
  luck word 0x020131F8 poked and accessory 0x28 in Soma's block +0x11; zombies may carry no soul). Read in cvaos: a
  soul's trail particles take the soul entity's own row (0x08044792), and the soul uses the candles' sprite set and
  palette (0x081C15F4, 0x0820ED60), so row 7: INFERRED. If the ring is still black with her, it is one of 2, 3, 5, 15.
- **Candles** (item 2): how Aria breaks one was read (cvaos `sub_08045EE0`, `sub_08045F9C`; call targets from the ROM:
  heart `sub_08043C10`, money `sub_08043F70`, item `sub_08044054`, `PlaySong` 0x080D7910, `RandomNumberGenerator`
  0x08000A90; a heart only while the MP word is below max MP, else money). A candle's box is its own hitbox entry
  (0x03001A58 + 8 x entity +0x73, +4: -6, -12, 12, 20 measured). A draft that does the candle's hit branch for her
  weapons is `tools/spikes/samus-castle/candles_draft.c`. **Built 2026-11-12** as `src/samus/candles.c`
  (`m3-heroes.md` section 5, check `samus-candles-mars-demo`); the call's arguments were checked against Aria's own
  caller (`sub_08045EE0` passes +0x36 and +0x32, as the draft does).
- Items 3, 4, 5: not started.

## 5. Results of the checks

`python3 tools/test_emu.py --jobs 3 --out build/m5-tests samus-weapons-mars-demo samus-life-mars-demo
samus-events-mars-demo`: all three PASS on the repaired tree (2026-11-12). `make test-unit`: run (result in the
report). Not run: the whole suite, `heroes*`, the native-hero checks, mutations (left to the integrator's run).

## 6. Her damage against Aria's defence (2026-11-13)

The lead's third play report: "Samus's damage values still have no stat scaling and don't seem to respond to enemy Def
stats." VERIFIED cause and repair; MARS demo image of this tree.

**What was wrong.** Decision H4 says a hit of hers takes Fusion's damage scaled by `SHOT_S` (17). `weapons.c
hit_enemy` reached that by handing Aria's handler an attack computed **backwards** from the wanted damage: it
inverted Aria's own step `((attack - defence / 2) * (256 - defence)) >> 8` (cvaos sub_08021530, read) for the enemy's
defence, so whatever the enemy's defence was, the damage came out the same. The enemy's defence cancelled out exactly,
which is what the lead saw.

**The repair.** The attack handed over is now her weapon's Fusion damage scaled by `SHOT_S`, and **Aria's own step
takes the enemy's defence off it**, as it does for Soma. `W16(0x3C)` holds the attack of the last hit and `W8(0x3E)`
the defence it met.

**Measured** (`samus-damage-mars-demo`, 00-03): her beam hands over an attack of 51; against the zombie's own defence
of 1 the hit takes 50 HP and Aria draws 50; with that enemy's defence raised to 100 the same weapon takes 1 and Aria
draws 1. Both are exactly Aria's own step for that attack and defence.

**The check** now does the second hit against the raised defence and compares both with Aria's step, computed in the
check from the attack and defence the unit recorded. Mutations: `one` (the pre-2026-11-12 hit) fails 5 judgments;
`nodef` (the attack computed backwards again) fails the defence judgment, taking 51 both times.

**Reading, for the lead to confirm:** "stat scaling" is read as her weapon's own scale, since Samus has no STR of her
own: a hit's attack is `shot_damage[weapon] * 17` and nothing of hers raises it as a level raises Soma's. If her
upgrades should raise it (more beams, more missiles), that is a further piece.
