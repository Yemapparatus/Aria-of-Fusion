# M8, lane X: the X parasites with Soma as the hero (2026-11-18)

Lane X of the Opus 5.5 round 3 (`m8-orchestration.md` 10): two of the lead's notes from playing the Soma mode
(`00-lead-directives.md`, 2026-11-18), "Enemies don't seem to drop green X, they should sometimes" (section 1) and "The
red X that came out of the eye door Gadora was grey" (section 2). Claims are tagged as in every design document:
**VERIFIED** (measured or read in this session, how is said), **INFERRED**, **ASSUMED**.

Code: `src/soma/xpar.c` and `src/soma/xpar_orig.s` (new, lane X's), one patch site. Check:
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
