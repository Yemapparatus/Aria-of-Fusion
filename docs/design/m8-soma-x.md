# M8, lane X: the X parasites with Soma as the hero (2026-11-18)

Lane X of the Opus 5.5 round 3 (`m8-orchestration.md` 10): two of the lead's notes from playing the Soma mode
(`00-lead-directives.md`, 2026-11-18), "Enemies don't seem to drop green X, they should sometimes" (section 1) and "The
red X that came out of the eye door Gadora was grey" (section 2). Claims are tagged as in every design document:
**VERIFIED** (measured or read in this session, how is said), **INFERRED**, **ASSUMED**.

Code: `src/soma/xpar.c` and `src/soma/xpar_orig.s` (new, lane X's), one patch site (section 1), one hook in
`src/soma/soma_gfx.c` (section 2). Check:
`tools/emu_checks/soma_x.py`. Results of each run in `build/test/<check>/`, the runs before the change in
`build/before-x/` and the mutation runs in `build/mut-x-*/` (all git-ignored, in the lane's worktree).

## 1. Green X for Soma (X1)

### 1.1 Fusion, read

- **An X's kind is chosen when the dying sprite becomes the X** (mf `x_parasite_util.c`: `XParasiteInit`, then
  `XParasiteDetermineColor(X_PARASITE_TYPE_FROM_SPRITE, spriteId)`; MARS's name for it is `DetermineXParasiteType`,
  vanilla 0x080617C4 in MARS's `mf_u.sym`; VERIFIED read). A roll of 1 to 1024 (`gSpriteRandomNumber & 3` the high
  bits, `gFrameCounter8Bit` the low; the random number itself is a table entry picked by the sprite's slot, the frame
  counters and the sprite's x + y, mf `SpriteUpdateRandomNumber`) falls in the sprite's red, green or yellow band
  (`sPrimarySpriteStats` fields 4-6, +8, +0xA, +0xC of each 14-byte entry: the Hornoad's 823, 200, 1 in vanilla, 812,
  200, 12 on MARS, whose `qol/increase-red-x-drops.s` raises red; a Gadora's 0, 0, 1024; VERIFIED read in the image by
  the check). Then Samus's figures decide:
  - a **green** roll stays green unless `SpriteUtilCheckMissilesFullAndEnergyNotFull` (0x080124D0) holds: she owns no
    missile kind (`gEquipment.weaponsStatus & MBF_ANY_MISSILE` clear; MARS tests bit 0 alone, `nonlinear/main-missiles.s`
    at 0x080124D6), or her missiles are full and her energy is not; then it is yellow;
  - a **yellow** roll stays yellow unless `SpriteUtilCheckEnergyFullAndMissilesNotFull` (0x080124A0) holds: her energy
    is full and she owns missiles that are not full; then it is green;
  - a Core-X's own X is green on `gSpriteRandomNumber < 5` or on that second test; an X placed in a room is yellow;
  - MARS adds a guaranteed red X (its hijack at 0x080617E6) when her energy and missiles are full, she owns power bombs
    and has none left.
- What an absorbed X then gives is another routine (`SamusAbsorbX`, `SpriteUtilRefillSamus`), which `life.c` already
  turns into his HP and MP by the refill rule (`m4-soma-life.md` 6: energy x 3 is HP, missiles x 4 is MP).

### 1.2 Measured with Soma, before the change

`soma-x-kind` (1.4) on the unchanged source, vanilla base (`build/before-x/soma-x-kind/`; VERIFIED): with his figures
and Samus's kit set against each other, the X's kind followed her kit and never his.

| Case (12 Hornoads killed beside him) | his HP / MP of 320 / 80 | her kit | X |
|---|---|---|---|
| full | 320 / 0 | energy full, no missiles (her kit in the Soma mode) | 12 yellow |
| mp-full | 160 / 80 | energy full, missiles 0 of 10 | 12 green |
| both-low, shares, shares-3 | 160, 318, 317 / 0 | energy full, no missiles | 12 yellow each |
| one Hornoad killed by his swing | 320 / 0 | as full | yellow |

The same on the bare MARS base (`build/before-x/soma-x-kind-mars/`, VERIFIED). In the Soma mode Samus owns no missiles
(the bare MARS base's new game), so every green roll turned yellow and every yellow roll stayed yellow: **no green X
at all, the lead's note** (INFERRED from these runs: the playtest image is that base with the same Soma unit). The
yardstick, Samus in the same image and room with Fusion's rule on her own figures (session S): energy full and
missiles 0 of 10, 12 green; energy half and missiles full, 12 yellow; both low, 2 green and 10 yellow; energy full and
no missiles, 12 yellow.

### 1.3 Built

- **Patch `soma-x-kind`** at XParasiteDetermineColor's entry (vanilla 0x080617C4, a `longjump` through r3, free at
  entry: two arguments, r3 written at 0x080617D6 before it is read). Its 8 bytes are the same on vanilla, mars and
  mars-demo (VERIFIED: `tools/spikes/soma-life/dis.py 0x080617C4 0x40 vanilla mars mars-demo`; MARS's own hijack is
  at 0x080617E6, after them), one guard; `make guards`: ok on the three bases. The stub `sa_XParasiteDetermineColor_orig`
  (`xpar_orig.s`) re-does the 8 bytes as mnemonics and goes on at 0x080617CC (`sa_XParasiteDetermineColor_resume` in
  `symbols.txt`).
- **`soma_x_kind`** (`xpar.c`): with the switch clear, Fusion's routine as it was. With the switch set, the same
  routine runs with his figures in her place, read by the refill rule's shares (`numbers.h` `SOMA_REFILL_*`: 3 HP an
  energy unit, 4 MP a missile), and her first twelve bytes of `gEquipment` are given back after it:
  - her energy = his maximum HP / 3 - (what he is missing) / 3, her maximum = his maximum / 3; missiles the same from
    MP / 4. So "full" is "less than one of her units missing": 318 of 320 HP reads as full, 317 does not;
  - every missile kind owned (he always has MP; vanilla tests the four bits, MARS the first);
  - no power bombs, so MARS's guaranteed red X never comes for him. **Reading, for the lead:** power bombs mean nothing
    to him (`life.c` gives him nothing for them), so that MARS rule has nothing to read.
  The kind is still Fusion's own roll against the sprite's own bands: green X now come as they come for Samus, from
  the green band whenever his MP is not full (about a fifth of a Hornoad's), and from every roll when his HP is full
  and his MP is not; never a green when his MP is full and his HP is not.
- **RAM:** `struct XLane` at IWRAM 0x03006800-0x03006807 (lane X's reserve, `m8-orchestration.md` 9): +2 u16 the kinds
  chosen on his figures, +4 u16 and +6 u16 the energy and missiles the last choice read. The reserve was measured free
  (1.4: all zero at his arrival; the unused tail 0x03006828-0x0300683F kept a pattern through the session). No OBJ
  tile, no palette row.

### 1.4 The check

`soma-x-kind` (vanilla) and `soma-x-kind-mars` (bare MARS base), `tools/emu_checks/soma_x.py`, about a minute each:
the hero image with the probe (as `soma-exp`), two tracer sessions handed over to Sector 1's west tube room (room 49).
A Hornoad is put beside him (a place of its own each kill, since the roll adds the sprite's position), Fusion's own
AI sets it up, it is killed (health 0 and the dying pose `ProjectileDealDamage` leaves; Fusion's death and X code run)
and the X's `samusCollision` is read (0x0F yellow, 0x10 green, 0x11 red), then the X is taken away. His HP and MP and
her kit are poked just before each kill. Session K (Soma), after one Hornoad killed by his own swing: the five cases of
1.2. Session S (Samus): full, mp-full, both-low, none. Wanted: K and S full every X not red green; mp-full every X not
red yellow; both-low at least one yellow (the control: the yellow band is in the samples); K shares (HP 318) every X
green, K shares-3 (HP 317) at least one yellow; S none every X yellow; her `gEquipment` byte for byte as poked after
every kill of K; the hook's count of kinds at least the X made; the reserve clear at the arrival and the canary kept.

Results with the change (VERIFIED, `build/x1/`):

| Case | K (Soma), vanilla | K, MARS | S (Samus), vanilla | S, MARS |
|---|---|---|---|---|
| full | 12 green (and his swing's: green) | 12 green (swing: green) | 12 green | 11 green, 1 red |
| mp-full | 12 yellow | 12 yellow | 12 yellow | 12 yellow |
| both-low | 4 green, 8 yellow | 4 green, 8 yellow | 2 green, 10 yellow | 2 green, 10 yellow |
| shares (HP 318) | 12 green | 12 green | | |
| shares-3 (HP 317) | 2 green, 10 yellow | 2 green, 10 yellow | | |
| none (her kit in the mode) | | | 12 yellow | 12 yellow |

The hook chose 61 kinds for the 61 X of K; `XLane` at the end: kinds 61, the last energy 105 and missiles 1 (HP 317,
MP 0 plus his regeneration). **Mutation** `hers` (`SOMA_X_MUTATE=hers`, define `SOMA_MUT_X_KIND_HERS`: her figures
choose, as before): FAIL with five problems (his swing's X yellow, the hook chose 0 kinds, full 12 yellow, mp-full 12
green, shares 12 yellow; `build/mut-x-hers/soma-x-kind/`, VERIFIED).

**The whole suite** with the change (VERIFIED): 187 unit tests OK; 217 emulator checks PASS, the trunk's 215 and the
two new (before the change: 215 of 215); the run also held section 2's check, then not yet passing and not part of
this piece. Run three at a time (`EMU_SLOTS=3`) by a script that removes each check's
images once it has run (the laptop's disk was nearly full with five lanes building at once); the same checks and
runner as `make test`.

Not done: the kind of a Core-X's own X and of MARS's guaranteed red with his figures (the same routine, INFERRED, not
run); a play of the playtest image by hand.

## 2. The Gadora's red X in its colours (X2)

### 2.1 Fusion, read

- The X's three kinds are one picture drawn in three OBJ palette rows: red row 2, green row 3, yellow row 4 (mf
  `data/sprites/x_parasite.c`, `sXParasiteOam_Red/Green/Yellow`: tiles 0x1C0-0x1CA, palette 2, 3, 4; an X has
  spriteset slot 0 and palette offset 0, so the rows are absolute; VERIFIED read).
- **Row 2 is loaded when play begins** (mf `in_game.c`: six rows from 0x083E40DC into OBJ rows 2-7) and its first
  colours again at each room load by `ProjectileLoadBeamGraphics` (five colours of Samus's beam palette); no other code
  of play writes it but the colour effects (fades, the power bomb's tint), which copy palette RAM and back (VERIFIED
  read: every `PALRAM_OBJ` write in `ref/mf/src` outside the menus and cutscenes). So the red X and her beams share row
  2: the beams colours 1-4, the X 11-15 (measured below).
- A Gadora (`PSPRITE_GADORA_ARACHNUS` 0x8F and its nine siblings) has the shares 0, 0, 1024: its X is always red. It
  dies when its eye (secondary sprite 0x47) has no health left: the eye's AI puts the Gadora in
  `SPRITE_POSE_DYING_INIT` (mf `gadora.c`).

### 2.2 Measured, before the change

`soma-x-red` (2.4) on the unchanged source, the playtest image (bare MARS base; `build/before-x/soma-x-red/`,
VERIFIED):

- **Samus** (session Y), Main Deck room 10 through its door 86: OBJ row 2 at the arrival is 0x0000 / 0x7FFF 0x1FFF
  0x02FD 0x253F / six times 0x0000 / 0x2E1F 0x04DC 0x0014 0x2484 0x7FF7. The Gadora's eye set to 0 HP: 45 frames later
  one X, `samusCollision` 0x11 (red), its OAM entry tile 0x1C0 in row 2, and row 2 as at the arrival.
- **Soma** (session R), the same room through door 84 (the way lane P's walk and the lead came): row 2 at the arrival
  the same as hers. His red soul thrown (UP+B, the Winged Skeleton's spear): row 2 holds the spear's sixteen colours
  (0x314C 0x1062 0x7F9B ... 0x7FFF, Aria's greys and whites), put there by `soma_gfx.c` through Fusion's Samus palette
  buffer. 90 frames after the spear was gone, **row 2 still held the spear's colours**. The Gadora's eye set to 1 HP,
  his spears (`soma_walker.spear_at`, 9 thrown) killed it: one X, 0x11, its OAM entry in row 2, drawn in the spear's
  colours (`R-red-x.png`, looked at, zoomed: a grey and white X at the hatch).
- **Why** (read in `soma_gfx.c` and `combat.c`, INFERRED from the measurement): while a soul of his borrows row 2
  (`combat.c` `sc_spear_active`: a thrown soul, or a blue soul out: Buer's wheels, the Giant Ghost, Flying Armor, the
  Black Panther's dash) `soma_update_graphics` puts its colours in `gSamusPalette` row 2 and sets
  `gSamusPaletteLength` to 96 bytes, and the in-game VBlank copies three rows. When none is out the length goes back to
  64, the copy stops at row 1, and nothing wrote Fusion's colours back: row 2 kept the last soul's colours until
  Fusion's in-game start loads rows 2-7 again (after the pause screen or a death, for instance; INFERRED, not run). The
  X's OBJ row was right (2, as hers) and its palette load is Fusion's, untouched: the row's colours were wrong.

### 2.3 Built

- **`soma_x_row2(borrowing)`** (`xpar.c`), called from `soma_update_graphics` (`soma_gfx.c`, lane E's file: the
  declaration, a macro for `struct XLane` +0 and two marked calls in the branches of its `sc_spear_active()` test,
  reached only while he is the hero). On the first frame a soul borrows row 2 it keeps the row as palette RAM holds it
  then (Fusion's: the borrowing soul's colours reach palette RAM only at that frame's VBlank); on the first frame
  nothing borrows it, it writes those sixteen colours back into palette RAM. The write is straight into palette RAM,
  since from that frame on his palette buffer's copy stops at row 1 (length 64). So a red X shows Fusion's colours
  whenever no soul of his is out. `soma_gfx.c` reads +0 itself and calls only on the two edges: a frame with nothing
  to change costs one load.
- **Why the edges only.** A call on every frame (with a second `sc_spear_active()`) made `soma-weapon-gfx-mars-demo`
  fail: the crouched Claimh Solais was drawn on 21 frames on the station against Aria's 20, four frames differing
  (VERIFIED, run twice; it passed in the baseline, with section 1, and passes with the edge calls). INFERRED: a frame
  of the station's heaviest swing (its picture turned in software, lane W) is that close to a frame's time, and the
  extra work made one frame late. **For every lane:** work added to his every frame can shift that check.
- **Never with the switch clear.** A first version also called it while Samus is the hero (for a swap in place). The
  whole suite caught it: `samus-speed-mars-demo` failed ("IWRAM stray": the range 0x03006400-0x03006F84 not as the
  check left it; VERIFIED: failed with the call, passes without it, passed in the baseline and with section 1). The
  check writes a stray word at 0x03006800, inside her IWRAM code in the castle (0x03006400 on, `m3-heroes.md` 6), and
  Samus in the castle runs Fusion's own code with the switch held at 0 (`m3-heroes.md` 6), `SamusUpdateGraphics`
  and so `soma_update_graphics` among it: the call read the stray word as "borrowed" and wrote over her range
  (INFERRED from the failure and that map). A return to Samus on the station is a fresh start of Fusion today
  (`m3-heroes.md` 6, his tiles' note), whose in-game start loads row 2 itself, so nothing is lost. **For every
  lane:** code reached from Fusion's routines that Samus's unit runs in the castle must not touch the Soma unit's RAM
  with the switch clear.
- **RAM:** `struct XLane` grows to 0x03006800-0x03006827: +0 the row is borrowed, +1 times it was given back, +8
  sixteen u16, Fusion's row 2. 0x03006828-0x0300683F stay unused (the checks' canary). No patch site, OBJ tile or row
  of its own.
- **Not changed, for the lead and lane E:** a soul out still borrows row 2, so a red X on screen while a spear flies
  or while a blue soul is held out (Buer's wheels, the ghost, the armour, the dash) is drawn in that soul's colours for
  that time (INFERRED from the code; the check measures the frames after). Every OBJ row is in use while he plays
  (0 his, 1 the weapon, 2-7 Fusion's common sprites, 8-15 the room's sprites; INFERRED from mf `in_game.c` and
  `sprite.c`), so a row of the soul's own would be taken from a room's sprites; the choice of row is lane E's
  (`m3-heroes.md` 6).

### 2.4 The check

`soma-x-red`, the playtest image (as `soma-walk` builds it), two tracer sessions:
- **R:** New as SOMA, the journey to the station (`soma_walker.to_station`), Main Deck room 10 through door 84
  (`soma_walker.warp`). Row 2 read at the arrival; a spear thrown (UP+B) and row 2 read while it flies; 90 frames after
  no soul is out (the spears' and the blue soul's state in `combat.c`'s structs), row 2 read again; the Gadora's eye
  set to 1 HP and his spears thrown until it is gone; once its X is there and no soul is out, the X's kind, its OAM
  entries' row and row 2 read. A pattern written on 0x03006828-0x0300683F at the arrival is read at the end.
- **Y:** New as SAMUS (the Samus mode's start), the same room through the Gadora's door 86 (she arrives beside it, on
  screen), the eye set to 0 HP; the same readings.
- Wanted: the spear borrows row 2; row 2 after it and under the red X equal to the arrival's; one red X (0x11) drawn
  from row 2 in both sessions; his row 2 equal to hers at the arrival and under the X; the canary kept.

Results with the change (`build/x2/soma-x-red/`, VERIFIED): R as before up to the spear (row 2 the spear's while it
flies), then row 2 after it 0x0000 0x7FFF 0x1FFF 0x02FD 0x253F, six zeros, 0x2E1F 0x04DC 0x0014 0x2484 0x7FF7, the
arrival's; the Gadora killed by 9 spears; one X, 0x11, OAM row 2, row 2 the arrival's, equal to Samus's in Y; the
canary kept; `XLane` at the end: not borrowed, given back 5 times, Fusion's row in +8. `R-red-x.png` looked at
(zoomed): the X at the hatch is red. **Mutation** `kept` (`SOMA_X_MUTATE=kept`, define `SOMA_MUT_X_ROW2_KEPT`: nothing
given back, as before): FAIL with three problems (row 2 after the spear and under the red X the spear's; his row 2
under the X not hers; `build/mut-x-kept/soma-x-red/`, VERIFIED).

**The whole suite** with both sections (VERIFIED, the way of 1.4): 187 unit tests OK, 218 emulator checks PASS (the
trunk's 215 and the three of `soma_x.py`).

**For the integration** (lanes do not edit these): `m3-heroes.md` 6, the RAM row 0x03006800-0x03006827 `struct
XLane` (lane X, `xpar.c`; 0x03006828-0x0300683F unused, the canary of both checks), the patch site 0x080617C4
`soma-x-kind`, and in "OBJ tiles and palette rows, Soma in Fusion" that row 2 is given back when no soul is out;
`CLAUDE.md` and `tools/README.md` three more checks (`soma-x-kind`, `soma-x-kind-mars`, `soma-x-red`) with a row for
`soma_x.py`; `docs/README.md` an index line for this page; `m8-soma-mode.md` a pointer from the lead's notes of
2026-11-18 to sections 1 and 2.

Not done: a swap to Samus in place while a soul of his holds row 2 (none exists today: a return to her is a fresh
start of Fusion); a soul out while a colour effect (a fade, the power bomb's tint) copies palette RAM and back (the
effect could bring the soul's colours back after the give-back; ASSUMED rare, not run); the other nine Gadoras (the
same X and row, INFERRED); a play of the playtest image by hand.
