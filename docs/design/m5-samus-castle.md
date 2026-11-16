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

**Measured** (`samus-damage-mars-demo`, 00-03; at that day's scale of 17, which section 7 lowered to 3, so the
same hit now hands over 9 and takes 8): her beam hands over an attack of 51; against the zombie's own defence
of 1 the hit takes 50 HP and Aria draws 50; with that enemy's defence raised to 100 the same weapon takes 1 and Aria
draws 1. Both are exactly Aria's own step for that attack and defence.

**The check** now does the second hit against the raised defence and compares both with Aria's step, computed in the
check from the attack and defence the unit recorded. Mutations: `one` (the pre-2026-11-12 hit) fails 5 judgments;
`nodef` (the attack computed backwards again) fails the defence judgment, taking 51 both times.

**Reading, confirmed by the lead the same day:** "stat scaling" is her weapon's own scale, since Samus has no STR of
her own: a hit's attack is `shot_damage[weapon] * SHOT_S` and nothing of hers raises it as a level raises Soma's.
The lead then settled both halves of that -- the figure (section 7) and the growth: her power comes from her own
pickups, never from Aria's experience.

## 7. The weapon scale, chosen by damage per second (2026-11-13)

The lead's fifth report: "A single shot from the basic beam seems far too powerful compared to the starting Soma
knife at level 1." The scale was 17, a figure `port-samus-hud-items.md` 3.4 proposed from median enemy HP and
already called unsafe. It is now **3**, and the whole of the lead's complaint is in how it was chosen.

**What was measured first** (VERIFIED, one tracer session each on the `mars-demo` image, room 00-03, the same
zombies, `build/samus-damage-rate/rate.json`; the script is in the session's scratch, its figures below):

| | per hit | hits a second | damage a second |
|---|---|---|---|
| Samus, beam, scale 17 | 50 | 6.25 | **312** |
| Samus, beam, scale 3 | 8 | 6.50 | **52** |
| Soma, level 1, his own swing | 17 | 0.50 | 8.5 |

Soma's half-second of damage is low because he has to close to melee while she shoots across the room; crediting
him a connecting swing every 30 frames (`port-soma-combat.md` 2.2 measured 30-46 frames a swing) he would do about
34 a second. So at 17 she was **nine times his best** and thirty-seven times what he managed; at 3 she is about one
and a half times his best, which is where a ranged attacker belongs. **A per-hit comparison was the wrong
instrument**: her beam's cooldown is 6 frames (Fusion's own weapon table) against his 30, and that ratio, not the
number over an enemy's head, is what the lead felt.

**Why 3 and not a curve.** Soma's attack grows about tenfold over the castle (ATT 15 at level 1 with the Knife --
STR 10 + its own 5, read off his page -- against roughly 150 with a late sword and STR in the fifties, from Aria's
weapon table at 0x08505D3C and its STR gain table at 0x080E1DCC). Samus has no level, and the lead decided she
should not have one: "I think if Samus's damage numbers are doing 1dmg sometimes with the weakest beam, that's ok.
As she's in a position to fight effectively via range, and she should have other options, missiles, bombs, screw
attack, etc, or dodging." So her growth is her own pickups and nothing else, and scale 3 puts the ends of the two
curves in the same place:

| | her damage a second (6.25 hits) | Soma's (2 swings) |
|---|---|---|
| start: normal beam against his Knife | 31 | 28 |
| middle: wide beam against a 70-ATT sword | 162 | 138 |
| late: ice beam against a 150-ATT sword | 331 | 298 |

Those use Fusion's own per-shot figures (normal 2, charge 4, wide 9, plasma and wave 9, ice 18; charged 10, 20, 45),
which are the per-projectile damages of `mf include/constants/projectile.h` times the projectiles a shot fires --
one, two with the Charge Beam, three with the Wide Beam and above (the lead, 2026-11-13). **The unit does not sum
them**: each projectile is its own hit, as the lead asked, so what an enemy takes depends on how many of the three
reach it, and against Aria's defence the bare beam does 1 to anything with DEF 20 or more. That is the accepted
shape: the beam is a chip weapon and her missiles (10 to 45 per projectile, so 29 to 134 a hit) are the answer to
anything armoured.

Her damage comes from whichever engine is in play: section 8.

## 8. Her damage follows the engine she is in (2026-11-13)

The lead, when this was first left as a further piece: "I don't understand why that final gap still exists,
shouldn't that be resolved as part of this issue?" They were right. The decision of section 7 is that her power
comes from her own pickups; on a MARS base, which is the base the demo and the randomizer use, it did not, because
the unit read Fusion's per-projectile constants and **MARS does not use them**.

**What MARS does instead** (VERIFIED by reading `ref/mars-fusion-asm/src/nonlinear/beam-stacking.s` and
`missile-stacking.s`): a beam is `2 + wave + ice + wide`; its charged shot is `5 * (4 + wave + ice + wide)` with a
x1.5 step when only the Charge Beam is owned and a x3/5 step for Plasma, which pierces; and the four missiles become
one that stacks, `10 + super 20 + ice 10 + diffusion 5`. Fusion's own table (`2, 2, 3, 3, 3` for the beams, `10, 30,
40, 45` for the missiles) is right on a vanilla base and wrong on a MARS one.

**What the unit does now.** On a MARS base it calls **MARS's own three routines** rather than copying their
arithmetic: `Beam_CalculateDamage` (0x0807617C), `ChargedBeam_CalculateDamage` (0x0807EBAC) and
`GetMissileDamage` (0x08084898), found in the built base by the byte signature of their own source and each hashing
the same on `mars` and `mars-demo` (`tools/patchspec.py guard`, recorded in `src/samus/symbols.txt`). They read
`gEquipment` (MARS's `SamusUpgrades`, 0x03001310) themselves, so they are called **inside the swap**, from her
update in `samus.c`, where her own Fusion RAM is live; what they say is kept in three bytes of the weapons block
(+0x39, +0x3A, +0x3B) for the hit pass, which runs after the swap. On a vanilla base none of this is compiled and
the table stands; the vanilla image is byte-identical across this change (`make demo` printed the same SHA-1).

**Measured** (`tools/spikes/samus-menu` style probe in the session's scratch, `mars-demo`, room 00-03, her beam byte
poked):

| beam upgrades owned | MARS's beam | her charged beam | her missile |
|---|---|---|---|
| none | 2 | 10 | 45 |
| wide, or wave, or ice (any one) | 3 | 12 | 45 |
| wide + wave | 4 | 15 | 45 |
| wide + wave + ice | 5 | 17 | 45 |
| all five (the demo's own kit) | 5 | 10 | 45 |

The last row is MARS's Plasma step: it makes the charged shot pierce, so each projectile of it is worth less. Her
hit in the demo now hands Aria an attack of 15 (5 x the scale 3) where it handed 9 before, and she does 14 to the
corridor zombie against Soma's 17, at 87 damage a second against his 8.5 to 34.

**Checked** (`samus-damage-mars-demo`): the session pokes her beam byte through four states and reads the unit's
own figure back, which must be MARS's 2, 3, 4, 5; and the attack of her hit must be the scale times what MARS said.
Breakage `SAMUS_DAMAGE_MUTATE=table` reads the table on a MARS base as the unit did before, and the attack judgment
fails (9 where MARS wants 15).

### 8.1 What goes through what it hits (the Plasma Beam)

The lead, playing the image of section 8: "I think something has gone wrong with the formula regarding the Plasma
beam. The rest of the beam upgrades grant a flat damage upgrade, and don't phase through enemies. Plasma beam does
phase through enemies, but it then does per-frame damage, so larger enemies take more damage."

**What was wrong.** The unit decided whether a shot goes through by its **projectile type** (plasma was types 3 and
8). MARS decides it by **what she owns**: its `Beam_HitSprite` returns without ending the projectile only when the
Plasma Beam is owned, and all its beams are one projectile type (VERIFIED by reading
`ref/mars-fusion-asm/src/nonlinear/beam-stacking.s`, and measured: the type her shots carry on the MARS demo is 2
whatever beams she has). So on a MARS base her plasma went through nothing -- while MARS's own x3/5 step on the
charged shot, which is there **because** it goes through, was still being taken off her damage. The two together
made the Plasma Beam a downgrade.

**The repair.** `weapons.c pierces()`: on a MARS base a beam shot goes through when `gEquipment.beamStatus` has the
Plasma bit, on a vanilla base when the shot is a plasma or a wave one (mf `ProjectilePlasmaBeamHitSprite` and
`ProjectileWaveBeamHitSprite` deal their damage and leave the projectile alive; the other beams clear it, read).
Never a missile or a bomb. A shot that goes through now hurts **every** enemy it is inside -- the pass no longer
stops at the first -- and, because it stays alive, it hurts them again on every frame it is still inside them,
which is what makes a larger enemy take more.

A shot that goes through makes **no hit spark**: Fusion's own piercing hit makes piercing debris instead (mf
`ProjectilePlasmaBeamHitSprite` calls `ProjectileRandomSpriteDebrisPiercing` and no `ParticleSet`, read). That is
also what keeps it cheap. With the spark still being made on every frame a shot sat inside an enemy, the castle
held only 87.1 % of its frames with a beam fired every 15 frames (`samus-speed-mars-demo`, which wants 88);
without it, **96.2 %**, better than before the Plasma repair.

**Checked** (`samus-damage-mars-demo`, session P): the same room twice, her beams set to Wide alone and to Wide
with Plasma, firing for 260 frames. The mechanism is judged, not the arithmetic: a shot that does not go through is
cleared in the same pass as its hit, so on the frame it hurts something its slot stops being live. Measured: with
Plasma, **26 of 26** damaging frames emptied no slot of hers; without it, **0 of 16**. Breakage
`SAMUS_DAMAGE_MUTATE=nopierce` makes nothing go through, and the Plasma judgment fails (0 of 26).

Not done: the beam flare and the pseudo-screw still take the unit's own figures (MARS has routines for those too),
and bombs and power bombs are Fusion's constants on both bases.

## 9. Aria holds the player, and she obeys it now (2026-11-13)

The lead, playing: "I made my way down to the Reservoir, took the warp back to Corridor, talked to Mina for a heal,
and then tried to use the warp in Corridor again, and it wouldn't respond to my up input", with "I can't save
either"; and, from the report before it, "Samus is not immobilized during cutscenes". These are one fault.

**What Aria does** (VERIFIED by reading cvaos and the ROM):
- `SetPlayerInput(priority, keys)` (0x080009A0) writes the **player's** key words, `playerHeldInput` 0x0200001C and
  `playerNewInput` 0x0200001E, and raises `playerInputPriority` 0x0200001B (the harness's `A_LOCK`). Everything
  that takes the hero out of the player's hands -- a conversation, a cutscene, a warp, a save, a room change --
  calls it with 0 keys for as long as it lasts. `UpdateInput` (0x080008B0) refills the **raw** words 0x02000014 and
  0x02000016 from the hardware every frame and clears the priority, so a hold lasts only while it is re-asserted.
- Aria's own hero reads the **player** pair, so he stands still through all of it.
- The **warp point** (special object 0x1F, update 0x08056224) acts only on UP **held**, with the player overlapping
  it and Aria's game state (0x02000064) at 1. The **save point** (0x1C, 0x0805474C) wants UP **newly pressed** and
  the overlap. Both read the raw words, so neither can be starved of input: what stops them is state.

**What was wrong.** `samus.c` read the **raw** pair into Fusion's `gButtonInput` and `gChangedInput`. So she walked,
jumped and shot through every one of Aria's own sequences, and a sequence that waits for the hero to be where it
left him waits for ever.

**The repair.** One pair of addresses: her update reads 0x0200001C and 0x0200001E, the words Aria's own hero reads.
`SM_MUT_RAW_KEYS` is the old behaviour.

**Measured** (the mars-demo image, the save statue of room 0:14, RIGHT held from the moment UP is pressed, 150
frames of hold):

| | keys her update was handed | her room x through the hold |
|---|---|---|
| before (raw keys) | 0x0010 (RIGHT) | 118 -> **200**: she walks off the statue mid-save |
| after (the player's keys) | 0x0040, never RIGHT | 120 -> **120** |

**Checked**: `samus-life` S3 does exactly that and judges all three (that Aria held the player at all, that her x
did not move, and that RIGHT never reached her update). Breakage `AOF_LIFE_MUTATE=raw-keys` fails two of them.

**What this does not yet explain.** The lead could not save either. A save point in **plain vanilla Aria** answers
UP once and then leaves the room's entity list until the room is entered again (measured on the user's own ROM
through the tracer: first UP saves and refills 320 HP, the object is gone afterwards, a second UP does nothing);
our image does the same, for both heroes, so that part is Aria's own behaviour and not a fault. If saving stayed
dead for the lead after leaving and coming back, something else is wrong and wants its own measurement.

## 10. Aria's spikes hurt her (2026-11-13)

The lead, playing: "Samus doesn't respond to spikes, she phases through", with "Breakable floor above spikes
doesn't respond to Samus, she phases through". The spikes are repaired here; the breakable floor is not (below).

**Where spikes live.** Aria's collision byte carries a **floor effect** beside the shape: on a flat cell,
`(b & 0xC4) == 4` means the cell has one and its type is `(b & 0x30) >> 4` (VERIFIED by reading cvaos
`src/code/code_08014548.c`, where Aria's own hero latches the type at player +0x50D; our bridge's header already
recorded the rule). A census of every room (`tools/spikes/samus-collision/aria_rooms.py`) finds exactly four
values carrying one: **0x04** (type 0, 1096 cells), **0x14** (type 1, 136), **0x27** (type 2, 348) and **0x37**
(type 3, 284). `samus.c clip_at` turns every cell into solid, slope, pass-through or air, so those bits were lost
and she walked over them.

**What they do, measured on Aria's own hero.** Each room entered twice -- once standing 150 frames on the effect
cell, once on a plain floor cell of the same room, because those rooms hold enemies:

| effect | on the effect cell | on a plain cell beside it |
|---|---|---|
| 0 (0x04) | nothing | nothing |
| 1 (0x14) | 105 HP, 3 hits | nothing |
| 2 (0x27) | 70 HP, 2 hits | nothing |
| 3 (0x37) | 35 HP, 1 hit | nothing |

So **types 1, 2 and 3 are spikes** and type 0 costs no HP (not identified; not a hazard). A second run settles the
rule: with his defence left alone (11) a hit takes **35**, with it forced to 31 it takes **15**, with it forced to
60 it takes **1** -- Aria's own `2 * ATK - DEF` with the attack **23**. And the hits land on frames 8, 58, 108 and
158: **one every 50 frames**, with his invulnerability counter 0 throughout, so the spacing belongs to the spike.

**The repair** (`samus.c spike_check`, called once a frame from her update): the cell at her feet and the one below
are read through the same bridge; if either is a spike she is hit through **Aria's own `DamagePlayer`** with the
attack 23, once every 50 frames. Nothing of the figure is ours: her own defence and her suits, the halving of
`sm_life_scale_hit`, Aria's damage number and its knockback all follow from using Aria's routine. The timer runs
whether or not she is on a spike that frame, because the knockback lifts her off one and a timer that reset there
hurt her again the moment she landed (measured: every 20 frames instead of 50).

### 10.1 What a hazard costs her: the lead's own figures (2026-11-13)

Her defence made spikes near-harmless: with both suits it is 51 against the spike's 46, so a hit did 1. The lead
settled it: **"Just make the hazard do 60 damage with Fusion suit and reduce damage by 20 for each suit"**. So a
hazard costs her, in energy:

| her suits | energy a hit |
|---|---|
| Fusion suit only | **60** |
| Varia, or Gravity | **40** |
| both | **20** |

That figure is the energy she really loses: it goes past Aria's defence step **and** past the halving of decision
H4. `spike_check` works it out from her suit byte and leaves it in `LIFE+0x33`; the `DamagePlayer` hook
(`sm_life_scale_hit`) takes it in place of its own arithmetic and hands Aria exactly that, so Aria's own
subtraction, its "energy reached 0" test, its damage number and its knockback all still run, on the lead's
figure. Aria's own hero is untouched: the same spike takes **35** off him, Aria's own `2 x 23 - 11`.

**Measured** (`samus-spikes-mars-demo`, the same cell, her suit byte set to each of the four states): 60, 40, 40
and 20, and 35 for Aria's own hero in the same run.

**An earlier reading of this section was wrong and is corrected**: on 2026-11-13 the clock tower's hits were read
as spikes doing 55, which is what sent the lead to ask about the formula. Those 55s are the room's **Harpies**
(Aria's `2 x 33 - 11`); with the two of them cleared what is left on the cell is a single 35. The spikes hit for
less than the enemies around them.

**Checked**: `samus-spikes-mars-demo`, two sessions in the same room reached by its header pointer (the room list
at vanilla 0x0850E9AC, entry by index), Soma first as the yardstick. Judged: he loses HP on the spike cell and
nothing on a plain one; so does she; the damage Aria computed for her is the figure it took off him; her own loss
is half of it; and the unit made as many spike hits as Aria made on him, as far apart. Breakage
`SAMUS_SPIKES_MUTATE=none` (`SM_MUT_NO_SPIKES`) fails four of those judgments.

Not done: the **breakable floor** above the spikes, and the clock tower's **gears**, which carry Aria's own hero
because its code rides a moving entity. Neither is a collision-byte effect, so neither is repaired here.

## 11. Why Death never spawned: Aria's OBJ VRAM runs out for her (2026-11-13)

The lead, after playing the demo: *"when I tried to fight Death in the Clock Tower, he didn't spawn"*. He did not
spawn because Aria could not find room for his graphics.

**What Aria does.** Aria keeps its OBJ VRAM in a table of 17 slots at `0x02012FF0`, eight bytes each, bit 0 of the
first byte marking a slot in use. An allocation asks for a run of **consecutive** slot indices
(cvaos `sub_0803D580`), and a slot's tile base comes from a fixed table in ROM (`sub_0803D8B4`), so no slot can be
renumbered. The bases, read from the table at run time: `0x000`, `0x080`, `0x100`, `0x180` for slots 0-3, then
`0x010`, `0x090`, `0x110`, `0x190`, `0x200`, `0x280`, `0x300`, `0x380`, `0x210`, `0x290`, `0x310`, `0x390` for
4-15. Each slot is sixteen tiles wide and four rows tall, so the pair 0/4 covers tiles `0x000-0x07F`, the pair
11/15 covers `0x380-0x3FF`, and so on. **VERIFIED** (disassembly and the table read in play).

**What Death does.** `EnemyDeathCreate` (vanilla `0x080BF2E8`) asks for his graphics through
`0x0806E0D0` -> `0x0803B800` -> `0x0803A1E8` -> `0x0803DAB4` -> `0x0803D580`, which for his descriptor is a run of
**eight** slots; when the allocation returns a failure the create deletes its own entity in the same frame, so
nothing ever appears in a slot and nothing blinks on the screen. **VERIFIED**: a scratch copy of the demo image
with the create's branch after the allocation made unconditional put Death in the Clock Tower for her, with his
own graphics, which says the create ran and only the allocation failed.

**Why it failed for her and not for him.** With her as the hero the table held slots 0-3 (Soma's body graphics,
loaded by Aria's player create and never drawn while she plays), slot 15 (Aria's own, the frame Soma's animation
step uploads) and slot 11, which the unit claimed so that enemies loaded later would not stream their tiles over
her body. The longest free run was then **seven** - one short. With Soma as the hero the same table left slots
4-14 free and Death took 4-11. **VERIFIED** (the table read in room 157 for both heroes).

**The repair, twice undone and once remade.** What this section first shipped -- handing Soma's four slots back
to Aria and claiming three of her own -- is **gone**; 11.1 says why, and 11.2 says what stands in its place.

### 11.1 Handing Soma's slots back broke Aria's bookkeeping (2026-11-14)

The lead played that build and found **a garbled HUD, garbled damage numbers, candles and many enemies**, and the
Clock Tower's Graham scene never ending.

Freeing a slot clears its bit in the allocator's table, but Aria's **record** of what is loaded where is a
separate thing: `sub_0803AFB8` answers "is this descriptor already loaded?" from that record, and what the
allocator gives is written into the entity that asked. The hand-back cleared the bits under a record that still
claimed them, so the next loads landed on top of graphics that record still pointed at, and everything drawn from
those slots came out of the wrong tiles. **Measured**: in room 161 the HUD's two numbers are blocks of colour
with the hand-back and read "10 10" without it, on the same image otherwise. `SM_MUT_FREE_SOMA_GFX` brings it
back for a measurement; nothing ships with it.

The three claims went with it: claiming 10 and 14 as well as 11 took two more slots out of Aria's pool, which is
how a boss goes missing in the first place.

### 11.2 The claim on her body's slot is what kept the boss out (2026-11-14)

Soma's four slots and Aria's own frame slot (15) leave 4 to 14 free, eleven in a row. **Every** run of eight in
that range passes through slot 11 -- 4-11, 5-12, 6-13, 7-14 -- and slot 11 is the one the unit claimed for her
body's left-hand half. So the claim did not merely make Death's room unlucky: it meant **no boss anywhere could
be made at all**, in any room, for as long as she was the hero.

The claim is gone, and nothing of Aria's pool is claimed any more. The trade is not close:

- Her own sprite is not at risk either way: her six parts are copied into the window **every frame**, so anything
  written over them is gone again within a frame.
- What is at risk is the other sprite showing her pixels in the sixteen tiles it shares. **Measured** in room
  157 with the claim gone: Death is made, and draws his cloak, his skull and his scythe as Aria draws them.
- The lead's *"graphics overwritten while speedboosting"* is not evidence for the claim: that is the block at
  every room change (section 12.4), which happens to Aria's own hero and on an image with no hero units.

A move of her windows was considered instead and **dropped**: Aria's own game draws from tiles `0x000`-`0x1FF`
in ordinary rooms (measured in 0, 160 and 251), so the low slots are not spare; and the only three-slot
arrangements that leave a boss eight in a row (slots 4-6, or 12-14) cannot hold her windows, because a slot is
sixteen tiles wide and her sprite's pieces are laid out across a sheet thirty-two wide.

**Checked**: `samus-bosses-mars-demo`, two sessions (Soma as the yardstick, then her), the Clock Tower (room 157)
and an ordinary room (251), each reached by its header pointer. Judged against Aria's own hero in the same image:
Death's update is in a slot for both, the biggest HP in the room is the same, every entity Aria made for him it
made for her, the ordinary room's sets match, and the free run she leaves Aria is at least eight. Breakage
`SAMUS_BOSSES_MUTATE=claim` (`SM_MUT_CLAIM_SLOT`) claims slot 11 again: the run falls to seven and she loses
Death.

## 12. The rest of the lead's play list of 2026-11-13: what was found (2026-11-14)

The lead's list, after the spikes and the hazard figure were repaired (sections 10 and 10.1), held four more items.
Two are repaired above and in `m4-samus-weapons.md` 12; these are the other two, plus what the hunt turned up.

### 12.1 The clock tower's gears do not carry her: found and repaired on 2026-11-14 (section 13)

The hunt below ruled out what the gear is not, and section 13 says what it is. The paragraphs are kept because the
reasoning they record -- that no special object in a Clock Tower room moves the player, and that Aria's own hero
never asks an entity whether it is solid -- is what sent the search back to the collision byte, where the answer
was. Its one wrong turn is marked.

### 12.1.1 What was ruled out (2026-11-13)

*"Clock tower gears don't move Samus when she stands on them"*. The gear was **not identified**, so nothing was
changed (the lead, 2026-11-13: *"Hold out for the rule"*).

What was ruled out, all **VERIFIED**:

- ~~It is not a floor effect of the collision byte.~~ **Wrong, and section 13 corrects it**: it is exactly that.
  The dispatcher at vanilla `0x0801B1FC` was read correctly, but its type 0 branch (`0x0801B266`) was taken for
  stairs when it is one of the two damage branches, and the types that carry (2 and 3) were never followed.
- It is not the pendulums of room 159 (special object 0x34, five of them at y 80, over a floor of spikes): their
  update is a two-line dispatcher and their room is the spike corridor the lead met in section 10.
- No special object whose update refers to the player entity (the only ones are 0x12, 0x1A, 0x1C and 0x1E; found
  by the pool word `0x000004E4` within each update's reach) stands in any Clock Tower room (148-177). Object 0x12,
  the one that does carry a hero, is in rooms 16, 18, 22, 42, 43, 265, 275 and 276 -- and it **does** carry Aria's
  own hero in our image (measured in room 16: he rode from room x 296 to 120).

What that leaves, and what the next session should measure: the gear is probably an entity that is **solid**
without moving the player -- a platform the hero's own code stands on. Her terrain comes from the bridge
(`sm_check_collision_at`), which answers from Aria's tile map alone, so no entity is solid for her and she falls
through every one of them. That is one root cause for the gears and for the breakable floor below, and the repair
is the entity collision the lead approved in principle on 2026-11-13; it needs Aria's own rule for which entities
are solid, which is still unread.

### 12.2 The breakable floor above the spikes: the same root

*"Breakable floor above spikes doesn't respond to Samus, she phases through"*. Not repaired, same reason: the
bridge answers Fusion's terrain questions from Aria's tile map, and a breakable floor is an entity. **INFERRED**
from 12.1; her falling through one has not been measured in that room.

### 12.3 Jumping on the stairs: not reproduced

*"Jumping while standing on stairs - sometimes she doesn't really jump"*. On 00-00's stairs (room x 288 to 415)
nine standing jumps, one every two steps up the slope, each rose **40 px**, the same as her jump from the flat
floor of the same room; none was swallowed. **Measured.** Either the fault is elsewhere (another staircase, or a
jump while running or at a junction, which this script could not drive far enough to show) or it needs the lead to
say where it happened.

### 12.4 A garbled block at every room change (new, and not hers)

Chasing *"graphics overwritten while speedboosting through rooms killing enemies"* found something larger: a
flesh-coloured block fills the middle of the screen while the room-name banner is up, **at every room change**.
It is not hers and not the speed booster:

- it happens for **Aria's own hero** walking (measured: Soma, room 00-00 to the Castle Corridor, frames 271-311
  after the change);
- it happens on an image built **without the hero units**;
- her own OBJ windows are untouched while it happens (slots 10, 11, 14 held, her projectile tiles unchanged over
  240 frames of speedboosting), so section 11's slot work is not what it is about.

**What the block is** (2026-11-14, measured): tiles of **BG2**, whose map entries there name palette row 6 and
tiles `0x100`/`0x111` of its character block -- and those tiles are solid colour index 15, so the block is a
plain rectangle of one colour. Its colours match BG palette row 6 (the pinks) and row 0 (the greys), read from
palette RAM in the same frame.

**What is going on around it**: at the room change Aria turns window 0 on (`DISPCNT` `0x1F00` -> `0x3F00`), sets
`BLDCNT` to `0x3FFE` -- darken, with every layer **except BG0** as the first target -- and starts a DMA on HBlank
(`DMA0CNT` `0xA2600000`), which is how a window's edges are animated per scanline. About 150 frames later the
window goes off again and `BLDCNT` returns to `0x0E40`: this is the room-name banner, and it ends. So the block
shows for two and a half seconds at every room change, not for ever.

Note for whoever picks this up: `WIN0H`, `WIN0V` and `BLDY` are **write-only**, and reading them through the
debugger returns the same junk for all three (`0x30B8` here). An earlier note in this section read those back and
drew conclusions from them; that was wrong, and the only register values worth reading are `DISPCNT`, `BLDCNT`,
`WININ`/`WINOUT` and the DMA control words.

**Vanilla, measured** (2026-11-14, the lead's own Aria ROM in the runner, started by mashing START and A and
then warped with the same room request the checks use): at a room change out of 06-10, `DISPCNT` stays `0x1F01`
-- **no window at all** -- and `BLDCNT` goes `0x00FF` then `0x1F40`, and the screen is clean. Our image, at a
room change out of 00-00, turns window 0 on (`0x3F00`), sets `BLDCNT` to `0x3FFE` and starts the HBlank DMA.
**The two are not the same transition**, so this is not yet proof; the next step is to drive vanilla out of
00-00 (the warp used here lands while the opening scene still holds its hero, and he does not walk).

**One real difference did come out of it.** In play, our image has `WININ` and `WINOUT` at **0** where vanilla
has `0x3D3F` and `0x3B1F`, and Aria's own shadow of them (`0x03002CA0` and `0x03002CA2`, beside the blend shadow
at `0x03002CA8`) is zero in ours and holds those values in vanilla. Aria's start-up writes them and our arrival
goes straight to game mode 4, which skips it. When an effect turns window 0 on, the low halves (window 0 and
"outside") are written and match vanilla's; the high halves -- **window 1** and the **OBJ window** -- stay zero
in ours. An effect that darkens its plate through window 1 would therefore not darken it here, which is exactly
what a plate showing raw looks like.

That is worth repairing on its own terms -- our arrival should leave Aria's display shadow as its own start-up
does -- but it is **not** done here: writing values into Aria's display state without knowing what sets them in
vanilla is the kind of guess that cost the lead a build on 2026-11-14 (section 11.1).

## 13. Aria's four floor effects, and the gear floors that carry (2026-11-14)

A cell of Aria's collision map carries a floor effect when `(b & 0xC4) == 4`; its type is `(b & 0x30) >> 4`. Only
four such bytes exist in the game: `0x04`, `0x14`, `0x27` and `0x37`, one per type. What each does was read in
Aria's own hero's code, from the dispatcher at vanilla `0x0801B1FC` (**VERIFIED**, disassembly):

| type | cell | branch | what Aria does to its own hero |
|---|---|---|---|
| 0 | `0x04` | `0x0801B266` | **hurts**: falls through to the damage at `0x0801B2B6` and `DamagePlayer` (`0x0801B38C`) |
| 1 | `0x14` | `0x0801B308` | **hurts**: the same damage, by the same call |
| 2 | `0x27` | `0x0801B3A0` | **carries**: stores `+[0x020004C4]` in the hero's `+0x2C` |
| 3 | `0x37` | `0x0801B3B4` | **carries**: stores `-[0x020004C4]` in the hero's `+0x2C` |

`0x020004C4` is Aria's own gear speed, a signed 16.16 pixels a frame, and the hero's movement applies what is left
in `+0x2C`. The attack of the two damage branches is not a constant: it is `0.75 * [0x020131FE] + maxHP / 16`,
which is why a stronger hero takes more from the same spike (the lead noticed this on 2026-11-13).

**What was wrong.** The unit's `spike_cell` hurt her on every type **but** 0 -- the mirror image of the rule for
two of the four. So a gear floor (type 2 or 3) hurt her where it carries Aria's own hero, and the type 0 floors
did nothing to her at all.

**Measured, in room 174 of the Clock Tower** (a gear floor runs along y 111 between room x 87 and 154): standing
there, Aria's own hero has `+0x2C = -32768` -- its own gear word, exactly -- and is carried left half a pixel a
frame, losing no HP. She stood in the same place and did not move.

**The repair** (`src/samus/samus.c`, `spike_check` and the push applied in `sm_update`):

- the hazard is types 0 and 1 (`spike_cell` is now `effect_type(b) <= 1`), so the lead's figures of section 10.1
  are unchanged where they applied and now also apply to the type 0 floors;
- types 2 and 3 take Aria's own word, `+[0x020004C4]` or `-[0x020004C4]`, and nothing of ours: the unit keeps the
  16.16 remainder its quarter pixels cannot hold (`LIFE+0x34`) and adds the whole quarter pixels to her x
  **before** Fusion's own collision runs, so Fusion's walls stop the carry as they stop her walking;
- the carry runs only while she stands on the ground (`gSamusData.standingStatus`), as Aria's does.

**Measured after the repair**: in the same place she is carried left 0.5 px a frame, as Aria's own hero is, and
stops where he stops.

**Checked**: `samus-gears-mars-demo`, two sessions in room 174 reached by its header pointer, Soma first as the
yardstick: he is carried, the word Aria put in his `+0x2C` is its own gear word, she is carried the same distance
in the same twenty frames (within a pixel), and the unit counted the frames. Breakage `SAMUS_GEARS_MUTATE=none`
(`SM_MUT_NO_GEAR`) leaves her standing still while he is carried 10 px -- the lead's symptom.

### 13.1 The Clock Tower's own spikes were still doing nothing to her

The hazard of section 10 was built on a type **1** cell (`0x14`, room 251), which is the only kind that check
measured, and the rule it shipped was "every type but 0". The spikes the lead actually met -- the floor of the
Clock Tower's spike corridor, room 159 -- are type **0** (`0x04`), so they still did nothing to her after that
repair. **Measured**: walking that floor, Aria's own hero loses 35 HP a hit and she lost nothing; with the rule
corrected she loses the lead's figure (60 in the Fusion suit, 20 with both suits, as section 10.1 sets out).

`samus-spikes-mars-demo` now stands both heroes on that floor as well as on room 251's cell, and judges that Aria
hurts its own hero there and that she loses 60.

**Still open**: the breakable floor above the spikes (12.2). It is not a floor effect, and Aria's own hero never
asks an entity whether it is solid (**VERIFIED**: the only terrain its movement reads is `sub_08001A00`, the
collision byte), so a breakable floor must be terrain that an entity edits. What her bridge makes of those cells
has not been measured.

## 14. Aria's standable list, and what still holds Soma and not her (2026-11-14)

Aria's hero does not ask the collision map whether an object is solid, and nothing in his movement walks the
entity array. What he has is a **list**: an object a hero can stand on calls `sub_08021278(self, kind)` every
frame while the player is within 32 pixels of it, which appends the entity pointer to a list of seven at
`0x02013170`, its kind byte to `0x020131AC` and bumps the count at `0x020131B4`; his own pose handlers (the code
between `0x08014xxx` and `0x08018xxx`) read that list. **VERIFIED** (disassembly, and the list read in play).

Nineteen of the special objects register in it: `0x0A`-`0x0D`, `0x12`, `0x13`, `0x19`, `0x1B`, `0x21`, `0x22`,
`0x29`, `0x2A` and `0x2F`-`0x35` (found by following every object update in the table at `0x084F0ED8` to that
call). The player pointer they measure against is the word at `0x02013110`, which is slot 0 -- her, while she
plays -- so the objects do register around her.

**What was wrong.** Nothing of ours read the list, so no object was ever solid for her; and nothing emptied it
either, because emptying it is the hero's own job. Measured in room 251: standing where Aria's own hero has one
entry in the list, hers held the same entity **seven times**, the cap, so even a reader would have found a list
of one repeated platform.

**What the unit does now** (`src/samus/samus.c` `plats_snapshot` and `on_plat`): at the start of her update it
copies what the objects registered last frame -- when they run -- into boxes in Aria room pixels (the entity's
position plus its hitbox entry, `0x03001A58 + 8 * entity[0x73]`, bytes +4 to +7), keeps up to four of them, drops
the repeats, and then empties Aria's list as its hero does. The bridge answers with those boxes: a point inside
one is floor, and Fusion is told the one-way platform it would be in Fusion (`PASS_THROUGH_BOTTOM`, so she lands
on top and can jump up through it).

It was switched off for a day after the lead's play of 2026-11-14 and is **on again** the same evening, with
two changes, because the lead's next play named what it is for: *"Samus phased through the vertical gear and the
breakable floor"*. Both of those are special object `0x32`, which is one of the nineteen that register.

- A box is answered as its **top surface only**, the first `PLAT_LIP` (8) pixels of it, never as the block it
  encloses. The bridge's answers become Fusion's walls as well as its floors, so a whole box answered in
  `floor_solid_px` is a wall on every side of itself, in mid-air: that is how the first try could pin her beside
  one. A lip behaves as a floor does -- scanning down for the first solid pixel finds the top, and a probe at her
  waist beside the box finds nothing.
- `SM_MUT_NO_PLATS` now also makes the bridge forget the boxes, so a check can break the answer and not just the
  list.

**Measured**: with a box of a check's own in the list (`SM_MUT_PLATS_FIXED` leaves the list alone so a check can
write one), she is held at y 671.75 over 00-00's floor at 697.75, and falls to the floor with the breakage. The
holding place is Fusion's own block boundary below the box's top, not the top itself.

The boxes are answered only in `clip_at`, never in `floor_solid_px` (2026-11-14, after the lead's play).
That one says "is this pixel floor", and `sm_check_collision_at` builds its walls from it, so a box
answered there is a wall on every side of itself, in mid-air -- a way to pin her in place that is not worth
the risk while the boxes have no measured use. Fusion's own one-way platform handling is enough to stand
her on one.

**Measured**: her list no longer saturates (one entry where Aria's own hero has one), and the boxes it makes are
the registering object's own box, moving with it. **Not measured**: a place where this changes where she stands.
Every candidate found so far turned out to be something else, which is the open thread below.

### 14.1 Room 16: he stands on nothing, and she falls

In room 16, from the same room entry and the same x (120), Aria's own hero stands at room y **105.5** and she
falls to **143**. At that x:

- every cell from y 96 to 144 reads `0x00` -- air (**measured**, the unit's own reader);
- nothing is registered in the standable list for either hero there (the room's platforms are at x 304 and
  beyond, far outside the 32 px the registration asks for).

So something holds him that is neither the collision map nor a standable object. The next thing to look at is
Aria's room layers: `sub_08001A00` reaches the collision bytes through a per-room structure (`[0x084F0B14] +
0x94A0`, whose `+8` is the map), and a room can have more than one; the bridge reads one. This is the likeliest
shape of the lead's *"breakable floor above spikes doesn't respond to Samus, she phases through"*, and it is where
the next session should start.

## 15. She is stopped where Aria's own hero walks on (2026-11-14, corrected the same night)

Hunting the lead's breakable floor ("over the spikes ... one right next to the lower save in Clock Tower") found
something in the way of getting there at all, and it is reproducible.

**The route.** The Clock Tower's save room is 06-15 (room index 165, found by the object pair `0x1C`/`0x1D` that
every save room carries). Its neighbour 06-14 (164) holds three `0x32` objects in a row at room y 416, over the
room's spikes -- the likeliest breakable floor. The way in is from 06-10 (160): its door 0 leads to 06-14
(`python3 tools/aria_doors.py room 06-10`).

**The block.** Walking RIGHT from the middle of room 160, at room y 111:

| | Aria's own hero | her |
|---|---|---|
| x after 30 frames | 177 | 184 |
| x after 40, 50, 60, 70 frames | 189.5, 204.5, 219.5, 234.5 | 184, 184, 184, 184 |
| then | through the door into 06-14 | still 184 |

**Measured** on the demo image, frame by frame (corrected on 2026-11-14; the first reading of this, that a wall
stops her, was wrong). What happens is this: she runs right along a gear floor (the cell under her reads `0x27`),
and at x 179 that cell becomes `0x00`. Two frames later her x velocity is **zeroed**, her pose becomes MID_AIR
and she falls straight down from y 160, keeping x 184.25 all the way. She has run off the end of a floor that is
not in Aria's collision map -- and Aria's own hero walks that same stretch, x 185 to 234, at a steady y 111.

So the floor he walks on there is invisible to her, which is the shape of the lead's *"she phases through"*. It is
**not** a standable object either: with the list work built in (`SM_SAMUS_PLATS`) and its boxes answering the
floor, nothing is registered anywhere near her there and she still runs off at the same pixel.

Her cell reader also returns `0x03` for every x from 208 to 420, which is the signature of Aria's own lookup
clamping to the edge of its layer, so the bytes the bridge gets for the right-hand part of that room cannot be
trusted. That is the thread to pull: what the collision layer's width really is, and which of a room header's
three layer records (+0x08, +0x0C, +0x10) the hero's own code ends up reading.

**What the cells say.** Placing her along that row, her own reader (Aria's `sub_08001A00`, the same function its
hero uses) reports air from x 160 to 204 and `0x03` -- top and bottom bits, which the bridge answers as a full
wall -- from x 208 onwards, at her feet's row and at the rows of her head. The engine pushes her back to x 200
when she is placed at 204 or beyond. So the bridge says there is a wall from 208, and Aria's own hero walks from
204 to 234 as if there were none.

**What it is** (2026-11-14, later): the stretch from x 208 is the room's right-hand **wall**, and what Aria's own
hero is doing there is not walking: he has triggered the **door** at that edge, and the door's own code walks him
through the wall into 06-14. The door records say as much -- room 06-10's door 0 has the trigger cell (1, 0),
that is "beyond the right edge" (`python3 tools/aria_doors.py room 06-10`).

**That reading was wrong, and section 17 has what is really there.** Both parts of it were wrong: there is no
wall at x 208 (the room's collision map is air from y 112 to 159 all the way to the right edge, and Aria's own
hero walks that stretch at a steady 1.5 px a frame), and her width has nothing to do with it. The `0x03` her
reader returned came from probing at **room y 111**, which is a row of the wall above the doorway, not the row
she walks on; the 24 px are the width of a **hole in the floor** she falls into. Section 17 measures all of it:
the hole, why Aria's hero crosses it, and the door, which fires at room x 240 for anyone who gets there.

## 16. No story scene holds her (2026-11-14)

The lead's directive of the same day, "The story cutscenes come out", after the Clock Tower's Graham scene left
him without control while Graham walked to the exit for ever.

**What a scene is.** Aria's story scenes are **special object 0x20**, update cvaos `sub_0805B510` (found by
listing what was in the slots while the scene played in room 06-11, then looking the update up in the object
table at `0x084F0ED8`). Thirteen rooms hold one: 0, 26, 66, 67, 98, 141, 161, 180, 192, 242, 313, 325 and 342.
A scene takes the player through Aria's hold (`A_LOCK` `0x0200001B`, the priority byte that empties the player's
own key word) and gives it back when it is done. **VERIFIED.**

**The repair** (`src/samus/samus.c` `scene_check`): while she is the hero the unit walks the entity slots one
frame in four and deletes any scene it finds, through Aria's own `EntityDelete` so the scene's graphics go back
to Aria; if that scene had already taken the player, the hold is lifted. Soma's own game is untouched -- this
runs in her update only, so a scene still plays for him. `LIFE+0x68` counts the scenes removed, `+0x6C` the holds
lifted. `SM_MUT_KEEP_SCENES` leaves them alone.

**Measured** in room 161: with Aria's own hero the scene is in a slot and its hold stands at 7 and then 4 for as
long as the watch runs; with her the slot is empty within a few frames, the hold is 0, and with RIGHT held the
player's own key word reads RIGHT again. The lead's symptom is what the breakage shows: the hold stays at 4 and
her key word stays 0x0000.

**Checked**: `samus-scenes-mars-demo`, Soma first as the yardstick (the room really does hold a scene and it
holds him), then her. Breakage `SAMUS_SCENES_MUTATE=keep`.

**Not done, and the directive's own words cover it**: a scene that sets a story flag on its way out -- one that
opens a door or gives an item -- loses that too, because the unit deletes the scene rather than running it. No
such flag has been found to matter in the demo world, and none has been looked for. The opening in 00-00 is
already marked as seen by the arrival, so the scenes there do nothing to delete; the endings in rooms 325 and 342
are scenes of this kind and would be deleted too if she ever reached them.

### 16.1 A scene must be gone before its own first update (2026-11-14)

The lead, after playing the build of this morning: *"Graham's cutscene in the Clock Tower is broken again. The
music stops and the HUD disappears, but Samus isn't immobilized ... there's no music in the clock tower"*.

**What was wrong.** The unit walked the slots **one frame in four**, on the reasoning that a scene needs longer
than that to take control. It does need longer to take control -- but not to do damage. A scene's update
(`sub_0805B510`) dispatches one step of its own script each frame through the table at vanilla 0x085266D8,
indexed by the entity's +0x30, and the first step is what stops the room's music and takes the screen down for
the scene. One update of its own is enough. Deleting the entity afterwards removes the scene but cannot put the
music or the screen back, so the room is left silent, without its HUD, and with nobody holding Graham -- which
is what the lead met. One frame in four left a window of up to three updates, so whether a play was damaged
depended on which frame the scene landed on: it came and went between builds that had not changed.

**What it is now** (`scene_check`): the slots are walked **every frame**, so a scene is deleted in the frame it
appears and never gets an update of its own. The walk costs about three scanlines a frame.

**Measured** (2026-11-14): `samus-scenes-mars-demo` now judges that no slot holds the scene's update on **any**
of the 240 frames watched (it was written to judge that a scene appeared and was then removed, which is no
longer true of a build that removes it first), that the unit counted the scene it removed, and that her keys
reach the player. Its breakage (`SAMUS_SCENES_MUTATE=keep`) still fails. **What is not measured:** that the
music and the HUD survive a scene in play. Nothing in this session could make the scene run on the way in -- by
the room-request route it is removed before it ever updates, on this build and on the one before it -- so the
repair is judged on the window, not on the symptom. A scene already running and then taken away was measured
not to break Aria's standable objects in the next room (the lead's intangible platforms are **not** this).

## 17. The hole in 06-10's floor, and the two things that carry Aria's hero over it (2026-11-14)

Section 15 said she was stopped by a wall that Aria's own hero walks through, and then that she is too wide for
a door against a wall. Both were wrong, and this is what is there. It was found by decoding Aria's own collision
layer and reading its hero's collision routine in `ref/cvaos`, then measuring both heroes in the room.

### 17.1 The room, as Aria's own lookup reads it

**VERIFIED** (2026-11-14), by decoding the layer exactly as cvaos `sub_08001A00`/`sub_08001800` decode it --
room header, `bgInfo[1].pBgMetadata` (EWRAM 0x0200A094), its width and height (`unk_0`/`unk_1`: 1 means 30 cells
across and 26 down, otherwise 32 cells per unit), its tile map and, when `unk_2 & 2`, the **RAM** copy of the
collision table at 0x0200E0D0 and not the ROM one -- and checked against the engine itself: every byte below is
what her own bridge reports when she is placed on it (23 points along the row). The decoder is a spike,
`tools/spikes/samus-collision/room_map.py SECTOR ROOM [X0 X1 Y0 Y1]`, which prints any castle room's collision
layer; it drives the built image because the metadata is built when a room loads, not stored whole in the ROM.

Room 06-10 is 30 x 64 cells, 240 x 512 px. Along the row her feet are on (room y 160-167):

| room x | 128-175 | 176-191 | 192-239 |
|---|---|---|---|
| cell | `0x27` the gear floor (effect type 2, it carries) | `0x00` **air** | `0x03` solid |

Above that row, from y 112 to 159, the whole right-hand half is air: the doorway. The room's right edge is at
x 240, and the door record's trigger cell (1, 0) means "a screen beyond the right edge", so the door fires when a
hero's own x passes 240.

So there is a **sixteen pixel hole** in the floor between the gear floor and the solid, and nothing above the
walking row from x 128 to the room's edge.

### 17.2 What each hero does with it

**VERIFIED**, both on the demo image, walking RIGHT from the same place:

| | Aria's own hero | her |
|---|---|---|
| over the hole | dips **0.67 px** (frames 39-42, y 111.00 -> 111.67 -> 111.00) and walks on | falls at x 184, straight down |
| after it | x 241, where the door fires and he is in 06-14 | lands 34 px below, and bounces back to y 171 |

He keeps his footing because **his box is 12 px wide** (x +/- 6: Aria's hitbox table, read live). The hole is 16
px, so he is unsupported only while his centre is between about 181 and 186 -- five frames, in which Aria's
gravity takes him 0.67 px down -- and by 186 his right edge is over the solid at 192.

Her footing is decided under **her centre**: the bridge answers Fusion's clipdata from the one cell the query
names, and `stair_snap`'s `aria_surface` looks for Aria's surface under her centre alone (the lead's decision of
2026-11-12, "her feet follow Aria's floor under her centre"). A hole narrower than Aria's hero's foot is
therefore a hole to her and not to him. **This is the shape of the fault, and it is not about her width**: in
this room she is stopped 24 px short of the door because the hole is 16 px wide and she drops into it.

### 17.3 The other carrier: Aria's floor provider, and the great gear

**VERIFIED** (2026-11-14): Aria has a second way to hold its hero up, beside the collision map and the standable
list of section 14. A room object may register itself at **0x0201316C** (cvaos `gEwramData->unk_13110.unk_1316C`,
registered by `sub_08022088`) with a table of five functions at its `+0x10`; the hero's collision asks the
table's **floor** entry (`+0x08`) beside the map's own answer and keeps whichever surface is higher
(`ref/cvaos/src/code/code_08014548.c`).

In 06-10 the registered object is at EWRAM 0x0200166C and its floor function is vanilla **0x0805A748**, which is
not a cell lookup at all: it reads the object's centre (`+0x40`/`+0x44`) and radius (`+0x18`) and answers from
the **circle** -- 0 where the rim is not over the point, and the distance up to the rim, negative, where it is,
within a band of 8 px either side of the rim and while |dx| <= radius - 6. Measured live in 06-10: centre room
(96, 288), radius 64, so the rim's top is at y 224 and it spans x 32 to 160. That is the **great gear**, which is
what the lead meant by "Samus phased through the vertical gear". Its other three entries (0x0805A838, 0x0805A83C)
answer 0, so the gear is a floor and a ceiling to Aria's hero and never a wall.

**Tried and backed out** (2026-11-14), so that the next session need not try it again: the bridge was given the
provider -- `floor_solid_px` and `clip_at` asking the table's floor entry, in Aria's room pixels, only where the
map says air. It works as far as it goes: dropped on the rim at x 96 she gets four frames of "solid" out of the
gear's own function while she crosses the band at y 216-232. **She still falls through**, because answering
"solid" is not enough for Fusion: Fusion lands a falling Samus on the row it computes from its own 16 px block,
and the bridge hands it no surface row for a shape that is not a cell (`sm_check_collision_at`'s own snap path,
which does hand one, runs only while she is already standing). Landing her on the gear needs that row, and that
is the piece to write next. The change was reverted rather than shipped: it costs a ROM call on every air query
and buys nothing until the row is there.

### 17.4 What to do about the hole

Not done, and deliberately not chosen overnight. The faithful repair is to give her Aria's hero's **foot**: when
the cell under her centre is air, look for Aria's surface 6 px either side as well, and let her keep her footing
if either finds one. It must not go into `floor_solid_px` as it stands -- that function answers every query the
bridge makes, so a foot there would bridge a hole for her shots, her ceiling probes and her walls too, and would
contradict the lead's "under her centre" decision for the stairs. It belongs in the answer Fusion gets for the
probe under her feet while she is on the ground, and it needs its own check against Aria's own hero in this room
(he dips 0.67 px; she should dip no further).



## 18. The jump the castle's 45 degree stairs swallow (2026-11-14)

The lead's reports of 2026-11-12, *"Jumping while standing on stairs - sometimes she doesn't really jump"*, and
of 2026-11-14, *"most reliably when jumping while walking up them"*, *"maybe you're walking too slow when you do
the test jump?"*, with a video. **Reproduced, cause found, repaired** (section 18.4).

### 18.1 The room, and the kind of stairs

The video is the **Castle Corridor, 00-05**. Its staircases are **45 degrees** -- Aria cells `0x41` and `0x45`,
the bridge's `(b >> 6) == 1` steep case, rising a full 8 px per 8 px cell. **00-00's stairs, which `samus-stairs`
drives and section 12.3 measured, are 1:4.** The steep kind had never been tested, which is the whole reason
section 12.3 found nothing.

Two things about driving a probe there, both learned the hard way:

- **Walk her in; never put her there by Aria's room request.** The request does not place either hero where it
  is asked to in this room (asked for y 410 at x 8 it placed Aria's hero at y 159), and where its own choice
  overlaps the floor she is pushed **down** by whole 16 px Fusion blocks: at (30, 150), over a flat floor whose
  surface is y 160, Aria's own hero lands on it at 159 and she ends **32 px inside it**, stuck. Three repairs
  were built against that artefact before it was spotted. 00-00 works by the request only because its entry sits
  48 px clear above the floor.
- **Wait out the room-name banner.** Entering 00-05 it holds the player for about four seconds. A probe that
  does not wait reads a hero who will not move and concludes she is wedged (she is not).

### 18.2 The fault, measured

`tools/spikes/samus-slopes/jump45.py` walks her in -- New as Samus, the ride, the crossing, the elevator into
00-04, RIGHT through the door -- waits the banner out, and presses four jumps. **VERIFIED** (2026-11-14, the
demo image of `make demo-mars`):

| where | pose before | the four frames after the press | |
|---|---|---|---|
| standing on the flat below the stairs | STANDING | `04 04 04 04` | jumps |
| running on the flat below them | RUNNING | `0A 0B 1E 1E` | jumps |
| **running up the 45 degree stairs** | RUNNING | `00 03 03 03` | **nothing** |
| standing on those stairs | STANDING | `04 04 04 04` | jumps |

On the failing press Fusion's own input words show the button arriving (`gButtonInput` 0x11, `gChangedInput` 1)
and `gSamusData.slopeType` is 0x0011 (SLOPE_STEEP | KEY_RIGHT). Her pose goes to **SPOSE_STANDING** and back to
SPOSE_RUNNING: the jump is started and then cancelled inside the same frame. That is the lead's
"sometimes she doesn't really jump", and it is not a short jump -- where she really is on the ground her jump is
56 px on this room's flat against Aria's own hero's 48, and every one of eleven jumps pressed while running up
00-00's 1:4 stairs lifted her.

### 18.3 What cancels it, exactly

**VERIFIED** (2026-11-14) by recording the unit's own frame: her pose and Fusion's input word before
`SamusUpdatePhysics`, the pose and velocity it chose, the y and previous y the collision step then saw, and the
pose it left.

| | the pose handler | the collision step | end of frame |
|---|---|---|---|
| running on the flat | pose 3, edge 1 -> pose **0x0A**, yVelocity **214** | saw y 1656 prevY 1663 (UP) | pose 0x0A, y rising 16 q-px a frame |
| running up the stairs | pose 3, edge 1 -> pose **0x0A**, yVelocity **214** | saw y 1625 prevY 1631 (UP) | **pose 0x00, velocity 0** |

So Fusion arms the jump correctly in both cases -- the button edge arrives, `SamusRunning` sets
`FORCED_MOVEMENT_MID_AIR_JUMP`, `SamusSetMidAirPose` gives her the jump pose and the jump velocity -- and the
collision step then throws it away on the stairs.

**The collision step that throws it away is Fusion's own jumping check.** `SamusCheckJumpingCollision` (mf
samus.c), which runs because she is moving up, probes **her leading edge at her feet**:

```c
xPosition = gSamusData.xPosition + sSamusCollisionOffsets[collisionType][unk_4];
result = SamusCheckCollisionAtPosition(xPosition, gSamusData.yPosition, &nextX, &nextY, &var_0);
if (var_0 != 0 && result != SLOPE_NONE) {
    gSamusData.slopeType = result;
    gSamusData.yPosition = nextY;
    return SPOSE_LANDING_REQUEST;          /* the jump becomes a landing, on the spot */
}
```

Climbing any staircase, her leading edge is **inside the next step**: it is solid, and the bridge names it a
floor slope. So the jump is turned into a landing the frame it starts. Standing still on the same stairs her
leading edge is over the step she is already on, which is why that jump works, and on the flat nothing answers
as a slope at all.

### 18.4 The repair

**While she is rising, a floor slope is not named as one.** One line in `sm_check_collision_at`: when her
yVelocity is upward, the slope branch answers `FSLOPE_NONE` instead of a slope type. The cell's solidity
(`*pKind`) and everything her falling probes see are untouched, so her landings, the slopes she walks and her
walls are exactly as they were.

**Measured** (2026-11-14, the demo image of `make demo-mars`):

- all four jumps of `jump45.py` now start, the one on the stairs with her slopeType 0x0011 under her, and it
  rises as far as the same jump on the flat below the staircase;
- her climb of that staircase is **pixel for pixel what it was** (her feet on the surface at 416, 414, 411,
  408, 407, 404, 401, 398, 395, 392, 390, 387, 384 as before);
- `samus-stairs-mars-demo`, which drives 00-00's 1:4 slopes, is unchanged and passes.

The check carries it: `samus-stairs-mars-demo` session J walks her into 00-05 on her own legs, waits the
room-name banner out and presses the four jumps, judging that each starts and that the one made while running
up the stairs rises at least four fifths of the one made on the flat below them. Its breakage
(`SAMUS_STAIRS_MUTATE=jumpslope`, the build define `SM_MUT_NO_JUMP_SLOPE`) names a slope while she rises as
before, and J fails.

### 18.5 Repairs tried first, and why they were wrong

All were backed out. They are listed because each one looked right.

1. **Skip the floor snap on the frame the button edge is seen**, and **hold it off for four frames** around the
   press. No change: the snap is not what cancels the jump (the counters show it did not run, and the jump still
   died).
2. **Stop the snap writing `gPreviousYPosition`**, and **move that write by the snap's own delta**. The first
   makes jumps work and stops her climbing -- the write is what keeps her run alive across a slope -- and the
   second changes nothing. Fusion does see UP in both cases; the cancellation is further on.
3. **Lift her clear of the surface on the jump frame** (half a pixel, 2 px, 4 px). No change.
4. **Leave 45 degree cells to Fusion's own slope handling** (no snap on them). Jumps work and she stops
   climbing: measured, she walks level into the staircase, her feet at y 413.75 from x 65 to x 80 where Aria's
   surface has dropped to 405. Fusion's own steep floor slope is a 16 px block rising 16 px; Aria's 45 degree
   cell is 8 px rising 8, so Fusion cannot carry her up Aria's stairs by itself.
5. **Tell Fusion the cell is a slight slope**, and **tell it the cell is plain solid or plain air**. Neither
   changed the slopeType she ends up with, because the slope type Fusion keeps comes from
   `sm_check_collision_at`'s own answer, not from `clip_at`'s -- which is where the repair finally went.


## 19. Why no platform, gear or breakable floor held her (2026-11-14)

The lead, three plays running: *"Samus phased through the vertical gear and the breakable floor"*, *"The
platforms in the Garden are intangible, the vertical gears in the Tower are intangible, The breakable floors are
intangible and don't function"*. Section 14 gave her Aria's standable list and section 3 of the morning's note
claimed the gears and breakable floors with it. **That claim was wrong, and this is why.**

### 19.1 The fault

`plats_snapshot` turned each registered entity into a box with

```c
ex = *(volatile s32 *)(e + 0x40) >> 16;
ey = *(volatile s32 *)(e + 0x44) >> 16;
```

An entity's `+0x40`/`+0x44` are 16.16 and **camera-relative** -- the project has had that written down since the
gear work (section 17.3 reads the same fields and adds the camera). The boxes are compared against her **room**
position in `on_plat`, so every box was out by the camera.

**VERIFIED** (2026-11-14, 05-01, the first Floating Garden room from the Corridor, camera (0, 111)): the room's
four platforms sit at room boxes (112,116)-(160,128), (208,299)-(256,311), (368,155)-(416,167) and
(496,260)-(544,272); the unit kept (112,**6**)-(160,**18**), (208,**187**)-..., (368,**43**)-... and
(496,**150**)-... -- the x right only because that room's camera x is 0, every y out by the camera's 111.

**It was measured in the one room where the fault cannot show.** Room 251, where section 14 measured the list
working, has its camera at the origin, so there the camera-relative box and the room box are the same thing.
Every room the lead actually played had its camera somewhere else, so no platform, gear or breakable floor was
ever where the unit thought it was.

### 19.2 The second half: a box is a surface, not a block

With the camera added, `floor_solid_px` answered **the whole box** as floor, so a hero who ended up inside one
was pushed back out of it rather than stood on top. A standable object is a one-way platform: its **top** is
floor. `plat_floor` now answers only the top `PLAT_LIP` (4 px) of a box, while `clip_at` still hands Fusion the
whole box as its own `PASS_THROUGH_BOTTOM`, which is what lets a fall land on one.

### 19.3 Measured

**VERIFIED** (2026-11-14, the demo image of `make demo-mars`):

- **05-01, a Garden platform**: placed on one, her feet track its live top exactly as it carries her upward --
  110/109.75, 104/103.75, 98/97.75, 92/91.75, 88/87.75, 85/84.75, 83/82.75, 80/79.75 -- on the ground
  throughout.
- **06-14, next to the Clock Tower's lower save (06-15)**: its `0x32` objects at room y 416, the breakable
  floors. She lands at 415.75 against a box top of 416 and stands on it.

`samus-plats-mars-demo` gains session P, which stands her on one of 05-01's platforms and judges her feet within
2 px of its live top, on the ground, for 60 of 60 frames -- in a room whose camera is **not** at the origin, so
the fault cannot hide there again. Its breakage still fails. The judgment that compares the unit's box with the
registering entity's own box now adds the camera to both sides; before, it agreed with the bug.

## 20. What a removed story scene leaves behind (2026-11-14)

The lead, on the build with section 16.1's repair: *"Graham's cutscene doesn't start in the Clock Tower now, but
as soon as you enter, the beam graphics mostly disappear. Then once I reached the room with Yoko's scene, the HUD
graphics and music broke again."*

### 20.1 Yoko's room, and the damage

**VERIFIED** (2026-11-14, `tools/spikes/samus-castle/scene_hud.py`): the Clock Tower holds **two** scene rooms,
flat rooms **161** (Graham's) and **180**. Room 180 is Yoko Belnades' -- built with `SM_MUT_KEEP_SCENES` it plays,
portrait and all ("Hello, Soma.").

Her in room 180 on the build as it is: the unit removes the scene (`SCENES_GONE` goes to 1, Aria's hold to 0) and
**the HUD is left garbled** -- its frame replaced by blocks, its bar gone -- where the same route into any other
room leaves it whole. Built with the scene left to play, Aria takes the HUD down for the scene and **puts it
back** when it ends.

So Aria's scenes take the screen down on purpose and restore it themselves, and a scene we delete never gets to
restore anything.

### 20.2 Why removing it earlier cannot help

Section 16.1 moved the walk to every frame so that a scene never runs an update of its own. It does not: the
unit's counter shows the scene removed, and no slot holds its update on any frame watched. **The damage is done
by the scene's creation**, before there is anything in a slot to find. Deleting it sooner than "the frame it
appears" is not possible.

A repair therefore has to **put back what the scene took down** -- the HUD, the room's music, and whatever BG
palette the dialogue box left behind (measured: the BG palette hash after a removed scene matches neither the
room's nor the scene's). The next step is to find Aria's own end-of-scene path: the scene's update dispatches one
step of a script each frame through the table at vanilla 0x085266D8 indexed by the entity's +0x30, and the step
that ends a script is what restores the screen. Calling that, rather than deleting the entity under it, is the
shape the repair should take.

### 20.3 The beam graphics: reproduced, and it is the Garden

The lead, asked where: *"Not that entrance, the other one from garden"*, and *"just the beam itself goes, there's
a tiny bit of blue left over"*. That is the door between the Floating Garden and the Clock Tower (05-10 and
06-34), and the damage is done in **05-10**, before the Tower.

**VERIFIED** (2026-11-14): in 05-10 Aria holds OBJ slots **0 to 11** -- slot 10 among them, which is where her
beam, missile and flare tiles live (Aria tiles 0x340-0x37F). Her tiles there read `e0e9643124...` against
`b9502f2dd4...` in every other room measured, and her shots draw **dark and jagged with a little blue left**,
which is the lead's words exactly. Five Clock Tower rooms and the Corridor door into 06-33 are all clean, which
is why the first hunt found nothing: the fault is in the room next door, and the lead meets it on the way in.

The mechanism was already written down and is section 11.2's cost: the unit's claim on Aria's slots was dropped
so that a boss's run of eight could fit again, and slot 10 cannot be claimed either -- every run of eight in the
free range passes through 10 and 11 both. Nothing stops a room streaming over her tiles, and unlike her body,
which is copied into its window every frame, hers were loaded **once per arrival**.

**The repair**: load them again when Fusion asks for a new projectile (`gSamusData.newProjectile`) **and** Aria
holds slot 10. The frame before a shot needs them is the only frame they have to be right, and a room that never
takes the slot pays nothing. Loading them at the room load instead is too early -- Aria streams after it
(measured: the tiles were still wrong).

Measured in 05-10: with the repair her shots draw as clean blue rings; with `SM_MUT_NO_PROJ_RELOAD` they are the
dark jagged sprites above. `samus-beam-mars-demo` judges that Aria really does hold the slot there, that firing
loads her tiles again (they change), and that firing in 00-05, where Aria does not hold it, loads nothing.

**Found on the way, not repaired**: a fresh load gives a different set of tiles from the arrival's, because the
arrival loads them before her own record is applied. Her shot graphics therefore do not follow a beam she picks
up mid-play; they are whatever her equipment was at the arrival. With this repair they do follow it in any room
that takes slot 10, and not in any other, which is worse than either answer on its own and should be settled by
loading them when her beams change.

### 20.4 Before the Garden was named: what had been ruled out


**Not reproduced** (2026-11-14), on any route tried: her projectile tiles (Aria OBJ tiles 0x340-0x37F) and her
beam palette row are byte-identical before and after entering five Clock Tower rooms (06-33, 06-00, 06-10,
06-11, 06-14), over 180 frames in each, and through the **real door** from 00-30 into 06-33 rather than a room
request. Aria's OBJ slot table never gives slot 10 away in any of them. She fires in 00-05 and in 06-10 and the
shots draw correctly in both (pictures kept).

The known hazard is still there and is worth stating: section 11.2 dropped the unit's claim on Aria's OBJ slots
so that bosses could be created again, so nothing now stops Aria streaming tiles over slot 10, which is where
her beam, missile and flare graphics live -- and unlike her body, which is copied into the window every frame,
those are loaded **once** (`CTL+0x40` bit 1, `load_proj_gfx`). If Aria ever does take slot 10 the graphics stay
broken for good. That is the mechanism to look for when the lead can say where it happens.


## 21. The scenes go back in, held and skippable (2026-11-14)

The lead's directive of the same evening, after seeing what section 20 measured:

> Just so you know, the Fuse rando simply immobilizes Soma during cutscenes, but uses the New Game+ behavior
> where all cutscenes can be skipped by pressing start.

That replaces "The story cutscenes come out". It is the right answer to section 20: a scene that Aria runs and
ends puts the HUD, the music and the palettes back itself, which the unit could only have done by learning to
undo each one.

### 21.1 What was built

- **The unit stops deleting scenes.** `scene_check`'s body is behind `SM_MUT_DELETE_SCENES` now, off by default,
  so the old behaviour is still there for a measurement.
- **She is held while a scene runs** with nothing new written: she has read Aria's **player** keys since
  2026-11-13, and `SetPlayerInput` forces those to 0 for as long as anything holds the player. What had been
  lifting the hold was the unit's own `scene_check`, which is no longer doing anything.
- **START ends a scene**: Aria's own skip. Its scene update (cvaos `Object20Update`, vanilla 0x0805B510) lets
  START end a scene when **bit 1 of `gEwramData + 0x60`** is set -- the word Aria reads from the global save area
  and sets to 3 when a file is cleared. The Aria unit sets that bit at every entry into the adventure's play
  (`src/aria/crossing.c`, `aria_scene_skip_on`; at every arrival only until section 40 repaired it). Bit 0, the
  other half, is left alone: it is what the title and file select read, and this image has neither.

### 21.2 Measured

**VERIFIED** (2026-11-14, the demo image of `make demo-mars`, room 180, Yoko Belnades' scene):

| | Aria's own hero | her |
|---|---|---|
| the scene is in a slot while it plays | yes | yes |
| Aria's hold while it plays | 7 | 7 |
| the player's keys with RIGHT held, while it plays | 0 | 0 |
| START presses to end it | **1** | **1** |
| the scene afterwards, and the hold | gone, 0 | gone, 0 |
| the player's keys with RIGHT held, afterwards | 0x10 | 0x10 |

And the HUD is **whole** afterwards for both, where a deleted scene left it garbled (section 20.1): pictures in
`build/test/samus-scenes-mars-demo/`.

`samus-scenes-mars-demo` judges all of the rows above for both heroes. Two breakages:
`SAMUS_SCENES_MUTATE=delete` (`SM_MUT_DELETE_SCENES`) takes the scene away again and no slot holds it for her;
`SAMUS_SCENES_MUTATE=noskip` (`ARIA_MUT_NO_SCENE_SKIP`) leaves Aria's bit clear and START ends nothing. Both
fail, as they must.

The screen is not judged byte for byte between the heroes: their HUDs hold different things (her weapon counters
against his MP), so their palettes differ for good reasons.

### 21.3 What this does not cover

A scene's **flags** are now set by the scene itself, as they always were for Soma -- the earlier directive's
worry about a skipped scene's consequences does not arise. Not measured: the music through a skip (the HUD and
the hold were), and whether any scene in the castle takes longer than one START to end.

## 22. Her shot graphics move out of Aria's pool, and a platform is solid again (2026-11-14)

The lead, on the build of section 20.3: *"I still lost my beam graphics in the Clock Tower. I went to Death and
fought him, and his scythe graphics were a little corrupted as well, but he seemed to function fine. Once he was
dead, my beam graphics came back"*, and *"the garden platforms were solid now, but sort of weirdly so, if I
dropped on from too short a height I'd phase through, they were like half tangible"*.

### 22.1 Why loading her tiles again could not be enough

Section 20.3 loaded her projectile tiles again whenever she fired in a room that held Aria's slot 10. The lead's
report says what that missed: **a boss streams its own frames into its slots every frame.** Death holds a run of
eight slots, slot 10 among them, so her tiles were overwritten again the frame after each reload -- and her
reload was overwriting his, which is the corrupted scythe. Her beam came back when he died because his slots
were freed and the next reload stuck. Two sprites cannot share 64 tiles.

**VERIFIED** (2026-11-14), Aria's OBJ slot table read in play: sixteen slots with fixed tile bases --
0x000, 0x080, 0x100, 0x180 (Soma's four), 0x010, 0x090, 0x110, 0x190, then 0x200, 0x280, 0x300, 0x380 and
0x210, 0x290, 0x310, 0x390. They cover every tile of OBJ VRAM; entries 16 and 17 have base 0 and no tiles, which
is why claiming 16 "takes nothing away". **There is no free tile space in Aria's pool**, and no slot that a
boss's run of eight can avoid: section 11.2 established that for 11, and 10 is no better.

### 22.2 Where they live now

**Soma's own OBJ slot 1** (Aria tiles 0x0C0-0x0FF). Aria holds Soma's slots 0-3 for as long as she plays and
draws nothing from them, so no room and no boss is ever handed those tiles -- a boss's run of eight is taken
from above them. 0x000-0x0BF is left clear of her window on purpose: `weapons.c`'s simple OAM path wraps
Fusion's highest tiles round 0x3FF into it.

One thing does write there: Aria streams the player's own graphics into Soma's slots when a **room loads**.
Nothing touches them within a room, so the unit loads her projectile graphics again whenever the engine has
moved her -- a door, a room load, the first frame. The per-shot reload of section 20.3 is gone.

**The first attempt at this was backed out for the wrong reason.** `samus-weapons` and `samus-weapons-mars-demo`
failed on her missile, charge and explosion tiles, and that was read as the move breaking the weapon graphics.
It was not: **the check** reads her tiles and the effect cells at 0x3D0-0x3FF out of **one** buffer that began
at 0x340, which worked only while her window sat directly below the cells. Rebasing that buffer sent the cell
lookups outside it. The check reads the two regions separately now, and passes with the window moved.

**Measured**: `samus-weapons` and `samus-weapons-mars-demo` pass -- every tile and palette row her missile,
charged shot, bomb, power bomb and Screw Attack draw in the castle still equal the same weapon's on the station.
`samus-beam-mars-demo` judges, in a room that holds Aria's slot 10 and one that does not, that her window is
already exactly what loading it again would give. Its breakage (`SAMUS_BEAM_MUTATE=noreload`) stops the
room-load reload and fails. `samus-bosses-mars-demo` reads the same thing with Death in the room.

**What no check reproduces** is the lead's report itself: Death writing over her tiles *during a fight*. With
the window back inside Aria's pool (`SM_MUT_PROJ_TILES_IN_POOL`) neither check fails, because Death does not
write there in the frames after the room loads -- only once the fight is under way. The move rests on the slot
table (22.1) and on the lead's observation, not on a check that reproduces it.

### 22.3 The half-tangible platforms were a lip I added

Section 19.2 made only the top 4 px of a standable box answer as floor, on the reasoning that a hero inside the
box was "pushed back out of it instead of standing on it". That reasoning was wrong -- being pushed up out of a
platform **is** standing on it -- and the lip is what the lead met: a fall that ended inside the box below the
lip found air and went through, so the platforms were solid from a long drop and not from a short one.

The whole box is floor again. **Measured** on a Garden platform in 05-01, dropped from 6 px, 20 px and 40 px
above it: from 6 and 20 she lands and rides it up (her feet on its live top, 97.75/98, 81.75/82, 79.75/80); from
40 the platform has risen past her before she arrives and she goes by it, which is the platform moving, not the
floor failing.

## 23. The gears and the breakable floors: measured, neither repaired (2026-11-14)

The lead, after the build of section 22: *"Vertical gears are still intangible"* and *"Breakable floors are now
solid, but they don't break like they should when Soma stands on them"*. Both were taken; neither is repaired.
What follows is what was measured, so the next session starts from it.

### 23.1 The breakable floor does nothing at all under her

**Resolved in section 24** (2026-11-14, later the same day): the trigger is the word at `0x02013190`, which is
the standable object the hero stands on. The guess below that `sub_080421AC` decides the break is wrong.

06-14, next to the Clock Tower's lower save, holds three `0x32` objects at room y 416 (section 15's note). Each
hero was stood on one and the object's own 0x84 bytes watched for 90 frames. **VERIFIED** (2026-11-14):

- **Aria's own hero**: thirty-three of the object's bytes change, its flags byte `+0x58` goes 0x40 to 0x00 and
  **its slot empties** -- the floor breaks and the entity is deleted.
- **her**: **not one byte of the object changes**, and the slot still holds it.

Not "it breaks late" or "it breaks wrongly": nothing happens. The object does register itself as standable for
her (section 19 made that work, and the unit keeps its box), so `Object32Update` is running -- the registration
is inside it, a distance test against `gEwramData->unk_13110`'s own +0x40/+0x44. What never happens is the
break, which `sub_080421AC` decides from the hero's and the object's `+0x70` blocks.

**Two repairs tried and rejected, both measured:**

1. **Slot 0's `+0x74` and `+0x78`.** Aria's own hero has 0x08 and 0x25 there; her stand-in has 0x00 and 0x00
   (and six other bytes of the slot differ: `+0x0D`, `+0x4D`, `+0x55`-`+0x57`, `+0x6D`). Poking both to Aria's
   values changed nothing.
2. **Marking the standable entry as the one she is on.** Aria's hero code tests bit 3 of
   `unk_131AC[i]` for the entry its hero stands on. Writing her entry back into the list each frame with that
   bit set, and holding the count at 1, changed nothing.

So the trigger is neither of those. The next thing to read is `sub_080421AC` (vanilla 0x080421AC) against the
two heroes' `+0x70` blocks -- hers is `01 01 03 00 00 ...`, his `01 01 03 00 08 ...` -- and the five fields it
compares at +0, +2, +4, +5 and +6 of each.

### 23.2 The vertical gears are the shape, and it holds her now

**VERIFIED** (2026-11-14, room 06-10): the room registers a shape at `0x0201316C` -- object 0x0200166C, whose
method table (vanilla 0x0811868C) holds `{1, ceiling 0x0805A92D, floor 0x0805A749, 0x0805A839, 0x0805A83D,
0x0805A841}`. That is the great gear, and it is what the lead means by the vertical gears.

**Its floor function would not answer.** Read from its own code (vanilla 0x0805A748): it takes `(object, x, y)`
with x and y as 16-bit **room** pixels, converts its own camera-relative `+0x40`/`+0x44` to room pixels with the
16.16 camera words at `0x0200A098`/`0x0200A09C`, bails when the point is below the centre, and otherwise
measures the point against a radius at `+0x18`. Called from the unit it answered **0 at every point** of a fall
through the gear -- 566 calls, none solid -- with the point given as room pixels and again camera-relative.
Why it refuses from here was not established.

**So the shape is measured from the object's own fields instead**, which the function's own code says how to do:
centre `(+0x40, +0x44)` plus the 16.16 camera, radius `+0x18` as a **u16** (64 for the great gear; the earlier
reading of 90 was the field above it). And it is **not a circle to stand on**: Aria's own hero's feet rest on a
flat line about 62 px above the centre right across the gear (measured at seven x), so the floor is the rim's
top, flat, for |dx| <= radius - 6.

The bridge answers that line in `floor_solid_px` **and** in `clip_at` -- section 17.3's attempt had only the
first, which is why it could never land her.

**Measured**: she comes to rest on the gear, her feet 62.25 px above its centre against Aria's own hero's 62.0
in the same run. The gear **turns**, so the surface at one x moves: both heroes have been measured resting
anywhere from 48 to 63 px above the centre at the same x on different runs, and a profile taken across the gear
is not comparable between two sessions.

`samus-shape-mars-demo` drops each hero over the gear's centre from 10 px above its rim and judges that Aria's
own hero comes to rest above the centre (else the room proves nothing), that she does too -- which is what she
did not do before -- and that the two rest within 16 px of each other, which is what the rotation allows. Its
breakage (`SAMUS_SHAPE_MUTATE=noshape`, `SM_MUT_NO_SHAPE`) leaves the unit knowing nothing of the shape and she
falls past.

**Two constants are fitted, not derived**, and they are honest about it: the band is 8 px below the line, and
the line is 10 px below the rim because her feet come to rest at (band start - band width) -- measured by
varying the band and watching where she settled. The 10 is what puts her feet where Aria's own hero's are.

## 24. The breakable floors break under her, and every standable box was 16 px too wide (2026-11-14)

The lead, after the build of section 23: *"Breakable floors are now solid, but they don't break like they should
when Soma stands on them"*. Repaired, with a second defect found on the way.

### 24.1 The one word a breakable floor waits for

Read from the ROM, vanilla addresses (**VERIFIED** 2026-11-14, `tools/spikes/samus-life/dis.sh aria`):

- `Object32Update` (`0x080597DC`) does three things: while its `+0x0A` is 0 it runs its own state machine
  `sub_08059580`; it registers itself standable (`sub_08021278(obj, 1)`) while the hero's own `+0x40`/`+0x44` are
  within `0x001FFFFF` (32 px) of its own; and it ends in `sub_080421AC`.
- `sub_08059580` switches on `+0x0B` through a table of five at `0x080595BC`
  (`0x080595D0`, `0x080595F4`, `0x08059618`, `0x08059648`, `0x08059674`). **State 0 does nothing at all unless
  the word at `0x02013190` is this object**; when it is, the state advances, `+0x0D` is zeroed and sound `0x152`
  plays. States 1 to 4 then count frames in `+0x0D`, step `+0x65` and crumble it away.
- `0x02013190` is "the standable object the hero is standing on". Aria's own hero writes it inside its standable
  loop (`0x08014CD6`: `*(0x02013190) = entity`), for the one entry whose box its hero is on, and sets bit 3 of
  that entry's kind byte (`0x020131AC + i`) if bit 0 is already set.

So section 23.1's reading was right that `sub_080421AC` is in the update, but wrong about where the break is
decided: it is this one word, and nothing of ours ever wrote it.

**Measured before any code was written** (`tools/spikes/samus-castle/floor32.py`, room 06-14, the middle one of
its three floors, slot 0x24 at room x 112, y 416, 90 frames each; **VERIFIED** 2026-11-14):

| | states its `+0x0B` reaches | its slot after |
|---|---|---|
| Aria's own hero standing on it | 0, 1, 2, 3 then 0 | empty: it broke away |
| her standing on it | 0 only -- **not one byte of the object changes** | still filled |
| her, with `0x02013190` poked to the object by the probe each frame | 0, 1, 2, 4 then 0 | empty: it broke away |

The third row is the proof that this word is the whole trigger: nothing else about her was changed.

One thing that reading shows: the word is **set and cleared inside a frame**. Under Aria's own hero it reads 0
at every frame boundary while he stands on a breakable floor, because its hero writes it in its own update and
something clears it again before the frame ends. The object reads it in between.

### 24.2 The hitbox entry is an offset and a size, not two corners

The second find, from the same reading. `sub_08042030(out0, out1, ent)` copies the eight bytes of
`0x03001A58 + 8 * ent[0x73]` into two four-byte halves and hands its caller both; the hero's loop uses the
second half, which the unit also reads. But the loop reads them as **x offset (signed), y offset (signed),
width (unsigned), height (unsigned)**:

```
  flipped (+0x58 bit 6):  right = x - (s8)box[0];  left  = right - (u8)box[2]
  otherwise:              left  = x + (s8)box[0];  right = left  + (u8)box[2]
  either way:             top   = y - 1 + (s8)box[1]
```

The unit read `box[2]` and `box[3]` as a right edge and a bottom edge, so **every standable box it made was as
much too wide as the box's own left offset**. Measured in 06-14 (**VERIFIED** 2026-11-14): its three floors are
32, 32 and 16 px wide at room x 80, 112 and 136, which Aria's arithmetic puts at 64-96, 96-128 and 128-144; the
unit had them at 64-112, 96-144 and 128-152 -- overlapping, and each holding her a whole tile past its own right
edge. The same was true of every platform and gear in the castle.

### 24.3 What the unit does now

`plats_snapshot` (src/samus/samus.c):

- builds each box with Aria's own arithmetic above, the mirror included, so a box is the width its own hitbox
  entry gives;
- tests every registered entry, not only the first four it keeps a box for, against **Aria's own standing
  window** (`0x08014C62`-`0x08014CDA`): her room x between the box's edges, her feet from the top line (one px
  above the box) to eight px below it, widened by the entry's kind byte -- bit 1 adds the entity's own `+0x4E`
  plus one above, bit 2 adds eight below;
- writes the first entry that answers to `0x02013190` (and to its own record `0x0203F670`, with a frame count at
  `0x0203F674`), and writes 0 there when none does.

Her position is the one her last update left, which is what Aria's own loop tests too: its hero has already
moved by the time the objects run.

**Measured after** (`samus-floor-mars-demo`, 150 frames; **VERIFIED** 2026-11-14): the boxes are 96-128 and
128-144, each the width its own floor's hitbox entry gives; the floor under her reaches states 0, 2, 3, 4 and its
slot empties, where Aria's own hero takes it through 0, 1, 2, 3, 4 and empties it; the unit named that entity on
37 of the 150 frames (it is named until the floor is gone, after which she comes down on the neighbour at x 80
and that one is named).

**Two differences from Aria, both deliberate and neither measured to matter:**

- **The word is not cleared again inside the frame.** Aria sets it in its hero's update and clears it before the
  frame ends; the unit sets it in her update and leaves it, so between frames it holds the entity rather than 0.
  Nothing read it wrongly in 150 frames of standing on, breaking and falling off one.
- **Bit 3 of the kind byte is still not set.** Aria's hero sets it for the entry its hero stands on when bit 0 is
  already set. Section 23.1 measured that bit on its own to be inert for the break, nothing else measured needs
  it, and the unit's snapshot drops and reorders entries, so the index to write it at is not the index Aria
  registered at. If some other standable kind turns out to need it, the entry index has to be kept alongside the
  box first.

### 24.4 The check

`samus-floor-mars-demo` (`tools/emu_checks/samus_floor.py`), two tracer sessions on the demo image, each under a
minute, in 06-14 next to the Clock Tower's lower save:

- the room holds its three breakable floors at room y 416, else the room proves nothing;
- **N** (Aria's own hero) takes the middle one past state 0 and empties its slot -- the yardstick that this is a
  floor that breaks when stood on;
- **S** (her, walked in from New through the ride and the crossing) does the same;
- **S** the unit named that entity, both to Aria and in its own record, while she stood there;
- **S** every box the unit kept is exactly the width its own floor's hitbox entry gives, which is what the 16 px
  too wide of 24.2 would fail.

Breakage `SAMUS_FLOOR_MUTATE=nostanding` (`SM_MUT_NO_STANDING`): the unit names nothing, as before, and the floor
never leaves state 0. **Measured**: the three S judgments fail and the N ones pass.

## 25. An Aria OBJ slot is four strips of sixteen, and her window straddled one of Aria's (2026-11-14)

The lead, on the build of section 24: *"The beam does persist throughout the clock tower and after Death. But
there are broken graphics all over now. The boss doors, many parts of enemy sprites, canisters, breakable
objects."* Section 22 moved her projectile window out of Aria's pool and into "Soma's own OBJ slot 1". It is not
in one slot at all, and that is the fault.

### 25.1 The slot geometry, read from the ROM rather than inferred

**VERIFIED** (2026-11-14, `tools/spikes/samus-life/dis.sh aria`): `GetVRAMOffset` (vanilla `0x0803D8B4`) takes a
slot index and reads the flags halfword at `0x02012FEC`. With bit 0 clear it returns `(flags & 4 ? 0x200 : 0) +
(flags & 2 ? 0x80 : 0x40) * slot`; with bit 0 **set** -- which is what the castle runs (`0x0001`, measured in six
rooms with both heroes) -- it returns that offset plus the **u16 at `0x080E2B04 + 2 * slot`**:

| slot | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | 0x000 | 0x080 | 0x100 | 0x180 | 0x010 | 0x090 | 0x110 | 0x190 | 0x200 | 0x280 | 0x300 | 0x380 | 0x210 | 0x290 | 0x310 | 0x390 |

Sixteen slots over 1024 tiles is 64 tiles each, and those bases interleave by 0x10, so **a slot is sixteen tiles
wide and four rows tall in the 32-tile-wide OBJ grid**: four strips of sixteen at base, base+32, base+64,
base+96. Section 22.1 had the table right and drew the wrong conclusion from it.

So a window of hers that is **sixty-four tiles in a row** is two whole rows of the grid, which is half of one
slot and half of another:

- `0x0C0-0x0FF` (section 22's): `0x0C0-0x0CF` and `0x0E0-0x0EF` are slot 1's, but `0x0D0-0x0DF` and
  `0x0F0-0x0FF` are **slot 5's**, which is Aria's to hand out;
- `0x340-0x37F` (before that): slots 10 and 14, both Aria's.

### 25.2 Measured, and photographed

**VERIFIED** (2026-11-14, `tools/spikes/samus-castle/slot5.py` and `objtiles.py`):

- Aria holds slot 5 in all three castle rooms measured, and **draws from the half of it her window covered**:
  OAM entries at tiles `0x0D1`-`0x0D4` in 06-10 and 06-14.
- Reading the whole of OBJ VRAM in six rooms with Aria's own hero, the strips `0x0D0-0x0DF` and `0x0F0-0x0FF`
  **differ from room to room** -- Aria streams something new into them at every room load -- while
  `0x0C0-0x0CF` and `0x0E0-0x0EF` do not.
- The damage, in a picture: in 06-14 the only pixels that differ between the two builds are the 16x16 of a
  **wall torch** at the top right, whose flame is drawn as a beige blob with her window at `0x0C0` and as a
  flame without it (`build/samus-castle/objtiles/slot-collision.png`). That is the lead's "canisters, breakable
  objects" exactly.

### 25.3 Soma's four slots are not free either

The lead's rule (2026-11-14): *"There should be plenty of Soma-specific graphics you can use for Samus. You
should be swapping out Soma specific graphics only, since he's the only thing guaranteed not to appear while
Samus is in use."* That is the right rule, and slots 0-3 are not that.

The window was put in **slot 2** (`0x100`, `0x120`, `0x140`, `0x160`) first, one of the player's four, whose
contents are the same in all six rooms measured. It still broke something: **VERIFIED** (2026-11-14) Aria draws a
wall candle in 00-05 out of tile `0x109` -- inside slot 2 -- with both heroes, and her window mangled it
(`build/samus-castle/slot5/slot2-sprite.png`: the candle's stand drawn as brown and grey blobs). Under Soma, OAM
also draws from `0x100-0x10F` in room 157 and from `0x140-0x14F` in room 5. The player's slots hold the player's
sheet, and Aria draws other things out of it.

What *is* Soma-specific is **slot 15** (`0x390` and up), where his own animation frame is uploaded for drawing
(the unit's own `SOMA_W` test is "tile >= 0x380 with bit 4 set", which is exactly that slot). Her body window
`0x380-0x3FF` already covers it -- and slot 11 with it, which is the half of her body window that is Aria's, and
is still open (25.5).

### 25.4 What the unit does now

Her projectile window is **one whole slot that the unit claims**, laid out the way Aria lays a slot out:

- `PROJ_TILE` is `0x310` (slot 14) and `PROJ_MAP(n) = PROJ_TILE + (n & 15) + ((n >> 4) << 5)`, so Fusion's
  projectile tiles `0x80-0xBF` land in the four strips `0x310`, `0x330`, `0x350`, `0x370`;
- `load_proj_gfx` copies them a strip of sixteen at a time, and the flare's two eight-tile runs (Fusion
  `0x94-0x9B` and `0xB4-0xBB`) each sit inside one strip, so each is still one copy;
- `obj_slots` claims slot 14 alongside Aria's spare 16, and puts her tiles back into it the frame it takes it.
  Claiming one slot of 4 to 14 (15 is Aria's own) still leaves a boss its run of eight: 5-12, 6-13 and 7-14.

**The packing has to keep both neighbours.** A tile's neighbour to the right is +1 and its neighbour below is
+32, in Fusion's grid and in Aria's alike, so Fusion's two rows of thirty-two have to go into the slot's four
strips as **strip = 2 * (column >> 4) + row**: each Fusion row's left half to strips 0 and 1, its right half to
strips 2 and 3. The first version packed them the other way round (strip = 2 * row + half), which keeps every
sprite one tile tall right and **tears every taller one** -- `samus-weapons` caught it at once, on the charged
shot, reporting Fusion tiles no station sprite ever drew.

What the packing cannot keep is a sprite whose run of tiles crosses **column 15**, which is a seam in the slot
and not in Fusion's grid. None of hers does: the unit counts them (weapons block `+0x80`) and the count is **0**
over every weapon fired in the probe and in both of the check's rooms, and the widest case measured sits exactly
at the seam (Fusion tile `0x0AE`, two tiles wide, column 14). It is counted rather than assumed, and
`samus-slots-mars-demo` judges it stays 0.

**Measured after**: Aria's table marks slot 14 in use in all three rooms and the unit's claim bit is set; no OAM
entry but hers draws from its strips; the wall candle in 00-05 is pixel for pixel what Aria's own hero sees; and
in both of `samus-slots-mars-demo`'s rooms **every one of the 1024 OBJ tiles outside her own two windows is
byte-identical to what it holds for Aria's own hero** -- she writes none of Aria's. With the old window
(`SM_MUT_PROJ_TILES_IN_POOL`) 64 of them differ, from `0x0C0` up.

### 25.5 Still open: her body window

Her body window `0x380-0x3FF` is slots **11 and 15**. Slot 15 is Soma's own frame slot and safe; slot 11 is
Aria's, and every run of eight a boss can take in 4-14 passes through it, so a boss shares sixteen tiles with
her body -- which is copied into the window every frame, so the boss loses. That is the lead's *"Death isn't
quite right either, some of his graphics are broken"*. Section 11.2 rejected claiming slot 11 because it leaves
no run of eight at all; the answer is to move her body into slots the unit claims, which is 128 tiles and two
slots, and claiming two of 4 to 14 leaves a run of eight only if they are 4 and 5. Not attempted here.

## 26. The gear is a circle, and a hero jumps up through it (2026-11-14)

The lead, on the build of section 23: *"The vertical gears are just not quite right. I bump my head on the top
from the bottom, and their platform doesn't match the curve of their visual geometry."* Both are section 23's
doing, and both are read out of the ROM here rather than fitted.

### 26.1 The shape's floor function, read in full

**VERIFIED** (2026-11-14, `tools/spikes/samus-life/dis.sh aria 0x0805A748`). It takes `(object, x, y)` with x and
y as 16-bit room pixels and does this, in order:

1. `cx, cy` = its own `+0x40`/`+0x44` (16.16, camera-relative) plus the 16.16 camera words at `0x0200A098` and
   `0x0200A09C`, taken to whole pixels **towards zero** (it negates, shifts and negates again for a negative),
   not by an arithmetic shift;
2. nothing is answered when `y > cy - 4`;
3. `r` = its `+0x18` read as a **signed halfword** (64 for the great gear);
4. nothing when `|x - cx| > r - 6`, nor when the distance from `(cx, cy)` -- a real square root, the BIOS one at
   `0x080D8158` -- is outside `r - 8 .. r + 8`;
5. **nothing while the hero is not falling**: it reads the hero entity at `0x02013110` and returns 0 when its
   `+0x4C`, its 16.16 y velocity, is negative. That is point 5 and it is the whole of why section 23.2 got 566
   calls and 566 zeroes out of it: the unit's stand-in entity does not carry her Fusion velocity there;
6. its answer is `(cy - y) - sqrt(r * r - dx * dx)`, negative above the surface. **So the surface is the
   circle**, `y = cy - sqrt(r * r - dx * dx)`, and the answer is how far the hero has sunk into it -- which is
   what Aria's own hero is pushed back up by.

Section 23's flat line about 62 px above the centre came from measuring Aria's own hero at seven x on a turning
gear, and was wrong at every x but the middle: at `|dx| = 48` the circle is 22 px lower.

### 26.2 What the unit does now

`shape_surface` is the same arithmetic: the pixel conversion towards zero, the signed radius, `y <= cy - 4`,
`|dx| <= r - 6`, the circle by Aria's own square root (`sm_aria_sqrt`, the ROM's `svc 8` wrapper, added to
`symbols.txt`), and **point 5 read from Fusion's hero instead of Aria's** -- her `gSamusData` y velocity, the
same field section 18's stairs repair reads. Floor for `SHAPE_BAND` (16) px below the surface: at least one of
Fusion's 16 px blocks, so a landing cannot be snapped past it, and no more, because everything the bridge calls
floor is also a wall to Fusion's side probes.

`clip_at` answers **`FCLIP_PASS_THROUGH_BOTTOM`**, not solid. That is the head bump: solid from every side is a
ceiling as well as a floor.

**Measured** (`samus-shape-mars-demo`): dropped at seven x across the gear her feet come to rest within **a
quarter of a pixel** of the circle at four of them (`|dx|` 32 and 48: 232.75 against 233, 245.75 against 246),
and the surface falls 13 px between `|dx|` 32 and 48, which a flat line does not. Put **inside** the solid band
she passes through it; with `SM_MUT_SHAPE_SOLID` she is held at the rim instead. With `SM_MUT_SHAPE_FLAT` only
two of the seven are on the circle; with `SM_MUT_NO_SHAPE` she falls past the gear at six of the seven.

### 26.3 Open: she slips off the top of the arc

**VERIFIED** (2026-11-14): at `dx` 0 and 16 she lands on the gear for exactly one frame -- pose LANDING, feet at
223.75 against the circle's 224 -- and is airborne again the next frame, coming to rest on the room's own floor
at 239.75, sixteen pixels below the arc.

The cause is in the frame trace. Fusion probes her **foot edges**, not her centre, for whether she is still on
the ground, and her feet come to rest a quarter of a pixel **above** the floor row that caught her, so the whole
row her feet are on is the row above the surface. Away from the top that costs nothing, because the arc rises on
one side of her and that edge's probe is below the surface there and answers floor. At the top of the arc the
surface falls away on **both** sides, so both edge probes are above it and Fusion drops her.

Tried and rejected, measured: making the row above the surface floor as well (`y >= top - 1`) fixes the top and
moves the same failure out to `|dx| = 32`, because her feet then rest a row higher again. The treadmill is the
quarter pixel; the fix has to come from the landing, not the floor test. The check judges four of seven on the
circle and none more than 20 px off, and says so.

## 27. One pixel of grace at her foot edges (2026-11-14)

Section 26.3's open fault, repaired, and it is the same mechanism the lead met on the Garden platforms.

**VERIFIED** (2026-11-14): Fusion asks whether she is still on the ground at her **foot edges**, not under her
centre, and her feet come to rest a quarter of a pixel **above** the floor row that caught her -- so the whole
row her feet are on is the row above the floor. On Aria's own terrain that costs nothing: terrain is 16 px
blocks, and the row above a block's top is inside the block above it. On a standable box or the gear's arc
there is nothing above, so both edge probes read air and Fusion drops her.

Away from the top of the arc the gear rises on one side of her, that edge's probe is below the surface and
answers floor, and she stays. At the top the surface falls away on **both** sides, so both edges are above it.

The repair is one pixel of grace **in `clip_at` only**: a point one pixel above a standable box or the shape's
surface answers as that one-way platform too. `floor_solid_px` is untouched, so the landing itself is not moved
-- which is what made section 26.3's `y >= top - 1` attempt a treadmill, since that moved her feet up a row as
well and the same failure reappeared at `|dx| = 32`.

**Measured** (`samus-shape-mars-demo`): at the top of the arc her feet now come to rest at 223.75 against the
circle's 224, where before she slipped to the room's own floor at 239.75. Five of the seven places across the
gear leave her standing where she was put, and at **every** one of those she is on the circle within a quarter
of a pixel. Taking the pixel away again landed two of them 16 px low.

**Withdrawn the next day.** The pixel of grace is what broke *walking* on the gear, by Fusion's own rule for a
one-way surface, and it is gone: section 29. What it was for -- her foot edges finding air on a curve -- is
answered there instead, at her centre.

**Not reproduced**: the lead's *"The Garden platforms seem better but I still fell through a little bit."*
`samus-plats-mars-demo`'s session D sets her down over one of 05-01's platforms from four heights and then rides
one for 240 frames -- a whole up and down -- counting the frames she was off the ground with its box still under
her. It is **0 with the grace and 0 without it**, so that session does not reproduce the report and is cover
rather than evidence. The grace may well have repaired it, since the mechanism is the same; only the lead's next
play can say.

## 28. Her body window leaves Aria's slot 11 (2026-11-14)

The lead: *"Death isn't quite right either, some of his graphics are broken."* Section 25.5 named the cause: her
body window was `0x380-0x3FF`, which is slots **11 and 15**. Slot 15 is Soma's own frame slot and safe; slot 11
is Aria's, and **every run of eight a boss can take passes through it**, so a boss shared sixteen tiles with a
body that is copied into its window every frame. The boss lost.

### 28.1 Where it went

Into **two slots the unit claims**, laid out as section 25 lays the projectile window out: Fusion's four rows of
thirty-two split down the middle, the left-hand sixteen columns of each row into one slot and the right-hand
sixteen into the other, so a tile's neighbour to the right stays +1 and its neighbour below stays +32.

Which two took measuring. Slots 4 and 5 were tried first and **cannot be claimed**: Aria already holds 0 to 5,
and often 6 to 9, in every castle room measured, so the claim silently did nothing and her body wrote over
Aria's tiles -- 248 of them in 06-14 (`samus-slots-mars-demo` caught it). The slots the unit can actually take
are the high ones. It claims **12 and 13** for the body and **14** for the projectiles, leaving 4 to 11 free.

**Measured**: Death is in the Clock Tower for her with 2444 HP, the same as for Aria's own hero, and the slot
table shows her three claims held in both of the check's rooms. Her six body parts start at Fusion tiles 0, 32,
20, 52, 64 and 96 -- two of them inside a run of sixteen -- so `gfx_part` copies each part in pieces that stop
at the seam, and `life.c`'s two dying-pose pieces (Fusion tiles 0x48 and 0x68) are in columns 8 and 9 and so are
still one copy each.

### 28.2 The seam, counted

A window of sixteen-column runs tears any sprite whose tiles cross a seam. The unit counts those (weapons block
`+0x80`), now for body sprites as well as projectiles, and the count is **0** through every weapon, pose and
Screw Attack frame `samus-weapons` drives, in both worlds, and in both of `samus-slots-mars-demo`'s rooms. Both
checks judge that it stays 0.

### 28.3 What this does not fix, and one thing to watch

The lead's *"he doesn't seem to have his second phase. He just dies after his first scythe is broken"* is **not
addressed**. It is not slot pressure: he reported it on a build where the unit claimed only Aria's spare 16, so
there were slots to spare.

**To watch**: during Death's fight Aria's own hero leaves slots 12, 13 and 14 free; with her three claims the
table is full. Nothing measured needs them, and Death is created and keeps his HP, but a second phase that asks
the allocator for more would have nothing to take. If the lead's next fight still ends at the first scythe, that
is the first thing to measure.

**Death is two entities, and they split one HP pool.** The lead, 2026-11-14, asked why the check reported 2444
"when it should be 4444". Both numbers are real and the check's was the partial one. **VERIFIED** (2026-11-14):
`InitializeEnemyFromDNA` (vanilla `0x0806B04C`) reads a 36-byte row at `[0x0806B0A4] + 36 * ent[0x36]` and puts
its `+12` into the entity's `+0x34`; the table is at `0x080E9644` and **id 107's HP is 4444**. In room 157 two
entities carry id 107: slot 0x1E, whose update is Death's own `0x080BF5FC`, with **2444**, and slot 0x21, update
`0x080BD358`, with **2000**. 2444 + 2000 = 4444. The second is almost certainly the scythe.

That is a lead on the second phase, and it is the same for both heroes at the moment the room loads, so whatever
goes wrong goes wrong during the fight. The check now reports Death's own entity and the total per DNA id beside
"biggest HP", and judges that the totals match between the heroes.

## 29. Walking on the gear: Fusion's rule for a one-way surface (2026-11-15)

The lead, after playing the image of 9d94e36: *"Vertical gears: Almost. I can see that they have the curved
geometry now, but Samus still falls through when she tries to walk on them."*

### 29.1 What Fusion asks

**VERIFIED** (mf `SamusCheckWalkingSidesCollision`, `ref/mf/src/samus.c`, read): while she runs with no slope
under her, Fusion probes the point one sub-pixel **below** her leading foot edge. When that point is an ordinary
solid block she stands. When it is a one-way block (`COLLISION_PASS_THROUGH_BOTTOM`, which is what the bridge
answers for a standable box and for the shape's arc) it asks a second question: the point one sub-pixel
**above** her feet. If that is one-way as well she is taken to be *inside* the platform rather than on it, and
the function returns `SPOSE_MID_AIR_REQUEST`. Fusion's own one-way platforms are single blocks, so the row above
one is air and the second question never fires.

Section 27's pixel of grace made every one-way surface answer one-way **one pixel above itself**, which is
exactly the row that must be air. So every frame she walked on the gear asked Fusion to take her off the ground.

### 29.2 What that cost on the arc

**Measured** (`tools/spikes/samus-castle/gearwalk.py`, frame by frame in 06-10, the great gear at (96, 288)
with radius 64): standing still she is held on the circle. The first frame she runs, her pose goes to
`SPOSE_MID_AIR` and `standingStatus` to mid-air. Fusion's landing then cannot recover her, because a one-way
block is landed on only by **crossing its top** (`gPreviousYPosition < nextY`, mf `SamusCheckLandingCollision`)
and she is already below it: she slid down the inside of the gear and out of the bottom of the band, 4 px a
frame, exactly the lead's report. Widening the band to the whole inside (`SHAPE_BAND=64`) changed nothing,
which is what ruled the band out as the cause.

Aria's own hero, walked the same way, is the yardstick: he keeps his feet on the circle and **slides back down**
when the arc gets steeper than he can climb (measured: from dx -40 he climbs to dx -31 and slides back, his feet
within 4 px of the circle throughout -- he moves in whole pixels).

### 29.3 The repair

Two changes in `src/samus/samus.c`, both small:

1. **The grace is gone** (`PLAT_GRACE` now 0; `SM_MUT_EDGE_GRACE` puts it back). Nothing is answered one-way
   above its own surface any more.
2. **Her own probes ask about the arc under her centre** (`shape_surface`, `SM_MUT_SHAPE_EDGES` the old way).
   Aria asks this surface at its hero's single x; Fusion probes her foot edges as well, and on a convex arc the
   edge behind her is below the surface her feet are on -- 7 px of it at the flank, far more than a pixel of
   grace could ever cover. Within her half-width (8 px) the answer is the surface under her centre, which is
   where her feet are and the one point Aria's own hero asks about.

`stair_snap` then does the rest: while she is on the ground her feet follow Aria's surface under her centre, so
she rides the curve up and down.

A third change answers the arc's **exact row** to `sm_check_collision_at` instead of the clamp to the top of
Fusion's 16 px block (`SM_MUT_SHAPE_CLAMPED` the old way). It is argued from mf's own convention rather than
from a failing check: the air case of that function only tests rows inside cells that have a top, and the gear
hangs in open air, so without it Fusion is told the block boundary, and `SamusCheckLandingCollision` adds
`BLOCK_SIZE - ONE_SUB_PIXEL` to that -- a landing quantised to 16 px, which in one session put her 9.75 to
12.75 px inside the gear at three of the seven drop places. **Measured** (the spike's sweep of fourteen falls
from 12 and 32 px up at seven x): 11 land on the circle exactly with it, 6 without it. Be plain about this one:
`samus-shape-mars-demo` passes with and without it, because where a drop lands also depends on her previous y,
so no check proves it. **INFERRED** from mf's source, with that sweep as support.

### 29.4 What is judged

`samus-shape-mars-demo` now walks her across the gear from each flank (34 frames, the best of three attempts,
an attempt ending at the first frame one of 06-10's own enemies throws her):

| | frames over the gear | off the ground | worst off the circle | px across |
|---|---|---|---|---|
| from dx -40, holding right | 34 | **0** | **0.00** | 75 |
| from dx +40, holding left | 34 | **0** | **0.00** | 63 |
| Aria's own hero, from dx -40 | 34 | - | 4.0 | 11 (he slides back) |

`samus-plats-mars-demo`'s session D now walks her along one of 05-01's platforms too, since a standable box is
one-way for her in the same way: she sinks **0.0 px** below its live top over the 14 frames her x is over it.

Breakages: `SAMUS_SHAPE_MUTATE=grace` puts the pixel back (32 of the 34 frames off the ground),
`SAMUS_SHAPE_MUTATE=edges` asks at each probe's own x (29 of 34), and `SAMUS_PLATS_MUTATE=grace` sinks her 12 px
below the Garden platform she walks along. The `nograce` breakage of section 27 is gone with the grace itself.

## 30. Only what Aria says may be hit (2026-11-15)

The lead, in the same report: *"Death: Almost. It seemed that his body was vulnerable during phase 1 when only
the scythe should be vulnerable until phase 2."*

### 30.1 Aria's own rule

**VERIFIED** (cvaos `sub_080421AC`, vanilla 0x080421AC, read; reached from `EnemyDeathUpdate` 0x080BF5FC and
from every other enemy update, which call it at the end of their own update unless their +0x3E bit 1 is set):
Aria keeps two channels apart, each with its own bit of the byte at entity **+0x72**:

- the entity's attack reaching the player: skipped when the player's +0x72 has bit 1, or **the entity's** has
  bit 1;
- the player's attack reaching the entity: skipped when the player's +0x72 has bit 1, or **the entity's +0x72
  has bit 2**.

Only after that gate does it test the boxes (`sub_08041BDC`) and call the entity's own hit handler -- the word
at +0x80, which in that step's terms is its collision block's +0x70 plus 0x10. The handler itself has no
invulnerability of its own: Death's (0x080BF4AC) and his scythe's (0x080BF504) both hand straight to the shared
damage step (0x0806E218), which subtracts the damage, sets the flash counter at +0x2D and answers whether the
entity died. So **+0x72 bit 2 is the whole of "the player cannot hit me"**, and nothing of ours read it.

### 30.2 Measured

Room 157, Death's fight running (his state machine at +0x0A advancing, his body and his scythe both moving),
600 frames (`tools/spikes/samus-castle/deathflags.py`):

| | +0x72 | |
|---|---|---|
| his body (update 0x080BF5FC, HP 2444) | **0x07** for every frame, entrance and fight alike | bit 2 set: out of reach |
| his scythe (update 0x080BD358, HP 2000) | 0x05 during his entrance, **0x01** from frame 120 | bit 2 clear: in reach |

An enemy still spawning holds the bit as well (room 251's slot 0x1B at 0x07 with 30 HP, 0x01 once it is on its
feet), so this is not a boss rule.

Her beam reaches his body easily: he descends to her level (measured, his y from 32 to 178 and back while she
stood at 191), and a shot aimed upward goes through it. **With the bit ignored, firing upward under him for 240
frames landed 34 hits and took his 2444 to 2352**; this is also the answer to the earlier report of 28.3, *"he
doesn't seem to have his second phase. He just dies after his first scythe is broken"* -- his body's HP had been
draining the whole time.

### 30.3 The repair and what is judged

One test in `enemy_box` (`src/samus/weapons.c`): an entity whose +0x72 has bit 2 cannot be hit, as Aria's own
step requires. `SM_MUT_HIT_ANY` is the old way.

`samus-bosses-mars-demo` drives his first phase: she is stood under his body and fires upward for 240 frames.
It judges, from Aria's own data in the same frames, that his body holds bit 2 and his scythe does not (else the
room proves nothing), that she really fired (her projectile step ran 228 times and 11 hits landed elsewhere),
and that **his HP does not move**: 2444 at every one of the twelve rounds. `SAMUS_BOSSES_MUTATE=any` takes his
HP down to 2352 in the same frames.

### 30.4 Two checks were leaning on hits Aria does not allow

The gate made `samus-damage-mars-demo` and `samus-weapons` fail, and both for the same reason: they were built on
hits Aria itself would have refused. Neither judgment was weakened; both set-ups were put right.

- **`samus-damage`** hit an enemy, then raised *that* enemy's defence and fired again. A hit leaves the enemy
  flashing (+0x2D) and out of reach (+0x72 bit 2), and the first hit can be the end of it: measured, the slot
  was empty 16 frames later and another enemy had taken it, with its own defence of 1. The second pass used to
  land inside that window, on an entity the check had resurrected by writing its HP back. Now **every** live
  enemy is given the raised defence on every frame of the second pass, so whatever her shot reaches meets it:
  the hit takes 1 against a defence of 100 where it took 14 against 1.
- **`samus-weapons`** jumped her into enemies for the Screw Attack's contact. With the gate, the corridor's
  zombies survive her power bomb's blast while they are rising, so they were still there afterwards: measured,
  she was hit 13 times in 30 attempts, stayed in the ball for every one of them (poses 0x0D, 0x0E, 0x10 and
  0x12 only) and never reached the pose the step is about. The step now re-enters corridor 00-00 first, which
  puts her on her feet among fresh zombies: she reaches the Screw Attack pose for 61 frames over 3 jumps, its
  contact hurts one, and she is not hurt in the pose.

Both are honest consequences of the repair: enemies that Aria protects now live long enough to fight back.

**Still ASSUMED**: the 16 x 32 px box the hit pass uses for every enemy. Aria gives each entity its own hitbox
(the 8 byte entry at `0x03001A58 + 8 * ent[0x73]`, two boxes of x, y, w, h: Death's body is 48 x 50 and his
scythe 16 x 16), and reading it would make her reach the game's own. Not done here; it would change every fight
she has had so far.

## 31. The Garden's platforms and the Chapel's bells: not reproduced (2026-11-15)

The lead, on the image of `6bfaab0`: *"Garden platforms still moderately intangible"* and *"Bells in large chapel
room seem similar to platforms, not reliable as platforms"*. Everything below was measured on that image
(`tools/spikes/samus-castle/garden.py`), and **none of it reproduces the report**: at every place her behaviour is
Aria's own hero's, measured in the same room in the same run. What is written here is what was ruled out, so that
the next attempt does not start again from nothing.

### 31.1 What the rooms hold

**VERIFIED** (`garden.py rooms 5 0 10`, `rooms 1 0 18`): every standable object of the Floating Garden is 32 x 12
px and moves **only up and down**, about 100 px, one pixel a frame; the two in Chapel room 01-03 are 32 x 18 and
do not move at all. The most any one room registers is four (05-01), which is the unit's own cap (`PLAT_MAX`), so
nothing was dropped for want of room in its list. No Garden room registers a *shape* (0x0201316C is 0 in all ten),
so the gear's third mechanism is not involved. Aria's objects there register every frame whatever the hero's
distance -- she was 140 px away and all four were in the list.

### 31.2 What she does on one, beside Aria's own hero

| | her | Aria's own hero |
|---|---|---|
| set on the middle of a moving platform, 150 frames (both directions of travel) | on it for every frame | -- |
| set at every 4 px across it, including both edges, 150 frames | on it for every frame | -- |
| her centre 1 px past either edge | falls (the box ends there) | falls (Aria's test is his own single x) |
| feet 0, 2, 4, 6 px inside the box, released | caught, rides it | caught, rides it |
| feet 8 and 10 px inside the box, released | falls through to the room's floor | **falls through, the same** |
| riding one for 240 frames (`samus-plats` D) | 0 frames off the ground | -- |
| walking along one (`samus-plats` D) | 0 px below its top | -- |
| jumping up through one and landing on it | lands and rides it up | -- |
| 150 frames on one of 01-03's bells, at every 4 px across it | on it for every frame | -- |

The two rows that look like a fault are **Aria's own behaviour**: its standable window is the hero's feet from one
pixel above the object's top to seven below it (`plats_snapshot`, from cvaos 0x08014C62), and a hero whose feet are
deeper than that is not standing on it. Fusion lands her on a one-way surface only by **crossing** its top
(`SamusCheckLandingCollision`: `gPreviousYPosition < nextY`), so from inside there is nothing to cross and she
falls out of the bottom -- and so does Soma, measured at the same two depths in the same room.

The first run in 01-03 looked like a fault (she came off the bell at three of eight places) and was the room's own
enemies: with Aria's player invulnerability held (the EWRAM word 0x0200042C bit 0) she stands on it everywhere.

### 31.3 What the next attempt should ask the lead

Which room, and what she was doing: walking on one, riding one, jumping to one, or standing while something else
happened. The behaviour above is solid enough that the report is probably about a place or an action this did not
try.

**Answered the same day.** The lead: *"The most consistent way to reproduce the platform issue is to do a short
hop on the platform while the platform is travelling up."* That is section 34, and so is the bell. Every
measurement above was made with her **placed** on the platform, which leaves Fusion thinking she is on the
ground, so the unit's own stair rule carried her and Fusion's landing was never asked; and the spike's kit has
no Gravity Suit, which is what switched off the skip that hid the second fault. Both are repaired there.

## 32. Only Aria's own invulnerability stops a spike (2026-11-15)

The lead, in the same report: *"Spikes behave a little weird, sometimes they don't damage if entering while
spinning it seems?"*

### 32.1 The mechanism

**VERIFIED** (read, `src/samus/weapons.c` `sw_hit_pass` and `src/samus/samus.c` `spike_check`): her hit pass sets
Aria's invulnerability counter of the player (slot 0 **+0x1E**) to 2 on every frame she is Screw Attacking
(pose 30), shinesparking (36) or boosting (`gSamusData.speedboosterCounter`), so that Aria's `DamagePlayer` does
not take her contact with the enemies those poses hurt. The spike's hit is handed to that **same** `DamagePlayer`
(`sm_aria_damage_player`), and it refuses while the counter is up. The counter never reaches 0 in those poses:
`spike_check` runs early in her update, the counter is counted down after it, and the hit pass puts it back to 2
at the end of the same frame.

The unit's own 50-frame timer is set and its hit counted whether or not Aria takes the hit, so a refused hit also
bought her 50 frames of quiet.

### 32.2 Measured

`tools/spikes/samus-castle/spikespin.py`, on the Clock Tower's spike floor (room 159), spin-jumping along it with
the Screw Attack owned. Standing, walking and boosting over the spikes all cost her the expected 40 an hit (Varia
owned); a hit **made due** while she was Screw Attacking (the unit's timer zeroed on a frame where she was in the
pose over a hazard cell, which is what a player meets by chance):

| | hits the unit made | energy lost |
|---|---|---|
| before | 12, ten of them in the pose with +0x1E at 2 | **80** (only the two outside the pose) |
| after | 6 | **240**, 40 each |

### 32.3 The repair

`weapons.c` records at `WPN+0x3F` that the counter it raised was its own -- it raises it only when nothing longer
is already there, because a longer count is Aria's own invulnerability from a real hit and outranks it --
and `spike_check` reads that byte (and clears it, so a frame without a hit pass cannot leave it standing), puts
the counter back to what was under it for the hazard's own call, and restores it afterwards unless Aria set its
own there. Neither game makes the Screw Attack armour against the floor: Fusion's own `ClipdataProcessForSamus`
hazards hurt her in every pose.

`samus-spikes-mars-demo` gains a fourth probe: she spin-jumps along room 159's spike floor with the unit's timer
held off except on the frames she is Screw Attacking over a hazard cell, so every hit it makes falls due in that
state. Judged: at least three fell due that way, the unit made at least as many hits, and **each cost her the
same 60** that standing on the same floor costs her (the Screw Attack alone owned, so Varia and Gravity do not
change the figure). `SAMUS_SPIKES_MUTATE=screw` (`SM_MUT_SCREW_PROOF`) is the old behaviour: 11 hits, **nothing**
off her energy.

## 33. Fusion's ledge grab on Aria's terrain (2026-11-15, open)

The lead, in the same report: *"Yatsustsuna check in Corridor didn't allow a Samus ledge grab"*.

### 33.1 What Fusion asks for

**VERIFIED** (read, mf `SamusCheckCollisions`): holding the direction she faces, with her y velocity not rising
and in one of the mid-air poses, she grabs a ledge when

* the clip 8 px **below** her feet at her own x is exactly AIR;
* nothing **solid** 40 px above her feet at her own x;
* something **solid** 28 px above her feet at her x +- 8 px (`SAMUS_LEDGE_GRAB_X_RANGE`);
* nothing solid 32 px above her feet there.

"Solid" is `CLIPDATA_TYPE_SOLID_FLAG`, which in Fusion's own clipdata code a `PASS_THROUGH_BOTTOM` block never
carries (`ref/mf/src/clipdata.c`): **Fusion cannot grab its own one-way platforms either.** The bridge answers
Aria's solid-topped cells as exactly that one-way type, so she cannot grab them in the castle.

### 33.2 Measured

`tools/spikes/samus-castle/ledge.py`, room 00-05, dropping her past two ledges at four x and three heights each:

| ledge | result |
|---|---|
| the full-block ledge at x 96, top y 320 (cells 12-21 solid at row 320, air above) | **grabbed, 11 of 12** (the twelfth was a knockback) |
| the solid-topped platform at x 448, top y 336 | **never grabbed**, 0 of 9: she falls past it |

So her ledge grab works on Aria's terrain, and only on the cells Fusion would call solid. The castle's thin
walkways and perches are mostly the other kind: 00-00 has four runs of them, 00-02 five, 00-09 two
(`tools/spikes/samus-collision/room_map.py`).

### 33.3 The decision for the lead

Whether she should grab Aria's one-way ledges as well. Faithful to both engines, she should not. Against that,
the castle is built from those ledges where Fusion would use solid blocks, and a check the lead expects her to
reach by grabbing one is out of her reach. Not changed here; the lead decides, and the room the lead meant has
not been identified either.

## 34. What a hero has to cross to land on it (2026-11-15)

The lead, on the image of `afab824`: *"The most consistent way to reproduce the platform issue is to do a short
hop on the platform while the platform is travelling up"* and *"The bells in the chapel are visually incorrect.
You can see Samus's feet are too low on the bell compared to Soma's when she's standing on it."* They are two
faults, and both are about Fusion's one rule for landing on a one-way surface.

### 34.1 Fusion lands by crossing, Aria holds by a window

**VERIFIED** (read, mf `SamusCheckLandingCollision`): a landing is taken only when `gPreviousYPosition < nextY`
-- her previous y above the row the probe answers. On a one-way block (`var_0 == 0x10`) the branch that would
otherwise push her out of a solid is skipped, so when there is no crossing **nothing happens at all** and she
keeps falling.

**VERIFIED** (`plats_snapshot`, from cvaos 0x08014C62): Aria asks a window instead -- the hero's feet from one
pixel above the object's top to seven below it -- and does not care how he got there.

A platform that rises into her is the difference. **Measured** (`tools/spikes/samus-castle/garden.py hop`, room
05-01): a one-frame tap of A on a platform on its way up left her feet on the very row its top reached the next
frame; from there she sank through all twelve pixels of it and fell to the room's floor. Four of six taps ended
that way, 1, 2, 10 and 16 frames of A.

### 34.2 And the air point above it was never answered

The bell is the second fault, and it is older. When the landing **is** taken, Fusion re-probes at her previous y
-- an air point above the surface -- and adds a block back to what it answers. The bridge's answer for an air
point (`sm_check_collision_at`) walks down from the point looking for floor, and **skipped any cell with no top
of its own**: an optimisation for terrain, where a cell with no top holds no floor. A standable object hangs in
cells that have none, so it was never found there and the answer fell back on the top of Fusion's own 16 px
block.

It only showed with the **Gravity Suit**, because without it the water's line keeps `WAT_DEPTH` non-zero and the
skip is switched off -- which is why every spike written for section 31 (its kit has no Gravity Suit) measured
her landing on the box exactly, and why the lead, whose demo Samus has every suit, saw something else.

**Measured** (`samus-plats-mars-demo`, both heroes dropped onto one of 01-03's bells from 24 px up, a real fall
rather than a placement):

| | her feet | Aria's own hero's |
|---|---|---|
| before | **383.75**, ten pixels inside the bell | 373 |
| after | 373.75 | 373 |

Ten pixels is the lead's *"Samus's feet are too low on the bell"*; 384 is the 16 px block line below the bell's
own box top of 374.

### 34.3 The repairs

Two, in `src/samus/samus.c`:

* `plat_catch`, before Fusion's collision: when she is not rising and her feet are inside a standable object's
  own window, her previous y goes one pixel above that object's top -- the crossing Aria sees -- and Fusion's
  own landing does the rest (its pose, its y, her speed). Her previous y is already the unit's to set;
  `stair_snap` moves it with her for the same reason. `SM_MUT_NO_PLAT_CATCH` is the breakage.
* the air point's walk down no longer skips a cell a standable box holds (`on_plat`). `SM_MUT_PLAT_SKIP` is the
  breakage.

### 34.4 What is judged

`samus-plats-mars-demo`:

* sessions N and S each **fall** onto one of 01-03's bells from 24 px up, and her feet must come to rest within
  a pixel of where Aria's own hero's do. `skip` puts her 10 px lower than him;
* session D takes four **short hops** (A for 1, 2, 4 and 8 frames) on a platform on its way up, and every hop
  that found it rising and was not knocked back must leave her riding it 50 frames later. `nocatch` and `skip`
  each end two of them on the room's floor;
* session D's walk gains a second judgment: over the frames her x is over the box, Fusion must not call her
  mid-air more than twice. That is what the `grace` mutation of section 27 now shows (10 frames of 27), since
  the catch above puts her back on the platform the frame after the grace takes her off it.

## 35. Her ledge grab on Aria's one-way ledges (2026-11-15)

Section 33's open question, answered by the lead: *"Let her grab them."*

`ledge_catch` (`src/samus/samus.c`) asks Fusion's own four questions again after its collision, with Aria's
one-way **terrain** counted as solid, and sets the pose Fusion would have set. What it will not count is a
standable object, the registered shape or the water's line: hanging from a moving platform is not what was
asked for, and the water's line would catch her every time she fell into a pool holding a direction.

Everything after the grab is Fusion's own code and needs no flag: its hanging handler pulls her up when nothing
solid is above or beside her, which a one-way ledge answers already.

**Measured** (`samus-ledge-mars-demo`, room 00-05, twelve drops past the full-block ledge at x 96 and nine past
the solid-topped platform at x 448): both are grabbed at every drop, and she ends hanging 25 to 45 px below the
ledge's own top. Holding nothing she grabs neither. `SM_MUT_NO_ONEWAY_LEDGE` grabs the full-block ledge at every
drop and the one-way ledge at none.

**Known and left alone**: `SamusSetPose`'s own case for the pose puts her y on Fusion's sixteen pixel grid
(`y = (y & ~0x3F) + 0x0B`, the nearer line), so on an Aria ledge whose top is not on one of those lines she
hangs up to half a block off. That is Fusion's own arithmetic.

## 36. Each enemy's own box (2026-11-15)

Section 30.3's named follow-up, taken up on the lead's word: *"Yes, I've noticed that and it does seem
important."*

### 36.1 What Aria reads

**VERIFIED** (read, cvaos `sub_08041BDC` at vanilla 0x08041BDC and `sub_080417A0` at 0x080417A0): what the
player's attack may reach is the entity's own box, from the hitbox table at **0x03001A58 + 8 * ent[0x73]**. The
entry is two boxes of four bytes; the collision step hands `0x03001A5C + 8 * ent[0x73]` -- the **second** --
to the rectangle test, and `sub_08041864` shows why: entity against entity, it compares one's +0 with the
other's +4, so +0 is what that entity attacks with and +4 is what it may be hit on.

The four bytes are an x offset and a y offset (both signed) and then a width and a height. The box is laid out
from the entity's position at +0x42/+0x46: `left = x + dx`, `right = left + w - 1`, and the same down, mirrored
across when +0x58 has bit 6 and down when it has bit 7. A width or a height of exactly 1 is Aria's own "no box
at all" and the test returns at once.

### 36.2 What one box for all of them cost

Her hit pass gave every entity the same box: her x +- 8 px, from 32 px above its position down to it. Measured
(`tools/spikes/samus-castle/hitboxes.py`, seven rooms):

| | its own box | the one it was given |
|---|---|---|
| 00-10's 240 HP enemy | 44 x 52, from 20 px above the assumed box's top | 16 x 32 |
| 00-05's small flyers | **4 x 4** | 16 x 32, which reaches 28 px above them |
| 00-09's slot 1E | 10 x 31, sitting 15 px **lower** than the assumed box | 16 x 32 |
| 01-03's bell-room enemies | 24 x 48 | 16 x 32 |
| Death's scythe | 16 x 16 at its own place | 16 x 32 about its position |

So a big enemy swallowed shots everywhere but a 16 px column near its middle, a small one could be hit from
28 px away, and several could only be hit from the wrong height. The lead's *"Weird interaction with Graham
hitbox. He was hurtable right when his fight started, but then not after"* (2026-11-13) is the same thing; it
is not separately verified, because his fight was not reached in this session.

### 36.3 The repair and what is judged

`enemy_box` (`src/samus/weapons.c`) builds Aria's own box, flips included, and returns nothing for an entry
Aria calls no box. The hit spark of a contact now goes at the box's own middle rather than 8 px in from a
corner. `SM_MUT_BOX_16x32` is the old box.

New check **`samus-boxes-mars-demo`**, in 00-10 and 06-10:

* for **every** live enemy, the box her pass uses -- published at WPN+0x8A for the slot asked for at WPN+0x88 --
  is exactly the box Aria's own test would build from the entry, read from the running game in the same frames;
* she takes HP off 00-10's enemy with a beam fired at a height only its own box holds;
* and takes none with the same shots when that enemy is held 120 px lower, which is what says the probe can
  tell a miss.

`samus-bosses-mars-demo` gains the other half of the Death report: firing up at him in his first phase must take
HP off his **scythe**, which is what Aria holds in her reach. With the old box it took none at all, so his first
phase could not be ended by her at all -- the body's 2444 was the only thing her shots ever touched, and section
30 stopped that.

### 36.4 Two checks were leaning on the old box

Both were set-ups, not judgments, and both are now what they always claimed to be.

- **`samus-bosses`** visited Death's room first and room 251 second. Her shots now reach the scythe, so the
  fight is engaged, and Aria holds the player while a boss fight runs: the room change asked for afterwards
  faded out and never arrived (measured: a black screen, no entities, no slots). Room 251 is visited first now.
- **`samus-damage`**'s Plasma probe counted "a shot that went through" as a frame where an enemy lost HP and no
  projectile of hers ended. Running right for 260 frames she boosts, and the contact of a damaging pose takes
  HP without ending a shot -- which the real boxes reach where the one box did not, so the plain beam looked
  like it pierced once in ten. It counts her **shot** hits (WPN+0x1C) now.

## 37. Petrification, as Aria does it (2026-11-15)

The lead: *"I also want to get petrification working as well"*, and, of 2026-11-13, the cockatrice's attack not
paralysing Samus. They are the same thing.

### 37.1 What Aria does

**VERIFIED** (read from `ref/cvaos` and measured in room 06-10, which carries three Medusa Heads -- DSVEdit's
enemy type 0x39, DNA id 57):

* a hit whose attack word carries a status sets bits in Aria's **status word 0x02013270** and gives each status
  its own counter at 0x02013272 + 2 * bit, from the table at 0x080E1338 (DamagePlayer, vanilla 0x080218FE).
  Stone is bit 2, and its counter starts at **15**;
* its own hero reads that bit at the top of his update (0x0801B414) and goes into state **0x0F**, whose handler
  (`sub_08019BB0`, the case at 0x0801CC50) holds him still and leaves the state when the bit clears;
* the status step at the end of his update (`sub_08021994`) takes the **buttons newly pressed** this frame --
  A, B and the four directions, its mask 0xF3 over the word at 0x0200001E -- off the counter, and at zero clears
  the bit and plays song 0xAF;
* while the bit is set, DamagePlayer **doubles** the damage of a hit (0x0802172A).

Measured with Aria's own hero in 06-10: a gaze petrifies him within 35 frames; with nothing pressed he is stone
for 886 of 900 frames (it does not time out), and mashing frees him in **31**.

### 37.2 Why none of it reached her

Two reasons, both ours. `life.c` put Soma's status ailments back on **every hit** ("Soma's status ailments are
not hers"), so the bit the gaze set was gone the next frame -- measured, four gazes in 900 frames, each lasting
one frame. And both halves of Aria's own handling live in **his update**, which her unit replaces.

### 37.3 What she does now

* the ailments stand while she plays (`life.c`); Soma's own four words still go back to his at every hand-back,
  so nothing of hers follows him out of the castle;
* while the stone bit is set she is given no keys at all (`samus.c`), which is what being stone is;
* `stone_check` runs Aria's own rule for ending it, in her own terms: the same mask, the same counter, the same
  song. Aria's own step is **not** called -- the rest of it is its hero's per-frame upkeep, and it regenerates MP,
  which is her missile count (measured: her missiles refilled as fast as she fired);
* she turns grey while it lasts: the two palette rows her body is drawn with are greyed in place after they are
  written, so the frame it ends she is herself again. Aria's own HUD already says STONE over her.

**Measured** (`samus-stone-mars-demo`, both heroes in 06-10): the gaze sets the bit for each of them, it holds
for all 100 frames with nothing pressed, holding a direction moves her 0.0 px where it moves Aria's own hero 1,
and mashing ends it in **26 frames for each of them**.

Mutations: `none` (`SM_MUT_NO_STONE`) walks her 49.5 px away while stone; `wipe` (`SM_MUT_NO_AILMENTS`) brings
the old wipe back and the bit is gone in 0 of 100 frames.

**Not covered**: the other two ailments. Poison and curse now stand on her as well, and their own effects are in
Aria's hero code, so they show in the HUD and do nothing else. Nothing was measured about them.

## 38. Her foot over the hole (2026-11-15)

Section 17.4's repair, built. Aria's own hero walks over the 16 px hole in 06-10's floor on a foot 12 px wide
(his own box, x +- 6) for 0.67 px of dip; her footing is decided under her centre (the lead's rule of
2026-11-12), and Fusion's own foot edges at +- 7.5 px land **half a pixel inside** a hole of exactly two of
Aria's cells, so she fell in and was stopped 24 px short of the room's door.

So the one answer Fusion gets for the probe under her feet, and only that one, is widened: with nothing under
her centre, Aria's surface is looked for at x +- 8 -- her own half-width rounded out to the pixel -- and the
higher of the two is taken. `floor_solid_px` is untouched, so her shots, her ceiling probes and her walls gain
no foot, and while anything is under her centre the stairs rule is exactly as it was.

**Measured** (`samus-shape-mars-demo`, both heroes walked at the hole from x 164): Aria's own hero crosses to
x 241 with **0.00 px** of dip, and she now crosses to 242.5 with 0.00 px, her foot answering 5 times. With
`SM_MUT_NO_FOOT` she falls in at x 184.25 and drops 35 px.

## 39. The suspend: vanilla's one-shot restore (2026-11-15)

The lead, on what a suspend should be: *"vanila's one shot restore from room entry"*. `m1-aria-track.md`
section 12.9's decision (SLEEP refused) is withdrawn.

### 39.1 What was built

* **The gate** (`aria_sleep_gate`): in the adventure SLEEP is allowed. Vanilla's own condition, "not before the
  first save", is not asked -- the suspend writes the live copy and the kernel's record, neither of which needs
  a save point first. `AOF_ARIA_TEST_SLEEP_REFUSED` is the old behaviour, for the check.
* **The write** (`aria_native_save`): the **live** slot 2f + 1 of the active file is where vanilla keeps its own
  suspend, and Aria's own write of it now stands. Any other odd slot is still refused. A suspend is not a save
  point: no visitor statue event runs and no checkpoint is touched.
* **The record** (`kernel_save_suspend`, `save.c`): a one-shot suspend made in that engine, and its live copy
  flagged valid. A power cut between the slot write and this one loses the suspend and leaves the checkpoint
  whole, which is the safe way round.
* **The screen**: a file with a suspend reads SUSPENDED, and Continue takes it. `ksave_resume` consumes the
  record **before** the hand-over -- so a power cut during it cannot leave the suspend to be used twice -- and
  enters the engine with the new entry kind **KERNEL_LOCAL_RESUME** (0x7FFD, `layout.json`
  front_end.local_resume), which the token and the hand-over accept beside the continue entry.
* **The entry** (`aria_resume_suspend`): Aria loads its **live** copy the way a crossing arrival resumes it, at
  the room and position that save holds, and goes straight into play with the screen black.

The checkpoint stands behind all of it: a death after a resume, or a Continue once the suspend is spent, is the
checkpoint as before.

### 39.2 What is judged

`aria-checkpoint` session G, on the image a player gets: the "Pause the game?" question opens; YES writes the
live copy and the record (the chip changes, the file's flags become ADVENTURE|CHECKPOINT|CK_ARIA|SUSPEND|SU_ARIA)
and play ends at the kernel's screen, which reads **SUSPENDED**; Continue enters Aria with **0xFFFD** and Soma
stands where he slept with the gold he had there (909, which the checkpoint does not have); the record's suspend
is gone; and after a soft reset the next Continue is the checkpoint again (gold 31337). Session H builds the
gate's old rule (`AOF_ARIA_TEST_SLEEP_REFUSED`) and sees SLEEP refused with no question and no store.

### 39.3 Reading, for the lead to confirm

*"from room entry"* is read as **the room the suspend was made in, loaded afresh** -- the room's own entry, as
loading any save is -- with Soma or Samus at the position the save holds, which is where they slept. If the
lead meant the room's door instead, that is a different rule and needs the door to be remembered as well.

**Not covered**: Fusion has no SLEEP of its own, so no suspend is ever made on the station; the kernel's record
and entry kind are written for either engine, but only Aria's side is built and measured. A suspend made with
Samus in the castle has not been run.

## 40. START skipped no scene after a death (2026-11-15)

The lead, after playing the image with sections 36-39 in it: *"There's an odd regression though. I've lost the
ability to skip cutscenes with start, leading to a softlock in clock tower"*.

### 40.1 What was wrong

Section 20's answer to a scene is Aria's own: let it play, let it hold the hero, and let **START** end it, which
Aria does for a file that has been cleared. The switch is bit 1 of `gEwramData + 0x60` (vanilla `0x02000060`),
which Aria's scene update reads; the Aria unit set it in `aria_arrive`, at every arrival. **VERIFIED** (read):
nothing else in the image sets it, and Aria's start-up zeroes all of `gEwramData` (`sub_080006CC`) at every boot.

An arrival is not the only way into the adventure's play. A death and the screen's Continue both reach Aria
through `KERNEL_LOCAL_CONTINUE` (`ksave_continue`, `aria_continue`), and a suspend through
`KERNEL_LOCAL_RESUME` (section 39). Neither set the bit. So in every boot that continued -- which is every boot
after a death -- Aria's scene update read 0, START ended nothing, and a scene that holds the hero held him for
good: the softlock the lead met. **VERIFIED** (measured, samus-scenes C before the repair): after the
checkpoint's own Continue the bit is 0, eight START presses leave the scene in its slot, Aria's hold is still 4
and the player's key word is 0 with RIGHT held.

The Clock Tower is where the lead met it because that is where a scene and a death meet: Death's own scene is
there, and the room before it is where he is fought.

### 40.2 The repair

`aria_scene_skip_on()` (src/aria/crossing.c) holds the bit and its reasons, and all three entries into the
adventure's play call it: `aria_arrive`, `aria_continue` and `aria_resume_suspend`. The call in the continue and
resume paths comes after the slot load, although the load cannot touch the word (a slot holds the player block
and `0x02000094-0x0200037F`; `0x60` is in neither).

### 40.3 What is judged

`samus-scenes-mars-demo` grew a third session, **C**: New as Soma, a statue save (the warp of
`save_survival.aria_statue_save`), then Aria's own death sequence, which the kernel answers with the
checkpoint's Continue entry; then the same room 180 and the same START as sessions N and S. Judged for all
three sessions now: the bit is set while the hero plays, the scene is in a slot and holds the hero, and START
ends it. Measured after the repair: **one** press ends it in all three.

Two mutations: `nocontinue` (`ARIA_MUT_NO_CONTINUE_SKIP`) is the bug itself, the bit on arrivals only -- N and S
pass, C fails with the three problems above; `noskip` (`ARIA_MUT_NO_SCENE_SKIP`) leaves the bit clear everywhere
and all three sessions fail.

**Not covered**: her own side of a continued boot. Session S is Samus ending a scene with START, session C is a
continued boot setting the bit, and the two are not run together; the bit is Aria's and neither hero unit reads
or writes it, so Samus after a death is **INFERRED**, not measured. No Clock Tower scene is driven: room 180
(Yoko Belnades) is the check's scene room, and the repair is in the entry into play, not in any room.

## 41. Her shot graphics follow a change of kit (2026-11-15)

The lead: *"Yes"* to section 20's "found, not repaired": her shot graphics did not follow a beam picked up in play.
Fusion's loaders draw her shot for the beams and missiles she has when they run, and they ran at her arrival, at a
room load and at a switch on the pause page (`m4-samus-life.md` 5) -- never when a pickup changes her kit in the
middle of a room. Now, inside her swap, whenever `gEquipment.beamStatus` or `weaponsStatus` differs from what the
tiles were last loaded for (EWRAM 0x0203F7E0/0x0203F7E1), they are loaded again (0x0203F7E2 counts those loads).

**A check that proved nothing, found on the way.** `samus-beam` read her projectile window at OBJ tiles
0x0C0-0x0FF, where it was before section 25 moved it into slot 14's four strips (0x310, 0x330, 0x350, 0x370, commit
`4e76011`). Since then it compared tiles that were not hers, so its "the window is what loading it gives" held
whatever the unit did. It reads the four strips now; its mutation `noreload` fails it again in both rooms
(**VERIFIED**, 2026-11-15). Its new kit phase: in 05-10 her beam byte is changed from 0x1F to 0, and within six
frames the window must change and again be exactly what loading it gives. Mutation `kit`
(`SM_MUT_NO_KIT_RELOAD`) fails it. **VERIFIED**.

## 42. Poison drains her energy, curse blocks her missiles; Aria's splash (2026-11-15)

The lead, offered "energy drain for poison, blocked missiles for curse": *"Yes. Both suggestions are good"*.

### 42.1 What Aria does

**VERIFIED** (read: cvaos `sub_08021994`, src/code/code_080211F0.c; the table at 0x080E1338 read from the ROM):
poison and curse are bits 0 and 1 of the status word 0x02013270, each with a counter (0x02013272, 0x02013274) set by
the hit to **600** frames. Aria's status step takes one off each counter a frame and clears the bit at zero; while
poisoned its hero's three stats are quartered, and while cursed his MP drains by max/128 every 4 frames and does not
regenerate. That step is in his update, which does not run for her -- so since section 37 let the ailments stand on
her, a poisoning or a curse on her **never ended**.

### 42.2 For her

`ailment_step` (src/samus/samus.c), every update: Aria's countdown, as its step does it; and while poisoned her
energy goes down by one each time the counter reaches a multiple of 15 (`POISON_EVERY`, a design value), never below
1 -- a whole poisoning takes 39. The energy is taken off her own figure, which life.c then writes to Aria's HP word,
so the drain is never taken for a hit (no hurt pose). While cursed, the key feed takes her arm-missile button
(mf `gButtonAssignments.armMissiles`) out of her keys: no missiles, no missile charge, and in the ball no power
bombs, since Fusion lays those with the same button. Power bombs counting as missiles was a Reading; the lead
confirmed it (*"Yes"*, 2026-11-15, night).

Check `samus-ailments-mars-demo`, in the save room 00-14 (no enemies), each ailment set as a hit sets it:
Soma's poison and curse each last 600 frames by Aria's own clock and hers exactly as long; a poisoning takes her
from 99 to 60 (39) with no hit counted, and from 3 to 1; cursed, her arm button held with B pressed every 12 frames
for 240 frames fires nothing (10 missiles stay 10, the arm key refused on all 240 frames), and once the curse has
ended the same keys fire (10 to 7). Mutations `clock` (neither ends; the drain goes on to 1), `poison` and `curse`
each fail it. **VERIFIED**, 2026-11-15.

### 42.3 Aria's splash, and two of its sounds from inside her swap

*"There's no splash or sound"* when she enters water. **VERIFIED** (measured, `tools/spikes/samus-castle/splash.py`:
Soma walking into 00-05's pool; read, cvaos src/code/code_08014548.c and src/code_08032E4C.c): Aria's player code
makes its splash when water is at the player's feet - 8, 5 px to either side: going in while falling faster than
1.5 px a frame, `sub_0803319C(0)`, which creates the splash object (`sub_08032FC8`, which places itself at the
player object and finds the surface) and plays song 0xC0; coming out while rising faster than 1.5 px a frame, type 2
and song 0xC1. `splash_check` asks the same question of her, from the bridge's own water test.

It calls Aria **after** her swap, through her sound queue (sound.c, two new requests: one of Aria's songs, Aria's
splash). Three of Aria's music players (0, 1 and 7) lie in the IWRAM window the swap exchanges, so a `PlaySong`
from inside it is safe only for a song on another player. Section 37's stone song (0xAF) was called from inside the
swap; it is on player 4 and played (measured: with the old call put back, her side still finds it), and it goes
through the queue now as well.

`samus-water-mars-demo` judges Aria's splash object for Soma walking in (the yardstick), for her falling in and for
her jumping out; mutation `nosplash` (`SM_MUT_NO_SPLASH`) fails both of hers. **VERIFIED**.

### 42.4 The rest of the water item

* **Fusion's underwater slowing** was not switched on (the lead's "Leave land speeds", 2026-11-13). Asked again,
  the lead chose *"Fusion's underwater physics"* (2026-11-15, night): it is on, `m5-samus-water.md` 5.
* **The cut-short jump at 00-05's platform edge no longer happens.** Measured (`waterjump.py`): from the water near
  the platform's left edge she now rises 89.75 px (her Hi-Jump) through the one-way platform; the 57.75 px recorded
  as her ordinary jump was the castle's staircase over the pool's left end stopping her head. Whether Aria's own
  hero passes up through those stairs from below was not settled: his jump does not reach them from the pool or
  the platform (`stairs_below.py`).

## 43. The slowdown with the full beam at its fastest, running (2026-11-15, measured, not repaired)

The lead: *"I was still getting decent slowdown at max fire rate of the full beam while running"*. Measured
(`tools/spikes/samus-speed/speed.py mars 00`, the MARS demo, her full beam, RIGHT held with B every 4 frames):

| Room | Running | Running and firing every 4 frames |
|---|---|---|
| 00-00 (no enemies) | 100 % | 100 % (her update 86 scanlines, at most 110) |
| 00-03 (three zombies) | 100 % | **74 %** (her update 91, at most 111) |
| 00-06 (five skeletons) | 100 % | **68 %** (91, at most 122) |

While she fires, her update's parts: the swap 22 scanlines (always), her collision 11-13, Fusion's projectile update
about 14 and its projectile drawing about 7, her hit pass and the breakables 12-15 between them. Measured with
three probe builds: no hit handed to Aria 78.5 % / 74 %; no hit spark 74 % / 68 %; no breakables pass 83.5 % / 63 % --
each with a different number of enemies left alive, so none is a clean figure, and none is the whole of it. The
cost is the sum of Fusion's own projectile code on top of her fixed costs, in rooms whose own enemies already take
much of the frame. A pass of its own, aimed at Fusion's projectile update and the swap, is what it needs; the
lead is asked whether to do that next. **Done the same night** (*"Go ahead with the slowdown pass"*):
`m5-samus-speed.md` section 10. 00-03 85 % (mean of three entries, 72 % before), her update 8 scanlines cheaper while
firing; 00-06 about 70 %.

## 44. Her hang on Aria's off-grid ledges (2026-11-15)

The lead: *"yes"* to the hang being on Fusion's grid, and *"there were also some odd ledges that she would
momentarily grab but then always instantly let go"*.

* **The hang.** `SamusSetPose`'s own case for the hanging pose puts her y on Fusion's 16 px grid plus 2.75 px,
  which on every Fusion ledge is 34.75 px below the ledge's top. Aria's cells are 8 px, and a ledge whose top is
  8 px off that grid left her 8 px off it: **VERIFIED** on 00-03's one-way ledge at x 384, top y 72 (feet at 98.75,
  26.75 below it), the one such ledge among sector 0's 114 grabbable edges (`ledge_find.py`). `hang_align` finds
  the ledge's top at her side on the first frame she hangs and puts her at 34.75 below it; 00-03 now holds her at
  106.75 and 00-05's two ledges at 354.75 and 370.75, as before.
* **Grabs that let go.** Not reproduced: 91 drops past sector 0's edges (`ledge_hold.py`), 87 grabs, every one held
  for 40 frames with the direction held. The lead has been asked where they met it.
* `samus-ledge-mars-demo` now also drops her past 00-03's ledge, and judges every grab to hang exactly 34.75 px
  below its ledge and hold for 30 frames. Mutation `hang` (`SM_MUT_NO_HANG_ALIGN`): 26.75 at 00-03; `oneway` as
  before.

## 45. The railings: she is drawn as Aria draws its own hero (2026-11-15, measured, no change)

Section 4's item 4 said her shots, bombs and ball took the priority of Soma's *body* where they should take his
*weapon's*. Measured (`tools/spikes/samus-castle/weapon_prio.py`, Soma attacking in four rooms): Aria gives his
weapon (tiles 0x310-0x37F) **the same** priority as his body in every room -- 2 in 00-04 and 03-23, behind the
railing layers (BG0 and BG1, priorities 0 and 1), and 1 in 00-00. So his knife disappears behind 00-04's railing as
her shots do. Nothing was changed. Asked whether to draw her shots and bombs in front of the railing anyway, the
lead answered *"Same as Soma"* (2026-11-15, night): they stay as Aria draws its own hero's weapon. Closed.

## 46. The spike check's own refill (2026-11-15)

`samus-spikes-mars-demo` failed on the build of sections 41-44, and nothing of the game had changed (a build with
every one of their switches off showed the same hits): its Screw Attack probe wrote her energy back to 900 whenever
it fell under 300, and that write races her update; on the new build's frame timing it landed on a frame where her
update put the old figure back, and the probe read a "drop" of 682. It now starts her at 1999 and never refills.
Every hit still costs 60. Two things seen on the way, both the probe's and not the game's: the probe clears her
50-frame spike timer on every frame it counts as "damaging", and the Speed Booster counter keeps that true through
her hurt pose, so it makes a second hit fall due on the next frame (two 60s a frame apart); and one drop of 22 in
that room comes from something other than the spikes (not looked into). Its mutation `screw` still fails it.

## 47. Fusion's underwater physics in Aria's water; the railings and power bombs settled (2026-11-15, night)

The lead's answers to the three questions of sections 42 and 45: *"Same as Soma"* (the railings: closed, section 45),
*"Fusion's underwater physics"* and *"Yes"* (curse blocks power bombs too: section 42.2).

Fusion's own routine now slows her in Aria's water: the question its physics routine asks of the block at her feet
(the call of `ClipdataCheckCurrentAffectingAtPosition` at 0x08004E7C) is answered inside her swap from Aria's water
cells, so without the Gravity Suit she is slowed exactly as in Fusion's water and with it she is not; Fusion's own
splash and bubbles stay off (Aria's splash is hers, 42.3). The design, the figures, the check and the `heroes`
route that had to jump out of 00-05's pool with A held are in `m5-samus-water.md` section 5
(`samus-water-mars-demo`, mutation `noslow`). VERIFIED.

