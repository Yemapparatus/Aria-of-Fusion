# M4 Soma's life on the station: death, being hurt, the damage he takes, what he collects, recharge pads

> **After the integration (2026-11-11, `m3-heroes.md` section 7).** Merged with soma-combat and sound: the dying
> pose's frame counter is `struct Life` +0x29, not `Anim.pad` (soma-combat uses that byte as the mark of a finished
> one-shot animation); a death ends a swing in progress, and H3 now kills him 16 or 17 frames into a swing (mutation
> `death-blade`); `TO_ROOM21` holds LEFT for 118 frames, not 120 (with Aria's slide the 120 carried him over the pit's
> edge on the MARS bases); the sound state that the sound piece had put at 0x03006180 moved to 0x030062C0. His death
> on the demo images themselves (the room made cold by the poke of `death_ways.py`) is in `heroes` and `heroes-mars`.

> **Independent verification (2026-11-11): `m4-soma-combat.md` section 10.** A real recharge room (1/11), real
> enemies (the zombies of 1/0), a real yellow X and a real tank (1/39) were met there on the demo images, and four
> faults of the hand-over to Samus's code were repaired (he hung in the falling pose through an elevator ride).

Stage 4 of the hero ports, one builder's piece (branch `stage4/soma-life`). The lead played the demo and reported
faults of the visiting heroes; the directives' newest section adds two provisional rules. This piece is Soma as the
visitor on the station: how he dies, how a hit looks, what a hit costs, what he gets from the things he touches. His
swing, his red soul, the MP number on the HUD and his sounds are other builders' pieces and are not touched here.

Everything ran in mGBA 0.10.5 with its HLE BIOS through `tools/sram_trace.py`; **nothing ran on hardware**. Claims are
tagged VERIFIED (how), INFERRED or ASSUMED. Addresses are vanilla (Fusion `AMTE`, Aria `A2CE`).

Code: `src/soma/life.c`, `src/soma/life_orig.s` (new); edits inside `soma_update` and `soma_set_pose` (`soma.c`),
`choose`, `soma_update_graphics` and `sa_hero_draw` (`soma_gfx.c`), `soma_hero_store` (`hero.c`); one block each in
`numbers.h`, `symbols.txt` and `patches.json`. Check: `tools/emu_checks/soma_life.py`. Scratch scripts:
`tools/spikes/soma-life/`. Outputs: `build/soma-life/`.

## 1. Results in one page

| Item | As built | Proof |
|---|---|---|
| Death | Aria's own death animation (list entry 51: knocked off his feet, then lying), at the half speed Aria shows it, where he was hit; black, then Fusion's white flash and his fade to white; game mode 8 and the kernel's restore as before, in the same number of frames as Samus's own death | VERIFIED `soma-life` H3 on three bases, against Aria (session A) and Samus (session Y); sheets looked at |
| The stray piece | It was Samus's hair: two pieces of her dying graphics, copied every frame by Fusion's own dying code into the lower left of his cell. Gone | VERIFIED: tiles compared with Aria's page on every frame of the death; mutation `death-stage0` |
| Being hurt | Aria's flinch as measured in the castle: hurt animation 27 frames, no control, not moved, 50 frames of invincibility | VERIFIED H1 against session A |
| The damage he takes | The hit's own figure from Fusion's stat table, before Samus's suits and not capped by her energy, through a hook on `SpriteUtilTakeDamageFromSprite`; the unit's provisional rule (2 x D - DEF) unchanged; her `gEquipment` byte for byte unchanged | VERIFIED H1, H2, Y (on `mars-demo` the same sprite costs suited Samus 28 and him the full 94); mutation `suit-damage` |
| The room's own damage | Heat, cold, lava, acid now reach him (they did nothing before: Fusion applies them inside `SamusUpdate`, which he replaces). Her suits do not protect him | VERIFIED by a scratch run with the room's effect byte poked (section 5); no real heated room walked |
| X parasites | An absorbed X fills him: its energy as HP x 3, its missiles as MP x 4, capped by his record's maxima; her figures untouched | VERIFIED for the yellow X against Samus in the same room (R, Y); the green and red X were not met (INFERRED: same routine) |
| Recharge pads | The pad's steps fill his HP, then his MP, to his maxima; her figures untouched | VERIFIED on a stand-in pad (the save pad's sprite id rewritten; the pad's own AI ran). No real recharge room was located |
| Tanks and abilities | Fusion's code writes them into `gEquipment` as before (her kit); at his exit or station save her record is now written with them | VERIFIED with a pickup stood in for by a poke (R); **a real tank touch was not reproduced** (section 6) |
| Palette follows Fusion's fades | not looked at | not done |

## 2. His death

### 2.1 The fault, reproduced

On the unchanged tree (`python3 tools/spikes/soma-life/death.py base`, save room arrival, the room to its left, HP 1,
that room's sprite moved onto him), looked at in `build/soma-life/death-base/sheet-0.png`, `sheet-1.png` and
`at-60.png`: he stands still on a black screen for about 130 frames with a pink and yellow piece about 24 x 16 px at
his lower right, slides to the middle of the screen, whitens, snaps back to his own colours on the white screen, then
fades. VERIFIED.

What the piece is. VERIFIED by reading OAM and VRAM during the black phase (`death_oam.py` and one-off tracer runs
of this stage): only his two 64 x 32 parts are on screen, and OBJ tiles 0x48-0x4A and 0x68-0x69 (the
lower left corner of his cell; he faces left, so it shows at the lower right) are not Aria's page data. They come back
40 frames after being zeroed. The writer is Fusion's own `SamusUpdateGraphics`, case `SPOSE_DYING`, stage 0: it copies
two pieces of Samus's dying graphics (mf names them `sArmCannonGfx_Dying_HairTop0` and `HairTop1`, 3 and 2 tiles) to
0x06010900 and 0x06010D00 with an immediate DMA every frame (mf `src/samus.c`; VERIFIED by reading, and the tile
counts and addresses match the measurement). `port-soma-all.md` 2.3 took the piece for part of his standing frame; it
is not: in the save room the same frame's tiles equal Aria's page with those tiles blank (`station_rows.py`).

### 2.2 The repair

- `soma_life_death_begin` (life.c), called where his death starts (the killing hit in `soma_set_pose`, also when he is
  killed while Samus's code carries the body): Fusion's dying sequence starts at stage 1 instead of 0
  (`gSamusAnimationInfo.loadingSave`, 0x030012D8) and the two dying velocities are zeroed. Stage 0 is the only stage
  that copies the hair and the only one in which `SamusDying` slides the body to the middle of the screen; the
  sequence's clock does not read the stage until its own counter ends (mf `SamusDyingGfx`), so its length is unchanged.
  VERIFIED: 227 frames from the dying pose to game mode 8 for him and 227 for Samus herself by the same sprite in the
  same room (sessions H and Y, three bases).
- `soma_gfx.c`: in the dying pose he plays Aria's animation 51 once and holds its last frame, stepping every second
  frame; his colours stay his own until the sequence's last stage, where they fade to white with Fusion's counter.

Aria's death, measured (`aria_measure.py`, castle corridor 00-00, HP set to 1, a zombie's touch; sheet
`build/soma-life/aria-measure/death-sheet-0.png` looked at): the player entity's animation is list entry 51; his OBJ
block shows frames 46, 47, 44, 128, 129 for 14, 14, 14, 22 frames and then the last. The list itself says 7, 7, 7, 11,
111: Aria plays its death at half speed. VERIFIED. The entity rises 8.25 px during it; that offset is not applied on
the station (he lies about 2 px above where his feet were; the screen is black by then).

Looked at after the repair: `build/soma-life/t2/soma-life/H3-death-sheet.png` and the `mars-demo` one (every 8th
frame): he is knocked back, lies, the screen is black with only him on it, turns white, he fades. No piece of Samus,
no garbage. VERIFIED on vanilla and `mars-demo`; `mars` passed the same assertions but its sheet was not looked at.

### 2.3 Ways of dying

| Way | Result |
|---|---|
| A sprite's touch (Sector 1 room 21's large sprite, id 115) | VERIFIED, check H3, three bases |
| A sprite's projectile (that sprite's shots, id 63) | he died of one in a scratch run (HP 0, death started); RAM only, **the frames were not looked at** (a second run that kept the sprite away to provoke a shot got none in 900 frames). INFERRED the same: it is the same damage routine and the same death start |
| The room itself (cold, the room's effect byte poked to 6) | VERIFIED `death_ways.py cold`: dead after 3 ticks from HP 7, game mode 8 after 227 frames, his cell tiles Aria's on every frame but the one after each frame change (the copy is made in the next VBlank); `build/soma-life/ways-cold/sheet.png` looked at: the same clean sequence. No room with a real hazard was walked |
| Killed while Samus's code carries the body (a pad, an elevator) | code path added, **not run** |
| Routines that write Samus's energy themselves (SA-X ice beam, Zazabi, Yakuza, the blue X) | not run; they still go through the old measure (section 4) |

A death in mid-air leaves him in the air: Fusion's sequence no longer moves him and he has no gravity while it runs.
Not tried.

## 3. Being hurt

The fault as described ("no hurt animation") did not reproduce on the unchanged tree: `hurt.py base` shows animation
14 playing with a push of 12 px and a hop. What was wrong was the size of the reaction and the damage (section 4).

Aria, measured (`aria_measure.py`; check session A repeats it every run): a zombie's touch costs 7 HP; animation 14
runs 27 frames (frames 44, 25, 26 for 20, 3, 3 and one more frame); his x changes by half a pixel and comes back;
the next hit landed 50 frames after the first with the enemy standing on him. VERIFIED, two hits. Only this enemy was
measured: whether a heavier hit throws him (Aria's frames 46 and 47 look like it) is **not known**.

As built (`numbers.h`): `SOMA_FLINCH_FRAMES` 27 without control and without a push, `SOMA_IFRAMES` 50. Fusion's own
knockback request (a push with no damage) keeps the old push. `SOMA_HURT_PUSH 1` restores the old push for hits too.
VERIFIED H1: the frames drawn and their durations equal Aria's list and Aria's measured run, x does not change, the
timer starts at 49.

## 4. The damage he takes

Before: `soma_set_pose` read the hit as the drop of Samus's energy, so it was reduced by her suits and capped by her
energy. Now `soma_take_damage` replaces the entry of `SpriteUtilTakeDamageFromSprite` (0x0800FE18). With Soma in play
it lets Fusion's routine do the arithmetic on a Samus with the Varia and Gravity bits cleared and a probe energy of
0x7000, reads the figure back, restores her energy and suit byte, and takes the unit's rule
(`max(1, 2 x D - 11)`) from his HP. Her `gEquipment` is never left changed; only at his death her energy is set to 0
for the instant Fusion's `SamusSetHurtPose` reads it, as before.

VERIFIED (`soma-life` H1, H2, Y):
- The figure equals the sprite's damage in Fusion's stat table, read from the ROM through the routine's own literals
  (94 for sprite 115), and his HP drops by 177 = 2 x 94 - 11.
- With Samus poked to Varia + Gravity and 20 energy the figure is still 94 and her bytes are as poked. Under the
  mutation the figure is 20.
- Samus herself loses 94 to the same touch with no suit (vanilla, `mars`) and 28 in the seed's suits (`mars-demo`).

Not covered by the hook, still measured the old way (after her suits, capped by her energy), none of them run:
`SpriteUtilTakeDamageFromSaXIceBeamWithoutVaria`, the constant damage of Zazabi and Yakuza, the blue X.

## 5. The room's own damage, and Samus's suits

**Decision (provisional, for the lead): her suits do not protect him.** The room hurts him as it hurts a Samus with no
suit, at Fusion's tick rates for that case (acid every frame, lava every 3rd, heat and cold every 10th, knockback cold
every 4th with a push every 88 frames), `SOMA_HAZARD_HP` 3 a tick: a fresh Soma (320) lasts as long as a fresh Samus
(99). Water does nothing. Before this stage the room did nothing to him at all. Against: Sector 3 and Sector 5 gate
him as they gate a suitless Samus, whatever Samus owns; a soul or an armour could be made his protection later.

VERIFIED by `explore.py hazard` (room 21 with the room entry's effect byte poked, not a real heated room): lava 33
ticks in 100 frames, cold 10, knockback cold 25 and a push; Samus's energy stayed 99; from HP 5 in the cold he died
and reached game mode 8. Not in the check.

## 6. What he collects

Rule (the lead's provisional rule, directives 2026-11-11): refills refill the hero in play; station tanks, abilities
and expansions go to Samus's kit.

- **X parasites** (`soma_refill_samus` at `SpriteUtilRefillSamus`, 0x080123C4): Fusion's energy figure x 3 is HP, its
  missile figure x 4 is MP (`SOMA_REFILL_*`), capped by the maxima in his record; power bombs are ignored. So yellow
  +30 HP, green +8 MP, red and a Core-X fill both. The factors keep the share of a fresh hero's figure about equal;
  ASSUMED acceptable, a decision for the lead. VERIFIED (R, Y): the room's sprite made to die, its two yellow X
  brought to him: +30 HP; the second, taken 5 HP under his maximum, +5; Samus's `gEquipment` unchanged; the HUD
  mailbox follows; the same X gives Samus 10 energy. Screenshot `R-x-absorbed.png` looked at: his HUD reads HP 130.
- **Tanks, abilities, expansions.** Fusion's and MARS's pickup code writes `gEquipment` and the bytes at 0x0300003B
  whoever touches the item (read in mf `bg_clip.c`; unchanged). New: at his arrival her kit is read (and loaded from
  her record if she has a valid one); at an exit or a station save her record is written from RAM if it was valid or
  if her kit differs from what it was at his arrival. Her record stays not valid when he collected nothing and she has
  never played (as `soma-visitor` expects). VERIFIED with a stand-in (R): missile maximum and count poked + 5 in the
  tube room, the real exit; the live block holds a valid Samus record with those figures and a correct CRC, Fusion's
  live slot holds them, his own record is as he left; on his return through another boundary end RAM has them and he
  is Soma. (Fusion's slot carries her kit by itself; her record matters when she has one already, which the arrival
  would otherwise put back over the slot, and it is what the lead's rule asks to be checked.) `R-after-pickup.png`
  (mars-demo) looked at: the HUD is his (HP 77, MP 10). **Not verified: a real tank
  touched by him** (a tank block written into the room's clip map was not collected; not pursued), an ability from a
  data room, and Samus then playing with the kit (INFERRED from `native_apply`, which `heroes` proves for her own
  record).

## 7. Recharge pads and save stations

`SpriteUtilRefillEnergy`, `...Missiles`, `...PowerBombs` (0x08012340, 0x0801236C, 0x08012398) are the steps a
recharge pad and the ship call. For Soma an energy step is +30 HP, a missile step +40 MP, a power-bomb step nothing;
each returns "still filling" as Fusion's does, so the pad's own sequence runs. VERIFIED on a stand-in (R): the save
room's save pad given the id of the energy-and-ammunition pad; he steps on it, Samus's pad poses run on her code, his
HP goes 100 to 320 in steps of 30 and his MP 10 to 80, her `gEquipment` unchanged, and he walks off after A.
`R-recharged.png` looked at (the pad's picture is wrong, as expected of the stand-in). **No real recharge room and not
the ship.**

**Decision: a save station does not heal him**, as it does not heal Samus (Fusion's save pad refills nothing; Aria's
statue does, in the castle). Against: his only heal on the station is then an X or a recharge pad.

## 8. Hooks, RAM, costs

| Site | Patch | Notes |
|---|---|---|
| 0x0800FE18 `SpriteUtilTakeDamageFromSprite` | `soma-life-take-damage`, longjump r3 | stub `sa_TakeDamageFromSprite_orig` |
| 0x08012340, 0x0801236C, 0x08012398 | `soma-life-refill-energy`, `-missiles`, `-power-bombs` | stubs re-load `gEquipment`'s address (the displaced literal load) |
| 0x080123C4 `SpriteUtilRefillSamus` | `soma-life-refill-samus` | MARS's body differs after the entry; the stub continues in it |

The five entries have the same 8 bytes on vanilla and MARS (VERIFIED: `make guards`, 271 ok on three bases). With the
switch clear each hook is one byte test and the routine's own code.

RAM: `struct Life` at IWRAM 0x03006180-0x030061BF (ASSUMED free on the unit's evidence for 0x03006000-0x0300613F;
cleared by Fusion's start-up). `Anim.pad` (0x0300607B) now counts dying frames. One more `kernel_hero_read` per
start-up as Soma (her record), one more `kernel_hero_write` at an exit or save when her kit is written.

## 9. The check and its mutations

`soma-life`, `soma-life-mars`, `soma-life-mars-demo` (about 15 s each; sessions H, R, Y and, on vanilla, A; see the
module's docstring). What makes it more than a comparison with our own record: the damage is compared with Fusion's
stat table in the ROM and with Samus's own loss; the frames with Aria's animation list and with Aria playing; the
death's length and the X's gift with Samus in the same room; the kit with the chip.

| `SOMA_LIFE_MUTATE` | Result (vanilla, VERIFIED) |
|---|---|
| `suit-damage` | FAIL: H2 damage 20, not a table figure |
| `death-stage0` | FAIL: H3 tiles (6,0) (6,1) (6,2) (7,0) (7,1) of his cell not his; he moved |
| `death-stand` | FAIL: H3 frames 13, 14, 13, 12 instead of Aria's death frames |
| `no-refill` | FAIL: R the pad leaves him at 100 / 10 and the X gives nothing |
| `no-kit-record` | FAIL: R Samus's record not valid after the exit, nor at his return |

Runs of this stage (VERIFIED): `make test-unit` 164 OK; `make guards` 271 ok on three bases; the whole suite
(`python3 tools/test_emu.py --jobs 3 --out build/test-all`) **89 of 89 PASS**, no skip, with the source as committed
(86 earlier checks, among them `soma-native`, `soma-native-mars`, `samus-native-soma`, `samus-native-fusion` and its
MARS bases, `soma-visitor` x3, `soma-elevator` x3, `heroes`, `heroes-mars`, and the three new ones). The check file
gained the recharge pad and the return visit after that run; the three `soma-life` checks and the five mutations were
then run again with the final file (`build/soma-life/final/`, `build/soma-life/mut-*/`). `make demo` gives SHA-1
fbf407a89a61b4c09e9abbd0ac9405cc201909dc and `make demo-mars` f1b8fdcd899062e9a564ee58e8363a9d2e222589, equal to the
`heroes` and `heroes-mars` images of the suite run.

## 10. Decisions the lead may overrule

1. A hit is Aria's flinch in place (27 frames, 50 of invincibility), not the earlier push; measured on one enemy only.
2. Samus's suits do not protect him from hits or from the room; the room costs 3 HP a tick.
3. Refill rule: energy x 3 as HP, missiles x 4 as MP; power bombs nothing.
4. A save station does not heal him.
5. He dies where he was hit (no slide to the middle of the screen), with Aria's frames at Aria's half speed.
6. Samus's record is written at his exit or save only if it was valid or he changed her kit.
7. The damage rule itself (2 x D - 11) is the unit's earlier provisional one, kept: sprite 115's touch costs 177 of 320.

## 11. Not done, not verified

- The palette following Fusion's fades (item 6 of the brief): not looked at.
- A real recharge room, the ship, a real tank or ability pickup, a green or red X, a real heated or cold room.
- Looking at the frames of a death by projectile and by the room; a death in mid-air or on a pad.
- The damage routines outside the hook (section 4).
- Aria's reaction to a heavy hit; the entity's rise during Aria's death.
- Nothing on hardware.

## 12. What other documents should say (not edited here)

- `m3-heroes.md` 5 and `m3-soma-in-fusion.md` 4, 5: his death is Aria's and clean; damage in is the hit's own figure;
  pickups: refills are his, tanks go to Samus's record; the room's damage reaches him.
- `port-soma-all.md` 2.3: the stray piece was Samus's dying hair, not his frame.
- `CLAUDE.md`, `README.md`: three more emulator checks (`soma-life`, `-mars`, `-mars-demo`).
- `docs/README.md`: index this page.
- `architecture.md`: the Soma unit's IWRAM in Fusion now reaches 0x030061BF.
