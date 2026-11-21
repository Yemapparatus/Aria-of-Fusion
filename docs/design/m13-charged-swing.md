# M13: Soma's charged swing (lane C, round 6, 2026-11-20)

Soma's charge beam, as the lead chose it on 2026-11-20 (`00-lead-directives.md`, "round 6's questions answered"; the
options were `m8-orchestration.md` 14.2):

> Let's try the charged swing
>
> Same charge time as Fusion / Same multiplier as Fusion / No MP cost / Works in air and crouched, as Fusion / Try
> Fusion charge glow and sound / Use variant B1 on next playtest

and after round 6's integration, asked about the multiplier (`00-lead-directives.md`, "round 6's questions answered; a
quick batch before the next playtest", 5c35179):

> Let's go with 3x on all

So the charged swing is **x3** (not Fusion's x5) against every sprite, bosses included, and for every weapon class,
heavy weapons included (section 5).

Code: `src/soma/charge.c` (new), hooks in `soma.c`, `soma_gfx.c`, `sound.c`, `pickups.c`, and the castle's
`src/aria/doppel.c`; the generator's new kind in `tools/soma_pickups.py`. Checks: `tools/emu_checks/soma_charge.py`.
Spikes: `tools/spikes/charged-swing/samus_charge.py` (Fusion measured), `glow_fit.py` (the glow's colour).

## 1. What is built, in short

- Holding B charges, at Fusion's own count; letting go with a full charge swings once more, as Fusion's charged beam:
  the charged beam's weakness and **three times** the swing's worth (the lead's x3; Fusion's own is x5). Any weapon;
  standing, in the air and crouched; no MP.
- A press of B still swings at once, as before. The same press starts the count.
- Fusion's charging sound, charged sound and charged shot's sound play on him at Fusion's frames; Fusion's glow is
  on him at Fusion's times (a fit of her palettes onto his, 4).
- **B1:** he has it only once he holds it: the Charge Core-X's spot gives "Charged Swing" in place of Vjaya, in
  the seed (`seeds/soma-pickups.json`), so in the next playtest image. The logic is lane P's (6).
- For lane S: `soma_charged_strike()`. For lane R: the multiplier is 3 (7).

## 2. Measured first: Fusion's charge beam on Samus

`tools/spikes/charged-swing/samus_charge.py`, `make demo`'s image and `make demo-mars`'s (the MARS demo base): New as
SAMUS, the floor right of 1/41's platform, her beams set to the Charge Beam alone, a Hornoad held to her left at her
crouched shot's height; crouched, B tapped, held 40 frames, held 100 frames. Per frame her `chargeBeamCounter`, Fusion's
track group 3 (the sound it plays, named by Fusion's own sound table), her palette, the Hornoad's health and her
projectiles. Both bases gave the same figures (VERIFIED, `build/test/charged-swing/samus-*.json`). The check
`soma-charge` measures the same again in its session Y every run.

| What | Fusion | How known |
|---|---|---|
| The count | 1 on B's press frame, one more each frame B is held; full at 64 (the 64th frame held, measured frame 63 counting the press as 0); from 79 back to 64 | VERIFIED: measured; mf `samus.c` `SamusCheckShooting`, `CHARGE_BEAM_THRESHOLD` = `CONVERT_SECONDS(1 + 1/15)`, `CHARGE_BEAM_MAX_THRESHOLD` + 15, read |
| Let go before full | past 0.4 of the charge (counter > 25) a second uncharged shot; below, nothing | VERIFIED: measured (held 40: a shot on the let-go frame, sound 0xCA); read |
| Let go full | the charged shot on the let-go frame | VERIFIED: measured |
| Damage | the Charge Beam's shot is three parts; a part does **2** uncharged and **10** charged: **x5** | VERIFIED: measured (one part met the Hornoad each time: 2, and 10); mf `ProjectileChargeBeamHitSprite`, `ProjectileChargedChargeBeamHitSprite`, read |
| The muzzle flare | a charged shot also makes a flare (`PROJ_TYPE_FLARE`) at the cannon: 6 more with the Charge Beam alone, to a sprite there | VERIFIED: measured (24 px away: 6 on the frame after the let-go, then 10 from the part); mf `ProjectileFlareHitSprite`, read |
| Charging sound | 0xE1 (`SOUND_CHARGE_BEAM_CHARGING`) on the frame the counter reaches 16, track group 3; stopped if the counter falls below 16 before full | VERIFIED: measured frame 15; mf `particle.c` `ParticleChargingBeam`, read |
| Charged sound | 0xE2 (`SOUND_CHARGE_BEAM_CHARGED`) the frame after full and every 16 frames (measured 64, 80, 96) | VERIFIED: measured; read (the particle's own count) |
| Charged shot | 0xED (`SOUND_CHARGED_CHARGE_BEAM_FIRE`) on the let-go frame | VERIFIED: measured frame 100 (let go at 100) |
| The glow | from the frame the counter is 64, her palette is one of four of `sSamusPal_ChargingChargeBeam_BothRows` by (counter - 64) >> 2: steps 0, 1, 2, 3 (3 is 1's colours), 4 frames each, round and round | VERIFIED: measured (her colour 2: 0x5F94, 0x6379, 0x673F, 0x6379 from frame 63, four frames each); mf `samus.c` `SamusUpdatePalette`, read; step 3 equal to step 1, read in the ROM |
| Which beam's | the sounds, glow and flare follow her best beam (Wide, Plasma, Wave, Ice each have their own); the Charge Beam alone gives those above | read |
| Where it counts | in every pose she can shoot from, and in her hurt, knockback, ledge, skid and morphing poses (B held counts; let go full, the shot is asked for and fired after); dropped in the morph ball, frozen, carried, grabbed, and while a pose lock holds | read (`SamusCheckShooting`'s callers in `SamusUpdateWeapons`; `gPoseLock`) |
| A door | a counter of 16 or more is made full on the other side | read (`SamusInit`) |
| Who else reads it | the Omega Metroid walks instead of swiping while she is full; a spin jump while full is the pseudo screw | read (`omega_metroid.c`, `sprite_util.c`) |

## 3. The charge on him (charge.c)

His own counter (`struct Chg`, IWRAM 0x03006E60), not her `chargeBeamCounter`: hers is read by Fusion's sprites (the
Omega's swipe, the pseudo screw) and her particle code, whose sounds and graphics follow her beams; his charge is his.
Its rules are hers (2), and these, where Fusion's beam has no counterpart:

- **The ordinary swing is not delayed.** B's press swings at once, as before, and starts the count, as Fusion's press
  both fires and starts hers. Waiting to see whether B is held would delay every ordinary swing, which the lead did not
  ask for; and a swing on the press is Aria's own. So a held B is the ordinary swing, then (full and let go) the charged
  one.
- **Let go before full: nothing.** Fusion's second uncharged shot past 0.4 of the charge would be a second swing for
  every press held more than 26 frames; Aria swings on the press only. The charging sound stops, as hers does.
- **UP+B starts no charge.** It is the red soul's throw (or Aria's swing when the throw is refused), as Fusion's missile
  keys charge no beam. A charge already running is let go as usual whatever else is held: the let-go's swing is never
  a throw (`CHG_GO` in `soma.c`).
- **Let go full while he cannot swing** (his ordinary swing or a throw still running, a knockback, a slide, the dive
  kick): the charged swing waits and starts on his first frame that can, as Fusion's charged shot asked for in a hurt
  pose is fired after it.
- **It counts** on every frame he moves himself and reads his keys: standing, walking, in the air, crouched, in a
  slide or back-dash, during a swing or throw, in a knockback, on a ladder or a ledge, during the Hippogryph's bonk.
  **It is dropped** where Fusion drops hers: Samus's code carrying his body (an elevator, a pad, the save pad), a
  freeze, Zazabi's or Yakuza's grab, the Omega Metroid's swipe hold (Fusion's pose lock), the Giant Bat's flight (his
  morph ball), his death, and Samus becoming the hero. **A frame whose keys are withheld** (the first frame after a
  pause, Catoblepas's breath, the Omega's hold frames) neither counts nor lets go.
- **A door:** a charge of 16 or more is full on the other side, as Fusion's (the re-seed at a door, `soma_chg_door`).
- **No MP** is spent.

How it is wired: `soma_chg_frame` runs once a frame in `soma_update`, after the frames that keep no charge have
returned and before the ladder, knockback and ordinary branches; when a full charge is let go it returns 1 and the
frame's newly-pressed keys get B, so the existing attack paths (ordinary, back-dash, ladder) start the swing in the
stance they always pick. `swing_start` asks `soma_chg_take`, which marks that swing charged. Nothing else of his moves
changed.

## 4. The glow and the sounds on him

- **The glow.** His palette is not hers (Aria's colours, rows 0 and 1 for his body and his weapon), so hers cannot be
  copied. Her four palettes are close to her own colours blended towards one colour by a strength a step: the
  least-squares fit (`tools/spikes/charged-swing/glow_fit.py`, read from the user's ROM, blending as `soma_gfx.c`
  does) gives the colour (31, 16, 17) (RGB15 0x461F, a light red) and strengths 8, 17 and 21 of 32 (rms error 4.0
  colour units of 31 against her palettes, the worst channel 16 off; VERIFIED by the spike). So from his count's 64
  his body's and his weapon's colours are blended towards it by 8, 17, 21, 17 of 32, each four frames, at Fusion's times (`soma_chg_glow`, used by `soma_gfx.c`). The hurt flash
  and the other effects win over it, as they win over hers (VERIFIED: in `soma-charge`'s stand step every frame from
  full is either the flash or the glow step his count gives, and all four steps are seen).
  **Not judged by eye**: no picture of it has been shown to the lead yet. Pictures: `build/test/soma-charge/` after a
  run (`glow-*.png`).
- **The sounds** are Fusion's own, played by Fusion's `SoundPlay` and `SoundStop` on Fusion's group 3 (her weapons',
  which his swing's sound also uses): 0xE1 on the frame his count reaches 16 (stopped at an early let-go), 0xE2 the
  frame after full and every 16 frames, 0xED when the charged swing starts. The Charge Beam's sounds always (his beams
  do not change them). At the charged swing **0xED replaces his weapon's swing sound** (both are group 3: one plays);
  his voice follows his swings' rule as at any swing (group 7). VERIFIED: in `soma-charge` his sounds start on Samus's
  frames, each of them (stand, air, crouch, pirate, heavy).
  **Not judged by ear.** Two things the lead may notice: holding B past 16 frames cuts his ordinary swing's sound with
  the charging sound (Fusion's charging sound cuts her shot's sound the same way, measured); and the charged swing has
  a gun's sound, not a blade's.
- **Not built:** Fusion's charging particle (the ball of light at her cannon, `PE_CHARGING_BEAM`) and the charged
  shot's muzzle flare (6 more to a sprite at the cannon). The lead asked for the glow and the sound; either can be
  tried next.

## 5. The strike: weakness and multiplier

- `soma.c` `soma_charged_strike()`: the swing running counts as Fusion's charged beam when it is the charged swing,
  and only then (since 2026-11-21, section 12; until then any heavy weapon's swing counted too). `swing_hit` takes
  `WEAK_CHARGE | WEAK_BEAM` then, `WEAK_BEAM` otherwise: a sprite weak to the charged beam alone (a Space Pirate, most
  bosses) takes the charged swing of any weapon and nothing from a plain one.
- **The multiplier, 3** (the lead, 2026-11-20: "Let's go with 3x on all"; built first as Fusion's 5, its 10 against 2
  a part, 2): the swing's worth after the elements (lane R's rule) is multiplied by 3 before lane R's scale of his
  swings on a sprite that is no boss and before the scale (`numbers.h` `SOMA_DMG_OUT_K`, a boss's `boss_k`), the
  remainder carried, so the charged hit is three times the ordinary one with no rounding lost. Every sprite, bosses
  included. Figures: section 9.
- **Heavy weapons:** their charged swing is three times their worth, as every weapon's (the lead: "on all"); their
  plain swing is a plain beam since 2026-11-21 (section 12).
- Mega-X's "any weapon is a charged beam" ended for swings on 2026-11-21 (section 12); the SA-X's Soma's rules are
  unchanged.
- The muzzle flare's extra (2) is not added: it is a second projectile of hers, not a factor.

## 6. B1: the charged swing as an item

- **In his record:** bit 0 of the status area's byte +8 (record +0x1A8, payload +0x198), beside the Doppelganger's
  eight bytes (`m10-doppelganger.md`). `charge.c` reads it every frame (`SH_RECVALID` and the bit).
- **The castle keeps it.** Until now the castle wrote the status area as the Doppelganger's eight bytes and zeros
  (`crossing.c` `soma_native_store` through `aria_dg_status`), so a walk through the castle would have lost it.
  `src/aria/doppel.c` now reads byte +8 at each boot (whether or not the record carries the sets) into `struct Dg` +0xF
  (EWRAM 0x0203F2FF, the struct's spare byte) and writes it back at every store. VERIFIED by `soma-charge-keep`.
- **Given** by the seed's new kind: `["special", "Charged Swing"]` (`tools/soma_pickups.py` `KINDS["special"]`, unit
  kind 8, index 0; `SPECIAL` holds its name and description, which Aria has no strings for); `pickups.c` `give` kind 8
  calls `soma_chg_give`, which sets the bit; the pickup's own commit then writes his record to the kernel. The box:
  "Charged Swing", then "Hold B to charge; let go to strike as a charged beam" (one banner: VERIFIED, the box's first
  page in `soma-charge-pickup`). The picture spots (tanks) never give it, so no icon is needed.
- **The seed** (the coordinating session, 2026-11-20: "B1 should be in the next playtest image without waiting for
  lane P"): `tools/soma_pickups.py` `MAJOR["CHARGE_BEAM"]` is `("special", 0)`, and `python3 tools/soma_pickups.py gen`
  wrote `seeds/soma-pickups.json` again: only its comment and the Charge Core-X row changed (`["weapon", "Vjaya"]` to
  `["special", "Charged Swing"]`; VERIFIED by `git diff`). **Reading:** Vjaya is given nowhere now (it was only
  there); where it goes, if anywhere, is the lead's or lane P's call. `soma_pickups.py check` and `soma_logic.py check`
  pass on it (Mega Core-X's heavy-weapon rule is met as before: Yasutsuna, the Bamboo Sword, the Tallhammer).
  `soma-pickups-major`'s expectation for the Charge Core-X follows the seed (`expected_bytes` knows the new kind).
- **For lane P:** the logic, counting the charged swing where MARS places the Charge Beam (what the logic asked the
  Charge Beam for, Mega-X: today any weapon, with the heavy rule standing), and its own seed changes on top.

## 7. For the other lanes

- **Lane S** (the SA-X's monster, hurt only by charged strikes): `u32 soma_charged_strike(void)` in `soma.c`, 1 while
  his swing running is the charged swing, else 0 (a heavy weapon's swing until 2026-11-21). Its souls are never
  charged.
- **Lane B** (B.O.X. and X-B.O.X.: a charged swing of an overhead weapon, the lead's note of 2026-11-21): `u32
  soma_charged_overhead(void)` in `soma.c`, 1 while his swing running is the charged swing of a weapon of Aria's class 1
  (the heavy class, whose swing is the overhead arc from behind his head to the ground in front: every weapon the lead
  named, Claymore, Broadsword, Joyeuse, Claimh Solais, Final Sword, Yasutsuna, Kunitsuna, Katana, are class 1). Ask it
  where `swing_hit` meets the boss's slot, as lane S asks `soma_charged_strike`.
- **Lane R** (his swings scaled up a little): the charged swing multiplies the worth after the elements by 3; lane R's
  x3/2 on a sprite that is no boss comes after it (agreed), then the remainder and the scale.
- **Lane I:** rows below for `m3-heroes.md` 6; the new checks' rows are in `tools/README.md`.

## 8. RAM, patch sites, symbols, tiles

| What | Where | Use |
|---|---|---|
| IWRAM 0x03006E60-0x03006E75 | `charge.c` `struct Chg` | lane C's round-6 range (`r6-ram.md`): +0 the count, +1 a let-go waiting, +2 the swing running is charged, +3 the charged sound's count, +4 this frame's press is the let-go's, +5 he holds it, +6..+0xB counters, +0xC u16 the last charged worth, +0xE u16 times 3, +0x10..+0x12 sounds started, +0x13 withheld frames, +0x14 the count at the last let-go, +0x15 the last charged stance. 0x03006E76-0x03006E7F unused |
| EWRAM 0x0203F2FF | `src/aria/doppel.c` `struct Dg` +0xF | the record's status byte +8 as the castle's boot read it (was the struct's padding) |
| His record +0x1A8 | status byte +8, bit 0 | he holds the charged swing |
| `sa_SoundStop` 0x08002738 | `src/soma/symbols.txt` | mf `SoundStop`; the same bytes on vanilla and MARS (the Samus unit guards and gates the whole function) |

No patch site, no OBJ tile, palette row or OAM matrix: the glow changes his own rows 0 and 1 in `gSamusPalette`, as
his other effects do.

## 9. Checks

| Check | Steps | Mutation (`SOMA_CHARGE_MUTATE`) that fails it |
|---|---|---|
| `soma-charge`, `soma-charge-mars-demo` | Y: Samus measured (the count, the sounds' frames, the glow's steps, Fusion's multiplier, recorded; his hits are judged against the lead's 3); S: locked, stand, air, crouch, early, pirate, heavy (`tools/emu_checks/soma_charge.py`'s docstring) | `time` (full at 60), `mul` (x1), `noair`, `nocrouch`, `noglow`, `nosound`, `always` (no item needed), `plain` (the charged swing a plain beam) |
| `soma-charge-pickup` | the Charge Core-X gives it (bare MARS base, a copy of the seed with B1's row); before nothing, after a full charge on the 64th frame and one swing | `nogive`, `always` |
| `soma-charge-keep` | station, castle, station: his record keeps it through the castle | `keep` (`ARIA_MUT_CHG_NO_KEEP`) |

Results (VERIFIED, 2026-11-20, this branch on lane I's round-6 head 5a47e4d, after the lead's x3): `soma-charge`,
`soma-charge-mars-demo`, `soma-charge-pickup` and `soma-charge-keep` PASS. Y measured on both bases: full on frame 63
(the 64th held), 0xE1 at 15, 0xE2 at 64, 80, 96, 0xED at 100 (let go at 100), a part 2 uncharged and 10 charged
(Fusion's x5, recorded). His hits with ATK 200 (lane R's x3/2 on a sprite that is no boss included): Durandal on a
Hornoad in Sector 1 (weak to Slash, 250) ordinary 37, charged 112 (250 x 3 x 3/2 / 10), standing, in the air and
crouched alike; on a Space Pirate ordinary nothing, charged 90; Claimh Solais charged on the Hornoad 112. Each mutation,
run once, FAILs at its step: `time` (his count, sounds and glow off Samus's frames), `mul` (37 where 112 was due),
`noair` and `nocrouch` (no count, no charged swing), `noglow` (no glow step seen), `nosound` (no sound; `early` too),
`always` (`locked` counts and swings; `soma-charge-pickup`'s before too), `plain` (the pirate takes nothing from the
charged swing), `nogive` (no bit, nothing on the chip), `keep` (the castle's copy 0, his record back on the station
without it). The x3 is applied before any boss test (read: `soma_chg_worth` in `swing_hit`), so bosses take it too; no
boss is struck in these checks.

The first build (x5, 1ffa181): the full suite then, 243 unit tests OK and 341 emulator checks PASS. After the x3 only
lane C's checks were run (the coordinating session's quick batch: lane I runs one suite for it).

## 10. Pictures

`build/test/soma-charge/glow-<frame>.png` after a run (the stand step, frames 60-76 around full): before full he is
drawn in his own colours or the hurt flash's white (the check holds his invincibility); from full, on the frames
between the flashes, in a light red at Fusion's four steps (looked at: frame 71, step 2, is clearly red). Not shown to
the lead.

## 12. The charged swing alone is charge damage (2026-11-21)

The lead, after playing round 6 (`00-lead-directives.md`, the two entries of 2026-11-21):

> No heavy weapon weakness rule for charge beam. Only the charged shot should act as charge damage for charge weak
> enemies

and, asked whether that reaches Mega-X and the SA-X's monster, "Yes, charged swing only".

Built:

- **`soma_charged_strike()` is the charged swing alone.** A heavy weapon's plain swing is a plain beam: a sprite weak
  to Fusion's charged beam alone takes nothing from it. That is most of Fusion's bosses (Mega-X and its shields,
  Nettori, Nightmare's generator, Ridley, Yakuza, B.O.X. 2), Space Pirates, the stabilizers' parasites, and the SA-X's
  monster (lane S's rule follows by itself). VERIFIED: `soma-charge` `heavyplain` (Claimh Solais's plain swing takes
  nothing from a Space Pirate), `soma-sax-monster` `mheavy` (three plain Broadsword swings take nothing from the
  monster, its rule refusing them); mutation `SOMA_CHG_MUT_HEAVY_CHARGED` (heavy swings charged, as before) fails both.
- **Mega-X's any-weapon rule ends for swings** (`soma.c` `swing_hit`; `boss.c` splits `boss_megax_part` out of
  `boss_any_weapon`, and `boss_shielded`'s new `SH_SWING` keeps a Mega-X part in front from counting as one a plain
  swing acts on). Only the charged swing hurts Mega-X and its shields. **Reading (to confirm):** his red souls keep
  hurting Mega-X, as the lead's own earlier answer of 2026-11-19 has it ("Allow red souls to damage Mega Core X as
  well"); the new answer named the any-weapon rule and the heavy rule, not the souls. VERIFIED: `soma-fixes-1119c`
  `megax` (below); mutation `SOMA_CHG_MUT_MEGAX_ANY` (any swing, as before) fails it.
- **`soma_charged_overhead()` for lane B** (section 7).
- **The count while B is held.** His count started only on a fresh press of B; the boss checks' bots, holding B from a
  frame his update did not see as a press, then never charged (measured: count 0 through B.O.X. 2's and Yakuza's
  fights). Fusion's counter counts while B is held, pressed afresh or not (`SamusCheckShooting`, `gButtonInput &
  KEY_B`, read), so now his does too; UP+B (the throw's keys) still starts none until UP is let go. VERIFIED: `soma-
  charge` `uphold`; mutation `SOMA_CHG_MUT_PRESS_ONLY` (only a press starts it, as before) fails it.
- **Lane P:** the item's name ("Charged Swing", seed kind `special` 0) and its row (the Charge Core-X) do not change;
  the logic's "charged swing before Mega-X" is lane P's.

The checks that fought charge-weak sprites with plain heavy swings fight them with charged swings now (the change is
the lead's, the checks follow it):

- `tools/emu_checks/_charged.py` (new, not a check): `charged(t)`, a filter on a bot's keys: his record given the
  charged swing, B held on every frame, and a frame the bot asks for B with a full charge lets B go (the charged swing
  starts then). `soma-boss-megax`, `-nettori`, `-yakuza` (both phases), `-nightmare` (the generator and the eye),
  `-ridley` and `-box2` fight inside it; `soma-sax`'s `corex` step too. Yakuza's phase-1 health is set in charged
  hits (two of them, where one would now end it). `soma_boss.py`'s mutation `heavy` is now `SOMA_CHG_MUT_PLAIN` (the
  charged swing a plain beam): `soma-boss-megax` fails with it (no hit in 9,000 frames).
- `soma-elements` (`-b`, `-c`, each `-mars-demo`): the Space Pirates' steps swing charged (`Rig.swing(charged=True)`:
  B held 70 frames and let go; the rule's figure x 3, then lane R's scale).
- `soma-shells` (`-mars-demo`): the stabilizers' parasites, Claimh Solais's charged swing.
- `soma-fixes-1119c` `box`: B.O.X.'s centre from the side (the cover still hides it) and from above, charged swings.
  `megax`: the Knife charged while Mega-X forms and let go on it at once (Mega-X 900 -> 878, its stun timer to 16,
  the Varia Core-X's knockback); recharged during Mega-X's immunity, the charged swing destroys a shield; a plain
  swing on Mega-X once its immunity is over takes nothing; the red soul hurts it (868), as before; a plain swing on
  another shield leaves it. (Held against Mega-X for long his keys are withheld some frames and Mega-X does not stay:
  the steps are kept as short as the old ones, measured.)

Results (VERIFIED, 2026-11-21, on m1 at 90c1df1 merged): `soma-charge`, `soma-charge-mars-demo`,
`soma-charge-pickup`, `soma-charge-keep`, `soma-sax-monster`, `soma-sax`, `soma-boss-megax`, `-nettori`, `-yakuza`,
`-nightmare`, `-ridley`, `-box2`, `soma-fixes-1119c`, `soma-elements` (`-b`, `-c`, each `-mars-demo`), `soma-shells`
(`-mars-demo`) PASS. Mutations, each FAILs its step: `SOMA_CHARGE_MUTATE` `time`, `mul`, `noair`, `nocrouch`,
`noglow`, `nosound`, `always`, `plain`, `heavy` (`heavyplain`), `press` (`uphold`) on `soma-charge`, `nogive` and
`always` on `soma-charge-pickup`, `keep` on `soma-charge-keep`; `SOMA_SAX_MUTATE=heavy` on `soma-sax-monster`
(`mheavy`); `SOMA_FIXES_MUTATE` `anyswing` (the plain swing hurt Mega-X), `megax` and `souls` (the soul part) on
`soma-fixes-1119c`; `SOMA_BOSS_MUTATE=heavy` on `soma-boss-megax`. The full suite is lane I's for this batch.

## 13. Mega-X: his red souls no longer either (2026-11-21, the second small batch)

The lead, asked whether his red souls should keep hurting Mega-X (section 12's Reading): "Mega X: No, lets go only
with charged weapon shots actually" (`00-lead-directives.md`, "the playtest batch's questions answered", defa4f9).

- Mega-X and its shields take only his charged swing. `boss.c` `boss_any_weapon` answers for Mega-X's parts only in
  the two check builds that put the old rules back (`SOMA_CHG_MUT_MEGAX_ANY` for swings, `SOMA_CHG_MUT_MEGAX_SOULS`
  for red souls); `combat.c`'s red-soul line for Mega-X is compiled only in the second. So a red soul that meets Mega-X
  is turned as Samus's missile is (its stun timer 2, `boss_turned`), and seeking souls and familiars no longer take
  Mega-X's parts as targets. The SA-X's Soma's rules (lane S) are unchanged.
- Lane P's logic asks for the charged swing alone before Mega-X already: no change (red souls were never its rule).
- Check: `soma-fixes-1119c` `megax`'s soul part: thrown beside Mega-X, it takes nothing (878 kept), Mega-X answers
  (its stun timer 1-2, not a hit's 16; elements.c's turned count up). Mutation `souls` is now
  `SOMA_CHG_MUT_MEGAX_SOULS` (fails it: 878 -> 868); the two breakages of before (`SOMA_MUT_MEGAX_HEAVY_ONLY`,
  `SOMA_MUT_MEGAX_NO_SOULS`) are what is built now and are gone. `soma-boss-megax` PASS. VERIFIED, 2026-11-21, on lane
  I's 683ab2d merged.
- Lane R makes a charged multi-hit charge its first hit only ("Charged multi hits: Only the first hit"); the order in
  `swing_hit` is agreed with it (`lane-C-r6.md`).

## 11. Open, for the lead

- The glow and the sounds are a first try, judged by the checks against Fusion's frames, not by eye or ear (4).
- Fusion's charging particle and the muzzle flare are not built (4).
- Where Vjaya goes once the Charge Core-X gives the charged swing is lane P's or the lead's (6); the lead: "It'll be
  in the rando pool" (2026-11-20).
- With only the charged swing hurting most bosses, a boss fight is one charged swing every second or so (Fusion's
  own pace for her charged shot); the boss checks' fights are slower for it but within their frame limits.
